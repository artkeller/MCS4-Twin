# MCS4-Twin

![The MCS4-Twin lab in action: CALC7 computes 12345678 ÷ 1000000 × 1000000](assets/lab.gif)

A 4004/4040 system in three forms: as original assembly code, as a digital twin in Python and as a C++ core for ESP32 and ESP8266. All three run the same ROM image.

Version **P1V1R14** · Magic `MCS4TWIN-P1V1R14-20261207` · (C) 2026 Thomas Walloschke, secon trust consult · MIT licence · [Deutsch](README.de.md) · [日本語](README.ja.md)

The example program is a calculator built from the MCS-4 chip set, as a design study in three acts, each act a firmware:

- **CALC8** – 4004, three 4001, one 4002, one 4003 and eight hex dot-matrix displays with their own memory. Refreshes all eight displays on every pass, as the 1972 wiring requires.
- **CALC8S** – the same chips without a single extra gate: key columns from the ROM 2 port, a zero walks through the 4003, the inverters are gone. The main loop only scans the keyboard; the display is written only after a key. A thought experiment nobody would have built this way in 1972.
- **CALC7** – the solution for the market: nine red seven-segment digits, multiplexed, 18 keys, seven 4001 and two 4002. Calculates in floating point with 12 digits and shows 8, rounded half up: `12345678 / 1000000 × 1000000` gives `12345678`, `1 / 3 × 3` gives `1`.

In the twin you switch between the three firmwares at the bottom. The design study explains why there are three, and its epilogue looks at what the 4004 changed: not speed, but method – the logic of a calculator stopped being wired and started being written.

Project page: https://artkeller.github.io/MCS4-Twin/ · Sister project for the 4040, built on this one: [MCS40-Twin](https://github.com/artkeller/MCS40-Twin)

![The lab: execution log, calculator, registers, block diagram and listing](docs/twin_lab.png)

## Quick start

```sh
./build.sh                    # stop the old twin, assemble, test, write the SBOM, start the new twin
./service.sh status           # is it running?   (stop, restart, log)
./service.sh install          # user service started at every login, no sudo
python3 py/twin_calc8.py --keys "12*34="     # calculator in a script run
python3 py/twin_calc8.py --fw calc7 --keys "12345678/1000000*1000000="   # CALC7, floating point
```

Windows: `build.cmd`, then `service.cmd status|stop|restart|install|uninstall`.

Then in the browser: the landing page at http://127.0.0.1:4004/landing/, the twin at http://127.0.0.1:4004/.

Only Python 3.8 or later without extra packages is needed, plus g++ or clang++ for the C++ comparison. Without an argument `--serve` uses port 4004, `--serve PORT` picks another; `--bind` makes the interface available on the network.

Build options (`build.sh` and `build.cmd` alike): `--no-start` neither stops nor starts the twin, `--no-report` skips the SBOM report, `--offline` builds the report from the local cache only, `--relock` refreshes the web libraries of the report.

Keys: `0`–`9`, `+`, `-`, `*`, `/`, `=`, `C`, for CALC7 also `.` and `E` (CE). In the interface also from the keyboard (Enter for `=`, Esc for `C`, comma or point, Backspace for CE).

![CALC8 in the twin](docs/calc8_twin.png) ![CALC7 in the twin: 1 / 3 × 3](docs/calc7_twin.png)

## Languages and screen size

English is the language of the repository and the default of the twin. German and Japanese are alternative languages of the landing page, of the complete twin interface – tabs, block diagram, data bus, CPU view, execution log, design study, history, displays and documents – and of the generated design study (`docs/DESIGN_STUDY.md`, `.de.md`, `.ja.md`). The switch sits at the top right; `?lang=en|de|ja` selects a language directly, and the choice is shared between landing page and twin. Without a choice the browser language decides, otherwise English.

Japan is where the 4004 began: the Busicom order. The Japanese texts use the polite です/ます style; corrections from native speakers are welcome (see `CONTRIBUTING.md`).

A further language needs three additions of the same shape: a block in `py/mcs4/ui_text.py`, an overlay module `py/mcs4/content_<code>.py` and one entry per message in `py/mcs4/trace_calc8.py`, plus the entry in `content.LANGS`. The build tests check that every language has every key.

The interface adapts to the window: the lab shows three columns from 1600 px window width, two columns from 900 px (the execution log moves below), one column below that. The full view therefore works from a 14-inch notebook upwards; the control bar stays in view on short screens.

## The twin interface

| Tab | Content |
|---|---|
| Calculator | The display of the selected firmware (dot matrix or seven-segment with afterglow) and its keypad |
| Lab | Execution log, calculator, block diagram, registers and listing on one table |
| Block diagram | All chips with their lines, live and per firmware: the walking bit in the 4003, display latching or multiplexing, key columns and rows, port pins, registers; a flowing cyan display bus while valid data is present; MEM, PORT, RD and WR indicators for every 4004 access to a chip; for CALC7 all seven 4001, unfolded in slow motion; in slow motion each of the eight phases of a machine cycle travels over the D0–D3 data bus, with direction, participants and a logic analyser |
| Design study | Three acts: CALC8 (endless loop, shift register, displays with memory), CALC8S (decoupling without a gate), CALC7 (multiplexing, floating point), costs in 1972 and an outlook on the 4040 |
| CPU | Accumulator, carry, program counter, index registers, address registers, RAM and flags (for CALC7 the floating-point registers with their values); next to it the listing with the current instruction |
| Display | LED displays around 1972 compared, with prices, sources and how they fit CALC8 |
| History | Timeline 1969 to 1974, every statement with a source |
| Documents | Links to the original scans on Bitsavers (MCS-4 and MCS-40), display data sheets and application notes, sortable |
| Source ↗ | Opens the source page in its own browser tab: the three firmwares as sub-tabs, every line with ROM address and bytes, syntax highlighting – or, for the purist, green, amber or white on black as in 1972 – search, jump to definition, download |

At the bottom you choose the firmware (CALC8, CALC8S or CALC7) and the speed: 100 % or 10 %, plus slow motion from 1 % down to 0.01 % of the original speed, pause and single step. In slow motion the bit walks visibly through the shift register; in single step you read the program instruction by instruction. The Matrix button switches the dot matrix between 5 × 7 and 4 × 7 (not for CALC7).

**Key buffer:** below 100 % and while paused one click is enough. The twin remembers the key (yellow), presses it as soon as the keyboard is free and debounced, and holds it (red) until the scan has read it. Up to 32 keys are processed in order. The buffer lives in the twin, not in the simulated board; it plays the finger, not the circuit. At 100 % a key acts as long as it is held, at least 60 ms. As on the real device, a key pressed and released during a calculation is lost.

**Execution log:** in the lab, left of the calculator. It hangs on the program's labels and shows program blocks, key detection, debouncing and calculations with their duration in original time. Identical events in a row are merged; in slow motion and single step every column of the 4003 appears on its own. Ring buffer of 1000 lines, freeze, save as text, clear. In a script run: `python3 py/twin_calc8.py --keys "12*34=" --trace`.

![CALC7 in slow motion: one phase of a machine cycle on the data bus](docs/calc7_data_bus.png)

![The source page: CALC7 with syntax highlighting, addresses and bytes](docs/asm_source.png)

Schematics: [CALC8](docs/calc8_schematic.svg) with the inverters, [CALC8S](docs/calc8s_schematic.svg) without an extra gate, [CALC7](docs/calc7_schematic.svg) with multiplexing. Memory, ports and timing in [docs/HARDWARE.md](docs/HARDWARE.md).

## Layout

| Path | Content |
|---|---|
| `asm/calc8.asm`, `asm/calc8s.asm`, `asm/calc7.asm` | The three calculators in 4004 assembly, fully commented |
| `py/mcs4/cpu.py` | 4004/4040 CPU core with ROM ports and RAM (reference model) |
| `py/mcs4/asm.py` | Assembler: `.bin`, Intel HEX, listing, C header |
| `py/mcs4/board_calc8.py`, `py/mcs4/board_calc7.py` | The boards: 4003, displays, key matrix, multiplexing |
| `py/mcs4/render.py` | Dot-matrix fonts 5 × 7 and 4 × 7, seven-segment, display as SVG |
| `py/mcs4/content.py` | Design study, timeline, display comparison and documents with sources (English base) |
| `py/mcs4/content_de.py`, `py/mcs4/content_ja.py` | German and Japanese texts for the same lists |
| `py/mcs4/ui_text.py` | Interface texts per language |
| `py/mcs4/trace_calc8.py` | Execution log of all three firmwares, messages per language |
| `py/mcs4/twin_page.html` | The twin interface (one page, no third-party libraries) |
| `py/mcs4/asm_page.html` | The source page with its syntax highlighter (also part of the GitHub Pages site) |
| `py/twin_calc8.py` | The twin: script run, JSON, SVG, web interface, landing page |
| `py/mcs4_run.py` | Test bench for any program, with instruction trace |
| `py/make_schematic.py` | Draws the three block schematics |
| `web/` | Landing page (English, German, Japanese) and the lab animation |
| `cpp/mcs4.hpp`, `cpp/calc8_board.hpp`, `cpp/calc7_board.hpp` | The same core and boards in C++11, without heap or STL |
| `cpp/host_main.cpp` | The C++ core on the PC, for comparison and timing |
| `esp32/mcs4_calc8_serial/` | Arduino sketch: CALC8 at original speed over the serial console |
| `packaging/` | SBOM (`sbom.py`), SBOM report (`report.py`), static page for GitHub Pages (`make_site.py`), pinned third-party build tools |
| `assets/` | Pictures for this README |
| `build.sh`, `build.cmd`, `service.sh`, `service.cmd` | Build, test and service control for Linux/macOS and Windows |
| `docs/` | Schematics, screenshots, `HARDWARE.md`, the generated design study |
| `tests/` | Instruction tests, calculation cases, floating point against Decimal (`ref_calc7.py`), twin interface, languages, twin comparison, sketch test |
| `build/` | Created by the build: ROM images (`.bin`, `.hex`, `.lst`, `_rom.h`) and `build/sbom/` |

## Original speed

Machine cycles of eight clock periods are counted. At 740 kHz that is 10.8 µs per cycle, i.e. 92,500 cycles per second. One-word instructions take one cycle, two-word instructions and FIN two.

- The interface and the ESP sketch pace the core against the clock.
- The Python core reaches original speed on a PC; the interface shows the actual speed.
- The C++ core ran at about 2,400 times the original speed on the development machine (`calc_host --bench`). It has not been measured on an ESP32 yet.

## For AI agents

The twin is a test bench on which a language model can prove its assembly code instead of claiming it:

```sh
python3 py/mcs4_run.py my_program.asm --cycles 20000 --trace 50
python3 py/twin_calc8.py --asm my_calculator.asm --keys "7*6=" --json
python3 py/twin_calc8.py --keys "5-8=" --svg display.svg
```

`mcs4_run.py` reports assembler errors with line numbers, including jumps across page boundaries, and prints registers, stack, RAM and ports. `--json` returns display, cycle count and deepest stack level. A calculator with different firmware but the same port layout runs on the same board via `--asm`.

## Assembler in brief

```
LABEL,  FIM 0P 16       / label with a comma, comment after a slash
        JCN AZ LABEL    / conditions: AZ AN CN CZ TZ TN or a number 0-15
TEN = 10                / constant
        ORG 256         / load address, also *=256
        CPU 4040        / enables HLT BBS LCR OR4 OR5 AN6 AN7 DB0 DB1 SB0 SB1 EIN DIN RPM
```

Numbers: `123`, `0x7B`, `7BH`, `01111011B`. Register pairs: `0P`–`7P` or `P0`–`P7`. Conditional jumps and ISZ must stay on the page of the next instruction; the assembler checks that.

## ESP32 and ESP8266

The sketch contains the CALC8 firmware. Open `esp32/mcs4_calc8_serial/` in the Arduino IDE, choose the board, upload, console at 115200 baud. The sketch needs only `Serial` and `micros()`. It was verified on a PC with a simulated clock, not yet on a board.

## What is tested and what is not

See `VERSION.md`. In short: the Python and C++ cores produce identical states across all test sequences of the three firmwares (312 runs); CALC8 and CALC8S match integer arithmetic in 91 cases each, CALC7 matches a Decimal-based reference model in fixed cases, 60 random calculations and 20 chains. Not tested: real ESP hardware, touch operation of the interface and the 4040 extra instructions against a real chip.

Model assumptions in the core:

- DB0/DB1 take effect from the third cycle after the instruction, so a following two-word jump is still read from the old bank.
- DCL selects one of eight RAM banks with the lower three accumulator bits.
- On a 4040 interrupt the SRC address and register bank are saved and restored by BBS.

## SBOM and security

Every build writes a software bill of materials in CycloneDX 1.6 with the properties of BSI TR-03183-2 to `build/sbom/mcs4-twin.cdx.json`, and a self-contained HTML report of it made with [CycloneDX Sunshine](https://github.com/CycloneDX/Sunshine) to `build/sbom/mcs4-twin.sbom.html`. The twin has no third-party runtime dependencies; build-time tools are listed with scope `excluded`. Details, and how to report a vulnerability, are in [SECURITY.md](SECURITY.md); third-party licences in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

## GitHub Pages

`packaging/make_site.py` writes the landing page as a static site to `build/site/` (`index.html`, `lab.gif`), with "View on GitHub" in place of "Open the twin". `.github/workflows/pages.yml` publishes it; once, under Settings > Pages, set the source to "GitHub Actions". The folder can also be uploaded by hand.

## Outlook

- **MCS40-Twin:** the 4040 and the MCS-40 chip set as a project of its own, built on this core (interrupt, halt, register banks, 8 KB ROM space). Later both emulators run together on one ESP32.
- **Next step:** the same pages on ESP32-S3 with a touch display (480 × 640 and 1024 × 600) using LVGL; documents there as QR codes.
- **P1V2:** a twin of the SIM4-02 after the original manual.

## Sources

- [MCS-4 documents at Bitsavers](https://bitsavers.org/components/intel/MCS4): Users Manual (February 1973), Assembly Language Programming Manual, data sheet 1971
- [MCS-40 User's Manual, November 1974](https://bitsavers.mirrorservice.org/components/intel/MCS40/MCS-40_Users_Manual_Nov74.pdf)
- [MCS-4 Users Manual with text recognition](https://treasures.scss.tcd.ie/hardware/TCD-SCSS-T.20250916.001-Intel-4004-chips-uptodate/Intel-MCS4-UsersManual-OCR.pdf)
- [4040 instruction reference](https://pastraiser.com/cpu/i4040/i4040.html)

## Licence and trademarks

MIT licence, see [LICENSE](LICENSE). Contact: contact@secon-tc.eu. Contributions: [CONTRIBUTING.md](CONTRIBUTING.md).

This is an independent project with no affiliation to the manufacturers named. Trademark notices are in [NOTICE.md](NOTICE.md); no third-party logos are used.
