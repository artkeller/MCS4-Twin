// MCS4-Twin - touch version: memory in the console log (see memlog.h)
// Version: P1V3R34 | Magic: MCS4TWIN-P1V3R34-20261219 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "memlog.h"

#include <stdio.h>
#include "esp_heap_caps.h"
#include "esp_log.h"

namespace memlog {
static const char* TAG = "mem";
static const unsigned STEP = 4 * 1024;          // a new low counts when it is this much below the last one
static const unsigned LOW_FREE = 32 * 1024;     // warn below this much free internal RAM
static const unsigned LOW_BLOCK = 16 * 1024;    // ... or when the largest internal block is smaller
static unsigned s_low = 0;                      // internal low-water mark at the last report
static unsigned s_rest = 0;                     // free internal RAM at the last rest
static bool s_warned = false;
static int s_ticks = 0;

static unsigned in_free() { return heap_caps_get_free_size(MALLOC_CAP_INTERNAL); }
static unsigned in_block() { return heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL); }
static unsigned in_min() { return heap_caps_get_minimum_free_size(MALLOC_CAP_INTERNAL); }
static unsigned ps_free() { return heap_caps_get_free_size(MALLOC_CAP_SPIRAM); }

static const char* psram(char* b, size_t n) {
    unsigned f = ps_free();
    if (f >= 1024 * 1024) snprintf(b, n, "%u.%u MB", f / (1024 * 1024), (f % (1024 * 1024)) * 10 / (1024 * 1024));
    else snprintf(b, n, "%u KB", f / 1024);
    return b;
}

const char* brief(char* buf, size_t n) {
    char p[16];
    snprintf(buf, n, "internal %u KB, PSRAM %s", in_free() / 1024, psram(p, sizeof(p)));
    return buf;
}

void report(const char* what) {
    char p[16];
    ESP_LOGI(TAG, "%s: internal %u KB free (largest block %u KB, lowest so far %u KB), PSRAM %s free",
             what, in_free() / 1024, in_block() / 1024, in_min() / 1024, psram(p, sizeof(p)));
    s_low = in_min();
    if (!s_rest) s_rest = in_free();
}

void watch() {
    if (++s_ticks < 10) return;                 // every ten seconds
    s_ticks = 0;
    unsigned low = in_min();
    if (s_low && low + STEP <= s_low) {
        ESP_LOGW(TAG, "new low: internal %u KB free at the lowest (was %u KB), largest block now %u KB",
                 low / 1024, s_low / 1024, in_block() / 1024);
        s_low = low;
    }
    bool tight = in_free() < LOW_FREE || in_block() < LOW_BLOCK;
    if (tight && !s_warned)
        ESP_LOGW(TAG, "internal RAM tight: %u KB free, largest block %u KB", in_free() / 1024, in_block() / 1024);
    s_warned = tight;
}

void rest() {
    unsigned f = in_free();
    int d = (int)f - (int)s_rest;
    char p[16];
    ESP_LOGI(TAG, "rest: internal %u KB free (%s%d KB since the last rest), PSRAM %s free",
             f / 1024, d >= 0 ? "+" : "-", (d >= 0 ? d : -d) / 1024, psram(p, sizeof(p)));
    s_rest = f;
}
}  // namespace memlog
