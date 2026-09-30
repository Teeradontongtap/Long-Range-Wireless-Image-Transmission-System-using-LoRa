import binascii
import os
import serial
import time

# --- ตั้งค่า ---
SERIAL_PORT = 'COM8'  # พอร์ต COM ของ ESP32 ฝั่งส่ง
BAUD_RATE = 115200
TARGET_ADDRESS = 2  # Address ID ของ RYLR998 ตัวรับ
CHUNK_SIZE = 100  # ส่งทีละ 100 ไบต์

# ค้นหาพาธของไฟล์ test.jpg ในโฟลเดอร์เดียวกับสคริปต์นี้โดยอัตโนมัติ
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGE_PATH = os.path.join(BASE_DIR, 'test.jpg')


def send_image():
  try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
    time.sleep(2)  # รอเชื่อมต่อ Serial
  except Exception as e:
    print(f'ไม่สามารถเปิดพอร์ต Serial ได้: {e}')
    return

  # อ่านไฟล์รูปภาพ
  try:
    with open(IMAGE_PATH, 'rb') as f:
      image_bytes = f.read()
  except Exception as e:
    print(f'ไม่พบไฟล์รูปภาพ: {e}')
    return

  total_bytes = len(image_bytes)
  total_chunks = (total_bytes + CHUNK_SIZE - 1) // CHUNK_SIZE

  print(f'กำลังเริ่มส่งรูปภาพ: {IMAGE_PATH}')
  print(f'ขนาดไฟล์: {total_bytes} bytes ({total_chunks} chunks)')

  # 1. ส่งแพ็กเกจแจ้งฝั่งรับว่าเริ่มส่ง (START)
  start_payload = f'START:{total_bytes}'
  cmd = f'AT+SEND={TARGET_ADDRESS},{len(start_payload)},{start_payload}\r\n'
  ser.write(cmd.encode('utf-8'))
  print('ส่งสัญญาณ START...')
  time.sleep(1.0)

  # 2. หั่นข้อมูลไฟล์ภาพแล้วส่งทีละก้อน
  for i in range(total_chunks):
    chunk = image_bytes[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]
    hex_data = binascii.hexlify(chunk).decode('utf-8').upper()

    seq_str = f'{i:04d}'
    packet = f'{seq_str}:{hex_data}'

    cmd = f'AT+SEND={TARGET_ADDRESS},{len(packet)},{packet}\r\n'
    ser.write(cmd.encode('utf-8'))

    print(f'ส่ง Chunk {i+1}/{total_chunks} [ลำดับ {i:04d}]...')
    time.sleep(0.4)  # เว้นระยะ Airtime ของ LoRa

  # 3. ส่งแพ็กเกจแจ้งจบการส่ง (END)
  end_payload = 'END'
  cmd = f'AT+SEND={TARGET_ADDRESS},{len(end_payload)},{end_payload}\r\n'
  ser.write(cmd.encode('utf-8'))
  print('ส่งสัญญาณ END...')

  ser.close()
  print('\n>>> ส่งรูปภาพเรียบร้อยแล้ว! <<<')


if __name__ == '__main__':
  send_image()