# MCS4-Twin - boards CALC8 and CALC8S: 4004 + 3x4001 + 4002 + 4003, 8 hex displays, 16 keys
# Version: P1V1R14 | Magic: MCS4TWIN-P1V1R14-20261207 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# CALC8   The 4003 Q lines select a display AND a key column. A display
#         latches while its Q line is 1 with the outputs enabled
#         (the inverters for the polarity of the HP displays are part of the model).
#         Minus lamp on ROM 2, bit 0.
# CALC8S  Key columns come from the ROM 2 port, the 4003 selects the displays only.
#         A display is open while its Q line is 0 (connected directly,
#         no inverters); with the outputs disabled all Q lines are 0.
#         Minus lamp on ROM 0, bit 3.
from .cpu import MCS4

KEYS = "0123456789+-*/=C"       # position = key code = 4 * column + row
HEX = "0123456789ABCDEF"
VARIANTS = ("calc8", "calc8s")

# key press in script mode, in machine cycles (10.8 us per cycle)
HOLD_CYCLES = 4000              # key held: about 43 ms
IDLE_DIGIT = 4000               # pause after a digit key
IDLE_OPER = 40000               # pause after an operator key: about 0.43 s


class Calc8Board:
    keys_text = KEYS
    def __init__(self, rom, model=4004, variant="calc8"):
        if variant not in VARIANTS:
            raise ValueError("variant must be calc8 or calc8s")
        self.cpu = MCS4(rom, model)
        self.variant = variant
        self.cpu.on_rom_write = self._rom_write
        self.cpu.on_rom_read = self._rom_read
        self.cpu.on_ram_port = self._ram_port
        self.sr = 0             # 4003: ten shift register stages
        self.cp = 0             # 4003: last level at the clock input
        self.en = 0             # 4003: outputs enabled
        self.bus = 0            # display data bus (4002 port)
        self.cols = 0           # CALC8S: key columns on the ROM 2 port
        self.latch = [0] * 8    # latches of the eight displays, index 0 = right
        self.keys = 0           # bit mask of the pressed keys
        self.minus = 0          # minus lamp
        self.reads = 0          # counter: key row reads with active columns
        self.hits = 0           # counter: reads that saw a pressed key
        self.last_rows = 0      # result of the last key row read
        self.strobes = 0        # counter: latch events into a display (latch closes)
        self._open = self._open_mask()

    # ---- displays -------------------------------------------------------
    def _open_mask(self):
        """Bit mask of the displays whose latch is open right now."""
        if self.variant == "calc8":
            return (self.sr & 0xFF) if self.en else 0
        q = (self.sr & 0xFF) if self.en else 0
        return ~q & 0xFF

    def _update(self):
        new = self._open_mask()
        for i in range(8):
            if (new >> i) & 1:
                self.latch[i] = self.bus
        if self.variant == "calc8":
            # CALC8: every latch with an open line counts (unchanged behaviour)
            self.strobes += bin(new).count("1")
        else:
            self.strobes += bin(self._open & ~new & 0xFF).count("1")
        self._open = new

    def _rom_write(self, chip, v):
        if chip == 0:
            cp = v & 1
            if cp and not self.cp:
                self.sr = ((self.sr << 1) | ((v >> 1) & 1)) & 0x3FF
            self.cp = cp
            self.en = (v >> 2) & 1
            if self.variant == "calc8s":
                self.minus = (v >> 3) & 1
            self._update()
        elif chip == 2:
            if self.variant == "calc8":
                self.minus = v & 1
            else:
                self.cols = v & 15

    def _ram_port(self, bank, chip, v):
        if bank == 0 and chip == 0:
            self.bus = v
            self._update()

    # ---- keyboard -------------------------------------------------------
    def _col_mask(self):
        if self.variant == "calc8":
            return (self.sr & 15) if self.en else 0
        return self.cols

    def _rom_read(self, chip):
        if chip != 1:
            return 0
        if not self._col_mask():
            return 0
        rows = self.rows()
        self.last_rows = rows
        self.reads += 1
        if rows:
            self.hits += 1
        return rows

    def rows(self):
        """Levels of the four key rows as ROM 1 would read them now."""
        cols = self._col_mask()
        rows = 0
        for k in range(16):
            if (self.keys >> k) & 1 and (cols >> (k >> 2)) & 1:
                rows |= 1 << (k & 3)
        return rows

    # ---- operation ----------------------------------------------------
    def key_down(self, ch):
        self.keys |= 1 << KEYS.index(ch.upper())

    def key_up(self, ch):
        self.keys &= ~(1 << KEYS.index(ch.upper()))

    def press(self, ch):
        ch = ch.upper()
        self.key_down(ch)
        self.cpu.run_cycles(HOLD_CYCLES)
        self.key_up(ch)
        self.cpu.run_cycles(IDLE_DIGIT if ch.isdigit() else IDLE_OPER)

    def type(self, text):
        for ch in text:
            if not ch.isspace():
                self.press(ch)

    def display(self):
        """Display from left to right, minus lamp as the first character."""
        return ("-" if self.minus else " ") + "".join(HEX[self.latch[i]] for i in range(7, -1, -1))

    def dump(self):
        return "display=[%s] sr=%03X %s" % (self.display(), self.sr, self.cpu.dump())
