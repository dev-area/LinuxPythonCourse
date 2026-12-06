#!/bin/bash
cd "$(dirname "$0")/.."
kill $(cat build/qemu.pid) && echo "QEMU stopped"
rm -f build/qemu.pid
