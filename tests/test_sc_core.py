# MCS4-Twin - CALC7-10SC step 1: the core of ln and e^x on the 4004 (asm/sc_bench.asm) against an integer model
# Version: P1V3R63 | Magic: MCS4TWIN-P1V3R63-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""The pseudo division (LNM) and pseudo multiplication (EXPR) run on the emulated 4004 and in Python on the
same 16-digit integers. Both must agree digit for digit; the Python model is then checked against Decimal's
ln and exp. Measured: bytes, machine cycles, steps."""
import os
import random
import sys
from decimal import Decimal as D, getcontext, ROUND_HALF_UP

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4.asm import Assembler                          # noqa: E402
from mcs4.cpu import MCS4                               # noqa: E402

getcontext().prec = 40
SC = 10 ** 14
LN = [int(((D(1) + D(10) ** -k).ln() * SC).to_integral_value(ROUND_HALF_UP)) for k in range(14)]
TEN = 10 * SC
A_, B_, C_, D_ = 5, 6, 7, 8
fails = []


def check(name, ok, detail=""):
    if not ok:
        fails.append(name)
        print("FAIL %s %s" % (name, detail))


def setreg(cpu, r, v):
    for i in range(16):
        cpu.ram[r * 16 + i] = v % 10
        v //= 10


def getreg(cpu, r):
    return sum(cpu.ram[r * 16 + i] * 10 ** i for i in range(16))


def call(cpu, addr):
    ret = 0x0FE
    cpu.addr = [0] * len(cpu.addr)
    cpu.sp = cpu.depth = 0
    cpu.addr[0] = ret
    cpu._push(addr)
    c0 = cpu.cycles
    while not (cpu.sp == 0 and cpu.addr[0] == ret):
        cpu.step()
        if cpu.cycles - c0 > 2000000:
            raise RuntimeError("no return")
    return cpu.cycles - c0


def model_ln(m):
    x, acc, steps = m, 0, 0
    for k in range(14):
        while True:
            y = x + x // 10 ** k
            if y > TEN:
                break
            x, acc, steps = y, acc + LN[k], steps + 1
    return x, acc, steps


def model_exp(r):
    x, rem, steps = SC, r, 0
    for k in range(14):
        while rem >= LN[k]:
            rem, x, steps = rem - LN[k], x + x // 10 ** k, steps + 1
    return x, rem, steps


a = Assembler()
a.assemble(open(os.path.join(ROOT, "asm", "sc_bench.asm"), encoding="utf-8").read())
ROM, S = bytes(a.binary()), a.symbols
rng = random.Random(1972)
cyc_ln, cyc_ex, st_ln, st_ex, worst = [], [], [], [], D(0)
CASES = 150
for i in range(CASES):
    m = rng.randint(SC, TEN - 1) if i > 1 else (SC, TEN - 1)[i]
    cpu = MCS4(ROM)
    setreg(cpu, A_, m)
    cyc_ln.append(call(cpu, S["LNM"]))
    x, acc, steps = model_ln(m)
    st_ln.append(steps)
    check("LNM %d: the same A and C as the model" % m, (getreg(cpu, A_), getreg(cpu, C_)) == (x, acc),
          (getreg(cpu, A_), getreg(cpu, C_), x, acc))
    lnm = D(10).ln() - D(acc + (TEN - x) // 10) / SC
    worst = max(worst, abs(lnm - (D(m) / SC).ln()))
    r = rng.randint(0, int(D(10).ln() * SC) - 1) if i > 1 else (0, int(D(10).ln() * SC) - 1)[i]
    cpu = MCS4(ROM)
    setreg(cpu, C_, r)
    cyc_ex.append(call(cpu, S["EXPR"]))
    x, rem, steps = model_exp(r)
    st_ex.append(steps)
    check("EXPR %d: the same A and C as the model" % r, (getreg(cpu, A_), getreg(cpu, C_)) == (x, rem),
          (getreg(cpu, A_), getreg(cpu, C_), x, rem))
    e = (D(r) / SC).exp()
    worst = max(worst, abs(D(x) / SC * (1 + D(rem) / SC) - e) / e)
check("the model is accurate to 1e-12", worst < D("1e-12"), worst)
used = len(a.image)
us = 10.8
if fails:
    print("CALC7-10SC core: %d FAIL" % len(fails))
    sys.exit(1)
print("CALC7 line, stage CALC7-10SC, its core in 4004 code (pseudo division): %d + %d cases digit for digit as the "
      "integer model; %d bytes (table %d); ln: %d steps on average (max %d), %d cycles = %.0f ms (max %.0f ms); e^x: %d steps (max %d), "
      "%d cycles = %.0f ms (max %.0f ms); largest error of the method %.1e - OK"
      % (CASES, CASES, used, 112, sum(st_ln) / CASES, max(st_ln), sum(cyc_ln) / CASES, sum(cyc_ln) / CASES * us / 1000,
         max(cyc_ln) * us / 1000, sum(st_ex) / CASES, max(st_ex), sum(cyc_ex) / CASES, sum(cyc_ex) / CASES * us / 1000,
         max(cyc_ex) * us / 1000, worst))
