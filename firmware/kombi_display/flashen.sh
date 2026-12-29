#!/bin/bash
# Uebersetzen und aufspielen. Aufruf: ./flashen.sh [grafik]   (grafik = auch assets.bin schreiben, noetig nach Designaenderungen)
# Pfad zum esptool ggf. mit ESPTOOL=... setzen.
set -e
cd "$(dirname "$0")"; B=${BUILD:-/tmp/kombi_build}; P=${PORT:-$(ls /dev/cu.usbmodem* | head -1)}
T=${ESPTOOL:-$(ls -d ~/Library/Arduino15/packages/esp32/tools/esptool_py/*/esptool | tail -1)}
arduino-cli compile -b esp32:esp32:esp32p4:CDCOnBoot=default,FlashSize=32M,PartitionScheme=app5M_little24M_32MB,ChipVariant=postv3,PSRAM=enabled --build-path "$B" .
N="$B/kombi_display.ino"
"$T" --chip esp32p4 -p "$P" -b 921600 write-flash --flash-size 32MB 0x2000 "$N.bootloader.bin" 0x8000 "$N.partitions.bin" 0x10000 "$N.bin" ${1:+0x410000 assets.bin}
