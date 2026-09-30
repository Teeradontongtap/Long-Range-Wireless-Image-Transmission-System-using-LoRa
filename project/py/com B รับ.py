import binascii
import serial
import time

# --- ตั้งค่า ---
SERIAL_PORT = 'COM5'
BAUD_RATE = 115200
SENDER_ADDRESS = 1  # Address ID ของฝั่งส่ง (เพื่อส่งคำตอบกลับ)
OUTPUT_IMAGE_NAME = 'received_image.jpg'


def reply_to_sender(ser, message):
    """ส่งข้อความตอบกลับไปยังฝั่งส่ง"""
    cmd = f'AT+SEND={SENDER_ADDRESS},{len(message)},{message}\r\n'
    ser.write(cmd.encode('utf-8'))
    time.sleep(0.5)


def receive_image():
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f'เปิดพอร์ต {SERIAL_PORT} สำเร็จ! สแตนด์บายรอรับข้อมูล...')
    except Exception as e:
        print(f'ไม่สามารถเปิดพอร์ต Serial: {e}')
        return

    chunks = {}
    is_receiving = False
    expected_chunks = 0

    while True:
        try:
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            if not line or not line.startswith('+RCV='):
                continue

            parts = line.split(',')
            if len(parts) < 3:
                continue

            data = parts[2]

            # 1. ได้รับคำสั่ง START
            if data.startswith('START:'):
                start_parts = data.split(':')
                if len(start_parts) >= 3:
                    expected_chunks = int(start_parts[2])
                print(
                    '\n[!] เริ่มรับรูปภาพใหม่... (คาดว่าจะได้รับทั้งหมด'
                    f' {expected_chunks} chunks)'
                )
                chunks = {}
                is_receiving = True

            # 2. ได้รับคำสั่ง CHECK (เช็คความครบถ้วน)
            elif data == 'CHECK' and is_receiving:
                missing = [
                    i for i in range(expected_chunks) if i not in chunks
                ]

                if len(missing) == 0:
                    print('✅ ข้อมูลครบ 100% ตอบกลับ OK')
                    reply_to_sender(ser, 'OK')
                else:
                    # จำกัดความยาวไม่ให้เกินบัฟเฟอร์ LoRa (ส่งทีละไม่เกิน 15 Chunks)
                    missing_subset = missing[:15]
                    missing_str = ','.join(map(str, missing_subset))
                    print(
                        f'⚠️ ข้อมูลยังไม่ครบ ขาด {len(missing)} Chunks -> แจ้งฝั่งส่ง'
                    )
                    reply_to_sender(ser, f'MISSING:{missing_str}')

            # 3. ได้รับคำสั่ง END (บันทึกรูปภาพ)
            elif data == 'END':
                print(
                    f'\n[!] รับสัญญาณ END (สะสมได้ {len(chunks)}/{expected_chunks}'
                    ' chunks)'
                )
                if chunks:
                    sorted_keys = sorted(chunks.keys())
                    full_hex = ''.join([chunks[k] for k in sorted_keys])
                    try:
                        image_bytes = binascii.unhexlify(full_hex)
                        with open(OUTPUT_IMAGE_NAME, 'wb') as f:
                            f.write(image_bytes)
                        print(
                            '✅ สำเร็จ! บันทึกไฟล์ภาพสมบูรณ์:'
                            f" '{OUTPUT_IMAGE_NAME}'"
                        )
                    except Exception as e:
                        print(f'❌ ไม่สามารถสร้างไฟล์ภาพได้: {e}')
                is_receiving = False

            # 4. รับข้อมูล Chunk
            elif is_receiving and ':' in data:
                packet_parts = data.split(':')
                if len(packet_parts) == 2:
                    try:
                        seq = int(packet_parts[0])
                        hex_payload = packet_parts[1]
                        chunks[seq] = hex_payload
                        print(
                            f'ได้รับ Chunk #{seq:04d} (สะสม'
                            f' {len(chunks)}/{expected_chunks})'
                        )
                    except ValueError:
                        pass

        except KeyboardInterrupt:
            print('\nปิดโปรแกรมรับข้อมูล')
            break

    ser.close()


if __name__ == '__main__':
    receive_image()
