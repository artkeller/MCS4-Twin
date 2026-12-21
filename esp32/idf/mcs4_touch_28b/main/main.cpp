// MCS4-Twin - touch version for the Waveshare ESP32-S3-Touch-LCD-2.8B: CALC8, CALC8S, CALC7, CALC7-10E and the Busicom 141-PF with LVGL
// Version: P1V3R62 | Magic: MCS4TWIN-P1V3R62-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Core 0: LVGL (all LVGL calls happen in this task only). Core 1: the emulated calculator (emu.cpp).
// The user interface is in ui.cpp: tab CALC (firmware, display, keypad), tab BOARD (colour bars, touch,
// backlight, memory).
#include <stdio.h>
#include <string.h>

#include "board_ws28b.h"
#include "emu.h"
#include "memlog.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lvgl.h"
#include "mcs4.hpp"
#include "sound.h"
#include "ui.h"

static const size_t UI_INTERNAL_LIMIT = 0;    // after the drivers: every malloc tries PSRAM first (see app_main)
static const char* TAG = "mcs4";
static const char* COPYRIGHT = "(C) 2026 Thomas Walloschke, secon trust consult";

// ---- LVGL glue ------------------------------------------------------------------------------
static uint32_t tick_ms() { return (uint32_t)(esp_timer_get_time() / 1000); }

static void flush_cb(lv_display_t* d, const lv_area_t* area, uint8_t* px) {
    lv_area_t a = *area;
    px = ui_rotate_flush(d, &a, px);             // landscape: turned in software
    esp_lcd_panel_draw_bitmap(ws28b::panel(), a.x1, a.y1, a.x2 + 1, a.y2 + 1, px);
    lv_display_flush_ready(d);
}

static void touch_cb(lv_indev_t*, lv_indev_data_t* data) {
    uint16_t x, y;
    bool pressed = ws28b::touch_read(&x, &y);
    data->point.x = x;
    data->point.y = y;
    pressed = ui_touch_filter(pressed);
    data->state = pressed ? LV_INDEV_STATE_PRESSED : LV_INDEV_STATE_RELEASED;
}

extern "C" void app_main(void) {
    ESP_LOGI(TAG, "MCS4-Twin touch, %s", MCS4_MAGIC);
    ESP_LOGI(TAG, "%s", COPYRIGHT);
    ESP_LOGI(TAG, "Busicom 141-PF of 1971, engine 4004 | VM - https://github.com/artkeller/MCS4-Twin");
    if (!ws28b::init()) {
        for (;;) {
            ESP_LOGE(TAG, "board start failed or board not recognised, see the messages above");
            vTaskDelay(pdMS_TO_TICKS(5000));
        }
    }

    lv_init();
    lv_tick_set_cb(tick_ms);
    lv_display_t* disp = lv_display_create(ws28b::WIDTH, ws28b::HEIGHT);
    const size_t lines = 80, bytes = ws28b::WIDTH * lines * 2;
    void* b1 = heap_caps_malloc(bytes, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    void* b2 = heap_caps_malloc(bytes, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    if (!b1 || !b2) {                              // not enough internal RAM: draw from PSRAM instead
        free(b1);
        free(b2);
        b1 = heap_caps_malloc(bytes, MALLOC_CAP_SPIRAM);
        b2 = heap_caps_malloc(bytes, MALLOC_CAP_SPIRAM);
        ESP_LOGW(TAG, "LVGL draw buffers in PSRAM");
    }
    lv_display_set_buffers(disp, b1, b2, bytes, LV_DISPLAY_RENDER_MODE_PARTIAL);
    lv_display_set_flush_cb(disp, flush_cb);
    lv_indev_t* in = lv_indev_create();
    lv_indev_set_type(in, LV_INDEV_TYPE_POINTER);
    lv_indev_set_read_cb(in, touch_cb);

    // Memory, phase by phase. Until here every malloc up to CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL (16 KB) went to
    // internal RAM first - right for the drivers, the draw buffers and whatever needs DMA. From here on the
    // interface is built: LVGL takes hundreds of small pieces for objects, styles and texts, and on the internal
    // RAM they left nothing over (0 KB at the lowest, release 34 of P1V3). So from now on malloc tries PSRAM first. Task
    // stacks and the drivers' DMA memory ask for internal RAM by name and are not affected.
    memlog::flash();
    memlog::report("drivers and draw buffers");
    heap_caps_malloc_extmem_enable(UI_INTERNAL_LIMIT);
    ui_create();
    if (!ws28b::touch_info().found) {
        // the board check recognised the 2.8B, but no GT911 answered: say so where it is seen, not only in the log
        lv_obj_t* box = lv_obj_create(lv_layer_top());
        lv_obj_set_size(box, ws28b::WIDTH - 40, LV_SIZE_CONTENT);
        lv_obj_align(box, LV_ALIGN_CENTER, 0, 0);
        lv_obj_set_style_bg_color(box, lv_color_hex(0xFFF4D6), 0);
        lv_obj_set_style_border_color(box, lv_color_hex(0x8A5A00), 0);
        lv_obj_set_style_border_width(box, 3, 0);
        lv_obj_t* t = lv_label_create(box);
        lv_label_set_long_mode(t, LV_LABEL_LONG_WRAP);
        lv_obj_set_width(t, lv_pct(100));
        lv_obj_set_style_text_color(t, lv_color_hex(0x2A1A00), 0);
        lv_label_set_text(t, "No touch controller found\n\n"
                             "The board was recognised as a Waveshare ESP32-S3-Touch-LCD-2.8B, but no GT911 "
                             "answered at 0x5D or 0x14. The display works; input does not.\n\n"
                             "Check the flat cable of the touch panel, or use a board with touch. "
                             "Details in the serial log (board check, GT911).");
        ESP_LOGW(TAG, "no touch controller: notice shown on the screen");
    }
    memlog::report("interface built");
    emu::start();
    sound::start();
    lv_timer_handler();                            // first picture before the light goes on
    ws28b::backlight(80);
    sound::hello();                                // the board says hello (sound.cpp)
    ESP_LOGI(TAG, "start: CALC8 (the default - nothing is stored in flash; changes are logged below)");
    memlog::report("start");
    memlog::stacks("start");

    for (;;) {
        uint32_t wait = lv_timer_handler();
        if (wait < 5) wait = 5;
        if (wait > 30) wait = 30;
        vTaskDelay(pdMS_TO_TICKS(wait));
    }
}
