"""Binary framing shared by TCP, serial and client."""
import binascii
import struct

SOF = b'\xaa\x55'
ALIVE, GET_SENSOR, SET_LIMITS = 1, 2, 3
OK, UNKNOWN_CMD, BAD_CRC, BAD_PAYLOAD, NO_SENSOR, INTERNAL_ERROR = range(6)


def crc16(data):
    return binascii.crc_hqx(data, 0xffff)


def build_message(cmd, payload=b''):
    body = struct.pack('>BH', cmd, len(payload)) + payload
    return SOF + body + struct.pack('>H', crc16(body))


class MessageParser:
    """Buffer partial frames and handle multiple frames in one read."""
    def __init__(self):
        self.buffer = bytearray()

    def feed(self, data):
        self.buffer.extend(data)
        messages = []
        while True:
            start = self.buffer.find(SOF)
            if start < 0:
                self.buffer[:] = b'\xaa' if self.buffer.endswith(b'\xaa') else b''
                break
            del self.buffer[:start]
            if len(self.buffer) < 5:
                break
            cmd, length = struct.unpack('>BH', self.buffer[2:5])
            end = 7 + length
            if len(self.buffer) < end:
                break
            raw = bytes(self.buffer[:end])
            del self.buffer[:end]
            valid = crc16(raw[2:-2]) == struct.unpack('>H', raw[-2:])[0]
            messages.append((cmd, raw[5:-2], valid))
        return messages
