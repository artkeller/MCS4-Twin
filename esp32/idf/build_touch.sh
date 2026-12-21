#!/usr/bin/env bash
# MCS4-Twin - builds the touch version for the Waveshare ESP32-S3-Touch-LCD-2.8B
# Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Needs ESP-IDF 5.5 for the esp32s3 (IDF_PATH set, idf.py on the PATH, e.g. after ". $IDF_PATH/export.sh").
# Fetches LVGL at a pinned version into esp32/idf/deps (not part of the repository), builds, and writes
# one merged image to flash at address 0 plus its SHA-256 into esp32/idf/dist, and the same into firmware/
# (tracked in Git: GitHub Pages flashes it, the twin serves it).
#
#   esp32/idf/build_touch.sh            build
#   esp32/idf/build_touch.sh --flash    build, then write to /dev/ttyACM0 (or ESPPORT)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PROJ="$HERE/mcs4_touch_28b"
DEPS="$HERE/deps"
DIST="$HERE/dist"
LVGL_TAG="v9.2.2"
LVGL_COMMIT="7f07a129e8d77f4984fff8e623fd5be18ff42e74"
VERSION="$(sed -n 's/^#define MCS4_VERSION "\(.*\)"/\1/p' "$HERE/../../cpp/mcs4.hpp")"

command -v idf.py >/dev/null || { echo "idf.py not found: set up ESP-IDF 5.5 first (see docs/ESP32_S3_TOUCH_28B.md)"; exit 1; }

# 1. LVGL, pinned
if [ ! -d "$DEPS/lvgl/.git" ]; then
    mkdir -p "$DEPS"
    git clone -q --depth 1 --branch "$LVGL_TAG" https://github.com/lvgl/lvgl.git "$DEPS/lvgl"
fi
got="$(git -C "$DEPS/lvgl" rev-parse HEAD)"
[ "$got" = "$LVGL_COMMIT" ] || { echo "LVGL in $DEPS/lvgl is $got, expected $LVGL_COMMIT ($LVGL_TAG)"; exit 1; }

# 2. build
cd "$PROJ"
# a changed sdkconfig.defaults must reach the build: the generated sdkconfig is made anew from it
if [ -f sdkconfig ] && [ sdkconfig.defaults -nt sdkconfig ]; then rm -f sdkconfig; fi
[ -f sdkconfig ] || idf.py set-target esp32s3 >/dev/null
idf.py build

# 3. one image for address 0
mkdir -p "$DIST"
OUT="$DIST/mcs4_touch_28b_${VERSION}.bin"
( cd build && python3 -m esptool --chip esp32s3 merge-bin -o "$OUT" @flash_args >/dev/null )
( cd "$DIST" && sha256sum "$(basename "$OUT")" > "$(basename "$OUT").sha256" )
echo "Image: $OUT ($(stat -c %s "$OUT") bytes)"
cat "$OUT.sha256"

# 4. the release image into the repository: firmware/ holds exactly the current one (GitHub Pages flashes it)
FW="$HERE/../../firmware"
mkdir -p "$FW"
for old in "$FW"/mcs4_touch_28b_*.bin "$FW"/mcs4_touch_28b_*.bin.sha256; do
    case "$old" in *"_${VERSION}.bin"|*"_${VERSION}.bin.sha256") ;; *) [ -f "$old" ] && rm -- "$old" ;; esac
done
cp "$OUT" "$OUT.sha256" "$FW/"
echo "Release image: firmware/$(basename "$OUT")"

if [ "${1:-}" = "--flash" ]; then
    PORT="${ESPPORT:-/dev/ttyACM0}"
    python3 -m esptool --chip esp32s3 -p "$PORT" -b 921600 write-flash 0x0 "$OUT"
fi
