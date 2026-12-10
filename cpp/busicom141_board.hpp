// MCS4-Twin - board BUSICOM 141-PF: 4004 + 5x4001 + 2x4002 + 3x4003, printer drum, no display
// Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Follows py/mcs4/board_141pf.py line by line (tests/test_twins.py compares the tapes of both).
// Facts from published sources, no code copied - see docs/BUSICOM_141PF.md:
//   TEST      drum sector signal, active low for PULSE at the start of each 28 ms sector
//   ROM0 out  bit0 keyboard 4003 clock, bit1 shared data, bit2 printer 4003 clock
//   ROM1 in   key rows of the selected column (1 = down); column 8 decimal point, 9 rounding switch
//   ROM2 in   bit0 drum index (sector 0), bit3 paper feed button
//   RAM0 out  bit0 red ribbon (held until the paper moves), bit1 fire hammers, bit3 advance paper
//   RAM1 out  bit0 memory lamp, bit1 overflow lamp, bit2 minus lamp
// Hammer chain (two 4003, 20 stages): stage 0 = column 17, 1 = column 18, 2 unused, 3-17 = columns 1-15.
// The row under the hammers during sector s is s - 1 (the program fills after one pulse, fires on the next).
#pragma once
#include <string.h>

#include "mcs4.hpp"

namespace mcs4 {

static const uint8_t P141_COLUMNS = 18;
static const uint8_t P141_SECTORS = 13;
// 28 ms sector and 5 ms pulse in machine cycles of 10.8 us, kept as fractions of 27 cycles (291.6 us)
// so that the drum position is exact: 28 ms = 2592.59 cycles. Time is counted in units of 1/27 cycle.
static const uint32_t P141_SECTOR_U = 70000;       // 28 ms in 0.4 us units (10.8 us = 27 units)
static const uint32_t P141_PULSE_U = 12500;        // 5 ms
static const uint32_t P141_HOLD_CYCLES = 5556;     // a tap: 60 ms down ...
static const uint32_t P141_GAP_CYCLES = 5556;      // ... and 60 ms up before the next key
static const uint16_t P141_IDLE_PC = 0x01E;        // main loop with an empty key buffer, lamps just written

// characters of the drum, UTF-8: [column][row]; column 16 (index 15) empty
static const char* const P141_DIGITS[13] = {"0", "1", "2", "3", "4", "5", "6", "7", "8", "9", ".", ".", "-"};
static const char* const P141_COL17[13] = {"\xE2\x97\x87", "+", "-", "\xC3\x97", "\xC3\xB7", "M+", "M-", "^", "=",
                                           "\xE2\x88\x9A", "%", "C", "R"};
static const char* const P141_COL18[13] = {"#", "*", "I", "II", "III", "M+", "M-", "T", "K", "E", "Ex", "C", "M"};
inline const char* p141_char(uint8_t col, uint8_t row) {
    if (col < 15) return P141_DIGITS[row];
    if (col == 16) return P141_COL17[row];
    if (col == 17) return P141_COL18[row];
    return "";
}

// keys: name, column, row - the scan codes 81-A0 of the ROM in column-major order
struct P141Key { const char* name; uint8_t col, row; };
static const P141Key P141_KEYS[] = {
    {"CM", 0, 0}, {"RM", 0, 1}, {"M-", 0, 2}, {"M+", 0, 3},
    {"SQRT", 1, 0}, {"%", 1, 1}, {"M=-", 1, 2}, {"M=+", 1, 3},
    {"DIAMOND", 2, 0}, {"/", 2, 1}, {"*", 2, 2}, {"=", 2, 3},
    {"-", 3, 0}, {"+", 3, 1}, {"DIAMOND2", 3, 2}, {"000", 3, 3},
    {"9", 4, 0}, {"6", 4, 1}, {"3", 4, 2}, {".", 4, 3},
    {"8", 5, 0}, {"5", 5, 1}, {"2", 5, 2}, {"00", 5, 3},
    {"7", 6, 0}, {"4", 6, 1}, {"1", 6, 2}, {"0", 6, 3},
    {"S", 7, 0}, {"EX", 7, 1}, {"CE", 7, 2}, {"C", 7, 3},
};
static const uint8_t P141_NKEYS = sizeof(P141_KEYS) / sizeof(P141_KEYS[0]);

inline int p141_key(const char* name) {
    if (!strcmp(name, "x")) name = "*";
    if (!strcmp(name, ":")) name = "/";
    for (uint8_t i = 0; i < P141_NKEYS; i++)
        if (!strcmp(P141_KEYS[i].name, name)) return i;
    return -1;
}

// One printed line: per column 0 = nothing, else drum row + 1; red marks per column.
struct P141Line {
    uint8_t cell[P141_COLUMNS];
    uint32_t red;
    void clear() { memset(cell, 0, sizeof cell); red = 0; }
    bool empty() const {
        for (uint8_t i = 0; i < P141_COLUMNS; i++)
            if (cell[i]) return false;
        return true;
    }
    bool anyRed() const { return red != 0; }
    // columns 1-15, a blank for column 16, columns 17 and 18 two wide each (as Line.text() in Python)
    size_t text(char* out, size_t n) const {
        size_t k = 0;
        auto put = [&](const char* s, int width) {
            int w = 0;
            for (; *s; s++) {
                if (k + 1 < n) out[k++] = *s;
                if ((*s & 0xC0) != 0x80) w++;          // count characters, not UTF-8 bytes
            }
            for (; w < width; w++)
                if (k + 1 < n) out[k++] = ' ';
        };
        for (uint8_t c = 0; c < 15; c++) put(cell[c] ? p141_char(c, cell[c] - 1) : "", 1);
        put("", 1);
        put(cell[16] ? p141_char(16, cell[16] - 1) : "", 2);
        put(cell[17] ? p141_char(17, cell[17] - 1) : "", 2);
        out[k] = 0;
        return k;
    }
};

class Busicom141Board : public Bus {
public:
    static const uint8_t PAPER = 64;        // lines kept (ring)
    Cpu cpu;
    uint16_t kbSr;          // keyboard 4003, 10 stages
    uint32_t prSr;          // printer 4003 x 2, 20 stages
    uint8_t kbCp, prCp;
    uint8_t keys[10];       // per column: row bits of keys held down (columns 0-7)
    uint8_t dp, rounding;   // switch values as read on R0-R3: dp 0-6, 8; rounding 0 FL, 1 5/4, 8 IN
    uint8_t feedButton;
    uint8_t ram0, redLatch, lamps;
    uint32_t pulseU;        // sector pulse in 0.4 us units
    P141Line line;          // under the hammers
    P141Line paper[PAPER];  // finished lines, ring
    uint32_t lines;         // lines printed since power-on (paper[lines % PAPER] is the next one)
    uint32_t fires, strikes;
    // optional observers (the touch firmware clicks the buzzer on each fire)
    void (*onFire)(void* ctx, uint32_t hammers) = nullptr;
    void (*onAdvance)(void* ctx) = nullptr;
    void* ctx = nullptr;

    Busicom141Board(const uint8_t* rom, uint16_t romSize, uint16_t model = 4004)
        : cpu(rom, romSize, this, model) {
        reset();
    }

    void reset() {
        cpu.reset();
        kbSr = 0x3FF;
        prSr = 0;
        kbCp = prCp = 0;
        memset(keys, 0, sizeof keys);
        dp = 0;
        rounding = 0;
        feedButton = 0;
        ram0 = redLatch = lamps = 0;
        pulseU = P141_PULSE_U;
        line.clear();
        for (uint8_t i = 0; i < PAPER; i++) paper[i].clear();
        lines = fires = strikes = 0;
        updateDrum();
    }

    // ---- drum --------------------------------------------------------------------------------
    uint64_t timeU() const { return cpu.cycles * 27u; }
    uint8_t sector() const { return (uint8_t)((timeU() / P141_SECTOR_U) % P141_SECTORS); }
    uint8_t rowUnderHammers() const { return (uint8_t)((sector() + P141_SECTORS - 1) % P141_SECTORS); }
    void updateDrum() { cpu.test = (timeU() % P141_SECTOR_U) < pulseU ? 0 : 1; }

    // ---- ports -------------------------------------------------------------------------------
    void romWrite(uint8_t chip, uint8_t v) override {
        if (chip != 0) return;
        uint8_t data = (v >> 1) & 1;
        uint8_t kb = v & 1;
        if (kb && !kbCp) kbSr = (uint16_t)(((kbSr << 1) | data) & 0x3FF);
        kbCp = kb;
        uint8_t pr = (v >> 2) & 1;
        if (pr && !prCp) prSr = ((prSr << 1) | data) & 0xFFFFFu;
        prCp = pr;
    }
    uint8_t romRead(uint8_t chip) override {
        if (chip == 1) return rows();
        if (chip == 2) return (uint8_t)((sector() == 0 ? 1 : 0) | (feedButton << 3));
        return 0;
    }
    void ramPort(uint8_t bank, uint8_t chip, uint8_t v) override {
        if (bank != 0) return;
        if (chip == 1) {
            lamps = v & 7;
            return;
        }
        if (chip != 0) return;
        uint8_t old = ram0;
        ram0 = v;
        if (v & 1) redLatch = 1;
        if ((v & 2) && !(old & 2)) fire();
        if ((v & 8) && !(old & 8)) advance();
    }

    void fire() {
        fires++;
        uint8_t row = rowUnderHammers();
        uint32_t hit = 0;
        for (uint8_t stage = 0; stage < 20; stage++) {
            if (!((prSr >> stage) & 1)) continue;
            int col = stage == 0 ? 16 : stage == 1 ? 17 : (stage >= 3 && stage <= 17) ? stage - 3 : -1;
            if (col < 0 || col == 15) continue;
            line.cell[col] = (uint8_t)(row + 1);
            if (redLatch) line.red |= 1u << col;
            else line.red &= ~(1u << col);
            hit |= 1u << col;
            strikes++;
        }
        if (onFire) onFire(ctx, hit);
    }
    void advance() {
        paper[lines % PAPER] = line;
        lines++;
        line.clear();
        redLatch = 0;
        if (onAdvance) onAdvance(ctx);
    }
    const P141Line& paperLine(uint32_t i) const { return paper[i % PAPER]; }   // i < lines, i >= lines - PAPER

    // ---- keyboard and switches ---------------------------------------------------------------
    int selectedColumn() const {
        uint16_t low = (uint16_t)(~kbSr & 0x3FF);
        if (!low || (low & (low - 1))) return -1;
        int c = 0;
        while (!(low & 1)) { low >>= 1; c++; }
        return c;
    }
    uint8_t rows() const {
        int col = selectedColumn();
        if (col < 0) return 0;
        if (col == 8) return dp;
        if (col == 9) return rounding;
        return keys[col];
    }
    bool setDp(uint8_t n) {
        if (n > 8 || n == 7) return false;
        dp = n;
        return true;
    }
    bool setRounding(const char* name) {           // FL, 5/4, IN (also RO, TR)
        if (!strcmp(name, "FL")) rounding = 0;
        else if (!strcmp(name, "5/4") || !strcmp(name, "RO")) rounding = 1;
        else if (!strcmp(name, "IN") || !strcmp(name, "TR")) rounding = 8;
        else return false;
        return true;
    }
    void keyDown(int k) { if (k >= 0 && k < P141_NKEYS) keys[P141_KEYS[k].col] |= (uint8_t)(1 << P141_KEYS[k].row); }
    void keyUp(int k) { if (k >= 0 && k < P141_NKEYS) keys[P141_KEYS[k].col] &= (uint8_t)~(1 << P141_KEYS[k].row); }

    // ---- running -------------------------------------------------------------------------------
    uint8_t step() {
        updateDrum();
        return cpu.step();
    }
    void runUntil(uint64_t target) {
        while (cpu.cycles < target) step();
    }
    void runCycles(uint64_t n) { runUntil(cpu.cycles + n); }
    bool settle(uint64_t limit = 2778000) {         // 30 s
        uint64_t end = cpu.cycles + limit;
        while (cpu.cycles < end) {
            step();
            if (cpu.pc() == P141_IDLE_PC) return true;
        }
        return false;
    }
    void powerOn() {
        runCycles((uint64_t)P141_SECTOR_U * P141_SECTORS * 2 / 27);
        settle();
    }
    bool press(int k) {
        if (k < 0) return false;
        keyDown(k);
        runCycles(P141_HOLD_CYCLES);
        keyUp(k);
        runCycles(P141_GAP_CYCLES);
        return settle();
    }
    // "12.3*4.56=", multi-letter keys in brackets: "8[SQRT]"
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
            if (!press(p141_key(name))) return false;
        }
        return true;
    }
    void feed(uint32_t n) {
        uint32_t want = lines + n;
        feedButton = 1;
        while (lines < want) step();
        feedButton = 0;
        settle();
    }
};

}  // namespace mcs4
