# MCS4-Twin - Busicom 141-PF in the twin: the original ROM on the board model, paced against the clock
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# The engine behind the page /141pf of the twin. It runs py/mcs4/board_141pf.py in a thread of its
# own at the original speed (or slower, to watch the hammers), takes taps from the page, holds each
# key long enough for the 4004's scan and keeps the paper strip with the colour of every character.
# It starts with the first request of the page and pauses when no page has asked for 30 s, so the
# calculator of 1971 costs nothing while nobody looks at it.
import os
import threading
import time

from .board_141pf import (Busicom141PF, KEYMAP, ALIASES, DP_POSITIONS, ROUNDING, ROUNDING_ALIASES,
                          SECTOR_MS, SECTORS, CYCLE_US, ms_to_cycles)

CYCLES_PER_SECOND = 1e6 / CYCLE_US
FACTORS = (1.0, 0.1, 0.01)          # original speed, 10 %, 1 %
HOLD_MS = 60.0                      # a tap: key down for this much 4004 time ...
GAP_MS = 60.0                       # ... and up for this much before the next one
QUEUE_MAX = 64
PAPER_MAX = 400                     # lines kept; older ones are torn off
IDLE_PAUSE_S = 30.0
STRIKES_KEPT = 48


class Twin141:
    def __init__(self, rom_path):
        with open(rom_path, "rb") as f:
            self.rom = f.read()
        self.lock = threading.Lock()
        self.thread = None
        self.factor = 1.0
        self.paused = False
        self.speed = 0.0
        self.last_poll = 0.0
        self.dp = 0
        self.rounding = "FL"
        self._power_on()

    # ---- board ----------------------------------------------------------
    def _power_on(self):
        b = Busicom141PF(self.rom, dp=self.dp, rounding=self.rounding)
        b.on_strike = self._strike
        b.on_advance = self._advance
        self.board = b
        self.queue = []
        self.held = None
        self.hold_until = 0
        self.gap_until = 0
        self.feed_held = False
        self.base = 0               # number of lines torn off before paper[0]
        self.strikes = []           # recent strikes: [serial, column, row, red, cycle]
        self.serial = 0
        self.fires_seen = 0
        self._acc = 0.0
        self._rebase = True

    def _strike(self, col, row, red):
        self.serial += 1
        self.strikes.append([self.serial, col, row, red, self.board.cpu.cycles])
        if len(self.strikes) > STRIKES_KEPT:
            del self.strikes[0]

    def _advance(self, line):
        b = self.board
        if len(b.paper) > PAPER_MAX:
            cut = len(b.paper) - PAPER_MAX
            del b.paper[:cut]
            self.base += cut

    # ---- thread -----------------------------------------------------------
    def ensure_running(self):
        self.last_poll = time.monotonic()
        if self.thread is None or not self.thread.is_alive():
            self.thread = threading.Thread(target=self._loop, daemon=True)
            self.thread.start()

    def _loop(self):
        last = time.perf_counter()
        mark_t, mark_c = last, self.board.cpu.cycles
        while True:
            now = time.perf_counter()
            idle = time.monotonic() - self.last_poll > IDLE_PAUSE_S
            with self.lock:
                b = self.board
                if self._rebase or idle:
                    self._rebase = False
                    self._acc = 0.0
                    mark_t, mark_c = now, b.cpu.cycles
                elif not self.paused:
                    self._acc += min(now - last, 0.25) * CYCLES_PER_SECOND * self.factor
                    while self._acc >= 1.0:
                        self._keys()
                        self._acc -= b.step()
            last = now
            if now - mark_t >= 1.0:
                self.speed = 0.0 if (self.paused or idle) else \
                    (self.board.cpu.cycles - mark_c) / ((now - mark_t) * CYCLES_PER_SECOND)
                mark_t, mark_c = now, self.board.cpu.cycles
            time.sleep(0.005 if not idle else 0.2)

    def _keys(self):
        """Works off the tap queue in 4004 time; call with the lock held, before each step."""
        b = self.board
        c = b.cpu.cycles
        if self.held is not None:
            if c >= self.hold_until:
                b.key_up(self.held)
                self.held = None
                self.gap_until = c + ms_to_cycles(GAP_MS)
        elif self.queue and c >= self.gap_until:
            self.held = self.queue.pop(0)
            b.key_down(self.held)
            self.hold_until = c + ms_to_cycles(HOLD_MS)

    # ---- requests from the page ----------------------------------------
    def tap(self, keys):
        """keys: one key name or a sequence like '12.3*4.56=' or '8[SQRT]'."""
        names = Busicom141PF.tokens(keys) if (len(keys) > 1 and keys not in KEYMAP) else [keys]
        try:
            names = [Busicom141PF.key_name(k) for k in names]
        except KeyError:
            return False
        with self.lock:
            if len(self.queue) + len(names) > QUEUE_MAX:
                return False
            self.queue.extend(names)
        return True

    def feed(self, down):
        with self.lock:
            self.feed_held = bool(down)
            self.board.feed_button = 1 if down else 0
        return True

    def set_switch(self, dp=None, rounding=None):
        with self.lock:
            if dp is not None:
                if int(dp) not in DP_POSITIONS:
                    return False
                self.dp = int(dp)
                self.board.set_dp(self.dp)
            if rounding is not None:
                r = ROUNDING_ALIASES.get(rounding, rounding)
                if r not in ROUNDING:
                    return False
                self.rounding = r
                self.board.set_rounding(r)
        return True

    def set_speed(self, factor=None, paused=None):
        with self.lock:
            if factor is not None:
                if float(factor) not in FACTORS:
                    return False
                self.factor = float(factor)
            if paused is not None:
                self.paused = bool(paused)
            self._rebase = True
        return True

    def reset(self):
        with self.lock:
            self._power_on()
        return True

    def tear_off(self):
        """Tears off the printed paper (the line under the hammers stays)."""
        with self.lock:
            b = self.board
            self.base += len(b.paper)
            b.paper.clear()
        return True

    @staticmethod
    def _cells(line):
        return [[c[0], c[1]] if c else None for c in line.cells]

    def state(self, since=0):
        """since: the number of lines the page already has (counted from power-on)."""
        self.ensure_running()
        with self.lock:
            b = self.board
            total = self.base + len(b.paper)
            start = max(int(since), self.base)
            if start > total:                       # page from before a reset
                start = self.base
            lines = [self._cells(l) for l in b.paper[start - self.base:]]
            t = b.time_ms()
            return {
                "since": start, "total": total, "base": self.base, "lines": lines,
                "current": self._cells(b.line),
                "strikes": self.strikes[-STRIKES_KEPT:], "serial": self.serial,
                "fires": b.fires, "advances": b.advances,
                "sector": b.sector(), "phase": (t % SECTOR_MS) / SECTOR_MS, "sectors": SECTORS,
                "test": b.cpu.test, "index": 1 if b.sector() == 0 else 0,
                "red": b.red_latch, "pr_sr": b.pr_sr, "kb_col": b.selected_column(),
                "lamps": {"memory": b.lamp_memory, "overflow": b.lamp_overflow, "minus": b.lamp_minus},
                "dp": self.dp, "rounding": self.rounding, "feed": self.feed_held,
                "queue": list(self.queue), "held": self.held,
                "cycles": b.cpu.cycles, "seconds": t / 1000.0, "pc": b.cpu.pc,
                "speed": self.speed, "factor": self.factor, "paused": self.paused,
            }


def default_rom():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "rom", "busicom141pf.bin")
