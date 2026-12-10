// MCS4-Twin - touch version: the two load charts of the landscape view, drawn into RGB565 buffers
// Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "chart.h"

namespace chart {

static inline uint16_t rgb(uint32_t c) {
    return (uint16_t)(((c >> 19) & 0x1F) << 11 | ((c >> 10) & 0x3F) << 5 | ((c >> 3) & 0x1F));
}

static const uint32_t BG = 0x0C0C0E, GRID = 0x26262B, BASE = 0x5A5A62, LOAD = 0xFF2A1C, LOAD_DIM = 0x7C1A12,
                      MAXTICK = 0xE4E4E6;
static const float CYCLES_PER_MS = 92.5f;

static void fill(uint16_t* buf, int w, int h, uint32_t c) {
    uint16_t p = rgb(c);
    for (int i = 0; i < w * h; i++) buf[i] = p;
}

static void hline(uint16_t* buf, int w, int y, int x0, int x1, uint32_t c) {
    uint16_t p = rgb(c);
    for (int x = x0; x < x1; x++) buf[y * w + x] = p;
}

void strip(uint16_t* buf, int w, int h, const emu::LoadView& v, int ms_per_px) {
    fill(buf, w, h, BG);
    for (int q = 1; q < 4; q++) hline(buf, w, (h - 1) - (h - 2) * q / 4, 0, w, GRID);   // 25, 50, 75 %
    hline(buf, w, 0, 0, w, GRID);                                                      // 100 %
    uint16_t hot = rgb(LOAD), warm = rgb(LOAD_DIM);
    // Columns sit on fixed stretches of 4004 time (0-9 ms, 10-19 ms, ...), not counted back from now:
    // a column once measured never changes, the picture only moves on by whole columns. The column at
    // the right is the stretch now running.
    const int64_t first = (int64_t)v.now_ms + 1 - emu::LOAD_MS;    // 4004 ms of v.ms[0]
    const int64_t newest = (int64_t)v.now_ms / ms_per_px;           // stretch of the right column
    for (int x = 0; x < w; x++) {
        int64_t b = newest - (w - 1 - x);
        if (b < 0) continue;
        uint32_t sum = 0;
        uint8_t peak = 0;
        for (int64_t m = b * ms_per_px; m < (b + 1) * ms_per_px; m++) {
            int64_t i = m - first;
            if (i < 0 || i >= emu::LOAD_MS) continue;
            sum += v.ms[i];
            if (v.ms[i] > peak) peak = v.ms[i];
        }
        if (!sum) continue;
        // body: the share over the column; a faint cap up to the busiest single millisecond in it
        int hb = (int)((float)sum / (CYCLES_PER_MS * ms_per_px) * (h - 2) + 0.5f);
        int hp = (int)((float)peak / CYCLES_PER_MS * (h - 2) + 0.5f);
        if (hb < 1) hb = 1;
        if (hp > h - 2) hp = h - 2;
        if (hb > hp) hp = hb;
        for (int y = 0; y < hp; y++) buf[(h - 2 - y) * w + x] = y < hb ? hot : warm;
    }
    hline(buf, w, h - 1, 0, w, BASE);                          // the baseline: the scan loop
}

uint32_t histogram(uint16_t* buf, int w, int h, const emu::LoadView& v) {
    fill(buf, w, h, BG);
    uint32_t top = (uint32_t)(10 * CYCLES_PER_MS);              // at least 10 ms full scale
    for (int c = 0; c < emu::KEY_CLASSES; c++)
        if (v.cls_max[c] > top) top = v.cls_max[c];
    for (int q = 1; q <= 4; q++) hline(buf, w, (h - 1) - (h - 1) * q / 4, 0, w, GRID);
    uint16_t bar = rgb(LOAD), tick = rgb(MAXTICK);
    int slot = w / emu::KEY_CLASSES;
    for (int c = 0; c < emu::KEY_CLASSES; c++) {
        int x0 = c * slot + slot / 5, x1 = (c + 1) * slot - slot / 5;
        if (v.cls_count[c]) {
            int hb = (int)((uint64_t)v.cls_last[c] * (h - 2) / top);
            if (hb < 2) hb = 2;
            for (int y = 0; y < hb; y++)
                for (int x = x0; x < x1; x++) buf[(h - 2 - y) * w + x] = bar;
            int hm = (int)((uint64_t)v.cls_max[c] * (h - 2) / top);
            if (hm < 2) hm = 2;
            for (int x = x0 - 2; x < x1 + 2; x++)
                if (x >= 0 && x < w) buf[(h - 2 - hm) * w + x] = tick;
        }
    }
    hline(buf, w, h - 1, 0, w, BASE);
    return top;
}

int percent(const emu::LoadView& v, int ms) {
    if (ms > emu::LOAD_MS) ms = emu::LOAD_MS;
    uint32_t sum = 0;
    for (int i = emu::LOAD_MS - ms; i < emu::LOAD_MS; i++) sum += v.ms[i];
    int p = (int)((float)sum * 100.0f / (CYCLES_PER_MS * ms) + 0.5f);
    return p > 100 ? 100 : p;
}

}  // namespace chart
