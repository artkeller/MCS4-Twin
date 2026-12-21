// MCS4-Twin - the calculators' LED displays drawn as in the twin
// Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "leds.h"

#include <math.h>
#include <stdlib.h>
#include <string.h>

namespace leds {

// colours of the twin: lit LED, dark LED, display window
static const uint32_t ON = 0xFF2A1C, OFF = 0x2B0606, BG = 0x170303;

// 0-9, A-F as in py/mcs4/render.py: rows of 5 or 4 dots, X = lit (original designs in the style of the time)
static const char* FONT_5X7[16] = {
    ".XXX.X...XX..XXX.X.XXX..XX...X.XXX.", "..X...XX....X....X....X....X...XXX.",
    ".XXX.X...X....X...X...X...X...XXXXX", ".XXX.X...X....X..XX.....XX...X.XXX.",
    "...X...XX..X.X.X..X.XXXXX...X....X.", "XXXXXX....XXXX.....X....XX...X.XXX.",
    "..XX..X...X....XXXX.X...XX...X.XXX.", "XXXXX....X...X...X...X....X....X...",
    ".XXX.X...XX...X.XXX.X...XX...X.XXX.", ".XXX.X...XX...X.XXXX....X...X..XX..",
    ".XXX.X...XX...XXXXXXX...XX...XX...X", "XXXX.X...XX...XXXXX.X...XX...XXXXX.",
    ".XXX.X...XX....X....X....X...X.XXX.", "XXXX.X...XX...XX...XX...XX...XXXXX.",
    "XXXXXX....X....XXXX.X....X....XXXXX", "XXXXXX....X....XXXX.X....X....X....",
};
static const char* FONT_4X7[16] = {
    ".XX.X..XX..XX..XX..XX..X.XX.", "..X..XX...X...X...X...X..XXX", ".XX.X..X...X..X..X..X...XXXX",
    ".XX.X..X...X.XX....XX..X.XX.", "...X..XX.X.XX..XXXXX...X...X", "XXXXX...XXX....X...XX..X.XX.",
    ".XX.X...X...XXX.X..XX..X.XX.", "XXXX...X...X..X..X...X...X..", ".XX.X..XX..X.XX.X..XX..X.XX.",
    ".XX.X..XX..X.XXX...X...X.XX.", ".XX.X..XX..XXXXXX..XX..XX..X", "XXX.X..XX..XXXX.X..XX..XXXX.",
    ".XX.X..XX...X...X...X..X.XX.", "XXX.X..XX..XX..XX..XX..XXXX.", "XXXXX...X...XXX.X...X...XXXX",
    "XXXXX...X...XXX.X...X...X...",
};

// HP 5082-7000 (1969): numerals as in the Hewlett-Packard Journal, February 1969, Fig. 2 - only the outline
// of a 5 x 7 field lights; A-F our own design in the same style (py/mcs4/render.py, FONT_HP)
static const char* FONT_HP[16] = {
    ".XXX.X...XX...XX...XX...XX...X.XXX.", "...X....X....X....X....X....X....X.",
    ".XXX.X...X....X.XXX.X....X....XXXXX", ".XXX.X...X....X..XX.....XX...X.XXX.",
    "...X.X..X.X..X.XXXXX...X....X....X.", "XXXXXX....X....XXXX.....XX...X.XXX.",
    ".XXX.X....X....XXXX.X...XX...X.XXX.", "XXXXX....X....X...X....X....X....X.",
    ".XXX.X...XX...X.XXX.X...XX...X.XXX.", ".XXX.X...XX...X.XXXX....X....X.XXX.",
    ".XXX.X...XX...XXXXXXX...XX...XX...X", "XXXX.X...XX...XXXXX.X...XX...XXXXX.",
    ".XXX.X...XX....X....X....X...X.XXX.", "XXXX.X...XX...XX...XX...XX...XXXXX.",
    "XXXXXX....X....XXXX.X....X....XXXXX", "XXXXXX....X....XXXX.X....X....X....",
};

// seven-segment shapes in a 40 x 70 cell (twin_page.html), segments a..g
static const float SEG[7][6][2] = {
    {{8, 4}, {34, 4}, {30, 9}, {12, 9}},
    {{35, 5}, {37, 33}, {32, 31}, {31, 10}},
    {{37, 37}, {35, 65}, {30, 60}, {32, 39}},
    {{6, 66}, {34, 66}, {30, 61}, {10, 61}},
    {{5, 65}, {3, 37}, {8, 39}, {10, 60}},
    {{3, 33}, {7, 5}, {12, 10}, {8, 31}},
    {{6, 35}, {10, 32}, {32, 32}, {34, 35}, {30, 38}, {10, 38}},
};
static const int SEGN[7] = {4, 4, 4, 4, 4, 4, 6};

// ---- pixels ---------------------------------------------------------------------------------
static inline uint16_t rgb565(uint32_t c) {
    return (uint16_t)(((c >> 8) & 0xF800) | ((c >> 5) & 0x07E0) | ((c >> 3) & 0x001F));
}

static inline void blend(uint16_t* p, uint32_t c, float a) {
    if (a <= 0) return;
    if (a >= 1) {
        *p = rgb565(c);
        return;
    }
    uint16_t d = *p;
    int dr = (d >> 11) << 3, dg = ((d >> 5) & 63) << 2, db = (d & 31) << 3;
    // the colour's parts as int: unsigned minus a larger int would wrap round (stray bright pixels where a
    // darker colour is blended over a lighter one - the corners of the CALC8 modules, release 65 of P1V3)
    const int cr = (int)((c >> 16) & 255), cg = (int)((c >> 8) & 255), cb = (int)(c & 255);
    int r = (int)(dr + (cr - dr) * a), g = (int)(dg + (cg - dg) * a), b = (int)(db + (cb - db) * a);
    *p = (uint16_t)(((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3));
}

static void fill(uint16_t* buf, uint32_t c) {
    uint16_t v = rgb565(c);
    for (int i = 0; i < W * H; i++) buf[i] = v;
}

static void rect(uint16_t* buf, float x, float y, float w, float h, uint32_t c) {
    for (int py = (int)y; py < (int)ceilf(y + h) && py < H; py++)
        for (int px = (int)x; px < (int)ceilf(x + w) && px < W; px++)
            if (px >= 0 && py >= 0) buf[py * W + px] = rgb565(c);
}

static void dot(uint16_t* buf, float cx, float cy, float r, uint32_t c, float alpha = 1) {
    for (int py = (int)(cy - r - 1); py <= (int)(cy + r + 1); py++)
        for (int px = (int)(cx - r - 1); px <= (int)(cx + r + 1); px++) {
            if (px < 0 || py < 0 || px >= W || py >= H) continue;
            float d = sqrtf((px + 0.5f - cx) * (px + 0.5f - cx) + (py + 0.5f - cy) * (py + 0.5f - cy));
            float a = r + 0.5f - d;
            blend(&buf[py * W + px], c, (a > 1 ? 1 : a) * alpha);
        }
}

// convex polygons: point inside, distance to the edge (for the glow)
static bool inside(const float (*p)[2], int n, float x, float y) {
    for (int i = 0; i < n; i++) {
        const float* a = p[i];
        const float* b = p[(i + 1) % n];
        if ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) < 0) return false;
    }
    return true;
}

static float edge_dist(const float (*p)[2], int n, float x, float y) {
    float best = 1e9f;
    for (int i = 0; i < n; i++) {
        float ax = p[i][0], ay = p[i][1], bx = p[(i + 1) % n][0], by = p[(i + 1) % n][1];
        float vx = bx - ax, vy = by - ay, t = ((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy);
        t = t < 0 ? 0 : (t > 1 ? 1 : t);
        float dx = ax + t * vx - x, dy = ay + t * vy - y, d = sqrtf(dx * dx + dy * dy);
        if (d < best) best = d;
    }
    return best;
}

// ---- CALC8, CALC8S: eight dot-matrix modules on a perforated board, as in the twin --------------
// The twin (twin_page.html, drawDisplay): a board with a red rail at the top and a blue one at the bottom; on it eight modules of their own - a dark package with a red window over the LEDs, fed from
// behind through DIL pins that are not seen from the front - and a single bar for the minus sign.
static const uint32_t BOARD = 0x0F1A14, RAIL_RED = 0x5A2622, RAIL_BLUE = 0x223A5C;   // held back: no room for show here
static const uint32_t PKG = 0x1C1C1F, PKG_EDGE = 0x3A3A40, WINDOW = 0x220505, M_OFF = 0x3A0808;

// rounded rectangle, anti-aliased corners
static void rrect(uint16_t* buf, float x, float y, float w, float h, float r, uint32_t c) {
    for (int py = (int)y; py < (int)ceilf(y + h) && py < H; py++)
        for (int px = (int)x; px < (int)ceilf(x + w) && px < W; px++) {
            if (px < 0 || py < 0) continue;
            float cx = px + 0.5f, cy = py + 0.5f;
            float qx = cx < x + r ? x + r - cx : (cx > x + w - r ? cx - (x + w - r) : 0);
            float qy = cy < y + r ? y + r - cy : (cy > y + h - r ? cy - (y + h - r) : 0);
            float a = (qx > 0 && qy > 0) ? r + 0.5f - sqrtf(qx * qx + qy * qy) : 1;
            blend(&buf[py * W + px], c, a > 1 ? 1 : a);
        }
}

// package and window; returns the window's top left
static void module(uint16_t* buf, float x, float y, float w, float h, float* wx, float* wy) {
    rrect(buf, x, y, w, h, 3, PKG_EDGE);
    rrect(buf, x + 1, y + 1, w - 2, h - 2, 2.5f, PKG);
    rrect(buf, x + 3, y + 3, w - 6, h - 6, 1.5f, WINDOW);
    *wx = x + 3;
    *wy = y + 3;
}

static void draw_matrix(uint16_t* buf, const emu::Frame& f, Font font) {
    const int cols = font == F4X7 ? 4 : 5;
    const char* const* glyphs = font == F4X7 ? FONT_4X7 : (font == FHP ? FONT_HP : FONT_5X7);
    fill(buf, BOARD);                                        // the board
    rect(buf, 8, 4, W - 16, 1, RAIL_RED);
    rect(buf, 8, H - 5, W - 16, 1, RAIL_BLUE);
    // geometry: pitch P from the width (lamp 22 + 6, gaps 5, 6 px of package and window per module side)
    const float LAMP = 22, LGAP = 6, GAP = 5, PAD = 6;
    float P = (W - 16 - LAMP - LGAP - 7 * GAP - 8 * 2 * PAD) / (8 * cols);
    if (P > 7.6f) P = 7.6f;
    const float R = P * 0.37f, mw = cols * P + 2 * PAD, mh = 7 * P + 2 * PAD;
    const float total = LAMP + LGAP + 8 * mw + 7 * GAP, x0 = (W - total) / 2, y0 = (H - mh) / 2;
    float wx, wy;
    module(buf, x0, y0, LAMP, mh, &wx, &wy);                 // the minus sign: one bar of its own
    rrect(buf, wx + 3, wy + (mh - 6) / 2 - 5, LAMP - 12, 5, 1.5f, f.minus ? ON : M_OFF);
    for (int n = 0; n < 8; n++) {
        const char* g = glyphs[f.latch[7 - n] & 15];
        module(buf, x0 + LAMP + LGAP + n * (mw + GAP), y0, mw, mh, &wx, &wy);
        for (int y = 0; y < 7; y++)
            for (int x = 0; x < cols; x++)
                dot(buf, wx + 3 + x * P + P / 2, wy + 3 + y * P + P / 2, R, g[y * cols + x] == 'X' ? ON : M_OFF);
    }
}

// ---- CALC7 and CALC7-10E: multiplexed seven-segment digits with afterglow ----------------------
// The shapes never change, so their anti-aliased masks and the picture of all dark segments are made
// once per digit count (nine for CALC7, fourteen for CALC7-10E); a frame then only copies that picture
// and blends the lit segments over it. Digits sit on whole pixels, so one set of masks serves all.
struct Mask {
    int x, y, w, h;             // relative to the digit's origin
    uint8_t* core;              // coverage of the shape, 0..255
    uint8_t* lit;               // coverage including the glow around it
};
struct Seven {
    Mask mask[8];               // segments a..g, decimal point
    uint16_t* dark;             // all digits dark, in the window colour
    int n, cw, ox, oy;          // digit count, pitch and origin
};
static Seven s_seven[2];        // [0] nine digits, [1] fourteen
static float s_sc;              // scale of the set being prepared (make_mask)

static void make_mask(Mask& m, const float (*p)[2], int n, bool round_dot, float r) {
    float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f;
    for (int i = 0; i < n; i++) {
        x0 = fminf(x0, p[i][0]);
        x1 = fmaxf(x1, p[i][0]);
        y0 = fminf(y0, p[i][1]);
        y1 = fmaxf(y1, p[i][1]);
    }
    const float halo = 7 * s_sc;
    m.x = (int)floorf(x0 - halo) - 1;
    m.y = (int)floorf(y0 - halo) - 1;
    m.w = (int)ceilf(x1 + halo) + 2 - m.x;
    m.h = (int)ceilf(y1 + halo) + 2 - m.y;
    m.core = (uint8_t*)malloc((size_t)m.w * m.h);
    m.lit = (uint8_t*)malloc((size_t)m.w * m.h);
    float q[6][2] = {};
    float area = 0;
    for (int i = 0; i < n; i++) area += p[i][0] * p[(i + 1) % n][1] - p[(i + 1) % n][0] * p[i][1];
    for (int i = 0; i < n; i++) {
        int j = area > 0 ? i : n - 1 - i;
        q[i][0] = p[j][0];
        q[i][1] = p[j][1];
    }
    for (int py = 0; py < m.h; py++)
        for (int px = 0; px < m.w; px++) {
            float cx = m.x + px, cy = m.y + py, a, d;
            if (round_dot) {
                d = sqrtf((cx + 0.5f - p[0][0]) * (cx + 0.5f - p[0][0]) + (cy + 0.5f - p[0][1]) * (cy + 0.5f - p[0][1]));
                a = r + 0.5f - d;
                a = a < 0 ? 0 : (a > 1 ? 1 : a);
                d = d - r;
            } else {
                int hits = 0;
                for (int sy = 0; sy < 4; sy++)
                    for (int sx = 0; sx < 4; sx++) hits += inside(q, n, cx + (sx + 0.5f) / 4, cy + (sy + 0.5f) / 4);
                a = hits / 16.0f;
                d = hits ? 0 : edge_dist(q, n, cx + 0.5f, cy + 0.5f);
            }
            float g = (a == 0 && d < halo) ? 0.32f * (1 - d / halo) * (1 - d / halo) : 0;
            m.core[py * m.w + px] = (uint8_t)(a * 255 + 0.5f);
            m.lit[py * m.w + px] = (uint8_t)((a > g ? a : g) * 255 + 0.5f);
        }
}

static void put(uint16_t* buf, const Mask& m, int ox, int oy, const uint8_t* alpha, uint32_t c, float k) {
    for (int py = 0; py < m.h; py++) {
        int y = oy + m.y + py;
        if (y < 0 || y >= H) continue;
        for (int px = 0; px < m.w; px++) {
            int x = ox + m.x + px;
            uint8_t a = alpha[py * m.w + px];
            if (a && x >= 0 && x < W) blend(&buf[y * W + x], c, a / 255.0f * k);
        }
    }
}

static void prepare_seven(Seven& sv, int n) {
    const float tw = 24 + n * 52;
    s_sc = fminf((W - 4) / tw, H / 80.0f);
    sv.n = n;
    sv.cw = (int)lroundf(52 * s_sc);
    sv.ox = (W - n * sv.cw) / 2;
    sv.oy = (int)lroundf((H - 72 * s_sc) / 2);
    Mask* mk = sv.mask;
    for (int b = 0; b < 7; b++) {
        float q[6][2] = {};
        for (int k = 0; k < SEGN[b]; k++) {
            q[k][0] = SEG[b][k][0] * s_sc;
            q[k][1] = SEG[b][k][1] * s_sc;
        }
        make_mask(mk[b], q, SEGN[b], false, 0);
    }
    float c[1][2] = {{43 * s_sc, 64 * s_sc}};
    make_mask(mk[7], c, 1, true, 3.4f * s_sc);
    sv.dark = (uint16_t*)malloc((size_t)W * H * 2);
    fill(sv.dark, BG);
    for (int d = 0; d < n; d++)
        for (int b = 0; b < 8; b++) put(sv.dark, mk[b], sv.ox + d * sv.cw, sv.oy, mk[b].core, OFF, 1);
}

static void draw_seven(uint16_t* buf, const emu::Frame& f) {
    Seven& sv = s_seven[f.digits > 9 ? 1 : 0];
    if (!sv.dark) prepare_seven(sv, f.digits > 9 ? 14 : 9);
    memcpy(buf, sv.dark, (size_t)W * H * 2);
    for (int d = 0; d < sv.n; d++) {
        int i = sv.n - 1 - d;
        float g = f.glow[i] / 255.0f;
        if (g <= 0) continue;
        for (int b = 0; b < 8; b++)
            if ((f.seg[i] >> b) & 1) put(buf, sv.mask[b], sv.ox + d * sv.cw, sv.oy, sv.mask[b].lit, ON, g);
    }
}

void draw(uint16_t* buf, const emu::Frame& f, Font font) {
    if (f.digits) {
        draw_seven(buf, f);
        return;
    }
    fill(buf, BG);
    draw_matrix(buf, f, font);
}

bool same(const emu::Frame& a, const emu::Frame& b) {
    if (a.fw != b.fw || a.minus != b.minus || a.digits != b.digits || memcmp(a.latch, b.latch, 8) ||
        memcmp(a.seg, b.seg, sizeof a.seg))
        return false;
    for (int i = 0; i < emu::MAX_DIGITS; i++)
        if (a.glow[i] / 32 != b.glow[i] / 32) return false;
    return true;
}

}  // namespace leds
