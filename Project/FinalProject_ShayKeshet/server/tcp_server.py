import argparse
import socketserver
import threading
from common.protocol import MessageParser
from server.control import handle_message
from server import sensors


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        parser = MessageParser()
        self.request.settimeout(60)
        try:
            while True:
                data = self.request.recv(4096)
                if not data:
                    break
                for message in parser.feed(data):
                    self.request.sendall(handle_message(*message))
        except (ConnectionError, TimeoutError, OSError):
            pass


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default='0.0.0.0')
    ap.add_argument('--port', type=int, default=5000)
    args = ap.parse_args()
    sensors.init_db()
    stop = threading.Event()
    worker = threading.Thread(target=sensors.sample_forever, args=(stop,), daemon=True)
    worker.start()
    try:
        with Server((args.host, args.port), Handler) as server:
            print(f'TCP Control listening on {args.host}:{args.port}', flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        worker.join(timeout=2)
