#!/bin/bash
# Start the board in QEMU. The board UART (ttyAMA0) is exposed as TCP 127.0.0.1:5002.

ARMSYS=/home/liran/armsystem
SERIAL_PORT=5002
KDIR=kernel/linux-6.18.50/arch/arm/boot

if [ "$EUID" -ne 0 ]; then
    echo "Run with sudo: sudo $0"
    exit 1
fi

if pgrep -x qemu-system-arm > /dev/null; then
    echo "QEMU is already running"
    exit 1
fi

if ss -tln | grep -q ":$SERIAL_PORT "; then
    echo "Port $SERIAL_PORT is already in use (stop socat first)"
    exit 1
fi

cd "$ARMSYS" || exit 1

qemu-system-arm \
    -chardev socket,id=uart0,host=127.0.0.1,port=$SERIAL_PORT,server=on,wait=off \
    -serial chardev:uart0 \
    -net tap -net nic \
    -M vexpress-a15 \
    -kernel $KDIR/zImage \
    -dtb $KDIR/dts/arm/vexpress-v2p-ca15-tc1.dtb \
    -m 512 \
    -append "console=tty1 root=/dev/nfs nfsroot=192.168.0.1:$ARMSYS/outfs2 ip=192.168.0.2:192.168.0.1:192.168.0.1:255.255.255.0:qemu:eth0"
