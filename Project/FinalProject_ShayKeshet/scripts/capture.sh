#!/usr/bin/env bash
# Capture on the Debian HOST loopback interface. Ctrl+C finishes capture.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
exec tshark -i "${CAPTURE_IFACE:-lo}" -f 'tcp port 5000 or tcp port 5001 or tcp port 5002' -w "${1:-$ROOT/captures/project.pcapng}"
