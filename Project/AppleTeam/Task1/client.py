# Task 1.4 - minimal client
# Every X seconds it calls one function on the server (GET /alive on the Monitor channel).
# usage: python3 client.py [seconds]

import sys
import time
import requests

SERVER = "http://127.0.0.1:5001"
INTERVAL = 5

if len(sys.argv) > 1:
    INTERVAL = int(sys.argv[1])

while True:
    try:
        r = requests.get(SERVER + "/alive", timeout=3)
        print(time.strftime("%H:%M:%S"), r.status_code, r.json())
    except Exception as e:
        print(time.strftime("%H:%M:%S"), "server not responding:", e)
    time.sleep(INTERVAL)
