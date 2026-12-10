// MCS4-Twin - all three calculators on ESP32/ESP8266 at original speed, headless over the serial console
// Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The same core (mcs4.hpp), the same boards (calc8_board.hpp, calc7_board.hpp) and the same ROM
// images as the Python twin. The core runs against the microcontroller's clock: 740 kHz,
// 8 clock periods per machine cycle = 92,500 cycles per second. No display hardware yet: this is
// the logic of the later touch version, with the serial console as keyboard and display.
//
// Console 115200 baud.
//   Keys     CALC8, CALC8S: 0-9 + - * / = C        CALC7 also . and E (CE)
//   #8 #s #7 switch to CALC8, CALC8S or CALC7 (each keeps its own state while the others rest)
//   ?        show firmware, cycles and the commands
// The display is printed as soon as it has changed and stayed stable for 20 ms. CALC7 goes dark
// while it calculates; dark displays are not printed.
// Only basic Arduino functions (Serial, micros), so independent of the board.
#include <Arduino.h>

#include "calc7_board.hpp"
#include "calc7_rom.h"
#include "calc8_board.hpp"
#include "calc8_rom.h"
#include "calc8s_rom.h"

static mcs4::Calc8Board calc8(CALC8_ROM, CALC8_ROM_SIZE);
static mcs4::Calc8Board calc8s(CALC8S_ROM, CALC8S_ROM_SIZE, 4004, true);
static mcs4::Calc7Board calc7(CALC7_ROM, CALC7_ROM_SIZE);

enum Fw { FW_CALC8, FW_CALC8S, FW_CALC7 };
static Fw fw = FW_CALC8;
static const char* const FW_NAME[] = {"CALC8", "CALC8S", "CALC7"};

static uint32_t lastMicros;         // last value of micros()
static uint64_t wallMicros;         // accumulated run time, overflow-safe
static char heldKey;                // key currently pressed or 0
static uint64_t releaseAt;          // cycle in which the key is released
static uint64_t nextKeyAt;          // earliest cycle for the next key
static char seen[20];               // display observed last
static char printed[20];            // display printed last
static uint64_t seenSince;          // cycle since which 'seen' is unchanged
static char command;                // '#' received, waiting for the firmware letter

// ---- the active board --------------------------------------------------------
static mcs4::Cpu& cpu() {
    return fw == FW_CALC7 ? calc7.cpu : (fw == FW_CALC8S ? calc8s.cpu : calc8.cpu);
}
static bool keyDown(char ch) {
    return fw == FW_CALC7 ? calc7.keyDown(ch) : (fw == FW_CALC8S ? calc8s.keyDown(ch) : calc8.keyDown(ch));
}
static void keyUp(char ch) {
    if (fw == FW_CALC7) calc7.keyUp(ch);
    else if (fw == FW_CALC8S) calc8s.keyUp(ch);
    else calc8.keyUp(ch);
}
static void display(char* out) {
    if (fw == FW_CALC7) calc7.display(out);
    else if (fw == FW_CALC8S) calc8s.display(out);
    else calc8.display(out);
}
static uint32_t holdCycles() {
    return fw == FW_CALC7 ? mcs4::CALC7_HOLD_CYCLES : mcs4::CALC8_HOLD_CYCLES;
}
static uint32_t idleCycles(char ch) {
    bool digit = (ch >= '0' && ch <= '9') || (fw == FW_CALC7 && (ch == '.' || ch == ','));
    if (fw == FW_CALC7) return digit ? mcs4::CALC7_IDLE_DIGIT : mcs4::CALC7_IDLE_OPER;
    return digit ? mcs4::CALC8_IDLE_DIGIT : mcs4::CALC8_IDLE_OPER;
}
static bool dark(const char* s) {
    for (; *s; s++)
        if (*s != ' ') return false;
    return true;
}

static void help() {
    Serial.print(F("Firmware "));
    Serial.print(FW_NAME[fw]);
    Serial.print(F(", cycle "));
    Serial.println((unsigned long)(cpu().cycles & 0xFFFFFFFFu));
    Serial.println(fw == FW_CALC7 ? F("Keys: 0-9 . + - * / = C E(CE)") : F("Keys: 0-9 + - * / = C"));
    Serial.println(F("#8 CALC8   #s CALC8S   #7 CALC7   ? status"));
}

static void selectFirmware(Fw f) {
    if (heldKey) keyUp(heldKey);
    heldKey = 0;
    fw = f;
    // continue this board's own time: the clock base follows its cycle counter
    wallMicros = cpu().cycles * 400 / 37;
    nextKeyAt = cpu().cycles;
    seen[0] = printed[0] = 0;
    Serial.println();
    help();
}

void setup() {
    Serial.begin(115200);
    Serial.println();
    Serial.println(F("MCS4-Twin - 4004 calculators, headless, " MCS4_MAGIC));
    Serial.println(F("(C) 2026 Thomas Walloschke, secon trust consult"));
    help();
    lastMicros = micros();
}

void loop() {
    // 1. Bring the emulation up to the clock's target
    uint32_t now = micros();
    wallMicros += (uint32_t)(now - lastMicros);
    lastMicros = now;
    uint64_t target = wallMicros * 37 / 400;            // 92,500 cycles per second
    if (target > cpu().cycles + mcs4::CYCLES_PER_SECOND / 4) {
        // more than 0.25 s behind (e.g. after a stall): reset the time base
        wallMicros = cpu().cycles * 400 / 37;
        target = cpu().cycles;
    }
    cpu().runUntil(target);
    uint64_t cyc = cpu().cycles;

    // 2. Commands and keys: one character = hold the key 43 ms, then pause as in the twin
    if (heldKey && cyc >= releaseAt) {
        keyUp(heldKey);
        heldKey = 0;
    }
    if (!heldKey && cyc >= nextKeyAt && Serial.available() > 0) {
        char ch = (char)Serial.read();
        if (command) {
            command = 0;
            if (ch == '8') selectFirmware(FW_CALC8);
            else if (ch == 's' || ch == 'S') selectFirmware(FW_CALC8S);
            else if (ch == '7') selectFirmware(FW_CALC7);
            else Serial.println(F("? unknown firmware - #8 #s #7"));
        } else if (ch == '#') {
            command = 1;
        } else if (ch == '?') {
            help();
        } else if (keyDown(ch)) {
            heldKey = ch;
            releaseAt = cyc + holdCycles();
            nextKeyAt = releaseAt + idleCycles(ch);
        }
    }

    // 3. Print the display once it is stable for 20 ms, new and not dark
    char shown[20];
    display(shown);
    if (strcmp(shown, seen) != 0) {
        strcpy(seen, shown);
        seenSince = cpu().cycles;
    } else if (cpu().cycles - seenSince > 1850 && strcmp(seen, printed) != 0 && !dark(seen)) {
        strcpy(printed, seen);
        Serial.print(FW_NAME[fw]);
        Serial.print(F(" ["));
        Serial.print(printed);
        Serial.println(']');
    }
}
