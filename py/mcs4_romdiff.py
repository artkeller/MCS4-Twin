#!/usr/bin/env python3
# MCS4-Twin - compare two firmwares by their assembled ROM, byte for byte
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Comments, layout and label names do not count: both sources are assembled by the twin's own
# assembler and the ROM images are compared, twice: byte for byte at the same address, and as a
# similarity of the byte sequences (difflib), which still sees code that only moved because something
# was inserted before it. Used by the designer to tell whether a design was taken
# over from its worked example, changed, or written new.
#
#   python3 py/mcs4_romdiff.py asm/calc8.asm designs/sq1/sq1.asm
#   python3 py/mcs4_romdiff.py designs/cnt1/cnt1.asm            (against the three built-in firmwares)
import argparse
import difflib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from mcs4 import asm                                # noqa: E402

BUILTIN = ("calc8", "calc8s", "calc7")


def rom(path):
    a = asm.assemble_file(path)
    if a.errors:
        raise asm.AsmError("%s: %s" % (path, a.errors[0]))
    return a.image


def compare(base_path, other_path):
    """Returns a dict: bytes of each, equal and different addresses, share taken over, verdict."""
    x, y = rom(base_path), rom(other_path)
    addrs = sorted(set(x) | set(y))
    diff = [i for i in addrs if x.get(i) != y.get(i)]
    equal = len(addrs) - len(diff)
    share = equal / len(y) if y else 0.0
    xb = bytes(x[i] for i in sorted(x))
    yb = bytes(y[i] for i in sorted(y))
    similar = difflib.SequenceMatcher(None, xb, yb, autojunk=False).ratio()
    if not diff:
        verdict = "identical"
    elif similar >= 0.5:
        verdict = "changed"
    else:
        verdict = "new"
    return {"base": base_path, "other": other_path, "base_bytes": len(x), "other_bytes": len(y),
            "equal": equal, "different": len(diff), "share": share, "similar": similar,
            "first": diff[:16], "verdict": verdict}


def line(r, base_name=None):
    name = base_name or os.path.basename(r["base"])
    if r["verdict"] == "identical":
        return "ROM identical to %s (%d bytes): taken over unchanged" % (name, r["other_bytes"])
    return ("ROM %s against %s: %d bytes against %d, sequence similarity %d%%, %d bytes equal at the same "
            "address, first difference at %03X"
            % (r["verdict"], name, r["other_bytes"], r["base_bytes"], round(100 * r["similar"]), r["equal"],
               r["first"][0]))


def closest(path):
    """Compares against the three built-in firmwares; returns (name, result) of the closest one."""
    best = None
    for name in BUILTIN:
        r = compare(os.path.join(ROOT, "asm", name + ".asm"), path)
        if best is None or r["similar"] > best[1]["similar"]:
            best = (name, r)
    return best


def main(argv=None):
    ap = argparse.ArgumentParser(description="Compare two MCS-4 firmwares by their assembled ROM")
    ap.add_argument("first", help="source to compare (or the base, if a second source is given)")
    ap.add_argument("second", nargs="?", help="source to compare against the first")
    args = ap.parse_args(argv)
    try:
        if args.second:
            print(line(compare(args.first, args.second)))
        else:
            name, r = closest(args.first)
            print("closest built-in firmware: " + line(r, name))
    except (asm.AsmError, OSError) as e:
        print("romdiff: %s" % e)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
