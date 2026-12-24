# MCS4-Twin - board CALC7-10E: 4004 + 4001 set + 4x4002 + 2x4003, 14 multiplexed seven-segment digits,
# 31 keys in an 8 x 4 matrix, rounding switch. A ten-digit scientific RPN calculator.
# Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Wiring as in asm/calc10e.asm:
#   ROM 0 port: CP, DATA, EN of the two cascaded 4003 (EN = display on)
#   ROM 1 port: key rows 0-3 (input)
#   ROM 2 port: segments e, f, g, decimal point
#   ROM 3 port: bit 0 = rounding switch (1 = ten digits only, no guard digits)
#   RAM 0 port: segments a, b, c, d
#   4003 chain Q0-Q13: digit drivers (Q0 right = exponent units, Q13 = mantissa sign),
#   Q0-Q7 also the key columns
import re

from .cpu import MCS4

# key code = 4 * column + row
KEYS = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", ".", "CHS",
        "EEX", "ENTER", "CLX", "CLR", "+", "-", "*", "/", "XY", "RDN", "LASTX", "1/X",
        "SQRT", "X2", "STO", "RCL", "FIX", "SCI", "STD"]
# CALC7-10SC (CALC7-10E/S+ assembled with SCI = 1): the same matrix, other keys; "" = a free position.
# The gold function of a key is f, then the key (docs/CALC7_10SC.md).
KEYS_SC = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", ".", "CHS",
           "EEX", "ENTER", "F", "LASTX", "+", "-", "*", "/", "RDN", "CLR", "CLX", "XY",
           "1/X", "SQRT", "YX", "STO", "RCL", "LN", "LOG", ""]
IDLE_OPER_SC = 200000           # CALC7-10SC: the longest function (the x-th root) takes about 1.8 s
POSITIONS = 14

SEG_CHAR = {0x3F: "0", 0x06: "1", 0x5B: "2", 0x4F: "3", 0x66: "4", 0x6D: "5", 0x7D: "6",
            0x07: "7", 0x7F: "8", 0x6F: "9", 0x00: " ", 0x40: "-", 0x79: "E", 0x50: "r",
            0x5C: "o"}

HOLD_CYCLES = 4000              # key held: about 43 ms
IDLE_DIGIT = 6000               # pause after a digit key
IDLE_OPER = 60000               # after a function key: about 0.65 s, the longest calculation fits
IDLE_OPER_S = 80000             # the same for CALC7-10E/S (SOROBAN byte code): about 0.86 s, its root takes 0.68 s
IDLE_OPER_SP = 90000            # CALC7-10E/S+ with TICK: about 0.97 s
GLOW_CYCLES = 1500              # a digit counts as lit in the text image for this long


class Calc10EBoard:
    keys_text = KEYS
    variant = "calc10e"

    def __init__(self, rom, model=4004, idle_oper=IDLE_OPER, keys=None):
        self.keynames = keys or KEYS   # KEYS_SC for CALC7-10SC
        self.idle_oper = idle_oper      # IDLE_OPER_S for CALC7-10E/S
        self.cpu = MCS4(rom, model)
        self.cpu.on_rom_write = self._rom_write
        self.cpu.on_rom_read = self._rom_read
        self.cpu.on_ram_port = self._ram_port
        self.sr = 0             # two 4003: twenty stages
        self.cp = 0
        self.en = 0
        self.seg_lo = 0
        self.seg_hi = 0
        self.pattern = [0] * POSITIONS
        self.last_on = [-10 ** 9] * POSITIONS
        self.keys = 0
        self.switch = 0         # 1 = ten digits only
        self.reads = 0
        self.hits = 0
        self.last_rows = 0
        self.strobes = 0
        self._lit = 0

    # ---- display ----------------------------------------------------------
    def _lit_mask(self):
        return (self.sr & 0x3FFF) if self.en else 0

    def _update(self):
        lit = self._lit_mask()
        now = self.cpu.cycles
        seg = self.seg_lo | (self.seg_hi << 4)
        for i in range(POSITIONS):
            if (lit >> i) & 1:
                self.pattern[i] = seg
                self.last_on[i] = now
            elif (self._lit >> i) & 1:
                self.last_on[i] = now
        self.strobes += bin(lit & ~self._lit).count("1")
        self._lit = lit

    def _rom_write(self, chip, v):
        if chip == 0:
            cp = v & 1
            if cp and not self.cp:
                self.sr = ((self.sr << 1) | ((v >> 1) & 1)) & 0xFFFFF
            self.cp = cp
            self.en = (v >> 2) & 1
            self._update()
        elif chip == 2:
            self.seg_hi = v & 15
            self._update()

    def _ram_port(self, bank, chip, v):
        if bank == 0 and chip == 0:
            self.seg_lo = v & 15
            self._update()

    # ---- keyboard and switch --------------------------------------------------
    def _col_mask(self):
        return (self.sr & 0xFF) if self.en else 0

    def _rom_read(self, chip):
        if chip == 3:
            return self.switch & 1
        if chip != 1 or not self._col_mask():
            return 0
        rows = self.rows()
        self.last_rows = rows
        self.reads += 1
        if rows:
            self.hits += 1
        return rows

    def rows(self):
        cols = self._col_mask()
        rows = 0
        for k in range(len(self.keynames)):
            if (self.keys >> k) & 1 and (cols >> (k >> 2)) & 1:
                rows |= 1 << (k & 3)
        return rows

    # ---- operation ------------------------------------------------------
    def key_index(self, name):
        n = name.upper()
        n = {",": ".", "X^2": "X2", "X<>Y": "XY", "ENT": "ENTER", "E": "EEX", "×": "*",
             "÷": "/", "√": "SQRT"}.get(n, n)
        return self.keynames.index(n)

    def key_down(self, name):
        self.keys |= 1 << self.key_index(name)

    def key_up(self, name):
        self.keys &= ~(1 << self.key_index(name))

    def press(self, name):
        self.key_down(name)
        self.cpu.run_cycles(HOLD_CYCLES)
        self.key_up(name)
        self.cpu.run_cycles(IDLE_DIGIT if name in "0123456789." else self.idle_oper)

    @staticmethod
    def tokens(text):
        """'12[ENTER]3+' -> ['1', '2', 'ENTER', '3', '+']; blanks separate nothing."""
        return [t[1:-1] if t.startswith("[") else t for t in re.findall(r"\[[^\]]+\]|\S", text)]

    def type(self, text):
        for t in self.tokens(text):
            self.press(t)

    # ---- reading -----------------------------------------------------------
    def glow(self, i, window=GLOW_CYCLES):
        return self.cpu.cycles - self.last_on[i] <= window

    def display(self, window=GLOW_CYCLES):
        """Display from left (sign) to right (exponent units); point after its digit."""
        out = ""
        for i in range(POSITIONS - 1, -1, -1):
            if not self.glow(i, window):
                out += " "
                continue
            p = self.pattern[i]
            out += SEG_CHAR.get(p & 0x7F, "?")
            if p & 0x80:
                out += "."
        return out

    def value(self):
        """Mantissa and exponent as shown, e.g. '-1.5 -03', '.3333333333', 'Error'."""
        d = self.display()
        mant, exp = d[:-3], d[-3:]
        mant = mant.replace(" ", "")
        exp = exp.replace(" ", "")
        return (mant + " " + exp) if exp else mant

    def dump(self):
        return "display=[%s] sr=%05X %s" % (self.display(), self.sr, self.cpu.dump())
