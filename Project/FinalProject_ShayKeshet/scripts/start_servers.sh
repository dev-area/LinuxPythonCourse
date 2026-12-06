#!/bin/sh

set -e

cd "$(dirname "$0")/.."

PYTHON=${PYTHON:-python}
DEVICE=${SERIAL_DEVICE:-/dev/ttyAMA0}

"$PYTHON" -c "from server import sensors; sensors.init_db()"

"$PYTHON" -u -m server.tcp_server &
TCP_PID=$!

"$PYTHON" -u -m server.serial_server --device "$DEVICE" &
SERIAL_PID=$!

"$PYTHON" -u -m server.http_server &
HTTP_PID=$!

cleanup() {
    kill "$TCP_PID" "$SERIAL_PID" "$HTTP_PID" 2>/dev/null || true
    wait 2>/dev/null || true
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "All servers started."

while kill -0 "$TCP_PID" "$SERIAL_PID" "$HTTP_PID" 2>/dev/null
do
    sleep 1
done

exit 1