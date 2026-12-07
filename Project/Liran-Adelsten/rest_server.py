import os
import sys
import time

sys.path.append("/work/pylibs")

from flask import Flask, request
from protocol import load_data, read_sensor

app = Flask("monitor")


@app.route("/alive")
def alive():
    return {"status": "alive"}


@app.route("/temperature")
def temperature():
    return {"celsius": read_sensor(0) / 10}


@app.route("/rtc")
def rtc():
    return {"unix": int(time.time()), "iso": time.strftime("%Y-%m-%dT%H:%M:%S")}


@app.route("/memory")
def memory():
    with open("/proc/meminfo") as meminfo:
        for line in meminfo:
            if line.startswith("MemFree:"):
                return {"free_kb": int(line.split()[1])}


@app.route("/cpu")
def cpu():
    with open("/proc/stat") as stat:
        numbers = stat.readline().split()[1:]
    total = 0
    for number in numbers:
        total = total + int(number)
    idle = int(numbers[3])
    return {"usage_percent": round(100 - idle * 100 / total, 1)}


@app.route("/storage")
def storage():
    os.system("df -P -k / > /tmp/df.txt")
    with open("/tmp/df.txt") as df_file:
        free_kb = int(df_file.readlines()[-1].split()[3])
    return {"free_bytes": free_kb * 1024}


@app.route("/alerts")
def alerts():
    since = request.args.get("since", 0, type=int)
    new_alerts = []
    for alert in load_data()["alerts"]:
        if alert["id"] > since:
            new_alerts.append(alert)
    return {"alerts": new_alerts}


app.run("0.0.0.0", 5001)
