#!/bin/bash
# Task 2.1 - start the QEMU machine with network + UART
#
# Ports on the Debian machine (host):
#   127.0.0.1:5000 -> VM port 5000 (Control, TCP)
#   127.0.0.1:5001 -> VM port 5001 (Monitor, Flask)
#   127.0.0.1:5002 -> second serial port of the VM (/dev/ttyS1 inside the VM)
#   127.0.0.1:2222 -> VM port 22 (ssh, to copy the files)
#
# The first serial port (ttyS0) is the console and stays in this terminal.
#
# usage: ./start_qemu.sh [disk image]

IMAGE=${1:-debian.qcow2}
MEMORY=1024

if [ ! -f "$IMAGE" ]; then
    echo "image $IMAGE not found"
    echo "usage: $0 <disk image>"
    exit 1
fi

# use kvm only if we have it
KVM=""
if [ -e /dev/kvm ]; then
    KVM="-enable-kvm"
fi

echo "starting QEMU with $IMAGE"
echo "  control : 127.0.0.1:5000"
echo "  monitor : http://127.0.0.1:5001"
echo "  serial  : 127.0.0.1:5002"
echo "  ssh     : ssh -p 2222 user@127.0.0.1"
echo "exit QEMU with Ctrl-A then X"

qemu-system-x86_64 $KVM \
    -m $MEMORY \
    -drive file="$IMAGE",format=qcow2 \
    -netdev user,id=net0,hostfwd=tcp:127.0.0.1:5000-:5000,hostfwd=tcp:127.0.0.1:5001-:5001,hostfwd=tcp:127.0.0.1:2222-:22 \
    -device e1000,netdev=net0 \
    -display none \
    -serial mon:stdio \
    -serial tcp:127.0.0.1:5002,server=on,wait=off
