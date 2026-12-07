import struct
import json
import os
from protocol import build_message

sensors = {0: 250, 1: 420, 2: 180}

LIMITS_FILE = "limits.json"


def handle_command(cmd, payload):

    if cmd == 0x01:

        if len(payload) != 0:
            return build_message(cmd | 0x80, b'\x03')

        return build_message(cmd | 0x80, b'\x00')

    elif cmd == 0x02:

        if len(payload) != 1:
            return build_message(cmd | 0x80, b'\x03')

        sensor = payload[0]

        if sensor not in sensors:
            return build_message(cmd | 0x80, b'\x04')

        data = struct.pack(">BBh", 0, sensor, sensors[sensor])

        return build_message(cmd | 0x80, data)

    elif cmd == 0x03:

        if len(payload) != 5:
            return build_message(cmd | 0x80, b'\x03')

        sensor, lower, upper = struct.unpack(">Bhh", payload)

        if sensor not in sensors:
            return build_message(cmd | 0x80, b'\x04')

        if lower > upper:
            return build_message(cmd | 0x80, b'\x03')

        limits = {}

        if os.path.exists(LIMITS_FILE):
            with open(LIMITS_FILE, "r") as file:
                limits = json.load(file)

        limits[str(sensor)] = [lower, upper]

        with open(LIMITS_FILE, "w") as file:
            json.dump(limits, file)

        return build_message(cmd | 0x80, b'\x00')

    else:
        return build_message(cmd | 0x80, b'\x01')
