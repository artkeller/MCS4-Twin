# MCS4-Twin - disassembler for 4004/4040 ROM images, output in the syntax of our assembler (asm.py)
# Version: P1V3R54 | Magic: MCS4TWIN-P1V3R54-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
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
#    "vm":     [["305", "3FF", 1, "pseudo code"], ...],                 Busicom's 141-PF pseudo code: written in
#                                                                      our mnemonics (VM 1 / VM 4, asm.py)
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
    vms = [(int(r[0], 16), int(r[1], 16), int(r[2]), r[3] if len(r) > 3 else "") for r in hints.get("vm") or []]
    names = {int(k, 16): v.upper() for k, v in (hints.get("labels") or {}).items()}
    notes = {int(k, 16): v for k, v in (hints.get("notes") or {}).items()}
    if not header and hints.get("header"):
        header = "\n".join(hints["header"])

    def vm_at(a):
        for lo, hi, page, note in vms:
            if lo <= a <= hi:
                return lo, hi, page, note
        return None

    def data_at(a):
        for lo, hi, note in data:
            if lo <= a <= hi:
                return lo, hi, note
        return None

    # pass 1: split the image into instructions and data runs, collect targets
    items = []          # (address, length, mnemonic, operands, target)
    targets = set()
    pc = 0
    vm_items = {}       # address -> (length, text, target, alias) of a pseudo instruction
    while pc < len(rom):
        v = vm_at(pc)
        if v:
            from . import vm141
            lo, hi, page, _ = v
            table = vm141.OPS4 if page == 4 else vm141.OPS1
            canon = {}
            for code in sorted(table):
                canon.setdefault(vm141.text(4 if page == 4 else 3, code), code)
            for a, bs, mn, t, kind in vm141.listing(rom, 4 if page == 4 else 3):
                if lo <= a <= hi:
                    alias = bs[0] if bs[0] in table and canon.get(mn) != bs[0] else None
                    vm_items[a] = (len(bs), mn, t, alias)
                    items.append((a, len(bs), "VMOP", [], t))
                    if t is not None:
                        targets.add(t)
            pc = hi + 1
            continue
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
            labels[a] = names.get(a, ("V%03X" if a in vm_items else "L%03X") % a)

    # pass 2: text
    out = [header.rstrip("\n")] if header else []
    out.append("        CPU %d" % cpu)
    out.append("        ORG 0")
    open_data = None
    open_vm = None
    for a, n, m, ops, t in items:
        v = vm_at(a)
        if v != open_vm:
            if open_vm:
                out.append("        VM OFF")
            if v:
                out.append("")
                out.append("/ PSEUDO CODE %03XH-%03XH%s - Busicom's byte code in our own mnemonics" % (v[0], v[1], (" - " + v[3]) if v[3] else ""))
                out.append("        VM %d" % v[2])
            open_vm = v
        if v:
            ln, mn, tgt, alias = vm_items[a]
            lab = (labels[a] + ",") if a in labels else ""
            text = lab.ljust(7) + " " + mn + ((" " + labels.get(tgt, _h(tgt, 3))) if tgt is not None else "") + \
                ((" =" + _h(alias)) if alias is not None else "")
            comment = "/ %03X  %s" % (a, " ".join("%02X" % x for x in rom[a:a + ln]))
            if a in notes:
                comment += "  " + notes[a]
            out.append(text.ljust(34) + (" " if len(text) >= 34 else "") + comment)
            continue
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
    if open_vm:
        out.append("        VM OFF")
    return "\n".join(out) + "\n"


def load_hints(path):
    if not path:
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)
