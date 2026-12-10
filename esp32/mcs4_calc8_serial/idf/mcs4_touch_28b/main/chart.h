// MCS4-Twin - touch version: the two load charts of the landscape view, drawn into RGB565 buffers
// Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
//   strip:      the 4004's load over the last seconds; each column one stretch of milliseconds, its
//               height the share of cycles spent outside the scan loop. Without a key: the baseline.
//   histogram:  per class (digits, + - x /, clear) the length of its newest job (bar) and of its
//               longest (tick); for an operation the job that computed it.
// No LVGL calls; labels are the caller's.
#pragma once
#include <stdint.h>

#include "loadlog.h"

namespace chart {

// ms_per_px milliseconds per column, newest at the right; columns on fixed stretches of 4004 time, so
// a measured column never changes as the picture moves on
void strip(uint16_t* buf, int w, int h, const emu::LoadView& v, int ms_per_px);

// returns the full-scale value of the bars in cycles (at least 10 ms); bar i spans the i-th sixth
uint32_t histogram(uint16_t* buf, int w, int h, const emu::LoadView& v);

// load of the last ms milliseconds, 0..100 %
int percent(const emu::LoadView& v, int ms);

}  // namespace chart
