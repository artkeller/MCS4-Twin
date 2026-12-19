# MCS4-Twin - SOROBAN step 3: CALC7-10E/S (root, division, multiplication as byte code, three grains) against CALC7-10E
# Version: P1V3R49 | Magic: MCS4TWIN-P1V3R49-20261219 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
#   1. FSQRT of both firmwares on the same random operands, both switch positions, zero and negative numbers:
#      the whole RAM - 16 registers and their status characters - must be identical afterwards (except FLG
#      characters 14 and 15, where the interpreter keeps its pseudo IP), and the result
#      exact (half up to 13 or 10 digits). The machine cycles of both are summed: the cost of the method.
#   2. Key sequences with SQRT on the board model: identical displays.
#   1b. The same for FDIV and FMUL (A = A / B, A = A * B): zero, negative numbers, division by zero (the error flag).
#   All of it for each grain of the byte code (GRAIN 0 fine, 1 medium, 2 coarse), each built from the same source.
#   3. The numbers of docs/SOROBAN.md: the bytes of the whole firmware against CALC7-10E, the machine cycles
#      of root and division against the native ones, the longest of each, the subroutine depth.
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


def build(name, grain=None, **more):
    defines = dict(more)
    if grain is not None:
        defines["GRAIN"] = grain
    a = Assembler(defines or None)
    a.assemble(open(os.path.join(ROOT, "asm", name), encoding="utf-8").read())
    return a


NAT, SB = build("calc10e.asm"), build("calc10e_s.asm")        # SB: the grain the source sets (GRAIN = 1, medium)
GRAINS = {0: build("calc10e_s.asm", 0, KEYS=0), 1: SB, 2: build("calc10e_s.asm", 2, KEYS=0)}   # fine, medium, coarse
SPELLED = build("calc10e_s.asm", 1, ADDSEQ=1, KEYS=0)               # medium, the addition's alignment in six instructions
KEYNAT = build("calc10e_s.asm", 1, KEYS=0)                          # medium, the keys native
KEYS2 = build("calc10e_s.asm", 1, KEYS=2)                           # medium, ENTER CLX STD as well (stage 6)
IP_HI, IP_LO = 11 * 16 + 14, 11 * 16 + 15        # FLG, characters 14 and 15: SOROBAN's pseudo IP in RAM
IP_SAVE = (11 * 16 + 12, 11 * 16 + 13)           # FLG, characters 12 and 13: the IP saved by CALL (the keys)
ROMS = (bytes(NAT.binary()), bytes(SB.binary()))
SYMS = (NAT.symbols, SB.symbols)
for g, sb in list(GRAINS.items()) + [("medium, alignment spelled out", SPELLED), ("medium, keys native", KEYNAT), ("medium, small keys too", KEYS2)]:
    check("the SOROBAN table, grain %s: every binding used" % g, sb.warnings == [], sb.warnings)
check("the source builds the medium grain", bytes(SB.binary()) == bytes(GRAINS[1].binary()))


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


def call(cpu, addr, count_at=None):
    ret = 0x0FE                 # a return address inside ROM 0; the code there is never reached
    cpu.addr = [0] * len(cpu.addr)
    cpu.sp = cpu.depth = 0
    cpu.addr[0] = ret
    cpu._push(addr)
    c0, end = cpu.cycles, cpu.cycles + 400000
    hits = 0
    while not (cpu.sp == 0 and cpu.addr[0] == ret):
        if count_at is not None and cpu.addr[cpu.sp] == count_at:
            hits += 1
        cpu.step()
        if cpu.cycles > end:
            raise RuntimeError("no return")
    if count_at is not None:
        return cpu.cycles - c0, hits
    return cpu.cycles - c0


def rounded(v, n):
    if v == 0:
        return Decimal(0)
    return v.quantize(Decimal(1).scaleb(v.adjusted() - n + 1), rounding=ROUND_HALF_UP)


# ---- 1. the functions, state for state, for both grains -----------------------------------------
def operands(rng, n, span):
    return Decimal(rng.randint(10 ** (n - 1), 10 ** n - 1)).scaleb(rng.randint(-span, span) - n + 1)


def compare(fn, roms, syms, seed, runs, two):
    """Both firmwares on the same operands; returns (cases, cycles native, cycles SOROBAN, longest, depth)."""
    rng = random.Random(seed)
    cyc, longest, depth, cases = [0, 0], [0, 0], 0, 0
    ops, ops_cyc = 0, [0, 0]
    for ten, n in ((0, 13), (1, 10)):
        for i in range(runs):
            x = operands(rng, n, 30 if fn == "FSQRT" else 40)
            y = operands(rng, n, 40)
            if fn in ("FADD", "FSUB"):                # exponents close together: the alignment and its rounding
                y = Decimal(rng.randint(10 ** (n - 1), 10 ** n - 1)).scaleb(x.adjusted() + rng.randint(-17, 17) - n + 1)
                if i % 7 == 3:
                    y = x                                # A - A: exact cancellation; A + A
                if i % 11 == 5:
                    y = x + Decimal(1).scaleb(x.adjusted() - n + 1)      # differ in the last digit
            if two:
                if i % 3 == 1:
                    x = -x
                if i % 5 == 2:
                    y = -y
                if i % 40 == 0:
                    x = Decimal(0)
                if i % 40 == 20:
                    y = Decimal(0)               # FDIV: division by zero, the error flag; FMUL: times zero
            else:
                if i % 50 == 0:
                    x = Decimal(0)
                if i % 37 == 1:
                    x = -x
            states = []
            for k in (0, 1):
                cpu = MCS4(roms[k])
                cpu.ram[11 * 16 + 3] = ten       # the switch, as KEY stores it
                setnum(cpu, 5, x)
                if two:
                    setnum(cpu, 6, y)
                if i < 10:                       # a few cases: how many byte code instructions ran
                    c, h = call(cpu, syms[k][fn], syms[k].get("SBDISP", -1))
                    ops += h
                    ops_cyc[k] += c
                else:
                    c = call(cpu, syms[k][fn])
                cyc[k] += c
                longest[k] = max(longest[k], c)
                ram = bytearray(cpu.ram[:256])
                ram[IP_HI] = ram[IP_LO] = 0      # the interpreter's own IP, not the calculator's state
                states.append((bytes(ram), bytes(cpu.stat[:64])))
                if k == 1:
                    depth = max(depth, cpu.max_depth)
                    if fn == "FSQRT" and x >= 0 and getnum(cpu, 5) != rounded(x.sqrt(), n):
                        check("SOROBAN root of %s exact" % x, False)
            cases += 1
            if states[0] != states[1]:
                check("%s %s, %s (switch %d): RAM identical" % (fn, x, y, ten), False)
    check("subroutine depth of SOROBAN %s" % fn, depth <= 3, depth)
    return cases, cyc[0], cyc[1], longest, ops, ops_cyc


FUNCS = (("FSQRT", 1971, False), ("FDIV", 1972, True), ("FMUL", 1973, True), ("FADD", 1974, True), ("FSUB", 1975, True))
RUNS = {0: 20, 1: 60, 2: 20}
result = {}
for g, sb in GRAINS.items():
    roms, syms = (ROMS[0], bytes(sb.binary())), (NAT.symbols, sb.symbols)
    result[g] = {fn: compare(fn, roms, syms, seed, RUNS[g], two) for fn, seed, two in FUNCS}
spelled = {fn: compare(fn, (ROMS[0], bytes(SPELLED.binary())), (NAT.symbols, SPELLED.symbols), seed, 20, two)
           for fn, seed, two in FUNCS if fn in ("FADD", "FSUB")}  # (frozen study: few runs)

# ---- 1c. the keys in byte code, state for state: from the key's entry to UPD -------------------
KEYFN = (("OPB", 0), ("OPB", 1), ("OPB", 2), ("OPB", 3), ("INV", 0), ("SQRT", 0), ("SQR", 0),
         ("SWAP", 0), ("RDN", 0), ("LASTX", 0), ("ENTER", 0), ("CLX", 0), ("STD", 0))
SMALL = ("ENTER", "CLX", "STD")                 # byte code only with KEYS = 2


def run_key(rom, syms, label, code, regs, lift):
    cpu = MCS4(rom)
    cpu.ram[11 * 16 + 3] = 0
    for r, v in regs.items():
        setnum(cpu, r, v)
    cpu.stat[11 * 4] = lift                      # FLG status 0: the stack lift
    cpu.r[10] = code                             # the key code (+ - X / for OPB)
    cpu.addr = [0] * len(cpu.addr)
    cpu.sp = 0
    cpu.addr[0] = syms[label]
    c0, upd = cpu.cycles, syms["UPD"]
    while cpu.addr[cpu.sp] != upd:
        cpu.step()
        if cpu.cycles - c0 > 400000:
            raise RuntimeError("no UPD")
    ram = bytearray(cpu.ram[:256])
    for i in (IP_HI, IP_LO) + IP_SAVE:
        ram[i] = 0
    return (bytes(ram), bytes(cpu.stat[:64])), cpu.cycles - c0, cpu.max_depth


rng = random.Random(1976)
key_cyc = {k: [0, 0] for k in KEYFN}
K2 = (bytes(KEYS2.binary()), KEYS2.symbols)
key_cases = 0
for i in range(24):
    regs = {r: operands(rng, 13, 12) * (-1 if rng.random() < 0.3 else 1) for r in (0, 1, 2, 3, 4)}   # X Y Z T L
    if i % 10 == 3:
        regs[0] = Decimal(0)                     # 1/0: the error, the stack stays
    if i % 10 == 6:
        regs[0] = -abs(regs[0])                  # the root of a negative number
    for k in KEYFN:
        out = []
        for n, (rom, syms) in enumerate(((ROMS[0], NAT.symbols), (ROMS[1], SB.symbols), K2)):
            st, c, d = run_key(rom, syms, k[0], k[1], regs, i % 2)
            out.append(st)
            if n == 0 or (n == 1 and k[0] not in SMALL) or (n == 2 and k[0] in SMALL):
                key_cyc[k][n > 0] += c
            check("key %s: subroutine depth" % (k,), d <= 3, d)
        key_cases += 1
        if not out[0] == out[1] == out[2]:
            check("key %s%s on %s: RAM identical" % (k[0], k[1] if k[0] == "OPB" else "", regs), False)

# ---- 2. keys -----------------------------------------------------------------------------------
KEYS = ["1[ENTER]2[CLX]3+", "2[ENTER][ENTER]*+", "1[ENTER]3/[FIX]2[STD]", "12[CLX]", "5[ENTER]",
        "1[ENTER]2+", "1[ENTER]2-", "2[ENTER]2-", "1[EEX]20[ENTER]1+", "1[ENTER]1[EEX]20[CHS]-", ".1[ENTER].2+.3-",
        "9999999999[ENTER]1+", "1[ENTER]3/[ENTER][ENTER]++", "5[CHS][ENTER]3+", "3[ENTER]7*", "0[ENTER]5*", "2[CHS][ENTER]3*", "9[EEX]50[ENTER]9[EEX]50*", "1[EEX]99[CHS][ENTER]1[EEX]9[CHS]*",
        "1[ENTER]7/", "2[ENTER]0/", "0[ENTER]5/", "1[EEX]99[ENTER]1[EEX]99[CHS]/", "22[ENTER]7/[ENTER]*",
        "2[SQRT]", "2[SQRT][X2]", "2[CHS][SQRT]", "0[SQRT]", "1[EEX]99[SQRT]", "1[EEX]99[CHS][SQRT]",
        "123456789[SQRT][SQRT]", ".0004[SQRT]", "9[SQRT]", "1[ENTER]3/[SQRT]", "2[SQRT][LASTX]"]
FROZEN = (bytes(GRAINS[0].binary()), bytes(GRAINS[2].binary()), bytes(KEYNAT.binary()), K2[0])   # the measured studies
for ki, keys in enumerate(KEYS):
    for sw in (0, 1):
        shown = []
        for rom in (ROMS[0], ROMS[1], K2[0]) + (FROZEN[:3] if ki % 4 == 0 else ()):
            b = Calc10EBoard(rom)
            b.switch = sw
            b.cpu.run_cycles(20000)
            b.type(keys)
            b.cpu.run_cycles(100000)             # the byte code may take longer than the board's pause after a key (fine root: 80000)
            shown.append(b.display())
        check("keys %r (switch %d): same display, both grains" % (keys, sw), len(set(shown)) == 1, shown)

if fails:
    print("SOROBAN: %d FAILED" % len(fails))
    sys.exit(1)


def line(g):
    r = result[g]
    return "grain %d (%s): %d bytes (native %d); " % (g, ("fine", "medium", "coarse")[g], len(GRAINS[g].image), len(NAT.image)) + \
        ", ".join("%s %d %% cycles, longest %.2f s (native %.2f s), %.0f cycles per instruction"
                  % (fn[1:].lower(), round(r[fn][2] / r[fn][1] * 100), r[fn][3][1] * 8 / 740000, r[fn][3][0] * 8 / 740000,
                     (r[fn][5][1] - r[fn][5][0]) / max(1, r[fn][4]))
                  for fn, _, _ in FUNCS)


print("SOROBAN: CALC7-10E/S = CALC7-10E, RAM identical - root, division, multiplication, addition, subtraction, %s cases each (fine/medium/coarse) "
      "(both switch positions, zero, negative, division by zero); %d key sequences x 2 identical (the frozen studies: every fourth)"
      % (result[0]["FSQRT"][0], len(KEYS)))
for g in GRAINS:
    print("SOROBAN " + line(g))
print("SOROBAN keys in byte code (medium): %d cases RAM identical from the key to UPD; %d bytes against %d with "
      "the keys native, %d with ENTER CLX STD as well; machine cycles of a key: " % (key_cases, len(SB.image), len(KEYNAT.image), len(KEYS2.image)) +
      ", ".join("%s%s %d %%" % (k[0], "+-*/"[k[1]] if k[0] == "OPB" else "", round(v[1] / v[0] * 100)) for k, v in key_cyc.items()))
uses = sorted(e.get("uses", 0) for e in SB.ops.values())
print("SOROBAN instructions (medium): %d, used once %d, twice %d, three times or more %d; byte code %d bytes"
      % (len(uses), uses.count(1), uses.count(2), sum(1 for u in uses if u >= 3),
         sum(1 for k in SB.image if SB.symbols["SQRTBC"] <= k < 0x1000)))
print("SOROBAN medium, the alignment spelled out in six instructions: %d bytes; " % len(SPELLED.image) +
      ", ".join("%s %d %% cycles" % (fn[1:].lower(), round(r[2] / r[1] * 100)) for fn, r in spelled.items()))
