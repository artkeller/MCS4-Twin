# MCS4-Twin - the assembler's targets: VM BUSICOM141 (fixed table) and VM SOROBAN (table from the source)
# Version: P1V3R35 | Magic: MCS4TWIN-P1V3R35-20261219 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
#   SOROBAN: OP binds a mnemonic to a native routine; the opcode is the low byte of the routine's address.
#   Checked here: encoding, branches, the routine moving and its opcode with it, aliases, and every refusal
#   (no binding, routine missing, routines in two pages, target in another page, a binding twice), and the
#   report of a binding that no byte code uses. BUSICOM141 is the same table as VM 1 / VM 4.
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "py"))
from mcs4.asm import Assembler      # noqa: E402

fails = 0


def check(what, ok, detail=""):
    global fails
    if not ok:
        fails += 1
        print("FAIL %s %s" % (what, detail))


def asm(src):
    a = Assembler()
    return a, a.assemble(src)


def refused(src):
    try:
        Assembler().assemble(src)
    except Exception as e:      # noqa: BLE001 - any refusal counts
        return str(e)
    return ""


# a tiny SOROBAN program: three routines in page 2 (the dispatch page), byte code in page 3
PROG = """
        OP MOV A,X  = R_MOVAX
        OP ADD A,B  = R_ADDAB
        OP JNC @    = R_JNC
        OP END      = R_END
        ORG 200H
        %s
R_MOVAX, NOP
R_ADDAB, NOP
R_JNC,   NOP
R_END,   BBL 0
        ORG 300H
        VM SOROBAN
START,  MOV A,X
LOOP,   ADD A, B
        JNC LOOP
        END
        VM OFF
        FIN 0P
"""

a, img = asm(PROG % "")
check("SOROBAN: opcodes are the low bytes of the routines, a branch takes its target",
      img[0x300:0x305] == bytes([0x00, 0x01, 0x02, 0x01, 0x03]), img[0x300:0x305].hex())
check("SOROBAN: VM OFF returns to 4004 code", img[0x305] == 0x30, img[0x305:0x306].hex())
check("SOROBAN: no warning when every binding is used", a.warnings == [], a.warnings)
check("SOROBAN: the dispatch page is known", getattr(a, "dispatch_page", None) == 2)

a2, img2 = asm(PROG % "NOP\n        NOP")
check("SOROBAN: a routine moves, its opcode moves with it", img2[0x300:0x305] == bytes([0x02, 0x03, 0x04, 0x01, 0x05]),
      img2[0x300:0x305].hex())

check("SOROBAN: aliases - two mnemonics, one routine",
      asm("OP MOV A,X = R\nOP COPY A,X = R\nORG 200H\nR, BBL 0\nORG 300H\nVM SOROBAN\nMOV A,X\nCOPY A,X\nVM OFF\n")[1][0x300:0x302] == b"\x00\x00")

check("SOROBAN: a mnemonic without OP is refused",
      "no OP binding" in refused("OP MOV A,X = R\nORG 200H\nR, BBL 0\nORG 300H\nVM SOROBAN\nMOV A,X\nFLY A\n"))
check("SOROBAN: a missing routine is refused",
      "is not defined" in refused("OP MOV A,X = NOWHERE\nORG 300H\nVM SOROBAN\nMOV A,X\n"))
check("SOROBAN: routines in two pages are refused",
      "dispatch page" in refused("OP MOV A,X = R1\nOP ADD A,B = R2\nORG 200H\nR1, BBL 0\nORG 400H\nR2, BBL 0\n"
                                 "ORG 300H\nVM SOROBAN\nMOV A,X\nADD A,B\n"))
check("SOROBAN: a target in another page is refused",
      "not in the page" in refused("OP JNC @ = R\nORG 200H\nR, BBL 0\nORG 3FEH\nVM SOROBAN\nJNC 405H\n"))
check("SOROBAN: a branch without its target is refused",
      "target is missing" in refused("OP JNC @ = R\nORG 200H\nR, BBL 0\nORG 300H\nVM SOROBAN\nJNC\n"))
check("SOROBAN: a binding twice is refused",
      "bound twice" in refused("OP MOV A,X = R\nOP MOV A, X = R\nORG 200H\nR, BBL 0\n"))
a3 = Assembler()
a3.assemble("OP MOV A,X = R1\nOP ADD A,B = R2\nORG 200H\nR1, BBL 0\nR2, BBL 0\nORG 300H\nVM SOROBAN\nMOV A,X\n")
check("SOROBAN: a binding no byte code uses is reported", len(a3.warnings) == 1 and "ADD A,B" in a3.warnings[0], a3.warnings)

# BUSICOM141: the fixed table of the 141-PF, by name - the same bytes as the short forms
b1 = Assembler().assemble("ORG 305H\nVM BUSICOM141\nSHL RESULT\nSUB DIVD,WORK 305H\nVM OFF\n")
b2 = Assembler().assemble("ORG 305H\nVM 1\nSHL RESULT\nSUB DIVD,WORK 305H\nVM OFF\n")
check("BUSICOM141 equals VM 1", b1 == b2 and b1[0x305:0x308] == bytes([0x51, 0x34, 0x05]), b1[0x305:0x308].hex())
b3 = Assembler().assemble("ORG 428H\nVM BUSICOM141 4\nMOV DIVD,WORK\nVM OFF\n")
b4 = Assembler().assemble("ORG 428H\nVM 4\nMOV DIVD,WORK\nVM OFF\n")
check("BUSICOM141 4 equals VM 4", b3 == b4)
check("VM with an unknown target is refused", "expected" in refused("VM HP35\n"))

print("SOROBAN assembler: %s - opcodes from OP bindings, routines moved, aliases, 7 refusals, unused report, BUSICOM141 = VM 1/4"
      % ("all checks passed" if not fails else "%d FAIL" % fails))
sys.exit(1 if fails else 0)
