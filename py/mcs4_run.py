#!/usr/bin/env python3
# MCS4-Twin - assemble any 4004/4040 program, run it and print the state
# Version: P1V1R14 | Magic: MCS4TWIN-P1V1R14-20261207 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# A test bench for people and AI agents: write source, run it,
# look at registers and RAM.
#   python3 mcs4_run.py program.asm --cycles 5000
#   python3 mcs4_run.py program.asm --trace 40        log the first 40 instructions
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcs4.asm import AsmError, assemble_file     # noqa: E402
from mcs4.cpu import CYCLES_PER_SECOND, MCS4     # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description="Assemble and run a 4004/4040 program")
    ap.add_argument("source")
    ap.add_argument("--cycles", type=int, default=10000, help="run time in machine cycles")
    ap.add_argument("--model", type=int, choices=(4004, 4040), help="default: from the CPU directive")
    ap.add_argument("--trace", type=int, default=0, metavar="N", help="print the first N instructions")
    args = ap.parse_args(argv)
    try:
        a = assemble_file(args.source)
    except AsmError as e:
        print(e)
        return 1
    cpu = MCS4(a.binary(), args.model or a.cpu)
    n = 0
    while cpu.cycles < args.cycles:
        pc = cpu.pc
        op = cpu.rom[pc]
        cpu.step()
        n += 1
        if n <= args.trace:
            print("%03X  %02X   acc=%X cy=%d  r=%s" % (pc, op, cpu.acc, cpu.cy,
                                                      "".join("%X" % v for v in cpu.r)))
    print("%d bytes ROM, %d instructions, %d cycles = %.4f s original time, deepest stack %d"
          % (a.used(), n, cpu.cycles, cpu.cycles / CYCLES_PER_SECOND, cpu.max_depth))
    print(cpu.dump())
    for bank in range(8):
        for reg in range(16):
            base = bank * 256 + reg * 16
            main = cpu.ram[base:base + 16]
            st = cpu.stat[(bank * 16 + reg) * 4:(bank * 16 + reg) * 4 + 4]
            if any(main) or any(st):
                print("RAM Bank %d Chip %d Register %d: %s  Status %s"
                      % (bank, reg >> 2, reg & 3, "".join("%X" % v for v in main),
                         "".join("%X" % v for v in st)))
    ports = ["ROM%d=%X" % (i, v) for i, v in enumerate(cpu.rom_port) if v]
    ports += ["RAM%d=%X" % (i, v) for i, v in enumerate(cpu.ram_port) if v]
    if ports:
        print("Ports: " + " ".join(ports))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
