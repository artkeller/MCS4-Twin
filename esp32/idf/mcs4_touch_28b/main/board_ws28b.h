// MCS4-Twin - board support for the Waveshare ESP32-S3-Touch-LCD-2.8B (480 x 640, ST7701, GT911)
// Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Hardware facts (Waveshare documentation, cross-checked against two independent projects that run
// this panel): RGB565 over 16 data lines, ST7701 set up once over a 9-bit 3-wire SPI whose chip select
// and reset sit on a TCA9554 I/O expander, GT911 touch on the shared I2C bus (SDA 15, SCL 7), backlight
// PWM on GPIO 6. Waveshare is a trademark of its owner; this project is not affiliated with it.
#pragma once
#include <stdint.h>
#include "esp_lcd_panel_ops.h"

namespace ws28b {

static const int WIDTH = 480;
static const int HEIGHT = 640;

struct TouchInfo {
    bool found;            // GT911 answered
    uint8_t address;       // I2C address it answered on (0x5D or 0x14)
    char product[5];       // product id, "911"
    uint16_t x_max, y_max; // resolution configured in the controller
    bool swapped;          // controller reports landscape coordinates, swapped to portrait
    uint8_t config[8];     // raw configuration bytes 0x8047..0x804E (version, x max, y max, points, mode)
    // running counters, for the diagnosis line and the log
    uint32_t reads;        // status reads
    uint32_t errors;       // failed I2C transfers
    uint32_t ready;        // status reads with the buffer-ready bit
    uint32_t points;       // reads that carried at least one touch point
    uint32_t multi;        // reads that carried two or more points
    uint8_t last_status;   // last status byte (0x814E)
    uint16_t last_x, last_y;
};

// Brings up I2C, the expander (buzzer off), the panel and the touch controller. Returns false and
// logs the reason if the display cannot be started; a missing touch controller is not fatal.
bool init();
bool board_checked();           // the board check of init() recognised the 2.8B (false if overruled)
esp_lcd_panel_handle_t panel();
void backlight(int percent);          // 0..100
void buzzer(bool on);                 // on-board buzzer on EXIO8
int backlight();
// Screen saver: sets the backlight to percent without changing the chosen level; -1 restores it.
void backlight_saver(int percent);
bool touch_read(uint16_t* x, uint16_t* y);   // true while touched; coordinates in portrait pixels
const TouchInfo& touch_info();

struct TouchPoint {
    int16_t x, y;
};
// Display off and light sleep until a finger touches the panel or the board is moved; returns with the
// picture and the chosen backlight level back. Counts in SleepInfo.
struct SleepInfo {
    uint32_t count;                // times asleep
    uint32_t line_wakes;           // wake-ups by the touch controller's interrupt line
    uint32_t timer_looks;          // wake-ups by the 250 ms timer, to look for a finger
    uint32_t woken_by_line;        // of the sleeps: ended by the line
    uint32_t woken_by_look;        // of the sleeps: ended by a timer look
    uint32_t woken_by_motion;      // of the sleeps: ended because the board was moved
    bool by_motion;                // the last sleep ended by motion (no finger is down)
    uint32_t last_ms;              // length of the last sleep
    uint32_t dozes;                // of the sleeps: with a computer on USB, no light sleep (port kept open)
};
void sleep_until_touch();

// Motion sensor QMI8658 (accelerometer, in g). MOTION_G: change on any axis that counts as moved.
static const float MOTION_G = 0.15f;
struct ImuInfo {
    bool found;
    uint8_t address;               // 0x6B or 0x6A
    uint32_t reads, errors;
    float x, y, z;                 // last reading
};
bool imu_read(float* x, float* y, float* z);
const ImuInfo& imu_info();
const SleepInfo& sleep_info();

// The fingers of the last touch_read(), at most max (the GT911 reports up to five; two are read).
int touch_points(TouchPoint* out, int max);

}  // namespace ws28b
