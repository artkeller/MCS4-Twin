# MCS4-Twin - tests of CALC7-10E: arithmetic against Python's decimal module, keys and display
# Version: P1V3R31 | Magic: MCS4TWIN-P1V3R31-20261218 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# 1. The arithmetic routines of the firmware (FADD, FSUB, FMUL, FDIV, FSQRT) are called directly on
#    the 4004 with random operands and compared with the exact result, rounded half up: 13 digits
#    with guard digits, 10 digits with the switch on "ten digits". Every result must be exact.
# 2. Key sequences on the board model: entry, stack, display modes, errors, the switch.
import os
import random
import sys
from decimal import Decimal, getcontext, ROUND_HALF_UP

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4 import asm                                    # noqa: E402
from mcs4.cpu import MCS4                               # noqa: E402
from mcs4.board_calc10e import Calc10EBoard             # noqa: E402

getcontext().prec = 60
A_ = asm.Assembler()
A_.assemble(open(os.path.join(ROOT, "asm", "calc10e.asm"), encoding="utf-8").read())
ROM = bytes(A_.binary())
SYM = A_.symbols
fails = []


def check(name, got, want):
    if got != want:
        fails.append(name)
        print("FAIL %s: got %r, want %r" % (name, got, want))


def setnum(cpu, r, v):
    base, st = r * 16, r * 4
    for i in range(16):
        cpu.ram[base + i] = 0
    if v == 0:
        cpu.stat[st:st + 4] = bytes([0, 8, 0, 0])
        return
    e = abs(v).adjusted()
    digits = str(int(abs(v).scaleb(12 - e)))
    for i, ch in enumerate(digits):
        cpu.ram[base + 12 - i] = int(ch)
    f = e + 128
    cpu.stat[st:st + 4] = bytes([1 if v < 0 else 0, f >> 4, f & 15, 0])


def getnum(cpu, r):
    base, st = r * 16, r * 4
    if any(cpu.ram[base + i] for i in (13, 14, 15)):
        return "unnormalized"
    digits = "".join(str(cpu.ram[base + 12 - i]) for i in range(13))
    if not int(digits):
        return Decimal(0)
    v = Decimal(int(digits)).scaleb(cpu.stat[st + 1] * 16 + cpu.stat[st + 2] - 128 - 12)
    return -v if cpu.stat[st] else v


def call(cpu, label):
    ret = 0xFF0
    cpu.addr = [0] * len(cpu.addr)
    cpu.sp = cpu.depth = 0
    cpu.addr[0] = ret
    cpu._push(SYM[label])
    end = cpu.cycles + 200000
    while not (cpu.sp == 0 and cpu.addr[0] == ret):
        cpu.step()
        if cpu.cycles > end:
            raise RuntimeError("no return from " + label)
    return cpu.max_depth


def rounded(v, n):
    if v == 0:
        return Decimal(0)
    e = v.adjusted()
    r = v.quantize(Decimal(1).scaleb(e - n + 1), rounding=ROUND_HALF_UP)
    return r


def operand(n):
    m = random.randint(10 ** (n - 1), 10 ** n - 1)
    return random.choice((1, -1)) * Decimal(m).scaleb(random.randint(-25, 25) - n + 1)


OPS = {"+": ("FADD", lambda x, y: x + y), "-": ("FSUB", lambda x, y: x - y),
       "*": ("FMUL", lambda x, y: x * y), "/": ("FDIV", lambda x, y: x / y),
       "sqrt": ("FSQRT", None)}
random.seed(4004)
RUNS = 600
deepest = 0
for ten, n in ((0, 13), (1, 10)):
    bad = 0
    for i in range(RUNS):
        op = list(OPS)[i % 5]
        x, y = operand(n), operand(n)
        if op == "-" and i % 3 == 0:            # nearly equal numbers: cancellation
            y = rounded(x + operand(3).scaleb(x.adjusted() - n - 1), n)
        cpu = MCS4(ROM)
        cpu.ram[11 * 16 + 3] = ten              # the switch, as KEY stores it
        if op == "sqrt":
            x = abs(x)
            setnum(cpu, 5, x)
            exact = x.sqrt()
        else:
            setnum(cpu, 5, x)
            setnum(cpu, 6, y)
            exact = OPS[op][1](x, y)
        deepest = max(deepest, call(cpu, OPS[op][0]))
        got, want = getnum(cpu, 5), rounded(exact, n)
        if got != want:
            bad += 1
            if bad <= 5:
                print("FAIL %s %s %s: got %s, want %s" % (op, x, y, got, want))
    check("arithmetic with %s: %d random operations correctly rounded" % (
        "ten digits" if ten else "guard digits", RUNS), bad, 0)
check("subroutine depth of the arithmetic (called from level 0)", deepest <= 3, True)

# ---- keys and display -----------------------------------------------------------------------
CASES = [
    # keys, switch, display
    ("", 0, " 0.            "),
    ("12.5", 0, " 12.5          "),
    ("1[EEX]5", 0, " 1.          05"),
    ("1.5[EEX]12[CHS]", 0, " 1.5        -12"),
    ("1[EEX]5[ENTER]", 0, " 100000.       "),
    ("[EEX]3[ENTER]", 0, " 1000.         "),
    ("1[ENTER]2+", 0, " 3.            "),
    ("1[ENTER]3/", 0, " .3333333333   "),
    ("1[ENTER]3/3*", 0, " 1.            "),
    ("1[ENTER]3/3*", 1, " .9999999999   "),
    ("1[ENTER]3/3*1-", 0, "-1.         -13"),
    ("2[SQRT][X2]", 0, " 2.            "),
    ("2[SQRT][X2]", 1, " 1.999999999   "),
    ("2[SQRT]", 0, " 1.414213562   "),
    ("7[ENTER]9/", 0, " .7777777778   "),
    ("4[1/X]", 0, " .25           "),
    ("2[ENTER]3-", 0, "-1.            "),
    ("5[CHS]", 0, "-5.            "),
    ("123456[ENTER]100000*", 0, " 1.23456     10"),
    ("1[ENTER]3/[FIX]2", 0, " 0.33          "),
    ("1[ENTER]3/[SCI]3", 0, " 3.333      -01"),
    ("12345.678[FIX]2", 0, " 12345.68      "),
    ("0.00123[FIX]4", 0, " 0.0012        "),
    ("0.00123[FIX]2", 0, " 1.23       -03"),
    ("9.996[FIX]2", 0, " 10.00         "),
    ("5[STO]2 7[RCL]2+", 0, " 12.           "),
    ("1[ENTER]2[ENTER]3[ENTER]4[RDN]", 0, " 3.            "),
    ("1[ENTER]2[XY]-", 0, " 1.            "),
    ("3[ENTER]4*[LASTX]", 0, " 4.            "),
    ("1[ENTER]0/", 0, " Error        "),
    ("2[CHS][SQRT]", 0, " Error        "),
    ("9[EEX]99[ENTER]10*", 0, " Error        "),
    ("1[ENTER]0/[CLX][XY]", 0, " 1.            "),  # a key clears the error; the stack is unchanged
    ("1[EEX]99[CHS][ENTER]10/", 0, " 0.            "),
    ("3[ENTER][ENTER]*", 0, " 9.            "),
]
for keys, sw, want in CASES:
    b = Calc10EBoard(ROM)
    b.switch = sw
    b.cpu.run_cycles(20000)
    b.type(keys)
    check("keys %r%s" % (keys, " (ten digits)" if sw else ""), b.display(), want)
    check("keys %r: subroutine depth" % keys, b.cpu.max_depth <= 3, True)

if fails:
    print("CALC7-10E: %d FAILED" % len(fails))
    sys.exit(1)
print("CALC7 line, stage CALC7-10E: %d random operations per rounding mode correctly rounded, %d key sequences" % (RUNS, len(CASES)))
