import serial

PORT = "/dev/ttyAMA0"   # first UART of the board = /tmp/qemu-uart on Debian
BAUD = 9600

ser = serial.Serial(PORT, BAUD, timeout=1)
print(f"Serial server on {PORT}")

while True:
    data = ser.read(ser.in_waiting or 1)   # wait up to 1s for at least 1 byte
    if data:
        print("Received:", data)
        ser.write(data)                    # echo back
