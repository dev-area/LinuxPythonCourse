# Task 1.1 - minimal serial app
# Runs inside the QEMU machine. Reads lines from /dev/ttyS1 and sends them back (echo).
# On the Debian side you can test it with:  nc 127.0.0.1 5002

import sys
import serial

PORT = "/dev/ttyS1"
BAUD = 115200

if len(sys.argv) > 1:
    PORT = sys.argv[1]

ser = serial.Serial(PORT, BAUD, timeout=1)
print("serial app listening on", PORT)

while True:
    line = ser.readline()
    if not line:
        continue
    print("got:", line)
    ser.write(b"echo: " + line)
