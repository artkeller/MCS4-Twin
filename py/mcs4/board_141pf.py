# MCS4-Twin - board BUSICOM 141-PF: 4004 + 5x4001 + 2x4002 + 3x4003, printer drum, no display
# Version: P1V3R59 | Magic: MCS4TWIN-P1V3R59-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Our own model of the Busicom 141-PF hardware around the original ROM
# (rom/busicom141pf.bin). Facts taken from published sources, no code copied:
#   - port use, key matrix, drum characters: the annotated listing by Lajos Kintli
#     (4004.com, Busicom-141PF-Calculator_asm_rel-1-0-1, CC BY-NC-SA)
#   - drum timing, active-low signals, hammer stages: Tim McNerney's simulator
#     of the Shinshu Seiki Model 102 printer (CC BY-NC-SA)
#   - fire and advance as the two events of the paper: Chen Steenvoorden's emu-rs
#   - switch positions and worked examples: Unicom 141 operating instructions
#
# Ports
#   TEST      drum sector signal, active low (0 for SECTOR_PULSE_MS at the start of a sector)
#   ROM0 out  bit0 keyboard 4003 clock, bit1 shared data, bit2 printer 4003 clock
#   ROM1 in   key rows of the selected column (1 = key pressed)
#   ROM2 in   bit0 drum index (1 during sector 0), bit3 paper feed button (1 = held)
#   RAM0 out  bit0 red ribbon, bit1 fire hammers, bit3 advance paper
#   RAM1 out  bit0 memory lamp, bit1 overflow lamp, bit2 minus lamp
#
# Key matrix: the keyboard 4003 selects a column with a 0 (stage n = column n);
# columns 0-7 are keys, column 8 the decimal point switch, column 9 the rounding switch.
# Printer: two cascaded 4003 = 20 stages; stage 0 = column 17, stage 1 = column 18,
# stage 2 unused, stages 3-17 = columns 1-15. The hammers strike on the rising edge
# of RAM0 bit1 with the pattern of the shift register. The red ribbon is a latch:
# set by RAM0 bit0, released when the paper advances (the program drops bit0 again
# before the first strike, so the colour must be held mechanically).
from .cpu import MCS4

CYCLE_US = 10.8                 # 8 clocks at 1.35 us
SECTORS = 13
SECTOR_MS = 28.0                # one row of characters, 364 ms per revolution
SECTOR_PULSE_MS = 5.0           # sector signal active at the start of each sector
SECTOR_U = 70000                # 28 ms in units of 0.4 us (a machine cycle is 27 units)

# characters on the drum: [column][row]; column 16 (index 15) is empty and has no hammer. On paper columns 17 and 18
# are two letters wide: M+, M-, II, III, Ex are single characters on the drum.
DIGITS = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", ".", ".", "-"]
COL17 = ["◇", "+", "-", "×", "÷", "M+", "M-", "^", "=", "√", "%", "C", "R"]
COL18 = ["#", "*", "I", "II", "III", "M+", "M-", "T", "K", "E", "Ex", "C", "M"]
DRUM = [DIGITS] * 15 + [[""] * SECTORS] + [COL17, COL18]
COLUMNS = 18

# keys: name -> (column, row); the same table as the scan codes 81-A0 of the ROM
KEYMAP = {
    "CM": (0, 0), "RM": (0, 1), "M-": (0, 2), "M+": (0, 3),
    "SQRT": (1, 0), "%": (1, 1), "M=-": (1, 2), "M=+": (1, 3),
    "DIAMOND": (2, 0), "/": (2, 1), "*": (2, 2), "=": (2, 3),
    "-": (3, 0), "+": (3, 1), "DIAMOND2": (3, 2), "000": (3, 3),
    "9": (4, 0), "6": (4, 1), "3": (4, 2), ".": (4, 3),
    "8": (5, 0), "5": (5, 1), "2": (5, 2), "00": (5, 3),
    "7": (6, 0), "4": (6, 1), "1": (6, 2), "0": (6, 3),
    "S": (7, 0), "EX": (7, 1), "CE": (7, 2), "C": (7, 3),
}
# keys of the real 141-PF (DIAMOND2 and 000 exist in the matrix only)
PANEL_KEYS = [k for k in KEYMAP if k not in ("DIAMOND2", "000")]
ALIASES = {"x": "*", "×": "*", "÷": "/", ":": "/", "√": "SQRT", "R": "SQRT",
           "◇": "DIAMOND", "<>": "DIAMOND"}

DP_POSITIONS = (0, 1, 2, 3, 4, 5, 6, 8)
ROUNDING = {"FL": 0, "5/4": 1, "IN": 8}     # float, round half up, truncate (Unicom labels)
ROUNDING_ALIASES = {"RO": "5/4", "TR": "IN"}

HOLD_MS = 60.0                  # a tap is held at least this long (keys are scanned every sector)
IDLE_PC = 0x01E                 # main loop with an empty key buffer, just after the lamps were written
STUCK_MS = 30000.0              # safety limit for one key


def ms_to_cycles(ms):
    return int(round(ms * 1000.0 / CYCLE_US))


class Line:
    """One printed line: 18 cells, each (text, red) or None."""
    def __init__(self):
        self.cells = [None] * COLUMNS
        self.strikes = 0

    def strike(self, col, row, red):
        ch = DRUM[col][row]
        if ch:
            self.cells[col] = (ch, red)
            self.strikes += 1

    @property
    def red(self):
        return any(c and c[1] for c in self.cells)

    def number(self):
        return "".join(c[0] if c else " " for c in self.cells[:15]).strip()

    def symbols(self):
        return tuple(self.cells[i][0] if self.cells[i] else "" for i in (16, 17))

    def text(self):
        """Columns 1-15, one blank for column 16, then columns 17 and 18 (two wide each)."""
        num = "".join(c[0] if c else " " for c in self.cells[:15])
        s17, s18 = self.symbols()
        return num + " " + s17.ljust(2) + s18.ljust(2)

    def __repr__(self):
        return "Line(%r%s)" % (self.text(), ", red" if self.red else "")


class Busicom141PF:
    keys_text = "".join(k for k in KEYMAP if len(k) == 1)

    def __init__(self, rom, model=4004, dp=0, rounding="FL", pulse_ms=SECTOR_PULSE_MS):
        self.cpu = MCS4(rom, model)
        self.cpu.on_rom_write = self._rom_write
        self.cpu.on_rom_read = self._rom_read
        self.cpu.on_ram_port = self._ram_port
        self.pulse_ms = pulse_ms
        self.pulse_u = int(round(pulse_ms * 2500))
        self.kb_sr = 0x3FF          # keyboard 4003, 10 stages
        self.pr_sr = 0              # printer 4003 x 2, 20 stages
        self.kb_cp = 0
        self.pr_cp = 0
        self.keys = set()           # (column, row) held down
        self.feed_button = 0
        self.dp = 0
        self.rounding = 0
        self.set_dp(dp)
        self.set_rounding(rounding)
        self.ram0 = 0
        self.red_latch = 0
        self.lamps = 0              # RAM1: bit0 memory, bit1 overflow, bit2 minus
        self.paper = []             # finished lines, oldest first
        self.line = Line()          # line under the hammers
        self.on_strike = None       # f(col, row, red), for the haptic click
        self.on_advance = None      # f(line)
        self.fires = 0
        self.advances = 0
        self._update_drum()

    # ---- drum -----------------------------------------------------------
    def time_ms(self):
        return self.cpu.cycles * CYCLE_US / 1000.0

    # drum position in exact integers: units of 0.4 us, 27 per machine cycle (as cpp/busicom141_board.hpp)
    def _units(self):
        return self.cpu.cycles * 27

    def sector(self):
        """Sector of the drum now; sector 0 is the one with the index signal."""
        return (self._units() // SECTOR_U) % SECTORS

    def row_under_hammers(self):
        """Character row a strike prints now. The program fills the shift register for
        row r after the pulse of sector r and fires on the next pulse, so the row passing
        the hammers during sector s is r = s - 1 (counted from the index sector)."""
        return (self.sector() - 1) % SECTORS

    def _update_drum(self):
        self.cpu.test = 0 if (self._units() % SECTOR_U) < self.pulse_u else 1

    # ---- ports ----------------------------------------------------------
    def _rom_write(self, chip, v):
        if chip != 0:
            return
        data = (v >> 1) & 1
        kb = v & 1
        if kb and not self.kb_cp:
            self.kb_sr = ((self.kb_sr << 1) | data) & 0x3FF
        self.kb_cp = kb
        pr = (v >> 2) & 1
        if pr and not self.pr_cp:
            self.pr_sr = ((self.pr_sr << 1) | data) & 0xFFFFF
        self.pr_cp = pr

    def _rom_read(self, chip):
        if chip == 1:
            return self.rows()
        if chip == 2:
            index = 1 if self.sector() == 0 else 0
            return index | (self.feed_button << 3)
        return 0

    def _ram_port(self, bank, chip, v):
        if bank != 0:
            return
        if chip == 1:
            self.lamps = v & 7
            return
        if chip != 0:
            return
        old = self.ram0
        self.ram0 = v
        if v & 1:
            self.red_latch = 1
        if (v & 2) and not (old & 2):
            self._fire()
        if (v & 8) and not (old & 8):
            self._advance()

    def _fire(self):
        self.fires += 1
        row = self.row_under_hammers()
        sr = self.pr_sr
        for stage in range(20):
            if not (sr >> stage) & 1:
                continue
            if stage == 0:
                col = 16
            elif stage == 1:
                col = 17
            elif 3 <= stage <= 17:
                col = stage - 3
            else:
                continue
            self.line.strike(col, row, self.red_latch)
            if self.on_strike:
                self.on_strike(col, row, self.red_latch)

    def _advance(self):
        self.advances += 1
        done = self.line
        self.paper.append(done)
        self.line = Line()
        self.red_latch = 0
        if self.on_advance:
            self.on_advance(done)

    # ---- keyboard and switches ------------------------------------------
    def selected_column(self):
        low = ~self.kb_sr & 0x3FF
        if low and not (low & (low - 1)):
            return low.bit_length() - 1
        return None

    def rows(self):
        col = self.selected_column()
        if col is None:
            return 0
        if col == 8:
            return self.dp
        if col == 9:
            return self.rounding
        r = 0
        for c, row in self.keys:
            if c == col:
                r |= 1 << row
        return r

    def set_dp(self, n):
        if n not in DP_POSITIONS:
            raise ValueError("decimal point switch: 0-6 or 8")
        self.dp = n

    def set_rounding(self, name):
        name = ROUNDING_ALIASES.get(name, name)
        if name not in ROUNDING:
            raise ValueError("rounding switch: FL, 5/4 or IN")
        self.rounding = ROUNDING[name]

    @staticmethod
    def key_name(k):
        k = ALIASES.get(k, k)
        k = k.upper() if k.upper() in KEYMAP else k
        if k not in KEYMAP:
            raise KeyError("no such key: %r" % k)
        return k

    def key_down(self, k):
        self.keys.add(KEYMAP[self.key_name(k)])

    def key_up(self, k):
        self.keys.discard(KEYMAP[self.key_name(k)])

    # ---- running --------------------------------------------------------
    def step(self):
        self._update_drum()
        return self.cpu.step()

    def run_cycles(self, n):
        end = self.cpu.cycles + n
        while self.cpu.cycles < end:
            self.step()

    def run_ms(self, ms):
        end = self.cpu.cycles + ms_to_cycles(ms)
        while self.cpu.cycles < end:
            self.step()

    def settle(self, limit_ms=STUCK_MS):
        """Runs until the program is back in its main loop with an empty key buffer."""
        end = self.cpu.cycles + ms_to_cycles(limit_ms)
        while self.cpu.cycles < end:
            self.step()
            if self.cpu.pc == IDLE_PC:
                return True
        raise RuntimeError("141-PF did not return to its main loop within %d ms" % limit_ms)

    def press(self, k, hold_ms=HOLD_MS):
        self.key_down(k)
        self.run_ms(hold_ms)
        self.key_up(k)
        self.run_ms(hold_ms)
        self.settle()

    def feed(self, lines=1):
        start = len(self.paper)
        self.feed_button = 1
        while len(self.paper) < start + lines:
            self.step()
        self.feed_button = 0
        self.settle()

    @staticmethod
    def tokens(text):
        """'12.3 x 4.56 =' -> keys. Multi-letter keys are written in brackets: [CM] [SQRT] [EX]."""
        out = []
        i = 0
        while i < len(text):
            ch = text[i]
            if ch.isspace():
                i += 1
            elif ch == "[":
                j = text.index("]", i)
                out.append(text[i + 1:j])
                i = j + 1
            else:
                out.append(ch)
                i += 1
        return out

    def type(self, text):
        start = len(self.paper)
        for k in self.tokens(text):
            self.press(k)
        return self.paper[start:]

    def power_on(self):
        """Lets the drum and the program start up (the ROM needs no initialisation)."""
        self.run_ms(SECTOR_MS * SECTORS * 2)
        self.settle()

    # ---- display of the state -------------------------------------------
    @property
    def lamp_memory(self):
        return bool(self.lamps & 1)

    @property
    def lamp_overflow(self):
        return bool(self.lamps & 2)

    @property
    def lamp_minus(self):
        return bool(self.lamps & 4)

    def tape(self, last=None):
        lines = self.paper if last is None else self.paper[-last:]
        return [l.text() for l in lines]
