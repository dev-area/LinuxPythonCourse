#!/bin/sh
# Runs INSIDE the VM. Installed as /etc/init.d/S99apps, so it starts at boot.
# Starts the 3 apps: TCP (5000), serial (/dev/ttyS1), REST (5001).
case "$1" in
start)
    # network of QEMU "user" mode
    ifconfig eth0 10.0.2.15 netmask 255.255.255.0 up
    route add default gw 10.0.2.2
    mkdir -p /var/log/final
    cd /opt/final
    export PYTHONUNBUFFERED=1
    python3 tcp_server.py    > /var/log/final/tcp.log    2>&1 &
    python3 serial_server.py /dev/ttyS1 > /var/log/final/serial.log 2>&1 &
    python3 rest_server.py   > /var/log/final/rest.log   2>&1 &
    echo "apps started"
    ;;
stop)
    killall python3
    ;;
esac
