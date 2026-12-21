// MCS4-Twin - board support for the Waveshare ESP32-S3-Touch-LCD-2.8B (480 x 640, ST7701, GT911)
// Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Own implementation. The ST7701 register values of this panel and the RGB timing are hardware facts
// taken from the vendor's setup as published in two independent projects for this board (see
// docs/ESP32_S3_TOUCH_28B.md); both agree byte for byte.
#include "memlog.h"
#include "board_ws28b.h"
#include "board_guard.h"

#include <math.h>
#include <stdio.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/ledc.h"
#include "driver/spi_master.h"
#include "esp_chip_info.h"
#include "esp_flash.h"
#include "esp_lcd_panel_rgb.h"
#include "esp_psram.h"
#include "esp_rom_sys.h"
#include "esp_log.h"
#include "esp_sleep.h"
#include "driver/usb_serial_jtag.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace ws28b {

static const char* TAG = "ws28b";

// ---- pins -----------------------------------------------------------------------------------
static const gpio_num_t PIN_I2C_SDA = GPIO_NUM_15, PIN_I2C_SCL = GPIO_NUM_7;
static const gpio_num_t PIN_LCD_SDA = GPIO_NUM_1, PIN_LCD_SCL = GPIO_NUM_2;   // ST7701 set-up SPI
static const gpio_num_t PIN_BACKLIGHT = GPIO_NUM_6;
static const gpio_num_t PIN_TP_INT = GPIO_NUM_16;
static const int PIN_HSYNC = 38, PIN_VSYNC = 39, PIN_DE = 40, PIN_PCLK = 41;
// RGB565 data lines in bit order: blue 0-4, green 0-5, red 0-4
static const int PIN_DATA[16] = {5, 45, 48, 47, 21, 14, 13, 12, 11, 10, 9, 46, 3, 8, 18, 17};

// TCA9554 outputs (EXIO1 = bit 0)
static const uint8_t EX_LCD_RST = 1 << 0, EX_TP_RST = 1 << 1, EX_LCD_CS = 1 << 2, EX_SD_CS = 1 << 3,
                     EX_BUZZER = 1 << 7;
static const uint8_t TCA9554_ADDR = 0x20;

// ---- state ----------------------------------------------------------------------------------
static i2c_master_bus_handle_t s_bus;
static i2c_master_dev_handle_t s_tca, s_gt;
static uint8_t s_exio;
static spi_device_handle_t s_spi;
static esp_lcd_panel_handle_t s_panel;
static int s_backlight = 80;
static TouchInfo s_touch;
static bool s_pressed;
static uint16_t s_tx, s_ty;

// ---- I/O expander ---------------------------------------------------------------------------
static esp_err_t tca_write(uint8_t reg, uint8_t value) {
    uint8_t b[2] = {reg, value};
    return i2c_master_transmit(s_tca, b, 2, 100);
}

static void exio(uint8_t mask, bool high) {
    s_exio = high ? (uint8_t)(s_exio | mask) : (uint8_t)(s_exio & ~mask);
    tca_write(1, s_exio);
}

static bool expander_init() {
    i2c_device_config_t dc = {};
    dc.dev_addr_length = I2C_ADDR_BIT_LEN_7;
    dc.device_address = TCA9554_ADDR;
    dc.scl_speed_hz = 400000;
    if (i2c_master_bus_add_device(s_bus, &dc, &s_tca) != ESP_OK) return false;
    // levels first, then directions, so no output glitches: resets and chip selects high, buzzer off
    s_exio = EX_LCD_RST | EX_TP_RST | EX_LCD_CS | EX_SD_CS;
    if (tca_write(1, s_exio) != ESP_OK) return false;
    // 1 = input: EXIO5-7 are interrupt lines of IMU and RTC
    return tca_write(3, (uint8_t)~(EX_LCD_RST | EX_TP_RST | EX_LCD_CS | EX_SD_CS | EX_BUZZER)) == ESP_OK;
}

// ---- ST7701 set-up over 9-bit SPI ------------------------------------------------------------
struct Cmd {
    uint8_t reg;
    uint8_t n;
    uint8_t data[16];
    uint16_t wait_ms;
};

// Register values of this panel (see the file header). Command 2 banks are selected with FF.
static const Cmd ST7701_INIT[] = {
    {0xFF, 5, {0x77, 0x01, 0x00, 0x00, 0x13}, 0},
    {0xEF, 1, {0x08}, 0},
    {0xFF, 5, {0x77, 0x01, 0x00, 0x00, 0x10}, 0},
    {0xC0, 2, {0x4F, 0x00}, 0},
    {0xC1, 2, {0x10, 0x02}, 0},
    {0xC2, 2, {0x07, 0x02}, 0},
    {0xCC, 1, {0x10}, 0},
    {0xB0, 16, {0x00, 0x10, 0x17, 0x0D, 0x11, 0x06, 0x05, 0x08, 0x07, 0x1F, 0x04, 0x11, 0x0E, 0x29, 0x30, 0x1F}, 0},
    {0xB1, 16, {0x00, 0x0D, 0x14, 0x0E, 0x11, 0x06, 0x04, 0x08, 0x08, 0x20, 0x05, 0x13, 0x13, 0x26, 0x30, 0x1F}, 0},
    {0xFF, 5, {0x77, 0x01, 0x00, 0x00, 0x11}, 0},
    {0xB0, 1, {0x65}, 0},
    {0xB1, 1, {0x71}, 0},
    {0xB2, 1, {0x82}, 0},
    {0xB3, 1, {0x80}, 0},
    {0xB5, 1, {0x42}, 0},
    {0xB7, 1, {0x85}, 0},
    {0xB8, 1, {0x20}, 0},
    {0xC0, 1, {0x09}, 0},
    {0xC1, 1, {0x78}, 0},
    {0xC2, 1, {0x78}, 0},
    {0xD0, 1, {0x88}, 0},
    {0xEE, 1, {0x42}, 0},
    {0xE0, 3, {0x00, 0x00, 0x02}, 0},
    {0xE1, 11, {0x04, 0xA0, 0x06, 0xA0, 0x05, 0xA0, 0x07, 0xA0, 0x00, 0x44, 0x44}, 0},
    {0xE2, 12, {0}, 0},
    {0xE3, 4, {0x00, 0x00, 0x22, 0x22}, 0},
    {0xE4, 2, {0x44, 0x44}, 0},
    {0xE5, 16, {0x0C, 0x90, 0xA0, 0xA0, 0x0E, 0x92, 0xA0, 0xA0, 0x08, 0x8C, 0xA0, 0xA0, 0x0A, 0x8E, 0xA0, 0xA0}, 0},
    {0xE6, 4, {0x00, 0x00, 0x22, 0x22}, 0},
    {0xE7, 2, {0x44, 0x44}, 0},
    {0xE8, 16, {0x0D, 0x91, 0xA0, 0xA0, 0x0F, 0x93, 0xA0, 0xA0, 0x09, 0x8D, 0xA0, 0xA0, 0x0B, 0x8F, 0xA0, 0xA0}, 0},
    {0xEB, 7, {0x00, 0x00, 0xE4, 0xE4, 0x44, 0x00, 0x40}, 0},
    {0xED, 16, {0xFF, 0xF5, 0x47, 0x6F, 0x0B, 0xA1, 0xAB, 0xFF, 0xFF, 0xBA, 0x1A, 0xB0, 0xF6, 0x74, 0x5F, 0xFF}, 0},
    {0xEF, 6, {0x08, 0x08, 0x08, 0x40, 0x3F, 0x64}, 0},
    {0xFF, 5, {0x77, 0x01, 0x00, 0x00, 0x00}, 0},
    {0xFF, 5, {0x77, 0x01, 0x00, 0x00, 0x13}, 0},
    {0xE6, 2, {0x16, 0x7C}, 0},
    {0xE8, 2, {0x00, 0x0E}, 0},
    {0xFF, 5, {0x77, 0x01, 0x00, 0x00, 0x00}, 0},
    {0x11, 0, {0}, 200},                      // sleep out
    {0xFF, 5, {0x77, 0x01, 0x00, 0x00, 0x13}, 0},
    {0xE8, 2, {0x00, 0x0C}, 150},
    {0xE8, 2, {0x00, 0x00}, 0},
    {0xFF, 5, {0x77, 0x01, 0x00, 0x00, 0x00}, 0},
    {0x35, 1, {0x00}, 0},                     // tearing effect line on
    {0x29, 0, {0}, 50},                       // display on
};

// One 9-bit word: the command phase carries the D/C bit (0 command, 1 data), the address phase the byte.
static void spi9(bool data, uint8_t byte) {
    spi_transaction_t t = {};
    t.cmd = data ? 1 : 0;
    t.addr = byte;
    spi_device_polling_transmit(s_spi, &t);
}

static bool st7701_init() {
    spi_bus_config_t bc = {};
    bc.mosi_io_num = PIN_LCD_SDA;
    bc.miso_io_num = -1;
    bc.sclk_io_num = PIN_LCD_SCL;
    bc.quadwp_io_num = -1;
    bc.quadhd_io_num = -1;
    bc.max_transfer_sz = 64;
    if (spi_bus_initialize(SPI2_HOST, &bc, SPI_DMA_DISABLED) != ESP_OK) return false;
    spi_device_interface_config_t dc = {};
    dc.command_bits = 1;
    dc.address_bits = 8;
    dc.mode = 0;
    dc.clock_speed_hz = 10 * 1000 * 1000;
    dc.spics_io_num = -1;                       // chip select is on the expander
    dc.queue_size = 1;
    if (spi_bus_add_device(SPI2_HOST, &dc, &s_spi) != ESP_OK) return false;

    exio(EX_LCD_RST, false);
    vTaskDelay(pdMS_TO_TICKS(10));
    exio(EX_LCD_RST, true);
    vTaskDelay(pdMS_TO_TICKS(120));
    exio(EX_LCD_CS, false);
    for (const Cmd& c : ST7701_INIT) {
        spi9(false, c.reg);
        for (int i = 0; i < c.n; i++) spi9(true, c.data[i]);
        if (c.wait_ms) vTaskDelay(pdMS_TO_TICKS(c.wait_ms));
    }
    exio(EX_LCD_CS, true);
    // GPIO 1 and 2 are shared with the TF card: give the bus back
    spi_bus_remove_device(s_spi);
    spi_bus_free(SPI2_HOST);
    return true;
}

// One command without parameters to the ST7701 (sleep in/out, display on/off). The set-up bus is shared
// with the TF card, so it is taken only for this.
static void st7701_cmd(uint8_t reg) {
    spi_bus_config_t bc = {};
    bc.mosi_io_num = PIN_LCD_SDA;
    bc.miso_io_num = -1;
    bc.sclk_io_num = PIN_LCD_SCL;
    bc.quadwp_io_num = -1;
    bc.quadhd_io_num = -1;
    bc.max_transfer_sz = 64;
    if (spi_bus_initialize(SPI2_HOST, &bc, SPI_DMA_DISABLED) != ESP_OK) return;
    spi_device_interface_config_t dc = {};
    dc.command_bits = 1;
    dc.address_bits = 8;
    dc.clock_speed_hz = 10 * 1000 * 1000;
    dc.spics_io_num = -1;
    dc.queue_size = 1;
    if (spi_bus_add_device(SPI2_HOST, &dc, &s_spi) == ESP_OK) {
        exio(EX_LCD_CS, false);
        spi9(false, reg);
        exio(EX_LCD_CS, true);
        spi_bus_remove_device(s_spi);
    }
    spi_bus_free(SPI2_HOST);
}

static bool rgb_init() {
    esp_lcd_rgb_panel_config_t pc = {};
    pc.clk_src = LCD_CLK_SRC_DEFAULT;
    pc.timings.pclk_hz = 16 * 1000 * 1000;
    pc.timings.h_res = WIDTH;
    pc.timings.v_res = HEIGHT;
    pc.timings.hsync_pulse_width = 10;
    pc.timings.hsync_back_porch = 70;
    pc.timings.hsync_front_porch = 60;
    pc.timings.vsync_pulse_width = 10;
    pc.timings.vsync_back_porch = 20;
    pc.timings.vsync_front_porch = 20;
    pc.data_width = 16;
    pc.bits_per_pixel = 16;
    pc.num_fbs = 1;
    pc.bounce_buffer_size_px = WIDTH * 20;      // DMA from internal RAM; the frame buffer stays in PSRAM
    pc.hsync_gpio_num = PIN_HSYNC;
    pc.vsync_gpio_num = PIN_VSYNC;
    pc.de_gpio_num = PIN_DE;
    pc.pclk_gpio_num = PIN_PCLK;
    pc.disp_gpio_num = -1;
    for (int i = 0; i < 16; i++) pc.data_gpio_nums[i] = PIN_DATA[i];
    pc.flags.fb_in_psram = 1;
    if (esp_lcd_new_rgb_panel(&pc, &s_panel) != ESP_OK) return false;
    esp_lcd_panel_reset(s_panel);
    return esp_lcd_panel_init(s_panel) == ESP_OK;
}

// ---- backlight ------------------------------------------------------------------------------
static void backlight_init() {
    ledc_timer_config_t tc = {};
    tc.speed_mode = LEDC_LOW_SPEED_MODE;
    tc.duty_resolution = LEDC_TIMER_10_BIT;
    tc.timer_num = LEDC_TIMER_0;
    tc.freq_hz = 20000;
    tc.clk_cfg = LEDC_AUTO_CLK;
    ledc_timer_config(&tc);
    ledc_channel_config_t cc = {};
    cc.gpio_num = PIN_BACKLIGHT;
    cc.speed_mode = LEDC_LOW_SPEED_MODE;
    cc.channel = LEDC_CHANNEL_0;
    cc.timer_sel = LEDC_TIMER_0;
    cc.duty = 0;
    ledc_channel_config(&cc);
}

void backlight(int percent) {
    if (percent < 0) percent = 0;
    if (percent > 100) percent = 100;
    s_backlight = percent;
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, (uint32_t)(percent * 1023 / 100));
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
}

int backlight() { return s_backlight; }

void backlight_saver(int percent) {
    int p = percent < 0 ? s_backlight : (percent > 100 ? 100 : percent);
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, (uint32_t)(p * 1023 / 100));
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
}

void buzzer(bool on) { exio(EX_BUZZER, on); }

// ---- GT911 ----------------------------------------------------------------------------------
static esp_err_t gt_read(uint16_t reg, uint8_t* buf, size_t n) {
    uint8_t r[2] = {(uint8_t)(reg >> 8), (uint8_t)reg};
    return i2c_master_transmit_receive(s_gt, r, 2, buf, n, 50);
}

static esp_err_t gt_write8(uint16_t reg, uint8_t v) {
    uint8_t b[3] = {(uint8_t)(reg >> 8), (uint8_t)reg, v};
    return i2c_master_transmit(s_gt, b, 3, 50);
}

static bool gt_attach(uint8_t addr) {
    if (s_gt) {
        i2c_master_bus_rm_device(s_gt);
        s_gt = nullptr;
    }
    if (i2c_master_probe(s_bus, addr, 50) != ESP_OK) return false;
    i2c_device_config_t dc = {};
    dc.dev_addr_length = I2C_ADDR_BIT_LEN_7;
    dc.device_address = addr;
    dc.scl_speed_hz = 400000;
    return i2c_master_bus_add_device(s_bus, &dc, &s_gt) == ESP_OK;
}

static void touch_init() {
    memset(&s_touch, 0, sizeof(s_touch));
    // Goodix reset for address 0x5D: INT low while reset rises, INT kept low 50 ms more, then released
    // as input (the controller drives it from then on). Same order as the ESPHome set-up for this board.
    gpio_config_t io = {};
    io.pin_bit_mask = 1ULL << PIN_TP_INT;
    io.mode = GPIO_MODE_OUTPUT;
    gpio_config(&io);
    gpio_set_level(PIN_TP_INT, 0);
    exio(EX_TP_RST, false);
    vTaskDelay(pdMS_TO_TICKS(10));
    exio(EX_TP_RST, true);
    vTaskDelay(pdMS_TO_TICKS(50));
    io.mode = GPIO_MODE_INPUT;
    gpio_config(&io);
    vTaskDelay(pdMS_TO_TICKS(100));
    static const uint8_t ADDRS[] = {0x5D, 0x14};
    for (uint8_t addr : ADDRS) {
        if (!gt_attach(addr)) {
            ESP_LOGI(TAG, "GT911 probe 0x%02X: no answer", addr);
            continue;
        }
        uint8_t id[4] = {0};
        esp_err_t e1 = gt_read(0x8140, id, 4);
        if (e1 != ESP_OK) {
            ESP_LOGW(TAG, "GT911 0x%02X: product id read failed: %s", addr, esp_err_to_name(e1));
            continue;
        }
        esp_err_t e2 = gt_read(0x8047, s_touch.config, 8);
        s_touch.found = true;
        s_touch.address = addr;
        memcpy(s_touch.product, id, 4);
        s_touch.product[4] = 0;
        s_touch.x_max = (uint16_t)(s_touch.config[1] | s_touch.config[2] << 8);
        s_touch.y_max = (uint16_t)(s_touch.config[3] | s_touch.config[4] << 8);
        s_touch.swapped = s_touch.x_max > s_touch.y_max;
        ESP_LOGI(TAG, "GT%s at 0x%02X, config read %s: %02X %02X %02X %02X %02X %02X %02X %02X -> %u x %u%s",
                 s_touch.product, addr, esp_err_to_name(e2), s_touch.config[0], s_touch.config[1],
                 s_touch.config[2], s_touch.config[3], s_touch.config[4], s_touch.config[5], s_touch.config[6],
                 s_touch.config[7], s_touch.x_max, s_touch.y_max, s_touch.swapped ? ", swapped to portrait" : "");
        return;
    }
    ESP_LOGW(TAG, "no GT911 found on 0x5D or 0x14: touch disabled");
}

static TouchPoint s_pts[2];
static int s_npts;

int touch_points(TouchPoint* out, int max) {
    int n = s_npts < max ? s_npts : max;
    for (int i = 0; i < n; i++) out[i] = s_pts[i];
    return n;
}

bool touch_read(uint16_t* x, uint16_t* y) {
    if (!s_touch.found) return false;
    uint8_t st = 0;
    s_touch.reads++;
    esp_err_t e = gt_read(0x814E, &st, 1);
    if (e != ESP_OK) {
        if (s_touch.errors++ < 5) ESP_LOGW(TAG, "GT911 status read failed: %s", esp_err_to_name(e));
    } else {
        if (st != s_touch.last_status && s_touch.ready < 20) ESP_LOGI(TAG, "GT911 status 0x%02X", st);
        s_touch.last_status = st;
    }
    if (e == ESP_OK && (st & 0x80)) {
        s_touch.ready++;
        int n = st & 0x0F;
        bool was = s_pressed;
        s_pressed = false;
        s_npts = 0;
        if (n > 0) {
            // up to five points of 8 bytes each from 0x814F; the first two are used (pinch)
            int m = n > 2 ? 2 : n;
            uint8_t p[16];
            esp_err_t e2 = gt_read(0x814F, p, (size_t)(8 * m));
            if (e2 == ESP_OK) {
                for (int i = 0; i < m; i++) {
                    uint16_t rx = (uint16_t)(p[8 * i + 1] | p[8 * i + 2] << 8), ry = (uint16_t)(p[8 * i + 3] | p[8 * i + 4] << 8);
                    if (s_touch.swapped) {
                        uint16_t t = rx;
                        rx = ry;
                        ry = t;
                    }
                    s_pts[i].x = (int16_t)(rx < WIDTH ? rx : WIDTH - 1);
                    s_pts[i].y = (int16_t)(ry < HEIGHT ? ry : HEIGHT - 1);
                }
                s_npts = m;
                s_tx = (uint16_t)s_pts[0].x;
                s_ty = (uint16_t)s_pts[0].y;
                s_pressed = true;
                s_touch.points++;
                s_touch.last_x = (uint16_t)s_pts[0].x;
                s_touch.last_y = (uint16_t)s_pts[0].y;
                if (m > 1) s_touch.multi++;
                if (!was) ESP_LOGI(TAG, "touch down x %u y %u", s_tx, s_ty);
            } else if (s_touch.errors++ < 5) {
                ESP_LOGW(TAG, "GT911 point read failed: %s", esp_err_to_name(e2));
            }
        }
        if (was && !s_pressed) ESP_LOGI(TAG, "touch up");
        gt_write8(0x814E, 0);                  // buffer read, let the controller fill it again
    }
    *x = s_tx;
    *y = s_ty;
    return s_pressed;
}

const TouchInfo& touch_info() { return s_touch; }

// ---- motion sensor QMI8658 ------------------------------------------------------------------
// 6-axis sensor on the shared I2C bus; only the accelerometer is used: which way is down (screen
// rotation) and whether the board is moved (wake-up). Low-power mode at about 21 Hz, +-4 g.
static const uint8_t QMI_WHO = 0x00, QMI_CTRL1 = 0x02, QMI_CTRL2 = 0x03, QMI_CTRL7 = 0x08, QMI_AX_L = 0x35,
                     QMI_RESET = 0x60;
static i2c_master_dev_handle_t s_imu;
static ImuInfo s_imu_info;

static esp_err_t imu_reg(uint8_t reg, uint8_t* buf, size_t n) {
    return i2c_master_transmit_receive(s_imu, &reg, 1, buf, n, 50);
}
static esp_err_t imu_set(uint8_t reg, uint8_t v) {
    uint8_t b[2] = {reg, v};
    return i2c_master_transmit(s_imu, b, 2, 50);
}

static void imu_init() {
    memset(&s_imu_info, 0, sizeof(s_imu_info));
    static const uint8_t ADDRS[] = {0x6B, 0x6A};
    for (uint8_t addr : ADDRS) {
        if (i2c_master_probe(s_bus, addr, 50) != ESP_OK) continue;
        i2c_device_config_t dc = {};
        dc.dev_addr_length = I2C_ADDR_BIT_LEN_7;
        dc.device_address = addr;
        dc.scl_speed_hz = 400000;
        if (i2c_master_bus_add_device(s_bus, &dc, &s_imu) != ESP_OK) continue;
        uint8_t who = 0;
        if (imu_reg(QMI_WHO, &who, 1) != ESP_OK || who != 0x05) {
            ESP_LOGW(TAG, "0x%02X answers, but WHO_AM_I is 0x%02X, not a QMI8658", addr, who);
            i2c_master_bus_rm_device(s_imu);
            s_imu = nullptr;
            continue;
        }
        imu_set(QMI_RESET, 0xB0);
        vTaskDelay(pdMS_TO_TICKS(20));
        imu_set(QMI_CTRL1, 0x40);               // register address auto-increment, little endian
        imu_set(QMI_CTRL2, 0x1D);               // accelerometer +-4 g, low power about 21 Hz
        imu_set(QMI_CTRL7, 0x01);               // accelerometer on, gyroscope off
        s_imu_info.found = true;
        s_imu_info.address = addr;
        ESP_LOGI(TAG, "QMI8658 at 0x%02X", addr);
        return;
    }
    ESP_LOGW(TAG, "no QMI8658 found on 0x6B or 0x6A: no rotation, no wake-up by motion");
}

bool imu_read(float* x, float* y, float* z) {
    if (!s_imu_info.found) return false;
    uint8_t b[6];
    s_imu_info.reads++;
    if (imu_reg(QMI_AX_L, b, 6) != ESP_OK) {
        s_imu_info.errors++;
        return false;
    }
    const float g = 1.0f / 8192.0f;             // +-4 g full scale
    *x = (int16_t)(b[0] | b[1] << 8) * g;
    *y = (int16_t)(b[2] | b[3] << 8) * g;
    *z = (int16_t)(b[4] | b[5] << 8) * g;
    s_imu_info.x = *x;
    s_imu_info.y = *y;
    s_imu_info.z = *z;
    return true;
}

const ImuInfo& imu_info() { return s_imu_info; }

// ---- start-up -------------------------------------------------------------------------------
// ---- display off and light sleep -----------------------------------------------------------
// On a computer (USB with data) the board does not go into light sleep: the ESP32-S3 cannot keep its USB
// Serial/JTAG port alive in light sleep - ESP-IDF switches its pads off, the computer loses the board, and the
// web flasher finds no port to reset. So with a computer at the other end of the cable the board only dozes:
// picture and backlight off, the same looks for a finger and for motion, but the CPU stays awake and the port
// stays there. On a charger or power bank (no USB frames from a host) it sleeps as before.
// The panel has no frame memory: the ESP32-S3 streams the picture ~40 times a second, so light sleep is
// possible only with the picture off. Wake-up: the GT911's interrupt line; and a look every 250 ms - for
// a finger, in case the line does not wake the chip, and at the motion sensor, so that picking the
// board up wakes it (its trigger mode comes from the controller's
// configuration, byte 0x804D: 0 rising edge, 1 falling edge, 2 low level, 3 high level).
static SleepInfo s_sleep;

const SleepInfo& sleep_info() { return s_sleep; }

void sleep_until_touch() {
    int64_t t0 = esp_timer_get_time();
    memlog::rest();                             // at rest: compare with the last rest (a leak grows from one to the next)
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, 0);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
    st7701_cmd(0x28);                           // display off
    st7701_cmd(0x10);                           // sleep in
    vTaskDelay(pdMS_TO_TICKS(10));
    int trig = s_touch.config[6] & 3;
    bool high = trig == 0 || trig == 3;
    gpio_wakeup_enable(PIN_TP_INT, high ? GPIO_INTR_HIGH_LEVEL : GPIO_INTR_LOW_LEVEL);
    esp_sleep_enable_gpio_wakeup();
    esp_sleep_enable_timer_wakeup(250 * 1000);
    s_sleep.count++;
    ESP_LOGI(TAG, "display off, light sleep (touch line wakes on %s level)", high ? "high" : "low");
    vTaskDelay(pdMS_TO_TICKS(20));              // let the log line leave
    uint16_t x, y;
    float rx = 0, ry = 0, rz = 0, ax, ay, az;  // how the board lay when it fell asleep
    bool imu = imu_read(&rx, &ry, &rz);
    s_sleep.by_motion = false;
    bool doze = usb_serial_jtag_is_connected();   // a computer on the cable: stay reachable for the flasher
    if (doze) {
        s_sleep.dozes++;
        ESP_LOGI(TAG, "computer on USB: no light sleep, the port stays open");
    }
    for (;;) {
        esp_sleep_wakeup_cause_t c;
        if (doze) {
            vTaskDelay(pdMS_TO_TICKS(250));
            c = ESP_SLEEP_WAKEUP_TIMER;
        } else {
            esp_light_sleep_start();
            c = esp_sleep_get_wakeup_cause();
        }
        bool touched = touch_read(&x, &y);
        if (c == ESP_SLEEP_WAKEUP_GPIO) s_sleep.line_wakes++;
        else s_sleep.timer_looks++;
        if (touched) {
            if (c == ESP_SLEEP_WAKEUP_GPIO) s_sleep.woken_by_line++;
            else s_sleep.woken_by_look++;
            break;
        }
        // picked up or moved: any axis changed by more than MOTION_G since falling asleep
        if (imu && imu_read(&ax, &ay, &az) &&
            (fabsf(ax - rx) > MOTION_G || fabsf(ay - ry) > MOTION_G || fabsf(az - rz) > MOTION_G)) {
            s_sleep.woken_by_motion++;
            s_sleep.by_motion = true;
            break;
        }
        vTaskDelay(1);                          // let the idle tasks run, for the watchdog
    }
    gpio_wakeup_disable(PIN_TP_INT);
    esp_sleep_disable_wakeup_source(ESP_SLEEP_WAKEUP_GPIO);
    esp_sleep_disable_wakeup_source(ESP_SLEEP_WAKEUP_TIMER);
    st7701_cmd(0x11);                           // sleep out
    vTaskDelay(pdMS_TO_TICKS(120));
    st7701_cmd(0x29);                           // display on
    esp_lcd_rgb_panel_restart(s_panel);         // start the picture stream anew, in step with the panel
    backlight(s_backlight);
    s_sleep.last_ms = (uint32_t)((esp_timer_get_time() - t0) / 1000);
    ESP_LOGI(TAG, "awake after %lu ms; touch line wakes %lu, looks %lu", (unsigned long)s_sleep.last_ms,
             (unsigned long)s_sleep.line_wakes, (unsigned long)s_sleep.timer_looks);
}

// ---- board check (see board_guard.h) --------------------------------------------------------
static int level_pulled_down(gpio_num_t pin) {
    gpio_config_t io = {};
    io.pin_bit_mask = 1ULL << pin;
    io.mode = GPIO_MODE_INPUT;
    io.pull_down_en = GPIO_PULLDOWN_ENABLE;
    io.pull_up_en = GPIO_PULLUP_DISABLE;
    gpio_config(&io);
    esp_rom_delay_us(2000);                     // a floating line settles low through about 45 kOhm
    return gpio_get_level(pin);
}

static void pins_idle(const gpio_num_t* pins, int n) {
    for (int i = 0; i < n; i++) {
        gpio_config_t io = {};
        io.pin_bit_mask = 1ULL << pins[i];
        io.mode = GPIO_MODE_INPUT;              // no pull either way: the board's own resistors decide
        gpio_config(&io);
    }
}

static guard::Probe s_probe;
static guard::Verdict s_verdict = guard::NOT_S3;

static bool check_board() {
    guard::Probe& p = s_probe;
    esp_chip_info_t ci;
    esp_chip_info(&ci);
    p.s3 = ci.model == CHIP_ESP32S3;
    uint32_t fl = 0;
    if (esp_flash_get_size(NULL, &fl) == ESP_OK) p.flash_mb = fl >> 20;
    p.psram_mb = (uint32_t)(esp_psram_get_size() >> 20);
    p.pd15 = level_pulled_down(PIN_I2C_SDA);
    p.pd7 = level_pulled_down(PIN_I2C_SCL);
    p.pd8 = level_pulled_down(GPIO_NUM_8);
    p.pd9 = level_pulled_down(GPIO_NUM_9);
    static const gpio_num_t ALL[] = {PIN_I2C_SDA, PIN_I2C_SCL, GPIO_NUM_8, GPIO_NUM_9};
    pins_idle(ALL, 4);
    s_verdict = guard::passive(p);
    if (s_verdict == guard::OK) {
        i2c_master_bus_config_t bc = {};
        bc.i2c_port = I2C_NUM_0;
        bc.sda_io_num = PIN_I2C_SDA;
        bc.scl_io_num = PIN_I2C_SCL;
        bc.clk_source = I2C_CLK_SRC_DEFAULT;
        bc.glitch_ignore_cnt = 7;
        bc.flags.enable_internal_pullup = 1;    // the external pull-ups were measured above; the internal
                                                // ones only keep the driver from warning about them
        if (i2c_new_master_bus(&bc, &s_bus) == ESP_OK) {
            p.scanned = true;
            for (uint8_t a = 0x08; a <= 0x77 && p.nfound < (int)sizeof(p.found); a++)
                if (i2c_master_probe(s_bus, a, 20) == ESP_OK) p.found[p.nfound++] = a;   // address only
            static const uint8_t IMU[] = {0x6B, 0x6A};
            for (uint8_t a : IMU) {
                if (!guard::answered(p, a)) continue;
                i2c_device_config_t dc = {};
                dc.dev_addr_length = I2C_ADDR_BIT_LEN_7;
                dc.device_address = a;
                dc.scl_speed_hz = 100000;
                i2c_master_dev_handle_t d;
                if (i2c_master_bus_add_device(s_bus, &dc, &d) != ESP_OK) continue;
                uint8_t reg = 0x00, who = 0;    // WHO_AM_I, read only
                if (i2c_master_transmit_receive(d, &reg, 1, &who, 1, 50) == ESP_OK) (a == 0x6B ? p.who6b : p.who6a) = who;
                i2c_master_bus_rm_device(d);
            }
        }
        s_verdict = guard::decide(p);
    }
    // the evidence, one line per step, then the verdict
    ESP_LOGI(TAG, "board check 1 chip:    %s, flash %lu MB, PSRAM %lu MB%s", p.s3 ? "ESP32-S3" : "not an ESP32-S3",
             (unsigned long)p.flash_mb, (unsigned long)p.psram_mb,
             (p.s3 && p.flash_mb >= 16 && p.psram_mb >= 8) ? " - fits" : " - does not fit");
    ESP_LOGI(TAG, "board check 2 pins:    GPIO 15/7 %s, GPIO 8/9 %s",
             (p.pd15 && p.pd7) ? "pulled up (I2C bus)" : "not pulled up (no I2C bus here)",
             (p.pd8 && p.pd9) ? "pulled up (an I2C bus where the 2.8B has RGB data)" : "free (RGB data)");
    if (p.scanned) {
        char list[24 * 40] = "";
        for (int i = 0; i < p.nfound; i++) {
            uint8_t a = p.found[i];
            snprintf(list + strlen(list), sizeof(list) - strlen(list), "%s0x%02X %s", i ? ", " : "", a, guard::part(a));
            if ((a == 0x6B && p.who6b >= 0) || (a == 0x6A && p.who6a >= 0))
                snprintf(list + strlen(list), sizeof(list) - strlen(list), " (WHO_AM_I 0x%02X)", a == 0x6B ? p.who6b : p.who6a);
        }
        ESP_LOGI(TAG, "board check 3 I2C:     %s", p.nfound ? list : "no answer");
    } else {
        ESP_LOGI(TAG, "board check 3 I2C:     not scanned - step 2 rules it out");
    }
    if (s_verdict == guard::OK) {
        ESP_LOGI(TAG, "board check:           fingerprint %s - recognised%s", guard::text(s_verdict),
                 guard::has_touch(p) ? "" : ", but WITHOUT touch controller: display only");
        return true;
    }
    if (s_bus) {
        i2c_del_master_bus(s_bus);
        s_bus = nullptr;
    }
    pins_idle(ALL, 4);
    ESP_LOGE(TAG, "board check:           NOT recognised - %s. This firmware is for the Waveshare "
             "ESP32-S3-Touch-LCD-2.8B; it drives no pin here, all four stay inputs", guard::text(s_verdict));
    // the way out if a real 2.8B is refused: press BOOT (GPIO 0) within five seconds - after the reset,
    // not during it, which would start the download mode
    gpio_config_t io = {};
    io.pin_bit_mask = 1ULL << GPIO_NUM_0;
    io.mode = GPIO_MODE_INPUT;
    io.pull_up_en = GPIO_PULLUP_ENABLE;
    gpio_config(&io);
    ESP_LOGW(TAG, "board check:           if this IS a 2.8B, press BOOT within 5 s to start anyway, "
             "and please report the lines above");
    for (int i = 0; i < 50; i++) {
        if (!gpio_get_level(GPIO_NUM_0)) {
            ESP_LOGW(TAG, "board check overruled with BOOT: starting as 2.8B");
            return true;
        }
        vTaskDelay(pdMS_TO_TICKS(100));
    }
    return false;
}

bool board_checked() { return s_verdict == guard::OK; }

bool init() {
    if (!check_board()) return false;
    if (s_bus) {
        i2c_del_master_bus(s_bus);              // the scan bus: the board's own set-up follows
        s_bus = nullptr;
    }
    i2c_master_bus_config_t bc = {};
    bc.i2c_port = I2C_NUM_0;
    bc.sda_io_num = PIN_I2C_SDA;
    bc.scl_io_num = PIN_I2C_SCL;
    bc.clk_source = I2C_CLK_SRC_DEFAULT;
    bc.glitch_ignore_cnt = 7;
    bc.flags.enable_internal_pullup = 1;
    if (i2c_new_master_bus(&bc, &s_bus) != ESP_OK) {
        ESP_LOGE(TAG, "I2C bus failed");
        return false;
    }
    if (!expander_init()) {
        ESP_LOGE(TAG, "TCA9554 expander not answering at 0x%02X", TCA9554_ADDR);
        return false;
    }
    backlight_init();
    if (!st7701_init()) {
        ESP_LOGE(TAG, "ST7701 set-up failed");
        return false;
    }
    if (!rgb_init()) {
        ESP_LOGE(TAG, "RGB panel failed (PSRAM?)");
        return false;
    }
    touch_init();
    imu_init();
    return true;
}

esp_lcd_panel_handle_t panel() { return s_panel; }

}  // namespace ws28b
