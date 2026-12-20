<!-- MCS4-Twin P1V3R54 · MCS4TWIN-P1V3R54-20261220 · (C) 2026 Thomas Walloschke, secon trust consult -->
# Findings - short stories from the deep end

This project started as a twin of the Intel 4004. The deeper we went, the more we found under the surface. Here are the finds, each told as a short story, each marked by what stands behind it:

- **measured** - the twin and the tests show it, you can repeat it;
- **derived** - follows from the ROM or from measurements, but nobody has seen it on real hardware;
- **open** - we don't know yet. Help is welcome.

What others found first is credited to them. What is ours is marked as ours.

---

## 1. The calculator inside the calculator

You switch on a Busicom 141-PF of 1971 and expect a program for the 4004. You get one - but most of the arithmetic is not written for the 4004 at all. Busicom wrote it for a machine of their own, a small virtual calculator, and wrote a 4004 program that plays that machine. Each byte of the inner program is the address of the routine that carries it out.

That the 141-PF contains such an interpreter is not our discovery. It is documented in the 2009 annotated listing by Kintli, Silverman, Silverman and McNerney (4004.com), and The Chip Letter (2022) told the story to a wide audience, crediting Masatoshi Shima with the one-byte form. What we add is the proof that follows.

**Status:** known since 2009. · **See:** [BUSICOM_141PF_VM.md](BUSICOM_141PF_VM.md)

## 2. 251 bytes for a desk calculator, 31 for the square root

We counted. The whole desk calculator - addition, subtraction, multiplication, division, memory, rounding, the printer's sub totals - is 251 bytes of pseudo code. The square root, an option Busicom put in a ROM of its own, is 31 more. 282 bytes in all.

The 4004 does the work underneath. The method on top is so compact that it reads like the genome of a calculator, which is why the landing page draws it as a strand.

**Status:** measured (the assembler counts it, `tests/test_disasm.py` checks it). · **See:** [VM141_ASM.md](VM141_ASM.md)

## 3. Two machines, one state

Can you prove that the inner machine really is a machine of its own? We built it as one: a VM that knows nothing about the 4004, only the pseudo code and the RAM. Then we ran it next to the real 4004 program and compared the full state - seven registers of digits, their status, and the few 4004 registers the VM depends on - every time the 4004 fetched the next pseudo instruction.

They agree. 9,100 times in Python over 30 key sequences, 18 runs in C++, 4,355 times in the browser over 14 cases. You can watch it step by step in the browser and tick off each fetch yourself.

This is the part that is new, and the method carries over to any ROM with an interpreter inside: find the fetch point, define the state, compare.

**Status:** measured. · **See:** [demo.html](../web/demo.html), `tests/test_141pf.py`, `tests/test_demo141.py`

## 4. Our own names for Busicom's opcodes

The ROM gives the inner instructions no names. We gave them names derived from what each routine does - `SUB DIVD,WORK`, `SHL RESULT`, `SHR RESULT,M14` - and wrote an assembler that turns those names back into Busicom's bytes. The source assembles to the original 1280 bytes, bit for bit.

The 2009 listing names the opcodes differently. Ours are independent; nothing of theirs is copied. No syntax highlighter in the world knows our mnemonics - so the twin marks them as ours.

**Status:** measured (round trip in the tests). · **See:** [VM141_ASM.md](VM141_ASM.md), `asm/busicom141pf.asm`

## 5. Two calculators in one program

Take √2, then press M+. The memory holds 1.41421356, not 1.4142135623730. The program of 1971 contains two calculators: multiplication, division and the root compute in floating point with up to 14 digits, while the adding side - plus, minus, sub total, memory - is an adding machine with a fixed decimal point, always exactly as many decimals as the switch says.

That is not a bug. It is a bookkeeping machine and a scientific one sharing a ROM.

**Status:** measured on the twin, derived from the ROM. · **See:** [BUSICOM_141PF.md](BUSICOM_141PF.md)

## 6. 13 digits where the manual prints 14

The manual divides 40 by 6 and prints `6.6666666666666`, 14 digits. The twin prints 13. So does a second emulator, written separately in Rust by Veniamin Ilmer from the same ROM. We traced the run and found the rule: the dividend is shifted by 13 places, the divisor by 14, and when the dividend's leading digit is the smaller one, the first quotient digit is a 0 and falls off. The rule holds everywhere we tried - except for that one tape in the manual.

So either the manual's tape was typeset by hand, or it came from a different program revision.

**Status:** rule measured; the manual's 14 digits **open**. · **See:** [BUSICOM_141PF.md](BUSICOM_141PF.md)

## 7. Timing is part of the function

The 141-PF has no clock for its arithmetic. It runs one pseudo instruction only while the printer drum's sector pulse is active, and scans the keys in between. With a 5-14 ms pulse every line prints correctly. With 2 ms the scan outlasts the pulse, the program loses its place on the drum and prints rubbish.

How long the pulse really was on the printer, we could not confirm. The twin uses 5 ms.

**Status:** behaviour measured; the real pulse width **open**. · **See:** [BUSICOM_141PF.md](BUSICOM_141PF.md)

## 8. The key that counts twice

When you queue a key while the 4004 is still working, the twin's 4004 sometimes executes it twice: "1 ÷ 3" ran the division twice. Pressed when the machine is idle, every key counts once - that is how the tests press them.

Is this what a real 141-PF did when you typed too fast, or an artefact of how the twin holds a key? We haven't looked yet.

**Status:** **open**. If you own a working 141-PF, we would love to hear from you.

## 9. Three implementations check each other

The 4004 core exists three times: in Python, in C++ (for the ESP32), and in JavaScript (for the browser). The build compares them and fails the moment they disagree. Most of the code in this project was written with AI help, and AI makes confident mistakes. The comparison catches them - no single implementation, and no single author, is trusted on its own.

**Status:** method. · **See:** `build.sh`, `tests/test_twins.py`

## 10. From the browser to the board in a minute

Plug an ESP32-S3 touch board into USB, open the demo page in Chrome or Edge, press Install. The browser flashes the firmware over Web Serial (ESP Web Tools, from the ESPHome project) and shows the board's boot log in a console window. No toolchain, no driver hunting. The firmware lives in the repository, and GitHub Pages serves it with the page.

**Status:** method. · **See:** [demo.html#flash](../web/demo.html), [firmware/README.md](../firmware/README.md)

## 11. The office in the keys

The adding side of the 141-PF is built for an office that books invoices all day, and its keys save strokes wherever a clerk repeats a move:

```
              3 ×
            4.5 =
          13.50   M+      M=+  ends the product and adds it to memory
              2 ×
          12.25 =
          24.50   M+
             10 ×
            1.5 =
          15.00   M-      M=-  ends the product and subtracts it
          23.00 R M       RM   prints the memory and keeps it
          23.00 C M       CM   prints the memory and clears it
```

M=+ and M=- do the work of `=` and M+ in one stroke and print one line instead of two. RM and CM are the memory's sub total and total, the same pair as ◇ and the total on the main register. 00 types two zeros, so 12 00 + books 1200.00. Together with the decimal point switch and the rounding switch, every line on the paper ends in cents. Hundreds of receipts a day, one stroke less each: that was working time.

**A reading of our own.** In the 1960s and early 1970s office work still followed Taylor: every task divided, every step assigned to someone. The business calculator was a relic of accounting, built for the books and for nothing else: a fixed decimal point, totals, percentages, a tape for the auditor. Floating point and the first functions with no use in accounting brought something new into the office - the 141-PF already carries both worlds on one chip ([BUSICOM_141PF.md](BUSICOM_141PF.md), *Why an adding machine*). In our view this was one of the first disturbances of a neatly divided working world, at a time when the organisation of companies was beginning to move anyway - and not only there.

After an addition (12 + 3), M=+ gives 0.00 and leaves the memory empty; there the clerk uses M+. Whether the real machine did the same, we have not checked.

**Status:** measured on the twin with the original ROM; the case after an addition **open**; the reading of the office is the author's view, **derived**. · **See:** [BUSICOM_141PF.md](BUSICOM_141PF.md)

## 12. Every byte by hand

Busicom's byte code does not say which interpreter it needs. The byte `51` shifts RESULT only because the routine for it starts at 151H; move that routine by one byte, and the program means something else. In 1971 nothing but paper kept the two in step - and the code shows how hard each byte was made to work:

- the fetch is two instructions, `FIN 1P; BBL 0`;
- the operand is not in the byte but in where the routine is entered: 51, 52, 53 are one shift routine for RESULT, DIVD and WORK, entered one `INC` apart;
- a branch costs one more byte, because its target lies in the same page;
- `JMP` is `CMC; BBL 1` - two bytes that rely on the carry being clear;
- the carry left by one step is the condition of the next;
- the whole calculator fits the 256 bytes that a single `FIN` can reach.

Our assembler writes the binding down and checks it on every build. For our own language, SOROBAN, it will take each opcode from the address of its routine, so the binding can no longer drift.

**Status:** measured (the round trip through our assembler); the plan for SOROBAN is design. · **See:** [BUSICOM_141PF.md](BUSICOM_141PF.md), [VM141_ASM.md](VM141_ASM.md#targets-the-binding-made-explicit), [SOROBAN.md](SOROBAN.md)

## 13. The manual that knew the calculator

Intel's *MCS-4 Users Manual* of February 1973 never names Busicom, the 141-PF, a desk calculator or a printer drum. Read it today, after the twin, and the calculator is in it anyway.

Chapter VIII, *An Introduction to Programming the MCS-4*, ends with Example 8, *Interpretive Mode* (p. 42). It explains the mode as a way to save ROM: data words are treated as the instructions of another computer, and in effect another computer architecture is simulated. Then it gets specific. Fetch the pseudo instructions with `FIN`; since `FIN` reads only its own ROM chip, put `FIN` and `BBL` in the first two locations, which leaves 254 bytes per chip for the program; dispatch with `JIN`, the fetched byte giving the address of the routine; fetch the next instruction with a `JMS` to address 0 of the chip.

That is the 141-PF to the address. `PSFETCH` at 300H - address 0 of ROM 3 - is `FIN 1P; BBL 0`; the engine calls it with `JMS`; `PSEXEC` is `JIN 1P`, and the opcode is the address of its routine. Busicom needs three bytes more than the manual's 254 (302H-304H fetch the branch targets), which leaves 251: the size of the calculator.

The other examples of the chapter are the 141-PF's building blocks, made general: a branch on the TEST pin (the drum's sector signal), clock pulses on a port and RAM data into 4003 shift registers (keyboard and hammers), table look-up with `FIN` (the key tables), subroutines and the three-level stack (the reason the VM has no `CALL`). And the program library on p. 50 offers, as its second entry, a *subroutine for driving a Seiko printer* - the 141-PF prints on a Shinshu Seiki Model 102. It is the only printer the manual names besides the Teletype.

Some of what looks familiar is only the hardware: 16 digits and BCD in RAM come from the 4002's registers of 16 characters, and Example 7 stores a floating-point number with an exponent, which the 141-PF does not have.

**Status:** Example 8 against 300H-304H **measured**, detail by detail; that chapter VIII generalises the 141-PF **derived**; who wrote the chapter, and whether the Seiko routine came from the 141-PF, **open**. · **See:** [BUSICOM_141PF.md](BUSICOM_141PF.md#the-machine-inside-the-machine), the listing `asm/busicom141pf_intel.lst` with the references to the manual, the manual at archive.org (sources)

## 14. The interpreter is the scheduler

Story 7 showed it on the 141-PF: one pseudo instruction per pass, the keys scanned in between, all in step with the printer drum. We then built our own interpreter into CALC7-10E twice - first as a retrofit (CALC7-10E/S, SOROBAN), then planned in from the start (CALC7-10E/S+, SOROBAN+) - and measured both against the native calculator. The byte code alone gave little: /S+ without anything else is 4.8 % larger than native and between 7 % faster and 7 % slower. The method was solving a problem our calculator did not have.

The 141-PF has that problem. It prints, listens to its keys and computes at the same time, on a processor without interrupts. Between two pseudo instructions almost nothing is alive, so every boundary is a point where the arithmetic can wait. In 4004 code the same would need a call in every inner loop, each saving every register in use.

So /S+ got the property: at every second boundary it lights one position of the display and reads one key column. A key typed during a square root is kept and taken afterwards; CALC7-10E loses it. The display shows the old number while the root runs, instead of going dark. The price is 225 bytes and time: a root takes 123 % of the native cycles, 20.9 % of it in the step routine. What is left to gain inside that routine is about 2 %; the rest is fixed by the ports, the RAM layout and the missing interrupt.

**Status:** keys kept, display lit, sizes and cycles **measured** (Python and C++ give the same results); that Busicom chose its interpreter mainly for this property **derived** - the manual of 1973 sells interpretive mode as a way to save ROM (story 13). · **See:** [SOROBAN_PLUS.md](SOROBAN_PLUS.md#what-the-method-can-do-that-the-calculator-did-not-ask-for), [SOROBAN.md](SOROBAN.md)

---

## Sources

- Lajos Kintli, Barry Silverman, Brian Silverman, Tim McNerney: annotated listing of the 141-PF program, version 1.0.1 (2009), www.4004.com, CC BY-NC-SA 2.5. Facts only; no text, labels or comments copied.
- The Chip Letter: the 141-PF and its interpreter (2022).
- Intel, *MCS-4 Micro Computer Set Users Manual*, February 1973, chapter VIII (pp. 33-42) and the program library (p. 50): <https://archive.org/details/bitsavers_intelMCS4M_18342130>.
- Veniamin Ilmer: Busicom 141-PF emulator in Rust, <https://veniamin-ilmer.github.io/emu/busicom/>.
- ESP Web Tools (ESPHome project), for the browser flasher.

Busicom, Intel and all other names are trademarks of their respective owners. This project is not affiliated with them.

(C) 2026 Thomas Walloschke, secon trust consult
