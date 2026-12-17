<!-- MCS4-Twin P1V3R30 · MCS4TWIN-P1V3R30-20261217 · (C) 2026 Thomas Walloschke, secon trust consult -->
# Findings - short stories from the deep end

This project started as a twin of the Intel 4004. The deeper we went, the more we found under the surface. Here are the finds, each told as a short story, each marked honestly:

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

## 9. Three implementations keep each other honest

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

After an addition (12 + 3), M=+ gives 0.00 and leaves the memory empty; there the clerk uses M+. Whether the real machine did the same, we have not checked.

**Status:** measured on the twin with the original ROM; the case after an addition **open**. · **See:** [BUSICOM_141PF.md](BUSICOM_141PF.md)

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

---

## Sources

- Lajos Kintli, Barry Silverman, Brian Silverman, Tim McNerney: annotated listing of the 141-PF program, version 1.0.1 (2009), www.4004.com, CC BY-NC-SA 2.5. Facts only; no text, labels or comments copied.
- The Chip Letter: the 141-PF and its interpreter (2022).
- Veniamin Ilmer: Busicom 141-PF emulator in Rust, <https://veniamin-ilmer.github.io/emu/busicom/>.
- ESP Web Tools (ESPHome project), for the browser flasher.

Busicom, Intel and all other names are trademarks of their respective owners. This project is not affiliated with them.

(C) 2026 Thomas Walloschke, secon trust consult
