# ROM images

Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>

## busicom141pf.bin – Busicom 141-PF, 1971

The program of the Busicom 141-PF printing calculator, the first product with a microprocessor: five 4001 ROMs of 256 bytes, 1280 bytes in all. ROM 0–3 (000H–3FFH) are the calculator; ROM 4 (400H–4FFH) is the optional square root, fitted only when the customer had paid for the √ key.

| | |
|---|---|
| SHA-256, 1280 bytes | `c6af325d64b0895a8c6f7298e5443bbf5814783fabd6a1bcd2df08a9bec2ceb7` |
| SHA-256, ROM 0–3, 1024 bytes | `c7c2e0f9a1d289edd0a4b407987de02ac967a2c12e99370e84dfdcbbf213dd21` |

**Origin.** The binaries were recovered by Tim McNerney and Fred Huettig in collaboration with the Computer History Museum (November 2005). The original Busicom binary code is not a copyrighted work and may be freely distributed without restriction (stated in the legal notice of the annotated listing at 4004.com).

**Checked, byte for byte, against four published copies – all identical (10 December 2026):**

1. github.com/nucular/Js141, `3rd/romdumps/busicom.l01 … .l11` (five 256-byte dumps)
2. github.com/Panda381/AT4004, `util/BinC/busicom.bin` and `util/AS4/busicom_orig.bin`
3. github.com/veniamin-ilmer/busicom, `src/lib.rs` (array of 5 × 256 bytes)
4. The code bytes shown in the annotated listing by Barry Silverman, Brian Silverman, Tim McNerney and Lajos Kintli, version 1.0.1 of 15 November 2009 (4004.com) – all 1280 addresses

The copies are probably not independent of each other; their agreement still rules out transcription errors between them.

**Known oddity, kept as it is:** the listing suspects one damaged bit at 4AAH in the square-root ROM. The image is kept exactly as recovered; `asm/busicom141pf.asm` notes the place.

**Our source:** `asm/busicom141pf.asm` is our own disassembly (`py/mcs4_disasm.py`, hints in `asm/busicom141pf.hints.json`); it assembles back to exactly these bytes (`tests/test_disasm.py`). Labels and comments are our own. The annotated listing of 4004.com is the master work on this program – read it there; it is licensed CC BY-NC-SA 2.5 and is not copied into this project.

Busicom is a name of Busicom Corporation; Intel is a trademark of Intel Corporation. Not affiliated.

(C) 2026 Thomas Walloschke, secon trust consult
