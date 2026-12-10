# CALC8, CALC8S, CALC7 – memory, chips, timing

MCS4-Twin · P1V1R42 · Magic `MCS4TWIN-P1V1R42-20261210` · (C) 2026 Thomas Walloschke, secon trust consult · [Deutsch](HARDWARE.de.md)

All figures come from the assembler run and from measurements in the twin (`./build.sh`).

## Chips

| Count | Chip | Purpose |
|---|---|---|
| 1 | 4004 | CPU |
| 3 | 4001 | Program (256 bytes each) and one 4-bit port each |
| 1 | 4002 | Working memory (80 characters of 4 bits) and output port for the display data |
| 1 | 4003 | Shift register: selects display and key column, 8 of 10 stages used |
| 8 | Hex display with latch and decoder | Digits 7 to 0 |
| 2 | 7404 | Inverters ahead of the latch inputs (8 of 12 used) |
| 16 | Keys | 4 × 4 matrix |
| 1 | Lamp | Minus |

Schematic: `docs/calc8_schematic.svg`. Plus a two-phase clock at 740 kHz, reset, supply and level shifting (see limits).

## ROM

| Page | Chip | Used | Free | Content |
|---|---|---|---|---|
| 0 (000–0FF) | ROM 0 | 228 | 28 | Start, main loop, scanning, keys, clear, copy |
| 1 (100–1FF) | ROM 1 | 162 | 94 | Dispatcher, addition, subtraction, error, decimal routines |
| 2 (200–2FF) | ROM 2 | 143 | 113 | Multiplication, division |
| Total | | **533** | 235 | of 768 bytes |

The program alone does not fit into two 4001 (512 bytes). The third chip also provides the port for the minus lamp.

## RAM (one 4002)

| Register | Content | Characters | Status |
|---|---|---|---|
| 0 | X: input and display | 8 digits (character 8 must stay 0) | 0: sign |
| 1 | Y: first operand, quotient in a division | 8 digits (character 8 must stay 0) | 0: sign |
| 2 | T: product or partial remainder | 16 digits | 0: sign of the result |
| 3 | Constant zero for negation, character 15: key code during EXEC | 8 characters read, 1 written | 0: operation, 1: new number, 2: error, 3: debounce counter |

43 of the 64 data characters and 7 of the 16 status characters are used.

## Ports

| Port | Direction | Assignment |
|---|---|---|
| ROM 0 | out | Bit 0 CP, bit 1 DATA, bit 2 E of the 4003 |
| ROM 1 | in | Key rows 0–3 |
| ROM 2 | out | Bit 0 minus lamp |
| RAM 0 | out | Display data, in parallel to all eight displays |

Key code = 4 × column + row: 0–9 digits, 10 `+`, 11 `−`, 12 `×`, 13 `÷`, 14 `=`, 15 `C`.

## Timing at 740 kHz

| Operation | Machine cycles | Time |
|---|---|---|
| One column step without a key | 24 | 0.26 ms |
| One pass over display and keyboard (8 columns) | 224 | 2.4 ms |
| Debouncing (4 passes without a key) | 896 | 9.7 ms |
| 99999999 + 99999999 | 739 | 8.0 ms |
| 9999 × 9999 | 4,398 | 47.5 ms |
| 99999999 ÷ 1 (longest division) | 13,418 | 144.9 ms |

There is no scanning during a calculation. The displays keep their content in their own latches, so the picture stays.

The deepest subroutine level is 3. The 4004 has no more return addresses.

## Functions

- Integers up to 8 digits, the four basic operations, chained calculation from left to right (`2 + 3 × 4 =` gives 20).
- Negative results with the minus lamp. Division gives the integer quotient.
- Overflow and division by zero show `EEEEEEEE`; after that only `C` works.
- Leading zeros are shown. No decimal point.

## Limits of the schematic and the model

- The schematic is a block schematic without pin numbers, supply (pMOS: VSS = +5 V, VDD = −10 V), level shifting and the decoupling diodes of the key matrix.
- The polarity of the enable input E of the 4003 is modelled logically (1 = outputs active) and must be checked against the data sheet before building hardware.
- The twin counts machine cycles, not the eight bus phases. The phase-by-phase view of the data bus (since P1V1R7) reconstructs the bus contents from the instruction as described in the MCS-4 manual; it is a visualisation, not a phase-accurate model. That is not enough to drive real 4001/4002 chips from an ESP32.
- The displays are assumed to be a part with four data inputs and a latch input. Type and matrix (5 × 7 or 4 × 7) have not been checked against a data sheet.

## Variant CALC8S (no extra gates)

Firmware `asm/calc8s.asm`, schematic `docs/calc8s_schematic.svg`, reasoning in `DESIGN_STUDY.md` (act 2).

| Item | CALC8 | CALC8S |
|---|---|---|
| ROM | 533 bytes | 574 bytes (page 0: 235, page 1: 162, page 2: 177) |
| ROM 0, bit 3 | free | Minus lamp |
| ROM 2, port | Bit 0 minus lamp | Key columns 0–3 |
| 4003 | A 1 walks, Q0–Q7 displays, Q0–Q3 key columns | A 0 walks, Q0–Q7 displays, Q8 park position |
| Latching a display | Q line through an inverter (two 7404) | Q line directly, no extra chip |
| Pass through the main loop | 224 cycles, 8 columns with display | 85 cycles, 4 key columns |
| Debounce counter | 4 | 12 |
| Latch events without a key | 3,304 per second | 0 |
| Display after a key | in the next pass | DUPD: 120 cycles, all eight digits once |

Writing single digits selectively would need one gate per digit: the walking zero opens every display it passes.

## Variant CALC7 (multiplexed seven-segment, floating point)

Firmware `asm/calc7.asm`, schematic `docs/calc7_schematic.svg`, reasoning in `DESIGN_STUDY.md` (act 3).

### Chips

| Count | Chip | Purpose |
|---|---|---|
| 1 | 4004 | CPU |
| 7 | 4001 | Program of 1,386 bytes; ports of ROM 0, 1 and 2 used |
| 2 | 4002 | RAM 0: registers X, Y, T, flags, segments a–d on the port; RAM 1: U, display buffer, W, input flags |
| 1 | 4003 | Digit select Q0–Q8, also key columns Q0–Q4 |
| 9 | Red LED seven-segment digit with point | SG (sign), digits 7 to 0 |
| 8 + 9 | Drivers | Segments a–g and point, digits |
| 18 | Keys | 5 × 4 matrix |

### Ports

| Port | Direction | Assignment |
|---|---|---|
| ROM 0 | out | Bit 0 CP, bit 1 DATA, bit 2 E of the 4003 |
| ROM 1 | in | Key rows 0–3 |
| ROM 2 | out | Segments e, f, g, point |
| RAM 0 | out | Segments a, b, c, d |

Key code = 4 × column + row: 0–15 as CALC8, 16 point, 17 CE.

### Numbers

Mantissa of 12 BCD digits (characters 0–11), sign in status 0, decimal places p (0–15) in status 1; value = mantissa / 10^p. Eight digits are shown, rounded half up; trailing zeros of a result are dropped. More than 8 digits before the point and division by 0 show `Error`.

### Timing at 740 kHz

| Operation | Machine cycles | Time |
|---|---|---|
| One pass, nine digits and five key columns | 346 | 3.7 ms |
| On-time per digit | about 10 per pass | 2.9 % of the time |
| Debouncing (4 passes) | 1,384 | 15 ms |
| Digit key to new display | 790–910 | 8.5–9.8 ms |
| Longest multiplication | up to 13,700 | up to 148 ms |
| Longest division | up to 23,900 | up to 258 ms |

During a calculation the display is dark (E off).

## The original: Busicom 141-PF

The three boards above are our design study. The board the 4004 was made for – the Busicom 141-PF with five 4001, two 4002, three 4003, a printer drum and no display – is described in [BUSICOM_141PF.md](BUSICOM_141PF.md): ports, key matrix, drum timing, hammer chain, manifest and acceptance tests.
