// MCS4-Twin - touch version: zoom and pan of a picture page with two fingers (start screen)
// Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// No LVGL and no board calls: the caller feeds the finger positions and gets back what to do, and
// render() fills a panel-sized RGB565 buffer from a page held at twice the panel's resolution. So the
// same code runs on the board and in the PC test.
//   two fingers: zoom 1x..3x, the point between the fingers stays under them
//   one finger:  move the page when zoomed in
//   tap:         at full-page view closes the page; when zoomed in, a double tap returns to full page
//                (Android's rule: second finger down within 300 ms of the first one's release)
#pragma once
#include <stdint.h>

namespace zoom {

static const float ZMAX = 3.0f;

struct Pt {
    int16_t x, y;
};

enum Event { NONE = 0, REDRAW = 1, CLOSE = 2 };

class View {
public:
    View(int w, int h) : w_(w), h_(h) {}
    // fingers: n points (0, 1 or 2 used); now in ms. Returns REDRAW when the picture changed, CLOSE on
    // a tap at full-page view.
    Event update(int n, const Pt* p, uint32_t now);
    float z() const { return z_; }
    float vx() const { return vx_; }
    float vy() const { return vy_; }
    bool moving() const { return mode_ != IDLE; }
    uint32_t last_activity() const { return last_act_; }
    void wake(uint32_t now) { last_act_ = now; }
    void reset() { z_ = 1.0f, vx_ = 0.0f, vy_ = 0.0f; }

private:
    enum Mode { IDLE, ONE, TWO };
    void clamp();
    int w_, h_;
    float z_ = 1.0f, vx_ = 0.0f, vy_ = 0.0f;  // zoom and top-left of the view, in page pixels (1x)
    Mode mode_ = IDLE;
    float d0_ = 1.0f, z0_ = 1.0f, px_ = 0.0f, py_ = 0.0f;   // pinch start: distance, zoom, page point
    Pt last_ = {0, 0}, down_ = {0, 0};
    Pt tap_at_ = {0, 0};
    uint32_t down_ms_ = 0, last_up_ = 0, last_act_ = 0;
    bool moved_ = false, had_two_ = false, consumed_ = false;
};

// Fills dst (w x h, RGB565) with the view of src (2w x 2h, RGB565, rows of stride bytes).
//   smooth false: nearest pixel, for use while the fingers move; smooth true: bilinear.
//   At zoom 1 the page is reduced 2:1 by averaging, which is exact and fast.
void render(uint16_t* dst, int w, int h, const uint8_t* src, int stride, const View& v, bool smooth);

}  // namespace zoom
