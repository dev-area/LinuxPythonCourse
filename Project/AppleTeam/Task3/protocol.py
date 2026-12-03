# Task 3 - binary protocol (used by Control and Serial Control)
#
# | SOF (2) | CMD (1) | LEN (2) | PAYLOAD (LEN) | CRC (2) |
# SOF = 0xAA 0x55, all numbers are big-endian
# CRC = CRC16-CCITT-FALSE over CMD + LEN + PAYLOAD

import struct

SOF = b"\xAA\x55"

# commands
CMD_ALIVE = 0x01
CMD_GET_SENSOR = 0x02
CMD_SET_LIMITS = 0x03

COMMAND_NAMES = {
    CMD_ALIVE: "Alive",
    CMD_GET_SENSOR: "Get Sensor Value",
    CMD_SET_LIMITS: "Set Sensor Limits",
}

# status codes
STATUS_OK = 0
STATUS_UNKNOWN_CMD = 1
STATUS_BAD_CRC = 2
STATUS_BAD_PAYLOAD = 3
STATUS_NO_SENSOR = 4
STATUS_INTERNAL_ERROR = 5

STATUS_NAMES = {
    0: "OK",
    1: "Unknown command",
    2: "Bad CRC",
    3: "Bad payload",
    4: "Sensor not found",
    5: "Internal error",
}

RESPONSE_FLAG = 0x80
MAX_PAYLOAD = 1024


def crc16(data):
    # CRC16-CCITT-FALSE: poly 0x1021, start 0xFFFF
    crc = 0xFFFF
    for byte in data:
        crc = crc ^ (byte << 8)
        for i in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


# ---------------- Task 3.1 - build a message ----------------

def build_message(cmd, payload=b""):
    header = struct.pack(">BH", cmd, len(payload))
    crc = crc16(header + payload)
    return SOF + header + payload + struct.pack(">H", crc)


def build_response(cmd, status, data=b""):
    payload = bytes([status]) + data
    return build_message(cmd | RESPONSE_FLAG, payload)


# ---------------- Task 3.2 - parse a message ----------------

class ProtocolError(Exception):
    pass


class CrcError(Exception):
    def __init__(self, cmd):
        Exception.__init__(self, "bad CRC")
        self.cmd = cmd


def parse_message(raw):
    # gets a full message (bytes) and returns (cmd, payload)
    if len(raw) < 7:
        raise ProtocolError("message too short")
    if raw[0:2] != SOF:
        raise ProtocolError("bad SOF")

    cmd, length = struct.unpack(">BH", raw[2:5])
    if len(raw) != 7 + length:
        raise ProtocolError("bad length")

    payload = raw[5:5 + length]
    crc_got = struct.unpack(">H", raw[5 + length:7 + length])[0]
    crc_calc = crc16(raw[2:5 + length])
    if crc_got != crc_calc:
        raise CrcError(cmd)

    return cmd, payload


def read_exact(read_func, n):
    # read_func(n) returns up to n bytes (socket.recv or serial.read)
    data = b""
    while len(data) < n:
        chunk = read_func(n - len(data))
        if not chunk:
            return None
        data += chunk
    return data


def read_message(read_func):
    # reads one full message from a stream.
    # bytes before the SOF are skipped.
    # returns the raw message, or None if the connection closed
    prev = b""
    while True:
        b = read_exact(read_func, 1)
        if b is None:
            return None
        if prev == b"\xAA" and b == b"\x55":
            break
        prev = b

    header = read_exact(read_func, 3)
    if header is None:
        return None
    length = struct.unpack(">H", header[1:3])[0]
    if length > MAX_PAYLOAD:
        raise ProtocolError("payload too long")

    rest = read_exact(read_func, length + 2)
    if rest is None:
        return None
    return SOF + header + rest


def parse_response(raw):
    # returns (cmd, status, data) - cmd without the 0x80 flag
    cmd, payload = parse_message(raw)
    if not (cmd & RESPONSE_FLAG):
        raise ProtocolError("not a response")
    if len(payload) < 1:
        raise ProtocolError("response without status")
    return cmd & 0x7F, payload[0], payload[1:]


if __name__ == "__main__":
    # small check
    print("crc of '123456789' =", hex(crc16(b"123456789")), "(should be 0x29b1)")

    msg = build_message(CMD_GET_SENSOR, struct.pack(">B", 0))
    print("Get Sensor 0 :", msg.hex(" "))
    print("parsed       :", parse_message(msg))

    msg = build_message(CMD_SET_LIMITS, struct.pack(">Bhh", 0, -100, 300))
    print("Set Limits   :", msg.hex(" "))
    print("parsed       :", parse_message(msg))

    resp = build_response(CMD_GET_SENSOR, STATUS_OK, struct.pack(">Bh", 0, 265))
    print("Response     :", resp.hex(" "))
    print("parsed       :", parse_response(resp))
