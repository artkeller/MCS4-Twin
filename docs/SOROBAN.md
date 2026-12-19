# SOROBAN – a calculator language for the 4004, after Busicom's method

MCS4-Twin · P1V3R34 · Magic `MCS4TWIN-P1V3R34-20261219` · (C) 2026 Thomas Walloschke, secon trust consult

**Status: steps 1 and 2 of 5 built.** The assembler knows the target `VM SOROBAN` and takes its opcode table from `OP` lines in the source ([VM141_ASM.md](VM141_ASM.md#targets-the-binding-made-explicit)). `asm/calc10e_s.asm`, CALC7-10E/S, computes its square root in SOROBAN byte code; the first numbers are measured (below). The whole calculator in byte code is step 3.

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

## Measured: the square root (step 2)

CALC7-10E/S is CALC7-10E with one change: `FSQRT` is no longer 4004 code but 41 bytes of SOROBAN, interpreted from ROM 15. Everything else is the same, so the two can be measured against each other. `tests/test_soroban.py` does it on every build:

- **The same result, bit for bit:** on 400 random operands - both switch positions, zero and negative numbers among them - the whole RAM, 16 registers and their status characters, is identical after the native root and after the SOROBAN root, and the result is exact (half up to 13 or 10 digits). Eleven key sequences with √ show the same display on both firmwares, in both switch positions.
- **Bytes:**

| | bytes |
|---|---|
| native `FSQRT` in CALC7-10E | 171 |
| SOROBAN: entry in ROM 7 | 4 |
| the interpreter (fetch, advance, dispatch, taken and skipped branch) | 21 |
| 27 routines, one per opcode | 189 |
| the square root as byte code | **41** |
| **SOROBAN in all** | **255** |

  The square root itself shrinks from 171 bytes to 41, about 4 : 1 - Busicom's ratio. Alone it costs 84 bytes more, because its 27 routines serve only this one function so far. The method pays only when the routines are shared, which is what step 3 measures.
- **Time:** 14 % more machine cycles for the root - fetch and dispatch around every step, while the digit loops stay native.
- **Stack:** the interpreter runs at the level of the call (only `JUN` between its parts); the root still needs no more than the 4004's three levels.
- **A register finding:** the pseudo IP lives in 4P (R8 R9), which the root needs only at its very end, for the rounding digit. So the last step, rounding by the remainder, cannot return to the interpreter: it ends the byte code itself (`RNDQ B`). Busicom kept R0 R1 free for the IP from the start; we fit an interpreter into a register file that was planned without one. For the whole calculator the IP will move to RAM or the register plan will change - another measurement for step 3.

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
3. All of CALC7-10E/S; tests against CALC7-10E; the numbers above, measured.
4. The C++ board model, the touch board, the twin page.
5. Then the same method for CALC7, CALC8S and CALC8, and the decision on the HP-35 class functions in the freed ROM.

## Credits

Busicom's pseudo code of the 141-PF and its documentation by Lajos Kintli, Barry Silverman, Brian Silverman and Tim McNerney (2009, 4004.com); The Chip Letter, "Bytecode and the Busicom" (2022); Intel, *MCS-4 Micro Computer Set Users Manual*, February 1973, Example 8 and the program library (https://archive.org/details/bitsavers_intelMCS4M_18342130). SOROBAN copies no code and no text from either – it takes the method.

Busicom is a name of Busicom Corp.; Intel and 4004 are trademarks of Intel Corp.; HP-35 is a product of HP Inc. Not affiliated.

(C) 2026 Thomas Walloschke, secon trust consult
