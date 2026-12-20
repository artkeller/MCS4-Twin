# Busicom 141-PF on the twin

MCS4-Twin · P1V3R61 · Magic `MCS4TWIN-P1V3R61-20261220` · (C) 2026 Thomas Walloschke, secon trust consult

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

The panel's switch **4004 | VM** chooses the engine: the 4004 with the original ROM, or Busicom's pseudo code as a native VM (next sections).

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

**Drum.** The printer is a Shinshu Seiki Model 102 (Shinshu Seiki is today part of Seiko Epson). Intel's program library of February 1973 lists a "subroutine for driving a Seiko printer" (MCS-4 Users Manual, p. 50) - the only printer besides the Teletype that the manual names. Whether it came from the 141-PF is not known. 18 columns of 13 characters, one revolution in 364 ms (13 sectors of 28 ms). Column 16 is empty and has no hammer (stage 2 of the chain is not wired). Columns 1–15 hold `0 1 2 3 4 5 6 7 8 9 . . -`; column 17 holds `◇ + - × ÷ M+ M- ^ = √ % C R`; column 18 holds `# * I II III M+ M- T K E Ex C M`.

**On our paper strip** columns 17 and 18 are drawn two letters wide, because some of their characters are one character on the drum but two letters on paper: M+, M−, II, III, Ex. So in a line such as `1.00000000 M+` the M stands where one might expect column 16 – it belongs to the M+ of column 17, which is a single character. A plain `+` leaves that place blank. (Found by the project owner on the step-by-step page.)

**Hammers.** Two 4003 in cascade give 20 stages: stage 0 → column 17, stage 1 → column 18, stage 2 unused, stages 3–17 → columns 1–15. The program fills the chain after one sector pulse with the pattern of one character row and fires on the next pulse. So the row r passes the hammers during sector r + 1, counted from the index sector. The model strikes on the rising edge of RAM 0 bit 1 with the pattern then in the chain.

**Red.** The program raises RAM 0 bit 0 before printing a negative number and drops it again before the first strike. The colour must therefore be held mechanically. In the model, the ribbon stays red until the paper moves.

**Timing is part of the function.** Between two sector pulses the program scans the keyboard. With a 5–14 ms pulse every line prints correctly. With a 2 ms pulse the scan outlasts the pulse, the program loses its place on the drum and prints rubbish. The test suite checks both.

## The manifest

`boards/busicom141pf.board.json` describes the board in the format of [BOARD_MANIFEST.md](BOARD_MANIFEST.md): five 4001, two 4002, three 4003, the drum printer, keys, switches, feed button and lamps, the TEST pin, and 13 test cases. The analyzer runs the original program on the model and checks that it uses exactly the declared ports. Two findings are declared as properties of the original, not errors:

- `"stack": "circular"`: the program leaves subroutines by jumping. It relies on the 4004's three address registers wrapping around. Counting calls minus returns is therefore no measure of nesting here.
- `"writes_ignored": true` on ROM 1: the program writes 0 to the port of ROM 1, which is an input. A 4001 port is input or output by mask option, so the write has no effect.

`idle_loop` names the main loop with our own labels (MAIN, KEYSCAN, DRUMSYNC …), so the load meter can tell waiting from computing.

## Our disassembly

`asm/busicom141pf.asm` is made by our disassembler from the ROM and `asm/busicom141pf.hints.json`. It assembles back to the same 1280 bytes. Stage 2a, this release, adds our own names and comments for everything that meets the hardware: main loop, key scan, drum sync, print loop, paper advance, lamps, and the entry of the pseudo-code interpreter. The calculator logic itself is pseudo code. Stage 3 names it: see the next section, the opcode table [BUSICOM_141PF_VM.md](BUSICOM_141PF_VM.md) and the listing `asm/busicom141pf_pseudo.lst`. The annotated listing at 4004.com is the master work and is linked, not copied.

**The listing after Intel's assembler.** `asm/busicom141pf_intel.lst` shows the same source laid out like the listings of Intel's MCS-4 assembler: location, object code, sequence number, source statement, a symbol table at the end. Twelve lines marked `/ MANUAL:` tie labels to the *MCS-4 Users Manual* of February 1973, chapter VIII - Example 8 *Interpretive Mode* (p. 42) at `ENGINE`, `PSFETCH`, `PSEXEC` and `PSJUMP`, the TEST-pin branch at the drum loops, table look-up with `FIN` at the key tables, clock pulses into 4003 shift registers at the keyboard and the hammers, and the Seiko printer routine of the program library (p. 50) at the print loop. The references live in `asm/busicom141pf.refs.json`; `python3 -m mcs4.intel_lst` writes the listing, and `tests/test_intel_lst.py` checks every byte against the ROM and that the file in the repository is current. The column layout follows Intel's listings in spirit; it is not a byte-exact copy of their printer format. See [FINDINGS.md, story 13](FINDINGS.md).

## The machine inside the machine

The 4004 does not compute the calculator's arithmetic in native code. It interprets a pseudo code: 251 bytes in ROM 3 (305H-3FFH) and 31 bytes for the square root in ROM 4 (428H-446H). Our reading of the ROM, checked by measurement on the twin:

| Part | How it works |
|---|---|
| Fetch | `PSFETCH` (300H) is `FIN 1P; BBL 0`. The pseudo IP is R0R1. `FIN` reads in its own page, so the fetch routine and the whole pseudo program sit in page 3, at most 256 bytes. |
| Execute | `PSEXEC` (100H) is `JIN 1P`: the byte is the address of its routine in page 1. No decoder, no table. Every routine starts with ACC = 0. |
| Operand | Chains such as `INC 8; INC 8; …` in front of a routine: the entry point picks the RAM register. 51/52/53 are SHL RESULT/DIVD/WORK, one routine. Some routines take P and Q, the nibbles of the key's parameter (R5, R4); Rp is RAM register 4 + P. |
| Branch | `BBL 0`: next byte. `BBL 1`: the next byte is a target; CY = 1 jumps (`PSJUMP`, `FIN 0P` - the IP loads itself), CY = 0 skips it. |
| Keys | Table 081H-0A0H: key → function (low nibble) and parameter (high nibble); table 0A1H-0AFH: function → entry in page 3. 32 key positions lead to 13 entries. |
| Clock | `ENGINE` (04BH) runs the next pseudo instruction only while the drum's sector pulse is active; otherwise it scans the keys once (`KEYSCAN`, which ends waiting for the next pulse). In the twin about five pseudo instructions run per 28 ms sector (mean 4.9, at most 11, over 593 sectors of ten test sequences). |
| ROM 4 | Opcode EDH jumps into a second copy of the interpreter in ROM 4 (400H) whose dispatch at 450H mostly jumps back into page 1. The square root adds instructions without changing a byte of ROM 0-3; it returns to 340H. |

Two programs to read in `asm/busicom141pf_pseudo.lst`:

- **Division, 322H-33AH.** `SUB DIVD,WORK` jumps to itself as long as nothing underflows while R13 counts, `ADD DIVD,WORK` restores, `SHL RESULT` shifts R13 in as the next quotient digit - restoring division in BCD.
- **Square root, 428H-445H.** `INCD WORK` makes the next odd number, `SUB DIVD,WORK` takes it away, again and again: 1 + 3 + 5 + … + (2n-1) = n², digit by digit; `HALF CNT` gives the root half the decimal places.

Measured over ten sequences that cover every kind of key (about 3,000 pseudo instructions): 82 different opcodes of page 1 and 22 of page 4 ran, 35 of them as branches. Tests check that every opcode of both pages has a name, that the listing decodes without a misaligned entry or target, that each opcode branches or not as its name says, and that moves, clears and shifts do to the registers what the table says.

The timing numbers of the lab (where the time goes, √2 in 2.86 s) rest on one assumption: how long the sector pulse lasts on the real printer we have not been able to confirm, and the twin uses 5 ms. √2 as a whole run takes 6.4 s with 2 ms, 3.7 s with 5 ms and 2.9 s with 10 ms.

**Intel described the method in 1973.** Example 8 of the *MCS-4 Users Manual* (February 1973, chapter VIII, p. 42), *Interpretive Mode*, recommends exactly this structure without naming Busicom: `FIN` and `BBL` in the first two locations of a ROM chip, 254 bytes per chip left for pseudo instructions, dispatch with `JIN`, the next instruction fetched by a `JMS` to address 0 of the chip. In the 141-PF, address 0 of ROM 3 is `PSFETCH`; the three bytes after it fetch branch targets, so 251 remain. The other examples of the chapter (TEST pin, 4003 shift registers, `FIN` tables, the three-level stack) are the 141-PF's building blocks in general form. Details and what is measured, derived or open: [FINDINGS.md, story 13](FINDINGS.md#13-the-manual-that-knew-the-calculator).

**Prior work.** The 2009 annotated listing by Barry Silverman, Brian Silverman, Tim McNerney and Lajos Kintli documents the opcodes in a table and gives the pseudo listing with names of its own. Our mnemonics are independent - derived from the ROM, checked by measurement - and nothing of theirs is copied.

## Busicom's pseudo code without the 4004

If the pseudo code is the calculator, it should run without the 4004. It does. `py/mcs4/vm141_native.py` (reference) and `cpp/busicom141_vm.hpp` (ESP32 and PC) run the 282 bytes of ROM 3 and ROM 4 unchanged on a new layer below:

| 4004 (1971) | Native VM (2026) |
|---|---|
| `FIN 1P` fetches, `JIN 1P` dispatches into page 1 | `switch (op)` over the opcodes of page 3 and page 4 |
| primitives as 4004 routines over 16 BCD digits in a 4002 register | the same primitives as native routines, step for step on the same values |
| state in 4002 RAM and in index registers R4, R5, R10, R11, R13-R15, the carry | the same state as variables: seven number registers, P, Q, CNT, R13, R14, R15, the flag C |
| main loop: key scan every drum sector, key buffer in RAM | a key from a queue runs from its entry to `END` |
| printing: hammer chain filled sector by sector, 14 sectors per line | a printer service takes the finished line (digits, point, symbols, red) |
| timing: paced by the printer drum (TEST pin) | no drum: the same instructions on the same state; time is not part of the proof |

What the VM needs besides the 4002 RAM: R13 is the quotient digit, the digit shifted in and the rounding digit; R14 and R15 carry the print symbols and the square root's digit position; CNT counts decimal places; and the carry passes from one primitive into the next (A7 `JMP` is `CMC; BBL 1` and relies on CY = 0). The main loop leaves R13 = scan code / 16 when a key starts, stores the switches in WORK.S2/S3 and, while the overflow flag is set, takes only C and CE.

**The proof.** `tests/test_141pf.py` runs 30 key sequences - every tape of the Unicom manual, square roots, overflow, memory, rounding, EX and sub totals - on the twin's 4004 and on the Python VM and compares the whole VM state before each pseudo instruction (9,100 of them), then the tape and the lamps. `tests/test_twins.py` compiles the C++ VM and compares its tape and lamps with the 4004 board in 18 sequences. Both are identical.

**On the touch board** the panel of the 141-PF has a switch **4004 | VM**. With 4004 the original program runs on the emulated chip at the drum's pace; with VM the same pseudo code runs natively on the ESP32-S3 - keys from a queue, the printer as a service, the line printed at once. The switches and the lamps work the same; the drum and the load view belong to the 4004.



**Writing it.** Our assembler writes the pseudo code in our own mnemonics (directive `VM`), and `asm/busicom141pf.asm` holds Busicom's 282 bytes in that form - assembled back to the original bytes on every build. How: [VM141_ASM.md](VM141_ASM.md).

**Every byte by hand.** Nothing in the pseudo code says which interpreter it needs. The byte `51` means SHL RESULT only because the routine for it begins at 151H; move that routine by one byte and the whole program means something else. In 1971 this binding between byte code and interpreter was kept by hand, on paper, and the code shows how hard every byte was made to work: the fetch is two instructions (`FIN 1P; BBL 0`); the operand is not in the byte but in where the routine is entered (51, 52, 53 are one shift routine for three registers, entered one `INC` apart); a branch costs one extra byte because its target lies in the same page; `JMP` is `CMC; BBL 1`, two bytes that rely on the carry being clear; the carry of one step is the condition of the next. The whole calculator fits the 256 bytes that one `FIN` can reach. How our assembler makes that binding explicit and checks it: [VM141_ASM.md](VM141_ASM.md#targets-the-binding-made-explicit).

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

A second, independent emulator agrees with the twin: the Busicom 141-PF emulator by Veniamin Ilmer (written in Rust, running the same original ROM; <https://veniamin-ilmer.github.io/emu/busicom/>) prints `6.666666666666` for 40 ÷ 6 in floating mode as well – 13 digits, checked on 14 December 2026. Two emulators built separately from the same ROM give the same result, so the gap lies in the program itself or in the typeset tape of the manual, not in our core.

**The rule behind it.** A series of divisions (DP 8, FL) on the twin shows when the program keeps 14 significant digits and when 13: the quotient has 14 significant digits when the leading mantissa digit of the dividend is at least that of the divisor, otherwise 13 (a leading 0 before the point does not count).

| Keys | Tape | Significant digits | Dividend : divisor (leading digit) |
|---|---|---|---|
| 40 ÷ 6 | `6.666666666666` | 13 | 4 < 6 |
| 70 ÷ 6 | `11.666666666666` | 14 | 7 > 6 |
| 10 ÷ 7 | `1.428571428571` | 13 | 1 < 7 |
| 100 ÷ 3 | `33.33333333333` | 13 | 1 < 3 |
| 60 ÷ 4 | `15.000000000000` | 14 | 6 > 4 |
| 2 ÷ 3 | `0.6666666666666` | 13 | 2 < 3 |
| 5 ÷ 5 | `1.0000000000000` | 14 | equal |
| √7 | `2.6457513110645` | 14 | – |

This is exactly the left-adjustment traced above: the dividend is shifted by 13 places, the divisor by 14, and when the dividend's mantissa is the smaller one the first quotient digit is 0 and falls off. The square root has no such step and always gives 14 digits; √7 = 2.64575131106459… also shows that FL truncates. The Ilmer emulator prints the same `2.6457513110645` for √7 (checked by the project owner). By this rule 40 ÷ 6 must give 13 digits – the 14 of the manual contradict the rule the ROM follows everywhere, which points to the typeset tape or a different program revision.

The test records today's output, so any change is seen. Evidence from a real machine is welcome.

### Two calculators in one program

A find on the tape (15 December 2026): **M+ cuts 1.4142135623730 down to 1.41421356.** The program of 1971 contains two calculators. Multiplication, division and the square root work in floating point (FL) and print up to 14 significant digits. The adding side - + and −, the sub total ◇, M+, M− and the memory register - is an adding machine with a fixed decimal point: always exactly as many decimals as the decimal point switch says, 14 digits in all, truncated in FL and IN, rounded in 5/4.

| Keys | Switches | Tape |
|---|---|---|
| `2[SQRT]*1=` | DP 8, FL | `1.4142135623730` |
| `2[SQRT][M+]` | DP 8, FL | `1.41421356 M+` |
| `2[SQRT][M+]` | DP 2, FL | `1.41 M+` |
| `2[SQRT][M+]` | DP 0, FL | `1 M+` |
| `2[SQRT]+=` | DP 8, FL | `1.41421356 +`, `1.41421356 *` |
| `2/3=[M+]` | DP 2, FL | `0.6666666666666 *`, `0.66 M+` |
| `2/3=[M+]` | DP 2, 5/4 | `0.67 ^ *`, `0.67 M+` |
| `123456[M+]` | DP 8 | `123456.00000000 M+` |
| `1234567[M+]` | DP 8 | overflow |
| `123456789012[M+]` | DP 2 | `123456789012.00 M+` |
| `1234567890123[M+]` | DP 2 | overflow |
| `1/3=[M+]1/3=[M+]1/3=[M+][RM]` | DP 2, FL | `0.99 R M` |

**Everything in BCD.** Both calculators of the program count in decimal: every digit is one 4-bit character of a 4002 (binary-coded decimal), added with `ADD` and corrected with `DAA`; no number is converted to binary, so 0.10 is exact. The same holds for the four calculators of our own (all use `DAA`) and for the HP-35 of 1972, whose 56-bit registers hold 14 BCD digits: a ten-digit mantissa, a two-digit exponent and the two signs (HP Museum, "HP Calculator CPUs", <https://www.hpmuseum.org/techcpu.htm>). The contrast of 1972 was floating against fixed decimal point, not binary against decimal; binary arithmetic came with the general-purpose computer.

With the switch at 8 only six digits remain before the point, so 1234567 M+ overflows on a 14-digit machine. The last line is the oldest rounding difference there is: a third, three times, kept to the cent, gives 0.99.

**Why an adding machine.** The 141-PF was an office machine, and the office books currency with a fixed number of decimals. Each posted item is rounded to the cent and the total must equal the sum of the printed items - that is what an auditor checks. A scientific calculator such as the HP-35 of 1972 computes in floating point and knows no fixed cents; a total built from unrounded results can differ by a cent from the sum of the rounded items on paper. Business calculators with a decimal switch, a rounding switch and a tape therefore stayed in accounting and controlling.

**Today.** The problem moved into software, and with the general-purpose computer came binary arithmetic. Binary floating point cannot hold 0.10 exactly (0.1 + 0.2 gives 0.30000000000000004 in IEEE 754 double precision), so commercial software goes back to decimal and computes in decimal fixed point (COBOL packed decimal, SQL `DECIMAL`, Java `BigDecimal`, Python `decimal`). Exact decimal arithmetic still has to decide where to round - per line or on the total, before or after tax - and two correct programs can differ by a cent. The European e-invoice standard EN 16931 prescribes no rounding method and has a field for the difference, the rounding amount BT-114 (`cbc:PayableRoundingAmount` in UBL, at most two decimals by rule BR-DEC-17); in Germany the VAT amount is stated to the cent. Rounding differences are still booked in 2026.

The program shows both worlds on one chip: floating point for the engineer, fixed point for the books. The Lab tab of the twin explains it in the card "Two calculators in one program".

## Next

- Landscape view on the touch board.
- The width of the drum's sector pulse on the real printer.

## Sources and thanks

- **Lajos Kintli, Barry Silverman, Brian Silverman, Tim McNerney:** annotated listing of the 141-PF program, version 1.0.1 (2009), www.4004.com, CC BY-NC-SA 2.5. The source of the port use, the key matrix, the drum characters and the documented oddities. Facts only; no text, labels or comments copied.
- **Tim McNerney:** simulator of the Shinshu Seiki Model 102 printer, CC BY-NC-SA. Drum timing, active-low signals, the stage-to-column map. Facts only.
- **Chen Steenvoorden:** emu-rs, a Busicom 141-PF emulator in the browser. The paper as two events (strike, advance) and four examples. Facts only.
- **Intel, *MCS-4 Micro Computer Set Users Manual*, February 1973:** archive.org (https://archive.org/details/bitsavers_intelMCS4M_18342130). Example 8, *Interpretive Mode* (p. 42), and the program library (p. 50). Facts only.
- **Unicom 141 Series Calculator Operating Instructions:** archive.org, Public Domain Mark. Switch positions and the worked examples.
- **ROM images:** recovered by Tim McNerney and Fred Huettig with the Computer History Museum (2005). See rom/README.md.

Busicom is a name of Busicom Corporation, Unicom of its owners; Intel is a trademark of Intel Corporation; Shinshu Seiki is today part of Seiko Epson. This project is not affiliated with any of them.
