#!/bin/bash

BOARD="$HOME/armsystem/outfs2/work"
PROJECT="$HOME/Downloads/claudesTry/finalProject"

mkdir -p "$BOARD/final-project/finalProject/scripts" "$BOARD/pylibs"
cp "$PROJECT"/protocol.py "$PROJECT"/*_server.py "$BOARD/final-project/finalProject/"
cp "$PROJECT"/scripts/start_apps.sh "$BOARD/final-project/finalProject/scripts/"

for package in flask werkzeug jinja2 markupsafe itsdangerous click blinker; do
    cp -r "$HOME/.local/lib/python3.13/site-packages/$package" "$BOARD/pylibs/"
    cp -r "$HOME/.local/lib/python3.13/site-packages/$package"-*.dist-info "$BOARD/pylibs/"
done

cp "$PROJECT/board_libs/zlib.py" "$BOARD/pylibs/"

echo "done. In QEMU run: /work/final-project/finalProject/scripts/start_apps.sh"
