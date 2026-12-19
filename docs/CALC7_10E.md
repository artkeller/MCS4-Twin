# CALC7-10E – a ten-digit scientific RPN calculator on the 4004

MCS4-Twin · P1V3R43 · Magic `MCS4TWIN-P1V3R43-20261219` · (C) 2026 Thomas Walloschke, secon trust consult

CALC7-10E is the fourth firmware of our own: a scientific pocket calculator with Reverse Polish Notation, written in 2026 for the 4004 chip set of 1971. HP's first RPN pocket calculator came in 1972, the HP-65 in 1974, both on their own processor chips. CALC7-10E shows that the general-purpose 4004 could already do the same job: ten-digit floating point with exponent, a four-level stack, square root.

```
python3 py/mcs4_10e.py "1[ENTER]3/3*"            ->  1.
python3 py/mcs4_10e.py --ten "1[ENTER]3/3*"      ->  .9999999999
python3 py/mcs4_10e.py --stack "2[SQRT]"         ->  1.414213562, with X Y Z T and LAST X in all 13 digits
python3 py/mcs4_10e.py --keys                    ->  the keys and how to write them
```

In the browser the twin shows it at `/b/calc10e` – since V3 on the same page and engine as CALC7, because CALC7-10E is its evolution: the same device (case, window with four display types, keys), the 4002 registers with all 13 digits, and the full lab of CALC7 – execution log (keys found by the scan, debouncing, every operation with the routines it called and its time, the display buffer, in slow motion the multiplex position by position), the multiplex diagram with the 20-stage 4003 chain, the 8 × 4 matrix, the switch and all fifteen ROMs (ROM 4–14 unfold in slow motion), the data bus phase by phase, the load meter, the CPU and the listing. Next it becomes the first calculator written in SOROBAN, our calculator language after Busicom's method: the logic as byte code, the 4004 as its interpreter – design and estimate in [SOROBAN.md](SOROBAN.md). On the ESP32-S3 touch board it is the fourth calculator, *7-10E*: fourteen digits, 31 keys and the rounding switch on the screen, on a C++ board model that the build compares with the Python model run for run ([ESP32_S3_TOUCH_28B.md](ESP32_S3_TOUCH_28B.md)).

## The board

| Part | Use |
|---|---|
| 4004 | CPU, 740 kHz, 10.8 µs per machine cycle |
| 4001 × up to 16 | program (2.5 KB); the ports of ROM 0–3: 4003 clock/data/enable, key rows, segments e f g dp, rounding switch |
| 4002 × 4 | 16 registers: stack X Y Z T, LAST X, work registers A B C D, display buffer, entry, flags, memories M0–M3; RAM 0 port = segments a b c d |
| 4003 × 2 | cascaded, 20 stages: Q0–Q13 select the 14 display digits, Q0–Q7 are also the 8 key columns |
| Display | 14 seven-segment digits with decimal point, multiplexed: sign, 10 mantissa digits, exponent sign, 2 exponent digits |
| Keyboard | 8 × 4 matrix, 31 keys |
| Switch | rounding: guard digits (standard) or ten digits only |

Keys, column by column (code = 4 × column + row):

| Column | Row 0 | Row 1 | Row 2 | Row 3 |
|---|---|---|---|---|
| 0 | 0 | 1 | 2 | 3 |
| 1 | 4 | 5 | 6 | 7 |
| 2 | 8 | 9 | . | CHS |
| 3 | EEX | ENTER | CLX | CLR |
| 4 | + | − | × | ÷ |
| 5 | X↔Y | R↓ | LAST X | 1/X |
| 6 | √X | X² | STO | RCL |
| 7 | FIX | SCI | STD | – |

## Operation

- **Entry:** digits, point, CHS and EEX key a number into X, shown as typed. The first digit lifts the stack (T = Z, Z = Y, Y = X), unless ENTER or CLX came just before. EEX without digits starts with mantissa 1.
- **ENTER** copies X into Y and lifts the stack; the next number replaces X.
- **+ − × ÷** compute X = Y (op) X, the stack drops (Y = Z, Z = T). **1/X, √X, X²** work on X. Before every operation X goes into LAST X.
- **X↔Y, R↓, LAST X** exchange, roll down, recall. **STO n, RCL n** store and recall memory 0–3.
- **FIX n, SCI n, STD:** n decimals, scientific with n decimals, or all ten digits (fixed for exponents 0 to 9, `.3333333333` for exponent −1, scientific otherwise; trailing zeros suppressed). FIX switches to scientific when the number does not fit.
- **CLX, CLR:** clear X; clear the stack and LAST X (the memories stay).
- **Errors** (overflow above 9.999999999 × 10⁹⁹, division by zero, root of a negative number) show `Error`. The next key clears it; the stack is as before the failed operation. Results below 10⁻⁹⁹ become 0.

## Numbers and rounding

A number is one 4002 register: 13 mantissa digits (10 shown, 3 guard digits), the first digit not zero, the point after it; the sign in status character 0; the exponent + 128 as a binary byte in status characters 1 and 2 (−99 to +99). The arithmetic works with a 12-bit exponent W = exponent + 256 and checks the range once, at the end.

Every result is rounded half up to 13 digits. With the switch on **ten digits** every result is rounded once, directly to 10 digits, as the pocket calculators of the 1970s did. Then 1 ÷ 3 × 3 shows `.9999999999` and √2 squared `1.999999999`; with guard digits both show the exact-looking `1.` and `2.`.

Why HP showed "1" anyway: HP stored ten digits without guard digits; the HP-10C manual says every value is held internally to 10 digits and the final result of every calculation is rounded to the tenth digit. 0.3333333333 × 3 is exactly 0.9999999999. HP's 1 came from the display format (FIX 2 or FIX 4 by default from the HP-45 on), which rounds the shown value; the HP-35's designers used 12-digit constants inside their function algorithms to keep ten correct digits. TI went the other way and kept guard digits in every number (13 internal, 10 shown). CALC7-10E does both, selectable by the switch.

## Algorithms (asm/calc10e.asm)

| Routine | Method |
|---|---|
| FADD, FSUB | both mantissas shifted left one digit, the one with the smaller exponent aligned to the right; the last dropped digit and a sticky flag for the digits below it make the rounding exact, also when subtracting (A − B − 1 and 10 − digit) |
| FMUL | shift and add from the last digit of B: C = (C + A × digit) / 10 thirteen times; the dropped digits are exact, the last two round |
| FDIV | restoring division, 15 quotient digits; one or two are shifted out by the rounding |
| FSQRT | digit by digit with odd numbers (remainder × 100 + next two digits, subtract 20 × root + 1, + 3, + 5 …), 13 root digits; the next digit is 5 or more exactly when the remainder exceeds the root |
| FIN | common end: normalize, round, check the exponent |
| FMT | display: STD, FIX n, SCI n, entry as typed, Error |

The 4004 holds three return addresses. Main loop and key handlers run on level 0, the operations on level 1, FIN and the display helpers on level 2, the primitives (shift, add, copy, exponent arithmetic) on level 3; they call nothing.

Times at 740 kHz: multiplication about 0.17 s, division about 0.4 s, square root about 0.44 s.

## Tests

`tests/test_calc10e.py` calls FADD, FSUB, FMUL, FDIV and FSQRT directly on the 4004 with 600 random operands per rounding mode – also nearly equal numbers, where subtraction cancels – and compares each result with Python's `decimal` module: the exact result rounded half up to 13 or 10 digits. All must match digit for digit. During development 14,000 further random operations per mode matched as well. Then 35 key sequences check entry, stack, display modes, errors and the switch on the board model, and that no path uses more than three return addresses.

## Sources

- HP-10C Owner's Handbook, section 4 "Display Control": internal precision and rounding to the tenth digit (manualslib.com)
- HP-35, Wikipedia: 14-digit BCD numbers (56 bits) on a serial chip set
- David S. Cochran, "The HP-35 Design – A Case Study in Innovation", Computer History Museum, 2010/2011: 12-digit constants of the function algorithms
- Texas Instruments, BA II Plus guidebook, "Accuracy Information": 13 internal digits, rounded to 10 for display

Trademarks: HP is a trademark of HP Inc. and Hewlett Packard Enterprise; TI of Texas Instruments; Intel of Intel Corporation. CALC7-10E is an independent design and copies no program or display of these products.
