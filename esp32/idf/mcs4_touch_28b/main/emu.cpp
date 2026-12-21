// MCS4-Twin - the calculators of the twin at original speed, in their own task: CALC8, CALC8S, CALC7, CALC7-10E,
// Busicom 141-PF
// Version: P1V3R63 | Magic: MCS4TWIN-P1V3R63-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Same cores, ROMs and key timing as the twin and the serial ESP sketches (cpp/).
#include "emu.h"

#include <string.h>

#include "busicom141pf_rom.h"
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
#include "esp_log.h"
#include "memlog.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "sound.h"

namespace emu {

static mcs4::Calc8Board s_calc8(CALC8_ROM, CALC8_ROM_SIZE);
static mcs4::Calc8Board s_calc8s(CALC8S_ROM, CALC8S_ROM_SIZE, 4004, true);
static mcs4::Calc7Board s_calc7(CALC7_ROM, CALC7_ROM_SIZE);
static mcs4::Calc10EBoard s_calc10e(CALC10E_ROM, CALC10E_ROM_SIZE);
static mcs4::Busicom141Board s_141(BUSICOM141PF_ROM, BUSICOM141PF_ROM_SIZE);
static mcs4::Busicom141VM s_vm(BUSICOM141PF_ROM);   // the same pseudo code, native, no 4004
static bool s_use_vm = false;
static BoardLoad s_load8(CALC8_IDLE, CALC8_IDLE_N), s_load8s(CALC8S_IDLE, CALC8S_IDLE_N), s_load7(CALC7_IDLE, CALC7_IDLE_N);
static BoardLoad s_load141(BUSICOM141PF_IDLE, BUSICOM141PF_IDLE_N);
static BoardLoad s_load10e(CALC10E_IDLE, CALC10E_IDLE_N);
// the paper as published to the interface: a ring of the newest lines, copied after each run
static mcs4::P141Line s_paper[PAPER];
static Paper141 s_p141;
static uint32_t s_copied = 0;

static const uint16_t SELECT = 0x100;        // queue item: SELECT + firmware, otherwise a key
static const uint16_t KEY141 = 0x200;        // + key index (141-PF)
static const uint16_t SWITCH141 = 0x400;     // + (dp << 4) + rounding
static const uint16_t FEED141 = 0x800;       // + 1 down, + 0 up
static const uint16_t ENGINE141 = 0x1000;    // + 1 native VM, + 0 the 4004
static const uint16_t SWITCH10E = 0x2000;    // + 1 ten digits only, + 0 with guard digits
static const uint16_t ENGINE10E = 0x4000;    // + 0 CALC7-10E, + 1 CALC7-10E/S, + 2 CALC7-10E/S+
static int s_soroban = 0;
static BoardLoad s_load10sp(CALC10E_SP_IDLE, CALC10E_SP_IDLE_N), s_load10sc(CALC10SC_IDLE, CALC10SC_IDLE_N);
static QueueHandle_t s_queue;
static volatile Fw s_fw = CALC8;
static const char* TAG = "mcs4";

// One console line per change the user makes, so the USB log is a record of what was tested on the board.
static const char* round_name(uint8_t r) { return r == 1 ? "5/4" : (r == 8 ? "IN" : "FL"); }
static portMUX_TYPE s_lock = portMUX_INITIALIZER_UNLOCKED;
static Frame s_frame;

static mcs4::Cpu& cpu() {
    if (s_fw == BUSICOM141) return s_141.cpu;
    if (s_fw == CALC10E) return s_calc10e.cpu;
    return s_fw == CALC7 ? s_calc7.cpu : (s_fw == CALC8S ? s_calc8s.cpu : s_calc8.cpu);
}
static BoardLoad& board_load() {
    if (s_fw == BUSICOM141) return s_load141;
    if (s_fw == CALC10E) return s_soroban == 3 ? s_load10sc : s_soroban == 2 ? s_load10sp : s_load10e;
    return s_fw == CALC7 ? s_load7 : (s_fw == CALC8S ? s_load8s : s_load8);
}
// the board steps itself, because the drum drives the TEST pin from the cycle counter
static void run_until(uint64_t target) {
    if (s_fw == BUSICOM141) s_141.runUntil(target);
    else cpu().runUntil(target);
}
static void on_fire(void*, uint32_t hammers) {
    if (hammers) sound::hammer();
}
// key classes of the load view for the 141-PF: digits and point, + - x /, C and CE
static char load_char141(int k) {
    const char* n = mcs4::P141_KEYS[k].name;
    if (n[1] == 0) return n[0];
    if (!strcmp(n, "00")) return '0';
    if (!strcmp(n, "CE")) return 'C';
    return 0;
}
// CALC7-10E: the key code of a character of KEYS10E
static int key10e(char ch) {
    const char* keys = s_soroban == 3 ? KEYS10SC : KEYS10E;
    const char* p = ch ? strchr(keys, ch) : nullptr;
    return p ? (int)(p - keys) : -1;
}
static bool key_down(char ch) {
    bool ok;
    if (s_fw == CALC10E) {
        int k = key10e(ch);
        ok = k >= 0;
        s_calc10e.keyDownIdx(k);
    } else
        ok = s_fw == CALC7 ? s_calc7.keyDown(ch) : (s_fw == CALC8S ? s_calc8s.keyDown(ch) : s_calc8.keyDown(ch));
    if (ok) {
        portENTER_CRITICAL(&s_lock);
        board_load().key_down(ch);
        portEXIT_CRITICAL(&s_lock);
    }
    return ok;
}
static void key_up(char ch) {
    if (s_fw == CALC10E) s_calc10e.keyUpIdx(key10e(ch));
    else if (s_fw == CALC7) s_calc7.keyUp(ch);
    else if (s_fw == CALC8S) s_calc8s.keyUp(ch);
    else s_calc8.keyUp(ch);
}
static void read_display(char* out) {
    if (s_fw == BUSICOM141) {
        strcpy(out, "BUSICOM 141-PF");
        return;
    }
    if (s_fw == CALC10E) s_calc10e.display(out);
    else if (s_fw == CALC7) s_calc7.display(out);
    else if (s_fw == CALC8S) s_calc8s.display(out);
    else s_calc8.display(out);
}
static uint32_t hold_cycles() {
    if (s_fw == CALC10E) return mcs4::CALC10E_HOLD_CYCLES;
    return s_fw == CALC7 ? mcs4::CALC7_HOLD_CYCLES : mcs4::CALC8_HOLD_CYCLES;
}
static uint32_t idle_cycles(char ch) {
    bool digit = (ch >= '0' && ch <= '9') || ((s_fw == CALC7 || s_fw == CALC10E) && ch == '.');
    if (s_fw == CALC10E) return digit ? mcs4::CALC10E_IDLE_DIGIT : s_calc10e.idleOper;
    if (s_fw == CALC7) return digit ? mcs4::CALC7_IDLE_DIGIT : mcs4::CALC7_IDLE_OPER;
    return digit ? mcs4::CALC8_IDLE_DIGIT : mcs4::CALC8_IDLE_OPER;
}

// CALC7-10E and CALC7-10E/S: the next key may come as soon as the calculation is over - the firmware back in
// its scan loop and its debounce counter run down - instead of after the fixed pause (which stays the limit).
static bool key_ready(uint64_t cyc, uint64_t release_at, uint64_t next_key_at) {
    if (cyc >= next_key_at) return true;
    if (s_fw != CALC10E || cyc < release_at + mcs4::CALC10E_IDLE_DIGIT) return false;
    const mcs4::Cpu& c = s_calc10e.cpu;
    // CALC7-10E/S+ keeps one key typed during a calculation itself (TICKS): pass it on as soon as the firmware
    // waits for one (FLG 11 = 0); then wait until it has taken it
    if (s_soroban >= 2 && c.ram[11 * 16 + 11] == 0) return true;
    uint16_t pc = c.pc();
    bool scan = false;
    for (int i = 0; i < CALC10E_IDLE_N; i++)
        if (pc >= CALC10E_IDLE[i][0] && pc < CALC10E_IDLE[i][1]) scan = true;
    return scan && c.stat[11 * 4 + 3] == 0;     // FLG, status 3: the debounce counter
}

// glow of a seven-segment digit: lit within the board's own glow window, then fading over about 40 ms
static uint8_t glow_of(uint64_t now, int64_t last_on, int64_t window) {
    int64_t age = (int64_t)now - last_on - window;
    if (age <= 0) return 255;
    const int64_t fade = 3700;                    // 40 ms at 92,500 cycles per second
    return age >= fade ? 0 : (uint8_t)(255 - age * 255 / fade);
}

static void snapshot(Frame* f) {
    memset(f, 0, sizeof(*f));
    f->fw = s_fw;
    read_display(f->text);
    f->cycles = cpu().cycles;
    if (s_fw == BUSICOM141) return;
    if (s_fw == CALC10E) {
        f->digits = mcs4::CALC10E_POSITIONS;
        f->ten = s_calc10e.sw;
        for (int i = 0; i < mcs4::CALC10E_POSITIONS; i++) {
            f->seg[i] = s_calc10e.pattern[i];
            f->glow[i] = glow_of(f->cycles, s_calc10e.lastOn[i], mcs4::CALC10E_GLOW_CYCLES);
        }
    } else if (s_fw == CALC7) {
        f->digits = mcs4::CALC7_POSITIONS;
        for (int i = 0; i < mcs4::CALC7_POSITIONS; i++) {
            f->seg[i] = s_calc7.pattern[i];
            f->glow[i] = glow_of(f->cycles, s_calc7.lastOn[i], mcs4::CALC7_GLOW_CYCLES);
        }
    } else {
        const mcs4::Calc8Board& b = s_fw == CALC8S ? s_calc8s : s_calc8;
        memcpy(f->latch, b.latch, 8);
        f->minus = b.minus;
    }
}

static void task(void*) {
    uint64_t wall_us = 0;
    int64_t last = esp_timer_get_time();
    uint16_t held = 0;
    uint64_t release_at = 0, next_key_at = 0;
    for (;;) {
        // 1. bring the emulation up to the wall clock
        int64_t now = esp_timer_get_time();
        wall_us += (uint64_t)(now - last);
        last = now;
        uint64_t target = wall_us * 37 / 400;    // 92,500 cycles per second
        if (target > cpu().cycles + mcs4::CYCLES_PER_SECOND / 4) {
            wall_us = cpu().cycles * 400 / 37;    // more than 0.25 s behind: restart the time base
            target = cpu().cycles;
        }
        run_until(target);
        uint64_t cyc = cpu().cycles;

        // 2. keys and firmware changes
        if (held && cyc >= release_at) {
            if (held >= KEY141) s_141.keyUp(held - KEY141);
            else key_up((char)held);
            held = 0;
        }
        uint16_t item;
        if (!held && key_ready(cyc, release_at, next_key_at) && xQueueReceive(s_queue, &item, 0) == pdTRUE) {
            if (item >= ENGINE10E) {
                int rom = item & 3;
                if (rom != s_soroban && rom <= 3) {
                    static const uint8_t* const R[] = {CALC10E_ROM, CALC10E_S_ROM, CALC10E_SP_ROM, CALC10SC_ROM};
                    static const uint16_t N[] = {CALC10E_ROM_SIZE, CALC10E_S_ROM_SIZE, CALC10E_SP_ROM_SIZE, CALC10SC_ROM_SIZE};
                    static const uint32_t I[] = {mcs4::CALC10E_IDLE_OPER, mcs4::CALC10E_S_IDLE_OPER, mcs4::CALC10E_SP_IDLE_OPER,
                                                 mcs4::CALC10SC_IDLE_OPER};
                    static const char* const NAME[] = {"CALC7-10E", "CALC7-10E/S (SOROBAN byte code)",
                                                       "CALC7-10E/S+ (SOROBAN+, TICK)", "CALC7-10SC (scientific)"};
                    uint64_t c = s_calc10e.cpu.cycles;    // the clock of the task goes on
                    s_calc10e.cpu.setRom(R[rom], N[rom]);
                    s_calc10e.cpu.reset();
                    s_calc10e.cpu.cycles = c;
                    s_calc10e.keys = 0;
                    s_calc10e.idleOper = I[rom];
                    s_soroban = rom;
                    (rom == 3 ? s_load10sc : rom == 2 ? s_load10sp : s_load10e).attach(s_calc10e.cpu);   // its own scan loop for the load view
                    ESP_LOGI(TAG, "switch: CALC7-10E firmware %s - restarted", NAME[rom]);
                }
            } else if (item >= SWITCH10E) {
                if (s_calc10e.sw != (item & 1))
                    ESP_LOGI(TAG, "switch: CALC7-10E %s", (item & 1) ? "10 DIG" : "ROUND GUARD");
                s_calc10e.sw = item & 1;
            } else if (item >= ENGINE141) {
                bool vm = item & 1;
                if (vm != s_use_vm) {
                    ESP_LOGI(TAG, "switch: 141-PF engine %s", vm ? "VM (Busicom's byte code, no 4004)" : "4004");
                    s_use_vm = vm;
                    s_copied = 0;                      // the paper shows the engine that prints now
                    memset(s_paper, 0, sizeof s_paper);
                }
            } else if (item >= FEED141) {
                if (s_use_vm) {
                    if (item & 1) s_vm.feedLine();
                } else {
                    s_141.feedButton = item & 1;
                }
            } else if (item >= SWITCH141) {
                static int last141 = -1;
                if ((int)(item & 0xFF) != last141) {
                    ESP_LOGI(TAG, "switch: 141-PF DP %u, round %s", (unsigned)((item >> 4) & 15), round_name(item & 15));
                    last141 = item & 0xFF;
                }
                s_141.setDp((uint8_t)((item >> 4) & 15));
                s_141.rounding = (uint8_t)(item & 15);
                s_vm.setDp((uint8_t)((item >> 4) & 15));
                s_vm.rounding = (uint8_t)(item & 15);
            } else if (item >= KEY141) {
                if (s_fw == BUSICOM141 && s_use_vm) {
                    uint32_t before = s_vm.lines;    // no drum: the key runs to END at once
                    s_vm.key(item - KEY141);
                    for (uint32_t n = before; n < s_vm.lines; n++)
                        if (!s_vm.paperLine(n).empty()) sound::hammer();
                } else if (s_fw == BUSICOM141) {
                    int k = item - KEY141;
                    s_141.keyDown(k);
                    char lc = load_char141(k);
                    if (lc) {
                        portENTER_CRITICAL(&s_lock);
                        s_load141.key_down(lc);
                        portEXIT_CRITICAL(&s_lock);
                    }
                    held = item;
                    release_at = cyc + mcs4::P141_HOLD_CYCLES;
                    next_key_at = release_at + mcs4::P141_GAP_CYCLES;
                }
            } else if (item >= SELECT) {
                if ((Fw)(item - SELECT) != s_fw) {
                    char m[48];
                    ESP_LOGI(TAG, "firmware: %s | %s", name((Fw)(item - SELECT)), memlog::brief(m, sizeof(m)));
                }
                s_fw = (Fw)(item - SELECT);
                wall_us = cpu().cycles * 400 / 37;   // each board keeps its own time
                next_key_at = cpu().cycles;
            } else if (s_fw != BUSICOM141 && key_down((char)item)) {
                held = item;
                release_at = cyc + hold_cycles();
                next_key_at = release_at + idle_cycles((char)held);
            }
        }

        // 3. publish the display
        Frame f;
        snapshot(&f);
        portENTER_CRITICAL(&s_lock);
        s_frame = f;
        board_load().collect();
        if (s_fw == BUSICOM141 && s_use_vm) {
            if (s_vm.lines - s_copied > mcs4::Busicom141VM::PAPER) s_copied = s_vm.lines - mcs4::Busicom141VM::PAPER;
            for (; s_copied < s_vm.lines; s_copied++) s_paper[s_copied % PAPER] = s_vm.paperLine(s_copied);
            s_p141.lines = s_vm.lines;
            s_p141.fires = 0;
            s_p141.current.clear();
            s_p141.lamps = s_vm.lamps;
            s_p141.dp = s_vm.dp;
            s_p141.rounding = s_vm.rounding;
            s_p141.sector = 0;
            s_p141.feed = 0;
            s_p141.vm = 1;
            s_p141.steps = s_vm.steps;
        } else if (s_fw == BUSICOM141) {
            // new lines of the paper: at most the ring
            if (s_141.lines - s_copied > mcs4::Busicom141Board::PAPER) s_copied = s_141.lines - mcs4::Busicom141Board::PAPER;
            for (; s_copied < s_141.lines; s_copied++) s_paper[s_copied % PAPER] = s_141.paperLine(s_copied);
            s_p141.lines = s_141.lines;
            s_p141.fires = s_141.fires;
            s_p141.current = s_141.line;
            s_p141.lamps = s_141.lamps;
            s_p141.dp = s_141.dp;
            s_p141.rounding = s_141.rounding;
            s_p141.sector = s_141.sector();
            s_p141.feed = s_141.feedButton;
            s_p141.vm = 0;
        }
        portEXIT_CRITICAL(&s_lock);
        vTaskDelay(1);
    }
}

void start() {
    s_load8.attach(s_calc8.cpu);
    s_load8s.attach(s_calc8s.cpu);
    s_load7.attach(s_calc7.cpu);
    s_load10e.attach(s_calc10e.cpu);
    s_load10sp.rpn = true;
    s_load10e.rpn = true;
    s_load141.attach(s_141.cpu);
    s_141.onFire = on_fire;
    s_queue = xQueueCreate(32, sizeof(uint16_t));
    xTaskCreatePinnedToCore(task, "mcs4", 6144, nullptr, 5, nullptr, 1);
}

void key(char ch) {
    uint16_t item = (uint8_t)ch;
    xQueueSend(s_queue, &item, 0);
}

void select(Fw fw) {
    xQueueReset(s_queue);                        // keys typed for the old firmware are dropped
    uint16_t item = (uint16_t)(SELECT + fw);
    xQueueSend(s_queue, &item, 0);
}

Fw firmware() { return s_fw; }

const char* name(Fw fw) {
    if (fw == BUSICOM141) return "141-PF";
    if (fw == CALC10E) return s_soroban == 3 ? "CALC7-10SC" : s_soroban == 2 ? "CALC7-10E/S+" : s_soroban ? "CALC7-10E/S" : "CALC7-10E";
    return fw == CALC7 ? "CALC7" : (fw == CALC8S ? "CALC8S" : "CALC8");
}

void key141(int index) {
    if (index < 0 || index >= mcs4::P141_NKEYS) return;
    uint16_t item = (uint16_t)(KEY141 + index);
    xQueueSend(s_queue, &item, 0);
}

void switch141(uint8_t dp, uint8_t rounding) {
    uint16_t item = (uint16_t)(SWITCH141 + ((dp & 15) << 4) + (rounding & 15));
    xQueueSend(s_queue, &item, 0);
}

void switch10e(bool ten) {
    uint16_t item = (uint16_t)(SWITCH10E + (ten ? 1 : 0));
    xQueueSend(s_queue, &item, 0);
}

bool ten10e() { return s_calc10e.sw != 0; }

void soroban10e(int rom) {
    uint16_t item = (uint16_t)(ENGINE10E + (rom & 3));
    xQueueSend(s_queue, &item, 0);
}
int soroban10e() { return s_soroban; }
// the gold f: CALC7-10SC keeps it in status character 0 of its display register (register 9)
bool fkey10e() { return s_fw == CALC10E && s_soroban == 3 && s_calc10e.cpu.stat[9 * 4] != 0; }

void engine141(bool vm) {
    uint16_t item = (uint16_t)(ENGINE141 + (vm ? 1 : 0));
    xQueueSend(s_queue, &item, 0);
}

void feed141(bool down) {
    uint16_t item = (uint16_t)(FEED141 + (down ? 1 : 0));
    xQueueSend(s_queue, &item, 0);
}

void paper141(Paper141* p) {
    portENTER_CRITICAL(&s_lock);
    *p = s_p141;
    portEXIT_CRITICAL(&s_lock);
}

bool paper_line141(uint32_t i, mcs4::P141Line* out) {
    bool ok;
    portENTER_CRITICAL(&s_lock);
    ok = i < s_p141.lines && i + PAPER >= s_p141.lines;
    if (ok) *out = s_paper[i % PAPER];
    portEXIT_CRITICAL(&s_lock);
    return ok;
}

void frame(Frame* f) {
    portENTER_CRITICAL(&s_lock);
    *f = s_frame;
    portEXIT_CRITICAL(&s_lock);
}

void display(char* out, size_t n) {
    Frame f;
    frame(&f);
    strncpy(out, f.text, n - 1);
    out[n - 1] = 0;
}

uint64_t cycles() {
    Frame f;
    frame(&f);
    return f.cycles;
}

void load(LoadView* v) {
    portENTER_CRITICAL(&s_lock);
    const BoardLoad& l = board_load();
    l.summary(v);
    portEXIT_CRITICAL(&s_lock);
    l.history(v);
}

uint32_t keys_pending() { return s_queue ? (uint32_t)uxQueueMessagesWaiting(s_queue) : 0; }

}  // namespace emu
