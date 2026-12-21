# CALC7-10SC - the scientific stage of CALC7-10E

Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC

(C) 2026 Thomas Walloschke, secon trust consult

CALC7-10E has four arithmetic operations, square, square root, reciprocal, a stack and four memories. CALC7-10SC is meant to add what made the HP-35 a slide rule replacement: logarithms, exponentials, powers - and, if the ROM allows, trigonometry. It runs on the engine SOROBAN+ (`/S+`), as CALC7-10SC/S+. A successor on the 4040 gets a name of its own.

## In short

**What it computes.** CALC7-10SC keeps all of CALC7-10E - the four operations, √x, x², 1/x, a four-level stack with LAST x, four memories, FIX, SCI and STD - and adds ln, eˣ, log, 10ˣ, yˣ, ˣ√y and π. The new keys are the elementary functions outside trigonometry: powers, exponentials and logarithms. They are one family, and the ROM uses that. Two kernels, ln and eˣ, do the work; the other four are built from them with one multiplication or division:

| Key | Built as |
|---|---|
| log x | ln x ÷ ln 10 |
| 10ˣ | e^(x · ln 10) |
| yˣ | e^(x · ln y) |
| ˣ√y | e^(ln y ÷ x) |

**How a 4-bit processor manages it.** BCD is the number format: one decimal digit per 4-bit word, `DAA` after each add, and no conversion between computing and the display. That makes the arithmetic decimal and exact to the digit, but on its own it gives no logarithm. The method that does is **pseudo division and pseudo multiplication**. Henry Briggs used it for his tables (*Arithmetica Logarithmica*, 1624), J. E. Meggitt described it for machines (IBM, 1962), and David S. Cochran chose it for the HP-35 (Hewlett-Packard Journal, June 1972). A transcendental function becomes fourteen rounds of "shift by one digit and add decimally", with fourteen stored constants ln(1 + 10⁻ᵏ) (section *The method* below). Shift and add, digit by digit, is the work a 4-bit BCD machine does well. The kernels need no multiplication at all.

**What it costs, measured on the emulated 4004 at 740 kHz** (steps 1 to 4 below):

| Function | Error in ten digits (switch) | Time with TICK |
|---|---|---|
| ln | none | 0.71 s |
| eˣ | none | 0.59 s |
| log | none | 1.07 s |
| 10ˣ | none | 0.83 s |
| yˣ | at most one unit in the last digit | 1.50 s |
| ˣ√y | at most one unit in the last digit | 1.64 s |

The program takes 4020 of the 4096 bytes that sixteen 4001 hold, with 76 left. The four 4002 suffice: while a key computes, the entry register and LAST x serve as scratch, so the second RAM bank of the concept was not needed. The keyboard has 31 keys on the 8 × 4 matrix of CALC7-10E, with one gold shift f.

**What it does not do:** trigonometry (sin, cos, tan and their inverses need a second table and more ROM than is left; they go to the 4040 successor), % and Δ%, programs.

**Why RPN matters here.** yˣ and ˣ√y take two operands. On a stack they are simply Y and X: no parentheses, no pending operation and no parser in ROM, and the four stack registers fit the 4002 registers one to one. Without RPN the bytes for this would not have fitted.

**In the CALC7 line** CALC7-10SC is the last stage on the 4004 and, in the author's view, its flagship: a scientific calculator on the general-purpose 4-bit processor of 1971, with the method of the first pocket scientific calculator of 1972. The HP-35 had chips of its own design.

## The keyboard: 35 keys, one shift

*The concept as it was drawn before step 1. What was built differs - the ninth key column, % and Δ%, trigonometry and the second RAM bank were dropped or moved to the 4040 successor; the keyboard as built is in step 4.*

Facts taken from the history: the HP-35 (1972) had 35 keys and no shift key; the HP-45 (1973) kept the 35 keys and added one gold shift key; the HP-65 (1974) controlled more than 80 operations with 35 keys through the prefixes f, f⁻¹ and g; the HP-67 and HP-34C had three prefix keys of different colours. The layout below takes the 35 keys and one key per frequent operation from the HP-35, the single gold shift from the HP-45, and the idea of f⁻¹ from the HP-65 - without its own key.

```
  f        yˣ        ln        log       √x          gold (after f):
           ˣ√y       eˣ        10ˣ       x²
  sin      cos       tan       1/x       LAST X      stage B (trigonometry)
  sin⁻¹    cos⁻¹     tan⁻¹     π         DEG/RAD
  STO      RCL       x↔y       R↓        CLX
  FIX      SCI       STD                 CLR
  ÷        7         8         9         ENTER
  ×        4         5         6         CHS
  −        1         2         3         EEX
  +        0         .         Δ%        R/S
                               %                    R/S reserved
```

Rules:

- **One prefix only, f.** The gold function of a key is its inverse or counterpart: ln and eˣ, log and 10ˣ, yˣ and ˣ√y, √x and x², sin and sin⁻¹. One rule instead of a meaning per key. f holds for one key; f again cancels it; the display shows *f* while it is pending.
- **Rare or destructive functions sit behind f:** CLR behind CLX, so the stack is not cleared by accident; FIX, SCI and STD behind STO, RCL and x↔y, each followed by a digit.
- **Three zones** from top to bottom: functions, stack and memory, numbers. The four operations on the left as on the HP-35, ENTER, CHS and EEX on the right. The lowest rows are the ones typed most; on the touch board they are nearest the thumb.
- **Two spare places:** % and Δ% (a few bytes), and R/S, reserved for programming later - the step the HP-65 took.

**The hardware.** The 8 × 4 matrix of CALC7-10E has 32 places. The 4003 chain already has Q8 (today display digit 8); as a ninth key column it gives 9 × 4 = 36 places, one stays free. **RAM:** all sixteen registers of the four 4002 are in use (stack, LAST X, work registers, display, entry, flags, four memories). The concept gave CALC7-10SC a second RAM bank with more 4002, chosen by `DCL`, for the work of the functions; it was not needed (step 2).

## The method: pseudo division, as in the HP calculators

Two ways were weighed against the operations of `/S+`, measured on the emulated 4004 with TICK (mean of 40 cases each): √x 55 200 cycles (0.60 s), ÷ 33 200 (0.36 s), × 22 100 (0.24 s), + 2 200 (0.02 s).

- **Built from these operations** (ln by repeated square roots and a series, eˣ by Taylor and squaring): little code, but dozens of multiplications and divisions - about 5 to 7 seconds for one ln (**estimated** from the measured times).
- **Pseudo division and pseudo multiplication:** ln and eˣ composed from a table of fourteen constants ln(1 + 10⁻ᵏ), with nothing but shifts and decimal adds in fixed point. This is the way taken.

ln x = ln m + e · ln 10 with x = m · 10ᵉ, m in [1, 10). For ln m the 4004 multiplies m by (1 + 10⁻ᵏ) as long as the product stays at or below 10, for k = 0 to 13, and adds up the constants it used: ln m = ln 10 − (that sum) − (10 − the last m) / 10. eˣ the other way round: x = n · ln 10 + r, and r is taken apart into the same constants, each one multiplying an accumulator that starts at 1.

## Step 1: the core in 4004 code (measured)

`asm/sc_bench.asm` - not a calculator yet: the two loops `LNM` and `EXPR`, the shift-and-add `ADDSH`, `ADDK` and `SUBK` for the table, in 16-digit fixed point (two digits before the point, fourteen after). `tests/test_sc_core.py` runs them on the emulated 4004 and in Python on the same integers:

| | Result |
|---|---|
| Agreement | 150 ln and 150 eˣ cases, digit for digit as the integer model |
| Accuracy of the method | largest error 3.3 · 10⁻¹³ against Decimal's ln and exp |
| Size | 329 bytes, of which 112 the table |
| ln m | 56 steps on average (at most 80), 29 600 cycles = 0.32 s (at most 0.44 s) |
| eʳ | 56 steps on average (at most 76), 41 600 cycles = 0.45 s (at most 0.59 s) |

Without TICK; with TICK, as in the calculator, it will take longer (about a quarter more is an estimate). For comparison: a square root on `/S+` takes 0.60 s.

## Step 2: ln x and eˣ as keys (measured)

In `asm/calc10e_sp.asm` behind the switch `SCI = 1` (with `KEYS = 0`): the keys `KLN` and `KEXP` run at level 0 like √x, from X to X. `tests/test_sc_func.py` starts them on the emulated 4004 and compares with Python's `decimal`, rounded half up:

| | Result |
|---|---|
| Cases | 120 ln and 120 eˣ at random over the whole range, half with guard digits, half with ten digits; the edges ln 0 and ln of a negative number (error), ln 1 = 0, e⁰ = 1, e²³¹ (overflow), e⁻²³¹ = 0, e²³⁰·² |
| ln, deviation | at most 1.00 unit of the 13th digit (guard digits), 0.48 of the 10th (ten digits) |
| eˣ, deviation | at most 2.00 units of the 13th digit, 0.49 of the 10th; at the top (e²³⁰·²) 5 units of the 13th |
| Time with TICK | ln 0.71 s on average (at most 0.88 s), eˣ 0.59 s (at most 1.03 s) |
| Size | 3790 bytes: 943 more than `/S+`, **306 left** |

How it works:

- **ln x** = ln m + e · ln 10. The mantissa goes into fixed point (two shifts), the pseudo division of step 1 gives ln m; the exponent e becomes a number (`LNEXP`, binary to decimal by counting), and e · ln 10 + ln m are the only floating-point operations. A fixed-point register with the units in character 14 is already a floating-point register for `FIN` with W = 254, so fixed to floating point costs one call.
- **eˣ** is reduced in fixed point, not in floating point: |x| mod 100 with fourteen digits after the point, then ln 10 subtracted as long as it fits, counting n. Hundreds are taken first as 43 or 86 times ln 10 - in a sixteen-digit register they wrap round 100 exactly right. A first version reduced with × and ÷ in floating point: n · ln 10 with a 13-digit ln 10 cost up to 31 units of the 13th digit; the fixed-point reduction brought that down to 2 and saves a division.
- **Always 13 digits inside.** With the switch on ten digits every operation would round to ten; the keys switch to 13 digits for their work and read the switch back before the last rounding.
- **Where the time goes:** the pseudo division or multiplication itself (step 1), plus one multiplication for ln and the counting for eˣ; TICK keeps the display lit and the keys kept in the core loops.

**What this means for stage A.** The estimate of 430 to 630 bytes for all of stage A was too low: ln and eˣ alone took 943, of which 112 the table and 8 the constant ln 10. The 306 bytes left must hold the f key, log, 10ˣ, yˣ, ˣ√y, π, % and Δ% and the ninth key column. log, 10ˣ, yˣ and ˣ√y are short on top of ln and eˣ (a multiplication or division each); whether all of them fit is the measurement of step 3. Trigonometry (stage B) does not fit into this ROM; it is the work of the 4040 successor.

**The second RAM bank** was not needed: while a key computes, the entry register ENT and LAST X (written only at the end) serve as scratch. yˣ and ˣ√y in step 3 came without it too.

## Step 3: log, yˣ, ˣ√y, 10ˣ, π (measured)

All on top of ln and eˣ: a function byte in FLG 7 tells the common end what is left to do. log divides ln by ln 10; yˣ and ˣ√y take ln of Y, multiply or divide by X and go on into eˣ, and the stack drops as after + − × ÷; 10ˣ multiplies by ln 10 and goes into eˣ; π reads sixteen digits from ROM with `FIN` and lifts the stack. 165 bytes for all five.

| Function | Ten digits (the switch) | Guard digits (13) | Time with TICK |
|---|---|---|---|
| ln | 0.00 units of the 10th digit | 1.00 of the 13th | 0.71 s |
| eˣ | 0.00 | 2.00 | 0.59 s |
| log | 0.00 | 4.00 | 1.07 s |
| 10ˣ | 0.00 | 76 | 0.83 s |
| yˣ | 1.00 | 81 | 1.50 s |
| ˣ√y | 1.00 | 32 | 1.64 s |

Largest deviation from Python's `decimal` in 20 to 120 random cases per function and mode; 0.00 means every case was rounded right. **With ten digits - the mode of the pocket calculators of the 1970s - every function is right to the last digit or one unit off.** With guard digits yˣ, ˣ√y and 10ˣ lose up to two of the thirteen digits: an error of the 13-digit product x · ln y grows with the size of the result, the old weakness of this way to power. It shows as `99.99999999999` for 10² and `8.000000000001` for 2³ with guard digits; with ten digits both are exact. A cure (splitting off the integer part of 10ˣ in fixed point) would cost about 60 bytes in one piece; 141 bytes are left, the largest piece 27.

**ROM left: 141 bytes in seven small pieces.** Left at this point for step 4: the f key and the ninth key column, % and Δ%, with the keys in the twin and on the touch board.

## Step 4: the keyboard with f (built, measured)

**The ninth key column was dropped, and % and Δ% with it.** After step 3, 141 bytes were left in seven pieces, the largest 27; a ninth column would have needed the scan, `TICKS` and the jump table changed in pages that are full. The same 8 × 4 matrix does it: x², FIX, SCI and STD moved behind f, and f, ln, log and yˣ took their places; CLR keeps a key of its own below CLx (code 21, since release 61 of P1V3). One position stays free for R/S later. On the twin and the touch board the keys fill 5 × 7 fields without a gap: f, yˣ, ln, log, √x on top; 1/x, STO, RCL, x↔y, R↓; ENTER over two, CHS, EEX, LAST x; the digits with ÷ × − + on the left; 0 over two. The right column holds the stack, one key above the other - R↓, LAST x, CLx, CLR - and below them the rounding switch and the firmware choice (layout of release 62 of P1V3, after the user's sketch: the stack operations except ENTER stand in one column).

| Code | Key | After f | | Code | Key | After f |
|---|---|---|---|---|---|---|
| 0 - 9 | digits | | | 22 | CLx | |
| 10 - 13 | . CHS EEX ENTER | | | 23 | x↔y | STD |
| 14 | **f** | (cancels) | | 24 | 1/x | π |
| 15 | LAST x | | | 25 | √x | x² |
| 16 - 19 | + − × ÷ | | | 26 | yˣ | ˣ√y |
| 20 | R↓ | | | 27 | STO | FIX |
| 21 | CLR | | | 28 | RCL | SCI |
| | | | | 29 | ln | eˣ |
| | | | | 30 | log | 10ˣ |
| | | | | 31 | free (R/S) | |

How f works in 70 bytes: f sets a flag in the status character 0 of the display register DSP, which nothing else uses; the display routine clears it, so it holds for exactly one key - f sets it only after its own display. At the jump into the key table, a key with code 22 to 30 and the flag set goes to a third table of nine entries: adding 12 to the high nibble of the offset moves 2 × code (2CH - 3CH) onto ECH - FCH of ROM 11, where the table sits behind its own `JIN`. A first try kept the flag in FLG 2 - which the display mode uses together with FLG 1, addressed as `FLG+1` and an `INC`; FIX and SCI broke, the key test showed it.

**ROM: 4020 bytes, 76 left.**

**The board, checked like every other design.** `boards/calc10sc.board.json` declares the CALC7-10E board with CALC7-10SC's ROM, `asm/calc10sc.asm`. That source is generated from `asm/calc10e_sp.asm` with SCI = 1 by `packaging/make_sc_asm.py`, so that CALC7-10SC has a source of its own to read, list and download; `tests/test_sc_source.py` checks that both agree byte for byte. (The manifest format can also override an EQU of the source, `"defines"`; until release 66 of P1V3 this manifest used it.) The analyzer (`py/mcs4_analyze.py`, in both build scripts) runs seven key sequences on it, checks the ports used against those declared and the subroutine depth (3 of 3). It found one error at once: the program uses ROM page 15, and the CALC7-10E board has fifteen 4001 (pages 0 to 14). CALC7-10SC fills all 4096 bytes and needs a sixteenth 4001; its manifest declares it. CALC7-10E/S and /S+ need it too (their highest addresses are FEEH and F7CH) - they were never checked against a manifest of their own.

`tests/test_sc_keys.py`: 24 key sequences on the board model, among them every gold function, f f (cancelled), f before a digit (no meaning, used up), FIX and SCI behind f with the display mode kept, errors, LAST x after eˣ. **In the twin** CALC7-10SC is the fourth ROM of the CALC7-10E board (FIRMWARE: 10E → /S → /S+ → SC), with its own keypad, gold labels and f lit while pending (`"fkey"` in the state). **On the touch board** (since release 62 of P1V3) the same: FIRMWARE steps 10E → 10E/S → 10E/S+ → 10SC, the keypad changes with it, the gold labels sit above their keys, and a light ring marks f while it waits. `tests/touch_ui` checks 2 ln and f ln by touch.

## The plan

1. ~~The fixed-point core and the table, tested alone~~ - done (above).
2. ~~ln x and eˣ on the floating-point registers~~ - done (above).
3. ~~log, 10ˣ, yˣ, ˣ√y, π~~ - done (above).
4. ~~The f key and the keys in the twin~~ - done (above); % and Δ% and the ninth column dropped for lack of ROM. On the touch board since release 62 of P1V3.
5. Stage B, trigonometry, with a second table arctan(10⁻ᵏ): not in this ROM (141 bytes left after step 3); the 4040 successor.

## Sources

- Henry Briggs, *Arithmetica Logarithmica*, 1624 - the method, as named by D. S. Cochran in *The HP-35 Design, A Case Study in Innovation* (2010, HP Memory Project and Computer History Museum).
- J. E. Meggitt, "Pseudo Division and Pseudo Multiplication Processes", IBM Journal of Research and Development, 1962.
- D. S. Cochran, "Algorithms and Accuracy in the HP-35", Hewlett-Packard Journal, June 1972, pp. 10-11.
- HP Virtual Museum: HP-35 (named for its 35 keys, 1972).
- Smithsonian National Museum of American History: HP-45 (35 keys, gold shift key) and HP-65 (35 keys, prefix keys).
- Hewlett-Packard Journal, May 1974: HP-65 keyboard design ("Thirty-five keys control more than eighty operations").
- Museum of HP Calculators forum: HP-67 and HP-34C with three coloured prefix keys.

HP is a trademark of HP Inc.; this project is not affiliated with HP.
