# MCS4-Twin - Busicom 141-PF in the twin: the original ROM on the board model, paced against the clock
# Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# The engine behind the page /141pf of the twin (tabs Calculator, Lab, Block diagram, CPU, Source). It runs py/mcs4/board_141pf.py in a thread of its
# own at the original speed (or slower, to watch the hammers), takes taps from the page, holds each
# key long enough for the 4004's scan and keeps the paper strip with the colour of every character.
# It starts with the first request of the page and pauses when no page has asked for 30 s, so the
# calculator of 1971 costs nothing while nobody looks at it.
import collections
import os
import re
import threading
import time

from .board_141pf import (Busicom141PF, KEYMAP, ALIASES, DP_POSITIONS, ROUNDING, ROUNDING_ALIASES,
                          SECTOR_MS, SECTORS, SECTOR_U, CYCLE_US, IDLE_PC, ms_to_cycles)
from .disasm import decode
from .time141 import TimeMeter
from . import busphase
from . import vm141

CYCLES_PER_SECOND = 1e6 / CYCLE_US
FACTORS = (1.0, 0.1, 0.01)          # the buttons: original speed, 10 %, 1 %
SLOWEST = 0.0001                    # the slider below 1 % goes down to 0.01 %, as for our own boards
FINE = 0.0101                       # at or below this the bus is recorded phase by phase (mcs4/busphase.py)
IDLE_WAIT_MS = 15000.0              # the next key waits for the main loop, at most this long
HOLD_MS = 60.0                      # a tap: key down for this much 4004 time ...
GAP_MS = 60.0                       # ... and up for this much before the next one
QUEUE_MAX = 64
PAPER_MAX = 400                     # lines kept; older ones are torn off
IDLE_PAUSE_S = 30.0
STRIKES_KEPT = 48
EVENTS_KEPT = 12000                 # port changes for the logic analyzer (about 4 s at full speed)
EVENTS_SENT = 4000
VM_KEPT = 48                        # pseudo instructions remembered for the CPU tab and the lab's VM trace
TRAIL_KEPT = 24                     # last PCs for the source tab
DLOG_KEPT = 1000                    # lines of the dark lab's execution log (a ring, as in the lab of our own boards)
DLOG_SENT = 400
PSFETCH = 0x300                     # our label: fetches the next pseudo instruction (FIN 1P, R0R1 = pseudo IP)
PSEXEC = 0x100                      # JIN 1P: the pseudo instruction byte is the address of its routine in page 1
PSFETCH4 = 0x40A                    # the square root's own interpreter in ROM 4 fetches here (FIN 1P) ...
PSEXEC4 = 0x450                     # ... and dispatches here (JIN 1P into page 4)
PSRET = {0x057: 3, 0x40E: 4}        # where a pseudo routine returns to its interpreter (BBL 0 / BBL 1)
# Our own names for the eight RAM registers (their roles as documented for the original program):
RAM_NAMES = ["KEYBUF", "WORK", "DIVD", "RESULT", "CONST", "SUBTOT", "TOTAL", "MEMORY"]


class Instrumented141(Busicom141PF):
    """The board model with probes for the twin's lab, CPU and source tabs: every change of a port
    (cycle, port, value), the pseudo instructions the 4004 interprets, the last PCs. The board itself
    stays as it is, so tests and the C++ model compare against the plain model."""

    def __init__(self, *a, **kw):
        self.events = collections.deque(maxlen=EVENTS_KEPT)
        self.ev_serial = 0
        self._last = {}
        self.vm = collections.deque(maxlen=VM_KEPT)
        self.vm_serial = 0
        self.trail = collections.deque(maxlen=TRAIL_KEPT)
        self.tm = TimeMeter(a[0] if a else kw["rom"])      # where the time goes, per sector and per job
        # the dark lab's log: [serial, cycle, kind, data...]; kinds KEY, VM, HAMMER, LINE, JOB (page: /b/141pf/dark)
        self.dlog = collections.deque(maxlen=DLOG_KEPT)
        self.dserial = 0
        self.fine = False                                  # slow motion or single step: record the bus
        self.bus_log = collections.deque(maxlen=64)
        super().__init__(*a, **kw)

    def dark(self, kind, *data):
        self.dserial += 1
        self.dlog.append([self.dserial, self.cpu.cycles, kind] + list(data))

    def _probe(self, port, v):
        if self._last.get(port) != v:
            self._last[port] = v
            self.ev_serial += 1
            self.events.append((self.ev_serial, self.cpu.cycles, port, v))

    def _rom_write(self, chip, v):
        super()._rom_write(chip, v)
        if chip == 0:
            self._probe("R0", v & 7)

    def _rom_read(self, chip):
        v = super()._rom_read(chip)
        if chip in (1, 2):
            self._probe("R%d" % chip, v)
        return v

    def _ram_port(self, bank, chip, v):
        super()._ram_port(bank, chip, v)
        if bank == 0 and chip in (0, 1):
            self._probe("M%d" % chip, v & 15)

    def step(self):
        c = self.cpu
        pc = c.pc
        lj = self.tm.last_job
        self.trail.append(pc)
        if pc == PSFETCH or pc == PSFETCH4:
            page = 3 if pc == PSFETCH else 4
            ip = (page << 8) | (c.r[0] << 4) | c.r[1]
            op = c.rom[ip] if ip < len(c.rom) else 0
            if self.vm and self.vm[-1][5] == "?":
                self.vm[-1][5] = "x"                   # the last one left the VM and came back
            self.vm_serial += 1
            # serial, cycle, pseudo IP, byte, routine, outcome (n next, j jump, s skip, x left the VM), target, sector
            self.vm.append([self.vm_serial, c.cycles, ip, op, (PSEXEC if page == 3 else PSEXEC4) | op, "?", -1,
                            (c.cycles * 27) // SECTOR_U])
            self.dark("VM", ip, op, page)
        elif pc in PSRET and self.vm and self.vm[-1][5] == "?":
            e = self.vm[-1]
            if c.acc == 0:
                e[5] = "n"
            else:
                e[5] = "j" if c.cy else "s"
                e[6] = (e[2] & 0xF00) | c.rom[e[2] + 1]
        c0 = c.cycles
        pre = busphase.pre(c) if self.fine else None
        r = super().step()
        if pre:
            self.bus_log.extend(busphase.post(c, pre))
        self.tm.account(pc, c.cycles - c0, (c.cycles * 27) // SECTOR_U)
        self.tm.account_job(pc, c.cycles - c0, IDLE_PC)
        if self.tm.last_job is not lj and self.tm.last_job:
            self.dark("JOB", self.tm.last_job[0], list(self.tm.last_job[1]))
        return r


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
        b = Instrumented141(self.rom, dp=self.dp, rounding=self.rounding)
        b.on_strike = self._strike
        b.on_advance = self._advance
        b.fine = getattr(self, "paused", False) or getattr(self, "factor", 1.0) <= FINE
        self.board = b
        self.queue = []
        self.held = None
        self.hold_until = 0
        self.gap_until = 0
        self.idle_by = 0
        self.seen_idle = True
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
        self.board.dark("HAMMER", col, row, 1 if red else 0)
        if len(self.strikes) > STRIKES_KEPT:
            del self.strikes[0]

    def _advance(self, line):
        b = self.board
        b.dark("LINE", "".join(c[0] if c else " " for c in line.cells).rstrip(),
               1 if any(c and c[1] for c in line.cells) else 0)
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
                b.dark("KEY", self.held, 0)
                self.held = None
                self.gap_until = c + ms_to_cycles(GAP_MS)
                self.idle_by = c + ms_to_cycles(IDLE_WAIT_MS)
                self.seen_idle = False
        elif self.queue and not self.seen_idle and b.cpu.pc == IDLE_PC:
            self.seen_idle = True           # back in the main loop: the key is taken, printing done
        elif self.queue and c >= self.gap_until and (self.seen_idle or c >= self.idle_by):
            self.held = self.queue.pop(0)
            b.tm.key(self.held)
            b.key_down(self.held)
            b.dark("KEY", self.held, 1)
            self.hold_until = c + ms_to_cycles(HOLD_MS)

    # ---- requests from the page ----------------------------------------
    @staticmethod
    def switches_of(keys):
        """Switch settings written in parentheses, e.g. '(DP 2, IN)'. They hold for the whole sequence,
        wherever they stand. Returns (keys without them, {dp, rounding}, None) or (None, None, reason)."""
        sw = {}
        groups = re.findall(r"\(([^()]*)\)", keys)
        rest = re.sub(r"\([^()]*\)", " ", keys)
        if "(" in rest or ")" in rest:
            return None, None, "a '(' or ')' without its partner - switch settings are written as (DP 2, IN)"
        if len(groups) > 1:
            return None, None, "two switch settings in one sequence - one (DP n, FL|5/4|IN) holds for the whole sequence"
        for part in (groups[0].split(",") if groups else []):
            w = part.strip().upper().replace("=", " ")
            if not w:
                continue
            m = re.fullmatch(r"DP\s*(\d+)", w)
            if m:
                if int(m.group(1)) not in DP_POSITIONS:
                    return None, None, "DP %s does not exist - the switch has 0 1 2 3 4 5 6 8" % m.group(1)
                sw["dp"] = int(m.group(1))
            elif ROUNDING_ALIASES.get(w, w) in ROUNDING:
                sw["rounding"] = ROUNDING_ALIASES.get(w, w)
            else:
                return None, None, "%r is no switch setting - write DP 0-6 or 8, and FL, 5/4 or IN" % part.strip()
        return rest, sw, None

    @staticmethod
    def check(keys):
        """(key names, None) for a valid sequence, else (None, reason in English) - the page shows it."""
        keys, _, err = Twin141.switches_of(keys)
        if err:
            return None, err
        if not keys.strip():
            return None, "no keys in the sequence"
        if keys in KEYMAP or keys.upper() in KEYMAP:
            return [Busicom141PF.key_name(keys)], None
        depth = 0
        for i, ch in enumerate(keys):
            if ch == "[":
                if depth:
                    return None, "'[' at position %d inside brackets - a bracket opened before is not closed" % (i + 1)
                depth = 1
            elif ch == "]":
                if not depth:
                    return None, "']' at position %d without '[' before it" % (i + 1)
                depth = 0
        if depth:
            return None, "a '[' is not closed - multi-letter keys are written as [CM], [SQRT], [M+]"
        names = []
        for k in Busicom141PF.tokens(keys):
            try:
                names.append(Busicom141PF.key_name(k))
            except KeyError:
                multi = "[%s]" % k if len(k) > 1 else k
                return None, "no key %s on the 141-PF. Keys: 0-9 . 00 000 + - * / = %% and [CM] [RM] [M+] [M-] " \
                             "[M=+] [M=-] [SQRT] [DIAMOND] [EX] [S] [CE] [C]" % multi
        if len(names) > QUEUE_MAX:
            return None, "%d keys - at most %d at once" % (len(names), QUEUE_MAX)
        return names, None

    def tap(self, keys):
        """keys: one key name or a sequence like '12.3*4.56=' or '8[SQRT]'. Returns None or the reason."""
        names, err = self.check(keys)
        if err:
            return err
        sw = self.switches_of(keys)[1]
        if sw:
            self.set_switch(sw.get("dp"), sw.get("rounding"))       # before the first key of the sequence
        with self.lock:
            if len(self.queue) + len(names) > QUEUE_MAX:
                return "the machine still has %d keys to work off - wait a moment" % len(self.queue)
            self.queue.extend(names)
        return None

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
                f = float(factor)
                if f not in FACTORS and not SLOWEST * 0.999 <= f <= FINE:   # the buttons, or the slider 1 %-0.01 %
                    return False
                self.factor = f
            if paused is not None:
                self.paused = bool(paused)
            self.board.fine = self.paused or self.factor <= FINE
            self._rebase = True
        return True

    def step(self, n=1, cycles=0):
        """Single steps while paused (CPU and source tabs): n instructions, or as many as fill the
        given number of machine cycles (one drum sector is 2593)."""
        n = max(1, min(int(n), 100000))
        cycles = max(0, min(int(cycles), 1000000))
        with self.lock:
            if not self.paused:
                return False
            b = self.board
            b.fine = True                                  # a single step always shows its bus phases
            if cycles:
                end = b.cpu.cycles + cycles
                while b.cpu.cycles < end:
                    self._keys()
                    b.step()
            else:
                for _ in range(n):
                    self._keys()
                    b.step()
        return True

    def step_vm(self, n=1):
        """While paused: run until n more pseudo instructions have been fetched (the VM's single step)."""
        n = max(1, min(int(n), 1000))
        with self.lock:
            if not self.paused:
                return False
            b = self.board
            want = b.vm_serial + n
            end = b.cpu.cycles + 40 * SECTOR_U // 27      # at most 40 drum sectors
            while b.vm_serial < want and b.cpu.cycles < end:
                self._keys()
                b.step()
            # stop on the fetch itself, so the page shows the instruction about to run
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

    def _lab(self, ev):
        b = self.board
        evs = [list(e) for e in b.events if e[0] > ev][-EVENTS_SENT:]
        rows = [0] * 8
        for col, row in b.keys:
            rows[col] |= 1 << row
        return {"time": b.tm.state(), "vm": [list(v) for v in b.vm][-28:],
                "events": evs, "ev_serial": b.ev_serial, "kb_sr": b.kb_sr, "pr_sr": b.pr_sr,
                "key_rows": rows, "pulse_u": b.pulse_u, "sector_u": SECTOR_U,
                "ports": {p: b._last.get(p, 0) for p in ("R0", "R1", "R2", "M0", "M1")}}

    def _cpu(self):
        b = self.board
        c = b.cpu
        ln, mn, ops, _ = decode(c.rom, c.pc, c.model)
        regs = []
        for n in range(8):
            chip, reg = n >> 2, n & 3
            base = (chip << 6) | (reg << 4)
            stat = [c.stat[(((chip << 2) | reg) << 2) + i] for i in range(4)]
            regs.append({"name": RAM_NAMES[n], "digits": [c.ram[base + i] for i in range(16)], "status": stat})
        return {"r": list(c.r[:16]), "acc": c.acc, "cy": c.cy, "pc": c.pc, "stack": list(c.addr), "sp": c.sp,
                "instr": (mn + " " + ", ".join(ops)).strip(), "len": ln, "test": c.test, "model": c.model,
                "ram": regs, "vm": [list(v) for v in b.vm][-16:], "trail": list(b.trail)}

    def state(self, since=0, detail="", ev=0, dl=0):
        """since: the number of lines the page already has (counted from power-on);
        detail: lab, block, cpu or asm adds what that tab needs; ev: events the page already has."""
        self.ensure_running()
        with self.lock:
            b = self.board
            extra = {}
            if detail in ("lab", "block"):
                extra["lab"] = self._lab(ev)
            if detail in ("cpu", "asm", "dark"):
                extra["cpu"] = self._cpu()
            if detail == "dark":
                lab = self._lab(10 ** 12)              # no port events: the dark lab draws from the log and the state
                lab["time"] = b.tm.state()
                extra["lab"] = lab
                extra["dlog"] = [e for e in b.dlog if e[0] > dl][-DLOG_SENT:]
                extra["bus"] = list(b.bus_log) if b.fine else []
                extra["dserial"] = b.dserial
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
                **extra,
            }


def source_lines(asm_path):
    """Our source of the 141-PF for the source tab: lines, and for each address the line it is on."""
    lines = open(asm_path, encoding="utf-8").read().split("\n")
    where = {}
    labels = {}
    for i, l in enumerate(lines):
        m = re.search(r"/ ([0-9A-F]{3})(?:-([0-9A-F]{3}))?H?\s", l + " ")
        if not m or l.lstrip().startswith("/"):
            continue
        a = int(m.group(1), 16)
        where.setdefault(a, i)
        lab = re.match(r"([A-Z][A-Z0-9_]*),", l)
        if lab:
            labels[a] = lab.group(1)
    return {"lines": lines, "where": {"%03X" % a: i for a, i in where.items()},
            "labels": {"%03X" % a: n for a, n in labels.items()}}


def default_asm():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "asm", "busicom141pf.asm")


def default_rom():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "rom", "busicom141pf.bin")
