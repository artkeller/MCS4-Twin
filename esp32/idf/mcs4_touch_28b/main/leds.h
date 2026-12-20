// MCS4-Twin - the calculators' LED displays drawn as in the twin: hex dot-matrix displays with latch
// (CALC8, CALC8S) and multiplexed seven-segment digits with afterglow (CALC7, CALC7-10E), deep red
// Version: P1V3R54 | Magic: MCS4TWIN-P1V3R54-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// A plain rasteriser into an RGB565 buffer (anti-aliased dots and segments), no LVGL inside, so the
// board and the PC test draw exactly the same pixels. Fonts, segment shapes and colours are those of
// py/mcs4/render.py and py/mcs4/twin_page.html.
#pragma once
#include <stdint.h>

#include "emu.h"

namespace leds {

static const int W = 460;    // pixels
static const int H = 96;

// Fonts of the hex displays of CALC8 and CALC8S, as in the twin (py/mcs4/render.py)
enum Font { F5X7 = 0, F4X7 = 1, FHP = 2 };   // FHP: the HP 5082-7000 of 1969, A-F in its style

// Draws the frame into buf (W x H, RGB565).
void draw(uint16_t* buf, const emu::Frame& f, Font font);

// True if two frames give the same picture (glow compared in steps, so a steady display is not redrawn).
bool same(const emu::Frame& a, const emu::Frame& b);

}  // namespace leds
