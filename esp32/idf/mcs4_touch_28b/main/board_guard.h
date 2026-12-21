// MCS4-Twin - board check before any pin is driven: is this the Waveshare ESP32-S3-Touch-LCD-2.8B?
// Version: P1V3R63 | Magic: MCS4TWIN-P1V3R63-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The firmware drives sixteen RGB data lines, among them GPIO 8 and 9. On the 4.3B, 5" and 7B boards of
// the same family those two pins are the I2C bus of an expander whose outputs switch real loads (DO0/DO1
// up to 36 V), and GPIO 15 is a CAN or RS485 line. So the firmware first finds out where it runs, in
// steps that drive nothing until the evidence allows it:
//   1. chip: ESP32-S3 with at least 16 MB flash and 8 MB PSRAM (only a coarse filter);
//   2. passive: GPIO 15/7 and 8/9 as inputs with the internal pull-down; external I2C pull-ups keep a
//      line high. The 2.8B has its I2C bus on 15/7 (high) and RGB data on 8/9 (no pull-up, low);
//      the boards of the 4.3B family have I2C on 8/9 (high). No scan if 15/7 are not pulled up or 8/9 are;
//   3. scan on 15/7 only, addresses only, 100 kHz; then read-only identity registers:
//      TCA9554 must answer at 0x20, a QMI8658 must report WHO_AM_I 0x05 at 0x6B or 0x6A.
// The 2.8C is the same board with another panel and cannot be told apart here: it passes, and shows a
// wrong picture at worst. This header holds only the decision, so the PC tests can check it; the
// measurements are made in board_ws28b.cpp. Waveshare is a trademark of its owner; not affiliated.
#pragma once
#include <stdint.h>

namespace guard {

enum Verdict : uint8_t {
    OK = 0,
    NOT_S3,            // not an ESP32-S3
    SMALL_FLASH,       // under 16 MB
    SMALL_PSRAM,       // under 8 MB
    NO_BUS_15_7,       // GPIO 15/7 not pulled up: no I2C bus where the 2.8B has it
    BUS_ON_8_9,        // GPIO 8/9 pulled up: an I2C bus where the 2.8B has RGB data (4.3B, 5", 7B ...)
    NO_EXPANDER,       // nothing answers at 0x20
    NO_IMU,            // no QMI8658 with WHO_AM_I 0x05 at 0x6B / 0x6A
};

struct Probe {
    bool s3 = false;
    uint32_t flash_mb = 0, psram_mb = 0;
    // levels read with the internal pull-down on: 1 = held high from outside
    int pd15 = 0, pd7 = 0, pd8 = 0, pd9 = 0;
    bool scanned = false;
    uint8_t found[24] = {};      // addresses that acknowledged on 15/7
    int nfound = 0;
    int who6b = -1, who6a = -1;   // WHO_AM_I read at 0x6B / 0x6A, -1 = not read
};

inline bool answered(const Probe& p, uint8_t a) {
    for (int i = 0; i < p.nfound; i++)
        if (p.found[i] == a) return true;
    return false;
}

// Before the scan: may the firmware drive 15/7 at all?
inline Verdict passive(const Probe& p) {
    if (!p.s3) return NOT_S3;
    if (p.flash_mb < 16) return SMALL_FLASH;
    if (p.psram_mb < 8) return SMALL_PSRAM;
    if (!(p.pd15 && p.pd7)) return NO_BUS_15_7;
    if (p.pd8 && p.pd9) return BUS_ON_8_9;
    return OK;
}

// After the scan: is it the 2.8B (or its twin 2.8C)?
inline Verdict decide(const Probe& p) {
    Verdict v = passive(p);
    if (v != OK) return v;
    if (!answered(p, 0x20)) return NO_EXPANDER;
    if (!(p.who6b == 0x05 || p.who6a == 0x05)) return NO_IMU;
    return OK;
}

// GT911 at 0x5D or 0x14 (its address depends on the INT level at reset). The board check does not
// require it: a 2.8B whose touch is missing or broken still starts, says so and shows it on the screen.
inline bool has_touch(const Probe& p) { return answered(p, 0x5D) || answered(p, 0x14); }

// what an address on the 2.8B bus is, for the log
inline const char* part(uint8_t a) {
    switch (a) {
        case 0x20: return "TCA9554 expander";
        case 0x51: return "PCF85063 clock";
        case 0x5D: case 0x14: return "GT911 touch";
        case 0x6B: case 0x6A: return "QMI8658 motion sensor";
    }
    return "not on a 2.8B";
}

inline const char* text(Verdict v) {
    switch (v) {
        case OK: return "Waveshare ESP32-S3-Touch-LCD-2.8B (or its twin 2.8C)";
        case NOT_S3: return "not an ESP32-S3";
        case SMALL_FLASH: return "flash under 16 MB";
        case SMALL_PSRAM: return "PSRAM under 8 MB";
        case NO_BUS_15_7: return "no I2C pull-ups on GPIO 15/7";
        case BUS_ON_8_9: return "I2C pull-ups on GPIO 8/9 (a board of the 4.3B / 5\" / 7B kind)";
        case NO_EXPANDER: return "no TCA9554 at 0x20";
        case NO_IMU: return "no QMI8658 (WHO_AM_I 0x05) at 0x6B or 0x6A";
    }
    return "?";
}

}  // namespace guard
