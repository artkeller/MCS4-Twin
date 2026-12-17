# Writing Busicom's pseudo code: the VM in our assembler

Version: P1V3R27 | Magic: MCS4TWIN-P1V3R27-20261217 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>  
(C) 2026 Thomas Walloschke, secon trust consult

The Busicom 141-PF of 1971 keeps its calculator as a byte code: **251 bytes** in ROM 3 (305H-3FFH) and **31 bytes** for the square root in ROM 4 (428H-446H). The 4004 only interprets them (how: [BUSICOM_141PF.md](BUSICOM_141PF.md#the-machine-inside-the-machine)).

Our assembler (`py/mcs4/asm.py`) can write that byte code in **our own mnemonics** - the names of [BUSICOM_141PF_VM.md](BUSICOM_141PF_VM.md). `asm/busicom141pf.asm`, our disassembly of the whole 1280-byte ROM, contains the two pieces of pseudo code in this form, and the build proves on every run that they assemble back to Busicom's 282 bytes (`tests/test_disasm.py`).

**Own mnemonics.** The ROM gives the opcodes no names. Ours are derived from the ROM and checked by measurement on the twin. The 2009 annotated listing by Silverman, Silverman, McNerney and Kintli (www.4004.com) names them differently; we did not copy those names. No other assembler or syntax highlighter knows ours.

## The directive `VM`

```
        VM 1                      / from here: pseudo code, opcodes of page 1 (the calculator)
        ...
        VM OFF                    / back to 4004 code
        VM 4                      / pseudo code, opcodes of page 4 (the square root in ROM 4)
```

Between `VM 1` (or `VM 4`) and `VM OFF` every line is one pseudo instruction. Labels, `ORG`, `EQU`, constants, expressions and comments (`/` or `;`) work as everywhere else in the assembler; `DB` stays available for raw bytes.

## Encoding

| Kind | Bytes | Written as | Example |
|---|---|---|---|
| **n** - next instruction | 1: the opcode | mnemonic and operands as in the table | `SHL RESULT` → `51` |
| **b** - branch | 2: opcode, low byte of the target | mnemonic, operands, then the target | `SUB DIVD,WORK V329` → `34 29` |
| **x** - leaves the VM | 1: the opcode | mnemonic and operands | `END RESULT,CONST` → `F1` |

- **The opcode is an address.** It is the low byte of the routine in page 1 (or page 4) that carries out the instruction: `JIN 1P` jumps there. This is why the opcodes look scattered - there is no decoder, only addresses.
- **Branch targets** are a label or an address in the **same page** as the instruction; the assembler refuses any other. The fetch loop reads them with `FIN 0P`, which stays in its page. At run time CY = 1 jumps, CY = 0 skips the target byte.
- **Operands are part of the name.** `SHL RESULT`, `SHL DIVD` and `SHL WORK` are three opcodes (51, 52, 53) - one routine entered at three points of a chain of `INC` instructions. The assembler matches the whole text: `SHL RESULT` is one instruction, not `SHL` with an operand. Spaces after commas do not matter, case does not either.
- **Aliases.** Two opcodes can do the same thing. In page 4, `5B` and `A9` both move WORK to DIVD. The lowest opcode is the normal one; another is chosen with `=code`: `MOV DIVD,WORK =0A9H`. The assembler checks that the alias has the same meaning.

## An example from the ROM

Busicom's division (restoring, in BCD) as it stands in `asm/busicom141pf.asm`, comments added:

```
V329,   SUB DIVD,WORK V329        / 329  34 29   subtract while nothing underflows, R13 counts
        ADD DIVD,WORK             / 32B  21      one too many: add back
        SHL RESULT                / 32C  51      R13 becomes the next digit of the quotient
        JGE10 R13 V33F            / 32D  A9 3F
        SHL DIVD                  / 32F  52
        JMP V329                  / 330  A7 29
```

## Where it goes from here

The same method - a calculator written as byte code for a small decimal machine - can carry other calculators of the 1970s, written by us. The plan, in the sister project [MCS40-Twin](https://github.com/artkeller/MCS40-Twin): an interpreter on the 4040 and our own byte code with stack, exponent and digit-by-digit functions, for a calculator in the class of the HP-35, built from published methods (pseudo-division, Volder 1959; Meggitt 1962). Our own code only; no manufacturer's firmware.

Busicom is a name of Busicom Corporation. Intel, MCS-4 and MCS-40 are trademarks of Intel Corporation; HP is a trademark of HP Inc. Not affiliated.
