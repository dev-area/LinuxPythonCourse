"""Binary protocol: AA 55 | CMD(1) | LEN(2) | PAYLOAD | CRC16(2), big-endian."""
import struct

MAGIC = b"\xAA\x55"
MAX_PAYLOAD = 1024

# commands
ALIVE, GET_SENSOR, SET_LIMITS = 1, 2, 3

# status codes (first byte of every reply payload)
OK, UNKNOWN_CMD, BAD_CRC, BAD_PAYLOAD, NO_SENSOR, INTERNAL = range(6)
STATUS_NAMES = ["OK", "UNKNOWN_CMD", "BAD_CRC", "BAD_PAYLOAD", "NO_SENSOR", "INTERNAL"]


def crc16(data):
    """CRC16-CCITT-FALSE: poly 0x1021, start 0xFFFF."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def build_frame(cmd, payload=b"", bad_crc=False):
    body = struct.pack(">BH", cmd, len(payload)) + payload
    crc = crc16(body)
    if bad_crc:
        crc ^= 0xFFFF            # break the CRC on purpose (for tests)
    return MAGIC + body + struct.pack(">H", crc)


def get_frame(sensor):
    return build_frame(GET_SENSOR, bytes([sensor]))


def set_frame(sensor, lower, upper):
    return build_frame(SET_LIMITS, struct.pack(">Bhh", sensor, lower, upper))


def extract_frames(buf):
    """Take all complete frames out of the bytearray `buf`.
    Returns a list of (cmd, payload, crc_ok). Junk before a frame is dropped."""
    frames = []
    while True:
        start = buf.find(MAGIC)
        if start < 0:
            # a lone 0xAA at the end may be the first half of the magic
            keep = 1 if buf.endswith(b"\xAA") else 0
            del buf[:len(buf) - keep]
            return frames
        del buf[:start]
        if len(buf) < 5:
            return frames
        cmd, length = struct.unpack(">BH", buf[2:5])
        if length > MAX_PAYLOAD:       # false magic, skip one byte
            del buf[:1]
            continue
        total = 5 + length + 2
        if len(buf) < total:
            return frames
        raw = bytes(buf[:total])
        del buf[:total]
        crc_ok = struct.unpack(">H", raw[-2:])[0] == crc16(raw[2:-2])
        frames.append((cmd, raw[5:-2], crc_ok))
