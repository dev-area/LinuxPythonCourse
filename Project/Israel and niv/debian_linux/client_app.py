"""client_app.py - Debian client for the board.

Usage:
  python3 client_app.py [seconds]     run forever, one round every N seconds (default 5)
  python3 client_app.py --selftest    run every command once on every channel and exit
"""
import json
import os
import socket
import struct
import sys
import time
import urllib.error
import urllib.request

from protocol import *

BOARD = os.environ.get("BOARD", "192.168.0.2")
CONTROL = (BOARD, 5000)
SERIAL = ("127.0.0.1", 5002)          # QEMU exposes the board UART here
MONITOR = f"http://{BOARD}:5001"

STATUS_NAMES = {0: "OK", 1: "UNKNOWN_CMD", 2: "BAD_CRC", 3: "BAD_PAYLOAD",
                4: "NO_SENSOR", 5: "INTERNAL"}


class Channel:
    """One binary-protocol connection (Control or Serial). Both are TCP on the Debian side."""

    def __init__(self, addr):
        self.sock = socket.create_connection(addr, timeout=3)
        self.read = sock_reader(self.sock)

    def send_raw(self, frame):
        """Send any bytes and return (cmd, status, data) of the reply."""
        self.sock.sendall(frame)
        cmd, payload = read_frame(self.read)
        return cmd, payload[0], payload[1:]

    def request(self, cmd, payload=b""):
        rcmd, status, data = self.send_raw(build_frame(cmd, payload))
        if rcmd != cmd | REPLY_FLAG:
            raise FrameError(f"reply CMD 0x{rcmd:02x}, expected 0x{cmd | REPLY_FLAG:02x}")
        return status, data

    def alive(self):
        status, _ = self.request(CMD_ALIVE)
        return status

    def get_sensor(self, sid):
        status, data = self.request(CMD_GET_SENSOR, bytes([sid]))
        if status != STATUS_OK:
            return status, None
        _, value = struct.unpack(">Bh", data)
        return status, value

    def set_limits(self, sid, low, high):
        status, _ = self.request(CMD_SET_LIMITS, struct.pack(">Bhh", sid, low, high))
        return status

    def close(self):
        self.sock.close()


def http_get(path, method="GET"):
    """Return (http_code, json_body)."""
    req = urllib.request.Request(MONITOR + path, method=method)
    try:
        with urllib.request.urlopen(req, timeout=3) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:            # 4xx / 5xx still have a JSON body
        return e.code, json.loads(e.read())


# ---------- normal mode ----------
def run_loop(interval):
    last_alert = 0
    round_no = 0
    while True:
        round_no += 1
        print(f"Round {round_no} ({time.strftime('%H:%M:%S')})")
        for name, addr in (("Control", CONTROL), ("Serial", SERIAL)):
            try:
                ch = Channel(addr)
                status, value = ch.get_sensor(0)
                print(f"  {name:8} alive={STATUS_NAMES[ch.alive()]}  sensor0={value}")
                ch.close()
            except (OSError, FrameError) as e:
                print(f"  {name:8} FAIL {e}")
        try:
            _, temp = http_get("/temperature")
            _, al = http_get(f"/alerts?since={last_alert}")
            for a in al["alerts"]:
                print(f"  ALERT #{a['id']}: sensor {a['sensor']} {a['kind']} value={a['value']}")
                last_alert = a["id"]
            print(f"  Monitor  temperature={temp['celsius']}C")
        except OSError as e:
            print(f"  Monitor  FAIL {e}")
        time.sleep(interval)


# ---------- self test ----------
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")


def selftest_binary(name, addr):
    print(f"{name} channel {addr[0]}:{addr[1]}")
    try:
        ch = Channel(addr)
    except OSError as e:
        check("connect", False, str(e))
        return

    bad = bytearray(build_frame(CMD_ALIVE))
    bad[-1] ^= 0xFF                                # break the CRC

    tests = [
        ("Alive", lambda: ch.alive() == STATUS_OK),
        ("Get sensor 0", lambda: ch.get_sensor(0)[0] == STATUS_OK),
        ("Get sensor 99 -> NO_SENSOR", lambda: ch.get_sensor(99)[0] == STATUS_NO_SENSOR),
        ("Set limits sensor 1", lambda: ch.set_limits(1, 0, 1000) == STATUS_OK),
        ("Set limits low > high -> BAD_PAYLOAD", lambda: ch.set_limits(1, 50, 10) == STATUS_BAD_PAYLOAD),
        ("Set limits sensor 99 -> NO_SENSOR", lambda: ch.set_limits(99, 0, 1) == STATUS_NO_SENSOR),
        ("Unknown CMD 0x7F -> UNKNOWN_CMD", lambda: ch.request(0x7F)[0] == STATUS_UNKNOWN_CMD),
        ("Get sensor, empty payload -> BAD_PAYLOAD",
         lambda: ch.request(CMD_GET_SENSOR, b"")[0] == STATUS_BAD_PAYLOAD),
        ("Corrupted CRC -> BAD_CRC", lambda: ch.send_raw(bytes(bad))[1] == STATUS_BAD_CRC),
    ]
    for test_name, test in tests:
        try:
            check(test_name, test())
        except (OSError, FrameError, TypeError) as e:   # timeout, closed socket, no reply
            check(test_name, False, str(e))
    ch.close()


def selftest_monitor():
    print(f"Monitor channel {MONITOR}")
    for path, key in (("/alive", "status"), ("/temperature", "celsius"), ("/rtc", "unix"),
                      ("/memory", "free_kb"), ("/cpu", "usage_percent"),
                      ("/storage", "free_bytes"), ("/alerts?since=0", "alerts")):
        try:
            code, body = http_get(path)
            check(f"GET {path}", code == 200 and key in body, json.dumps(body)[:60])
        except OSError as e:
            check(f"GET {path}", False, str(e))
    code, _ = http_get("/alive", method="POST")
    check("POST /alive -> 405", code == 405)


def selftest():
    selftest_binary("Control", CONTROL)
    selftest_binary("Serial", SERIAL)
    selftest_monitor()
    passed = sum(results)
    print(f"\n{passed}/{len(results)} passed")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        selftest()
    else:
        run_loop(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
