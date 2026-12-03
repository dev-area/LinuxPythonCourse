# Task 4 - handling of all the binary protocol messages.
# The same code is used by the TCP server and by the serial server.

import os
import struct
import sys
import threading
import time

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "task3_protocol"))

import protocol
import sensors
import state


def handle_alive(payload):
    if len(payload) != 0:
        return protocol.STATUS_BAD_PAYLOAD, b""
    return protocol.STATUS_OK, b""


def handle_get_sensor(payload):
    if len(payload) != 1:
        return protocol.STATUS_BAD_PAYLOAD, b""
    sensor_id = payload[0]
    if not sensors.sensor_exists(sensor_id):
        return protocol.STATUS_NO_SENSOR, b""

    value = sensors.read_sensor(sensor_id)
    state.check_sensor(sensor_id, value)
    return protocol.STATUS_OK, struct.pack(">Bh", sensor_id, value)


def handle_set_limits(payload):
    if len(payload) != 5:
        return protocol.STATUS_BAD_PAYLOAD, b""
    sensor_id, lower, upper = struct.unpack(">Bhh", payload)
    if not sensors.sensor_exists(sensor_id):
        return protocol.STATUS_NO_SENSOR, b""
    if lower > upper:
        return protocol.STATUS_BAD_PAYLOAD, b""

    state.set_limits(sensor_id, lower, upper)
    state.check_sensor(sensor_id, sensors.read_sensor(sensor_id))
    return protocol.STATUS_OK, b""


HANDLERS = {
    protocol.CMD_ALIVE: handle_alive,
    protocol.CMD_GET_SENSOR: handle_get_sensor,
    protocol.CMD_SET_LIMITS: handle_set_limits,
}


def handle_message(raw):
    # gets a raw request, returns the raw response
    try:
        cmd, payload = protocol.parse_message(raw)
    except protocol.CrcError as e:
        return protocol.build_response(e.cmd & 0x7F, protocol.STATUS_BAD_CRC)
    except protocol.ProtocolError:
        cmd = raw[2] if len(raw) > 2 else 0
        return protocol.build_response(cmd & 0x7F, protocol.STATUS_BAD_PAYLOAD)

    if cmd not in HANDLERS:
        return protocol.build_response(cmd & 0x7F, protocol.STATUS_UNKNOWN_CMD)

    try:
        status, data = HANDLERS[cmd](payload)
    except Exception as e:
        print("internal error:", e)
        status, data = protocol.STATUS_INTERNAL_ERROR, b""

    name = protocol.COMMAND_NAMES[cmd]
    print("%s -> %s" % (name, protocol.STATUS_NAMES[status]))
    return protocol.build_response(cmd, status, data)


def alert_checker(interval=1):
    # checks all the sensors in the background, so alerts are created
    # even when no client asks for the value
    while True:
        for sensor_id in sensors.SENSORS:
            try:
                state.check_sensor(sensor_id, sensors.read_sensor(sensor_id))
            except Exception as e:
                print("checker error:", e)
        time.sleep(interval)


def start_alert_checker():
    t = threading.Thread(target=alert_checker, daemon=True)
    t.start()
