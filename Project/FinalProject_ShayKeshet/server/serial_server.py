"""UART server on Linux; termios avoids an additional Python dependency."""
import argparse
import os
import termios
import tty
from server.control import handle_message
from common.protocol import MessageParser
from server import sensors


def run(device):
    fd = os.open(device, os.O_RDWR | os.O_NOCTTY)
    previous = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        attrs = termios.tcgetattr(fd)
        attrs[4] = attrs[5] = termios.B115200
        attrs[2] |= termios.CLOCAL | termios.CREAD
        termios.tcsetattr(fd, termios.TCSANOW, attrs)
        print(f'Serial Control ready on {device} (115200 8N1)', flush=True)
        parser = MessageParser()
        while True:
            data = os.read(fd, 4096)
            if not data:
                break
            for message in parser.feed(data):
                response = memoryview(handle_message(*message))
                while response:
                    response = response[os.write(fd, response):]
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, previous)
        os.close(fd)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--device', default='/dev/ttyS1')
    args = ap.parse_args()
    sensors.init_db()
    try:
        run(args.device)
    except KeyboardInterrupt:
        pass
