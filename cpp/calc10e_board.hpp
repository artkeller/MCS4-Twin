// MCS4-Twin - board CALC7-10E: 4004 + 4001 set + 4x4002 + 2x4003, 14 multiplexed seven-segment digits,
// 31 keys in an 8 x 4 matrix, rounding switch. A ten-digit scientific RPN calculator.
// Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Follows py/mcs4/board_calc10e.py line by line (tests/test_twins.py compares both).
//   ROM 0 port: CP, DATA, EN of the two cascaded 4003 (EN = display on)
//   ROM 1 port: key rows 0-3            ROM 2 port: segments e, f, g, point
//   ROM 3 port: bit 0 = rounding switch (1 = ten digits only, no guard digits)
//   RAM 0 port: segments a, b, c, d
//   4003 chain Q0-Q13: digit drivers (Q0 right = exponent units, Q13 = mantissa sign), Q0-Q7 also key columns
#pragma once
#include <ctype.h>
#include <string.h>
#include "mcs4.hpp"

namespace mcs4 {

// key code = 4 * column + row
static const char* const CALC10E_KEYS[] = {"0", "1", "2", "3", "4", "5", "6", "7", "8", "9", ".", "CHS",
                                           "EEX", "ENTER", "CLX", "CLR", "+", "-", "*", "/", "XY", "RDN", "LASTX",
                                           "1/X", "SQRT", "X2", "STO", "RCL", "FIX", "SCI", "STD"};
static const int CALC10E_NKEYS = 31;
static const int CALC10E_POSITIONS = 14;
static const uint32_t CALC10E_HOLD_CYCLES = 4000;     // key held: about 43 ms
static const uint32_t CALC10E_IDLE_DIGIT = 6000;      // pause after a digit key
static const uint32_t CALC10E_IDLE_OPER = 60000;      // after a function key: about 0.65 s
static const uint32_t CALC10E_S_IDLE_OPER = 80000;    // the same for CALC7-10E/S (SOROBAN): about 0.86 s
static const uint32_t CALC10E_SP_IDLE_OPER = 90000;   // CALC7-10E/S+ with TICK: about 0.97 s
static const uint32_t CALC10SC_IDLE_OPER = 200000;    // CALC7-10SC: yˣ takes up to 1.6 s, the firmware keeps the next key itself
static const int64_t CALC10E_GLOW_CYCLES = 1500;

class Calc10EBoard : public Bus {
public:
    Cpu cpu;
    uint32_t sr;            // two 4003: twenty stages
    uint8_t cp, en;
    uint8_t segLo, segHi;
    uint8_t pattern[CALC10E_POSITIONS];
    int64_t lastOn[CALC10E_POSITIONS];
    uint32_t keys;
    uint8_t sw;             // rounding switch: 1 = ten digits only
    uint32_t idleOper = CALC10E_IDLE_OPER;   // pause after a function key (CALC10E_S_IDLE_OPER for CALC7-10E/S)
    uint32_t reads, hits, strobes;
    uint8_t lastRows;

    Calc10EBoard(const uint8_t* rom, uint16_t romSize, uint16_t model = 4004)
        : cpu(rom, romSize, this, model), sr(0), cp(0), en(0), segLo(0), segHi(0), keys(0), sw(0),
          reads(0), hits(0), strobes(0), lastRows(0), lit_(0) {
        for (int i = 0; i < CALC10E_POSITIONS; i++) {
            pattern[i] = 0;
            lastOn[i] = -1000000000LL;
        }
    }

    void romWrite(uint8_t chip, uint8_t v) override {
        if (chip == 0) {
            uint8_t c = v & 1;
            if (c && !cp) sr = ((sr << 1) | ((v >> 1) & 1)) & 0xFFFFFu;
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
        if (chip == 3) return sw & 1;
        if (chip != 1 || !colMask()) return 0;
        uint8_t r = rows();
        lastRows = r;
        reads++;
        if (r) hits++;
        return r;
    }

    // Key by name as in the Python model, with the same aliases: "ENTER", "SQRT", "X<>Y", "×", ...
    static int keyIndex(const char* name) {
        char n[8];
        size_t len = strlen(name);
        if (len == 0 || len >= sizeof n) return -1;
        for (size_t i = 0; i <= len; i++) n[i] = (char)toupper((unsigned char)name[i]);
        static const char* const alias[][2] = {{",", "."}, {"X^2", "X2"}, {"X<>Y", "XY"}, {"ENT", "ENTER"},
                                               {"E", "EEX"}, {"\xC3\x97", "*"}, {"\xC3\xB7", "/"},
                                               {"\xE2\x88\x9A", "SQRT"}};
        const char* key = n;
        for (size_t a = 0; a < sizeof alias / sizeof alias[0]; a++)
            if (!strcmp(n, alias[a][0])) key = alias[a][1];
        for (int k = 0; k < CALC10E_NKEYS; k++)
            if (!strcmp(key, CALC10E_KEYS[k])) return k;
        return -1;
    }
    void keyDownIdx(int k) {
        if (k >= 0 && k < CALC10E_NKEYS) keys |= (uint32_t)1 << k;
    }
    void keyUpIdx(int k) {
        if (k >= 0 && k < CALC10E_NKEYS) keys &= ~((uint32_t)1 << k);
    }
    // as the Python model: the short pause only after the keys 0-9 and "." as typed (not after their aliases)
    static bool isDigitName(const char* name) { return strlen(name) == 1 && strchr("0123456789.", name[0]); }
    void pressIdx(int k, bool digit) {
        if (k < 0) return;
        keyDownIdx(k);
        cpu.runCycles(CALC10E_HOLD_CYCLES);
        keyUpIdx(k);
        cpu.runCycles(digit ? CALC10E_IDLE_DIGIT : idleOper);
    }
    // "12[ENTER]3+": a name in brackets is one key, every other character is a key; blanks separate nothing
    void type(const char* text) {
        while (*text) {
            if (*text == ' ') {
                text++;
                continue;
            }
            char name[8];
            if (*text == '[') {
                const char* e = strchr(text, ']');
                size_t n = e ? (size_t)(e - text - 1) : 0;
                if (!e || n >= sizeof name) return;
                memcpy(name, text + 1, n);
                name[n] = 0;
                text = e + 1;
            } else {
                // one character; a UTF-8 sequence (×, ÷, √) counts as one
                size_t n = 1;
                unsigned char c = (unsigned char)*text;
                if (c >= 0xC0) n = c >= 0xE0 ? 3 : 2;
                memcpy(name, text, n);
                name[n] = 0;
                text += n;
            }
            pressIdx(keyIndex(name), isDigitName(name));
        }
    }

    bool glow(int i) const { return (int64_t)cpu.cycles - lastOn[i] <= CALC10E_GLOW_CYCLES; }
    // Display from left (sign) to right (exponent units), point after its digit. out needs 29 bytes.
    void display(char* out) const {
        int n = 0;
        for (int i = CALC10E_POSITIONS - 1; i >= 0; i--) {
            if (!glow(i)) {
                out[n++] = ' ';
                continue;
            }
            out[n++] = segChar(pattern[i] & 0x7F);
            if (pattern[i] & 0x80) out[n++] = '.';
        }
        out[n] = 0;
    }
    uint8_t colMask() const { return en ? (uint8_t)(sr & 0xFF) : 0; }
    uint8_t rows() const {
        uint8_t c = colMask(), r = 0;
        for (int k = 0; k < CALC10E_NKEYS; k++)
            if (((keys >> k) & 1) && ((c >> (k >> 2)) & 1)) r |= (uint8_t)(1 << (k & 3));
        return r;
    }

private:
    uint32_t lit_;

    static char segChar(uint8_t p) {
        static const uint8_t pat[] = {0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F,
                                      0x00, 0x40, 0x79, 0x50, 0x5C};
        static const char chr[] = "0123456789 -Ero";
        for (int i = 0; i < 15; i++)
            if (pat[i] == p) return chr[i];
        return '?';
    }
    void update() {
        uint32_t lit = en ? (sr & 0x3FFFu) : 0;
        int64_t now = (int64_t)cpu.cycles;
        uint8_t seg = (uint8_t)(segLo | (segHi << 4));
        for (int i = 0; i < CALC10E_POSITIONS; i++) {
            if ((lit >> i) & 1) {
                pattern[i] = seg;
                lastOn[i] = now;
            } else if ((lit_ >> i) & 1) {
                lastOn[i] = now;
            }
        }
        for (uint32_t on = lit & ~lit_; on; on &= on - 1) strobes++;
        lit_ = lit;
    }
};

}  // namespace mcs4
