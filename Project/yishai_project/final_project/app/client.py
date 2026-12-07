"""Client. Every X seconds it talks to the 3 channels (TCP, serial, REST).
    python3 app/client.py --interval 5
    python3 app/client.py --self-test
"""
import argparse
import json
import socket
import struct
import time
import urllib.error
import urllib.request

import protocol as P

SENSORS = {1: "temperature", 2: "rtc", 3: "memory", 4: "cpu", 5: "storage"}


class Channel:
    """Binary protocol over a TCP socket.
    Port 5000 = the TCP server, port 5002 = QEMU's serial port (UART1)."""

    def __init__(self, name, host, port, timeout):
        self.name, self.host, self.port, self.timeout = name, host, port, timeout
        self.sock = None
        self.buf = bytearray()
        self.frames = []

    def send(self, data):
        if self.sock is None:
            self.sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
        self.sock.sendall(data)

    def receive(self):
        """Wait for one reply frame: (cmd, payload, crc_ok)."""
        while not self.frames:
            data = self.sock.recv(4096)
            if not data:
                raise ConnectionError("connection closed")
            self.buf += data
            self.frames += P.extract_frames(self.buf)
        return self.frames.pop(0)

    def ask(self, data):
        self.send(data)
        return self.receive()

    def close(self):
        if self.sock:
            self.sock.close()
        self.sock = None
        self.buf = bytearray()
        self.frames = []


def http(host, port, path, method="GET"):
    """Returns (status code, json dict or None)."""
    data = b"" if method in ("POST", "PUT", "PATCH") else None
    req = urllib.request.Request("http://%s:%d%s" % (host, port, path), data=data, method=method)
    try:
        answer = urllib.request.urlopen(req, timeout=20)
    except urllib.error.HTTPError as error:
        answer = error
    body = answer.read()
    try:
        return answer.status, json.loads(body)
    except ValueError:
        return answer.status, None


# ---------------------------------------------------------------- polling loop
def poll_binary(ch):
    cmd, payload, crc_ok = ch.ask(P.build_frame(P.ALIVE))
    text = "alive=%s" % P.STATUS_NAMES[payload[0]]
    for sensor, name in SENSORS.items():
        cmd, payload, crc_ok = ch.ask(P.get_frame(sensor))
        if payload[0] == P.OK:
            value = struct.unpack(">Bh", payload[1:])[1]
        else:
            value = P.STATUS_NAMES[payload[0]]
        text += " %s=%s" % (name, value)
    return text


def poll_rest(host, port):
    text = ""
    for name in ["alive", "temperature", "rtc", "memory", "cpu", "storage"]:
        code, data = http(host, port, "/" + name)
        text += " %s=%s" % (name, data.get("value", data.get("alive")) if code == 200 else code)
    code, data = http(host, port, "/alerts")
    return text + " alerts=%d" % data["count"]


def poll_once(channels, host, rest_port):
    now = time.strftime("%H:%M:%S")
    for ch in channels:
        try:
            print(now, "[%-6s]" % ch.name, poll_binary(ch), flush=True)
        except (OSError, ValueError, IndexError) as error:
            print(now, "[%-6s] ERROR %s" % (ch.name, error), flush=True)
            ch.close()
    try:
        print(now, "[rest  ]", poll_rest(host, rest_port), flush=True)
    except (OSError, ValueError, TypeError) as error:
        print(now, "[rest  ] ERROR", error, flush=True)


# ------------------------------------------------------------------- self-test
passed = failed = 0


def test(name, func):
    """Run func(); it should raise AssertionError (or a socket error) when it fails."""
    global passed, failed
    try:
        func()
        passed += 1
        print("  PASS", name, flush=True)
    except Exception as error:
        failed += 1
        print("  FAIL", name, "->", type(error).__name__, error, flush=True)


def binary_tests(ch):
    def expect(frame, reply_cmd, status):
        cmd, payload, crc_ok = ch.ask(frame)
        assert crc_ok, "reply has a bad CRC"
        assert cmd == reply_cmd, "reply cmd 0x%02x, wanted 0x%02x" % (cmd, reply_cmd)
        assert payload[:1] == bytes([status]), "status %s, wanted %d" % (payload[:1].hex(), status)
        return payload

    def get_sensor(sensor):
        payload = expect(P.get_frame(sensor), 0x82, P.OK)
        assert len(payload) == 4 and payload[1] == sensor, "bad GET reply"

    def split_frame():
        frame = P.get_frame(2)
        ch.send(frame[:3])
        time.sleep(0.3)
        ch.send(frame[3:])
        cmd, payload, crc_ok = ch.receive()
        assert crc_ok and cmd == 0x82 and payload[0] == P.OK

    def two_frames():
        ch.send(P.build_frame(P.ALIVE) + P.get_frame(3))
        first, second = ch.receive(), ch.receive()
        assert (first[0], second[0]) == (0x81, 0x82)

    def garbage_first():
        ch.send(b"\x00\x13\xAA\x01junk" + P.build_frame(P.ALIVE))
        cmd, payload, crc_ok = ch.receive()
        assert cmd == 0x81 and payload[0] == P.OK

    # (name, frame, expected reply cmd, expected status)
    cases = [
        ("alive", P.build_frame(1), 0x81, P.OK),
        ("alive with payload -> BAD_PAYLOAD", P.build_frame(1, b"\x00"), 0x81, P.BAD_PAYLOAD),
        ("get unknown sensor 0 -> NO_SENSOR", P.get_frame(0), 0x82, P.NO_SENSOR),
        ("get unknown sensor 99 -> NO_SENSOR", P.get_frame(99), 0x82, P.NO_SENSOR),
        ("get empty payload -> BAD_PAYLOAD", P.build_frame(2, b""), 0x82, P.BAD_PAYLOAD),
        ("get long payload -> BAD_PAYLOAD", P.build_frame(2, b"\x01\x02"), 0x82, P.BAD_PAYLOAD),
        ("set limits", P.set_frame(1, -400, 850), 0x83, P.OK),
        ("set negative limits", P.set_frame(1, -1000, -5), 0x83, P.OK),
        ("set limits back", P.set_frame(1, -400, 850), 0x83, P.OK),
        ("set unknown sensor -> NO_SENSOR", P.set_frame(77, 0, 10), 0x83, P.NO_SENSOR),
        ("set lower > upper -> BAD_PAYLOAD", P.set_frame(1, 10, 0), 0x83, P.BAD_PAYLOAD),
        ("set short payload -> BAD_PAYLOAD", P.build_frame(3, b"\x01\x00\x00"), 0x83, P.BAD_PAYLOAD),
        ("set long payload -> BAD_PAYLOAD", P.build_frame(3, b"\x01" + bytes(5)), 0x83, P.BAD_PAYLOAD),
        ("unknown cmd 0x7f -> UNKNOWN_CMD", P.build_frame(0x7F, b"\x01"), 0xFF, P.UNKNOWN_CMD),
        ("unknown cmd 0x00 -> UNKNOWN_CMD", P.build_frame(0x00), 0x80, P.UNKNOWN_CMD),
        ("alive bad CRC -> BAD_CRC", P.build_frame(1, b"", bad_crc=True), 0x81, P.BAD_CRC),
        ("get bad CRC -> BAD_CRC", P.build_frame(2, b"\x01", bad_crc=True), 0x82, P.BAD_CRC),
        ("set bad CRC -> BAD_CRC", P.build_frame(3, bytes(5), bad_crc=True), 0x83, P.BAD_CRC),
    ]
    for name, frame, reply_cmd, status in cases:
        test("%s: %s" % (ch.name, name), lambda f=frame, c=reply_cmd, s=status: expect(f, c, s))
    for sensor, name in SENSORS.items():
        test("%s: get %s" % (ch.name, name), lambda s=sensor: get_sensor(s))
    test(ch.name + ": frame sent in 2 parts", split_frame)
    test(ch.name + ": 2 frames in one write", two_frames)
    test(ch.name + ": junk before a frame", garbage_first)
    test(ch.name + ": still alive at the end", lambda: expect(P.build_frame(1), 0x81, P.OK))


def rest_tests(host, port):
    def expect_code(method, path, want):
        code, data = http(host, port, path, method)
        assert code == want, "HTTP %d, wanted %d" % (code, want)

    def sensor_json(path, sensor):
        code, data = http(host, port, path)
        assert code == 200 and data["sensor"] == sensor and isinstance(data["value"], int)

    test("rest: GET /alive", lambda: expect_code("GET", "/alive", 200))
    for sensor, name in SENSORS.items():
        test("rest: GET /" + name, lambda s=sensor, n=name: sensor_json("/" + n, s))
    test("rest: GET /alerts", lambda: expect_code("GET", "/alerts", 200))
    test("rest: GET /alerts?since=999999", lambda: expect_code("GET", "/alerts?since=999999", 200))
    test("rest: GET /alerts?since=abc -> 400", lambda: expect_code("GET", "/alerts?since=abc", 400))
    test("rest: GET /nothing -> 404", lambda: expect_code("GET", "/nothing", 404))
    for method in ["POST", "PUT", "DELETE", "PATCH"]:
        for path in ["/alive", "/temperature", "/alerts"]:
            test("rest: %s %s -> 405" % (method, path),
                 lambda m=method, p=path: expect_code(m, p, 405))


def alert_test(ch, host, port):
    """Limits set on a binary channel must make an alert that REST shows."""
    def check():
        code, data = http(host, port, "/alerts")
        last_id = data["last_id"]
        cmd, payload, crc_ok = ch.ask(P.set_frame(5, 101, 102))     # disk % is never 101..102
        assert payload[0] == P.OK
        cmd, payload, crc_ok = ch.ask(P.get_frame(5))
        value = struct.unpack(">Bh", payload[1:])[1]
        code, data = http(host, port, "/alerts?since=%d" % last_id)
        assert data["count"] >= 1, "no new alert"
        assert data["alerts"][-1]["sensor"] == 5 and data["alerts"][-1]["value"] == value
        ch.ask(P.set_frame(5, 0, 100))                              # limits back to normal
        code, data = http(host, port, "/alerts")
        last_id = data["last_id"]
        ch.ask(P.get_frame(5))
        code, data = http(host, port, "/alerts?since=%d" % last_id)
        assert data["count"] == 0, "alert although the value is in range"
    test("%s -> rest: out of limits makes an alert (/alerts?since=)" % ch.name, check)


def self_test(channels, host, rest_port):
    for ch in channels:
        print("== binary channel:", ch.name)
        binary_tests(ch)
    print("== REST")
    rest_tests(host, rest_port)
    print("== alerts across channels")
    for ch in channels:
        alert_test(ch, host, rest_port)
    print("\nRESULT: %d passed, %d failed" % (passed, failed))
    return failed == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--interval", "-i", type=float, default=5, help="seconds between polls")
    ap.add_argument("--count", "-n", type=int, default=0, help="stop after N polls (0 = forever)")
    ap.add_argument("--timeout", type=float, default=30, help="socket timeout in seconds")
    ap.add_argument("--self-test", action="store_true", help="run every call and error case")
    args = ap.parse_args()

    channels = [Channel("tcp", args.host, 5000, args.timeout),
                Channel("serial", args.host, 5002, args.timeout)]
    try:
        if args.self_test:
            return 0 if self_test(channels, args.host, 5001) else 1
        polls = 0
        while args.count == 0 or polls < args.count:
            poll_once(channels, args.host, 5001)
            polls += 1
            if polls != args.count:
                time.sleep(args.interval)
    except KeyboardInterrupt:
        pass
    finally:
        for ch in channels:
            ch.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
