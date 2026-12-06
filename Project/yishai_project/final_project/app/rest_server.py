"""REST server (Flask), GET only (port 5001)."""
import sys
import time

from flask import Flask, jsonify, request

import device

app = Flask(__name__)
start_time = time.time()


@app.before_request
def only_get():
    if request.method != "GET":
        reply = jsonify(error="method not allowed")
        reply.status_code = 405
        reply.headers["Allow"] = "GET"
        return reply


def sensor_json(sensor):
    value = device.get_value(sensor)
    lower, upper = device.get_limits(sensor)
    return jsonify(sensor=sensor, name=device.SENSORS[sensor],
                   value=value, lower=lower, upper=upper)


@app.get("/alive")
def alive():
    return jsonify(alive=True, uptime_s=int(time.time() - start_time))


@app.get("/temperature")
def temperature():
    return sensor_json(1)


@app.get("/rtc")
def rtc():
    return sensor_json(2)


@app.get("/memory")
def memory():
    return sensor_json(3)


@app.get("/cpu")
def cpu():
    return sensor_json(4)


@app.get("/storage")
def storage():
    return sensor_json(5)


@app.get("/alerts")
def alerts():
    try:
        since = int(request.args.get("since", "0"))
    except ValueError:
        return jsonify(error="since must be a number"), 400
    found, last_id = device.get_alerts(since)
    return jsonify(last_id=last_id, count=len(found), alerts=found)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5001
    app.run(host="0.0.0.0", port=port, threaded=True)
