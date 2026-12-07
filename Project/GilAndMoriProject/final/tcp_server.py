import socket
from handler import handle_message

HOST = "0.0.0.0"
PORT = 5000

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

server.bind((HOST, PORT))
server.listen()

print("TCP Server is waiting for connection...")

while True:
    client, address = server.accept()

    print("Client connected:", address)

    try:
        message = b''

        while len(message) < 5:
            data = client.recv(5 - len(message))
            if not data:
                break
            message += data

        if len(message) == 5:
            length = int.from_bytes(message[3:5], "big")

            while len(message) < length + 7:
                data = client.recv(length + 7 - len(message))
                if not data:
                    break
                message += data

            print("Received:", message.hex())

            response = handle_message(message)

            if response is not None:
                client.sendall(response)
                print("Sent:", response.hex())

    except Exception as error:
        print("Error:", error)

    finally:
        client.close()
