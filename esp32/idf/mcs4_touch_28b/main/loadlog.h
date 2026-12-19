// MCS4-Twin - touch version: the load of the calculators, for the landscape view
// Version: P1V3R35 | Magic: MCS4TWIN-P1V3R35-20261219 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// One load meter per board (cpp/load.hpp) counts the cycles the 4004 spends outside its scan loop.
// Here each finished job is put down to what it did: entering a digit, clearing, or an operation. A
// calculator computes an operation when the next one or = is pressed, so the job of = (or of the next
// operator) belongs to the operation still pending: in 12 x 34 = the long job comes with =, and it is
// the multiplication. The view the interface draws is put together here as well. No FreeRTOS and no LVGL: the emulator task
// on the board and the stand-in of the PC test use the same code.
#pragma once
#include <stdint.h>
#include <string.h>

#include "calc7_rom.h"
#include "calc8_rom.h"
#include "calc8s_rom.h"
#include "load.hpp"
#include "mcs4.hpp"

namespace emu {

static const int LOAD_MS = 3200;          // milliseconds of history in a view
static const int KEY_CLASSES = 6;         // digits and point, + - x /, clear
static const char* const CLASS_NAMES[KEY_CLASSES] = {"0-9", "+", "\xE2\x88\x92", "\xC3\x97", "\xC3\xB7", "C"};

inline bool is_op(char k) { return k == '+' || k == '-' || k == '*' || k == '/'; }

inline int key_class(char k) {
    switch (k) {
        case '+': return 1;
        case '-': return 2;
        case '*': return 3;
        case '/': return 4;
        case 'C': case 'E': return 5;
        default: return 0;
    }
}

struct LoadView {
    uint64_t now_ms;                       // 4004 time of the newest millisecond
    uint64_t busy;                         // busy cycles in total
    uint8_t ms[LOAD_MS];                   // busy cycles per millisecond, oldest first (at most 93)
    uint32_t jobs;                         // key jobs so far
    char last_key;                         // key of the newest job, 0 if none
    uint32_t last_cycles;                  // its length
    uint32_t cls_last[KEY_CLASSES];        // per class: length of the newest job (cycles); for + - x / the
                                           // job that computed it (with = or the next operator)
    uint32_t cls_max[KEY_CLASSES];         // per class: longest job so far
    uint32_t cls_count[KEY_CLASSES];
};

// Per board: the meter and what it has found, put down to keys.
class BoardLoad {
public:
    mcs4::LoadMeter meter;
    BoardLoad(const uint16_t (*idle)[2], int n) : meter(idle, n) {}

    void attach(mcs4::Cpu& cpu) {
        cpu.onStep = step;
        cpu.onStepCtx = &meter;
    }
    bool rpn = false;                      // CALC7-10E: + - x / compute at once, on their own key

    void key_down(char k) {
        collect();                         // jobs finished so far belong to the key before
        key_ = k;
    }

    // after a stretch of emulation: new jobs belong to the last key pressed (the first job is power-on)
    void collect() {
        while (seen_ < meter.jobCount) {
            uint32_t back = meter.jobCount - 1 - seen_;
            uint32_t cycles = back < (uint32_t)mcs4::LoadMeter::JOBS ? meter.job(back).cycles : 0;
            seen_++;
            if (!key_) continue;            // power-on
            int c;
            if (rpn) {
                // RPN: the key itself did the work; CLX and CLR count as clear, the other function keys
                // are counted as jobs but have no class of their own
                c = is_op(key_) ? key_class(key_) : (key_ == 'd' || key_ == 'e') ? 5
                    : ((key_ >= '0' && key_ <= '9') || key_ == '.') ? 0 : -1;
            } else if (is_op(key_) || key_ == '=') {
                if (pending_) c = key_class(pending_);   // it computed the pending operation
                else if (is_op(key_)) c = key_class(key_);   // first operand stored
                else c = -1;                 // = with nothing pending
                pending_ = key_ == '=' ? 0 : key_;
            } else {
                c = key_class(key_);
                if (key_ == 'C') pending_ = 0;
            }
            jobs_++;
            last_key_ = key_;
            last_cycles_ = cycles;
            if (c < 0) continue;
            cls_last_[c] = cycles;
            if (cycles > cls_max_[c]) cls_max_[c] = cycles;
            cls_count_[c]++;
        }
    }

    // the summary part of a view (cheap, under the caller's lock)
    void summary(LoadView* v) const {
        v->now_ms = meter.cur;
        v->busy = meter.busy;
        v->jobs = jobs_;
        v->last_key = last_key_;
        v->last_cycles = last_cycles_;
        memcpy(v->cls_last, cls_last_, sizeof cls_last_);
        memcpy(v->cls_max, cls_max_, sizeof cls_max_);
        memcpy(v->cls_count, cls_count_, sizeof cls_count_);
    }

    // the history part: the last LOAD_MS milliseconds up to v->now_ms (the meter's ring is written by
    // the emulator; single bytes, so a value read while it changes is merely one millisecond old)
    void history(LoadView* v) const {
        for (int i = 0; i < LOAD_MS; i++) {
            uint64_t m = v->now_ms + 1 + i - LOAD_MS;
            v->ms[i] = (v->now_ms + 1 < (uint64_t)LOAD_MS - i) ? 0 : meter.ring[m % mcs4::LoadMeter::RING];
        }
    }

private:
    static void step(void* ctx, uint16_t pc, uint8_t n, uint64_t end) {
        ((mcs4::LoadMeter*)ctx)->account(pc, n, end);
    }
    char key_ = 0, last_key_ = 0, pending_ = 0;
    uint32_t seen_ = 0, jobs_ = 0, last_cycles_ = 0;
    uint32_t cls_last_[KEY_CLASSES] = {}, cls_max_[KEY_CLASSES] = {}, cls_count_[KEY_CLASSES] = {};
};

}  // namespace emu
