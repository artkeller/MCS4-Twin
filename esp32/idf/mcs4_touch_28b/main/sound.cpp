// MCS4-Twin - sounds: a click per key, a game-style error signal, the hammers of the Busicom 141-PF
// Version: P1V3R62 | Magic: MCS4TWIN-P1V3R62-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// A task of its own plays the patterns (click, error, hammers, hello, yawn) with millisecond timing, so neither the interface nor the
// emulation waits for a sound. A click while a pattern plays is dropped; an error interrupts clicks.
#include "sound.h"

#include "board_ws28b.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"

namespace sound {

// A pattern: steps of ms on or off, ended by {0}. flutter > 0: while on, the buzzer is switched on and off
// every flutter ms (one write to the port expander each time, so never below 2 ms).
struct Step {
    uint16_t ms;
    uint8_t on, flutter;
};
static const Step CLICK[] = {{4, 1, 0}, {0, 0, 0}};
static const Step HAMMER[] = {{2, 1, 0}, {0, 0, 0}};       // shorter and harder than a key: the 141-PF's hammers
static const Step ERROR[] = {{70, 1, 0}, {50, 0, 0}, {70, 1, 0}, {50, 0, 0}, {70, 1, 0}, {90, 0, 0}, {420, 1, 0}, {0, 0, 0}};
// hello: three quick ones, a held one that ends in a flutter, a little sparkle - about 0.9 s (our own rhythm)
static const Step HELLO[] = {{40, 1, 0}, {45, 0, 0}, {40, 1, 0}, {45, 0, 0}, {40, 1, 0}, {70, 0, 0},
                             {180, 1, 0}, {120, 1, 3}, {90, 0, 0}, {18, 1, 0}, {40, 0, 0}, {18, 1, 0}, {0, 0, 0}};
// yawn: a buzz that flutters ever slower - it seems to sag - a pause, and a small "mm"
static const Step YAWN[] = {{220, 1, 2}, {220, 1, 4}, {260, 1, 7}, {200, 1, 11}, {160, 0, 0}, {60, 1, 5}, {0, 0, 0}};

static QueueHandle_t s_q;
static volatile bool s_on = true;

static void task(void*) {
    const Step* p;
    for (;;) {
        if (xQueueReceive(s_q, &p, portMAX_DELAY) != pdTRUE) continue;
        for (int i = 0; p[i].ms; i++) {
            const Step& s = p[i];
            if (!s.on || !s.flutter) {
                ws28b::buzzer(s.on);
                vTaskDelay(pdMS_TO_TICKS(s.ms));
                continue;
            }
            bool level = true;
            for (int t = 0; t < s.ms; t += s.flutter) {
                ws28b::buzzer(level);
                level = !level;
                vTaskDelay(pdMS_TO_TICKS(s.flutter));
            }
        }
        ws28b::buzzer(false);
    }
}

static void play(const Step* p, bool first) {
    if (!s_on || !s_q) return;
    if (first) xQueueReset(s_q);      // the signal comes before clicks waiting in the queue
    xQueueSend(s_q, &p, 0);
}

void start() {
    s_q = xQueueCreate(2, sizeof(const Step*));
    xTaskCreatePinnedToCore(task, "sound", 2560, nullptr, 4, nullptr, 0);
}

void click() { play(CLICK, false); }
void hammer() { play(HAMMER, false); }
void error() { play(ERROR, true); }
void hello() { play(HELLO, true); }
void yawn() { play(YAWN, true); }

void enable(bool on) { s_on = on; }
bool enabled() { return s_on; }

}  // namespace sound
