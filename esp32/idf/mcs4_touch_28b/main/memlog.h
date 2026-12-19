// MCS4-Twin - touch version: memory in the console log, only when it means something
// Version: P1V3R51 | Magic: MCS4TWIN-P1V3R51-20261219 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Memory in the wide sense: internal RAM, the part of it a DMA engine can reach, PSRAM, RTC RAM, the stacks of
// the tasks, and the flash. LVGL takes and returns a few bytes for every new label text, so the free heap
// changes with every key; a line per change would bury the log. Instead: a balance at start and after each
// phase of it, with every firmware change and at every rest (sleep or doze: a leak grows from rest to rest);
// a warning when a low-water mark falls by more than 4 KB, when the internal RAM gets tight, or when a stack
// comes within 512 bytes of its end.
#pragma once
#include <stddef.h>

namespace memlog {
void flash();                              // once: flash size, app partition, image
void report(const char* what);             // internal / DMA / PSRAM / RTC, each with largest block and low mark
void stacks(const char* what);             // the bytes each task's stack has never used
const char* brief(char* buf, size_t n);    // "internal 141 KB, PSRAM 6.1 MB" for other log lines
void watch();                              // call about once a second
void rest();                               // call when the board goes to sleep or dozes
}
