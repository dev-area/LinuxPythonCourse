import struct
import binascii

SOF = b'\xAA\x55'

def build_message(cmd, payload=b''):
    length = len(payload)

    data = struct.pack(">BH", cmd, length) + payload

    crc = binascii.crc_hqx(data, 0xFFFF)

    message = SOF + data + struct.pack(">H", crc)

    return message



def parse_message(message):

    if len(message) < 7:
        return None

    if message[:2] != SOF:
        return None

    cmd = message[2]

    length = struct.unpack(">H", message[3:5])[0]

    if len(message) != length + 7:
        return None

    payload = message[5:5 + length]

    received_crc = struct.unpack(">H", message[-2:])[0]

    calculated_crc = binascii.crc_hqx(message[2:-2], 0xFFFF)

    if received_crc != calculated_crc:
        return None

    return cmd, payload

message = build_message(0x01)

if __name__ == "__main__":
    message = build_message(0x01)

    print("Message:", message.hex())
    print("Parsed:", parse_message(message))

    bad_message = message[:-1] + b'\x00'

    print("Bad message:", bad_message.hex())
    print("Parsed bad message:", parse_message(bad_message))
