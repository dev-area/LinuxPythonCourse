"""TCP server for the binary protocol (port 5000)."""
import socketserver
import sys

import device
import protocol as P


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        buf = bytearray()
        while True:
            data = self.request.recv(4096)
            if not data:
                break
            buf += data
            for cmd, payload, crc_ok in P.extract_frames(buf):
                reply = device.handle_request(cmd, payload, crc_ok)
                print("request cmd=0x%02x -> reply %s" % (cmd, reply.hex()), flush=True)
                self.request.sendall(reply)


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    print("tcp server on port", port, flush=True)
    Server(("0.0.0.0", port), Handler).serve_forever()
