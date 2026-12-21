/* MCS4-Twin - PC stand-in for an ESP-IDF header, for the touch interface test only
 * Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime> */
#pragma once
#include <stddef.h>
#define MALLOC_CAP_SPIRAM 1
#define MALLOC_CAP_INTERNAL 2
static inline size_t heap_caps_get_free_size(int caps) { return caps == MALLOC_CAP_SPIRAM ? 3380u * 1024 : 66u * 1024; }
/* the board's figures as measured (R61 log): 4.9 MB of PSRAM heap, the rest of the 8 MB chip runs the firmware */
static inline size_t heap_caps_get_total_size(int caps) { return caps == MALLOC_CAP_SPIRAM ? 5018u * 1024 : 316u * 1024; }
