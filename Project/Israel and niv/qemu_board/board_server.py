"""board_server.py - the full board application, runs inside QEMU.

One process, four threads that share the same sensors, limits and alerts:
  Control  : TCP 5000, binary protocol
  Serial   : /dev/ttyAMA0, same binary protocol (backup channel)
  Monitor  : Flask on 5001, GET only, JSON
  Sensors  : updates the sensor values every second and raises alerts
"""
import os
import random
import socket
import struct
import threading
import time

import serial
from flask import Flask, jsonify, request

from protocol import *

TCP_PORT = 5000
HTTP_PORT = 5001
SERIAL_PORT = os.environ.get("BOARD_TTY", "/dev/ttyAMA0")

# ---------- shared state (protected by lock) ----------
lock = threading.Lock()
sensors = {0: 250, 1: 500}                       # sensor id -> value (int16); 0 = temperature x10
limits = {0: (-400, 800), 1: (0, 1000)}          # sensor id -> (lower, upper)
alerts = []                                      # list of dicts
next_alert_id = 1


def sensors_loop():
    """Simulate the sensors: small random change every second, check the limits."""
    global next_alert_id
    while True:
        with lock:
            for sid in sensors:
                sensors[sid] += random.randint(-5, 5)
                value = sensors[sid]
                low, high = limits[sid]
                kind = "HIGH" if value > high else "LOW" if value < low else None
                if kind:
                    alerts.append({"id": next_alert_id, "sensor": sid, "kind": kind,
                                   "value": value, "time": int(time.time())})
                    next_alert_id += 1
            del alerts[:-100]                    # keep the last 100 alerts
        time.sleep(1)


# ---------- binary protocol (Control + Serial) ----------
def reply(cmd, status, data=b""):
    return build_frame(cmd | REPLY_FLAG, bytes([status]) + data)


def handle(raw):
    """Get one raw frame, return the reply frame."""
    cmd = raw[2]
    try:
        cmd, payload = parse_frame(raw)
    except FrameError:
        return reply(cmd, STATUS_BAD_CRC)

    try:
        if cmd == CMD_ALIVE:
            if payload:
                return reply(cmd, STATUS_BAD_PAYLOAD)
            return reply(cmd, STATUS_OK)

        if cmd == CMD_GET_SENSOR:
            if len(payload) != 1:
                return reply(cmd, STATUS_BAD_PAYLOAD)
            sid = payload[0]
            with lock:
                if sid not in sensors:
                    return reply(cmd, STATUS_NO_SENSOR)
                value = sensors[sid]
            return reply(cmd, STATUS_OK, struct.pack(">Bh", sid, value))

        if cmd == CMD_SET_LIMITS:
            if len(payload) != 5:
                return reply(cmd, STATUS_BAD_PAYLOAD)
            sid, low, high = struct.unpack(">Bhh", payload)
            if low > high:
                return reply(cmd, STATUS_BAD_PAYLOAD)
            with lock:
                if sid not in sensors:
                    return reply(cmd, STATUS_NO_SENSOR)
                limits[sid] = (low, high)
            return reply(cmd, STATUS_OK)

        return reply(cmd, STATUS_UNKNOWN_CMD)
    except Exception as e:                       # never let one bad message kill the server
        print("Internal error:", e)
        return reply(cmd, STATUS_INTERNAL)


def tcp_loop():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", TCP_PORT))
    server.listen()
    print(f"Control: TCP {TCP_PORT}")
    while True:
        conn, addr = server.accept()
        read = sock_reader(conn)
        while True:
            raw = read_raw_frame(read)
            if raw is None:                      # client closed
                break
            conn.sendall(handle(raw))
        conn.close()


def serial_loop():
    try:
        ser = serial.Serial(SERIAL_PORT, 9600, timeout=1)
    except serial.SerialException as e:
        print("Serial channel disabled:", e)
        return
    print(f"Serial: {SERIAL_PORT}")
    read = serial_reader(ser)
    while True:
        raw = read_raw_frame(read)
        if raw:
            ser.write(handle(raw))


# ---------- Monitor (Flask, GET only) ----------
app = Flask(__name__)
_cpu_prev = None


@app.get("/alive")
def alive():
    return jsonify(status="alive")


@app.get("/temperature")
def temperature():
    with lock:
        return jsonify(celsius=sensors[0] / 10)


@app.get("/rtc")
def rtc():
    now = int(time.time())
    return jsonify(unix=now, iso=time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(now)))


@app.get("/memory")
def memory():
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable:"):
                return jsonify(free_kb=int(line.split()[1]))
    return jsonify(error="MemAvailable not found"), 500


@app.get("/cpu")
def cpu():
    """CPU usage since the previous call, from /proc/stat."""
    global _cpu_prev
    with open("/proc/stat") as f:
        fields = [int(x) for x in f.readline().split()[1:]]
    idle, total = fields[3] + fields[4], sum(fields)
    usage = 0.0
    if _cpu_prev:
        d_idle, d_total = idle - _cpu_prev[0], total - _cpu_prev[1]
        usage = round(100 * (1 - d_idle / d_total), 1) if d_total else 0.0
    _cpu_prev = (idle, total)
    return jsonify(usage_percent=usage)


@app.get("/storage")
def storage():
    st = os.statvfs("/")
    return jsonify(free_bytes=st.f_bavail * st.f_frsize)


@app.get("/alerts")
def get_alerts():
    since = request.args.get("since", default=0, type=int)
    with lock:
        return jsonify(alerts=[a for a in alerts if a["id"] > since])


@app.errorhandler(404)
@app.errorhandler(405)
def json_error(e):
    return jsonify(error=e.name), e.code


if __name__ == "__main__":
    for target in (sensors_loop, tcp_loop, serial_loop):
        threading.Thread(target=target, daemon=True).start()
    print(f"Monitor: HTTP {HTTP_PORT}")
    app.run(host="0.0.0.0", port=HTTP_PORT)
