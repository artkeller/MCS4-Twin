# MCS4-Twin - board CALC7: 4004 + 4001 set + 2x4002 + 4003, 9 multiplexed seven-segment digits, 20 keys
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Wiring as in asm/calc7.asm:
#   ROM 0 port: CP, DATA, EN of the 4003 (EN = display on)
#   ROM 1 port: key rows 0-3 (input)
#   ROM 2 port: segments e, f, g, decimal point
#   RAM 0 port: segments a, b, c, d
#   4003 Q0-Q8: digit drivers (Q0 right, Q8 sign digit), Q0-Q4 also key columns
# A digit is lit while its Q line is 1 with the outputs enabled. The model remembers
# per digit the segment pattern shown last and the cycle in which the digit was last
# lit; the afterglow in the rendering comes from that.
from .cpu import MCS4

KEYS = "0123456789+-*/=C.E"     # position = key code = 4 * column + row; E = CE
POSITIONS = 9

# segment pattern (bit 0 = a ... bit 6 = g, bit 7 = point) -> character for text output
SEG_CHAR = {0x3F: "0", 0x06: "1", 0x5B: "2", 0x4F: "3", 0x66: "4", 0x6D: "5", 0x7D: "6",
            0x07: "7", 0x7F: "8", 0x6F: "9", 0x00: " ", 0x40: "-", 0x79: "E", 0x50: "r",
            0x5C: "o"}

HOLD_CYCLES = 4000              # key held: about 43 ms
IDLE_DIGIT = 4000               # pause after a digit key
IDLE_OPER = 40000               # pause after an operator key: about 0.43 s, the longest calculation fits
GLOW_CYCLES = 1000              # a digit counts as lit in the text image for this long


class Calc7Board:
    keys_text = KEYS
    variant = "calc7"

    def __init__(self, rom, model=4004):
        self.cpu = MCS4(rom, model)
        self.cpu.on_rom_write = self._rom_write
        self.cpu.on_rom_read = self._rom_read
        self.cpu.on_ram_port = self._ram_port
        self.sr = 0             # 4003: ten stages
        self.cp = 0
        self.en = 0             # display on
        self.seg_lo = 0         # segments a-d (RAM 0)
        self.seg_hi = 0         # segments e, f, g, point (ROM 2)
        self.pattern = [0] * POSITIONS      # pattern shown last per digit
        self.last_on = [-10 ** 9] * POSITIONS
        self.keys = 0
        self.reads = 0
        self.hits = 0
        self.last_rows = 0
        self.strobes = 0        # counter: digit switch-ons (multiplex steps)
        self._lit = 0

    # ---- display ----------------------------------------------------------
    def _lit_mask(self):
        return (self.sr & 0x1FF) if self.en else 0

    def _update(self):
        lit = self._lit_mask()
        now = self.cpu.cycles
        seg = self.seg_lo | (self.seg_hi << 4)
        for i in range(POSITIONS):
            if (lit >> i) & 1:
                self.pattern[i] = seg
                self.last_on[i] = now
            elif (self._lit >> i) & 1:
                self.last_on[i] = now          # just went dark
        self.strobes += bin(lit & ~self._lit).count("1")
        self._lit = lit

    def _rom_write(self, chip, v):
        if chip == 0:
            cp = v & 1
            if cp and not self.cp:
                self.sr = ((self.sr << 1) | ((v >> 1) & 1)) & 0x3FF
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

    # ---- keyboard -----------------------------------------------------------
    def _col_mask(self):
        return (self.sr & 0x1F) if self.en else 0

    def _rom_read(self, chip):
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
        for k in range(len(KEYS)):
            if (self.keys >> k) & 1 and (cols >> (k >> 2)) & 1:
                rows |= 1 << (k & 3)
        return rows

    # ---- operation ------------------------------------------------------
    @staticmethod
    def key_index(ch):
        ch = ch.upper()
        if ch == ",":
            ch = "."
        return KEYS.index(ch)

    def key_down(self, ch):
        self.keys |= 1 << self.key_index(ch)

    def key_up(self, ch):
        self.keys &= ~(1 << self.key_index(ch))

    def press(self, ch):
        self.key_down(ch)
        self.cpu.run_cycles(HOLD_CYCLES)
        self.key_up(ch)
        self.cpu.run_cycles(IDLE_DIGIT if ch.isdigit() or ch in ".," else IDLE_OPER)

    def type(self, text):
        for ch in text:
            if not ch.isspace():
                self.press(ch)

    # ---- reading -----------------------------------------------------------
    def glow(self, i, window=GLOW_CYCLES):
        """True if digit i was lit within the last window cycles."""
        return self.cpu.cycles - self.last_on[i] <= window

    def display(self, window=GLOW_CYCLES):
        """Display from left (sign digit) to right; point after its digit."""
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
        """Display without blanks, e.g. '-12.5' or 'Error'."""
        return self.display().replace(" ", "")

    def dump(self):
        return "display=[%s] sr=%03X %s" % (self.display(), self.sr, self.cpu.dump())
