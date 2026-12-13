# VERSION

| Field | Value |
|---|---|
| Version | **P1V1R46** (P1 = proof of concept, V1, R46 = forty-seventh delivered release, counted from R0) |
| Magic | `MCS4TWIN-P1V1R46-20261211` |
| Project ID | `MCS4TWIN` |
| Organisation ID | `SECON-TC` |
| User ID | read from the login at runtime, not stored in the code |
| Date | 2026-12-11 |

(C) 2026 Thomas Walloschke, secon trust consult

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
