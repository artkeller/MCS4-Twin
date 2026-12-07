#!/bin/sh
# MCS4-Twin - build and test: stop the twin running on the port (also one from another folder
# or an older release), assemble, distribute the ROM images, draw the schematics, test,
# write the SBOM and its report and the static page for GitHub Pages, then start the twin of this folder.
# Version: P1V1R14 | Magic: MCS4TWIN-P1V1R14-20261207 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Options:  --no-start   neither stop nor start the twin (e.g. in CI)
#           --no-report  write the SBOM, but no HTML report
#           --offline    report only from the local cache of the web libraries
#           --relock     download the web libraries of the report again and rewrite the lock
# Needs python3; the twin comparison also needs g++ or clang++.
# Writes only into this folder and never asks for elevated rights.
set -e
cd "$(dirname "$0")"
NOSTART=0; NOREPORT=0; REPORTOPT=""
for a in "$@"; do
    case "$a" in
        --no-start) NOSTART=1 ;;
        --no-report) NOREPORT=1 ;;
        --offline) REPORTOPT="$REPORTOPT --offline" ;;
        --relock) REPORTOPT="$REPORTOPT --relock" ;;
        *) echo "Unknown option: $a (known: --no-start --no-report --offline --relock)"; exit 2 ;;
    esac
done
[ $NOSTART -eq 1 ] || ./service.sh stop

echo "== assemble the firmwares"
(cd py && python3 -m mcs4.asm ../asm/calc8.asm -o ../build)
(cd py && python3 -m mcs4.asm ../asm/calc8s.asm -o ../build)
(cd py && python3 -m mcs4.asm ../asm/calc7.asm -o ../build)
cp build/calc8_rom.h build/calc8s_rom.h build/calc7_rom.h cpp/
cp build/calc8_rom.h cpp/mcs4.hpp cpp/calc8_board.hpp esp32/mcs4_calc8_serial/

echo "== documents"
python3 py/make_schematic.py docs
python3 -c "import sys; sys.path.insert(0, 'py'); from mcs4 import content as c, MAGIC, VERSION
for lang, name in (('en', 'DESIGN_STUDY.md'), ('de', 'DESIGN_STUDY.de.md'), ('ja', 'DESIGN_STUDY.ja.md')):
    open('docs/' + name, 'w', encoding='utf-8', newline='\n').write(c.design_markdown(VERSION + ' | Magic ' + MAGIC, lang))
print('written: docs/DESIGN_STUDY.md, .de.md, .ja.md')"
cp web/lab.gif assets/lab.gif          # picture at the top of the README
python3 packaging/make_site.py        # static landing page for GitHub Pages: build/site/
if command -v rsvg-convert >/dev/null 2>&1; then
    for v in calc8 calc8s calc7; do
        rsvg-convert docs/${v}_schematic.svg -o docs/${v}_schematic.png
    done
fi

echo "== tests"
python3 tests/test_calc8.py
python3 tests/test_calc7.py
python3 tests/test_twin_server.py
CXX=$(command -v g++ || command -v clang++ || true)
if [ -n "$CXX" ]; then
    python3 tests/test_twins.py
    "$CXX" -std=c++11 -O2 -Itests/arduino_mock -Iesp32/mcs4_calc8_serial -x c++ \
        tests/arduino_mock/run_sketch.cpp -o build/sketch_host
    OUT=$(./build/sketch_host "12*34=")
    rm -f build/sketch_host
    case "$OUT" in
        *"[ 00000408]"*) echo "ESP sketch on the PC (simulated clock): 12*34= gives 408" ;;
        *) echo "FAIL: the ESP sketch does not give 408"; exit 1 ;;
    esac
else
    echo "No C++ compiler found: twin comparison and sketch test skipped"
fi

echo "== SBOM"
python3 packaging/sbom.py
if [ $NOREPORT -eq 0 ]; then
    # the report is a convenience: if it cannot be made (e.g. no network), the build still passes
    python3 packaging/report.py $REPORTOPT || echo "SBOM report not written (see above); the SBOM itself is complete"
fi

# all passed: (re)start the twin so that http://127.0.0.1:4004/ shows this release
if [ $NOSTART -eq 1 ]; then
    echo "Twin not started (--no-start). Start: ./service.sh start"
else
    ./service.sh restart
fi
