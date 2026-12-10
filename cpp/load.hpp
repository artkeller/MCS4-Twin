// MCS4-Twin - load meter: how much of its time the 4004 spends calculating
// Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The 4004 never idles: without a key it runs its scan loop for ever. "Load" is the share of cycles
// spent outside that loop - in the routines a key sets off. The loop's address ranges come from the
// board manifest ("idle_loop"), turned into addresses by the assembler (<NAME>_IDLE in <name>_rom.h).
// Every instruction is accounted to the address it was fetched from. The Python twin of this file is
// py/mcs4/load.py; tests/test_twins.py checks that both count alike.
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <string.h>

namespace mcs4 {

class LoadMeter {
public:
    static const int RING = 4096;   // milliseconds kept
    static const int JOBS = 32;     // jobs kept

    struct Job {
        uint64_t start;             // cycle the job began
        uint32_t cycles;            // its length in cycles
    };

    uint64_t busy = 0;              // busy cycles in total
    uint64_t cur = 0;               // newest millisecond in the ring
    uint8_t ring[RING];             // busy cycles per millisecond (at most 93)
    Job jobs[JOBS];                 // ring of the last jobs
    uint32_t jobCount = 0;

    // ranges: pairs lo, hi (hi = first address after the loop); n pairs
    LoadMeter(const uint16_t (*ranges)[2], int n) : ranges_(ranges), n_(n) { memset(ring, 0, sizeof ring); }

    static uint64_t msOf(uint64_t cycle) { return cycle * 2 / 185; }   // 92.5 cycles per millisecond

    bool idle(uint16_t pc) const {
        for (int i = 0; i < n_; i++)
            if (pc >= ranges_[i][0] && pc < ranges_[i][1]) return true;
        return false;
    }

    // One instruction fetched at pc took n cycles and ended at cycle end.
    void account(uint16_t pc, uint8_t n, uint64_t end) {
        uint64_t start = end - n;
        uint64_t m = msOf(start);
        if (m > cur) {
            uint64_t last = m < cur + RING ? m : cur + RING;
            for (uint64_t k = cur + 1; k <= last; k++) ring[k % RING] = 0;
            cur = m;
        }
        if (idle(pc)) {
            if (inJob_) {
                inJob_ = false;
                jobs[jobCount % JOBS] = {jobStart_, jobBusy_};
                jobCount++;
            }
            return;
        }
        busy += n;
        ring[m % RING] = (uint8_t)(ring[m % RING] + n);
        if (!inJob_) {
            inJob_ = true;
            jobStart_ = start;
            jobBusy_ = 0;
        }
        jobBusy_ += n;
    }

    // the i-th newest job (0 = newest); requires i < jobCount and i < JOBS
    const Job& job(uint32_t i) const { return jobs[(jobCount - 1 - i) % JOBS]; }

    // One line, character-identical to LoadMeter.summary() of the Python core.
    void summary(char* out, size_t size) const {
        int k = snprintf(out, size, "busy=%llu jobs=%lu last=", (unsigned long long)busy, (unsigned long)jobCount);
        uint32_t shown = jobCount < 8 ? jobCount : 8;
        for (uint32_t i = 0; i < shown && k > 0 && (size_t)k < size; i++) {
            const Job& j = job(shown - 1 - i);
            k += snprintf(out + k, size - k, "%s%llu:%lu", i ? "," : "", (unsigned long long)j.start,
                          (unsigned long)j.cycles);
        }
    }

private:
    const uint16_t (*ranges_)[2];
    int n_;
    bool inJob_ = false;
    uint64_t jobStart_ = 0;
    uint32_t jobBusy_ = 0;
};

}  // namespace mcs4
