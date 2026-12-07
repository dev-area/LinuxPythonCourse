from protocol import build_message, parse_message
from commands import handle_command


def handle_message(message):

    if len(message) < 7:
        return None

    if message[:2] != b'\xAA\x55':
        return None

    cmd = message[2]

    try:
        length = int.from_bytes(message[3:5], "big")

        if len(message) != length + 7:
            return build_message(cmd | 0x80, b'\x03')

        result = parse_message(message)

        if result is None:
            return build_message(cmd | 0x80, b'\x02')

        cmd, payload = result

        return handle_command(cmd, payload)

    except Exception:
        return build_message(cmd | 0x80, b'\x05')
