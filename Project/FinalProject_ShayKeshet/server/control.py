"""Implement all three binary commands for both control channels."""
import struct
from common.protocol import (build_message, ALIVE, GET_SENSOR, SET_LIMITS, OK,
                      UNKNOWN_CMD, BAD_CRC, BAD_PAYLOAD, NO_SENSOR, INTERNAL_ERROR)
from server import sensors


def handle_message(cmd, payload, valid):
    status, data = OK, b''
    try:
        if not valid:
            status = BAD_CRC
        elif cmd == ALIVE:
            if payload:
                status = BAD_PAYLOAD
        elif cmd == GET_SENSOR:
            if len(payload) != 1:
                status = BAD_PAYLOAD
            else:
                sensor = payload[0]
                value = sensors.get_sensor(sensor)
                if value is None:
                    status = NO_SENSOR
                else:
                    data = struct.pack('>Bh', sensor, value)
        elif cmd == SET_LIMITS:
            if len(payload) != 5:
                status = BAD_PAYLOAD
            else:
                sensor, lower, upper = struct.unpack('>Bhh', payload)
                if lower > upper:
                    status = BAD_PAYLOAD
                elif not sensors.set_limits(sensor, lower, upper):
                    status = NO_SENSOR
        else:
            status = UNKNOWN_CMD
    except Exception as exc:
        print('Control error:', exc, flush=True)
        status, data = INTERNAL_ERROR, b''
    return build_message(cmd | 0x80, bytes([status]) + data)
