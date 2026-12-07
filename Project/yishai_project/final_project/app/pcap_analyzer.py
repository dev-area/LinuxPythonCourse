"""Read a pcap file (classic format, Ethernet) and decode our traffic.
    python3 app/pcap_analyzer.py captures/final_project.pcap
Port 5000 = binary over TCP, 5002 = binary over serial (as TCP), 5001 = REST (HTTP)."""
import re
import struct
import sys
from collections import Counter

import protocol as P

PORTS = {5000: "tcp", 5002: "serial", 5001: "rest"}
COMMANDS = {1: "ALIVE", 2: "GET_SENSOR", 3: "SET_LIMITS"}


def read_tcp_packets(path):
    """Yield (src port, dst port, seq, payload) for every TCP packet."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] not in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1"):   # normal / nanosecond pcap
        sys.exit("not a classic little-endian pcap (capture with: tshark -F pcap)")
    pos = 24                                         # skip the global header
    while pos + 16 <= len(data):
        size = struct.unpack("<I", data[pos + 8:pos + 12])[0]
        packet = data[pos + 16:pos + 16 + size]
        pos += 16 + size
        if packet[12:14] != b"\x08\x00" or packet[23] != 6:   # IPv4 + TCP only
            continue
        ip_len = (packet[14] & 0x0F) * 4
        tcp = packet[14 + ip_len:]
        src, dst, seq = struct.unpack(">HHI", tcp[:8])
        tcp_len = (tcp[12] >> 4) * 4
        yield src, dst, seq, tcp[tcp_len:]


def get_streams(path):
    """Group payloads per connection and direction: {(client port, server port): {dir: {seq: data}}}"""
    streams = {}
    for src, dst, seq, payload in read_tcp_packets(path):
        if not payload:
            continue
        if dst in PORTS:
            key, direction = (src, dst), "request"
        elif src in PORTS:
            key, direction = (dst, src), "reply"
        else:
            continue
        streams.setdefault(key, {"request": {}, "reply": {}})[direction][seq] = payload  # same seq = retransmit
    return streams


def join(chunks):
    return b"".join(chunks[seq] for seq in sorted(chunks))


def describe(cmd, payload, crc_ok):
    text = COMMANDS.get(cmd & 0x7F, "0x%02x" % (cmd & 0x7F))
    if cmd & 0x80:                                   # reply
        text += " reply " + P.STATUS_NAMES[payload[0]]
        if len(payload) == 4:
            text += " sensor=%d value=%d" % struct.unpack(">Bh", payload[1:])
    elif cmd == P.GET_SENSOR and len(payload) == 1:
        text += " sensor=%d" % payload[0]
    elif cmd == P.SET_LIMITS and len(payload) == 5:
        text += " sensor=%d lower=%d upper=%d" % struct.unpack(">Bhh", payload)
    return text + ("" if crc_ok else "  (BAD CRC)")


def main():
    streams = get_streams(sys.argv[1])
    count = Counter()
    problems = []
    for (client_port, server_port), data in sorted(streams.items()):
        channel = PORTS[server_port]
        if channel == "rest":
            requests = re.findall(rb"^(GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS) (\S+) HTTP", join(data["request"]), re.M)
            codes = re.findall(rb"^HTTP/1\.\d (\d+)", join(data["reply"]), re.M)
            for (method, path), code in zip(requests, codes):
                print("rest    %-6s %-25s -> %s" % (method.decode(), path.decode(), code.decode()))
                count["http " + code.decode()] += 1
            continue
        buf = bytearray(join(data["request"]))
        requests = P.extract_frames(buf)
        left = len(buf)
        buf = bytearray(join(data["reply"]))
        replies = P.extract_frames(buf)
        if left or buf:
            problems.append("%s port %d: %d bytes could not be decoded" % (channel, client_port, left + len(buf)))
        if len(requests) != len(replies):
            problems.append("%s port %d: %d requests but %d replies" % (channel, client_port, len(requests), len(replies)))
        for request, reply in zip(requests, replies):
            print("%-7s %s  =>  %s" % (channel, describe(*request), describe(*reply)))
            count[channel + " requests"] += 1
            count["status " + P.STATUS_NAMES[reply[1][0]]] += 1
            if not request[2]:
                count["requests with bad CRC"] += 1
            if reply[0] != request[0] | 0x80 or not reply[2]:
                problems.append("%s: wrong reply to %s" % (channel, describe(*request)))
    print("\nSummary:")
    for name, number in sorted(count.items()):
        print("  %-24s %d" % (name, number))
    print("Problems: %s" % ("none" if not problems else ""))
    for problem in problems:
        print("  -", problem)


if __name__ == "__main__":
    main()
