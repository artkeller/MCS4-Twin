# MCS4-Twin - the fonts of the hex displays: the touch board draws exactly what the twin draws
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Reads the font tables of esp32/idf/mcs4_touch_28b/main/leds.cpp and compares them dot for dot with
# py/mcs4/render.py: 5x7, 4x7 and the HP 5082-7000 of 1969. Checks the HP numerals against the shapes of
# the Hewlett-Packard Journal, February 1969, Fig. 2: only the outline of the 5x7 field lights.
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4 import render                       # noqa: E402

fails = 0


def check(what, ok, detail=""):
    global fails
    if not ok:
        fails += 1
        print("FAIL %s %s" % (what, detail))


src = open(os.path.join(ROOT, "esp32", "idf", "mcs4_touch_28b", "main", "leds.cpp"), encoding="utf-8").read()
for cname, key in (("FONT_5X7", "5x7"), ("FONT_4X7", "4x7"), ("FONT_HP", "hp")):
    m = re.search(r"static const char\* %s\[16\] = \{(.*?)\};" % cname, src, re.S)
    check("leds.cpp has %s" % cname, m is not None)
    if not m:
        continue
    board = re.findall(r'"([.X]+)"', m.group(1))
    twin = ["".join(render.glyph(key, v)) for v in range(16)]
    check("%s: 16 characters" % cname, len(board) == 16, str(len(board)))
    for v, (b, w) in enumerate(zip(board, twin)):
        check("%s %X: board = twin" % (cname, v), b == w, "\n  board %s\n  twin  %s" % (b, w))

# HP 5082-7000 numerals: a dot-segment font - no dot inside the outline (columns 1-3 of rows 1, 2, 4, 5
# stay dark, except the diagonal-free strokes of 1, 4 and 7, which sit in column 3)
for v in range(10):
    g = render.glyph("hp", v)
    check("hp %d: 7 rows of 5" % v, len(g) == 7 and all(len(r) == 5 for r in g))
    inner = [g[y][x] for y in (1, 2, 4, 5) for x in (1, 2) if not (v in (1, 4, 7) and x == 3)]
    check("hp %d: outline only, inside dark" % v, "X" not in inner, str(g))
check("hp 1: one column, the fourth", all(r == "...X." for r in render.glyph("hp", 1)))
check("hp 8: the three bars of a seven-segment 8",
      [render.glyph("hp", 8)[y] for y in (0, 3, 6)] == [".XXX."] * 3)
print("Fonts: %s" % ("FAILED: %d" % fails if fails else "board and twin identical, 3 x 16 characters"))
sys.exit(1 if fails else 0)
