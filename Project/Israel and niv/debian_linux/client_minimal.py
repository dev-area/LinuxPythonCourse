import socket
import sys
import time
import urllib.request

BOARD = "192.168.0.2"
INTERVAL = int(sys.argv[1]) if len(sys.argv) > 1 else 5   # seconds between rounds


def tcp_echo(host, port, text):
    """Send text over TCP and return the reply (Control or Serial channel)."""
    with socket.create_connection((host, port), timeout=3) as s:
        s.sendall(text.encode())
        reply = b""
        while len(reply) < len(text):     # the reply may arrive in pieces
            chunk = s.recv(1024)
            if not chunk:
                break
            reply += chunk
        return reply.decode()


def http_alive():
    """GET /alive on the Monitor channel."""
    with urllib.request.urlopen(f"http://{BOARD}:5001/alive", timeout=3) as r:
        return r.read().decode()


def check(name, func, *args):
    try:
        print(f"  {name:8} OK   {func(*args)!r}")
    except OSError as e:                  # refused, timeout, no route...
        print(f"  {name:8} FAIL {e}")


round_no = 0
while True:
    round_no += 1
    print(f"Round {round_no} ({time.strftime('%H:%M:%S')})")
    check("Control", tcp_echo, BOARD, 5000, "ping")
    check("Serial", tcp_echo, "127.0.0.1", 5002, "ping")
    check("Monitor", http_alive)
    time.sleep(INTERVAL)
