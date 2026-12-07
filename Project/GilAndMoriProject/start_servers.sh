#!/bin/bash

echo "Starting TCP Server..."
python3 tcp_server.py &

echo "Starting Serial Server..."
python3 serial_server.py &

wait
