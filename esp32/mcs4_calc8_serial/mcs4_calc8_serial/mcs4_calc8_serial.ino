// MCS4-Twin - CALC8 on ESP32/ESP8266 at original speed, operated over the serial console
// Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The same core (mcs4.hpp) and the same ROM image (calc8_rom.h) as the
// Python twin. The core runs against the microcontroller's clock:
// 740 kHz clock, 8 clock periods per machine cycle = 92,500 cycles per second.
//
// Console 115200 baud. Keys: 0-9 + - * / = and C (or c). The display
// is printed as soon as it has changed.
// Only basic Arduino functions (Serial, micros), so independent of the board.
#include <Arduino.h>

#include "calc8_board.hpp"
#include "calc8_rom.h"

static mcs4::Calc8Board board(CALC8_ROM, CALC8_ROM_SIZE);

static uint32_t lastMicros;         // letzter Stand von micros()
static uint64_t wallMicros;         // accumulated run time, overflow-safe
static char heldKey;                // key currently pressed or 0
static uint64_t releaseAt;          // cycle in which the key is released
static uint64_t nextKeyAt;          // earliest cycle for the next key
static char seen[10];               // display observed last
static char printed[10];            // display printed last
static uint64_t seenSince;          // cycle since which 'seen' is unchanged

void setup() {
    Serial.begin(115200);
    Serial.println();
    Serial.println(F("CALC8 - 4004 calculator, " MCS4_MAGIC));
    Serial.println(F("(C) 2026 Thomas Walloschke, secon trust consult"));
    Serial.println(F("Keys: 0-9 + - * / = C"));
    lastMicros = micros();
}

void loop() {
    // 1. Bring the emulation up to the clock's target
    uint32_t now = micros();
    wallMicros += (uint32_t)(now - lastMicros);
    lastMicros = now;
    uint64_t target = wallMicros * 37 / 400;            // 92,500 cycles per second
    if (target > board.cpu.cycles + mcs4::CYCLES_PER_SECOND / 4) {
        // more than 0.25 s behind (e.g. after a stall): reset the time base
        wallMicros = board.cpu.cycles * 400 / 37;
        target = board.cpu.cycles;
    }
    board.cpu.runUntil(target);
    uint64_t cyc = board.cpu.cycles;

    // 2. Keys: one character = hold the key 43 ms, then pause as in the twin
    if (heldKey && cyc >= releaseAt) {
        board.keyUp(heldKey);
        heldKey = 0;
    }
    if (!heldKey && cyc >= nextKeyAt && Serial.available() > 0) {
        char ch = (char)Serial.read();
        if (board.keyDown(ch)) {
            heldKey = ch;
            releaseAt = cyc + mcs4::CALC8_HOLD_CYCLES;
            nextKeyAt = releaseAt + ((ch >= '0' && ch <= '9') ? mcs4::CALC8_IDLE_DIGIT
                                                              : mcs4::CALC8_IDLE_OPER);
        }
    }

    // 3. Print the display once it is stable for 20 ms and new
    char now_shown[10];
    board.display(now_shown);
    if (strcmp(now_shown, seen) != 0) {
        strcpy(seen, now_shown);
        seenSince = cyc;
    } else if (cyc - seenSince > 1850 && strcmp(seen, printed) != 0) {
        strcpy(printed, seen);
        Serial.print('[');
        Serial.print(printed);
        Serial.println(']');
    }
}
