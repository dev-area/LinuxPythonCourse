# Shared state between the apps (limits + alerts).
# The three apps are different processes, so the state is saved in a JSON file.
# A lock file makes sure only one process changes it at a time.

import fcntl
import json
import os
import time

import sensors

STATE_FILE = "/tmp/project_state.json"
LOCK_FILE = "/tmp/project_state.lock"
MAX_ALERTS = 500


def empty_state():
    limits = {}
    status = {}
    for sid in sensors.DEFAULT_LIMITS:
        limits[str(sid)] = list(sensors.DEFAULT_LIMITS[sid])
        status[str(sid)] = "OK"
    return {"limits": limits, "status": status, "alerts": [], "next_id": 1}


def _load():
    if not os.path.exists(STATE_FILE):
        return empty_state()
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except Exception:
        return empty_state()


def _save(state):
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f)
    os.replace(tmp, STATE_FILE)


class Lock:
    def __enter__(self):
        self.f = open(LOCK_FILE, "w")
        fcntl.flock(self.f, fcntl.LOCK_EX)
        return self

    def __exit__(self, *args):
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


def read_state():
    with Lock():
        return _load()


def set_limits(sensor_id, lower, upper):
    with Lock():
        state = _load()
        state["limits"][str(sensor_id)] = [lower, upper]
        _save(state)


def get_limits(sensor_id):
    state = read_state()
    return state["limits"][str(sensor_id)]


def check_sensor(sensor_id, value):
    # adds an alert when a sensor goes out of its limits
    # (only once, when it changes from OK to HIGH/LOW)
    with Lock():
        state = _load()
        lower, upper = state["limits"][str(sensor_id)]
        if value > upper:
            kind = "HIGH"
        elif value < lower:
            kind = "LOW"
        else:
            kind = "OK"

        old = state["status"].get(str(sensor_id), "OK")
        state["status"][str(sensor_id)] = kind

        if kind != "OK" and kind != old:
            alert = {
                "id": state["next_id"],
                "sensor": sensor_id,
                "kind": kind,
                "value": value,
                "time": int(time.time()),
            }
            state["alerts"].append(alert)
            state["next_id"] += 1
            state["alerts"] = state["alerts"][-MAX_ALERTS:]

        _save(state)


def get_alerts(since):
    state = read_state()
    result = []
    for alert in state["alerts"]:
        if alert["id"] > since:
            result.append(alert)
    return result
