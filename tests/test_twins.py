# MCS4-Twin - twin comparison: the Python core and the C++ core must produce identical states
# Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Compiles cpp/host_main.cpp, runs the same key sequences through both cores
# and compares display, registers, stack, cycle count, the checksum over
# the entire RAM contents, and the load meter (busy cycles and calculation jobs).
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
from mcs4.board_calc10e import Calc10EBoard   # noqa: E402
from mcs4.load import LoadMeter, ranges_for    # noqa: E402

from mcs4 import cxx as cxxmod                # noqa: E402
cxx = cxxmod.find()
if not cxx:
    print("Twin comparison: " + cxxmod.HINT)
    sys.exit(2)
ROMS = {}
IDLE = {}
for fw in ("calc8", "calc8s", "calc7"):
    asm = assemble_file(os.path.join(ROOT, "asm", fw + ".asm"))
    ROMS[fw] = asm.binary()
    IDLE[fw] = ranges_for(asm, fw, os.path.join(ROOT, "boards"))
    with open(os.path.join(ROOT, "cpp", fw + "_rom.h")) as f:
        header = f.read()
    listed = [int(x, 16) for x in header.split("{")[1].split("}")[0].replace("\n", " ").split(",") if x.strip()]
    if bytes(listed) != ROMS[fw]:
        print("FAIL: cpp/%s_rom.h does not match asm/%s.asm - run the assembler again" % (fw, fw))
        sys.exit(1)
tmp = tempfile.mkdtemp()
exe = os.path.join(tmp, "calc8_host")
exe = cxx.compile([os.path.join(ROOT, "cpp", "host_main.cpp")], exe, warnings=True)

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
            keys = s.replace("C", "C.E")[:30] if fw == "calc7" and seqs.index(s) % 3 == 0 else s
            if fw == "calc7":
                b = Calc7Board(rom, model)
            else:
                b = Calc8Board(rom, model, variant=fw)
            meter = LoadMeter(IDLE[fw])
            b.cpu.meter = meter
            b.cpu.run_cycles(2000)
            b.type(keys)
            py = b.dump() + " | " + meter.summary()
            cc = subprocess.check_output([exe, "--model", str(model), "--fw", fw, keys]).decode().replace("\r\n", "\n").strip()
            runs += 1
            if py != cc:
                fails += 1
                print("MISMATCH at %s %d %r\n  Python: %s\n  C++:    %s" % (fw, model, s, py, cc))
# ---- Busicom 141-PF: the original ROM on both board models, paper strip, lamps, cycles, load meter ----
from mcs4.board_141pf import Busicom141PF     # noqa: E402
rom141 = open(os.path.join(ROOT, "rom", "busicom141pf.bin"), "rb").read()
with open(os.path.join(ROOT, "cpp", "busicom141pf_rom.h")) as f:
    header = f.read()
if bytes(int(x, 16) for x in header.split("{")[1].split("}")[0].replace("\n", " ").split(",") if x.strip()) != rom141:
    print("FAIL: cpp/busicom141pf_rom.h is not the original ROM - run the assembler again")
    sys.exit(1)
idle141 = ranges_for(assemble_file(os.path.join(ROOT, "asm", "busicom141pf.asm")), "busicom141pf",
                     os.path.join(ROOT, "boards"))
CASES141 = [(0, "FL", "12.3*4.56="), (2, "5/4", "12.3*4.56="), (2, "IN", "40/6="), (3, "IN", "15.3+56.789-3.456+="),
            (0, "FL", "123/6/.789="), (0, "FL", "8[SQRT]"), (0, "FL", "5[M+]3[M+][RM]"), (0, "FL", "="),
            (0, "FL", "10/3=[EX][DIAMOND]"), (2, "IN", "1[DIAMOND]1+2+3+[DIAMOND]"), (0, "FL", "90000*=="),
            (0, "FL", "12345*2%"), (0, "FL", "2+3-4+=")]
runs141 = 0
for model in (4004, 4040):
    for dp, rnd141, keys in CASES141:
        b = Busicom141PF(rom141, model, dp=dp, rounding=rnd141)
        meter = LoadMeter(idle141)
        b.cpu.meter = meter
        b.power_on()
        b.type(keys)
        py = "\n".join("%s|%s" % (l.text(), "r" if l.red else "b") for l in b.paper)
        py += "\nlamps=%d fires=%d lines=%d cycles=%d | %s" % (b.lamps, b.fires, len(b.paper), b.cpu.cycles,
                                                               meter.summary())
        cc = subprocess.check_output([exe, "--model", str(model), "--fw", "busicom141pf", "--dp", str(dp),
                                      "--round", rnd141, keys]).decode("utf-8").replace("\r\n", "\n").rstrip("\n")
        runs141 += 1
        if py != cc:
            fails += 1
            print("MISMATCH 141-PF %d %r\n  Python:\n%s\n  C++:\n%s" % (model, keys, py, cc))
# ---- Busicom's pseudo code without the 4004: the native VM (cpp/busicom141_vm.hpp) against the 4004 board ----
runs141vm = 0
for dp, rnd141, keys in CASES141 + [(8, "FL", "2[SQRT]"), (2, "FL", "1/3=[M+]1/3=[M+]1/3=[M+][RM]"), (8, "FL", "1234567[M+]"),
                                    (0, "FL", "7/0=[C]1+1="), (2, "5/4", "9[CE]8[EX]7=[C]")]:
    b = Busicom141PF(rom141, 4004, dp=dp, rounding=rnd141)
    b.power_on()
    b.type(keys)
    py = "\n".join("%s|%s" % (l.text(), "r" if l.red else "b") for l in b.paper if l.text().strip())
    py += "\nlamps=%d" % b.lamps
    cc = subprocess.check_output([exe, "--fw", "busicom141vm", "--dp", str(dp), "--round", rnd141, keys]).decode("utf-8").replace("\r\n", "\n").rstrip("\n")
    cc = cc.rsplit(" steps=", 1)[0]
    runs141vm += 1
    if py != cc:
        fails += 1
        print("MISMATCH 141-PF VM %r\n  4004:\n%s\n  VM:\n%s" % (keys, py, cc))
# ---- CALC7-10E: the scientific RPN calculator, both switch positions ----
asm10 = assemble_file(os.path.join(ROOT, "asm", "calc10e.asm"))
rom10 = asm10.binary()
idle10 = ranges_for(asm10, "calc10e", os.path.join(ROOT, "boards"))
with open(os.path.join(ROOT, "cpp", "calc10e_rom.h")) as f:
    header = f.read()
if bytes(int(x, 16) for x in header.split("{")[1].split("}")[0].replace("\n", " ").split(",") if x.strip()) != rom10:
    print("FAIL: cpp/calc10e_rom.h does not match asm/calc10e.asm - run the assembler again")
    sys.exit(1)
seqs10 = ["", "2[SQRT]", "1[ENTER]3/3*", "12[ENTER]34*", "1[EEX]99[ENTER]*", "5[CHS][ENTER]2-", "7[1/X][LASTX]",
          "3[X2][STO]1[CLR][RCL]1", "1[ENTER]2[ENTER]3[ENTER]4[RDN][XY]+", "2[FIX]3[ENTER]7/", "1[EEX]5[CHS][SCI]",
          "0[1/X]", "1.5[EEX]3[ENTER]2.5[EEX]2[CHS]/[STD]", "9[ENTER]*[ENTER]*[ENTER]*[ENTER]*"]
pool = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", ".", "[CHS]", "[EEX]", "[ENTER]", "[CLX]", "+", "-", "*",
        "/", "[XY]", "[RDN]", "[LASTX]", "[1/X]", "[SQRT]", "[X2]"]
for _ in range(16):
    seqs10.append("".join(rnd.choice(pool) for _ in range(rnd.randrange(3, 14))))
runs10 = 0
for model in (4004, 4040):
    for i, keys in enumerate(seqs10):
        sw = i % 4 == 3                         # every fourth run with the switch on: ten digits only
        b = Calc10EBoard(rom10, model)
        b.switch = 1 if sw else 0
        meter = LoadMeter(idle10)
        b.cpu.meter = meter
        b.cpu.run_cycles(2000)
        b.type(keys)
        py = b.dump() + " | " + meter.summary()
        cc = subprocess.check_output([exe, "--model", str(model), "--fw", "calc10e", "--switch", "1" if sw else "0",
                                      keys]).decode().replace("\r\n", "\n").strip()
        runs10 += 1
        if py != cc:
            fails += 1
            print("MISMATCH at calc10e %d %r\n  Python: %s\n  C++:    %s" % (model, keys, py, cc))
# ---- CALC7-10E/S: the same board with parts in SOROBAN byte code (docs/SOROBAN.md), 4004 ----
from mcs4.board_calc10e import IDLE_OPER_S             # noqa: E402
asm10s = assemble_file(os.path.join(ROOT, "asm", "calc10e_s.asm"))
with open(os.path.join(ROOT, "cpp", "calc10e_s_rom.h")) as f:
    header = f.read()
if bytes(int(x, 16) for x in header.split("{")[1].split("}")[0].replace("\n", " ").split(",") if x.strip()) != asm10s.binary():
    print("FAIL: cpp/calc10e_s_rom.h does not match asm/calc10e_s.asm - run the assembler again")
    sys.exit(1)
runs10s = 0
for i, keys in enumerate(seqs10):
    sw = i % 4 == 3
    b = Calc10EBoard(asm10s.binary(), 4004, IDLE_OPER_S)
    b.switch = 1 if sw else 0
    meter = LoadMeter(idle10)
    b.cpu.meter = meter
    b.cpu.run_cycles(2000)
    b.type(keys)
    py = b.dump() + " | " + meter.summary()
    cc = subprocess.check_output([exe, "--fw", "calc10e_s", "--switch", "1" if sw else "0", keys]).decode().replace("\r\n", "\n").strip()
    runs10s += 1
    if py != cc:
        fails += 1
        print("MISMATCH at calc10e_s %r\n  Python: %s\n  C++:    %s" % (keys, py, cc))
print("CALC7-10E: %d key sequences x 2 CPU models = %d runs (display, registers, RAM, cycles, load)" % (len(seqs10), runs10))
print("CALC7-10E/S: %d key sequences (display, registers, RAM, cycles, load)" % runs10s)
# ---- CALC7-10E/S+: the interpreter planned in, with TICK (docs/SOROBAN_PLUS.md), 4004 ----
from mcs4.board_calc10e import IDLE_OPER_SP             # noqa: E402
asm10p = assemble_file(os.path.join(ROOT, "asm", "calc10e_sp.asm"))
idle10p = ranges_for(asm10p, "calc10e", os.path.join(ROOT, "boards"))
runs10p = 0
for i, keys in enumerate(seqs10[:14]):
    sw = i % 4 == 3
    b = Calc10EBoard(asm10p.binary(), 4004, IDLE_OPER_SP)
    b.switch = 1 if sw else 0
    meter = LoadMeter(idle10p)
    b.cpu.meter = meter
    b.cpu.run_cycles(2000)
    b.type(keys)
    py = b.dump() + " | " + meter.summary()
    cc = subprocess.check_output([exe, "--fw", "calc10e_sp", "--switch", "1" if sw else "0", keys]).decode().replace("\r\n", "\n").strip()
    runs10p += 1
    if py != cc:
        fails += 1
        print("MISMATCH at calc10e_sp %r\n  Python: %s\n  C++:    %s" % (keys, py, cc))
print("CALC7-10E/S+: %d key sequences (display, registers, RAM, cycles, load)" % runs10p)
shutil.rmtree(tmp)
print("%d key sequences x 2 CPU models x 3 firmwares = %d runs, and %d runs of the Busicom 141-PF (paper strip, "
      "lamps, cycles, load) and %d of its pseudo code as a native VM without the 4004 compared: %s" % (len(seqs), runs, runs141, runs141vm,
                                             "FAILED: %d" % fails if fails else "Python and C++ identical"))
sys.exit(1 if fails else 0)
