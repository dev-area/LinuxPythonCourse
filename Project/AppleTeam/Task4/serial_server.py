# Task 4 - Serial Control server (reads and writes /dev/ttyS1)
# Same protocol and same commands as the TCP server.
# usage: python3 serial_server.py [device]

import os
import sys
import time

import serial

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "task3_protocol"))

import protocol
import server_handler

DEVICE = "/dev/ttyS1"
BAUD = 115200


def main():
    device = DEVICE
    if len(sys.argv) > 1:
        device = sys.argv[1]

    server_handler.start_alert_checker()

    ser = serial.Serial(device, BAUD, timeout=1)
    print("serial server listening on", device)

    def read_func(n):
        # wait until we get some bytes (timeout returns b"")
        while True:
            data = ser.read(n)
            if data:
                return data

    while True:
        try:
            raw = protocol.read_message(read_func)
            if raw is None:
                continue
            ser.write(server_handler.handle_message(raw))
        except protocol.ProtocolError as e:
            print("bad message:", e)
        except Exception as e:
            print("serial error:", e)
            time.sleep(1)


if __name__ == "__main__":
    main()
