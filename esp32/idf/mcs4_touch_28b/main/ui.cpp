// MCS4-Twin - touch version, user interface (LVGL): tab CALC (CALC8, CALC8S, CALC7, CALC7-10E, Busicom 141-PF) and
// tab BOARD
// Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// LVGL calls only; the board and the emulator are reached through board_ws28b.h and emu.h, so the same
// interface also runs on a PC against a memory display (tests/touch_ui/). Displays and keypads follow
// the twin in the browser: hex dot-matrix displays with latch for CALC8 and CALC8S, multiplexed
// seven-segment digits for CALC7, all deep red; the keypad of each firmware in the twin's layout.
#include "ui.h"

#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "board_ws28b.h"
#include "emu.h"
#include "memlog.h"
#include "esp_heap_caps.h"
#include "esp_idf_version.h"
#include "leds.h"
#include "lvgl.h"
#include "mcs4.hpp"
#include "sound.h"
#include "zoom.h"
#include "chart.h"
#include "orient.h"

LV_FONT_DECLARE(font_keys_30);
LV_FONT_DECLARE(font_ui_14);
LV_FONT_DECLARE(font_keys_22);
LV_FONT_DECLARE(font_paper_18);
LV_IMAGE_DECLARE(img_splash);

static const char* COPYRIGHT = "(C) 2026 Thomas Walloschke, secon trust consult";
static const char* PROJECT_URL = "github.com/artkeller/MCS4-Twin";
static const char* PAGES_URL = "https://artkeller.github.io/MCS4-Twin/";   // the QR code on the BOARD tab
static const char* TRADEMARKS =
    "Intel and MCS-4 are trademarks of Intel Corporation. Waveshare is a trademark of Waveshare Electronics. "
    "ESP32, ESP-IDF and Espressif are trademarks of Espressif Systems. LVGL is a trademark of LVGL Kft. "
    "HP and Hewlett-Packard are trademarks of HP Inc.; the HP 1969 font follows the HP 5082-7000 shown in the "
    "Hewlett-Packard Journal of February 1969, letters A-F our own. "
    "Busicom and other names belong to their owners. This project is not affiliated with any of them; the names "
    "only say what it emulates and runs on. The chip on the start screen is an own drawing, not a photograph. "
    "Key font Montserrat: SIL Open Font License 1.1. Paper font DejaVu Sans Mono: Bitstream Vera license. "
    "The Busicom 141-PF runs its original program of 1971 (rom/README.md); keyboard after the keyboard chart of "
    "the Unicom 141 operating instructions. "
    "Licence: Apache License 2.0; the copyright notice on this screen stays in every version (NOTICE.md).";

// ---- colours (twin_page.html) ---------------------------------------------------------------
static const lv_color_t C_BG = lv_color_hex(0x111114);
static const lv_color_t C_PANEL = lv_color_hex(0x1C1C20);
static const lv_color_t C_TEXT = lv_color_hex(0xE4E4E6);
static const lv_color_t C_DIM = lv_color_hex(0x8A8A90);
static const lv_color_t C_RED = lv_color_hex(0xFF2A1C);
static const lv_color_t C_SEL = lv_color_hex(0x3A1010);
static const lv_color_t C_SEL_BORDER = lv_color_hex(0x8A2A22);

// key classes of the twin: digits, operations, clear keys; pressed = 1.7 x brighter
struct KeyLook {
    uint32_t bg, border, pressed;
};
static const KeyLook LOOK_DIGIT = {0x222222, 0x444444, 0x3A3A3A};
static const KeyLook LOOK_OP = {0x3A2A12, 0x6B4D1F, 0x63481F};
static const KeyLook LOOK_CLEAR = {0x4A1515, 0x7C2424, 0x7E2424};

// keypads of the twin (twin_page.html, LAYOUTS): key, column, row, column span, row span
struct Key {
    char k;
    uint8_t col, row, cs, rs;
};
static const Key KEYS_CALC8[] = {
    {'7', 0, 0, 1, 1}, {'8', 1, 0, 1, 1}, {'9', 2, 0, 1, 1}, {'/', 3, 0, 1, 1},
    {'4', 0, 1, 1, 1}, {'5', 1, 1, 1, 1}, {'6', 2, 1, 1, 1}, {'*', 3, 1, 1, 1},
    {'1', 0, 2, 1, 1}, {'2', 1, 2, 1, 1}, {'3', 2, 2, 1, 1}, {'-', 3, 2, 1, 1},
    {'C', 0, 3, 1, 1}, {'0', 1, 3, 1, 1}, {'=', 2, 3, 1, 1}, {'+', 3, 3, 1, 1},
};
static const Key KEYS_CALC7[] = {
    {'C', 0, 0, 1, 1}, {'E', 1, 0, 1, 1}, {'/', 2, 0, 1, 1}, {'*', 3, 0, 1, 1},
    {'7', 0, 1, 1, 1}, {'8', 1, 1, 1, 1}, {'9', 2, 1, 1, 1}, {'-', 3, 1, 1, 1},
    {'4', 0, 2, 1, 1}, {'5', 1, 2, 1, 1}, {'6', 2, 2, 1, 1}, {'+', 3, 2, 1, 1},
    {'1', 0, 3, 1, 1}, {'2', 1, 3, 1, 1}, {'3', 2, 3, 1, 1}, {'=', 3, 3, 1, 2},
    {'0', 0, 4, 2, 1}, {'.', 2, 4, 1, 1},
};

// CALC7-10E: 31 keys in five columns, as on a scientific pocket calculator of the 1970s - functions on top,
// ENTER wide, the operations down the left, digits in the middle; the rounding switch at the bottom right.
// Character = the key's character in emu::KEYS10E.
struct Key10E {
    char k;
    const char* label;
    uint8_t col, row, cs, rs;
};
static const Key10E KEYS_10E[] = {
    {'n', "FIX", 0, 0, 1, 1}, {'o', "SCI", 1, 0, 1, 1}, {'p', "STD", 2, 0, 1, 1}, {'l', "STO", 3, 0, 1, 1},
    {'m', "RCL", 4, 0, 1, 1},
    {'j', "\xE2\x88\x9Ax", 0, 1, 1, 1}, {'k', "x\xC2\xB2", 1, 1, 1, 1}, {'i', "1/x", 2, 1, 1, 1},
    {'f', "x\xE2\x86\x94y", 3, 1, 1, 1}, {'g', "R\xE2\x86\x93", 4, 1, 1, 1},
    {'c', "ENTER", 0, 2, 2, 1}, {'a', "CHS", 2, 2, 1, 1}, {'b', "EEX", 3, 2, 1, 1}, {'d', "CLX", 4, 2, 1, 1},
    {'-', "\xE2\x88\x92", 0, 3, 1, 1}, {'7', "7", 1, 3, 1, 1}, {'8', "8", 2, 3, 1, 1}, {'9', "9", 3, 3, 1, 1},
    {'e', "CLR", 4, 3, 1, 1},
    {'+', "+", 0, 4, 1, 1}, {'4', "4", 1, 4, 1, 1}, {'5', "5", 2, 4, 1, 1}, {'6', "6", 3, 4, 1, 1},
    {'h', "LSTx", 4, 4, 1, 1},
    {'*', "\xC3\x97", 0, 5, 1, 1}, {'1', "1", 1, 5, 1, 1}, {'2', "2", 2, 5, 1, 1}, {'3', "3", 3, 5, 1, 1},
    {'/', "\xC3\xB7", 0, 6, 1, 1}, {'0', "0", 1, 6, 2, 1}, {'.', ".", 3, 6, 1, 1},
};
static const KeyLook LOOK_FN = {0x1E2A3A, 0x34506B, 0x2E4560};      // function keys of CALC7-10E

// CALC7-10SC: the twin's keypad (twin_page.html, PAD10SC) - five columns by seven rows, no field empty: the
// functions on top with their second function in gold above (behind the gold f), ENTER and 0 over two, the
// operations down the left, and the stack column on the right: R down, LAST x, CLx, CLR, then the rounding
// switch and the firmware. Character = the key's character in emu::KEYS10SC.
struct Key10SC {
    char k;
    const char* label;
    const char* gold;
    uint8_t col, row, cs;
};
static const Key10SC KEYS_10SC[] = {
    {'F', "f", nullptr, 0, 0, 1}, {'Y', "y\xCB\xA3", "\xCB\xA3\xE2\x88\x9Ay", 1, 0, 1},
    {'L', "ln", "e\xCB\xA3", 2, 0, 1}, {'G', "log", "10\xCB\xA3", 3, 0, 1},
    {'j', "\xE2\x88\x9Ax", "x\xC2\xB2", 4, 0, 1},
    {'i', "1/x", "\xCF\x80", 0, 1, 1}, {'l', "STO", "FIX", 1, 1, 1}, {'m', "RCL", "SCI", 2, 1, 1},
    {'f', "x\xE2\x86\x94y", "STD", 3, 1, 1}, {'g', "R\xE2\x86\x93", nullptr, 4, 1, 1},
    {'c', "ENTER", nullptr, 0, 2, 2}, {'a', "CHS", nullptr, 2, 2, 1}, {'b', "EEX", nullptr, 3, 2, 1},
    {'h', "LAST x", nullptr, 4, 2, 1},
    {'/', "\xC3\xB7", nullptr, 0, 3, 1}, {'7', "7", nullptr, 1, 3, 1}, {'8', "8", nullptr, 2, 3, 1},
    {'9', "9", nullptr, 3, 3, 1}, {'d', "CLx", nullptr, 4, 3, 1},
    {'*', "\xC3\x97", nullptr, 0, 4, 1}, {'4', "4", nullptr, 1, 4, 1}, {'5', "5", nullptr, 2, 4, 1},
    {'6', "6", nullptr, 3, 4, 1}, {'e', "CLR", nullptr, 4, 4, 1},
    {'-', "\xE2\x88\x92", nullptr, 0, 5, 1}, {'1', "1", nullptr, 1, 5, 1}, {'2', "2", nullptr, 2, 5, 1},
    {'3', "3", nullptr, 3, 5, 1},
    {'+', "+", nullptr, 0, 6, 1}, {'0', "0", nullptr, 1, 6, 2}, {'.', ".", nullptr, 3, 6, 1},
};
static const KeyLook LOOK_GOLD = {0xC8961E, 0xE0B040, 0xA87C14};     // the gold f
static const uint32_t C_GOLD = 0xC8961E;                                // the labels behind f
extern "C" const lv_font_t font_gold_14;

static const char* label_of(char k) {
    switch (k) {
        case '/': return "\xC3\xB7";          // ÷
        case '*': return "\xC3\x97";          // ×
        case '-': return "\xE2\x88\x92";      // −
        case 'E': return "CE";
        default: {
            static char s[2][2];
            static int i;
            i ^= 1;
            s[i][0] = k;
            s[i][1] = 0;
            return s[i];
        }
    }
}

static const KeyLook& look_of(char k) {
    if (k == 'C' || k == 'E') return LOOK_CLEAR;
    if ((k >= '0' && k <= '9') || k == '.') return LOOK_DIGIT;
    return LOOK_OP;
}

// ---- state ----------------------------------------------------------------------------------
static lv_obj_t *s_tabview, *s_fw_btns, *s_window, *s_canvas, *s_info, *s_keypad, *s_lwin;
static lv_obj_t *s_touch_area, *s_dot, *s_touch_label, *s_sys, *s_bl_label, *s_about;
static lv_obj_t* s_keybtn[128];
static lv_obj_t *s_fine[4], *s_board_tab, *s_size_row, *s_size_btn[2];
static int s_fine_size, s_fine_size0;
static bool s_fine_pinch;
static float s_fine_d0 = 1.0f;

// ---- screen saver: 5 % backlight after 30 s without a touch -------------------------------------
// Measured on the board (user): about 105 mA at 100 %, 85 mA at 80 %, 52 mA at 5 %. Never fully dark:
// a dark screen would look switched off.
static const uint32_t SAVER_MS = 30000;
static const int SAVER_PERCENT = 5;
// Second stage: display off and light sleep, woken by a touch: after 10 minutes (tested on the board
// with 60 s: about 0 mA asleep, awake at once on a touch).
static const uint32_t SLEEP_MS = 10 * 60 * 1000;
static bool s_saver_on = true, s_sleep_on = true, s_dimmed, s_swallow;
static uint32_t s_last_touch;
static lv_obj_t *s_saver_sw, *s_sleep_sw, *s_rotate_sw;
static bool s_rotate_on = true;                      // turn to landscape with the board

bool ui_touch_filter(bool pressed) {
    if (pressed) {
        s_last_touch = lv_tick_get();
        if (s_dimmed) {                    // wake up; this touch is not passed on
            s_dimmed = false;
            s_swallow = true;
            ws28b::backlight_saver(-1);
        }
    }
    if (s_swallow) {
        if (!pressed) s_swallow = false;
        return false;
    }
    return pressed;
}

static void saver_tick(lv_timer_t*) {
    if (s_sleep_on && !s_swallow && lv_tick_get() - s_last_touch >= SLEEP_MS) {
        ws28b::sleep_until_touch();          // returns when a finger is on the panel
        sound::yawn();                       // ... and the board yawns as it wakes
        s_dimmed = false;
        s_swallow = !ws28b::sleep_info().by_motion;   // a waking finger presses nothing
        s_last_touch = lv_tick_get();
        lv_obj_invalidate(lv_screen_active());
        return;
    }
    if (s_saver_on && !s_dimmed && !s_swallow && lv_tick_get() - s_last_touch >= SAVER_MS) {
        s_dimmed = true;
        ws28b::backlight_saver(SAVER_PERCENT);
    }
}

// the fingers for gestures, none while the screen is dark or the waking touch is still down
static int fingers(ws28b::TouchPoint* p, int max) { return s_dimmed || s_swallow ? 0 : ws28b::touch_points(p, max); }
static uint16_t* s_pixels;
static emu::Frame s_last;
static bool s_have_last, s_err, s_err_sync = true;
static leds::Font s_font = leds::F5X7;            // font of the hex displays (BOARD tab)
static lv_obj_t* s_font_btns;

static lv_obj_t* text(lv_obj_t* parent, const char* t, const lv_font_t* f, lv_color_t c) {
    lv_obj_t* l = lv_label_create(parent);
    lv_label_set_text(l, t);
    lv_obj_set_style_text_font(l, f, 0);
    lv_obj_set_style_text_color(l, c, 0);
    lv_obj_set_width(l, LV_PCT(100));
    lv_label_set_long_mode(l, LV_LABEL_LONG_WRAP);
    return l;
}

// ---- start screen: the 4004 and the four who made it ------------------------------------------
// One picture in the style of a 1971 data sheet (esp32/idf/art/draw_splash.py): tinted graph paper,
// earth-tone stripes, the C4004 with gold leads and gold lid, the homage to the four, the trademark note
// and the copyright. It is held at twice the panel's resolution and drawn by zoom.cpp into a canvas:
// two fingers zoom up to 3x, one finger moves, one tap returns to the full page. At full page a
// tap closes it, and so do 15 s without a touch.
static lv_obj_t* s_splash;
static lv_timer_t* s_splash_timer;
static uint16_t* s_splash_px;
static zoom::View s_view(ws28b::WIDTH, ws28b::HEIGHT);
static bool s_splash_fine;                       // the picture on screen is the smooth one
static const uint32_t SPLASH_IDLE_MS = 15000;
static const uint32_t SPLASH_FINE_MS = 120;      // after the fingers stop: the smooth picture

static void close_splash() {
    if (s_splash_timer) {
        lv_timer_delete(s_splash_timer);
        s_splash_timer = nullptr;
    }
    if (s_splash) {
        lv_obj_delete(s_splash);
        s_splash = nullptr;
    }
    if (s_splash_px) {
        lv_free(s_splash_px);
        s_splash_px = nullptr;
    }
}

static void splash_draw(bool smooth) {
    zoom::render(s_splash_px, ws28b::WIDTH, ws28b::HEIGHT, img_splash.data, (int)img_splash.header.stride, s_view,
                 smooth);
    s_splash_fine = smooth;
    lv_obj_invalidate(s_splash);
}

static void splash_tick(lv_timer_t*) {
    ws28b::TouchPoint tp[2];
    int n = fingers(tp, 2);
    zoom::Pt p[2];
    for (int i = 0; i < n; i++) p[i] = {tp[i].x, tp[i].y};
    uint32_t now = lv_tick_get();
    zoom::Event ev = s_view.update(n, p, now);
    if (ev == zoom::CLOSE) {
        close_splash();
        return;
    }
    if (ev == zoom::REDRAW) splash_draw(false);
    if (!s_view.moving() && !s_splash_fine && now - s_view.last_activity() >= SPLASH_FINE_MS) splash_draw(true);
    if (!s_view.moving() && s_view.z() == 1.0f && now - s_view.last_activity() >= SPLASH_IDLE_MS) close_splash();
}

static void show_splash() {
    if (s_splash) return;
    s_splash_px = (uint16_t*)lv_malloc((size_t)ws28b::WIDTH * ws28b::HEIGHT * 2);
    if (!s_splash_px) return;
    s_splash = lv_canvas_create(lv_layer_top());
    lv_canvas_set_buffer(s_splash, s_splash_px, ws28b::WIDTH, ws28b::HEIGHT, LV_COLOR_FORMAT_RGB565);
    lv_obj_set_pos(s_splash, 0, 0);
    lv_obj_add_flag(s_splash, LV_OBJ_FLAG_CLICKABLE);   // takes the touches, so nothing below reacts
    s_view.reset();
    splash_draw(true);
    s_view.wake(lv_tick_get());                         // the idle time starts now
    s_splash_timer = lv_timer_create(splash_tick, 20, nullptr);
}

static void on_about(lv_event_t*) { show_splash(); }

// ---- Busicom 141-PF: paper strip, panel, keyboard -------------------------------------------
// The 141-PF has no display: it prints. The view replaces the LED window and the keypad of the CALC
// tab. Keyboard after the keyboard chart of the original operating instructions (four groups:
// S EX C CE | digits | - <> + / x = | sqrt CM % RM M=- M- M=+ M+); the sqrt key of the square root
// model sits in the free place next to CM. Each hammer stroke clicks the buzzer (emu.cpp).
static const int PW = 262, PH = 224;                 // paper canvas
static const int P_ROW = 20, P_CHAR = 11, P_LEFT = 6;
static lv_obj_t *s_v141, *s_pcanvas, *s_lamp[3], *s_dp_btns, *s_rnd_btns, *s_feed, *s_kpad141, *s_p141info;
static lv_obj_t* s_key141[mcs4::P141_NKEYS];
static uint16_t* s_ppx;
static uint32_t s_p_lines = 0xFFFFFFFFu;
// scrolling the paper back: a finger drags the strip down to bring older lines into the window,
// up again to come back; a tap without moving returns to the line under the hammers
static int32_t s_p_off = 0;                    // pixels scrolled back, 0 = live
static int32_t s_p_off0, s_p_y0;
static bool s_p_moved, s_p_dirty;
static mcs4::P141Line s_p_cur;
static uint8_t s_dp141 = 0, s_rnd141 = 0;
static const uint8_t DP_VALUES[] = {0, 1, 2, 3, 4, 5, 6, 8};
static const uint8_t RND_VALUES[] = {8, 0, 1};       // IN, FL, 5/4 as on the panel

struct Key141 {
    const char* name;           // as in mcs4::P141_KEYS
    const char* label;
    const char* sub;            // second line, small (memory keys)
    uint8_t col, row, cs, rs;
    const KeyLook* look;
};
static const Key141 KEYS141[] = {
    {"S", "S", nullptr, 0, 0, 1, 1, &LOOK_CLEAR}, {"EX", "EX", nullptr, 0, 1, 1, 1, &LOOK_OP},
    {"C", "C", nullptr, 0, 2, 1, 1, &LOOK_CLEAR}, {"CE", "CE", nullptr, 0, 3, 1, 1, &LOOK_CLEAR},
    {"7", "7", nullptr, 1, 0, 1, 1, &LOOK_DIGIT}, {"8", "8", nullptr, 2, 0, 1, 1, &LOOK_DIGIT},
    {"9", "9", nullptr, 3, 0, 1, 1, &LOOK_DIGIT}, {"4", "4", nullptr, 1, 1, 1, 1, &LOOK_DIGIT},
    {"5", "5", nullptr, 2, 1, 1, 1, &LOOK_DIGIT}, {"6", "6", nullptr, 3, 1, 1, 1, &LOOK_DIGIT},
    {"1", "1", nullptr, 1, 2, 1, 1, &LOOK_DIGIT}, {"2", "2", nullptr, 2, 2, 1, 1, &LOOK_DIGIT},
    {"3", "3", nullptr, 3, 2, 1, 1, &LOOK_DIGIT}, {"0", "0", nullptr, 1, 3, 1, 1, &LOOK_DIGIT},
    {"00", "00", nullptr, 2, 3, 1, 1, &LOOK_DIGIT}, {".", ".", nullptr, 3, 3, 1, 1, &LOOK_DIGIT},
    {"-", "\xE2\x88\x92", nullptr, 4, 0, 1, 1, &LOOK_OP}, {"DIAMOND", "\xE2\x97\x87", nullptr, 5, 0, 1, 1, &LOOK_OP},
    {"+", "+", nullptr, 4, 1, 1, 2, &LOOK_OP}, {"/", "\xC3\xB7", nullptr, 5, 1, 1, 1, &LOOK_OP},
    {"*", "\xC3\x97", nullptr, 5, 2, 1, 1, &LOOK_OP}, {"=", "=", nullptr, 4, 3, 2, 1, &LOOK_OP},
    {"SQRT", "\xE2\x88\x9A", nullptr, 6, 0, 1, 1, &LOOK_OP}, {"CM", "CM", nullptr, 7, 0, 1, 1, &LOOK_OP},
    {"%", "%", nullptr, 6, 1, 1, 1, &LOOK_OP}, {"RM", "RM", nullptr, 7, 1, 1, 1, &LOOK_OP},
    {"M=-", "M", "=\xE2\x88\x92", 6, 2, 1, 1, &LOOK_OP}, {"M-", "M", "\xE2\x88\x92", 7, 2, 1, 1, &LOOK_OP},
    {"M=+", "M", "=+", 6, 3, 1, 1, &LOOK_OP}, {"M+", "M", "+", 7, 3, 1, 1, &LOOK_OP},
};

static void on_key141(lv_event_t* e) {
    emu::key141((int)(intptr_t)lv_event_get_user_data(e));
    sound::click();
}
static void send_switches() { emu::switch141(s_dp141, s_rnd141); }
static void on_dp(lv_event_t* e) {
    uint32_t id = lv_buttonmatrix_get_selected_button((lv_obj_t*)lv_event_get_target(e));
    if (id >= sizeof DP_VALUES) return;
    s_dp141 = DP_VALUES[id];
    send_switches();
    sound::click();
}
static void on_rnd(lv_event_t* e) {
    uint32_t id = lv_buttonmatrix_get_selected_button((lv_obj_t*)lv_event_get_target(e));
    if (id >= sizeof RND_VALUES) return;
    s_rnd141 = RND_VALUES[id];
    send_switches();
    sound::click();
}
static lv_obj_t* s_engine;
static void on_engine(lv_event_t* e) {
    uint32_t id = lv_buttonmatrix_get_selected_button((lv_obj_t*)lv_event_get_target(e));
    emu::engine141(id == 1);
    s_p_off = 0;
    s_p_dirty = true;
    sound::click();
}
static void on_feed(lv_event_t* e) {
    lv_event_code_t c = lv_event_get_code(e);
    emu::feed141(c == LV_EVENT_PRESSED);
}

static int32_t paper_max() {
    emu::Paper141 p;
    emu::paper141(&p);
    uint32_t n = p.lines < emu::PAPER ? p.lines : emu::PAPER;
    return (int32_t)n * P_ROW;                  // back until the first line sits under the hammers again
}
static void on_paper(lv_event_t* e) {
    lv_indev_t* in = lv_indev_active();
    if (!in) return;
    lv_point_t pt;
    lv_indev_get_point(in, &pt);
    lv_event_code_t c = lv_event_get_code(e);
    if (c == LV_EVENT_PRESSED) {
        s_p_y0 = pt.y;
        s_p_off0 = s_p_off;
        s_p_moved = false;
    } else if (c == LV_EVENT_PRESSING) {
        int32_t dy = pt.y - s_p_y0;
        if (dy > 6 || dy < -6) s_p_moved = true;
        if (!s_p_moved) return;
        int32_t off = s_p_off0 + dy, m = paper_max();
        off = off < 0 ? 0 : off > m ? m : off;
        if (off != s_p_off) {
            s_p_off = off;
            s_p_dirty = true;
        }
    } else if (c == LV_EVENT_RELEASED && !s_p_moved && s_p_off) {
        s_p_off = 0;                             // a tap: back to the line under the hammers
        s_p_dirty = true;
    }
}

static lv_obj_t* panel_label(lv_obj_t* parent, const char* t) {
    lv_obj_t* l = lv_label_create(parent);
    lv_obj_set_style_text_font(l, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(l, C_DIM, 0);
    lv_label_set_text(l, t);
    return l;
}
static lv_obj_t* choice(lv_obj_t* parent, const char** map, int checked, lv_event_cb_t cb, int h) {
    lv_obj_t* m = lv_buttonmatrix_create(parent);
    lv_buttonmatrix_set_map(m, map);
    lv_buttonmatrix_set_one_checked(m, true);
    lv_buttonmatrix_set_button_ctrl_all(m, LV_BUTTONMATRIX_CTRL_CHECKABLE);
    lv_buttonmatrix_set_button_ctrl(m, (uint32_t)checked, LV_BUTTONMATRIX_CTRL_CHECKED);
    lv_obj_set_size(m, LV_PCT(100), h);
    lv_obj_set_style_pad_all(m, 2, 0);
    lv_obj_set_style_pad_gap(m, 3, 0);
    lv_obj_set_style_text_font(m, &lv_font_montserrat_16, 0);
    lv_obj_set_style_bg_color(m, lv_color_hex(0xE9E2CF), (lv_style_selector_t)LV_PART_ITEMS | LV_STATE_CHECKED);
    lv_obj_set_style_text_color(m, lv_color_hex(0x222222), (lv_style_selector_t)LV_PART_ITEMS | LV_STATE_CHECKED);
    lv_obj_add_event_cb(m, cb, LV_EVENT_VALUE_CHANGED, nullptr);
    return m;
}

static void view141(lv_obj_t* tab) {
    s_v141 = lv_obj_create(tab);
    lv_obj_set_width(s_v141, LV_PCT(100));
    lv_obj_set_flex_grow(s_v141, 1);
    lv_obj_set_style_bg_opa(s_v141, LV_OPA_TRANSP, 0);
    lv_obj_set_style_border_width(s_v141, 0, 0);
    lv_obj_set_style_pad_all(s_v141, 0, 0);
    lv_obj_set_style_pad_row(s_v141, 8, 0);
    lv_obj_set_flex_flow(s_v141, LV_FLEX_FLOW_COLUMN);
    lv_obj_clear_flag(s_v141, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_add_flag(s_v141, LV_OBJ_FLAG_HIDDEN);

    lv_obj_t* top = lv_obj_create(s_v141);
    lv_obj_set_size(top, LV_PCT(100), PH + 8);
    lv_obj_set_style_bg_opa(top, LV_OPA_TRANSP, 0);
    lv_obj_set_style_border_width(top, 0, 0);
    lv_obj_set_style_pad_all(top, 0, 0);
    lv_obj_clear_flag(top, LV_OBJ_FLAG_SCROLLABLE);

    // the paper, seen through the window of the printer
    lv_obj_t* win = lv_obj_create(top);
    lv_obj_set_size(win, PW + 8, PH + 8);
    lv_obj_set_pos(win, 0, 0);
    lv_obj_set_style_pad_all(win, 2, 0);
    lv_obj_set_style_bg_color(win, lv_color_hex(0x111111), 0);
    lv_obj_set_style_border_color(win, lv_color_hex(0x55524A), 0);
    lv_obj_set_style_border_width(win, 2, 0);
    lv_obj_set_style_radius(win, 6, 0);
    lv_obj_clear_flag(win, LV_OBJ_FLAG_SCROLLABLE);
    s_ppx = (uint16_t*)lv_malloc(PW * PH * 2);
    s_pcanvas = lv_canvas_create(win);
    lv_canvas_set_buffer(s_pcanvas, s_ppx, PW, PH, LV_COLOR_FORMAT_RGB565);
    lv_canvas_fill_bg(s_pcanvas, lv_color_hex(0xFBFAF3), LV_OPA_COVER);
    lv_obj_center(s_pcanvas);
    lv_obj_add_flag(s_pcanvas, LV_OBJ_FLAG_CLICKABLE);
    lv_obj_clear_flag(s_pcanvas, LV_OBJ_FLAG_GESTURE_BUBBLE);   // a drag on the paper never switches the calculator
    lv_obj_add_event_cb(s_pcanvas, on_paper, LV_EVENT_PRESSED, nullptr);
    lv_obj_add_event_cb(s_pcanvas, on_paper, LV_EVENT_PRESSING, nullptr);
    lv_obj_add_event_cb(s_pcanvas, on_paper, LV_EVENT_RELEASED, nullptr);

    // the panel: lamps, decimal point, round off, paper feed
    lv_obj_t* pan = lv_obj_create(top);
    lv_obj_set_size(pan, 460 - PW - 16, PH + 8);
    lv_obj_set_pos(pan, PW + 16, 0);
    lv_obj_set_style_bg_color(pan, lv_color_hex(0x2B2A28), 0);
    lv_obj_set_style_border_width(pan, 0, 0);
    lv_obj_set_style_radius(pan, 8, 0);
    lv_obj_set_style_pad_all(pan, 6, 0);
    lv_obj_set_style_pad_row(pan, 3, 0);
    lv_obj_set_flex_flow(pan, LV_FLEX_FLOW_COLUMN);
    lv_obj_clear_flag(pan, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_t* lamps = lv_obj_create(pan);
    lv_obj_set_size(lamps, LV_PCT(100), 30);
    lv_obj_set_style_bg_opa(lamps, LV_OPA_TRANSP, 0);
    lv_obj_set_style_border_width(lamps, 0, 0);
    lv_obj_set_style_pad_all(lamps, 0, 0);
    lv_obj_set_flex_flow(lamps, LV_FLEX_FLOW_ROW);
    lv_obj_set_style_pad_column(lamps, 5, 0);
    lv_obj_clear_flag(lamps, LV_OBJ_FLAG_SCROLLABLE);
    static const char* LAMP[] = {"OVF", "NEG", "M"};
    for (int i = 0; i < 3; i++) {
        s_lamp[i] = lv_obj_create(lamps);
        lv_obj_set_size(s_lamp[i], 52, 28);
        lv_obj_set_style_radius(s_lamp[i], 7, 0);
        lv_obj_set_style_border_width(s_lamp[i], 1, 0);
        lv_obj_set_style_border_color(s_lamp[i], lv_color_hex(0x666666), 0);
        lv_obj_set_style_bg_color(s_lamp[i], lv_color_hex(0x3D3B37), 0);
        lv_obj_set_style_pad_all(s_lamp[i], 0, 0);
        lv_obj_clear_flag(s_lamp[i], LV_OBJ_FLAG_SCROLLABLE);
        lv_obj_t* l = lv_label_create(s_lamp[i]);
        lv_obj_set_style_text_font(l, &lv_font_montserrat_14, 0);
        lv_obj_set_style_text_color(l, lv_color_hex(0x888888), 0);
        lv_label_set_text(l, LAMP[i]);
        lv_obj_center(l);
    }
    panel_label(pan, "DECIMAL POINT");
    static const char* DPMAP[] = {"0", "1", "2", "3", "\n", "4", "5", "6", "8", ""};
    s_dp_btns = choice(pan, DPMAP, 0, on_dp, 62);
    panel_label(pan, "ROUND OFF");
    static const char* RNDMAP[] = {"IN", "FL", "5/4", ""};
    s_rnd_btns = choice(pan, RNDMAP, 1, on_rnd, 32);
    lv_obj_t* frow = lv_obj_create(pan);           // paper feed and the engine: the 4004 or the native VM
    lv_obj_set_size(frow, LV_PCT(100), 34);
    lv_obj_set_style_bg_opa(frow, LV_OPA_TRANSP, 0);
    lv_obj_set_style_border_width(frow, 0, 0);
    lv_obj_set_style_pad_all(frow, 0, 0);
    lv_obj_set_style_pad_column(frow, 4, 0);
    lv_obj_set_flex_flow(frow, LV_FLEX_FLOW_ROW);
    lv_obj_clear_flag(frow, LV_OBJ_FLAG_SCROLLABLE);
    s_feed = lv_button_create(frow);
    lv_obj_set_size(s_feed, 58, 34);
    lv_obj_set_style_bg_color(s_feed, lv_color_hex(0x444444), 0);
    lv_obj_set_style_bg_color(s_feed, lv_color_hex(0xE8A33A), LV_STATE_PRESSED);
    lv_obj_t* fl = lv_label_create(s_feed);
    lv_obj_set_style_text_font(fl, &lv_font_montserrat_14, 0);
    lv_label_set_text(fl, "FEED");
    lv_obj_center(fl);
    lv_obj_add_event_cb(s_feed, on_feed, LV_EVENT_PRESSED, nullptr);
    lv_obj_add_event_cb(s_feed, on_feed, LV_EVENT_RELEASED, nullptr);
    lv_obj_add_event_cb(s_feed, on_feed, LV_EVENT_PRESS_LOST, nullptr);
    static const char* ENGMAP[] = {"4004", "VM", ""};
    s_engine = choice(frow, ENGMAP, 0, on_engine, 34);
    lv_obj_set_flex_grow(s_engine, 1);

    // keyboard: 8 columns x 4 rows
    s_kpad141 = lv_obj_create(s_v141);
    lv_obj_set_width(s_kpad141, LV_PCT(100));
    lv_obj_set_flex_grow(s_kpad141, 1);
    lv_obj_set_style_bg_opa(s_kpad141, LV_OPA_TRANSP, 0);
    lv_obj_set_style_border_width(s_kpad141, 0, 0);
    lv_obj_set_style_pad_all(s_kpad141, 0, 0);
    lv_obj_set_style_pad_gap(s_kpad141, 5, 0);
    lv_obj_set_layout(s_kpad141, LV_LAYOUT_GRID);
    lv_obj_clear_flag(s_kpad141, LV_OBJ_FLAG_SCROLLABLE);
    static const int32_t COLS8[] = {LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1),
                                    LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_TEMPLATE_LAST};
    static const int32_t ROWS4[] = {LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_TEMPLATE_LAST};
    lv_obj_set_grid_dsc_array(s_kpad141, COLS8, ROWS4);
    memset(s_key141, 0, sizeof s_key141);
    for (const Key141& k : KEYS141) {
        int idx = mcs4::p141_key(k.name);
        lv_obj_t* b = lv_button_create(s_kpad141);
        lv_obj_set_grid_cell(b, LV_GRID_ALIGN_STRETCH, k.col, k.cs, LV_GRID_ALIGN_STRETCH, k.row, k.rs);
        lv_obj_set_style_radius(b, 14, 0);
        lv_obj_set_style_bg_color(b, lv_color_hex(k.look->bg), 0);
        lv_obj_set_style_bg_color(b, lv_color_hex(k.look->pressed), LV_STATE_PRESSED);
        lv_obj_set_style_border_color(b, lv_color_hex(k.look->border), 0);
        lv_obj_set_style_border_width(b, 1, 0);
        lv_obj_set_style_shadow_width(b, 0, 0);
        lv_obj_set_style_pad_all(b, 0, 0);
        lv_obj_t* l = lv_label_create(b);
        lv_label_set_text(l, k.label);
        lv_obj_set_style_text_font(l, &font_keys_22, 0);
        lv_obj_set_style_text_color(l, lv_color_hex(0xEEEEEE), 0);
        if (k.sub) {
            lv_obj_align(l, LV_ALIGN_CENTER, 0, -8);
            lv_obj_t* s2 = lv_label_create(b);
            lv_label_set_text(s2, k.sub);
            lv_obj_set_style_text_font(s2, &font_ui_14, 0);
            lv_obj_set_style_text_color(s2, lv_color_hex(0xEEEEEE), 0);
            lv_obj_align(s2, LV_ALIGN_CENTER, 0, 12);
        } else {
            lv_obj_center(l);
        }
        if (!strcmp(k.name, "S")) {                  // the overlined S of the chart
            lv_obj_t* bar = lv_obj_create(b);
            lv_obj_set_size(bar, 14, 2);
            lv_obj_set_style_bg_color(bar, lv_color_hex(0xEEEEEE), 0);
            lv_obj_set_style_border_width(bar, 0, 0);
            lv_obj_set_style_radius(bar, 0, 0);
            lv_obj_align(bar, LV_ALIGN_CENTER, 0, -15);
            lv_obj_clear_flag(bar, LV_OBJ_FLAG_CLICKABLE);
        }
        lv_obj_add_event_cb(b, on_key141, LV_EVENT_PRESSED, (void*)(intptr_t)idx);
        if (idx >= 0) s_key141[idx] = b;
    }
}

// draws the paper anew: the line under the hammers at the bottom, the printed lines above it
static void draw_char(lv_layer_t* layer, const char* t, int x, int y, bool red) {
    lv_draw_label_dsc_t d;
    lv_draw_label_dsc_init(&d);
    d.font = &font_paper_18;
    d.color = red ? lv_color_hex(0xB3261E) : lv_color_hex(0x1D1C1A);
    d.text = t;
    lv_area_t a = {x, y, x + 40, y + P_ROW};
    lv_draw_label(layer, &d, &a);
}
static void draw_line141(lv_layer_t* layer, const mcs4::P141Line& l, int y) {
    for (uint8_t c = 0; c < mcs4::P141_COLUMNS; c++) {
        if (!l.cell[c]) continue;
        int x = c < 15 ? P_LEFT + c * P_CHAR : c == 16 ? P_LEFT + 16 * P_CHAR : P_LEFT + 19 * P_CHAR;
        draw_char(layer, mcs4::p141_char(c, l.cell[c] - 1), x, y, (l.red >> c) & 1);
    }
}
static void paper_tick() {
    emu::Paper141 p;
    emu::paper141(&p);
    for (int i = 0; i < 3; i++) {
        bool on = (p.lamps >> (i == 0 ? 1 : i == 1 ? 2 : 0)) & 1;   // OVF bit1, NEG bit2, M bit0
        lv_color_t c = i == 2 ? lv_color_hex(0xFFD23D) : lv_color_hex(0xFF6A3D);
        lv_obj_set_style_bg_color(s_lamp[i], on ? c : lv_color_hex(0x3D3B37), 0);
        lv_obj_set_style_text_color(lv_obj_get_child(s_lamp[i], 0), on ? lv_color_hex(0x3A0D00) : lv_color_hex(0x888888), 0);
    }
    bool same = p.lines == s_p_lines && !memcmp(&p.current, &s_p_cur, sizeof s_p_cur);
    if (same && !s_p_dirty) return;
    if (s_p_off && s_p_lines != 0xFFFFFFFFu && p.lines > s_p_lines)
        s_p_off += (int32_t)(p.lines - s_p_lines) * P_ROW;   // scrolled back: the view stays where it is
    if (s_p_off) {
        int32_t m = paper_max();
        if (s_p_off > m) s_p_off = m;
    }
    if (same && s_p_off && !s_p_dirty) return;     // printing below the view: nothing to draw
    s_p_dirty = false;
    s_p_lines = p.lines;
    s_p_cur = p.current;
    lv_canvas_fill_bg(s_pcanvas, lv_color_hex(0xFBFAF3), LV_OPA_COVER);
    lv_layer_t layer;
    lv_canvas_init_layer(s_pcanvas, &layer);
    int y = PH - P_ROW - 2 + s_p_off;
    if (y < PH) draw_line141(&layer, p.current, y);
    mcs4::P141Line l;
    for (uint32_t i = p.lines; i > 0 && y > -P_ROW; i--) {
        y -= P_ROW;
        if (y < PH && emu::paper_line141(i - 1, &l)) draw_line141(&layer, l, y);
    }
    if (s_p_off) {                                 // where we are: lines back, and how to return
        lv_draw_rect_dsc_t r;
        lv_draw_rect_dsc_init(&r);
        r.bg_color = lv_color_hex(0x2B2A28);
        r.bg_opa = LV_OPA_80;
        lv_area_t a = {0, PH - 20, PW - 1, PH - 1};
        lv_draw_rect(&layer, &r, &a);
        char t[48];
        snprintf(t, sizeof t, "%ld lines back - tap: live", (long)((s_p_off + P_ROW / 2) / P_ROW));
        lv_draw_label_dsc_t d;
        lv_draw_label_dsc_init(&d);
        d.font = &font_ui_14;
        d.color = lv_color_hex(0xE8A33A);
        d.text = t;
        d.align = LV_TEXT_ALIGN_CENTER;
        lv_area_t ta = {0, PH - 18, PW - 1, PH - 2};
        lv_draw_label(&layer, &d, &ta);
    }
    lv_canvas_finish_layer(s_pcanvas, &layer);
}

// ---- CALC tab -------------------------------------------------------------------------------
// CALC7-10E's rounding switch, in both keypads (portrait and landscape)
static lv_obj_t* s_ten_btn[2];
static bool s_ten = false;
static void ten_label(lv_obj_t* b) {
    if (!b) return;
    lv_label_set_text(lv_obj_get_child(b, 0), s_ten ? "ROUND\n10 DIG" : "ROUND\nGUARD");
    if (s_ten) lv_obj_add_state(b, LV_STATE_CHECKED);
    else lv_obj_clear_state(b, LV_STATE_CHECKED);
}
static void on_ten(lv_event_t*) {
    s_ten = !s_ten;
    emu::switch10e(s_ten);
    ten_label(s_ten_btn[0]);
    ten_label(s_ten_btn[1]);
    sound::click();
}

// CALC7-10E's firmware: CALC7-10E or CALC7-10E/S (SOROBAN byte code), in both keypads
static lv_obj_t* s_sb_btn[2];
static int s_sb = 0;                              // 0 CALC7-10E, 1 /S, 2 /S+
static void sb_label(lv_obj_t* b) {
    if (!b) return;
    static const char* const T[] = {"FIRMWARE\n10E", "FIRMWARE\n10E/S", "FIRMWARE\n10E/S+", "FIRMWARE\n10SC"};
    lv_label_set_text(lv_obj_get_child(b, 0), T[s_sb]);
    if (s_sb) lv_obj_add_state(b, LV_STATE_CHECKED);
    else lv_obj_clear_state(b, LV_STATE_CHECKED);
}
static void rebuild10(void*);
static void on_sb(lv_event_t*) {
    int was = s_sb;
    s_sb = (s_sb + 1) % 4;
    emu::soroban10e(s_sb);
    sb_label(s_sb_btn[0]);
    sb_label(s_sb_btn[1]);
    sound::click();
    if ((was == 3) != (s_sb == 3)) lv_async_call(rebuild10, nullptr);   // other keys: after this event, not inside it
}

static void on_foot(lv_event_t* e) {          // a tap on the footer, just below the FIRMWARE button
    lv_obj_t* b = s_sb_btn[0];
    if (!b || emu::firmware() != emu::CALC10E || lv_obj_has_flag(b, LV_OBJ_FLAG_HIDDEN)) return;
    lv_point_t p;
    lv_indev_get_point(lv_indev_active(), &p);
    lv_area_t a;
    lv_obj_get_coords(b, &a);
    if (a.x2 < 0 || !lv_obj_is_visible(b) || p.x < a.x1 - 18 || p.x > a.x2 + 18) return;
    on_sb(e);
}

static void on_key(lv_event_t* e) {
    char k = (char)(intptr_t)lv_event_get_user_data(e);
    emu::key(k);
    sound::click();
}

static lv_obj_t* key_button(lv_obj_t* pad, const KeyLook& lk, int col, int cs, int row, int rs) {
    lv_obj_t* b = lv_button_create(pad);
    lv_obj_set_grid_cell(b, LV_GRID_ALIGN_STRETCH, col, cs, LV_GRID_ALIGN_STRETCH, row, rs);
    lv_obj_set_style_radius(b, 6, 0);
    lv_obj_set_style_bg_color(b, lv_color_hex(lk.bg), 0);
    lv_obj_set_style_bg_color(b, lv_color_hex(lk.pressed), LV_STATE_PRESSED);
    lv_obj_set_style_border_color(b, lv_color_hex(lk.border), 0);
    lv_obj_set_style_border_width(b, 1, 0);
    lv_obj_set_style_shadow_width(b, 0, 0);
    lv_obj_set_style_pad_all(b, 0, 0);
    return b;
}

static void fill_keypad10sc(lv_obj_t* pad, lv_obj_t** map);
static void board_buttons10(lv_obj_t* pad, int sw_col, int sw_row, int fw_col, int fw_row);
// CALC7-10E: five columns, seven rows
static void fill_keypad10e(lv_obj_t* pad, lv_obj_t** map) {
    if (s_sb == 3) {
        fill_keypad10sc(pad, map);
        return;
    }
    static const int32_t COLS[] = {LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1),
                                   LV_GRID_TEMPLATE_LAST};
    static const int32_t ROWS[] = {LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1),
                                   LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_TEMPLATE_LAST};
    lv_obj_set_grid_dsc_array(pad, COLS, ROWS);
    for (const Key10E& k : KEYS_10E) {
        bool digit = (k.k >= '0' && k.k <= '9') || k.k == '.';
        bool op = k.k == '+' || k.k == '-' || k.k == '*' || k.k == '/';
        bool clr = k.k == 'd' || k.k == 'e';
        lv_obj_t* b = key_button(pad, digit ? LOOK_DIGIT : op ? LOOK_OP : clr ? LOOK_CLEAR : LOOK_FN, k.col, k.cs,
                                 k.row, k.rs);
        lv_obj_t* l = lv_label_create(b);
        lv_label_set_text(l, k.label);
        lv_obj_set_style_text_font(l, &font_keys_22, 0);
        lv_obj_set_style_text_color(l, lv_color_hex(0xEEEEEE), 0);
        lv_obj_center(l);
        lv_obj_add_event_cb(b, on_key, LV_EVENT_PRESSED, (void*)(intptr_t)k.k);
        map[(uint8_t)k.k & 127] = b;
    }
    board_buttons10(pad, 4, 5, 4, 6);         // the rounding switch, the firmware below it
}

// the rounding switch and the firmware button of the CALC7-10 board, in a given field
static void board_buttons10(lv_obj_t* pad, int sw_col, int sw_row, int fw_col, int fw_row) {
    lv_obj_t* fwb = key_button(pad, LOOK_DIGIT, fw_col, 1, fw_row, 1);
    lv_obj_set_style_bg_color(fwb, C_SEL, LV_STATE_CHECKED);
    lv_obj_set_style_border_color(fwb, C_SEL_BORDER, LV_STATE_CHECKED);
    lv_obj_t* fl = lv_label_create(fwb);
    lv_obj_set_style_text_font(fl, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(fl, lv_color_hex(0xEEEEEE), 0);
    lv_obj_set_style_text_align(fl, LV_TEXT_ALIGN_CENTER, 0);
    lv_obj_center(fl);
    lv_obj_add_event_cb(fwb, on_sb, LV_EVENT_CLICKED, nullptr);
    lv_obj_set_ext_click_area(fwb, 18);
    s_sb_btn[pad == s_keypad ? 0 : 1] = fwb;
    sb_label(fwb);
    lv_obj_t* sw = key_button(pad, LOOK_DIGIT, sw_col, 1, sw_row, 1);
    lv_obj_set_style_bg_color(sw, C_SEL, LV_STATE_CHECKED);
    lv_obj_set_style_border_color(sw, C_SEL_BORDER, LV_STATE_CHECKED);
    lv_obj_t* l = lv_label_create(sw);
    lv_obj_set_style_text_font(l, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(l, lv_color_hex(0xEEEEEE), 0);
    lv_obj_set_style_text_align(l, LV_TEXT_ALIGN_CENTER, 0);
    lv_obj_center(l);
    lv_obj_add_event_cb(sw, on_ten, LV_EVENT_CLICKED, nullptr);
    lv_obj_set_ext_click_area(sw, 6);
    s_ten_btn[pad == s_keypad ? 0 : 1] = sw;
    ten_label(sw);
}

// CALC7-10SC: the twin's layout, the gold labels above the keys
static void fill_keypad10sc(lv_obj_t* pad, lv_obj_t** map) {
    static const int32_t COLS[] = {LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1),
                                   LV_GRID_TEMPLATE_LAST};
    static const int32_t ROWS[] = {LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1),
                                   LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_TEMPLATE_LAST};
    lv_obj_set_grid_dsc_array(pad, COLS, ROWS);
    int gap = lv_obj_get_style_pad_column(pad, LV_PART_MAIN);
    lv_obj_set_style_pad_row(pad, gap > 5 ? gap / 2 : gap, 0);   // taller keys: room for the gold line
    for (const Key10SC& k : KEYS_10SC) {
        bool digit = (k.k >= '0' && k.k <= '9') || k.k == '.';
        bool op = k.k == '+' || k.k == '-' || k.k == '*' || k.k == '/';
        bool clr = k.k == 'd' || k.k == 'e';
        bool f = k.k == 'F';
        lv_obj_t* b = key_button(pad, f ? LOOK_GOLD : digit ? LOOK_DIGIT : op ? LOOK_OP : clr ? LOOK_CLEAR : LOOK_FN,
                                 k.col, k.cs, k.row, 1);
        if (f) {                                   // pressed and waiting: a light ring, as on the twin
            lv_obj_set_style_bg_color(b, lv_color_hex(LOOK_GOLD.bg), LV_STATE_CHECKED);
            lv_obj_set_style_border_color(b, lv_color_hex(0xFFF2C8), LV_STATE_CHECKED);
            lv_obj_set_style_border_width(b, 3, LV_STATE_CHECKED);
        }
        lv_obj_t* l = lv_label_create(b);
        lv_label_set_text(l, k.label);
        lv_obj_set_style_text_font(l, &font_keys_22, 0);
        lv_obj_set_style_text_color(l, lv_color_hex(f ? 0x1A1200 : 0xEEEEEE), 0);
        if (k.gold) {
            lv_obj_align(l, LV_ALIGN_BOTTOM_MID, 0, 2);   // the label box has air below the letters
            lv_obj_t* g = lv_label_create(b);
            lv_label_set_text(g, k.gold);
            lv_obj_set_style_text_font(g, &font_gold_14, 0);
            lv_obj_set_style_text_color(g, lv_color_hex(C_GOLD), 0);
            lv_obj_align(g, LV_ALIGN_TOP_MID, 0, 0);
        } else {
            lv_obj_center(l);
        }
        lv_obj_add_event_cb(b, on_key, LV_EVENT_PRESSED, (void*)(intptr_t)k.k);
        map[(uint8_t)k.k & 127] = b;
    }
    board_buttons10(pad, 4, 5, 4, 6);
}

// Fills a grid container with the keypad of a firmware, in the twin's layout; map[key] = its button.
static void fill_keypad(lv_obj_t* pad, lv_obj_t** map, emu::Fw fw) {
    static const int32_t COLS[] = {LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_TEMPLATE_LAST};
    static const int32_t ROWS4[] = {LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_TEMPLATE_LAST};
    static const int32_t ROWS5[] = {LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1), LV_GRID_FR(1),
                                    LV_GRID_TEMPLATE_LAST};
    lv_obj_clean(pad);
    memset(map, 0, 128 * sizeof(lv_obj_t*));
    // rows as far apart as columns; CALC7-10SC takes some of that for its two-line keys (fill_keypad10sc)
    lv_obj_set_style_pad_row(pad, lv_obj_get_style_pad_column(pad, LV_PART_MAIN), 0);
    s_ten_btn[pad == s_keypad ? 0 : 1] = nullptr;
    s_sb_btn[pad == s_keypad ? 0 : 1] = nullptr;
    if (fw == emu::CALC10E) {
        fill_keypad10e(pad, map);
        return;
    }
    bool c7 = fw == emu::CALC7;
    const Key* keys = c7 ? KEYS_CALC7 : KEYS_CALC8;
    int n = c7 ? (int)(sizeof(KEYS_CALC7) / sizeof(Key)) : (int)(sizeof(KEYS_CALC8) / sizeof(Key));
    lv_obj_set_grid_dsc_array(pad, COLS, c7 ? ROWS5 : ROWS4);
    for (int i = 0; i < n; i++) {
        const Key& k = keys[i];
        const KeyLook& lk = look_of(k.k);
        lv_obj_t* b = lv_button_create(pad);
        lv_obj_set_grid_cell(b, LV_GRID_ALIGN_STRETCH, k.col, k.cs, LV_GRID_ALIGN_STRETCH, k.row, k.rs);
        lv_obj_set_style_radius(b, 6, 0);
        lv_obj_set_style_bg_color(b, lv_color_hex(lk.bg), 0);
        lv_obj_set_style_bg_color(b, lv_color_hex(lk.pressed), LV_STATE_PRESSED);
        lv_obj_set_style_border_color(b, lv_color_hex(lk.border), 0);
        lv_obj_set_style_border_width(b, 1, 0);
        lv_obj_set_style_shadow_width(b, 0, 0);
        lv_obj_t* l = lv_label_create(b);
        lv_label_set_text(l, label_of(k.k));
        lv_obj_set_style_text_font(l, &font_keys_30, 0);
        lv_obj_set_style_text_color(l, lv_color_hex(0xEEEEEE), 0);
        lv_obj_center(l);
        lv_obj_add_event_cb(b, on_key, LV_EVENT_PRESSED, (void*)(intptr_t)k.k);
        map[(uint8_t)k.k & 127] = b;
    }
}

static void build_keys(emu::Fw fw) { fill_keypad(s_keypad, s_keybtn, fw); }
static void land_keys_rebuild();

static void land_keys_for(emu::Fw fw);

// Switches the calculator: firmware, both keypads, the buttons on top
static emu::Fw s_sel = emu::CALC8;             // chosen here; the emulator follows through its queue
// CALC7-10SC has keys of its own: both keypads anew when its firmware comes or goes
static void rebuild10(void*) {
    if (s_sel != emu::CALC10E) return;
    build_keys(emu::CALC10E);
    land_keys_rebuild();
}
static void show141(bool on);
// the frame of the display window: CALC8 and CALC8S sit on the perforated board (leds.cpp), the others
// behind their red window
static void window_frame(lv_obj_t* w, emu::Fw fw) {
    if (!w) return;
    bool board = fw == emu::CALC8 || fw == emu::CALC8S;
    lv_obj_set_style_bg_color(w, lv_color_hex(board ? 0x0F1A14 : 0x170303), 0);
    lv_obj_set_style_border_color(w, lv_color_hex(board ? 0x2F5A3E : 0x3A0C0A), 0);
}
static void select_fw(emu::Fw fw) {
    s_sel = fw;
    window_frame(s_window, fw);
    window_frame(s_lwin, fw);
    emu::select(fw);
    show141(fw == emu::BUSICOM141);
    if (fw != emu::BUSICOM141) {
        build_keys(fw);
        land_keys_for(fw);
    }
    lv_buttonmatrix_set_button_ctrl(s_fw_btns, (uint32_t)fw, LV_BUTTONMATRIX_CTRL_CHECKED);   // one checked
    s_have_last = false;
    s_err_sync = true;                         // a board that already shows its error does not sound again
}

static void show141(bool on) {
    lv_obj_t* calc[] = {s_window, s_info, s_keypad};
    for (lv_obj_t* o : calc) {
        if (on) lv_obj_add_flag(o, LV_OBJ_FLAG_HIDDEN);
        else lv_obj_clear_flag(o, LV_OBJ_FLAG_HIDDEN);
    }
    if (on) {
        lv_obj_clear_flag(s_v141, LV_OBJ_FLAG_HIDDEN);
        s_p_lines = 0xFFFFFFFFu;                 // draw the paper anew
        send_switches();                         // the panel's switches are the board's
    } else {
        lv_obj_add_flag(s_v141, LV_OBJ_FLAG_HIDDEN);
    }
}

static void on_fw(lv_event_t* e) {
    lv_obj_t* m = (lv_obj_t*)lv_event_get_target(e);
    uint32_t id = lv_buttonmatrix_get_selected_button(m);
    if (id >= (uint32_t)emu::FW_COUNT) return;
    select_fw((emu::Fw)id);
}

static void calc_tab(lv_obj_t* tab) {
    lv_obj_set_style_pad_all(tab, 10, 0);
    lv_obj_set_flex_flow(tab, LV_FLEX_FLOW_COLUMN);
    lv_obj_set_style_pad_row(tab, 10, 0);
    lv_obj_clear_flag(tab, LV_OBJ_FLAG_SCROLLABLE);

    static const char* FWMAP[] = {"CALC8", "CALC8S", "CALC7", "7-10E", "141-PF", ""};
    s_fw_btns = lv_buttonmatrix_create(tab);
    lv_buttonmatrix_set_map(s_fw_btns, FWMAP);
    lv_buttonmatrix_set_one_checked(s_fw_btns, true);
    lv_buttonmatrix_set_button_ctrl_all(s_fw_btns, LV_BUTTONMATRIX_CTRL_CHECKABLE);
    lv_buttonmatrix_set_button_ctrl(s_fw_btns, 0, LV_BUTTONMATRIX_CTRL_CHECKED);
    lv_obj_set_size(s_fw_btns, LV_PCT(100), 56);
    lv_obj_set_style_text_font(s_fw_btns, &lv_font_montserrat_20, 0);
    lv_obj_set_style_bg_color(s_fw_btns, C_SEL, (lv_style_selector_t)LV_PART_ITEMS | LV_STATE_CHECKED);
    lv_obj_set_style_border_color(s_fw_btns, C_SEL_BORDER, (lv_style_selector_t)LV_PART_ITEMS | LV_STATE_CHECKED);
    lv_obj_set_style_border_width(s_fw_btns, 1, (lv_style_selector_t)LV_PART_ITEMS | LV_STATE_CHECKED);
    lv_obj_add_event_cb(s_fw_btns, on_fw, LV_EVENT_VALUE_CHANGED, nullptr);

    // the display window: the LEDs are drawn into a canvas by leds.cpp
    s_window = lv_obj_create(tab);
    lv_obj_set_size(s_window, leds::W + 8, leds::H + 8);
    lv_obj_set_style_pad_all(s_window, 2, 0);
    lv_obj_set_style_bg_color(s_window, lv_color_hex(0x170303), 0);
    lv_obj_set_style_border_color(s_window, lv_color_hex(0x3A0C0A), 0);
    lv_obj_set_style_border_width(s_window, 2, 0);
    lv_obj_set_style_radius(s_window, 6, 0);
    lv_obj_clear_flag(s_window, LV_OBJ_FLAG_SCROLLABLE);
    window_frame(s_window, s_sel);
    s_pixels = (uint16_t*)lv_malloc(leds::W * leds::H * 2);
    s_canvas = lv_canvas_create(s_window);
    lv_canvas_set_buffer(s_canvas, s_pixels, leds::W, leds::H, LV_COLOR_FORMAT_RGB565);
    lv_obj_center(s_canvas);

    s_info = lv_label_create(tab);
    lv_obj_set_style_text_color(s_info, C_DIM, 0);
    lv_obj_set_style_text_font(s_info, &lv_font_montserrat_14, 0);
    lv_label_set_text(s_info, "");

    s_keypad = lv_obj_create(tab);
    lv_obj_set_width(s_keypad, LV_PCT(100));
    lv_obj_set_flex_grow(s_keypad, 1);
    lv_obj_set_style_bg_opa(s_keypad, LV_OPA_TRANSP, 0);
    lv_obj_set_style_border_width(s_keypad, 0, 0);
    lv_obj_set_style_pad_all(s_keypad, 0, 0);
    lv_obj_set_style_pad_gap(s_keypad, 10, 0);
    lv_obj_set_layout(s_keypad, LV_LAYOUT_GRID);
    lv_obj_clear_flag(s_keypad, LV_OBJ_FLAG_SCROLLABLE);
    build_keys(emu::CALC8);
    view141(tab);
}

// ---- BOARD tab ------------------------------------------------------------------------------
static void on_touch_area(lv_event_t*) {
    lv_indev_t* in = lv_indev_active();
    if (!in) return;
    lv_point_t p;
    lv_indev_get_point(in, &p);
    lv_area_t a;
    lv_obj_get_coords(s_touch_area, &a);
    lv_obj_set_pos(s_dot, p.x - a.x1 - 10, p.y - a.y1 - 10);
    lv_obj_clear_flag(s_dot, LV_OBJ_FLAG_HIDDEN);
    lv_label_set_text_fmt(s_touch_label, "x %d  y %d", (int)p.x, (int)p.y);
}

static void on_backlight(lv_event_t* e) {
    int v = lv_slider_get_value((lv_obj_t*)lv_event_get_target(e));
    ws28b::backlight(v);
    lv_label_set_text_fmt(s_bl_label, "Backlight %d %%", v);
}

static void on_sound(lv_event_t* e) {
    sound::enable(lv_obj_has_state((lv_obj_t*)lv_event_get_target(e), LV_STATE_CHECKED));
}

static void on_font(lv_event_t* e) {
    uint32_t id = lv_buttonmatrix_get_selected_button((lv_obj_t*)lv_event_get_target(e));
    if (id > 2) return;
    s_font = (leds::Font)id;
    s_have_last = false;                         // draw anew
}

// Font of the hex displays: 5 x 7, 4 x 7, or the HP 5082-7000 of 1969 (numerals after the HP Journal)
static void font_row(lv_obj_t* tab) {
    lv_obj_t* l = lv_label_create(tab);
    lv_label_set_text(l, "Hex displays (CALC8, CALC8S)");
    static const char* MAP[] = {"5 x 7", "4 x 7", "HP 1969", ""};
    s_font_btns = lv_buttonmatrix_create(tab);
    lv_buttonmatrix_set_map(s_font_btns, MAP);
    lv_buttonmatrix_set_one_checked(s_font_btns, true);
    lv_buttonmatrix_set_button_ctrl_all(s_font_btns, LV_BUTTONMATRIX_CTRL_CHECKABLE);
    lv_buttonmatrix_set_button_ctrl(s_font_btns, (uint32_t)s_font, LV_BUTTONMATRIX_CTRL_CHECKED);
    lv_obj_set_size(s_font_btns, LV_PCT(100), 50);
    lv_obj_set_style_text_font(s_font_btns, &lv_font_montserrat_20, 0);
    lv_obj_set_style_bg_color(s_font_btns, C_SEL, (lv_style_selector_t)LV_PART_ITEMS | LV_STATE_CHECKED);
    lv_obj_set_style_border_color(s_font_btns, C_SEL_BORDER, (lv_style_selector_t)LV_PART_ITEMS | LV_STATE_CHECKED);
    lv_obj_set_style_border_width(s_font_btns, 1, (lv_style_selector_t)LV_PART_ITEMS | LV_STATE_CHECKED);
    lv_obj_add_event_cb(s_font_btns, on_font, LV_EVENT_VALUE_CHANGED, nullptr);
}

static void on_saver(lv_event_t* e) {
    s_saver_on = lv_obj_has_state((lv_obj_t*)lv_event_get_target(e), LV_STATE_CHECKED);
}

static void on_sleep(lv_event_t* e) {
    s_sleep_on = lv_obj_has_state((lv_obj_t*)lv_event_get_target(e), LV_STATE_CHECKED);
}

static void on_rotate(lv_event_t* e);

static lv_obj_t* switch_row(lv_obj_t* parent, const char* text, bool on, lv_event_cb_t cb) {
    lv_obj_t* row = lv_obj_create(parent);
    lv_obj_set_size(row, LV_PCT(100), LV_SIZE_CONTENT);
    lv_obj_set_style_pad_all(row, 0, 0);
    lv_obj_set_style_border_width(row, 0, 0);
    lv_obj_set_style_bg_opa(row, LV_OPA_TRANSP, 0);
    lv_obj_clear_flag(row, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_t* l = lv_label_create(row);
    lv_label_set_text(l, text);
    lv_obj_align(l, LV_ALIGN_LEFT_MID, 0, 0);
    lv_obj_t* sw = lv_switch_create(row);
    lv_obj_align(sw, LV_ALIGN_RIGHT_MID, -10, 0);
    if (on) lv_obj_add_state(sw, LV_STATE_CHECKED);
    lv_obj_set_style_bg_color(sw, C_RED, (lv_style_selector_t)LV_PART_INDICATOR | LV_STATE_CHECKED);
    lv_obj_add_event_cb(sw, cb, LV_EVENT_VALUE_CHANGED, nullptr);
    return sw;
}

static void on_size(lv_event_t* e);
static void board_tab(lv_obj_t* tab) {
    lv_obj_set_style_pad_all(tab, 10, 0);
    lv_obj_set_flex_flow(tab, LV_FLEX_FLOW_COLUMN);
    lv_obj_set_style_pad_row(tab, 8, 0);

    // colour bars: red, green, blue, white, grey, black - a wrong bit order shows here at once
    lv_obj_t* bars = lv_obj_create(tab);
    lv_obj_set_size(bars, LV_PCT(100), 40);
    lv_obj_set_style_pad_all(bars, 0, 0);
    lv_obj_set_style_border_width(bars, 0, 0);
    lv_obj_set_flex_flow(bars, LV_FLEX_FLOW_ROW);
    lv_obj_set_style_pad_column(bars, 0, 0);
    lv_obj_clear_flag(bars, LV_OBJ_FLAG_SCROLLABLE);
    static const uint32_t COLS[] = {0xFF0000, 0x00FF00, 0x0000FF, 0xFFFFFF, 0x808080, 0x000000};
    static const char* NAMES[] = {"R", "G", "B", "W", "50%", "K"};
    for (int i = 0; i < 6; i++) {
        lv_obj_t* b = lv_obj_create(bars);
        lv_obj_set_flex_grow(b, 1);
        lv_obj_set_height(b, LV_PCT(100));
        lv_obj_set_style_radius(b, 0, 0);
        lv_obj_set_style_border_width(b, 0, 0);
        lv_obj_set_style_bg_color(b, lv_color_hex(COLS[i]), 0);
        lv_obj_clear_flag(b, LV_OBJ_FLAG_SCROLLABLE);
        lv_obj_t* l = lv_label_create(b);
        lv_label_set_text(l, NAMES[i]);
        lv_obj_set_style_text_color(l, i == 3 || i == 1 ? lv_color_black() : lv_color_white(), 0);
        lv_obj_center(l);
    }

    s_touch_area = lv_obj_create(tab);
    lv_obj_set_size(s_touch_area, LV_PCT(100), 170);
    lv_obj_set_style_bg_color(s_touch_area, lv_color_black(), 0);
    lv_obj_clear_flag(s_touch_area, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_add_event_cb(s_touch_area, on_touch_area, LV_EVENT_PRESSING, nullptr);
    s_touch_label = lv_label_create(s_touch_area);
    lv_label_set_text(s_touch_label, "Touch here");
    lv_obj_set_style_text_color(s_touch_label, C_RED, 0);
    lv_obj_align(s_touch_label, LV_ALIGN_TOP_LEFT, 0, 0);
    s_dot = lv_obj_create(s_touch_area);
    lv_obj_set_size(s_dot, 20, 20);
    lv_obj_set_style_radius(s_dot, LV_RADIUS_CIRCLE, 0);
    lv_obj_set_style_bg_color(s_dot, C_RED, 0);
    lv_obj_set_style_border_width(s_dot, 0, 0);
    lv_obj_add_flag(s_dot, LV_OBJ_FLAG_HIDDEN);
    lv_obj_remove_flag(s_dot, LV_OBJ_FLAG_CLICKABLE);

    switch_row(tab, "Sound: keys, error, hello, yawn", sound::enabled(), on_sound);
    font_row(tab);
    s_saver_sw = switch_row(tab, "Dim to 5 % after 30 s idle", s_saver_on, on_saver);
    s_sleep_sw = switch_row(tab, "Display off, sleep after 10 min", s_sleep_on, on_sleep);
    s_rotate_sw = switch_row(tab, "Turn with the board (load view)", s_rotate_on, on_rotate);

    s_bl_label = lv_label_create(tab);
    lv_label_set_text_fmt(s_bl_label, "Backlight %d %%", ws28b::backlight());
    lv_obj_t* sl = lv_slider_create(tab);
    lv_obj_set_width(sl, LV_PCT(95));
    lv_slider_set_range(sl, 5, 100);
    lv_slider_set_value(sl, ws28b::backlight(), LV_ANIM_OFF);
    lv_obj_set_style_bg_color(sl, C_RED, LV_PART_INDICATOR);
    lv_obj_set_style_bg_color(sl, C_RED, LV_PART_KNOB);
    lv_obj_add_event_cb(sl, on_backlight, LV_EVENT_VALUE_CHANGED, nullptr);

    // the size of the small print below - technical values, project, trademarks: two buttons, or two fingers
    s_size_row = lv_obj_create(tab);
    lv_obj_remove_style_all(s_size_row);
    lv_obj_set_size(s_size_row, LV_PCT(100), LV_SIZE_CONTENT);
    lv_obj_set_flex_flow(s_size_row, LV_FLEX_FLOW_ROW);
    lv_obj_set_flex_align(s_size_row, LV_FLEX_ALIGN_START, LV_FLEX_ALIGN_CENTER, LV_FLEX_ALIGN_CENTER);
    lv_obj_set_style_pad_column(s_size_row, 10, 0);
    lv_obj_set_style_pad_top(s_size_row, 6, 0);
    lv_obj_t* st = lv_label_create(s_size_row);
    lv_label_set_text(st, "Text size below");
    lv_obj_set_flex_grow(st, 1);
    for (int i = 0; i < 2; i++) {
        lv_obj_t* b = lv_button_create(s_size_row);
        lv_obj_set_size(b, 64, 44);
        lv_obj_set_style_bg_color(b, C_SEL, 0);
        lv_obj_set_style_border_color(b, C_SEL_BORDER, 0);
        lv_obj_set_style_border_width(b, 1, 0);
        lv_obj_t* bl = lv_label_create(b);
        lv_label_set_text(bl, i ? "A+" : "A-");
        lv_obj_set_style_text_font(bl, &lv_font_montserrat_20, 0);
        lv_obj_center(bl);
        lv_obj_add_event_cb(b, on_size, LV_EVENT_CLICKED, (void*)(intptr_t)(i ? 1 : -1));
        s_size_btn[i] = b;
    }
    lv_obj_add_state(s_size_btn[0], LV_STATE_DISABLED);   // starts at the smallest size

    s_sys = lv_label_create(tab);
    lv_obj_set_width(s_sys, LV_PCT(100));
    lv_label_set_long_mode(s_sys, LV_LABEL_LONG_WRAP);        // long lines wrap instead of being cut
    lv_obj_set_style_text_font(s_sys, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(s_sys, C_DIM, 0);
    lv_label_set_text(s_sys, "");

    // about: the project, the 4004 and the four, the trademarks
    lv_obj_t* about = lv_button_create(tab);
    lv_obj_set_width(about, LV_PCT(100));
    lv_obj_set_style_bg_color(about, C_SEL, 0);
    lv_obj_set_style_border_color(about, C_SEL_BORDER, 0);
    lv_obj_set_style_border_width(about, 1, 0);
    lv_obj_t* al = lv_label_create(about);
    lv_label_set_text(al, "The 4004 and the four who made it");
    lv_obj_center(al);
    lv_obj_add_event_cb(about, on_about, LV_EVENT_CLICKED, nullptr);
    s_about = about;

    lv_obj_t* url = text(tab, PROJECT_URL, &lv_font_montserrat_20, C_RED);
    lv_obj_set_style_pad_top(url, 6, 0);
    // the project page with the demo and the browser flasher: a QR code for the phone next to the board
    lv_obj_t* qrow = lv_obj_create(tab);
    lv_obj_remove_style_all(qrow);
    lv_obj_set_size(qrow, LV_PCT(100), LV_SIZE_CONTENT);
    lv_obj_set_flex_flow(qrow, LV_FLEX_FLOW_ROW);
    lv_obj_set_flex_align(qrow, LV_FLEX_ALIGN_START, LV_FLEX_ALIGN_CENTER, LV_FLEX_ALIGN_CENTER);
    lv_obj_set_style_pad_column(qrow, 12, 0);
    lv_obj_t* qr = lv_qrcode_create(qrow);
    lv_qrcode_set_size(qr, 132);
    lv_qrcode_set_dark_color(qr, lv_color_black());
    lv_qrcode_set_light_color(qr, lv_color_white());
    lv_qrcode_update(qr, PAGES_URL, strlen(PAGES_URL));
    lv_obj_set_style_border_color(qr, lv_color_white(), 0);    // the quiet zone a scanner needs
    lv_obj_set_style_border_width(qr, 6, 0);
    lv_obj_t* qt = lv_label_create(qrow);
    lv_label_set_text(qt, "Scan with a phone:\nthe project page,\nthe demo and the\nbrowser flasher\n\nartkeller.github.io/\nMCS4-Twin");
    lv_obj_set_style_text_font(qt, &lv_font_montserrat_16, 0);
    lv_obj_set_style_text_color(qt, C_TEXT, 0);
    lv_obj_set_flex_grow(qt, 1);
    s_fine[0] = text(tab, "MCS4-Twin: digital twin of the Intel MCS-4, open source", &lv_font_montserrat_14, C_DIM);
    s_fine[1] = text(tab, TRADEMARKS, &lv_font_montserrat_14, C_DIM);
    lv_obj_set_style_pad_top(s_fine[1], 6, 0);
    s_fine[2] = text(tab, "Larger with A+ above, or spread two fingers on the text.", &lv_font_montserrat_14, C_DIM);
    lv_obj_set_style_pad_top(s_fine[2], 6, 0);
    s_fine[3] = s_sys;                            // the technical values grow with the rest
    s_board_tab = tab;
}

// The fine print on the BOARD tab: two fingers set its type size in steps (14 to 28 px); the text flows
// anew at each size, so it stays sharp. Spreading by a quarter of the start distance is one step.
static const lv_font_t* const FINE_FONTS[] = {&lv_font_montserrat_14, &lv_font_montserrat_16, &lv_font_montserrat_20,
                                              &lv_font_montserrat_24, &lv_font_montserrat_28};
static const int FINE_PX[] = {14, 16, 20, 24, 28};
static const int FINE_STEPS = (int)(sizeof(FINE_FONTS) / sizeof(FINE_FONTS[0]));

static void fine_size(int i) {
    s_fine_size = i;
    for (lv_obj_t* l : s_fine) lv_obj_set_style_text_font(l, FINE_FONTS[i], 0);
    lv_obj_update_layout(s_board_tab);
    // the buttons at the top, the text that grows below them in view
    lv_obj_scroll_to_y(s_board_tab, lv_obj_get_y(s_size_row) - 6, LV_ANIM_OFF);
    if (s_size_btn[0]) {                                // a button that can go no further looks it
        if (i == 0) lv_obj_add_state(s_size_btn[0], LV_STATE_DISABLED); else lv_obj_clear_state(s_size_btn[0], LV_STATE_DISABLED);
        if (i == FINE_STEPS - 1) lv_obj_add_state(s_size_btn[1], LV_STATE_DISABLED); else lv_obj_clear_state(s_size_btn[1], LV_STATE_DISABLED);
    }
}
static void on_size(lv_event_t* e) {
    int d = (int)(intptr_t)lv_event_get_user_data(e);
    int i = s_fine_size + d;
    if (i < 0 || i >= FINE_STEPS) return;
    fine_size(i);
    sound::click();
}

static void fine_tick(lv_timer_t*) {
    ws28b::TouchPoint p[2];
    int n = (s_splash || lv_tabview_get_tab_active(s_tabview) != 1) ? 0 : fingers(p, 2);
    if (n < 2) {
        s_fine_pinch = false;
        return;
    }
    float dx = (float)(p[0].x - p[1].x), dy = (float)(p[0].y - p[1].y);
    float d = sqrtf(dx * dx + dy * dy);
    if (d < 1.0f) d = 1.0f;
    if (!s_fine_pinch) {
        s_fine_pinch = true;
        s_fine_d0 = d;
        s_fine_size0 = s_fine_size;
        // the first finger must not scroll or press anything now: the pointer waits for the release
        for (lv_indev_t* in = lv_indev_get_next(nullptr); in; in = lv_indev_get_next(in)) lv_indev_wait_release(in);
        return;
    }
    float r = d / s_fine_d0;
    int steps = r >= 1.0f ? (int)((r - 1.0f) / 0.25f) : -(int)((1.0f / r - 1.0f) / 0.25f);
    int i = s_fine_size0 + steps;
    i = i < 0 ? 0 : i >= FINE_STEPS ? FINE_STEPS - 1 : i;
    if (i != s_fine_size) fine_size(i);
}

// ---- landscape: the calculator and the 4004's load ------------------------------------------------
// Held sideways, the board shows the display and the keypad on the left, and on the right what no
// calculator of 1972 could show: how hard the 4004 works. Without a key it runs its scan loop - the
// baseline; a key sets off a job outside the loop, seen as a spike, and each key class keeps the length
// of its newest and its longest job (loadlog.h, chart.cpp). 640 x 480; the display is rotated by LVGL in
// software (ui_rotate_flush).
static const int LW = 640, LH = 480;
static const int STRIP_W = 318, STRIP_H = 132, HIST_W = 318, HIST_H = 118;
static const int STRIP_MS_PER_PX = 10;               // 318 columns = 3.18 s
static lv_obj_t *s_port, *s_land, *s_lcanvas, *s_lkeypad, *s_linfo, *s_strip, *s_hist, *s_hist_top;
static lv_obj_t* s_lkeybtn[128];
static lv_obj_t* s_hist_lbl[emu::KEY_CLASSES];
static uint16_t *s_strip_px, *s_hist_px;
static emu::Fw s_lkeys_fw = (emu::Fw)-1;
static emu::LoadView s_lv;
static orient::Dir s_dir = orient::PORTRAIT;

static lv_obj_t* small(lv_obj_t* parent, const char* txt, lv_color_t c, int x, int y, int w) {
    lv_obj_t* l = lv_label_create(parent);
    lv_obj_set_style_text_font(l, &font_ui_14, 0);             // with ÷ × −
    lv_obj_set_style_text_color(l, c, 0);
    lv_label_set_text(l, txt);
    lv_obj_set_pos(l, x, y);
    if (w) lv_obj_set_width(l, w);
    return l;
}

static void land_screen() {
    s_land = lv_obj_create(nullptr);
    lv_obj_set_style_bg_color(s_land, C_BG, 0);
    lv_obj_set_style_text_color(s_land, C_TEXT, 0);
    lv_obj_clear_flag(s_land, LV_OBJ_FLAG_SCROLLABLE);

    lv_obj_t* win = s_lwin = lv_obj_create(s_land);
    lv_obj_set_size(win, leds::W + 8, leds::H + 8);
    lv_obj_set_pos(win, 4, 4);
    lv_obj_set_style_pad_all(win, 2, 0);
    lv_obj_set_style_bg_color(win, lv_color_hex(0x170303), 0);
    lv_obj_set_style_border_color(win, lv_color_hex(0x3A0C0A), 0);
    lv_obj_set_style_border_width(win, 2, 0);
    lv_obj_set_style_radius(win, 6, 0);
    lv_obj_clear_flag(win, LV_OBJ_FLAG_SCROLLABLE);
    window_frame(win, s_sel);
    s_lcanvas = lv_canvas_create(win);                 // the same pixels as the portrait display
    lv_canvas_set_buffer(s_lcanvas, s_pixels, leds::W, leds::H, LV_COLOR_FORMAT_RGB565);
    lv_obj_center(s_lcanvas);

    s_linfo = small(s_land, "", C_TEXT, leds::W + 16, 6, LW - leds::W - 20);

    s_lkeypad = lv_obj_create(s_land);
    lv_obj_set_pos(s_lkeypad, 4, leds::H + 16);
    lv_obj_set_size(s_lkeypad, 302, LH - leds::H - 20);
    lv_obj_set_style_bg_opa(s_lkeypad, LV_OPA_TRANSP, 0);
    lv_obj_set_style_border_width(s_lkeypad, 0, 0);
    lv_obj_set_style_pad_all(s_lkeypad, 0, 0);
    lv_obj_set_style_pad_gap(s_lkeypad, 8, 0);
    lv_obj_set_layout(s_lkeypad, LV_LAYOUT_GRID);
    lv_obj_clear_flag(s_lkeypad, LV_OBJ_FLAG_SCROLLABLE);

    int x = LW - STRIP_W - 4, y = leds::H + 14;
    small(s_land, "4004 LOAD  -  outside the scan loop", C_DIM, x, y, STRIP_W);
    s_strip_px = (uint16_t*)lv_malloc(STRIP_W * STRIP_H * 2);
    s_strip = lv_canvas_create(s_land);
    lv_canvas_set_buffer(s_strip, s_strip_px, STRIP_W, STRIP_H, LV_COLOR_FORMAT_RGB565);
    lv_obj_set_pos(s_strip, x, y + 20);
    small(s_land, "100 %", C_DIM, x + STRIP_W - 44, y + 22, 0);
    small(s_land, "scan loop", C_DIM, x + 4, y + 20 + STRIP_H - 18, 0);
    small(s_land, "-3 s", C_DIM, x, y + 22 + STRIP_H, 0);
    small(s_land, "now", C_DIM, x + STRIP_W - 30, y + 22 + STRIP_H, 0);

    y += 20 + STRIP_H + 22;
    small(s_land, "TIME PER OPERATION  -  newest, longest", C_DIM, x, y, STRIP_W);
    s_hist_px = (uint16_t*)lv_malloc(HIST_W * HIST_H * 2);
    s_hist = lv_canvas_create(s_land);
    lv_canvas_set_buffer(s_hist, s_hist_px, HIST_W, HIST_H, LV_COLOR_FORMAT_RGB565);
    lv_obj_set_pos(s_hist, x, y + 20);
    s_hist_top = small(s_land, "", C_DIM, x + HIST_W - 90, y + 22, 86);
    lv_obj_set_style_text_align(s_hist_top, LV_TEXT_ALIGN_RIGHT, 0);
    int slot = HIST_W / emu::KEY_CLASSES;
    for (int c = 0; c < emu::KEY_CLASSES; c++) {
        s_hist_lbl[c] = small(s_land, emu::CLASS_NAMES[c], C_TEXT, x + c * slot, y + 22 + HIST_H, slot);
        lv_obj_set_style_text_align(s_hist_lbl[c], LV_TEXT_ALIGN_CENTER, 0);
    }
}

static void land_keys_rebuild() {
    if (s_lkeypad && s_lkeys_fw == emu::CALC10E) fill_keypad(s_lkeypad, s_lkeybtn, emu::CALC10E);
}
static void land_keys_for(emu::Fw fw) {
    if (!s_lkeypad || s_lkeys_fw == fw) return;
    s_lkeys_fw = fw;
    fill_keypad(s_lkeypad, s_lkeybtn, fw);
}

static void fmt_ms(char* out, size_t n, uint32_t cycles) {
    float ms = cycles / 92.5f;
    if (ms < 10) snprintf(out, n, "%.1f", (double)ms);
    else snprintf(out, n, "%d", (int)(ms + 0.5f));
}

static void tick_land(lv_timer_t*) {
    if (s_dir == orient::PORTRAIT || s_dir == orient::PORTRAIT_180) return;
    emu::load(&s_lv);
    chart::strip(s_strip_px, STRIP_W, STRIP_H, s_lv, STRIP_MS_PER_PX);
    uint32_t top = chart::histogram(s_hist_px, HIST_W, HIST_H, s_lv);
    lv_obj_invalidate(s_strip);
    lv_obj_invalidate(s_hist);
    char a[16], b[16];
    fmt_ms(a, sizeof a, top);
    lv_label_set_text_fmt(s_hist_top, "%s ms", a);
    for (int c = 0; c < emu::KEY_CLASSES; c++) {
        if (s_lv.cls_count[c]) {
            fmt_ms(a, sizeof a, s_lv.cls_last[c]);
            lv_label_set_text_fmt(s_hist_lbl[c], "%s\n%s", emu::CLASS_NAMES[c], a);
        } else {
            lv_label_set_text_fmt(s_hist_lbl[c], "%s\n-", emu::CLASS_NAMES[c]);
        }
    }
    emu::Frame f;
    emu::frame(&f);
    if (s_lv.jobs) {
        fmt_ms(b, sizeof b, s_lv.last_cycles);
        const char* kl = label_of(s_lv.last_key);
        if (f.fw == emu::CALC10E && s_sb == 3) {
            for (const Key10SC& k : KEYS_10SC)
                if (k.k == s_lv.last_key) kl = k.label;
        } else if (f.fw == emu::CALC10E)
            for (const Key10E& k : KEYS_10E)
                if (k.k == s_lv.last_key) kl = k.label;
        snprintf(a, sizeof a, "%s", kl);
    } else {
        snprintf(b, sizeof b, "-");
        a[0] = 0;
    }
    lv_label_set_text_fmt(s_linfo, "%s  4004  740 kHz\ncycle %lu\n%.1f s   load %d %%\nlast key %s  %s ms",
                          emu::name(f.fw), (unsigned long)(f.cycles & 0xFFFFFFFFu), (double)f.cycles / 92500.0,
                          chart::percent(s_lv, 1000), a, b);
}

// ---- which way up ----------------------------------------------------------------------------------
// The sensor's axes as they sit on this board, turned into screen axes (orient.h): sx toward the right
// edge of the portrait screen, sy toward its top. Measured on the board (user, R32): held upright the
// sensor reads x +0.86 g, with the right edge up y +0.91 g - the sensor's x points to the top edge, its y
// to the right edge.
static const int IMU_SX_AXIS = 1, IMU_SY_AXIS = 0;      // 0 = sensor x, 1 = y
static const float IMU_SX_SIGN = 1.0f, IMU_SY_SIGN = 1.0f;
static orient::Tracker s_orient;
static orient::Motion s_motion(ws28b::MOTION_G);

static void apply_dir(orient::Dir d) {
    static const lv_display_rotation_t ROT[] = {LV_DISPLAY_ROTATION_0, LV_DISPLAY_ROTATION_90,
                                                LV_DISPLAY_ROTATION_180, LV_DISPLAY_ROTATION_270};
    if (d == s_dir) return;
    s_dir = d;
    lv_display_set_rotation(lv_display_get_default(), ROT[d]);
    if (orient::landscape(d)) {
        land_keys_for(s_sel);
        tick_land(nullptr);
        lv_screen_load(s_land);
    } else {
        lv_screen_load(s_port);
    }
}

static void tick_orient(lv_timer_t*) {
    float v[3];
    if (!ws28b::imu_read(&v[0], &v[1], &v[2])) return;
    if (s_motion.update(v[0], v[1], v[2])) {    // picked up or moved: as good as a touch
        s_last_touch = lv_tick_get();
        if (s_dimmed) {
            s_dimmed = false;
            ws28b::backlight_saver(-1);
        }
    }
    float sx = IMU_SX_SIGN * v[IMU_SX_AXIS], sy = IMU_SY_SIGN * v[IMU_SY_AXIS];
    orient::Dir d = s_orient.update(sx, sy, v[2], lv_tick_get());
    if (!s_rotate_on || s_splash) d = orient::PORTRAIT;   // the start screen is a portrait page
    if (s_sel == emu::BUSICOM141) d = orient::PORTRAIT;  // the 141-PF: paper and keyboard need the height
    apply_dir(d);
}

static void on_rotate(lv_event_t* e) {
    s_rotate_on = lv_obj_has_state((lv_obj_t*)lv_event_get_target(e), LV_STATE_CHECKED);
}

// Rotation for the flush: LVGL draws in the rotated orientation, the panel takes portrait rows.
uint8_t* ui_rotate_flush(lv_display_t* disp, lv_area_t* area, uint8_t* px) {
    lv_display_rotation_t rot = lv_display_get_rotation(disp);
    if (rot == LV_DISPLAY_ROTATION_0) return px;
    static uint8_t* buf;
    static size_t size;
    int32_t w = lv_area_get_width(area), h = lv_area_get_height(area);
    size_t need = (size_t)w * h * 2;
    if (need > size) {
        lv_free(buf);
        buf = (uint8_t*)lv_malloc(need);
        size = buf ? need : 0;
        if (!buf) return px;
    }
    bool turn = rot == LV_DISPLAY_ROTATION_90 || rot == LV_DISPLAY_ROTATION_270;
    uint32_t src_stride = lv_draw_buf_width_to_stride(w, LV_COLOR_FORMAT_RGB565);
    uint32_t dst_stride = lv_draw_buf_width_to_stride(turn ? h : w, LV_COLOR_FORMAT_RGB565);
    lv_draw_sw_rotate(px, buf, w, h, src_stride, dst_stride, rot, LV_COLOR_FORMAT_RGB565);
    lv_display_rotate_area(disp, area);
    return buf;
}

// Swipe to the next calculator: in portrait left (next) or right (previous) on the CALC tab, in landscape
// up (next) or down (previous). Not on the keypads: a key acts as the finger comes down, so a swipe that
// starts on a key would first press it.
static bool on_keypad(lv_obj_t* o) {
    for (; o; o = lv_obj_get_parent(o))
        if (o == s_keypad || o == s_lkeypad || o == s_kpad141 || o == s_feed || o == s_pcanvas) return true;
    return false;
}

static void on_swipe(lv_event_t* e) {
    lv_indev_t* in = lv_indev_active();
    (void)e;
    if (!in || on_keypad(lv_indev_get_active_obj())) return;   // the object the finger came down on
    lv_dir_t d = lv_indev_get_gesture_dir(in);
    bool land = orient::landscape(s_dir);
    int step = 0;
    if (land) step = d == LV_DIR_TOP ? 1 : d == LV_DIR_BOTTOM ? -1 : 0;
    else if (lv_tabview_get_tab_active(s_tabview) == 0) step = d == LV_DIR_LEFT ? 1 : d == LV_DIR_RIGHT ? -1 : 0;
    if (!step) return;
    int next = ((int)s_sel + step + emu::FW_COUNT) % emu::FW_COUNT;
    if (land && next == emu::BUSICOM141) next = (next + step + emu::FW_COUNT) % emu::FW_COUNT;   // portrait only
    select_fw((emu::Fw)next);
    lv_indev_wait_release(in);
    sound::click();
}

// ---- periodic updates -----------------------------------------------------------------------
static bool shows_error(const emu::Frame& f) {
    return f.digits ? strstr(f.text, "Err") != nullptr : strstr(f.text, "EEEEEEEE") != nullptr;
}

static void tick_ui(lv_timer_t*) {
    if (s_sel == emu::BUSICOM141) {
        paper_tick();
        return;
    }
    emu::Frame f;
    emu::frame(&f);
    if (!s_have_last || !leds::same(f, s_last)) {
        leds::draw(s_pixels, f, s_font);
        lv_obj_invalidate(s_canvas);
        if (s_lcanvas) lv_obj_invalidate(s_lcanvas);
        s_last = f;
        s_have_last = true;
    }
    // the error signal is the emulation's addition, not the firmware's: sounded when the display turns
    // to its error picture
    bool err = shows_error(f);
    if (s_err_sync) {
        s_err_sync = f.fw != emu::firmware();   // wait until the frame belongs to the chosen board
    } else if (err && !s_err) {
        sound::error();
    }
    s_err = err;
    if (s_sb == 3 && f.fw == emu::CALC10E) {      // the gold f waits: ring on it, in both keypads
        bool on = emu::fkey10e();
        lv_obj_t* const fb[] = {s_keybtn['F'], s_lkeybtn['F']};
        for (lv_obj_t* b : fb)
            if (b && lv_obj_has_state(b, LV_STATE_CHECKED) != on) {
                if (on) lv_obj_add_state(b, LV_STATE_CHECKED);
                else lv_obj_clear_state(b, LV_STATE_CHECKED);
            }
    }
    lv_label_set_text_fmt(s_info, "%s  |  Intel 4004 at 740 kHz  |  cycle %lu  |  %.1f s", emu::name(f.fw),
                          (unsigned long)(f.cycles & 0xFFFFFFFFu), (double)f.cycles / 92500.0);
}

static void tick_sys(lv_timer_t*) {
    memlog::watch();
    const ws28b::TouchInfo& t = ws28b::touch_info();
    char touch[128];
    if (t.found)
        snprintf(touch, sizeof(touch), "GT%s at 0x%02X, %u x %u, reads %lu, errors %lu, points %lu, two %lu",
                 t.product, t.address, t.x_max, t.y_max, (unsigned long)t.reads, (unsigned long)t.errors,
                 (unsigned long)t.points, (unsigned long)t.multi);
    else
        snprintf(touch, sizeof(touch), "not found");
    const ws28b::ImuInfo& im = ws28b::imu_info();
    char imu[112];
    static const char* const DIRS[] = {"portrait", "left edge up", "upside down", "right edge up"};
    if (im.found)
        snprintf(imu, sizeof(imu), "Motion: x %+.2f y %+.2f z %+.2f g, %s", (double)im.x, (double)im.y,
                 (double)im.z, DIRS[s_orient.dir()]);
    else
        snprintf(imu, sizeof(imu), "Motion: not found");
    const ws28b::SleepInfo& s = ws28b::sleep_info();
    char sleep[140];
    if (s.count)
        snprintf(sleep, sizeof(sleep), "Sleep: %lu x (%lu on a computer, USB kept), last %lu.%lu s; woken: line %lu, "
                 "look %lu, motion %lu",
                 (unsigned long)s.count, (unsigned long)s.dozes, (unsigned long)(s.last_ms / 1000),
                 (unsigned long)(s.last_ms % 1000 / 100), (unsigned long)s.woken_by_line,
                 (unsigned long)s.woken_by_look, (unsigned long)s.woken_by_motion);
    else
        snprintf(sleep, sizeof(sleep), "Sleep: not yet");
    lv_label_set_text_fmt(s_sys,
                          "Waveshare ESP32-S3-Touch-LCD-2.8B, 480 x 640, ST7701\n"
                          "Touch: %s\n%s\n%s\n"
                          "PSRAM heap free %u of %u KB (8 MB chip, the rest runs the firmware), internal RAM free %u KB\n"
                          "ESP-IDF %s, LVGL %d.%d.%d\n%s",
                          touch, imu, sleep, (unsigned)(heap_caps_get_free_size(MALLOC_CAP_SPIRAM) / 1024),
                          (unsigned)(heap_caps_get_total_size(MALLOC_CAP_SPIRAM) / 1024),
                          (unsigned)(heap_caps_get_free_size(MALLOC_CAP_INTERNAL) / 1024), esp_get_idf_version(),
                          LVGL_VERSION_MAJOR, LVGL_VERSION_MINOR, LVGL_VERSION_PATCH, MCS4_MAGIC);
}

// ---- hooks for the PC test ------------------------------------------------------------------
lv_obj_t* ui_firmware_buttons() { return s_fw_btns; }
lv_obj_t* ui_tabview() { return s_tabview; }
lv_obj_t* ui_touch_area() { return s_touch_area; }
lv_obj_t* ui_key_button(char k) { return s_keybtn[(uint8_t)k & 127]; }
lv_obj_t* ui_splash() { return s_splash; }
lv_obj_t* ui_about_button() { return s_about; }
float ui_splash_zoom() { return s_view.z(); }
int ui_fine_size() { return FINE_PX[s_fine_size]; }
lv_obj_t* ui_size_button(bool larger) { return s_size_btn[larger ? 1 : 0]; }
bool ui_dimmed() { return s_dimmed; }
lv_obj_t* ui_saver_switch() { return s_saver_sw; }
lv_obj_t* ui_sleep_switch() { return s_sleep_sw; }
lv_obj_t* ui_land_key_button(char key) { return s_lkeybtn[(uint8_t)key & 127]; }
lv_obj_t* ui_ten_switch() { return s_ten_btn[0]; }
lv_obj_t* ui_soroban_switch() { return s_sb_btn[0]; }
int ui_direction() { return (int)s_dir; }
lv_obj_t* ui_rotate_switch() { return s_rotate_sw; }
lv_obj_t* ui_font_buttons() { return s_font_btns; }
lv_obj_t* ui_key141(const char* name) {
    int i = mcs4::p141_key(name);
    return i < 0 ? nullptr : s_key141[i];
}
lv_obj_t* ui_view141() { return s_v141; }
lv_obj_t* ui_paper141() { return s_pcanvas; }
lv_obj_t* ui_dp141() { return s_dp_btns; }
lv_obj_t* ui_round141() { return s_rnd_btns; }
lv_obj_t* ui_feed141() { return s_feed; }
lv_obj_t* ui_engine141() { return s_engine; }
int ui_paper_back141() { return (int)(s_p_off / P_ROW); }
bool ui_lamp141(int i) {
    return i >= 0 && i < 3 && lv_color_to_u32(lv_obj_get_style_bg_color(s_lamp[i], 0)) != lv_color_to_u32(lv_color_hex(0x3D3B37));
}

void ui_create() {
    // dark theme for all widgets, so that keys and panels sit on the dark background without light frames
    lv_display_t* d = lv_display_get_default();
    lv_display_set_theme(d, lv_theme_default_init(d, C_RED, C_RED, true, &lv_font_montserrat_20));
    lv_obj_t* scr = lv_screen_active();
    s_port = scr;
    lv_obj_set_style_bg_color(scr, C_BG, 0);
    lv_obj_set_style_text_color(scr, C_TEXT, 0);

    s_tabview = lv_tabview_create(scr);
    lv_tabview_set_tab_bar_size(s_tabview, 52);
    lv_obj_set_size(s_tabview, ws28b::WIDTH, ws28b::HEIGHT - 26);
    lv_obj_set_style_bg_color(s_tabview, C_BG, 0);
    lv_obj_t* bar = lv_tabview_get_tab_bar(s_tabview);
    lv_obj_set_style_bg_color(bar, C_PANEL, 0);
    lv_obj_set_style_text_font(bar, &lv_font_montserrat_20, 0);
    calc_tab(lv_tabview_add_tab(s_tabview, "CALC"));
    board_tab(lv_tabview_add_tab(s_tabview, "BOARD"));
    lv_obj_clear_flag(lv_tabview_get_content(s_tabview), LV_OBJ_FLAG_SCROLLABLE);   // tap the tabs, no swiping

    lv_obj_t* foot = lv_label_create(scr);
    lv_obj_set_style_text_font(foot, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(foot, C_DIM, 0);
    lv_label_set_text(foot, COPYRIGHT);
    lv_obj_align(foot, LV_ALIGN_BOTTOM_LEFT, 6, -5);
    lv_obj_t* ver = lv_label_create(scr);
    lv_obj_set_style_text_font(ver, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(ver, C_DIM, 0);
    lv_label_set_text(ver, MCS4_VERSION);
    lv_obj_align(ver, LV_ALIGN_BOTTOM_RIGHT, -6, -5);
    // The FIRMWARE button of CALC7-10E sits in the bottom row, and a finger often lands below it, on the
    // footer line (seen in the console: y 606-635). The footer band takes such a tap for the button above.
    lv_obj_t* catcher = lv_obj_create(scr);
    lv_obj_remove_style_all(catcher);
    lv_obj_set_size(catcher, ws28b::WIDTH, 26);
    lv_obj_align(catcher, LV_ALIGN_BOTTOM_LEFT, 0, 0);
    lv_obj_add_flag(catcher, LV_OBJ_FLAG_CLICKABLE);
    lv_obj_add_event_cb(catcher, on_foot, LV_EVENT_CLICKED, nullptr);

    lv_timer_create(tick_ui, 40, nullptr);
    lv_timer_create(tick_sys, 1000, nullptr);
    lv_timer_create(fine_tick, 30, nullptr);
    lv_timer_create(saver_tick, 200, nullptr);
    land_screen();
    lv_obj_add_event_cb(s_port, on_swipe, LV_EVENT_GESTURE, nullptr);   // gestures bubble up to the screens
    lv_obj_add_event_cb(s_land, on_swipe, LV_EVENT_GESTURE, nullptr);
    lv_timer_create(tick_land, 100, nullptr);
    lv_timer_create(tick_orient, 100, nullptr);
    s_last_touch = lv_tick_get();
    tick_sys(nullptr);
    show_splash();
}
