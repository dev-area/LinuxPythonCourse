#!/bin/bash
# Builds build/rootfs.ext4 for the VM: Buildroot rootfs + our apps (no root needed).
set -e
cd "$(dirname "$0")/.."
export PATH=$PATH:/sbin:/usr/sbin
BR=$HOME/armsystem/buildroot-2025.02.17/output          # existing Buildroot build
TAR=$BR/images/rootfs.tar
SYSROOT=$BR/host/arm-buildroot-linux-gnueabi/sysroot
PYSRC=$BR/build/python3-3.12.14
ZLIB=build/zlib.cpython-312-arm-linux-gnueabi.so

mkdir -p build
rm -rf build/rootfs build/rootfs.ext4
mkdir build/rootfs

# The Python of this Buildroot has no zlib module (Flask needs it): compile it.
if [ ! -f $ZLIB ]; then
    $BR/host/bin/arm-buildroot-linux-gnueabi-gcc -shared -fPIC -O2 -DNDEBUG -DPy_BUILD_CORE_MODULE \
        -I$PYSRC/Include/internal -I$PYSRC/Include -I$SYSROOT/usr/include/python3.12 -I$SYSROOT/usr/include \
        $PYSRC/Modules/zlibmodule.c -L$SYSROOT/usr/lib -lz -o $ZLIB
fi

# root filesystem -> ext4 image
tar -xf $TAR -C build/rootfs --no-same-owner --no-same-permissions 2>/dev/null || true
chmod -R u+rwX build/rootfs
mke2fs -q -t ext4 -d build/rootfs -E root_owner=0:0 build/rootfs.ext4 480M

# add our files and the device nodes with debugfs (no root needed)
{
    echo "write $ZLIB /usr/lib/python3.12/lib-dynload/$(basename $ZLIB)"
    echo "mkdir /opt/final"
    for f in protocol device tcp_server serial_server rest_server; do
        echo "write app/$f.py /opt/final/$f.py"
    done
    echo "write scripts/vm/start_apps.sh /etc/init.d/S99apps"
    echo "set_inode_field /etc/init.d/S99apps mode 0100755"
    echo "cd /dev"
    echo "mknod console c 5 1"
    echo "mknod null c 1 3"
    echo "mknod zero c 1 5"
    echo "mknod random c 1 8"
    echo "mknod urandom c 1 9"
    echo "mknod ptmx c 5 2"
    echo "mknod tty1 c 4 1"
    echo "mknod ttyAMA0 c 204 64"
    echo "mknod ttyAMA1 c 204 65"
    echo "symlink ttyS1 ttyAMA1"        # on this ARM board the 2nd UART is ttyAMA1
} > build/debugfs.cmds
debugfs -w -f build/debugfs.cmds build/rootfs.ext4 > build/debugfs.log 2>&1
rm -rf build/rootfs
e2fsck -fn build/rootfs.ext4 > /dev/null && echo "image ready: build/rootfs.ext4"
