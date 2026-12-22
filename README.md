# TB-X605F · TWRP

Based on [TeamWin android-9.0](https://github.com/TeamWin/android_device_lenovo_X605F/tree/c67d183eef7e84855309aa9f9e3e30a51a855914) by Yahoo-Mike. Upstream licensing remains applicable. This is an experimental independent build.

Run Actions manually or include `[build]` in a push to main or twrp. The job restores the TeamWin kernel and decryption binaries at their recorded hashes and syncs Omni twrp-9.0 with the TeamWin commonsys dependency. The recovery uses the TeamWin prebuilt kernel, independently of the experimental 4.19 tree. `tools/fix-kernel-dtb.py` corrects the memory areas in its device trees: the bootloader loads the ramdisk at 0x83600000, which they removed from the memory. The kernel log of a 4.19 crash can be read in `/sys/fs/pstore`. Each successful build becomes a public prerelease `twrp-build-<run>`, as LibreHU publishes its TWRP builds; `publish-existing.yml` publishes a build of the last 14 days again from its artifact. TWRP shows the build number and commit in its version (`X605F-b<run>-<commit>`). No flash.

Local builds need `bash tools/restore-prebuilts.sh` from this tree first. CI checks the 64 MiB image limit and retains the log and images for 14 days.

# TWRP device tree for Lenovo Smart Tab M10 wifi (TB-X605F)

## Release info
This is an unoffical build.  Install at your own risk.

For more information, see the [XDA Developer's thread](https://forum.xda-developers.com/thinkpad-tablet/development/recovery-twrp-3-3-x-lenovo-smart-tab-m10-t4005859) . 

### About Device

![Lenovo Smart Tab M10](https://static.lenovo.com/ww/campaigns/2019/smarttab/lenovo-smart-tab-gallery-5.jpg "Lenovo Smart Tab M10 (TB-X605F)")

Recovery Device Tree for Lenovo Tab/Smart Tab M10 wifi (TB-X605F)
=================================================================
Component   | Specs
-------:|:-------------------------
Chipset| Qualcomm Snapdragon 450 (SDM450)
CPU | ARM Cortex-A53, Octa-Core, 1.8 GHz
GPU     | Qualcomm Adreno 506, 650 MHz
Memory  | 3 GB (soldered)
Shipped Android Version | 8.0 (Oreo), upgrade to 9.0 (Pie)
Storage | 32 GB (eMPC)
MicroSD | Up to 256 GB
Battery | 4850 mAh, Li-Po (non-removable)
Display | 1920x1200 pixels, 10.1", 224 px/in
Front Camera | 2.0 MP, fixed focus
Rear Camera  | 5.0 MP, auto focus
Wifi | dual band, 802.11a/ac/b/g/n 802.11n 5GHz
Bluetooth | v4.2
USB | USB-C charging/storage/OTG
Release Date | August 2018


To build:

```
. build/envsetup.sh
lunch omni_X605F-eng
mka recoveryimage
```
