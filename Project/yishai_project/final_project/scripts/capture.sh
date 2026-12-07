#!/bin/bash
# Captures our traffic with tshark while the client runs. Needs root:  sudo scripts/capture.sh
cd "$(dirname "$0")/.."
[ "$(id -u)" = 0 ] || { echo "run with: sudo $0"; exit 1; }
USER_NAME=$SUDO_USER            # the normal user who ran sudo
mkdir -p captures logs

tshark -i lo -f "tcp port 5000 or tcp port 5001 or tcp port 5002" -F pcap -w /tmp/fp_capture.pcap -q 2> logs/tshark.log &
TSHARK=$!
sleep 4
sudo -u $USER_NAME python3 app/client.py --self-test | tee logs/capture_selftest.log
sudo -u $USER_NAME python3 app/client.py -n 2 -i 2 | tee -a logs/capture_selftest.log
sleep 2
kill -INT $TSHARK
wait $TSHARK
cp /tmp/fp_capture.pcap captures/final_project.pcap
chown $USER_NAME: captures/final_project.pcap logs/capture_selftest.log logs/tshark.log
chmod 664 captures/final_project.pcap
echo "saved captures/final_project.pcap"
