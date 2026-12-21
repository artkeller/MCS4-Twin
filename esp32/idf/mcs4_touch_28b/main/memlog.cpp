// MCS4-Twin - touch version: memory in the console log (see memlog.h)
// Version: P1V3R63 | Magic: MCS4TWIN-P1V3R63-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "memlog.h"

#include <stdarg.h>
#include <stdio.h>
#include "esp_flash.h"
#include "esp_heap_caps.h"
#include "esp_image_format.h"
#include "esp_log.h"
#include "esp_ota_ops.h"
#include "esp_psram.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace memlog {
static const char* TAG = "mem";

// log one line whose format the compiler checks against its arguments (ESP_LOGx does not check)
__attribute__((format(printf, 2, 3))) static void logf_(char lvl, const char* fmt, ...) {
    char line[320];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(line, sizeof(line), fmt, ap);
    va_end(ap);
    if (lvl == 'W') ESP_LOGW(TAG, "%s", line);
    else ESP_LOGI(TAG, "%s", line);
}
#define LOGF(lvl, ...) logf_(#lvl[0], __VA_ARGS__)
static const unsigned STEP = 4 * 1024;          // a new low counts when it is this much below the last one
static const unsigned LOW_FREE = 32 * 1024;     // warn below this much free internal RAM
static const unsigned LOW_BLOCK = 16 * 1024;    // ... or when the largest internal block is smaller
static const unsigned LOW_STACK = 512;          // warn when a stack has fewer bytes never used

struct Task { const char* name; unsigned size; };
static const Task TASKS[] = {{"main", CONFIG_ESP_MAIN_TASK_STACK_SIZE}, {"mcs4", 6144}, {"sound", 2560}};

static unsigned s_low = 0, s_ps_low = 0, s_rest = 0, s_stack_warned = 0;
static bool s_warned = false;
static int s_ticks = 0;

static unsigned freeb(uint32_t caps) { return heap_caps_get_free_size(caps); }
static unsigned block(uint32_t caps) { return heap_caps_get_largest_free_block(caps); }
static unsigned lowest(uint32_t caps) { return heap_caps_get_minimum_free_size(caps); }
static unsigned total(uint32_t caps) { return heap_caps_get_total_size(caps); }

static const char* sz(char* b, size_t n, unsigned v) {     // 812 B, 141 KB, 6.1 MB
    if (v >= 1024 * 1024) snprintf(b, n, "%u.%u MB", v >> 20, ((v & 0xFFFFF) * 10) >> 20);
    else if (v >= 1024) snprintf(b, n, "%u KB", v >> 10);
    else snprintf(b, n, "%u B", v);
    return b;
}

void flash() {
    uint32_t chip = 0;
    esp_flash_get_size(nullptr, &chip);
    const esp_partition_t* app = esp_ota_get_running_partition();
    esp_image_metadata_t meta = {};
    esp_partition_pos_t pos = {app ? app->address : 0, app ? app->size : 0};
    bool img = app && esp_image_get_metadata(&pos, &meta) == ESP_OK;
    char a[16], b[16], c[16];
    if (img)
        LOGF(I, "flash: chip %s, app partition %s, image %s (%u %% of the partition)", sz(a, 16, chip),
                 sz(b, 16, app->size), sz(c, 16, meta.image_len), (unsigned)(meta.image_len * 100ULL / app->size));
    else
        LOGF(I, "flash: chip %s, app partition %s", sz(a, 16, chip), sz(b, 16, app ? app->size : 0));
    // The PSRAM chip is larger than the PSRAM heap: at boot the firmware copies its code and constants from
    // flash into PSRAM and runs from there (CONFIG_SPIRAM_XIP_FROM_PSRAM), so that part is taken before the
    // heap starts. Nothing is missing; the split is logged once so the later lines read right.
    unsigned ps = esp_psram_get_size(), heap = total(MALLOC_CAP_SPIRAM);
    if (ps)
        LOGF(I, "PSRAM: chip %s = %s firmware code and constants (copied from flash, run from PSRAM) + %s heap; "
                "the lines below count the heap only", sz(a, 16, ps), sz(b, 16, ps > heap ? ps - heap : 0), sz(c, 16, heap));
}

void report(const char* what) {
    // Every line is formatted with snprintf first: the compiler checks its format against the arguments
    // (ESP_LOGI does not - release 35 of P1V3 crashed on a missing argument), then logged as one string.
    char a[16], b[16], c[16], d[16], e[16], f[16], g[16], h[16], i[16], j[16], line[320];
    const uint32_t C_IN = MALLOC_CAP_INTERNAL, C_PS = MALLOC_CAP_SPIRAM;   // (PS is a register name in the Xtensa headers)
    snprintf(line, sizeof(line), "%s: internal %s free of %s (largest block %s, lowest since start %s) | DMA-capable %s | "
             "PSRAM heap %s free of %s (largest block %s, lowest since start %s) | RTC %s", what,
             sz(a, 16, freeb(C_IN)), sz(b, 16, total(C_IN)), sz(c, 16, block(C_IN)), sz(d, 16, lowest(C_IN)),
             sz(e, 16, freeb(MALLOC_CAP_DMA)), sz(f, 16, freeb(C_PS)), sz(g, 16, total(C_PS)), sz(h, 16, block(C_PS)),
             sz(i, 16, lowest(C_PS)), sz(j, 16, freeb(MALLOC_CAP_RTCRAM)));
    LOGF(I, "%s", line);
    s_low = lowest(C_IN);
    s_ps_low = lowest(C_PS);
    if (!s_rest) s_rest = freeb(C_IN);
}

void stacks(const char* what) {
    char line[160];
    int n = 0;
    for (const Task& t : TASKS) {
        TaskHandle_t h = xTaskGetHandle(t.name);
        if (!h) continue;
        unsigned left = uxTaskGetStackHighWaterMark(h);        // bytes on ESP-IDF
        n += snprintf(line + n, sizeof(line) - n, "%s%s used %u of %u B", n ? ", " : "", t.name, t.size - left, t.size);
    }
    // the task stacks are in internal RAM, not in PSRAM; "used" is the deepest point since the start
    LOGF(I, "%s: task stacks (internal RAM), deepest use so far - %s", what, n ? line : "no task found");
}

const char* brief(char* buf, size_t n) {
    char a[16], b[16];
    snprintf(buf, n, "internal %s, PSRAM %s", sz(a, 16, freeb(MALLOC_CAP_INTERNAL)), sz(b, 16, freeb(MALLOC_CAP_SPIRAM)));
    return buf;
}

void watch() {
    if (++s_ticks < 10) return;                 // every ten seconds
    s_ticks = 0;
    char a[16], b[16], c[16];
    unsigned low = lowest(MALLOC_CAP_INTERNAL);
    if (s_low && low + STEP <= s_low) {
        LOGF(W, "new low: internal %s free at the lowest (was %s), largest block now %s",
                 sz(a, 16, low), sz(b, 16, s_low), sz(c, 16, block(MALLOC_CAP_INTERNAL)));
        s_low = low;
    }
    unsigned plow = lowest(MALLOC_CAP_SPIRAM);
    if (s_ps_low && plow + 64 * 1024 <= s_ps_low) {
        LOGF(W, "new low: PSRAM %s free at the lowest (was %s)", sz(a, 16, plow), sz(b, 16, s_ps_low));
        s_ps_low = plow;
    }
    unsigned fr = freeb(MALLOC_CAP_INTERNAL), bl = block(MALLOC_CAP_INTERNAL);
    bool tight = fr < LOW_FREE || bl < LOW_BLOCK;
    if (tight && !s_warned) LOGF(W, "internal RAM tight: %s free, largest block %s", sz(a, 16, fr), sz(b, 16, bl));
    s_warned = tight;
    for (unsigned k = 0; k < sizeof(TASKS) / sizeof(TASKS[0]); k++) {
        TaskHandle_t h = xTaskGetHandle(TASKS[k].name);
        if (!h || (s_stack_warned & (1u << k))) continue;
        unsigned left = uxTaskGetStackHighWaterMark(h);
        if (left < LOW_STACK) {
            LOGF(W, "stack of %s nearly used up: %u of %u bytes never used", TASKS[k].name, left, TASKS[k].size);
            s_stack_warned |= 1u << k;
        }
    }
}

void rest() {
    unsigned f = freeb(MALLOC_CAP_INTERNAL);
    int d = (int)f - (int)s_rest;
    char a[16], b[16], c[16];
    LOGF(I, "rest: internal %s free (%c%s since the last rest), PSRAM %s free", sz(a, 16, f), d >= 0 ? '+' : '-',
             sz(b, 16, (unsigned)(d >= 0 ? d : -d)), sz(c, 16, freeb(MALLOC_CAP_SPIRAM)));
    s_rest = f;
    stacks("rest");
}
}  // namespace memlog
