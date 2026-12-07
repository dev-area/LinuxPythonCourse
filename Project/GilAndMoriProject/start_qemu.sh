#!/bin/bash

echo "Starting QEMU..."

cd /home/liran/armsystem || exit 1

sudo -v || exit 1

sudo ./run_qemu &

sleep 5

echo "Starting TCP Control..."

sudo socat TCP-LISTEN:5000,bind=127.0.0.1,reuseaddr,fork TCP:192.168.0.2:5000 &

echo "Starting UART..."

sudo socat TCP-LISTEN:5002,bind=127.0.0.1,reuseaddr,fork UNIX-CONNECT:/tmp/qemu-uart
