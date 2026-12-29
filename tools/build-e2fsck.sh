#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# e2fsck 1.47.2 for the recovery, in recovery/root/sbin where it replaces the 1.43.3 of Android 9. That one refuses the
# /data of Android 15 (casefold, verity, stable_inodes: "unsupported feature(s)"). Built with the NDK for the Android 9
# libc of the recovery: the Android.bp files of newer e2fsprogs do not work in the Android 9 build system.
# X605F_NDK: folder of an NDK r26d, downloaded when it is not set. Not ANDROID_NDK, that GitHub sets to its own NDK.
set -euo pipefail
cd "$(dirname "$0")/.."
rev=c3cce4a07efefc62bc7fc57a678cb870af27d0f2 # v1.47.2
out=$PWD/recovery/root/sbin/e2fsck
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
if [ -z "${X605F_NDK:-}" ]; then
  curl -fLSs --retry 4 --retry-all-errors -o "$tmp/ndk.zip" https://dl.google.com/android/repository/android-ndk-r26d-linux.zip
  echo "eefeafe7ccf177de7cc57158da585e7af119bb7504a63604ad719e4b2a328b54  $tmp/ndk.zip" | sha256sum -c --quiet
  unzip -q "$tmp/ndk.zip" 'android-ndk-r26d/toolchains/*' -d "$tmp"
  rm "$tmp/ndk.zip"
  X605F_NDK=$tmp/android-ndk-r26d
fi
bin=$X605F_NDK/toolchains/llvm/prebuilt/linux-x86_64/bin
git -C "$tmp" init -q src
git -C "$tmp/src" fetch -q --no-tags --depth=1 https://github.com/tytso/e2fsprogs.git "$rev"
git -C "$tmp/src" checkout -q --detach "$rev"
mkdir "$tmp/build"
cd "$tmp/build"
{
  CC=$bin/aarch64-linux-android28-clang AR=$bin/llvm-ar RANLIB=$bin/llvm-ranlib STRIP=$bin/llvm-strip CFLAGS=-Os \
    LDFLAGS=-Wl,--dynamic-linker=/sbin/linker64 "$tmp/src/configure" --host=aarch64-linux-android --disable-nls \
    --disable-fuse2fs --disable-debugfs --disable-imager --disable-defrag --disable-uuidd --disable-tdb --without-libarchive &&
  make -j"$(nproc)" libs &&
  make -j"$(nproc)" -C e2fsck e2fsck
} > "$tmp/build.log" 2>&1 || { tail -40 "$tmp/build.log" >&2; exit 1; }
mkdir -p "$(dirname "$out")"
"$bin/llvm-strip" -o "$out" e2fsck/e2fsck
chmod 755 "$out"
# Only what the recovery has: its linker and the libraries of the C library
# (no grep -q: it stops at the first match, and an LLVM tool that is still writing then exits with 74)
"$bin/llvm-readelf" -l "$out" | grep 'interpreter: /sbin/linker64\]' >/dev/null
! "$bin/llvm-readelf" -d "$out" | grep NEEDED | grep -vE '\[(libc|libm|libdl)\.so\]' || { echo "e2fsck needs other libraries" >&2; exit 1; }
grep -aq '1\.47\.2' "$out"
ls -l "$out"
