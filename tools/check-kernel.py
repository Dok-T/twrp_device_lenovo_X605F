#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify the 4.19 release before use and again inside the final recovery."""
import hashlib
from pathlib import Path
import struct
import sys
import zlib

# Dok-T/android_kernel_lenovo_X605F 4.19, 672955457a28c1c208c2b39457d1887dde714d18.
# latest-4.19 moves. Never silently pick up a new kernel or an overclock build.
KERNEL = "d5d87c304612efeddefe45a05ac1e10d005ebadbed754b38b3f140f82e5d70e4"
DTBS = [
    ("sda450-x605f", "defaa71ba2c0619cf7b72e915fecadeb9e91904f3249c97e46d88f48c9a3fad1"),
    ("sdm450-x605l", "4ea2a588dd4879f460a48052520a0adc790f6e6f72d818af2502b0de8c0525b8"),
]


def check(ok, message):
    if not ok:
        sys.exit("Error: " + message)


def check_kernel(data):
    check(hashlib.sha256(data).hexdigest() == KERNEL, "expected standard 4.19 r54 Image.gz-dtb")
    stream = zlib.decompressobj(31)
    kernel = stream.decompress(data)
    check(stream.eof and kernel[56:60] == b"ARM\x64", "invalid ARM64 image")
    offset, size = struct.unpack_from("<QQ", kernel, 8)
    end = 0x80000000 + offset + max(size, len(kernel))
    check(offset == 0x80000 and size and end <= 0x83300000, "kernel overlaps ramoops")
    config = zlib.decompress(kernel[kernel.index(b"IKCFG_ST") + 8:], 31).splitlines()
    for flag in ("EXT4_FS", "UNICODE", "RD_GZIP", "PSTORE_RAM", "USB_CONFIGFS_F_FS",
                 "USB_CONFIGFS_F_MTP", "FB_MSM_MDSS", "TOUCHSCREEN_FTS_FT8201_M10"):
        check(f"CONFIG_{flag}=y".encode() in config, "missing " + flag)
    trees = stream.unused_data
    for name, digest in DTBS:
        length = struct.unpack_from(">I", trees, 4)[0]
        check(hashlib.sha256(trees[:length]).hexdigest() == digest, "unexpected DTB: " + name)
        trees = trees[length:]
    check(not trees, "extra kernel data")
    print(f"4.19 r54: {len(data)} bytes, kernel end {end:#x}, both device trees verified")


def check_recovery(data):
    check(data[:8] == b"ANDROID!" and len(data) <= 67108864, "invalid recovery size or magic")
    ks, _, rs, _, second, _, _, page, version = struct.unpack_from("<9I", data, 8)
    check(page == 2048 and version == 0 and not second, "unexpected boot header")
    check(b"androidboot.usbconfigfs=true" in data[64:576].split(), "USB ConfigFS missing")
    check_kernel(data[page:page + ks])
    # The Lenovo bootloader relocates the ramdisk to 0x83600000.
    start = page + (ks + page - 1) // page * page
    check(0 < rs <= 0xf00000 and start + rs <= len(data), "ramdisk truncated or overlaps other_ext")
    stream = zlib.decompressobj(31)
    cpio = stream.decompress(data[start:start + rs])
    check(stream.eof and cpio.startswith(b"070701") and b"TRAILER!!!\0" in cpio, "invalid ramdisk")
    # e2fsck of tools/build-e2fsck.sh, not the 1.43.3 of Android 9
    check(b"1.47.2\0" in cpio, "ramdisk without e2fsck 1.47.2")
    for marker in (b"etc/twrp.fstab\0", b"/by-name/userdata", b"init.recovery.usb.rc\0",
                   b"write /config/usb_gadget/g1/UDC 7000000.dwc3", b"sbin/recovery\0"):
        check(marker in cpio, f"ramdisk missing {marker!r}")
    print(f"Recovery: {len(data)} bytes, ramdisk {rs} bytes, end {0x83600000 + rs:#x}")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        check_kernel(Path(sys.argv[1]).read_bytes())
    elif len(sys.argv) == 3 and sys.argv[1] == "--recovery":
        check_recovery(Path(sys.argv[2]).read_bytes())
    else:
        sys.exit("usage: check-kernel.py [--recovery] FILE")
