# Task 5 - self test
# Runs all the possible calls on all three channels and checks the answers.
# Run it from the client:   python3 ../task4_full_system/client.py --selftest
# or directly:              python3 self_test.py [host]

import os
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "..", "task3_protocol"))
sys.path.append(os.path.join(HERE, "..", "task4_full_system"))

import protocol
from control_client import ControlClient, MonitorClient

results = []


def check(name, ok, info=""):
    results.append(ok)
    if ok:
        print("  [PASS] " + name)
    else:
        print("  [FAIL] " + name + "  " + str(info))


def expect_status(client, name, raw, expected_cmd, expected_status):
    try:
        cmd, status, data = client.send_raw(raw)
        check(name, cmd == expected_cmd and status == expected_status,
              "got cmd=0x%02x status=%d" % (cmd, status))
    except Exception as e:
        check(name, False, e)
        client.close()


def test_control_channel(title, client):
    print("\n== %s (%s:%d) ==" % (title, client.host, client.port))
    try:
        client.connect()
    except Exception as e:
        check("connect", False, e)
        return

    build = protocol.build_message

    # Alive
    expect_status(client, "Alive", build(0x01), 0x01, protocol.STATUS_OK)
    expect_status(client, "Alive with payload -> bad payload",
                  build(0x01, b"\x00"), 0x01, protocol.STATUS_BAD_PAYLOAD)

    # Get Sensor Value
    for sid in [0, 1, 2]:
        try:
            cmd, status, data = client.send(protocol.CMD_GET_SENSOR, struct.pack(">B", sid))
            ok = status == 0 and len(data) == 3 and data[0] == sid
            value = struct.unpack(">h", data[1:3])[0] if ok else None
            check("Get Sensor %d (value=%s)" % (sid, value), ok, data.hex())
        except Exception as e:
            check("Get Sensor %d" % sid, False, e)
            client.close()

    expect_status(client, "Get Sensor 99 -> sensor not found",
                  build(0x02, b"\x63"), 0x02, protocol.STATUS_NO_SENSOR)
    expect_status(client, "Get Sensor empty payload -> bad payload",
                  build(0x02), 0x02, protocol.STATUS_BAD_PAYLOAD)

    # Set Sensor Limits
    expect_status(client, "Set Limits sensor 1 (0..100)",
                  build(0x03, struct.pack(">Bhh", 1, 0, 100)), 0x03, protocol.STATUS_OK)
    expect_status(client, "Set Limits lower > upper -> bad payload",
                  build(0x03, struct.pack(">Bhh", 1, 100, 0)), 0x03, protocol.STATUS_BAD_PAYLOAD)
    expect_status(client, "Set Limits sensor 99 -> sensor not found",
                  build(0x03, struct.pack(">Bhh", 99, 0, 10)), 0x03, protocol.STATUS_NO_SENSOR)
    expect_status(client, "Set Limits short payload -> bad payload",
                  build(0x03, b"\x01\x00"), 0x03, protocol.STATUS_BAD_PAYLOAD)

    # errors
    expect_status(client, "Unknown command 0x7E",
                  build(0x7E), 0x7E, protocol.STATUS_UNKNOWN_CMD)

    bad_crc = bytearray(build(0x01))
    bad_crc[-1] ^= 0xFF
    expect_status(client, "Bad CRC", bytes(bad_crc), 0x01, protocol.STATUS_BAD_CRC)

    expect_status(client, "Garbage before SOF, then Alive",
                  b"\x00\x13\xAA\x37" + build(0x01), 0x01, protocol.STATUS_OK)

    client.close()


def test_monitor_channel(monitor):
    print("\n== Monitor (%s) ==" % monitor.url)

    routes = {
        "/alive": {"status": str},
        "/temperature": {"celsius": float},
        "/rtc": {"unix": int, "iso": str},
        "/memory": {"free_kb": int},
        "/cpu": {"usage_percent": float},
        "/storage": {"free_bytes": int},
        "/alerts?since=0": {"alerts": list},
    }

    for path in routes:
        try:
            code, data = monitor.get(path)
            ok = code == 200
            for key in routes[path]:
                if key not in data:
                    ok = False
                elif routes[path][key] == float and not isinstance(data[key], (int, float)):
                    ok = False
                elif routes[path][key] != float and not isinstance(data[key], routes[path][key]):
                    ok = False
            check("GET " + path + " " + str(data)[:60], ok, data)
        except Exception as e:
            check("GET " + path, False, e)

    for path in ["/alive", "/temperature", "/rtc", "/memory", "/cpu", "/storage", "/alerts"]:
        for method in ["POST", "PUT", "DELETE"]:
            try:
                code = monitor.request(method, path)
                check("%s %s -> 405" % (method, path), code == 405, code)
            except Exception as e:
                check("%s %s -> 405" % (method, path), False, e)

    try:
        code, data = monitor.get("/alerts?since=abc")
        check("GET /alerts?since=abc -> 400", code == 400, code)
    except Exception as e:
        check("GET /alerts?since=abc -> 400", False, e)


def test_alert_flow(control, monitor):
    # set limits so sensor 0 is too high, and check we get a HIGH alert
    print("\n== Alert flow ==")
    try:
        code, data = monitor.get("/alerts?since=0")
        last_id = 0
        for alert in data["alerts"]:
            last_id = max(last_id, alert["id"])

        status = control.set_limits(0, -32000, -31000)
        check("Set Limits sensor 0 very low", status == 0, status)
        control.get_sensor(0)
        time.sleep(1.5)

        code, data = monitor.get("/alerts?since=%d" % last_id)
        found = False
        for alert in data["alerts"]:
            if alert["sensor"] == 0 and alert["kind"] == "HIGH":
                found = True
        check("HIGH alert for sensor 0 in /alerts", found, data)

        # put the default limits back
        status = control.set_limits(0, -400, 1000)
        check("Restore limits sensor 0", status == 0, status)
    except Exception as e:
        check("alert flow", False, e)
    control.close()


def run_self_test(host="127.0.0.1"):
    del results[:]
    print("SELF TEST - server", host)

    test_control_channel("Control", ControlClient(host, 5000))
    test_control_channel("Serial Control", ControlClient(host, 5002))
    monitor = MonitorClient("http://%s:5001" % host)
    test_monitor_channel(monitor)
    test_alert_flow(ControlClient(host, 5000), monitor)

    passed = results.count(True)
    print("\n%d/%d tests passed" % (passed, len(results)))
    return passed == len(results)


if __name__ == "__main__":
    host = "127.0.0.1"
    if len(sys.argv) > 1:
        host = sys.argv[1]
    ok = run_self_test(host)
    sys.exit(0 if ok else 1)
