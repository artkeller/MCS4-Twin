# SOROBAN – a calculator language for the 4004, after Busicom's method

MCS4-Twin · P1V3R67 · Magic `MCS4TWIN-P1V3R67-20261220` · (C) 2026 Thomas Walloschke, secon trust consult

**Status: steps 1 to 4 done - the construct is complete and measured ([the balance](#the-balance-of-step-3)), and CALC7-10E/S runs in the twin, in the C++ board model and on the touch board ([step 4](#step-4-on-the-boards)).** Step 5, the HP-35 class, came as CALC7-10SC ([CALC7_10SC.md](CALC7_10SC.md)): ln, eˣ, log, 10ˣ, yˣ, ˣ√y and π in 4004 code on CALC7-10E/S+. A byte-code variant was not built, so whether byte code pays there stays unmeasured; trigonometry goes to the 4040 successor. The assembler knows the target `VM SOROBAN` and takes its opcode table from `OP` lines in the source ([VM141_ASM.md](VM141_ASM.md#targets-the-binding-made-explicit)). `asm/calc10e_s.asm`, CALC7-10E/S, computes its square root, division, multiplication, addition and subtraction in SOROBAN byte code, and the keys + − × ÷ 1/x √ x² X↔Y R↓ LAST X; the numbers are measured (below). Step 3, the whole calculator in byte code, began with the register plan - the pseudo IP moved into RAM, measured - then the division, the multiplication and the addition followed, and with them the question how much one instruction should do: [the survey of the grain](#survey-how-much-should-one-instruction-do). The other functions follow one by one, each measured against the native one.

## Why, and why this name

The Busicom 141-PF of 1971 does not compute in 4004 code. Its arithmetic is 282 bytes of pseudo code – one byte per step, two per branch – and the 4004 only interprets it ([BUSICOM_141PF_VM.md](BUSICOM_141PF_VM.md), [FINDINGS.md](FINDINGS.md)). According to The Chip Letter (2022), the one-byte form goes back to Masatoshi Shima.

SOROBAN applies the same method to our own calculators, starting with CALC7-10E: the calculator logic becomes byte code, the 4004 interprets it, and the work underneath is done by native routines. The question is what this does to a calculator we wrote ourselves: how many bytes it saves, what it costs in time, and whether the freed ROM is enough for functions of the HP-35 class.

The name is the Japanese abacus: a calculator that is nothing but a method, worked by hand, from the country where Busicom and Shima built the 141-PF. **SOROBAN is dedicated to Masatoshi Shima and to Busicom.** It is our language and not theirs; it carries no person's name, and it claims no endorsement.

## Nothing special about it

SOROBAN is not a new idea, and it is not one of a kind. A small machine of its own for the logic and native routines underneath is an old and common way to build calculators and small computers; makers of the time will have had their own model languages of this kind, most of them never published. Intel itself taught it: Example 8 of the *MCS-4 Users Manual* of February 1973 (p. 42), *Interpretive Mode*, explains how to simulate "another computer architecture" on the 4004 to save ROM - in the very form the 141-PF uses (see [FINDINGS.md, story 13](FINDINGS.md#13-the-manual-that-knew-the-calculator)). The same manual's program library (p. 50) lists Chebyshev approximation subroutines for sine, cosine, arctangent, exponential and natural logarithm - so in 1973 Intel already offered the functions of a scientific calculator on the MCS-4. A well-known later example is SWEET16, the 16-bit pseudo machine that Steve Wozniak wrote for the 6502 of the Apple II in 1977. The 141-PF is simply one whose code survived and was documented.

What is ours is small and concrete: our own calculator written this way, the binding between byte code and interpreter written into the source and checked by the assembler, and the measurement of what the method saves and costs on a calculator we know byte by byte.

## The method, carried over

| | Busicom 141-PF (1971) | SOROBAN |
|---|---|---|
| Fetch | `FIN 1P` in the page of the code, pseudo IP in R0 R1 | the same: one small fetch routine in every page that holds byte code |
| Dispatch | `JIN 1P` in page 1: the opcode **is** the address of its routine | the same, dispatch page of our own |
| Operands | none in the byte – each register pair has its own opcode (`ADD DIVD,WORK`) | the same: an entry point per combination, a few bytes each, then a jump into the shared primitive |
| Branch | second byte = target in the same page, CY = 1 jumps | the same |
| Subroutines | none | `CALL` / `RET` with a return stack of four entries in RAM (status characters of the FLG register), because CALC7-10E needs shared sequences (normalise, round) |
| End | `END`: back to the main loop | the same |

The native layer keeps what the 4004 must do in real time or digit by digit: the key scan and display multiplex, and the primitives – BCD add and subtract over a register, shift, clear, compare, copy, the exponent arithmetic in R13–R15. Everything above it becomes byte code: the sequence of `+ − × ÷ √ 1/x x²`, normalising and rounding, the stack (ENTER, X↔Y, R↓, LAST X, STO, RCL), the display formats FIX, SCI, STD, and number entry.

## Instruction set (draft)

The registers are those of CALC7-10E: stack X Y Z T, LAST X, work registers A B C D, memories M0–M3 (see the header of `asm/calc10e.asm`). The mnemonics continue our 141-PF language: the same grammar (`OP target,source`, a branch with its target in the page) and the same name wherever the operation is the same - `MOV`, `ADD`, `SUB`, `SHL`, `SHR`, `CLR`. New names only for what Busicom did not need.

| Group | Instructions | Notes |
|---|---|---|
| Move | `MOV r,s` `CLR r` `SWAP r,s` | as in our 141-PF names; only the combinations the program uses get an opcode |
| Mantissa | `ADD r,s` `SUB r,s` `SHL r` `SHR r` `TSTZ r` `CMP r,s` | CY reports carry, borrow or zero for the branches |
| Exponent | `WLD r` `WST r` `WADD r` `WSUB r` `WINC` `WDEC` | the working exponent W in R13–R15, as now |
| Number | `NORM r` `RND r` `SIGN r,s` | normalise, round to 13 or 10 digits (the switch), signs |
| Stack | `LIFT` `DROP` `SAVEL` | the stack lift and LAST X of the RPN rules |
| Display | `FMT` `FIXN` `SCIN` | the formatter stays one native routine at first; it is measured separately |
| Flow | `JC t` `JNC t` `JMP t` `CALL t` `RET` `END` `ERR` | branch targets lie in the same page |

The exact list comes out of the program: every opcode that the byte code of CALC7-10E needs, and none that it does not.

## Which interpreter? The target, written down

Byte code does not say which interpreter it needs. Busicom's does not either: the byte `51` is a shift of RESULT only because the routine for it starts at 151H in that ROM. In 1971 this binding was kept by hand - and every byte saved made it harder to keep (see [BUSICOM_141PF.md](BUSICOM_141PF.md), "Every byte by hand").

SOROBAN writes the binding into the source, and the assembler holds it to it:

```
        VM SOROBAN                     / the target: our interpreter in this source
        OP MOV A,X     = MOVAX         / mnemonic = native routine; opcode = low byte of its address
        OP ADD A,B     = ADDAB
        OP JNC @       = BR_JNC        / '@': a branch, the next byte is the target in the page
        ...
SQRT:   MOV A,X                        / byte code
        CALL NORM
        ...
```

The assembler takes each opcode from the address of its routine, checks that the routine lies in the dispatch page, refuses a mnemonic that has no routine, and reports a routine that no byte code uses. When a routine moves, its opcode moves with it. The 141-PF keeps its fixed target (`VM BUSICOM141`, short `VM 1` / `VM 4`), because its routines are where the ROM has them. Details: [VM141_ASM.md](VM141_ASM.md#targets-the-binding-made-explicit).

## How it is built and checked

- **A second firmware, not a replacement:** `asm/calc10e_s.asm` → **CALC7-10E/S**, on the same board manifest, keys and display. In the twin and on the touch board it appears next to CALC7-10E. Both must show exactly the same results.
- **The assembler learns SOROBAN:** our `VM` directive, which already writes Busicom's byte code in our mnemonics, gets an opcode table defined in the source itself, so SOROBAN is written and assembled like the 141-PF's pseudo code, with branches checked for the page.
- **The tests:** every key sequence of the CALC7-10E tests runs on both firmwares, and the displays must be identical, in both switch positions. The C++ board model and the touch board come with it as for CALC7-10E.
- **What is measured and published,** whatever it shows:
  - ROM bytes: native and byte code, before and after, ROM by ROM;
  - the size of the interpreter and of the primitives, and how many opcodes were needed;
  - the cost in time: machine cycles per key, measured by the load meter, shown as a cost of the method and not as a race;
  - what would fit into the freed ROM.

## Measured: the square root (step 2), and where the IP lives (step 3, stage 1)

CALC7-10E/S is CALC7-10E with one change: `FSQRT` is no longer 4004 code but SOROBAN byte code. Everything else is the same, so the two can be measured against each other. `tests/test_soroban.py` does it on every build:

- **The same result, bit for bit:** on 400 random operands - both switch positions, zero and negative numbers among them - the whole RAM, 16 registers and their status characters, is identical after the native root and after the SOROBAN root (except the two characters where the interpreter keeps its pseudo IP), and the result is exact (half up to 13 or 10 digits). Eleven key sequences with √ show the same display on both firmwares, in both switch positions.

**Where the pseudo IP lives decides a lot.** Busicom kept R0 R1 free for its IP from the start. CALC7-10E was planned without an interpreter, and all sixteen registers of the 4004 are taken. Step 2 put the IP into R8 R9, which the root needs only at its end - so the root's last step had to end the byte code itself. For the whole calculator that does not work: FIN keeps the rounding digit in R8 R9, and FSUB, FMUL and FDIV use them too. So stage 1 of step 3 moved the IP into RAM (FLG, characters 14 and 15, which nothing else uses). Both variants, measured on the same root:

| | native | SOROBAN, IP in R8 R9 (release 34 of P1V3) | SOROBAN, IP in RAM (now) |
|---|---|---|---|
| the root as byte code | - | 41 bytes | 44 bytes (the end is four general instructions now) |
| interpreter | - | 21 bytes | 62 bytes |
| routines | - | 27 in 189 bytes | 30 in 198 bytes |
| entry | - | 4 bytes | 4 bytes |
| **in all** | **171 bytes** | **255 bytes** | **308 bytes** |
| machine cycles | 100 % | 114 % | **132 %** |
| longest root | 0.65 s | - | **0.86 s** |
| stack depth | 3 | 3 | 3 |

- **The price of the RAM:** every fetch now reads the IP from RAM and writes it back - 18 percentage points of time and 41 bytes of interpreter. The root itself is still about a quarter of its native size.
- **The board has to wait longer.** The native root takes up to 0.65 s - exactly the pause the twin's board model allows after a function key, chosen so that "the longest calculation fits". The SOROBAN root takes up to 0.86 s. The test waits for the result; for step 4 (CALC7-10E/S in the twin and on the touch board) the pause must grow.
- **Two pages.** The 4004 dispatches (`JIN`) within the page of the dispatch and reads a byte (`FIN`) within the page of the fetch. So the routines live in ROM 7, where the native root was, and the fetch and the byte code in ROM 15; a conditional branch takes one step more to reach the other page.
### Stage 2: the division joins - and starts to share

`FDIV` is SOROBAN byte code now too: 34 bytes instead of 94 bytes of 4004 code. It reuses what the root brought (clear, shift, count, branch, the digit counter) and adds what the root did not need (`SUB A,B`, `ADD A,B`, the exponent arithmetic, the sign). Two things were tidied on the way: routines that differ only in the register share their tail, and long routines keep only a jump in the dispatch page while their body moved to ROM 6, where the native division was. The dispatch page has 44 opcodes and still room.

| | native | SOROBAN |
|---|---|---|
| root + division | 171 + 94 = 265 bytes | byte code 45 + 34 = **79 bytes** |
| what the byte code needs | - | interpreter 62, routines 193 + 84 (far bodies), entries 8 |
| whole firmware | 2503 bytes | **2670 bytes** (+167) |
| converting the division alone | - | **+30 bytes** (the root alone had cost +137) |
| machine cycles, root / division | 100 % / 100 % | 133 % / **147 %** |
| longest root / division | 0.65 s / - | 0.85 s / 0.55 s |

The trend is the one Busicom's numbers promise: each function in byte code costs less than the one before, because the routines are already there. The division is slower than the root in relative terms - its inner loop is a subtraction, one call per instruction, where the root's loop does a little more per instruction. Bit for bit the same as native in 300 random cases each (zero, negative numbers, division by zero) and 16 key sequences.

### Stage 3: the multiplication - and three grains

`FMUL` is byte code now as well. With the third function a design question could no longer wait: how much should one byte code instruction do? Busicom's instructions are coarse - "subtract as long as it goes" is one byte. Ours, so far, were fine: one subtraction, one count, one jump. So `asm/calc10e_s.asm` now holds three grains of the same three functions, chosen by one constant (`GRAIN`), and every build measures all three (conditional assembly, [VM141_ASM.md](VM141_ASM.md#targets-the-binding-made-explicit)):

- **0, fine** - one routine per elementary step: `SUB A,B`, `INC K`, `JMP`. The division's inner loop is `SUB A,B / JNC / INC K / JMP`.
- **1, medium** - one routine per inner loop, still general: `CSUB A,B` (how often B fits into A, A keeps the rest), `MACK C,A` (C = C + A × the counted digit), `CODD C,D` (the root's sum of odd numbers). The loop over the digits, the shifts and the bookkeeping stay byte code.
- **2, coarse** - one routine per result digit, Busicom's way: `QSTEP`, `DSTEP`, `MSTEP`. The byte code of a function shrinks to its frame and `STEP / DJN`.

The routines of the medium and coarse grain are the native loops of CALC7-10E, moved and not improved - otherwise the measurement would credit the method with what is only better 4004 code. All three grains give bit for bit the same RAM as native: 200 random cases per function and grain (both switch positions, zero, negative numbers, division by zero, multiplication by zero) and 21 key sequences, five of them new with multiplication.

| measured | native | fine | **medium** | coarse |
|---|---|---|---|---|
| whole firmware | 2503 bytes | 2661 | **2652** | 2650 |
| byte code root / division / multiplication | - | 45 / 34 / 26 | **36 / 27 / 22** | 30 / 25 / 20 |
| routines (dispatch page + ROM 6), opcodes | - | 216 + 111, 50 | **190 + 148, 43** | 166 + 180, 37 |
| interpreter | - | 61 | 61 | 61 |
| machine cycles, root | 100 % | 133 % | **107 %** | 103 % |
| machine cycles, division | 100 % | 147 % | **108 %** | 106 % |
| machine cycles, multiplication | 100 % | 170 % | **116 %** | 111 % |
| longest root (board pause 0.65 s) | 0.64 s | 0.86 s | **0.68 s** | 0.66 s |
| longest division / multiplication | 0.36 / 0.21 s | 0.53 / 0.35 s | **0.38 / 0.23 s** | 0.37 / 0.22 s |
| extra cycles per instruction executed | - | 29-38 | 26-29 | 32 |

What the numbers say:

- **Every instruction costs about 30 machine cycles,** whatever it does: fetch from the RAM IP, dispatch, return. That is the price of the method. A fine grain pays it for every subtraction, so the multiplication, with up to nine additions per digit, is hit hardest (170 %).
- **The bytes hardly differ (2650-2661).** What the fine grain saves in routines it spends in byte code, and the other way round. The fine grain is not even the smallest: the third function made it 9 bytes smaller than with two (its 26 bytes of byte code plus five small routines against 89 bytes native), and the coarse grain is 11 bytes smaller still.
- **Medium is nearly as fast as coarse:** 7-16 % over native against 3-11 %. Moving the inner loop into one routine gives most of the gain; moving the whole digit as well gives little more.

The default is now **medium** (`GRAIN = 1`); fine and coarse remain buildable and measured.

### Stage 4: addition and subtraction - straight code does not shrink

`FADD` and `FSUB` are byte code now (`FSUB` is one instruction, `NEG B`, before `FADD`). They are a different kind of function: the root, division and multiplication are loops around a few steps; the addition is mostly a straight sequence that runs once - compare the exponents, exchange, align, then add or subtract by sign. Two forms were built and measured, both with the medium grain; the switch is `ADDSEQ`:

- **spelled out** (`ADDSEQ = 1`): the alignment in six instructions - `EDIF A,B` (exponent difference), `SWAP A,B`, `NEGE`, `TFAR` (too far apart?), `SHL B`, `ALIGN B`;
- **one instruction** (`ADDSEQ = 0`, the default): `ALIGN A,B` does all of it; the byte code keeps the decisions - zero, too far apart, same or different sign, which magnitude is larger.

| measured | native | SOROBAN spelled out | **SOROBAN one instruction** |
|---|---|---|---|
| addition and subtraction | 217 bytes | byte code 38 + routines | **byte code 26 + routines** |
| whole firmware | 2503 | 2696 | **2689** (+37 for the addition) |
| machine cycles, addition / subtraction | 100 % | 132 % / 131 % | **122 % / 121 %** |
| longest addition | 0.05 s | 0.05 s | **0.05 s** |

All of it bit for bit the same RAM as native in 120 to 200 random cases per function and grain, with exponents close together (the alignment and its rounding), exact cancellation (A - A) and numbers that differ in the last digit; 30 key sequences, nine of them new with + and -. Both byte code tails are shared: `A + 0` ends at the root's `END`, `0 + B` at the root's `MOV A,B / END`.

What it shows:

- **For the first time a function costs bytes instead of saving them: +37.** A routine used once costs its jump in the dispatch page (2 bytes), its return to the interpreter (2) and its byte in the byte code (1) - about five bytes per instruction boundary, and straight code has nothing to share. Spelling the alignment out costs 7 bytes more and 10 percentage points of time.
- **The time does not matter here:** 0.05 s at most, native or not. Nobody at the keys can tell 121 % of an addition from 100 %.
- **Rule two of the survey:** byte code pays for decisions and for reuse, not for straight sequences. A straight stretch that runs once belongs in one instruction.

### Stage 5: the keys - a program that calls programs

The first keys are byte code now: `+ − × ÷`, `1/x`, `√`, `x²`, `X↔Y`, `R↓`, `LAST X`. A key is a different kind of program again: it decides (an entry to finish, an error to respect), moves registers and **calls a function - itself byte code**. Three things were needed for that, each written once:

- **Level 0.** The 4004 holds three return addresses. A function in byte code runs at level 1, its routines call FIN at level 2 and the primitives at level 3. So the key's byte code runs at level 0 - entered by a jump from the key table, ended by `SHOW` (the display, back to the main loop), never by a return.
- **`CALL`.** One instruction per function (`CALL FDIV`, `CALL FMUL`, `CALL FSQRT`, and `CALL OP` for the operation the key saved). It keeps the IP in RAM (FLG, characters 12 and 13), lets the function's byte code run, and continues behind the call. One level, because one is all a key needs.
- **Register operands.** `MOV X,Y` is two bytes: the opcode and a byte with the two register numbers. One routine serves every pair. The assembler learned the form: `OP MOV %,% = R_MOVE`, each `%` a register, a nibble each ([VM141_ASM.md](VM141_ASM.md#targets-the-binding-made-explicit)).

The byte code reads like the RPN rules it implements:

```
KOPB,   JENT KX             / the entry becomes X (on an error: show)
        MOV A,Y
        MOV B,X
        CALL OP             / + - X / as the key saved it
        JERR KX
        DROP                / Y = Z, Z = T
KUN,    JERR KX             / error: the stack stays as it was
        SETL                / LAST X = X, X = A, lift on
KX,     SHOW
```

The switch is `KEYS` (1: byte code; 0: native, as before). A new test runs every key from its entry to the display on 400 random stacks - with 1/0, the root of a negative number, the lift on and off - and compares the whole RAM with native: identical, except the four characters of the interpreter.

| measured | native | SOROBAN |
|---|---|---|
| the ten key paths | 202 bytes | byte code 65, entries 34, routines 118, dispatch 26, fetch 2 = **245** |
| whole firmware | 2689 (keys native) | **2732** (+43) |
| machine cycles of a key (with its function) | 100 % | 109-150 % |

- **The bytes went up again, +43, and the reason is new:** the infrastructure. `CALL` and its IP (23 bytes), the register operand (28), a jump in the dispatch page for each of 13 new instructions (26), an entry of four bytes for each key (28). The byte code itself is a third of the native code (65 against 202).
- **The time does not matter:** the slowest key, `X↔Y`, takes 150 % of a few milliseconds; with its function a key costs 9-29 % more.
- **The pages are full.** ROM 15 holds 239 of 256 bytes (the fetch and all byte code), the dispatch page 249. The 4004 reads byte code only from the page of its `FIN` and dispatches only within the page of its `JIN`. The next keys - entry, ENTER, CLX, STO, RCL, FIX, SCI, STD - need **a second byte code page with its own fetch**, as the 141-PF has one in page 1 and one in page 4. That is the next stage, and with it the infrastructure is paid: every further key costs its byte code and little else.

Since stage 5, the grain study is frozen where it was measured: fine and coarse build with the keys native (`KEYS = 0`); only the medium grain goes further.

### Stage 6: the small keys - measured, and left native

`ENTER`, `CLX` and `STD` were written in byte code too (`KEYS = 2`): `JENT KX / PUSH / LIFT 0 / SHOW` is ENTER. They are bit for bit the same as native (the key test and every key sequence run on this build as well) - and they double: 38 bytes native, 94 bytes with their new instructions (`PUSH`, `CLR %`, `LIFT 0`, `ENT 0`, `ENT`, `MODE STD`), the dispatch page relieved for them, the entries and the byte code. Firmware 2791 against 2735. A small key is a handful of 4004 instructions; in byte code each of them needs a routine of its own, used once. `STD` takes 465 % of its native time - still under a millisecond.

So `KEYS = 1` stays the default. The same holds, by the same rule, for what is left native: number entry (digit, point, EEX, CHS and the conversion ENTCV) works nibble by nibble on the entry register, the display formatter FMT decides on register values in R9-R15 and calls ten helpers two to six times each, the prefix keys STO, RCL, FIX, SCI dispatch on a nibble. All of it is either straight code or decisions on 4004 registers - stage 4 and this stage measured what byte code does with that.

## The balance of step 3

**What is byte code** (CALC7-10E/S, medium grain, `KEYS = 1`): the five arithmetic functions (root, division, multiplication, addition, subtraction) and seven keys (+ − × ÷, 1/x, √, x², X↔Y, R↓, LAST X). **What stays native, and why:** the key scan and display multiplex (real time), the primitives (they are the machine underneath), FIN and rounding (called by everything, a primitive in all but name), number entry, the display formatter and the small keys (straight code and decisions on 4004 registers: rules two and four, stages 4 and 6).

| | native | SOROBAN |
|---|---|---|
| the parts in byte code | 773 bytes of 4004 code | **176 bytes of byte code** (4.4 : 1) |
| what the byte code needs | - | interpreter 63, routines, their jumps and the entries 766 |
| whole firmware | **2503 bytes** | **2735 bytes (+232, +9 %)** |
| time of a function | 100 % | 107-122 % |
| time of a key, with its function | 100 % | 109-151 % (milliseconds) |
| longest calculation (√) | 0.64 s | 0.68 s |
| exact | - | bit for bit the same RAM, every build |

**The estimate before the work was wrong, and the measurement says where.** We expected 600 to 1000 bytes freed. The byte code itself behaves as expected - 4.4 : 1, better than the 3 : 1 to 4 : 1 we assumed from Busicom. What we underestimated is the layer underneath: about ten bytes per instruction for its routine, its jump in the dispatch page and its return to the fetch - and 44 of our 67 instructions are used only once.

**Busicom's code has the same reuse - and a denser layer.** Counted in its pseudo code (`asm/busicom141pf_pseudo.lst`): 208 instructions, 99 different opcodes, 48 of them used once - 2.1 uses per opcode. Ours: 135 instructions, 67 opcodes, 44 used once - 2.0. The difference is not in the byte code. The 141-PF enters its 99 opcodes in one page of 256 bytes - mostly a few bytes each that select a register and run into a shared body - while each of ours costs about four bytes of entry and return on top of its work. And the 141-PF keeps no layer like our FIN native beside its byte code: its byte code is the calculator.

**The four rules, measured:**

1. What runs per attempt belongs in machine code, what runs per digit in byte code (stages 2 and 3, the grain).
2. Byte code pays for decisions and for reuse, not for straight sequences (stage 4, the addition).
3. Infrastructure is paid once and earned back by every user still to come (stage 5, the keys).
4. An instruction pays only when it is used often or enters cheaply; a small piece of straight code doubles in byte code (stage 6, the small keys).

**What it means for the next steps.** For CALC7-10E - small, already compact, written for the 4004 from the start - SOROBAN costs 9 % of ROM and gives readability: the RPN rules and the algorithms can be read in the byte code. It does not free ROM. Where it should pay is where many functions reuse the same few instructions: the functions of the HP-35 class (pseudo-division and pseudo-multiplication for logarithms, exponentials and trigonometry) are loops of shift, add, subtract and compare over registers - rules one and two at their best. That was planned as step 5. Step 5, the HP-35 class, came as CALC7-10SC ([CALC7_10SC.md](CALC7_10SC.md)): ln, eˣ, log, 10ˣ, yˣ, ˣ√y and π in 4004 code on CALC7-10E/S+. A byte-code variant was not built, so whether byte code pays there stays unmeasured; trigonometry goes to the 4040 successor. For the 4040 (sister project MCS40-Twin) the lesson is the entry layer: with more registers and a deeper stack, entries can be denser and the IP can live in a register pair again.

## Step 4: on the boards

CALC7-10E/S is not a board of its own but a second ROM for the board of CALC7-10E - the same chips, keys, display and switch. So it is chosen where the board is:

- **The twin** (`/b/calc10e`): the button **FIRMWARE** in the keypad, below the rounding switch, switches between CALC7-10E and CALC7-10E/S. Like a power-on with the other ROM; the switch stays. The code view, the execution log and the load meter follow the firmware; the assembler page shows `calc10e_s` with the SOROBAN directives highlighted.
- **The touch board:** the same button in both keypads, *FIRMWARE 10E* or *10E/S*; the info line says `CALC7-10E/S`, the console logs the change.
- **The C++ board model** (`calc_host --fw calc10e_s`): `tests/test_twins.py` runs 30 key sequences on Python and C++ - display, registers, RAM, cycles and load identical.
- **The pause after a function key** is 0.86 s for CALC7-10E/S (0.65 s for CALC7-10E): the scripted typing of the twin and the boards waits until the root - up to 0.68 s in byte code - is done. At the keys nobody notices; the display goes dark a few hundredths of a second longer, as on any calculator that computes.

## Survey: how much should one instruction do?

Three grains of the same three functions, all exact, all measured on every build. The question is not which is right but what each costs, and for whom.

**For the person at the keys - usability.** The board model waits 0.65 s after a function key, chosen so that the longest native calculation fits. The fine grain needs 0.86 s for the longest root: the display comes a third later, and the board must wait longer. Medium (0.68 s) and coarse (0.66 s) are within a few hundredths of native - nobody at the keys would tell them from it, but the pause still has to grow a little for step 4. On the speed a 4004 user sees, the fine grain loses clearly.

**For the person reading the code - purism.** The fine grain is the purest: a small, regular instruction set, every algorithm visible in the byte code, the 4004 reduced to primitives. That is the textbook form of an interpreter, and it is pleasant to read. The coarse grain is the opposite: `QSTEP / DJN SQ3` says almost nothing; the root is hidden in 4004 code again, and the byte code is little more than a call list. It is fast and small, but of the idea - the calculator as a program for a machine of its own - not much is left. Every new function needs new 4004 routines.

**The medium grain keeps both:** the algorithm stays readable in the byte code (shift in, count how often it fits, the counted digit enters the result, shift out), and what runs thousands of times per key - the subtraction or addition repeated for one digit - runs as 4004 code. Its routines are general: `CSUB` is "how often does B fit into A", `MACK` is "add A this many times"; the next functions can use them. Only `CODD` belongs to the root alone.

**The rule that comes out of it** is the one Busicom's code follows, now with numbers: **what runs per attempt belongs in machine code, what runs per digit belongs in byte code.** An instruction must do enough work to pay its fetch of about 30 cycles. In Busicom's 141-PF most instructions work on a whole register of 16 digits - far more than 30 cycles - and that is why its interpreter costs it so little.

**Straight code is a second case (stage 4).** The addition runs once per key, mostly without loops. There the grain hardly touches the time a user sees (0.05 s), but it decides the bytes: every instruction boundary costs about five bytes. So the second rule: **byte code pays for decisions and for reuse; a straight stretch that runs once belongs in one instruction.** The decisions - zero, too far apart, which sign, which magnitude is larger - stay visible in the byte code; the sequence between two decisions does not need to be.

**A program that calls programs is a third case (stage 5).** The keys decide, move and call. Their byte code is a third of native, but calling, register operands and the entries cost as much again - once. Rule three: **infrastructure is paid once and earned back by every user; measure it separately, and judge it by the users still to come.**

**What the survey does not settle.** The bytes will decide later: with all five arithmetic functions and seven keys the medium grain costs 229 bytes more than native (2732 against 2503). The method pays off only when the byte code of many functions shares the routines - the sequencing of the keys, the stack, the display formats, where most of CALC7-10E's code is. The next stages measure exactly that. One more saving is open and deliberately not taken: the 4004 primitives leave their RAM pointers unchanged after a full register, so the loops need not set them again - true for native code as much as for SOROBAN, and therefore no argument for either.

- **For the 4040** this is the number to beat: with 24 registers the IP can live in a register pair again, and its seven-level stack gives the byte code real subroutines.

## Estimate before the work

From the 2503 bytes of CALC7-10E, counted by area:

- native and staying native: scan, multiplex and the primitives, about 480 bytes;
- sequencing that becomes byte code: about 2000 bytes, of which roughly a quarter are inner digit loops that move into new primitives;
- the rest, about 1500 bytes of native sequencing, should give **400–500 bytes of byte code** at the 3:1 to 4:1 that Busicom reached;
- added: the interpreter (about 40 bytes) and generalised primitives with their entry points (500–650 bytes).

**Expected: 1.5–1.9 KB instead of 2.5 KB – 600 to 1000 bytes freed, two to four ROMs.** The time per key should grow by 10–30 %, because the digit loops stay native. This is an estimate; the measurement replaces it.

## Steps

1. **Done:** the assembler: targets - `VM BUSICOM141` as now, `VM SOROBAN` with its opcodes bound to routines in the source (`OP`), checked; tests.
2. **Done:** the interpreter and the first primitives; the square root in SOROBAN as the first function – it has loops, compares and normalising – measured on its own.
3. **Done:** CALC7-10E/S - the IP in RAM, the root, the division, the multiplication, the grain (medium), addition and subtraction, seven keys (`CALL`, register operands), the small keys measured and left native; tests against CALC7-10E on every build; [the balance](#the-balance-of-step-3). A second byte code page is not needed for what pays: the 4004 code that is left native stays native by rules two and four.
4. **Done:** CALC7-10E/S in the twin, the C++ board model and on the touch board, as the second ROM of the CALC7-10E board ([step 4](#step-4-on-the-boards)).
5. **Under way as SOROBAN+** ([SOROBAN_PLUS.md](SOROBAN_PLUS.md)): the lesson of the balance - an interpreter has to be planned in, not retrofitted - applied to CALC7-10E itself: CALC7-10E/S+, written as byte code from the first byte, with the IP in R0 R1 and families of entries. Then CALC7, CALC8S, CALC8 and the functions of the HP-35 class.

## Credits

Busicom's pseudo code of the 141-PF and its documentation by Lajos Kintli, Barry Silverman, Brian Silverman and Tim McNerney (2009, 4004.com); The Chip Letter, "Bytecode and the Busicom" (2022); Intel, *MCS-4 Micro Computer Set Users Manual*, February 1973, Example 8 and the program library (https://archive.org/details/bitsavers_intelMCS4M_18342130). SOROBAN copies no code and no text from either – it takes the method.

Busicom is a name of Busicom Corp.; Intel and 4004 are trademarks of Intel Corp.; HP-35 is a product of HP Inc. Not affiliated.

(C) 2026 Thomas Walloschke, secon trust consult
