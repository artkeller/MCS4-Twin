# Busicom 141-PF on the twin

MCS4-Twin · P1V1R46 · Magic `MCS4TWIN-P1V1R46-20261211` · (C) 2026 Thomas Walloschke, secon trust consult

The Busicom 141-PF of 1971 is the machine the 4004 was made for: a desk calculator without a display. It prints on a paper strip from a spinning drum. Its program has survived (see [rom/README.md](../rom/README.md)). This release runs that original program, unchanged, on a model of the board around it, and checks the paper strip against the worked examples of the original operating instructions.

That is the proof this part of the project is about. If the CPU core, the ports and the timing were not right, a program of 1971 that knows nothing about us would not print the tapes of its own manual.

```sh
python3 py/mcs4_141pf.py "12.3*4.56="                       # floating point
python3 py/mcs4_141pf.py --dp 2 --round 5/4 "40/6="          # two decimals, rounded half up
python3 py/mcs4_141pf.py --dp 3 --round IN "15.3+56.789-3.456+="
python3 py/mcs4_141pf.py --keys                              # key names
python3 py/mcs4_analyze.py boards/busicom141pf.board.json    # manifest against firmware
python3 tests/test_141pf.py                                  # 84 checks
```

```
  +----------------------+
  |          15.300 +    |
  |          56.789 -    |
  |           3.456 +    |
  |          38.033   *  |      <- printed in red: the total is negative
  |                      |
  +----------------------+
  lamps: MINUS   switches: DP 3, IN   52 hammer strokes, 5.5 s of 4004 time
```

## In the twin

```sh
./service.sh start            # or: python3 py/twin_calc8.py --serve
```

Open `http://127.0.0.1:4004/141pf`, or follow the link **BUSICOM 141-PF** next to the firmware buttons of the twin.

![The 141-PF page of the twin](images/twin_141pf.png)

- **Keyboard** after the keyboard chart of the original operating instructions. The √ key of the square root model sits in the free place next to CM. The computer keyboard works too: digits `. + - * / = %`, Enter for =, Esc for C, Backspace for CE.
- **Switches and lamps** as on the machine: decimal point selector 0–6, 8; round-off switch IN, FL, 5/4; lamps OVF, NEG, M; the paper feed button prints empty lines as long as it is held.
- **Paper strip** with the colour of every character. The line under the hammers fills while the drum turns, one character row per sector. Tear off the paper whenever you like. Drag the paper down, or turn the mouse wheel, to read older lines (up to 400); a click without moving returns to the line under the hammers.
- **Drum and hammers:** the 13 sectors with the index sector, the TEST pin, the ribbon colour, the key column the 4004 is scanning, and the 20 stages of the hammer chain. At 10 % or 1 % speed you can watch the program fill the chain and fire.
- **Sound:** a short click for every hammer stroke (switch it off with *Sound*).
- **Type a sequence** such as `12.3*4.56=`, or start one of the examples from the manual.

**Tabs.** Besides the calculator, the page has the tabs the CALC boards have, made for the 141-PF:

- **Lab:** a logic analyzer over the ports. It records every change in 4004 time: the sector pulse (TEST), the index, the clocks of the keyboard and printer 4003 and their shared data line, the key rows read on ROM 1, the feed button, FIRE, RED, ADVANCE and the lamps. Window 5 ms, 28 ms (one sector), 364 ms (one revolution) or 728 ms; trigger on FIRE, ADVANCE or the sector pulse; hold. Below it, the three 4003 as bit rows and the key matrix as the 4004 scans it: the selected column, the keys held down, columns 8 and 9 with the switches. Between two pulses you see the key scan and the filling of the hammer chain, and on the pulse FIRE.
- **Block diagram,** drawn from `boards/busicom141pf.board.json`, the file the analyzer checks against the firmware. The chips, peripherals and wires with their pin names come from the manifest; the positions are a hand layout. Wires carrying a 1 light up, and the boxes show port values, the selected key column, the drum sector and the lamps.
- **CPU: two machines.** The 4004 with its index registers, accumulator, carry, PC and the circular address stack; the stale entries left by subroutines that end in a jump are visible. Above it, the machine the 4004 interprets: PSFETCH (300H) reads the next pseudo instruction from page 3, and PSEXEC (100H) jumps to the routine whose address is the pseudo byte. The tab shows the pseudo IP, the byte and the routine, with the last ten steps. The eight RAM registers carry our names for their roles: KEYBUF, WORK, DIVD, RESULT, CONST, SUBTOT, TOTAL and MEMORY. Each is shown with its digits, its status characters and the number it holds.
- **Source:** `asm/busicom141pf.asm` live. The PC line is amber, the last instructions are light amber, and the pseudo instruction being interpreted is blue. The view follows the PC.
- **Single step** while paused: 1, 10 or 100 instructions, or one drum sector (2593 cycles).

| Lab | Block diagram |
|---|---|
| ![Lab tab](images/twin_141pf_lab.png) | ![Block diagram tab](images/twin_141pf_block.png) |
| **CPU** | **Source** |
| ![CPU tab](images/twin_141pf_cpu.png) | ![Source tab](images/twin_141pf_asm.png) |

Behind the page runs `py/mcs4/twin141.py`: the board model in a thread of its own, paced at the original speed. Each tapped key is held for 60 ms of 4004 time and released for 60 ms before the next one. That is long enough for the scan, which runs once per sector. The engine starts with the first request of the page. When no page has asked for 30 s, it pauses. For the tabs it runs an instrumented copy of the board model (`Instrumented141`), with probes on the ports, the pseudo-code fetch and the last PCs. The plain model stays as it is, so the tests and the C++ model are compared against the unchanged model.

## On the touch board

The ESP32-S3 touch version runs the same original program, on a C++ board model that follows the Python model line by line: `cpp/busicom141_board.hpp`, with the ROM as `cpp/busicom141pf_rom.h`. That header is assembled from our source, and the build checks it byte for byte against the original. `tests/test_twins.py` runs 13 cases on both models, each on the 4004 and on the 4040. Paper strip, colours, lamps, cycle counts and the load meter are identical.

On the screen: the paper in the printer window (drag it down to read older lines, tap to return), the panel (lamps, decimal point, round off, paper feed) and the keyboard after the original chart. Every hammer stroke clicks the buzzer. Details in [ESP32_S3_TOUCH_28B.md](ESP32_S3_TOUCH_28B.md).

![The 141-PF on the touch board](images/touch_141pf.png)

```sh
cpp/host_main.cpp: calc_host --fw busicom141pf --dp 3 --round IN "15.3+56.789-3.456+="
```

## The hardware

Chips: one 4004, five 4001 (the fifth holds the square root, an option on the real machine), two 4002, three 4003. The facts below come from published sources (listed at the end). The model is written by us: `py/mcs4/board_141pf.py`.

| Line | Use |
|---|---|
| TEST pin | Drum sector signal, active low: 0 for about 5 ms at the start of each sector |
| ROM 0 out | bit 0: clock of the keyboard 4003 · bit 1: data, shared by all three 4003 · bit 2: clock of the two printer 4003 |
| ROM 1 in | Rows of the selected key column, 1 = key down |
| ROM 2 in | bit 0: drum index, 1 during sector 0 · bit 3: paper feed button |
| RAM 0 out | bit 0: red ribbon · bit 1: fire the hammers · bit 3: advance the paper |
| RAM 1 out | bit 0: memory lamp · bit 1: overflow lamp · bit 2: minus lamp |

**Keyboard.** The keyboard 4003 selects a column with a 0: the program shifts in nine 1s and one 0, then one more 1 per column. Columns 0–7 carry the 32 positions of the key matrix (scan codes 81–A0 in the ROM's table). Column 8 is the decimal point switch, read as a binary number (0–6 and 8). Column 9 is the rounding switch: row 0 means round half up (5/4), row 3 means truncate (IN), neither means floating (FL). Two positions exist in the matrix but not on the 141-PF panel (a second ◇ and 000).

**Drum.** 18 columns of 13 characters, one revolution in 364 ms (13 sectors of 28 ms). Column 16 is empty. Columns 1–15 hold `0 1 2 3 4 5 6 7 8 9 . . -`; column 17 holds `◇ + - × ÷ M+ M- ^ = √ % C R`; column 18 holds `# * I II III M+ M- T K E Ex C M`.

**Hammers.** Two 4003 in cascade give 20 stages: stage 0 → column 17, stage 1 → column 18, stage 2 unused, stages 3–17 → columns 1–15. The program fills the chain after one sector pulse with the pattern of one character row and fires on the next pulse. So the row r passes the hammers during sector r + 1, counted from the index sector. The model strikes on the rising edge of RAM 0 bit 1 with the pattern then in the chain.

**Red.** The program raises RAM 0 bit 0 before printing a negative number and drops it again before the first strike. The colour must therefore be held mechanically. In the model, the ribbon stays red until the paper moves.

**Timing is part of the function.** Between two sector pulses the program scans the keyboard. With a 5–14 ms pulse every line prints correctly. With a 2 ms pulse the scan outlasts the pulse, the program loses its place on the drum and prints rubbish. The test suite checks both.

## The manifest

`boards/busicom141pf.board.json` describes the board in the format of [BOARD_MANIFEST.md](BOARD_MANIFEST.md): five 4001, two 4002, three 4003, the drum printer, keys, switches, feed button and lamps, the TEST pin, and 13 test cases. The analyzer runs the original program on the model and checks that it uses exactly the declared ports. Two findings are declared as properties of the original, not errors:

- `"stack": "circular"`: the program leaves subroutines by jumping. It relies on the 4004's three address registers wrapping around. Counting calls minus returns is therefore no measure of nesting here.
- `"writes_ignored": true` on ROM 1: the program writes 0 to the port of ROM 1, which is an input. A 4001 port is input or output by mask option, so the write has no effect.

`idle_loop` names the main loop with our own labels (MAIN, KEYSCAN, DRUMSYNC …), so the load meter can tell waiting from computing.

## Our disassembly

`asm/busicom141pf.asm` is made by our disassembler from the ROM and `asm/busicom141pf.hints.json`. It assembles back to the same 1280 bytes. Stage 2a, this release, adds our own names and comments for everything that meets the hardware: main loop, key scan, drum sync, print loop, paper advance, lamps, and the entry of the pseudo-code interpreter. The calculator logic itself is pseudo code. It is not 4004 code, and it gets its own names in a later stage. The annotated listing at 4004.com is the master work and is linked, not copied.

## Acceptance: what the 1971 program prints

`tests/test_141pf.py` compares whole tapes, line by line, symbol by symbol, colour and lamps included:

| Source | Cases |
|---|---|
| Unicom 141 operating instructions | 1-1, 1-2 (also with the decimal point switch moved before the total), 1-3 (red), 1-4 (non-add print, sub total ◇), 2-1, 2-2, 2-3, 2-7, 3-2, 3-3, 3-4, 3-5, 4-1, memory |
| Documented oddities of the original program | "=" after power-on (0 ÷ 0, overflow), 15-digit remainder after "10 ÷ 3 = Ex ◇", "000000000000.00" for 10.01 ÷ 3, "666666666666.6", "28284271247460" after "2 √ Ex ◇", decimal point switch moved between two entries ("2.001") |
| Chen Steenvoorden's emulator page | 2 + 3 − 4 + = → 3, 5 × 6 × 7 = → 210, 8 √ → 2.8284271247461, 90000 × = = → overflow |

The keys work the way the real machine's keys did. + and − are adding-machine keys: each number is followed by its own sign key, and = prints the total. So `2+3-4+=` means 2 − 3 + 4.

### Known deviation

Example 3-1 (40 ÷ 6, floating) prints `6.6666666666666` in the manual, 14 digits. On the twin the original program gives `6.666666666666`, 13 digits. We traced the run. The program shifts the dividend 40 left by 13 places and the divisor 6 by 14 places, so the first quotient digit is 0 and one digit falls off the end. Example 3-4 (123 ÷ 6 ÷ 0.789) loses a digit the same way, and there twin and manual agree (`25.98225602027`). So does every oddity that depends on the same left-adjustment, among them the 15-digit remainder.

Possible reasons for the gap:
- the typeset tape, which also leaves out the "6" on the line before;
- a different program revision in the Unicom machine;
- an error of ours that no other case shows.

The test records today's output, so any change is seen. Evidence from a real machine is welcome.

## Next

- Landscape view on the touch board.
- Names for the pseudo code (stage 3), shown in the CPU and source tabs.

## Sources and thanks

- **Lajos Kintli, Barry Silverman, Brian Silverman, Tim McNerney:** annotated listing of the 141-PF program, version 1.0.1 (2009), www.4004.com, CC BY-NC-SA 2.5. The source of the port use, the key matrix, the drum characters and the documented oddities. Facts only; no text, labels or comments copied.
- **Tim McNerney:** simulator of the Shinshu Seiki Model 102 printer, CC BY-NC-SA. Drum timing, active-low signals, the stage-to-column map. Facts only.
- **Chen Steenvoorden:** emu-rs, a Busicom 141-PF emulator in the browser. The paper as two events (strike, advance) and four examples. Facts only.
- **Unicom 141 Series Calculator Operating Instructions:** archive.org, Public Domain Mark. Switch positions and the worked examples.
- **ROM images:** recovered by Tim McNerney and Fred Huettig with the Computer History Museum (2005). See rom/README.md.

Busicom is a name of Busicom Corporation, Unicom of its owners; Intel is a trademark of Intel Corporation; Shinshu Seiki is today part of Seiko Epson. This project is not affiliated with any of them.
