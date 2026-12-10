# MCS4-Twin - disassembler for 4004/4040 ROM images, output in the syntax of our assembler (asm.py)
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Everything is code unless a hint declares it data. Targets of JUN, JMS, JCN and ISZ that start an
# instruction get a label (Lxxx, or a name from the hints). Bytes that are no instruction of the chosen
# CPU become DB. The result assembles back to the same bytes - the round trip is the proof that nothing
# was lost (tests/test_disasm.py).
#
# Hints (JSON, optional):
#   {"cpu": 4004,
#    "data":   [["081", "0AF", "key and function tables"], ...],      hex, inclusive, with a note
#    "labels": {"000": "MAIN", ...},                                   our own names
#    "notes":  {"000": "one line of comment", ...},                    our own comments
#    "header": ["/ line", ...]}                                        comment lines on top of the source
import json

from .asm import COND, NOARG, NOARG_4040, PAIR

_NOARG = {v: k for k, v in NOARG.items()}
_NOARG_4040 = {v: k for k, v in NOARG_4040.items()}
_COND = {4: "AZ", 12: "AN", 2: "C1", 10: "C0", 1: "TZ", 9: "TN"}
_PAIR = {v: k for k, v in PAIR.items()}
assert set(_COND.values()) <= set(COND)


def _h(v, digits=2):
    s = "%0*XH" % (digits, v)
    return "0" + s if s[0] in "ABCDEF" else s


def decode(rom, pc, cpu=4004):
    """(length, mnemonic, operands, target or None) of the instruction at pc; length 1 and DB for a
    byte that is no instruction, or a two-byte instruction cut off by the end of the image."""
    b = rom[pc]
    hi, lo = b >> 4, b & 15
    second = rom[pc + 1] if pc + 1 < len(rom) else None
    if hi in (0x1, 0x2, 0x4, 0x5, 0x7) and not (hi == 0x2 and lo & 1):
        if second is None:
            return 1, "DB", [_h(b)], None
        if hi == 0x1:
            t = ((pc + 2) & 0xF00) | second
            return 2, "JCN", [_COND.get(lo, str(lo))], t
        if hi == 0x2:
            return 2, "FIM", ["%dP" % (lo >> 1), _h(second)], None
        if hi in (0x4, 0x5):
            t = (lo << 8) | second
            return 2, "JUN" if hi == 0x4 else "JMS", [], t
        t = ((pc + 2) & 0xF00) | second
        return 2, "ISZ", [str(lo)], t
    if b in _NOARG:
        return 1, _NOARG[b], [], None
    if cpu == 4040 and b in _NOARG_4040:
        return 1, _NOARG_4040[b], [], None
    if hi == 0x2:
        return 1, "SRC", ["%dP" % (lo >> 1)], None
    if hi == 0x3:
        return 1, "FIN" if not lo & 1 else "JIN", ["%dP" % (lo >> 1)], None
    if hi in (0x6, 0x8, 0x9, 0xA, 0xB):
        return 1, {0x6: "INC", 0x8: "ADD", 0x9: "SUB", 0xA: "LD", 0xB: "XCH"}[hi], [str(lo)], None
    if hi in (0xC, 0xD):
        return 1, "BBL" if hi == 0xC else "LDM", [str(lo)], None
    return 1, "DB", [_h(b)], None


def _ranges(spec):
    out = []
    for r in spec or []:
        out.append((int(r[0], 16), int(r[1], 16), r[2] if len(r) > 2 else ""))
    return out


def disassemble(rom, hints=None, header=""):
    """Assembler source (str) for the ROM image rom (bytes)."""
    hints = hints or {}
    cpu = int(hints.get("cpu", 4004))
    data = _ranges(hints.get("data"))
    names = {int(k, 16): v.upper() for k, v in (hints.get("labels") or {}).items()}
    notes = {int(k, 16): v for k, v in (hints.get("notes") or {}).items()}
    if not header and hints.get("header"):
        header = "\n".join(hints["header"])

    def data_at(a):
        for lo, hi, note in data:
            if lo <= a <= hi:
                return lo, hi, note
        return None

    # pass 1: split the image into instructions and data runs, collect targets
    items = []          # (address, length, mnemonic, operands, target)
    targets = set()
    pc = 0
    while pc < len(rom):
        d = data_at(pc)
        if d:
            lo, hi, _ = d
            end = min(hi, len(rom) - 1)
            for a in range(pc, end + 1, 8):
                n = min(8, end + 1 - a)
                items.append((a, n, "DB", [_h(x) for x in rom[a:a + n]], None))
            pc = end + 1
            continue
        n, m, ops, t = decode(rom, pc, cpu)
        if n == 2 and data_at(pc + 1):
            n, m, ops, t = 1, "DB", [_h(rom[pc])], None        # never run code into declared data
        items.append((pc, n, m, ops, t))
        if t is not None:
            targets.add(t)
        pc += n
    starts = {a for a, n, m, o, t in items}
    labels = {}
    for a in sorted(targets | set(names)):
        if a in starts:
            labels[a] = names.get(a, "L%03X" % a)

    # pass 2: text
    out = [header.rstrip("\n")] if header else []
    out.append("        CPU %d" % cpu)
    out.append("        ORG 0")
    open_data = None
    for a, n, m, ops, t in items:
        d = data_at(a)
        if d and d != open_data:
            out.append("")
            out.append("/ DATA %03XH-%03XH%s" % (d[0], d[1], (" - " + d[2]) if d[2] else ""))
        if not d and open_data:
            out.append("")
        open_data = d
        if t is not None:
            ref = labels.get(t, _h(t, 3))
            ops = ops + [ref]
        if a % 256 == 0 and a and not d:
            out.append("")
            out.append("/ PAGE %XH" % (a >> 8))
        lab = (labels[a] + ",") if a in labels else ""
        args = (", " if m == "DB" else " ").join(ops)
        text = lab.ljust(7) + " " + m + (" " + args if args else "")
        raw = " ".join("%02X" % x for x in rom[a:a + n])
        comment = "/ %03X  %s" % (a, raw) if m != "DB" else "/ %03X" % a
        if a in notes:
            comment += "  " + notes[a]
        out.append(text.ljust(34) + (" " if len(text) >= 34 else "") + comment)
    return "\n".join(out) + "\n"


def load_hints(path):
    if not path:
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)
