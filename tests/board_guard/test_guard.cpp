// MCS4-Twin - PC test of the board check (esp32/idf/mcs4_touch_28b/main/board_guard.h)
// Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The probes of the other boards are derived from Waveshare's pin tables, not measured; the 2.8B probe
// follows the addresses our own driver uses on the real board. Waveshare is a trademark of its owner.
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include "board_guard.h"

using guard::Probe;
using guard::Verdict;

static int fails = 0;

static Probe base(int pd15, int pd7, int pd8, int pd9, std::initializer_list<int> addrs, int who6b) {
    Probe p;
    p.s3 = true;
    p.flash_mb = 16;
    p.psram_mb = 8;
    p.pd15 = pd15; p.pd7 = pd7; p.pd8 = pd8; p.pd9 = pd9;
    if (guard::passive(p) == guard::OK) {
        p.scanned = true;
        for (int a : addrs) p.found[p.nfound++] = (uint8_t)a;
        if (guard::answered(p, 0x6B)) p.who6b = who6b;
    }
    return p;
}

static void expect(const char* name, const Probe& p, Verdict want, bool scan_wanted) {
    Verdict v = guard::decide(p);
    bool ok = v == want && p.scanned == scan_wanted;
    printf("  %-44s %-4s %s%s\n", name, ok ? "OK" : "FAIL", guard::text(v), p.scanned ? "" : " (no scan)");
    if (!ok) fails++;
}

int main() {
    printf("Board check (decision logic):\n");
    expect("2.8B: TCA9554, RTC, GT911, QMI8658", base(1, 1, 0, 0, {0x20, 0x51, 0x5D, 0x6B}, 0x05), guard::OK, true);
    expect("2.8B, GT911 on 0x14, no RTC", base(1, 1, 0, 0, {0x14, 0x20, 0x6B}, 0x05), guard::OK, true);
    expect("4.3B / 5\": I2C on 8/9, 15 = CAN TX", base(1, 0, 1, 1, {}, -1), guard::NO_BUS_15_7, false);
    expect("4.3B if 15 and 7 read high too", base(1, 1, 1, 1, {}, -1), guard::BUS_ON_8_9, false);
    expect("7B: 15 = RS485 receiver output, I2C on 8/9", base(1, 1, 1, 1, {}, -1), guard::BUS_ON_8_9, false);
    expect("bare S3 module, nothing connected", base(0, 0, 0, 0, {}, -1), guard::NO_BUS_15_7, false);
    expect("pull-ups on 15/7, no expander", base(1, 1, 0, 0, {0x5D, 0x6B}, 0x05), guard::NO_EXPANDER, true);
    expect("0x6B answers, WHO_AM_I not 0x05", base(1, 1, 0, 0, {0x20, 0x6B}, 0x11), guard::NO_IMU, true);
    Probe notouch = base(1, 1, 0, 0, {0x20, 0x51, 0x6B}, 0x05);
    expect("2.8B without touch controller", notouch, guard::OK, true);
    if (guard::has_touch(notouch)) { printf("  touch reported although no GT911 answered: FAIL\n"); fails++; }
    if (!guard::has_touch(base(1, 1, 0, 0, {0x14, 0x20, 0x6B}, 0x05))) { printf("  GT911 at 0x14 not seen: FAIL\n"); fails++; }
    Probe small = base(1, 1, 0, 0, {0x20, 0x6B}, 0x05);
    small.psram_mb = 2;
    expect("2 MB PSRAM", small, guard::SMALL_PSRAM, true);
    Probe c3 = base(1, 1, 0, 0, {0x20, 0x6B}, 0x05);
    c3.s3 = false;
    expect("not an ESP32-S3", c3, guard::NOT_S3, true);
    if (fails) {
        printf("Board check: %d FAIL\n", fails);
        return 1;
    }
    printf("Board check: 11 cases OK - nothing is driven before 15/7 carry pull-ups and 8/9 do not\n");
    return 0;
}
