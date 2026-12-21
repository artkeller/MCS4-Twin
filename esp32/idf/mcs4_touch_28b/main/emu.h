// MCS4-Twin - the calculators of the twin at original speed, in their own task: CALC8, CALC8S, CALC7, CALC7-10E,
// Busicom 141-PF
// Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The emulation runs on core 1 against the wall clock (92,500 machine cycles per second, 740 kHz).
// Other tasks talk to it only through a queue (keys, firmware choice) and read a snapshot of the
// display, so the user interface never touches the emulated boards directly.
#pragma once
#include <stddef.h>
#include <stdint.h>

#include "busicom141_board.hpp"
#include "busicom141_vm.hpp"
#include "loadlog.h"

namespace emu {

enum Fw { CALC8 = 0, CALC8S = 1, CALC7 = 2, CALC10E = 3, BUSICOM141 = 4 };   // also the order of the buttons
static const int FW_COUNT = 5;

// CALC7-10E: its 31 keys as one character each for key(): position = key code (4 x column + row), so
// 0-9 . then CHS EEX ENTER CLX CLR as a-e, + - * /, then X<>Y R-DN LAST-X 1/X SQRT X^2 STO RCL FIX SCI STD as f-p.
static const char KEYS10E[] = "0123456789.abcde+-*/fghijklmnop";
// CALC7-10SC (the same board, ROM 3 below): 31 keys as characters, position = key code; the same characters as
// KEYS10E where the key is the same, and F (the gold f), Y (y^x), L (ln), G (log) for the new ones. Code 31 is free.
static const char KEYS10SC[] = "0123456789.abcFh+-*/gedfijYlmLG";
bool fkey10e();                 // CALC7-10SC: the gold f is pressed and waits for the next key
void switch10e(bool ten);       // the rounding switch: true = ten digits only (no guard digits); queued
bool ten10e();
// The ROM of the same board: 0 CALC7-10E, 1 CALC7-10E/S (parts in SOROBAN byte code, docs/SOROBAN.md),
// 2 CALC7-10E/S+ (the interpreter planned in, docs/SOROBAN_PLUS.md), 3 CALC7-10SC (/S+ with ln, e^x, log,
// 10^x, y^x, root of x and pi; docs/CALC7_10SC.md). Like a power-on with the other ROM;
// the switch stays. Queued.
void soroban10e(int rom);
int soroban10e();

void start();
void key(char ch);              // queued; held 43 ms and followed by the twin's pause, as in the twin
void select(Fw fw);             // queued

// Busicom 141-PF (queued like keys): key by its index in mcs4::P141_KEYS, held 60 ms and released
// 60 ms before the next; switches; the paper feed button (held while down).
void key141(int index);
void switch141(uint8_t dp, uint8_t rounding);     // dp 0-6, 8; rounding 0 FL, 1 5/4, 8 IN
void feed141(bool down);
// The engine of the 141-PF: the 4004 with the original ROM, paced by the drum (false), or Busicom's pseudo
// code of 1971 as a native VM on the ESP32 - keys run at once, the printer is a service (true).
void engine141(bool vm);
// The paper as the emulation has printed it: lines since power-on, the line under the hammers, and
// line i (lines - PAPER <= i < lines). Copies, safe from the interface task.
static const uint32_t PAPER = 240;           // lines kept for scrolling back
struct Paper141 {
    uint32_t lines;
    uint32_t fires;
    mcs4::P141Line current;
    uint8_t lamps, dp, rounding, sector, feed;
    uint8_t vm;                 // 1: the native VM prints
    uint32_t steps;             // pseudo instructions the VM has run
};
void paper141(Paper141* p);
bool paper_line141(uint32_t i, mcs4::P141Line* out);
Fw firmware();
const char* name(Fw fw);
void display(char* out, size_t n);

// What the displays show, as the hardware has it: CALC8/CALC8S the latches of the eight hex displays
// (index 0 = right) and the minus lamp; CALC7 (nine digits) and CALC7-10E (fourteen) the segment pattern of
// each digit (bit 0 = a ... bit 6 = g, bit 7 = point, index 0 = right) and its glow (255 = lit now, fading
// after it went dark).
static const int MAX_DIGITS = 14;
struct Frame {
    Fw fw;
    char text[32];
    uint8_t latch[8];
    uint8_t minus;
    uint8_t digits;             // seven-segment digits in use: 9, 14, or 0 for the hex displays
    uint8_t seg[MAX_DIGITS];
    uint8_t glow[MAX_DIGITS];
    uint8_t ten;                // CALC7-10E: rounding switch at ten digits only
    uint64_t cycles;
};
void frame(Frame* f);
uint64_t cycles();
uint32_t keys_pending();

// The load of the calculator shown: busy cycles per millisecond (outside the 4004's scan loop) and the
// calculation jobs, each put down to its key (loadlog.h).
void load(LoadView* v);

}  // namespace emu
