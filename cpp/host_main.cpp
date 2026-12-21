// MCS4-Twin - command-line run of the C++ core on the PC (twin comparison, timing)
// Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Usage:   calc_host "12*34="                  CALC8: run the key sequence, print the state snapshot
//          calc_host --model 4040 "5-8="       the same on the 4040
//          calc_host --fw calc8s "5-8="        firmware CALC8S (key columns on ROM 2)
//          calc_host --fw calc7 "1/3*3="       firmware CALC7 (seven-segment, floating point)
//          calc_host --fw calc10e "2[SQRT]"     firmware CALC7-10E (scientific RPN); --switch 1: ten digits only
//          calc_host --fw calc10e_s "2[SQRT]"   firmware CALC7-10E/S (the same, parts in SOROBAN byte code)
//          calc_host --fw busicom141pf --dp 2 --round 5/4 "12.3*4.56="
//                                              Busicom 141-PF: the original ROM, prints the paper strip
//          calc_host --bench                   measure the speed of the core
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "calc7_board.hpp"
#include "calc7_rom.h"
#include "calc10e_board.hpp"
#include "calc10e_rom.h"
#include "calc10e_s_rom.h"
#include "calc10e_sp_rom.h"
#include "calc8_board.hpp"
#include "calc8_rom.h"
#include "calc8s_rom.h"
#include "busicom141_board.hpp"
#include "busicom141_vm.hpp"
#include "busicom141pf_rom.h"
#include "load.hpp"

static void meter_step(void* ctx, uint16_t pc, uint8_t n, uint64_t end) {
    ((mcs4::LoadMeter*)ctx)->account(pc, n, end);
}

int main(int argc, char** argv) {
#ifdef _WIN32
  _setmode(_fileno(stdout), _O_BINARY);   // "\n" stays "\n": the same bytes as on Linux, the tests compare them
#endif
    if (argc == 2 && !strcmp(argv[1], "--bench")) {
        mcs4::Calc8Board b(CALC8_ROM, CALC8_ROM_SIZE);
        auto t0 = std::chrono::steady_clock::now();
        b.cpu.runCycles(50000000u);
        double s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
        double rate = (double)b.cpu.cycles / s;
        printf("%s: %.0f cycles/s on this machine = %.0f times the original speed\n",
               MCS4_MAGIC, rate, rate / mcs4::CYCLES_PER_SECOND);
        return 0;
    }
    uint16_t model = 4004;
    const char* fw = "calc8";
    int dp = 0, sw = 0;
    const char* rounding = "FL";
    while (argc >= 4 && argv[1][0] == '-' && argv[1][1] == '-') {
        if (!strcmp(argv[1], "--model")) model = (uint16_t)atoi(argv[2]);
        else if (!strcmp(argv[1], "--fw")) fw = argv[2];
        else if (!strcmp(argv[1], "--dp")) dp = atoi(argv[2]);
        else if (!strcmp(argv[1], "--round")) rounding = argv[2];
        else if (!strcmp(argv[1], "--switch")) sw = atoi(argv[2]);
        else break;
        argv += 2;
        argc -= 2;
    }
    bool known = !strcmp(fw, "calc8") || !strcmp(fw, "calc8s") || !strcmp(fw, "calc7") || !strcmp(fw, "calc10e") || !strcmp(fw, "calc10e_s") || !strcmp(fw, "calc10e_sp") || !strcmp(fw, "busicom141pf") ||
                 !strcmp(fw, "busicom141vm");
    if (argc != 2 || (model != 4004 && model != 4040) || !known) {
        fprintf(stderr, "Usage: %s [--model 4004|4040] [--fw calc8|calc8s|calc7|calc10e|calc10e_s|calc10e_sp|busicom141pf|busicom141vm] [--dp N --round FL|5/4|IN] [--switch 0|1]"
                " \"KEYS\" | --bench\n", argv[0]);
        return 2;
    }
    if (!strcmp(fw, "busicom141vm")) {
        // Busicom's pseudo code on native primitives, no 4004: the printed lines (blank feeds left out),
        // the lamps and the number of pseudo instructions
        static mcs4::Busicom141VM v(BUSICOM141PF_ROM);
        if (!v.setDp((uint8_t)dp) || !v.setRounding(rounding)) {
            fprintf(stderr, "decimal point 0-6 or 8, rounding FL, 5/4 or IN\n");
            return 2;
        }
        if (!v.type(argv[1])) {
            fprintf(stderr, "unknown key\n");
            return 1;
        }
        char t[96];
        uint32_t first = v.lines > mcs4::Busicom141VM::PAPER ? v.lines - mcs4::Busicom141VM::PAPER : 0;
        for (uint32_t i = first; i < v.lines; i++) {
            const mcs4::P141Line& l = v.paperLine(i);
            if (l.empty()) continue;
            l.text(t, sizeof t);
            printf("%s|%c\n", t, l.anyRed() ? 'r' : 'b');
        }
        printf("lamps=%d steps=%lu\n", v.lamps, (unsigned long)v.steps);
        return 0;
    }
    if (!strcmp(fw, "busicom141pf")) {
        // one line per printed line: "text|r" (red) or "text|b", then the lamps and counters
        static mcs4::Busicom141Board b(BUSICOM141PF_ROM, BUSICOM141PF_ROM_SIZE, model);
        static mcs4::LoadMeter meter(BUSICOM141PF_IDLE, BUSICOM141PF_IDLE_N);
        b.cpu.onStep = meter_step;
        b.cpu.onStepCtx = &meter;
        if (!b.setDp((uint8_t)dp) || !b.setRounding(rounding)) {
            fprintf(stderr, "decimal point 0-6 or 8, rounding FL, 5/4 or IN\n");
            return 2;
        }
        b.powerOn();
        if (!b.type(argv[1])) {
            fprintf(stderr, "unknown key or no return to the main loop\n");
            return 1;
        }
        char t[96], load[400];
        uint32_t first = b.lines > mcs4::Busicom141Board::PAPER ? b.lines - mcs4::Busicom141Board::PAPER : 0;
        for (uint32_t i = first; i < b.lines; i++) {
            const mcs4::P141Line& l = b.paperLine(i);
            l.text(t, sizeof t);
            printf("%s|%c\n", t, l.anyRed() ? 'r' : 'b');
        }
        meter.summary(load, sizeof load);
        printf("lamps=%d fires=%lu lines=%lu cycles=%llu | %s\n", b.lamps, (unsigned long)b.fires,
               (unsigned long)b.lines, (unsigned long long)b.cpu.cycles, load);
        return 0;
    }
    char disp[32], dump[400], load[400];
    // the load meter watches every instruction, as in the twin and on the touch board
    if (!strcmp(fw, "calc10e") || !strcmp(fw, "calc10e_s") || !strcmp(fw, "calc10e_sp")) {
        bool s = !strcmp(fw, "calc10e_s"), sp = !strcmp(fw, "calc10e_sp");
        static mcs4::Calc10EBoard b(sp ? CALC10E_SP_ROM : s ? CALC10E_S_ROM : CALC10E_ROM,
                                    sp ? CALC10E_SP_ROM_SIZE : s ? CALC10E_S_ROM_SIZE : CALC10E_ROM_SIZE, model);
        static mcs4::LoadMeter meter(sp ? CALC10E_SP_IDLE : s ? CALC10E_S_IDLE : CALC10E_IDLE,
                                     sp ? CALC10E_SP_IDLE_N : s ? CALC10E_S_IDLE_N : CALC10E_IDLE_N);
        if (s) b.idleOper = mcs4::CALC10E_S_IDLE_OPER;
        if (sp) b.idleOper = mcs4::CALC10E_SP_IDLE_OPER;
        b.sw = (uint8_t)(sw & 1);
        b.cpu.onStep = meter_step;
        b.cpu.onStepCtx = &meter;
        b.cpu.runCycles(2000);
        b.type(argv[1]);
        b.display(disp);
        b.cpu.dump(dump, sizeof dump);
        meter.summary(load, sizeof load);
        printf("display=[%s] sr=%05X %s | %s\n", disp, (unsigned)b.sr, dump, load);
        return 0;
    }
    if (!strcmp(fw, "calc7")) {
        static mcs4::Calc7Board b(CALC7_ROM, CALC7_ROM_SIZE, model);
        static mcs4::LoadMeter meter(CALC7_IDLE, CALC7_IDLE_N);
        b.cpu.onStep = meter_step;
        b.cpu.onStepCtx = &meter;
        b.cpu.runCycles(2000);
        b.type(argv[1]);
        b.display(disp);
        b.cpu.dump(dump, sizeof dump);
        meter.summary(load, sizeof load);
        printf("display=[%s] sr=%03X %s | %s\n", disp, b.sr, dump, load);
        return 0;
    }
    bool smart = !strcmp(fw, "calc8s");
    static mcs4::Calc8Board b(smart ? CALC8S_ROM : CALC8_ROM, smart ? CALC8S_ROM_SIZE : CALC8_ROM_SIZE, model,
                              smart);
    static mcs4::LoadMeter meter(smart ? CALC8S_IDLE : CALC8_IDLE, smart ? CALC8S_IDLE_N : CALC8_IDLE_N);
    b.cpu.onStep = meter_step;
    b.cpu.onStepCtx = &meter;
    b.cpu.runCycles(2000);
    b.type(argv[1]);
    b.display(disp);
    b.cpu.dump(dump, sizeof dump);
    meter.summary(load, sizeof load);
    printf("display=[%s] sr=%03X %s | %s\n", disp, b.sr, dump, load);
    return 0;
}
