// MCS4-Twin - boards CALC8 and CALC8S: 4004 + 3x4001 + 4002 + 4003, 8 hex displays, 16 keys
// Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Follows py/mcs4/board_calc8.py.
// CALC8   Q lines select a display AND a key column, display open at Q = 1
//         (inverters for the HP polarity are part of the model), minus lamp on ROM 2.
// CALC8S  Key columns on the ROM 2 port, display open at Q = 0 (no inverters),
//         all Q = 0 with the outputs disabled; minus lamp on ROM 0, bit 3.
#pragma once
#include "mcs4.hpp"

namespace mcs4 {

static const char CALC8_KEYS[] = "0123456789+-*/=C";   // position = key code
static const uint32_t CALC8_HOLD_CYCLES = 4000;
static const uint32_t CALC8_IDLE_DIGIT = 4000;
static const uint32_t CALC8_IDLE_OPER = 40000;

class Calc8Board : public Bus {
public:
    Cpu cpu;
    bool smart;             // false: board CALC8, true: board CALC8S
    uint16_t sr;            // 4003: ten shift register stages
    uint8_t cp, en;         // 4003: clock level, output enable
    uint8_t bus;            // display data bus (4002 port)
    uint8_t cols;           // CALC8S: key columns on the ROM 2 port
    uint8_t latch[8];       // latches of the eight displays, index 0 = right
    uint16_t keys;          // bit mask of the pressed keys
    uint8_t minus;          // minus lamp
    uint32_t reads;         // counter: key row reads with active columns
    uint32_t hits;          // counter: reads that saw a pressed key
    uint32_t strobes;       // counter: latch events into a display

    Calc8Board(const uint8_t* rom, uint16_t romSize, uint16_t model = 4004, bool smartBoard = false)
        : cpu(rom, romSize, this, model), smart(smartBoard), sr(0), cp(0), en(0), bus(0), cols(0),
          keys(0), minus(0), reads(0), hits(0), strobes(0) {
        memset(latch, 0, sizeof latch);
        open_ = openMask();
    }

    void romWrite(uint8_t chip, uint8_t v) override {
        if (chip == 0) {
            uint8_t c = v & 1;
            if (c && !cp) sr = (uint16_t)(((sr << 1) | ((v >> 1) & 1)) & 0x3FF);
            cp = c;
            en = (v >> 2) & 1;
            if (smart) minus = (v >> 3) & 1;
            update();
        } else if (chip == 2) {
            if (smart) cols = v & 15;
            else minus = v & 1;
        }
    }
    void ramPort(uint8_t bank, uint8_t chip, uint8_t v) override {
        if (bank == 0 && chip == 0) {
            bus = v;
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
        if (ch == 'c') ch = 'C';
        const char* p = strchr(CALC8_KEYS, ch);
        return (p && ch) ? (int)(p - CALC8_KEYS) : -1;
    }
    bool keyDown(char ch) {
        int k = keyIndex(ch);
        if (k < 0) return false;
        keys |= (uint16_t)(1 << k);
        return true;
    }
    void keyUp(char ch) {
        int k = keyIndex(ch);
        if (k >= 0) keys &= (uint16_t)~(1 << k);
    }
    void press(char ch) {
        if (!keyDown(ch)) return;
        cpu.runCycles(CALC8_HOLD_CYCLES);
        keyUp(ch);
        cpu.runCycles((ch >= '0' && ch <= '9') ? CALC8_IDLE_DIGIT : CALC8_IDLE_OPER);
    }
    void type(const char* text) {
        for (; *text; text++)
            if (*text != ' ') press(*text);
    }

    // Display from left to right, minus lamp as the first character (10 bytes).
    void display(char out[10]) const {
        out[0] = minus ? '-' : ' ';
        for (int i = 0; i < 8; i++) out[1 + i] = "0123456789ABCDEF"[latch[7 - i]];
        out[9] = 0;
    }

private:
    uint8_t open_;          // displays whose latch is open right now

    uint8_t openMask() const {
        uint8_t q = en ? (uint8_t)(sr & 0xFF) : 0;
        return smart ? (uint8_t)~q : q;
    }
    uint8_t colMask() const {
        if (smart) return cols;
        return en ? (uint8_t)(sr & 15) : 0;
    }
    uint8_t rowsNow() const {
        uint8_t c = colMask(), rows = 0;
        for (int k = 0; k < 16; k++)
            if (((keys >> k) & 1) && ((c >> (k >> 2)) & 1)) rows |= (uint8_t)(1 << (k & 3));
        return rows;
    }
    static int bits(uint8_t v) {
        int n = 0;
        for (; v; v &= (uint8_t)(v - 1)) n++;
        return n;
    }
    void update() {
        uint8_t now = openMask();
        for (int i = 0; i < 8; i++)
            if ((now >> i) & 1) latch[i] = bus;
        strobes += smart ? (uint32_t)bits((uint8_t)(open_ & ~now)) : (uint32_t)bits(now);
        open_ = now;
    }
};

}  // namespace mcs4
