# MCS4-Twin - twin comparison: the Python core and the C++ core must produce identical states
# Version: P1V1R14 | Magic: MCS4TWIN-P1V1R14-20261207 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Compiles cpp/host_main.cpp, runs the same key sequences through both cores
# and compares display, registers, stack, cycle count and the checksum over
# the entire RAM contents.
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4.asm import assemble_file            # noqa: E402
from mcs4.board_calc7 import Calc7Board       # noqa: E402
from mcs4.board_calc8 import Calc8Board       # noqa: E402

cxx = shutil.which("g++") or shutil.which("clang++")
if not cxx:
    print("No C++ compiler found - comparison not possible")
    sys.exit(2)
ROMS = {}
for fw in ("calc8", "calc8s", "calc7"):
    ROMS[fw] = assemble_file(os.path.join(ROOT, "asm", fw + ".asm")).binary()
    with open(os.path.join(ROOT, "cpp", fw + "_rom.h")) as f:
        header = f.read()
    listed = [int(x, 16) for x in header.split("{")[1].split("}")[0].replace("\n", " ").split(",") if x.strip()]
    if bytes(listed) != ROMS[fw]:
        print("FAIL: cpp/%s_rom.h does not match asm/%s.asm - run the assembler again" % (fw, fw))
        sys.exit(1)
tmp = tempfile.mkdtemp()
exe = os.path.join(tmp, "calc8_host")
subprocess.check_call([cxx, "-std=c++11", "-O2", "-Wall", "-Wextra", "-o", exe,
                       os.path.join(ROOT, "cpp", "host_main.cpp")])

rnd = random.Random(4040)
seqs = ["", "12*34=", "5-8=*2=", "99999999+1=", "7/0=C3+4=", "99999999/1=", "9999*9999=",
        "2+3*4=", "5+=", "3-5=/2=", "123456789", "0-7=*0="]
for _ in range(40):
    seqs.append("".join(rnd.choice("0123456789" * 3 + "+-*/=C") for _ in range(rnd.randrange(3, 22))))

fails = 0
runs = 0
for fw, rom in ROMS.items():
    for model in (4004, 4040):
        for s in seqs:
            if fw == "calc7":
                b = Calc7Board(rom, model)
            else:
                b = Calc8Board(rom, model, variant=fw)
            b.cpu.run_cycles(2000)
            b.type(s)
            py = b.dump()
            keys = s.replace("C", "C.E")[:30] if fw == "calc7" and seqs.index(s) % 3 == 0 else s
            if keys != s:
                b = Calc7Board(rom, model)
                b.cpu.run_cycles(2000)
                b.type(keys)
                py = b.dump()
            cc = subprocess.check_output([exe, "--model", str(model), "--fw", fw, keys]).decode().strip()
            runs += 1
            if py != cc:
                fails += 1
                print("MISMATCH at %s %d %r\n  Python: %s\n  C++:    %s" % (fw, model, s, py, cc))
shutil.rmtree(tmp)
print("%d key sequences x 2 CPU models x 3 firmwares = %d runs compared: %s"
      % (len(seqs), runs, "FAILED: %d" % fails if fails else "Python and C++ identical"))
sys.exit(1 if fails else 0)
