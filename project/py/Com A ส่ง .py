import binascii
import os
import serial
import time
from PIL import Image

# --- ตั้งค่า ---
SERIAL_PORT = 'COM8'  # พอร์ต COM ของ ESP32 ฝั่งส่ง
BAUD_RATE = 115200
TARGET_ADDRESS = 2  # Address ID ของ RYLR998 ตัวรับ
CHUNK_SIZE = 60  # ขนาด 60 ไบต์ต่อแพ็กเกจ

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_IMAGE_PATH = os.path.join(BASE_DIR, 'test.jpg')
SEND_IMAGE_PATH = os.path.join(BASE_DIR, 'compressed_temp.jpg')


def prepare_image():
    """ย่อขนาดรูปภาพและบีบอัดไฟล์ให้อยู่ในขนาดที่ส่งผ่าน LoRa ได้เสถียร"""
    if not os.path.exists(RAW_IMAGE_PATH):
        alt_path = os.path.join(BASE_DIR, 'test')
        if os.path.exists(alt_path):
            img_path = alt_path
        else:
            raise FileNotFoundError(f'ไม่พบไฟล์รูปภาพที่ {RAW_IMAGE_PATH}')
    else:
        img_path = RAW_IMAGE_PATH

    with Image.open(img_path) as img:
        img.thumbnail((350, 350))  # ย่อขนาดรูปไม่เกิน 350x350px
        img.save(SEND_IMAGE_PATH, 'JPEG', quality=45)  # บีบอัดคุณภาพไฟล์ 45%


def send_image():
    try:
        prepare_image()
        print('บีบอัดรูปภาพเรียบร้อยแล้ว')
    except Exception as e:
        print(f'ไม่สามารถเตรียมรูปภาพได้: {e}')
        return

    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
        time.sleep(2)
    except Exception as e:
        print(f'ไม่สามารถเปิดพอร์ต Serial ได้: {e}')
        return

    with open(SEND_IMAGE_PATH, 'rb') as f:
        image_bytes = f.read()

    total_bytes = len(image_bytes)
    total_chunks = (total_bytes + CHUNK_SIZE - 1) // CHUNK_SIZE

    print(f'ขนาดไฟล์ส่งจริง: {total_bytes} bytes ({total_chunks} chunks)')

    ser.reset_input_buffer()

    # 1. ส่ง START
    start_payload = f'START:{total_bytes}:{total_chunks}'
    cmd = f'AT+SEND={TARGET_ADDRESS},{len(start_payload)},{start_payload}\r\n'
    ser.write(cmd.encode('utf-8'))
    print('ส่งสัญญาณ START...')
    time.sleep(1.5)

    # 2. ส่งข้อมูล Chunks
    for i in range(total_chunks):
        chunk = image_bytes[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]
        hex_data = binascii.hexlify(chunk).decode('utf-8').upper()

        seq_str = f'{i:04d}'
        packet = f'{seq_str}:{hex_data}'

        cmd = f'AT+SEND={TARGET_ADDRESS},{len(packet)},{packet}\r\n'
        ser.write(cmd.encode('utf-8'))

        print(f'ส่ง Chunk {i+1}/{total_chunks} [ลำดับ {i:04d}]...')
        time.sleep(1.0)  # เว้นระยะ Airtime 1 วินาที

    # 3. ส่ง END ซ้ำ 3 ครั้ง กันตกหล่น
    end_payload = 'END'
    cmd = f'AT+SEND={TARGET_ADDRESS},{len(end_payload)},{end_payload}\r\n'

    for k in range(3):
        ser.write(cmd.encode('utf-8'))
        print(f'ส่งสัญญาณ END... ({k+1}/3)')
        time.sleep(1.5)

    ser.close()
    print('\n>>> ส่งรูปภาพเรียบร้อยแล้ว! <<<')


if __name__ == '__main__':
    send_image()
