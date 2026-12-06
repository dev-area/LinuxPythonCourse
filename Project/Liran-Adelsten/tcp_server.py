import socket
from protocol import *

HOST = "0.0.0.0"
PORT = 5000

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((HOST, PORT))
    server_socket.listen()
    print(f"TCP server listening on {HOST}:{PORT}", flush=True)
    try:
        while True:
            client_socket, client_address = server_socket.accept()
            with client_socket:
                message = read_message(client_socket.recv)
                if message is not None:
                    cmd, payload, crc_ok = message
                    client_socket.sendall(handle_message(cmd, payload, crc_ok))
    except KeyboardInterrupt:
        print("\nserver stopped")
