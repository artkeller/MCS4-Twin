# MCS4-Twin - tests of the firmware CALC7 (seven-segment, 12-digit floating point, 8-digit display)
# Version: P1V3R33 | Magic: MCS4TWIN-P1V3R33-20261218 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Fixed cases for input, display, rounding and errors, plus random calculations against the
# reference model ref_calc7.py (Python's Decimal, 12 digits, rounded half up).
import os
import random
import sys
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "py"))
sys.path.insert(0, HERE)
from mcs4.asm import assemble_file                  # noqa: E402
from mcs4.board_calc7 import Calc7Board             # noqa: E402
from ref_calc7 import calc, r12, result_text        # noqa: E402

asm = assemble_file(os.path.join(HERE, "..", "asm", "calc7.asm"))
ROM = asm.binary()
fails = 0


def check(name, got, want):
    global fails
    if got != want:
        fails += 1
        print("FAIL %-36s got %r, want %r" % (name, got, want))


def run(keys):
    b = Calc7Board(ROM)
    b.cpu.run_cycles(5000)
    b.type(keys)
    b.cpu.run_cycles(3000)
    return b


cases = [
    ("", "0."), (".", "0."), ("5", "5."), ("0007", "7."), ("1.5", "1.5"), ("0.00", "0.00"),
    ("1.50", "1.50"), ("12345678", "12345678."), ("123456789", "12345678."),
    ("1.2345678", "1.2345678"), ("1.23456789", "1.2345678"), ("0.0000001", "0.0000001"),
    ("0.00000001", "0.0000000"), ("1..5", "1.5"),
    ("12+34=", "46."), ("5-8=", "-3."), ("1.5+1.5=", "3."), ("0.1+0.2=", "0.3"),
    ("1/3=", "0.3333333"), ("2/3=", "0.6666667"), ("1/3*3=", "1."),
    ("12345678/1000000=", "12.345678"), ("12345678/1000000*1000000=", "12345678."),
    ("1/7*7=", "1."), ("10/4=", "2.5"), (".5*.5=", "0.25"), ("99999999+1=", "Error"),
    ("7/0=", "Error"), ("7/0=5+", "Error"), ("7/0=C", "0."), ("7/0=C2+2=", "4."),
    ("5+3E4=", "9."), ("5+3E=", "5."), ("2+3*4=", "20."), ("2+*3=", "6."), ("5+=", "10."),
    ("99999999*99999999=", "Error"), ("0.0001*0.0001=", "0."), ("0.0001*0.01=", "0.000001"), ("-", "0."),
    ("1-0.0000001=", "0.9999999"), ("99999999.4=", "99999999."), ("0.99999999=", "0.9999999"),
    ("99999999.9", "99999999."), ("99999999+0.9=", "Error"), ("99999999+0.4=", "99999999."), ("3-5=*2=", "-4."), ("3-5=*-1=", "-3."),
]
for keys, want in cases:
    check("CALC7 %s" % keys, run(keys).value(), want)

# the sign is in the leftmost digit, digits right-aligned
check("CALC7 display image -3", run("5-8=").display(), "-       3.")
check("CALC7 display image Error", run("7/0=").display(), "Error    ")


def num(rnd):
    kind = rnd.random()
    if kind < 0.2:
        return "0." + "0" * rnd.randrange(0, 6) + str(rnd.randrange(1, 10)) + str(rnd.randrange(0, 10))
    if kind < 0.35:
        return str(rnd.randrange(10 ** 6, 10 ** 8))
    n = rnd.randrange(1, 9)
    d = "".join(rnd.choice("0123456789") for _ in range(n)).lstrip("0") or "0"
    if rnd.random() < 0.5 and len(d) < 8:
        p = rnd.randrange(0, len(d) + 1)
        d = (d[:p] or "0") + "." + d[p:]
    return d


rnd = random.Random(7)
for i in range(60):
    x, y = num(rnd), num(rnd)
    op = "+-*/"[i % 4]
    check("random %s%s%s" % (x, op, y), run(x + op + y + "=").value(), result_text(calc(x, op, y)))
for seed in range(20):
    rnd = random.Random(seed + 5000)
    terms = [num(rnd) for _ in range(3)]
    ops = [rnd.choice("+-*/") for _ in terms[1:]]
    keys, v, err = terms[0], r12(Decimal(terms[0])), False
    for op, t in zip(ops, terms[1:]):
        keys += op + t
        if not err:
            v = calc(v, op, t)
            err = v is None or result_text(v) == "Error"
    keys += "="
    check("chain %s" % keys, run(keys).value(), "Error" if err else result_text(v))

# times: one pass, longest division, dark time during the calculation
S = asm.symbols
b = run("")
marks = []
while len(marks) < 3:
    if b.cpu.pc == S["MAIN"]:
        marks.append(b.cpu.cycles)
    b.cpu.step()
check("pass over 9 digits", marks[1] - marks[0], 346)
b = run("0.0000001/7")
b.key_down("=")
start, dark_max, last_lit = None, 0, None
while True:
    if b.cpu.pc == S["EXEC"] and start is None:
        start = b.cpu.cycles
    if start is not None and b.cpu.pc == S["UPD7"]:
        break
    b.cpu.step()
dur = b.cpu.cycles - start
check("division takes under 300 ms", dur * 0.0108 < 300, True)
check("display dark during the division", all(not b.glow(i, 2000) for i in range(9)), True)
print("CALC7 line, stage CALC7: %d bytes ROM, pass %d cycles, longest division %.0f ms"
      % (asm.used(), marks[1] - marks[0], dur * 0.0108))
print("FAILED: %d" % fails if fails else "ALL CHECKS PASSED")
sys.exit(1 if fails else 0)
