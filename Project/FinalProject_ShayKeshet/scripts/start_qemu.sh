#!/bin/bash

set -e

cd /home/liran/armsystem

qemu-system-arm \
    -M vexpress-a15 \
    -m 512 \
    -kernel kernel/linux-6.18.50/arch/arm/boot/zImage \
    -dtb kernel/linux-6.18.50/arch/arm/boot/dts/arm/vexpress-v2p-ca15-tc1.dtb \
    -chardev socket,id=uart0,host=127.0.0.1,port=5002,server=on,wait=off \
    -serial chardev:uart0 \
    -net tap \
    -net nic \
    -append "console=tty1 root=/dev/nfs nfsroot=192.168.0.1:/home/liran/armsystem/outfs2 ip=192.168.0.2:192.168.0.1:192.168.0.1:255.255.255.0:qemu:eth0"