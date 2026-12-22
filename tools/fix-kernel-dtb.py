#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Correct the memory areas in the device trees of the prebuilt kernel.

The bootloader of the tablet loads the ramdisk at 0x83600000. The device trees
of the prebuilt kernel remove 0x83300000-0x86800000 from the memory, ramdisk
included, and the kernel panics when it unpacks it. Keep only 1 MiB for the
kernel log of a crash and what the Lenovo device tree reserves.

The 4.19 kernel writes its log in the same 1 MiB: give ramoops the sizes of
its device tree, to read the log of a crash in /sys/fs/pstore.

The kernel itself is not changed, and nothing moves in the device trees.
"""
import hashlib
import struct
import sys

ORIGINAL = "7fdf239fbb77cb9649d351d51b42e7cc809f38dc"  # Git blobs
FIXED = "24afa1e5fc74f97fd4e3b7c0065461204d479c24"
COUNT = 36  # device trees with these areas, the two of the SDA450 included


def reg(base, size):
    return struct.pack(">4I", 0, base, 0, size)


GAP = b" " * 29
OLD_ARGS = GAP.join((b"ramoops.mem_address=0x83300000", b"ramoops.mem_size=0x800000", b"ramoops.ecc=1",
                     b"ramoops.console_size=0x20000"))
NEW_ARGS = (b"ramoops.mem_address=0x83300000 ramoops.mem_size=0x100000 ramoops.ecc=0 ramoops.console_size=0x80000"
            b" ramoops.record_size=0x20000 ramoops.pmsg_size=0x20000 ramoops.ftrace_size=0").ljust(len(OLD_ARGS))

CHANGES = (
    ("pstore", reg(0x83300000, 0x800000), reg(0x83300000, 0x100000)),
    ("other_ext", reg(0x83B00000, 0x2D00000), reg(0x84500000, 0x2300000)),
    ("bootargs", OLD_ARGS, NEW_ARGS),
)


def blob(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def main(path):
    with open(path, "rb") as f:
        data = f.read()
    if blob(data) == FIXED:
        return
    if blob(data) != ORIGINAL:
        sys.exit(f"Unexpected kernel: {path}")
    for name, old, new in CHANGES:
        if data.count(old) != COUNT:
            sys.exit(f"Unexpected device trees: {name}")
        data = data.replace(old, new)
    if blob(data) != FIXED:
        sys.exit(f"Unexpected result: {blob(data)}")
    with open(path, "wb") as f:
        f.write(data)


main(sys.argv[1])
