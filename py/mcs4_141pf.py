#!/usr/bin/env python3
# MCS4-Twin - Busicom 141-PF in the terminal: the original ROM, our printer model, the paper strip as text
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
#   python3 py/mcs4_141pf.py "12.3*4.56="                    floating point (FL)
#   python3 py/mcs4_141pf.py --dp 2 --round 5/4 "40/6="       two decimals, rounded
#   python3 py/mcs4_141pf.py "15.3+56.789-3.456+=" --dp 3     negative totals print in red
#   python3 py/mcs4_141pf.py --keys                           the keys and how to write them
#
# Keys: digits . + - * / = % and the brackets [CM] [RM] [M+] [M-] [M=+] [M=-] [SQRT] [DIAMOND]
# [EX] [CE] [C] [S] [00]; x and : are accepted for * and /. Like the real machine, + and - are
# adding-machine keys: each number carries its sign ("2+3-4+=" is 2 - 3 + 4).
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcs4.board_141pf import Busicom141PF, KEYMAP, PANEL_KEYS, DP_POSITIONS, ROUNDING  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RED, OFF = "\033[31m", "\033[0m"


def strip(lines, color):
    out = ["  +" + "-" * 22 + "+"]
    for l in lines:
        body = " " + l.text() + " "
        if l.red and color:
            body = RED + body + OFF
        out.append("  |" + body + "|")
    out.append("  +" + "-" * 22 + "+")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Busicom 141-PF: the original ROM on the twin, printed as text.")
    ap.add_argument("keys", nargs="*", help="key sequence(s), e.g. \"12.3*4.56=\"")
    ap.add_argument("--dp", type=int, default=0, choices=DP_POSITIONS, help="decimal point switch (default 0)")
    ap.add_argument("--round", default="FL", help="rounding switch FL, 5/4 or IN (default FL)")
    ap.add_argument("--pulse", type=float, default=5.0, help="sector pulse in ms (default 5)")
    ap.add_argument("--rom", default=os.path.join(ROOT, "rom", "busicom141pf.bin"))
    ap.add_argument("--no-color", action="store_true", help="no ANSI red")
    ap.add_argument("--keys", dest="list_keys", action="store_true", help="list the keys")
    a = ap.parse_args(argv)
    if a.list_keys:
        print("panel keys: " + " ".join(k if len(k) == 1 else "[%s]" % k for k in PANEL_KEYS))
        print("matrix only: [DIAMOND2] [000]")
        print("switches: --dp %s   --round %s" % ("/".join(map(str, DP_POSITIONS)), "/".join(ROUNDING)))
        return 0
    if not a.keys:
        ap.error("give a key sequence, e.g. \"12.3*4.56=\"")
    with open(a.rom, "rb") as f:
        rom = f.read()
    b = Busicom141PF(rom, dp=a.dp, rounding=a.round, pulse_ms=a.pulse)
    b.power_on()
    for seq in a.keys:
        b.type(seq)
    color = not a.no_color and sys.stdout.isatty()
    print(strip(b.paper, color))
    lamps = [n for n, on in (("MEMORY", b.lamp_memory), ("OVERFLOW", b.lamp_overflow), ("MINUS", b.lamp_minus)) if on]
    print("  lamps: %s   switches: DP %d, %s   %d hammer strokes, %.1f s of 4004 time"
          % (", ".join(lamps) or "off", a.dp, a.round, b.fires, b.time_ms() / 1000))
    return 0


if __name__ == "__main__":
    sys.exit(main())
