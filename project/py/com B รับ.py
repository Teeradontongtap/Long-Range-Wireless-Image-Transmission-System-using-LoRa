import serial
import binascii

# --- ตั้งค่า ---
SERIAL_PORT = 'COM5'      # เปลี่ยนเป็นพอร์ต COM ของ ESP32 #2 ฝั่งรับ
BAUD_RATE = 115200
OUTPUT_IMAGE_NAME = 'received_image.jpg'

def receive_image():
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f"เปิดพอร์ต {SERIAL_PORT} สำเร็จ! กำลังรอรับข้อมูลรูปภาพผ่าน LoRa...")
    except Exception as e:
        print(f"ไม่สามารถเปิดพอร์ต Serial ได้: {e}")
        return

    chunks = {}
    is_receiving = False

    while True:
        try:
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            if not line:
                continue

            # ตอบรับจาก RYLR998 จะอยู่ในรูปแบบ: +RCV=<Address>,<Length>,<Data>,<RSSI>,<SNR>
            if line.startswith("+RCV="):
                parts = line.split(',')
                if len(parts) >= 3:
                    data = parts[2] # ดึงข้อมูลส่วน <Data>

                    if data.startswith("START:"):
                        print("\n[!] ตรวจพบการเริ่มส่งรูปภาพใหม่...")
                        chunks = {}
                        is_receiving = True

                    elif data == "END":
                        print("\n[!] ได้รับข้อมูลครบถ้วน กำลังแปลงเป็นไฟล์รูปภาพ...")
                        sorted_keys = sorted(chunks.keys())
                        full_hex = "".join([chunks[k] for k in sorted_keys])

                        try:
                            image_bytes = binascii.unhexlify(full_hex)
                            with open(OUTPUT_IMAGE_NAME, 'wb') as f:
                                f.write(image_bytes)
                            print(f" สำเร็จ! บันทึกไฟล์ภาพลงดิสก์เรียบร้อย: '{OUTPUT_IMAGE_NAME}'")
                        except Exception as e:
                            print(f" เกิดข้อผิดพลาดขณะสร้างไฟล์ภาพ: {e}")

                        is_receiving = False

                    elif is_receiving and ":" in data:
                        packet_parts = data.split(":")
                        if len(packet_parts) == 2:
                            seq = int(packet_parts[0])
                            hex_payload = packet_parts[1]
                            chunks[seq] = hex_payload
                            print(f"ได้รับ Chunk #{seq:04d} (สะสมรวม {len(chunks)} ก้อน)")

        except KeyboardInterrupt:
            print("\nปิดโปรแกรมรับข้อมูล")
            break

    ser.close()

if __name__ == '__main__':
    receive_image()
