# MCS4-Twin - CALC7-10SC step 4: the keyboard with the gold shift f, pressed key by key on the board model
# Version: P1V3R63 | Magic: MCS4TWIN-P1V3R63-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""Key sequences on the emulated board (py/mcs4/board_calc10e.py with KEYS_SC): every function, every gold
function, f cancelled by f, f before a key without a gold function, FIX and SCI behind f, the display mode kept.
The switch on ten digits, as the pocket calculators had it."""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4.asm import assemble_file                                   # noqa: E402
from mcs4.board_calc10e import Calc10EBoard, KEYS_SC, IDLE_OPER_SC   # noqa: E402

ROM = bytes(assemble_file(os.path.join(ROOT, "asm", "calc10e_sp.asm"), {"SCI": 1}).binary())
CASES = [
    ("2[LN]", ".6931471806"), ("2[F][LN]", "7.389056099"), ("100[LOG]", "2."), ("2[F][LOG]", "100."),
    ("2[ENTER]10[YX]", "1024."), ("1024[ENTER]10[F][YX]", "2."), ("9[SQRT]", "3."), ("9[F][SQRT]", "81."),
    ("[F][1/X]", "3.141592654"), ("4[1/X]", ".25"), ("5[F]7", "57."), ("5[F][F][LN]", "1.609437912"),
    ("1[ENTER]3/[F][STO]2", "0.33"), ("1[ENTER]3/[F][RCL]2", "3.33       -01"), ("1[ENTER]3/[F][STO]2[F][XY]", ".3333333333"),
    ("4[ENTER]5[XY]-", "1."), ("3[ENTER]4[CLR]7", "7."), ("3[ENTER]4[CLR][LASTX]", "0."), ("3[ENTER]4[F][CLX]7+", "10."), ("2[STO]1 9[RCL]1*", "18."),
    ("0[LN]", "Error"), ("1[CHS][LOG]", "Error"), ("231[F][LN]", "Error"), ("5[F][LN][LASTX]", "5."),
]
fails = 0
for seq, want in CASES:
    b = Calc10EBoard(ROM, idle_oper=IDLE_OPER_SC, keys=KEYS_SC)
    b.switch = 1
    b.cpu.run_cycles(20000)
    b.type(seq)
    got = b.display().strip()
    ok = got == want or (want == "Error" and "rror" in got)
    if not ok:
        fails += 1
        print("FAIL %-28s %r, expected %r" % (seq, got, want))
if fails:
    print("CALC7-10SC keyboard: %d FAIL" % fails)
    sys.exit(1)
print("CALC7 line, stage CALC7-10SC, the keyboard with the gold shift f: %d key sequences on the board model as expected - OK" % len(CASES))
