import socket
import time
import struct
import sys
from protocol import build_message, parse_message

TCP_HOST = "127.0.0.1"
TCP_PORT = 5000

SERIAL_HOST = "127.0.0.1"
SERIAL_PORT = 5002


def send_message(host, port, cmd, payload=b'', bad_crc=False):

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.settimeout(3)

    try:
        client.connect((host, port))

        message = build_message(cmd, payload)

        if bad_crc:
            message = message[:-1] + bytes([message[-1] ^ 1])

        client.sendall(message)

        response = b''

        while len(response) < 5:
            data = client.recv(5 - len(response))
            if not data:
                return None
            response += data

        length = int.from_bytes(response[3:5], "big")

        while len(response) < length + 7:
            data = client.recv(length + 7 - len(response))
            if not data:
                return None
            response += data

        return parse_message(response)

    except Exception as error:
        print("Error:", error)
        return None

    finally:
        client.close()


def check_test(name, result, expected):

    if result == expected:
        print(name, "PASS")
    else:
        print(name, "FAIL", result)


def self_test(host, port):

    check_test("Alive",
               send_message(host, port, 0x01),
               (0x81, b'\x00'))

    check_test("Get Sensor Value",
               send_message(host, port, 0x02, b'\x00'),
               (0x82, b'\x00\x00\x00\xfa'))

    payload = struct.pack(">Bhh", 0, 100, 300)

    check_test("Set Sensor Limits",
               send_message(host, port, 0x03, payload),
               (0x83, b'\x00'))

    check_test("Unknown Command",
               send_message(host, port, 0x09),
               (0x89, b'\x01'))

    check_test("Bad CRC",
               send_message(host, port, 0x01, b'', True),
               (0x81, b'\x02'))

    check_test("Bad Payload",
               send_message(host, port, 0x02),
               (0x82, b'\x03'))

    check_test("Unknown Sensor",
               send_message(host, port, 0x02, b'\xff'),
               (0x82, b'\x04'))


if "--test" in sys.argv:

    print("===== TCP SELF TEST =====")
    self_test(TCP_HOST, TCP_PORT)

    print("===== SERIAL SELF TEST =====")
    self_test(SERIAL_HOST, SERIAL_PORT)

else:

    while True:

        print("TCP Alive:")
        print(send_message(TCP_HOST, TCP_PORT, 0x01))

        print("Serial Alive:")
        print(send_message(SERIAL_HOST, SERIAL_PORT, 0x01))

        print("Get Sensor Value:")
        print(send_message(TCP_HOST, TCP_PORT, 0x02, b'\x00'))

        print("Set Sensor Limits:")
        payload = struct.pack(">Bhh", 0, 100, 300)
        print(send_message(TCP_HOST, TCP_PORT, 0x03, payload))

        print("--------------------")

        time.sleep(5)
