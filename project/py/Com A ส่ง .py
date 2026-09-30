import time
import binascii
import serial

# --- ตั้งค่า ---
SERIAL_PORT = 'COM3'    # เปลี่ยนเป็นพอร์ต COM ของ ESP32 #1 ฝั่งส่ง (บน Mac/Linux เช่น '/dev/ttyUSB0')
BAUD_RATE = 115200
TARGET_ADDRESS = 2       # Address ID ของ RYLR998 ตัวรับ
IMAGE_PATH = 'test.jpg'  # ชื่อไฟล์รูปภาพที่ต้องการส่ง (ขนาดไม่เกิน 5KB)
CHUNK_SIZE = 100         # ส่งทีละ 100 ไบต์ (แปลงเป็น Hex ยาว 200 ตัวอักษร)

def send_image():
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
        time.sleep(2) # รอเชื่อมต่อ Serial
    except Exception as e:
        print(f"ไม่สามารถเปิดพอร์ต Serial ได้: {e}")
        return

    # อ่านไฟล์รูปภาพ
    try:
        with open(IMAGE_PATH, 'rb') as f:
            image_bytes = f.read()
    except Exception as e:
        print(f"ไม่พบไฟล์รูปภาพ: {e}")
        return

    total_bytes = len(image_bytes)
    total_chunks = (total_bytes + CHUNK_SIZE - 1) // CHUNK_SIZE

    print(f"กำลังเริ่มส่งรูปภาพ: {IMAGE_PATH}")
    print(f"ขนาดไฟล์: {total_bytes} bytes ({total_chunks} chunks)")

    # 1. ส่งแพ็กเกจแจ้งฝั่งรับว่าเริ่มส่ง (START)
    start_payload = f"START:{total_bytes}"
    cmd = f"AT+SEND={TARGET_ADDRESS},{len(start_payload)},{start_payload}\r\n"
    ser.write(cmd.encode('utf-8'))
    print("ส่งสัญญาณ START...")
    time.sleep(1.0)

    # 2. หั่นข้อมูลไฟล์ภาพแล้วส่งทีละก้อน
    for i in range(total_chunks):
        chunk = image_bytes[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]
        hex_data = binascii.hexlify(chunk).decode('utf-8').upper()
        
        # รูปแบบซองแพ็กเกจ: [ลำดับก้อน 4 หลัก]:[ข้อมูล Hex]  เช่น "0000:FFD8FFE0..."
        seq_str = f"{i:04d}"
        packet = f"{seq_str}:{hex_data}"
        
        cmd = f"AT+SEND={TARGET_ADDRESS},{len(packet)},{packet}\r\n"
        ser.write(cmd.encode('utf-8'))
        
        print(f"ส่ง Chunk {i+1}/{total_chunks} [ลำดับ {i:04d}]...")
        time.sleep(0.4) # เว้นระยะ 400ms เพื่อรองรับ Airtime ของ LoRa

    # 3. ส่งแพ็กเกจแจ้งจบการส่ง (END)
    end_payload = "END"
    cmd = f"AT+SEND={TARGET_ADDRESS},{len(end_payload)},{end_payload}\r\n"
    ser.write(cmd.encode('utf-8'))
    print("ส่งสัญญาณ END...")

    ser.close()
    print("\n>>> ส่งรูปภาพเรียบร้อยแล้ว! <<<")

if __name__ == '__main__':
    send_image()
