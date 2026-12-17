# MCS4-Twin - load meter: the rules it must keep on all three firmwares
# Version: P1V3R24 | Magic: MCS4TWIN-P1V3R24-20261217 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
#   no key: not one busy cycle (the scan loop is the baseline)
#   every key: exactly one job, from leaving the loop to coming back
#   multiplication and division take longer than addition; the ms ring adds up to the busy total
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4.asm import assemble_file            # noqa: E402
from mcs4.board_calc7 import Calc7Board       # noqa: E402
from mcs4.board_calc8 import Calc8Board       # noqa: E402
from mcs4.load import RING, LoadMeter, idle_ranges, ranges_for   # noqa: E402

fails = 0


def check(what, ok, detail=""):
    global fails
    if not ok:
        fails += 1
        print("FAIL %s %s" % (what, detail))


for fw in ("calc8", "calc8s", "calc7"):
    asm = assemble_file(os.path.join(ROOT, "asm", fw + ".asm"))
    ranges = ranges_for(asm, fw, os.path.join(ROOT, "boards"))
    check("%s: manifest declares the scan loop" % fw, bool(ranges))
    b = Calc7Board(asm.binary()) if fw == "calc7" else Calc8Board(asm.binary(), variant=fw)
    m = LoadMeter(ranges)
    b.cpu.meter = m
    b.cpu.run_cycles(2000)
    check("%s: power-on is one job" % fw, m.job_count == 1, m.summary())
    busy0 = m.busy
    b.cpu.run_cycles(100000)
    check("%s: no key, no load" % fw, m.busy == busy0, "%d busy cycles while idle" % (m.busy - busy0))
    cost = {}
    for k in "C12+34=C12*34=C99/7=":
        j = m.job_count
        b.press(k)
        check("%s: key %s is one job" % (fw, k), m.job_count == j + 1, "%d jobs" % (m.job_count - j))
        if k in "+*/" or k == "=":
            cost[k + str(len(cost))] = m.jobs[-1][1]
    adds, muls, divs = cost["=1"], cost["=3"], cost["=5"]
    check("%s: 12*34= takes longer than 12+34=" % fw, muls > adds, "%d %d" % (muls, adds))
    check("%s: 99/7= takes longer than 12*34=" % fw, divs > muls, "%d %d" % (divs, muls))
    recent = sum(m.last_ms(RING))
    check("%s: ms ring holds the recent busy cycles" % fw, 0 < recent <= m.busy)
    print("%-7s idle 0, 12+34= %5d, 12*34= %5d, 99/7= %6d cycles (%.1f ms)" % (fw, adds, muls, divs, divs / 92.5))

# CALC7-10E, the evolution of CALC7: RPN computes on the operator key itself, so that key's job is the work
from mcs4.board_calc10e import Calc10EBoard   # noqa: E402
asm = assemble_file(os.path.join(ROOT, "asm", "calc10e.asm"))
ranges = ranges_for(asm, "calc10e", os.path.join(ROOT, "boards"))
check("calc10e: manifest declares the scan loop", bool(ranges))
b = Calc10EBoard(asm.binary())
m = LoadMeter(ranges)
b.cpu.meter = m
b.cpu.run_cycles(2000)
check("calc10e: power-on is one job", m.job_count == 1, m.summary())
busy0 = m.busy
b.cpu.run_cycles(100000)
check("calc10e: no key, no load", m.busy == busy0, "%d busy cycles while idle" % (m.busy - busy0))
cost10 = {}
for seq, op in (("[CLR]12[ENTER]34", "+"), ("[CLR]12[ENTER]34", "*"), ("[CLR]99[ENTER]7", "/"), ("[CLR]2", "SQRT")):
    b.type(seq)
    j = m.job_count
    b.press(op)
    check("calc10e: key %s is one job" % op, m.job_count == j + 1, "%d jobs" % (m.job_count - j))
    cost10[op] = m.jobs[-1][1]
check("calc10e: 12*34 takes longer than 12+34", cost10["*"] > cost10["+"], str(cost10))
check("calc10e: 99/7 takes longer than 12*34", cost10["/"] > cost10["*"], str(cost10))
print("%-7s idle 0, 12+34= %5d, 12*34= %5d, 99/7= %6d, sqrt 2 %6d cycles (%.1f / %.1f ms)" % (
    "calc10e", cost10["+"], cost10["*"], cost10["/"], cost10["SQRT"], cost10["/"] / 92.5, cost10["SQRT"] / 92.5))

# the strip of the twin page: a step once measured never changes while the picture moves on, millisecond by
# millisecond - otherwise measured values wobble as they run to the left
from mcs4.load import JobLog                  # noqa: E402
asm = assemble_file(os.path.join(ROOT, "asm", "calc8.asm"))
b = Calc8Board(asm.binary())
m = LoadMeter(ranges_for(asm, "calc8", os.path.join(ROOT, "boards")))
b.cpu.meter = m
log = JobLog(m)
b.cpu.run_cycles(2000)
for k in "C12*34=C99/7=":
    log.key_down(k)
    b.press(k)
prev, moves, wobble = log.view(), 0, 0
for _ in range(60):                           # 60 ms, one at a time
    b.cpu.run_cycles(93)
    cur = log.view()
    a, c = prev["steps"], cur["steps"]
    if c[:-1] == a[:-1]:
        pass                                  # same stretch: only the running step may grow
    elif c[:-2] == a[1:-1]:
        moves += 1                            # moved on by one whole step
    else:
        wobble += 1
    prev = cur
check("strip: measured steps never change", wobble == 0, "%d wobbles" % wobble)
check("strip: moves on by whole steps (6 in 60 ms)", moves == 6, "%d moves" % moves)
check("strip: the calculations are in it", sum(prev["steps"]) > 4000)

try:
    idle_ranges({"MAIN": 5}, [["MAIN", "NOPE"]])
    check("unknown label refused", False)
except ValueError:
    pass
print("Load meter: %s" % ("FAILED: %d" % fails if fails else "passed"))
sys.exit(1 if fails else 0)
