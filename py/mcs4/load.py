# MCS4-Twin - load meter: how much of its time the 4004 spends calculating
# Version: P1V3R17 | Magic: MCS4TWIN-P1V3R17-20261217 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# The 4004 never idles: without a key it runs its scan loop (keyboard, and on CALC8 and CALC7 the
# displays) for ever. "Load" here is the share of cycles spent outside that loop - in the routines a
# key sets off. The loop is declared per board in its manifest ("idle_loop": label ranges, e.g.
# [["MAIN", "KEY"]] = from MAIN up to, not including, KEY); the assembler turns the labels into
# addresses. Every instruction is accounted to the address it was fetched from.
#
#   busy        busy cycles in total
#   ms ring     busy cycles per millisecond of 4004 time (92.5 cycles), the last RING milliseconds
#   jobs        each stretch outside the loop: (start cycle, cycles) - from a key's handling to the
#               return to the loop
#
# The C++ twin of this file is cpp/load.hpp; tests/test_twins.py checks that both count alike.
import json
import os

RING = 4096                  # milliseconds kept
JOBS = 32                    # jobs kept


def ms_of(cycle):
    """Millisecond of 4004 time a cycle falls in: 92.5 cycles per millisecond."""
    return cycle * 2 // 185


def idle_ranges(symbols, labels):
    """[(lo, hi), ...] from label pairs [[from, to], ...]; hi is the first address after the loop."""
    out = []
    for lo, hi in labels:
        if lo not in symbols or hi not in symbols:
            raise ValueError("idle_loop: label %s or %s not in the firmware" % (lo, hi))
        if symbols[lo] >= symbols[hi]:
            raise ValueError("idle_loop: %s must come before %s" % (lo, hi))
        out.append((symbols[lo], symbols[hi]))
    return out


def ranges_for(asm, fw, boards_dir=None):
    """Idle ranges of a built-in firmware from boards/<fw>.board.json; None if it declares none."""
    boards_dir = boards_dir or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "boards")
    path = os.path.join(boards_dir, fw + ".board.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        labels = json.load(f).get("idle_loop")
    return idle_ranges(asm.symbols, labels) if labels else None


class LoadMeter:
    def __init__(self, ranges):
        self.ranges = tuple(ranges)
        self.busy = 0
        self.ring = [0] * RING
        self.cur = 0                 # newest millisecond in the ring
        self.in_job = False
        self.job_start = 0
        self.job_busy = 0
        self.jobs = []               # newest last, at most JOBS
        self.job_count = 0

    def idle(self, pc):
        for lo, hi in self.ranges:
            if lo <= pc < hi:
                return True
        return False

    def account(self, pc, n, end):
        """One instruction fetched at pc took n cycles and ended at cycle end."""
        start = end - n
        m = ms_of(start)
        if m > self.cur:             # new milliseconds: clear them
            for k in range(self.cur + 1, min(m, self.cur + RING) + 1):
                self.ring[k % RING] = 0
            self.cur = m
        if self.idle(pc):
            if self.in_job:
                self.in_job = False
                self.jobs.append((self.job_start, self.job_busy))
                if len(self.jobs) > JOBS:
                    del self.jobs[0]
                self.job_count += 1
            return
        self.busy += n
        self.ring[m % RING] += n
        if not self.in_job:
            self.in_job = True
            self.job_start = start
            self.job_busy = 0
        self.job_busy += n

    def last_ms(self, count):
        """Busy cycles of the last count milliseconds, oldest first."""
        count = min(count, RING)
        return [self.ring[(self.cur - count + 1 + i) % RING] for i in range(count)]

    def summary(self):
        """One line, character-identical to LoadMeter::summary() of the C++ core."""
        return "busy=%d jobs=%d last=%s" % (self.busy, self.job_count,
                                             ",".join("%d:%d" % j for j in self.jobs[-8:]))


# ---- jobs put down to what they did (the twin of loadlog.h on the touch board) ----------------------
CLASS_NAMES = ("0-9", "+", "−", "×", "÷", "C")
VIEW_MS = 3200                # milliseconds of history in a view


def key_class(k):
    return {"+": 1, "-": 2, "*": 3, "/": 4, "C": 5, "E": 5}.get(k, 0)


class JobLog:
    """A calculator computes an operation when the next one or = is pressed, so the job of = (or of the
    next operator) belongs to the operation still pending: in 12 x 34 = the long job comes with =, and
    it is the multiplication. Same rules as BoardLoad in loadlog.h."""

    names = CLASS_NAMES

    def __init__(self, meter):
        self.meter = meter
        self.key = ""
        self.pending = ""
        self.seen = 0
        self.jobs = 0
        self.last_key = ""
        self.last_cycles = 0
        self.cls_last = [0] * len(self.names)
        self.cls_max = [0] * len(self.names)
        self.cls_count = [0] * len(self.names)

    def key_down(self, k):
        self.collect()                # jobs finished so far belong to the key before
        self.key = k

    def collect(self):
        m = self.meter
        while self.seen < m.job_count:
            back = m.job_count - 1 - self.seen
            cycles = m.jobs[-1 - back][1] if back < len(m.jobs) else 0
            self.seen += 1
            k = self.key
            if not k:
                continue                              # power-on
            if k in "+-*/=":
                if self.pending:
                    c = key_class(self.pending)       # it computed the pending operation
                elif k != "=":
                    c = key_class(k)                  # first operand stored
                else:
                    c = -1                            # = with nothing pending
                self.pending = "" if k == "=" else k
            else:
                c = key_class(k)
                if k == "C":
                    self.pending = ""
            self.jobs += 1
            self.last_key, self.last_cycles = k, cycles
            if c < 0:
                continue
            self.cls_last[c] = cycles
            self.cls_max[c] = max(self.cls_max[c], cycles)
            self.cls_count[c] += 1

    def view(self, step_ms=10):
        """For the twin page: busy cycles summed per step_ms over the last VIEW_MS, oldest first (on fixed
        stretches of 4004 time), the load of the last second in percent, and the classes."""
        self.collect()
        m = self.meter
        # steps on fixed stretches of 4004 time (0-9 ms, 10-19 ms, ...), not counted back from now: a step
        # once measured never changes, the picture only moves on by whole steps; the last one is running
        n = VIEW_MS // step_ms
        newest = m.cur // step_ms
        oldest_kept = m.cur - RING + 1
        steps = []
        for b in range(newest - n + 1, newest + 1):
            s = 0
            if b >= 0:
                for k in range(max(b * step_ms, oldest_kept, 0), (b + 1) * step_ms):
                    if k <= m.cur:
                        s += m.ring[k % RING]
            steps.append(s)
        ms = m.last_ms(1000)
        pct = min(100, round(sum(ms) * 100 / 92500))
        return {"step_ms": step_ms, "steps": steps, "pct": pct, "busy": self.meter.busy, "jobs": self.jobs,
                "last_key": self.last_key, "last_cycles": self.last_cycles,
                "classes": [{"name": n, "last": self.cls_last[i], "max": self.cls_max[i], "count": self.cls_count[i]}
                            for i, n in enumerate(self.names)]}


# ---- CALC7-10E: Reverse Polish Notation computes at once, so every job belongs to its own key ----------
RPN_NAMES = ("0-9", "ENTER", "+ −", "×", "÷", "√ 1/x x²", "x↔y …")
RPN_CLASS = {"ENTER": 1, "+": 2, "-": 2, "*": 3, "/": 4, "SQRT": 5, "1/X": 5, "X2": 5}


class JobLogRPN(JobLog):
    """Jobs of the RPN calculator: the operator key itself does the work (no pending operation)."""
    names = RPN_NAMES

    def collect(self):
        m = self.meter
        while self.seen < m.job_count:
            back = m.job_count - 1 - self.seen
            cycles = m.jobs[-1 - back][1] if back < len(m.jobs) else 0
            self.seen += 1
            k = self.key
            if not k:
                continue                              # power-on
            c = RPN_CLASS.get(k, 0 if k in ("0123456789") or k in (".", "CHS", "EEX") else 6)
            self.jobs += 1
            self.last_key, self.last_cycles = k, cycles
            self.cls_last[c] = cycles
            self.cls_max[c] = max(self.cls_max[c], cycles)
            self.cls_count[c] += 1
