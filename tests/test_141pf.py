# MCS4-Twin - Busicom 141-PF: the original ROM on our board model, checked against the printed record
# Version: P1V3R8 | Magic: MCS4TWIN-P1V3R8-20261215 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
#   acceptance: worked examples of the Unicom 141 operating instructions (tape line by line, rounding,
#               red ink, lamps), the documented oddities of the original program, the examples on
#               Chen Steenvoorden's emulator page
#   mechanics:  key matrix and switches as the ROM reads them, the 20-stage hammer chain (stage ->
#               column), red ribbon held until the paper moves, feed button, timing - a sector pulse
#               shorter than the program's key scan garbles the print, as it would on the machine
#   manifest:   boards/busicom141pf.board.json passes the analyzer
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4.board_141pf import Busicom141PF, KEYMAP, DRUM, COLUMNS   # noqa: E402
from mcs4.board_manifest import analyze                            # noqa: E402

ROM = open(os.path.join(ROOT, "rom", "busicom141pf.bin"), "rb").read()
fails = 0
count = 0


def check(what, ok, detail=""):
    global fails, count
    count += 1
    if not ok:
        fails += 1
        print("FAIL %s %s" % (what, detail))


def norm(line):
    return " ".join(line.text().split())


def run(keys, dp=0, rounding="FL", **kw):
    b = Busicom141PF(ROM, dp=dp, rounding=rounding, **kw)
    b.power_on()
    return b, b.type(keys)


def tape(lines):
    return [norm(l) for l in lines if l.text().strip()]


# ---- division keeps 14 significant digits only when the dividend's leading mantissa digit is not smaller ----
def sig_digits(keys):
    b, lines = run(keys, dp=8)
    num = tape(lines)[-1].split()[0]
    return len(num.replace(".", "").lstrip("0"))


for keys, want in (("40/6=", 13), ("70/6=", 14), ("10/7=", 13), ("60/4=", 14), ("2/3=", 13), ("5/5=", 14), ("7[SQRT]", 14)):
    got = sig_digits(keys)
    check("FL significant digits of %s" % keys, got == want, "got %d, want %d" % (got, want))


# ---- two calculators in one program: the adding side and the memory keep the decimal point switch ----
b, out = run("2[SQRT][M+]", 8, "FL")
check("M+ keeps DP 8 decimals (1.4142135623730 -> 1.41421356)", tape(out)[-1] == "1.41421356 M+", tape(out))
b, out = run("2[SQRT][M+]", 2, "FL")
check("M+ with DP 2", tape(out)[-1] == "1.41 M+", tape(out))
b, out = run("2/3=[M+]", 2, "5/4")
check("M+ after 5/4 rounding", tape(out)[-2:] == ["0.67 ^ *", "0.67 M+"], tape(out))
b, out = run("1234567[M+]", 8, "FL")
check("M+ with DP 8: six digits before the point, 1234567 overflows", b.lamp_overflow, tape(out))
b, out = run("1/3=[M+]1/3=[M+]1/3=[M+][RM]", 2, "FL")
check("a third, three times, kept to the cent: 0.99", tape(out)[-1] == "0.99 R M", tape(out))


# ---- the monolith in numbers: where the 4004's time goes for the square root of 2 (lab, py/mcs4/time141.py) ----
from mcs4.twin141 import Instrumented141   # noqa: E402
from mcs4.board_141pf import IDLE_PC       # noqa: E402
tb = Instrumented141(ROM, dp=8, rounding="FL")
tb.power_on()
for k, typed in (("2", "2"), ("SQRT", "[SQRT]")):
    tb.tm.key(k)
    tb.type(typed)
for _ in range(200000):
    tb.step()
lj = tb.tm.state()["last_job"]
tot = sum(lj["cycles"])
share = [round(100 * x / tot) for x in lj["cycles"]]
check("lab: sqrt 2 is one job of about 2.9 s", lj["key"] == "SQRT" and 2.7 < tot * 10.8e-6 < 3.0, "%.2f s" % (tot * 10.8e-6))
check("lab: sqrt 2 - wait 64 %, keys 18 %, interpreter 1 %, arithmetic 12 %, printing 5 %", share == [64, 18, 1, 12, 5], str(share))


# ---- the Unicom 141 manual, tape by tape ---------------------------------------------------------
MANUAL = [
    # (section, DP, rounding, keys, printed lines, last line red)
    ("1-1", 3, "IN", "12.34+34.56-56.789++.123+=",
     ["12.340 +", "34.560 -", "56.789 +", "56.789 +", "0.123 +", "91.481 *"], False),
    ("1-2", 2, "5/4", "1.23+4.56+=", ["1.23 +", "4.56 +", "5.79 *"], False),
    ("1-3", 3, "IN", "15.3+56.789-3.456+=", ["15.300 +", "56.789 -", "3.456 +", "38.033 *"], True),
    ("2-1", 0, "FL", "12.3*4.56=", ["12.3 ×", "4.56 =", "56.088 *"], False),
    ("2-2", 2, "5/4", "12.3*4.56=", ["12.3 ×", "4.56 =", "56.09 ^ *"], False),
    ("2-3", 2, "IN", "12.3*4.56=", ["12.3 ×", "4.56 =", "56.08 *"], False),
    ("2-7", 0, "FL", "5*==", ["5 ×", "5 =", "25 *", "25 =", "125 *"], False),
    ("3-2", 2, "5/4", "40/6=", ["40 ÷", "6 =", "6.67 ^ *"], False),
    ("3-3", 2, "IN", "40/6=", ["40 ÷", "6 =", "6.66 *"], False),
    ("3-4", 0, "FL", "123/6/.789=", ["123 ÷", "6 ÷", "0.789 =", "25.98225602027 *"], False),
    ("3-5", 2, "5/4", "4578/360=2902=8716=",
     ["4578 ÷", "360 =", "12.72 ^ *", "2902 =", "8.06 *", "8716 =", "24.21 *"], False),
    ("4-1", 0, "FL", "12345*2%", ["12345 ×", "2 %", "246.90 *"], False),
]
for sec, dp, rnd, keys, want, red in MANUAL:
    b, out = run(keys, dp, rnd)
    got = tape(out)
    check("manual %s %s" % (sec, keys), got == want, "%r != %r" % (got, want))
    last = [l for l in out if l.text().strip()][-1]
    check("manual %s red" % sec, last.red == red, "red=%s" % last.red)
    check("manual %s: only the result line may be red" % sec,
          not any(l.red for l in out if l is not last))
    check("manual %s minus lamp" % sec, b.lamp_minus == red)

# 1-2 continued: decimal point switch to 1 before the total, result rounded and marked
b, out = run("1.23+4.56+", 2, "5/4")
b.set_dp(1)
check("manual 1-2 total with DP 1", tape(b.type("=")) == ["5.8 ^ *"])

# 1-4: sub total (diamond) without clearing the main total, non-add print of a number
b, out = run("1[DIAMOND]1+2+3+[DIAMOND]", 2, "IN")
check("manual 1-4 non-add and sub total", tape(out) == ["1 #", "1.00 +", "2.00 +", "3.00 +", "6.00 ◇"], tape(out))

# 3-1 (FL): the manual prints 6.6666666666666, 14 digits; the ROM run here gives 13. Traced: the
# dividend 40 is left-adjusted 13 places, the divisor 6 14 places, so the first quotient digit is 0
# and one digit is lost - exactly as in 3-4, which matches the manual. Recorded so that any change
# is seen; see docs/BUSICOM_141PF.md, "Known deviation".
got = tape(run("40/6=")[1])[-1]
check("manual 3-1 (known deviation, 13 digits)", got == "6.666666666666 *", got)

# memory: two additions, recall; the memory lamp lights
b, out = run("5[M+]3[M+][RM]")
check("memory add and recall", tape(out) == ["5 M+", "3 M+", "8 R M"], tape(out))
check("memory lamp", b.lamp_memory)

# ---- the documented oddities of the original program (4004.com listing, section 4.6) --------------
ODD = [
    ("=", "..............."),                                  # 0 / 0 right after power-on
    ("10/3=[EX][DIAMOND]", "100000000000000 #"),               # 15-digit remainder in DR
    ("10.01/3=[EX][DIAMOND]", "000000000000.00 #"),            # no column for the leading 2
    ("10.01/3=[EX]/3=", "666666666666.6 *"),
    ("2[SQRT][EX][DIAMOND]", "28284271247460 #"),              # double root left in DR
]
for keys, want in ODD:
    b, out = run(keys)
    got = tape(out)[-1]
    check("oddity %s" % keys, got == want, "%r != %r" % (got, want))
b, out = run("=")
check("oddity '=' after power-on lights the overflow lamp", b.lamp_overflow)
b = Busicom141PF(ROM, dp=0)
b.power_on()
b.type("1+")
b.set_dp(3)
check("oddity: decimal point switch changed between two entries", tape(b.type("2+="))[-1] == "2.001 *")

# ---- Chen Steenvoorden's examples ------------------------------------------------------------------
for keys, want in (("2+3-4+=", "3 *"), ("5*6*7=", "210 *"), ("8[SQRT]", "2.8284271247461 √"),
                   ("90000*==", "...............")):
    got = tape(run(keys)[1])[-1]
    check("example %s" % keys, got == want, "%r != %r" % (got, want))

# ---- mechanics -----------------------------------------------------------------------------------
b = Busicom141PF(ROM)
check("drum: 18 columns, column 16 empty", COLUMNS == 18 and len(DRUM) == 18 and not any(DRUM[15]))
check("drum: 13 characters per column", all(len(c) == 13 for c in DRUM))
check("key matrix: 32 positions, scan codes 81-A0 in column-major order",
      sorted((c * 4 + r) for c, r in KEYMAP.values()) == list(range(32)))

# keyboard 4003: nine 1s and a 0 select column 0; each further 1 moves the 0 one column on
b = Busicom141PF(ROM, dp=6, rounding="IN")
for bit in [1] * 9 + [0]:
    b._rom_write(0, bit << 1)
    b._rom_write(0, (bit << 1) | 1)
check("4003 keys: column 0 selected", b.selected_column() == 0)
b.key_down("7")
check("key 7 is not in column 0", b.rows() == 0)
for col in range(1, 10):
    b._rom_write(0, 2)
    b._rom_write(0, 3)
    if col == 6:
        check("key 7 seen in column 6 row 0", b.rows() == 1)
check("column 9 reads the rounding switch (IN = 8)", b.selected_column() == 9 and b.rows() == 8)

# printer 4003 chain: 18 bits per sector, stage 0 = column 17, stage 1 = column 18, 3-17 = columns 1-15
b = Busicom141PF(ROM)
for stage in range(20):                         # one 1, shifted 19 times: ends in stage 19 (unused)
    b._rom_write(0, (2 if stage == 0 else 0) | 4)
    b._rom_write(0, 0)
b.pr_sr = (1 << 0) | (1 << 1) | (1 << 2) | (1 << 3) | (1 << 17) | (1 << 18) | (1 << 19)
b.cpu.cycles = int(2 * 28.0 * 1000 / 10.8) + 10     # sector 2 -> row 1 under the hammers
b._ram_port(0, 0, 2)
cells = b.line.cells
check("hammers: stage 0 -> column 17 ('+' in row 1)", cells[16] == ("+", 0), cells[16])
check("hammers: stage 1 -> column 18 ('*' in row 1)", cells[17] == ("*", 0), cells[17])
check("hammers: stage 3 -> column 1, stage 17 -> column 15",
      cells[0] == ("1", 0) and cells[14] == ("1", 0), (cells[0], cells[14]))
check("hammers: stages 2, 18, 19 strike nothing", sum(1 for c in cells if c) == 4)
b._ram_port(0, 0, 0)
b._ram_port(0, 0, 1)                            # red ribbon up ...
b._ram_port(0, 0, 0)                            # ... and the line dropped again
b._ram_port(0, 0, 2)
check("red ribbon is held until the paper moves", b.line.cells[0][1] == 1)
b._ram_port(0, 0, 8)
check("advance: line on the paper, ribbon back to black", len(b.paper) == 1 and b.red_latch == 0)

b = Busicom141PF(ROM)
b.power_on()
b.feed(3)
check("feed button: three empty lines", len(b.paper) == 3 and not any(l.text().strip() for l in b.paper))

for pulse in (5.0, 10.0, 14.0):
    got = tape(run("12.3*4.56=", pulse_ms=pulse)[1])[-1]
    check("sector pulse %.0f ms prints right" % pulse, got == "56.088 *", got)
got = tape(run("12.3*4.56=", pulse_ms=2.0)[1])
check("sector pulse 2 ms is shorter than the key scan: the print is garbled",
      got[-1:] != ["56.088 *"], got)

b, out = run("12.3*4.56=")
check("one printed line takes about one drum revolution",
      300 < b.time_ms() / max(1, b.advances) < 1500, "%.0f ms per line" % (b.time_ms() / max(1, b.advances)))

# ---- manifest --------------------------------------------------------------------------------------
rep = analyze(os.path.join(ROOT, "boards", "busicom141pf.board.json"), ROOT)
check("manifest busicom141pf passes the analyzer", rep.ok, "; ".join(rep.errors))

print("Busicom 141-PF: %s" % ("FAILED: %d of %d" % (fails, count) if fails else
                               "%d checks passed - Unicom manual tapes, documented oddities, printer mechanics, manifest" % count))
sys.exit(1 if fails else 0)
