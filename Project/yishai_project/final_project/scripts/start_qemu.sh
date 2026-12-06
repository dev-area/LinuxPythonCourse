#!/bin/bash
# Starts the ARM VM in the background.
#   console (UART0) -> 127.0.0.1:5003 and logs/qemu_console.log
#   serial  (UART1) -> 127.0.0.1:5002   (the guest sees /dev/ttyS1)
#   port forward    -> 127.0.0.1:5000 (TCP app) and 127.0.0.1:5001 (REST app)
cd "$(dirname "$0")/.."
ZIMAGE=$HOME/armsystem/kernel/linux-6.18.50/arch/arm/boot/zImage
DTB=$HOME/armsystem/kernel/linux-6.18.50/arch/arm/boot/dts/arm/vexpress-v2p-ca15-tc1.dtb
mkdir -p logs   # (uses /usr/bin/qemu-system-arm: the apt package, it has the "user" network)
[ -f build/rootfs.ext4 ] || scripts/build_image.sh || exit 1

/usr/bin/qemu-system-arm -M vexpress-a15 -m 512 \
    -kernel $ZIMAGE -dtb $DTB \
    -append "console=ttyAMA0 root=/dev/vda rw rootfstype=ext4" \
    -drive file=build/rootfs.ext4,if=none,format=raw,id=disk -device virtio-blk-device,drive=disk \
    -netdev user,id=net,hostfwd=tcp:127.0.0.1:5000-:5000,hostfwd=tcp:127.0.0.1:5001-:5001 \
    -device virtio-net-device,netdev=net \
    -chardev socket,id=console,host=127.0.0.1,port=5003,server=on,wait=off,logfile=logs/qemu_console.log \
    -chardev socket,id=serial1,host=127.0.0.1,port=5002,server=on,wait=off \
    -serial chardev:console -serial chardev:serial1 \
    -display none -monitor none -daemonize -pidfile build/qemu.pid || exit 1
echo "QEMU started, waiting for the REST app (the VM is slow)..."
for i in $(seq 60); do
    curl -s -m 3 http://127.0.0.1:5001/alive > /dev/null && { echo "VM is ready"; exit 0; }
    sleep 3
done
echo "timeout, see logs/qemu_console.log"
exit 1
