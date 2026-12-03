#!/bin/sh
# Start the board application in the background (skip if it already runs).

cd /root/project || exit 1

app=board_server.py
if ps | grep -v grep | grep -q "$app"; then
    echo "$app already running"
else
    python3 "$app" > /tmp/board_server.log 2>&1 &
    echo "$app started, PID $!, log /tmp/board_server.log"
fi
