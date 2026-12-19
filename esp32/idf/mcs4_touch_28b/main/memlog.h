// MCS4-Twin - touch version: memory in the console log, only when it means something
// Version: P1V3R34 | Magic: MCS4TWIN-P1V3R34-20261219 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// LVGL takes and returns a few bytes for every new label text, so the free heap changes with every key.
// Logging each change would bury the log. Instead: a balance at start and with every firmware change, a line
// when the low-water mark falls by more than 4 KB, a warning when the internal RAM gets tight, and a
// comparison from rest to rest (each time the board goes to sleep or dozes): a leak grows from rest to rest.
#pragma once
#include <stddef.h>

namespace memlog {
void report(const char* what);             // "start: internal ... free (largest ...), PSRAM ... free"
const char* brief(char* buf, size_t n);    // "internal 141 KB, PSRAM 6.1 MB" for other log lines
void watch();                              // call about once a second
void rest();                               // call when the board goes to sleep or dozes
}
