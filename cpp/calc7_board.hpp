// MCS4-Twin - board CALC7: 4004 + 7x4001 + 2x4002 + 4003, 9 multiplexed seven-segment digits, 20 keys
// Version: P1V1R14 | Magic: MCS4TWIN-P1V1R14-20261207 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Follows py/mcs4/board_calc7.py.
//   ROM 0 port: CP, DATA, EN of the 4003 (EN = display on)
//   ROM 1 port: key rows 0-3            ROM 2 port: segments e, f, g, point
//   RAM 0 port: segments a, b, c, d     4003 Q0-Q8: digits, Q0-Q4 also key columns
#pragma once
#include <ctype.h>
#include "mcs4.hpp"

namespace mcs4 {

static const char CALC7_KEYS[] = "0123456789+-*/=C.E";   // position = key code, E = CE
static const int CALC7_POSITIONS = 9;
static const uint32_t CALC7_HOLD_CYCLES = 4000;
static const uint32_t CALC7_IDLE_DIGIT = 4000;
static const uint32_t CALC7_IDLE_OPER = 40000;
static const int64_t CALC7_GLOW_CYCLES = 1000;

class Calc7Board : public Bus {
public:
    Cpu cpu;
    uint16_t sr;            // 4003: ten stages
    uint8_t cp, en;         // clock, display on
    uint8_t segLo, segHi;   // segments a-d (RAM 0), e-g and point (ROM 2)
    uint8_t pattern[CALC7_POSITIONS];   // pattern shown last per digit
    int64_t lastOn[CALC7_POSITIONS];    // cycle in which the digit was last lit
    uint32_t keys;
    uint32_t reads, hits, strobes;

    Calc7Board(const uint8_t* rom, uint16_t romSize, uint16_t model = 4004)
        : cpu(rom, romSize, this, model), sr(0), cp(0), en(0), segLo(0), segHi(0), keys(0),
          reads(0), hits(0), strobes(0), lit_(0) {
        for (int i = 0; i < CALC7_POSITIONS; i++) {
            pattern[i] = 0;
            lastOn[i] = -1000000000LL;
        }
    }

    void romWrite(uint8_t chip, uint8_t v) override {
        if (chip == 0) {
            uint8_t c = v & 1;
            if (c && !cp) sr = (uint16_t)(((sr << 1) | ((v >> 1) & 1)) & 0x3FF);
            cp = c;
            en = (v >> 2) & 1;
            update();
        } else if (chip == 2) {
            segHi = v & 15;
            update();
        }
    }
    void ramPort(uint8_t bank, uint8_t chip, uint8_t v) override {
        if (bank == 0 && chip == 0) {
            segLo = v & 15;
            update();
        }
    }
    uint8_t romRead(uint8_t chip) override {
        if (chip != 1 || !colMask()) return 0;
        uint8_t rows = rowsNow();
        reads++;
        if (rows) hits++;
        return rows;
    }

    static int keyIndex(char ch) {
        ch = (char)toupper((unsigned char)ch);
        if (ch == ',') ch = '.';
        const char* p = strchr(CALC7_KEYS, ch);
        return (p && ch) ? (int)(p - CALC7_KEYS) : -1;
    }
    bool keyDown(char ch) {
        int k = keyIndex(ch);
        if (k < 0) return false;
        keys |= (uint32_t)1 << k;
        return true;
    }
    void keyUp(char ch) {
        int k = keyIndex(ch);
        if (k >= 0) keys &= ~((uint32_t)1 << k);
    }
    void press(char ch) {
        if (!keyDown(ch)) return;
        cpu.runCycles(CALC7_HOLD_CYCLES);
        keyUp(ch);
        bool digit = (ch >= '0' && ch <= '9') || ch == '.' || ch == ',';
        cpu.runCycles(digit ? CALC7_IDLE_DIGIT : CALC7_IDLE_OPER);
    }
    void type(const char* text) {
        for (; *text; text++)
            if (*text != ' ') press(*text);
    }

    // Display from left (sign digit) to right, point after its digit.
    // out needs at least 19 bytes.
    void display(char* out) const {
        int n = 0;
        for (int i = CALC7_POSITIONS - 1; i >= 0; i--) {
            if ((int64_t)cpu.cycles - lastOn[i] > CALC7_GLOW_CYCLES) {
                out[n++] = ' ';
                continue;
            }
            out[n++] = segChar(pattern[i] & 0x7F);
            if (pattern[i] & 0x80) out[n++] = '.';
        }
        out[n] = 0;
    }

private:
    uint16_t lit_;

    static char segChar(uint8_t p) {
        static const uint8_t pat[] = {0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F,
                                      0x00, 0x40, 0x79, 0x50, 0x5C};
        static const char chr[] = "0123456789 -Ero";
        for (int i = 0; i < 15; i++)
            if (pat[i] == p) return chr[i];
        return '?';
    }
    uint8_t colMask() const { return en ? (uint8_t)(sr & 0x1F) : 0; }
    uint8_t rowsNow() const {
        uint8_t c = colMask(), rows = 0;
        for (int k = 0; k < (int)sizeof(CALC7_KEYS) - 1; k++)
            if (((keys >> k) & 1) && ((c >> (k >> 2)) & 1)) rows |= (uint8_t)(1 << (k & 3));
        return rows;
    }
    void update() {
        uint16_t lit = en ? (uint16_t)(sr & 0x1FF) : 0;
        int64_t now = (int64_t)cpu.cycles;
        uint8_t seg = (uint8_t)(segLo | (segHi << 4));
        for (int i = 0; i < CALC7_POSITIONS; i++) {
            if ((lit >> i) & 1) {
                pattern[i] = seg;
                lastOn[i] = now;
            } else if ((lit_ >> i) & 1) {
                lastOn[i] = now;
            }
        }
        for (uint16_t on = (uint16_t)(lit & ~lit_); on; on &= (uint16_t)(on - 1)) strobes++;
        lit_ = lit;
    }
};

}  // namespace mcs4
