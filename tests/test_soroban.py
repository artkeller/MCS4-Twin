# MCS4-Twin - SOROBAN step 2: CALC7-10E/S (square root as byte code) against CALC7-10E (square root native)
# Version: P1V3R34 | Magic: MCS4TWIN-P1V3R34-20261219 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
#   1. FSQRT of both firmwares on the same random operands, both switch positions, zero and negative numbers:
#      the whole RAM - 16 registers and their status characters - must be identical afterwards, and the result
#      exact (half up to 13 or 10 digits). The machine cycles of both are summed: the cost of the method.
#   2. Key sequences with SQRT on the board model: identical displays.
#   3. The numbers of docs/SOROBAN.md, measured: bytes of the native root, of entry, interpreter, routines
#      and byte code; cycles; subroutine depth.
import os
import random
import sys
from decimal import Decimal, getcontext, ROUND_HALF_UP

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4.asm import Assembler                          # noqa: E402
from mcs4.cpu import MCS4                               # noqa: E402
from mcs4.board_calc10e import Calc10EBoard             # noqa: E402

getcontext().prec = 60
fails = []


def check(name, ok, detail=""):
    if not ok:
        fails.append(name)
        print("FAIL %s %s" % (name, detail))


def build(name):
    a = Assembler()
    a.assemble(open(os.path.join(ROOT, "asm", name), encoding="utf-8").read())
    return a


NAT, SB = build("calc10e.asm"), build("calc10e_s.asm")
ROMS = (bytes(NAT.binary()), bytes(SB.binary()))
SYMS = (NAT.symbols, SB.symbols)
check("the SOROBAN table: every binding used", SB.warnings == [], SB.warnings)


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
    digits = "".join(str(cpu.ram[base + 12 - i]) for i in range(13))
    if not int(digits):
        return Decimal(0)
    v = Decimal(int(digits)).scaleb(cpu.stat[st + 1] * 16 + cpu.stat[st + 2] - 128 - 12)
    return -v if cpu.stat[st] else v


def call(cpu, addr):
    ret = 0x0FE                 # a return address inside ROM 0; the code there is never reached
    cpu.addr = [0] * len(cpu.addr)
    cpu.sp = cpu.depth = 0
    cpu.addr[0] = ret
    cpu._push(addr)
    c0, end = cpu.cycles, cpu.cycles + 400000
    while not (cpu.sp == 0 and cpu.addr[0] == ret):
        cpu.step()
        if cpu.cycles > end:
            raise RuntimeError("no return")
    return cpu.cycles - c0


def rounded(v, n):
    if v == 0:
        return Decimal(0)
    return v.quantize(Decimal(1).scaleb(v.adjusted() - n + 1), rounding=ROUND_HALF_UP)


# ---- 1. the routine, state for state -------------------------------------------------------------
random.seed(1971)
RUNS = 200
cycles = [0, 0]
depth = 0
cases = 0
for ten, n in ((0, 13), (1, 10)):
    for i in range(RUNS):
        x = Decimal(random.randint(10 ** (n - 1), 10 ** n - 1)).scaleb(random.randint(-30, 30) - n + 1)
        if i % 50 == 0:
            x = Decimal(0)
        negative = i % 37 == 1
        if negative:
            x = -x
        states = []
        for k in (0, 1):
            cpu = MCS4(ROMS[k])
            cpu.ram[11 * 16 + 3] = ten           # the switch, as KEY stores it
            setnum(cpu, 5, x)
            cycles[k] += call(cpu, SYMS[k]["FSQRT"])
            states.append((bytes(cpu.ram[:256]), bytes(cpu.stat[:64])))
            if k == 1:
                depth = max(depth, cpu.max_depth)
                if not negative:
                    got, want = getnum(cpu, 5), rounded(x.sqrt(), n)
                    if got != want:
                        check("SOROBAN root of %s exact" % x, False, "got %s, want %s" % (got, want))
        cases += 1
        if states[0] != states[1]:
            check("FSQRT of %s (switch %d): RAM identical" % (x, ten), False)
check("subroutine depth of the SOROBAN root (called from level 0)", depth <= 3, depth)

# ---- 2. keys -----------------------------------------------------------------------------------
KEYS = ["2[SQRT]", "2[SQRT][X2]", "2[CHS][SQRT]", "0[SQRT]", "1[EEX]99[SQRT]", "1[EEX]99[CHS][SQRT]",
        "123456789[SQRT][SQRT]", ".0004[SQRT]", "9[SQRT]", "1[ENTER]3/[SQRT]", "2[SQRT][LASTX]"]
for keys in KEYS:
    for sw in (0, 1):
        shown = []
        for rom in ROMS:
            b = Calc10EBoard(rom)
            b.switch = sw
            b.cpu.run_cycles(20000)
            b.type(keys)
            shown.append(b.display())
        check("keys %r (switch %d): same display" % (keys, sw), shown[0] == shown[1], shown)

# ---- 3. the numbers ------------------------------------------------------------------------------
S, img = SB.symbols, SB.image


def size(lo, hi):
    return len([a for a in img if lo <= a < hi])


native = len([a for a in NAT.image if NAT.symbols["FSQRT"] <= a < 0x800])
entry = size(S["FSQRT"], 0x800)
interp = size(S["SBNEXT"], S["R_TSTZ"])
routines = size(S["R_TSTZ"], S["SQRTBC"])
bytecode = size(S["SQRTBC"], 0x1000)
if fails:
    print("SOROBAN step 2: %d FAILED" % len(fails))
    sys.exit(1)
print("SOROBAN step 2: CALC7-10E/S root = CALC7-10E root, RAM identical in %d cases (both switch positions, "
      "zero, negative), %d key sequences x 2 identical; bytes: native %d | SOROBAN %d = entry %d + interpreter %d "
      "+ %d routines %d + byte code %d; cycles +%d %%"
      % (cases, len(KEYS), native, entry + interp + routines + bytecode, entry, interp, len(SB.ops), routines,
         bytecode, round((cycles[1] / cycles[0] - 1) * 100)))
