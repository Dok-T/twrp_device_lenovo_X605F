#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Correct the memory areas in the device trees of the prebuilt kernel.

The bootloader of the tablet loads the ramdisk at 0x83600000. The device trees
of the prebuilt kernel remove 0x83300000-0x86800000 from the memory, ramdisk
included, and the kernel panics when it unpacks it. Keep only 1 MiB for the
kernel log of a crash and what the Lenovo device tree reserves.

The 4.19 kernel writes its log in the same 1 MiB: give ramoops the sizes of
its device tree, to read the log of a crash in /sys/fs/pstore.

The kernel gives every battery the profile of another one, 7000 mAh. Put the
one of the tablet there, "4850mah_0k" of the Lenovo kernel and of our 4.19: the
percentage is the same as in Android, and the fuel gauge keeps its state
instead of a new start at each change between Android and TWRP.

The kernel itself is not changed, and nothing moves in the device trees.
"""
import hashlib
import struct
import sys

ORIGINAL = "7fdf239fbb77cb9649d351d51b42e7cc809f38dc"  # Git blobs
FIXED = "2fca0e32eb8f3582d7322c8616cf138b200f434a"
COUNT = 36  # device trees with these areas, the two of the SDA450 included
BATTERIES = 27  # device trees with the battery profile, the two of the SDA450 included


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

BATTERY_NODE = b"qcom,itech-3000mah"
BATTERY = {
    b"qcom,nom-batt-capacity-mah": struct.pack(">I", 4850),
    b"qcom,battery-beta": struct.pack(">I", 3380),
    b"qcom,battery-type": b"4850mah_0k".ljust(14, b"\0"),
    b"qcom,chg-rslow-comp-c1": struct.pack(">I", 2620265),
    b"qcom,chg-rslow-comp-c2": struct.pack(">I", 2892360),
    b"qcom,chg-rs-to-rslow": struct.pack(">I", 603378),
    b"qcom,chg-rslow-comp-thr": struct.pack(">I", 0x99),
    b"qcom,checksum": struct.pack(">I", 0xB270),
    b"qcom,fg-profile-data": bytes.fromhex("""
        DE 83 8F 7C BB 80 3A 76 3B 83 A6 73 71 84 22 81 1D 82 2B 9B 2E BF ED D0 75 0F FC 83 7F 7D 8F 81
        0C 7C 33 83 E9 79 23 8C 96 88 25 82 DD 9B 78 C4 07 D3 69 0D 79 13 1E 59 14 70 29 FC 4C 46 14 36
        56 42 00 00 C5 47 D1 40 1D 36 00 00 00 00 00 00 00 00 00 00 84 69 A5 68 E2 6A 49 83 54 74 93 63
        C5 5A E6 7A B2 6F 7A 63 2F 74 AB A0 1D BA 60 BD 5D A0 71 0C 28 00 FF 36 F0 11 30 03 00 00 00 0C"""),
}


def change_battery(data, tree):
    """Write the battery profile in the device tree at this offset. False if it has no battery."""
    _, _, struct_at, strings_at = struct.unpack_from(">4I", data, tree)
    at, inside, left = tree + struct_at, False, dict(BATTERY)
    while True:
        token = struct.unpack_from(">I", data, at)[0]
        at += 4
        if token == 1:  # node
            name = bytes(data[at:data.index(b"\0", at)])
            inside = name == BATTERY_NODE
            at += (len(name) + 4) & ~3
        elif token == 2:  # end of a node
            if inside:
                if left:
                    sys.exit(f"Unexpected battery: {list(left)}")
                return True
        elif token == 3:  # property
            size, name_at = struct.unpack_from(">2I", data, at)
            name_at += tree + strings_at
            name = bytes(data[name_at:data.index(b"\0", name_at)])
            if inside and name in left:
                value = left.pop(name)
                if len(value) != size:
                    sys.exit(f"Unexpected size: {name}")
                data[at + 8:at + 8 + size] = value
            at += 8 + ((size + 3) & ~3)
        elif token == 9:  # end of the device tree
            return False


def change_batteries(data):
    data, tree, count = bytearray(data), data.index(b"\xd0\x0d\xfe\xed", len(data) // 4), 0
    while tree < len(data):
        magic, size = struct.unpack_from(">2I", data, tree)
        if magic != 0xD00DFEED:
            sys.exit("Unexpected end of the device trees")
        count += change_battery(data, tree)
        tree += size
    if count != BATTERIES:
        sys.exit(f"Unexpected device trees: {count} batteries")
    return bytes(data)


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
    data = change_batteries(data)
    if blob(data) != FIXED:
        sys.exit(f"Unexpected result: {blob(data)}")
    with open(path, "wb") as f:
        f.write(data)


main(sys.argv[1])
