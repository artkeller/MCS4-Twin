# MCS4-Twin - CPU core 4004/4040 with ROM ports (4001) and RAM (4002)
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Source of the instruction definitions: MCS-4 Users Manual (Feb. 1973) and
# MCS-40 User's Manual (Nov. 1974). This core is the reference model;
# cpp/mcs4.hpp follows it instruction by instruction (see tests/).
#
# Timing model: machine cycles are counted (8 clock periods). At
# 740 kHz that is 10.8 us per cycle; one-word instructions take one,
# two-word instructions and FIN take two cycles.

CLOCK_HZ = 740000          # highest clock frequency per data sheet
CYCLES_PER_SECOND = CLOCK_HZ // 8


class MCS4:
    """4004 (model=4004) oder 4040 (model=4040) samt Speicher- und Portmodell."""

    def __init__(self, rom=b"", model=4004):
        if model not in (4004, 4040):
            raise ValueError("model must be 4004 or 4040")
        self.model = model
        self.nstack = 4 if model == 4004 else 8      # address registers incl. PC
        self.rom = bytearray(4096 if model == 4004 else 8192)
        self.rom_mask = len(self.rom) - 1
        self.load(rom)
        # peripheral hooks (set by the board)
        self.on_rom_write = None    # f(chip, value)
        self.on_rom_read = None     # f(chip) -> value
        self.on_ram_port = None     # f(bank, chip, value)
        self.on_wpm = None          # f(value)
        self.on_rpm = None          # f() -> value
        self.meter = None           # optional load meter (load.py), sees every instruction
        self.reset()

    def load(self, rom, origin=0):
        if origin + len(rom) > len(self.rom):
            raise ValueError("ROM image is larger than the address space")
        self.rom[origin:origin + len(rom)] = rom

    def reset(self):
        self.acc = 0
        self.cy = 0
        self.r = [0] * 16           # index registers, bank 0
        self.ralt = [0] * 8         # 4040: registers 0-7 of bank 1
        self.rb = 0                 # 4040: selected register bank
        self.addr = [0] * self.nstack
        self.sp = 0                 # points to the address register that is the PC
        self.src = 0                # last SRC address sent (8 bits)
        self.cm = 0                 # RAM bank selected by DCL (0-7)
        self.rombank = 0            # 4040: ROM-Bank (CM-ROM0/1)
        self.db_pending = 0
        self.db_delay = 0
        self.ram = bytearray(8 * 256)       # bank x (chip, register, character)
        self.stat = bytearray(8 * 16 * 4)   # bank x (chip, register) x 4 status
        self.ram_port = [0] * 32
        self.rom_port = [0] * 16
        self.test = 1               # level at the TEST pin (JCN tests for 0)
        self.ie = 0                 # 4040: interrupt enabled
        self.inta = 0               # 4040: interrupt being serviced
        self.irq = 0                # 4040: level of the INT line
        self.halted = 0
        self.src_save = 0
        self.rb_save = 0
        self.cycles = 0
        self.depth = 0              # diagnostics: current subroutine depth
        self.max_depth = 0

    # ---- helpers ------------------------------------------------------
    @property
    def pc(self):
        return self.addr[self.sp]

    def _cycle(self):
        self.cycles += 1
        if self.db_delay:
            self.db_delay -= 1
            if not self.db_delay:
                self.rombank = self.db_pending

    def _fetch(self):
        pc = self.addr[self.sp]
        b = self.rom[((self.rombank << 12) | pc) & self.rom_mask]
        self.addr[self.sp] = (pc + 1) & 0xFFF
        self._cycle()
        return b

    def _rg(self, n):
        if self.rb and n < 8:
            return self.ralt[n]
        return self.r[n]

    def _rs(self, n, v):
        if self.rb and n < 8:
            self.ralt[n] = v & 15
        else:
            self.r[n] = v & 15

    def _push(self, target):
        self.sp = (self.sp + 1) % self.nstack
        self.addr[self.sp] = target
        self.depth += 1
        if self.depth > self.max_depth:
            self.max_depth = self.depth

    def _pop(self):
        self.sp = (self.sp - 1) % self.nstack
        self.depth -= 1

    # ---- one instruction ------------------------------------------------
    def step(self):
        """Executes one instruction and returns the cycles used. The load meter (load.py), if
        attached, sees the address it was fetched from and the cycles it took."""
        m = self.meter
        if m is None:
            return self._exec()
        pc = self.addr[self.sp]
        n = self._exec()
        m.account(pc, n, self.cycles)
        return n

    def _exec(self):
        start = self.cycles
        if self.model == 4040 and self.irq and self.ie and not self.inta:
            self.halted = 0
            self.inta = 1
            self.src_save = self.src
            self.rb_save = self.rb
            self._push(0x003)
            self._cycle()
            return self.cycles - start
        if self.halted:
            self._cycle()
            return 1
        op = self._fetch()
        opr = op >> 4
        opa = op & 15
        if opr == 0x0:
            if opa and self.model == 4040:
                self._ext4040(opa)
        elif opr == 0x1:                                    # JCN
            a = self._fetch()
            c = ((opa & 4) and self.acc == 0) or ((opa & 2) and self.cy) \
                or ((opa & 1) and self.test == 0)
            if opa & 8:
                c = not c
            if c:
                self.addr[self.sp] = (self.addr[self.sp] & 0xF00) | a
        elif opr == 0x2:
            if opa & 1:                                     # SRC
                self.src = (self._rg(opa & 14) << 4) | self._rg(opa)
            else:                                           # FIM
                d = self._fetch()
                self._rs(opa, d >> 4)
                self._rs(opa + 1, d & 15)
        elif opr == 0x3:
            p = opa & 14
            if opa & 1:                                     # JIN
                self.addr[self.sp] = (self.addr[self.sp] & 0xF00) \
                    | (self._rg(p) << 4) | self._rg(p + 1)
            else:                                           # FIN
                a = (self.addr[self.sp] & 0xF00) | (self._rg(0) << 4) | self._rg(1)
                d = self.rom[((self.rombank << 12) | a) & self.rom_mask]
                self._rs(p, d >> 4)
                self._rs(p + 1, d & 15)
                self._cycle()
        elif opr == 0x4:                                    # JUN
            a = self._fetch()
            self.addr[self.sp] = (opa << 8) | a
        elif opr == 0x5:                                    # JMS
            a = self._fetch()
            self._push((opa << 8) | a)
        elif opr == 0x6:                                    # INC
            self._rs(opa, self._rg(opa) + 1)
        elif opr == 0x7:                                    # ISZ
            a = self._fetch()
            v = (self._rg(opa) + 1) & 15
            self._rs(opa, v)
            if v:
                self.addr[self.sp] = (self.addr[self.sp] & 0xF00) | a
        elif opr == 0x8:                                    # ADD
            t = self.acc + self._rg(opa) + self.cy
            self.acc = t & 15
            self.cy = t >> 4
        elif opr == 0x9:                                    # SUB
            t = self.acc + (self._rg(opa) ^ 15) + (self.cy ^ 1)
            self.acc = t & 15
            self.cy = t >> 4
        elif opr == 0xA:                                    # LD
            self.acc = self._rg(opa)
        elif opr == 0xB:                                    # XCH
            t = self._rg(opa)
            self._rs(opa, self.acc)
            self.acc = t
        elif opr == 0xC:                                    # BBL
            self._pop()
            self.acc = opa
        elif opr == 0xD:                                    # LDM
            self.acc = opa
        elif opr == 0xE:
            self._io(opa)
        else:
            self._accgroup(opa)
        return self.cycles - start

    def _io(self, opa):
        mi = (self.cm << 8) | self.src
        si = ((self.cm << 4) | (self.src >> 4)) << 2
        if opa == 0x0:                                      # WRM
            self.ram[mi] = self.acc
        elif opa == 0x1:                                    # WMP
            chip = self.src >> 6
            self.ram_port[(self.cm << 2) | chip] = self.acc
            if self.on_ram_port:
                self.on_ram_port(self.cm, chip, self.acc)
        elif opa == 0x2:                                    # WRR
            chip = self.src >> 4
            self.rom_port[chip] = self.acc
            if self.on_rom_write:
                self.on_rom_write(chip, self.acc)
        elif opa == 0x3:                                    # WPM
            if self.on_wpm:
                self.on_wpm(self.acc)
        elif opa <= 0x7:                                    # WR0-WR3
            self.stat[si + (opa & 3)] = self.acc
        elif opa == 0x8:                                    # SBM
            t = self.acc + (self.ram[mi] ^ 15) + (self.cy ^ 1)
            self.acc = t & 15
            self.cy = t >> 4
        elif opa == 0x9:                                    # RDM
            self.acc = self.ram[mi]
        elif opa == 0xA:                                    # RDR
            chip = self.src >> 4
            v = self.on_rom_read(chip) if self.on_rom_read else self.rom_port[chip]
            self.acc = v & 15
        elif opa == 0xB:                                    # ADM
            t = self.acc + self.ram[mi] + self.cy
            self.acc = t & 15
            self.cy = t >> 4
        else:                                               # RD0-RD3
            self.acc = self.stat[si + (opa & 3)]

    def _accgroup(self, opa):
        if opa == 0x0:                                      # CLB
            self.acc = 0
            self.cy = 0
        elif opa == 0x1:                                    # CLC
            self.cy = 0
        elif opa == 0x2:                                    # IAC
            t = self.acc + 1
            self.acc = t & 15
            self.cy = t >> 4
        elif opa == 0x3:                                    # CMC
            self.cy ^= 1
        elif opa == 0x4:                                    # CMA
            self.acc ^= 15
        elif opa == 0x5:                                    # RAL
            t = (self.acc << 1) | self.cy
            self.acc = t & 15
            self.cy = t >> 4
        elif opa == 0x6:                                    # RAR
            c = self.acc & 1
            self.acc = (self.acc >> 1) | (self.cy << 3)
            self.cy = c
        elif opa == 0x7:                                    # TCC
            self.acc = self.cy
            self.cy = 0
        elif opa == 0x8:                                    # DAC
            t = self.acc + 15
            self.acc = t & 15
            self.cy = t >> 4
        elif opa == 0x9:                                    # TCS
            self.acc = 10 if self.cy else 9
            self.cy = 0
        elif opa == 0xA:                                    # STC
            self.cy = 1
        elif opa == 0xB:                                    # DAA
            if self.acc > 9 or self.cy:
                t = self.acc + 6
                self.acc = t & 15
                if t > 15:
                    self.cy = 1
        elif opa == 0xC:                                    # KBP
            self.acc = {0: 0, 1: 1, 2: 2, 4: 3, 8: 4}.get(self.acc, 15)
        elif opa == 0xD:                                    # DCL
            self.cm = self.acc & 7
        # 0xE, 0xF: unassigned, act as NOP

    def _ext4040(self, opa):
        if opa == 0x1:                                      # HLT
            self.halted = 1
        elif opa == 0x2:                                    # BBS
            self._pop()
            self.src = self.src_save
            self.rb = self.rb_save
            self.inta = 0
        elif opa == 0x3:                                    # LCR
            self.acc = (self.rombank << 3) | self.cm
        elif opa == 0x4:                                    # OR4
            self.acc |= self._rg(4)
        elif opa == 0x5:                                    # OR5
            self.acc |= self._rg(5)
        elif opa == 0x6:                                    # AN6
            self.acc &= self._rg(6)
        elif opa == 0x7:                                    # AN7
            self.acc &= self._rg(7)
        elif opa in (0x8, 0x9):                             # DB0, DB1
            # Takes effect in the third cycle after the instruction: a following
            # two-word jump is still read from the old bank.
            self.db_pending = opa & 1
            self.db_delay = 2
        elif opa == 0xA:                                    # SB0
            self.rb = 0
        elif opa == 0xB:                                    # SB1
            self.rb = 1
        elif opa == 0xC:                                    # EIN
            self.ie = 1
        elif opa == 0xD:                                    # DIN
            self.ie = 0
        elif opa == 0xE:                                    # RPM
            self.acc = (self.on_rpm() if self.on_rpm else 0) & 15

    def run_cycles(self, n):
        """Runs at least n machine cycles (instructions are never split)."""
        end = self.cycles + n
        while self.cycles < end:
            self.step()

    # ---- state snapshot for the twin comparison -----------------------
    def fingerprint(self):
        h = 0x811C9DC5
        for buf in (self.ram, self.stat):
            for b in buf:
                h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
        return h

    def dump(self):
        regs = "".join("%X" % v for v in self.r)
        alt = "".join("%X" % v for v in self.ralt)
        stack = ",".join("%03X" % v for v in self.addr)
        return ("model=%d acc=%X cy=%d r=%s ralt=%s rb=%d sp=%d addr=%s src=%02X "
                "cm=%d rombank=%d cycles=%d mem=%08X"
                % (self.model, self.acc, self.cy, regs, alt, self.rb, self.sp, stack,
                   self.src, self.cm, self.rombank, self.cycles, self.fingerprint()))
