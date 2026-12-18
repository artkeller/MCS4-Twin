// MCS4-Twin - Busicom 141-PF as a native VM: Busicom's pseudo code of 1971 without the 4004 (ESP32 and PC)
// Version: P1V3R33 | Magic: MCS4TWIN-P1V3R33-20261218 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The 282 bytes of pseudo code (ROM 3 305H-3FFH, ROM 4 428H-446H) run unchanged, read from the same ROM
// image as the 4004 board. New is the layer below: every primitive as a native routine on the VM's state
// (follows py/mcs4/vm141_native.py line by line), keys from a queue, the printer as a service that takes
// a finished line. A key runs from its entry to END in one go - microseconds instead of drum sectors.
// tests/test_141pf.py proves the Python VM identical to the 4004 before every pseudo instruction;
// tests/test_twins.py compares this C++ VM with the 4004 board line by line.
#pragma once
#include <string.h>

#include "busicom141_board.hpp"

namespace mcs4 {

class Busicom141VM {
   public:
    static const uint8_t PAPER = 64;
    enum { WORK = 1, DIVD = 2, RESULT = 3, CONST = 4, SUBTOT = 5, TOTAL = 6, MEMORY = 7 };
    const uint8_t* rom;
    uint8_t dig[8][16], st[8][4];
    uint8_t R[16];          // persistent: R4 Q, R5 P, R10R11 CNT, R13, R14, R15
    uint8_t C;              // the VM's condition flag (the 4004 carry)
    uint8_t dp, rounding;   // switches: dp 0-6, 8; rounding 0 FL, 1 5/4, 8 IN
    uint8_t lamps;          // bit0 memory, bit1 overflow, bit2 minus
    P141Line paper[PAPER];
    uint32_t lines, steps;

    explicit Busicom141VM(const uint8_t* r) : rom(r) { powerOn(); }
    void powerOn() {
        memset(dig, 0, sizeof dig);
        memset(st, 0, sizeof st);
        memset(R, 0, sizeof R);
        C = 0;
        dp = rounding = lamps = 0;
        for (uint8_t i = 0; i < PAPER; i++) paper[i].clear();
        lines = steps = 0;
    }
    const P141Line& paperLine(uint32_t i) const { return paper[i % PAPER]; }
    bool setDp(uint8_t n) {
        if (n > 6 && n != 8) return false;
        dp = n;
        return true;
    }
    bool setRounding(const char* name) {
        if (!strcmp(name, "FL")) rounding = 0;
        else if (!strcmp(name, "5/4") || !strcmp(name, "RO")) rounding = 1;
        else if (!strcmp(name, "IN") || !strcmp(name, "TR")) rounding = 8;
        else return false;
        return true;
    }

   private:
    // ---- 4-bit steps as the 4004 computes them ----
    uint8_t add4(uint8_t a, uint8_t b) {
        uint8_t t = (uint8_t)(a + b + C);
        C = t >> 4;
        return t & 15;
    }
    uint8_t sub4(uint8_t a, uint8_t b) {
        uint8_t t = (uint8_t)(a + (b ^ 15) + (C ^ 1));
        C = t >> 4;
        return t & 15;
    }
    uint8_t daa(uint8_t a) {
        if (a > 9 || C) {
            uint8_t t = (uint8_t)(a + 6);
            if (t > 15) C = 1;
            return t & 15;
        }
        return a;
    }
    uint8_t dac(uint8_t a) {
        uint8_t t = (uint8_t)(a + 15);
        C = t >> 4;
        return t & 15;
    }
    uint8_t iac(uint8_t a) {
        uint8_t t = (uint8_t)(a + 1);
        C = t >> 4;
        return t & 15;
    }
    // ---- the primitives (routines of page 1 and 2) ----
    void copy(uint8_t src, uint8_t dst) {
        memcpy(dig[dst], dig[src], 16);
        st[dst][0] = st[src][0];
        st[dst][1] = st[src][1];
    }
    void clear(uint8_t r, uint8_t v = 0) {
        memset(dig[r], v, 16);
        st[r][0] = st[r][1] = v;
    }
    void addInto(uint8_t dst, uint8_t src) {
        for (int i = 0; i < 16; i++) dig[dst][i] = daa(add4(dig[src][i], dig[dst][i]));
        C = 0;
    }
    int subInto(uint8_t dst, uint8_t src) {
        C = 1;
        for (int i = 0; i < 16; i++) {
            uint8_t a = C ? 10 : 9;
            C = 0;
            a = sub4(a, dig[src][i]);
            C = 0;
            a = add4(a, dig[dst][i]);
            dig[dst][i] = daa(a);
        }
        if (C) R[13] = (R[13] + 1) & 15;
        return 1;
    }
    void shl(uint8_t r) {
        uint8_t out = dig[r][15];
        memmove(dig[r] + 1, dig[r], 15);
        dig[r][0] = R[13];
        R[13] = out;
    }
    void shr(uint8_t r, int top, uint8_t insert) {
        uint8_t cur = insert;
        for (int i = top - 1; i >= 0; i--) {
            uint8_t d = dig[r][i];
            dig[r][i] = cur;
            cur = d;
        }
        R[13] = cur;
        C = 0;
    }
    int numempty(uint8_t r, int start) {
        for (int i = start; i < 16; i++) add4(15, dig[r][i]);
        C ^= 1;
        return 1;
    }
    void l2c2(uint8_t acc, uint8_t r3) {
        uint8_t r11 = sub4(acc, r3);
        C ^= 1;
        R[11] = r11;
        R[10] = sub4(R[10], 0);
        C = 0;
    }
    bool any(uint8_t r, int from) const {
        for (int i = from; i < 16; i++)
            if (dig[r][i]) return true;
        return false;
    }
    // ---- the printer as a service: a finished line ----
    void feedRegs() {
        R[10] = R[11] = R[14] = R[15] = 0;
        C = 0;
    }
    void putLine(const P141Line& l) {
        paper[lines % PAPER] = l;
        lines++;
    }
    void print(uint8_t k) {
        uint8_t v = (uint8_t)((R[15] + k) & 15), r10;
        if (v == 0) {                                     // overflow: a line of points
            clear(WORK, 10);
            dig[WORK][15] = 0;
            R[14] = R[15] = 15;
            R[10] = 0;
            r10 = 0;
        } else {
            bool two = v >= 2 && ((1 + ((17 - v) & 15) + C) >> 4);
            uint8_t r14;
            if (v == 1) {
                R[15] = 15;
                r14 = R[5];
            } else if (two) {
                uint8_t old14 = R[14];
                R[15] = R[4];
                r14 = (old14 & 1) ? 7 : 15;
            } else {
                R[15] = (uint8_t)((17 - v) & 15);
                r14 = R[4];
            }
            R[14] = r14;
            R[10] = R[11] = st[WORK][1];
            r10 = R[10];
        }
        bool red = st[WORK][0] & 1;
        uint8_t r11 = R[11];
        for (;;) {
            r11 = (r11 + 1) & 15;
            if (!any(WORK, r11) || r11 == 0) break;
        }
        uint8_t push[18];
        int n = 0;
        bool blank = R[15] == 13;
        if (blank) r10 = 0;
        uint8_t r7 = 0, val = blank ? 15 : dig[WORK][0];
        for (;;) {
            r7 = (r7 + 1) & 15;
            if (!r7) break;
            push[n++] = val;
            if (r10 && r10 == r7) push[n++] = 10;
            val = (r7 < r11 && !blank) ? dig[WORK][r7] : 15;
        }
        if (!r10) push[n++] = 15;
        push[n++] = R[15];
        push[n++] = R[14];
        P141Line l;
        l.clear();
        for (int stage = 0; stage < 18; stage++) {
            uint8_t value = push[17 - stage];
            int col = stage == 0 ? 16 : stage == 1 ? 17 : (stage >= 3 ? stage - 3 : -1);
            if (col < 0 || value >= P141_SECTORS) continue;
            if (col < 15 || col >= 16) {
                l.cell[col] = (uint8_t)(value + 1);
                if (red) l.red |= 1u << col;
            }
        }
        putLine(l);
        R[13] = 0;
        feedRegs();
    }
    void feed() {
        P141Line l;
        l.clear();
        putLine(l);
        feedRegs();
    }
    // ---- one pseudo instruction: 0 next, 1 branch on C, 2 left the VM, 3 into ROM 4, 4 back from ROM 4 ----
    int exec3(uint8_t op) {
        switch (op) {
            case 0x01: case 0x02: case 0x03: case 0x04: {
                uint8_t a = op == 0x01 ? R[5] : 0;
                int n = op <= 0x02 ? 2 : op == 0x03 ? 1 : 0;
                for (int i = 0; i < n; i++) a = iac(a);
                copy(WORK, add4(a, 2));
                return 0;
            }
            case 0x09: case 0x0A: case 0x0B: case 0x0C: case 0x0D: case 0x0E:
                copy((uint8_t)(2 + (0x0E - op)), WORK);
                return 0;
            case 0x1E: { uint8_t d = add4(4, R[5]); addInto(d, WORK); return 0; }
            case 0x21: addInto(DIVD, WORK); return 0;
            case 0x2C: { uint8_t rp = add4(4, R[5]); return subInto(WORK, rp); }
            case 0x31: { uint8_t rp = add4(4, R[5]); return subInto(rp, WORK); }
            case 0x34: return subInto(DIVD, WORK);
            case 0x44: case 0x45: case 0x46: case 0x47: case 0x48: case 0x49: case 0x4A:
                clear((uint8_t)(1 + (0x4A - op)));
                return 0;
            case 0x51: case 0x52: case 0x53: shl((uint8_t)(1 + (0x53 - op))); return 0;
            case 0x5A: shr(RESULT, 14, R[13]); return 0;
            case 0x5D: case 0x5E: case 0x5F: shr((uint8_t)(1 + (0x5F - op)), 16, 0); return 0;
            case 0x6C: case 0x6D: case 0x6E: dac(st[1 + (0x6E - op)][2]); C ^= 1; return 1;
            case 0x73: case 0x74: case 0x75: case 0x76: case 0x77: C = st[1 + (0x77 - op)][2] & 1; return 1;
            case 0x7B: C = st[DIVD][2] >> 3; return 1;
            case 0x7F: case 0x80: case 0x81: case 0x82: st[2 + (0x82 - op)][2] = 0; return 0;
            case 0x85: st[SUBTOT][2] = 1; return 0;
            case 0x86: st[CONST][2] = 1; return 0;
            case 0x87: st[RESULT][2] = 1; return 0;
            case 0x8A: st[RESULT][2] = 8; return 0;
            case 0x8D: st[DIVD][2] = R[4]; return 0;
            case 0x90: st[DIVD][2] |= 8; return 0;
            case 0x97: { uint8_t rp = add4(4, R[5]); return numempty(rp, 14); }
            case 0x9A: return numempty(WORK, 14);
            case 0x9E: R[13] = 0; return numempty(DIVD, 14);
            case 0xA0: R[13] = 0; return numempty(DIVD, 0);
            case 0xA2: return numempty(WORK, 0);
            case 0xA7: C ^= 1; return 1;
            case 0xA9: daa(R[13]); return 1;
            case 0xAC: R[13] = dac(R[13]); C ^= 1; return 1;
            case 0xAE: R[13] = 0; C ^= 1; return 1;
            case 0xB1: sub4(7, R[5]); return 1;
            case 0xB4: add4(12, R[4]); return 1;
            case 0xB7: { uint8_t c = R[5] & 1; R[5] = (uint8_t)((R[5] >> 1) | (C << 3)); C = c ^ 1; return 1; }
            case 0xBC: C = R[4] & 1; return 1;
            case 0xBF: { uint8_t rp = add4(4, R[5]); st[rp][1] = R[11]; return 0; }
            case 0xC2: st[WORK][1] = R[11]; return 0;
            case 0xC6: R[11] = st[WORK][1]; return 0;
            case 0xCA: R[11] = (R[11] + 1) & 15; if (!R[11]) R[10] = (R[10] + 1) & 15; return 0;
            case 0xCE: case 0xCF: sub4(op == 0xCE ? 13 : 0, R[11]); C ^= 1; sub4(0, R[10]); return 1;
            case 0xD4: { uint8_t rp = add4(4, R[5]); C = ((st[WORK][0] + st[rp][0] + C) & 15) & 1; return 1; }
            case 0xD7:
                R[13] = R[4];
                if (!st[CONST][2]) { st[CONST][2] = 8; C = 0; clear(WORK); }
                R[11] = st[WORK][1];
                return 0;
            case 0xD9: copy(TOTAL, WORK); clear(SUBTOT); clear(TOTAL); return 0;
            case 0xDB: R[5] = 3; C = 1; return 1;
            case 0xDD: l2c2(R[11], 1); return 0;
            case 0xDF: { uint8_t r3 = st[WORK][1]; st[WORK][1] = st[WORK][3]; l2c2(st[WORK][3], r3); return 0; }
            case 0xE1: {
                uint8_t r2 = st[DIVD][1], r3 = st[WORK][1];
                uint8_t a = sub4(13, R[11]);
                C = 0;
                a = add4(a, r2);
                R[10] = C;
                C = 0;
                l2c2(a, r3);
                return 0;
            }
            case 0xE3: {
                uint8_t r2 = st[DIVD][1], r3 = st[WORK][1];
                uint8_t a = add4(r3, R[11]);
                a = add4(a, r2);
                R[11] = a;
                R[10] = C;
                C = 0;
                return 0;
            }
            case 0xE5: {
                uint8_t t = (uint8_t)(st[WORK][0] + st[DIVD][0] + C);
                C = 0;
                st[RESULT][0] = (t & 15) & 1;
                R[13] = 15;
                return 0;
            }
            case 0xE7: st[WORK][0] ^= 15; return 0;
            case 0xE9: {
                uint8_t t = (uint8_t)(11 + R[13] + C);
                C = t >> 4;
                if (C) R[14] = (R[14] + 1) & 15;
                for (int i = 0; i < 16; i++) dig[WORK][i] = daa(add4(0, dig[WORK][i]));
                return 0;
            }
            case 0xEB: feed(); return 0;
            case 0xED: return 3;
            case 0xEF: st[CONST][2] = st[SUBTOT][2] = st[TOTAL][2] = 0; R[10] = R[11] = 0; return 2;
            case 0xF1: st[RESULT][2] = st[CONST][2] = 0; R[10] = R[11] = 0; return 2;
            case 0xF3: st[RESULT][2] = 0; R[10] = R[11] = 0; return 2;
            case 0xF9: case 0xFA: case 0xFB: case 0xFC: case 0xFD: case 0xFE: case 0xFF:
                print((uint8_t)(0xFF - op));
                return 0;
        }
        return -1;
    }
    int exec4(uint8_t op) {
        C = 0;                                            // the page-4 interpreter: CLB before every call
        switch (op) {
            case 0x51: print(1); return 0;
            case 0x53: clear(RESULT); return 0;
            case 0x55: clear(WORK); return 0;
            case 0x57: case 0x58: case 0x59: shl((uint8_t)(1 + (0x59 - op))); return 0;
            case 0x5B: case 0xA9: copy(WORK, DIVD); return 0;
            case 0xA7: copy(WORK, CONST); return 0;
            case 0x5D: return subInto(DIVD, WORK);
            case 0x5F: addInto(DIVD, WORK); return 0;
            case 0x61: return numempty(WORK, 0);
            case 0x63: return numempty(WORK, 14);
            case 0x65: R[13] = 0; R[11] = st[WORK][1]; return 0;
            case 0x6A: {
                R[14] = 6; R[15] = 13;
                uint8_t r7 = R[11], r10 = R[10];
                R[10] = 0;
                uint8_t c = r10 & 1, a;
                C = c;
                a = R[11];
                c = a & 1;
                a = (uint8_t)((a >> 1) | (C << 3));
                C = c;
                a = add4(a, R[14]);
                R[11] = a;
                a = C;
                C = 0;
                R[10] = a;
                C = (uint8_t)((r7 & 1) ^ 1);
                return 1;
            }
            case 0x7A:
                C = 1;
                for (int i = R[15]; i < 16; i++) dig[WORK][i] = daa(add4(0, dig[WORK][i]));
                return 0;
            case 0x85:
                for (int i = R[15]; i < 16; i++) {
                    C ^= 1;
                    uint8_t a = sub4(dig[WORK][i], 0);
                    if (!C) a = 9;
                    dig[WORK][i] = a;
                }
                C = 0;
                return 0;
            case 0x93: R[11] = (R[11] + 1) & 15; if (!R[11]) R[10] = (R[10] + 1) & 15; C = 1; return 1;
            case 0x96: C = 1; return 1;
            case 0x98: R[15] = dac(R[15]); return 1;
            case 0x9C: shr(WORK, 16, 0); return 0;
            case 0x9F: st[DIVD][2] = 0; return 4;
        }
        return -1;
    }

   public:
    // the paper feed button: one empty line
    void feedLine() { feed(); }
    // the lamps as the main loop writes them after every key
    void updateLamps() {
        lamps = (uint8_t)((any(MEMORY, 0) ? 1 : 0) | ((st[SUBTOT][2] & 1) << 1) | ((st[WORK][0] & 1) << 2));
    }
    // one key from the main loop through its pseudo program to END; false: unknown or not taken
    bool key(int k) {
        if (k < 0 || k >= P141_NKEYS) return false;
        uint8_t scan = (uint8_t)(0x81 + P141_KEYS[k].col * 4 + P141_KEYS[k].row);
        uint8_t code = rom[scan], q = code >> 4, p = code & 15;
        bool ovf = st[SUBTOT][2] & 1;
        if (!(ovf ? p >= 14 : p >= 1)) { updateLamps(); return false; }   // in overflow only C and CE
        st[WORK][3] = dp;
        st[WORK][2] = rounding;
        R[4] = q;
        R[5] = p;
        R[13] = scan >> 4;
        C = 0;
        uint16_t pc = (uint16_t)(0x300 | rom[0xA0 + p]);
        bool page4 = false;
        for (uint32_t guard = 0; guard < 100000; guard++) {
            steps++;
            int r = page4 ? exec4(rom[pc]) : exec3(rom[pc]);
            uint16_t base = pc & 0xF00;
            if (r == 2 || r < 0) break;
            if (r == 3) { page4 = true; pc = 0x428; continue; }
            if (r == 4) { page4 = false; pc = 0x340; continue; }
            uint16_t nxt = (uint16_t)(base | ((pc + 1) & 0xFF));
            if (r == 0) {
                pc = nxt;
            } else {
                pc = C ? (uint16_t)(base | rom[nxt]) : (uint16_t)(base | ((nxt + 1) & 0xFF));
                if (!page4) C = 0;
            }
        }
        updateLamps();
        return true;
    }
    bool type(const char* s) {
        while (*s) {
            char name[12];
            if (*s == ' ') { s++; continue; }
            if (*s == '[') {
                const char* e = strchr(s, ']');
                if (!e || e - s - 1 >= (int)sizeof name) return false;
                memcpy(name, s + 1, (size_t)(e - s - 1));
                name[e - s - 1] = 0;
                s = e + 1;
            } else {
                name[0] = *s++;
                name[1] = 0;
            }
            int k = p141_key(name);
            if (k < 0) return false;
            key(k);
        }
        return true;
    }
};

}  // namespace mcs4
