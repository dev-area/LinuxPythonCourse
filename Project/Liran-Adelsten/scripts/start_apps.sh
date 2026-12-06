#!/bin/sh

APPS_DIR="/work/final-project/finalProject"

python3 $APPS_DIR/serial_server.py &
SERIAL_PID=$!

python3 $APPS_DIR/tcp_server.py &
TCP_PID=$!

python3 $APPS_DIR/rest_server.py &
REST_PID=$!

trap 'kill $SERIAL_PID $TCP_PID $REST_PID' INT TERM

wait
