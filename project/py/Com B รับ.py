import binascii
import serial
import time

# --- Settings ---
SERIAL_PORT = 'COM4'
BAUD_RATE = 115200
SENDER_ADDRESS = 1  # Sender Address ID
OUTPUT_IMAGE_NAME = 'received_image.jpg'

def reply_to_sender(ser, message):
    cmd = f'AT+SEND={SENDER_ADDRESS},{len(message)},{message}\r\n'
    ser.write(cmd.encode('utf-8'))
    time.sleep(0.5)

def receive_image():
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f'Port {SERIAL_PORT} opened successfully! Standing by to receive data...')
    except Exception as e:
        print(f'Failed to open Serial port: {e}')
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
            
            # --- Extract Signal Strength ---
            rssi = parts[3] if len(parts) > 3 else "N/A"
            snr = parts[4] if len(parts) > 4 else "N/A"

            if data.startswith('START:'):
                start_parts = data.split(':')
                if len(start_parts) >= 3:
                    expected_chunks = int(start_parts[2])
                print('\n=======================================')
                print(f'[!] Starting new image reception... Expecting {expected_chunks} chunks')
                print(f'[Signal] START received - RSSI: {rssi} dBm, SNR: {snr} dB')
                print('=======================================')
                chunks = {}
                is_receiving = True

            elif data == 'CHECK' and is_receiving:
                missing = [i for i in range(expected_chunks) if i not in chunks]
                if len(missing) == 0:
                    print('[OK] Data 100% complete. Replying OK')
                    reply_to_sender(ser, 'OK')
                else:
                    missing_subset = missing[:15]
                    missing_str = ','.join(map(str, missing_subset))
                    print(f'[WARNING] Data incomplete, missing {len(missing)} Chunks -> Notifying sender')
                    reply_to_sender(ser, f'MISSING:{missing_str}')

            elif data == 'END':
                success_percent = (len(chunks) / expected_chunks) * 100 if expected_chunks > 0 else 0
                print('\n=======================================')
                print(f'[!] END received - RSSI: {rssi} dBm, SNR: {snr} dB')
                print(f'Reception Summary: Accumulated {len(chunks)}/{expected_chunks} chunks ({success_percent:.2f}%)')
                
                if chunks:
                    sorted_keys = sorted(chunks.keys())
                    full_hex = ''.join([chunks[k] for k in sorted_keys])
                    try:
                        image_bytes = binascii.unhexlify(full_hex)
                        with open(OUTPUT_IMAGE_NAME, 'wb') as f:
                            f.write(image_bytes)
                        print(f"[OK] Success! Image saved perfectly: '{OUTPUT_IMAGE_NAME}'")
                    except Exception as e:
                        print(f'[ERROR] Failed to create image file: {e}')
                print('=======================================')
                is_receiving = False

            elif is_receiving and ':' in data:
                packet_parts = data.split(':')
                if len(packet_parts) == 2:
                    try:
                        seq = int(packet_parts[0])
                        hex_payload = packet_parts[1]
                        if seq not in chunks:
                            chunks[seq] = hex_payload
                        
                        # --- Display reception status and Signal Strength ---
                        progress = (len(chunks) / expected_chunks) * 100
                        print(f'Received Chunk #{seq:04d} | Progress: {len(chunks)}/{expected_chunks} ({progress:.1f}%) | RSSI: {rssi} dBm, SNR: {snr} dB')
                    except ValueError:
                        pass

        except KeyboardInterrupt:
            print('\nClosing receiver program')
            break

    ser.close()

if __name__ == '__main__':
    receive_image()
