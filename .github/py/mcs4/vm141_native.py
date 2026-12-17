# MCS4-Twin - Busicom 141-PF: Busicom's pseudo code without the 4004 - the reference for the ESP32 port
# Version: P1V3R23 | Magic: MCS4TWIN-P1V3R23-20261217 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# The 282 bytes of pseudo code of 1971 (ROM 3, 305H-3FFH, and ROM 4, 428H-446H) run unchanged. What is
# new is the layer below: every primitive of page 1, 2 and 4 written as a native routine on the VM's
# state, the main loop as a key queue, the drum printer as a service that takes a finished line.
# Nothing waits for a drum sector; a key runs from its entry to END in one go.
#
# The VM state, as the 4004 keeps it and as this port keeps it:
#   ram/stat  the eight 4002 registers WORK, DIVD, RESULT, CONST, SUBTOT, TOTAL, MEMORY (and KEYBUF,
#             which here is the key queue): 16 BCD digits and 4 status characters each
#   P, Q      R5, R4: the key's parameter nibbles      CNT  R10R11
#   R13       quotient digit, rounding digit, shift-in digit
#   R14, R15  print symbols and the square root's digit position
#   C         the carry: the VM's condition flag (BBL 1 jumps on it; some routines take it in)
# R6-R9 are not state: the interpreter sets them before every pseudo instruction (FIM 3P 20H, FIM 4P 10H).
#
# Each routine follows its 4004 original step by step on these values - the arithmetic is the
# routine's, only the machine is new. tests/test_141pf.py runs the same keys on this VM and on the
# twin and compares the whole state before every pseudo instruction and every printed line.
from .board_141pf import KEYMAP, Line, DRUM, ROUNDING, DP_POSITIONS

WORK, DIVD, RESULT, CONST, SUBTOT, TOTAL, MEMORY = 1, 2, 3, 4, 5, 6, 7
P3, P4 = 3, 4


class Halt(Exception):
    pass


class NativeVM:
    """The 141-PF calculator: Busicom's pseudo code on native primitives."""

    def __init__(self, rom, dp=0, rounding="FL"):
        self.rom = bytes(rom)
        self.dig = [[0] * 16 for _ in range(8)]
        self.st = [[0] * 4 for _ in range(8)]
        self.R = [0] * 16                      # the persistent ones: 4, 5, 10, 11, 13, 14, 15
        self.C = 0
        self.dp = dp
        self.rounding = ROUNDING[rounding]
        self.paper = []                        # printed lines (board_141pf.Line)
        self.fetches = []                      # state before every pseudo instruction (for the comparison)
        self.record = False
        self.steps = 0
        # temporaries of one pseudo instruction
        self.acc = 0

    # ---- 4-bit helpers, exactly as the 4004 computes ----
    def _add(self, a, b):
        t = a + b + self.C
        self.C = t >> 4
        return t & 15

    def _sub(self, a, b):
        t = a + (b ^ 15) + (self.C ^ 1)
        self.C = t >> 4
        return t & 15

    def _daa(self, a):
        if a > 9 or self.C:
            t = a + 6
            if t > 15:
                self.C = 1
            return t & 15
        return a

    def _dac(self, a):
        t = a + 15
        self.C = t >> 4
        return t & 15

    def _iac(self, a):
        t = a + 1
        self.C = t >> 4
        return t & 15

    # ---- the routines of page 1 (and their callees in page 2) ----
    def copy(self, src, dst):
        """L10E: digits, sign and decimal places from register src to register dst."""
        self.dig[dst] = list(self.dig[src])
        self.st[dst][0], self.st[dst][1] = self.st[src][0], self.st[src][1]

    def clear(self, r, v=0):
        """L14A: every digit, sign and decimal places := v."""
        self.dig[r] = [v] * 16
        self.st[r][0] = self.st[r][1] = v

    def add_into(self, dst, src):
        """L121: dst := dst + src in BCD, carry in from C; then CLC."""
        for i in range(16):
            a = self._add(self.dig[src][i], self.dig[dst][i])
            self.dig[dst][i] = self._daa(a)
        self.C = 0

    def sub_into(self, dst, src):
        """L134: dst := dst - src by ten's complement; no underflow: R13 + 1; BBL 1."""
        self.C = 1
        for i in range(16):
            a = 10 if self.C else 9                     # TCS
            self.C = 0
            a = self._sub(a, self.dig[src][i])          # SBM (C = 0 before it, so the subtract is exact)
            self.C = 0                                  # CLC
            a = self._add(a, self.dig[dst][i])          # ADM
            self.dig[dst][i] = self._daa(a)
        if self.C:
            self.R[13] = (self.R[13] + 1) & 15
        return 1

    def shl(self, r):
        """L153: one digit up; R13 goes in at digit 0, digit 15 comes out into R13."""
        d = self.dig[r]
        out = d[15]
        self.dig[r] = [self.R[13]] + d[:15]
        self.R[13] = out

    def shr(self, r, top, insert):
        """KBUFPOP: digits top-1 ... 0 one down; 'insert' goes in at top-1; the old digit 0 into R13. CLC."""
        d = self.dig[r]
        cur = insert
        for i in range(top - 1, -1, -1):
            cur, d[i] = d[i], cur
        self.R[13] = cur
        self.C = 0

    def numempty(self, r, start):
        """NUMEMPTY: 15 + digit + C over digits start..15, then CMC; BBL 1: jumps if C was 0 and all were 0."""
        for i in range(start, 16):
            self._add(15, self.dig[r][i])
        self.C ^= 1
        return 1

    def l2f9(self):
        """R2 := decimal places of DIVD, R3 := decimal places of WORK."""
        return self.st[DIVD][1], self.st[WORK][1]

    def l2c2(self, acc, r3):
        """CNT := (acc - r3) with the borrow running on into R10."""
        r11 = self._sub(acc, r3)
        self.C ^= 1
        self.R[11] = r11
        self.R[10] = self._sub(self.R[10], 0)          # SUB 9 with R9 = 0
        self.C = 0

    # ---- printing: the drum printer as a service ----
    def _print(self, k):
        """PRN: entry at 1F9+ (k INC 15), page 2 picks the symbols, then the line goes to the printer."""
        v = (self.R[15] + k) & 15
        R = self.R
        if v == 0:                                      # overflow: a line of points
            self.clear(WORK, 10)
            self.dig[WORK][15] = 0
            R[14], R[15] = 15, 15
            R[10] = 0
            r10 = 0
        else:
            two = v >= 2 and (1 + ((17 - v) & 15) + self.C) >> 4      # LDM 1; ADD 15 carries for v = 2
            if v == 1:
                R[15] = 15
                r14 = R[5]
            elif two:
                old14 = R[14]
                R[15] = R[4]
                r14 = 7 if old14 & 1 else 15
            else:
                R[15] = (17 - v) & 15
                r14 = R[4]
            R[14] = r14
            R[10] = self.st[WORK][1]
            R[11] = self.st[WORK][1]
            r10 = R[10]
        red = self.st[WORK][0] & 1
        # L237: the highest digit to print
        r11 = R[11]
        while True:
            r11 = (r11 + 1) & 15
            if not any(self.dig[WORK][r11:]):
                break
            if r11 == 0:
                break
        # the 18 values shifted into the hammer chain (first pushed = stage 17 = column 15)
        pushes = []
        blank = R[15] == 13                             # symbols only
        if blank:
            r10 = 0
        r7, val = 0, (15 if blank else self.dig[WORK][0])
        while True:
            r7 = (r7 + 1) & 15
            if r7 == 0:
                break
            pushes.append(val)
            if r10 and r10 == r7:
                pushes.append(10)
            if r7 < r11 and not blank:
                val = self.dig[WORK][r7]
            else:
                val = 15
        if not r10:
            pushes.append(15)
        pushes.append(R[15])
        pushes.append(R[14])
        line = Line()
        for stage in range(18):
            value = pushes[17 - stage]
            col = 16 if stage == 0 else 17 if stage == 1 else (stage - 3 if 3 <= stage <= 17 else None)
            if col is not None and value < len(DRUM[col]):
                line.strike(col, value, bool(red))
        self.paper.append(line)
        self.R[13] = 0                                  # ISZ 13 ran from 2 through 14 sectors to 0
        self._feed_regs()

    def _feed_regs(self):
        """PAPERADV: CNT := 0CH, R14R15 := 0, four sectors later R11 has run to 0."""
        self.R[10], self.R[11] = 0, 0
        self.R[14], self.R[15] = 0, 0
        self.C = 0

    def _feed(self):
        self.paper.append(Line())
        self._feed_regs()

    # ---- one pseudo instruction ----
    def exec1(self, page, op):
        """Runs the routine of opcode op; returns 0 (next), 1 (branch on C) or 'x' (left the VM)."""
        R, C = self.R, self.C
        self.R[6], self.R[7], self.R[8], self.R[9] = 2, 0, 1, 0
        if page == P4:
            return self._exec4(op)
        if op in (0x01, 0x02, 0x03, 0x04):
            # 101: LD 5 · 102: IAC · 103: IAC · 104: ADD 6 (R6 = 2) - the entry point picks the target
            a = R[5] if op == 0x01 else 0
            steps = {0x01: 2, 0x02: 2, 0x03: 1, 0x04: 0}[op]
            for _ in range(steps):
                a = self._iac(a)
            dst = self._add(a, 2)
            self.copy(WORK, dst)
            return 0
        if 0x09 <= op <= 0x0E:
            self.copy(2 + (0x0E - op), WORK)
            return 0
        if op == 0x1E:
            dst = self._add(4, R[5])
            self.add_into(dst, WORK)
            return 0
        if op == 0x21:
            self.add_into(DIVD, WORK)
            return 0
        if op == 0x2C:
            rp = self._add(4, R[5])
            return self.sub_into(WORK, rp)
        if op == 0x31:
            rp = self._add(4, R[5])
            return self.sub_into(rp, WORK)
        if op == 0x34:
            return self.sub_into(DIVD, WORK)
        if 0x44 <= op <= 0x4A:
            self.clear(1 + (0x4A - op))
            return 0
        if 0x51 <= op <= 0x53:
            self.shl(1 + (0x53 - op))
            return 0
        if op == 0x5A:
            self.shr(RESULT, 14, R[13])
            return 0
        if 0x5D <= op <= 0x5F:
            self.shr(1 + (0x5F - op), 16, 0)
            return 0
        if 0x6C <= op <= 0x6E:
            f = self.st[1 + (0x6E - op)][2]
            self._dac(f)
            self.C ^= 1
            return 1
        if 0x73 <= op <= 0x77:
            self.C = self.st[1 + (0x77 - op)][2] & 1
            return 1
        if op == 0x7B:
            self.C = self.st[DIVD][2] >> 3
            return 1
        if 0x7F <= op <= 0x82:
            self.st[2 + (0x82 - op)][2] = 0
            return 0
        if op in (0x85, 0x86):
            self.st[{0x85: SUBTOT, 0x86: CONST}[op]][2] = 1
            return 0
        if op == 0x87:
            self.st[RESULT][2] = 1
            return 0
        if op == 0x8A:
            self.st[RESULT][2] = 8
            return 0
        if op == 0x8D:
            self.st[DIVD][2] = R[4]
            return 0
        if op == 0x90:
            self.st[DIVD][2] |= 8
            return 0
        if op == 0x97:
            rp = self._add(4, R[5])
            return self.numempty(rp, 14)
        if op == 0x9A:
            return self.numempty(WORK, 14)
        if op == 0x9E:
            R[13] = 0
            return self.numempty(DIVD, 14)
        if op == 0xA0:
            R[13] = 0
            return self.numempty(DIVD, 0)
        if op == 0xA2:
            return self.numempty(WORK, 0)
        if op == 0xA7:
            self.C ^= 1
            return 1
        if op == 0xA9:
            self._daa(R[13])
            return 1
        if op == 0xAC:
            R[13] = self._dac(R[13])
            self.C ^= 1
            return 1
        if op == 0xAE:
            R[13] = 0
            self.C ^= 1
            return 1
        if op == 0xB1:
            self._sub(7, R[5])
            return 1
        if op == 0xB4:
            self._add(12, R[4])
            return 1
        if op == 0xB7:
            c = R[5] & 1
            R[5] = (R[5] >> 1) | (self.C << 3)
            self.C = c ^ 1
            return 1
        if op == 0xBC:
            self.C = R[4] & 1
            return 1
        if op == 0xBF:
            rp = self._add(4, R[5])
            self.st[rp][1] = R[11]
            return 0
        if op == 0xC2:
            self.st[WORK][1] = R[11]
            return 0
        if op == 0xC6:
            R[11] = self.st[WORK][1]
            return 0
        if op == 0xCA:
            R[11] = (R[11] + 1) & 15
            if R[11] == 0:
                R[10] = (R[10] + 1) & 15
            return 0
        if op in (0xCE, 0xCF):
            self._sub(13 if op == 0xCE else 0, R[11])
            self.C ^= 1
            self._sub(0, R[10])
            return 1
        if op == 0xD4:
            rp = self._add(4, R[5])
            self.C = ((self.st[WORK][0] + self.st[rp][0] + self.C) & 15) & 1     # ADD 2; RAR
            return 1
        if op == 0xD7:
            R[13] = R[4]
            if not self.st[CONST][2]:
                self.st[CONST][2] = 8
                self.C = 0
                self.clear(WORK)
            R[11] = self.st[WORK][1]
            return 0
        if op == 0xD9:
            self.copy(TOTAL, WORK)
            self.clear(SUBTOT)
            self.clear(TOTAL)
            return 0
        if op == 0xDB:
            R[5] = 3
            self.C = 1
            return 1
        if op == 0xDD:
            r11 = R[11]
            self.l2c2(r11, 1)
            return 0
        if op == 0xDF:
            r2, r3 = self.l2f9()
            self.st[WORK][1] = self.st[WORK][3]
            self.l2c2(self.st[WORK][3], r3)
            return 0
        if op == 0xE1:
            r2, r3 = self.l2f9()
            a = self._sub(13, R[11])
            self.C = 0
            a = self._add(a, r2)
            R[10] = self.C
            self.C = 0
            self.l2c2(a, r3)
            return 0
        if op == 0xE3:
            r2, r3 = self.l2f9()
            a = self._add(r3, R[11])
            a = self._add(a, r2)
            R[11] = a
            R[10] = self.C
            self.C = 0
            return 0
        if op == 0xE5:
            t = self.st[WORK][0] + self.st[DIVD][0] + self.C
            self.C = 0
            self.st[RESULT][0] = (t & 15) & 1
            R[13] = 15
            return 0
        if op == 0xE7:
            self.st[WORK][0] ^= 15
            return 0
        if op == 0xE9:
            t = 11 + R[13] + self.C
            self.C = t >> 4
            if self.C:
                R[14] = (R[14] + 1) & 15
            for i in range(16):
                a = self._add(0, self.dig[WORK][i])
                self.dig[WORK][i] = self._daa(a)
            return 0
        if op == 0xEB:
            self._feed()
            return 0
        if op == 0xED:
            return "sqrt"
        if op in (0xEF, 0xF1, 0xF3):
            regs = {0xEF: (CONST, SUBTOT, TOTAL), 0xF1: (RESULT, CONST), 0xF3: (RESULT,)}[op]
            for r in regs:
                self.st[r][2] = 0
            R[10], R[11] = 0, 0
            return "x"
        if 0xF9 <= op <= 0xFF:
            self._print(0xFF - op)
            return 0
        raise Halt("opcode %02X at page 3" % op)

    def _exec4(self, op):
        R = self.R
        self.C = 0                                       # the page-4 interpreter clears before every call (CLB)
        if op == 0x51:
            self._print(1)
            return 0
        if op == 0x53:
            self.clear(RESULT)
            return 0
        if op == 0x55:
            self.clear(WORK)
            return 0
        if 0x57 <= op <= 0x59:
            self.shl(1 + (0x59 - op))
            return 0
        if op in (0x5B, 0xA9):
            self.copy(WORK, DIVD)
            return 0
        if op == 0xA7:
            self.copy(WORK, CONST)
            return 0
        if op == 0x5D:
            return self.sub_into(DIVD, WORK)
        if op == 0x5F:
            self.add_into(DIVD, WORK)
            return 0
        if op == 0x61:
            return self.numempty(WORK, 0)
        if op == 0x63:
            return self.numempty(WORK, 14)
        if op == 0x65:
            R[13] = 0
            R[11] = self.st[WORK][1]
            return 0
        if op == 0x6A:
            R[14], R[15] = 6, 13                         # FIM 7P 6DH
            r7 = R[11]                                   # LD 11; XCH 7
            r10 = R[10]
            R[10] = 0                                    # XCH 10 (acc was the old R7 = 0)
            c = r10 & 1                                  # RAR
            a = (r10 >> 1) | (self.C << 3)
            self.C = c
            a = R[11]                                    # LD 11
            c = a & 1                                    # RAR
            a = (a >> 1) | (self.C << 3)
            self.C = c
            a = self._add(a, R[14])                      # ADD 14
            R[11] = a                                    # XCH 11
            a = self.C                                   # TCC
            self.C = 0
            R[10], a = a, R[10]                          # XCH 10
            a = r7                                       # XCH 7 (R7 back to the acc)
            self.C = a & 1                               # RAR
            self.C ^= 1                                  # CMC
            return 1
        if op == 0x7A:
            self.C = 1
            for i in range(R[15], 16):
                a = self._add(0, self.dig[WORK][i])
                self.dig[WORK][i] = self._daa(a)
            return 0
        if op == 0x85:
            for i in range(R[15], 16):
                self.C ^= 1
                a = self._sub(self.dig[WORK][i], 0)
                if not self.C:
                    a = 9
                self.dig[WORK][i] = a
            self.C = 0
            return 0
        if op == 0x93:
            R[11] = (R[11] + 1) & 15
            if R[11] == 0:
                R[10] = (R[10] + 1) & 15
            self.C = 1
            return 1
        if op == 0x96:
            self.C = 1
            return 1
        if op == 0x98:
            R[15] = self._dac(R[15])
            return 1
        if op == 0x9C:
            self.shr(WORK, 16, 0)
            return 0
        if op == 0x9F:
            self.st[DIVD][2] = 0
            return "ret"
        raise Halt("opcode %02X at page 4" % op)

    # ---- the machine around it ----
    def state(self):
        """What the comparison looks at (KEYBUF is the key queue, not compared)."""
        return (tuple(tuple(self.dig[r]) for r in range(1, 8)), tuple(tuple(self.st[r][:3]) for r in range(1, 8)),
                self.R[4], self.R[5], self.R[10], self.R[11], self.R[13], self.R[14], self.R[15])

    def lamps(self):
        return {"memory": any(self.dig[MEMORY]), "overflow": bool(self.st[SUBTOT][2] & 1), "minus": bool(self.st[WORK][0] & 1)}

    def key(self, name):
        """One key, from the main loop through its pseudo program to END."""
        col, row = KEYMAP[name]
        scan = 0x81 + col * 4 + row
        code = self.rom[scan]
        q, p = code >> 4, code & 15
        ovf = self.st[SUBTOT][2] & 1
        if not (p >= 14 if ovf else p >= 1):
            return                                       # in overflow only C and CE are taken
        self.st[WORK][3] = self.dp
        self.st[WORK][2] = self.rounding
        self.R[4], self.R[5] = q, p
        self.R[13] = scan >> 4
        self.C = 0
        self._run(0x300 | self.rom[0xA0 + p])

    def _run(self, pc):
        page = P3
        for _ in range(100000):
            if self.record:
                self.fetches.append((pc,) + self.state())
            op = self.rom[pc]
            self.steps += 1
            r = self.exec1(page, op)
            if r == "x":
                return
            if r == "sqrt":
                page, pc = P4, 0x428
                continue
            if r == "ret":
                page, pc = P3, 0x340
                continue
            base = pc & 0xF00
            if r == 0:
                pc = base | ((pc + 1) & 0xFF)
            else:
                nxt = base | ((pc + 1) & 0xFF)
                if self.C:
                    pc = base | self.rom[nxt]
                else:
                    pc = base | ((nxt + 1) & 0xFF)
                if page == P3:
                    self.C = 0                           # TCC on the branch path of the interpreter
        raise Halt("no END after 100000 pseudo instructions")

    def type(self, text, dp=None, rounding=None):
        """Keys as in the twin: digits and . + - * / = % as such, others in brackets."""
        if dp is not None:
            self.dp = dp
        if rounding is not None:
            self.rounding = ROUNDING[rounding]
        start = len(self.paper)
        i = 0
        while i < len(text):
            ch = text[i]
            if ch == "[":
                j = text.index("]", i)
                self.key(text[i + 1:j])
                i = j + 1
            elif ch == " ":
                i += 1
            else:
                self.key(ch)
                i += 1
        return self.paper[start:]
