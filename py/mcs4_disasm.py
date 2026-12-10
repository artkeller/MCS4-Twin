#!/usr/bin/env python3
# MCS4-Twin - disassembles a 4004/4040 ROM image into assembler source for asm/ and checks the round trip
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
#   python3 py/mcs4_disasm.py ROM.bin [--hints HINTS.json] [--header HEADER.txt] [-o OUT.asm]
# Without -o the source goes to stdout. The source is assembled again at once; the tool fails unless
# the bytes are identical to ROM.bin (exit code 1).
import argparse
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcs4.asm import Assembler                 # noqa: E402
from mcs4.disasm import disassemble, load_hints  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description="Disassembles a 4004/4040 ROM image (round trip checked).")
    ap.add_argument("rom", help="binary ROM image")
    ap.add_argument("--hints", help="JSON with data ranges, labels and notes")
    ap.add_argument("--header", help="text file put on top of the source (comment lines)")
    ap.add_argument("-o", "--out", help="output .asm (default: stdout)")
    args = ap.parse_args(argv)
    rom = open(args.rom, "rb").read()
    header = open(args.header, encoding="utf-8").read() if args.header else ""
    src = disassemble(rom, load_hints(args.hints), header)
    back = Assembler().assemble(src)
    ok = back == rom
    msg = "round trip %s: %d bytes, SHA-256 %s" % ("identical" if ok else "DIFFERENT", len(rom),
                                                  hashlib.sha256(rom).hexdigest())
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(src)
        print(msg)
    else:
        sys.stdout.write(src)
        print(msg, file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
