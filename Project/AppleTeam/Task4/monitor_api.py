# Task 4 - Monitor channel (Flask, port 5001)
# Read only - GET requests only, nothing here changes the server state.
# Any other method returns 405.

import datetime
import shutil
import time

from flask import Flask, jsonify, request

import sensors
import state

app = Flask(__name__)


@app.before_request
def only_get():
    # Flask also allows HEAD and OPTIONS by default, so block them here
    if request.method != "GET":
        return jsonify({"error": "Method Not Allowed"}), 405


def read_meminfo(key):
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith(key + ":"):
                return int(line.split()[1])
    return None


def read_cpu_times():
    with open("/proc/stat") as f:
        parts = f.readline().split()[1:]
    numbers = [int(x) for x in parts]
    idle = numbers[3] + numbers[4]  # idle + iowait
    return idle, sum(numbers)


@app.route("/alive", methods=["GET"])
def alive():
    return jsonify({"status": "alive"})


@app.route("/temperature", methods=["GET"])
def temperature():
    value = sensors.read_sensor(0)  # tenths of a degree
    return jsonify({"celsius": value / 10.0})


@app.route("/rtc", methods=["GET"])
def rtc():
    now = int(time.time())
    iso = datetime.datetime.fromtimestamp(now).isoformat()
    return jsonify({"unix": now, "iso": iso})


@app.route("/memory", methods=["GET"])
def memory():
    return jsonify({"free_kb": read_meminfo("MemFree")})


@app.route("/cpu", methods=["GET"])
def cpu():
    idle1, total1 = read_cpu_times()
    time.sleep(0.2)
    idle2, total2 = read_cpu_times()
    total = total2 - total1
    if total == 0:
        usage = 0.0
    else:
        usage = 100.0 * (total - (idle2 - idle1)) / total
    return jsonify({"usage_percent": round(usage, 1)})


@app.route("/storage", methods=["GET"])
def storage():
    return jsonify({"free_bytes": shutil.disk_usage("/").free})


@app.route("/alerts", methods=["GET"])
def alerts():
    since = request.args.get("since", "0")
    try:
        since = int(since)
    except ValueError:
        return jsonify({"error": "since must be a number"}), 400
    return jsonify({"alerts": state.get_alerts(since)})


@app.errorhandler(405)
def method_not_allowed(e):
    return jsonify({"error": "Method Not Allowed"}), 405


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not Found"}), 404


@app.errorhandler(500)
def server_error(e):
    return jsonify({"error": "Internal Server Error"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
