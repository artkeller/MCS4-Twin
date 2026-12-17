// MCS4-Twin - runs the ESP sketch with a simulated clock on the PC
// Version: P1V3R27 | Magic: MCS4TWIN-P1V3R27-20261217 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
#include "Arduino.h"
uint32_t mockMicros = 4294000000u;      // just before micros() overflows
MockSerial Serial;
#include "../../esp32/mcs4_calc8_serial/mcs4_calc8_serial.ino"

int main(int argc, char** argv) {
#ifdef _WIN32
  _setmode(_fileno(stdout), _O_BINARY);   // "\n" stays "\n": the same bytes as on Linux, the tests compare them
#endif
    Serial.in = argc > 1 ? argv[1] : "";
    setup();
    for (long i = 0; i < 80000; i++) {   // 80,000 passes of 150 us = 12 s
        mockMicros += 150;
        loop();
    }
    fputs(Serial.out.c_str(), stdout);
    printf("cycles=%llu target=%llu\n", (unsigned long long)board.cpu.cycles,
           (unsigned long long)(12000000ull * 37 / 400));
    return 0;
}
