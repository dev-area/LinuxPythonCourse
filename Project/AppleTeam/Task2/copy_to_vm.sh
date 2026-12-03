#!/bin/bash
# helper - copy the project into the virtual machine with scp (port 2222)
# usage: ./copy_to_vm.sh [user]

VM_USER=${1:-user}
PROJECT_DIR=$(cd "$(dirname "$0")/.." && pwd)

scp -P 2222 -r "$PROJECT_DIR" $VM_USER@127.0.0.1:~/
echo "done. inside the VM run: ~/$(basename $PROJECT_DIR)/task2_scripts/start_apps.sh"
