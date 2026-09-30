import binascii
import serial

# --- ตั้งค่า ---
SERIAL_PORT = 'COM5'  # พอร์ต COM ของ ESP32 ฝั่งรับ
BAUD_RATE = 115200
OUTPUT_IMAGE_NAME = 'received_image.jpg'


def receive_image():
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(
            f'เปิดพอร์ต {SERIAL_PORT} สำเร็จ! กำลังรอรับข้อมูลรูปภาพผ่าน'
            ' LoRa...'
        )
    except Exception as e:
        print(f'ไม่สามารถเปิดพอร์ต Serial ได้: {e}')
        return

    chunks = {}
    is_receiving = False
    expected_chunks = 0

    while True:
        try:
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            if not line:
                continue

            if line.startswith('+RCV='):
                parts = line.split(',')
                if len(parts) >= 3:
                    data = parts[2]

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

                    elif data == 'END':
                        print(
                            '\n[!] ได้รับสัญญาณ END'
                            f' (รับได้จริง {len(chunks)}/{expected_chunks}'
                            ' chunks)'
                        )

                        if expected_chunks > 0 and len(chunks) < expected_chunks:
                            print(
                                '⚠️ คำเตือน: ข้อมูลตกหล่น หายไป'
                                f' {expected_chunks - len(chunks)} chunks!'
                            )

                        sorted_keys = sorted(chunks.keys())
                        full_hex = ''.join([chunks[k] for k in sorted_keys])

                        try:
                            image_bytes = binascii.unhexlify(full_hex)
                            with open(OUTPUT_IMAGE_NAME, 'wb') as f:
                                f.write(image_bytes)
                            print(
                                '✅ สำเร็จ! บันทึกไฟล์ภาพเรียบร้อย:'
                                f" '{OUTPUT_IMAGE_NAME}'"
                            )
                        except Exception as e:
                            print(f'❌ เกิดข้อผิดพลาดขณะสร้างไฟล์ภาพ: {e}')

                        is_receiving = False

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
