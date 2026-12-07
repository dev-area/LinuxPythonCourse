"""Serial server: same protocol, but over a serial device (default /dev/ttyS1)."""
import os
import sys
import tty

import device
import protocol as P


def serve(fd):
    buf = bytearray()
    while True:
        data = os.read(fd, 4096)
        buf += data
        for cmd, payload, crc_ok in P.extract_frames(buf):
            reply = device.handle_request(cmd, payload, crc_ok)
            print("request cmd=0x%02x -> reply %s" % (cmd, reply.hex()), flush=True)
            os.write(fd, reply)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyS1"
    fd = os.open(path, os.O_RDWR | os.O_NOCTTY)
    tty.setraw(fd)                       # raw mode: no echo, no CR/LF changes
    print("serial server on", path, flush=True)
    serve(fd)
