# VERSION

| Field | Value |
|---|---|
| Version | **P1V1R14** (P1 = proof of concept, V1, R14 = fifteenth delivered release, counted from R0) |
| Magic | `MCS4TWIN-P1V1R14-20261207` |
| Project ID | `MCS4TWIN` |
| Organisation ID | `SECON-TC` |
| User ID | read from the login at runtime, not stored in the code |
| Date | 2026-12-07 |

(C) 2026 Thomas Walloschke, secon trust consult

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
