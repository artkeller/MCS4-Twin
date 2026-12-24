/ ====================================================================
/  SOROBAN+ PHASE 1 - THE INTERPRETER AS A CALCULATOR WOULD BE BUILT
/  AROUND IT FROM THE START (docs/SOROBAN_PLUS.md)
/
/  NOT A CALCULATOR YET: THE SKELETON AND ITS MEASUREMENT. THE SAME
/  DIVISION CORE (FIFTEEN QUOTIENT DIGITS, RESTORING) THREE TIMES:
/    NDIV   4004 CODE
/    SDF    SOROBAN+ BYTE CODE, FINE (ONE INSTRUCTION PER STEP)
/    SDM    SOROBAN+ BYTE CODE, MEDIUM (ONE INSTRUCTION PER INNER LOOP)
/  ALL THREE USE THE SAME PRIMITIVES, SO THE DIFFERENCE IS THE METHOD.
/
/  WHAT IS NEW AGAINST CALC7-10E/S (docs/SOROBAN.md):
/    - THE PSEUDO IP IS R0 R1, AS IN BUSICOM'S 141-PF. THE FETCH IS
/      FIN, ISZ, JUN - NO RAM.
/    - FAMILIES: THE REGISTER IS THE LOW NIBBLE OF THE OPCODE. A
/      FAMILY ENTERS AT ITS LABEL, RUNS OVER ONE NOP PER REGISTER INTO
/      ITS BODY, AND THE BODY READS THE REGISTER FROM R3 (THE OPCODE IS
/      STILL IN R2 R3 AFTER JIN). ONE BYTE PER REGISTER INSTEAD OF A
/      ROUTINE PER REGISTER.
/    - THE PRIMITIVES TAKE THEIR REGISTERS IN 1P AND 2P; 0P BELONGS TO
/      THE INTERPRETER.
/
/  VERSION  P1V3R70          MAGIC  MCS4TWIN-P1V3R70-20261220
/  ID       P=MCS4TWIN O=SECON-TC
/  (C) 2026 THOMAS WALLOSCHKE, SECON TRUST CONSULT
/
/  REGISTERS OF THE 4004
/    0P        PSEUDO IP (BYTE CODE IN ROM 15)
/    1P 2P     RAM POINTERS OF THE PRIMITIVES (REGISTER NUMBER, CHARACTER)
/    R2 R3     ALSO THE OPCODE, FROM THE FETCH UNTIL THE ROUTINE USES IT
/    R6 R7     COUNTER AND DIGIT OF THE PRIMITIVES
/    R10       TURNS (DJN), R11 THE DIGIT COUNTED (K)
/  SUBROUTINE LEVELS: CALLER 0, THE BYTE CODE AND ITS ROUTINES 1, THE
/  PRIMITIVES 2 - ONE LEVEL LEFT FOR THE CALCULATOR.
/ ====================================================================
A    = 80                   / REGISTER NUMBER * 16, FOR FIM
B    = 96
C    = 112
D    = 128

        ORG 0
NDIVE,  JUN NDIV            / 4004 CODE
SDFE,   FIM 0P <SBDF        / BYTE CODE, FINE
        JUN SBF
SDME,   FIM 0P <SBDM        / BYTE CODE, MEDIUM
        JUN SBF

        ORG 256
/ --------------------------------------------------------------------
/  PRIMITIVES: REGISTER IN 1P (AND 2P), 16 CHARACTERS. THE POINTERS
/  COME BACK UNCHANGED (THE CHARACTER WRAPS FROM 15 TO 0).
/ --------------------------------------------------------------------
PCLR,   LDM 0               / (1P) = 0
        XCH 6
PC1,    SRC 1P
        CLB
        WRM
        INC 3
        ISZ 6 PC1
        BBL 0
PSUB,   LDM 0               / (1P) = (1P) - (2P); CY = 1 IF NO BORROW
        XCH 6
        STC
PS1,    TCS
        SRC 2P
        SBM
        CLC
        SRC 1P
        ADM
        DAA
        WRM
        INC 3
        INC 5
        ISZ 6 PS1
        BBL 0
PADD,   LDM 0               / (1P) = (1P) + (2P)
        XCH 6
        CLC
PA1,    SRC 2P
        RDM
        SRC 1P
        ADM
        DAA
        WRM
        INC 3
        INC 5
        ISZ 6 PA1
        BBL 0
PSHL,   CLB                 / (1P) = (1P) * 10; R7 = THE DIGIT LEAVING
        XCH 7
PSHLD,  LDM 0               / (1P) = (1P) * 10 + R7; R7 = THE DIGIT LEAVING
        XCH 6
PH1,    SRC 1P
        RDM
        XCH 7
        WRM
        INC 3
        ISZ 6 PH1
        BBL 0

/ --------------------------------------------------------------------
/  NDIV - THE DIVISION CORE IN 4004 CODE: C = A / B, FIFTEEN DIGITS,
/  A THE REST. SUBTRACT B AS LONG AS IT GOES, COUNT, RESTORE, SHIFT.
/ --------------------------------------------------------------------
NDIV,   FIM 1P C
        JMS PCLR
        LDM 1
        XCH 10              / FIFTEEN TURNS
ND1,    FIM 2P B
        CLB
        XCH 11
ND2,    FIM 1P A
        JMS PSUB
        JCN CZ ND3
        INC 11
        JUN ND2
ND3,    FIM 1P A
        JMS PADD            / ONE TOO MANY - RESTORE
        LD 11
        XCH 7
        FIM 1P C
        JMS PSHLD           / THE DIGIT ENTERS THE QUOTIENT
        FIM 1P A
        JMS PSHL
        ISZ 10 ND1
        BBL 0

/ --------------------------------------------------------------------
/  THE DISPATCH PAGE. EACH ROW OF 16 BYTES HOLDS ONE FAMILY: ITS
/  ENTRIES AT ROW + REGISTER (A NOP EACH), THEN ITS BODY. THE BYTES
/  BEFORE THE FIRST ENTRY TAKE SMALL ROUTINES.
/ --------------------------------------------------------------------
        ORG 1792
R_CLRK, CLB                 / K = 0
        XCH 11
        JUN SBF
SBD,    JIN 1P              / DISPATCH: THE OPCODE IS THE ADDRESS
FCLR,   NOP                 / CLR A
        NOP                 / CLR B
        NOP                 / CLR C
        LD 3                / CLR D, AND THE BODY: 1P = THE REGISTER
        XCH 2
        CLB
        XCH 3
        JMS PCLR
        JUN SBF

        ORG 1808
R_INCK, INC 11              / K = K + 1
        JUN SBF
R_END,  BBL 0               / BACK TO THE CALLER OF THE BYTE CODE
        NOP                 / (FREE)
FSHL,   NOP                 / SHL A
        NOP                 / SHL B
        NOP                 / SHL C
        LD 3                / SHL D: R * 10
        XCH 2
        CLB
        XCH 3
        JMS PSHL
        JUN SBF

        ORG 1824
R_CNT15, LDM 1              / R10: FIFTEEN TURNS
        XCH 10
        JUN SBF
        NOP                 / (FREE)
        NOP                 / (FREE)
FSUB,   NOP                 / SUB B   A = A - R, CY = 1 IF NO BORROW
        NOP                 / SUB C
        LD 3                / SUB D
        XCH 4
        CLB
        XCH 5
        FIM 1P A
        JMS PSUB
        JUN SBF

        ORG 1846
FADD,   NOP                 / ADD B   A = A + R
        NOP                 / ADD C
        LD 3                / ADD D
        XCH 4
        CLB
        XCH 5
        FIM 1P A
        JMS PADD
        JUN SBF

        ORG 1861
FSHLK,  NOP                 / SHLK A  R = R * 10 + K
        NOP                 / SHLK B
        NOP                 / SHLK C
        LD 11               / SHLK D
        XCH 7
        LD 3
        XCH 2
        CLB
        XCH 3
        JMS PSHLD
        JUN SBF

        ORG 1878
FCSUB,  NOP                 / CSUB B  K = HOW OFTEN R FITS INTO A, A = THE REST
        NOP                 / CSUB C
        LD 3                / CSUB D
        XCH 4
        CLB
        XCH 5
        CLB
        XCH 11
CS1,    FIM 1P A
        JMS PSUB
        JCN CZ CS2
        INC 11
        JUN CS1
CS2,    FIM 1P A
        JMS PADD            / ONE TOO MANY - RESTORE
        JUN SBF

/  BRANCHES: THE TARGET IS THE NEXT BYTE (IN ROM 15)
R_JNC,  JCN CZ R_JMP        / CY = 0: TAKEN
        JUN SBSKIP
R_DJN,  ISZ 10 R_JMP        / R10 + 1, TAKEN UNLESS IT WRAPS TO 0
        JUN SBSKIP
R_JMP,  JUN SBTAKE

/ --------------------------------------------------------------------
/  THE INTERPRETER (ROM 15): THE IP IS R0 R1.
/ --------------------------------------------------------------------
        ORG 3840
SBF,    FIN 1P              / R2 R3 = THE OPCODE
        ISZ 1 SBF1          / IP + 1
        INC 0
SBF1,   JUN SBD
SBTAKE, FIN 0P              / BRANCH TAKEN: THE IP IS THE TARGET BYTE
        JUN SBF
SBSKIP, ISZ 1 SBF           / NOT TAKEN: OVER THE TARGET BYTE
        INC 0
        JUN SBF

        OP CLR #        = FCLR          / R = 0
        OP SHL #        = FSHL          / R = R * 10
        OP SUB #        = FSUB          / A = A - R, CY = 1 IF NO BORROW
        OP ADD #        = FADD          / A = A + R
        OP SHLK #       = FSHLK         / R = R * 10 + K
        OP CSUB #       = FCSUB         / K = HOW OFTEN R FITS INTO A
        OP CLR K        = R_CLRK
        OP INC K        = R_INCK
        OP CNT 15       = R_CNT15
        OP JNC @        = R_JNC
        OP JMP @        = R_JMP
        OP DJN @        = R_DJN
        OP END          = R_END

        VM SOROBAN
/  FINE: ONE INSTRUCTION PER STEP
SBDF,   CLR C
        CNT 15
F1,     CLR K
F2,     SUB B
        JNC F3
        INC K
        JMP F2
F3,     ADD B               / ONE TOO MANY - RESTORE
        SHLK C
        SHL A
        DJN F1
        END

/  MEDIUM: ONE INSTRUCTION PER INNER LOOP
SBDM,   CLR C
        CNT 15
M1,     CSUB B
        SHLK C
        SHL A
        DJN M1
        END
        VM OFF
