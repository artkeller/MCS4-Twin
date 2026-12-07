// MCS4-Twin - command-line run of the C++ core on the PC (twin comparison, timing)
// Version: P1V1R14 | Magic: MCS4TWIN-P1V1R14-20261207 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Usage:   calc_host "12*34="                  CALC8: run the key sequence, print the state snapshot
//          calc_host --model 4040 "5-8="       the same on the 4040
//          calc_host --fw calc8s "5-8="        firmware CALC8S (key columns on ROM 2)
//          calc_host --fw calc7 "1/3*3="       firmware CALC7 (seven-segment, floating point)
//          calc_host --bench                   measure the speed of the core
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "calc7_board.hpp"
#include "calc7_rom.h"
#include "calc8_board.hpp"
#include "calc8_rom.h"
#include "calc8s_rom.h"

int main(int argc, char** argv) {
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
    while (argc >= 4 && argv[1][0] == '-' && argv[1][1] == '-') {
        if (!strcmp(argv[1], "--model")) model = (uint16_t)atoi(argv[2]);
        else if (!strcmp(argv[1], "--fw")) fw = argv[2];
        else break;
        argv += 2;
        argc -= 2;
    }
    bool known = !strcmp(fw, "calc8") || !strcmp(fw, "calc8s") || !strcmp(fw, "calc7");
    if (argc != 2 || (model != 4004 && model != 4040) || !known) {
        fprintf(stderr, "Usage: %s [--model 4004|4040] [--fw calc8|calc8s|calc7] \"KEYS\" | --bench\n",
                argv[0]);
        return 2;
    }
    char disp[24], dump[400];
    if (!strcmp(fw, "calc7")) {
        static mcs4::Calc7Board b(CALC7_ROM, CALC7_ROM_SIZE, model);
        b.cpu.runCycles(2000);
        b.type(argv[1]);
        b.display(disp);
        b.cpu.dump(dump, sizeof dump);
        printf("display=[%s] sr=%03X %s\n", disp, b.sr, dump);
        return 0;
    }
    bool smart = !strcmp(fw, "calc8s");
    static mcs4::Calc8Board b(smart ? CALC8S_ROM : CALC8_ROM, smart ? CALC8S_ROM_SIZE : CALC8_ROM_SIZE, model,
                              smart);
    b.cpu.runCycles(2000);
    b.type(argv[1]);
    b.display(disp);
    b.cpu.dump(dump, sizeof dump);
    printf("display=[%s] sr=%03X %s\n", disp, b.sr, dump);
    return 0;
}
