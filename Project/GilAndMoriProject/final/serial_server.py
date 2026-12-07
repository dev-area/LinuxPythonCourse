import os
import tty
from handler import handle_message

PORT = "/dev/ttyAMA0"

serial_port = os.open(PORT, os.O_RDWR)
tty.setraw(serial_port)

print("Serial Server started")

buffer = b''

while True:
    data = os.read(serial_port, 1024)
    buffer += data

    while len(buffer) >= 7:

        if buffer[:2] != b'\xAA\x55':
            buffer = buffer[1:]
            continue

        length = int.from_bytes(buffer[3:5], "big")

        if len(buffer) < length + 7:
            break

        message = buffer[:length + 7]
        buffer = buffer[length + 7:]

        print("Received:", message.hex())

        response = handle_message(message)

        if response is not None:
            os.write(serial_port, response)
            print("Sent:", response.hex())
