# Task 4 - client app (runs on the Debian machine)
#
# usage:
#   python3 client.py                      loop on the Control channel (TCP 5000)
#   python3 client.py --channel serial     loop on the Serial Control channel (5002)
#   python3 client.py --interval 2         every 2 seconds
#   python3 client.py --set-limits 0 -100 270    set limits for sensor 0 and exit
#   python3 client.py --selftest           run the self test (task 5)

import argparse
import os
import sys
import time

from control_client import ControlClient, MonitorClient
import protocol  # control_client already added task3_protocol to the path

HOST = "127.0.0.1"
CONTROL_PORT = 5000
SERIAL_PORT = 5002
SENSOR_IDS = [0, 1, 2]


def status_name(status):
    return protocol.STATUS_NAMES.get(status, str(status))


def one_round(control, monitor, last_alert):
    now = time.strftime("%H:%M:%S")

    # Control / Serial Control channel
    try:
        print(now, "alive:", status_name(control.alive()))
        for sid in SENSOR_IDS:
            status, value = control.get_sensor(sid)
            print("   sensor %d: %s (%s)" % (sid, value, status_name(status)))
    except Exception as e:
        print(now, "control channel error:", e)
        control.close()

    # Monitor channel
    try:
        code, data = monitor.get("/temperature")
        print("   temperature:", data.get("celsius"), "C")
        code, data = monitor.get("/alerts?since=%d" % last_alert)
        for alert in data["alerts"]:
            print("   ALERT #%d sensor %d %s value=%d" % (
                alert["id"], alert["sensor"], alert["kind"], alert["value"]))
            last_alert = max(last_alert, alert["id"])
    except Exception as e:
        print("   monitor channel error:", e)

    return last_alert


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", choices=["tcp", "serial"], default="tcp")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--interval", type=float, default=5)
    parser.add_argument("--set-limits", nargs=3, type=int, metavar=("SENSOR", "LOWER", "UPPER"))
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()

    if args.selftest:
        sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "task5_tests"))
        import self_test
        ok = self_test.run_self_test(args.host)
        sys.exit(0 if ok else 1)

    port = CONTROL_PORT
    if args.channel == "serial":
        port = SERIAL_PORT
    control = ControlClient(args.host, port)
    monitor = MonitorClient("http://%s:5001" % args.host)

    if args.set_limits:
        sid, lower, upper = args.set_limits
        print("set limits:", status_name(control.set_limits(sid, lower, upper)))
        return

    print("client started, channel=%s, every %s seconds (Ctrl-C to stop)" % (args.channel, args.interval))
    last_alert = 0
    try:
        while True:
            last_alert = one_round(control, monitor, last_alert)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("bye")
    control.close()


if __name__ == "__main__":
    main()
