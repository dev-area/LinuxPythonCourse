"""analyze_pcap.py - summarize a capture of the project traffic.

Usage: python3 analyze_pcap.py capture.pcapng

Uses tshark to pull the TCP payloads out of the file, rebuilds the byte stream of
every connection, and decodes the binary protocol frames with protocol.py.
"""
import io
import subprocess
import sys
from collections import Counter, defaultdict

from protocol import FrameError, REPLY_FLAG, read_frame

BINARY_PORTS = {5000: "Control", 5002: "Serial"}
HTTP_PORT = 5001
CMD_NAMES = {0x01: "Alive", 0x02: "Get Sensor Value", 0x03: "Set Sensor Limits"}
STATUS_NAMES = {0: "OK", 1: "UNKNOWN_CMD", 2: "BAD_CRC", 3: "BAD_PAYLOAD",
                4: "NO_SENSOR", 5: "INTERNAL"}


def tshark_fields(pcap, display_filter, *fields):
    """Run tshark and return one list of field values per packet."""
    cmd = ["tshark", "-r", pcap, "-n", "-d", f"tcp.port=={HTTP_PORT},http",
           "-Y", display_filter, "-T", "fields", "-E", "separator=|"]
    for f in fields:
        cmd += ["-e", f]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    return [line.split("|") for line in out.splitlines() if line]


def binary_report(pcap):
    # 1. collect payload bytes per (stream, direction), in packet order
    streams = defaultdict(bytearray)
    ports = " or ".join(f"tcp.port == {p}" for p in BINARY_PORTS)
    for stream, sport, dport, payload in tshark_fields(
            pcap, f"({ports}) && tcp.len > 0",
            "tcp.stream", "tcp.srcport", "tcp.dstport", "tcp.payload"):
        server_port = int(dport) if int(dport) in BINARY_PORTS else int(sport)
        direction = "request" if int(dport) == server_port else "reply"
        streams[(server_port, stream, direction)] += bytes.fromhex(payload.replace(":", ""))

    # 2. decode the frames of every stream
    requests = Counter()
    replies = Counter()
    errors = 0
    for (server_port, _, direction), data in streams.items():
        channel = BINARY_PORTS[server_port]
        buf = io.BytesIO(bytes(data))
        while buf.tell() < len(data):
            try:
                frame = read_frame(buf.read)
            except FrameError:
                errors += 1
                continue
            if frame is None:
                break
            cmd, payload = frame
            if direction == "request":
                requests[(channel, CMD_NAMES.get(cmd, f"0x{cmd:02x}"))] += 1
            else:
                name = CMD_NAMES.get(cmd & ~REPLY_FLAG, f"0x{cmd & ~REPLY_FLAG:02x}")
                replies[(channel, name, STATUS_NAMES.get(payload[0], payload[0]))] += 1

    print("=== Binary protocol (Control 5000 / Serial 5002) ===")
    print(f"{'Channel':8} {'Command':20} {'Requests':>8}")
    for (channel, name), n in sorted(requests.items()):
        print(f"{channel:8} {name:20} {n:>8}")
    print(f"\n{'Channel':8} {'Reply to':20} {'Status':12} {'Count':>5}")
    for (channel, name, status), n in sorted(replies.items(), key=str):
        print(f"{channel:8} {name:20} {status:12} {n:>5}")
    print(f"\nFrames rejected by the analyzer (bad SOF/CRC in the capture): {errors}")


def http_report(pcap):
    reqs = Counter()
    codes = Counter()
    for method, uri, code in tshark_fields(
            pcap, f"tcp.port == {HTTP_PORT} && http",
            "http.request.method", "http.request.uri", "http.response.code"):
        if method:
            reqs[(method, uri)] += 1
        if code:
            codes[code] += 1
    print("\n=== Monitor HTTP (5001) ===")
    for (method, uri), n in sorted(reqs.items()):
        print(f"{method:5} {uri:22} {n:>3}")
    print("Response codes:", dict(codes))


def tcp_report(pcap):
    print("\n=== TCP problems ===")
    for name, flt in (("RST packets", "tcp.flags.reset == 1"),
                      ("Retransmissions", "tcp.analysis.retransmission")):
        print(f"{name:16} {len(tshark_fields(pcap, flt, 'frame.number'))}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 analyze_pcap.py capture.pcapng")
        sys.exit(1)
    binary_report(sys.argv[1])
    http_report(sys.argv[1])
    tcp_report(sys.argv[1])
