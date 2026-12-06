import binascii
import json
import pathlib
import random
import time

SOF = b"\xaa\x55"

CMD_ALIVE = 0x01
CMD_GET_SENSOR = 0x02
CMD_SET_LIMITS = 0x03

STATUS_NAMES = ["OK", "unknown command", "bad CRC", "bad payload", "no such sensor", "internal error"]

DATA_FILE = pathlib.Path(__file__).with_name("board_data.json")


def to_2_bytes(number):
    number = number % 65536
    return bytes([number // 256, number % 256])


def from_2_bytes(data):
    number = data[0] * 256 + data[1]
    if number > 32767:
        number = number - 65536
    return number


def crc16(data):
    return binascii.crc_hqx(data, 0xFFFF)


def build_message(cmd, payload=b""):
    body = bytes([cmd]) + to_2_bytes(len(payload)) + payload
    return SOF + body + to_2_bytes(crc16(body))


def read_message(read):
    header = read(5)
    if len(header) < 5 or header[0:2] != SOF:
        return None
    cmd = header[2]
    length = header[3] * 256 + header[4]
    rest = read(length + 2)
    if len(rest) < length + 2:
        return None
    payload = rest[:length]
    crc_ok = crc16(header[2:] + payload) == rest[length] * 256 + rest[length + 1]
    return cmd, payload, crc_ok


def load_data():
    if not DATA_FILE.exists():
        return {"limits": {"0": [200, 300], "1": [20, 80]}, "alerts": []}
    with open(DATA_FILE) as data_file:
        return json.load(data_file)


def save_data(data):
    with open(DATA_FILE, "w") as data_file:
        json.dump(data, data_file)


def read_sensor(sensor):
    if sensor == 0:
        return random.randint(150, 350)
    return random.randint(0, 100)


def handle_message(cmd, payload, crc_ok):
    status = 0
    data = b""
    try:
        if not crc_ok:
            status = 2
        elif cmd == CMD_ALIVE:
            pass
        elif cmd == CMD_GET_SENSOR:
            if len(payload) != 1:
                status = 3
            elif payload[0] > 1:
                status = 4
            else:
                sensor = payload[0]
                value = read_sensor(sensor)
                data = bytes([sensor]) + to_2_bytes(value)
                board_data = load_data()
                lower, upper = board_data["limits"][str(sensor)]
                if value < lower or value > upper:
                    if value < lower:
                        kind = "LOW"
                    else:
                        kind = "HIGH"
                    alert_id = len(board_data["alerts"]) + 1
                    board_data["alerts"].append({"id": alert_id, "sensor": sensor, "kind": kind, "value": value, "time": int(time.time())})
                    save_data(board_data)
        elif cmd == CMD_SET_LIMITS:
            if len(payload) != 5:
                status = 3
            elif payload[0] > 1:
                status = 4
            else:
                board_data = load_data()
                board_data["limits"][str(payload[0])] = [from_2_bytes(payload[1:3]), from_2_bytes(payload[3:5])]
                save_data(board_data)
        else:
            status = 1
    except Exception as error:
        print("error:", error)
        status = 5
    print(f"command {cmd} -> {STATUS_NAMES[status]}", flush=True)
    return build_message(cmd % 128 + 0x80, bytes([status]) + data)
