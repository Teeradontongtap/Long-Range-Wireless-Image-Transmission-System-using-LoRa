import binascii
import os
import serial
import time

# --- ตั้งค่า ---
SERIAL_PORT = 'COM8'  # พอร์ต COM ของ ESP32 ฝั่งส่ง
BAUD_RATE = 115200
TARGET_ADDRESS = 2  # Address ID ของ RYLR998 ตัวรับ
CHUNK_SIZE = 60  # ขนาด 60 ไบต์กำลังดีสำหรับ LoRa

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGE_PATH = os.path.join(BASE_DIR, 'test.jpg')

# เช็คเผื่อกรณีชื่อไฟล์ไม่มีนามสกุล .jpg
if not os.path.exists(IMAGE_PATH):
    IMAGE_PATH = os.path.join(BASE_DIR, 'test')


def send_image():
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
        time.sleep(2)
    except Exception as e:
        print(f'ไม่สามารถเปิดพอร์ต Serial ได้: {e}')
        return

    try:
        with open(IMAGE_PATH, 'rb') as f:
            image_bytes = f.read()
    except Exception as e:
        print(f'ไม่พบไฟล์รูปภาพที่ {IMAGE_PATH}: {e}')
        return

    total_bytes = len(image_bytes)
    total_chunks = (total_bytes + CHUNK_SIZE - 1) // CHUNK_SIZE

    print(f'กำลังเริ่มส่งรูปภาพ: {IMAGE_PATH}')
    print(f'ขนาดไฟล์: {total_bytes} bytes ({total_chunks} chunks)')

    ser.reset_input_buffer()

    # 1. ส่ง START พร้อมแจ้งจำนวน Chunks ทั้งหมด
    start_payload = f'START:{total_bytes}:{total_chunks}'
    cmd = f'AT+SEND={TARGET_ADDRESS},{len(start_payload)},{start_payload}\r\n'
    ser.write(cmd.encode('utf-8'))
    print('ส่งสัญญาณ START...')
    time.sleep(1.5)

    # 2. หั่นข้อมูลไฟล์ภาพแล้วส่งทีละก้อน
    for i in range(total_chunks):
        chunk = image_bytes[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]
        hex_data = binascii.hexlify(chunk).decode('utf-8').upper()

        seq_str = f'{i:04d}'
        packet = f'{seq_str}:{hex_data}'

        cmd = f'AT+SEND={TARGET_ADDRESS},{len(packet)},{packet}\r\n'
        ser.write(cmd.encode('utf-8'))

        print(f'ส่ง Chunk {i+1}/{total_chunks} [ลำดับ {i:04d}]...')
        time.sleep(1.0)  # เว้นระยะ Airtime 1 วินาที

    # 3. ส่งแพ็กเกจแจ้งจบการส่ง (END) ซ้ำ 3 ครั้ง กันตกหล่น
    end_payload = 'END'
    cmd = f'AT+SEND={TARGET_ADDRESS},{len(end_payload)},{end_payload}\r\n'

    for k in range(3):
        ser.write(cmd.encode('utf-8'))
        print(f'ส่งสัญญาณ END... (รอบที่ {k+1})')
        time.sleep(1.5)

    time.sleep(1.0)  # รอให้โมดูลส่งข้อมูลออกจาก Buffer ให้ครบก่อนปิด
    ser.close()
    print('\n>>> ส่งรูปภาพเรียบร้อยแล้ว! <<<')


# --- คำสั่งสั่งให้โปรแกรมทำงาน (จำเป็นต้องมี) ---
if __name__ == '__main__':
    send_image()