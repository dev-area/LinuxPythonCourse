import socket

HOST = "0.0.0.0"   # listen on all interfaces of the board
PORT = 5000        # Control channel

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((HOST, PORT))
server.listen()
print(f"TCP server listening on {HOST}:{PORT}")

while True:
    conn, addr = server.accept()          # wait for a client
    print("Connected:", addr)
    while True:
        data = conn.recv(1024)            # b"" means the client closed
        if not data:
            break
        print("Received:", data)
        conn.sendall(data)                # echo back
    conn.close()
    print("Closed:", addr)
