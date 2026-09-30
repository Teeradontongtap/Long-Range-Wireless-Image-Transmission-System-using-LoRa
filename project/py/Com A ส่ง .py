import binascii
import os
import serial
import time
from PIL import Image

# --- ตั้งค่า ---
SERIAL_PORT = 'COM8'
BAUD_RATE = 115200
TARGET_ADDRESS = 2  # Address ของฝั่งรับ
MAX_CHUNK_SIZE = 230  # ขีดจำกัดสูงสุดของ LoRa payload

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_IMAGE_PATH = os.path.join(BASE_DIR, 'test.jpg')
SEND_IMAGE_PATH = os.path.join(BASE_DIR, 'compressed_temp.jpg')

def prepare_image():
    if not os.path.exists(RAW_IMAGE_PATH):
        alt_path = os.path.join(BASE_DIR, 'test')
        img_path = alt_path if os.path.exists(alt_path) else RAW_IMAGE_PATH
    else:
        img_path = RAW_IMAGE_PATH

    with Image.open(img_path) as img:
        img.thumbnail((350, 350))
        img.save(SEND_IMAGE_PATH, 'JPEG', quality=45)

def send_single_chunk(ser, seq, chunk_bytes):
    hex_data = binascii.hexlify(chunk_bytes).decode('utf-8').upper()
    packet = f'{seq:04d}:{hex_data}'
    cmd = f'AT+SEND={TARGET_ADDRESS},{len(packet)},{packet}\r\n'
    ser.write(cmd.encode('utf-8'))
    time.sleep(0.8)  

def send_image():
    try:
        prepare_image()
        print('บีบอัดรูปภาพเรียบร้อย')
    except Exception as e:
        print(f'เตรียมรูปภาพล้มเหลว: {e}')
        return

    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=3)
        time.sleep(2)
    except Exception as e:
        print(f'ไม่สามารถเปิดพอร์ต Serial: {e}')
        return

    with open(SEND_IMAGE_PATH, 'rb') as f:
        image_bytes = f.read()

    total_bytes = len(image_bytes)
    
    # --- ปรับปรุงการคำนวณให้ Packet >= 100 ---
    total_chunks = (total_bytes + MAX_CHUNK_SIZE - 1) // MAX_CHUNK_SIZE
    
    if total_chunks < 100:
        total_chunks = 100
        
    actual_chunk_size = (total_bytes + total_chunks - 1) // total_chunks

    print(f'ขนาดไฟล์ส่งจริง: {total_bytes} bytes')
    print(f'แบ่งข้อมูลเป็น: {total_chunks} chunks (ขนาดละไม่เกิน {actual_chunk_size} bytes)')

    ser.reset_input_buffer()

    # 1. ส่งสัญญาณ START
    start_payload = f'START:{total_bytes}:{total_chunks}'
    cmd = f'AT+SEND={TARGET_ADDRESS},{len(start_payload)},{start_payload}\r\n'
    ser.write(cmd.encode('utf-8'))
    print('ส่งสัญญาณ START...')
    time.sleep(1.5)

    # 2. แบ่งและเก็บข้อมูล Chunk ทั้งหมด
    chunks_dict = {}
    for i in range(total_chunks):
        chunk = image_bytes[i * actual_chunk_size : (i + 1) * actual_chunk_size]
        chunks_dict[i] = chunk

    # 3. ส่งข้อมูลรอบแรก
    for i in range(total_chunks):
        print(f'ส่ง Chunk {i+1}/{total_chunks} [ลำดับ {i:04d}]...')
        send_single_chunk(ser, i, chunks_dict[i])

    # ตัวแปรเก็บสถิติส่งซ้ำ
    total_retransmits = 0
    max_retries = 10

    # 4. วนลูปตรวจสอบความสมบูรณ์
    for retry in range(max_retries):
        print(f'\n[ตรวจสอบความสมบูรณ์ รอบที่ {retry+1}] ส่งคำสั่ง CHECK...')
        check_payload = 'CHECK'
        cmd = f'AT+SEND={TARGET_ADDRESS},{len(check_payload)},{check_payload}\r\n'

        ser.reset_input_buffer()
        ser.write(cmd.encode('utf-8'))

        status = None
        start_time = time.time()
        while time.time() - start_time < 5.0:  
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            if line.startswith('+RCV='):
                parts = line.split(',')
                if len(parts) >= 3:
                    msg = parts[2]
                    if msg == 'OK':
                        status = 'OK'
                        break
                    elif msg.startswith('MISSING:'):
                        status = msg
                        break

        if status == 'OK':
            print('[OK] ฝั่งรับยืนยัน: ข้อมูลครบถ้วน 100%!')
            break
        elif status and status.startswith('MISSING:'):
            missing_str = status.replace('MISSING:', '')
            missing_seqs = [int(x) for x in missing_str.split(',') if x.isdigit()]
            print(f'[WARNING] ฝั่งรับขาด {len(missing_seqs)} Chunks: {missing_seqs}')
            
            total_retransmits += len(missing_seqs)

            print('กำลังส่งซ้ำเฉพาะ Chunk ที่ตกหล่น...')
            for seq in missing_seqs:
                if seq in chunks_dict:
                    print(f'  -> ส่งซ้ำ Chunk #{seq:04d}')
                    send_single_chunk(ser, seq, chunks_dict[seq])
        else:
            print('[WAIT] ไม่ได้รับสัญญาณตอบกลับ ลองส่ง CHECK ซ้ำ...')

    # 5. แจ้งจบการทำงาน
    end_payload = 'END'
    cmd = f'AT+SEND={TARGET_ADDRESS},{len(end_payload)},{end_payload}\r\n'
    for _ in range(2):
        ser.write(cmd.encode('utf-8'))
        time.sleep(1.0)

    ser.close()
    
    # --- แสดงสถิติและอัตราความสำเร็จ ---
    total_attempts = total_chunks + total_retransmits
    success_rate = (total_chunks / total_attempts) * 100 if total_attempts > 0 else 0
    print('\n=======================================')
    print('>>> การส่งรูปภาพเสร็จสิ้น! <<<')
    print(f'สถิติการส่งข้อมูล:')
    print(f'- ส่งครั้งแรก: {total_chunks} Chunks (Packet)')
    print(f'- ส่งซ้ำ (Retransmits): {total_retransmits} Chunks')
    print(f'- อัตราความสำเร็จ (Transmission Efficiency): {success_rate:.2f}%')
    print('=======================================')

if __name__ == '__main__':
    send_image()
