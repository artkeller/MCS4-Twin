// MCS4-Twin - the touch interface of the ESP32-S3-Touch-LCD-2.8B on a PC: real LVGL, real emulator cores,
// the real LED drawing, a memory display, simulated finger taps, screenshots
// Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// ui.cpp and leds.cpp are compiled unchanged. The board (ws28b), the emulator task (emu) and the sound
// task are replaced by stand-ins that keep the same timing: virtual time, 92,500 machine cycles per
// second, keys held 43 ms. The test taps the keys at their place on the screen, so the path finger ->
// LVGL -> key -> emulator -> display is the one on the board. Screenshots: build/touch_ui/*.ppm.
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <deque>
#include <string>

#include "board_ws28b.h"
#include "chart.h"
#include "calc7_board.hpp"
#include "calc7_rom.h"
#include "calc10e_board.hpp"
#include "calc10e_rom.h"
#include "calc10e_s_rom.h"
#include "calc10e_sp_rom.h"
#include "calc10sc_rom.h"
#include "calc8_board.hpp"
#include "calc8_rom.h"
#include "calc8s_rom.h"
#include "busicom141pf_rom.h"
#include "emu.h"
#include "lvgl.h"
#include "sound.h"
#include "ui.h"

static uint64_t g_ms;                         // virtual time
static int fails;

static void check(const char* what, bool ok, const char* detail = "") {
    if (!ok) {
        fails++;
        printf("FAIL %s %s\n", what, detail);
    }
}

// ---- board stand-in -------------------------------------------------------------------------
static bool g_pressed, g_buzzer;
static int g_px, g_py, g_backlight = 80, g_pwm = 80;   // chosen level, level on the panel
static ws28b::TouchInfo g_touch = {true, 0x5D, "911", 480, 640, false, {0}, 0, 0, 0, 0, 0, 0x80, 0, 0};
static int g_px2, g_py2;
static bool g_two;                            // a second finger is down

namespace ws28b {
bool init() { return true; }
esp_lcd_panel_handle_t panel() { return nullptr; }
void backlight(int p) { g_backlight = g_pwm = p; }
void backlight_saver(int p) { g_pwm = p < 0 ? g_backlight : p; }
int backlight() { return g_backlight; }
void buzzer(bool on) { g_buzzer = on; }
bool touch_read(uint16_t* x, uint16_t* y) {
    *x = (uint16_t)g_px;
    *y = (uint16_t)g_py;
    return g_pressed;
}
const TouchInfo& touch_info() { return g_touch; }
// motion sensor: a fixed reading the test sets (g, in the sensor's axes as on the board: x toward the
// top edge, y toward the right edge of the portrait screen)
static float g_imu[3] = {1.0f, 0.0f, 0.0f};     // upright: the top edge up
static ImuInfo g_imu_info = {true, 0x6B, 0, 0, 0, 0, 0};
bool imu_read(float* x, float* y, float* z) {
    *x = g_imu[0];
    *y = g_imu[1];
    *z = g_imu[2];
    g_imu_info.x = *x, g_imu_info.y = *y, g_imu_info.z = *z;
    return true;
}
const ImuInfo& imu_info() { return g_imu_info; }
// sleeping: no time passes here; it returns as a finger arrives, as on the board
static SleepInfo g_sleep;
const SleepInfo& sleep_info() { return g_sleep; }
void sleep_until_touch() {
    g_sleep.count++;
    g_sleep.woken_by_line++;
    g_pressed = true;
    g_pwm = g_backlight;
}
int touch_points(TouchPoint* out, int max) {
    if (!g_pressed || max < 1) return 0;
    out[0] = {(int16_t)g_px, (int16_t)g_py};
    if (!g_two || max < 2) return 1;
    out[1] = {(int16_t)g_px2, (int16_t)g_py2};
    return 2;
}
}  // namespace ws28b

// ---- sound stand-in: counts what would be played ---------------------------------------------
static int g_clicks, g_errors;
static bool g_sound = true;
namespace sound {
void start() {}
void click() { g_clicks += g_sound; }
static int g_hammers;
void hammer() { g_hammers += g_sound; }
void error() { g_errors += g_sound; }
static int g_hellos, g_yawns;
void hello() { g_hellos += g_sound; }
void yawn() { g_yawns += g_sound; }
void enable(bool on) { g_sound = on; }
bool enabled() { return g_sound; }
}  // namespace sound

// memory log of the board (memlog.cpp): nothing to watch on the PC
#include "memlog.h"
namespace memlog {
void report(const char*) {}
const char* brief(char* buf, size_t n) { if (n) buf[0] = 0; return buf; }
void watch() {}
void rest() {}
}  // namespace memlog

// ---- emulator stand-in: same logic as emu.cpp, driven by virtual time -----------------------
namespace emu {
static mcs4::Calc8Board s8(CALC8_ROM, CALC8_ROM_SIZE);
static mcs4::Calc8Board s8s(CALC8S_ROM, CALC8S_ROM_SIZE, 4004, true);
static mcs4::Calc7Board s7(CALC7_ROM, CALC7_ROM_SIZE);
static mcs4::Calc10EBoard s10(CALC10E_ROM, CALC10E_ROM_SIZE);
static mcs4::Busicom141Board s141(BUSICOM141PF_ROM, BUSICOM141PF_ROM_SIZE);
static mcs4::Busicom141VM svm(BUSICOM141PF_ROM);
static bool use_vm = false;
static int sb10 = 0;                            // 0 CALC7-10E, 1 /S, 2 /S+
static BoardLoad l8(CALC8_IDLE, CALC8_IDLE_N), l8s(CALC8S_IDLE, CALC8S_IDLE_N), l7(CALC7_IDLE, CALC7_IDLE_N);
static BoardLoad l141(BUSICOM141PF_IDLE, BUSICOM141PF_IDLE_N);
static BoardLoad l10(CALC10E_IDLE, CALC10E_IDLE_N);
static Fw fw = CALC8;
static BoardLoad& bl() { return fw == BUSICOM141 ? l141 : fw == CALC10E ? l10 : fw == CALC7 ? l7 : (fw == CALC8S ? l8s : l8); }
static void on_fire(void*, uint32_t hammers) { if (hammers) sound::hammer(); }
static std::deque<int> q;
static int held;
static uint64_t release_at, next_key_at, wall_us;

static mcs4::Cpu& cpu() { return fw == BUSICOM141 ? s141.cpu : fw == CALC10E ? s10.cpu : fw == CALC7 ? s7.cpu : (fw == CALC8S ? s8s.cpu : s8.cpu); }
static int k10(char c) {
    const char* keys = sb10 == 3 ? KEYS10SC : KEYS10E;
    const char* p = c ? strchr(keys, c) : nullptr;
    return p ? (int)(p - keys) : -1;
}
static bool down(char c) {
    if (fw == CALC10E) {
        int k = k10(c);
        s10.keyDownIdx(k);
        if (k >= 0) bl().key_down(c);
        return k >= 0;
    }
    bool ok = fw == CALC7 ? s7.keyDown(c) : (fw == CALC8S ? s8s.keyDown(c) : s8.keyDown(c));
    if (ok) bl().key_down(c);
    return ok;
}
static void up(char c) {
    if (fw == CALC10E) s10.keyUpIdx(k10(c));
    else if (fw == CALC7) s7.keyUp(c);
    else if (fw == CALC8S) s8s.keyUp(c);
    else s8.keyUp(c);
}
static uint32_t idle(char c) {
    bool digit = (c >= '0' && c <= '9') || ((fw == CALC7 || fw == CALC10E) && c == '.');
    if (fw == CALC10E) return digit ? mcs4::CALC10E_IDLE_DIGIT : s10.idleOper;
    if (fw == CALC7) return digit ? mcs4::CALC7_IDLE_DIGIT : mcs4::CALC7_IDLE_OPER;
    return digit ? mcs4::CALC8_IDLE_DIGIT : mcs4::CALC8_IDLE_OPER;
}
// as emu.cpp: CALC7-10E takes the next key when it is back in its scan loop with the debounce done
static bool key_ready(uint64_t cyc) {
    if (cyc >= next_key_at) return true;
    if (fw != CALC10E || cyc < release_at + mcs4::CALC10E_IDLE_DIGIT) return false;
    if (sb10 >= 2 && s10.cpu.ram[11 * 16 + 11] == 0) return true;   // /S+ keeps a key itself (as emu.cpp)
    uint16_t pc = s10.cpu.pc();
    bool scan = false;
    for (int i = 0; i < CALC10E_IDLE_N; i++)
        if (pc >= CALC10E_IDLE[i][0] && pc < CALC10E_IDLE[i][1]) scan = true;
    return scan && s10.cpu.stat[11 * 4 + 3] == 0;
}
void step_1ms() {
    static bool attached;
    if (!attached) {
        attached = true;
        l8.attach(s8.cpu);
        l8s.attach(s8s.cpu);
        l7.attach(s7.cpu);
        l10.attach(s10.cpu);
        l10.rpn = true;
        l141.attach(s141.cpu);
        s141.onFire = on_fire;
    }
    wall_us += 1000;
    if (fw == BUSICOM141) s141.runUntil(wall_us * 37 / 400);
    else cpu().runUntil(wall_us * 37 / 400);
    bl().collect();
    uint64_t cyc = cpu().cycles;
    if (held && cyc >= release_at) {
        if (held >= 0x200) s141.keyUp(held - 0x200);
        else up((char)held);
        held = 0;
    }
    if (!held && key_ready(cyc) && !q.empty()) {
        int item = q.front();
        q.pop_front();
        if (item >= 0x4000) {                    // the firmware of CALC7-10E, as in emu.cpp
            int rom = item & 3;
            if (rom != sb10 && rom <= 3) {
                static const uint8_t* const R[] = {CALC10E_ROM, CALC10E_S_ROM, CALC10E_SP_ROM, CALC10SC_ROM};
                static const uint16_t N[] = {CALC10E_ROM_SIZE, CALC10E_S_ROM_SIZE, CALC10E_SP_ROM_SIZE, CALC10SC_ROM_SIZE};
                static const uint32_t I[] = {mcs4::CALC10E_IDLE_OPER, mcs4::CALC10E_S_IDLE_OPER, mcs4::CALC10E_SP_IDLE_OPER,
                                             mcs4::CALC10SC_IDLE_OPER};
                uint64_t c = s10.cpu.cycles;
                s10.cpu.setRom(R[rom], N[rom]);
                s10.cpu.reset();
                s10.cpu.cycles = c;
                s10.keys = 0;
                s10.idleOper = I[rom];
                sb10 = rom;
            }
        } else if (item >= 0x2000) {
            s10.sw = item & 1;
        } else if (item >= 0x1000) {
            use_vm = item & 1;
        } else if (item >= 0x800) {
            if (use_vm) { if (item & 1) svm.feedLine(); }
            else s141.feedButton = item & 1;
        } else if (item >= 0x400) {
            s141.setDp((uint8_t)((item >> 4) & 15));
            s141.rounding = (uint8_t)(item & 15);
            svm.setDp((uint8_t)((item >> 4) & 15));
            svm.rounding = (uint8_t)(item & 15);
        } else if (item >= 0x200) {
            if (fw == BUSICOM141 && use_vm) {
                svm.key(item - 0x200);
            } else if (fw == BUSICOM141) {
                s141.keyDown(item - 0x200);
                held = item;
                release_at = cyc + mcs4::P141_HOLD_CYCLES;
                next_key_at = release_at + mcs4::P141_GAP_CYCLES;
            }
        } else if (item >= 0x100) {
            fw = (Fw)(item - 0x100);
            wall_us = cpu().cycles * 400 / 37;
            next_key_at = cpu().cycles;
        } else if (fw != BUSICOM141 && down((char)item)) {
            held = item;
            release_at = cyc + (fw == CALC10E ? mcs4::CALC10E_HOLD_CYCLES
                                : fw == CALC7 ? mcs4::CALC7_HOLD_CYCLES : mcs4::CALC8_HOLD_CYCLES);
            next_key_at = release_at + idle((char)held);
        }
    }
}
void start() {}
void key(char ch) { q.push_back((uint8_t)ch); }
void select(Fw f) {
    q.clear();
    q.push_back(0x100 + f);
}
Fw firmware() { return fw; }
const char* name(Fw f) { return f == BUSICOM141 ? "141-PF" : f == CALC10E ? (sb10 == 3 ? "CALC7-10SC" : sb10 == 2 ? "CALC7-10E/S+" : sb10 ? "CALC7-10E/S" : "CALC7-10E") : f == CALC7 ? "CALC7" : (f == CALC8S ? "CALC8S" : "CALC8"); }
void key141(int i) { if (i >= 0 && i < mcs4::P141_NKEYS) q.push_back(0x200 + i); }
void switch141(uint8_t dp, uint8_t r) { q.push_back(0x400 + ((dp & 15) << 4) + (r & 15)); }
void feed141(bool down) { q.push_back(0x800 + (down ? 1 : 0)); }
void engine141(bool vm) { q.push_back(0x1000 + (vm ? 1 : 0)); }
void switch10e(bool ten) { q.push_back(0x2000 + (ten ? 1 : 0)); }
bool ten10e() { return s10.sw != 0; }
void soroban10e(int rom) { q.push_back(0x4000 + (rom & 3)); }
int soroban10e() { return sb10; }
bool fkey10e() { return fw == CALC10E && sb10 == 3 && s10.cpu.stat[9 * 4] != 0; }
void paper141(Paper141* p) {
    if (use_vm) {
        memset(p, 0, sizeof *p);
        p->lines = svm.lines;
        p->lamps = svm.lamps;
        p->dp = svm.dp;
        p->rounding = svm.rounding;
        p->vm = 1;
        p->steps = svm.steps;
        return;
    }
    p->vm = 0;
    p->lines = s141.lines;
    p->fires = s141.fires;
    p->current = s141.line;
    p->lamps = s141.lamps;
    p->dp = s141.dp;
    p->rounding = s141.rounding;
    p->sector = s141.sector();
    p->feed = s141.feedButton;
}
bool paper_line141(uint32_t i, mcs4::P141Line* out) {
    if (use_vm) {
        if (i >= svm.lines || i + mcs4::Busicom141VM::PAPER < svm.lines) return false;
        *out = svm.paperLine(i);
        return true;
    }
    if (i >= s141.lines || i + mcs4::Busicom141Board::PAPER < s141.lines) return false;   // the board keeps 64
    *out = s141.paperLine(i);
    return true;
}
static uint8_t glow_of(uint64_t now, int64_t last_on, int64_t window) {
    int64_t age = (int64_t)now - last_on - window;
    if (age <= 0) return 255;
    return age >= 3700 ? 0 : (uint8_t)(255 - age * 255 / 3700);
}
void frame(Frame* f) {
    memset(f, 0, sizeof(*f));
    f->fw = fw;
    if (fw == BUSICOM141) {
        strcpy(f->text, "BUSICOM 141-PF");
        f->cycles = cpu().cycles;
        return;
    }
    if (fw == CALC10E) s10.display(f->text);
    else if (fw == CALC7) s7.display(f->text);
    else if (fw == CALC8S) s8s.display(f->text);
    else s8.display(f->text);
    f->cycles = cpu().cycles;
    if (fw == CALC10E) {
        f->digits = mcs4::CALC10E_POSITIONS;
        f->ten = s10.sw;
        for (int i = 0; i < mcs4::CALC10E_POSITIONS; i++) {
            f->seg[i] = s10.pattern[i];
            f->glow[i] = glow_of(f->cycles, s10.lastOn[i], mcs4::CALC10E_GLOW_CYCLES);
        }
    } else if (fw == CALC7) {
        f->digits = 9;
        for (int i = 0; i < 9; i++) {
            f->seg[i] = s7.pattern[i];
            f->glow[i] = glow_of(f->cycles, s7.lastOn[i], mcs4::CALC7_GLOW_CYCLES);
        }
    } else {
        const mcs4::Calc8Board& b = fw == CALC8S ? s8s : s8;
        memcpy(f->latch, b.latch, 8);
        f->minus = b.minus;
    }
}
void display(char* out, size_t n) {
    Frame f;
    frame(&f);
    strncpy(out, f.text, n - 1);
    out[n - 1] = 0;
}
uint64_t cycles() { return cpu().cycles; }
uint32_t keys_pending() { return (uint32_t)q.size(); }
void load(LoadView* v) {
    bl().summary(v);
    bl().history(v);
}
}  // namespace emu

// ---- memory display -------------------------------------------------------------------------
static uint16_t fb[480 * 640];

static void flush_cb(lv_display_t* d, const lv_area_t* area, uint8_t* px) {
    lv_area_t ar = *area;
    px = ui_rotate_flush(d, &ar, px);              // the same code as on the board
    const lv_area_t* a = &ar;
    const uint16_t* src = (const uint16_t*)px;
    int w = a->x2 - a->x1 + 1;
    for (int y = a->y1; y <= a->y2; y++) memcpy(&fb[y * 480 + a->x1], &src[(y - a->y1) * w], (size_t)w * 2);
    lv_display_flush_ready(d);
}

static void touch_cb(lv_indev_t*, lv_indev_data_t* data) {
    uint16_t x, y;
    bool p = ws28b::touch_read(&x, &y);
    data->point.x = x;
    data->point.y = y;
    p = ui_touch_filter(p);
    data->state = p ? LV_INDEV_STATE_PRESSED : LV_INDEV_STATE_RELEASED;
}

static uint32_t tick() { return (uint32_t)g_ms; }

static void run_ms(int ms) {
    for (int i = 0; i < ms; i++) {
        g_ms++;
        emu::step_1ms();
        if (g_ms % 5 == 0) lv_timer_handler();
    }
}

static void tap(int x, int y) {
    g_px = x;
    g_py = y;
    g_pressed = true;
    run_ms(80);
    g_pressed = false;
    run_ms(60);
}

// a finger down for down_ms at (x, y), then up
static void press(int x, int y, int down_ms) {
    g_px = x;
    g_py = y;
    g_pressed = true;
    run_ms(down_ms);
    g_pressed = false;
}

static void tap_obj(lv_obj_t* o) {
    lv_area_t a;
    lv_obj_get_coords(o, &a);
    tap((a.x1 + a.x2) / 2, (a.y1 + a.y2) / 2);
}

// two fingers from (ax,ay),(bx,by) to (cx,cy),(dx,dy) in steps of 10 ms, then lifted
static void pinch(int ax, int ay, int bx, int by, int cx, int cy, int dx, int dy) {
    g_pressed = g_two = true;
    for (int i = 0; i <= 20; i++) {
        g_px = ax + (cx - ax) * i / 20;
        g_py = ay + (cy - ay) * i / 20;
        g_px2 = bx + (dx - bx) * i / 20;
        g_py2 = by + (dy - by) * i / 20;
        run_ms(10);
    }
    run_ms(40);
    g_two = false;
    g_pressed = false;
    run_ms(200);
}

static void drag(int ax, int ay, int bx, int by) {
    g_pressed = true;
    for (int i = 0; i <= 20; i++) {
        g_px = ax + (bx - ax) * i / 20;
        g_py = ay + (by - ay) * i / 20;
        run_ms(10);
    }
    g_pressed = false;
    run_ms(200);
}

static uint32_t fb_hash();

static void save(const char* path) {
    FILE* f = fopen(path, "wb");
    if (!f) return;
    fprintf(f, "P6\n480 640\n255\n");
    for (int i = 0; i < 480 * 640; i++) {
        uint16_t c = fb[i];
        unsigned char rgb[3] = {(unsigned char)(((c >> 11) & 31) * 255 / 31), (unsigned char)(((c >> 5) & 63) * 255 / 63),
                                (unsigned char)((c & 31) * 255 / 31)};
        fwrite(rgb, 1, 3, f);
    }
    fclose(f);
}

static uint32_t fb_hash() {
    uint32_t h = 2166136261u;
    for (int i = 0; i < 480 * 640; i++) h = (h ^ fb[i]) * 16777619u;
    return h;
}

// a logical point of the turned screen -> where the finger is on the panel (inverse of LVGL's indev)
static void land_tap_obj(lv_obj_t* o, int hold_ms = 80) {
    lv_area_t a;
    lv_obj_get_coords(o, &a);
    int lx = (a.x1 + a.x2) / 2, ly = (a.y1 + a.y2) / 2;
    int dir = ui_direction();
    if (dir == 3) {            // ROTATION_270
        g_px = 479 - ly;
        g_py = lx;
    } else {                   // ROTATION_90
        g_px = ly;
        g_py = 639 - lx;
    }
    g_pressed = true;
    run_ms(hold_ms);
    g_pressed = false;
    run_ms(60);
}

static void land_type(const char* keys) {
    for (const char* k = keys; *k; k++) {
        lv_obj_t* b = ui_land_key_button(*k);
        check("landscape key", b != nullptr, std::string(1, *k).c_str());
        if (!b) continue;
        land_tap_obj(b);
        run_ms(*k >= '0' && *k <= '9' ? 120 : 520);
    }
    run_ms(400);
}

// the panel picture as the viewer sees it with the right edge up (ROTATION_270), 640 x 480
static void save_land(const char* path) {
    FILE* f = fopen(path, "wb");
    if (!f) return;
    fprintf(f, "P6\n640 480\n255\n");
    for (int ly = 0; ly < 480; ly++)
        for (int lx = 0; lx < 640; lx++) {
            uint16_t c = fb[lx * 480 + (479 - ly)];
            unsigned char rgb[3] = {(unsigned char)(((c >> 11) & 31) * 255 / 31),
                                    (unsigned char)(((c >> 5) & 63) * 255 / 63), (unsigned char)((c & 31) * 255 / 31)};
            fwrite(rgb, 1, 3, f);
        }
    fclose(f);
}

static void tap_key(char k) {
    lv_obj_t* b = ui_key_button(k);
    check("key on the keypad", b != nullptr, std::string(1, k).c_str());
    if (!b) return;
    tap_obj(b);
    run_ms(k >= '0' && k <= '9' ? 120 : 520);   // the twin's pause after the key, plus margin
}

static void tap_key_only(char k) {                 // the key, without waiting the pause after it
    lv_obj_t* b = ui_key_button(k);
    if (b) tap_obj(b);
}

static void type(const char* keys) {
    for (const char* k = keys; *k; k++) tap_key(*k);
    run_ms(400);
}

static void tap_firmware(int i) {
    lv_area_t a;
    lv_obj_get_coords(ui_firmware_buttons(), &a);
    int w = (a.x2 - a.x1 + 1) / emu::FW_COUNT;
    tap(a.x1 + i * w + w / 2, (a.y1 + a.y2) / 2);
    run_ms(300);
}

static std::string shown() {
    char d[24];
    emu::display(d, sizeof(d));
    return d;
}

static void shot(lv_display_t* disp, const char* out, const char* name) {
    char path[512];
    snprintf(path, sizeof(path), "%s/%s.ppm", out, name);
    lv_refr_now(disp);
    save(path);
}

int main(int argc, char** argv) {
#ifdef _WIN32
  _setmode(_fileno(stdout), _O_BINARY);   // "\n" stays "\n": the same bytes as on Linux, the tests compare them
#endif
    const char* out = argc > 1 ? argv[1] : ".";
    lv_init();
    lv_tick_set_cb(tick);
    lv_display_t* disp = lv_display_create(480, 640);
    static uint8_t b1[480 * 80 * 2], b2[480 * 80 * 2];
    lv_display_set_buffers(disp, b1, b2, sizeof(b1), LV_DISPLAY_RENDER_MODE_PARTIAL);
    lv_display_set_flush_cb(disp, flush_cb);
    lv_indev_t* in = lv_indev_create();
    lv_indev_set_type(in, LV_INDEV_TYPE_POINTER);
    lv_indev_set_read_cb(in, touch_cb);
    ui_create();
    run_ms(500);

    // start screen: the 4004 and the four; a tap closes it
    check("start screen shown at start", ui_splash() != nullptr);
    shot(disp, out, "touch_splash");
    uint32_t full = fb_hash();

    // two fingers zoom in on the chip; the page point between them stays there
    pinch(200, 120, 280, 120, 80, 120, 400, 120);
    check("start screen still open after the pinch", ui_splash() != nullptr);
    check("pinch zooms in", ui_splash_zoom() > 2.9f);
    lv_refr_now(disp);
    check("zoomed picture differs from the full page", fb_hash() != full);
    shot(disp, out, "touch_splash_zoom");
    // one finger moves the zoomed page; a tap does not close it
    uint32_t before = (lv_refr_now(disp), fb_hash());
    drag(240, 400, 240, 200);
    lv_refr_now(disp);
    check("one finger moves the zoomed page", fb_hash() != before);
    run_ms(16000);
    check("a zoomed page does not close by itself", ui_splash() != nullptr);
    // one tap on the zoomed page brings back the full page (a double tap was too hard on the small panel)
    press(240, 320, 130);
    run_ms(300);
    check("one tap returns to the full page", ui_splash_zoom() == 1.0f);
    check("that tap does not close the page", ui_splash() != nullptr);
    lv_refr_now(disp);
    check("full page as at the start", fb_hash() == full);
    // pinching in again ends at the full page
    pinch(80, 300, 400, 300, 200, 300, 280, 300);
    check("pinching in stops at the full page", ui_splash_zoom() == 1.0f);
    tap(240, 320);
    run_ms(100);
    check("start screen closed by a tap", ui_splash() == nullptr);

    // keypads as in the twin: CALC8 has no decimal point and no CE, CALC7 has both
    check("CALC8 keypad: 16 keys of the twin", ui_key_button('7') && ui_key_button('/') && ui_key_button('C') &&
                                                   ui_key_button('+') && !ui_key_button('.') && !ui_key_button('E'));
    {
        lv_area_t c, z, e, p;
        lv_obj_get_coords(ui_key_button('C'), &c);
        lv_obj_get_coords(ui_key_button('0'), &z);
        lv_obj_get_coords(ui_key_button('='), &e);
        lv_obj_get_coords(ui_key_button('+'), &p);
        check("CALC8 keypad: bottom row C 0 = +", c.y1 == z.y1 && z.y1 == e.y1 && e.y1 == p.y1 && c.x1 < z.x1 &&
                                                     z.x1 < e.x1 && e.x1 < p.x1);
    }

    // CALC8: 12 * 34 = 408, typed by finger; each tap clicks
    int clicks0 = g_clicks;
    type("C12*34=");
    check("CALC8 12*34= by touch", shown().find("408") != std::string::npos, shown().c_str());
    check("one click per tap", g_clicks - clicks0 == 7);
    check("no error signal for a result", g_errors == 0);
    shot(disp, out, "touch_calc8");

    // division by zero: EEEEEEEE and one error signal, not repeated while it stays
    type("C9/0=");
    check("CALC8 9/0= shows the error", shown().find("EEEEEEEE") != std::string::npos, shown().c_str());
    run_ms(400);
    check("error signal once", g_errors == 1);
    shot(disp, out, "touch_calc8_error");

    // CALC7: keypad with CE, decimal point, tall = and wide 0; 1 / 3 * 3 = 1., 2 - 5 = -3.
    tap_firmware(2);
    check("firmware switch to CALC7", emu::firmware() == emu::CALC7);
    {
        lv_area_t eq, z, one, dot;
        check("CALC7 keypad: CE and decimal point", ui_key_button('E') && ui_key_button('.'));
        lv_obj_get_coords(ui_key_button('='), &eq);
        lv_obj_get_coords(ui_key_button('0'), &z);
        lv_obj_get_coords(ui_key_button('1'), &one);
        lv_obj_get_coords(ui_key_button('.'), &dot);
        check("CALC7 keypad: = two rows tall", (eq.y2 - eq.y1) > 1.8 * (one.y2 - one.y1));
        check("CALC7 keypad: 0 two columns wide", (z.x2 - z.x1) > 1.8 * (one.x2 - one.x1));
        check("CALC7 keypad: . right of 0", dot.x1 > z.x2 && dot.y1 == z.y1);
    }
    type("C1/3*3=");
    check("CALC7 1/3*3= by touch", shown().find("1.") != std::string::npos, shown().c_str());
    type("C2-5=");
    check("CALC7 2-5= by touch", shown().find('-') != std::string::npos && shown().find("3.") != std::string::npos,
          shown().c_str());
    shot(disp, out, "touch_calc7");
    int errors0 = g_errors;
    type("C1/0=");
    check("CALC7 1/0= shows Error", shown().find("Err") != std::string::npos, shown().c_str());
    check("CALC7 error signal", g_errors == errors0 + 1);
    shot(disp, out, "touch_calc7_error");

    // CALC7-10E: the scientific RPN calculator - 31 keys, fourteen digits, the rounding switch
    tap_firmware(3);
    check("firmware switch to CALC7-10E", emu::firmware() == emu::CALC10E);
    {
        int n = 0;
        for (const char* k = emu::KEYS10E; *k; k++) n += ui_key_button(*k) != nullptr;
        check("CALC7-10E keypad: all 31 keys", n == 31);
        lv_area_t ent, chs, zero, one;
        lv_obj_get_coords(ui_key_button('c'), &ent);
        lv_obj_get_coords(ui_key_button('a'), &chs);
        lv_obj_get_coords(ui_key_button('0'), &zero);
        lv_obj_get_coords(ui_key_button('1'), &one);
        check("CALC7-10E keypad: ENTER two columns wide", (ent.x2 - ent.x1) > 1.8 * (chs.x2 - chs.x1));
        check("CALC7-10E keypad: 0 two columns wide", (zero.x2 - zero.x1) > 1.8 * (one.x2 - one.x1));
        check("CALC7-10E keypad: rounding switch", ui_ten_switch() != nullptr);
    }
    type("ej");                                   // CLR, then the square root of 0 ...
    type("2j");                                   // ... and of 2
    check("CALC7-10E 2 SQRT by touch", shown().find("1.414213562") != std::string::npos, shown().c_str());
    shot(disp, out, "touch_calc10e");
    type("1c3/3*");
    check("CALC7-10E 1 ENTER 3 / 3 * with guard digits", shown().find("1.") != std::string::npos &&
                                                             shown().find("999") == std::string::npos, shown().c_str());
    tap_obj(ui_ten_switch());
    run_ms(100);
    check("rounding switch to ten digits", emu::ten10e());
    type("1c3/3*");
    check("CALC7-10E the same with ten digits only", shown().find(".9999999999") != std::string::npos,
          shown().c_str());
    tap_obj(ui_ten_switch());
    run_ms(100);
    check("rounding switch back to guard digits", !emu::ten10e());
    tap_obj(ui_soroban_switch());                 // CALC7-10E/S: the same board, parts in SOROBAN byte code
    run_ms(100);
    check("firmware button: CALC7-10E/S", emu::soroban10e() == 1);
    type("2j");
    check("CALC7-10E/S 2 SQRT in byte code", shown().find("1.414213562") != std::string::npos, shown().c_str());
    type("1c3/3*");
    check("CALC7-10E/S 1 ENTER 3 / 3 *", shown().find("1.") != std::string::npos && shown().find("999") == std::string::npos,
          shown().c_str());
    shot(disp, out, "touch_calc10e_s");
    type("e2");                                   // CLR, 2 - then SQRT and at once the next key:
    tap_key_only('j');                            // it is taken when the root is done, not after the
    emu::key('1');                                // fixed 0.86 s
    run_ms(660);
    check("CALC7-10E/S: the next key as soon as the root is done (before the fixed pause)",
          shown().find("1.") != std::string::npos && shown().find("1.41") == std::string::npos, shown().c_str());
    run_ms(400);
    {   // a finger that lands low on the FIRMWARE button, just above the footer, still switches
        lv_area_t a;
        lv_obj_get_coords(ui_soroban_switch(), &a);
        tap((a.x1 + a.x2) / 2, a.y2 + 22);       // in the footer line
        run_ms(100);
    }
    check("firmware button: a tap just below it counts (on to CALC7-10E/S+)", emu::soroban10e() == 2);
    type("e2");                                   // CLR 2, SQRT, and during the root a 5: kept, taken after it
    tap_key_only('j');
    run_ms(150);
    emu::key('5');
    run_ms(1200);
    check("CALC7-10E/S+: a key typed during the root is kept", shown().find("5.") != std::string::npos, shown().c_str());
    shot(disp, out, "touch_calc10e_sp");
    tap_obj(ui_soroban_switch());                 // CALC7-10SC: its own keypad, the gold f
    run_ms(300);
    check("firmware button: CALC7-10SC", emu::soroban10e() == 3);
    {
        int n = 0;
        for (const char* k = emu::KEYS10SC; *k; k++) n += ui_key_button(*k) != nullptr;
        check("CALC7-10SC keypad: all 31 keys", n == 31, std::to_string(n).c_str());
        check("CALC7-10SC keypad: rounding switch and firmware", ui_ten_switch() != nullptr && ui_soroban_switch() != nullptr);
        lv_area_t clx, clr, rdn, fw;
        lv_obj_get_coords(ui_key_button('d'), &clx);
        lv_obj_get_coords(ui_key_button('e'), &clr);
        lv_obj_get_coords(ui_key_button('g'), &rdn);
        lv_obj_get_coords(ui_soroban_switch(), &fw);
        check("CALC7-10SC keypad: the stack column on the right (R down, CLx, CLR, firmware one above the other)",
              clx.x1 == clr.x1 && rdn.x1 == clx.x1 && fw.x1 == clx.x1 && clr.y1 > clx.y1 && fw.y1 > clr.y1);
    }
    type("e2L");                                  // CLR 2 ln
    run_ms(1200);
    check("CALC7-10SC 2 ln by touch", shown().find(".693147") != std::string::npos, shown().c_str());
    shot(disp, out, "touch_calc10sc");
    tap_key_only('F');
    run_ms(600);
    check("CALC7-10SC: the gold f waits", emu::fkey10e() && lv_obj_has_state(ui_key_button('F'), LV_STATE_CHECKED));
    shot(disp, out, "touch_calc10sc_f");
    tap_key('L');                                 // f ln = e^x: back to 2
    run_ms(1500);
    check("CALC7-10SC f ln (e^x) by touch", shown().find("2.") != std::string::npos && !emu::fkey10e(), shown().c_str());
    tap_obj(ui_soroban_switch());
    run_ms(300);
    check("firmware button: back to CALC7-10E", emu::soroban10e() == 0);
    check("CALC7-10E keypad again after CALC7-10SC", ui_key_button('n') != nullptr && ui_key_button('F') == nullptr);
    errors0 = g_errors;
    type("0i");                                   // 1/x of 0
    check("CALC7-10E 1/0 shows Error", shown().find("Err") != std::string::npos, shown().c_str());
    check("CALC7-10E error signal", g_errors == errors0 + 1);
    type("e");

    // back to CALC8: its board kept its own state, and its standing error does not sound again
    errors0 = g_errors;
    tap_firmware(0);
    run_ms(400);
    check("CALC8 keeps its display", shown().find("EEEEEEEE") != std::string::npos, shown().c_str());
    check("no new error signal on switching back", g_errors == errors0);

    // swipe to the next calculator: portrait left/right over the display, not on the keypad
    {
        lv_area_t w;
        lv_obj_get_coords(ui_firmware_buttons(), &w);
        int y = w.y2 + 60;                          // the display window below the firmware buttons
        drag(400, y, 80, y);
        run_ms(300);
        check("swipe left on the display: CALC8S", emu::firmware() == emu::CALC8S);
        drag(400, y, 80, y);
        run_ms(300);
        check("swipe left again: CALC7", emu::firmware() == emu::CALC7);
        check("CALC7 keypad after the swipe", ui_key_button('.') != nullptr && ui_key_button('E') != nullptr);
        drag(80, y, 400, y);
        run_ms(300);
        check("swipe right: back to CALC8S", emu::firmware() == emu::CALC8S);
        drag(80, y, 400, y);
        run_ms(300);
        check("swipe right: CALC8", emu::firmware() == emu::CALC8);
        lv_area_t k;
        lv_obj_get_coords(ui_key_button('5'), &k);
        drag(k.x1 + 5, (k.y1 + k.y2) / 2, k.x1 - 300 > 0 ? k.x1 - 300 : 5, (k.y1 + k.y2) / 2);
        run_ms(300);
        check("a swipe on the keypad does not switch", emu::firmware() == emu::CALC8);
        type("C9/0=");                              // back to the error picture the next checks expect
    }

    // screen saver: 5 % after 30 s without a touch; the waking touch presses no key
    run_ms(29000);
    check("not dimmed before 30 s", !ui_dimmed() && g_pwm == 80);
    run_ms(1500);
    check("dimmed to 5 % after 30 s", ui_dimmed() && g_pwm == 5);
    clicks0 = g_clicks;
    tap_obj(ui_key_button('C'));
    run_ms(300);
    check("a touch wakes the screen to its level", !ui_dimmed() && g_pwm == 80);
    check("the waking touch presses no key", g_clicks == clicks0 &&
                                                 shown().find("EEEEEEEE") != std::string::npos,
          (shown() + " clicks " + std::to_string(g_clicks - clicks0)).c_str());
    tap_key('C');
    check("the next touch presses the key", g_clicks == clicks0 + 1 &&
                                                shown().find("EEEEEEEE") == std::string::npos, shown().c_str());
    // picked up while dimmed: the light comes back by itself, nothing is pressed
    run_ms(31000);
    check("dimmed again", ui_dimmed());
    clicks0 = g_clicks;
    ws28b::g_imu[2] = 0.35f;
    run_ms(300);
    check("moving the board wakes the light", !ui_dimmed() && g_pwm == g_backlight);
    check("moving presses nothing", g_clicks == clicks0);
    ws28b::g_imu[2] = 0.0f;
    run_ms(300);

    // landscape: held with the right edge up the board turns; the keypad of the firmware and the load
    {
        char path[512];
        ws28b::g_imu[0] = 0.05f, ws28b::g_imu[1] = 1.0f, ws28b::g_imu[2] = 0.1f;
        run_ms(200);
        check("no turn before the direction has held", ui_direction() == 0);
        run_ms(500);
        check("right edge up: landscape", ui_direction() == 3);
        check("landscape keypad of CALC8", ui_land_key_button('7') && ui_land_key_button('+') && !ui_land_key_button('.'));
        emu::LoadView v;
        emu::load(&v);
        uint32_t jobs0 = v.jobs;
        land_type("C12*34=");
        check("12*34= on the landscape keypad", shown().find("408") != std::string::npos, shown().c_str());
        land_type("C99/7=");
        emu::load(&v);
        check("one job per key", v.jobs == jobs0 + 13, std::to_string(v.jobs - jobs0).c_str());
        // the long jobs come with =, and belong to the operation they computed
        check("12*34 = put down to the multiplication", v.cls_max[3] > 10 * 92, std::to_string(v.cls_max[3]).c_str());
        check("99/7 = put down to the division, the longest", v.last_key == '=' && v.cls_last[4] > 30 * 92 &&
                                                                   v.cls_last[4] > v.cls_max[3],
              std::to_string(v.cls_last[4]).c_str());
        uint32_t recent = 0;
        for (int i = emu::LOAD_MS - 3000; i < emu::LOAD_MS; i++) recent += v.ms[i];
        check("the load shows in the last seconds", recent > 4000, std::to_string(recent).c_str());
        // the strip as drawn on the board: a measured column never changes while the picture moves on
        {
            static uint16_t a[318 * 132], c[318 * 132];
            const int W = 318, H = 132;
            emu::load(&v);
            chart::strip(a, W, H, v, 10);
            int moves = 0, wobble = 0;
            for (int ms = 0; ms < 60; ms++) {
                run_ms(1);
                emu::load(&v);
                chart::strip(c, W, H, v, 10);
                bool same = true, shifted = true;
                for (int y = 0; y < H; y++)
                    for (int x = 0; x < W - 2; x++) {
                        if (a[y * W + x] != c[y * W + x]) same = false;
                        if (a[y * W + x + 1] != c[y * W + x]) shifted = false;
                    }
                if (shifted && !same) moves++;
                else if (!same) wobble++;
                memcpy(a, c, sizeof a);
            }
            check("strip: measured columns never change", wobble == 0, std::to_string(wobble).c_str());
            check("strip: moves on by whole columns", moves >= 5 && moves <= 6, std::to_string(moves).c_str());
        }
        run_ms(200);
        lv_refr_now(disp);
        snprintf(path, sizeof(path), "%s/touch_landscape.ppm", out);
        save_land(path);
        // swipe up on the load view: the next calculator, with its keypad; down: back
        {
            auto land_drag = [](int lx0, int ly0, int lx1, int ly1) {   // logical points, right edge up
                g_pressed = true;
                for (int i = 0; i <= 20; i++) {
                    int lx = lx0 + (lx1 - lx0) * i / 20, ly = ly0 + (ly1 - ly0) * i / 20;
                    g_px = 479 - ly;
                    g_py = lx;
                    run_ms(10);
                }
                g_pressed = false;
                run_ms(300);
            };
            land_drag(480, 400, 480, 180);
            check("landscape swipe up: CALC8S", emu::firmware() == emu::CALC8S);
            land_drag(480, 180, 480, 400);
            check("landscape swipe down: CALC8", emu::firmware() == emu::CALC8);
            land_drag(480, 180, 480, 400);
            check("landscape swipe down again: CALC7-10E (the 141-PF stays in portrait)",
                  emu::firmware() == emu::CALC10E);
            check("landscape keypad of CALC7-10E", ui_land_key_button('c') != nullptr && ui_land_key_button('.'));
            snprintf(path, sizeof(path), "%s/touch_landscape_10e.ppm", out);
            lv_refr_now(disp);
            save_land(path);
            land_drag(480, 180, 480, 400);
            check("landscape swipe down: CALC7", emu::firmware() == emu::CALC7);
            check("landscape keypad of CALC7", ui_land_key_button('.') != nullptr && !ui_land_key_button('c'));
            land_drag(480, 400, 480, 180);
            land_drag(480, 400, 480, 180);
            check("landscape swipe up twice: CALC8", emu::firmware() == emu::CALC8);
        }
        // lying flat keeps the direction; upright again turns back
        ws28b::g_imu[0] = 0.0f, ws28b::g_imu[1] = 0.02f, ws28b::g_imu[2] = 1.0f;
        run_ms(1000);
        check("lying flat keeps landscape", ui_direction() == 3);
        ws28b::g_imu[0] = 1.0f, ws28b::g_imu[1] = -0.05f, ws28b::g_imu[2] = 0.1f;
        run_ms(700);
        check("upright: portrait again", ui_direction() == 0);
        // the readings measured on the board (user, R32): right edge up, then upright
        ws28b::g_imu[0] = 0.18f, ws28b::g_imu[1] = 0.91f, ws28b::g_imu[2] = 0.15f;
        run_ms(700);
        check("board reading, right edge up: landscape", ui_direction() == 3);
        ws28b::g_imu[0] = 0.86f, ws28b::g_imu[1] = 0.03f, ws28b::g_imu[2] = 0.13f;
        run_ms(700);
        check("board reading, upright: portrait", ui_direction() == 0);
        check("portrait keeps the result", shown().find("14") != std::string::npos, shown().c_str());
    }


    // BOARD tab: a tap in the touch area moves the dot and shows the coordinates
    lv_tabview_set_active(ui_tabview(), 1, LV_ANIM_OFF);
    run_ms(100);
    lv_area_t ta;
    lv_obj_get_coords(ui_touch_area(), &ta);
    g_px = (ta.x1 + ta.x2) / 2;
    g_py = (ta.y1 + ta.y2) / 2;
    g_pressed = true;
    run_ms(200);
    shot(disp, out, "touch_board");
    g_pressed = false;
    run_ms(60);

    // second stage: after 10 minutes without a touch the display goes off and the chip sleeps; the finger that
    // wakes it presses nothing. Switched off for the rest of the test, which has longer waits.
    {
        int sleeps0 = ws28b::sleep_info().count;
        lv_tabview_set_active(ui_tabview(), 0, LV_ANIM_OFF);
        run_ms(598000);
        check("no sleep before 10 min", ws28b::sleep_info().count == sleeps0);
        run_ms(3000);
        check("asleep after 10 min", ws28b::sleep_info().count == sleeps0 + 1);
        check("the board yawns as it wakes", sound::g_yawns == 1, std::to_string(sound::g_yawns).c_str());
        int c0 = g_clicks;
        std::string d0 = shown();
        g_px = 240;
        g_py = 600;                             // a key of the keypad is under the waking finger
        run_ms(100);
        g_pressed = false;
        run_ms(300);
        check("the waking finger presses no key", g_clicks == c0 && shown() == d0,
              (shown() + " was " + d0 + " clicks " + std::to_string(g_clicks - c0) + " dimmed " + std::to_string(ui_dimmed())).c_str());
        check("awake at the chosen level", !ui_dimmed() && g_pwm == g_backlight);
        tap_key('7');
        check("the next touch presses the key", g_clicks == c0 + 1);
        lv_obj_t* ss = ui_sleep_switch();
        lv_obj_remove_state(ss, LV_STATE_CHECKED);
        lv_obj_send_event(ss, LV_EVENT_VALUE_CHANGED, nullptr);
        run_ms(605000);
        check("no sleep when switched off", ws28b::sleep_info().count == sleeps0 + 1);
        check("still dimmed meanwhile", ui_dimmed());
        tap(240, 320);                          // wakes; swallowed, so it presses nothing
        run_ms(100);
        check("awake again", !ui_dimmed());
        lv_tabview_set_active(ui_tabview(), 1, LV_ANIM_OFF);
        run_ms(100);
    }

    // the screen saver can be switched off; the chosen backlight level is kept
    lv_obj_t* sw = ui_saver_switch();
    lv_obj_remove_state(sw, LV_STATE_CHECKED);
    lv_obj_send_event(sw, LV_EVENT_VALUE_CHANGED, nullptr);
    run_ms(31000);
    check("no dimming when switched off", !ui_dimmed() && g_pwm == 80);

    // font of the hex displays: HP 5082-7000 of 1969
    {
        lv_obj_t* fb = ui_font_buttons();
        lv_obj_scroll_to_view(fb, LV_ANIM_OFF);
        run_ms(50);
        lv_area_t a;
        lv_obj_get_coords(fb, &a);
        int w3 = (a.x2 - a.x1 + 1) / 3;
        tap(a.x1 + 2 * w3 + w3 / 2, (a.y1 + a.y2) / 2);
        lv_tabview_set_active(ui_tabview(), 0, LV_ANIM_OFF);
        type("C1234567*8=");
        run_ms(200);
        shot(disp, out, "touch_calc8_hp");
        lv_tabview_set_active(ui_tabview(), 1, LV_ANIM_OFF);
        lv_obj_scroll_to_view(fb, LV_ANIM_OFF);
        run_ms(50);
        lv_obj_get_coords(fb, &a);
        tap(a.x1 + w3 / 2, (a.y1 + a.y2) / 2);    // back to 5 x 7
        lv_obj_scroll_to_y(lv_tabview_get_content(ui_tabview()), 0, LV_ANIM_OFF);
        run_ms(50);
    }

    // the fine print: two fingers spread on it make the type larger, pinched together smaller
    check("fine print starts at 14 px", ui_fine_size() == 14);
    pinch(200, 420, 280, 420, 100, 420, 380, 420);
    check("spreading enlarges the fine print", ui_fine_size() >= 24);
    shot(disp, out, "touch_board_fine");
    pinch(60, 420, 420, 420, 200, 420, 280, 420);
    check("pinching shrinks it again", ui_fine_size() == 14);
    tap_obj(ui_size_button(true));
    run_ms(100);
    check("A+ makes the small print one step larger", ui_fine_size() == 16);
    tap_obj(ui_size_button(false));
    run_ms(100);
    check("A- makes it smaller again", ui_fine_size() == 14);
    lv_obj_add_state(sw, LV_STATE_CHECKED);          // screen saver on again
    lv_obj_send_event(sw, LV_EVENT_VALUE_CHANGED, nullptr);

    // the about button opens the start screen again; it closes by itself after 15 s
    lv_obj_scroll_to_view(ui_about_button(), LV_ANIM_OFF);
    run_ms(50);
    tap_obj(ui_about_button());
    check("about button opens the start screen", ui_splash() != nullptr);
    run_ms(15500);
    check("start screen closes by itself", ui_splash() == nullptr);
    lv_obj_scroll_to_view(ui_about_button(), LV_ANIM_OFF);
    run_ms(50);
    shot(disp, out, "touch_about");

    // ---- Busicom 141-PF: the original ROM prints on the paper strip of the touch screen ----
    {
        lv_tabview_set_active(ui_tabview(), 0, LV_ANIM_OFF);
        run_ms(100);
        tap_firmware(4);
        check("firmware button 141-PF", emu::firmware() == emu::BUSICOM141);
        check("141-PF view shown", !lv_obj_has_flag(ui_view141(), LV_OBJ_FLAG_HIDDEN));
        check("calculator keypad gone", ui_key_button('7') == nullptr || lv_obj_has_flag(lv_obj_get_parent(ui_key_button('7')), LV_OBJ_FLAG_HIDDEN));
        auto key141 = [&](const char* name) {
            lv_obj_t* b = ui_key141(name);
            check("141-PF key on the keyboard", b != nullptr, name);
            if (!b) return;
            tap_obj(b);
            run_ms(120);
        };
        auto last_text = [&](char* t, size_t n, bool* red) {
            emu::Paper141 pp;
            emu::paper141(&pp);
            mcs4::P141Line l;
            t[0] = 0;
            for (uint32_t i = pp.lines; i > 0; i--) {
                if (emu::paper_line141(i - 1, &l) && !l.empty()) {
                    l.text(t, n);
                    if (red) *red = l.anyRed();
                    return;
                }
            }
        };
        sound::enable(true);
        int hammers0 = sound::g_hammers;
        const char* seq[] = {"1", "2", ".", "3", "*", "4", ".", "5", "6", "="};
        for (const char* k : seq) key141(k);
        run_ms(7000);
        char t[96];
        bool red = false;
        last_text(t, sizeof t, &red);
        std::string got(t);
        check("141-PF prints 56.088 for 12.3 x 4.56 (manual 2-1)", got.find("56.088   *") != std::string::npos, t);
        check("hammer strokes click the buzzer", sound::g_hammers > hammers0 + 10);
        // the panel: DP 3 (first row, fourth button), round off IN (first button)
        lv_area_t a;
        lv_obj_get_coords(ui_dp141(), &a);
        int bw = (a.x2 - a.x1 + 1) / 4, bh = (a.y2 - a.y1 + 1) / 2;
        tap(a.x1 + 3 * bw + bw / 2, a.y1 + bh / 2);
        lv_obj_get_coords(ui_round141(), &a);
        tap(a.x1 + (a.x2 - a.x1 + 1) / 6, (a.y1 + a.y2) / 2);
        run_ms(300);
        emu::Paper141 pp;
        emu::paper141(&pp);
        check("decimal point switch to 3", pp.dp == 3);
        check("round off switch to IN", pp.rounding == 8);
        const char* seq2[] = {"1", "5", ".", "3", "+", "5", "6", ".", "7", "8", "9", "-", "3", ".", "4", "5", "6", "+", "="};
        for (const char* k : seq2) key141(k);
        run_ms(9000);
        last_text(t, sizeof t, &red);
        got = t;
        check("141-PF: 15.3 - 56.789 + 3.456 = -38.033 in red (manual 1-3)", got.find("38.033   *") != std::string::npos && red, t);
        check("minus lamp lit", ui_lamp141(1));
        run_ms(200);
        shot(disp, out, "touch_141pf");
        // scrolling the paper back: drag down on the strip, older lines come into view; tap: live
        lv_obj_get_coords(ui_paper141(), &a);
        int px = (a.x1 + a.x2) / 2;
        check("paper starts live", ui_paper_back141() == 0);
        drag(px, a.y1 + 20, px, a.y1 + 140);
        run_ms(100);
        check("drag down on the paper scrolls back", ui_paper_back141() >= 4);
        check("a drag on the paper does not switch the calculator", emu::firmware() == emu::BUSICOM141);
        shot(disp, out, "touch_141pf_back");
        drag(px, a.y1 + 150, px, a.y1 + 110);
        run_ms(100);
        check("drag up comes forward again", ui_paper_back141() >= 1 && ui_paper_back141() < 6);
        drag(a.x2 - 10, (a.y1 + a.y2) / 2, a.x1 + 10, (a.y1 + a.y2) / 2);
        run_ms(100);
        check("a sideways swipe on the paper does not switch either", emu::firmware() == emu::BUSICOM141);
        tap(px, (a.y1 + a.y2) / 2);
        run_ms(100);
        check("a tap on the paper returns to the line under the hammers", ui_paper_back141() == 0);
        emu::paper141(&pp);
        uint32_t lines0 = pp.lines;
        lv_obj_get_coords(ui_feed141(), &a);
        press((a.x1 + a.x2) / 2, (a.y1 + a.y2) / 2, 1500);
        run_ms(1500);
        emu::paper141(&pp);
        check("paper feed button: empty lines while held", pp.lines >= lines0 + 2);
        // the engine: Busicom's pseudo code as a native VM - the same tape, without waiting for the drum
        lv_obj_get_coords(ui_engine141(), &a);
        tap(a.x2 - (a.x2 - a.x1 + 1) / 4, (a.y1 + a.y2) / 2);
        run_ms(50);
        emu::paper141(&pp);
        check("engine switch to VM", pp.vm == 1);
        const char* seq3[] = {"1", "2", ".", "3", "*", "4", ".", "5", "6", "="};
        for (const char* k : seq3) key141(k);
        run_ms(60);
        last_text(t, sizeof t, &red);
        got = t;
        check("VM: 12.3 x 4.56 = 56.088 at once, no drum (DP 3, IN)", got.find("56.088   *") != std::string::npos, t);
        const char* seq4[] = {"1", "5", ".", "3", "+", "5", "6", ".", "7", "8", "9", "-", "3", ".", "4", "5", "6", "+", "="};
        for (const char* k : seq4) key141(k);
        run_ms(80);
        last_text(t, sizeof t, &red);
        got = t;
        check("VM: -38.033 in red, as on the 4004", got.find("38.033   *") != std::string::npos && red, t);
        check("VM: minus lamp lit", ui_lamp141(1));
        run_ms(200);
        shot(disp, out, "touch_141vm");
        lv_obj_get_coords(ui_engine141(), &a);
        tap(a.x1 + (a.x2 - a.x1 + 1) / 4, (a.y1 + a.y2) / 2);
        run_ms(50);
        emu::paper141(&pp);
        check("engine back to the 4004", pp.vm == 0);
        tap_firmware(0);
        check("back to CALC8", emu::firmware() == emu::CALC8 && lv_obj_has_flag(ui_view141(), LV_OBJ_FLAG_HIDDEN));
    }

    printf("Touch interface on the PC: %s\n", fails ? "FAILED" : "passed");
    return fails ? 1 : 0;
}
