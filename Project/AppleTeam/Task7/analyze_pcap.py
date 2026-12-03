# Task 7 - analyze a pcap file of the project
#
# - Control (5000) and Serial Control (5002): finds all the protocol messages,
#   checks the CRC and counts commands / statuses, and response time.
# - Monitor (5001): counts the HTTP requests and the response codes.
#
# usage: python3 analyze_pcap.py capture.pcap [-v]
# needs: pip3 install scapy

import os
import struct
import sys

from scapy.all import rdpcap, IP, TCP

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "task3_protocol"))
import protocol

CONTROL_PORTS = {5000: "Control", 5002: "Serial Control"}
MONITOR_PORT = 5001


def add_count(table, key):
    table[key] = table.get(key, 0) + 1


def collect_streams(packets):
    # returns {(src, sport, dst, dport): [(seq, time, payload), ...]}
    streams = {}
    for pkt in packets:
        if not pkt.haslayer(TCP) or not pkt.haslayer(IP):
            continue
        tcp = pkt[TCP]
        data = bytes(tcp.payload)
        if len(data) == 0:
            continue
        key = (pkt[IP].src, tcp.sport, pkt[IP].dst, tcp.dport)
        streams.setdefault(key, []).append((tcp.seq, float(pkt.time), data))
    return streams


def join_stream(parts):
    # sort by seq and skip retransmissions. returns the bytes + time of each byte block
    parts.sort(key=lambda p: p[0])
    data = b""
    times = []  # (offset in data, time)
    seen = set()
    for seq, t, payload in parts:
        if seq in seen:
            continue
        seen.add(seq)
        times.append((len(data), t))
        data += payload
    return data, times


def time_at(times, offset):
    result = times[0][1]
    for start, t in times:
        if start <= offset:
            result = t
    return result


def find_messages(data, times):
    # returns list of dicts, one for each message found in the stream
    messages = []
    i = 0
    while True:
        i = data.find(protocol.SOF, i)
        if i < 0 or i + 7 > len(data):
            break
        cmd, length = struct.unpack(">BH", data[i + 2:i + 5])
        end = i + 7 + length
        if end > len(data):
            break
        raw = data[i:end]
        crc_ok = True
        try:
            protocol.parse_message(raw)
        except protocol.CrcError:
            crc_ok = False
        except protocol.ProtocolError:
            i += 1
            continue

        msg = {
            "time": time_at(times, i),
            "cmd": cmd,
            "payload": raw[5:5 + length],
            "crc_ok": crc_ok,
            "raw": raw,
        }
        messages.append(msg)
        i = end
    return messages


def cmd_name(cmd):
    base = cmd & 0x7F
    name = protocol.COMMAND_NAMES.get(base, "Unknown(0x%02x)" % base)
    return name


def analyze_control(streams, verbose):
    for port in CONTROL_PORTS:
        title = CONTROL_PORTS[port]
        requests_count = {}
        status_count = {}
        bad_crc = 0
        delays = []
        values = {}

        for key in streams:
            src, sport, dst, dport = key
            if dport != port:
                continue
            # requests: client -> server, responses: server -> client
            req_data, req_times = join_stream(streams[key])
            requests = find_messages(req_data, req_times)

            back = (dst, dport, src, sport)
            responses = []
            if back in streams:
                resp_data, resp_times = join_stream(streams[back])
                responses = find_messages(resp_data, resp_times)

            for msg in requests:
                add_count(requests_count, cmd_name(msg["cmd"]))
                if not msg["crc_ok"]:
                    bad_crc += 1
                if verbose:
                    print("  %.3f -> %s" % (msg["time"], msg["raw"].hex(" ")))

            for msg in responses:
                status = msg["payload"][0] if msg["payload"] else -1
                add_count(status_count, protocol.STATUS_NAMES.get(status, str(status)))
                if (msg["cmd"] & 0x7F) == protocol.CMD_GET_SENSOR and status == 0 and len(msg["payload"]) == 4:
                    sid, value = struct.unpack(">Bh", msg["payload"][1:4])
                    values.setdefault(sid, []).append(value)
                if verbose:
                    print("  %.3f <- %s" % (msg["time"], msg["raw"].hex(" ")))

            # one response for each request, in the same order
            for req, resp in zip(requests, responses):
                delays.append((resp["time"] - req["time"]) * 1000)

        print("\n=== %s (port %d) ===" % (title, port))
        if not requests_count:
            print("  no messages")
            continue
        print("  requests by command:")
        for name in sorted(requests_count):
            print("    %-20s %d" % (name, requests_count[name]))
        print("  responses by status:")
        for name in sorted(status_count):
            print("    %-20s %d" % (name, status_count[name]))
        print("  requests with bad CRC: %d" % bad_crc)
        if delays:
            print("  response time ms: min %.2f  avg %.2f  max %.2f" % (
                min(delays), sum(delays) / len(delays), max(delays)))
        for sid in sorted(values):
            v = values[sid]
            print("  sensor %d: %d readings, min %d max %d" % (sid, len(v), min(v), max(v)))


def analyze_monitor(streams, verbose):
    methods = {}
    paths = {}
    codes = {}

    for key in streams:
        src, sport, dst, dport = key
        data, times = join_stream(streams[key])
        text = data.decode("latin-1")

        if dport == MONITOR_PORT:
            for line in text.split("\r\n"):
                parts = line.split(" ")
                if len(parts) == 3 and parts[2].startswith("HTTP/"):
                    add_count(methods, parts[0])
                    add_count(paths, parts[0] + " " + parts[1].split("?")[0])
                    if verbose:
                        print("  ->", line)
        elif sport == MONITOR_PORT:
            for line in text.split("\r\n"):
                if line.startswith("HTTP/1."):
                    code = line.split(" ")[1]
                    add_count(codes, code)
                    if verbose:
                        print("  <-", line)

    print("\n=== Monitor (port %d) ===" % MONITOR_PORT)
    if not methods:
        print("  no HTTP requests")
        return
    print("  requests by method:")
    for m in sorted(methods):
        print("    %-8s %d" % (m, methods[m]))
    print("  requests by path:")
    for p in sorted(paths):
        print("    %-22s %d" % (p, paths[p]))
    print("  responses by code:")
    for c in sorted(codes):
        print("    %-8s %d" % (c, codes[c]))
    not_get = sum(methods[m] for m in methods if m != "GET")
    print("  non GET requests: %d, 405 responses: %d" % (not_get, codes.get("405", 0)))


def main():
    if len(sys.argv) < 2:
        print("usage: python3 analyze_pcap.py capture.pcap [-v]")
        sys.exit(1)

    filename = sys.argv[1]
    verbose = "-v" in sys.argv

    packets = rdpcap(filename)
    print("file: %s, %d packets" % (filename, len(packets)))

    streams = collect_streams(packets)
    analyze_control(streams, verbose)
    analyze_monitor(streams, verbose)


if __name__ == "__main__":
    main()
