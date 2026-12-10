# MCS4-Twin - tests of the Python twin (instructions and the calculators CALC8/CALC8S)
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "py"))
from mcs4.asm import Assembler, AsmError, assemble_file     # noqa: E402
from mcs4.board_calc8 import Calc8Board                      # noqa: E402
from mcs4.cpu import MCS4                                    # noqa: E402

fails = 0


def check(name, got, want):
    global fails
    if got != want:
        fails += 1
        print("FAIL %-28s got %r, want %r" % (name, got, want))


def run(src, model=4004, steps=200):
    a = Assembler()
    cpu = MCS4(a.assemble(src), model)
    for _ in range(steps):
        cpu.step()
    return cpu


# ---- single instructions -----------------------------------------------
c = run("LDM 9\n XCH 1\n LDM 8\n CLC\n ADD 1\n DAA\nE, JUN E")
check("ADD+DAA 8+9", (c.acc, c.cy), (7, 1))
c = run("LDM 3\n XCH 1\n LDM 5\n CLC\n SUB 1\nE, JUN E")
check("SUB 5-3", (c.acc, c.cy), (2, 1))
c = run("LDM 5\n XCH 1\n LDM 3\n CLC\n SUB 1\nE, JUN E")
check("SUB 3-5", (c.acc, c.cy), (14, 0))
c = run("LDM 5\n XCH 1\n LDM 3\n STC\n SUB 1\nE, JUN E")
check("SUB with borrow", (c.acc, c.cy), (13, 0))
c = run("STC\n TCS\nE, JUN E")
check("TCS cy=1", (c.acc, c.cy), (10, 0))
c = run("LDM 4\n KBP\n XCH 0\n LDM 6\n KBP\nE, JUN E")
check("KBP", (c.r[0], c.acc), (3, 15))
c = run("CLB\n DAC\nE, JUN E")
check("DAC 0", (c.acc, c.cy), (15, 0))
c = run("LDM 9\n STC\n RAL\nE, JUN E")
check("RAL", (c.acc, c.cy), (3, 1))
c = run("LDM 9\n CLC\n RAR\nE, JUN E")
check("RAR", (c.acc, c.cy), (4, 1))
c = run("FIM 0P 5\n FIN 1P\nE, JUN E\n DB 0xA7")
check("FIN", (c.r[2], c.r[3]), (10, 7))
c = run("FIM 0P 0x25\n SRC 0P\n LDM 7\n WRM\n WR2\n CLB\n RDM\n XCH 5\n RD2\nE, JUN E")
check("RAM/Status", (c.r[5], c.acc, c.ram[0x25]), (7, 7, 7))
c = run("LDM 14\n XCH 3\nL, ISZ 3 L\n LDM 5\nE, JUN E")
check("ISZ", (c.r[3], c.acc), (0, 5))
# stack: the 4004 holds three return addresses, the fourth is lost
c = run("JMS A\nE, JUN E\nA, JMS B\n BBL 1\nB, JMS C\n BBL 2\nC, BBL 3")
check("stack 3 levels", (c.acc, c.pc in (2, 3), c.max_depth), (1, True, 3))
# JCN at the end of a page jumps to the next page
c = run("JUN 0xFE\n ORG 0xFE\n JCN 4 0x110\n ORG 0x110\n LDM 9\nE, JUN E")
check("JCN page boundary", c.acc, 9)
try:
    Assembler().assemble("L, NOP\n ORG 0x150\n JCN 4 L")
    check("assembler page check", "no error", "error")
except AsmError:
    pass
try:
    Assembler().assemble("HLT")
    check("4040 instruction with CPU 4004", "no error", "error")
except AsmError:
    pass
# 4040: register bank, logic, interrupt, halt, seven levels
c = run("CPU 4040\n LDM 5\n XCH 4\n SB1\n LDM 9\n XCH 4\n SB0\n LDM 2\n OR4\nE, JUN E", 4040)
check("4040 SB0/SB1/OR4", (c.acc, c.r[4], c.ralt[4]), (7, 5, 9))
src = "CPU 4040\n JUN M\n NOP\n LDM 7\n XCH 15\n BBS\nM, EIN\n HLT\n LDM 3\nE, JUN E"
a = Assembler()
cpu = MCS4(a.assemble(src), 4040)
for _ in range(10):
    cpu.step()
check("4040 HLT halts", (cpu.halted, cpu.acc), (1, 0))
cpu.irq = 1
cpu.step()
cpu.irq = 0
for _ in range(10):
    cpu.step()
check("4040 Interrupt+BBS", (cpu.r[15], cpu.acc, cpu.inta), (7, 3, 0))
c = run("CPU 4040\n DB1\n JUN 0x010\n ORG 0x1010\n LDM 6\nE, JUN E", 4040)
check("4040 DB1 delayed", (c.acc, c.rombank), (6, 1))

# ---- calculator ------------------------------------------------------
FIRMWARES = {}
for _name in ("calc8", "calc8s"):
    FIRMWARES[_name] = assemble_file(os.path.join(HERE, "..", "asm", _name + ".asm"))


asm = FIRMWARES["calc8"]


def calc(keys, fw="calc8"):
    b = Calc8Board(FIRMWARES[fw].binary(), variant=fw)
    b.cpu.run_cycles(3000)
    b.type(keys)
    return b


def shown(n):
    return ("-" if n < 0 else " ") + "%08d" % abs(n)


ERR = " EEEEEEEE"
cases = [
    ("", shown(0)), ("12345678", shown(12345678)), ("123456789", shown(12345678)),
    ("12+34=", shown(46)), ("5-8=", shown(-3)), ("5-8=*2=", shown(-6)),
    ("99999999+1=", ERR), ("99999999+1=5", ERR), ("99999999+1=C7", shown(7)),
    ("12*12=", shown(144)), ("9999*9999=", shown(99980001)), ("10000*10000=", ERR),
    ("100/7=", shown(14)), ("7/0=", ERR), ("0/5=", shown(0)), ("5-5=", shown(0)),
    ("2+3*4=", shown(20)), ("2+*3=", shown(6)), ("5+=", shown(10)),
    ("3-5=+10=", shown(8)), ("3-5=/2=", shown(-1)), ("0-7=*0=", shown(0)),
    ("99999999/1=", shown(99999999)), ("99999999/99999999=", shown(1)),
    ("12345678*8=", shown(98765424)), ("1=2=", shown(2)), ("8/2/2=", shown(2)),
    # chained calculation after a division: up to P1V1R4 the next operator key was lost (R10 in XDIV)
    ("8/2+1=", shown(5)), ("7/2*2=", shown(6)), ("100/4-5=", shown(20)), ("9/3-1=", shown(2)),
]
for fw in FIRMWARES:
    for keys, want in cases:
        check("%s %s" % (fw.upper(), keys), calc(keys, fw).display(), want)

rnd = random.Random(4004)
maxdepth = 0
for i in range(60):
    op = "+-*/"[i % 4]
    if op == "*":
        x, y = rnd.randrange(0, 20000), rnd.randrange(0, 9000)
    elif op == "/":
        x, y = rnd.randrange(0, 10 ** rnd.randrange(1, 9)), rnd.randrange(1, 10 ** rnd.randrange(1, 9))
    else:
        x, y = rnd.randrange(0, 10 ** 8), rnd.randrange(0, 10 ** 8)
    r = {"+": x + y, "-": x - y, "*": x * y, "/": x // y}[op]
    for fw in FIRMWARES:
        b = calc("%d%s%d=" % (x, op, y), fw)
        maxdepth = max(maxdepth, b.cpu.max_depth)
        check("%s %d%s%d" % (fw.upper(), x, op, y), b.display(), ERR if abs(r) > 99999999 else shown(r))

# CALC8S: no latch event without a key, all eight digits once after a key
b = calc("1", "calc8s")
s0 = b.strobes
b.cpu.run_cycles(92500)
check("CALC8S without a key, 1 s", b.strobes - s0, 0)
b.type("2")
check("CALC8S one key writes the eight digits once", b.strobes - s0, 8)
check("CALC8S display", b.display(), shown(12))
b.type("C5-9=")
check("CALC8S minus lamp on ROM 0", (b.display(), b.minus), (shown(-4), 1))

# longest calculation time: 99999999 / 1 and 9999 * 9999, measured in cycles
for keys in ("99999999/1", "9999*9999", "99999999+99999999"):
    b = calc(keys)
    b.key_down("=")
    start = b.cpu.cycles
    idle_pc = asm.symbols["MAIN"]
    while not (b.cpu.pc == idle_pc and b.cpu.cycles - start > 600):
        b.cpu.step()
    print("calc time %-20s %6d cycles = %5.1f ms" % (keys + "=", b.cpu.cycles - start,
                                                     (b.cpu.cycles - start) * 0.0108))

print("ROM used: CALC8 %d, CALC8S %d bytes, deepest subroutine level: %d"
      % (asm.used(), FIRMWARES["calc8s"].used(), maxdepth))
print("FAILED: %d" % fails if fails else "ALL CHECKS PASSED")
sys.exit(1 if fails else 0)
