#!/usr/bin/env bash
# MCS4-Twin - builds and runs the PC test of the touch interface (LVGL, emulator cores, simulated taps)
# Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Uses LVGL from esp32/idf/deps/lvgl (fetched at the pinned version if missing) and a C/C++ compiler.
# LVGL is compiled once into build/touch_ui/lvgl and reused. Screenshots: build/touch_ui/*.png
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HERE="$ROOT/tests/touch_ui"
OUT="$ROOT/build/touch_ui"
LV="$ROOT/esp32/idf/deps/lvgl"
LVGL_TAG="v9.2.2"
LVGL_COMMIT="7f07a129e8d77f4984fff8e623fd5be18ff42e74"
CC="${CC:-$(command -v gcc || command -v clang)}"
CXX="${CXX:-$(command -v g++ || command -v clang++)}"

if [ ! -d "$LV/.git" ]; then
    mkdir -p "$(dirname "$LV")"
    git clone -q --depth 1 --branch "$LVGL_TAG" https://github.com/lvgl/lvgl.git "$LV" 2>/dev/null ||
        { echo "Touch interface on the PC: skipped (LVGL $LVGL_TAG not available)"; exit 0; }
fi
[ "$(git -C "$LV" rev-parse HEAD)" = "$LVGL_COMMIT" ] || { echo "LVGL in $LV is not $LVGL_TAG"; exit 1; }

mkdir -p "$OUT/lvgl"
FLAGS="-O1 -DLV_CONF_INCLUDE_SIMPLE -I$HERE -I$LV"
STAMP="$OUT/lvgl/.built-$LVGL_COMMIT-$(md5sum "$HERE/lv_conf.h" | cut -c1-12)"
if [ ! -f "$STAMP" ]; then
    rm -f "$OUT/lvgl/"*.o "$OUT/lvgl/".built-* "$OUT/liblvgl.a"
    find "$LV/src" -name '*.c' | while read -r f; do
        echo "$f"
    done | xargs -P "$(nproc)" -I{} sh -c 'o="'"$OUT"'/lvgl/$(echo "{}" | md5sum | cut -c1-12).o"; '"$CC $FLAGS"' -c "{}" -o "$o"'
    ar rcs "$OUT/liblvgl.a" "$OUT/lvgl/"*.o
    touch "$STAMP"
fi
MAIN="$ROOT/esp32/idf/mcs4_touch_28b/main"
$CC -O1 -DLV_CONF_INCLUDE_SIMPLE -I"$HERE" -I"$LV" -c "$MAIN/font_keys_30.c" -o "$OUT/font_keys_30.o"
$CC -O1 -DLV_CONF_INCLUDE_SIMPLE -I"$HERE" -I"$LV" -c "$MAIN/img_splash.c" -o "$OUT/img_splash.o"
$CC -O1 -DLV_CONF_INCLUDE_SIMPLE -I"$HERE" -I"$LV" -c "$MAIN/font_ui_14.c" -o "$OUT/font_ui_14.o"
$CC -O1 -DLV_CONF_INCLUDE_SIMPLE -I"$HERE" -I"$LV" -c "$MAIN/font_keys_22.c" -o "$OUT/font_keys_22.o"
$CC -O1 -DLV_CONF_INCLUDE_SIMPLE -I"$HERE" -I"$LV" -c "$MAIN/font_paper_18.c" -o "$OUT/font_paper_18.o"
$CC -O1 -DLV_CONF_INCLUDE_SIMPLE -I"$HERE" -I"$LV" -c "$MAIN/font_gold_14.c" -o "$OUT/font_gold_14.o"
$CC -O1 -DLV_CONF_INCLUDE_SIMPLE -I"$HERE" -I"$LV" -c "$MAIN/font_sup_22.c" -o "$OUT/font_sup_22.o"
$CXX -O1 -std=c++17 -DLV_CONF_INCLUDE_SIMPLE -I"$HERE" -I"$HERE/stubs" -I"$LV" -I"$MAIN" -I"$ROOT/cpp" \
    "$HERE/host_ui.cpp" "$MAIN/ui.cpp" "$MAIN/leds.cpp" "$MAIN/zoom.cpp" "$MAIN/chart.cpp" "$OUT/font_keys_30.o" "$OUT/font_keys_22.o" "$OUT/font_paper_18.o" "$OUT/font_ui_14.o" "$OUT/font_gold_14.o" "$OUT/font_sup_22.o" "$OUT/img_splash.o" "$OUT/liblvgl.a" -lm \
    -o "$OUT/touch_ui_test"
"$OUT/touch_ui_test" "$OUT"
python3 - "$OUT" <<'PY' 2>/dev/null || true
import sys, os, zlib, struct
out = sys.argv[1]
for name in ("touch_splash", "touch_calc8_hp", "touch_splash_zoom", "touch_board_fine", "touch_landscape", "touch_calc8", "touch_calc8_error", "touch_calc7", "touch_calc7_error", "touch_calc10e", "touch_calc10e_s", "touch_calc10e_sp", "touch_calc10sc", "touch_calc10sc_f", "touch_landscape_10e", "touch_board", "touch_141pf", "touch_141vm",
             "touch_about"):
    p = os.path.join(out, name + ".ppm")
    if not os.path.exists(p):
        continue
    data = open(p, "rb").read()
    header, body = data.split(b"\n255\n", 1)
    w, h = map(int, header.split()[1:3])
    raw = b"".join(b"\0" + body[y * w * 3:(y + 1) * w * 3] for y in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + \
          chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    open(os.path.join(out, name + ".png"), "wb").write(png)
    os.remove(p)
PY
