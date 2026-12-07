#!/bin/bash

ARM_DIR="$HOME/armsystem"

cd "$ARM_DIR"

sudo rm -f /tmp/qemu-uart

(
    while [ ! -S /tmp/qemu-uart ]; do
        sleep 1
    done
    sudo sh ./setupuart
) &

sudo ./run_qemu

sudo pkill -f "socat.*qemu-uart"
