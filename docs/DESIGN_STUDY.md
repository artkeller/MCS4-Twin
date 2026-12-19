# Design study: four calculators from the MCS-4 set

MCS4-Twin · P1V3R36 | Magic MCS4TWIN-P1V3R36-20261219 · (C) 2026 Thomas Walloschke, secon trust consult

Generated from `py/mcs4/content.py`; the Design study tab of the twin shows the same sections.

## The task

A calculator built from the MCS-4 set: show numbers, read keys, do the four basic operations. The 4004 has no timer, no I/O chip of its own and no interrupt. Ports exist only on the memory chips.

The study is played in three acts; each act is a firmware in the twin and can be switched at the bottom. CALC8 opens with the handsome dot-matrix displays, the obvious way to build it in 1972. CALC8S is a thought experiment with the same chips: programmed more cleverly, without a single extra gate. CALC7 is the solution for the market: cheap red seven-segment displays, multiplexed, plus true floating point.

## Act 1 · CALC8: a loop instead of interrupts

The only input the 4004 can test directly is the TEST pin. A key therefore cannot interrupt the program; the program has to keep looking. That is why each of the three firmwares runs in an endless loop as long as power is applied.

No scanning takes place during a calculation. The longest calculation in CALC8, 99999999 divided by 1, takes 145 ms. A key pressed and released during that time is lost. This is true for all three calculators.

## Act 1 · One shift register, two jobs

The 4003 is a ten-stage shift register, serial in, parallel out, with a common enable E. Three lines of the ROM 0 port control it: clock CP, data DATA and enable E.

CALC8 shifts a single 1 through the register. Q0 to Q7 each open one display, and Q0 to Q3 also drive one column of the key matrix each. Three port lines thus become twelve select lines.

The digit comes through the port of the 4002 (RDM fetches it from register X, WMP puts it on all eight displays), ROM 1 reads the key rows (RDR), ROM 2 switches the minus lamp.

## Act 1 · Displays that remember, and the inverter

The 5082-7300 series hex displays have memory, decoder and driver inside. They take four bits while their latch input is 0 and keep showing the character on their own afterwards. A 145 ms calculation does not disturb the picture.

The 4003 Q outputs, however, are active at 1. CALC8 therefore needs one inverter per digit, two 7404 for eight digits. Earlier versions of the schematic left them out; they are drawn in from P1V1R5 on.

The price was high: 55 to 75 dollars per digit in the first generation, so 440 to 600 dollars for eight digits (Display tab).

Sources: [HP 5082-7300/-7302/-7304/-7340, data sheet](https://www.electro-tech-online.com/custompdfs/2007/08/HP_led_display.pdf); [Industrial Alchemy: HP 5082-7000 LED Display](https://www.industrialalchemy.org/articleview.php?item=1052); [Hackaday.io: Vintage LED Display HP 5082-7002](https://hackaday.io/project/167058-vintage-led-display-hp-5082-7002/details)

## Act 1 · Why CALC8 writes on every pass

Although the displays remember their content, CALC8 rewrites all eight digits a good 400 times per second, 3,304 latch events per second. The reason is the wiring: enabling Q0 to Q3 to read the keyboard also opens displays 0 to 3. The only safe choice is to put the correct digit on the bus for every column.

In CALC8, keyboard and display are inseparably coupled. Cleverer firmware only helps once the coupling is removed on the board.

## Act 2 · CALC8S: decoupling without a gate

The obvious fix would be an AND gate per digit: a display latches only when its Q line and an extra strobe are active. That costs two chips and one line, and it can be done without. CALC8S does the decoupling in software and uses the port of ROM 2 for it.

First: the key columns no longer hang on the 4003 but on the four outputs of ROM 2. Scanning the keyboard does not touch the shift register at all. The minus lamp moves to the free bit 3 of ROM 0.

Second: instead of a 1, a 0 walks through the 4003. The displays latch at 0, so the Q lines go straight to the latch inputs. The inverters of act 1 are gone. At rest the zero sits on Q8, which is connected to nothing; no display is open. E stays on permanently.

Result: the same six MCS-4 chips, two 7404 fewer, not a single extra line.

## Act 2 · Scan only the keyboard, update the display only after a key

The CALC8S main loop puts a column on ROM 2, reads the rows through ROM 1 and moves on. No RDM, no WMP, no clock on the 4003. A pass shrinks from 224 to 85 cycles, from 2.4 to 0.9 ms. Debouncing therefore needs more passes: 12 instead of 4, about 11 ms.

After a key, the DUPD routine writes the display: the zero enters at Q0 and walks to Q8. Every display it passes is open for one step and takes what is on the bus. DUPD needs 120 cycles, 1.3 ms. Without a key there is not a single latch event.

Writing only the changed digit is impossible without a gate: on its way the zero opens every display it passes, so the correct digit must be present everywhere. Unchanged digits get the same value again; nobody can see it. Selecting single digits for real needs the gate per digit - and its price would be the hardware saved.

## Act 2 · What CALC8S gains

Quiet display lines: 8 latch events per key instead of 3,304 per second. Every latch event is a moment in which a glitch can produce a wrong character.

Faster keyboard scanning, every 0.9 instead of every 2.4 ms. Fewer parts.

It saves no power on the 4004: the processor has no halt instruction and works in every cycle. In 1972 hardly anyone thought this way. Chips were wired by function, not by programming tricks - which is why CALC8S is a thought experiment, not a historical device.

## Act 3 · CALC7: the solution for the market

The discussion around act 2 shows one thing: all the effort is spent on displays that are too expensive. Red seven-segment LEDs without memory and decoder cost a fraction. Calculators of those years such as the 1972 HP-35 showed their numbers with red LED digits, multiplexed. CALC7 does exactly that with the MCS-4 set.

Nine positions: eight digits and one on the left for the minus sign. All positions share the eight segment lines a to g and the decimal point. Segments a to d come from the RAM 0 port, e, f, g and the point from the ROM 2 port. The 4003 selects with Q0 to Q8 the position that may light up; Q0 to Q4 also drive the five columns of the 18-key keyboard (digits, point, four operations, =, C and CE).

Here the coupling of keyboard and display is no drawback: the display has to be refreshed all the time anyway, and the same loop reads the keys.

## Act 3 · Multiplexing in software, dark while calculating

A seven-segment digit without memory lights only while it is driven. On each step SCAN7 puts the pattern of one position from a ROM table on both ports, advances the 4003 by one, enables with E and reads the key rows. A pass over nine positions takes 346 cycles, 3.7 ms; that is about 270 frames per second, far above the flicker threshold.

Each position is lit 2.9 % of the time. Multiplexed displays usually make up for short on-times with a higher peak current; the twin shows the digits with afterglow, the way the eye perceives them.

At the end of every pass E switches all positions off. During a calculation the display therefore stays dark, up to 0.26 s for the longest division. The alternative would be to build scanning into every arithmetic loop; that costs ROM and slows every calculation down.

## Act 3 · True floating point without an exponent display

With integers, 12345678 / 1000000 × 1000000 gives only 12000000, because the decimals are lost. CALC7 therefore calculates in floating point without showing the exponent: every number is a mantissa of 12 BCD digits and a number p from 0 to 15 that says how many of them are behind the decimal point.

It calculates with 12 digits and shows 8, rounded half up. So 12345678 / 1000000 × 1000000 gives 12345678 again, and 1 / 3 × 3 gives 1, because 0.333333333333 × 3 = 0.999999999999 rounds to 1 at eight digits. 2 / 3 shows 0.6666667.

Addition and subtraction line up the decimal points. Multiplication works by shift and add, division by restoring to 14 digits; both fully normalise the mantissa first. More than eight digits before the point show Error, as does division by 0. Values too small become 0.

It is checked against a reference model using Python's Decimal (12 digits, ROUND_HALF_UP): fixed cases, 60 random calculations and 20 chains on every build, without a deviation.

## Act 3 · What CALC7 costs

The program occupies 1,386 bytes in seven 4001. Add a second 4002 for arithmetic registers and display buffer, eight segment drivers and nine digit drivers. The drivers replace what was built into the expensive displays.

A digit key is processed after 8 to 10 ms, multiplication needs up to 148 ms, division up to 258 ms. Debouncing counts 4 passes, about 15 ms.

## Act 4 · CALC7-10E: CALC7, grown

CALC7-10E is no new design but the evolution of CALC7 on the same chips and by the same method: the display is multiplexed in software, the segment pattern of one position sits on the ports of RAM 0 (a b c d) and ROM 2 (e f g point), a single walking bit in the 4003 selects the position and, at the same moment, a key column.

Everything only grows: fourteen positions instead of nine (sign, ten mantissa digits, exponent sign and two exponent digits), two 4003 in a chain instead of one, an 8 × 4 key matrix on Q0–Q7, a rounding switch on the port of ROM 3, four 4002 instead of two, and fifteen 4001 for a program of 2,503 bytes.

|  | CALC7 | CALC7-10E |
|---|---|---|
| Program | 1,386 bytes, 7 × 4001 | 2,503 bytes, 15 × 4001 |
| Positions | 9 (sign + 8) | 14 (sign, 10, exponent) |
| Shift registers | 1 × 4003 | 2 × 4003 in a chain |
| Keys | 18, matrix 5 × 4 | 31, matrix 8 × 4 |
| RAM | 2 × 4002 | 4 × 4002 |
| Arithmetic | 12 digits, 8 shown | 13 digits, 10 shown, exponent ±99 |

## Act 4 · Ten digits, three guard digits

Every number is one 4002 register: thirteen digits, the sign in status character 0, the exponent plus 128 in status characters 1 and 2. Ten digits are shown, three more are kept and rounded half up - so 1 ÷ 3 × 3 gives 1.

A switch on the port of ROM 3 turns the guard digits off: then every result is rounded once, directly to ten digits, as the pocket calculators of the 1970s did, and 1 ÷ 3 × 3 shows .9999999999. Rounding once matters: rounding first to thirteen and then to ten would round some results twice and differently.

## Act 4 · Reverse Polish Notation: compute at once

With RPN the operands are entered first - 12 ENTER 34 - and the operator computes at once. The stack X Y Z T, LAST X and four memories live in the 4002s. Unlike CALC7, the work of a key belongs to that key, which is how the load meter counts it.

Times at 740 kHz, measured by the load meter: 12 + 34 about 35 ms, 12 × 34 about 70 ms, 99 ÷ 7 about 0.3 s, the square root of 2 about 0.43 s, digit by digit with odd numbers. The Busicom 141-PF needs about 1.8 s for the same root, because it computes in step with its printer drum. Three levels of the return stack are enough for the whole firmware.

## What things cost in 1972: display versus ROM

Two items decide the price of these calculators: the display and the ROM. The 5082-7300 series hex displays with memory, decoder and dot matrix cost 55 to 75 dollars per digit. Even the first seven-segment LED, Monsanto's MAN-1 of 1969, was expensive at first; collectors quote about 300 dollars each and 175 dollars from 1,000 pieces. Seven-segment digits only became cheap once calculators needed them in large numbers.

A 4004 cost 60 dollars in September 1972 in quantities up to 24. ROM was expensive in a different way: the 4001 is made with a metal mask to customer specification. Every program change means a new mask, and every page of program means another chip on the board. CALC8 manages with three 4001, CALC7 needs seven for floating point.

Floating point is therefore mainly a ROM item. The multiplexed seven-segment display saves on the display what floating point costs again in ROM. CALC7 is thus more a mid-range calculator than a budget device.

For development and small series, Intel's erasable 1702 was available from 1971: programs could be tried without a new mask. It connected to the MCS-4 through the 4008/4009 interface, as in the SIM4-02 hardware simulator; for volume production the mask stayed cheaper.

Sources: [HP 5082-7300/-7302/-7304/-7340, data sheet](https://www.electro-tech-online.com/custompdfs/2007/08/HP_led_display.pdf); [NeoNixie forum: First LED displays (MAN-1 price, collectors' knowledge)](https://groups.google.com/g/neonixie-l/c/R-SNqvnKV1I/m/DdAq49EsBQAJ); [Hackaday: Inventing the Microprocessor, the Intel 4004 (1972 price)](https://hackaday.com/2018/01/29/inventing-the-microprocessor-the-intel-4004); [Intel MCS-4 data sheet (IEEE Milestones): 4001 metal mask to customer specification](https://ieeemilestones.ethw.org/w/images/2/2d/Ref2-Intel_MCS-4_DataSheet.pdf); [Computer History Museum: 1971, Reusable semiconductor ROM introduced (Intel 1702)](https://www.computerhistory.org/storageengine/reusable-semiconductor-rom-introduced/); [SIM4-02 Hardware Simulator, December 1972](https://bitsavers.org/components/intel/MCS4/SIM4-02_Hardware_Simulator_Dec72.pdf)

## Where that much ROM paid off

If ROM is the expensive item, a calculator made of many 4001 only pays off where the customer pays for computing power: desktop calculators with more than eight digits, scientific calculators with a long mantissa, exponent and trigonometric functions, later programmable calculators with stored program steps.

The market shows the scale. The HP-35 arrived on 4 January 1972 as the first scientific pocket calculator, for 395 dollars. The programmable HP-65 followed in 1974 for 795 dollars, and Texas Instruments offered scientific calculators for 170 dollars the same year. Both manufacturers used chips of their own, not the MCS-4.

For a simple eight-digit four-function calculator, on the other hand, seven mask chips were too many. There, calculator chips that put everything on one die won the day; the 4004 found its place rather in controllers and devices where programmability itself was the value.

Sources: [Computer History Museum: HP-35, 4 January 1972](https://www.computerhistory.org/tdih/january/4/); [HP Virtual Museum: HP-65, 1974](https://www.hp.com/hpinfo/abouthp/histnfacts/museum/personalsystems/0024); [Smithsonian: Electronic Calculators, Handheld](https://si.edu/spotlight/handheld-electronic-calculators/introduction?page=9)

## Debouncing with a counter

Mechanical keys bounce: when pressed and released the contact closes and opens several times. All three firmwares debounce with a counter in status character 3 of the fourth RAM register.

While a key is present, the counter is reloaded. A key is accepted only if the counter was 0 before. Every pass without a key counts down by one. A key held down therefore counts only once.

If two keys in one column are down, KBP returns 15 and the column is discarded. None of the firmwares detects two keys in different columns; the later column wins.

## Figures at a glance

Measured in the twin at 740 kHz; one machine cycle Z lasts 10.8 microseconds.

| Item | CALC8 | CALC8S | CALC7 |
|---|---|---|---|
| Display | 8 hex, with memory | 8 hex, with memory | 9 x seven-segment, multiplexed |
| Main loop pass | 224 Z = 2.4 ms | 85 Z = 0.9 ms | 346 Z = 3.7 ms |
| Latch events without a key | 3,304 per second | 0 | continuous (multiplex) |
| Display after a key | in the next pass | 120 Z = 1.3 ms | 8 to 10 ms |
| Display during a calculation | stays | stays | dark |
| Debouncing | 4 passes = 9.7 ms | 12 passes = 11 ms | 4 passes = 15 ms |
| Numbers | integer, 8 digits | integer, 8 digits | floating point, 12 inside, 8 shown |
| Longest calculation | 145 ms | 145 ms | 258 ms |
| ROM | 533 bytes, 3 x 4001 | 574 bytes, 3 x 4001 | 1,386 bytes, 7 x 4001 |
| RAM | 1 x 4002 | 1 x 4002 | 2 x 4002 |
| Additional logic | 2 x 7404 | none | segment and digit drivers |

## Outlook: the 4040

In 1974 the 4040 followed with the MCS-40 chip set. It addresses 8 KB of ROM without extra logic and has 60 instead of 46 instructions, 24 index registers, seven return levels, an interrupt as well as halt and single step. With it came the 4308 (1 KB ROM with four ports, as much as four 4001), the 4316 with 2 KB, the erasable 4702 and the 4289 memory interface.

For the calculators of this study that would mean: with the interrupt no key is lost any more, scanning runs alongside the calculation, and halt stops the processor until there is something to do. Only the larger address space makes room for trigonometric functions and program steps at all.

The 4040 does not solve the cost problem, though. Every additional function remains ROM, and ROM remains a mask. A scientific or programmable calculator on the 4040 would be technically elegant, but hardly competitive in price against the dedicated calculator chips of HP and TI. A later act in the twin is meant to play out exactly this trade-off.

Where the 4040 did pay off was the instrument. In 1975 John Fluke Mfg. Co. put a 4040 into the 6010A synthesized signal generator, “the first marriage of a general purpose signal generator with a small but powerful microcomputer” as the trade press put it. The microcomputer serves the user: frequency typed on a keyboard in Hz, kHz or MHz, automatic range, the number justified for the best resolution, ten stored settings, the output starting at full attenuation to protect the device under test. A year later the Fluke 8500A multimeter ran on an 8080A. Microprocessors became good companions of the user interface; in the MCS-4 universe this is the outlook.

Sources: [MCS-40 Advance Specifications, September 1974](https://bitsavers.org/components/intel/MCS40/MCS_40_Microcomputer_Set_Advance_Specifications_Sep74.pdf); [Trinity College Dublin, collection on the 4004 family](https://treasures.scss.tcd.ie/hardware/TCD-SCSS-T.20250916.001/TCD-SCSS-T.20250916.001.pdf); [Microcomputer Digest Vol. 2 No. 2, August 1975: Fluke 6010A with Intel 4040](https://bitsavers.org/magazines/Microcomputer_Digest/Microcomputer_Digest_v02n02_Aug75.pdf); [Radiomuseum: Fluke 8500A digital multimeter with 8080A, 1976](https://www.radiomuseum.org/r/fluke_digital_multimeter_8500a.html)

## Epilogue: 55 years later

Measured against a microcontroller of today, the 4004 is a modest machine: about 2,300 transistors, 46 instructions, no memory of its own, ROM and RAM in separate chips, a shift register as its companion, at most 740 kHz. Its instruction set is small but not RISC in the later sense; KBP, DAA and FIN are tailored to a calculator.

What it changed was not speed but method. Software had replaced wiring before, in minicomputers and mainframes; new was that the whole processor sat on one chip that anyone could buy. That made the trade of logic for code affordable even in a desktop calculator: Busicom had asked for a set of custom logic chips and received a programmable processor.

The lab shows that trade in miniature. From CALC8 to CALC8S two 7404 inverter chips disappear from the board, and the firmware grows by 41 bytes, from 533 to 574.

Slow the lab down to 0.01 % or step through it one instruction at a time, and the dynamics of even this tiny system become visible: eight bus phases per machine cycle, a walking bit in the shift register, every access to every chip. Then consider that a data-centre GPU of 2026, NVIDIA Rubin, holds 336 billion transistors on two dies, some 146 million times as many as the 4004, 55 years later.

Sources: [Hackaday: Inventing the Microprocessor, the Intel 4004 (1972 price)](https://hackaday.com/2018/01/29/inventing-the-microprocessor-the-intel-4004); [TechPowerUp, 21 July 2026: NVIDIA Rubin GPU deep dive (336 billion transistors)](https://www.techpowerup.com/350947/nvidia-shares-rubin-gpu-deep-dive-and-die-annotation)
