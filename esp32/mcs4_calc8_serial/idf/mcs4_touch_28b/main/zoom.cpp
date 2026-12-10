// MCS4-Twin - touch version: zoom and pan of a picture page with two fingers (start screen)
// Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "zoom.h"

#include <math.h>
#include <string.h>

namespace zoom {

// Tap and double tap as in Android's ViewConfiguration: the second finger must come down within 300 ms
// after the first one left (and not before 40 ms), near the first; the double tap acts as it comes down.
static const int TAP_MOVE = 12;          // px a finger may move and still tap
static const uint32_t TAP_MS = 500;      // longest tap
static const uint32_t DOUBLE_MS = 300;   // first tap up -> second finger down
static const uint32_t DOUBLE_MIN_MS = 40;
static const int DOUBLE_SLOP = 100;      // px between the two taps

static float dist(const Pt& a, const Pt& b) {
    float dx = (float)(a.x - b.x), dy = (float)(a.y - b.y);
    return sqrtf(dx * dx + dy * dy);
}

void View::clamp() {
    if (z_ < 1.0f) z_ = 1.0f;
    if (z_ > ZMAX) z_ = ZMAX;
    float mx = w_ - w_ / z_, my = h_ - h_ / z_;
    if (vx_ < 0) vx_ = 0;
    if (vy_ < 0) vy_ = 0;
    if (vx_ > mx) vx_ = mx;
    if (vy_ > my) vy_ = my;
}

Event View::update(int n, const Pt* p, uint32_t now) {
    Event ev = NONE;
    if (n >= 2) {
        Pt mid = {(int16_t)((p[0].x + p[1].x) / 2), (int16_t)((p[0].y + p[1].y) / 2)};
        float d = dist(p[0], p[1]);
        if (d < 1.0f) d = 1.0f;
        if (mode_ != TWO) {                  // pinch starts: remember the page point between the fingers
            if (mode_ == IDLE) down_ms_ = now;
            mode_ = TWO;
            had_two_ = true;
            d0_ = d;
            z0_ = z_;
            px_ = vx_ + mid.x / z_;
            py_ = vy_ + mid.y / z_;
        } else {
            z_ = z0_ * d / d0_;
            if (z_ < 1.0f) z_ = 1.0f;
            if (z_ > ZMAX) z_ = ZMAX;
            vx_ = px_ - mid.x / z_;          // the same page point stays between the fingers
            vy_ = py_ - mid.y / z_;
            clamp();
            ev = REDRAW;
        }
        last_act_ = now;
        return ev;
    }
    if (n == 1) {
        if (mode_ == IDLE) {                 // finger down
            mode_ = ONE;
            uint32_t gap = now - last_up_;
            bool dbl = last_up_ && gap >= DOUBLE_MIN_MS && gap <= DOUBLE_MS && dist(p[0], tap_at_) <= DOUBLE_SLOP;
            last_up_ = 0;
            down_ = last_ = p[0];
            down_ms_ = now;
            moved_ = had_two_ = false;
            consumed_ = false;
            if (dbl && z_ != 1.0f) {         // double tap: full page at once; this finger then does nothing
                reset();
                consumed_ = true;
                ev = REDRAW;
            }
        } else if (mode_ == TWO) {           // one of two fingers lifted: go on moving, without a jump
            mode_ = ONE;
            last_ = p[0];
        } else {
            if (dist(p[0], down_) > TAP_MOVE) moved_ = true;
            if (!consumed_ && z_ > 1.0f && (p[0].x != last_.x || p[0].y != last_.y)) {
                vx_ -= (p[0].x - last_.x) / z_;
                vy_ -= (p[0].y - last_.y) / z_;
                clamp();
                ev = REDRAW;
            }
            last_ = p[0];
        }
        last_act_ = now;
        return ev;
    }
    if (mode_ != IDLE) {                     // all fingers up
        bool tap = !moved_ && !had_two_ && !consumed_ && now - down_ms_ < TAP_MS;
        mode_ = IDLE;
        last_act_ = now;
        if (z_ < 1.03f && z_ != 1.0f) {      // let a pinch that ends near full page snap to it
            reset();
            ev = REDRAW;
        }
        if (tap) {
            if (z_ == 1.0f) return CLOSE;
            last_up_ = now;                  // a second finger soon after makes it a double tap
            tap_at_ = down_;
        }
        return ev == NONE ? REDRAW : ev;     // the fingers left: time for the fine picture
    }
    return NONE;
}

static inline uint16_t px(const uint8_t* src, int stride, int x, int y) {
    const uint8_t* q = src + y * stride + x * 2;
    return (uint16_t)(q[0] | q[1] << 8);
}

void render(uint16_t* dst, int w, int h, const uint8_t* src, int stride, const View& v, bool smooth) {
    const int sw = 2 * w, sh = 2 * h;
    if (v.z() == 1.0f) {                     // full page: 2:1 average of four pixels
        for (int y = 0; y < h; y++) {
            const uint8_t* r0 = src + (2 * y) * stride;
            const uint8_t* r1 = r0 + stride;
            uint16_t* d = dst + y * w;
            for (int x = 0; x < w; x++) {
                uint16_t a = (uint16_t)(r0[4 * x] | r0[4 * x + 1] << 8), b = (uint16_t)(r0[4 * x + 2] | r0[4 * x + 3] << 8);
                uint16_t c = (uint16_t)(r1[4 * x] | r1[4 * x + 1] << 8), e = (uint16_t)(r1[4 * x + 2] | r1[4 * x + 3] << 8);
                int rr = ((a >> 11) + (b >> 11) + (c >> 11) + (e >> 11) + 2) >> 2;
                int gg = (((a >> 5) & 63) + ((b >> 5) & 63) + ((c >> 5) & 63) + ((e >> 5) & 63) + 2) >> 2;
                int bb = ((a & 31) + (b & 31) + (c & 31) + (e & 31) + 2) >> 2;
                d[x] = (uint16_t)(rr << 11 | gg << 5 | bb);
            }
        }
        return;
    }
    // source pixel of screen pixel s: 2 * (v + (s + 0.5) / z) - 0.5, in 16.16 fixed point
    const float k = 2.0f / v.z();
    const int32_t step = (int32_t)(k * 65536.0f);
    const int32_t x0 = (int32_t)((2.0f * v.vx() + 0.5f * k - 0.5f) * 65536.0f);
    const int32_t y0 = (int32_t)((2.0f * v.vy() + 0.5f * k - 0.5f) * 65536.0f);
    if (!smooth) {
        static int16_t col[1024];
        for (int x = 0; x < w && x < 1024; x++) {
            int c = (x0 + x * step + 32768) >> 16;
            col[x] = (int16_t)(c < 0 ? 0 : c >= sw ? sw - 1 : c);
        }
        for (int y = 0; y < h; y++) {
            int r = (y0 + y * step + 32768) >> 16;
            r = r < 0 ? 0 : r >= sh ? sh - 1 : r;
            const uint16_t* row = (const uint16_t*)(src + r * stride);
            uint16_t* d = dst + y * w;
            for (int x = 0; x < w; x++) {
                const uint8_t* q = (const uint8_t*)(row + col[x]);
                d[x] = (uint16_t)(q[0] | q[1] << 8);
            }
        }
        return;
    }
    for (int y = 0; y < h; y++) {
        int32_t fy = y0 + y * step;
        if (fy < 0) fy = 0;
        int ry = fy >> 16, wy = (fy >> 8) & 255;
        if (ry >= sh - 1) ry = sh - 2, wy = 255;
        uint16_t* d = dst + y * w;
        for (int x = 0; x < w; x++) {
            int32_t fx = x0 + x * step;
            if (fx < 0) fx = 0;
            int rx = fx >> 16, wx = (fx >> 8) & 255;
            if (rx >= sw - 1) rx = sw - 2, wx = 255;
            uint16_t a = px(src, stride, rx, ry), b = px(src, stride, rx + 1, ry);
            uint16_t c = px(src, stride, rx, ry + 1), e = px(src, stride, rx + 1, ry + 1);
            int w00 = (256 - wx) * (256 - wy), w01 = wx * (256 - wy), w10 = (256 - wx) * wy, w11 = wx * wy;
            int rr = ((a >> 11) * w00 + (b >> 11) * w01 + (c >> 11) * w10 + (e >> 11) * w11 + 32768) >> 16;
            int gg = (((a >> 5) & 63) * w00 + ((b >> 5) & 63) * w01 + ((c >> 5) & 63) * w10 + ((e >> 5) & 63) * w11 +
                      32768) >> 16;
            int bb = ((a & 31) * w00 + (b & 31) * w01 + (c & 31) * w10 + (e & 31) * w11 + 32768) >> 16;
            d[x] = (uint16_t)(rr << 11 | gg << 5 | bb);
        }
    }
}

}  // namespace zoom
