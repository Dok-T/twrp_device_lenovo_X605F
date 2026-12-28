#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
cd "$(dirname "$0")/.."
rev=c67d183eef7e84855309aa9f9e3e30a51a855914
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
git -C "$tmp" init -q
git -C "$tmp" fetch --no-tags --depth=1 https://github.com/TeamWin/android_device_lenovo_X605F.git "$rev"
test "$(git -C "$tmp" rev-parse FETCH_HEAD)" = "$rev"
# Only the recovery userspace comes from TeamWin. The 3.18 DTB fixes do
# not apply to the independently built X605F 4.19 kernel.
url=https://github.com/Dok-T/android_kernel_lenovo_X605F/releases/download/latest-4.19
curl -fLSs --retry 4 --retry-all-errors "$url/Image.gz-dtb" -o "$tmp/Image.gz-dtb"
python3 tools/check-kernel.py "$tmp/Image.gz-dtb"
install -D -m 644 "$tmp/Image.gz-dtb" prebuilt/Image.gz-dtb
while read -r sha file; do
  mkdir -p "$(dirname "$file")"
  if [[ ! -e "$file" ]]; then
    git -C "$tmp" show "$rev:$file" > "$tmp/blob"
    test "$(git hash-object "$tmp/blob")" = "$sha"
    install -m 755 "$tmp/blob" "$file"
  fi
  test "$(git hash-object "$file")" = "$sha" || { echo "Unexpected blob: $file"; exit 1; }
done <<'FILES'
84507af1800155deecb9cdaaf3d6635b79ede2fb recovery/root/sbin/android.hardware.gatekeeper@1.0-service-qti
f9185eaae65da6cd9ccf753f5e7a45f099092a20 recovery/root/sbin/android.hardware.keymaster@3.0-service-qti
468a6688c123aebc7868a3cf3c4539c02fdca6d9 recovery/root/sbin/libicuuc.so
e4ee09b03398f6e478dfad0fc248ee378e091233 recovery/root/sbin/libxml2.so
5b3268ac48e6cedf10a67f32bda3833de3d3941b recovery/root/sbin/linker64
8fb5cc7fa56b4371c07bf8c068b7f99748097338 recovery/root/sbin/qseecomd
95e43bfae6846feb93195c45ebbad20e2c1d5978 recovery/root/vendor/lib64/hw/android.hardware.gatekeeper@1.0-impl-qti.so
91ba1c8f9c0262bb1976e2f8f1bca19c3aa3b18d recovery/root/vendor/lib64/hw/android.hardware.keymaster@3.0-impl-qti.so
c9990da60a459b05f93e15f4a2ebddf3ef5dc415 recovery/root/vendor/lib64/hw/gatekeeper.msm8953.so
7631c43d65d868f640c1ced2903382f52ae6db59 recovery/root/vendor/lib64/hw/keystore.msm8953.so
5b8219d7e618b1242785dcc5b42887de7fa82280 recovery/root/vendor/lib64/libGPreqcancel.so
0794cb1e5abe94b321d3467741e48d5037fb5819 recovery/root/vendor/lib64/libGPreqcancel_svc.so
f695da04dc73041752399e38da3341996a37b45e recovery/root/vendor/lib64/libQSEEComAPI.so
b1a6aaf24322eb64d0d6be38d212bfdaa578ae3a recovery/root/vendor/lib64/libdiag.so
e47ce5a9490050db9f58e85c5bc6d32bc22b6ba2 recovery/root/vendor/lib64/libdrmfs.so
4d1c7508b45f279d554d42036fa7036ddf565651 recovery/root/vendor/lib64/libdrmtime.so
2a1bfc708d94e271bd2a49c86682093c36028a21 recovery/root/vendor/lib64/libion.so
722ccfa52286087e65a59b87fa2efe153f63bd0b recovery/root/vendor/lib64/libkeymasterdeviceutils.so
829ebd0bea911b09cb4ed01e280c54880fe154c7 recovery/root/vendor/lib64/libqisl.so
83a7d07cd076f4f3037c639de2c7f0f8c3526b5a recovery/root/vendor/lib64/librpmb.so
0536bf6f12c5fe9b8f50095380b494d9cac8aa30 recovery/root/vendor/lib64/libsecureui.so
f7d697ca5bd3b54474fec8c018c5ca75391655bc recovery/root/vendor/lib64/libssd.so
FILES
