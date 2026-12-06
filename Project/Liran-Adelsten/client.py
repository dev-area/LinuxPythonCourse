import glob
import os
import socket
import sys
import time

import requests
import serial

from protocol import *

HOST = "192.168.0.2"
TCP_PORT = 5000
MONITOR_URL = f"http://{HOST}:5001"


def find_pts():
    return max(glob.glob("/dev/pts/[0-9]*"), key=os.path.getctime)


def send_tcp(message):
    with socket.create_connection((HOST, TCP_PORT), timeout=3) as s:
        s.sendall(message)
        return read_message(s.recv)


def send_uart(message):
    port = find_pts()
    os.system(f"sudo chmod 777 {port}")
    with serial.Serial(port, 115200, timeout=3) as ser:
        ser.write(message)
        return read_message(ser.read)


def send_command(send, name, cmd, payload=b""):
    try:
        reply = send(build_message(cmd, payload))
    except OSError as error:
        print(f"{name}: error: {error}")
        return
    if reply is None:
        print(f"{name}: no answer")
        return
    reply_cmd, reply_payload, crc_ok = reply
    status = STATUS_NAMES[reply_payload[0]]
    if cmd == CMD_GET_SENSOR and len(reply_payload) == 4:
        print(f"{name}: {status}, sensor {reply_payload[1]} = {from_2_bytes(reply_payload[2:4])}")
    else:
        print(f"{name}: {status}")


def selftest():
    for channel_name, send in [("TCP", send_tcp), ("UART", send_uart)]:
        print(f"--- {channel_name} ---")
        send_command(send, "Alive", CMD_ALIVE)
        send_command(send, "Get Sensor 0", CMD_GET_SENSOR, bytes([0]))
        send_command(send, "Get Sensor 1", CMD_GET_SENSOR, bytes([1]))
        send_command(send, "Set Limits 0 -> 200..300", CMD_SET_LIMITS, bytes([0]) + to_2_bytes(200) + to_2_bytes(300))
        send_command(send, "Get Sensor 5 (does not exist)", CMD_GET_SENSOR, bytes([5]))
        send_command(send, "Unknown command 0x09", 0x09)

    print("--- Monitor ---")
    for path in ["/alive", "/temperature", "/rtc", "/memory", "/cpu", "/storage", "/alerts?since=0"]:
        try:
            response = requests.get(MONITOR_URL + path, timeout=3)
            print(path, response.status_code, response.json())
        except requests.exceptions.RequestException as error:
            print(path, "error:", type(error).__name__)


if len(sys.argv) > 1 and sys.argv[1] == "selftest":
    selftest()
else:
    interval = 2
    if len(sys.argv) > 1:
        interval = float(sys.argv[1])
    try:
        while True:
            send_command(send_tcp, time.strftime("%H:%M:%S") + " Alive", CMD_ALIVE)
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nClient stopped.")
