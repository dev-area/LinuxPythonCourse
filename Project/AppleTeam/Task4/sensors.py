# Sensors of the server.
# There are no real sensors in the VM, so the values are made from the clock
# (a slow sine wave). This way all the apps see the same value at the same time.
# Sensor 0 uses the real CPU temperature if the machine has one.

import math
import time

# id: (name, unit, base value, amplitude, period in seconds)
SENSORS = {
    0: ("temperature", "0.1 C", 250, 30, 60),
    1: ("humidity", "%", 50, 20, 90),
    2: ("pressure", "hPa", 1013, 10, 120),
}

# default limits (lower, upper)
DEFAULT_LIMITS = {
    0: (-400, 1000),
    1: (0, 100),
    2: (900, 1100),
}

THERMAL_FILE = "/sys/class/thermal/thermal_zone0/temp"


def sensor_exists(sensor_id):
    return sensor_id in SENSORS


def read_real_temperature():
    # returns tenths of a degree, or None
    try:
        with open(THERMAL_FILE) as f:
            milli = int(f.read().strip())
        return milli // 100
    except Exception:
        return None


def read_sensor(sensor_id):
    if sensor_id == 0:
        real = read_real_temperature()
        if real is not None:
            return real

    name, unit, base, amp, period = SENSORS[sensor_id]
    value = base + amp * math.sin(2 * math.pi * time.time() / period)
    return int(round(value))
