# VERSION

| Field | Value |
|---|---|
| Version | **P1V3R70** (P1 = proof of concept, V3 = third version: the boards as one evolution, R70 = its seventy-first release; V1 ran from R0 to R51, V2 from R0 to R8) |
| Magic | `MCS4TWIN-P1V3R70-20261220` |
| Project ID | `MCS4TWIN` |
| Organisation ID | `SECON-TC` |
| User ID | read from the login at runtime, not stored in the code |
| Date | 2026-12-20 |

(C) 2026 Thomas Walloschke, secon trust consult

## New in P1V3R70

**Listings without the empty lines; the dark lab with the panel, the slider and the bus.**

- Listings: the lines of a false IF branch (the code of another model of the family, for instance S+ code in
  the SC listing) no longer appear as hundreds of empty lines. The .lst files leave them out (the header says
  how many) and keep IF, ELSE and ENDIF; the source tab of the calculators does not show them; the assembler
  page shows them pale, with their line numbers. The binaries are unchanged.
- The bus reconstruction (A1-A3, M1, M2, X1-X3) is one module, `py/mcs4/busphase.py`, shared by our boards and
  the 141-PF.
- Dark lab: the panel as on the machine - point switch 0 1 2 3 4 5 6 8 and rounding switch TR FL RO as sliding
  switches, the lamps OVF NEG M, the keys in their four groups (tall +, wide =).
- Dark lab: speed 100 %, 10 % and a slider from 1 % down to 0.01 %, as for our own boards. Below 1 % and in
  single step the eight phases of each machine cycle are replayed on the board: which chip drives the bus
  (yellow the 4004, blue a ROM or RAM), the value, the phase.
- Dark lab: the port lines at the 4001 light up (ROM 0 O0-O2, ROM 1 rows, ROM 2 index and feed); at the keyboard
  4003 and the printer chain their clock and data lines, the key rows returned, and the fire line of RAM 0 at
  the hammers.

## New in P1V3R69

**The dark lab, after the first look.**

- The paper strip is printed in the columns of the real strip (18 columns, column 16 empty, 17 and 18 two
  letters wide), as narrow as the roll; ten lines and the one being printed.
- The keys in the order of the panel: column 0 of the matrix on the right.
- The source window keeps its height (always ten lines).
- The board names every port line: ROM 0 O0/O1/O2 (key clock, shared data, printer clock), ROM 1 I0-I3 (key
  rows), ROM 2 I0/I3 (drum index, feed button), RAM 0 O0/O1/O3 (red ribbon, fire, advance), RAM 1 O0-O2 (lamps);
  the keyboard 4003 with Q0-Q9 and their columns, the printer chain with stages 0-19 and their columns, the
  hammers 1-18, TEST and the index at the drum. The data bus runs from the first 4001 to the last.
- One more open question: where the fire line RAM 0 O1 goes in the hardware.

## New in P1V3R68

**The 141-PF's dark lab - a possible forensic result.**

- A page of its own, `/b/141pf/dark`, in the look and colours of the lab of our own boards, without a display:
  execution log (keys, pseudo instructions with their meaning, hammers, printed lines, jobs), paper and the keys in
  the order the keyboard 4003 scans them, the 4004 and the two 4002 with our names for the registers, the last job
  by kind of work, the board live (ROMs, RAM ports, the two shift-register chains, hammers, drum, lamps), the
  pseudo instruction now, the source at the program counter, and the open questions of docs/FINDINGS.md.
- Everything is marked measured, derived or open; the footer carries a disclaimer in three languages.
- No menu leads there. The way in is a small picture (4 mm) that appears now here, now there, at the end of a
  card's heading in the 141-PF's lab tab, fades and comes back elsewhere: a question mark, a little hammer, a
  torn-off scrap of paper with two root signs, a worn 4004 of our own drawing (no photograph, no markings). With
  reduced motion it stays in one place.
- The engine keeps a log of 1000 events for the page (`py/mcs4/twin141.py`, state `detail=dark`).
- Test: `tests/test_141_dark.py` (log, page, the way in), in `build.sh` and `build.cmd`.

## New in P1V3R67

**Licence: Apache License 2.0 instead of MIT, with a NOTICE.**

- `LICENSE` holds the Apache License 2.0 (the text as published, unchanged).
- `NOTICE.md` names the required display notice "(C) 2026 Thomas Walloschke, secon trust consult" on the
  device's screen in every version, and asks modified versions to carry a name and version of their own, so
  they cannot be mistaken for the official signed firmware. The trademark notices follow in the same file.
- README (en, de, ja), CONTRIBUTING, file headers, the SBOM (`packaging/sbom.py`) and `docs/BOARD_DETECTION.md`
  name the new licence; the touch board's information text names it too.
- Releases up to release 66 of P1V3 were published under the MIT licence and keep it.

## New in P1V3R66

**CALC7-10SC with a source of its own, the touch display cleaned, and a full QA over all files.**

- **CALC7-10SC source:** the twin's listing and download showed `asm/calc10e_sp.asm` (head "CALC7-10E/S+", `SCI = 0`) - the bytes were right, the text was not. New `asm/calc10sc.asm` with its own head and `SCI = 1`, generated from `calc10e_sp.asm` by `packaging/make_sc_asm.py` in both build scripts; twin, source page, download, board manifest and the Pages site use it. `tests/test_sc_source.py` checks that it is up to date and assembles to the same bytes.
- **Touch board, CALC8 and CALC8S:**
  - The colour blend in `leds.cpp` wrapped round when a darker colour was blended over a lighter one. That left stray bright pixels at the corners of the display modules (36 in the PC picture, now 0).
  - The hole grid is gone from the touch board; the twin keeps its breadboard.
  - The rails are 1 px and muted: no room for show on the small panel.
- **AI generation:** not finished in this project; it continues in the sister project MCS40-Twin, on the 4040. Marked so in the READMEs (en, de, ja), `docs/DESIGNER.md`, `docs/BENCH.md`, `docs/BOARD_MANIFEST.md` and the outlook. Designer, benchmark and manifests stay and work as described.
- **QA, done but still written as a plan:**
  - the README outlook: stage 3 names, done;
  - the landing page card "Next: a calculator of the HP-35 class", now "Reached", in three languages;
  - step 5 of `docs/SOROBAN.md` and `SOROBAN_PLUS.md`, done as CALC7-10SC in 4004 code, its byte-code variant not measured;
  - the second RAM bank and the 35-key concept in `docs/CALC7_10SC.md`, now marked as concept;
  - "this release" in `docs/BUSICOM_141PF.md`.
- **QA, wrong or missing:**
  - the size of CALC7-10SC: 4020 bytes and 76 free, not 4022 and 74;
  - "flagship CALC7-10E": the flagship is CALC7-10SC (READMEs, landing page);
  - the lab.gif text in de and ja;
  - the firmware choice and the source page described with three firmwares;
  - CALC7-10SC and the new touch functions missing from the German and Japanese texts;
  - the manifest field `defines` and the models `calc10e` and `calc10sc` not documented;
  - the DejaVu licence note in the touch doc;
  - comments with the old double tap and "three firmwares";
  - the screenshots `docs/calc8_twin.png`, `docs/twin_lab.png` and `twin_lab_ja.png`, and the CALC8 and CALC8S cards of the landing page, taken anew;
  - a version head that the release bump could never reach.
- Checked and found right: the test lists of `build.sh` and `build.cmd` are the same; every file reference in the documents exists, apart from old entries of this history.

## New in P1V3R65

**CALC8 and CALC8S on a board - in the twin and on the touch board.**

- **Twin:** display and keys sit on one perforated board (hole grid, a red rail at the top, a blue one at the bottom) with the head "CALC8 · 4004 · HEX · 8 DIGITS" (CALC8S likewise). The keypad is centred under the display and a little larger.
- **Display modules:** the eight modules no longer show pins. A module of this kind is fed from behind through its DIL pins, which are not seen from the front. All three fonts - 5 × 7, 4 × 7 and HP 1969 - draw on the same modules; the board grows or shrinks with them.
- **Touch board:** the same look, in portrait and landscape: the display window becomes the board with its rails, the eight modules and the minus bar (`leds.cpp`), framed in the board's green. CALC7 and CALC7-10E keep their red window.
- **Fix:** on the first load of a CALC8 page the twin did not yet set the board's look and head; it did so only after a change of firmware.

## New in P1V3R64

**CALC8 and CALC8S: eight display modules of their own.**

- In the twin, the dot-matrix display of CALC8 and CALC8S is no longer one red panel. Each digit is drawn as a part of its own:
  - a small dark package with a red window over its 5 × 7 (or 4 × 7) LEDs;
  - a row of tinned pins at top and bottom and a pin-1 mark;
  - a single bar of its own for the minus sign in front.
- These are generic parts; no model is drawn.
- The whole display is narrower: about 630 instead of 745 px.
- First step of the page layout for the two CALC8: next, a board for display and keys (sketch A).

## New in P1V3R63

**CALC7-10SC gets its summary.**

- `docs/CALC7_10SC.md` opens with **In short**:
  - what the calculator computes;
  - why ln, eˣ, log, 10ˣ, yˣ and ˣ√y are one family (two kernels, ln and eˣ; the other four built from them);
  - how a 4-bit processor manages it: BCD is the number format, the method is pseudo division and pseudo multiplication (Briggs 1624, Meggitt 1962, Cochran for the HP-35 1972) - shift and decimal add, digit by digit, no multiplication in the kernels;
  - the measured accuracy and times;
  - what it does not do;
  - why RPN made it fit;
  - its place as the flagship of the CALC7 line (the author's view).
- Sources: Briggs, Meggitt and Cochran added.
- The README row names CALC7-10SC as the flagship.

## New in P1V3R62

**CALC7-10SC on the touch board, the keypad after the user's sketch, the BOARD tab readable, and a board that says hello.**

- **Twin keypad CALC7-10SC (after the sketch):** the right column is the stack, one key above the other - R↓, LAST x, CLx, CLR - and below it the rounding switch and FIRMWARE; x↔y moves into the second row. The gold f is a little smaller again.
- **CALC7-10SC on the touch board** (it was missing there): FIRMWARE steps 10E → 10E/S → 10E/S+ → 10SC; the keypad changes with it - the twin's layout, the second functions in gold above their keys, a light ring on f while it waits - in portrait and landscape. The ROM is the twin's (`cpp/calc10sc_rom.h`, made by the build). Two small fonts for it - the gold labels and the superscript x and π the key font lacked - are made by the new `packaging/make_lvfont.py` with Pillow/FreeType from Montserrat and DejaVu Sans as shipped with LVGL (licences in THIRD-PARTY-NOTICES.md and the SBOM).
- **Start screen zoom:** one tap on the enlarged page brings back the full page (the double tap seldom came off on the small panel); at full page a tap closes it, as before.
- **BOARD tab:** "Text size below" with **A-** and **A+** in normal type sets the small print - now with the technical values - from 14 to 28 px; two fingers still work. A **QR code** to https://artkeller.github.io/MCS4-Twin/ (project page, demo, browser flasher) for a phone next to the board - checked by decoding the screenshot. The memory line reads "PSRAM heap free … of … KB (8 MB chip, the rest runs the firmware)".
- **Sounds:** at power-on the board says hello (three quick ones, a held one ending in a flutter, a little sparkle, about 0.9 s); waking from sleep it yawns - a buzz that flutters ever slower and a small "mm". The buzzer has one pitch of its own; the flutter (switching it every 2 to 11 ms) is the one colour it has besides on and off.
- `esp32/idf/build_touch.sh` makes `sdkconfig` anew when `sdkconfig.defaults` changed (here: the QR code), so a changed setting reaches the build without handwork.
- Tests: `tests/touch_ui` taps CALC7-10SC (31 keys, the stack column, 2 ln, the f ring, f ln), A+ and A-, the one-tap return on the start page and the yawn on waking.

## New in P1V3R61

**The CALC7-10SC keyboard, filed down: 35 fields without a gap, the stack column on the right, CLR a key again, the lab drawn for SC.**

- **CLR a key of its own** below CLx, on the matrix position 21 that was free (one table entry, no byte more); f CLx is CLx again. **Twin keypad:** 5 × 7 fields without an empty one - f, yˣ, ln, log, √x on top; 1/x, STO, RCL, FIRMWARE, x↔y; ENTER over two, CHS, EEX, R↓; the number block with ÷ × − + on the left and LAST x, CLx, CLR on the right; 0 over two, the rounding switch at the end. The stack operations x↔y, R↓, LAST x, CLx and CLR now stand in one column. f large, bold and gold again; the columns stay equal when a label is long.
- **Lab, CALC7-10SC:** the block diagram is drawn for the ROM in use - its key matrix (f, ln, log, yˣ, CLR in place of x², FIX, SCI, STD), ROM 4–15 instead of 4–14 (the sixteenth 4001), the title; the bus view counts sixteen ROMs.
- `tests/test_sc_keys.py`: 24 sequences, with CLR as a key.
- **Touch board, memory log:** a new line at the start shows how the 8 MB PSRAM chip is split - the firmware copies its code and constants from flash into PSRAM and runs from there (about 3.1 MB), the rest is the PSRAM heap (about 4.9 MB) that the later lines count. The labels now read "PSRAM heap" and "lowest since start".

## New in P1V3R60

**CALC7-10SC in the build like every other design, its case in the twin repaired, a stack line that says what it means.**

- **Build log:** `calc10sc` is assembled as a step of its own (`-D SCI=1 --name calc10sc`) and shows its bytes like the others. **`boards/calc10sc.board.json`:** the manifest format takes `"defines"`; the analyzer knows the model `calc10sc` and runs seven key sequences, ports and stack depth on it. It found at once that the program needs ROM page 15, which the CALC7-10E board does not have: CALC7-10SC needs a sixteenth 4001, declared now (so do /S and /S+, never checked against a manifest of their own).
- **One log style:** the three CALC7-10SC tests print as `CALC7 line, stage CALC7-10SC ...` like the CALC7 line. The function test says what it checks and what it only measures: ten digits must be right to at most one unit of the 10th digit; the guard-digit deviations are a known limit of the method and are now held as bounds (ln 2, eˣ 8, log 5, 10ˣ 100, yˣ 120, ˣ√y 60 units of the 13th digit), so they cannot grow unseen.
- **Twin, CALC7-10SC:** the keypad in five columns with ENTER over two (it pushed the keys out of place before), the head of the case says CALC7-10SC and its functions, f gold also in the case style; switching to SC on first load no longer skips the case style and the display.
- **Touch board log:** `task stacks (internal RAM), deepest use so far - main used 5492 of 8192 B, ...` instead of `stacks never used - main 2700 of 8192 B`; explained in `docs/ESP32_S3_TOUCH_28B.md` (where the stacks live, why not in PSRAM, what the number is).

## New in P1V3R59

**The twin test of the f key waits for the board instead of a fixed time.**

- **`tests/test_twin_server.py`:** f went in as a press of 150 ms, the state was read 300 ms later. On a slower host (seen on Windows on ARM64) the board had not yet taken the key. f now goes through the key queue, which holds a key as long as the board needs, and the test waits up to five seconds for the state.

## New in P1V3R58

**CALC7-10SC step 4: the keyboard with one gold shift f, and CALC7-10SC in the twin.**

- **The same 8 × 4 matrix, no ninth column:** x², FIX, SCI, STD and CLR moved behind f; f, ln, log and yˣ took their places. After f: CLx → CLR, x↔y → STD, 1/x → π, √x → x², yˣ → ˣ√y, STO → FIX, RCL → SCI, ln → eˣ, log → 10ˣ. f holds for one key, f f cancels. % and Δ% and the ninth column were dropped: 141 bytes in small pieces did not allow them. ROM 4022 bytes, 74 left.
- **f in 70 bytes:** a flag in the unused status character 0 of the display register, cleared by the display routine; a third jump table of nine entries in ROM 11, reached by adding 12 to the high nibble of the key's table offset. (A first try used FLG 2, which belongs to the display mode: FIX and SCI broke; the key test caught it.)
- **`tests/test_sc_keys.py`** (both build scripts): 22 key sequences on the board model. **Twin:** CALC7-10SC is the fourth ROM of the CALC7-10E board (FIRMWARE cycles 10E → /S → /S+ → SC), its own keypad with gold labels, f lit while pending, PC keys f, n (ln), g (log), y (yˣ). The assembler takes `-D NAME=VALUE` and `--name`.
- The touch board follows in the next release.

## New in P1V3R57

**CALC7-10SC step 3: log, yˣ, ˣ√y, 10ˣ and π, on top of ln and eˣ.**

- **`asm/calc10e_sp.asm` (`SCI = 1`):** the keys `KLOG`, `KYX`, `KXRY`, `KT10`, `KPI`. A function byte in FLG 7 tells the common end of ln what is left: ÷ ln 10 for log; × or ÷ X and then eˣ for yˣ and ˣ√y, with the stack dropping as after + − × ÷; eˣ takes its argument from L now, so 10ˣ (X · ln 10) and yˣ enter it the same way. π: sixteen digits read from ROM with `FIN`. 165 bytes for the five; 3955 bytes in all, 141 left in seven small pieces.
- **Measured** (`tests/test_sc_func.py`): with ten digits ln, eˣ, log and 10ˣ rounded right in every case, yˣ and ˣ√y at most one unit off. With guard digits yˣ, ˣ√y and 10ˣ lose up to two of thirteen digits (`99.99999999999` for 10², `8.000000000001` for 2³); ten digits show both exactly. Times with TICK: log 1.07 s, 10ˣ 0.83 s, yˣ 1.50 s, ˣ√y 1.64 s.
- **The test now sets the switch on the port of ROM 3 too:** the keys read it back from there before their last rounding, as the hardware wants; before, the ten-digit cases of step 2 ended with 13 digits.

## New in P1V3R56

**CALC7-10SC step 2: ln x and eˣ as keys of `/S+`, measured against Decimal.**

- **`asm/calc10e_sp.asm`, switch `SCI = 1`:** the keys `KLN` and `KEXP` at level 0 like √x. ln x = ln m + e · ln 10 with the pseudo division of step 1; eˣ reduced in fixed point (|x| mod 100, then ln 10 subtracted and counted, hundreds as 43 or 86 times ln 10 wrapping round 100), then the pseudo multiplication. A fixed-point register is a floating-point register with W = 254 for `FIN`. Inside always 13 digits; the switch is read back before the last rounding.
- **`tests/test_sc_func.py`** (both build scripts): 120 ln and 120 eˣ at random plus the edges. ln at most 1.00 unit of the 13th digit off (0.48 of the 10th), eˣ 2.00 (0.49); ln 0.71 s on average, eˣ 0.59 s, with TICK. 3790 bytes, 943 more than `/S+`, 306 left.
- **Found on the way:** the 4004's `SUB` takes the borrow inverted, so a two-nibble subtraction needs `CMC` between; the constant ln 10 packed by hand was wrong and is now generated like the table; a first eˣ with × and ÷ in floating point was 31 units off, the fixed-point reduction 2.
- **Stage A was estimated too low:** ln and eˣ alone took 943 bytes. The 306 left are for the f key and log, 10ˣ, yˣ, ˣ√y, π, %, Δ%; trigonometry goes to the 4040 successor (`docs/CALC7_10SC.md`).

## New in P1V3R55

**CALC7-10SC, the scientific stage: the concept and step 1, the core of ln and eˣ in 4004 code.**

- **`docs/CALC7_10SC.md`:** a 35-key layout with one gold shift key whose second meaning is always the inverse (after HP-35, HP-45 and HP-65), three zones, the ninth key column from Q8 of the 4003 chain, a second RAM bank chosen by `DCL` for the work registers. Why pseudo division: built from the existing operations one ln would take about 5 to 7 s (estimated from the measured times of √x 0.60 s, ÷ 0.36 s, × 0.24 s on `/S+`).
- **Step 1, measured** (`asm/sc_bench.asm`, `tests/test_sc_core.py`, in both build scripts): pseudo division `LNM` and pseudo multiplication `EXPR` with a table of fourteen constants ln(1 + 10⁻ᵏ), 16-digit fixed point. 150 + 150 cases digit for digit as the integer model in Python; the method's largest error 3.3 · 10⁻¹³; 329 bytes including the 112-byte table; ln of a mantissa 0.32 s on average (at most 0.44 s), eʳ 0.45 s (at most 0.59 s), without TICK.

## New in P1V3R54

**The board check measured on the 2.8B, and a log a person can read.**

- **Measured on the board** (first start of P1V3R52): GPIO 15/7 pulled up, 8/9 free; on the bus 0x20, 0x51, 0x5D, 0x6B; WHO_AM_I 0x05; verdict *recognised*. The pull-up assumptions of the check are now measurements on this board (`docs/BOARD_DETECTION.md`).
- **The log names what it found:** three lines `board check 1 chip / 2 pins / 3 I2C` - with the parts by name (TCA9554 expander, PCF85063 clock, GT911 touch, QMI8658 motion sensor) - and one verdict line *fingerprint Waveshare ESP32-S3-Touch-LCD-2.8B ... recognised*. Before, it was one line of raw values.
- **No more pull-up warning from ESP-IDF.** The scan bus was created without the internal pull-ups, and the driver warned about pull-up resistors - although the check had just measured the external ones. The scan bus now switches the internal ones on as well; they change nothing beside the external ones.
- **Without touch:** the GT911 is not part of the fingerprint. If it does not answer, the board starts, the verdict says *WITHOUT touch controller: display only*, and the screen shows a notice with the cause (flat cable, controller) instead of a keypad that does not react. PC test now 11 cases.

## New in P1V3R53

**The Windows build on GitHub runs through again.**

- **`py/mcs4_design.py`:** the designer test writes its design to the temporary folder and stored the firmware path relative to the repository. On GitHub's Windows runners the checkout is on drive D: and the temporary folder on C:, and Python cannot express a path on one drive relative to another (`ValueError: path is on mount 'C:', start on mount 'D:'`). Such a path is now kept absolute; the board analyzer reads both. The Linux job and a desk with everything on one drive never saw it.
- **`build.cmd`:** no "Press any key" on a CI runner. GitHub starts scripts with `cmd /c` as well, which looked like a double click; the variable `CI` now tells them apart.

## New in P1V3R52

**The touch firmware checks its board before it drives a pin; responsibility and eFuses stated; story 11 with a reading of the office.**

- **Board check at start** (`esp32/idf/mcs4_touch_28b/main/board_guard.h`, measurements in `board_ws28b.cpp`): chip and memory, then GPIO 15/7 and 8/9 read with the internal pull-down - the 2.8B has I2C pull-ups on 15/7 and none on 8/9, the 4.3B, 5" and 7B have their expander bus on 8/9 - then a read-only scan on 15/7 (TCA9554 at 0x20, QMI8658 WHO_AM_I 0x05). Until then no pin is driven; on a foreign board the pins stay inputs and the log names the reason. Reason: on the 4.3B and 5" the RGB clock of this firmware on GPIO 8/9 can reach a CH422G whose outputs switch loads up to 36 V (derived from Waveshare's tables). If a real 2.8B is refused, BOOT within five seconds starts it anyway. PC test with ten cases (`tests/board_guard/test_guard.cpp`, run by `tests/test_board_guard.py` in both build scripts). **Not yet run on the board** - the `board check:` line of the first start turns the pull-up assumptions into measurements.
- **`docs/BOARD_DETECTION.md`:** the risk, the start-up sequence, the Waveshare boards 2.8B, 2.8C, 4.3B, 5" and 7B side by side (from the documentation, not yet checked), and the owner's decisions: recognition at run time with a status per board, ESP Board Manager YAML as the source, fingerprints in the image, a later data package only signed, **no eFuses burned by us**, everything without Secure Boot, a reference build planned.
- **Responsibility** in the README (three languages) and on the flasher page: the .bin at your own risk, or build it yourself; no eFuses; Secure Boot and flash encryption are the operator's decision.
- **Story 11** gets the reading of the office: Taylor, the business calculator as a relic of accounting, floating point as one of the first disturbances of a divided working world - marked as the author's view.

## New in P1V3R51

**Story 14, the 141-PF listing after Intel's assembler, `TICKS` measured where it stands.**

- **Story 14 in `docs/FINDINGS.md`: the interpreter is the scheduler.** What the byte code gave CALC7-10E alone, what it gave once the calculator used the boundaries between its instructions, and the price.
- **`TICKS` measured where it stands:** during a root 20.9 % of the cycles, about 99 per step and 11 per call that only flips the toggle; what is left to gain inside the step is about 2 % of a root. It stays as it is; the next step needs an interrupt, a question for MCS40-Twin (`docs/SOROBAN_PLUS.md`).
- **`asm/busicom141pf_intel.lst`:** the 141-PF source laid out like the listings of Intel's MCS-4 assembler (location, object code, sequence number, source, symbol table), with twelve `/ MANUAL:` lines that tie labels to the *MCS-4 Users Manual* of February 1973 (Example 8 at the interpreter, the TEST pin at the drum, `FIN` tables, 4003 chains, the Seiko printer routine). New: `py/mcs4/intel_lst.py`, `asm/busicom141pf.refs.json`, `tests/test_intel_lst.py` (every byte against the ROM, the file current).
- Wording in FINDINGS: story 9 is now *Three implementations check each other*; the README in three languages counts fourteen stories.

## New in P1V3R50

**A steady display in the twin, current GitHub actions.**

- **Seven-segment displays of CALC7 and CALC7-10E in the twin:** a digit strobed within the last 1500 cycles (about three scan passes) is drawn at full brightness, and fades only after that. Before, every poll showed each digit at a slightly different brightness (86-100 % at full speed, down to 0 % at 10 %), which looked like scan flicker. A display that goes dark during a calculation still goes dark. In slow motion (1 % and below) the hold is off and the scan can be watched as before. Checked in a headless browser: at 100 % and 10 % every lit segment at 100 % brightness.
- **GitHub actions on their Node 24 versions** (checkout v6, setup-python v6, upload-artifact v7, configure-pages v6, upload-pages-artifact v5, deploy-pages v5). GitHub removed Node 20 from its runners in September 2026; the old versions still ran, forced onto Node 24, with a warning in every log.

## New in P1V3R49

**CALC7-10E/S+ on the boards, `TICKS` at half the price.**

- **The FIRMWARE button** of the CALC7-10E board steps through three ROMs - CALC7-10E, CALC7-10E/S, CALC7-10E/S+ - in the twin and on the touch board. On /S+ the touch board passes a key on while the calculator computes, as soon as the firmware waits for one: a digit typed during a root is kept and taken after it. The console names the ROM, the load view follows its scan loop.
- **`TICKS` every second instruction** (a toggle in FLG 14 that leaves the carry alone): machine cycles root 123 %, division 128 %, multiplication 169 %, addition 162 % of native (before: 139-210 %); a key held 43 ms is still caught.
- **The C++ board model** runs /S+ (`calc_host --fw calc10e_sp`, `cpp/calc10e_sp_rom.h` from the build); `tests/test_twins.py` compares Python and C++. The twin server and the touch interface on the PC test the three ROMs and the kept key.
- **Shorter tests:** fewer random cases for the SOROBAN+ arithmetic and key sequences.
- `docs/SOROBAN_PLUS.md` opens as what it is: a small architecture workshop from a time when every byte and every cycle had a price.

## New in P1V3R48

**SOROBAN+: the property the 141-PF was built on - the 4004 between two instructions.**

- **`TICKS`** (`asm/calc10e_sp.asm`, `TICK = 1`, the default): between two byte code instructions and in each turn of the long inner loops, one display position is lit from the display buffer and the key columns are read. A key typed during a calculation is kept and taken afterwards; the key that started the calculation is not taken twice. Between two instructions only R0 R1, the carry, R7 and R8-R15 are alive; `TICKS` uses R2-R6 and saves only the IP and the carry.
- **Measured** (`tests/test_sbplus.py`): a 5 typed during a root is kept (CALC7-10E loses it), the display shows the old number meanwhile (CALC7-10E: dark); every key sequence still the same as CALC7-10E. Cost: 216 bytes (2838 against 2622 with `TICK = 0`) and time - root 139 %, division 150 %, multiplication 210 %, addition 194 % of native.
- **The finding** (`docs/SOROBAN_PLUS.md`): the 141-PF's interpreter is also its scheduler - one pseudo instruction per pass, the keys in between, in step with the printer drum, on a processor without interrupts. Our calculators did not ask for that, so the balance measured the method without its strongest property. In 4004 code the same would need a call with a register save in every inner loop; the byte code offers one place where the registers are free.

## New in P1V3R47

**SOROBAN+ complete: the keys as byte code measured, and the balance - native speed, 4.8 % larger.**

- **The keys as byte code** (`asm/calc10e_sp.asm`, `KEYS = 1`): `+ - X /`, `1/X`, `SQRT`, `X^2`, `X<>Y`, `RDN`, `LASTX`, `ENTER`, `CLX`, `STD`. `CALL` lets a key's byte code call a function in byte code (IP in FLG 14/15, `END` returns); `MOV X,Y` reads its operand with `FIN` straight from the IP. The helpers the byte code reaches (`ENTCV`, `ERRQ`, `LIFTQ`, `SETL`) keep off R0 R1.
- **Measured** (`tests/test_sbplus.py`): both builds the same as CALC7-10E on every key sequence. Keys in 4004 code: 2622 bytes; in byte code: 2710 - the byte code is a third of the 4004 code again, but entries and once-used routines cost more. `KEYS = 0` is the default.
- **The balance** (`docs/SOROBAN_PLUS.md`): CALC7-10E 2503, CALC7-10E/S 2735 (+9.3 %), CALC7-10E/S+ 2622 (+4.8 %) at 93-107 % of the native time. Planning the interpreter in halved the overhead and reached native speed; it did not make this calculator smaller. Rule five: byte code competes with the machine code's own subroutine calls, and those are short - it wins only where instructions are reused many times (the HP-35 class, step 5).
- **The tests run shorter:** the frozen studies of CALC7-10E/S with fewer random runs.

## New in P1V3R46

**SOROBAN+ phase 3, step 1: CALC7-10E/S+ runs as a whole calculator.**

- **`asm/calc10e_sp.asm` is the whole calculator now:** the 4004 code of CALC7-10E - scan, keys, entry, stack, display formats - on the SOROBAN+ architecture, with the arithmetic of phase 2 as byte code. The port touched 46 calls of a primitive (registers in 1P/2P instead of 0P/1P) plus `RNDK` and `MEMR`. The rule: R0 R1 belong to the IP in all code the byte code can reach.
- **Measured** (`tests/test_sbplus.py`): 44 key sequences in both switch positions - display, X Y Z T, LAST X, the memories and the error flag identical to CALC7-10E. Firmware 2622 bytes against 2503 (+119, the arithmetic of phase 2; the rest is still the same 4004 code).
- **Next (step 2):** the keys, the stack, the prefixes and the display formats as byte code - where the calculator repeats itself and the bytes have to come back.

## New in P1V3R45

**SOROBAN+ phase 2: the arithmetic of CALC7-10E, planned in - same results, native time, still more bytes.**

- **`asm/calc10e_sp.asm`:** the whole arithmetic layer of CALC7-10E in SOROBAN+ - primitives on 1P/2P (subtraction in place, a compare without store), FIN with rounding and the switch, and root, division, multiplication, addition and subtraction as byte code with families (`TSTZ #`, `CLR #`, `SHL #`, `SHLK #`, `SHLD #`, `FIN #`, `LDA #`). The IP lives in R0 R1; no native code touches it.
- **Measured** (`tests/test_sbplus.py`): 600 random cases, both switch positions, zero, negative numbers, division by zero - result register and error flag identical to CALC7-10E in every case. The layer: 1051 bytes against 932 native (+119; CALC7-10E/S: +186). Machine cycles: root 98 %, division 93 %, multiplication 106 %, addition 107 % of native - the leaner primitives, not the method, take it under 100 %.
- **The finding** (`docs/SOROBAN_PLUS.md`): the planned-in layer halves the extra bytes of the retrofit and brings the time to native level, but the arithmetic alone cannot make the calculator smaller - its few functions share little, and the addition is straight code. Phase 3 (keys, stack, entry, display formats) has to win the bytes back; the expected range is now 2300-2600 bytes against 2503.

## New in P1V3R44

**SOROBAN+ phase 1: the interpreter planned in from the start - and two fixes on the touch board.**

- **SOROBAN+** (`docs/SOROBAN_PLUS.md`): the lesson of the balance applied - CALC7-10E/S+, the calculator written as byte code from the first byte. Phase 1 is the skeleton, measured: the IP in R0 R1 as in the 141-PF (fetch `FIN`, `ISZ`, `JUN`), the primitives on 1P/2P, and **families** - the register in the opcode's low nibble, one `NOP` per register into a shared body (`asm/sbplus_bench.asm`).
- **Measured** (`tests/test_sbplus.py`, on every build): the division core as 4004 code, fine and medium byte code, identical and exact on 120 random operands. Interpreter 14 bytes (CALC7-10E/S: 63), each instruction adds 12-13 machine cycles (26-38), 3.9 bytes per opcode with bodies (about 10). Division core fine 119 %, medium 104 % of native.
- **The assembler** binds families: `OP SUB # = FSUB`, and refuses a register without an entry (`docs/VM141_ASM.md`, `tests/test_soroban_asm.py`).
- **Touch board, CALC7-10E:** the next key is taken as soon as the calculation is over (scan loop reached, debounce done) instead of after the fixed 0.65 / 0.86 s - fast typing on CALC7-10E/S no longer feels slow. The FIRMWARE button takes a tap that lands low, on the footer line below it (the console showed y 606-635). Both tested on the PC.

## New in P1V3R43

**SOROBAN step 4: CALC7-10E/S on the boards.**

- **CALC7-10E/S is the second ROM of the CALC7-10E board,** chosen with the button **FIRMWARE** in the keypad, below the rounding switch - in the twin (`/b/calc10e`) and on the touch board (*10E* / *10E/S*). Like a power-on with the other ROM; the switch stays. The twin's code view, log and load meter follow the firmware; the touch board names it in the info line and logs the change (`switch: CALC7-10E firmware CALC7-10E/S (SOROBAN byte code) - restarted`).
- **The C++ board model** runs it too (`calc_host --fw calc10e_s`, `cpp/calc10e_s_rom.h` from the build); `tests/test_twins.py` compares Python and C++ on 30 key sequences. `Cpu::setRom()` swaps the image.
- **The pause after a function key** is 0.86 s for CALC7-10E/S (0.65 s for CALC7-10E), because its root takes up to 0.68 s.
- **Tests:** the twin server (firmware button, root and 1 ENTER 3 / 3 * in byte code, the switch stays), the touch interface on the PC (button, the same results, screenshot `touch_calc10e_s.png`).
- `docs/SOROBAN.md`: step 4; `docs/ESP32_S3_TOUCH_28B.md`: the button and its console line.

## New in P1V3R42

**SOROBAN step 3 done: the small keys measured, and the balance.**

- **The small keys as an experiment** (`KEYS = 2`): `ENTER`, `CLX`, `STD` in byte code, bit for bit the same as native - and twice the bytes (38 native, 94 in byte code). The default stays `KEYS = 1`; number entry, the display formatter and the prefix keys stay native by the same measured rule.
- **The balance** (`docs/SOROBAN.md`): 773 bytes of 4004 code became 176 bytes of byte code (4.4 : 1); with interpreter and routines the firmware is 2735 bytes against 2503 native (+9 %). Functions take 107-122 % of native time, keys 109-151 % (milliseconds). Our instructions are reused as often as Busicom's (2.0 against 2.1 uses per opcode, counted in both); the difference is the cost of entering one - about ten bytes each here, 99 entries in one page there. Four rules, each measured. Where SOROBAN should pay: the functions of the HP-35 class (step 5).
- **The assembler** counts how often each instruction is used (for the balance). The register operand is read by one shared helper (`SBARG`).
- **The tests run faster:** the frozen studies run every fourth key sequence; `tests/test_soroban.py` takes about 85 s instead of 125 s.

## New in P1V3R41

**SOROBAN step 3, stage 5: the first keys in byte code - a program that calls programs.**

- **Seven keys are SOROBAN byte code** (`asm/calc10e_s.asm`, `KEYS = 1`): `+ - X /`, `1/X`, `SQRT`, `X^2`, `X<>Y`, `RDN`, `LASTX`. They run at subroutine level 0 and end with `SHOW`; `JENT` and `JERR` branch on an error.
- **`CALL`:** a key's byte code calls a function that is byte code itself (`CALL OP`, `CALL FDIV`, `CALL FMUL`, `CALL FSQRT`); the IP waits in FLG characters 12 and 13.
- **Register operands:** `MOV X,Y` is two bytes, one routine for every pair. The assembler binds it as `OP MOV %,% = R_MOVE` (`docs/VM141_ASM.md`, `tests/test_soroban_asm.py`).
- **Measured** (`tests/test_soroban.py`): a new test runs every key from its entry to the display on 400 random stacks and compares the whole RAM with native - identical. Firmware 2732 bytes against 2689 with the keys native (+43): the byte code is a third of native (65 against 202 bytes), the infrastructure - CALL, register operands, entries, dispatch - costs as much again, once. A key takes 109-150 % of native machine cycles, a few milliseconds.
- **The pages are full:** ROM 15 239 of 256, the dispatch page 249. The next keys need a second byte code page with its own fetch, as the 141-PF has. The grain study stays frozen as measured: fine and coarse build with the keys native.

## New in P1V3R40

**SOROBAN step 3, stage 4: addition and subtraction in byte code - straight code does not shrink.**

- **`FADD` and `FSUB` are SOROBAN byte code** (`asm/calc10e_s.asm`); `FSUB` is `NEG B` before `FADD`. The native 217 bytes in ROM 5 became stubs and routine bodies. New instructions: `NEG B`, `ALIGN A,B`, `TSGN`, `ADD A,B` (now in all grains), `SUBS C,B`, `SUB C,B,A`, `SIGN C,B`, `CLR S`, `FIN A`, `MOV C,A`. Two byte code tails are shared with the root.
- **Two forms, measured:** `ADDSEQ = 0` (default) does the alignment in one instruction, `ADDSEQ = 1` spells it out in six. Firmware 2689 against 2696 bytes, addition 122 % against 132 % of native, 0.05 s at most either way.
- **Measured on every build** (`tests/test_soroban.py`): five functions, three grains and the spelled-out form, bit for bit the same RAM as native - with exponents close together, exact cancellation and the last digit different; 30 key sequences identical.
- **The finding** (`docs/SOROBAN.md`, stage 4 and the survey): for the first time a function costs bytes, +37. A routine used once costs about five bytes per instruction boundary. Rule two: byte code pays for decisions and reuse, not for straight sequences.

## New in P1V3R39

**SOROBAN step 3, stage 3: the multiplication in byte code - and a survey of the grain.**

- **`FMUL` is SOROBAN byte code** (`asm/calc10e_s.asm`). The multiplication by zero shares the division's end.
- **Three grains, one source:** `GRAIN = 0` fine (one routine per elementary step), `1` medium (one routine per inner loop: `CSUB A,B`, `MACK C,A`, `CODD C,D`), `2` coarse (one routine per result digit, Busicom's way: `QSTEP`, `DSTEP`, `MSTEP`). The coarse and medium routines are the native loops, moved and not improved, so the measurement shows the method and nothing else.
- **The assembler learned conditional assembly:** `IF a = b`, `IF a <> b`, `IF a`, `ELSE`, `ENDIF`, nested; `Assembler(defines)` overrides an `EQU` constant (`docs/VM141_ASM.md`, `tests/test_soroban_asm.py`).
- **Measured on every build** (`tests/test_soroban.py`): all three grains bit for bit the same RAM as native in 200 random cases per function (root, division, multiplication; zero, negative numbers, division by zero), 21 key sequences identical. Firmware 2661 / 2652 / 2650 bytes against 2503 native. Machine cycles fine 133-170 %, medium 107-116 %, coarse 103-111 %. Longest root 0.86 / 0.68 / 0.66 s against 0.64 s native. Every byte code instruction costs about 30 machine cycles.
- **Medium is the default now.** `docs/SOROBAN.md` has the survey: usability (the time at the keys, the board pause) against purism (readable byte code, general routines), and the rule that comes out of it: what runs per attempt belongs in machine code, what runs per digit in byte code.

## New in P1V3R38

**SOROBAN step 3, stage 2: the division in byte code - and the routines start to share.**

- **`FDIV` is SOROBAN byte code** (`asm/calc10e_s.asm`): 34 bytes instead of 94 bytes of 4004 code. It reuses the root's routines and adds what the root did not need: `SUB A,B`, `ADD A,B`, the exponent arithmetic (`WLD A`, `WHI`, `WSB B`), the sign (`SGNX`, `SIGN C`), `RND0`, `FIN C`, `MOV A,C`, `TSTZ B`, `CLR A`, `CNT 15`, `SHLK C`. The root's `WLD A` became two general instructions (`WLD A`, `W128`).
- **Tidied:** routines that differ only in the register share their tail; long routines keep only a jump in the dispatch page (ROM 7), their bodies moved to ROM 6 where the native division was. 44 opcodes, the dispatch page still has room.
- **Measured** (`tests/test_soroban.py`, `docs/SOROBAN.md`): bit for bit the same RAM as native in 300 random divisions (zero, negative numbers, division by zero and its error flag) and 300 roots; 16 key sequences with the same display, 5 of them new with division. Whole firmware 2670 bytes against 2503 native; converting the division alone cost **+30 bytes** (the root alone had cost +137) - each function costs less than the one before. Machine cycles: root 133 %, division 147 % of native; longest division 0.55 s.

## New in P1V3R37

**SOROBAN step 3, stage 1: where the pseudo IP lives - measured.**

- **The IP moves into RAM** (`asm/calc10e_s.asm`): FLG, characters 14 and 15, which nothing else in CALC7-10E uses. In step 2 it lived in R8 R9, but FIN keeps the rounding digit there and FSUB, FMUL and FDIV use them too - for the whole calculator they are not free. The root's end, which had to leave the byte code itself, is now four general instructions (`RDIG C,B`, `POS B`, `FIN B`, `MOV A,B`).
- **Two pages:** routines and dispatch (`JIN`) in ROM 7, where the native root was; fetch (`FIN`) and byte code in ROM 15. A conditional branch takes one step more to the other page.
- **Measured** (`tests/test_soroban.py`, `docs/SOROBAN.md`): still bit for bit the same RAM as the native root in 400 cases (the IP's two characters excepted) and the same display in 11 key sequences. The price of the IP in RAM: 308 bytes instead of 255 (interpreter 62 instead of 21), 132 % of the native machine cycles instead of 114 %. The longest root takes 0.86 s instead of 0.65 s - longer than the pause the board model allows after a function key; the test now waits for the result, and step 4 must lengthen the pause.

## New in P1V3R36

**Repair: release 35 of P1V3 crashed on the touch board at every start.**

- **The fault** (`memlog.cpp`): the new balance line "drivers and draw buffers" had 11 `%s` placeholders and 10 arguments - the PSRAM low mark was missing. `printf` read an eleventh pointer that was not there (`LoadProhibited`, address 0), the board restarted and crashed again. The build did not warn: `ESP_LOGI` does not check its format. Found on the board by the user, in the console of the web flasher.
- **The fix:** the argument is there, and every line of the memory log is now formatted through a function the compiler checks (`__attribute__((format(printf, ...)))`), then logged as one string. The touch firmware is compiled with `-Werror=format`: a format that does not match its arguments now stops the build - tried with a deliberately wrong line.
- The first measured number came out of the crash anyway: after the drivers and the draw buffers, **68 KB** of internal RAM are free (largest block 31 KB). Up to release 34 of P1V3 the interface then took all of it.

## New in P1V3R35

**The touch board's internal RAM gets its reserve back - and the console shows memory in the wide sense.**

The memory log of R34 found it on its first run, on the board: **7 KB internal RAM free at the start, 0 KB at the lowest** after switching to the 141-PF. The board kept working because ordinary allocations fall back to PSRAM, but anything that needs internal RAM by name - DMA buffers, driver objects, a task - would have failed. The cause, derived from the configuration: `CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL=16384` sends every allocation up to 16 KB to internal RAM first, and LVGL takes hundreds of small pieces for objects, styles and texts; with the two draw buffers (2 x 75 KB, internal on purpose) nothing was left.

- **Internal RAM by phase** (`main.cpp`): the limit is a start value, not fixed at build time - ESP-IDF applies it with `heap_caps_malloc_extmem_enable()`, and the firmware may call that again. Drivers and draw buffers keep it (internal first, as needed); before the interface is built the limit goes to 0, so LVGL's pieces go to PSRAM first. The draw buffers stay at 80 lines, drawing is not slowed down. Task stacks and DMA memory are not affected. **Not yet measured on the board** - the next console log shows what it brought.
- **Memory in the wide sense** (`memlog.cpp`): once the flash (chip, app partition, image and its share); after the drivers and draw buffers, after the interface and at the start a balance of internal RAM, DMA-capable RAM, PSRAM (each with free, total, largest block and low mark) and RTC RAM; the stacks of the three tasks (main, mcs4, sound: bytes never used) at the start and at every rest. Warnings: a new low of internal RAM (4 KB) or PSRAM (64 KB), internal RAM tight, a stack within 512 bytes of its end.
- `docs/ESP32_S3_TOUCH_28B.md`: the console section describes all of it.

## New in P1V3R34

**SOROBAN runs: the square root of CALC7-10E as byte code, measured - and the memory in the console.**

- **Step 1, the assembler** (`py/mcs4/asm.py`): targets by name. `VM BUSICOM141` (and `VM BUSICOM141 4`) is the 141-PF's fixed table, the same bytes as `VM 1` / `VM 4`. `VM SOROBAN` takes its table from the source: `OP ADD A,B = R_ADDAB` binds a mnemonic to a native routine, `OP JNC @ = R_JNC` a branch; the opcode is the low byte of the routine's address, and when the routine moves, its opcode moves with it. Refused: a mnemonic without a binding, a missing routine, routines of one table in two pages, a branch target in another page, a branch without its target, a mnemonic bound twice; a binding no byte code uses is reported. `tests/test_soroban_asm.py`. The assembler page highlights the new words.
- **Step 2, CALC7-10E/S** (`asm/calc10e_s.asm`): CALC7-10E with its square root as 41 bytes of SOROBAN, interpreted from ROM 15 - interpreter 21 bytes, 27 routines 189 bytes, entry 4 bytes; 255 in all against 171 native. The root itself shrinks about 4 : 1, as Busicom's did; alone it costs 84 bytes more, because its routines serve only it so far. 14 % more machine cycles. `tests/test_soroban.py`: on 400 random operands (both switch positions, zero, negative) the whole RAM is identical after both roots and the result exact; eleven key sequences show the same display on both. A register finding: the pseudo IP in R8 R9 collides with the rounding digit, so the last step ends the byte code itself. `docs/SOROBAN.md` has the numbers. Not yet in the twin's firmware list or on the touch board - that is step 4.
- **Touch firmware, memory in the console** (`memlog.cpp`): a balance at start and with every firmware change; a warning when the lowest free internal RAM falls by more than 4 KB, or when it gets tight (under 32 KB, or no block of 16 KB); a line each time the board goes to sleep or dozes, compared with the last rest - a leak shows from rest to rest. No line per key: LVGL takes and returns a few bytes with every new text. Described in `docs/ESP32_S3_TOUCH_28B.md`.
- `docs/ESP32_S3_TOUCH_28B.md`: "a release older than release 30 of P1V3" - the version bump had turned a historical reference into the current release.

## New in P1V3R33

**`demo.html` keeps the 4004's real time on phones.**

A reader on Reddit found the demo "VERY slow on mobile", normal on the desktop. Measured in Chrome with the CPU slowed down 12 times (a modest phone), the 4004 reached only 39 % of its real time, at 20 times 36 %. The emulation itself was never the problem; the ledger was:

- every frame rewrote all rows not yet checked off - hundreds - instead of the few that changed. Now only new rows and rows checked off since the last picture are written, new rows in one batch from a template, and while the 4004 runs the ledger is drawn about 8 times a second;
- reading the scroll position right after writing rows made the browser lay out the whole table each time. The position is now read in the scroll event, and the box scrolls at the start of the next frame;
- a slow device now draws fewer frames instead of running a slower 4004: each frame catches up on up to 0.4 s of 4004 time (was 0.1 s). The drum lamps are touched only when the sector changes.

Result in the same measurement: 92 % at 12 times, 89 % at 20 times, 100 % at 6 times. The proof is unchanged - the page check still finds 1712 of 1712 steps identical.

## New in P1V3R32

**Intel's manual of 1973, read with the twin - and a console that records what was tested.**

- **`docs/FINDINGS.md`, story 13 "The manual that knew the calculator":** Example 8 of Intel's *MCS-4 Users Manual* (February 1973, p. 42), *Interpretive Mode*, describes the 141-PF's interpreter to the address without naming Busicom - `FIN` and `BBL` at the start of a ROM chip, 254 bytes left, `JIN` dispatch, `JMS` to address 0. In the 141-PF that is `PSFETCH` at 300H; three more bytes fetch branch targets, 251 remain. The chapter's other examples are the 141-PF's building blocks in general form, and the program library (p. 50) lists a subroutine for a Seiko printer - the 141-PF prints on a Shinshu Seiki Model 102. Marked measured, derived and open; what only follows from the hardware (16 digits, BCD in RAM) is said too.
- **References where they belong:** `BUSICOM_141PF.md` (the machine inside the machine; the printer; sources), `VM141_ASM.md`, `SOROBAN.md` (Intel taught the method; the library's Chebyshev routines for sine, cosine, arctangent, exp and ln). READMEs: thirteen stories.
- **Touch firmware, console:** the start line says what it is - `start: CALC8 (the default - nothing is stored in flash; changes are logged below)` instead of "running: CALC8 selected" - and every change on the screen writes a line: `firmware: CALC7-10E`, `switch: CALC7-10E 10 DIG`, `switch: 141-PF engine VM ...`, `switch: 141-PF DP 2, round FL`. The USB log becomes a record of a hardware test.

## New in P1V3R31

**Ready for visitors: phones, the flash steps, a calm deployment.**

- **Phones** (`web/index.html`, `web/demo.html`): on a 390-pixel screen both pages could be pushed sideways - cards in a grid never got narrower than their longest line (a `git clone` command), the register table of the ledger and the tables of the background section were wider than the screen. Grid cards may now shrink; long lines and wide tables scroll in their own box. Checked in a browser in all three languages, desktop and phone.
- **Flash steps** (`demo.html`, en/de/ja; `docs/ESP32_S3_TOUCH_28B.md`): the board restarts by itself after flashing - unplugging is needed only if it does not (a loose cable, say). "Erase device" is needed only when everything else must go, such as the first install over the factory firmware; for an update of MCS4-Twin it can stay off, the firmware keeps no data in flash.
- **Start screen:** "the first commercial microprocessor" instead of "the first microprocessor".
- **Pages workflow** (`.github/workflows/pages.yml`), hands off: a new push waits for a running deployment instead of cancelling it; if GitHub fails during the deployment, the job waits a minute and tries again; every attempt uploads under its own name, so "Re-run jobs" works too; at the end it reads the live page and the firmware manifest and turns red - with a mail from GitHub - if they do not show this release within five minutes. The action versions stay as they were; moving them to Node 24 follows separately.
- README: "switch between the firmwares" (there are more than three now).

## New in P1V3R30

**On a computer the board stays reachable.**

- **Touch firmware** (`board_ws28b.cpp`): after 10 minutes the board went into light sleep, and the ESP32-S3 cannot keep its USB Serial/JTAG port alive in light sleep - ESP-IDF switches its pads off, the computer loses the board, and the web flasher found no port until someone touched the screen. Now the board asks `usb_serial_jtag_is_connected()` (a host sends USB frames every millisecond; a charger or power bank does not): on a computer it only dozes - picture and backlight off, the same looks for a finger and for motion, the port stays open; on a charger it sleeps as before. The BOARD tab counts the dozes.
- **`docs/ESP32_S3_TOUCH_28B.md`:** the sleep section and the browser flashing say so.

## New in P1V3R29

**Every byte by hand - and the binding written down.**

- **Column 16 of the drum, precisely** (`docs/BUSICOM_141PF.md`, `py/mcs4/board_141pf.py`): it is empty and has no hammer. On our paper strip columns 17 and 18 are two letters wide, so the M of the single character M+ stands where one might look for column 16. Found by the project owner on the step-by-step page.
- **The 1971 handwork** (`docs/BUSICOM_141PF.md`, "Every byte by hand"; `docs/FINDINGS.md`, story 12): byte code does not say which interpreter it needs - `51` is a shift only because its routine starts at 151H. Shown from the ROM: the two-instruction fetch, one routine with three entry points one `INC` apart, one-byte branch targets in the page, `JMP` as `CMC; BBL 1`, the carry as the next condition, the whole calculator in one `FIN` page.
- **Targets** (`docs/VM141_ASM.md`, `docs/SOROBAN.md`): the plan to name the interpreter - `VM BUSICOM141` with its fixed table as now, `VM SOROBAN` with each opcode bound to its routine in the source (`OP`) and checked on every build. SOROBAN continues the grammar and names of our 141-PF mnemonics (`MOV`, not `COPY`). The landing page says it in one sentence (en/de/ja).

## New in P1V3R28

**One keyboard for CALC7-10E, and the design of SOROBAN.**

- **Twin, CALC7-10E** (`py/mcs4/twin_page.html`): the keypad of the touch board - FIX SCI STD STO RCL on top, then the functions, ENTER wide, the operations down the left, 0 wide, CLR and LAST x on the right - and the rounding switch as a key in the corner instead of a row above the keypad. Twin and board now have the same layout.
- **`docs/SOROBAN.md` (new):** SOROBAN, our calculator language after Busicom's method of 1971 - the logic as byte code, the 4004 as its interpreter, the opcode as the address of its routine. Dedicated to Masatoshi Shima and Busicom; it carries no person's name. Design, draft instruction set, how it is built (a second firmware CALC7-10E/S next to CALC7-10E, results identical) and checked, and the estimate before the work: 600 to 1000 bytes of the 2503 freed, 10-30 % more time per key. Linked from `docs/CALC7_10E.md` and the README.

## New in P1V3R27

**CALC7-10E on the touch board.**

- **`cpp/calc10e_board.hpp` (new):** the board of the scientific RPN calculator in C++ - two cascaded 4003, fourteen multiplexed digits, 31 keys in an 8 x 4 matrix, the rounding switch on ROM 3 - following `py/mcs4/board_calc10e.py` line by line. `cpp/host_main.cpp` runs it (`--fw calc10e`, `--switch 1`); `tests/test_twins.py` compares Python and C++ in 60 runs (30 key sequences, 4004 and 4040, both switch positions): display, registers, RAM, cycles and load identical. `cpp/calc10e_rom.h` comes from the assembler like the others (`build.sh`, `build.cmd`).
- **Touch firmware:** a fifth button *7-10E* between CALC7 and 141-PF. Fourteen seven-segment digits with afterglow (`leds.cpp` now draws nine or fourteen), 31 keys in five columns - functions on top, ENTER wide, operations down the left - and the rounding switch *ROUND GUARD / 10 DIG* in the corner; the same in landscape, with the load view putting + - x / down to their own key (RPN computes at once). The key font has ² ↓ ↔ in addition (`font_keys_22.c`, lv_font_conv 1.5.3).
- **`tests/touch_ui`:** CALC7-10E by finger - all 31 keys, √2, 1 ENTER 3 / 3 x with guard digits and with ten digits only (.9999999999), 1/0 gives Error with one signal, landscape and swipe order. New pictures `touch_calc10e`, `touch_landscape_10e`.
- **Docs and texts:** `docs/ESP32_S3_TOUCH_28B.md` (a section on CALC7-10E, the picture, swipe order), `docs/CALC7_10E.md`, the READMEs (en/de/ja), the landing page (touch section, status), the start screen ("next to four design studies").

## New in P1V3R26

**The build brings its own browser test along.**

- **`py/mcs4/hosttools.py`:** besides the C++ compiler and Node.js it now makes sure there is a browser for the page test of `demo.html`. It installs Playwright (Python package, `pip --user`, or into the virtual environment the build runs in) and drives a browser that is already there - Microsoft Edge on every Windows, or Google Chrome - so nothing big is downloaded. Only without either it fetches Playwright's own Chromium (about 150 MB); on Linux with the system libraries it needs (`playwright install-deps`, as root directly or through sudo). The browser that works is remembered in `build/browser.txt`. Where Playwright cannot be installed, the reason is printed.
- **`tests/test_demo141.py`:** the page check uses that browser and names it in its line.
- **`docs/CPP_COMPILER.md`:** the table "Installed by the build" has a column for the browser.

## New in P1V3R25

**The start screen tells the truth again.**

- **The chip, redrawn after top views of the real C4004 with grey traces:** wide grey bands under the glaze, one from every pin to the lid, separated only by thin white lines that sweep round to the lid at both ends; side-brazed gold leads with wide pads; the gold lid in the middle, stamped C4004; the light pin-1 dot. Still an own drawing, no photograph, no logo.
- **Touch start screen** (`esp32/idf/art/draw_splash.py`, `img_splash.c`): the red line "What follows is not the 141-PF but a design study." dates from before the 141-PF ran on the board. It now reads "Its program of 1971 runs on this board, next to three design studies." The pictures on the landing page and in the docs are taken anew from the firmware; `docs/ESP32_S3_TOUCH_28B.md` says the same.

## New in P1V3R24

**From the browser to the board, shown.**

- **Boot log in the browser:** a picture of the console that ESP Web Tools opens after flashing (Logs & Console) - the ESP32's ROM and boot loader with the partition table. On the landing page under the touch pictures (`web/flash_console.jpg`, caption in en/de/ja), in the flash card of `demo.html`, and in `docs/ESP32_S3_TOUCH_28B.md` as a new section 0 "The quick way: flash from the browser" (`docs/images/flash_console.png`), with the note that the browser flasher keeps no backup. `firmware/README.md` points to it.
- **Firmware:** a third boot line after version and copyright: `Busicom 141-PF of 1971, engine 4004 | VM - https://github.com/artkeller/MCS4-Twin`, so whoever reads the console finds the project.

## New in P1V3R23

**The proof page holds when you hurry.**

- **`web/demo.html`:** starting a second example while the 4004 was still at work on the first turned the ledger red. Not a difference between the machines: each example sets its own decimal point and rounding switches at once, the VM had already computed the first example's keys with the old ones, and the 4004 then computed them with the new ones. Now every key carries the switch positions it was pressed with, and the 4004 gets them when the key goes down. The same holds for a switch moved by hand while the 4004 works. A new example on an idle machine starts a fresh ledger, also after a difference.
- **`tests/test_demo141.py`:** a page check in a headless browser (Playwright with Chromium, skipped with a note if missing): three examples started one after another while the 4004 is busy, plus a switch moved - every step identical, both tapes equal.

## New in P1V3R22

**The office in the keys.**

- **`docs/FINDINGS.md`:** an eleventh story - how the 141-PF saves strokes in the office: M=+ and M=- end a product and book it into memory in one stroke, RM and CM are the memory's sub total and total, 00 types two zeros. Measured on the twin with an invoice of three lines; M=+ after an addition is marked open.
- **READMEs (en/de/ja):** "eleven short stories".

## New in P1V3R21

**What we found, told as short stories.**

- **`docs/FINDINGS.md` (new):** ten short stories from the deep end - the calculator inside the calculator, 251 + 31 bytes, two machines with one state, our own mnemonics, two calculators in one program (M+), 13 digits where the manual prints 14, timing as part of the function, the key that counts twice, three implementations that keep each other honest, and the browser flasher. Each is marked measured, derived or open, and prior work (Kintli et al. 2009, The Chip Letter 2022, Veniamin Ilmer) is credited.
- **READMEs (en/de/ja):** link to the findings under the 141-PF news.

## New in P1V3R20

**The 4004 chapter, rounded off: our assembler writes Busicom's byte code.**

- **Directive `VM` in `py/mcs4/asm.py`:** between `VM 1` (opcodes of page 1, the calculator) or `VM 4` (page 4, the square root) and `VM OFF`, every line is a pseudo instruction in our own mnemonics - one byte, or two for a branch with its target, which must lie in the same page. Two opcodes with the same meaning are told apart by `=code` (`MOV DIVD,WORK =0A9H`). Unknown instructions, targets in another page and false aliases are refused.
- **`asm/busicom141pf.asm`:** the 251 + 31 bytes of pseudo code are no longer `DB` lines but Busicom's program in our mnemonics, with labels at every jump target and the keys noted at every entry. The disassembler writes it that way (hints `"vm"`), and the source assembles back to the original 1280 bytes. `tests/test_disasm.py` checks that, the 282 pseudo-code bytes on their own, and the refusals.
- **Assembler page:** a fifth tab BUSICOM141PF with the whole ROM; the pseudo code is highlighted in its own colour as "141-PF pseudo code - our own mnemonics". Also on GitHub Pages (`asm/`).
- **`docs/VM141_ASM.md` (new):** the directive, the encoding (the opcode is the address of its routine), branches, aliases, an example from the ROM, and where it goes next (MCS40-Twin).
- **One mnemonic renamed:** `SHR RESULT/14` is now `SHR RESULT,M14` - the slash starts a comment in our assembler syntax.
- **Landing page:** the VM section links to the pseudo code in the source. `docs/BUSICOM_141PF.md` no longer compares running times.

## New in P1V3R19

**Our mnemonics are marked as ours.**

- `demo.html`: above the registers of the ledger, a box "OWN MNEMONICS by MCS4-Twin (Thomas Walloschke, 2026)": the ROM gives Busicom's opcodes no names, ours are derived from the ROM and checked by measurement, the 2009 annotated listing (4004.com) names them differently, and no assembler or syntax highlighter knows them - with a link to the opcode table.
- Landing page: the same note under the genome strand, whose tooltips show the mnemonics.
- The opcode table (`docs/BUSICOM_141PF_VM.md`), the pseudo listing and the twin's 141-PF page already said so.

## New in P1V3R18

**`demo.html`: a printer you would believe, and its sound.**

- **Paper:** each machine now has a narrow roll of exactly 20 print columns coming out of a dark printer housing - larger type (21 px), paper texture, darker edges, the top fading as if it rolls on, a slot at the bottom. Before, the lines sat on the left of a wide white field.
- **Sound, on by default:** every hammer stroke of the 4004 clicks, and the paper rasps when it advances one line. Browsers start audio only after a user action, so it begins with the first key. The button reads "sound on / off". The VM side stays silent - it has no printer mechanics.

## New in P1V3R17

**The touch board pictures show the current release - and stay current.**

- The pictures of the touch board in `docs/images/touch_*.png` and on the project page (`busicom141pf_touch.png`, `vm141_touch.png`, `touch_landscape.png`, `touch_splash.jpg`) were screenshots of older releases - the 141-PF still without the 4004 | VM switch, P1V1R39 in the corner. They are now taken from the PC test of the touch interface (`tests/touch_ui/run.sh`, the real LVGL interface on the PC).
- `packaging/touch_pictures.py` (new) does this on every `build.sh`: the pictures can no longer fall behind the firmware.

## New in P1V3R16

**The project page on GitHub Pages, put right.**

- **Board cards:** on GitHub Pages (no twin behind it) each card now opens the description of exactly that board - Acts 1-4 of the design study, in the page's language - and the Busicom 141-PF opens `demo.html`, where it runs in the browser. A note above the cards says so. In the twin nothing changes: the cards open the boards.
- **The original:** after the introduction, a link to The Chip Letter's article, which shows a photograph of the original 141-PF (we do not show it ourselves).
- **Dark pictures:** the 141-PF screenshots of the landing page (`busicom141pf_twin.jpg`, `_lab.jpg`, `_block.jpg`) and of the docs (`docs/images/twin_141pf*.png`) are taken again in the dark design. The block diagram of the twin's 141-PF page now follows the dark design too (`py/mcs4/twin141_page.html`).
- **"One VM, two machines":** the two screenshots get a heading and a sentence - the touch board with the switch on VM, the twin's lab with the live trace.
- **Touch board:** a button straight to the web flasher (`demo.html#flash`) and one to the manual; the flasher card on `demo.html` now explains the four steps for a first flash.
- **CI:** `build.sh` calls `service.sh` and `tests/touch_ui/run.sh` through `bash` - committed from Windows, the scripts lose the execute bit, and the Linux job stopped with exit code 126.

## New in P1V3R15

**The project page is published from this repository - push, and https://artkeller.github.io/MCS4-Twin/ follows.**

- **GitHub Pages from the project repository:** `.github/workflows/pages.yml` builds the page from `web/` with `packaging/make_site.py` and publishes it on every push to `main` that touches `web/`, `asm/`, `py/` or `firmware/`. The copy in the user-site repository is no longer needed. One-time setting: Settings > Pages > Source: "GitHub Actions". The workflow fails if the firmware is missing from the page.
- **`firmware/` (new, tracked in Git):** the touch image of the current release with its SHA-256. `esp32/idf/build_touch.sh` writes it there and removes older ones. The firmware is not rebuilt on GitHub; the page and the twin offer exactly this image to the web flasher (`py/twin_calc8.py` looks in `firmware/` first, then `esp32/idf/dist`).
- **`web/README.md` (new):** the folder is the source of the page, not the page - do not publish it as it is.
- **`build.yml`:** `bash build.sh` - the Linux job failed with exit code 126 because the execute bit was lost.

## New in P1V3R14

**Fix: "Failed to download manifest" when flashing from the twin.**

- The web flasher of `demo.html` asks for `firmware/manifest.json`. GitHub Pages had it, the twin did not - opened from the twin, the flasher failed after the COM port was chosen. The twin now serves `/firmware/manifest.json` and the image (`py/twin_calc8.py`: `touch_firmware()`, `touch_manifest()`, also HEAD). The image comes from `esp32/idf/dist`; **the release zip now carries it there**, so a twin on Windows can flash without ESP-IDF. Without a local image the manifest points to the copy on GitHub Pages. `packaging/make_site.py` uses the same functions.
- `demo.html` checks the firmware when the page opens: "Firmware P1V3R14 ready." - or, if it cannot be reached or the page was opened as a file, a plain note with the way to the project page instead of the button.
- The layer picture (`vm_layers.svg`) no longer compares speeds; it names the 282 bytes of 1971 and the same bytes, unchanged.

## New in P1V3R13

**Fix: the twin comparison failed on Windows although Python and C++ printed the same tapes.**

- The first Windows build with a C++ compiler (installed by R12) reported 44 mismatches - with identical text on both sides. Cause: on Windows the C++ test programs wrote their output in text mode, every line ended in `\r\n`, and the tests compared those `\r` too. Now the host programs (`cpp/host_main.cpp`, the sketch runners, the touch UI host) write binary on Windows - the same bytes as on Linux - and `tests/test_twins.py` and `tests/test_sketch_host.py` normalise line endings as well.
- `py/mcs4/hosttools.py`: winget's long list of command aliases is no longer echoed, only the result (all of it if an install fails). Honest wording: the compiler installs for the current user without administrator rights; the Node.js package has only a machine-wide installer, so Windows asks once for approval.

## New in P1V3R12

**251 bytes for a calculator, 31 for a square root - the finding comes first. And the race is gone: the browser page is now a step-by-step proof.**

- **Landing page:** it opens with the finding - "251 bytes: a complete desktop calculator. 31 bytes: a square root." - and the genome strand: all 282 bytes of Busicom's pseudo code on paper, coloured by what they do (arithmetic, tests and jumps, flags, printing), the 13 places where keys enter marked, each byte explained on hover. Six keys (+ × ÷ √ M+ %) run the VM and light up their path byte by byte. Calm 1971 look: paper, ink, a red accent - no confetti. New order: the find → the chimera (why the 4004 matters) → our own calculators, honestly named as the naive start → the 141-PF → its VM → touch board, start, code, control, outlook, background. No speed comparisons any more.
- **`web/demo.html` - step by step instead of a race.** The original 4004 and Busicom's bytes on a native VM side by side, one keyboard. Before every pseudo instruction the page compares the complete state of both - seven registers of 16 BCD digits, their flags, P Q CNT R13-R15 - in a ledger with one row per instruction (IP, byte, mnemonic, jump or skip, ✓ for each side). A click on a row shows the registers. Pace of the 4004: 1×, 10×, at once. As in the twin's tests, a key comes only when the 4004 is back in its main loop.
- **`web/mcs4_141.js`:** `vmState`, `cpuState`, `cpuFetch` and the hook `VM141.onFetch` (state before each step). `tests/test_demo141.py` now also checks the JS 4004 against the JS VM state for state (14 cases, 4,355 pseudo instructions).
- **`web/dna.gif` (new, replaces `race.gif`):** the genome strand while the square root of 2 runs. The READMEs in en/de/ja open with it and the two numbers, and credit the prior work (4004.com 2009, The Chip Letter 2022).
- **Outlook:** a calculator of the HP-35 class the Busicom way - interpreter and primitives in ROMs 0-11, our own bytecode in ROMs 12-15, guard digits kept, a function-by-function comparison; first step CALC7-10E as bytecode. Own code only.
- **The build installs its tools.** `py/mcs4/hosttools.py` (new) finds a C++ compiler and Node.js and installs what is missing: on Windows with `winget` for the current user, no administrator rights (LLVM-MinGW, free, x64 and ARM64; Node.js LTS); on Linux with apt-get, dnf or pacman, as root directly or through `sudo` only when something is missing; macOS via the Xcode Command Line Tools and Homebrew. `build.sh` and `build.cmd` call it first; the twin comparison and the browser test no longer skip silently - a missing tool fails the build with a clear message. `docs/CPP_COMPILER.md` describes both ways, the free one and Microsoft's Build Tools.
- **Fix:** `demo.html` runs when opened straight from disk (`file://`): it loads one classic script, `web/mcs4_141_bundle.js` (generated by `py/mcs4/demo141.py`, checked up to date by the test).

## New in P1V3R11

**The race, one click away: the 141-PF in the browser - the 4004 against Busicom's pseudo code - and a landing page that opens with it.**

- **`web/demo.html` (new) - the race.** A static page: the original 4004 with the 1971 ROM, paced by its drum, next to the same 282 bytes of pseudo code as a native VM. One keyboard drives both; stopwatches, "× faster", drum, lamps, sound, the VM trace with our mnemonics, four race buttons (√2, 40 ÷ 7, 12.3 × 4.56, ⅓ + ⅓ + ⅓), typing and the computer keyboard. Runs on GitHub Pages, in the twin (`/demo`) and as a file over http - no server, no install.
- **`web/mcs4_141.js` (new):** the 4004, the 141-PF board and the VM in JavaScript, ported from the C++ twins; `web/demo141_data.js` (generated by `py/mcs4/demo141.py`): ROM, opcode names, pseudo listing. **`tests/test_demo141.py`** runs both JS engines in node against the Python 4004 board in 14 cases - identical tapes and lamps.
- **Flash from the browser:** the race page carries a web flasher (ESP Web Tools over Web Serial, Chrome or Edge on a desktop). `packaging/make_site.py` puts the touch firmware and its `firmware/manifest.json` into the site when it has been built.
- **Landing page, new order and a new opening:** a bright hero ("We took the CPU away from the first microprocessor program. It kept on calculating."), the race as an animated GIF (`web/race.gif`), big buttons Race · Flash · Star; then the VM chapter with the layer picture (`vm_layers.svg`), the 141-PF, the chimera, our own calculators as "how we got here" (with the lab GIF), touch board, start, code, outlook, background. History corrected: Hoff proposed simple 4-bit instructions, Shima packed the operations into single bytes - the bytecode (source: The Chip Letter, "Bytecode and the Busicom", 2022).
- README in en/de/ja opens with the race GIF and the two one-click links.

## New in P1V3R10

**One VM, two machines: Busicom's pseudo code of 1971 runs without the 4004 - in Python, in C++ and on the ESP32 touch board.**

- `py/mcs4/vm141_native.py` (new): the reference VM. The 282 bytes of pseudo code (ROM 3, ROM 4) run unchanged on a new layer below: every primitive as a native routine on the VM's state (seven number registers, P, Q, CNT, R13-R15, the flag C), the main loop as a key queue, the drum printer as a service that takes a finished line.
- `cpp/busicom141_vm.hpp` (new): the same VM in C++ for the ESP32 and the PC - about 3 µs for √2 on a PC. `calc_host --fw busicom141vm`.
- **Proof:** `tests/test_141pf.py` compares the whole VM state with the twin's 4004 before every pseudo instruction - 30 key sequences, 9,100 pseudo instructions, every tape of the manual - then tape and lamps; `tests/test_twins.py` compares the C++ VM with the 4004 board in 18 sequences. Identical.
- **Touch board:** the 141-PF panel has a switch **4004 | VM** (next to FEED). VM: the same pseudo code natively on the ESP32-S3, the line printed at once. New screenshot `docs/images/touch_141vm.png`; the PC test of the touch interface checks the switch and the tapes.
- **Landing page:** new chapter right under the 141-PF, "One VM, two machines": the VM as 4004 code and as ESP32 code side by side, the proof, what the pseudo code bought and cost, whose layer is whose (with our reading of the history marked as such). Navigation: VM.
- **141-PF lab:** new card "What the pseudo code bought - and what it cost", with the ownership of the layers.
- `docs/BUSICOM_141PF.md`: section "Busicom's pseudo code without the 4004"; `docs/ESP32_S3_TOUCH_28B.md`: the engine switch.

## New in P1V3R9

**The machine in the machine: the 141-PF's pseudo-code VM, named, listed and traced live.**

- `py/mcs4/vm141.py` (new): our own mnemonics for every opcode of the VM - 84 in page 1, 22 in the square root's page 4 - with kind (next, branch, leaves the VM) and effect in en/de/ja; derived from the ROM (entry chains, BBL 0/1, key tables) and checked by measurement. Generates the opcode table `docs/BUSICOM_141PF_VM.md` and the listing `asm/busicom141pf_pseudo.lst` (both new): the 1971 bytes of ROM 3 and ROM 4 as a readable program, with the 13 key entries and every jump target.
- **Lab, new card "The machine in the machine"**: fetch with FIN, opcode = address (JIN), operand = entry point, branch over BBL 1 and CY, keys over two tables, the drum pulse as the VM's clock, ROM 4 as an extension ROM (root by odd numbers). Below it the **live VM trace**: pseudo IP, bytes, mnemonic, jump/skip/leaves, grouped by drum sector with the count per window, the effect of the newest instruction - and a **pseudo single step** (1 or 10 pseudo instructions while paused).
- CPU tab: the pseudo instruction with mnemonic and effect. Source tab: the pseudo listing as a second card, the running instruction marked. The lab ticker shows mnemonics.
- **Corrected:** the monolith card said the keys are scanned after every pseudo instruction. They are scanned once per drum sector; the pseudo code runs only while the sector pulse is active (about five instructions per sector). The card now also states the one assumption behind its numbers, the 5 ms pulse width, and what 2 ms or 10 ms would change.
- `docs/BUSICOM_141PF.md`: section "The machine inside the machine", with prior work (the 2009 annotated listing at 4004.com documents the opcodes too; our names are independent). Tests: 10 new checks (names for every opcode, aligned listing, branch behaviour and register effects measured per opcode, generated files up to date) - 108 in all.

## New in P1V3R8

**Said out loud at last: everything on the twin computes in BCD.**

- The 141-PF and all four calculators of our own keep and compute every number in binary-coded decimal - one decimal digit per 4-bit character of a 4002, added with ADD and corrected with DAA, never converted to binary; 0.10 is exact. So did the HP-35 of 1972 (56-bit registers, 14 BCD digits: ten-digit mantissa, two-digit exponent, two signs; source: HP Museum, "HP Calculator CPUs").
- The 141-PF Lab card "Two calculators in one program" gains the paragraph "Everything in BCD": the contrast of 1972 was floating against fixed decimal point, not binary against decimal - binary arithmetic came with the general-purpose computer, and commercial software had to go back to decimal.
- The same in `docs/BUSICOM_141PF.md`, in the chimera card on the start page (en/de/ja) and in the comparison table of the design study ("Numbers (all in BCD)").

## New in P1V3R7

**An archaeological find on the 141-PF tape: two calculators in one program.**

- M+ cuts 1.4142135623730 down to 1.41421356. Not a bug of the twin: the original program multiplies, divides and draws roots in floating point (up to 14 significant digits), but its adding side (+, −, ◇, M+, M−, memory) is an adding machine with a fixed decimal point - exactly as many decimals as the switch says, 14 digits in all, truncated in FL and IN, rounded in 5/4. With DP 8 only six digits remain before the point (1234567 M+ overflows), and a third, three times, kept to the cent, gives 0.99.
- New Lab card **"Two calculators in one program"** (en/de/ja) with the measured tapes and the history behind them: why the office kept adding machines with a decimal switch and tape instead of scientific calculators, why commercial software computes in decimal fixed point, and why rounding differences are still booked in 2026 (EN 16931 has no rounding rule but a rounding amount, BT-114).
- `docs/BUSICOM_141PF.md`: section "Two calculators in one program" with the table; `tests/test_141pf.py`: 5 new checks, 98 in all.

## New in P1V3R6

**The 141-PF lab shows the machine's secrets, and the page is dark by default.**

- **"Where the time goes"** (new, top of the Lab tab): every machine cycle of the 4004 is sorted by what the original program does in it - waiting for the drum (each wait is a `JCN` on the TEST pin that jumps to itself: WAITSECT, PRSTART, PRSECTOR, PRFIRE ...), key scan, pseudo-code interpreter, arithmetic routines, printing (`py/mcs4/time141.py`, address ranges after our disassembly). One stacked bar per drum sector of 28 ms over the last three revolutions, the job of the current and of the last key with milliseconds and shares, and a ticker of the pseudo instructions being interpreted. A job ends when the program is back in its main loop.
- **"A monolith in the rhythm of the drum"** - the mini discussion: one loop for keys, interpreter, arithmetic and printer, paced by the motor. Measured for √2, from the key to the printed result, 2.86 s: waiting for the drum 64 %, key scan 18 % (it runs after every pseudo instruction - more than the arithmetic), arithmetic 12 %, printing 5 %, interpreter 1 %. Why it was right in 1971 (no interrupt; the drum the only clock; one chip for everything), and what a later design would do: printing as an interrupt-driven service from a buffer (4040), keys by interrupt, the arithmetic free-running - CALC7-10E on the same chips takes 0.43 s for √2.
- The logic analyzer, shift registers and key matrix stay below as the instrument.
- **Dark room by default** with a switch in the header (☀ / ☾, remembered in the browser); the machine keeps its colours. "← all boards" leads to the start page.
- **Division digits explained** (`docs/BUSICOM_141PF.md`, tests): a quotient keeps 14 significant digits only when the leading mantissa digit of the dividend is not smaller than that of the divisor (40 ÷ 6 and 4 ÷ 6: 13; 70 ÷ 6: 14; √ always 14; FL truncates). The independent Ilmer emulator prints the same. The 14 digits of the manual for 40 ÷ 6 contradict this rule.

## New in P1V3R5

**141-PF: tearing off the paper can be seen, not only heard.** "Tear off paper" now plays a short animation in step with the tear sound:

1. **Pulled forward** (0.18 s): the printed strip lifts towards the viewer, grows a little and casts a shadow; the print skews as the paper is pulled at an angle.
2. **Torn left to right** at the tear edge above the hammers, as long as the rip sound lasts (0.30-0.44 s, different every time): a ragged tear line runs along the edge, and the strip tilts because its left side comes free first.
3. **Carried away** (0.38 s): the torn strip flies up and to the right out of the window and fades; underneath lies fresh, blank paper with a ragged top. Only then is the paper cleared in the twin.

The strip is a copy of the printed lines with a serrated lower edge (CSS clip-path), moved with the Web Animations API; the sound starts after the pull (`tearSound(delay)` returns the length of the rip so picture and sound end together).

## New in P1V3R4

**141-PF: the drum coasts, the tear has its level, and a second emulator confirms the open deviation.**

- **The motor coasts down.** Paused or switched off, the drum no longer stops dead: speed and loudness fall together like a flywheel, the hum sinks from 100 Hz while it runs out (about 45 % after 0.5 s, 4 % after 2 s, silent after about 3 s). Power-on: a short coast, a moment of silence, then the run-up as before.
- **Tear level fixed at `TEAR_DB = -3`** (dB relative to a hammer stroke), the value the owner found by ear. The tuning sliders under `?tune=1` keep their values only in that browser and only in tuning mode; the defaults for everyone are the constants `DRUM_DB` and `TEAR_DB` in `py/mcs4/twin141_page.html`.
- **Known deviation 40 ÷ 6:** the independent Busicom 141-PF emulator by Veniamin Ilmer (Rust, same original ROM) prints `6.666666666666` as well - 13 digits like the twin, 14 in the manual. Two separately built emulators agree; the gap lies in the program or the typeset tape, not in our core. Recorded in `docs/BUSICOM_141PF.md`.

## New in P1V3R3

**The start page tells one story without doubles: the boards, the original, the chimera, industrial control, the outlook.**

- **New chapter "The chimera: a calculator in silicon – and more"** - the reading after building four calculators: 1969 logic as micro-program (ROM-steered sequencers, Busicom's twelve custom chips), 1971 the calculator on one chip and the know-how in the mask ROM (Mostek MK6010, TI TMS1802 - an early story of intellectual property), the 4004 as a calculator in silicon (4002 with 16 digit and 4 status characters per register, the ten-stage 4003, KBP and DAA), what Intel's management saw (May 1971: rights bought back for everything but calculators for $60,000), and 1974 the 4040, exactly backward compatible with 46 + 14 instructions - the bridge to MCS40-Twin. With sources (Intel, IEEE Spectrum, EEJournal, MCS-40 specifications 1974).
- **New chapter "Industrial control with the 4004" (in preparation)** - fictional, but only with parts of the time: ROM ports, optocouplers, triacs and thyristors, a zero-crossing detector; 925 machine cycles per 50 Hz half-wave. Three planned steps, each to get a board, firmware and lab: resistive loads (burst firing, phase control), inductive and capacitive loads (the right moment per load type), an automatic C-R-L load matrix with 1, 2, 4, 8 or 16 channels on the same phase.
- **Doubles removed:** the entry section "a design study with a mini lab" (its four facts moved to the boards), the short timeline "How it happened" (the full timeline is in Background), outlook and epilogue no longer also inside the Background design study. "Three firmwares" corrected to four, the status names CALC7-10E as next on the touch board.
- Navigation: Boards · 141-PF · Chimera · Control · Touch board · Code · Background · Outlook · Get started. All text keys present in English, German and Japanese, none orphaned.

## New in P1V3R2

**The boards tell only their own act; what concerns them all moves to the start page. CALC7-10E is the flagship of the start page and no stepchild in the build any more.**

- **Fifth display type, "Dot LED (Pulsar 1972)":** every segment a row of tiny LED dots, only the dots light up - the display of the Hamilton Pulsar watch of 1972. For CALC7 and CALC7-10E, beside red LED, bubble LED, VFD and gas discharge.
- **Tabs cleaned up on the board pages:** Calculator, Lab, Block diagram, CPU, Design study, Display, Source - and "Background ↗" to the start page.
  - *Design study* shows only the act of the board: CALC8 act 1, CALC8S act 2, CALC7 act 3, CALC7-10E the new **act 4** (CALC7 grown, ten digits and three guard digits, RPN with measured times; en/de/ja, table CALC7 vs CALC7-10E).
  - *Display*: CALC8/CALC8S keep the catalogue of dot-matrix parts and their notes; the CALC7 line explains its five display types.
  - *History* and *Documents* left the boards.
- **Start page, new section "Background":** the whole design study (every section marked with its board or "all boards"), the timeline of the MCS-4 with sources and the sortable document list, filled in by the twin and by `packaging/make_site.py` from `py/mcs4/content*.py`.
- **New GIF at the top of the start page and the README:** the lab of CALC7-10E taking the square root of 2 at 10 % - execution log and listing in the green of a 1972 terminal, the device, the 4004 registers, the multiplex diagram (1000 × 581, 2.3 MB).
- **CALC7-10E in the build like the others:** block schematic `docs/calc10e_schematic.svg` (and .png), a line in the load test (12+34, 12×34, 99/7, √2 in cycles), the disassembler round trip over four firmwares. Still missing: a C++ board for CALC7-10E (twin comparison) - it comes with CALC7-10E on the ESP32 touch board.

## New in P1V3R1

**The CALC7 line becomes one line: CALC7 in the look of CALC7-10E, CALC7-10E with the full lab of CALC7.** CALC7-10E is the evolution of CALC7, not a product of its own; until now the two had nothing in common on screen.

- **One page, one engine.** CALC7-10E runs on the same engine as CALC8, CALC8S and CALC7 (`py/twin_calc8.py`) and on the same page; its own page and engine (`twin10e_page.html`, `twin10e.py`, the `/10e/...` interface) are gone. `/b/calc10e` opens the twin with CALC7-10E, the firmware bar has a fourth button, `/10e` still forwards. New in the interface: `POST /tap` (a whole key sequence, `[ENTER]` notation for CALC7-10E) and `POST /switch` (rounding switch).
- **One device for the CALC7 line.** CALC7 now has the case of CALC7-10E: brand line, a display window with the four display types (red LED, bubble LED, VFD, gas discharge; shared choice), keys with travel. CALC7-10E keeps its rounding switch. CALC8 and CALC8S stay rough studies with their dot matrix.
- **One register view.** "Inside the 4002s" - the quiet table of CALC7-10E - now also for CALC7 (X Y T U W with value, the RAM digits in grey), on the calculator tab and in the CPU tab.
- **The full lab for CALC7-10E**, as CALC7 has it:
  - **Execution log** (`py/mcs4/trace_10e.py`, on the labels of `asm/calc10e.asm`): the key found by the scan with column and row, debouncing, every operation with the routines it called and its time (e.g. "Y ÷ X done: 8 x COPY, 2 x FIN, FDIV, 57 x BSUB, 15 x BADD … 239.7 ms"), √x, 1/x, x², errors, the display buffer; in slow motion the multiplex position by position.
  - **Multiplex diagram**, laid out like the CALC7 picture: 14 positions, the 20-stage chain of two 4003, the 8 × 4 key matrix on Q0–Q7, rows to ROM 1, the rounding switch on ROM 3, segments e f g dp from ROM 2 and a b c d from RAM 0, four 4002, MEM/PORT/RD/WR indicators per chip; ROM 4–14 fold into one box and unfold in slow motion, each with the first routines of its page read from the listing.
  - **Data bus in slow motion**, phase by phase with the bus table and "show internal", now for all four boards from one table of chip layouts.
  - **Load meter** with classes for Reverse Polish Notation (`JobLogRPN`: each job belongs to its own key - 0-9, ENTER, + −, ×, ÷, √ 1/x x², x↔y …).
  - **CPU** with all sixteen 4002 registers (characters and status) beside the 4004 registers and the listing.
- **Landing page:** new card pictures for CALC7 and CALC7-10E from the common device, so they are seen as one family; card tags "act 3 · the CALC7 line" and "act 4 · CALC7, evolved".

## New in P1V3R0

**V3 begins: the boards as one evolution** - rough studies CALC8 and CALC8S, the CALC7 line (CALC7, a cheeky floating-point design with a lot of ROM, and its evolution CALC7-10E), and the Busicom 141-PF as the queen. V3 tells this in steps; stage 1 puts the build in order.

- **C++ compiler for the twin comparison, found by itself.** New `py/mcs4/cxx.py` looks for `$CXX`, `g++`, `clang++`, LLVM-MinGW as winget installs it (also without PATH) and `cl` - on PATH or from Visual Studio Build Tools through `vswhere`, with the environment of `vcvarsall` for ARM64 or x64. `build.sh` and `build.cmd` print the compiler found; without one there is one line with the command to install it (free: `winget install MartinStorsjo.LLVM-MinGW.UCRT`; Microsoft: Build Tools). The ESP-IDF compiler is a cross compiler for the ESP32 and cannot run programs on the PC. See `docs/CPP_COMPILER.md`.
- **The ESP sketch tests now run on Windows too**: they moved from `build.sh` into `tests/test_sketch_host.py`, which both build scripts call.
- Twin comparison and sketches compile with GCC-style options (g++, clang++, LLVM-MinGW) or MSVC options (`cl`, checked here with clang-cl in cl mode).
- **CALC7-10E is no special item any more**: assembly and tests run in the order of the evolution (CALC8, CALC8S, CALC7, CALC7-10E, 141-PF), and the test lines say "CALC7 line, stage CALC7" and "CALC7 line, stage CALC7-10E".

## New in P1V2R8

**The paper tear sounds sharp, as paper does.** R7's tear was too dull: it smoothed the fibre clicks (a low pass around 1 kHz) and cut everything above 9 kHz.

- New model after Lejemble et al., *Interactive procedural simulation of paper tearing with sound* (ACM SIGGRAPH MIG 2015, hal-01206764): recordings of torn paper have a nearly flat spectrum up to beyond 20 kHz, and every breaking fibre gives a short burst of energy. The page now multiplies white noise sample by sample by r^α (r random in 0..1); α is large (sparse, sharp cracks) for a slow pull and smaller for a fast one, so a faster pull is louder and denser. No smoothing and no low pass; only a high pass at 900 Hz.
- Measured on the rendered sound: centroid about 12 kHz (R7 about 2 kHz), energy per band rising with the band width as for white noise, crest factor about 25 (the crackle).
- Bite, the wobble of the hand and the flutter of the free end at the end stay as in R7.
- `TEAR_DB = -17`, the level the owner estimated by ear. The slider under `?tune=1` stays.

## New in P1V2R7

**Motor : hammer fixed by ear at −36 dB, and the paper can be heard tearing.**

- `DRUM_DB = -36` in the 141-PF page (about 1 : 63 in amplitude): the motor hums quietly under the hammer strokes, as the owner judged it on the page.
- The tuning slider stays, but only with `?tune=1` (`/b/141pf?tune=1`), so the default can be adjusted again later. Normal visitors see no slider and hear −36 dB.
- **Tearing off the paper** ("Tear off paper") now sounds like a strip torn by hand at the tear edge, synthesized with Web Audio (nothing recorded, nothing downloaded): a short hard bite as the edge cuts in, then a steady crackling rip of breaking fibres whose speed wobbles with the hand, and towards the end, when the strip hangs on only a few fibres, the free end flutters, so the noise beats at about 12–16 Hz and dies away after the release. Length, hand speed, flutter and timbre vary a little with every tear.
- `TEAR_DB = 1`: the tear's peak in dB relative to a hammer stroke. With `?tune=1` a second slider "tear : hammer" (−20 … +10 dB) and a "tear test" button appear, so this level can be judged by ear too.
- Not on the ESP32 2.8B: its buzzer is on/off only.

## New in P1V2R6

**The ratio of motor to hammer becomes a parameter**, to be found by ear.

- `DRUM_DB` in the 141-PF page: the motor's level relative to a hammer stroke, in dB. Default −20 dB (1 : 10), the level of R5.
- **Tuning only on request:** with `?tune=1` in the address (`/b/141pf?tune=1`) a slider appears under the sound buttons, from −50 to −3 dB. It changes the motor at once and shows the value, e.g. "−32 dB (1 : 40)". The button "hammer test" plays a printed line's worth of strokes (15, 28 ms apart) over the running motor, for comparison. While tuning the value is kept in this browser.
- Without `?tune=1` there is no slider: everybody hears `DRUM_DB`. The value found by the owner becomes the new default in the next release.

## New in P1V2R5

Finding: the drum of R4 sounded like an out-of-true windmill. A motor runs up after power-on and then hums on quietly and evenly.

- **The drum noise is now an even motor:** a low hum at 100 Hz with two weaker harmonics (200, 300 Hz) and a soft, steady air noise (6 s of filtered noise, looped without a click at the joint). The swell per revolution and the sector ticks are gone – they made the pulsing.
- **Running up:** after power-on silence for 0.6 s, then hum and noise approach their level and pitch exponentially, like a motor (time constant 0.4 s); after about 1.5 s it runs evenly.
- The motor runs at the same pitch at every speed of the twin (100, 10, 1 %) – the drum turns slower in the model, a real motor would not change its sound for that. Paused it stops.
- Measured on a rendering of 7 s: after the run-up the level varies by less than ±6 % per 100 ms.

## New in P1V2R4

**The drum can be heard** on the 141-PF page – very quietly, as a background noise under the hammer clicks. Button "Drum" next to "Sound", on by default, remembered per browser.

- Synthesized in the browser (Web Audio), nothing recorded (since R5 an even motor hum, see there).
- It follows the twin: at 10 % or 1 % the drum turns ten or a hundred times slower and sounds so, paused it stands still.
- **Power on again:** the noise stops, a moment of silence, then the motor spins up within about a second.
- Browsers allow sound only after a first click or key on the page; until then it is silent.
- Not on the touch board: its buzzer sits on the I/O expander and knows only on and off at one loud pitch, without volume – a quiet rumble cannot be made with it. The hammer clicks stay.
- How the original sounded is not documented in our sources: the noise is our approximation from motor, drum and sector contacts, not a recording.

## New in P1V2R3

Finding: the examples on the 141-PF page show their switches, e.g. `15.3+56.789-3.456+=  (DP 3, IN)`, but typed in the same form a sequence was refused.

- **Switches in a typed sequence:** settings in parentheses, e.g. `[CM][C]170*25= [M+] [RM]*19%[M+][RM](DP 2, IN)`, hold for the whole sequence and are set before its first key, wherever they stand. Allowed: `DP 0`–`6` or `8` and `FL`, `5/4` or `IN` (also `RO`, `TR`), separated by a comma, one group per sequence. Wrong settings are explained like wrong keys ("DP 7 does not exist – the switch has 0 1 2 3 4 5 6 8", a lone parenthesis, two groups, an unknown word).
- **The examples are what you type:** a click puts the example's text into the field and runs it from there – the same path, the same check.
- A hint under the field explains brackets and parentheses (English, German, Japanese).
- The sequence of the finding prints with DP 2, IN: `4250.00 *`, `4250.00 M+`, `807.50 *`, `807.50 M+`, `5057.50 RM`.
- **Tests:** switches in parentheses (17 keys, DP 2, IN), a switch position that does not exist.

## New in P1V2R2

Finding on the 141-PF page: the sequence `[CM][C]170*25= [M+] [RM]*19%[M+]` in "Type a sequence" ended after `170 ×` with `170 M+` – without a word.

- **Cause:** the sequence was valid, but the twin pressed its keys on a fixed timetable (60 ms down, 60 ms up). The 141-PF prints after every operation key and needs up to a drum revolution and more for it; keys pressed meanwhile were lost (here 2, 5, =). The board model in the tests always waited for the main loop, so the tests did not see it.
- **Fix:** after each key the twin waits until the program is back in its main loop with an empty key buffer (PC 01EH, the same point the board model and the tests use), at most 15 s, before it presses the next one. The sequence now prints `170 ×`, `25 =`, `4250 *`, `4250 M+`, `4250 RM`, `4250 ×`, `19 %`, `807.50 *`, `807 M+`, as the board model does.
- **Checked while typing:** the page asks the twin after every change (`POST /141pf/check`) and marks a wrong sequence red with the reason under the field, e.g. "no key [XY] on the 141-PF. Keys: …", "a '[' is not closed – multi-letter keys are written as [CM], [SQRT], [M+]", "']' at position 4 without '[' before it", too many keys at once. A refused "Run" (`/141pf/tap` now answers 400 with the reason) shows the reason too; nothing fails silently any more.
- **Tests:** the finding's sequence passes the check (16 keys), wrong ones are explained, a wrong "Run" is refused.

## New in P1V2R1

**CALC7-10E gets the full workbench and its manifest.** Its page `/b/calc10e` now has the device on the left and five tabs on the right, like the other boards:

- **Lab:** block diagram, the 4002 registers (stack, LAST X, memories with 13 digits), speed 100 / 10 / 1 %, pause and single steps (1, 10, 100 instructions).
- **Block diagram,** drawn from the manifest: the 4004 with PC, label and ACC; fifteen 4001 with the four port values; the four 4002 with their roles and the RAM 0 port; the two 4003 of the chain with all 20 stages; segment drivers, the 14 digits as shown, the key matrix with selected column and rows, the switch. A wire lights while it carries a 1. The same picture, smaller, in the lab.
- **CPU:** PC with our label, the next instruction, ACC, CY, SRC, CM, R0–R15, the address stack; all 16 RAM registers with their names (X … FLG, M0–M3), 16 characters and 4 status characters each.
- **Source:** `asm/calc10e.asm` live, the line of the PC in amber, the last instructions lighter; it follows the PC while paused or slowed down.
- **About:** what the calculator is, the keyboard shortcuts, the display types.

- **Manifest** `boards/calc10e.board.json`: 15 × 4001 (pages 0–14), 4 × 4002 with their roles, two cascaded 4003 (Q9 of the first feeds the second), ports ROM 0 out (4003 clock, data, enable), ROM 1 in (key rows), ROM 2 out (segments e f g dp), ROM 3 in (switch), RAM 0 out (segments a b c d); peripherals: 14-digit seven-segment display, segment drivers, 8 × 4 key matrix, switch; idle loop MAIN..UPD and SCAN..SHL; 12 test cases, one with the switch on "ten digits". The analyzer passes it: 12 of 12 tests, stack depth 3 of 3, exactly the declared ports. `build.sh` and `build.cmd` assemble the firmware against it; `Board manifests` now counts 5 of 5.
- **Analyzer:** knows the board model `calc10e` – key names in brackets (`[ENTER]`, `[SQRT]` …), the switch in a test case as `"switches": {"ten": 1}`.
- **Server:** `/10e/state?detail=1` (CPU, RAM, I/O), `/10e/asm` (source with addresses), `/10e/manifest`, `POST /10e/step`.
- **Tests:** source, manifest, CPU details, single steps refused while running and done while paused.
- Still apart: the three CALC boards share one page with their own tabs (calculator, lab, block diagram, CPU, design study, display, history, documents), the 141-PF has its own. History and documents move to the start page in V2R2, together with texts, pictures and the static page.

## New in P1V2R0 – version 2: board first

Version 2 tells the story again, board first. The thesis: in 1971 the 4004 already took square roots in software (in the Busicom 141-PF); the market chose single-chip calculators, which worked at once but could do nothing else; our own firmwares show what the general-purpose chip set could have done. V2 comes without SIM4, games and AI; they follow later.

- **Start page `/`** (was `/landing/`, which still works): message, then the **board cards** – "Our designs, written in 2026": CALC8, CALC8S, CALC7, CALC7-10E; "The original of 1971": Busicom 141-PF – each with a picture of the board and two lines; below them history, design study, outlook and documents as before. A "Boards" entry leads the navigation. Texts in English, German and Japanese. On the static GitHub page the cards lead to the repository, since no twin runs there.
- **Every board at `/b/<board>`:** `/b/calc8`, `/b/calc8s`, `/b/calc7` (the twin page; the address selects the firmware, the firmware buttons update the address), `/b/calc10e`, `/b/141pf`. The addresses of V1 forward: `/141pf` → `/b/141pf`, `/10e` → `/b/calc10e`, `/twin` → `/b/calc8` (language kept). The interfaces (`/state`, `/141pf/state`, `/10e/state` …) are unchanged.
- **Board bar** on every board page: MCS4-Twin (start page) · our designs CALC8 CALC8S CALC7 CALC7-10E · the original Busicom 141-PF; the current board is marked, the language carries over. One file, `py/mcs4/boardbar.html`, put into all three pages by the server.
- `service.sh`, `service.cmd` and the twin print the start page and the board addresses.
- **Tests:** five cards with pictures, the bar on all five board pages, the forwards with their language, the twin page at `/b/calc8`.
- **Next (V2R1):** manifests for CALC8, CALC8S, CALC7 and CALC7-10E; lab, block diagram, CPU and source for every board from one piece, so that each board page has the same full workbench. Then texts, pictures and the static page (V2R2).
- Tested on Linux here; the owner tests on Windows (ProArt) and the Waveshare 2.8B, the ATOM follows later.

## New in P1V1R51

**Display themes for CALC7-10E** (page `/10e`, button row "Display" under the window, remembered per browser):

- **LED, red** – red seven-segment LEDs behind a plain window, as in many desk and pocket calculators from 1972 on (the look so far).
- **Bubble LED** – tiny red digits, each under its own magnifying lens, as in the early LED pocket calculators.
- **VFD, green** – vacuum fluorescent display, blue-green, with the fine control grid in front of the segments.
- **Gas discharge, orange** – orange neon digits; unlit segments are as good as invisible.

Only the picture changes: digits, multiplexing and the 4004 are the same in all four. The themes are generic, no product is copied. Texts in English, German and Japanese; `tests/test_twin_server.py` checks that the page has all four.

## New in P1V1R50

**CALC7-10E in the browser** at `/10e` – the first board shown the new way: the device in front, the inside beside it.

- **The calculator:** 14 red seven-segment digits as the 4004 multiplexes them, the RPN keypad (√x x² 1/x STO RCL · x↔y R↓ LAST x FIX SCI · ENTER CHS EEX CLx · digits, + − × ÷, STD, CLR) and the rounding switch "13 digits (guard)" / "10 digits only". Also from the computer keyboard: digits . + − * /, Enter, Backspace = CLx, Esc = CLR, c e s q i x r l.
- **Inside the 4002s:** X Y Z T, LAST X and the memories M0–M3 with all 13 digits as they stand in RAM – there 1 ÷ 3 × 3 shows 9.999999999999E-01 while the display shows 1. Stack lift, entry state, display mode, pending prefix; PC, cycles, time, speed 100 % / 10 % / 1 %, power on.
- **Engine** `py/mcs4/twin10e.py`: assembles `asm/calc10e.asm` at start, runs it at 740 kHz in a thread of its own, pauses after 30 s without a page. A tapped key stays down until the keyboard scan has seen it twice and the next waits for the debounce – no key is lost while a division runs (the scan stands still meanwhile).
- **Links:** the twin page and the 141-PF page link to CALC7-10E, its page back to both and to the landing page. Texts in English, German and Japanese; copyright bottom left.
- **build.cmd:** started by a double click it now keeps its window open at the end (also after an error) and says "Build and all tests passed" – the messages can be read. From an open console nothing changes.
- **Tests:** `tests/test_twin_server.py` checks the page, its state, a refused key, 1 ENTER 3 ÷ 3 × with guard digits (display 1., X 9.999999999999E-01) and with ten digits only (.9999999999).
- Next: the same board-first frame for CALC8, CALC8S, CALC7 and the 141-PF; CALC7-10E on the ESP32 touch board; its manifest and block diagram.
- Tested on Linux here; releases after R46 are tested on Windows (ProArt) and the Waveshare 2.8B, the ATOM follows later.

## New in P1V1R49

- **Fix:** `build.cmd` (Windows) did not know CALC7-10E yet: it now assembles `asm/calc10e.asm` and runs `tests/test_calc10e.py`, as `build.sh` does since R48. Nothing else changed. CALC7-10E is still a terminal tool (`py\mcs4_10e.py`); the twin page shows it from the next step on.

## New in P1V1R48

**CALC7-10E**, the fourth firmware of our own: a ten-digit scientific calculator with Reverse Polish Notation on the 4004 – what HP built in 1972 on its own chips, here on the general-purpose chip set of 1971. Details: [docs/CALC7_10E.md](docs/CALC7_10E.md).

- **Firmware** `asm/calc10e.asm` (2.5 KB, 4004, 4 × 4002, 2 × 4003): 14-digit seven-segment display (sign, 10 mantissa digits, exponent), 31 keys in an 8 × 4 matrix, stack X Y Z T, LAST X, four memories, ENTER, CHS, EEX, + − × ÷, 1/X, √X, X², X↔Y, R↓, STO/RCL, FIX n, SCI n, STD, CLX, CLR.
- **Numbers:** 13-digit mantissa (10 shown + 3 guard digits), exponent −99 to +99. A **switch** selects guard digits (standard: 1 ÷ 3 × 3 = 1) or ten digits only as in the pocket calculators of the 1970s (1 ÷ 3 × 3 = .9999999999). Why HP nevertheless showed 1 – display format, not guard digits – is explained with sources.
- **Exact rounding:** addition and subtraction keep the last dropped digit and a sticky flag, multiplication the last two dropped digits, square root decides the next digit from the remainder. In the ten-digit mode every result is rounded once, directly to ten digits.
- **Board model** `py/mcs4/board_calc10e.py` and **terminal tool** `py/mcs4_10e.py` (`--ten` for the switch, `--stack` shows X Y Z T and LAST X with all 13 digits).
- **Tests** `tests/test_calc10e.py`: 600 random operations per rounding mode, called directly on the 4004, compared digit for digit with Python's `decimal` (exact result rounded half up); 35 key sequences; at most three return addresses on every path. In development 14,000 further random operations per mode matched.
- **Not yet:** the board in the browser and on the ESP32 touch board (next step, together with the board-first structure of the web pages), board manifest and block diagram.
- Tested on Linux in the build here; per the owner, releases after R46 are tested on Windows (ProArt) and the Waveshare 2.8B, the ATOM follows later.

## New in P1V1R47

The data bus table ("Data bus D0–D3, phase by phase", Block diagram tab in slow motion) explains why X1–X3 are mostly empty and shows on request what the 4004 does inside.

- **Why the dots:** "Executed in X1–X3" does not mean "over the bus". Intel's data sheet defines bus data in X only for SRC (X2, X3) and the RAM and port instructions (X2); all other instructions work inside the 4004 and need no other chip. The note above the table says so; each dot has a tooltip.
- **Show internal** (button at the top right, remembered per browser): an extra grey column with what the instruction changes inside – registers (R0–R15, pairs such as R0R1), ACC, CY, CM, and the program flow (jump to, no jump, call, return to). Values are read from the CPU after execution, not derived. Empty X phases of that cycle show ◦ instead of ·, and the phase label of the slow motion adds the internal effect.
- **Where an instruction executes:** two-word instructions (JCN, JUN, JMS, ISZ, FIM) and FIN show their effect on the second cycle; the first reads "executes in the next cycle". SRC and the RAM/port writes change nothing inside.
- The bus itself is unchanged: yellow and violet remain the only real bus transfers. Nothing is shown where the data sheet defines nothing.
- **Clock:** the twin, the docs and the touch firmware use the data sheet's 740 kHz (10.8 µs per machine cycle) throughout; the 750 kHz found in some web sources is not used.
- **Tests:** `tests/test_twin_server.py` checks the internal lists (on the executing cycle only, names, SRC empty) and the switch in three languages.
- Tested on Linux in the build here; per the owner, releases after R46 are tested on Windows (ProArt) and the Waveshare 2.8B, the ATOM follows later.

## New in P1V1R46

Docker behind the gateway, after the first run on the ATOM. Only `build.sh` changes.

- **Default address 127.0.0.1 instead of 0.0.0.0.** On the ATOM the WireGuard gateway listens itself on the tunnel and LAN addresses and forwards each approved port to `127.0.0.1:<target>`. Published on 0.0.0.0, the twin was reachable past the gateway's approval per device (Docker-published ports also bypass the host firewall), and the placeholder collided with the gateway's own listener on 4040. Now the gateway is the only way in. `MCS4_PUBLISH=0.0.0.0` still opens all interfaces, if that is wanted.
- **One address per service:** `MCS40_PUBLISH` (default: the value of `MCS4_PUBLISH`).
- **Port check before the start:** a port already taken on that address is reported with the listener (and its process, if visible); the other container still starts instead of the script stopping.
- `--docker-down` reports only containers that existed.

## New in P1V1R45

- **Fix of a test race** found on the ATOM: `tests/test_twin_server.py` checked that right after tearing off the 141-PF paper nothing was printed. The engine keeps running in real time, and on a fast host the printer advanced the paper between the tear and the next request, so the check failed (`base = total got False`); the check before it (`since=total brings no lines again`) had the same race. They now check that the torn part is gone and that only lines printed since then come back. The twin itself is unchanged.

## New in P1V1R44

Docker on the server (meant for the ATOM), so that the twin can be reached through the WireGuard gateway by the host's address and not only by 127.0.0.1. Only `build.sh` changes.

- `./build.sh --docker`: build and test as before, then run two containers instead of the twin on the host:
  - `mcs4-twin`: the twin of this folder, port 4004;
  - `mcs40-twin`: a placeholder of the MCS40-Twin (Intel 4040), port 4040. It says hello and that it is not finished, so that the access can be tested. The real MCS40-Twin is not built yet.
- `./build.sh --docker-only` (images and containers only, no build), `./build.sh --docker-down` (remove the containers).
- **Instance data from the environment**, not in the code: `MCS4_PORT` (4004), `MCS40_PORT` (4040), `MCS4_PUBLISH` (0.0.0.0; e.g. only the WireGuard or LAN address). `MCS4_AI_PROVIDER`, `MCS4_AI_BASE_URL`, `MCS4_AI_MODEL` are passed on if set, never API keys.
- **Hardening:** python:3.12-slim with the standard library only; unprivileged user, `--cap-drop ALL`, `no-new-privileges`, the placeholder read-only; restart with the Docker service; health checks. `/shutdown` of the twin still answers only to 127.0.0.1 inside the container, so not to the network.
- `build.sh` decides itself whether `docker` needs sudo (user not in the group docker); it never has to be started with sudo.
- The generated Dockerfiles and the placeholder are written to `build/docker/` (not in the repo).

## New in P1V1R43

The Busicom 141-PF page of the twin (`/141pf`) gets the tabs of the CALC boards, made for the 141-PF: Lab, Block diagram, CPU, Source. (The user confirmed on the board that the paper roll of R41 can be pulled back.)

- **Lab:** logic analyzer over the 4004's ports in 4004 time.
  - Traces: TEST (sector pulse), INDEX, KB CLK, DATA, PR CLK, ROWS, FEED, FIRE, RED, ADVANCE, LAMPS.
  - Window 5, 28, 364 or 728 ms, with sector marks; trigger on FIRE, ADVANCE or TEST; hold.
  - Below the traces: the keyboard 4003 and the printer chain as bit rows, and the key matrix as the 4004 scans it (selected column, held keys, the switch columns).
- **Block diagram drawn from the manifest:**
  - Chips, peripherals and wires with their pin names come from `boards/busicom141pf.board.json`; positions and routes are a hand layout.
  - Wires carrying a 1 light up; the boxes show port values, key column, drum sector, pulse, index, red ribbon and lamps.
- **CPU with two machines:**
  - the 4004: index registers, ACC, CY, TEST, PC with our label, the next instruction, and the circular address stack with its stale entries;
  - the pseudo-code machine: pseudo IP (R0R1 in page 3), byte, routine (100H + byte), the last ten steps;
  - the eight RAM registers with our names for their roles (KEYBUF, WORK, DIVD, RESULT, CONST, SUBTOT, TOTAL, MEMORY): digits, status characters, the decoded number.
- **Source:** our `asm/busicom141pf.asm`, live. PC in amber, last instructions light, the pseudo instruction being interpreted in blue; it follows the PC.
- **Single step** while paused: 1, 10 or 100 instructions, or one sector (2593 cycles).
- **Engine:** `Instrumented141` in `py/mcs4/twin141.py` records port changes, pseudo fetches and the last PCs. The board model the tests and the C++ model use is unchanged.
  - New endpoints: `GET /141pf/state?detail=lab|block|cpu|asm&ev=N`, `GET /141pf/asm`, `GET /141pf/manifest`, `POST /141pf/step {n | cycles}`.
- **Fix:** the paper note of R41 had taken the text key of the header link "← twin"; the link reads right again.
- **Tests:** `tests/test_twin_server.py` checks:
  - the events and their increments;
  - registers, RAM names and the result in WORK;
  - pseudo instructions from page 3 and routines in page 1;
  - labels and lines of the source, the manifest;
  - single steps, refused while running;
  - the five tabs.
- **Docs and landing page:**
  - `docs/BUSICOM_141PF.md` with the tabs and four screenshots;
  - README en/de/ja;
  - landing page with screenshots of the lab and the block diagram, captions en/de/ja.
- Unchanged: cores, boards, firmwares; the touch firmware is rebuilt only for the new version string.

## New in P1V1R42

Landing page and documents brought up to date before the push to GitHub: the Busicom 141-PF and the ESP32-S3 touch version are now prominent. The design study is presented as the entry. A new outlook covers the 4004 idea in measuring instruments, with sources.

- **Landing page** (en, de, ja; also the static copy for GitHub Pages):
  - new section **"The original: the Busicom 141-PF prints again"** right after the hero, marked NEW: screenshots of the twin page and the touch board, facts (1280 bytes, 13 manual tapes, 26/26 runs Python = C++, 18 × 13 drum), four cards (own disassembly, timing is function, acceptance against the manual with the open deviation, haptics of 197x), link to `docs/BUSICOM_141PF.md`;
  - new section **"On the touch board: ESP32-S3"** with three screenshots (start screen, held sideways with the load, 141-PF) and three cards;
  - the design study is named the entry ("It teaches the machine; the 141-PF then proves it");
  - status updated: the touch version runs on the board, tested by the user, the 141-PF included;
  - code card: 312 + 26 runs;
  - history: 1971 with the first 4004 going to Busicom for the 141-PF; new 1975 (Fluke 6010A with 4040) and 1976 (Fluke 8500A with 8080A), with source links;
  - new section **"Outlook: from calculator to instrument"** – the 4040 in the Fluke 6010A synthesized signal generator (1975) as user-interface helper: keyboard entry with units, automatic range, justified number, ten presets, protective start attenuation, test-system interface. Sources: Microcomputer Digest, August 1975 (Bitsavers); Radiomuseum and the Fluke 8500A/8502A data sheet;
  - "Open the 141-PF" button (on GitHub Pages: link to the document); trademark notes for Fluke, NVIDIA, Waveshare, Busicom and Unicom;
  - four new images in `web/`, served by the twin at `/landing/…` and copied by `packaging/make_site.py`.
- **README en/de/ja:**
  - 141-PF at the top with both screenshots;
  - the design study as the entry;
  - touch version with four screenshots;
  - test status brought up to date (141-PF, the hardware tests by the user);
  - outlook "from calculator to instrument" with sources;
  - sources for the 141-PF and the instruments.
- **Design study** (Markdown en/de/ja, and the twin's Design study tab): the 4040 outlook ends with the Fluke 6010A and 8500A and a pointer to the 141-PF; history tab with the 1975 entry, in all three languages.
- **NOTICE.md:** Busicom and Unicom as historical companies, Shinshu Seiki, Fluke, NVIDIA and Waveshare added; the note on the dot-matrix fonts corrected (HP 1969 follows the HP Journal of February 1969).
- **THIRD-PARTY-NOTICES.md:** the touch firmware (ESP-IDF, LVGL, Montserrat, DejaVu Sans Mono) and the 141-PF (ROM provenance; facts-only references) added.
- **HARDWARE.md / HARDWARE.de.md:** section pointing to the original, the 141-PF.
- **Tests:** `tests/test_twin_server.py` checks the new landing sections, the four images and the Fluke source.
- Unchanged: cores, boards, firmwares; the touch firmware is rebuilt only for the new version string.

## New in P1V1R41

Finding of the user on the board (R40): the paper roll of the 141-PF could not be scrolled back. Now it can.

- **Touch board:**
  - Drag down on the paper strip to bring older lines into the window, drag up to come forward. A tap without moving returns to the line under the hammers.
  - A bar at the bottom of the window says how many lines back you are.
  - While you read, the printer goes on below and the view stays put.
  - The newest 240 lines are kept; you can pull back until the first line sits under the hammers again.
  - A drag on the paper never switches the calculator: the paper takes no part in the swipe gesture.
- **Twin page `/141pf`:** the same with the mouse: drag the paper down or turn the wheel (up to 400 lines); a click returns to the hammers. The note is in en, de and ja.
- **PC test of the touch interface:**
  - drag down scrolls back, drag up comes forward, a tap returns to live;
  - neither a vertical nor a sideways drag on the paper switches the calculator.
- Docs: touch doc and `docs/BUSICOM_141PF.md`.

## New in P1V1R40

The Busicom 141-PF on the ESP32-S3 touch board: the original program of 1971 prints on the touch screen, and every hammer stroke clicks.

- **C++ board model** `cpp/busicom141_board.hpp`, following `py/mcs4/board_141pf.py` line by line: keyboard 4003 with switches, drum with sector and index signals, the 20-stage hammer chain, red ribbon, feed, lamps; paper as a ring of lines.
  - The drum position is now exact in both models: integer units of 0.4 µs, 27 per machine cycle (28 ms = 70,000 units). This avoids floating-point boundaries.
- **ROM header** `cpp/busicom141pf_rom.h`, assembled from `asm/busicom141pf.asm` with the idle ranges of the manifest. `build.sh` compares the assembled program with `rom/busicom141pf.bin` byte for byte.
- **Twin comparison:** `tests/test_twins.py` runs 13 cases of the 141-PF on the Python and the C++ model, each on the 4004 and the 4040. Paper strip, red, lamps, cycles and load meter are identical in all 26 runs.
- **Host program:** `calc_host --fw busicom141pf [--dp N --round FL|5/4|IN] "KEYS"` prints the paper strip.
- **Touch firmware**, fourth firmware button **141-PF**:
  - paper strip in the printer window (monospaced paper font, red for negative totals), the line under the hammers filling while the drum turns;
  - panel with lamps OVF, NEG, M, decimal point selector, round off, PAPER FEED;
  - keyboard after the keyboard chart of the original operating instructions, with the overlined S, tall +, wide =, memory keys in two lines;
  - a short hard click on the buzzer for every hammer stroke (`sound::hammer()`), a key click for every tap;
  - each key held 60 ms and released 60 ms (queue), switches and feed through the same queue;
  - swipe order CALC8 → CALC8S → CALC7 → 141-PF; the 141-PF stays upright, and the landscape swipe skips it.
- **New fonts:** `font_keys_22.c` (Montserrat Medium 22 px with ÷ × − √ ◇) and `font_paper_18.c` (DejaVu Sans Mono Bold 18 px, Bitstream Vera license, with × ÷ √ ◇). Both are in the SBOM.
- **PC test of the touch interface:** chooses the 141-PF and checks:
  - typing 12.3 × 4.56 = prints 56.088;
  - the buzzer clicks for the strokes;
  - DP 3 and IN set on the panel; manual 1-3 prints −38.033 in red with the minus lamp lit;
  - the feed button prints empty lines; back to CALC8.
  - New screenshot `docs/images/touch_141pf.png`.
- Docs: `docs/ESP32_S3_TOUCH_28B.md` (Using it), `docs/BUSICOM_141PF.md` (On the touch board).
- **Not yet tried on the board itself.**

**Next:** the twin's tabs for the 141-PF – Lab (logic analyzer of drum, clocks and hammers), block diagram from the manifest, CPU with both machines (4004 and the pseudo-code interpreter), source with live PC; landscape view on the touch board.

## New in P1V1R39

The Busicom 141-PF gets its page in the twin: `/141pf`, linked next to the firmware buttons.

- **Keyboard after the keyboard chart** of the original operating instructions (4 groups: S̄ EX C CE · digits with 00 and point · − ◇ + ÷ × = · √ CM % RM M=− M− M=+ M+). The √ key sits in the free place next to CM. The computer keyboard works too.
- **Panel:** decimal point selector, round-off switch, paper feed button (held = empty lines), lamps OVF, NEG, M.
- **Paper strip** with the colour of every character. The line under the hammers fills row by row as the drum turns. Tear-off button.
- **Drum and hammers:** sector ring with index, TEST pin, ribbon, scanned key column, the 20 hammer stages; speed 100 %, 10 %, 1 %, pause.
- **Haptics of 197x in the browser:** a short click for every hammer stroke (Web Audio, can be switched off).
- **Type a sequence** with × clear button; the manual's examples as buttons.
- Languages en, de, ja; the language choice is shared with the twin and the landing page.
- **Engine** `py/mcs4/twin141.py`: the board model in its own thread, paced at the original speed. A tap holds the key for 60 ms of 4004 time and pauses 60 ms before the next. Up to 64 keys wait in a queue. The engine starts with the first request and pauses after 30 s without one.
- **HTTP:** `GET /141pf`, `GET /141pf/state?since=N` (only new lines); `POST /141pf/tap`, `/feed`, `/switch`, `/speed`, `/reset`, `/tear`.
- **Tests:** `tests/test_twin_server.py` checks the page and the endpoints, rejects wrong switches and keys, and has the twin print the manual's example 2-2 in real time, line by line.
- Docs: section "In the twin" with screenshot in `docs/BUSICOM_141PF.md`; README en/de/ja.
- Unchanged: board model, ROM, manifest, CALC8/CALC8S/CALC7, touch firmware (rebuilt only for the new version string).

**Next:** C++ board for the ESP32 touch version – paper strip, keyboard and switches on the screen, a click for every hammer stroke.

## New in P1V1R38

The Busicom 141-PF runs: the original program of 1971, unchanged, on our model of the board around it. It prints the tapes of its own operating instructions.

- **Board model** `py/mcs4/board_141pf.py`, written by us from published facts (4004.com listing, Tim McNerney's printer simulator, Chen Steenvoorden's emulator, the Unicom 141 manual – facts only, no code):
  - keyboard 4003 selecting a column with a 0; decimal point switch (0–6, 8) and rounding switch (FL, 5/4, IN) on columns 8 and 9;
  - drum of 18 × 13 characters, 13 sectors of 28 ms, sector signal active low on TEST, index on ROM 2;
  - 20-stage hammer chain in two cascaded 4003 (stage → column as documented);
  - red ribbon held until the paper moves;
  - paper feed button and three lamps.
  - The paper is a list of lines with the colour of every character. Two events, strike and advance, have hooks for the haptic click.
- **Terminal tool** `py/mcs4_141pf.py`: key sequence in, paper strip out (negative totals in red), with switches and lamps.
- **Manifest** `boards/busicom141pf.board.json`: five 4001, two 4002, three 4003, drum printer, keys, switches, lamps, TEST pin, 13 test cases. The analyzer passes it.
  - New, optional manifest fields: `test_pin`; `stack: "circular"` (the original leaves subroutines by jumping); `writes_ignored` for an input port that the program writes; peripheral `inputs`.
  - In tests: `switches`, `red`, and key names in brackets (`8[SQRT]`).
  - The analyzer knows the model `busicom141pf`. Its reading is the last printed line.
- **Our names and comments, stage 2a**, in `asm/busicom141pf.asm` (via the hints): main loop, key scan, drum sync, print loop, paper advance, lamps, entry of the pseudo-code interpreter. Round trip still identical. `idle_loop` of the manifest uses these names.
- **New test** `tests/test_141pf.py`, 84 checks:
  - 13 worked examples of the Unicom manual compared as whole tapes, colour and lamps included;
  - the six documented oddities of the original program;
  - four examples from Chen Steenvoorden's page;
  - key matrix and switches, hammer chain, red ribbon, feed button;
  - timing: a 2 ms sector pulse garbles the print, 5–14 ms print correctly.
- **Known deviation**, recorded in the test: manual 3-1 (40 ÷ 6, FL) shows 14 digits, the program gives 13. The run was traced, and the case that loses a digit the same way (3-4) matches the manual. See `docs/BUSICOM_141PF.md`.
- New doc `docs/BUSICOM_141PF.md` (sources and thanks); sections in README en/de/ja; `docs/BOARD_MANIFEST.md` extended. `tests/test_boards.py` now expects four manifests.
- Unchanged: CALC8, CALC8S, CALC7, twin interface, touch firmware (rebuilt only for the new version string).

**Next:** paper strip in the twin's web interface; C++ board for the ESP32 touch version (paper strip, keyboard and switches on the screen, a click for every hammer stroke); names for the pseudo code.

## New in P1V1R37

First step towards the Busicom 141-PF on the generic board (decided with the user: own disassembly, own comments, the 4004.com listing linked as the master work):

- **The original ROM:** `rom/busicom141pf.bin`, five 4001 = 1280 bytes (ROM 4 = optional square root). Binaries recovered by Tim McNerney and Fred Huettig with the Computer History Museum (2005), not a copyrighted work. Checked byte for byte against four published copies – Js141, AT4004, veniamin-ilmer/busicom and the code bytes of the annotated 4004.com listing (supplied by the user): all identical. Origin, hashes and checks in `rom/README.md`; SBOM entry.
- **Disassembler** `py/mcs4_disasm.py` (`py/mcs4/disasm.py`), 4004 and 4040: everything code unless a hint file declares data; jump targets get labels; the output is in the syntax of our assembler and is assembled back at once – the tool fails unless the bytes are identical.
- **`asm/busicom141pf.asm`:** stage 1, the raw disassembly with jump labels; data ranges are the two key tables and the pseudo code (the calculator logic is interpreted, not 4004 code). Hints with our notes in `asm/busicom141pf.hints.json`. Round trip identical: 1280 bytes. Not yet a board or firmware of the twin.
- **New test** `tests/test_disasm.py`: round trip of CALC8, CALC8S, CALC7 without hints; the 141-PF hash, its source assembling to the ROM and being what the disassembler makes; all 256 byte values with three second bytes, for 4004 and 4040.
- Unchanged: twin, touch firmware (rebuilt only for the new version string), everything else.

**Next:** our own names and comments in the 141-PF source; a decoder for the pseudo code; the board manifest with printer drum, hammers, three 4003 and the two switches; acceptance tests from the Unicom 141 manual and from the documented oddities of the original.

## New in P1V1R36

R35 runs on the board (user). Added at the user's request, from the Hewlett-Packard Journal of February 1969 ("Solid-State Displays", Fig. 2):

- **Font "HP 1969"** for the hex displays of CALC8 and CALC8S, next to 5 × 7 and 4 × 7: the numerals 0–9 of the HP 5082-7000, HP's first solid-state numeric indicator – a 5 × 7 field in which only the outline lights, like segments made of dots. Read dot by dot from the journal's photograph. The indicator had no letters; A–F are our own design in its style (CALC8 shows hex and the error as EEEEEEEE).
- **Twin:** the Matrix button cycles 5 × 7 → 4 × 7 → HP 1969 (`py/mcs4/render.py`, `FONT_HP`; `--matrix hp`).
- **Touch board:** BOARD tab, three buttons "5 x 7 | 4 x 7 | HP 1969" instead of the 5 × 7 switch (`leds.cpp`, `leds::Font`). Trademark note for HP on the board and in the docs.
- **New test** `tests/test_fonts.py`: the board's font tables equal the twin's dot for dot (3 × 16 characters); the HP numerals light only their outline. PC test of the touch interface: CALC8 in HP 1969, screenshot `touch_calc8_hp`.
- Unchanged: everything else.

R36: the touch firmware is unchanged in R37.

## New in P1V1R35

R34 runs on the board (user). Added at the user's request:

- **Swipe to the next calculator:** in portrait on the CALC tab left (next) or right (previous), in landscape up (next) or down (previous); CALC8 → CALC8S → CALC7 → CALC8, each keeps its state, the keypads and the firmware buttons follow. Anywhere but on the keypads: a key acts as the finger comes down (as in the twin), so a swipe starting on a key would first press it. Not on the BOARD tab (touch test area). LVGL's gesture detection; a short click confirms.
- PC test: two swipes left and two right in portrait, a swipe on the keypad that must not switch, four swipes in landscape with the keypad following.
- Unchanged: everything else.

R35 tested on the board by the user.

## New in P1V1R34

R33 runs on the board (user): the orientation is right. Finding (user): in the load strip, in the twin and on the board, values already measured wobbled as they ran to the left – which makes the display look faulty.

- **Cause:** the 10 ms columns were counted back from the current millisecond, so their borders moved with every picture; a spike fell now into one column, now half into two. Checked: the old way changed measured columns in every one of 60 consecutive milliseconds.
- **Fix:** the columns sit on fixed stretches of 4004 time (0–9 ms, 10–19 ms, …). A measured column never changes; the picture moves on by whole columns, only the running column at the right grows. Board (`chart.cpp`) and twin (`load.py`, `JobLog.view`).
- **Tests:** millisecond by millisecond over 60 ms, a measured column must stay exactly the same and the strip must move on by whole columns – for the twin's steps (`tests/test_load.py`) and for the pixels the board draws (`tests/touch_ui`).
- Unchanged: everything else.

R34 tested on the board by the user.

## New in P1V1R33

R32 runs on the board (user; the flash script found the port). The landscape view turned wrong: upright it showed landscape and the other way round – the motion sensor sits turned by 90° on the board.

- **Sensor axes set from the board's readings** (user): upright x +0.86 g, right edge up y +0.91 g. The sensor's x points to the top edge, its y to the right edge: `IMU_SX_AXIS = 1`, `IMU_SY_AXIS = 0`, both signs positive (`ui.cpp`). The PC test now uses these readings and checks: upright = portrait, right edge up = landscape.
- **BOARD tab:** the diagnosis lines are shorter and wrap instead of being cut ("Motion: x … y … z … g, portrait"; "Sleep: …; woken: line, look, motion").
- Unchanged: everything else.

R33 tested on the board by the user: the orientation is right.

## New in P1V1R32

Reported by the user: the board's port changes after it slept (COM7 became another COM number), so flashing with a fixed port fails.

- **Flash scripts that find the board by themselves:** `esp32/idf/flash_touch.ps1` (Windows) and `esp32/idf/flash_touch.sh` (Linux, macOS). They look only for the Espressif USB device (vendor ID 303A) – no probing of other serial devices, as esptool's own search without `-p` would do – wait up to 5 s for it, ask if there are several, check the image against its `.sha256`, optionally back up the whole flash first, then write it. The Linux script asks for `sudo` only if the user is not yet in the port's group. Tested here: hash right, hash wrong, no board (Linux script); the Windows script could not be run here.
- Docs: section 2 of `docs/ESP32_S3_TOUCH_28B.md` starts with the scripts; the manual commands stay.
- Unchanged: the firmware itself (same sources as R31, rebuilt with the new version string).

The flash script was used by the user on Windows.

## New in P1V1R31

R30 runs on the board (user). Added at the user's request – the load of the 4004, everywhere:

- **Load meter** (`py/mcs4/load.py`, `cpp/load.hpp`): the 4004 never idles; without a key it runs its scan loop. The meter sees every instruction (address, cycles) and counts the cycles outside the loop: per millisecond of 4004 time (ring of 4096 ms) and per job (from leaving the loop to coming back). The cores themselves are unchanged; both got an optional per-instruction observer (`meter` in Python, `onStep` in C++). `tests/test_twins.py` now also compares the meter of both cores: 312 runs identical.
- **Board manifests:** new optional field `idle_loop` (label ranges): CALC8 `MAIN..KEY`; CALC8S `MAIN..UPDM` and `KSCAN..KEY` (the display update after a key counts as work); CALC7 `MAIN..UPD7` and `SCAN7..SHL` (the multiplex routine lies further down). The assembler writes them into the ROM headers (`--board`, `<NAME>_IDLE`); the analyzer checks the labels and that, without a key, not one cycle is spent outside the loop. Documented in `docs/BOARD_MANIFEST.md`.
- **Jobs per operation:** a calculator computes an operation when the next one or = comes, so the job of = (or of the next operator) belongs to the operation still pending. Measured: CALC8 12×34= 12.4 ms, 99÷7= 39.1 ms; CALC8S 13.7 and 40.4 ms; CALC7 93 and 274 ms. New test `tests/test_load.py` (no busy cycle without a key, one job per key, ÷ > × > +, on all three firmwares).
- **Twin:** card "4004 load" on the calculator tab and in the lab: strip of the last 3.2 s (per 10 ms), time per operation (newest bar, longest tick), load of the last second. English, German, Japanese. `/state` carries `load`.
- **Touch board, held sideways** (640 × 480, LVGL software rotation): display and keypad left, load strip and time per operation right, counters top right. Turns when an edge points up for 0.4 s; lying flat changes nothing; the start screen stays upright; switch "Turn with the board" on the BOARD tab. New: `loadlog.h`, `chart.cpp`, `orient.h`, `font_ui_14.c` (Montserrat 14 px with ÷ × −).
- **Motion sensor QMI8658** (I2C 0x6B/0x6A, accelerometer, low power): direction, and wake-up by motion – dimmed, a move brings the light back; asleep, the 250 ms look also reads the sensor, so picking the board up wakes it. Nothing is pressed by it. BOARD tab: reading and direction; sleep line counts "motion".
- Unchanged: calculators, displays, keypads, sound, zoom, dimming, sleep.

**Not tested yet:** R31's landscape view on the board – the sensor's axes relative to the screen (set in `ui.cpp`, `IMU_SX_AXIS` and neighbours), the speed of the rotated picture, and wake-up by motion.

## New in P1V1R30

R29 runs on the board (user): about 0 mA while asleep, awake at once on a touch. The double tap that returns a zoomed start screen to the full page worked only sometimes.

- **Double tap as on Android:** the second finger must come down within 300 ms after the first one left (not before 40 ms, within 100 px of it), and the page jumps back as that finger comes down. Before, the time from the first release to the second release had to stay under 350 ms – an unhurried double tap often took longer. That finger then neither moves nor closes the page.
- **Display off and sleep after 10 minutes** instead of the 60-second test value; switch label to match.
- PC test: two taps 450 ms apart are no double tap; an unhurried one (130 ms down, 250 ms apart) is, and does not close the page; sleep after 10 minutes and not before.
- Unchanged: everything else.

R30 tested on the board by the user.

## New in P1V1R29

R28 runs on the board (user): dimming works. Added at the user's request – second stage of saving power:

- **Display off and light sleep after 60 s without a touch** (test value; 10 minutes once tested): backlight off, ST7701 display off and sleep in, ESP32-S3 in light sleep. A touch wakes it: ST7701 sleep out and display on, the picture stream restarted, the chosen backlight level back; the calculator goes on where it was. The waking touch presses no key.
- Light sleep only with the picture off: the panel has no frame memory and is fed about 40 times a second; ESP-IDF's RGB panel driver rules out light sleep while it runs.
- Wake-up by the GT911's interrupt line (GPIO 16, level from its trigger mode at 0x804D) and, as a fallback, a look for a finger every 250 ms.
- **BOARD tab:** switch "Display off, sleep after 60 s"; diagnosis line "Sleep: n x, last … s; woken by touch line …, by look …", to see on the board which wake-up path works.
- PC test: no sleep before 60 s, asleep after, the waking finger presses no key, the next one does, no sleep when switched off.
- Unchanged: calculators, displays, keypads, sound, zoom, dimming, the twin.

R29 tested on the board by the user: about 0 mA asleep, awake at once on a touch.

## New in P1V1R28

R27 runs on the board (user): zoom and fine print work. The user measured the supply current: about 105 mA at 100 % backlight, 85 mA at 80 % (default), 52 mA at 5 %. Added at the user's request:

- **Screen saver:** after 30 s without a touch the backlight drops to 5 %; a touch restores the chosen level. The waking touch is not passed on, so it presses no key and closes nothing. Never fully dark (a dark screen would look switched off).
- **BOARD tab:** switch "Dim to 5 % after 30 s idle" (on by default); the backlight slider keeps its level while dimmed.
- Board support: `ws28b::backlight_saver()` sets the panel's level without changing the chosen one.
- PC test: no dimming before 30 s, 5 % after, the waking tap presses no key, the next tap does; no dimming when switched off.
- Unchanged: calculators, displays, keypads, sound, zoom, the twin.

R28 tested on the board by the user: dimming works.

## New in P1V1R27

R26 runs on the board (user, flashed from Windows). Added at the user's request – the board's touch controller reports several fingers:

- **Start screen zooms like a phone:** two fingers spread or pinch (1× to 3×, the point between the fingers stays under them), one finger moves the enlarged page, a double tap returns to the full page. At full page a tap closes it, as do 15 s without a touch; an enlarged page stays open.
- **Sharp when enlarged:** the page is now held at 960 × 1280 (twice the panel) and drawn by the new `zoom.cpp`: averaged 2:1 at full page, nearest pixel while the fingers move, bilinear when they rest. `make_splash.sh` draws both sizes; `splash.png` stays as the 480 × 640 preview.
- **Fine print on the BOARD tab:** two fingers set its type size in five steps, 14 to 28 px (Montserrat 16 and 24 added); the text flows anew, so it stays sharp. While two fingers are down the tab does not scroll.
- **Touch driver:** reads the first two of the GT911's up to five points (`ws28b::touch_points`), counts two-finger reads in the diagnosis.
- **Docs:** section 2 points Windows users to the PowerShell check, which now compares the hash itself (there is no `sha256sum` on Windows).
- PC test: pinch, move, tap and timeout rules of the enlarged page, double tap back to exactly the full page, fine print larger and smaller; screenshots `touch_splash_zoom`, `touch_board_fine`. The PC test rebuilds LVGL when its configuration changes.
- Unchanged: calculators, displays, keypads, sound, the twin.

R27 tested on the board by the user: zoom and fine print work.

## New in P1V1R26

R25 runs on the board, flashed from Linux and from Windows on ARM64 (user). The start screen was readable but plain; reworked at the user's request:

- **Start screen in the style of an early-1970s data sheet** instead of black: tinted graph paper, chocolate-brown, burnt-orange and harvest-gold stripes, small spaced technical labels, thin rules, three boxed figures, a dimensioned drawing (2.54 mm pitch, FIG. 1), the headline of Intel's announcement in Electronic News of 15 November 1971, and the note that what follows is not the Busicom 141-PF but a design study. All texts centred and one size smaller.
- **The chip redrawn, smaller:** white ceramic with the traces shimmering through the glaze and fanning in from every pin to the die cavity in the centre (outer pins to the short sides, none crossing), gold-plated leads, gold lid marked 4004. Still an own drawing, no photograph, no logo.
- The page is one picture: `esp32/idf/art/draw_splash.py` draws it, `esp32/idf/art/make_splash.sh` converts it into `main/img_splash.c` (480 × 640, RGB565, in flash). Replaces `draw_chip.py`, `c4004.png` and `img_c4004.c`.
- **Docs:** the Windows path (PowerShell, winget Python, esptool in a venv, the port via `VID_303A`, `Get-FileHash`), as used on the ProArt; Espressif's ESP-IDF installer named as the alternative.
- Unchanged: calculators, displays, keypads, sound, BOARD tab, the twin.

R26 tested on the board by the user.

## New in P1V1R25

R24 runs on the board (user). Added at the user's request:

- **Start screen:** the C4004 with its data (November 1971, 2,300 transistors, 10 micrometre process, 740 kHz) and a homage to Federico Faggin, Marcian "Ted" Hoff, Stanley Mazor and Masatoshi Shima; made for the Busicom 141-PF. A tap closes it, otherwise it closes after 15 seconds; a button on the BOARD tab opens it again. Trademark note on the screen itself.
- **The chip is an own drawing** (`esp32/idf/art/draw_chip.py` → `art/c4004.png` → `main/img_c4004.c`): white ceramic DIP-16 with grey traces and gold lid, transparent background, no photograph and no manufacturer logo. The freely licensed photographs of the 4004 found carry the Intel logo or allow non-commercial use only.
- **BOARD tab:** the project's address github.com/artkeller/MCS4-Twin and the trademark notes (Intel, MCS-4, Waveshare, Espressif, ESP32, ESP-IDF, LVGL, Busicom; Montserrat under SIL OFL 1.1).
- PC test: start screen shown at start, closed by a tap, opened again by the button, closed by itself after 15 s; screenshots.
- Unchanged: calculators, displays, keypads, sound, the twin.

**Not tested yet:** R25 on the board.

## New in P1V1R24

The touch version, tried by the user on the board with R23: display, colours and touch work, all three calculators run (the GT911 needed its INT line low for 50 ms after reset – the R23 fix). Then the same care as in the twin:

- **The twin's displays, deep red:** CALC8 and CALC8S with eight hexadecimal dot-matrix displays with latch and the minus lamp, fonts 5 × 7 and 4 × 7 identical to `py/mcs4/render.py` (checked dot for dot); CALC7 with nine multiplexed seven-segment digits, the twin's segment shapes, decimal points, glow and afterglow. Drawn by `leds.cpp` without LVGL, anti-aliased; the seven-segment masks are made once, a frame costs about 0.2 ms on a PC.
- **The twin's keypads:** CALC8 and CALC8S 7 8 9 ÷ / 4 5 6 × / 1 2 3 − / C 0 = +; CALC7 C CE ÷ × / 7 8 9 − / 4 5 6 + / 1 2 3 = (two rows tall) / 0 (two columns wide) . ; the twin's key colours for digits, operations and clear keys. Key font Montserrat Medium with ÷ × − (SIL OFL 1.1, from LVGL, converted with lv_font_conv).
- **Sound the 1972 machines never made** (buzzer on EXIO8, in the emulation, not in the firmware): a short click per tap, and a game-style "da-da-da-daaa" once when a calculator turns to its error display (EEEEEEEE, Error); not again when switching back to a board that already shows it. Switch on the BOARD tab.
- **BOARD tab:** sound on/off, dot matrix 5 × 7 or 4 × 7, touch controller with its counters (the diagnosis line left the CALC tab).
- **PC test:** keypads in the twin's places, one click per tap, error signal once on CALC8 and CALC7 and not on switching back, results on both calculators; screenshots in `docs/images/`.
- SBOM: the key font with its own licence and the file's hash.
- Unchanged: the twin, the cores and ROM images, the serial sketches, the designer.

**Not tested yet:** R24 on the board (displays, keypads, sound).

## New in P1V1R23

First run of the touch firmware on the board: display and colours right, touch without effect. The log showed the GT911 answering on 0x5D with its product id, but its configured resolution read as 0 x 0.

- **GT911 reset** as Goodix specifies it and as the ESPHome set-up of this board does: INT held low for 50 ms after reset rises (was 10 ms), then released, then 100 ms before the first access.
- **Diagnosis:** every GT911 transfer is checked; the log shows the raw configuration bytes, status changes, touch down with coordinates and touch up. A line on the CALC tab shows reads, errors, buffer-ready reads, points, the last status byte and the last coordinates – readable without the BOARD tab, which itself needs touch.
- Unchanged: everything else.

## New in P1V1R22

The touch version, on the Waveshare ESP32-S3-Touch-LCD-2.8B (`docs/ESP32_S3_TOUCH_28B.md`).

- **Firmware** `esp32/idf/mcs4_touch_28b/` (ESP-IDF 5.5, LVGL 9.2.2): CALC8, CALC8S and CALC7 with a touch keypad at the original 740 kHz, the same core, ROM images and key timing as the twin; core 0 runs the interface, core 1 the calculator, joined only by a key queue and a display snapshot. Tab BOARD: colour bars, touch test with coordinates, backlight, touch controller, memory, versions. Copyright at the bottom left.
- **Own board support** (`board_ws28b.cpp`): TCA9554 expander (buzzer off), ST7701 set-up over 9-bit SPI, RGB panel with the frame buffer in PSRAM and bounce buffers, PWM backlight, GT911 with address detection and orientation from its configured resolution. The panel's register values come from two independent open projects for this board and agree byte for byte; no code taken over (no licence stated there).
- **Build** `esp32/idf/build_touch.sh`: fetches LVGL at a pinned commit and checks it, builds, writes one image for address 0 with its SHA-256. Shipped image built with ESP-IDF v5.5.6. **Reproducible:** no build paths and no build time in the image; two builds from different folders gave the same image byte for byte, so a rebuild can confirm that the shipped image comes from these sources.
- **PC test of the interface** `tests/touch_ui/` (in `build.sh`): the unchanged `ui.cpp` with LVGL on a memory display, real emulator cores, simulated finger taps on the keypad's coordinates; checks 12×34= on CALC8, a dimmed key without effect, 1/3×3= and 2−5= on CALC7, the firmware switch keeping each board's state, the touch area; screenshots in `docs/images/`.
- **Backup and restore** of the factory firmware with esptool documented, including the USB and permission pitfalls met on the way.
- SBOM: the touch firmware's sources, and LVGL and ESP-IDF as compiled-in components with version and commit.
- Unchanged: the twin, the cores and ROM images, the serial sketches, the designer.

**Not tested yet:** the touch firmware on the real board (panel set-up, GT911, RGB timing); the headless sketch on a real ESP32.

## New in P1V1R21

Fixes after the first attempt to run the benchmark against local models behind Open WebUI.

- **Damaged addresses are named:** a terminal had pasted control characters into the shell, and `MCS4_AI_BASE_URL` ended in `/api~`; every request got HTTP 405 without a hint why. The connector now refuses a base URL that is not a plain http(s) address and says what it saw; HTTP 404 and 405 errors name the address used and point to the base URL and model name, 401 and 403 to the key.
- **`--ask-key`** for the designer and the benchmark: asks for the API key without echo, so it stays out of the shell history and the environment, and no `read` line has to be pasted.
- **Quiet build:** the benchmark test no longer prints its whole run into the build output.
- Docs: `docs/BENCH.md` with the setup for Open WebUI as three typed lines and a note on paste artefacts.
- Unchanged: everything else.

**Not tested yet:** the benchmark against real local models; the headless sketch on a real ESP32.

## New in P1V1R20

Before the generic board: local models. The same tasks for every model, scored by the twin, so that the choice of model rests on measured results.

- **Designer benchmark** (`py/mcs4_bench.py`, `bench/ladder.json`, `docs/BENCH.md`): four tasks of rising difficulty – copy a calculator, change it (x² key), write a counter, write a stopwatch – each with acceptance tests the model never sees (new: `acceptance/square.accept.json`, `acceptance/counter.accept.json`). Runs over several models of one provider; `SCORE.md` and `score.json` with own checks, acceptance, rounds, tokens, seconds and the origin of the ROM, written after every task. The unchanged CALC8 passes the first task and fails the others, so a copied example does not climb the ladder.
- **Context check** (`--check-context`, and automatically before a model's benchmark tasks): random codes at the start and the end of the system prompt must both come back. A server with too small a context window (Ollama's default) cuts the prompt without an error; such a model is now caught instead of designing from a fragment.
- **Local models:** Ollama behind Open WebUI works through Open WebUI's OpenAI-compatible interface (`/api`, with an Open WebUI API key), documented. `<think>` blocks of reasoning models are removed, and the last code blocks of an answer count, so drafts are not taken for the design. Timeout for OpenAI-compatible servers 1800 seconds.
- **Reproducibility:** `PROVENANCE.md` records the SHA-256 of the system prompt and the model as the server reported it.
- Tests: the benchmark against a fake OpenAI-compatible server – context check passed and failed, skipped model, think drafts ignored, copy task passed, counter task caught by its acceptance tests, score files, no key in any file.
- Unchanged: cores, firmwares, ROM images, the twin, the ESP sketches, the designer's request format.

**Not tested yet:** the benchmark against real local models; the headless sketch on a real ESP32.

## New in P1V1R19

The first stopwatch written by a model passed its own tests, and the user's six independent checks in the twin confirmed it to the tenth of a second. Those checks are now part of the designer.

- **Acceptance tests** (format `mcs4-accept/1`, `docs/BOARD_MANIFEST.md`): a person's own test cases in a file of their own, apart from the manifest. `py/mcs4_analyze.py --accept FILE` runs them against any design; `py/mcs4_design.py --acceptance FILE` runs them after the model's own checks.
- **Hidden from the model:** the acceptance tests never enter the prompt (a test proves it). A design counts as passed only when it passes both. If it passes its own tests and fails the acceptance, the session stops without further paid rounds and says so. `--show-acceptance` sends the failures back to the model, and the provenance records that they were shown.
- **Provenance:** file name, SHA-256 and a table of every acceptance test with expected and shown display.
- **Examples** in `acceptance/`: `stopwatch.accept.json` (the user's six checks, with ±1 tenth where the moment of a key matters) and `calc8.accept.json` (eight calculations; CALC8 and CALC8S pass, CALC7 fails because its display differs, as it should).
- Tests: acceptance against the built-in boards, refused wrong files and wrong models, the designer with hidden, failing and shown acceptance tests.
- Unchanged: cores, firmwares, ROM images, the twin, the ESP sketches; the designer without `--acceptance` behaves as in R18.

**Not tested yet:** a live session with acceptance tests; the headless sketch on a real ESP32.

## New in P1V1R18

After a live session in which a stopwatch request spent the whole output limit of 32,000 tokens on the model's thinking and returned no text.

- **Time in tests:** `~N` in a key sequence lets N milliseconds pass without a key (at most 60,000), and `expect` may be a list of accepted displays. Until R17 a test could not let time pass, so a time-dependent design had no testable form. The analyzer checks every sequence for unknown keys and too long waits.
- **Thinking controls** for the Anthropic API, after the Claude API documentation: `--effort` (`output_config.effort`: low, medium, high, xhigh, max), `--thinking` (`between_tools` skips the thinking before the answer), also as `MCS4_AI_EFFORT` and `MCS4_AI_THINKING`. Unset, nothing is sent and the model's defaults apply, as before. The console shows the setting with the model name.
- **Budget:** `--budget N` (`MCS4_AI_BUDGET`) stops a session before a request once N output tokens, thinking included, are spent. After an aborted session the console shows what was spent.
- The error for a limit used up by thinking names all three remedies.
- Tests: waits and their length in machine cycles, lists of accepted displays, invalid sequences, effort and thinking in the request and not sent by default, unknown effort refused, budget stops the next request.
- Unchanged: cores, firmwares, ROM images, the twin, the ESP sketches; the request format when none of the new options is set.

**Not tested yet:** a live session with the new options; the headless sketch on a real ESP32.

## New in P1V1R17

Fixes from the first successful live sessions with `claude-sonnet-5-5` (details in `docs/DESIGNER.md`).

- **Every test case starts from power-on.** Until R16 the analyzer ran all test cases one after another on the same board. The built-in calculators never noticed, because their tests begin with C; a designed counter whose tests began without a reset counted on from the previous test and failed, and nothing told the model why.
- **The prompt says how the twin tests:** power-on time, how long each key is held (43 ms, many keyboard scans), the pauses, when the display is read, the key names, and that real 4002 chips do not promise zero RAM. Generated from the twin's own constants (`board_manifest.test_procedure()`), so it cannot drift. A failing test now says that it started from power-on.
- **Origin of a design** (`py/mcs4_romdiff.py`): the assembled ROM is compared with the worked example, or with the closest built-in firmware: identical, changed (sequence similarity, bytes equal at the same address, first difference) or new. The designer shows it on the console and in `PROVENANCE.md`. The first live run had passed with a byte-for-byte copy of the example.
- **Comment rule in the prompt** no longer asks for a comment on every line; it contradicted the rule for a compact answer and cost output tokens.
- Tests: independent test cases, the test procedure in the prompt, the ROM comparison, the origin in the provenance.
- Unchanged: cores, firmwares and ROM images, the twin, the ESP sketches.

**Not tested yet:** a live designer session on R17; the headless sketch on a real ESP32.

## New in P1V1R16

Fix release after the first live designer session with the Anthropic API, which failed: the answer was cut off at the output limit of 16000 tokens in round 1, the second request spent its whole limit on the model's reasoning and returned no text, and the paid answer of round 1 was not kept.

- **Streaming** for the Anthropic API (server-sent events): long answers no longer run into the request timeout, and the output limit is now 32000 tokens per request (`MCS4_AI_MAX_TOKENS`, `--max-tokens`).
- **Continuation:** an answer cut off at the output limit is continued where it stopped (up to three times, `MCS4_AI_CONTINUE`) and joined, instead of being sent back as "incomplete" and paid for again. The same for OpenAI-compatible servers (`finish_reason: length`).
- **Clear error** when the whole limit went into reasoning and no text came, with the remedy.
- **Every raw answer is kept** in `designs/<name>/round-NN.answer.md`, and `PROVENANCE.md` is written after every round, so an aborted session leaves its record.
- **Token count** per round and in total on the console and in `PROVENANCE.md` (input, output, cache read and write, stop reason), to compare with the bill.
- **Prompt caching:** the system prompt (10 000 to 33 000 characters) is marked for caching, so later rounds and continuations read it from the cache at a fraction of the price.
- **Prompt:** the model is asked for a compact answer (one comment line per routine, no banner blocks), notes first, manifest last.
- Tests: streaming against a fake server, cache marker, token count, continuation of a cut-off answer in the connector and in the designer loop, reasoning that uses up the limit.
- Unchanged: everything else, including cores, firmwares and ROM images.

**Not tested yet:** a successful live designer session; the headless sketch on a real ESP32.

## New in P1V1R15

The first step from a twin with three built-in boards to a twin that shows any board, and an AI designer whose work the twin checks.

- **Board manifests** (`boards/*.board.json`, format `mcs4-board/1`, described in `docs/BOARD_MANIFEST.md`): firmware, chips, port wiring, peripherals and test cases of a board as data; one for each of CALC8, CALC8S and CALC7.
- **Analyzer** (`py/mcs4_analyze.py`, `py/mcs4/board_manifest.py`): checks a manifest against what its firmware really does: structure, assembly for the declared CPU, every ROM page with a declared 4001, every port and RAM chip the firmware touches declared with the right direction, stack depth, and the test cases on the twin. Unknown board models run in neutral mode (no peripherals, tests skipped and reported). On its first run it found an error in a manifest: `2+3*4=` gives 20 on these left-to-right calculators, not 14.
- **AI connector** (`py/mcs4/ai.py`): one interface for Claude through the Anthropic API, for any OpenAI-compatible server (Ollama, LocalAI, vLLM, llama.cpp) and for replaying recorded answers. Settings from the environment or a JSON file outside the repository; keys never written anywhere. Standard library only.
- **Designer** (`py/mcs4_design.py`, prompt `prompts/mcs4_designer.md`, `docs/DESIGNER.md`): request in plain words → notes, assembler source and manifest from the model → assembler and analyzer → findings back to the model, until the design passes or the rounds are used up. The system prompt carries all knowledge (an API call knows nothing of earlier chats); its reference appendix is generated from the assembler and the manifests. Results and `PROVENANCE.md` in `designs/<name>/`.
- **Headless ESP32 sketch with all three calculators** (`esp32/mcs4_twin_serial/`): CALC8, CALC8S and CALC7 at original speed over the serial console, switched with `#8`, `#s`, `#7`; each board keeps its own state. Tested on the PC with a simulated clock across the `micros()` overflow.
- **1972 terminal look** for the execution log and the listing (button "1972 terminal"): a softer P1 phosphor green with bloom and scan lines; the source page uses the same green now.
- `.gitattributes`: GitHub counts the `.asm` files as Assembly instead of IBM HLASM, the vendored Sunshine and the docs no longer distort the language bar.
- Tests: board manifests (passing manifests and six kinds of broken ones), designer loop with recorded answers, both providers against a fake server on 127.0.0.1.
- Unchanged: CPU cores, firmwares and ROM images byte for byte, start and service behaviour.

**Not tested yet:** a live designer session with the Anthropic API or a local model; the headless sketch on a real ESP32.

## New in P1V1R14

- **Source page** for the three firmwares (`/asm/`, tab "Source ↗" in the twin, opens in its own browser tab so the twin keeps running): CALC8, CALC8S and CALC7 as sub-tabs, every source line with ROM address and bytes from the twin's own assembler run.
- **Syntax highlighting** in the colours of current editors for assembly – instructions, directives, labels, symbols, numbers, register pairs, JCN conditions, comments; 4040-only instructions marked. As a counterpoint the three looks of 1972: green phosphor, amber and white on a monochrome terminal, with a faint scan-line glow.
- Search with hit count (Enter / Shift+Enter jumps, × clears), addresses and bytes switchable, click on a symbol jumps to its definition, deep links per line (`/asm/?fw=calc7#L380`), download of the `.asm` file (`/asm/calc8.asm` and so on). English, German, Japanese; choices of language and look are remembered.
- The same page is part of the GitHub Pages site (`build/site/asm/`), with the way back leading to the project page; the landing page links to it in "Real code".
- Tests: assembler page and source downloads.
- Unchanged: cores, firmwares, ROM images, start and service behaviour.

## New in P1V1R13

- **Epilogue "55 years later"** in the design study (English, German, Japanese) and as a section of the landing page: what the 4004 changed – not speed but method, logic written instead of wired; the trade in miniature in the lab (CALC8 → CALC8S: two 7404 gone, firmware +41 bytes); and the scale of 2026 (NVIDIA Rubin, 336 billion transistors, about 146 million times the 4004), with sources.
- **GitHub Pages:** `packaging/make_site.py` writes the landing page as a static site to `build/site/`; on Pages "Open the twin" becomes "View on GitHub". Workflow `.github/workflows/pages.yml` publishes it.
- Landing page: `git clone` line in "Run it yourself", footer links to the repository and to the sister project MCS40-Twin (4040).
- README (all three languages): the lab animation directly below the title (`assets/lab.gif`, copied from `web/lab.gif` by the build), project page and sister project linked.
- Repository addresses: `https://github.com/artkeller/MCS4-Twin` and `https://github.com/artkeller/MCS40-Twin` (in `web/index.html`, `packaging/sbom.py` and the READMEs).
- Unchanged: cores, firmwares, ROM images, interface of the twin, start and service behaviour.

## New in P1V1R12

- **English is the default for everything.** The repository – code comments, command-line and test output, build and service scripts, schematics, README, hardware notes, this file – is now in English. German and Japanese are alternative languages of the landing page, the twin and the design study.
- **Japanese** (日本語) added throughout: landing page, all twin texts, execution log, design study, history, displays and documents (`py/mcs4/content_ja.py`, polite です/ます style). `README.ja.md` added.
- Content restructured: `py/mcs4/content.py` holds the English base; `content_de.py` and `content_ja.py` overlay the texts by position (`content_en.py` removed). `trace_calc8.py` carries English, German and Japanese per message; the text field `m` of a log line is now English, and the script-mode log (`--trace`) prints English block names.
- Landing page rewritten for three languages with English as default (shared language choice with the twin, `?lang=en|de|ja`).
- **Responsive interface:** the lab uses three columns from 1600 px window width, two from 900 px (log below), one below that; the log height follows the window; the control bar stays visible on short screens; tables scroll inside their cards on phones; the block diagram tab fits the window height. Full view from a 14-inch notebook. Checked at 390, 768, 1024, 1280, 1440, 1600, 1707 and 1920 px in all three languages without page overflow.
- **SBOM:** `packaging/sbom.py` writes CycloneDX 1.6 with the BSI TR-03183-2 properties (executable, archive, structured, filename, effectiveLicence), SHA-256 and SHA-512 per file, for 35 shipped files including the three ROM images; build tools listed with scope `excluded`.
- **SBOM report:** `packaging/report.py` runs CycloneDX Sunshine (vendored in `packaging/third_party/sunshine/`, pinned by commit and SHA-256) and embeds its web libraries, fetched from the npm registry and checked against `packaging/webassets.lock.json`. The report opens offline. Build options `--no-report`, `--offline`, `--relock`.
- GitHub standard files: `LICENSE` (MIT), `SECURITY.md`, `CONTRIBUTING.md`, `THIRD-PARTY-NOTICES.md`, `.gitignore`, CI workflow for Ubuntu and Windows (`.github/workflows/build.yml`).
- Renamed for English: `docs/*_schaltbild.*` → `docs/*_schematic.*`, `docs/DESIGNSTUDIE.md`/`DESIGNSTUDY.en.md` → `docs/DESIGN_STUDY.md`, `.de.md`, `.ja.md`; `docs/HARDWARE.md` English, `docs/HARDWARE.de.md` German. Screenshots retaken in English (plus one Japanese).
- Fixed: the SVG display image (`--svg`) had `100%%` as background size (pre-existing since R0).
- Unchanged: CPU cores, firmwares and ROM images byte for byte; start and service behaviour of R11.

## New in P1V1R11

- **One port, one twin:** `build.sh` and `build.cmd` first stop any twin on port 4004 – also one from another folder or an older release (reason: on Windows the R9 twin kept running after building R10) – and start the twin of their own folder at the end. If the build fails, none runs afterwards.
- `service.sh` and `service.cmd`: `stop` and `restart` end any twin on the port, first via `POST /shutdown`, for older releases via the process list (Linux: `ps`, only Python processes running `twin_calc8.py --serve` on this port; Windows: PowerShell `Get-CimInstance`). `start` does not silently take over a foreign twin but names release and folder and points to `restart`.
- An installed user service (systemd) or Startup entry (Windows) that still points to another folder is switched to the current folder on `restart`.
- Twin: the state reports `version` and `dir`; `POST /shutdown` stops it, from 127.0.0.1 only.

## New in P1V1R10

- **Twin multilingual (German, English):** all tabs, block diagrams, data bus and logic analyser, CPU view, status line, execution log (also when saved), design study, history, displays and documents. Switch at the top right; `?lang=de|en`; the choice is shared with the landing page. Numbers in the format of the language.
- Texts separated from code: `py/mcs4/ui_text.py` (interface), content overlay module (merged by position with `content.py`), message keys in the execution log (`mk`, `ma`) with templates per language. Tests check completeness.
- **Landing page ↔ twin:** the twin's header links to the landing page, the landing page opens the twin in the chosen language.
- The English design study is generated by the build; English README added.
- Twin: `/?lang=...` accepted (before only `/`).
- Fixed: the version bump had overwritten two historical references ("since P1V1R5" in the design study, "since P1V1R7" in the hardware notes); restored.
- Windows (`build.cmd`, `service.cmd`) tried successfully by the user.

## New in P1V1R9

- **Landing page** `web/index.html`, served by the twin at http://127.0.0.1:4004/landing/, also opens as a file. German/English switch, with an animated GIF from the lab (`web/lab.gif`, 5-second loop: CALC7 computes 12345678 ÷ 1000000 × 1000000). The twin itself stays at `/`.
- **Service:** `build.sh` restarts the twin in the background after the tests pass (`--no-start` skips that). `service.sh start|stop|restart|status|log|install|uninstall`; `install` sets up a systemd user service without sudo.
- **Windows:** `build.cmd` (same build and test run, C++ comparison only with g++/clang++) and `service.cmd` (start without a window via pythonw; `install` puts a starter into the user's Startup folder, no administrator rights).
- Twin: option `--pidfile`; a busy port gives a clear message instead of a Python traceback (exit code 2); clean shutdown on a signal.

## New in P1V1R8

- **Flow direction corrected:** all lines to the displays are drawn and animated in flow direction, from the port to the display.
- **Logic analyser steady:** fixed column widths, no line breaks; the table no longer jumps with the window size. "Who with whom" shows only the data phases (X2/X3) or "instruction from ROM n". The frame around the current phase appears only in single step.
- **Design study:** new sections on what cost money in 1972 (displays against ROM: displays per digit, the 4004 at 60 dollars, mask costs of the 4001, the 1702 EPROM), where that much ROM paid off (HP-35, HP-65, TI) and an outlook on the 4040 (MCS-40, 4308, 4316, 4702, interrupt and halt, cost), with sources.

## New in P1V1R7

- **Data bus D0–D3 phase by phase** (slow motion at 1 % and below, pause and step): per machine cycle the eight phases A1–A3, M1–M2, X1–X3 with value, direction and participants. Yellow = the 4004 drives, violet = a chip drives; below a logic analyser with the last ten cycles.
- The bus contents are reconstructed from the executed instruction as in the MCS-4 manual. The core still computes in whole machine cycles; CM-ROM, CM-RAM and SYNC are not shown.
- **Ports as pins:** all port lines sit on the top edge of the chips and start or end at their pin.
- Twin: field `io.bus` in the state (last 64 cycles, recorded only in slow motion and step; full speed unchanged).

## New in P1V1R6

- **Live display bus:** the data line from the RAM (CALC8, CALC8S) or from RAM 0 and ROM 2 (CALC7) to the displays flows in cyan while a display latches or shows data. In CALC8S it stays grey at rest and flashes only after a key.
- **Pills on every chip:** MEM (instruction or table from ROM), PORT (WRR, RDR, WMP), RD and WR (RAM read, write).
- Slow motion and pause: the last access with chip, instruction, PC and SRC address below the diagram.
- CALC7: all seven 4001 in the block diagram, ROM 3–6 unfolded in slow motion and pause.
- Twin: counts CPU accesses per chip per polling window and the share of cycles with valid display data (field `io`); 100 % speed still reached.

## New in P1V1R5

- **CALC8S without extra gates** (`asm/calc8s.asm`, 574 bytes): key columns on the ROM 2 port, minus lamp on ROM 0 bit 3, a zero walks through the 4003 and opens the displays directly; inverters and NAND gone. Main loop 85 cycles; after a key DUPD writes all eight digits once (120 cycles); no latch events without a key.
- **CALC7** new (`asm/calc7.asm`, 1,386 bytes, seven 4001, two 4002): nine red multiplexed seven-segment digits, 5 × 4 keyboard with point and CE, 12-digit floating point inside, 8 shown, rounded half up; display dark during a calculation.
- CALC7 board in Python and C++, twin comparison over three firmwares (312 runs); new test `tests/test_calc7.py` with the reference model `tests/ref_calc7.py` (Decimal, 12 digits, ROUND_HALF_UP).
- Interface: CALC7 firmware button, keypad per firmware, seven-segment display with afterglow, CALC7 block diagram, floating-point registers in the CPU tab.
- Three block schematics; design study in three acts.
- **Fixed in CALC8 and CALC8S:** after a division the next operator key of a chained calculation was lost (`8/2+1=` gave 1); the key code is now saved across EXEC. CALC8 grows from 523 to 533 bytes.
- Interface: Enter re-triggered a button clicked earlier; fixed. Key buffer holds 32 instead of 16 keys and rejects a key when full instead of dropping it silently.

## New in P1V1R4

- Second firmware CALC8S with a display strobe per digit (replaced in R5 by the gateless version).
- Twin: firmware switchable while running; `--serve` defaults to port 4004; `--fw` also in script mode.
- Key buffer follows the firmware's debounce counter instead of a fixed delay.

## New in P1V1R3

- **Execution log** in the lab: program blocks, key detection, debouncing, calculations with duration; ring buffer of 1000 lines, freeze, save, clear.
- **Slow motion** as a slider from 1 % to 0.01 % (logarithmic); 100 % and 10 % as buttons.
- **Design study** tab and generated document.
- Script mode: `twin_calc8.py --trace` prints the log as text.

## New in P1V1R2

- **Lab** tab; **key buffer** for speeds below 100 % and pause; minimum key time of 60 ms at 100 %.
- **Display** tab: six LED displays of the time compared; document list extended by eight display references.
- **Matrix** button: 5 × 7 or 4 × 7.

## New in P1V1R1

- Twin interface with five tabs: calculator, block diagram (live), CPU, history, documents; speeds, pause and single step; CPU view with the running listing; timeline 1969–1974 with sources; document list of the Bitsavers MCS-4 and MCS-40 directories.

## Content of P1V1R0

- CPU core 4004 and 4040 in Python (`py/mcs4/cpu.py`) and C++11 (`cpp/mcs4.hpp`).
- Assembler with Intel mnemonics (`py/mcs4/asm.py`): binary, Intel HEX, listing, C header.
- Calculator CALC8 in 4004 assembly (`asm/calc8.asm`), 523 bytes; board model in Python and C++.
- Digital twin with script run and browser interface (`py/twin_calc8.py`); test bench for any program (`py/mcs4_run.py`); block schematic; ESP sketch for the serial console.

## Test bench of this release

| Check | Result |
|---|---|
| Instruction tests 4004 and 4040, 91 calculation cases each for CALC8 and CALC8S, CALC8S latch events (`tests/test_calc8.py`) | passed |
| CALC7: fixed cases, 60 random calculations and 20 chains against Decimal, pass 346 cycles, division under 300 ms, display dark while calculating (`tests/test_calc7.py`) | passed |
| Board manifests: the three manifests pass the analyzer; broken manifests (missing 4001, wrong port direction, missing 4002, wrong expected display, missing peripheral, wrong CPU) fail with the right finding; test cases independent of each other; ROM comparison (`tests/test_boards.py`) | passed |
| Touch interface on the PC: LVGL, emulator cores, simulated taps on CALC8 and CALC7, firmware switch, touch area (`tests/touch_ui/run.sh`) | passed |
| Touch firmware on the ESP32-S3-Touch-LCD-2.8B | R23 on the board by the user: display, colours, touch, all three calculators; R24 (displays, keypads, sound) runs on the board (user); R25 (start screen) **not yet on the board** |
| Designer benchmark against a fake OpenAI-compatible server: context check, skipped model, think drafts, acceptance (`tests/test_bench.py`) | passed |
| AI connector and designer: loop with recorded answers, Anthropic and OpenAI-compatible request format against a fake server, streaming, cache marker, token count, continuation of cut-off answers (`tests/test_designer.py`) | passed |
| Headless ESP sketch with all three firmwares on the PC, simulated clock | passed |
| Live designer session with a real model | `claude-sonnet-5-5`, run by the user: R15 failed (answer cut off); R16: a copy of the example passed, a real change (x² key) passed, a counter without example failed on the shared test board and passes with R17's analyzer; R17: a stopwatch used the whole limit on thinking (R18 adds waits in tests and thinking controls); R18: the stopwatch passed in round 1 and the user's six independent checks, all exact; R19 **not run live yet**; local models (R20 benchmark) **not run yet** |
| Twin interface: English default, all three languages complete (interface, content, log messages and blocks, design study), landing page in three languages, data bus in step, state, keys, key buffer, speed down to 0.01 %, pause, step, log and ring buffer, all three firmwares (`tests/test_twin_server.py`) | passed |
| Twin comparison Python against C++, 52 key sequences × 2 CPU models × 3 firmwares (`tests/test_twins.py`) | identical |
| ESP sketch on the PC with a simulated clock, also across the `micros()` overflow | passed |
| SBOM: CycloneDX 1.6 structure, BSI properties on every component, hashes match the files | checked |
| SBOM report opened in Chrome with all network requests blocked | no requests, no script errors |
| Interface in Chrome (headless) at 390–1920 px, English, German, Japanese | no page overflow |
| `build.sh` from a clean unpacked copy | passed |
| CALC8S and CALC7 on a real board (levels, drivers, brightness in multiplex) | **not tested** |
| Links of the document list | taken from directory listings and search results, **not fetched one by one** |
| Touch operation of the interface | **not tested** |
| ESP sketch on real hardware | **not tested** |
| `build.cmd` and `service.cmd` on Windows | R10 and R11 run by the user; R12 changes (options, SBOM step) **not run on Windows here** |
| `service.sh install` with a real systemd | only with a simulated `systemctl` |
| 4040 extra instructions against real hardware or the Intel test program | **not tested**, only against the manual |
| Japanese texts | written by Claude, **not reviewed by a native speaker** |
