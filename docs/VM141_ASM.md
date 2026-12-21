# Writing Busicom's pseudo code: the VM in our assembler

Version: P1V3R62 | Magic: MCS4TWIN-P1V3R62-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>  
(C) 2026 Thomas Walloschke, secon trust consult

The Busicom 141-PF of 1971 keeps its calculator as a byte code: **251 bytes** in ROM 3 (305H-3FFH) and **31 bytes** for the square root in ROM 4 (428H-446H). The 4004 only interprets them (how: [BUSICOM_141PF.md](BUSICOM_141PF.md#the-machine-inside-the-machine)). Intel's own manual of February 1973 describes this structure as *Interpretive Mode* (Example 8) without naming Busicom ([FINDINGS.md, story 13](FINDINGS.md#13-the-manual-that-knew-the-calculator)).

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

## Targets: the binding made explicit

Byte code means nothing on its own. `51` is SHL RESULT only on the interpreter of the 141-PF, where the routine for it starts at 151H. In 1971 nothing recorded that: Busicom's engineers kept the list of routine addresses and the pseudo program in step by hand, and every byte they saved made that harder - one routine with three entry points for three registers, branch targets of one byte inside the page, `JMP` as two instructions that rely on a clear carry.

The assembler names the target, and for our own language the source defines it:

- `VM BUSICOM141` (page 1, the calculator) and `VM BUSICOM141 4` (page 4, the square root) - the 141-PF: a fixed table, because its routines are where the ROM has them. `VM 1` and `VM 4` stay as short forms; the source of the 141-PF does not change.
- `VM SOROBAN` - our own language ([SOROBAN.md](SOROBAN.md)). Its table comes from the source itself:

```
        OP MOV A,X  = R_MOVAX       / mnemonic = native routine
        OP ADD A,B  = R_ADDAB
        OP JNC @    = R_JNC         / '@': a branch, the next byte is the target in the page
        ...
        VM SOROBAN
LOOP,   ADD A,B                     / one byte: the low byte of R_ADDAB
        JNC LOOP                    / two bytes
        VM OFF
```

  The opcode is the low byte of the routine's address. The assembler refuses a mnemonic without a binding, a routine that is not defined, routines of one table in two pages (they must all lie in the dispatch page of `JIN`), a branch target in another page, a branch without its target and a mnemonic bound twice. A binding that no byte code uses is reported as a warning. When a routine moves, its opcode moves with it. Two mnemonics may share a routine, as Busicom's aliases do. `tests/test_soroban_asm.py` checks all of it on every build.

**Register operands: `%`.** A binding with `%` in its mnemonic takes registers as operands: `OP MOV %,% = R_MOVE`, then `MOV X,Y` in the byte code is two bytes - the opcode, and a byte with the first register's number in the high nibble and the second's in the low one. A register is a constant that is a multiple of 16 (`X = 0`, `Y = 16` ...). A binding without `%` wins over the pattern (`MOV A,B` may have its own routine). Anything else is refused as "no register".

**Families: `#` (SOROBAN+).** `OP SUB # = FSUB` binds a family: the register is the low nibble of the opcode. `SUB B` assembles to one byte - the row of the label `FSUB` with B's number (6) in the low nibble. The family enters at its label and runs over one `NOP` per register into its body; the body reads the register from R3, where the opcode still is after `JIN`. The assembler refuses a register for which there is no entry: an address below the label, or one that is not reached over `NOP`s alone ([SOROBAN_PLUS.md](SOROBAN_PLUS.md)).

**Several builds from one source: `IF`, `ELSE`, `ENDIF`.** A constant defined with `EQU` before it decides which lines are assembled: `IF GRAIN = 1`, `IF GRAIN <> 2`, or just `IF NAME` (true unless zero). Blocks nest; `OP` bindings inside a false block do not exist for that build. The Python call `Assembler({"GRAIN": 2})` overrides the constant without touching the source - that is how `tests/test_soroban.py` builds the three grains of CALC7-10E/S from one file. The assembler refuses an `IF` without `ENDIF`, an `ENDIF` or `ELSE` without `IF`, and a condition with an unknown constant.

So the binding that Busicom kept on paper is written down once and checked on every build. The mnemonics stay the same language: SOROBAN uses the grammar and the names of our 141-PF mnemonics (`MOV DIVD,WORK`, `SHL RESULT`, branches with a target in the page) wherever the operation is the same, and adds only what Busicom did not need, such as `CALL` and `RET`.

## Where it goes from here

The same method - a calculator written as byte code for a small decimal machine - can carry other calculators of the 1970s, written by us. The plan, in the sister project [MCS40-Twin](https://github.com/artkeller/MCS40-Twin): an interpreter on the 4040 and our own byte code with stack, exponent and digit-by-digit functions, for a calculator in the class of the HP-35, built from published methods (pseudo-division, Volder 1959; Meggitt 1962). Our own code only; no manufacturer's firmware.

Busicom is a name of Busicom Corporation. Intel, MCS-4 and MCS-40 are trademarks of Intel Corporation; HP is a trademark of HP Inc. Not affiliated.
