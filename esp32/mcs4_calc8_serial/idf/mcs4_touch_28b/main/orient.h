// MCS4-Twin - touch version: which way the board is held, and whether it is moved
// Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Fed with the accelerometer in screen axes: sx toward the right edge of the portrait screen, sy toward
// its top, sz out of the glass, in g. At rest the axis pointing up reads +1 g. No LVGL, no board calls,
// so the PC test drives it with made-up readings.
//   portrait          top edge up          sy = +1
//   landscape 90      left edge up         sx = -1   (LVGL ROTATION_90 puts the picture's top there)
//   upside down       bottom edge up       sy = -1
//   landscape 270     right edge up        sx = +1
// A new direction must hold for HOLD_MS and stand out clearly (one axis 1.4 times the other, at least
// 0.55 g in the screen plane); lying flat changes nothing.
#pragma once
#include <math.h>
#include <stdint.h>

namespace orient {

enum Dir { PORTRAIT = 0, LAND_90 = 1, PORTRAIT_180 = 2, LAND_270 = 3 };

inline bool landscape(Dir d) { return d == LAND_90 || d == LAND_270; }

static const uint32_t HOLD_MS = 400;
static const float PLANE_G = 0.55f;
static const float DOMINANCE = 1.4f;

class Tracker {
public:
    // returns the direction to show
    Dir update(float sx, float sy, float sz, uint32_t now) {
        (void)sz;
        Dir cand = dir_;
        float ax = fabsf(sx), ay = fabsf(sy);
        if (sqrtf(sx * sx + sy * sy) >= PLANE_G) {
            if (ay >= DOMINANCE * ax) cand = sy > 0 ? PORTRAIT : PORTRAIT_180;
            else if (ax >= DOMINANCE * ay) cand = sx > 0 ? LAND_270 : LAND_90;
        }
        if (cand == dir_) {
            pending_ = false;
        } else if (!pending_ || cand != cand_) {
            pending_ = true;
            cand_ = cand;
            since_ = now;
        } else if (now - since_ >= HOLD_MS) {
            dir_ = cand;
            pending_ = false;
        }
        return dir_;
    }
    Dir dir() const { return dir_; }
    void set(Dir d) { dir_ = d, pending_ = false; }

private:
    Dir dir_ = PORTRAIT, cand_ = PORTRAIT;
    bool pending_ = false;
    uint32_t since_ = 0;
};

// Moved: a reading differs from the slowly following rest position by more than limit on any axis.
class Motion {
public:
    explicit Motion(float limit) : limit_(limit) {}
    bool update(float x, float y, float z) {
        if (!init_) {
            bx_ = x, by_ = y, bz_ = z, init_ = true;
            return false;
        }
        bool moved = fabsf(x - bx_) > limit_ || fabsf(y - by_) > limit_ || fabsf(z - bz_) > limit_;
        const float a = 0.2f;                      // the rest position follows within about half a second
        bx_ += a * (x - bx_), by_ += a * (y - by_), bz_ += a * (z - bz_);
        return moved;
    }

private:
    float limit_, bx_ = 0, by_ = 0, bz_ = 0;
    bool init_ = false;
};

}  // namespace orient
