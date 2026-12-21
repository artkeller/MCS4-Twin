# SOROBAN+ – the interpreter built in from the start

MCS4-Twin · P1V3R67 · Magic `MCS4TWIN-P1V3R67-20261220` · (C) 2026 Thomas Walloschke, secon trust consult

**Status: all four phases done - CALC7-10E/S+ (`asm/calc10e_sp.asm`) is a whole calculator, key for key the same as CALC7-10E, at native speed and 4.8 % larger ([the balance](#the-balance-of-soroban)). And it does what CALC7-10E cannot: it keeps a key typed during a calculation and shows the old number meanwhile - the property the 141-PF was built on ([below](#what-the-method-can-do-that-the-calculator-did-not-ask-for)).** The goal is CALC7-10E/S+: the calculator CALC7-10E written as a SOROBAN program from the first byte, smaller than the native firmware and nearly as fast.

Read together with [SOROBAN.md](SOROBAN.md), this is a small architecture workshop from a time when every byte and every cycle had a price: how an interpreter is fitted into 4 KB of ROM and a processor without interrupts, what it costs, what it gives, and against which baseline. If economy of resources matters again one day, it helps to know how this works.

## Why

[SOROBAN.md](SOROBAN.md) ends with a balance: CALC7-10E/S, the native calculator with parts moved into byte code, is 9 % larger than CALC7-10E. Its byte code is 4.4 times smaller than the 4004 code it replaces and is reused as often as Busicom's (2.0 against 2.1 uses per opcode). The cost lies in the layer underneath: about ten bytes per instruction for its routine, its jump and its return, an interpreter of 63 bytes with the IP in RAM, and about 30 machine cycles per instruction executed. That layer was expensive because it was retrofitted into a calculator whose registers, subroutine levels and routines were all planned for 4004 code. Busicom planned the 141-PF around its interpreter.

SOROBAN+ asks the question the other way round: what does the same calculator cost if the interpreter comes first?

## The architecture

| | CALC7-10E/S (retrofitted) | SOROBAN+ (planned in) |
|---|---|---|
| Pseudo IP | RAM (FLG, characters 14 and 15), every fetch reads and writes it | **R0 R1**, as in the 141-PF. The fetch is `FIN 1P`, `ISZ`, `JUN` |
| RAM pointers of the primitives | 0P, 1P, 2P | **1P and 2P**; subtraction in place, so two pointers suffice |
| Opcode → routine | one routine per instruction and register, about 10 bytes each with its jump and return | **families:** the register is the opcode's low nibble. A family enters at its label, runs over one `NOP` per register into its body, and the body reads the register from R3 - the opcode is still in R2 R3 after `JIN` |
| Two registers | `MOV %,%` with an operand byte, or one routine per pair | one register in the opcode, the other implicit (A), as an accumulator machine does |
| Branches | one step more to reach the fetch page, the target read through the RAM IP | `FIN 0P`: the target byte **is** the new IP |
| Subroutine levels | functions 1, FIN 2, primitives 3 - the keys had to run at level 0 | byte code and its routines 1, primitives 2, **one level spare** |

The assembler learned the families: `OP SUB # = FSUB` binds the family at its label; `SUB B` assembles to the row of the label with B's number in the low nibble, and the assembler refuses a register for which the family has no entry ([VM141_ASM.md](VM141_ASM.md#targets-the-binding-made-explicit)).

## Phase 1: the skeleton, measured

`asm/sbplus_bench.asm` holds the interpreter, the primitives in their new form, six families and seven single instructions - and the division core of CALC7-10E (fifteen quotient digits, restoring) three times: as 4004 code, as fine byte code (one instruction per step) and as medium byte code (one instruction per inner loop). All three use the same primitives, so the difference is the method. `tests/test_sbplus.py` runs them on 120 random operands: the quotient and the rest are identical in all three and equal to Python's integer division.

| measured | CALC7-10E/S | SOROBAN+ phase 1 |
|---|---|---|
| interpreter | 63 bytes | **14 bytes** |
| cycles each byte code instruction adds | 26-38 | **12-13** |
| dispatch layer per opcode, bodies included | about 10 bytes | **3.9 bytes** (28 opcodes in 108 bytes) |
| division, fine grain | 147 % of native (the whole FDIV) | **119 %** (the core) |
| division, medium grain | 108 % (the whole FDIV) | **104 %** (the core) |
| subroutine levels used | 3 of 3 | 2 of 3 |

The two division rows measure different scopes - the whole function there, its core here - so they show the direction, not the exact gain. The first three rows are the method itself and compare directly: **the fetch costs less than half, the interpreter less than a quarter, an opcode less than half.** These are the two levers the balance of step 3 named, and both move as expected.

## Phase 2: the arithmetic of CALC7-10E, measured

`asm/calc10e_sp.asm` holds the whole arithmetic layer of CALC7-10E in the new form: the primitives on 1P and 2P (subtraction in place, a compare without store), FIN with its rounding and the switch, and the five functions - root, division, multiplication, addition, subtraction - as SOROBAN+ byte code in the medium grain, with families (`TSTZ #`, `CLR #`, `SHL #`, `SHLK #`, `SHLD #`, `FIN #`, `LDA #`). The RAM layout of the numbers is that of CALC7-10E, so the results can be compared byte for byte. `tests/test_sbplus.py` runs both on 600 random cases - every function, both switch positions, zero, negative numbers, division by zero, exponents close together for the addition: **the result register and the error flag are identical to CALC7-10E in every case.**

| measured | CALC7-10E (native) | CALC7-10E/S (retrofitted) | **CALC7-10E/S+ (planned in)** |
|---|---|---|---|
| the arithmetic layer | 932 bytes | about 1120 bytes (+186) | **1051 bytes (+119)** |
| interpreter | - | 63 bytes | 14 bytes |
| dispatch page | - | 249 bytes, 67 opcodes | 208 bytes, 46 opcodes |
| byte code of the five functions | - | 111 bytes | 109 bytes |
| machine cycles: root / division / multiplication / addition | 100 % | 107 / 108 / 116 / 122 % | **98 / 93 / 106 / 107 %** |
| subroutine levels | 3 | 3 | 3 |

- **The time is at native level.** Under 100 % for the root and the division, because the subtraction in place saves one pointer step per digit and the root's last comparison no longer stores anything. That is the primitives, not the method: a native CALC7-10E with the same primitives would gain the same. The method itself costs about 12 cycles per instruction (phase 1).
- **The bytes are better, but still more than native: +119 instead of +186.** The byte code is the same size as before; what shrank is the layer under it (interpreter 49 bytes less, opcodes denser). What remains is the addition: it is straight code, and its routines (`ALIGN A,B`, `SUBS C,B`, `SUB C,B,A`, `TSGN`) are the native code moved behind opcodes - rule two of the balance, again.
- **So the arithmetic alone will not make the calculator smaller.** It never could: its functions are few and do not share much. The bytes have to be won where the calculator repeats itself - the keys, the stack, number entry and the display formats. That is phase 3.

## Phase 3, step 1: the whole calculator runs

`asm/calc10e_sp.asm` is now the whole calculator: the 4004 code of CALC7-10E - scan, keys, number entry, stack, display formats - on the SOROBAN+ architecture, with the arithmetic of phase 2 as byte code. Porting it was small: 46 places in the 4004 code call a primitive (25 `COPY`, 13 `CLR`, 2 `ISZR`, `FIN`, `INCK`, `SHR`, the exponent steps), and each passed its registers in 1P and 2P instead of 0P and 1P; `RNDK` of the display formatter and `MEMR` of STO/RCL moved to the new pointers too. The rule is simple and checked by the tests: **R0 R1 belong to the IP in all code the byte code can reach**; the main loop and the scan, which run only between keys, may still use them.

`tests/test_sbplus.py` types 44 key sequences on both firmwares - every key, both switch positions, STO/RCL, FIX/SCI/STD, errors, overflow, 16 random sequences - and compares the display, X Y Z T, LAST X, the four memories and the error flag: **identical in every case.** The firmware is 2622 bytes against 2503 native (+119) - exactly the arithmetic of phase 2, because everything else is still the same 4004 code. Phase 3 now turns that code into byte code where it repeats itself.

## Phase 3, step 2: the keys as byte code - measured, and left native

The keys `+ − × ÷`, `1/x`, `√`, `x²`, `X↔Y`, `R↓`, `LAST X`, `ENTER`, `CLX` and `STD` were written in SOROBAN+ (`KEYS = 1`). With the IP in R0 R1 the expensive parts of CALC7-10E/S became cheap: a key's byte code calls a function that is byte code too with `CALL` (the IP waits in FLG 14 and 15, `END` returns), and `MOV X,Y` reads its operand byte with `FIN` straight from the IP - five bytes of helper instead of 28. The helpers the byte code reaches (`ENTCV`, `ERRQ`, `LIFTQ`, `SETL`) were moved off R0 R1. Every key sequence is the same as CALC7-10E on this build too.

| | keys in 4004 code (`KEYS = 0`) | keys in byte code (`KEYS = 1`) |
|---|---|---|
| firmware | **2622 bytes** | 2710 bytes |
| the ten keys | about 230 bytes of 4004 code | 82 bytes of byte code, 40 of entries, 38 of dispatch jumps, about 160 of routines |

**The byte code is again a third of the 4004 code it replaces - and the keys still cost 88 bytes more.** Each key needs an entry (4 bytes), and most of the 19 new instructions are used once or twice: `ONE A`, `CLR X`, `ENT 0`, `MODE STD` each carry a routine, a jump and a return for one use. So `KEYS = 0` is the default; `KEYS = 1` stays buildable and tested.

## The balance of SOROBAN+

| | CALC7-10E (4004) | CALC7-10E/S (retrofitted) | **CALC7-10E/S+ (planned in)** |
|---|---|---|---|
| firmware | **2503 bytes** | 2735 bytes (+9.3 %) | **2622 bytes (+4.8 %)** |
| arithmetic as byte code | - | yes | yes |
| keys as byte code | - | seven (2735) | none (2622) or ten (2710) |
| interpreter | - | 63 bytes, IP in RAM | 14 bytes, IP in R0 R1 |
| cycles per byte code instruction | - | 26-38 | 12-13 |
| time of a function | 100 % | 107-122 % | 93-107 % |
| exact | - | bit for bit the same RAM | the same results, display and stack |

**Planning the interpreter in did what it promised:** it halved the overhead in bytes and brought the time to native level. **It did not make the calculator smaller.** The CEO answer is: fast - yes; small - no, not this calculator.

**Why not - the fifth rule.** CALC7-10E is no plain 4004 code: it is built on shared subroutines already. A copy is `FIM, FIM, JMS COPY` - six bytes; in byte code it is `MOV` - two bytes. That saves four bytes per use, but the instruction itself costs about 19 bytes (its routine, its operand helper, its jump). It pays after five uses; `MOV` is used 15 times and pays. Most other instructions are used once or twice, against 4004 code that calls a subroutine in two to four bytes. **Byte code competes not with machine code but with the machine code's own subroutine calls - and those are short.** Against code that is built on shared subroutines, an interpreter wins only where its instructions are reused many times.

**And Busicom?** Our byte code is reused as often as theirs (2.0 against 2.1 uses per opcode) and compresses as well (a third or less). What we cannot know is the native 141-PF that Busicom did not write - how much of it would have been shared subroutines. Our baseline is a strong one: CALC7-10E was written for the 4004 with subroutines from the start. The measurement says what the method costs against such a baseline; it does not say Busicom was wrong. For them, with 1 KB of ROM and a calculator whose few instructions ran on whole registers, it was the way to fit.

**Where it should pay:** many functions on few instructions, each used many times - the HP-35 class (logarithm, exponential, trigonometry as loops of shift, add, subtract, compare). That was step 5 of [SOROBAN.md](SOROBAN.md); it came as CALC7-10SC, in 4004 code on this firmware ([CALC7_10SC.md](CALC7_10SC.md)), so the byte-code measurement was not made.

## What the method can do that the calculator did not ask for

The 141-PF runs its pseudo code under a printer and a keyboard. Its main loop (`ENGINE`, 04BH in our disassembly) executes one pseudo instruction per pass and scans the keys between two of them, in step with the sector pulse of the printer drum ([FINDINGS.md, story 7](FINDINGS.md)). The 4004 has no interrupt; the interpreter is the scheduler. Every boundary between two pseudo instructions is a point where the arithmetic can be put aside for a moment - the calculation is cut into pieces small enough to share the machine. Our calculators never asked for that: CALC7-10E computes, and while it does, its display is dark and a key pressed meanwhile is lost. The balance above measured the method on a task that does not use its strongest property.

So CALC7-10E/S+ got the property (`TICK = 1`, the default now). Between two byte code instructions - and in each turn of the long inner loops - the fetch calls `TICKS`, and every second call does a step: one of the fourteen positions of the display is lit from the display buffer, and at the eight key columns the rows are read. A key pressed during a calculation is kept and taken by the main loop as soon as the calculation is over; the key that started the calculation is not taken twice. What it needs is small because the byte code defines the moment: **between two instructions almost nothing is alive** - the IP in R0 R1, the carry, R7 and the registers R8-R15, which `TICKS` does not touch. It has R2-R6 to itself and saves nothing but the IP and the carry.

| measured | CALC7-10E | CALC7-10E/S+ `TICK = 0` | **CALC7-10E/S+ `TICK = 1`** |
|---|---|---|---|
| a key typed during a root | lost | lost | **kept, taken after the root** |
| the display during a root | dark | dark | **the old number, partly lit** |
| firmware | 2503 bytes | 2622 | 2847 (+225 for `TICKS`) |
| machine cycles: root / division / multiplication / addition | 100 % | 98 / 93 / 106 / 107 % | 123 / 128 / 169 / 162 % |

- **The price is time:** about 90 cycles per step. A step at every instruction cost 139-210 %; a step at every second one (a toggle in FLG 14 that leaves the carry alone) costs 123-169 % and still catches a key held for 43 ms. A root takes up to about 0.8 s instead of 0.64 s. The display stays lit in the parts of the calculation that step often and goes dim where a primitive runs long without a boundary - our instructions are small, the 141-PF's work on whole registers and step about as often as its printer needs.
- **The same in 4004 code** would need a call in every inner loop of every function and of FIN - and at each of those places every register is in use, so each call would have to save and restore them. The byte code offers one place, and at that place the registers are free. That is the property the 141-PF was built on, and it explains why its numbers cannot be read as ours: Busicom did not buy a smaller program with its interpreter alone, but a program that computes, prints and listens to its keys at the same time on a processor without interrupts.
- **On the boards:** the FIRMWARE button of the CALC7-10E board in the twin and on the touch board now steps through three ROMs - CALC7-10E, CALC7-10E/S, CALC7-10E/S+. On /S+ the touch board passes a key on while the calculator computes, as soon as the firmware waits for one, so the kept key can be tried with a finger: a root, and a digit typed while it runs. Python and C++ give the same results for /S+ (`tests/test_twins.py`).

**Where `TICKS` stands - measured.** During a square root of 2 on /S+ (default build), from the first to the last call: 47 568 machine cycles, 180 calls, 90 steps; 9 926 cycles = **20.9 %** of the time are spent in `TICKS`, about 99 cycles per step and 11 per call that only flips the toggle. A step comes about every 530 cycles, so one pass over the fourteen positions takes about 80 ms - the "number game" on the touch board while it computes is that pass, visible. Counted against the listing, what is left to gain inside a step is small: a branch that the common path takes for nothing (2 cycles), two `CLC` after which the carry is already clear (2 cycles), perhaps the position counter (a few more) - **under 10 cycles, about 2 % of a root.** The big items are fixed by the hardware and the RAM layout: three port writes for the 4003 chain and three for the segments, the `FIN` of the segment table, which needs R0 R1 and so moves the IP aside, and the carry, which has no free register and goes to RAM. A larger step would need the segment patterns in RAM (there is no free register in the 4002s) or a processor that breaks into the code by itself - the 4040 has an interrupt line. So `TICKS` stays as it is; the question goes to MCS40-Twin, where an interrupt can do the scheduling the interpreter does here.

## The plan

1. **Done:** the architecture, the families in the assembler, the skeleton, measured.
2. **Done:** the primitives and the arithmetic, measured against CALC7-10E (above).
3. **Done - the calculator:** step 1, it runs, the same as CALC7-10E; step 2, the keys as byte code, measured and left native (`KEYS = 0`). Not needed in the end: the open question of byte code in more than one page - each page its own fetch of seven bytes, and either branches kept in their page or the routines returning by `BBL` to the fetch that called them (one cycle more, one byte less per routine, any number of pages). Then keys, number entry, the display formats, the stack - as byte code where the measured rules say it pays. With an entry of about four bytes an instruction pays after about two uses, not four.
4. **Done - the balance** ([above](#the-balance-of-soroban)): CALC7-10E/S+ against CALC7-10E and CALC7-10E/S - bytes, cycles, the same displays for every key sequence and the same numbers in X Y Z T. The RAM can no longer be bit for bit the same: the layout is a different one.

**The expectation, and what came:** before phase 1 we expected 2200 to 2400 bytes, after phase 2 2300 to 2600. It is 2622 - at the edge of the revised range, and not below the native 2503. The time came as expected: native level.

## Credits

The method is Busicom's of 1971 - the IP in R0 R1, the opcode as the address of its routine, families of entries that select a register and run into a shared body - as documented by Lajos Kintli, Barry Silverman, Brian Silverman and Tim McNerney (2009, 4004.com) and described in The Chip Letter, "Bytecode and the Busicom" (2022). SOROBAN+ copies no code from it.
