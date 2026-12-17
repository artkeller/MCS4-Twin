# MCS4-Twin - assembler for 4004/4040 (Intel mnemonics)
# Version: P1V3R30 | Magic: MCS4TWIN-P1V3R30-20261217 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Syntax (following the Intel documents):
#   LABEL,  FIM 0P 16     / comment            label with comma or colon
#   NAME = 12             constant             also: NAME EQU 12
#   ORG 256               load address         also: *=256
#   CPU 4040              enables the 14 extra instructions
#   DB 1, 2, 0FFH         data bytes
#   VM 1 / VM 4 / VM OFF  from here on, Busicom's 141-PF pseudo code in our own mnemonics (opcodes = routine
#                         addresses in page 1, or in page 4 for the square root); docs/VM141_ASM.md
# Numbers: 123, 0x7B, 7BH, 01111011B. Expressions: sum/difference, <X (low byte),
# >X (high nibble of a 12-bit address). Register pairs: 0P..7P or P0..P7.
# JCN conditions: number 0-15 or AZ, AN, CN (C1), CZ (C0), TZ, TN.
import re

NOARG = {
    "NOP": 0x00, "WRM": 0xE0, "WMP": 0xE1, "WRR": 0xE2, "WPM": 0xE3,
    "WR0": 0xE4, "WR1": 0xE5, "WR2": 0xE6, "WR3": 0xE7, "SBM": 0xE8,
    "RDM": 0xE9, "RDR": 0xEA, "ADM": 0xEB, "RD0": 0xEC, "RD1": 0xED,
    "RD2": 0xEE, "RD3": 0xEF, "CLB": 0xF0, "CLC": 0xF1, "IAC": 0xF2,
    "CMC": 0xF3, "CMA": 0xF4, "RAL": 0xF5, "RAR": 0xF6, "TCC": 0xF7,
    "DAC": 0xF8, "TCS": 0xF9, "STC": 0xFA, "DAA": 0xFB, "KBP": 0xFC,
    "DCL": 0xFD,
}
NOARG_4040 = {
    "HLT": 0x01, "BBS": 0x02, "LCR": 0x03, "OR4": 0x04, "OR5": 0x05,
    "AN6": 0x06, "AN7": 0x07, "DB0": 0x08, "DB1": 0x09, "SB0": 0x0A,
    "SB1": 0x0B, "EIN": 0x0C, "DIN": 0x0D, "RPM": 0x0E,
}
REG = {"INC": 0x60, "ADD": 0x80, "SUB": 0x90, "LD": 0xA0, "XCH": 0xB0}
DATA4 = {"BBL": 0xC0, "LDM": 0xD0}
PAIR = {"SRC": 0x21, "FIN": 0x30, "JIN": 0x31}
COND = {"AZ": 4, "AN": 12, "CN": 2, "C1": 2, "CZ": 10, "C0": 10, "TZ": 1, "TN": 9}
TWO_BYTE = ("JCN", "FIM", "JUN", "JMS", "ISZ")


class AsmError(Exception):
    pass


class Assembler:
    def __init__(self):
        self.symbols = {}
        self.cpu = 4004
        self.image = {}
        self.listing = []
        self.code_lines = []     # per source line: address (-1 without code), hex bytes, text
        self.errors = []
        self.vm = 0              # 0: 4004/4040 code; 1 or 4: 141-PF pseudo code, opcode table of that page

    # ---- expressions ------------------------------------------------
    def _number(self, tok):
        t = tok.upper()
        if re.fullmatch(r"0X[0-9A-F]+", t):
            return int(t[2:], 16)
        if re.fullmatch(r"[0-9][0-9A-F]*H", t):
            return int(t[:-1], 16)
        if re.fullmatch(r"[01]+B", t):
            return int(t[:-1], 2)
        if re.fullmatch(r"[0-9]+", t):
            return int(t)
        return None

    def _term(self, tok, final):
        v = self._number(tok)
        if v is not None:
            return v
        name = tok.upper()
        if name in self.symbols:
            return self.symbols[name]
        if final:
            raise AsmError("unbekanntes Symbol '%s'" % tok)
        return 0

    def expr(self, text, final=True):
        text = text.strip()
        if not text:
            raise AsmError("operand missing")
        if text[0] == "<":
            return self.expr(text[1:], final) & 0xFF
        if text[0] == ">":
            return (self.expr(text[1:], final) >> 8) & 0xF
        parts = re.split(r"([+-])", text)
        value = self._term(parts[0].strip(), final)
        for i in range(1, len(parts), 2):
            t = self._term(parts[i + 1].strip(), final)
            value = value + t if parts[i] == "+" else value - t
        return value

    def _reg(self, tok, final):
        t = tok.upper()
        if re.fullmatch(r"R[0-9]+", t):
            t = t[1:]
        v = self.expr(t, final)
        if not 0 <= v <= 15:
            raise AsmError("Register 0-15 erwartet, nicht '%s'" % tok)
        return v

    def _pair(self, tok):
        t = tok.upper()
        m = re.fullmatch(r"([0-7])P", t) or re.fullmatch(r"P([0-7])", t)
        if not m:
            raise AsmError("Registerpaar 0P-7P erwartet, nicht '%s'" % tok)
        return int(m.group(1)) * 2

    # ---- parse lines -------------------------------------------------
    @staticmethod
    def _split(line):
        code = re.split(r"[/;]", line, maxsplit=1)[0].rstrip()
        label = None
        m = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*[,:]\s*(.*)$", code)
        if m and m.group(1).upper() not in ("DB",):
            label, code = m.group(1).upper(), m.group(2)
        code = code.strip()
        if not code:
            return label, None, []
        m = re.match(r"\*\s*=\s*(.+)$", code)
        if m:
            return label, "ORG", [m.group(1)]
        m = re.match(r"([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)$", code)
        if m:
            return label, "EQU", [m.group(1).upper(), m.group(2)]
        m = re.match(r"([A-Za-z_][A-Za-z0-9_]*)\s+EQU\s+(.+)$", code, re.I)
        if m:
            return label, "EQU", [m.group(1).upper(), m.group(2)]
        parts = code.split(None, 1)
        mnem = parts[0].upper()
        ops = [o for o in re.split(r"[,\s]+", parts[1].strip()) if o] if len(parts) > 1 else []
        return label, mnem, ops

    def _size(self, mnem, ops):
        if mnem in ("ORG", "EQU", "CPU", "END", "VM"):
            return 0
        if mnem == "VMOP":
            return 1 if self._vm_parse(ops[0], ops[1])[1] is None else 2
        if mnem == "DB":
            return len(ops)
        return 2 if mnem in TWO_BYTE else 1

    def _need(self, mnem, ops, n):
        if len(ops) != n:
            raise AsmError("%s erwartet %d Operand(en), gefunden: %d" % (mnem, n, len(ops)))

    def _encode(self, mnem, ops, pc):
        if mnem == "VMOP":
            return self._vm_encode(ops[0], ops[1], pc)
        if mnem in NOARG:
            self._need(mnem, ops, 0)
            return [NOARG[mnem]]
        if mnem in NOARG_4040:
            if self.cpu != 4040:
                raise AsmError("%s exists only on the 4040 (directive 'CPU 4040')" % mnem)
            self._need(mnem, ops, 0)
            return [NOARG_4040[mnem]]
        if mnem in REG:
            self._need(mnem, ops, 1)
            return [REG[mnem] | self._reg(ops[0], True)]
        if mnem in DATA4:
            self._need(mnem, ops, 1)
            v = self.expr(ops[0])
            if not 0 <= v <= 15:
                raise AsmError("Wert 0-15 erwartet")
            return [DATA4[mnem] | v]
        if mnem in PAIR:
            self._need(mnem, ops, 1)
            return [PAIR[mnem] | self._pair(ops[0])]
        if mnem == "FIM":
            self._need(mnem, ops, 2)
            v = self.expr(ops[1])
            if not 0 <= v <= 255:
                raise AsmError("FIM data must be 0-255")
            return [0x20 | self._pair(ops[0]), v]
        if mnem in ("JUN", "JMS"):
            self._need(mnem, ops, 1)
            v = self.expr(ops[0])
            if self.cpu == 4040 and 0x1000 <= v <= 0x1FFF:
                v &= 0xFFF          # target in ROM bank 1: the 12 address bits count
            if not 0 <= v <= 0xFFF:
                raise AsmError("address outside 0-4095")
            return [(0x40 if mnem == "JUN" else 0x50) | (v >> 8), v & 0xFF]
        if mnem in ("JCN", "ISZ"):
            self._need(mnem, ops, 2)
            if mnem == "JCN":
                c = COND.get(ops[0].upper())
                if c is None:
                    c = self.expr(ops[0])
                if not 0 <= c <= 15:
                    raise AsmError("JCN-Bedingung 0-15 erwartet")
                first = 0x10 | c
            else:
                first = 0x70 | self._reg(ops[0], True)
            v = self.expr(ops[1])
            if (v >> 8) != ((pc + 2) >> 8):
                raise AsmError("%s target %03XH is not on the page of the next instruction "
                               "(%XH); use JUN or move the code"
                               % (mnem, v, (pc + 2) >> 8))
            return [first, v & 0xFF]
        if mnem == "DB":
            out = []
            for o in ops:
                v = self.expr(o)
                if not 0 <= v <= 255:
                    raise AsmError("DB value must be 0-255")
                out.append(v)
            return out
        raise AsmError("unbekannter Befehl '%s'" % mnem)

    # ---- the 141-PF pseudo code (directive VM) ---------------------------------
    @staticmethod
    def _norm(text):
        text = re.sub(r"\s*,\s*", ",", text.upper())
        return re.sub(r"\s+", " ", text).strip()

    @staticmethod
    def _vm_code(line):
        code = re.split(r"[/;]", line, maxsplit=1)[0]
        m = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*[,:]\s*(.*)$", code)
        return (m.group(2) if m else code).strip()

    def _vm_table(self, page):
        from . import vm141
        if not hasattr(self, "_vm_tables"):
            self._vm_tables = {}
        if page not in self._vm_tables:
            ops = vm141.OPS4 if page == 4 else vm141.OPS1
            plain, branch = {}, {}
            for code in sorted(ops):
                i = ops[code]
                key = self._norm((i["mn"] + " " + i["args"]).strip())
                (branch if i["kind"] == vm141.BRANCH else plain).setdefault(key, code)   # the lowest code is canonical
            self._vm_tables[page] = (ops, plain, branch)
        return self._vm_tables[page]

    def _vm_parse(self, text, page):
        """(opcode, target text or None) of one pseudo instruction: 'SUB DIVD,WORK V329', 'PRN 3',
        'MOV DIVD,WORK =0A9H' (=code picks an alias with the same meaning)."""
        ops, plain, branch = self._vm_table(page)
        toks = text.split()
        forced = None
        if toks and toks[-1].startswith("="):
            forced = self.expr(toks[-1][1:])
            toks = toks[:-1]
        whole = self._norm(" ".join(toks))
        if whole in plain:
            code, target = plain[whole], None
        elif len(toks) >= 2 and self._norm(" ".join(toks[:-1])) in branch:
            code, target = branch[self._norm(" ".join(toks[:-1]))], toks[-1]
        else:
            raise AsmError("unknown pseudo instruction '%s' (VM %d)" % (text, page))
        if forced is not None:
            i = ops.get(forced)
            if not i or self._norm((i["mn"] + " " + i["args"]).strip()) != self._norm(" ".join(toks[:-1] if target else toks)):
                raise AsmError("=%02XH is no alias of '%s'" % (forced, text))
            code = forced
        return code, target

    def _vm_encode(self, text, page, pc):
        code, target = self._vm_parse(text, page)
        if target is None:
            return [code]
        v = self.expr(target)
        if v >> 8 != pc >> 8:
            raise AsmError("pseudo-code target %03XH is not in the page of the instruction (%XH)" % (v, pc >> 8))
        return [code, v & 0xFF]

    # ---- two passes ----------------------------------------------------
    def assemble(self, source):
        lines = source.splitlines()
        parsed = []
        pc = 0
        for no, line in enumerate(lines, 1):
            try:
                label, mnem, ops = self._split(line)
                if label:
                    if label in self.symbols:
                        raise AsmError("label '%s' defined twice" % label)
                    self.symbols[label] = pc
                if mnem == "ORG":
                    pc = self.expr(ops[0])
                elif mnem == "EQU":
                    self.symbols[ops[0]] = self.expr(ops[1])
                elif mnem == "CPU":
                    self.cpu = int(ops[0])
                    if self.cpu not in (4004, 4040):
                        raise AsmError("CPU 4004 oder CPU 4040 erwartet")
                elif mnem == "VM":
                    arg = ops[0].upper() if ops else ""
                    if arg not in ("1", "4", "OFF"):
                        raise AsmError("VM 1, VM 4 or VM OFF expected")
                    self.vm = 0 if arg == "OFF" else int(arg)
                elif self.vm and mnem and mnem not in ("ORG", "EQU", "DB"):          # END is a pseudo instruction here
                    text = self._vm_code(line)
                    mnem, ops = "VMOP", [text, self.vm]
                parsed.append((no, line, mnem, ops, pc))
                if mnem:
                    pc += self._size(mnem, ops)
            except AsmError as e:
                self.errors.append("Zeile %d: %s" % (no, e))
                parsed.append((no, line, None, [], pc))
        limit = 4096 if self.cpu == 4004 else 8192
        for no, line, mnem, ops, pc in parsed:
            data = []
            try:
                if mnem and mnem not in ("ORG", "EQU", "CPU", "END", "VM"):
                    data = self._encode(mnem, ops, pc)
                    for i, b in enumerate(data):
                        if pc + i >= limit:
                            raise AsmError("address exceeds the ROM address space")
                        if pc + i in self.image:
                            raise AsmError("address %03XH used twice" % (pc + i))
                        self.image[pc + i] = b
            except AsmError as e:
                self.errors.append("Zeile %d: %s" % (no, e))
            hexs = " ".join("%02X" % b for b in data[:3])
            self.code_lines.append({"a": pc if data else -1, "h": hexs, "t": line.rstrip()})
            if data or (mnem == "ORG"):
                self.listing.append("%03X  %-8s  %s" % (pc, hexs, line))
            else:
                self.listing.append("               %s" % line if line.strip() else "")
        if self.errors:
            raise AsmError("\n".join(self.errors))
        return self.binary()

    def binary(self):
        if not self.image:
            return b""
        size = max(self.image) + 1
        out = bytearray(size)
        for a, b in self.image.items():
            out[a] = b
        return bytes(out)

    def used(self):
        return len(self.image)

    def intel_hex(self):
        data = self.binary()
        rows = []
        for a in range(0, len(data), 16):
            chunk = data[a:a + 16]
            rec = [len(chunk), a >> 8, a & 0xFF, 0] + list(chunk)
            rows.append(":" + "".join("%02X" % b for b in rec)
                        + "%02X" % ((-sum(rec)) & 0xFF))
        rows.append(":00000001FF")
        return "\n".join(rows) + "\n"

    def c_header(self, name, version_line, idle=None):
        """C header with the ROM image; idle = [(lo, hi), ...] adds <NAME>_IDLE, the scan loop's
        address ranges for the load meter (cpp/load.hpp)."""
        data = self.binary()
        body = []
        for a in range(0, len(data), 12):
            body.append("    " + ", ".join("0x%02X" % b for b in data[a:a + 12]) + ",")
        out = ("// %s\n// Generated by the MCS4-Twin assembler from asm/%s.asm - do not edit by hand.\n"
               "#pragma once\n#include <stdint.h>\n\n"
               "static const uint16_t %s_ROM_SIZE = %d;\n"
               "static const uint8_t %s_ROM[%d] = {\n%s\n};\n"
               % (version_line, name, name.upper(), len(data), name.upper(), len(data),
                  "\n".join(body)))
        if idle:
            out += ("\n// scan loop (manifest idle_loop): address ranges lo..hi-1, for the load meter\n"
                    "static const int %s_IDLE_N = %d;\nstatic const uint16_t %s_IDLE[%d][2] = {%s};\n"
                    % (name.upper(), len(idle), name.upper(), len(idle),
                       ", ".join("{0x%03X, 0x%03X}" % r for r in idle)))
        return out


def assemble_file(path):
    with open(path, encoding="utf-8") as f:
        src = f.read()
    a = Assembler()
    a.assemble(src)
    return a


def main(argv=None):
    import argparse
    import os
    ap = argparse.ArgumentParser(description="Assembler for 4004/4040")
    ap.add_argument("source")
    ap.add_argument("-o", "--out", default="build", help="output directory")
    ap.add_argument("--board", help="board manifest whose idle_loop goes into the C header")
    args = ap.parse_args(argv)
    try:
        a = assemble_file(args.source)
    except AsmError as e:
        print(e)
        return 1
    name = os.path.splitext(os.path.basename(args.source))[0]
    os.makedirs(args.out, exist_ok=True)
    version = "Version: P1V3R30 | Magic: MCS4TWIN-P1V3R30-20261217 | ID: P=MCS4TWIN O=SECON-TC"
    with open(os.path.join(args.out, name + ".bin"), "wb") as f:
        f.write(a.binary())
    with open(os.path.join(args.out, name + ".hex"), "w") as f:
        f.write(a.intel_hex())
    with open(os.path.join(args.out, name + ".lst"), "w", encoding="utf-8") as f:
        f.write("MCS4-Twin Listing %s.asm | %s\n(C) 2026 Thomas Walloschke, secon trust consult\n\n"
                % (name, version))
        f.write("ADDR CODE      SOURCE\n")
        f.write("\n".join(a.listing) + "\n\nSYMBOLS\n")
        for k in sorted(a.symbols):
            f.write("%-10s %03X\n" % (k, a.symbols[k]))
    idle = None
    if args.board:
        import json
        from .load import idle_ranges
        with open(args.board, encoding="utf-8") as f:
            labels = json.load(f).get("idle_loop")
        if labels:
            try:
                idle = idle_ranges(a.symbols, labels)
            except ValueError as e:
                print(e)
                return 1
    with open(os.path.join(args.out, name + "_rom.h"), "w") as f:
        f.write(a.c_header(name, version, idle))
    print("%s: %d bytes used, highest address %03XH, CPU %d"
          % (name, a.used(), len(a.binary()) - 1, a.cpu))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
