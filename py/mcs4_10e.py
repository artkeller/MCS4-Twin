#!/usr/bin/env python3
# MCS4-Twin - CALC7-10E in the terminal: the ten-digit RPN calculator on the 4004, display as text
# Version: P1V3R52 | Magic: MCS4TWIN-P1V3R52-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
#   python3 py/mcs4_10e.py "1[ENTER]3/3*"            1.            (guard digits)
#   python3 py/mcs4_10e.py --ten "1[ENTER]3/3*"      .9999999999   (ten digits only, as in the 1970s)
#   python3 py/mcs4_10e.py "2[SQRT]" "[FIX]4"        several sequences run one after the other
#   python3 py/mcs4_10e.py --stack "1[ENTER]2[ENTER]3"   also X Y Z T and LAST X from the RAM
#   python3 py/mcs4_10e.py --keys                    the keys and how to write them
#
# Keys: digits and . directly, + - * / directly; all others in brackets:
# [CHS] [EEX] [ENTER] [CLX] [CLR] [XY] [RDN] [LASTX] [1/X] [SQRT] [X2] [STO] [RCL] [FIX] [SCI] [STD]
import argparse
import os
import sys
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcs4 import asm                                    # noqa: E402
from mcs4.board_calc10e import Calc10EBoard, KEYS        # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
STACK = (("X", 0), ("Y", 1), ("Z", 2), ("T", 3), ("LAST X", 4))


def rom():
    a = asm.Assembler()
    a.assemble(open(os.path.join(ROOT, "asm", "calc10e.asm"), encoding="utf-8").read())
    return bytes(a.binary())


def register(cpu, r):
    """Value of RAM register r as a Decimal: 13 digits, sign, exponent field."""
    base, st = r * 16, r * 4
    digits = "".join(str(cpu.ram[base + 12 - i]) for i in range(13))
    field = cpu.stat[st + 1] * 16 + cpu.stat[st + 2]
    if not int(digits):
        return Decimal(0)
    v = Decimal(int(digits)).scaleb(field - 128 - 12)
    return -v if cpu.stat[st] else v


def main(argv=None):
    ap = argparse.ArgumentParser(description="CALC7-10E: a ten-digit scientific RPN calculator on the 4004.")
    ap.add_argument("keys", nargs="*", help="key sequence(s), e.g. \"1[ENTER]3/\"")
    ap.add_argument("--ten", action="store_true", help="switch on 'ten digits': no guard digits")
    ap.add_argument("--stack", action="store_true", help="also show the stack with all 13 digits")
    ap.add_argument("--keys", dest="list_keys", action="store_true", help="list the keys")
    args = ap.parse_args(argv)
    if args.list_keys:
        print("Keys (column by column): " + " ".join(k if len(k) == 1 else "[%s]" % k for k in KEYS))
        return 0
    board = Calc10EBoard(rom())
    board.switch = 1 if args.ten else 0
    board.cpu.run_cycles(20000)
    for seq in args.keys:
        try:
            board.type(seq)
        except ValueError as e:
            print("unknown key in %r: %s" % (seq, e), file=sys.stderr)
            return 2
        print("%-28s [%s]" % (seq, board.display()))
    if args.stack:
        for name, r in STACK:
            print("  %-6s %s" % (name, register(board.cpu, r)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
