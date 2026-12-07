#!/bin/bash

GUEST_IP=192.168.0.2

socat TCP-LISTEN:5000,bind=127.0.0.1,reuseaddr,fork TCP:$GUEST_IP:5000 &
TCP_PID=$!

socat TCP-LISTEN:5001,bind=127.0.0.1,reuseaddr,fork TCP:$GUEST_IP:5001 &
HTTP_PID=$!

trap 'kill "$TCP_PID" "$HTTP_PID" 2>/dev/null' EXIT
trap 'exit 0' INT TERM

echo "Communication bridges started."

wait -n "$TCP_PID" "$HTTP_PID"