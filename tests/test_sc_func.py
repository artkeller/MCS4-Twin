# MCS4-Twin - CALC7-10SC step 2: ln x and e^x as keys of CALC7-10E/S+ (asm/calc10e_sp.asm, SCI = 1)
# Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""The keys KLN and KEXP run on the emulated 4004 from X to X, as the keyboard would start them. Their results
are compared with Python's decimal ln and exp, rounded half up to 13 digits (guard digits) or 10 (the switch):
the error is counted in units of the last digit kept. Also: errors (ln 0, ln of a negative number, overflow),
underflow to 0, ln 1 = 0, e^0 = 1, bytes and time."""
import os
import random
import sys
from decimal import Decimal as D, getcontext, ROUND_HALF_UP

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4.asm import Assembler                          # noqa: E402
from mcs4.cpu import MCS4                               # noqa: E402

getcontext().prec = 50
fails = []


def check(name, ok, detail=""):
    if not ok:
        fails.append(name)
        print("FAIL %s %s" % (name, detail))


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
    m = int("".join(str(cpu.ram[base + 12 - i]) for i in range(13)))
    if m == 0:
        return D(0)
    e = (cpu.stat[st + 1] << 4 | cpu.stat[st + 2]) - 128
    v = D(m).scaleb(e - 12)
    return -v if cpu.stat[st] else v


a = Assembler({"SCI": 1})
a.assemble(open(os.path.join(ROOT, "asm", "calc10e_sp.asm"), encoding="utf-8").read())
check("every binding used", a.warnings == [], a.warnings)
base = Assembler()
base.assemble(open(os.path.join(ROOT, "asm", "calc10e_sp.asm"), encoding="utf-8").read())
ROM, S = bytes(a.binary()), a.symbols


def key(entry, x, ten=0, y=None):
    cpu = MCS4(ROM)
    cpu.ram[11 * 16 + 3] = ten                       # the rounding switch (FLG character 3) ...
    cpu.rom_port[3] = ten                            # ... and on the port of ROM 3, where the keys read it back
    setnum(cpu, 0, x)
    if y is not None:
        setnum(cpu, 1, y)
    cpu.addr = [0] * len(cpu.addr)
    cpu.sp = 0
    cpu.addr[0] = S[entry]
    c0 = cpu.cycles
    while not (cpu.sp == 0 and cpu.addr[0] == S["UPD"]):
        cpu.step()
        if cpu.cycles - c0 > 3000000:
            raise RuntimeError("no end: %s %s" % (entry, x))
    return getnum(cpu, 0), cpu.stat[11 * 4 + 2], cpu.cycles - c0, cpu.max_depth


def ulps(got, want, n):
    if want == 0:
        return 0 if got == 0 else 99
    e = want.adjusted()
    return abs(got - want) / D(10) ** (e - n + 1)


rng = random.Random(1973)
worst = {("ln", 13): 0, ("ln", 10): 0, ("exp", 13): 0, ("exp", 10): 0}
cyc = {"ln": [], "exp": []}
depth = 0
N = 60
for ten, n in ((0, 13), (1, 10)):
    for i in range(N):
        x = D(rng.randint(10 ** (n - 1), 10 ** n - 1)).scaleb(rng.randint(-60, 60) - n + 1)
        got, err, c, dp = key("KLN", x, ten)
        want = x.ln().quantize(D(1).scaleb(x.ln().adjusted() - n + 1), rounding=ROUND_HALF_UP)
        u = ulps(got, want, n)
        # near 1 the fixed point limits ln to 14 digits after the point: measured against that
        if abs(want) < 1 and n == 13:
            u = abs(got - want) / D("1e-13")
        worst[("ln", n)] = max(worst[("ln", n)], u)
        cyc["ln"].append(c)
        depth = max(depth, dp)
        check("ln %s (%d digits): no error flag" % (x, n), err == 0)
        y = D(rng.randint(10 ** (n - 1), 10 ** n - 1)).scaleb(-n + 1 + rng.randint(-3, 2))
        while abs(y) >= 230:                         # the range of e^x up to 9.99e99
            y = y / 10
        if rng.random() < 0.5:
            y = -y
        got, err, c, dp = key("KEXP", y, ten)
        e = y.exp()
        want = e.quantize(D(1).scaleb(e.adjusted() - n + 1), rounding=ROUND_HALF_UP)
        worst[("exp", n)] = max(worst[("exp", n)], ulps(got, want, n))
        cyc["exp"].append(c)
        depth = max(depth, dp)
        check("e^%s (%d digits): no error flag" % (y, n), err == 0)
# the edges
for x, exp_err in ((D(0), 1), (D(-2), 1)):
    got, err, _, _ = key("KLN", x)
    check("ln %s: error" % x, err == exp_err, err)
got, err, _, _ = key("KLN", D(1))
check("ln 1 = 0", got == 0 and err == 0, got)
got, err, _, _ = key("KEXP", D(0))
check("e^0 = 1", got == 1 and err == 0, got)
got, err, _, _ = key("KEXP", D(231))
check("e^231: overflow error", err == 1, (got, err))
got, err, _, _ = key("KEXP", D(-231))
check("e^-231 = 0", got == 0 and err == 0, (got, err))
got, err, _, _ = key("KEXP", D("230.2"))
check("e^230.2 near the top", err == 0 and got > D("9e99"), (got, err))
check("ln: at most 2 units of the last digit (guard digits)", worst[("ln", 13)] <= 2, worst[("ln", 13)])
check("ln: at most 1 unit of the last digit (ten digits)", worst[("ln", 10)] <= 1, worst[("ln", 10)])
check("e^x: at most 8 units of the 13th digit (guard digits): 12 digits right", worst[("exp", 13)] <= 8, worst[("exp", 13)])
check("e^x: at most 1 unit of the last digit (ten digits)", worst[("exp", 10)] <= 1, worst[("exp", 10)])
check("subroutine depth at most 3", depth <= 3, depth)
# step 3: log, y^x, the x-th root, 10^x, pi - on top of ln and e^x
more = {}
for ten, n in ((0, 13), (1, 10)):
    for i in range(20):
        x = D(rng.randint(10 ** (n - 1), 10 ** n - 1)).scaleb(rng.randint(-40, 40) - n + 1)
        got, err, c, _ = key("KLOG", x, ten)
        w = x.log10()
        more.setdefault(("log", n), []).append(ulps(got, w.quantize(D(1).scaleb(w.adjusted() - n + 1), rounding=ROUND_HALF_UP), n) if abs(w) >= 1 or n == 10 else abs(got - w) / D("1e-13"))
        cyc.setdefault("log", []).append(c)
        y = D(rng.randint(10 ** (n - 1), 10 ** n - 1)).scaleb(rng.randint(-6, 6) - n + 1)
        xx = D(rng.randint(10 ** (n - 1), 10 ** n - 1)).scaleb(rng.randint(-2, 1) - n + 1)
        if rng.random() < 0.5:
            xx = -xx
        for name, w in (("KYX", y ** xx), ("KXRY", y ** (1 / xx))):
            if not D("1e-99") < w < D("9e99"):
                continue
            got, err, c, _ = key(name, xx, ten, y)
            check("%s y=%s x=%s: no error" % (name, y, xx), err == 0, err)
            more.setdefault((name, n), []).append(ulps(got, w.quantize(D(1).scaleb(w.adjusted() - n + 1), rounding=ROUND_HALF_UP), n))
            cyc.setdefault(name, []).append(c)
        t = D(rng.randint(10 ** (n - 1), 10 ** n - 1)).scaleb(rng.randint(-3, 1) - n + 1)
        got, err, c, _ = key("KT10", t, ten)
        w = D(10) ** t
        more.setdefault(("10x", n), []).append(ulps(got, w.quantize(D(1).scaleb(w.adjusted() - n + 1), rounding=ROUND_HALF_UP), n))
        cyc.setdefault("10x", []).append(c)
for k, v in more.items():
    worst[k] = max(v)
got, err, _, _ = key("KPI", D(7))
check("pi", got == D("3.141592653590") and err == 0, got)
got, err, _, _ = key("KT10", D(2), 1)
check("10^2 = 100 (ten digits)", got == 100, got)
got, err, _, _ = key("KYX", D(3), 0, D(2))
got, err, _, _ = key("KYX", D(3), 1, D(2))
check("2^3 = 8 (ten digits)", got == 8, got)
got, err, _, _ = key("KYX", D(2), 0, D(-2))
check("(-2)^2: error (y must be above 0)", err == 1, err)
check("log: at most 5 units (13), 1 (10)", worst[("log", 13)] <= 5 and worst[("log", 10)] <= 1, (worst[("log", 13)], worst[("log", 10)]))
for name in ("KYX", "KXRY", "10x"):
    check("%s: at most 1 unit of the 10th digit" % name, worst[(name, 10)] <= 1, worst[(name, 10)])
# guard digits: a known limit of the method (docs/CALC7_10SC.md), held as a bound so that it cannot grow unseen
for name, bound in (("ln", 2), ("exp", 8), ("log", 5), ("10x", 100), ("KYX", 120), ("KXRY", 60)):
    check("%s with guard digits within the known bound of %d units" % (name, bound), worst[(name, 13)] <= bound, worst[(name, 13)])
us = 10.8
if fails:
    print("CALC7-10SC: %d FAIL" % len(fails))
    sys.exit(1)
n_all = sum(len(v) for k, v in cyc.items())
print("CALC7 line, stage CALC7-10SC: ln, e^x, log, 10^x, y^x, root, pi as keys, %d random cases and the edges. "
      "Checked - ten digits (the switch): at most 1 unit of the 10th digit (measured: ln %.2f, e^x %.2f, log %.2f, "
      "10^x %.2f, y^x %.2f, root %.2f). Measured, a known limit held as a bound - guard digits, units of the 13th "
      "digit: ln %.0f, e^x %.0f, log %.0f, 10^x %.0f, y^x %.0f, root %.0f. Time with TICK %.2f-%.2f s. ROM %d bytes, "
      "%d free - OK"
      % (n_all, worst[("ln", 10)], worst[("exp", 10)], worst[("log", 10)], worst[("10x", 10)], worst[("KYX", 10)],
         worst[("KXRY", 10)], worst[("ln", 13)], worst[("exp", 13)], worst[("log", 13)], worst[("10x", 13)],
         worst[("KYX", 13)], worst[("KXRY", 13)],
         min(sum(v) / len(v) for v in cyc.values()) * us / 1e6, max(sum(v) / len(v) for v in cyc.values()) * us / 1e6,
         len(a.image), 4096 - len(a.image)))
