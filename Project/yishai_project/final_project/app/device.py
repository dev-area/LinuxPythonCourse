"""The sensors, the limits/alerts and the handler for the 3 commands.
The 3 servers are separate processes, so limits and alerts live in a small
JSON file (locked while we use it)."""
import fcntl
import json
import math
import os
import struct
import time

import protocol as P

STATE_FILE = "/tmp/fp_state.json"
SENSORS = {1: "temperature", 2: "rtc", 3: "memory", 4: "cpu", 5: "storage"}
DEFAULT_LIMITS = {1: (-400, 850), 2: (0, 2359), 3: (0, 100), 4: (0, 1000), 5: (0, 100)}


def read_sensor(sensor):
    """Current value of a sensor (int16)."""
    if sensor == 1:                      # temperature, 0.1 C (simulated: QEMU has no sensor)
        return 250 + int(50 * math.sin(time.time() / 30))
    if sensor == 2:                      # time as HHMM
        now = time.localtime()
        return now.tm_hour * 100 + now.tm_min
    if sensor == 3:                      # memory used, %
        info = {}
        with open("/proc/meminfo") as f:
            for line in f:
                name, rest = line.split(":")
                info[name] = int(rest.split()[0])
        return 100 * (info["MemTotal"] - info["MemAvailable"]) // info["MemTotal"]
    if sensor == 4:                      # cpu load (1 min) x100
        with open("/proc/loadavg") as f:
            return int(float(f.read().split()[0]) * 100)
    if sensor == 5:                      # disk used, %
        st = os.statvfs("/")
        return 100 * (st.f_blocks - st.f_bavail) // st.f_blocks


def use_state(change):
    """Load the state, call change(state), save it. Returns what change returns."""
    with open(STATE_FILE + ".lock", "a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            with open(STATE_FILE) as f:
                state = json.load(f)
        except (OSError, ValueError):
            state = {"limits": {str(s): list(v) for s, v in DEFAULT_LIMITS.items()},
                     "alerts": [], "next_id": 1}
        result = change(state)
        with open(STATE_FILE, "w") as f:
            json.dump(state, f)
        return result


def get_value(sensor):
    """Read a sensor; if it is outside its limits, save an alert."""
    value = read_sensor(sensor)

    def check(state):
        lower, upper = state["limits"][str(sensor)]
        if lower <= value <= upper:
            return
        state["alerts"].append({"id": state["next_id"], "time": int(time.time()),
                                "sensor": sensor, "name": SENSORS[sensor],
                                "value": value, "lower": lower, "upper": upper})
        state["next_id"] += 1
        del state["alerts"][:-200]       # keep the last 200
    use_state(check)
    return value


def set_limits(sensor, lower, upper):
    use_state(lambda state: state["limits"].update({str(sensor): [lower, upper]}))


def get_limits(sensor):
    return use_state(lambda state: state["limits"][str(sensor)])


def get_alerts(since=0):
    """Alerts with id > since, and the id of the last alert."""
    return use_state(lambda state: ([a for a in state["alerts"] if a["id"] > since],
                                    state["next_id"] - 1))


def handle_request(cmd, payload, crc_ok):
    """Take one request frame, return the reply frame (bytes)."""
    def reply(status, extra=b""):
        return P.build_frame(cmd | 0x80, bytes([status]) + extra)

    if not crc_ok:
        return reply(P.BAD_CRC)
    try:
        if cmd == P.ALIVE:
            return reply(P.OK if len(payload) == 0 else P.BAD_PAYLOAD)
        if cmd == P.GET_SENSOR:
            if len(payload) != 1:
                return reply(P.BAD_PAYLOAD)
            sensor = payload[0]
            if sensor not in SENSORS:
                return reply(P.NO_SENSOR)
            return reply(P.OK, struct.pack(">Bh", sensor, get_value(sensor)))
        if cmd == P.SET_LIMITS:
            if len(payload) != 5:
                return reply(P.BAD_PAYLOAD)
            sensor, lower, upper = struct.unpack(">Bhh", payload)
            if sensor not in SENSORS:
                return reply(P.NO_SENSOR)
            if lower > upper:
                return reply(P.BAD_PAYLOAD)
            set_limits(sensor, lower, upper)
            return reply(P.OK)
        return reply(P.UNKNOWN_CMD)
    except Exception as error:
        print("internal error:", error, flush=True)
        return reply(P.INTERNAL)
