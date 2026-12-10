/ ==================================================================================================
/  BUSICOM 141-PF - THE PROGRAM OF 1971, OUR OWN DISASSEMBLY
/  Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
/  (C) 2026 Thomas Walloschke, secon trust consult - for this disassembly, its labels and comments
/
/  THE BYTES: five 4001 ROMs, 1280 bytes (ROM 4 at 400H = optional square root), recovered by
/  Tim McNerney and Fred Huettig with the Computer History Museum (2005). The original Busicom
/  binary code is not a copyrighted work and may be freely distributed. Checked byte for byte
/  against four published copies, see rom/README.md.
/  SHA-256 1280 bytes  C6AF325D64B0895A8C6F7298E5443BBF5814783FABD6A1BCD2DF08A9BEC2CEB7
/
/  THIS SOURCE: made by py/mcs4_disasm.py with asm/busicom141pf.hints.json; it assembles back to
/  exactly these bytes (tests/test_disasm.py). Stage 2a: our own names and comments for the side
/  that meets the hardware - main loop, keys, drum, printer, lamps (board model py/mcs4/board_141pf.py).
/  Lxxx are the remaining jump targets, PSxxx pseudo-instruction entries not yet named. Data ranges
/  are the key tables and the pseudo code, which the 4004 does not run but interprets.
/
/  THE MASTER WORK: the annotated listing by Barry Silverman, Brian Silverman, Tim McNerney and
/  Lajos Kintli (version 1.0.1, 2009) at www.4004.com - CC BY-NC-SA 2.5, read it there; nothing
/  of its text, labels or comments is copied here.
/
/  Busicom is a name of Busicom Corporation; Intel is a trademark of Intel Corporation. Not affiliated.
/ ==================================================================================================
        CPU 4004
        ORG 0
MAIN,   CLB                       / 000  F0
L001,   JCN TZ L001               / 001  11 01  loop while the sector signal is active (TEST low)
        JMS KEYSCAN               / 003  50 B0
        JMS KBUFPOP               / 005  51 5F
        LD 13                     / 007  AD
        XCH 1                     / 008  B1
        CLB                       / 009  F0
        JMS KBUFPOP               / 00A  51 5F
        LD 13                     / 00C  AD
        JCN AN KEYCODE            / 00D  1C 29
LAMPS,  INC 8                     / 00F  68  no key waiting: show memory, overflow and minus on the RAM 1 lamps
        JMS OVFLBIT               / 010  51 73
        SRC 3P                    / 012  27
        RD0                       / 013  EC
        RAL                       / 014  F5
        XCH 3                     / 015  B3
        INC 8                     / 016  68
        CLB                       / 017  F0
        JMS NUMEMPT0              / 018  51 A0
        CMC                       / 01A  F3
        XCH 3                     / 01B  B3
        RAL                       / 01C  F5
        WMP                       / 01D  E1  lamps out: bit0 memory, bit1 overflow, bit2 minus
        INC 6                     / 01E  66
        SRC 3P                    / 01F  27
        RDR                       / 020  EA  ROM 2 bit 3: paper feed button
        RAL                       / 021  F5
        TCC                       / 022  F7
        JCN AZ MAIN               / 023  14 00
        JMS PAPERADV              / 025  52 46  button held: one more empty line
        JUN MAIN                  / 027  40 00
KEYCODE, XCH 0                    / 029  B0
        RD0                       / 02A  EC
        DAC                       / 02B  F8
        DAC                       / 02C  F8
        WR0                       / 02D  E4
        SRC 3P                    / 02E  27
        RDR                       / 02F  EA  keyboard 4003 now selects column 8: decimal point switch
        WR3                       / 030  E7
        JMS KSHIFT1               / 031  50 64
        SRC 3P                    / 033  27
        RDR                       / 034  EA  column 9: rounding switch
        WR2                       / 035  E6
        FIN 2P                    / 036  34
        FIM 0P 0A0H               / 037  20 A0
        LD 5                      / 039  A5
        XCH 1                     / 03A  B1
        FIN 0P                    / 03B  30
        INC 8                     / 03C  68
        JMS OVFLBIT               / 03D  51 73
        LDM 0                     / 03F  D0
        WMP                       / 040  E1
        LDM 1                     / 041  D1
        CMC                       / 042  F3
        RAL                       / 043  F5
        KBP                       / 044  FC
        ADD 5                     / 045  85
        JCN C0 MAIN               / 046  1A 00
        CLB                       / 048  F0
        NOP                       / 049  00
        NOP                       / 04A  00
ENGINE, JCN TZ PSNEXT             / 04B  11 4F  interpreter loop: one pseudo instruction per pass, keys scanned between
        JMS KEYSCAN               / 04D  50 B0
PSNEXT, FIM 3P 20H                / 04F  26 20
        FIM 4P 10H                / 051  28 10
        JMS PSFETCH               / 053  53 00
        JMS PSEXEC                / 055  51 00
L057,   ISZ 1 L05A                / 057  71 5A
        INC 0                     / 059  60
L05A,   JCN AZ ENGINE             / 05A  14 4B
        TCC                       / 05C  F7
        JCN AZ L057               / 05D  14 57
        JUN PSJUMP                / 05F  43 02
COLEMPTY, LDM 4                   / 061  D4
        JUN L0D4                  / 062  40 D4
KSHIFT1, LDM 3                    / 064  D3  ROM 0 = 3: keyboard clock high with data 1, shifts a 1 into the key 4003
SHIFTOUT, SRC 4P                  / 065  29
        WRR                       / 066  E2  clock edge for the 4003 selected by ACC (bit0 keys, bit2 printer)
        LDM 0                     / 067  D0
        WRR                       / 068  E2
        BBL 0                     / 069  C0
DRUMSYNC, INC 12                  / 06A  6C  counts drum sectors in R12; the index signal resets the count
        FIM 1P 20H                / 06B  22 20
L06D,   SRC 1P                    / 06D  23
        RDR                       / 06E  EA  ROM 2 bit 0: drum index, high during sector 0
        RAR                       / 06F  F6
        ISZ 3 L06D                / 070  73 6D
        JCN C0 L076               / 072  1A 76
        CLB                       / 074  F0
        XCH 12                    / 075  BC
L076,   BBL 0                     / 076  C0
KTWOKEYS, LD 9                    / 077  A9
        JCN AZ L0D9               / 078  14 D9
KCLEAR, FIM 4P 00H                / 07A  28 00
        CLB                       / 07C  F0
        JMS L14A                  / 07D  51 4A
        JUN L0F7                  / 07F  40 F7

/ DATA 081H-0A0H - key code -> function code and parameter
        DB 0BBH, 0C7H, 63H, 53H, 19H, 1AH, 68H, 58H / 081
        DB 05H, 41H, 31H, 18H, 22H, 12H, 05H, 0CH / 089
        DB 9DH, 6DH, 3DH, 0BDH, 8DH, 5DH, 2DH, 06H / 091
        DB 7DH, 4DH, 1DH, 0DH, 0ADH, 0A4H, 0EH, 0BFH / 099

/ DATA 0A1H-0AFH - function code -> pseudo-code entry
        DB 06H, 91H, 98H, 0F1H, 0CDH, 0D7H, 0FDH, 8AH / 0A1
        DB 05H, 61H, 0F9H, 0D7H, 0D7H, 0CAH, 0C5H / 0A9

KEYSCAN, JMS DRUMSYNC             / 0B0  50 6A  scan the 8 key columns; a 0 travels through the key 4003
KEYSCAN2, FIM 4P 07H              / 0B2  28 07
L0B4,   JMS KSHIFT1               / 0B4  50 64
        ISZ 9 L0B4                / 0B6  79 B4
        FIM 3P 18H                / 0B8  26 18
        FIM 1P 00H                / 0BA  22 00
        LDM 1                     / 0BC  D1
        JMS SHIFTOUT              / 0BD  50 65
L0BF,   SRC 3P                    / 0BF  27
        RDR                       / 0C0  EA  ROM 1: rows of the selected column, 1 = key down
        KBP                       / 0C1  FC
        XCH 9                     / 0C2  B9
        LD 2                      / 0C3  A2
        RAL                       / 0C4  F5
        TCC                       / 0C5  F7
        JCN AN KTWOKEYS           / 0C6  1C 77
        LD 9                      / 0C8  A9
        ISZ 9 L0CD                / 0C9  79 CD
        JUN KCLEAR                / 0CB  40 7A
L0CD,   JCN AZ COLEMPTY           / 0CD  14 61
        XCH 2                     / 0CF  B2
        RAL                       / 0D0  F5
        STC                       / 0D1  FA
        RAR                       / 0D2  F6
        XCH 2                     / 0D3  B2
L0D4,   ADD 3                     / 0D4  83
        XCH 3                     / 0D5  B3
        LDM 0                     / 0D6  D0
        ADD 2                     / 0D7  82
        XCH 2                     / 0D8  B2
L0D9,   JMS KSHIFT1               / 0D9  50 64
        ISZ 7 L0BF                / 0DB  77 BF
        SRC 4P                    / 0DD  29
        LD 2                      / 0DE  A2
        RAL                       / 0DF  F5
        TCC                       / 0E0  F7
        JCN AZ L0F8               / 0E1  14 F8
        RD3                       / 0E3  EF
        IAC                       / 0E4  F2
        TCC                       / 0E5  F7
        JCN AN L0F7               / 0E6  1C F7
        RD0                       / 0E8  EC
        XCH 9                     / 0E9  B9
        SRC 4P                    / 0EA  29
        LD 3                      / 0EB  A3
        WRM                       / 0EC  E0
        INC 9                     / 0ED  69
        SRC 4P                    / 0EE  29
        RDM                       / 0EF  E9
        JCN AN KCLEAR             / 0F0  1C 7A
        LD 2                      / 0F2  A2
        WRM                       / 0F3  E0
        INC 9                     / 0F4  69
        LD 9                      / 0F5  A9
        WR0                       / 0F6  E4
L0F7,   LDM 15                    / 0F7  DF
L0F8,   WR3                       / 0F8  E7
        FIM 4P 00H                / 0F9  28 00
        FIM 3P 10H                / 0FB  26 10
WAITSECT, JCN TN WAITSECT         / 0FD  19 FD  wait for the next sector pulse (TEST low)
        BBL 0                     / 0FF  C0

/ PAGE 1H
PSEXEC, JIN 1P                    / 100  33
        LD 5                      / 101  A5
L102,   IAC                       / 102  F2
        IAC                       / 103  F2
L104,   ADD 6                     / 104  86
        XCH 8                     / 105  B8
        XCH 6                     / 106  B6
        JUN L10E                  / 107  41 0E
        INC 6                     / 109  66
L10A,   INC 6                     / 10A  66
        INC 6                     / 10B  66
        INC 6                     / 10C  66
        INC 6                     / 10D  66
L10E,   SRC 3P                    / 10E  27
        RDM                       / 10F  E9
        SRC 4P                    / 110  29
        WRM                       / 111  E0
        INC 9                     / 112  69
        ISZ 7 L10E                / 113  77 0E
        SRC 3P                    / 115  27
        RD0                       / 116  EC
        XCH 3                     / 117  B3
        RD1                       / 118  ED
        SRC 4P                    / 119  29
        WR1                       / 11A  E5
        XCH 3                     / 11B  B3
        WR0                       / 11C  E4
        BBL 0                     / 11D  C0
        LDM 4                     / 11E  D4
        ADD 5                     / 11F  85
        XCH 6                     / 120  B6
L121,   SRC 4P                    / 121  29
        RDM                       / 122  E9
        SRC 3P                    / 123  27
        ADM                       / 124  EB
        DAA                       / 125  FB
        WRM                       / 126  E0
        INC 9                     / 127  69
        ISZ 7 L121                / 128  77 21
        CLC                       / 12A  F1
        BBL 0                     / 12B  C0
        LDM 4                     / 12C  D4
        ADD 5                     / 12D  85
        XCH 8                     / 12E  B8
        JUN L133                  / 12F  41 33
        LDM 4                     / 131  D4
        ADD 5                     / 132  85
L133,   XCH 6                     / 133  B6
L134,   STC                       / 134  FA
L135,   TCS                       / 135  F9
        SRC 4P                    / 136  29
        SBM                       / 137  E8
        CLC                       / 138  F1
        SRC 3P                    / 139  27
        ADM                       / 13A  EB
        DAA                       / 13B  FB
        WRM                       / 13C  E0
        INC 9                     / 13D  69
        ISZ 7 L135                / 13E  77 35
        JCN C0 L143               / 140  1A 43
        INC 13                    / 142  6D
L143,   BBL 1                     / 143  C1
        INC 8                     / 144  68
        INC 8                     / 145  68
L146,   INC 8                     / 146  68
        INC 8                     / 147  68
L148,   INC 8                     / 148  68
L149,   INC 8                     / 149  68
L14A,   SRC 4P                    / 14A  29
        WRM                       / 14B  E0
        ISZ 9 L14A                / 14C  79 4A
        WR0                       / 14E  E4
        WR1                       / 14F  E5
        BBL 0                     / 150  C0
        INC 8                     / 151  68
        INC 8                     / 152  68
L153,   SRC 4P                    / 153  29
        RDM                       / 154  E9
        XCH 13                    / 155  BD
        WRM                       / 156  E0
        ISZ 9 L153                / 157  79 53
        BBL 0                     / 159  C0
        LDM 14                    / 15A  DE
        XCH 9                     / 15B  B9
        LD 13                     / 15C  AD
        INC 8                     / 15D  68
        INC 8                     / 15E  68
KBUFPOP, XCH 13                   / 15F  BD
        LD 9                      / 160  A9
L161,   DAC                       / 161  F8
        CLC                       / 162  F1
        XCH 9                     / 163  B9
        SRC 4P                    / 164  29
        RDM                       / 165  E9
        XCH 13                    / 166  BD
        WRM                       / 167  E0
        LD 9                      / 168  A9
        JCN AN L161               / 169  1C 61
        BBL 0                     / 16B  C0
PS16C,  INC 8                     / 16C  68
        INC 8                     / 16D  68
        SRC 4P                    / 16E  29
        RD2                       / 16F  EE
        DAC                       / 170  F8
        CMC                       / 171  F3
        BBL 1                     / 172  C1
OVFLBIT, INC 8                    / 173  68
        INC 8                     / 174  68
        INC 8                     / 175  68
        INC 8                     / 176  68
        SRC 4P                    / 177  29
        RD2                       / 178  EE
        RAR                       / 179  F6
        BBL 1                     / 17A  C1
PS17B,  SRC 3P                    / 17B  27
        RD2                       / 17C  EE
        RAL                       / 17D  F5
        BBL 1                     / 17E  C1
        INC 6                     / 17F  66
L180,   INC 6                     / 180  66
L181,   INC 6                     / 181  66
L182,   SRC 3P                    / 182  27
        WR2                       / 183  E6
        BBL 0                     / 184  C0
        INC 6                     / 185  66
        INC 6                     / 186  66
        LDM 1                     / 187  D1
        JUN L181                  / 188  41 81
        LDM 8                     / 18A  D8
        JUN L181                  / 18B  41 81
        LD 4                      / 18D  A4
        JUN L182                  / 18E  41 82
        SRC 3P                    / 190  27
        RD2                       / 191  EE
        RAL                       / 192  F5
        STC                       / 193  FA
        RAR                       / 194  F6
        WR2                       / 195  E6
        BBL 0                     / 196  C0
        LDM 4                     / 197  D4
        ADD 5                     / 198  85
        XCH 8                     / 199  B8
L19A,   LDM 14                    / 19A  DE
        XCH 9                     / 19B  B9
        JUN NUMEMPTY              / 19C  41 A2
        LDM 14                    / 19E  DE
        XCH 9                     / 19F  B9
NUMEMPT0, XCH 13                  / 1A0  BD
        INC 8                     / 1A1  68
NUMEMPTY, SRC 4P                  / 1A2  29
        LDM 15                    / 1A3  DF
        ADM                       / 1A4  EB
        ISZ 9 NUMEMPTY            / 1A5  79 A2
        CMC                       / 1A7  F3
        BBL 1                     / 1A8  C1
PS1A9,  LD 13                     / 1A9  AD
        DAA                       / 1AA  FB
        BBL 1                     / 1AB  C1
        LD 13                     / 1AC  AD
        DAC                       / 1AD  F8
        XCH 13                    / 1AE  BD
        CMC                       / 1AF  F3
        BBL 1                     / 1B0  C1
        LDM 7                     / 1B1  D7
        SUB 5                     / 1B2  95
        BBL 1                     / 1B3  C1
        LDM 12                    / 1B4  DC
        ADD 4                     / 1B5  84
        BBL 1                     / 1B6  C1
        LD 5                      / 1B7  A5
        RAR                       / 1B8  F6
        XCH 5                     / 1B9  B5
        CMC                       / 1BA  F3
        BBL 1                     / 1BB  C1
        LD 4                      / 1BC  A4
        RAR                       / 1BD  F6
        BBL 1                     / 1BE  C1
        LDM 4                     / 1BF  D4
        ADD 5                     / 1C0  85
        XCH 8                     / 1C1  B8
        SRC 4P                    / 1C2  29
        LD 11                     / 1C3  AB
        WR1                       / 1C4  E5
        BBL 0                     / 1C5  C0
L1C6,   SRC 4P                    / 1C6  29
        RD1                       / 1C7  ED
        XCH 11                    / 1C8  BB
        BBL 0                     / 1C9  C0
        ISZ 11 L1CD               / 1CA  7B CD
        INC 10                    / 1CC  6A
L1CD,   BBL 0                     / 1CD  C0
        LDM 13                    / 1CE  DD
        SUB 11                    / 1CF  9B
        CMC                       / 1D0  F3
        LDM 0                     / 1D1  D0
        SUB 10                    / 1D2  9A
        BBL 1                     / 1D3  C1
        JUN L2D3                  / 1D4  42 D3
        NOP                       / 1D6  00
        JUN L294                  / 1D7  42 94
        JUN L2A3                  / 1D9  42 A3
        JUN L2AA                  / 1DB  42 AA
        JUN L2AE                  / 1DD  42 AE
        JUN L2B3                  / 1DF  42 B3
        JUN L2B9                  / 1E1  42 B9
        JUN L2CA                  / 1E3  42 CA
        JUN L2DE                  / 1E5  42 DE
        JUN L2E7                  / 1E7  42 E7
        JUN L2EC                  / 1E9  42 EC
        JUN PAPERADV              / 1EB  42 46
        JUN L400                  / 1ED  44 00
        JMS L180                  / 1EF  51 80
        JMS L181                  / 1F1  51 81
        JMS L181                  / 1F3  51 81
        FIM 5P 00H                / 1F5  2A 00
        JUN MAIN                  / 1F7  40 00
        INC 15                    / 1F9  6F
        INC 15                    / 1FA  6F
        INC 15                    / 1FB  6F
        INC 15                    / 1FC  6F
        INC 15                    / 1FD  6F
L1FE,   INC 15                    / 1FE  6F
        XCH 15                    / 1FF  BF

/ PAGE 2H
        CMA                       / 200  F4
        XCH 15                    / 201  BF
        ISZ 15 L210               / 202  7F 10
        LDM 10                    / 204  DA
        JMS L14A                  / 205  51 4A
        FIM 7P 0FFH               / 207  2E FF
        XCH 10                    / 209  BA
        LDM 15                    / 20A  DF
        XCH 9                     / 20B  B9
        SRC 4P                    / 20C  29
        WRM                       / 20D  E0
        JUN PRSTART               / 20E  42 2C
L210,   ISZ 15 L217               / 210  7F 17
        LDM 15                    / 212  DF
        XCH 15                    / 213  BF
        LD 5                      / 214  A5
        JUN L226                  / 215  42 26
L217,   LDM 1                     / 217  D1
        ADD 15                    / 218  8F
        TCC                       / 219  F7
        JCN AZ L225               / 21A  14 25
        LD 4                      / 21C  A4
        XCH 15                    / 21D  BF
        XCH 14                    / 21E  BE
        RAR                       / 21F  F6
        CMC                       / 220  F3
        LDM 14                    / 221  DE
        RAR                       / 222  F6
        JUN L226                  / 223  42 26
L225,   LD 4                      / 225  A4
L226,   XCH 14                    / 226  BE
        SRC 4P                    / 227  29
        RD1                       / 228  ED
        XCH 10                    / 229  BA
        RD1                       / 22A  ED
        XCH 11                    / 22B  BB
PRSTART, JCN TZ PRSTART           / 22C  11 2C
        LDM 2                     / 22E  D2
        XCH 13                    / 22F  BD
        RD0                       / 230  EC
        RAR                       / 231  F6
        TCC                       / 232  F7
        WMP                       / 233  E1  RAM 0 bit 0: red ribbon for a negative number
        JMS KEYSCAN               / 234  50 B0
        INC 8                     / 236  68
L237,   INC 11                    / 237  6B
        LD 11                     / 238  AB
        XCH 9                     / 239  B9
        JMS NUMEMPTY              / 23A  51 A2
        TCC                       / 23C  F7
        JCN AZ L237               / 23D  14 37
PRSECTOR, JCN TZ PRSECTOR         / 23F  11 3F
        CLB                       / 241  F0
        WMP                       / 242  E1  hammers and printer clock released
        WRR                       / 243  E2
        ISZ 13 PRFILL             / 244  7D 53
PAPERADV, FIM 5P 0CH              / 246  2A 0C
        FIM 7P 00H                / 248  2E 00
        LDM 8                     / 24A  D8
L24B,   JCN TZ L24B               / 24B  11 4B
        WMP                       / 24D  E1  RAM 0 bit 3: one line of paper
        JMS KEYSCAN               / 24E  50 B0
        ISZ 11 L24B               / 250  7B 4B
        BBL 0                     / 252  C0
PRFILL, JMS DRUMSYNC              / 253  50 6A
        XCH 8                     / 255  B8
L256,   LDM 13                    / 256  DD
        SUB 15                    / 257  9F
        CLC                       / 258  F1
        JCN AN L25F               / 259  1C 5F
        XCH 10                    / 25B  BA
L25C,   LDM 15                    / 25C  DF
        JUN L261                  / 25D  42 61
L25F,   SRC 3P                    / 25F  27
        RDM                       / 260  E9
L261,   ISZ 7 L277                / 261  77 77
        LD 10                     / 263  AA
        JCN AN L268               / 264  1C 68
        JMS PRSHIFT               / 266  52 8F
L268,   LD 15                     / 268  AF
        JMS PRCOLBIT              / 269  52 8A
        LD 14                     / 26B  AE
        JMS PRCOLBIT              / 26C  52 8A
PRFIRE, JCN TN PRFIRE             / 26E  19 6E  the row for this pattern comes under the hammers with the next pulse
        LDM 2                     / 270  D2
        SRC 4P                    / 271  29
        WMP                       / 272  E1  RAM 0 bit 1: fire the hammers whose 4003 stage holds a 1
        JMS KEYSCAN2              / 273  50 B2
        JUN PRSECTOR              / 275  42 3F
L277,   JMS PRCOLBIT              / 277  52 8A
        LD 10                     / 279  AA
        JCN AZ L283               / 27A  14 83
        SUB 7                     / 27C  97
        CLC                       / 27D  F1
        JCN AN L283               / 27E  1C 83
        LDM 10                    / 280  DA
        JMS PRCOLBIT              / 281  52 8A
L283,   LD 7                      / 283  A7
        SUB 11                    / 284  9B
        TCC                       / 285  F7
        JCN AZ L256               / 286  14 56
        JUN L25C                  / 288  42 5C
PRCOLBIT, SUB 12                  / 28A  9C
        CLC                       / 28B  F1
        JCN AN PRSHIFT            / 28C  1C 8F
        STC                       / 28E  FA
PRSHIFT, LDM 1                    / 28F  D1  shift CY into the printer 4003 chain (clock on ROM 0 bit 2)
        RAL                       / 290  F5
        RAL                       / 291  F5
        JUN SHIFTOUT              / 292  40 65
L294,   LD 4                      / 294  A4
        XCH 13                    / 295  BD
        FIM 3P 40H                / 296  26 40
        SRC 3P                    / 298  27
        RD2                       / 299  EE
        JCN AN L2A1               / 29A  1C A1
        LDM 8                     / 29C  D8
        WR2                       / 29D  E6
        CLB                       / 29E  F0
        JMS L14A                  / 29F  51 4A
L2A1,   JUN L1C6                  / 2A1  41 C6
L2A3,   JMS L10A                  / 2A3  51 0A
        JMS L146                  / 2A5  51 46
        JMS L149                  / 2A7  51 49
        BBL 0                     / 2A9  C0
L2AA,   LDM 3                     / 2AA  D3
        XCH 5                     / 2AB  B5
        STC                       / 2AC  FA
        BBL 1                     / 2AD  C1
L2AE,   LDM 1                     / 2AE  D1
        XCH 3                     / 2AF  B3
        XCH 11                    / 2B0  BB
        JUN L2C2                  / 2B1  42 C2
L2B3,   JMS L2F9                  / 2B3  52 F9
        RD3                       / 2B5  EF
        WR1                       / 2B6  E5
        JUN L2C2                  / 2B7  42 C2
L2B9,   JMS L2F9                  / 2B9  52 F9
        LDM 13                    / 2BB  DD
        SUB 11                    / 2BC  9B
        CLC                       / 2BD  F1
        ADD 2                     / 2BE  82
        XCH 10                    / 2BF  BA
        TCC                       / 2C0  F7
        XCH 10                    / 2C1  BA
L2C2,   SUB 3                     / 2C2  93
        XCH 11                    / 2C3  BB
        CMC                       / 2C4  F3
        XCH 10                    / 2C5  BA
        SUB 9                     / 2C6  99
        XCH 10                    / 2C7  BA
        CLC                       / 2C8  F1
        BBL 0                     / 2C9  C0
L2CA,   JMS L2F9                  / 2CA  52 F9
        LD 3                      / 2CC  A3
        ADD 11                    / 2CD  8B
        ADD 2                     / 2CE  82
        XCH 11                    / 2CF  BB
        TCC                       / 2D0  F7
        XCH 10                    / 2D1  BA
        BBL 0                     / 2D2  C0
L2D3,   LDM 4                     / 2D3  D4
        ADD 5                     / 2D4  85
        XCH 6                     / 2D5  B6
L2D6,   SRC 3P                    / 2D6  27
        RD0                       / 2D7  EC
        XCH 2                     / 2D8  B2
        SRC 4P                    / 2D9  29
        RD0                       / 2DA  EC
        ADD 2                     / 2DB  82
        RAR                       / 2DC  F6
        BBL 1                     / 2DD  C1
L2DE,   JMS L2D6                  / 2DE  52 D6
        TCC                       / 2E0  F7
        INC 6                     / 2E1  66
        SRC 3P                    / 2E2  27
        WR0                       / 2E3  E4
        LDM 15                    / 2E4  DF
        XCH 13                    / 2E5  BD
        BBL 0                     / 2E6  C0
L2E7,   SRC 4P                    / 2E7  29
        RD0                       / 2E8  EC
        CMA                       / 2E9  F4
        WR0                       / 2EA  E4
        BBL 0                     / 2EB  C0
L2EC,   LDM 11                    / 2EC  DB
        ADD 13                    / 2ED  8D
        JCN C0 L2F1               / 2EE  1A F1
        INC 14                    / 2F0  6E
L2F1,   LDM 0                     / 2F1  D0
        SRC 4P                    / 2F2  29
        ADM                       / 2F3  EB
        DAA                       / 2F4  FB
        WRM                       / 2F5  E0
        ISZ 9 L2F1                / 2F6  79 F1
        BBL 0                     / 2F8  C0
L2F9,   SRC 3P                    / 2F9  27
        RD1                       / 2FA  ED
        XCH 2                     / 2FB  B2
        SRC 4P                    / 2FC  29
        RD1                       / 2FD  ED
        XCH 3                     / 2FE  B3
        BBL 0                     / 2FF  C0

/ PAGE 3H
PSFETCH, FIN 1P                   / 300  32
        BBL 0                     / 301  C0
PSJUMP, FIN 0P                    / 302  30
        JUN ENGINE                / 303  40 4B

/ DATA 305H-3FFH - pseudo code of the calculator
        DB 0EDH, 6CH, 14H, 75H, 0EH, 0D9H, 0FCH, 0A7H / 305
        DB 0FH, 0FBH, 8DH, 04H, 02H, 87H, 0EFH, 0FCH / 30D
        DB 6DH, 0FH, 7BH, 0FH, 76H, 46H, 8DH, 0A2H / 315
        DB 3CH, 48H, 0A0H, 73H, 0E1H, 9EH, 32H, 9AH / 31D
        DB 36H, 0E5H, 51H, 51H, 34H, 29H, 21H, 51H / 325
        DB 0A9H, 3FH, 52H, 0A7H, 29H, 52H, 0CAH, 0A7H / 32D
        DB 22H, 53H, 0CFH, 3CH, 0DDH, 0A7H, 24H, 0FFH / 335
        DB 85H, 0F1H, 5DH, 0CEH, 73H, 0DDH, 5DH, 0A7H / 33D
        DB 40H, 8DH, 03H, 0E3H, 0E5H, 0EH, 49H, 52H / 345
        DB 5EH, 5AH, 0A9H, 56H, 0ACH, 4DH, 21H, 0A7H / 34D
        DB 51H, 0A0H, 40H, 0CFH, 3CH, 5EH, 5AH, 0DDH / 355
        DB 0A7H, 56H, 86H, 0F3H, 0FEH, 0CAH, 0CAH, 0A7H / 35D
        DB 67H, 0FEH, 7BH, 6FH, 90H, 76H, 47H, 02H / 365
        DB 0A7H, 1CH, 04H, 0CH, 0A7H, 6AH, 0DH, 0C2H / 36D
        DB 0B1H, 10H, 0B4H, 7BH, 6EH, 9EH, 0DFH, 0CFH / 375
        DB 9AH, 0CEH, 84H, 0CAH, 5FH, 0A7H, 7CH, 0DDH / 37D
        DB 53H, 9AH, 7CH, 0A7H, 3CH, 6CH, 66H, 75H / 385
        DB 66H, 0D9H, 0A7H, 98H, 6CH, 98H, 75H, 97H / 38D
        DB 0A7H, 98H, 82H, 0AEH, 7BH, 0B1H, 0AAH, 77H / 395
        DB 0A3H, 0FDH, 0EBH, 0B4H, 0A8H, 0F1H, 0E9H, 9AH / 39D
        DB 9EH, 0A7H, 3CH, 0DBH, 0ABH, 0FCH, 0C6H, 03H / 3A5
        DB 0BCH, 0B0H, 0E7H, 0D4H, 0B7H, 1EH, 97H, 0BDH / 3AD
        DB 31H, 3CH, 31H, 0BDH, 1EH, 2CH, 0BCH, 01H / 3B5
        DB 0DH, 0BFH, 0B4H, 0FFH, 0B7H, 0ACH, 8AH, 0EFH / 3BD
        DB 82H, 49H, 0D9H, 4AH, 0FCH, 4AH, 7FH, 0F1H / 3C5
        DB 6CH, 0D5H, 75H, 0D3H, 0BH, 46H, 0FCH, 0EFH / 3CD
        DB 0FDH, 0F1H, 0D7H, 0A9H, 0DFH, 53H, 9AH, 0E3H / 3D5
        DB 5FH, 0F3H, 0BCH, 5FH, 0E7H, 0F3H, 74H, 0E8H / 3DD
        DB 0A7H, 0EEH, 00H, 0CAH, 0CEH, 0EDH, 0DDH, 5FH / 3E5
        DB 0C2H, 0B7H, 0DAH, 0F3H, 0FDH, 02H, 0EH, 03H / 3ED
        DB 0CH, 04H, 0DH, 0F1H, 09H, 0FAH, 44H, 0F1H / 3F5
        DB 09H, 0FAH, 0F1H        / 3FD


/ PAGE 4H
L400,   FIM 0P 28H                / 400  20 28
L402,   JCN TZ L406               / 402  11 06
        JMS KEYSCAN               / 404  50 B0
L406,   FIM 3P 20H                / 406  26 20
        FIM 4P 10H                / 408  28 10
        FIN 1P                    / 40A  32
        CLB                       / 40B  F0
        JMS L450                  / 40C  54 50
L40E,   ISZ 1 L411                / 40E  71 11
        INC 0                     / 410  60
L411,   JCN AZ L402               / 411  14 02
        TCC                       / 413  F7
        JCN AZ L40E               / 414  14 0E
        FIN 0P                    / 416  30
        JUN L402                  / 417  44 02
        NOP                       / 419  00
        NOP                       / 41A  00
        NOP                       / 41B  00
        NOP                       / 41C  00
        NOP                       / 41D  00
        NOP                       / 41E  00
        NOP                       / 41F  00
        NOP                       / 420  00
        NOP                       / 421  00
        NOP                       / 422  00
        NOP                       / 423  00
        NOP                       / 424  00
        NOP                       / 425  00
        NOP                       / 426  00
        NOP                       / 427  00

/ DATA 428H-446H - pseudo code of the square root
        DB 51H, 0A7H, 53H, 61H, 3EH, 65H, 63H, 44H / 428
        DB 9CH, 5BH, 55H, 6AH, 36H, 58H, 7AH, 5DH / 430
        DB 41H, 5FH, 85H, 57H, 98H, 35H, 0A9H, 5BH / 438
        DB 9FH, 7AH, 96H, 36H, 59H, 93H, 2EH / 440

        NOP                       / 447  00
        NOP                       / 448  00
        NOP                       / 449  00
        NOP                       / 44A  00
        NOP                       / 44B  00
        NOP                       / 44C  00
        NOP                       / 44D  00
        NOP                       / 44E  00
        NOP                       / 44F  00
L450,   JIN 1P                    / 450  33
        JUN L1FE                  / 451  41 FE
        JUN L148                  / 453  41 48
        JUN L14A                  / 455  41 4A
        INC 8                     / 457  68
        INC 8                     / 458  68
        JUN L153                  / 459  41 53
        JUN L104                  / 45B  41 04
        JUN L134                  / 45D  41 34
        JUN L121                  / 45F  41 21
        JUN NUMEMPTY              / 461  41 A2
        JUN L19A                  / 463  41 9A
        XCH 13                    / 465  BD
        SRC 4P                    / 466  29
        RD1                       / 467  ED
        XCH 11                    / 468  BB
        BBL 0                     / 469  C0
        FIM 7P 6DH                / 46A  2E 6D
        LD 11                     / 46C  AB
        XCH 7                     / 46D  B7
        XCH 10                    / 46E  BA
        RAR                       / 46F  F6
        LD 11                     / 470  AB
        RAR                       / 471  F6
        ADD 14                    / 472  8E
        XCH 11                    / 473  BB
        TCC                       / 474  F7
        XCH 10                    / 475  BA
        XCH 7                     / 476  B7
        RAR                       / 477  F6
        CMC                       / 478  F3
        BBL 1                     / 479  C1
        LD 15                     / 47A  AF
        XCH 9                     / 47B  B9
        STC                       / 47C  FA
L47D,   LDM 0                     / 47D  D0
        SRC 4P                    / 47E  29
        ADM                       / 47F  EB
        DAA                       / 480  FB
        WRM                       / 481  E0
        ISZ 9 L47D                / 482  79 7D
        BBL 0                     / 484  C0
        LD 15                     / 485  AF
        XCH 9                     / 486  B9
L487,   CMC                       / 487  F3
        SRC 4P                    / 488  29
        RDM                       / 489  E9
        SUB 7                     / 48A  97
        JCN C1 L48E               / 48B  12 8E
        LDM 9                     / 48D  D9
L48E,   WRM                       / 48E  E0
        ISZ 9 L487                / 48F  79 87
        CLB                       / 491  F0
        BBL 0                     / 492  C0
        ISZ 11 L496               / 493  7B 96
        INC 10                    / 495  6A
L496,   STC                       / 496  FA
        BBL 1                     / 497  C1
        LD 15                     / 498  AF
        DAC                       / 499  F8
        XCH 15                    / 49A  BF
        BBL 1                     / 49B  C1
        JUN KBUFPOP               / 49C  41 5F
        NOP                       / 49E  00
        SRC 3P                    / 49F  27
        WR2                       / 4A0  E6
        FIM 0P 40H                / 4A1  20 40
        FIM 3P 00H                / 4A3  26 00
        JUN ENGINE                / 4A5  40 4B
        JUN L102                  / 4A7  41 02
        JUN L104                  / 4A9  41 04  second byte (4AAH) suspected damaged in the recovered ROM; kept as recovered
        NOP                       / 4AB  00
        NOP                       / 4AC  00
        NOP                       / 4AD  00
        NOP                       / 4AE  00
        NOP                       / 4AF  00
        NOP                       / 4B0  00
        NOP                       / 4B1  00
        NOP                       / 4B2  00
        NOP                       / 4B3  00
        NOP                       / 4B4  00
        NOP                       / 4B5  00
        NOP                       / 4B6  00
        NOP                       / 4B7  00
        NOP                       / 4B8  00
        NOP                       / 4B9  00
        NOP                       / 4BA  00
        NOP                       / 4BB  00
        NOP                       / 4BC  00
        NOP                       / 4BD  00
        NOP                       / 4BE  00
        NOP                       / 4BF  00
        NOP                       / 4C0  00
        NOP                       / 4C1  00
        NOP                       / 4C2  00
        NOP                       / 4C3  00
        NOP                       / 4C4  00
        NOP                       / 4C5  00
        NOP                       / 4C6  00
        NOP                       / 4C7  00
        NOP                       / 4C8  00
        NOP                       / 4C9  00
        NOP                       / 4CA  00
        NOP                       / 4CB  00
        NOP                       / 4CC  00
        NOP                       / 4CD  00
        NOP                       / 4CE  00
        NOP                       / 4CF  00
        NOP                       / 4D0  00
        NOP                       / 4D1  00
        NOP                       / 4D2  00
        NOP                       / 4D3  00
        NOP                       / 4D4  00
        NOP                       / 4D5  00
        NOP                       / 4D6  00
        NOP                       / 4D7  00
        NOP                       / 4D8  00
        NOP                       / 4D9  00
        NOP                       / 4DA  00
        NOP                       / 4DB  00
        NOP                       / 4DC  00
        NOP                       / 4DD  00
        NOP                       / 4DE  00
        NOP                       / 4DF  00
        NOP                       / 4E0  00
        NOP                       / 4E1  00
        NOP                       / 4E2  00
        NOP                       / 4E3  00
        NOP                       / 4E4  00
        NOP                       / 4E5  00
        NOP                       / 4E6  00
        NOP                       / 4E7  00
        NOP                       / 4E8  00
        NOP                       / 4E9  00
        NOP                       / 4EA  00
        NOP                       / 4EB  00
        NOP                       / 4EC  00
        NOP                       / 4ED  00
        NOP                       / 4EE  00
        NOP                       / 4EF  00
        NOP                       / 4F0  00
        NOP                       / 4F1  00
        NOP                       / 4F2  00
        NOP                       / 4F3  00
        NOP                       / 4F4  00
        NOP                       / 4F5  00
        NOP                       / 4F6  00
        NOP                       / 4F7  00
        NOP                       / 4F8  00
        NOP                       / 4F9  00
        NOP                       / 4FA  00
        NOP                       / 4FB  00
        NOP                       / 4FC  00
        NOP                       / 4FD  00
        NOP                       / 4FE  00
        NOP                       / 4FF  00
