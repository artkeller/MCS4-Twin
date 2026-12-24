# MCS4-Twin

**251 bytes: a complete desktop calculator. 31 bytes: a square root.**

[![All 282 bytes of Busicom's pseudo code of 1971, coloured by what they do; the path of the square root of 2 lights up byte by byte](assets/dna.gif)](https://artkeller.github.io/MCS4-Twin/)

▶ **[See it run, step by step](https://artkeller.github.io/MCS4-Twin/demo.html)** – no install · ⚡ **[Flash your ESP32 touch board](https://artkeller.github.io/MCS4-Twin/demo.html#flash)** – from the browser · ★ star the repo if you like it

That is the genetic code of the Busicom 141-PF of 1971 – the calculator the Intel 4004 was made for. Busicom wrote its calculator as 282 bytes of pseudo code; the 4004 only interprets them. The 4004 was the horse. We found the code while building MCS4-Twin, a digital twin of the 4004, isolated it, put it under the magnifying glass and bred it anew: unchanged, without the 4004 – in JavaScript, in C++ on an ESP32 and in Python – with the same state as the 4004 before every one of 9,100 pseudo instructions. How: [docs/BUSICOM_141PF.md](docs/BUSICOM_141PF.md#busicoms-pseudo-code-without-the-4004). Prior work we build on: the annotated listing of 2009 ([4004.com](https://www.4004.com/2009/Busicom-141PF-Calculator_asm_rel-1-0-1.txt)) and The Chip Letter, [Bytecode and the Busicom](https://thechipletter.substack.com/p/bytecode-and-the-busicom) (2022).

![The MCS4-Twin lab in action: CALC7-10E takes the square root of 2 - execution log in 1972 green, registers, multiplex diagram](assets/lab.gif)

A 4004/4040 system in three forms: as original assembly code, as a digital twin in Python and as a C++ core for ESP32 and ESP8266. All three run the same ROM image.

**New: the Busicom 141-PF prints again.** The 4004 was made for this printing calculator, and its program of 1971 has survived. The twin runs it unchanged on a model of the board – keyboard with switches, printer drum with 18 hammers and red ribbon, lamps – in the browser at `/141pf` and on an ESP32-S3 touch board. The paper strip matches the worked examples of the original manual line by line. Details: [docs/BUSICOM_141PF.md](docs/BUSICOM_141PF.md).

What we found on the way down - fourteen short stories, each marked measured, derived or open: [docs/FINDINGS.md](docs/FINDINGS.md).

**The flagship of the CALC7 line: CALC7-10SC** - ln, eˣ, log, 10ˣ, yˣ, ˣ√y and π on the 4004, with RPN: [docs/CALC7_10SC.md](docs/CALC7_10SC.md).

| In the twin (`/141pf`) | On the ESP32-S3 touch board |
|---|---|
| <img src="docs/images/twin_141pf.png" width="520" alt="The 141-PF page of the twin"> | <img src="docs/images/touch_141pf.png" width="240" alt="The 141-PF on the touch board"> |

Version **P1V3R70** · Magic `MCS4TWIN-P1V3R70-20261220` · (C) 2026 Thomas Walloschke, secon trust consult · Apache License 2.0 · [Deutsch](README.de.md) · [日本語](README.ja.md)

**The entry: a design study.** Before the original, the project explains the machine with a calculator of its own, built from the MCS-4 chip set, in three acts, each act a firmware written by us:

- **CALC8** – 4004, three 4001, one 4002, one 4003 and eight hex dot-matrix displays with their own memory. Refreshes all eight displays on every pass, as the 1972 wiring requires.
- **CALC8S** – the same chips without a single extra gate: key columns from the ROM 2 port, a zero walks through the 4003, the inverters are gone. The main loop only scans the keyboard; the display is written only after a key. A thought experiment nobody would have built this way in 1972.
- **CALC7** – the solution for the market: nine red seven-segment digits, multiplexed, 18 keys, seven 4001 and two 4002. Calculates in floating point with 12 digits and shows 8, rounded half up: `12345678 / 1000000 × 1000000` gives `12345678`, `1 / 3 × 3` gives `1`.

In the twin you switch between the firmwares at the bottom. The design study explains why there are three, and its epilogue looks at what the 4004 changed: not speed, but method – the logic of a calculator stopped being wired and started being written.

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
| Source ↗ | Opens the source page in its own browser tab: every firmware as a sub-tab - CALC8, CALC8S, CALC7, the four ROMs of CALC7-10E and the 141-PF - every line with ROM address and bytes, syntax highlighting – or, for the purist, green, amber or white on black as in 1972 – search, jump to definition, download |

At the bottom you choose the firmware (CALC8, CALC8S, CALC7 or CALC7-10E, whose FIRMWARE key steps through its four ROMs 10E, /S, /S+ and SC; the 141-PF has a page of its own) and the speed: 100 % or 10 %, plus slow motion from 1 % down to 0.01 % of the original speed, pause and single step. In slow motion the bit walks visibly through the shift register; in single step you read the program instruction by instruction. The Matrix button switches the font of the hex displays between 5 × 7, 4 × 7 and HP 1969 (not for CALC7): the numerals of the HP 5082-7000, HP's first solid-state numeric indicator, after Fig. 2 of the Hewlett-Packard Journal of February 1969 – only the outline of the 5 × 7 field lights, like segments made of dots. That indicator had no letters; A–F are our own design in its style.

**Key buffer:** below 100 % and while paused one click is enough. The twin remembers the key (yellow), presses it as soon as the keyboard is free and debounced, and holds it (red) until the scan has read it. Up to 32 keys are processed in order. The buffer lives in the twin, not in the simulated board; it plays the finger, not the circuit. At 100 % a key acts as long as it is held, at least 60 ms. As on the real device, a key pressed and released during a calculation is lost.

**Execution log:** in the lab, left of the calculator. It hangs on the program's labels and shows program blocks, key detection, debouncing and calculations with their duration in original time. Identical events in a row are merged; in slow motion and single step every column of the 4003 appears on its own. Ring buffer of 1000 lines, freeze, save as text, clear, and the "1972 terminal" button for green phosphor on black (also on the listing). In a script run: `python3 py/twin_calc8.py --keys "12*34=" --trace`.

**4004 load:** on the calculator tab and in the lab. The 4004 never idles: without a key it runs its scan loop for ever, the baseline. A key sets off a job outside the loop, a spike in the strip of the last 3.2 seconds. Below it the time per operation, newest and longest: a calculator computes an operation when the next one or = comes, so the long job of = belongs to the operation still pending (12 × 34 = on CALC8: 12 ms; 99 ÷ 7 =: 39 ms; on CALC7 274 ms). The loop is declared in each board manifest (`idle_loop`); the Python and the C++ core count alike, also on the touch board in landscape.

![CALC7 in slow motion: one phase of a machine cycle on the data bus](docs/calc7_data_bus.png)

![The source page: CALC7 with syntax highlighting, addresses and bytes](docs/asm_source.png)

Schematics: [CALC8](docs/calc8_schematic.svg) with the inverters, [CALC8S](docs/calc8s_schematic.svg) without an extra gate, [CALC7](docs/calc7_schematic.svg) with multiplexing, [CALC7-10E](docs/calc10e_schematic.svg), its evolution with fourteen digits. Memory, ports and timing in [docs/HARDWARE.md](docs/HARDWARE.md).

## Layout

| Path | Content |
|---|---|
| `asm/calc8.asm`, `asm/calc8s.asm`, `asm/calc7.asm`, `asm/calc10e.asm` | Our four calculators in 4004 assembly, fully commented; `calc10e_s.asm`, `calc10e_sp.asm` and `calc10sc.asm` are the other ROMs of the CALC7-10E board |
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
| `py/make_schematic.py` | Draws the four block schematics |
| `web/` | Landing page (English, German, Japanese) and the lab animation |
| `cpp/mcs4.hpp`, `cpp/calc8_board.hpp`, `cpp/calc7_board.hpp` | The same core and boards in C++11, without heap or STL |
| `cpp/host_main.cpp` | The C++ core on the PC, for comparison and timing |
| `esp32/mcs4_calc8_serial/` | Arduino sketch: CALC8 at original speed over the serial console |
| `esp32/idf/mcs4_touch_28b/`, `esp32/idf/build_touch.sh` | Touch version for the ESP32-S3-Touch-LCD-2.8B (ESP-IDF, LVGL) |
| `tests/touch_ui/` | PC test of the touch interface: LVGL, emulator, simulated taps, screenshots |
| `esp32/mcs4_twin_serial/` | Arduino sketch: all three calculators, switchable, headless over the serial console |
| `boards/` | Board manifests of CALC8, CALC8S, CALC7, CALC7-10E, CALC7-10SC and the Busicom 141-PF |
| `prompts/` | System prompt of the AI designer |
| `py/mcs4_analyze.py`, `py/mcs4/board_manifest.py` | Analyzer: manifest against firmware |
| `acceptance/` | Acceptance tests of your own, kept apart from the designs: stopwatch, calculator |
| `bench/`, `py/mcs4_bench.py` | Designer benchmark: four tasks of rising difficulty for several models, scored by the twin |
| `py/mcs4_romdiff.py` | Compares two firmwares by their assembled ROM: taken over, changed or new |
| `py/mcs4_disasm.py`, `py/mcs4/disasm.py` | Disassembler for 4004/4040 ROM images, in the syntax of our assembler; checks the round trip ROM → source → ROM |
| `rom/`, `asm/busicom141pf.asm` | The Busicom 141-PF program of 1971 (1280 bytes, checked against four published copies) and our own disassembly of it, round trip identical – see [rom/README.md](rom/README.md) |
| `py/mcs4/board_141pf.py`, `py/mcs4_141pf.py`, `boards/busicom141pf.board.json` | The 141-PF board around the original ROM: keyboard with switches, printer drum with hammers and red ribbon, lamps; the paper strip in the terminal; its manifest – see [docs/BUSICOM_141PF.md](docs/BUSICOM_141PF.md) |
| `asm/calc10e.asm`, `py/mcs4/board_calc10e.py`, `py/mcs4_10e.py` | CALC7-10E: a ten-digit scientific RPN calculator on the 4004 – stack, exponent, square root, guard digits or ten digits by switch; the evolution of CALC7: in the browser at `/b/calc10e` on the same page and engine as CALC7 (full lab: execution log `py/mcs4/trace_10e.py`, multiplex diagram, data bus, load meter) and in the terminal – see [docs/CALC7_10E.md](docs/CALC7_10E.md) |
| `docs/SOROBAN_PLUS.md` | SOROBAN+: the same calculator with the interpreter planned in from the start - IP in R0 R1, families of entries (the register in the opcode). Phase 1: fetch 12 instead of 30 cycles, interpreter 14 instead of 63 bytes. Phase 3: CALC7-10E/S+ as a whole calculator, the same as CALC7-10E at native speed, 2622 bytes against 2503. The balance and rule five: why it is fast but not smaller |
| `docs/CALC7_10SC.md`, `asm/calc10sc.asm` | CALC7-10SC, the scientific stage and the flagship of the CALC7 line (summary at the top: what it computes, why a 4-bit BCD machine can, the measurements): ln, eˣ, log, 10ˣ, yˣ, ˣ√y and π by pseudo division as in the HP calculators, with one gold shift f in the 8 × 4 matrix of CALC7-10E; with ten digits right to the last digit or one unit off; 0.6 to 1.6 s; 4020 of 4096 bytes. In the twin and on the touch board the fourth ROM of the CALC7-10E board. Its source is generated from `asm/calc10e_sp.asm` with SCI = 1 (`packaging/make_sc_asm.py`) |
| `docs/SOROBAN.md` | SOROBAN: our calculator language after Busicom's method of 1971 – the logic as byte code, the 4004 as interpreter. Design, the measured balance on CALC7-10E (four rules), and CALC7-10E/S - the same board, arithmetic and seven keys in byte code - in the twin and on the touch board (button FIRMWARE). Dedicated to Masatoshi Shima and Busicom |
| `py/mcs4_design.py`, `py/mcs4/ai.py` | AI designer loop and the provider-neutral AI connector |
| `packaging/` | SBOM (`sbom.py`), SBOM report (`report.py`), static page for GitHub Pages (`make_site.py`), the source of CALC7-10SC (`make_sc_asm.py`), two small fonts of the touch board (`make_lvfont.py`), pinned third-party build tools |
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

## Board manifests and the AI designer

A board can be described as data: a manifest in `boards/` names the firmware, the chips, the wiring of every port bit, the peripherals and a few test cases ([docs/BOARD_MANIFEST.md](docs/BOARD_MANIFEST.md)). The analyzer checks a manifest against what its firmware really does, by assembling it and running the tests in the twin:

```sh
python3 py/mcs4_analyze.py --all
```

**Status:** the AI generation is not finished in this project. The designer, the benchmark and the manifests work as described here; the AI generation itself continues in the sister project [MCS40-Twin](https://github.com/artkeller/MCS40-Twin), on the 4040.

On top of that sits the designer ([docs/DESIGNER.md](docs/DESIGNER.md)): you say what to build, a model of your choice (Claude through the Anthropic API, or a local model through Ollama, LocalAI, vLLM) writes firmware and manifest, the twin assembles and analyzes, and every finding goes back to the model until the design passes. The knowledge travels in the system prompt (`prompts/mcs4_designer.md`), the result and its provenance land in `designs/<name>/`, and a human reviews it before it counts.

```sh
export MCS4_AI_PROVIDER=openai MCS4_AI_BASE_URL=http://127.0.0.1:11434/v1 MCS4_AI_MODEL=<model>
python3 py/mcs4_design.py "Build a four-function calculator with eight hex displays" --name mycalc --example calc8
```

Which model can do this? `py/mcs4_bench.py` runs a ladder of four tasks, from copying a calculator to writing a stopwatch, for several models at once, local or online, and scores the net result ([docs/BENCH.md](docs/BENCH.md)). Your own acceptance tests (`--acceptance acceptance/stopwatch.accept.json`) run after the model's and are never shown to it, so a design cannot pass by grading itself. Today the designs run their tests on one of the three board layouts of the twin; a generic board that runs any manifest is the next step.

## Busicom 141-PF: the program of 1971 prints its own manual

The 4004 was made for the Busicom 141-PF, a printing calculator without a display. The twin runs its original program, unchanged, on a model of the board around it: keyboard with decimal point and rounding switches, printer drum with 18 hammers and a red ribbon, three lamps. The paper strip is compared line by line with the worked examples of the original operating instructions, and they match, red totals included.

```sh
python3 py/mcs4_141pf.py --dp 2 --round 5/4 "12.3*4.56="
```

In the twin it has a page of its own, `/141pf`: keyboard after the original keyboard chart, switches, lamps, the paper strip filling line by line, drum and hammers to watch at 1 % speed, and a click for every hammer stroke. Like the CALC boards it has a lab (logic analyzer of drum, clocks and hammers), a block diagram drawn from the manifest, a CPU tab with both machines – the 4004 and the pseudo-code interpreter it runs – and the source with the live PC.

+ and − are adding-machine keys, as on the real machine: `2+3-4+=` means 2 − 3 + 4. Details, sources and one known deviation: [docs/BUSICOM_141PF.md](docs/BUSICOM_141PF.md).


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

**Touch version** for the Waveshare ESP32-S3-Touch-LCD-2.8B (480 × 640, ESP32-S3 with 8 MB PSRAM): CALC8, CALC8S, CALC7, the scientific RPN calculator CALC7-10E with its four ROMs - CALC7-10SC among them - and the Busicom 141-PF at the original 740 kHz – the calculators with the twin's displays and keypads, the 141-PF with its paper strip, panel and keyboard after the original chart, every hammer stroke a click on the buzzer. A start screen in the style of a 1971 data sheet, a board test tab with text size A- and A+ and a QR code to the project page, zoom with two fingers, a hello at power-on and a yawn on waking, dimming and sleep (about 0 mA), and – held sideways – the 4004's load beside the keypad. ESP-IDF 5.5 with LVGL 9; backup of the factory firmware, flashing, building and the PC test of the interface in [docs/ESP32_S3_TOUCH_28B.md](docs/ESP32_S3_TOUCH_28B.md). At start the firmware checks that it runs on this board before it drives a pin: [docs/BOARD_DETECTION.md](docs/BOARD_DETECTION.md).

<img src="docs/images/touch_splash.png" width="200" alt="Start screen of the touch version"> <img src="docs/images/touch_calc8.png" width="200" alt="CALC8 on the touch version"> <img src="docs/images/touch_141pf.png" width="200" alt="Busicom 141-PF on the touch version"> <img src="docs/images/touch_landscape.png" width="267" alt="Held sideways: the load of the 4004">

Two serial sketches, both needing only `Serial` and `micros()`; open the folder in the Arduino IDE, choose the board, upload, console at 115200 baud:

- `esp32/mcs4_twin_serial/` – all three calculators, headless: the logic of the later touch version with the serial console as keyboard and display. `#8`, `#s` and `#7` switch between CALC8, CALC8S and CALC7, each keeps its own state; `?` shows the status.
- `esp32/mcs4_calc8_serial/` – CALC8 alone, the smallest form.

Both were verified on a PC with a simulated clock, not yet on a board.

## What is tested and what is not

See `VERSION.md`. In short: the Python and C++ cores produce identical states across all test sequences of the three firmwares (312 runs) and identical 141-PF tapes, lamps, cycles and load in 26 more runs; CALC8 and CALC8S match integer arithmetic in 91 cases each, CALC7 matches a Decimal-based reference model in fixed cases, 60 random calculations and 20 chains. The 141-PF's original program prints 13 worked examples of its 1971 manual and its six documented oddities exactly; one deviation (40 ÷ 6, 13 instead of 14 digits) is open and documented. The load meter counts alike in both cores and is checked per firmware: no busy cycle without a key, one job per key. The touch version runs on the board, tested by the user on the hardware, the 141-PF included; new features are first tested on a PC with simulated taps. Not tested: the 4040 extra instructions against a real chip.

Model assumptions in the core:

- DB0/DB1 take effect from the third cycle after the instruction, so a following two-word jump is still read from the old bank.
- DCL selects one of eight RAM banks with the lower three accumulator bits.
- On a 4040 interrupt the SRC address and register bank are saved and restored by BBS.

## SBOM and security

Every build writes a software bill of materials in CycloneDX 1.6 with the properties of BSI TR-03183-2 to `build/sbom/mcs4-twin.cdx.json`, and a self-contained HTML report of it made with [CycloneDX Sunshine](https://github.com/CycloneDX/Sunshine) to `build/sbom/mcs4-twin.sbom.html`. The twin has no third-party runtime dependencies; build-time tools are listed with scope `excluded`. Details, and how to report a vulnerability, are in [SECURITY.md](SECURITY.md); third-party licences in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

## GitHub Pages

`packaging/make_site.py` writes the landing page as a static site to `build/site/` (`index.html`, `lab.gif`), with "View on GitHub" in place of "Open the twin". `.github/workflows/pages.yml` publishes it; once, under Settings > Pages, set the source to "GitHub Actions". The folder can also be uploaded by hand.

## Outlook

**From calculator to instrument.** The design study and the 141-PF are the entry. The idea of the 4004 – logic as program instead of wiring – came into its own where people operate machines: in measuring instruments. In 1975 John Fluke Mfg. Co. presented the 6010A synthesized signal generator with an Intel 4040 inside; the trade press called it the "first marriage of a general purpose signal generator with a small but powerful microcomputer". What the microcomputer did there is user interface: frequency typed on a keyboard in Hz, kHz or MHz, automatic range, the number justified for the best resolution, ten stored settings, the output starting at full attenuation to protect the device under test, the connection to automatic test systems. A year later the Fluke 8500A multimeter ran on an 8080A. Microprocessors became good companions of the user interface; in the MCS-4 universe this is the outlook. Sources: [Microcomputer Digest Vol. 2 No. 2, August 1975, Fluke 6010A with Intel 4040](https://bitsavers.org/magazines/Microcomputer_Digest/Microcomputer_Digest_v02n02_Aug75.pdf); [Radiomuseum: Fluke 8500A with 8080A, 1976](https://www.radiomuseum.org/r/fluke_digital_multimeter_8500a.html).

- **The 141-PF held sideways** on the touch board (it stays upright today: paper and keyboard need the height).
- **MCS40-Twin:** the 4040 and the MCS-40 chip set as a project of its own, built on this core (interrupt, halt, register banks, 8 KB ROM space). Later both emulators run together on one ESP32.
- **Generic board and AI generation:** a part library (displays, key matrices, lamps, gates), a board that runs any manifest with its block diagram and lab drawn from the manifest, and the AI designer brought to an end - moved to [MCS40-Twin](https://github.com/artkeller/MCS40-Twin), on the 4040.
- **Touch version:** the 4.3B board and a 1024 × 600 board; the documents there as QR codes, as the project page already is on the BOARD tab.
- **P1V2:** a twin of the SIM4-02 after the original manual.

## Sources

- [MCS-4 documents at Bitsavers](https://bitsavers.org/components/intel/MCS4): Users Manual (February 1973), Assembly Language Programming Manual, data sheet 1971
- [MCS-40 User's Manual, November 1974](https://bitsavers.mirrorservice.org/components/intel/MCS40/MCS-40_Users_Manual_Nov74.pdf)
- [MCS-4 Users Manual with text recognition](https://treasures.scss.tcd.ie/hardware/TCD-SCSS-T.20250916.001-Intel-4004-chips-uptodate/Intel-MCS4-UsersManual-OCR.pdf)
- [4040 instruction reference](https://pastraiser.com/cpu/i4040/i4040.html)
- Busicom 141-PF: [annotated listing by Lajos Kintli et al. (4004.com, CC BY-NC-SA)](http://www.4004.com/2009/Busicom-141PF-Calculator_asm_rel-1-0-1.txt), [Unicom 141 Series Calculator Operating Instructions (archive.org)](https://archive.org/details/Unicom141PManual), [Intel Museum: the story of the 4004](https://www.intel.com/content/www/us/en/history/museum-story-of-intel-4004.html); all sources and thanks in [docs/BUSICOM_141PF.md](docs/BUSICOM_141PF.md)
- Instruments: [Microcomputer Digest Vol. 2 No. 2, August 1975, Fluke 6010A with Intel 4040](https://bitsavers.org/magazines/Microcomputer_Digest/Microcomputer_Digest_v02n02_Aug75.pdf); [Radiomuseum: Fluke 8500A with 8080A, 1976](https://www.radiomuseum.org/r/fluke_digital_multimeter_8500a.html)

## Licence and trademarks

Apache License 2.0, see [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md): the copyright notice on the device's screen stays in every version, and modified versions carry a name and version of their own. Releases up to release 66 of P1V3 were published under the MIT licence; they keep it. Contact: contact@secon-tc.eu. Contributions: [CONTRIBUTING.md](CONTRIBUTING.md).

**Firmware for the boards:** installing and running the .bin files is at your own risk; or build them yourself from the source. The touch firmware checks at start that it runs on its board and drives no pin otherwise ([docs/BOARD_DETECTION.md](docs/BOARD_DETECTION.md)). MCS4-Twin burns no eFuses: Secure Boot and flash encryption are the operator's decision, with the operator's own key. We are not responsible for images changed by others.

This is an independent project with no affiliation to the manufacturers named. Trademark notices are in [NOTICE.md](NOTICE.md); no third-party logos are used.
