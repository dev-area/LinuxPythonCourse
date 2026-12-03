#!/bin/bash
# Task 2.2 - start the three server apps inside the virtual machine
#
# usage:
#   ./start_apps.sh          start all apps
#   ./start_apps.sh stop     stop all apps
#   ./start_apps.sh status   show which apps are running
#
# The apps are taken from the task4_full_system folder.

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
APP_DIR="$SCRIPT_DIR/../task4_full_system"
LOG_DIR=/tmp/project_logs
PID_DIR=/tmp/project_pids
SERIAL_DEV=/dev/ttyS1

APPS="tcp_server serial_server monitor_api"

mkdir -p $LOG_DIR $PID_DIR

start_app() {
    name=$1
    if [ -f $PID_DIR/$name.pid ] && kill -0 $(cat $PID_DIR/$name.pid) 2>/dev/null; then
        echo "$name already running"
        return
    fi
    nohup python3 "$APP_DIR/$name.py" > $LOG_DIR/$name.log 2>&1 &
    echo $! > $PID_DIR/$name.pid
    echo "started $name (pid $!), log: $LOG_DIR/$name.log"
}

stop_app() {
    name=$1
    if [ -f $PID_DIR/$name.pid ]; then
        kill $(cat $PID_DIR/$name.pid) 2>/dev/null && echo "stopped $name"
        rm -f $PID_DIR/$name.pid
    else
        echo "$name not running"
    fi
}

case "$1" in
    stop)
        for app in $APPS; do
            stop_app $app
        done
        ;;
    status)
        for app in $APPS; do
            if [ -f $PID_DIR/$app.pid ] && kill -0 $(cat $PID_DIR/$app.pid) 2>/dev/null; then
                echo "$app: running"
            else
                echo "$app: stopped"
            fi
        done
        ;;
    *)
        # serial port in raw mode, so bytes like 0x0A are not changed
        if [ -e $SERIAL_DEV ]; then
            stty -F $SERIAL_DEV 115200 raw -echo
        else
            echo "warning: $SERIAL_DEV not found"
        fi
        for app in $APPS; do
            start_app $app
        done
        ;;
esac
