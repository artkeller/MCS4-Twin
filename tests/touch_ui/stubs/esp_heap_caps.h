/* MCS4-Twin - PC stand-in for an ESP-IDF header, for the touch interface test only
 * Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime> */
#pragma once
#include <stddef.h>
#define MALLOC_CAP_SPIRAM 1
#define MALLOC_CAP_INTERNAL 2
static inline size_t heap_caps_get_free_size(int caps) { return caps == MALLOC_CAP_SPIRAM ? 7600u * 1024 : 250u * 1024; }
