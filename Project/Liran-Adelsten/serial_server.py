import serial
from protocol import *

SERIAL_DEVICE = "/dev/ttyAMA0"
BAUD_RATE = 115200

with serial.Serial(SERIAL_DEVICE, BAUD_RATE, timeout=1) as serial_port:
    print(f"Serial server ready on {SERIAL_DEVICE}", flush=True)
    try:
        while True:
            message = read_message(serial_port.read)
            if message is not None:
                cmd, payload, crc_ok = message
                serial_port.write(handle_message(cmd, payload, crc_ok))
    except KeyboardInterrupt:
        print("\nserver stopped")
