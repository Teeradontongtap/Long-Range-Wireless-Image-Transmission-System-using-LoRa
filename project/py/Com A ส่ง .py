import binascii
import os
import serial
import time
from PIL import Image

# --- Settings ---
SERIAL_PORT = 'COM8'
BAUD_RATE = 115200
TARGET_ADDRESS = 2  # Target Receiver Address
MAX_CHUNK_SIZE = 100  # Maximum LoRa payload limit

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
        print('Image compressed successfully')
    except Exception as e:
        print(f'Failed to prepare image: {e}')
        return

    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=3)
        time.sleep(2)
    except Exception as e:
        print(f'Failed to open Serial port: {e}')
        return

    with open(SEND_IMAGE_PATH, 'rb') as f:
        image_bytes = f.read()

    total_bytes = len(image_bytes)
    
    # --- Ensure at least 100 packets ---
    total_chunks = (total_bytes + MAX_CHUNK_SIZE - 1) // MAX_CHUNK_SIZE
    
    if total_chunks < 100:
        total_chunks = 100
        
    actual_chunk_size = (total_bytes + total_chunks - 1) // total_chunks

    print(f'Actual file size: {total_bytes} bytes')
    print(f'Divided into: {total_chunks} chunks (max {actual_chunk_size} bytes each)')

    ser.reset_input_buffer()

    # 1. Send START signal
    start_payload = f'START:{total_bytes}:{total_chunks}'
    cmd = f'AT+SEND={TARGET_ADDRESS},{len(start_payload)},{start_payload}\r\n'
    ser.write(cmd.encode('utf-8'))
    print('Sending START signal...')
    time.sleep(1.5)

    # 2. Split and store all chunks
    chunks_dict = {}
    for i in range(total_chunks):
        chunk = image_bytes[i * actual_chunk_size : (i + 1) * actual_chunk_size]
        chunks_dict[i] = chunk

    # 3. First round of transmission
    for i in range(total_chunks):
        print(f'Sending Chunk {i+1}/{total_chunks} [Seq {i:04d}]...')
        send_single_chunk(ser, i, chunks_dict[i])

    # Variable for retransmit statistics
    total_retransmits = 0
    max_retries = 10

    # 4. Loop to verify completeness
    for retry in range(max_retries):
        print(f'\n[Verification Round {retry+1}] Sending CHECK command...')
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
            print('[OK] Receiver confirmed: 100% Data received!')
            break
        elif status and status.startswith('MISSING:'):
            missing_str = status.replace('MISSING:', '')
            missing_seqs = [int(x) for x in missing_str.split(',') if x.isdigit()]
            print(f'[WARNING] Receiver missing {len(missing_seqs)} Chunks: {missing_seqs}')
            
            total_retransmits += len(missing_seqs)

            print('Retransmitting missing chunks...')
            for seq in missing_seqs:
                if seq in chunks_dict:
                    print(f'  -> Retransmitting Chunk #{seq:04d}')
                    send_single_chunk(ser, seq, chunks_dict[seq])
        else:
            print('[WAIT] No response received. Retrying CHECK...')

    # 5. Send END signal
    end_payload = 'END'
    cmd = f'AT+SEND={TARGET_ADDRESS},{len(end_payload)},{end_payload}\r\n'
    for _ in range(2):
        ser.write(cmd.encode('utf-8'))
        time.sleep(1.0)

    ser.close()
    
    # --- Display statistics and success rate ---
    total_attempts = total_chunks + total_retransmits
    success_rate = (total_chunks / total_attempts) * 100 if total_attempts > 0 else 0
    print('\n=======================================')
    print('>>> Image transmission complete! <<<')
    print(f'Transmission Statistics:')
    print(f'- First transmission: {total_chunks} Chunks (Packets)')
    print(f'- Retransmits: {total_retransmits} Chunks')
    print(f'- Transmission Efficiency: {success_rate:.2f}%')
    print('=======================================')

if __name__ == '__main__':
    send_image()