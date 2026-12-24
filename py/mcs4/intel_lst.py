# MCS4-Twin - listing laid out after Intel's MCS-4 assembler listings, with references to the 1973 manual
# Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Columns: location, object code, sequence number, source statement; a symbol table at the end.
# A references file (JSON, label -> text) puts a comment line before a label that ties it to the
# Intel MCS-4 Users Manual of February 1973. Intel is a trademark of Intel Corporation; not affiliated.
"""Usage: python3 -m mcs4.intel_lst SOURCE.asm [--refs REFS.json] [-o OUT.lst]"""

import json
import os
import re

from .asm import Assembler

PAGE_LINES = 60
# the echo "/ 0AB  12 34" that our disassembly writes after each instruction: the listing has its own columns
ECHO = re.compile(r"/\s*[0-9A-F]{3}\s{2}(?:[0-9A-F]{2}\s?)+|/\s*[0-9A-F]{3}(?=\s*$)")
LABEL = re.compile(r"^([A-Z][A-Z0-9]*),")


def statement(text):
    """The source statement without the address/bytes echo; a remaining comment stays."""
    m = ECHO.search(text)
    if not m:
        return text.rstrip()
    rest = text[m.end():].strip()
    head = text[:m.start()].rstrip()
    return head + ("   / " + rest if rest else "")


def build(source_path, refs=None, version=""):
    with open(source_path, encoding="utf-8") as f:
        src = f.read()
    a = Assembler()
    a.assemble(src)
    name = os.path.basename(source_path)
    refs = dict(refs or {})
    title = refs.get("_title", "")
    refs = {k: v for k, v in refs.items() if not k.startswith("_")}     # _title, _version: no labels
    body = []
    used = set()
    img = a.binary()
    lines = a.code_lines
    addrs = [cl["a"] for cl in lines]
    for seq, cl in enumerate(lines, 1):
        text = cl["t"]
        m = LABEL.match(text)
        if m and m.group(1) in refs:
            used.add(m.group(1))
            for part in refs[m.group(1)] if isinstance(refs[m.group(1)], list) else [refs[m.group(1)]]:
                body.append("%-4s %-12s %5s  / MANUAL: %s" % ("", "", "", part))
        if cl["a"] < 0:
            body.append("%-4s %-12s %5d  %s" % ("", "", seq, statement(text)))
            continue
        # the assembler keeps three bytes per line for its own listing; a DB line holds more: take its
        # length from the address of the next line with code, and print four bytes per listing line
        n = len(cl["h"].split())
        nxt = next((x for x in addrs[seq:] if x >= 0), None)
        if n == 3 and nxt is not None and cl["a"] + 3 < nxt <= cl["a"] + 16:
            n = nxt - cl["a"]
        data = img[cl["a"]:cl["a"] + n]
        for k in range(0, len(data), 4):
            obj = " ".join("%02X" % b for b in data[k:k + 4])
            if k == 0:
                body.append("%03X  %-12s %5d  %s" % (cl["a"], obj, seq, statement(text)))
            else:
                body.append(("%03X  %s" % (cl["a"] + k, obj)).rstrip())
    missing = sorted(set(refs) - used)
    if missing:
        raise ValueError("references to labels not in the source: " + ", ".join(missing))
    out = []
    pages = [body[i:i + PAGE_LINES] for i in range(0, len(body), PAGE_LINES)] or [[]]
    head = "MCS-4 ASSEMBLY LISTING   %s" % name
    for n, page in enumerate(pages, 1):
        out.append("%-80sPAGE %3d" % (head, n))
        if n == 1:
            out.append("%s" % version)
            out.append("(C) 2026 Thomas Walloschke, secon trust consult")
            if title:
                out.append("References: " + title)
            out.append("Intel is a trademark of Intel Corporation; Busicom is a name of Busicom Corporation. Not affiliated.")
        out.append("")
        out.append("LOC  OBJ            SEQ  SOURCE STATEMENT")
        out.append("")
        out.extend(page)
        out.append("\f")
    syms = sorted(a.symbols.items())
    out.append("%-80sPAGE %3d" % (head, len(pages) + 1))
    out.append("")
    out.append("SYMBOL TABLE")
    out.append("")
    row = []
    for k, v in syms:
        row.append("%-10s %03X" % (k, v & 0xFFF))
        if len(row) == 5:
            out.append("   ".join(row))
            row = []
    if row:
        out.append("   ".join(row))
    out.append("")
    out.append("%d BYTES, %d SYMBOLS, %d MANUAL REFERENCES, NO ERRORS" % (a.used(), len(syms), len(used)))
    return "\n".join(x.rstrip() for x in out) + "\n", a


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Listing after Intel's MCS-4 assembler, with manual references")
    ap.add_argument("source")
    ap.add_argument("--refs", help="JSON: label -> reference text (or list of texts)")
    ap.add_argument("-o", "--out", help="output file (default: SOURCE_intel.lst next to the source)")
    args = ap.parse_args(argv)
    refs = None
    if args.refs:
        with open(args.refs, encoding="utf-8") as f:
            refs = json.load(f)
    version = "Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC"
    text, a = build(args.source, refs, version)
    out = args.out or os.path.splitext(args.source)[0] + "_intel.lst"
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    print("%s: %d bytes, listing %s" % (os.path.basename(args.source), a.used(), out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
