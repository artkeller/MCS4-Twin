# Board detection - which touch board is this?

Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC

(C) 2026 Thomas Walloschke, secon trust consult

The touch firmware is built for the Waveshare ESP32-S3-Touch-LCD-2.8B. An image for an ESP32-S3 can be flashed onto any ESP32-S3 board, and with enough flash it starts there too. On some boards of the same family that is not harmless, so the firmware first finds out where it runs. Later one image is meant to serve all touch boards; the check below is its first part and protects the current firmware already.

## Why it matters

Derived from Waveshare's pin tables, not tried on hardware:

- **4.3B and 5":** the RGB output of the 2.8B firmware clocks GPIO 8 and 9. On these boards they are SDA and SCL of a CH422G expander, whose outputs DO0/DO1 switch real loads (open drain, 5-36 V, up to 450 mA). Random bit patterns can form valid write commands. GPIO 15, the I2C data line of the 2.8B, is CAN TX there.
- **7B:** GPIO 15 is the UART input driven by the RS485 transceiver; an open-drain I2C line would work against it.
- The other way round (a later 4.3B firmware on the 2.8B) I2C on GPIO 8/9 meets two RGB data lines: little risk.

## What the firmware does at start (since release 54 of P1V3)

`esp32/idf/mcs4_touch_28b/main/board_guard.h` holds the decision, `board_ws28b.cpp` the measurements. Nothing is driven until the evidence allows it:

1. **Chip** - ESP32-S3, at least 16 MB flash and 8 MB PSRAM. Only a coarse filter.
2. **Passive** - GPIO 15/7 and 8/9 as inputs with the internal pull-down (about 45 kOhm). External I2C pull-ups keep a line high. The 2.8B has its I2C bus on 15/7 (high) and RGB data on 8/9 (no pull-up, low). If 15/7 are not pulled up, or 8/9 are, the firmware stops here - **without a single clock on any of these pins.**
3. **Scan** - on 15/7 only, 100 kHz, addresses only, no data. Then identity registers, read only: a QMI8658 must report WHO_AM_I `0x05` at `0x6B` or `0x6A`, and the TCA9554 must answer at `0x20`.
4. **Then** the expander, the panel and the backlight are switched on, as before.

**On the 2.8B, measured on 20 December 2026** (first start of P1V3R52; the log reads like this since release 54 of P1V3):

```
board check 1 chip:    ESP32-S3, flash 16 MB, PSRAM 8 MB - fits
board check 2 pins:    GPIO 15/7 pulled up (I2C bus), GPIO 8/9 free (RGB data)
board check 3 I2C:     0x20 TCA9554 expander, 0x51 PCF85063 clock, 0x5D GT911 touch, 0x6B QMI8658 motion sensor (WHO_AM_I 0x05)
board check:           fingerprint Waveshare ESP32-S3-Touch-LCD-2.8B (or its twin 2.8C) - recognised
```

With that, the assumptions of step 2 are measured on this board: external pull-ups on GPIO 15/7, none on 8/9; and the four addresses of the table below are the ones the board shows.

**Without touch.** The GT911 is not part of the fingerprint. If it does not answer (a loose flat cable, a broken controller, or a variant without touch), the board is still recognised, the verdict line ends with *but WITHOUT touch controller: display only*, and the screen shows a notice that names the cause and where to look. The calculators then cannot be operated; nothing else changes.

If the board is not recognised, the firmware logs one line with everything it measured and one with the reason, returns all four pins to plain inputs and does nothing else. **If a real 2.8B is refused** (the passive step rests on pull-ups that are taken from the documentation, not yet measured on every board): press BOOT within five seconds after the start - after the reset, not during it, which would start the download mode - and the firmware starts anyway. Please send the lines starting with `board check`; they say which assumption did not hold.

The 2.8C is the same board with another panel and passes the check; at worst it shows a wrong picture, it takes no harm. The PC test `tests/board_guard/test_guard.cpp` (run by `tests/test_board_guard.py` in both build scripts) checks the decision for ten cases, among them the 4.3B, the 7B and a bare module.

## The boards of the family

Sources: docs.waveshare.com and waveshare.com/wiki of each board, read 20 December 2026. **Not yet checked against the schematics nor on real hardware**, except the 2.8B, where our own driver uses these addresses.

| | 2.8B (here) | 2.8C | 4.3B (coming) | 5" (800 × 480) | 7B |
|---|---|---|---|---|---|
| Resolution | 480 × 640 | 480 × 480 | 800 × 480 | 800 × 480 | 1024 × 600 |
| I2C SDA / SCL | GPIO 15 / 7 | GPIO 15 / 7 | GPIO 8 / 9 | GPIO 8 / 9 | GPIO 8 / 9 |
| Port expander | TCA9554 | TCA9554 | CH422G | CH422G | not named (address 0x24) |
| Touch | GT911, INT GPIO 16, RST EXIO2 | as 2.8B | GT911, INT GPIO 4, RST EXIO1 | GT911 (0x5D), INT GPIO 4, RST EXIO1 | GT911, INT GPIO 4, RST EXIO1 |
| Other I2C parts | QMI8658, PCF85063 | QMI8658, PCF85063 | PCF85063 | PCF85063 | none named |
| Critical on the expander | LCD reset, LCD CS, buzzer | as 2.8B | DO0/DO1 (open drain 5-36 V, 450 mA), backlight | as 4.3B, plus EXIO3 = LCD reset | backlight, LCD supply, USB/CAN switch |

Findings:

- **2.8B and 2.8C are electrical twins**: same pins, same parts, same expander lines; only the panel differs. An I2C scan cannot tell them apart.
- **4.3B and 5" are wired alike**, both 800 × 480. The only difference in the documents: the 5" names EXIO3 as LCD reset, the 4.3B names no LCD reset. To be settled at the schematic.
- **5B (1024 × 600)** could not be fetched. If it is wired like the 5", it has the same fingerprint at another resolution.
- **7B can be told apart**: a scan shows only 0x24 and 0x5D instead of the many CH422G addresses.

Expected addresses (from the data sheets, to be checked against a real scan): 2.8B/2.8C on 15/7 - 0x20 TCA9554, 0x51 PCF85063, 0x6B or 0x6A QMI8658, 0x5D or 0x14 GT911 (the address depends on the INT level at reset). 4.3B/5" on 8/9 - according to Waveshare's table 0x20-0x27, 0x30-0x3F, 0x5D; whether the RTC (0x51) shows is open. 7B on 8/9 - 0x24, 0x5D.

**Telling twins apart** - two ways, both open: read the panel ID over the ST7701's 3-wire interface (its data line shares GPIO 1 with the SD card according to the wiki), or write a board ID into NVS when flashing and let the scan confirm it.

## Decisions for what comes next

Made by the project owner on 20 December 2026:

- **Recognition at run time.** The goal is the statement "these boards are recognised at run time", based on fingerprints selected beforehand, with a status per board: recognised exactly, or only as a family.
- **Source of the descriptions.** Existing board descriptions are used, above all the YAML files of Espressif's ESP Board Manager. Its Waveshare package holds only the ESP32-S3-Touch-LCD-7 of these boards so far; the missing ones are described in the same format. All board databases found describe a board at build time; none recognises it at run time.
- **Fingerprints built into the image** for now. A data package that can be extended later must be protected against tampering: signed, version only rising (kept in NVS, not in eFuses), the built-in list as fallback when a check fails, data and read tests only, no write commands. The operator decides which keys to trust and can add his own.
- **eFuses belong to the operator - we are not a manufacturer.** Neither the firmware nor the web flasher nor a build script burns eFuses. Everything runs without Secure Boot; whoever wants it switches it on and signs with his own key.
- **Responsibility.** Installing and running the .bin is at the user's own risk; or build it from the source. Stated in the README and on the flasher page, in addition to the licence (Apache License 2.0, sections 7 and 8). We are not responsible for manipulated images.
- **Reference build, if it is ever needed.** `build_esp.sh` and `build_esp.cmd` install ESP-IDF at a fixed version themselves, use the same sources and versions as the release - as a reproducible build with the same checksum where possible - plus checksum and SBOM per release. Planned, not built yet.

## Next steps

1. Done: the check ran on the 2.8B (above).
2. A small scan firmware that only reads and prints, first on the 2.8B, then on the 4.3B when it arrives.
3. Fingerprints for the 4.3B family; landscape layout for 800 × 480.

## Sources

- <https://docs.waveshare.com/ESP32-S3-Touch-LCD-2.8B>, <https://waveshare.com/wiki/ESP32-S3-LCD-2.8B>, <https://waveshare.com/wiki/ESP32-S3-LCD-2.8C>
- <https://docs.waveshare.com/ESP32-S3-Touch-LCD-4.3B>, <https://waveshare.com/wiki/ESP32-S3-Touch-LCD-4.3B>
- <https://docs.waveshare.com/ESP32-S3-Touch-LCD-5>
- <https://docs.waveshare.com/ESP32-S3-Touch-LCD-7B>, <https://www.waveshare.com/wiki/ESP32-S3-Touch-LCD-7B>
- <https://docs.espressif.com/projects/esp-adf/en/latest/basic-components/hardware-support/esp-board-manager.html>
- <https://components.espressif.com/components/waveshare/waveshare_boards>

Waveshare, Espressif and ESP32 are trademarks of their owners; this project is not affiliated with them.
