# Task 4 - Control server (TCP, port 5000)

import os
import socket
import sys
import threading

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "task3_protocol"))

import protocol
import server_handler

HOST = "0.0.0.0"
PORT = 5000


def handle_client(conn, addr):
    print("client connected:", addr)
    try:
        while True:
            raw = protocol.read_message(conn.recv)
            if raw is None:
                break
            conn.sendall(server_handler.handle_message(raw))
    except Exception as e:
        print("client error:", e)
    conn.close()
    print("client disconnected:", addr)


def main():
    server_handler.start_alert_checker()

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(5)
    print("control server listening on port", PORT)

    while True:
        conn, addr = server.accept()
        t = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
        t.start()


if __name__ == "__main__":
    main()
