# MCS4-Twin - SOROBAN+ phase 1: the interpreter built in from the start (asm/sbplus_bench.asm)
# Version: P1V3R62 | Magic: MCS4TWIN-P1V3R62-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
#   The same division core three times - 4004 code, SOROBAN+ fine, SOROBAN+ medium - on the same random
#   operands: the quotient (15 digits) and the rest must be identical and equal to Python's integer division.
#   Measured: machine cycles against the 4004 code, the cycles each byte code instruction adds (the price of
#   the fetch with the IP in R0 R1), and the bytes of the dispatch page per opcode (the families).
#   docs/SOROBAN_PLUS.md compares the numbers with CALC7-10E/S (docs/SOROBAN.md).
#   Phase 2: the whole arithmetic of CALC7-10E in SOROBAN+ (asm/calc10e_sp.asm) against CALC7-10E - the result
#   register and the error flag after every function, the bytes of the layer, the machine cycles.
import os
import random
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4.asm import Assembler                          # noqa: E402
from mcs4.cpu import MCS4                               # noqa: E402

fails = []


def check(name, ok, detail=""):
    if not ok:
        fails.append(name)
        print("FAIL %s %s" % (name, detail))


a = Assembler()
a.assemble(open(os.path.join(ROOT, "asm", "sbplus_bench.asm"), encoding="utf-8").read())
check("every binding used", a.warnings == [], a.warnings)
ROM, S = bytes(a.binary()), a.symbols
A, B, C = 5, 6, 7


def setreg(cpu, r, v):
    for i in range(16):
        cpu.ram[r * 16 + i] = v % 10
        v //= 10


def getreg(cpu, r):
    return int("".join(str(cpu.ram[r * 16 + 15 - i]) for i in range(16)))


def call(cpu, addr, count_at=-1):
    ret = 0x0FE
    cpu.addr = [0] * len(cpu.addr)
    cpu.sp = cpu.depth = 0
    cpu.addr[0] = ret
    cpu._push(addr)
    c0, hits = cpu.cycles, 0
    while not (cpu.sp == 0 and cpu.addr[0] == ret):
        if cpu.addr[cpu.sp] == count_at:
            hits += 1
        cpu.step()
        if cpu.cycles - c0 > 400000:
            raise RuntimeError("no return")
    return cpu.cycles - c0, hits


rng = random.Random(1971)
ENTRIES = (("4004", "NDIVE"), ("fine", "SDFE"), ("medium", "SDME"))
cyc = {k: 0 for k, _ in ENTRIES}
ins = {k: 0 for k, _ in ENTRIES}
depth = 0
RUNS = 120
for i in range(RUNS):
    b = rng.randint(10 ** 12, 10 ** 13 - 1)                 # a normalised 13-digit divisor
    x = rng.randint(0, 10 * b - 1) if i % 10 else (b * rng.randint(1, 9))   # dividend below 10 B; some exact
    out = []
    for name, entry in ENTRIES:
        cpu = MCS4(ROM)
        setreg(cpu, A, x)
        setreg(cpu, B, b)
        setreg(cpu, C, 12345)                                # the quotient register starts with something
        c, h = call(cpu, S[entry], S["SBF"])
        cyc[name] += c
        ins[name] += h
        depth = max(depth, cpu.max_depth)
        out.append((getreg(cpu, A), getreg(cpu, B), getreg(cpu, C)))
    check("case %d: the three identical" % i, out[0] == out[1] == out[2], out)
    check("case %d: the quotient is Python's" % i, out[0][2] == x * 10 ** 14 // b, (out[0][2], x * 10 ** 14 // b))
check("subroutine depth: one level left for the calculator", depth <= 2, depth)

# bytes of the dispatch page per opcode: every family enters at its label and runs over NOPs into its body
page7 = sum(1 for k in a.image if k >> 8 == 7)
opcodes = 0
for key, e in a.ops.items():
    addr = S[e["routine"]]
    if "#" in key:
        n = 1
        while a.image.get(addr) == 0:
            n += 1
            addr += 1
        opcodes += n
    else:
        opcodes += 1
interp = sum(1 for k in a.image if S["SBF"] <= k < S["SBDF"])

# ---- phase 2: the arithmetic of CALC7-10E in SOROBAN+ (asm/calc10e_sp.asm) against CALC7-10E ----------
from decimal import Decimal                             # noqa: E402

nat = Assembler()
nat.assemble(open(os.path.join(ROOT, "asm", "calc10e.asm"), encoding="utf-8").read())
sp = Assembler({"TICK": 0})                       # the method alone; TICK is measured below
sp.assemble(open(os.path.join(ROOT, "asm", "calc10e_sp.asm"), encoding="utf-8").read())
spt = Assembler()                                  # the default: with TICK
spt.assemble(open(os.path.join(ROOT, "asm", "calc10e_sp.asm"), encoding="utf-8").read())
check("phase 2: every binding used", sp.warnings == [], sp.warnings)
ROMS2 = (bytes(nat.binary()), bytes(sp.binary()))
SYMS2 = (nat.symbols, sp.symbols)
ROMT = bytes(spt.binary())
A_ = 5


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


def operand(r, n, span):
    return Decimal(r.randint(10 ** (n - 1), 10 ** n - 1)).scaleb(r.randint(-span, span) - n + 1)


FUNCS2 = (("FSQRT", False), ("FDIV", True), ("FMUL", True), ("FADD", True), ("FSUB", True))
rng2 = random.Random(1999)
cyc2 = {f: [0, 0, 0] for f, _ in FUNCS2}
cases2 = 0
for fn, two in FUNCS2:
    for ten, n in ((0, 13), (1, 10)):
        for i in range(30):
            x, y = operand(rng2, n, 40), operand(rng2, n, 40)
            if fn in ("FADD", "FSUB"):
                y = Decimal(rng2.randint(10 ** (n - 1), 10 ** n - 1)).scaleb(x.adjusted() + rng2.randint(-17, 17) - n + 1)
                if i % 7 == 3:
                    y = x
            if i % 3 == 1:
                x = -x
            if i % 5 == 2:
                y = -y
            if i % 20 == 0:
                x = Decimal(0)
            if i % 20 == 10 and two:
                y = Decimal(0)
            res = []
            for k in (0, 1, 2):
                cpu = MCS4((ROMS2[0], ROMS2[1], ROMT)[k])
                cpu.ram[11 * 16 + 3] = ten
                setnum(cpu, A_, x)
                if two:
                    setnum(cpu, A_ + 1, y)
                c, _ = call(cpu, (SYMS2[0], SYMS2[1], spt.symbols)[k][fn])
                cyc2[fn][k] += c
                res.append((bytes(cpu.ram[A_ * 16:A_ * 16 + 16]), bytes(cpu.stat[A_ * 4:A_ * 4 + 4]), cpu.stat[11 * 4 + 2]))
                if k == 1:
                    depth = max(depth, cpu.max_depth)
            cases2 += 1
            if not res[0] == res[1] == res[2]:
                check("%s %s, %s (switch %d): the same result and error flag as CALC7-10E" % (fn, x, y, ten), False, res)
check("phase 2: subroutine depth", depth <= 3, depth)


def span(asm, a, b):
    return sum(1 for k in asm.image if asm.symbols[a] <= k < asm.symbols[b])


S2 = nat.symbols
native_layer = (span(nat, "SHL", "SHR") + span(nat, "SHR", "CLR") + span(nat, "CLR", "ISZR") + span(nat, "ISZR", "COPY") +
                sum(1 for k in nat.image if S2["COPY"] <= k < 0x300) +        # COPY .. W128 (ROM 2)
                span(nat, "FIN", "ERRQ") + span(nat, "FSUB", "FMUL") + sum(1 for k in nat.image if S2["FMUL"] <= k < 0x700) +
                sum(1 for k in nat.image if S2["FSQRT"] <= k < 0x800))
sp_layer = len(sp.image) - (len(nat.image) - native_layer)   # the rest of the calculator is the same 4004 code
# ---- phase 3: CALC7-10E/S+ as a whole calculator, key for key against CALC7-10E -------------------------
from mcs4.board_calc10e import Calc10EBoard               # noqa: E402

SEQS = ["", "2[SQRT]", "1[ENTER]3/3*", "12[ENTER]34*", "1[EEX]99[ENTER]*", "5[CHS][ENTER]2-", "7[1/X][LASTX]",
        "3[X2][STO]1[CLR][RCL]1", "1[ENTER]2[ENTER]3[ENTER]4[RDN][XY]+", "2[FIX]3[ENTER]7/", "1[EEX]5[CHS][SCI]",
        "0[1/X]", "1.5[EEX]3[ENTER]2.5[EEX]2[CHS]/[STD]", "9[ENTER]*[ENTER]*[ENTER]*[ENTER]*", "1[ENTER]2[CLX]3+",
        "2[ENTER][ENTER]*+", "1[ENTER]3/[FIX]2[STD]", "12[CLX]", "2[CHS][SQRT]", "1[EEX]99[CHS][SQRT]",
        "123456789[SQRT][SQRT]", ".0004[SQRT]", "9999999999[ENTER]1+", "1[ENTER]1[EEX]20[CHS]-", "5[STO]3[RCL]3+",
        "4[SCI]3[ENTER]7/", "3.14159[ENTER][X2][STD]", "1[EEX]50[ENTER]*[ENTER]*"]
pool = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", ".", "[CHS]", "[EEX]", "[ENTER]", "[CLX]", "+", "-", "*",
        "/", "[XY]", "[RDN]", "[LASTX]", "[1/X]", "[SQRT]", "[X2]", "[STO]1", "[RCL]1", "[FIX]3", "[SCI]2", "[STD]"]
rng3 = random.Random(2026)
for _ in range(8):
    SEQS.append("".join(rng3.choice(pool) for _ in range(rng3.randrange(3, 14))))
spk = Assembler({"KEYS": 1, "TICK": 0})            # the keys as byte code too (they share FLG 13 with TICK)
spk.assemble(open(os.path.join(ROOT, "asm", "calc10e_sp.asm"), encoding="utf-8").read())
check("phase 3: every binding used (keys as byte code)", spk.warnings == [], spk.warnings)
ROMK = bytes(spk.binary())
REGS = (0, 1, 2, 3, 4, 12, 13, 14, 15)            # X Y Z T, LAST X, M0-M3: what the calculator keeps
keys_ok = 0
for i, keys in enumerate(SEQS):
    for sw in (0, 1):
        out = []
        for rom in ROMS2 + (ROMT,) + ((ROMK,) if i % 2 == 0 else ()):     # KEYS = 1: every second sequence
            b = Calc10EBoard(rom)
            b.switch = sw
            b.cpu.run_cycles(20000)
            b.type(keys)
            b.cpu.run_cycles(80000)
            kept = tuple((bytes(b.cpu.ram[r * 16:r * 16 + 16]), bytes(b.cpu.stat[r * 4:r * 4 + 4])) for r in REGS)
            out.append((b.display(), kept, b.cpu.stat[11 * 4 + 2]))
        keys_ok += 1
        if any(o != out[0] for o in out[1:]):
            check("keys %r (switch %d): the same display, stack, memories and error as CALC7-10E" % (keys, sw), False,
                  [o[0] for o in out])
if fails:
    print("SOROBAN+ phase 1: %d FAILED" % len(fails))
    sys.exit(1)
print("SOROBAN+ phase 1: the division core, %d cases, 4004 / fine / medium identical and exact. Machine cycles against "
      "the 4004 code: fine %d %%, medium %d %%; each byte code instruction adds %.1f (fine) and %.1f (medium) cycles. "
      "Interpreter %d bytes, dispatch page %d bytes for %d opcodes (%.1f bytes each, bodies included)"
      % (RUNS, round(cyc["fine"] / cyc["4004"] * 100), round(cyc["medium"] / cyc["4004"] * 100),
         (cyc["fine"] - cyc["4004"]) / ins["fine"], (cyc["medium"] - cyc["4004"]) / ins["medium"],
         interp, page7, opcodes, page7 / opcodes))
print("SOROBAN+ phase 3: CALC7-10E/S+ is a whole calculator - %d key sequences (both switch positions): the same "
      "display, stack, LAST X, memories and error flag as CALC7-10E (every second also with the keys as byte code). "
      "Firmware %d bytes against %d native (%+d) without TICK; with the keys as byte code %d (%+d)"
      % (keys_ok, len(sp.image), len(nat.image), len(sp.image) - len(nat.image), len(spk.image),
         len(spk.image) - len(nat.image)))
# TICK: a key typed during a calculation is kept; the display shows the old number meanwhile
def typed_ahead(rom):
    b = Calc10EBoard(rom)
    b.cpu.run_cycles(20000)
    b.type("123456789")
    b.key_down("SQRT")
    b.cpu.run_cycles(4000)
    b.key_up("SQRT")
    b.cpu.run_cycles(12000)
    lit = b.display().strip()
    b.key_down("5")
    b.cpu.run_cycles(4000)
    b.key_up("5")
    b.cpu.run_cycles(150000)
    return lit, b.display().strip()


ta_nat, ta_tick = typed_ahead(ROMS2[0]), typed_ahead(ROMT)
check("TICK: 5 typed during the root is kept (CALC7-10E loses it)", (ta_nat[1] != "5.", ta_tick[1]), (True, "5."))
check("TICK: the display is not dark during the root (CALC7-10E: dark)", (ta_nat[0], bool(ta_tick[0])), ("", True))
print("SOROBAN+ TICK (the default): a key typed during a calculation is kept, the display shows the old number "
      "meanwhile (CALC7-10E: lost, dark). Firmware %d bytes (%+d against TICK = 0); machine cycles against native: %s"
      % (len(spt.image), len(spt.image) - len(sp.image),
         ", ".join("%s %d %%" % (f[1:].lower(), round(c[2] / c[0] * 100)) for f, c in cyc2.items())))
print("SOROBAN+ phase 2: the arithmetic of CALC7-10E (root, division, multiplication, addition, subtraction) - "
      "%d cases, the same results and error flags as CALC7-10E. The layer: %d bytes against %d native (%+d). "
      "Machine cycles against native: %s" % (cases2, sp_layer, native_layer, sp_layer - native_layer,
      ", ".join("%s %d %%" % (f[1:].lower(), round(c[1] / c[0] * 100)) for f, c in cyc2.items())))
