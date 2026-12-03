"""protocol.py - build and parse frames of the binary protocol (Control and Serial channels).

Frame:  SOF (AA 55) | CMD (1) | LEN (2) | PAYLOAD (LEN) | CRC (2)
CRC16-CCITT-FALSE over CMD + LEN + PAYLOAD. All numbers are big-endian.
"""
import struct

SOF = b"\xAA\x55"

CMD_ALIVE = 0x01
CMD_GET_SENSOR = 0x02
CMD_SET_LIMITS = 0x03
REPLY_FLAG = 0x80                 # reply CMD = request CMD | 0x80

STATUS_OK = 0
STATUS_UNKNOWN_CMD = 1
STATUS_BAD_CRC = 2
STATUS_BAD_PAYLOAD = 3
STATUS_NO_SENSOR = 4
STATUS_INTERNAL = 5


class FrameError(Exception):
    """The bytes are not a valid frame (wrong SOF, length or CRC)."""


def crc16(data):
    """CRC16-CCITT-FALSE: polynomial 0x1021, start value 0xFFFF."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def build_frame(cmd, payload=b""):
    """Return the full frame bytes for cmd and payload."""
    body = struct.pack(">BH", cmd, len(payload)) + payload
    return SOF + body + struct.pack(">H", crc16(body))


def parse_frame(frame):
    """Check a complete frame and return (cmd, payload)."""
    if len(frame) < 7 or frame[:2] != SOF:
        raise FrameError("bad SOF or frame too short")
    cmd, length = struct.unpack(">BH", frame[2:5])
    if len(frame) != 7 + length:
        raise FrameError(f"length mismatch: LEN={length}, got {len(frame) - 7} bytes")
    payload = frame[5:5 + length]
    (crc,) = struct.unpack(">H", frame[-2:])
    if crc != crc16(frame[2:-2]):
        raise FrameError("bad CRC")
    return cmd, payload


def read_frame(read):
    """Read one frame from a byte stream.

    read(n) must return exactly n bytes, or b"" when the stream ends.
    Bytes before AA 55 are skipped, so the reader can resync after noise.
    """
    prev = b""
    while True:                              # look for AA 55
        b = read(1)
        if not b:
            return None
        if prev + b == SOF:
            break
        prev = b
    header = read(3)                         # CMD + LEN
    if len(header) < 3:
        return None
    _, length = struct.unpack(">BH", header)
    rest = read(length + 2)                  # PAYLOAD + CRC
    if len(rest) < length + 2:
        return None
    return parse_frame(SOF + header + rest)


def sock_reader(sock):
    """Return read(n) for a socket: loops until n bytes arrive (TCP may split data)."""
    def read(n):
        data = b""
        while len(data) < n:
            chunk = sock.recv(n - len(data))
            if not chunk:
                return b""
            data += chunk
        return data
    return read


def serial_reader(ser):
    """Return read(n) for a pyserial port: waits until n bytes arrive."""
    def read(n):
        data = b""
        while len(data) < n:
            data += ser.read(n - len(data))
        return data
    return read


def read_raw_frame(read):
    """Like read_frame, but return the raw frame bytes without checking the CRC.

    The server uses it so it can still answer "bad CRC" with the right CMD.
    """
    prev = b""
    while True:
        b = read(1)
        if not b:
            return None
        if prev + b == SOF:
            break
        prev = b
    header = read(3)
    if len(header) < 3:
        return None
    _, length = struct.unpack(">BH", header)
    rest = read(length + 2)
    if len(rest) < length + 2:
        return None
    return SOF + header + rest
