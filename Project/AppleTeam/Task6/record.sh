#!/bin/bash
# Task 6 - record the traffic of the three channels to a pcap file
#
# All three channels go through 127.0.0.1 on the Debian machine
# (QEMU forwards them), so we record on the loopback interface "lo".
#
# usage: sudo ./record.sh [output file] [seconds]
#   without seconds it records until Ctrl-C

OUT=${1:-capture.pcap}
SECONDS_TO_RECORD=$2
FILTER="tcp port 5000 or tcp port 5001 or tcp port 5002"

echo "recording on lo: $FILTER"
echo "output: $OUT"

if [ -n "$SECONDS_TO_RECORD" ]; then
    timeout $SECONDS_TO_RECORD tcpdump -i lo -w "$OUT" $FILTER
else
    echo "press Ctrl-C to stop"
    tcpdump -i lo -w "$OUT" $FILTER
fi

echo "saved to $OUT"
echo "open it with: wireshark $OUT"
