// MCS4-Twin - sounds: a click per key, a game-style error signal, the hammers of the Busicom 141-PF
// Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// A task of its own plays the patterns with millisecond timing, so neither the interface nor the
// emulation waits for a sound. A click while a pattern plays is dropped; an error interrupts clicks.
#include "sound.h"

#include "board_ws28b.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"

namespace sound {

// on/off durations in ms, ending with 0
static const uint16_t CLICK[] = {4, 0};
static const uint16_t HAMMER[] = {2, 0};      // shorter and harder than a key: the 141-PF's hammers
static const uint16_t ERROR[] = {70, 50, 70, 50, 70, 90, 420, 0};

static QueueHandle_t s_q;
static volatile bool s_on = true;

static void task(void*) {
    const uint16_t* p;
    for (;;) {
        if (xQueueReceive(s_q, &p, portMAX_DELAY) != pdTRUE) continue;
        for (int i = 0; p[i]; i++) {
            ws28b::buzzer(i % 2 == 0);
            vTaskDelay(pdMS_TO_TICKS(p[i]));
        }
        ws28b::buzzer(false);
    }
}

void start() {
    s_q = xQueueCreate(2, sizeof(const uint16_t*));
    xTaskCreatePinnedToCore(task, "sound", 2560, nullptr, 4, nullptr, 0);
}

void click() {
    const uint16_t* p = CLICK;
    if (s_on && s_q) xQueueSend(s_q, &p, 0);
}

void hammer() {
    const uint16_t* p = HAMMER;
    if (s_on && s_q) xQueueSend(s_q, &p, 0);
}

void error() {
    const uint16_t* p = ERROR;
    if (!s_on || !s_q) return;
    xQueueReset(s_q);
    xQueueSend(s_q, &p, 0);
}

void enable(bool on) { s_on = on; }
bool enabled() { return s_on; }

}  // namespace sound
