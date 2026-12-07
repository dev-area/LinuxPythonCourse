import subprocess
import sys
from protocol import parse_message

filename = sys.argv[1]

command = [
    "tshark", "-r", filename,
    "-Y", "tcp.len > 0",
    "-T", "fields",
    "-e", "tcp.stream",
    "-e", "tcp.srcport",
    "-e", "tcp.dstport",
    "-e", "tcp.payload"
]

output = subprocess.check_output(command, text=True)

buffers = {}

total = 0
valid = 0
invalid = 0

for line in output.splitlines():

    stream, src, dst, payload = line.split("\t")

    key = (stream, src, dst)

    if key not in buffers:
        buffers[key] = b''

    buffers[key] += bytes.fromhex(payload.replace(":", ""))

    while len(buffers[key]) >= 7:

        if buffers[key][:2] != b'\xAA\x55':
            buffers[key] = buffers[key][1:]
            continue

        length = int.from_bytes(buffers[key][3:5], "big")

        if len(buffers[key]) < length + 7:
            break

        message = buffers[key][:length + 7]
        buffers[key] = buffers[key][length + 7:]

        total += 1

        if src == "5002" or dst == "5002":
            channel = "Serial"
        else:
            channel = "TCP"

        result = parse_message(message)

        if result is None:
            invalid += 1
            print(channel, "Invalid message:", message.hex())

        else:
            valid += 1
            cmd, data = result

            print(channel, "CMD:", hex(cmd),
                  "Payload:", data.hex())

            if cmd & 0x80 and len(data) > 0:
                print("STATUS:", data[0])

print("====================")
print("Total messages:", total)
print("Valid messages:", valid)
print("Invalid messages:", invalid)
