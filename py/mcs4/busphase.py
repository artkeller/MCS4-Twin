# MCS4-Twin - the data bus D0-D3 in the eight phases of a machine cycle (A1-A3, M1, M2, X1-X3)
# Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""Reconstruction of what travels over the bus, per phase, as the MCS-4 manual describes it. Shared by the
twin of our own boards (twin_calc8.py) and the 141-PF (twin141.py): pre() before an instruction, post() after it."""

# ---- Data bus D0-D3 in the eight phases of a machine cycle (slow motion and step only) ----
TWO_WORD = (0x1, 0x4, 0x5, 0x7)          # JCN, JUN, JMS, ISZ; FIM handled separately

def pre(cpu):
    pc = cpu.addr[cpu.sp]
    mi = (cpu.cm << 8) | cpu.src
    regs = (cpu.acc, cpu.cy, cpu.cm, tuple(cpu._rg(i) for i in range(16)))
    return (pc, cpu.rom[pc], cpu.rom[(pc + 1) & 0xFFF], cpu.acc, cpu.ram[mi], cpu.cycles, regs)

# What an instruction changes inside the 4004 - registers, accumulator, carry, program flow.
# None of this travels over the bus; the page shows it in grey on request ("show internal").
# Per OPR (and OPA for E/F): the registers the instruction writes, read back after execution.
IN_F = {0x0: "ac", 0x1: "c", 0x2: "ac", 0x3: "c", 0x4: "a", 0x5: "ac", 0x6: "ac", 0x7: "ac",
         0x8: "ac", 0x9: "ac", 0xA: "c", 0xB: "ac", 0xC: "a", 0xD: "m"}

def internal(cpu, pre, words):
    """List of [name, value]: registers written (value after execution) and the program flow
    (jmp / nojmp / call / ret with the address). Empty for pure bus instructions (SRC, writes)."""
    pc, op = pre[0], pre[1]
    acc0, cy0, cm0, r0 = pre[6]
    opr, opa = op >> 4, op & 15
    npc = cpu.addr[cpu.sp]
    seq = (pc + words) & 0xFFF
    out = []

    def reg(n):
        out.append(["R%d" % n, cpu._rg(n)])

    def pair(n):
        out.append(["R%dR%d" % (n & 14, (n & 14) + 1), (cpu._rg(n & 14) << 4) | cpu._rg((n & 14) + 1)])

    def regs(kinds):
        if "a" in kinds:
            out.append(["ACC", cpu.acc])
        if "c" in kinds:
            out.append(["CY", cpu.cy])
        if "m" in kinds:
            out.append(["CM", cpu.cm])

    def cond():
        out.append(["jmp", npc] if npc != seq else ["nojmp", None])
    if opr == 0x0 and opa == 0:
        out.append(["nop", None])
    elif opr == 0x1:
        cond()
    elif opr == 0x2 and not opa & 1:
        pair(opa)                                               # FIM
    elif opr == 0x3:
        if opa & 1:
            out.append(["jmp", npc])                            # JIN
        else:
            pair(opa)                                           # FIN
    elif opr == 0x4:
        out.append(["jmp", npc])
    elif opr == 0x5:
        out.append(["call", npc])
    elif opr == 0x6:
        reg(opa)
    elif opr == 0x7:
        reg(opa)
        cond()
    elif opr in (0x8, 0x9):
        regs("ac")
    elif opr in (0xA, 0xD):
        regs("a")
    elif opr == 0xB:
        regs("a")
        reg(opa)
    elif opr == 0xC:
        regs("a")
        out.append(["ret", npc])
    elif opr == 0xE:
        if opa in (0x8, 0xB):
            regs("ac")
        elif opa in (0x9, 0xA) or opa >= 0xC:
            regs("a")
    elif opr == 0xF and opa in IN_F:
        regs(IN_F[opa])
    elif not (opr == 0x2 and opa & 1):
        # 4040 additions and anything else: what changed, read from the registers
        if cpu.acc != acc0:
            out.append(["ACC", cpu.acc])
        if cpu.cy != cy0:
            out.append(["CY", cpu.cy])
        if cpu.cm != cm0:
            out.append(["CM", cpu.cm])
        for i in range(16):
            if cpu._rg(i) != r0[i]:
                reg(i)
        if npc != seq:
            out.append(["jmp", npc])
    return out

def post(cpu, pre):
    """Reconstructs the bus contents per phase as in the MCS-4 manual: A1-A3 address
    (4004 to the ROMs), M1/M2 instruction (ROM to 4004), X2/X3 data for SRC and I/O.
    Per phase [value, direction, source, target]; direction o = 4004 drives, i = chip drives;
    None = no transfer on the bus."""
    pc, op, b2, acc0, ram0, c0 = pre[:6]
    opr, opa = op >> 4, op & 15

    def fetch(addr, byte):
        chip = "rom%d" % (addr >> 8)
        return [[addr & 15, "o", "cpu", "rom"], [(addr >> 4) & 15, "o", "cpu", "rom"],
                [addr >> 8, "o", "cpu", "rom"], [byte >> 4, "i", chip, "cpu"],
                [byte & 15, "i", chip, "cpu"], None, None, None]
    ph = fetch(pc, op)
    src = cpu.src
    ramc = "ram%d" % (((cpu.cm << 2) | (src >> 6)) & 3)
    romc = "rom%d" % (src >> 4)
    if opr == 0x2 and opa & 1:                                  # SRC to all RAMs and ROMs
        ph[6] = [src >> 4, "o", "cpu", "io"]
        ph[7] = [src & 15, "o", "cpu", "io"]
    elif opr == 0xE:
        if opa in (0x0, 0x1, 0x4, 0x5, 0x6, 0x7):              # WRM WMP WR0-WR3
            ph[6] = [acc0, "o", "cpu", ramc]
        elif opa == 0x2:                                        # WRR
            ph[6] = [acc0, "o", "cpu", romc]
        elif opa in (0x8, 0xB):                                 # SBM ADM
            ph[6] = [ram0, "i", ramc, "cpu"]
        elif opa == 0xA:                                        # RDR
            ph[6] = [cpu.acc, "i", romc, "cpu"]
        elif opa == 0x9 or opa >= 0xC:                          # RDM RD0-RD3
            ph[6] = [cpu.acc, "i", ramc, "cpu"]
    out = [{"c": c0, "pc": pc, "w": 1, "ph": ph}]
    if opr in TWO_WORD or (opr == 0x2 and not opa & 1):    # second instruction word
        a2 = (pc + 1) & 0xFFF
        out.append({"c": c0 + 1, "pc": pc, "w": 2, "ph": fetch(a2, b2)})
    elif opr == 0x3 and not opa & 1:                            # FIN: table value
        a2 = ((pc + 1) & 0xF00) | (cpu.r[0] << 4) | cpu.r[1]
        out.append({"c": c0 + 1, "pc": pc, "w": 2, "fin": 1, "ph": fetch(a2, cpu.rom[a2])})
    # the instruction executes in the X phases of its last cycle (for two-word ones the second)
    out[-1]["in"] = internal(cpu, pre, len(out) if not out[-1].get("fin") else 1)
    return out
