# Touch version on the ESP32-S3-Touch-LCD-2.8B

MCS4-Twin · P1V3R70 · Magic `MCS4TWIN-P1V3R70-20261220` · (C) 2026 Thomas Walloschke, secon trust consult

The calculators of the twin – CALC8, CALC8S, CALC7, the scientific RPN calculator CALC7-10E with its four ROMs (CALC7-10SC among them) and the Busicom 141-PF of 1971 – on a 480 × 640 touch screen, at the original 740 kHz, with the same emulator core, the same ROM images and the same key timing as the twin in the browser and the serial ESP sketches.

| Start | CALC8 | CALC7 | CALC7-10E | Board test |
|---|---|---|---|---|
| ![Start screen: the 4004 and the four who made it](images/touch_splash.png) | ![CALC8: 12*34= gives 408 on the hex dot-matrix displays](images/touch_calc8.png) | ![CALC7: 2-5= gives -3. on the seven-segment digits](images/touch_calc7.png) | ![CALC7-10E: the square root of 2 on fourteen seven-segment digits, 31 keys and the rounding switch](images/touch_calc10e.png) | ![Board tab: colour bars, touch test, sound, matrix, backlight](images/touch_board.png) |

The pictures come from the PC test of the interface (below): real LVGL, real emulator, simulated finger taps. On the board the colours of the LCD may look slightly different.

## The board

Waveshare ESP32-S3-Touch-LCD-2.8B (SKU 30103): ESP32-S3R8 with 8 MB octal PSRAM and 16 MB flash, 2.8-inch IPS display 480 × 640 with an ST7701 controller on a 16-bit RGB interface, GT911 capacitive touch, a TCA9554 I/O expander, IMU, RTC, TF card, buzzer. The board without touch (ESP32-S3-LCD-2.8B) should run it too, as a display without keys (not tried).

| Function | Connection |
|---|---|
| RGB data, blue 0-4 | GPIO 5, 45, 48, 47, 21 |
| RGB data, green 0-5 | GPIO 14, 13, 12, 11, 10, 9 |
| RGB data, red 0-4 | GPIO 46, 3, 8, 18, 17 |
| HSYNC, VSYNC, DE, PCLK | GPIO 38, 39, 40, 41 |
| ST7701 set-up (9-bit SPI) | data GPIO 1, clock GPIO 2, chip select EXIO3, reset EXIO1 |
| I2C (expander 0x20, GT911 0x5D, IMU, RTC) | SDA GPIO 15, SCL GPIO 7 |
| Touch interrupt, touch reset | GPIO 16, EXIO2 |
| Backlight (PWM, 20 kHz) | GPIO 6 |
| Buzzer | EXIO8, off at low |

**Where the panel data come from.** The ST7701 must be set up with register values that belong to the particular glass; they are not in the controller's data sheet. Waveshare publishes them only inside its demo package. The values used here were taken from two independent open projects that run this board – a Macintosh Plus emulator (github.com/epatel/esp32_mac) and an ESPHome configuration (github.com/bundoon/Waveshare-ESP32-S3Touch-LCD-2.8B-Display-Working-with-ESPHome) – and compared by a script: the register sequences agree byte for byte. Neither project states a licence, so no code was taken from them; the driver in `esp32/idf/mcs4_touch_28b/main/board_ws28b.cpp` is written anew and uses only the register values and the timing (16 MHz pixel clock, the porches of the ESPHome configuration).

## 0. The quick way: flash from the browser

On a desktop with Chrome or Edge, open the [project page](https://artkeller.github.io/MCS4-Twin/demo.html#flash) (or `/demo.html#flash` on your own twin), plug the board in with a USB-C cable that carries data, click **Flash from the browser** and choose its port. The browser writes the image of this release over Web Serial (ESP Web Tools, from the ESPHome project). A board connected to the computer never falls into light sleep (see section 3), so it can be flashed whenever it is plugged in; a board flashed with a release older than release 30 of P1V3 must be woken by a touch first. Afterwards **Logs & Console** shows the board starting up:

![Boot log of the ESP32-S3 in the browser after flashing](images/flash_console.png)

First the ROM and the ESP-IDF boot loader with the partition table, then the twin's own lines: `MCS4-Twin touch, MCS4TWIN-P1V3R70-…`, the copyright and `Busicom 141-PF of 1971, engine 4004 | VM`. With “Erase device” ticked the browser flasher erases the whole flash; that is needed only when everything else must go, such as the first install over the factory firmware. For an update of MCS4-Twin leave it off: the firmware keeps no data in flash, and the image of this release is written from address 0 anyway. The browser flasher keeps no backup - if you want the factory firmware back one day, do step 1 first.

## 1. Back up the factory firmware first

Before anything else is written to the board, read the whole flash once. Linux, with the board on a USB port that carries data (some USB-C cables only carry power):

```sh
python3 -m venv ~/venv-esp
~/venv-esp/bin/pip install esptool
export PATH=~/venv-esp/bin:$PATH
lsusb | grep 303a                       # 303a:1001 Espressif USB JTAG/serial debug unit
F=ESP32-S3-Touch-LCD-2.8B_factory_$(date +%Y%m%d)
esptool --chip esp32s3 -p /dev/ttyACM0 flash-id                      # must report 16MB
esptool --chip esp32s3 -p /dev/ttyACM0 -b 921600 read-flash 0 0x1000000 $F.bin
sha256sum $F.bin > $F.sha256
esptool --chip esp32s3 -p /dev/ttyACM0 verify-flash 0 $F.bin
```

- "Permission denied" on `/dev/ttyACM0`: `sudo usermod -aG dialout $USER`, then either log in again or run the commands within `sg dialout -c '…'`, which leaves running programs alone.
- No `/dev/ttyACM0`: hold BOOT, press RESET, release BOOT – the chip's ROM loader then always presents its USB port.
- Windows: see [Windows](#windows) below.
- Waveshare also publishes the factory image in the repository github.com/waveshareteam/ESP32-S3-Touch-LCD-2.8B (folder `firmware`), a second way back.

## 2. Flash the touch firmware

The release ships one image for address 0 with its SHA-256 (`mcs4_touch_28b_P1V3R70.bin`, `.sha256`). The easiest way is the flash script: it finds the board by itself – the port of the Espressif USB device (vendor ID 303A), whatever number or name it got this time; after the board slept it often gets a new one (COM7 becomes COM9, `/dev/ttyACM0` becomes `ttyACM1`). No other serial device is touched. The script checks the image against its `.sha256` file before writing.

```sh
esp32/idf/flash_touch.sh                      # Linux, macOS: newest image here, next to the script or in ~/Downloads
esp32/idf/flash_touch.sh --backup             # read the whole flash first into a dated file
```

```powershell
.\flash_touch.ps1                              # Windows: newest image here or in Downloads
.\flash_touch.ps1 -Backup
powershell -ExecutionPolicy Bypass -File .\flash_touch.ps1    # if PowerShell refuses to run scripts
```

Both scripts take another image as argument (`-Bin` on Windows) and a fixed port (`--port` / `-Port`). The Linux script adds the user to the port's group (`dialout`) only if needed, with `sudo` once, and then runs esptool within `sg dialout`, so no new login is needed. If the board is asleep, touch the screen first; if no Espressif device appears at all, hold BOOT, press RESET, release BOOT.

By hand, with the port written out:

```sh
sha256sum -c mcs4_touch_28b_P1V3R70.bin.sha256
esptool --chip esp32s3 -p /dev/ttyACM0 -b 921600 write-flash 0x0 mcs4_touch_28b_P1V3R70.bin
```

On Windows there is no `sha256sum`; the PowerShell commands are in [Windows](#windows) below.

The board restarts into CALC8. The serial console of the board's USB port (115200 baud, e.g. `python3 -m serial.tools.miniterm /dev/ttyACM0 115200`) shows the start-up: expander, panel, GT911 with its address and resolution. After that the console is a record of what happens on the board:

```
I (1650) mem: flash: chip 16 MB, app partition 6.0 MB, image 3.1 MB (52 % of the partition)
I (1650) mem: drivers and draw buffers: internal 98 KB free of 281 KB (largest block 64 KB, lowest 96 KB) | DMA-capable 90 KB | PSRAM 3.4 MB free of 5.0 MB (largest block 3.3 MB, lowest 3.4 MB) | RTC 7 KB
I (2100) mem: interface built: internal 95 KB free of 281 KB ...
I (2119) mcs4: start: CALC8 (the default - nothing is stored in flash; changes are logged below)
I (2119) mem: start: task stacks (internal RAM), deepest use so far - main used 5492 of 8192 B, mcs4 used 816 of 6144 B, sound used 772 of 2560 B
I (9790) mcs4: firmware: CALC7-10E | internal 94 KB, PSRAM 3.3 MB
I (14210) mcs4: switch: CALC7-10E 10 DIG
I (18350) mcs4: switch: CALC7-10E firmware CALC7-10E/S (SOROBAN byte code) - restarted
I (22100) mcs4: switch: 141-PF engine VM (Busicom's byte code, no 4004)
I (612400) mem: rest: internal 94 KB free (+0 B since the last rest), PSRAM 3.3 MB free
```

(the numbers are an example). Every firmware change and switch writes a line. **Memory** is meant in the wide sense - internal RAM, the part of it a DMA engine can reach, PSRAM, RTC RAM, the stacks of the three tasks, and the flash - and it is logged only when it means something: LVGL takes and returns a few bytes with every new text on the screen, so a line per change would bury the log. Instead there is a balance after each phase of the start, with every firmware change and at every rest (each time the board goes to sleep or dozes, where a leak shows as a loss from one rest to the next), and a warning (`W`) when the lowest free internal RAM falls by more than 4 KB (PSRAM: 64 KB), when the internal RAM gets tight (under 32 KB free, or no block of 16 KB), or when a stack comes within 512 bytes of its end.

**The task stacks.** Three FreeRTOS tasks run on the board: `main` (start-up, the interface with LVGL, the touch), `mcs4` (the emulated 4004 and the boards) and `sound`. Each has a stack of fixed size, and stacks live in **internal RAM**: the 8 MB PSRAM hold LVGL's objects and the draw buffers, not stacks - ESP-IDF places a task's stack in internal RAM unless it is asked otherwise, and a stack in PSRAM would be slower and must never be touched while the flash is written. The line *task stacks ... deepest use so far* gives for each task how many bytes of its stack were ever used since the start (FreeRTOS's high-water mark, read with `uxTaskGetStackHighWaterMark`): with *mcs4 used 816 of 6144 B* the emulator task has never needed more than 816 bytes. The sizes are set in `main.cpp` with room to spare; the margin is a decision, not a leak. A warning `stack of ... nearly used up` comes when a stack gets within 512 bytes of its end. (Up to release 59 of P1V3 the line said *stacks never used* and gave the bytes left instead of the bytes used.)

**Internal RAM, by phase.** Up to the draw buffers, every `malloc` up to 16 KB goes to internal RAM first (`CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL`) - right for the drivers and whatever needs DMA. Before the interface is built, `main.cpp` moves the limit to 0 with `heap_caps_malloc_extmem_enable()`: LVGL's hundreds of small pieces go to PSRAM first. Up to release 34 of P1V3 they filled the internal RAM to the last byte - its console showed 7 KB free at the start and 0 KB at the lowest. Task stacks and DMA memory ask for internal RAM by name and are not affected.

**Back to the factory firmware:** `esptool --chip esp32s3 -p /dev/ttyACM0 -b 921600 write-flash 0 $F.bin` with the backup from step 1.

### Windows

The flash script `flash_touch.ps1` (section 2) does the port search, the hash check and the flashing in one go. The steps by hand – tested on Windows 11 on ARM64 (and the same on x86-64), in PowerShell. Python comes from winget (or python.org); esptool goes into a virtual environment of its own:

```powershell
winget install -e --id Python.Python.3.13
py -m venv $HOME\venv-esp
& $HOME\venv-esp\Scripts\pip.exe install esptool
$esptool = "$HOME\venv-esp\Scripts\esptool.exe"

# the board's port: Espressif's USB vendor ID is 303A
Get-CimInstance Win32_PnPEntity | Where-Object { $_.DeviceID -match 'VID_303A' } | Select-Object Name
```

The line shows e.g. `USB Serial Device (COM7)`; use that port below. Downloads usually land in `Downloads`, not in the home folder:

```powershell
cd $HOME\Downloads
$F = "ESP32-S3-Touch-LCD-2.8B_factory_$(Get-Date -Format yyyyMMdd)"
& $esptool --chip esp32s3 -p COM7 -b 921600 read-flash 0 0x1000000 "$F.bin"     # backup first
$expected = (Get-Content mcs4_touch_28b_P1V3R70.bin.sha256).Split(' ')[0]
$actual   = (Get-FileHash mcs4_touch_28b_P1V3R70.bin -Algorithm SHA256).Hash.ToLower()
if ($actual -eq $expected) { "OK  $actual" } else { "WRONG  is $actual  expected $expected" }
& $esptool --chip esp32s3 -p COM7 -b 921600 write-flash 0x0 mcs4_touch_28b_P1V3R70.bin
```

Without a free Python, the same works with Espressif's ESP-IDF installer for Windows, which brings its own Python and esptool (in the "ESP-IDF PowerShell" it starts). No driver is needed: Windows 10 and 11 bind the board's USB port to their own serial driver. If no `VID_303A` device shows up, the cable carries power only, or the board needs the ROM loader (hold BOOT, press RESET, release BOOT).

## 3. Using it

- **Start screen:** a page in the style of the technical data sheets and brochures of the early 1970s – tinted graph paper, chocolate-brown, burnt-orange and harvest-gold stripes, small spaced technical labels, thin rules and boxes, a dimensioned drawing – rather than a black screen. It shows the C4004 as photographs of the real part show it: white ceramic with the wide grey traces of the early parts, one from every pin to the lid and separated only by thin white curves, side-brazed gold leads at 2.54 mm pitch, the gold lid in the middle stamped C4004, and the light pin-1 dot. Below it the data (November 1971, 2,300 transistors, 10 µm silicon gate, 740 kHz), a homage to the four who made it – Federico Faggin, Marcian "Ted" Hoff, Stanley Mazor and Masatoshi Shima – the headline of Intel's announcement in Electronic News of 15 November 1971, and the note that the 4004 was made for the Busicom 141-PF, whose original program of 1971 runs on this board next to four design studies of our own (CALC8, CALC8S, CALC7, CALC7-10E). Zoom in as on a phone: spread two fingers (up to 3×; the point between the fingers stays under them), move the enlarged page with one finger, tap once to return to the full page (a double tap was asked before release 62 of P1V3; on the small panel it seldom came off). At full page a tap closes it, and so do 15 seconds without a touch; an enlarged page stays until you return to the full page. The BOARD tab opens it again. The page is one picture, held at twice the panel's resolution (960 × 1280) so that it stays sharp when enlarged, drawn by `esp32/idf/art/draw_splash.py` and converted by `esp32/idf/art/make_splash.sh` into `img_splash.c`; the chip is an own drawing, not a photograph and without the manufacturer's logo, because the freely licensed photographs of the 4004 that were found either carry the Intel logo or are licensed for non-commercial use only.
- **CALC tab:** choose the firmware at the top; each calculator keeps its own state and its own time when you switch. The displays are the twin's, in deep red: CALC8 and CALC8S show eight hexadecimal dot-matrix displays with built-in latch (5 × 7 dots, 4 × 7 or HP 1969) and the minus lamp to their left - each digit a module of its own with a red window, on a board with a red rail at the top and a blue one at the bottom, as in the twin; CALC7 shows nine multiplexed seven-segment digits with decimal points, glowing and fading as the twin's do. The keypads are the twin's too: CALC8 and CALC8S 7 8 9 ÷ / 4 5 6 × / 1 2 3 − / C 0 = +; CALC7 with CE, a tall = and a wide 0. A tap is one key press of 43 ms followed by the twin's pause, exactly as in the browser twin; taps faster than the calculator can take them wait in a queue.
- **CALC7-10E** (fourth firmware button, *7-10E*): the ten-digit scientific RPN calculator of [CALC7_10E.md](CALC7_10E.md) on the C++ board model `cpp/calc10e_board.hpp`, which follows the Python model line by line (`tests/test_twins.py` compares display, registers, RAM, cycles and load in 60 runs, both switch positions, 4004 and 4040).
  - **Display:** fourteen multiplexed seven-segment digits with afterglow – sign, ten mantissa digits, exponent sign, two exponent digits – drawn like CALC7's.
  - **Keyboard,** 31 keys in five columns as on a scientific pocket calculator of the 1970s: FIX SCI STD STO RCL · √x x² 1/x x↔y R↓ · ENTER (wide) CHS EEX CLX · the operations − + × ÷ down the left, digits in the middle, CLR and LSTx on the right. STO and RCL take the number of a memory (0–3) as the next key.
  - **ROUND** in the bottom right corner is the rounding switch of the board: *GUARD* (standard) computes with guard digits, *10 DIG* with ten digits only – 1 ENTER 3 ÷ 3 × then gives .9999999999 instead of 1.
  - **FIRMWARE** below it steps through the ROMs of the same board: *10E* is CALC7-10E, *10E/S* is CALC7-10E/S - the same calculator with its arithmetic and seven keys in SOROBAN byte code, interpreted by the 4004 ([SOROBAN.md](SOROBAN.md)) - *10E/S+* is CALC7-10E/S+, the interpreter planned in: its display stays lit during a calculation and a key typed meanwhile is kept ([SOROBAN_PLUS.md](SOROBAN_PLUS.md)) - and *10SC* is CALC7-10SC, the scientific stage with ln, eˣ, log, 10ˣ, yˣ, ˣ√y and π ([CALC7_10SC.md](CALC7_10SC.md)). CALC7-10SC brings its own keypad, the twin's: the gold **f** top left, the second functions in gold above their keys (a light ring on f while it waits for the next key), ENTER and 0 over two fields, the operations ÷ × − + down the left, and on the right one column for the stack - R↓, LAST x, CLx, CLR - with the rounding switch and FIRMWARE below it; no field stays empty. Like a power-on with the other ROM: the calculator starts anew, the rounding switch stays. The info line names the firmware; the console logs the change.
  - Keys are held 43 ms. The next key is taken as soon as the calculation is over - the firmware back in its scan loop and its debounce counter run down - at the latest after 0.65 s (0.86 s with CALC7-10E/S, whose root takes up to 0.68 s). So fast typing is not slowed down by a pause the calculation does not need.
  - The FIRMWARE button sits in the bottom row, where a finger often lands a little low: a tap on the footer line just below it counts for the button.
  - Held sideways the load view shows it too: + − × ÷ are put down to their own key (RPN computes at once), CLX and CLR count as C.
- **Busicom 141-PF** (fifth firmware button): the original program of 1971 on the C++ board model, `cpp/busicom141_board.hpp`, which follows the Python model line by line. `tests/test_twins.py` compares the tapes, lamps, cycles and load of both. The 141-PF has no display; it prints.
  - **Paper strip** in the printer window: the line under the hammers fills while the drum turns, one character row per sector. Negative totals are printed in red.
  - **Pull the paper back:** drag down on the strip to read older lines (the newest 240 are kept), up again to come forward; a tap without moving returns to the line under the hammers. A bar at the bottom says how many lines back you are. While you read, the printer goes on below and the view stays where it is. A drag on the paper never switches the calculator.
  - **Panel:** lamps OVF, NEG, M; decimal point selector 0–6, 8; round off IN, FL, 5/4; PAPER FEED (empty lines while held).
  - **Keyboard** after the keyboard chart of the original operating instructions: S̄ EX C CE · digits with 00 and point · − ◇ + ÷ × = (tall +, wide =) · √ CM % RM M=− M− M=+ M+. The √ key of the square root model sits in the free place next to CM.
  - A tap holds the key for 60 ms and releases it for 60 ms before the next one, long enough for the scan, which runs once per 28 ms sector.
  - Every hammer stroke clicks the buzzer, shorter and harder than a key click: you hear the printer work, row by row.
  - The 141-PF stays upright: paper and keyboard need the height, so turning the board does not change the view, and in landscape the swipe skips it.
- **Swipe to the next calculator:** in portrait on the CALC tab swipe left (next) or right (previous), in landscape up (next) or down (previous); order CALC8 → CALC8S → CALC7 → CALC7-10E → 141-PF → CALC8 (landscape without the 141-PF), each keeps its state. Anywhere but on the keypad – a key acts as the finger comes down, so a swipe starting on a key would first press it. Not on the BOARD tab, where the touch test area is.
- **Sound** (the buzzer on EXIO8): every tap gives a short, cheeky click, and when a calculator turns to its error display (EEEEEEEE on CALC8 and CALC8S, Error on CALC7 and CALC7-10E) a game-style "da-da-da-daaa" sounds once. Neither is in the firmware – the 1972 calculators had no buzzer; the emulation adds it, as a modern replica may. The buzzer can only be switched on and off, so the signals are rhythms, not melodies. At power-on the board says hello (three quick ones, a held one that ends in a flutter, a little sparkle, about 0.9 s), and when it wakes from sleep it yawns: a buzz that flutters ever slower - switched on and off every 2, then 4, 7 and 11 ms, which makes it sound rougher and as if it sagged - and a small "mm". The flutter is the one colour the buzzer has besides on and off; it has one pitch of its own. Switch all of it off on the BOARD tab.
- **Held sideways: the 4004's load** (640 × 480). The display and the keypad of the chosen calculator on the left; on the right what no calculator of 1972 could show. The 4004 never idles: without a key it runs its scan loop for ever – the baseline. A key sets off a job outside the loop, a spike in the strip of the last 3.2 seconds (one column per 10 ms on fixed stretches of 4004 time, so a measured column never changes as it runs to the left; the bright part is the share over those 10 ms, the faint cap the busiest single millisecond). Below it the time per operation, newest (bar) and longest (tick): a calculator computes an operation when the next one or = comes, so the long job of = belongs to the operation still pending. On CALC8, 12 × 34 = takes 12 ms and 99 ÷ 7 = 39 ms; on CALC7 the division takes 274 ms. Top right: cycle counter, 4004 time, the load of the last second, the last key and its job. The board turns when one edge has pointed up for 0.4 s; lying flat changes nothing; the start screen always stays upright. "Turn with the board" on the BOARD tab switches it off. The picture is turned by LVGL in software.
- **Which way is up:** the QMI8658 motion sensor on the board's I2C bus (address 0x6B), accelerometer only, low-power mode. On this board the sensor sits turned by 90°: its x axis points to the top edge of the portrait screen, its y axis to the right edge (measured: upright x +0.86 g, right edge up y +0.91 g). This is set in one place in `ui.cpp` (`IMU_SX_AXIS` and its neighbours). The BOARD tab shows the reading and the direction found ("Motion: x … y … z … g, portrait"); to read it in any position, switch "Turn with the board" off first.
- **Picked up, the light comes back:** a move of more than 0.15 g on any axis counts as a touch – when dimmed, the chosen level returns, and nothing is pressed.
- **Screen saver:** after 30 seconds without a touch the backlight drops to 5 %; the first touch brings back the chosen level and only wakes the screen – it presses no key, so nothing is typed by accident. The screen never goes fully dark, since a dark screen would look switched off. Measured on the board at 5 V USB: about 105 mA at 100 %, 85 mA at 80 % (the default), 52 mA at 5 %. Switch it off on the BOARD tab.
- **Display off and light sleep:** after 10 minutes without a touch the backlight goes off, the ST7701 goes to sleep and the ESP32-S3 into light sleep. **On a computer it only dozes:** the ESP32-S3 cannot keep its USB Serial/JTAG port alive in light sleep (ESP-IDF switches the port's pads off, and the computer loses the board), so while a computer sends USB frames on the cable the board turns picture and backlight off but stays awake - the port stays open, and the web flasher or `flash_touch` reaches it without a touch. On a charger or a power bank it goes into light sleep as before. The BOARD tab counts both. A touch wakes it: the picture is back after about a fifth of a second, the calculator goes on where it was, and the waking touch presses no key. Light sleep is possible only with the picture off: the panel has no frame memory, the chip streams the picture about 40 times a second, and ESP-IDF's panel driver itself rules out light sleep while it runs. Three wake-up paths: the GT911's interrupt line (GPIO 16); a look for a finger every 250 ms as a fallback; and at the same look the motion sensor – picking the board up wakes it too, without pressing anything. The BOARD tab counts the sleeps and what ended them (touch line, look, motion). Measured on the board (user, with a 60-second test setting): about 0 mA while asleep, awake at once on a touch. Switch it off on the BOARD tab. While the chip sleeps, the USB serial port may drop and come back.
- **BOARD tab:** colour bars (red, green, blue, white, grey, black – a wrong bit order shows at once), a touch area that shows the coordinates and a dot under the finger, sound on/off, the screen saver on/off, display off and sleep on/off, the font of the hex displays – 5 × 7, 4 × 7 or HP 1969 (the numerals of the HP 5082-7000 after the Hewlett-Packard Journal of February 1969, Fig. 2; A–F our own design in its style), the backlight; then **Text size below** with **A-** and **A+**, and under it the touch controller with its counters, the memory (the PSRAM heap of about 4.9 MB - the 8 MB chip also holds the running firmware, see the memory log above), versions; below them (scroll down) the button to the start screen, the project's address github.com/artkeller/MCS4-Twin, a **QR code** to the project page https://artkeller.github.io/MCS4-Twin/ (demo and browser flasher) for a phone next to the board, and the trademark notes. A+ and A- set the size of all of that small print - the technical values included - from 14 to 28 px in five steps; spreading two fingers on it does the same, pinching makes it smaller. The text flows anew at each size and stays sharp, and the buttons stay at the top of the view while it grows.

**Engine 4004 | VM.** Next to FEED the panel has a switch: *4004* runs the original program on the emulated chip, paced by the drum; *VM* runs the same 282 bytes of Busicom's pseudo code on native routines (`cpp/busicom141_vm.hpp`) - a key runs to its end at once and the printer takes the finished line. Same tapes, same lamps; see [BUSICOM_141PF.md](BUSICOM_141PF.md#busicoms-pseudo-code-without-the-4004).

![Busicom 141-PF as a native VM on the touch screen](images/touch_141vm.png)

![Busicom 141-PF on the touch screen: 12.3 × 4.56 = 56.088 and, with DP 3 and IN, 15.3 − 56.789 + 3.456 = −38.033 in red](images/touch_141pf.png)

![Held sideways: CALC8 after 12 × 34 = and 99 ÷ 7 =, the 4004's load and the time per operation](images/touch_landscape.png)

![CALC8 in the font HP 1969: 1234567 × 8 = 9876536 in the numerals of the HP 5082-7000](images/touch_calc8_hp.png)

| Start screen enlarged with two fingers | Small print enlarged with A+ or two fingers |
|---|---|
| ![Start screen at 3x: the chip with its gold lid, sharp](images/touch_splash_zoom.png) | ![Board tab: the technical values at 28 px](images/touch_board_fine.png) |

| CALC7-10SC: 2 ln, then the gold f waiting | BOARD tab: text size, QR code to the project page |
|---|---|
| ![CALC7-10SC keypad with gold labels, the f key ringed](images/touch_calc10sc_f.png) | ![Board tab with A- and A+, the technical values and the QR code](images/touch_about.png) |

## Board check at start

Before the firmware drives a pin it checks that it runs on this board: chip and memory, the I2C pull-ups on GPIO 15/7 (and none on 8/9, where boards like the 4.3B have their expander bus), then a read-only scan for the TCA9554 at 0x20 and the QMI8658. The serial log shows three lines `board check 1/2/3` with what was measured - chip, pins, the I2C parts by name - and one with the verdict, *fingerprint ... recognised*. On another board the firmware stops there and leaves the pins as inputs. If a real 2.8B is ever refused: press **BOOT** within five seconds after the start (after the reset, not during it) and it starts anyway; please report the `board check` lines. If the touch controller does not answer, the board still starts and the screen says so. Why this matters and the boards of the family: [BOARD_DETECTION.md](BOARD_DETECTION.md).

## 4. Building it yourself

Needs ESP-IDF 5.5 for the ESP32-S3 (Espressif's installer, Linux x86-64 or ARM64, macOS or Windows). Then:

```sh
. $IDF_PATH/export.sh
esp32/idf/build_touch.sh            # or: esp32/idf/build_touch.sh --flash
```

The script fetches LVGL 9.2.2 at a pinned commit into `esp32/idf/deps` (not part of the repository), checks the commit, builds, and writes `esp32/idf/dist/mcs4_touch_28b_<version>.bin` with its SHA-256 and copies both into `firmware/` (tracked in Git; GitHub Pages and the twin offer it to the web flasher). The release image was built with ESP-IDF v5.5.6.

**Reproducible:** the build leaves out build paths and build time (ESP-IDF's reproducible build, plus a path mapping for LVGL and the twin's core, which lie outside the project folder). Two builds of the same release from different folders gave the same image byte for byte. With ESP-IDF v5.5.6 and the same toolchain, your own build should therefore show the SHA-256 of the shipped image – a check that the image comes from exactly these sources.

The firmware in short: core 0 runs LVGL (`ui.cpp`, `main.cpp`), core 1 the emulated calculator (`emu.cpp`) against the wall clock; the two meet only in a key queue and a snapshot of the display hardware (latches and minus lamp, or segment patterns with their glow). `leds.cpp` draws the displays without LVGL into a canvas: anti-aliased dots with the twin's fonts (checked against `py/mcs4/render.py` dot for dot), and seven-segment masks computed once at start, so a frame only copies the dark picture and blends the lit segments (0.2 ms on a PC for all segments lit). The load: each board's load meter (`cpp/load.hpp`, the twin of `py/mcs4/load.py`) sees every instruction of the emulation and counts the cycles outside the scan loop declared in the board manifest (`idle_loop`, written into the ROM headers by the assembler); `loadlog.h` puts each job down to what it did, `chart.cpp` draws the strip and the bars. `orient.h` decides the direction from the sensor, with hysteresis; `font_ui_14.c` is Montserrat 14 px with ÷ × − for the labels. `zoom.cpp` draws the start screen from its 960 × 1280 picture into a panel-sized buffer: averaged 2:1 at full page, nearest pixel while the fingers move, bilinear once they rest. The touch driver reads the first two of the up to five points the GT911 reports. `sound.cpp` plays the click and the error rhythm in a task of its own. The key font `font_keys_30.c` is Montserrat Medium (SIL Open Font License 1.1, as shipped with LVGL) with ÷ × − added, converted with lv_font_conv. The 480 × 640 frame buffer lives in PSRAM and is streamed through two bounce buffers in internal RAM; LVGL draws into two partial buffers of 80 lines.

## 5. The PC test of the interface

`tests/touch_ui/run.sh` (part of `build.sh`) compiles the unchanged `ui.cpp` and `leds.cpp` with LVGL for the PC, replaces board, emulator task and sound task by stand-ins with the same timing, and taps the keys where they are on the screen: the keypads must have the twin's keys in the twin's places (CALC8's bottom row C 0 = +, CALC7's tall = and wide 0); 12 × 34 = on CALC8 must show 408 with one click per tap; 9 ÷ 0 = must show EEEEEEEE and sound the error once; 1 ÷ 3 × 3 =, 2 − 5 = and 1 ÷ 0 = on CALC7 must show 1., −3. and Error; switching back must keep CALC8's display without sounding its error again; a tap in the touch area must move the dot; on the start screen two spreading fingers must zoom to 3×, one finger must move the page, neither a tap nor 15 seconds may close the enlarged page, one tap must give back exactly the full page without closing it, and a tap must then close it; on the BOARD tab spreading two fingers must enlarge the small print, pinching must shrink it again, and A+ and A- must step it; CALC7-10SC must bring its 31 keys with the stack column on the right, compute 2 ln by touch, ring the gold f while it waits and give e^x after it, and the keypad of CALC7-10E must come back after it; waking from sleep must sound the yawn; the backlight must drop to 5 % after 30 seconds and not before, the waking touch must press no key while the next one does, and with the screen saver switched off nothing may dim; the display must go off and the chip to sleep after 10 minutes and not before, the finger that wakes it must press no key, and switched off it must not sleep. held with the right edge up the board must turn after 0.4 s and not before, show the CALC8 keypad, compute 12 × 34 = and 99 ÷ 7 = on it, count one job per key, put the long jobs down to × and ÷, show the load, keep landscape when laid flat and turn back upright; moving the board while dimmed must bring back the light and press nothing; swiping left and right over the display in portrait and up and down in landscape must step through the three calculators with their keypads, and a swipe on the keypad must not switch. The PC test cannot sleep: there the stand-in returns at once, as if a finger had arrived. The screenshots above are its output (`build/touch_ui/*.png`).

What the PC test cannot show: the panel set-up, the touch controller and the timing of the real RGB interface. Those are checked only on the board.

## Trademarks

Montserrat: Copyright 2011 The Montserrat Project Authors, SIL Open Font License 1.1. DejaVu Sans (the superscript x of CALC7-10SC): Bitstream Vera licence, DejaVu changes public domain. Waveshare is a trademark of Waveshare Electronics. QST is a trademark of QST Corporation. ESP32, ESP-IDF and Espressif are trademarks of Espressif Systems. LVGL is a trademark of LVGL Kft. Intel and MCS-4 are trademarks of Intel Corporation. HP and Hewlett-Packard are trademarks of HP Inc. Windows and PowerShell are trademarks of Microsoft Corporation. This project is not affiliated with any of them; the names only say what the software runs on and works with.

### Why the log shows 4.9 MB of PSRAM, not 8 MB

The board carries 8 MB of PSRAM. The firmware is built with `CONFIG_SPIRAM_XIP_FROM_PSRAM`: at boot it copies its code and constants (about 3.1 MB, mostly the ROM images, fonts and pictures) from flash into PSRAM and runs from there, which keeps the display smooth while flash is busy. That part is taken before the heap starts, so the heap is about 4.9 MB. The log line `PSRAM: chip 8.0 MB = … firmware … + … heap` shows the split once at start; every later `PSRAM heap … free of …` counts the heap only. "Lowest since start" is the least free memory seen since boot; "largest block" is the biggest piece that could be had in one go.
