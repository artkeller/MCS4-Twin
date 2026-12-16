# MCS4-Twin - disassembler: the round trip ROM -> source -> ROM must give the same bytes
# Version: P1V3R15 | Magic: MCS4TWIN-P1V3R15-20261217 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
#   our three firmwares: assembled, disassembled without hints, assembled again - identical
#   Busicom 141-PF: rom/busicom141pf.bin has the SHA-256 of rom/README.md; asm/busicom141pf.asm
#   assembles to exactly these bytes and is what the disassembler makes from the image and its hints
#   every byte value 00-FF, alone and followed by each of a few second bytes, for the 4004 and the
#   4040: decoded and encoded back alike
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4.asm import Assembler, assemble_file      # noqa: E402
from mcs4.disasm import disassemble, load_hints    # noqa: E402

fails = 0


def check(what, ok, detail=""):
    global fails
    if not ok:
        fails += 1
        print("FAIL %s %s" % (what, detail))


def roundtrip(rom, hints=None):
    return Assembler().assemble(disassemble(rom, hints))


for fw in ("calc8", "calc8s", "calc7", "calc10e"):
    rom = assemble_file(os.path.join(ROOT, "asm", fw + ".asm")).binary()
    check("%s: round trip" % fw, roundtrip(rom) == rom)

SHA = "c6af325d64b0895a8c6f7298e5443bbf5814783fabd6a1bcd2df08a9bec2ceb7"
rom = open(os.path.join(ROOT, "rom", "busicom141pf.bin"), "rb").read()
check("141-PF: 1280 bytes with the recorded SHA-256", len(rom) == 1280 and hashlib.sha256(rom).hexdigest() == SHA)
check("141-PF: SHA-256 in rom/README.md", SHA in open(os.path.join(ROOT, "rom", "README.md"), encoding="utf-8").read())
src_path = os.path.join(ROOT, "asm", "busicom141pf.asm")
check("141-PF: asm/busicom141pf.asm assembles to the ROM", assemble_file(src_path).binary() == rom)
hints = load_hints(os.path.join(ROOT, "asm", "busicom141pf.hints.json"))
check("141-PF: the source is what the disassembler makes from image and hints",
      disassemble(rom, hints) == open(src_path, encoding="utf-8").read())
check("141-PF: round trip with hints", roundtrip(rom, hints) == rom)

for cpu in (4004, 4040):
    for b in range(256):
        for second in (0x00, 0x5A, 0xFF):
            img = bytes([b, second, 0x00])
            back = roundtrip(img, {"cpu": cpu})
            if back != img:
                check("cpu %d: byte %02X %02X" % (cpu, b, second), False, back.hex())
print("Disassembler: %s" % ("FAILED: %d" % fails if fails else
                            "round trip identical - 4 firmwares (CALC8, CALC8S, CALC7, CALC7-10E), Busicom 141-PF (1280 bytes), 2 x 768 opcode cases"))
sys.exit(1 if fails else 0)
