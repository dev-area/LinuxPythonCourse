# Task 1.2 - minimal TCP server
# Listens on port 5000 and sends back everything it gets (echo).

import socket

HOST = "0.0.0.0"
PORT = 5000

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((HOST, PORT))
server.listen(5)
print("tcp server listening on port", PORT)

while True:
    conn, addr = server.accept()
    print("client connected:", addr)
    while True:
        data = conn.recv(1024)
        if not data:
            break
        print("got:", data)
        conn.sendall(data)
    conn.close()
    print("client disconnected")
