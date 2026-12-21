// MCS4-Twin - touch version, user interface (LVGL)
// Version: P1V3R63 | Magic: MCS4TWIN-P1V3R63-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#pragma once
#include "lvgl.h"

// Builds both tabs on the active screen and starts their update timers. Call after lv_init() and
// after the display and the pointer input exist.
void ui_create();

// Called by the pointer input with the touch state, returns the state LVGL is to see. After 30 s without a
// touch the backlight drops to 5 %; the first touch then only wakes the screen and is not passed on, so
// no key is pressed by it. After 10 minutes the display goes off and the chip into light sleep; the touch that
// wakes it is not passed on either.
bool ui_touch_filter(bool pressed);

// For the flush callback: rotates the rendered area when the display is turned (landscape) and returns
// the pixels to send; area is changed to the panel's coordinates.
uint8_t* ui_rotate_flush(lv_display_t* disp, lv_area_t* area, uint8_t* px);

// For tests on a PC (tests/touch_ui/): the objects a test has to find, to tap on them.
lv_obj_t* ui_key_button(char key);     // nullptr if the chosen calculator has no such key
lv_obj_t* ui_firmware_buttons();
lv_obj_t* ui_tabview();
lv_obj_t* ui_touch_area();
lv_obj_t* ui_splash();                  // the start screen while it is shown, else nullptr
lv_obj_t* ui_about_button();
float ui_splash_zoom();                 // zoom of the start screen, 1 = full page
int ui_fine_size();
lv_obj_t* ui_size_button(bool larger);   // BOARD tab: A- (false) and A+ (true) for the small print
bool ui_dimmed();                       // the screen saver has dimmed the backlight
lv_obj_t* ui_saver_switch();
lv_obj_t* ui_sleep_switch();
lv_obj_t* ui_land_key_button(char key);  // key of the landscape keypad, nullptr if none
lv_obj_t* ui_ten_switch();               // CALC7-10E: the rounding switch of the portrait keypad
lv_obj_t* ui_soroban_switch();           // CALC7-10E: the firmware button (CALC7-10E or CALC7-10E/S)
int ui_direction();                      // 0 portrait, 1 landscape left edge up, 2 upside down, 3 right edge up
lv_obj_t* ui_rotate_switch();
lv_obj_t* ui_font_buttons();
// Busicom 141-PF
lv_obj_t* ui_key141(const char* name);   // key by its name in mcs4::P141_KEYS, e.g. "SQRT", "M=+"
lv_obj_t* ui_view141();
lv_obj_t* ui_paper141();
lv_obj_t* ui_dp141();
lv_obj_t* ui_round141();
lv_obj_t* ui_feed141();
lv_obj_t* ui_engine141();     // 4004 | VM
int ui_paper_back141();               // lines the paper is scrolled back, 0 = live
bool ui_lamp141(int i);                 // 0 overflow, 1 minus, 2 memory             // 5 x 7 | 4 x 7 | HP 1969                     // type size of the fine print on the BOARD tab, px
