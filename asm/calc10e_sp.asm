/ ====================================================================
/  CALC7-10E/S+ - CALC7-10E WITH THE SOROBAN+ INTERPRETER PLANNED IN
/
/  THE SAME CALCULATOR AS CALC7-10E (asm/calc10e.asm), KEY FOR KEY AND
/  DIGIT FOR DIGIT, ON THE SAME BOARD. WHAT IS DIFFERENT
/  (docs/SOROBAN_PLUS.md):
/    - R0 R1 ARE THE PSEUDO IP OF THE BYTE CODE, AS IN THE 141-PF. NO
/      CODE THAT THE BYTE CODE REACHES TOUCHES THEM.
/    - THE PRIMITIVES TAKE THEIR REGISTERS IN 1P AND 2P (CALC7-10E: 0P,
/      1P, 2P); SUBTRACTION IS IN PLACE.
/    - THE ARITHMETIC - ROOT, DIVISION, MULTIPLICATION, ADDITION,
/      SUBTRACTION - IS SOROBAN+ BYTE CODE (ROM 15), ITS ROUTINES IN THE
/      DISPATCH PAGE (ROM 7) AS FAMILIES, THE LONG ONES IN ROM 5 AND 6.
/  EVERYTHING ELSE IS THE 4004 CODE OF CALC7-10E, PORTED TO THE NEW
/  PRIMITIVES. PHASE 3 OF SOROBAN+: tests/test_sbplus.py.
/
/  CALC7-10E - TEN DIGIT SCIENTIFIC CALCULATOR, REVERSE POLISH NOTATION
/
/  VERSION  P1V3R67          MAGIC  MCS4TWIN-P1V3R67-20261220
/  ID       P=MCS4TWIN O=SECON-TC
/  (C) 2026 THOMAS WALLOSCHKE, SECON TRUST CONSULT
/
/  CPU      4004
/  ROM      UP TO 16 X 4001 (PROGRAM, PORTS OF ROM 0-3 USED)
/  RAM      4 X 4002   (16 REGISTERS OF 16 DIGITS + 4 STATUS CHARACTERS)
/  I/O      2 X 4003   CASCADED, 20 STAGES (DIGIT SELECT, KEYBOARD COLUMNS)
/  DISPLAY  14 SEVEN SEGMENT LED DIGITS, RED, MULTIPLEXED:
/           SIGN, 10 MANTISSA DIGITS, EXPONENT SIGN, 2 EXPONENT DIGITS.
/           EVERY DIGIT HAS A DECIMAL POINT.
/  KEYBOARD 32 POSITIONS IN AN 8 X 4 MATRIX, 31 KEYS USED
/  SWITCH   ROUNDING: GUARD DIGITS (STANDARD) OR TEN DIGITS ONLY
/
/  NUMBERS  MANTISSA OF 13 DIGITS: 10 SHOWN + 3 GUARD DIGITS, AND A
/           DECIMAL EXPONENT -99 TO +99. EVERY RESULT IS ROUNDED HALF UP
/           TO 13 DIGITS. WITH THE SWITCH ON "10 DIGITS" EVERY RESULT IS
/           ROUNDED TO 10 DIGITS INSTEAD, AS POCKET CALCULATORS OF THE
/           1970S DID WITHOUT GUARD DIGITS: THEN 1 / 3 * 3 = .9999999999.
/
/  OPERATION (REVERSE POLISH NOTATION, STACK X Y Z T)
/    DIGITS, POINT, CHS, EEX  KEY IN A NUMBER INTO X. THE FIRST DIGIT
/                       LIFTS THE STACK, UNLESS ENTER OR CLX CAME BEFORE.
/    ENTER              T = Z, Z = Y, Y = X. THE NEXT NUMBER REPLACES X.
/    + - X /            X = Y (OP) X, THE STACK DROPS: Y = Z, Z = T.
/    1/X  SQRT  X^2     X = F(X).  LASTX HOLDS X BEFORE EVERY OPERATION.
/    X<>Y  RDN  LASTX   EXCHANGE, ROLL DOWN, RECALL LAST X.
/    STO N  RCL N       STORE X IN / RECALL X FROM MEMORY N = 0-3.
/    FIX N  SCI N  STD  DISPLAY: N DECIMALS, SCIENTIFIC, ALL DIGITS.
/    CLX  CLR           CLEAR X, CLEAR THE STACK AND LAST X.
/    AFTER AN ERROR THE DISPLAY SHOWS "ERROR". THE NEXT KEY CLEARS IT;
/    THE STACK IS AS BEFORE THE FAILED OPERATION.
/
/  PORT ASSIGNMENT
/    ROM 0 PORT (OUT)  BIT 0  CP    SHIFT CLOCK OF BOTH 4003
/                      BIT 1  DATA  SERIAL DATA INTO THE FIRST 4003
/                      BIT 2  EN    OUTPUT ENABLE OF THE 4003 = DISPLAY ON
/    ROM 1 PORT (IN)   BIT 0-3      KEYBOARD ROWS 0-3
/    ROM 2 PORT (OUT)  BIT 0-3      SEGMENTS E, F, G, DECIMAL POINT
/    ROM 3 PORT (IN)   BIT 0        SWITCH: 1 = TEN DIGITS ONLY
/    RAM 0 PORT (OUT)  BIT 0-3      SEGMENTS A, B, C, D
/    4003 Q0-Q13       DIGIT DRIVERS, Q0 = RIGHTMOST DIGIT (EXPONENT UNITS),
/                      Q13 = MANTISSA SIGN.  Q0-Q7 ALSO KEYBOARD COLUMNS.
/
/  KEYS (COLUMN, ROW)
/    COLUMN 0  0 1 2 3          COLUMN 4  +   -    X      /
/    COLUMN 1  4 5 6 7          COLUMN 5  X<>Y RDN LASTX  1/X
/    COLUMN 2  8 9 . CHS        COLUMN 6  SQRT X^2 STO    RCL
/    COLUMN 3  EEX ENTER CLX CLR  COLUMN 7  FIX SCI STD   (FREE)
/
/  NUMBER REGISTER
/    CHARACTERS 0-12   MANTISSA, CHARACTER 12 = FIRST DIGIT (NOT ZERO
/                      UNLESS THE NUMBER IS ZERO), DECIMAL POINT AFTER IT
/    CHARACTERS 13-15  ZERO. USED FOR CARRIES DURING A CALCULATION.
/    STATUS 0          SIGN, 1 = NEGATIVE
/    STATUS 1, 2       EXPONENT + 128 (BINARY, HIGH, LOW), 29 TO 227
/    ZERO IS +0 WITH STATUS 1, 2 = 128.
/
/  RAM ASSIGNMENT (BANK 0)
/    4002 NO. 0   X Y Z T       THE STACK
/    4002 NO. 1   L A B C       LAST X, WORK REGISTERS OF THE ARITHMETIC
/    4002 NO. 2   D DSP ENT FLG WORK, DISPLAY BUFFER, ENTRY, FLAGS
/    4002 NO. 3   M0 M1 M2 M3   MEMORIES
/  DSP  CHARACTERS 0-13 CODE OF EACH DIGIT (0 = RIGHTMOST), CHARACTER 14
/       POSITION OF THE DECIMAL POINT (15 = NONE)
/  ENT  CHARACTERS 12-3 THE DIGITS TYPED, FIRST AT 12; 14, 13 EXPONENT
/       TENS AND UNITS. STATUS 0 SIGN, STATUS 1 SIGN OF THE EXPONENT.
/  FLG  STATUS 0 STACK LIFT ENABLED, 1 ENTRY STATE (0 NONE, 1 MANTISSA,
/       2 EXPONENT), 2 ERROR, 3 DEBOUNCE COUNTER.
/       CHARACTER 0 PREFIX (1 STO, 2 RCL, 3 FIX, 4 SCI), 1 DISPLAY MODE
/       (0 STD, 1 FIX, 2 SCI), 2 DECIMALS N, 3 SWITCH, 4 POINT TYPED,
/       5 DIGITS BEFORE THE POINT, 6 DIGITS TYPED, 8 SAVED KEY.
/
/  DISPLAY CODES  0-9 DIGITS, 10 BLANK, 11 MINUS, 12 E, 13 R, 14 O
/
/  REGISTERS OF THE 4004
/    0P 1P 2P   RAM POINTERS (REGISTER NUMBER, CHARACTER)
/    R6 R7      COUNTER AND DIGIT OF THE PRIMITIVES
/    R8 R9      ROUNDING DIGIT AND THE ONE BELOW IT
/    R13-R15    WORKING EXPONENT W = EXPONENT + 256 (12 BITS)
/
/  SUBROUTINE LEVELS (THE 4004 HOLDS THREE RETURN ADDRESSES)
/    LEVEL 1  SCAN, FMT, ENTCV, FADD, FSUB, FMUL, FDIV, FSQRT, PUSH, DROP
/    LEVEL 2  FIN, RND, AND ANY PRIMITIVE
/    LEVEL 3  PRIMITIVES: SHL, SHLD, SHR, CLR, COPY, ISZR, BADD, BSUB,
/             INCK, WLD, WAD, WSB, WINC, WDEC, WST. THEY CALL NOTHING.
/ ====================================================================

X    = 0                    / REGISTER NUMBER * 16, FOR FIM
Y    = 16
Z    = 32
T    = 48
L    = 64
A    = 80
B    = 96
C    = 112
D    = 128
DSP  = 144
ENT  = 160
FLG  = 176
M0   = 192
ROM1 = 16                   / SRC FOR THE PORT OF ROM 1 (AND RAM 0)
ROM2 = 32                   / SRC FOR THE PORT OF ROM 2
ROM3 = 48                   / SRC FOR THE PORT OF ROM 3
KEYS = 0                    / SOROBAN+: THE KEYS + - X / 1/X SQRT X^2 X<>Y RDN LASTX
                            / ENTER CLX STD AS 4004 CODE (0, THE SMALLER) OR AS BYTE
                            / CODE (1, 88 BYTES MORE) - MEASURED: docs/SOROBAN_PLUS.md
TICK = 1                    / SOROBAN+: EVERY BYTE CODE INSTRUCTION GIVES ONE STEP TO THE
                            / DISPLAY AND THE KEYBOARD (1) - THE DISPLAY STAYS LIT AND A
                            / KEY TYPED DURING A CALCULATION IS KEPT - OR NOT (0).
                            / WITH KEYS = 0 ONLY (THEY SHARE FLG 13).
DEBN = 4                    / IDLE SCANS BEFORE THE NEXT KEY IS ACCEPTED
SCI  = 0                    / CALC7-10SC: LN AND E^X BY PSEUDO DIVISION (docs/CALC7_10SC.md);
                            / NEEDS KEYS = 0

        ORG 0

/ --------------------------------------------------------------------
/  POWER ON
/ --------------------------------------------------------------------
START,  FIM 1P FLG
        JMS CLR
        FIM 0P FLG
        SRC 0P
        CLB
        WR0                 / LIFT OFF
        WR1                 / NO ENTRY
        WR2                 / NO ERROR
        WR3                 / DEBOUNCE COUNTER 0
        JMS CLRALL
        FIM 1P M0
        JMS CLR
        FIM 1P M0+16
        JMS CLR
        FIM 1P M0+32
        JMS CLR
        FIM 1P M0+48
        JMS CLR
        JUN UPD

/ --------------------------------------------------------------------
/  MAIN LOOP - LIGHT THE FOURTEEN DIGITS, READ THE KEYBOARD, DEBOUNCE
/ --------------------------------------------------------------------
        IF TICK = 1
MAIN,   FIM 0P FLG+11       / A KEY KEPT DURING A CALCULATION?
        SRC 0P
        RDM
        JCN AZ MN1          / 0: NONE - SCAN AS USUAL
        IAC
        JCN AZ MN1          / 15: BLOCKED - SCAN AS USUAL
        JUN MKEPT           / 1 OR 2: THE KEY KEPT
MN1,    JMS SCAN
        ELSE
MAIN,   JMS SCAN            / R10 = KEY CODE, R11 = 1 OR 2 IF A KEY IS DOWN
        ENDIF
        FIM 0P FLG
        SRC 0P
        RD3                 / DEBOUNCE COUNTER
        XCH 9
        LD 11
        JCN AZ NOKEY
        LDM DEBN
        WR3                 / RELOAD THE DEBOUNCE COUNTER
        LD 9
        JCN AN MAIN         / KEY WAS ALREADY DOWN - IGNORE
        JUN KEY
NOKEY,  LD 9
        JCN AZ MAIN
        DAC                 / COUNT ONE IDLE SCAN
        WR3
        JUN MAIN

/  UPD - AFTER A KEY: PREPARE THE DISPLAY BUFFER, THEN SCAN ON
UPD,    JMS FMT
        JUN MAIN

/ --------------------------------------------------------------------
/  KEY - NEW KEY. R11 = 1: COLUMNS 0-3, R11 = 2: COLUMNS 4-7,
/  R10 = 4 * (COLUMN MOD 4) + ROW. ENTERED BY JUMP FROM MAIN.
/ --------------------------------------------------------------------
        IF TICK = 1
MKEPT,  FIM 0P FLG+11       / THE KEY KEPT BY TICK BECOMES THE NEW KEY
        SRC 0P
        RDM
        XCH 11              / R11 = ITS TABLE
        FIM 0P FLG+10
        SRC 0P
        RDM
        XCH 10              / R10 = ITS CODE
        FIM 0P FLG
        SRC 0P
        LDM DEBN
        WR3                 / IT MAY STILL BE DOWN: DEBOUNCE
KEY,    FIM 0P FLG+11       / TICK KEEPS NO KEY UNTIL THIS ONE IS UP
        SRC 0P
        LDM 15
        WRM
        FIM 0P FLG+13
        SRC 0P
        LDM 1
        WRM
        FIM 0P ROM3
        ELSE
KEY,    FIM 0P ROM3
        ENDIF
        SRC 0P
        RDR                 / THE SWITCH
        RAR
        TCC
        XCH 12
        FIM 0P FLG+3
        SRC 0P
        LD 12
        WRM
        FIM 0P FLG
        SRC 0P
        RD2
        JCN AZ KY1
        CLB
        WR2                 / AFTER AN ERROR A KEY ONLY CLEARS IT
        WRM                 / AND ANY PREFIX
        JUN UPD
KY1,    RDM                 / PREFIX STO RCL FIX SCI PENDING ?
        JCN AZ KY3
        XCH 12              / R12 = PREFIX
        CLB
        WRM                 / THE PREFIX IS USED UP BY ANY KEY
        LD 11
        DAC
        JCN AN KY3          / COLUMNS 4-7 - NO DIGIT
        LDM 9
        CLC
        SUB 10
        JCN CZ KY3          / CODE ABOVE 9 - NO DIGIT
        JUN PFX
KY3,    LD 10
        CLC
        RAL
        XCH 5               / R4R5 = 2 * CODE: OFFSET IN THE JUMP TABLE
        TCC
        XCH 4
        LD 11
        DAC
        DAC
        JCN AN KY4          / COLUMNS 0-3: FIRST TABLE
        INC 4
        INC 4               / COLUMNS 4-7: SECOND TABLE, 32 BYTES LATER
        IF SCI = 1
KY4,    JUN FSEL            / CALC7-10SC: AFTER F, THE GOLD FUNCTIONS
        ELSE
KY4,    JUN JDISP
        ENDIF

/ --------------------------------------------------------------------
/  DIGIT - DIGIT KEY, DIGIT IN R10
/ --------------------------------------------------------------------
DIGIT,  JMS BEGIN           / START AN ENTRY IF NONE IS RUNNING
        FIM 0P FLG
        SRC 0P
        RD1
        DAC
        DAC
        JCN AZ DGEXP        / ENTRY STATE 2 - EXPONENT DIGIT
        FIM 0P FLG+6
        SRC 0P
        RDM
        XCH 9               / R9 = DIGITS TYPED
        LDM 9
        CLC
        SUB 9
        JCN CZ DGX          / TEN DIGITS ALREADY - IGNORE
        LD 9
        JCN AN DG1
        LD 10
        JCN AN DG1
        FIM 0P FLG+4
        SRC 0P
        RDM
        JCN AZ DGX          / LEADING ZERO BEFORE THE POINT - NOTHING CHANGES
DG1,    LDM 12
        CLC
        SUB 9
        XCH 1               / CHARACTER 12 - DIGITS TYPED
        LDM 10              / REGISTER ENT
        XCH 0
        SRC 0P
        LD 10
        WRM                 / THE DIGIT
        FIM 0P FLG+6
        SRC 0P
        LD 9
        IAC
        WRM                 / ONE MORE DIGIT
        XCH 9
        FIM 0P FLG+4
        SRC 0P
        RDM
        JCN AN DGX          / AFTER THE POINT
        INC 1               / CHARACTER 5: DIGITS BEFORE THE POINT
        SRC 0P
        LD 9
        WRM
DGX,    JUN UPD
DGEXP,  FIM 0P ENT+13       / EXPONENT: THE UNITS BECOME THE TENS
        SRC 0P
        RDM
        INC 1
        SRC 0P
        WRM
        FIM 0P ENT+13
        SRC 0P
        LD 10
        WRM
        JUN UPD

        ORG 2560

/ --------------------------------------------------------------------
/  POINT - DECIMAL POINT.  EEX - ENTER EXPONENT.  CHS - CHANGE SIGN.
/ --------------------------------------------------------------------
POINT,  JMS BEGIN
        FIM 0P FLG
        SRC 0P
        RD1
        DAC
        DAC
        JCN AZ PTX          / IN THE EXPONENT - IGNORE
        FIM 0P FLG+4
        SRC 0P
        LDM 1
        WRM                 / POINT TYPED (A SECOND ONE CHANGES NOTHING)
PTX,    JUN UPD
EEX,    JMS BEGIN
        FIM 0P FLG
        SRC 0P
        RD1
        DAC
        DAC
        JCN AZ PTX          / ALREADY IN THE EXPONENT
        LDM 2
        WR1                 / NOW THE EXPONENT
        FIM 0P FLG+6
        SRC 0P
        RDM
        JCN AN PTX          / DIGITS WERE TYPED
        LDM 1
        WRM                 / NONE: THE MANTISSA IS 1
        FIM 0P FLG+5
        SRC 0P
        LDM 1
        WRM
        FIM 0P ENT+12
        SRC 0P
        LDM 1
        WRM
        JUN UPD
CHS,    FIM 0P FLG
        SRC 0P
        RD1
        JCN AZ CHX          / NO ENTRY - CHANGE THE SIGN OF X
        DAC
        FIM 0P ENT
        SRC 0P
        JCN AZ CHM
        RD1                 / SIGN OF THE EXPONENT
        CMA
        RAR
        TCC
        WR1
        JUN UPD
CHM,    RD0                 / SIGN OF THE MANTISSA
        CMA
        RAR
        TCC
        WR0
        JUN UPD
CHX,    FIM 1P X
        JMS ISZR
        JCN AN PTX          / ZERO HAS NO SIGN
        FIM 0P X
        SRC 0P
        RD0
        CMA
        RAR
        TCC
        WR0
        JUN UPD

/ --------------------------------------------------------------------
/  ENTER, CLX, CLR
/ --------------------------------------------------------------------
        IF KEYS = 1
ENTER,  FIM 0P <KENTR
        JUN SBF
CLX,    FIM 0P <KCLX
        JUN SBF
        ELSE
ENTER,  JMS ENTCV
        JMS ERRQ
        JCN AN ENX
        JMS PUSH
        FIM 0P FLG
        SRC 0P
        CLB
        WR0                 / THE NEXT NUMBER REPLACES X
ENX,    JUN UPD
CLX,    FIM 1P X
        JMS CLR
        FIM 0P FLG
        SRC 0P
        CLB
        WR0                 / LIFT OFF
        WR1                 / ENTRY ABANDONED
        JUN UPD
        ENDIF
CLRK,   JMS CLRALL
        JUN UPD

        ORG 256

/ --------------------------------------------------------------------
/  SEGMENT TABLE, READ BY FIN. MUST START AT THE BEGINNING OF THE PAGE
/  THAT HOLDS SCAN. HIGH NIBBLE: SEGMENTS G F E, LOW: D C B A.
/ --------------------------------------------------------------------
SEGT,   DB 3FH, 06H, 5BH, 4FH, 66H, 6DH, 7DH, 07H
        DB 7FH, 6FH, 00H, 40H, 79H, 50H, 5CH, 00H

/ --------------------------------------------------------------------
/  SCAN - ONE PASS OVER THE FOURTEEN DIGITS
/  FOR EVERY DIGIT: DISPLAY OFF, SHIFT THE 4003 CHAIN ONE STAGE, PUT THE
/  SEGMENTS OF THIS DIGIT ON THE TWO SEGMENT PORTS, DISPLAY ON, READ
/  THE KEYBOARD ROWS. A SINGLE ONE BIT WALKS FROM Q0 TO Q13.
/  RETURNS  R10 = 4 * (COLUMN MOD 4) + ROW
/           R11 = 0 NO KEY, 1 COLUMN 0-3, 2 COLUMN 4-7
/ --------------------------------------------------------------------
SCAN,   CLB
        XCH 11              / NO KEY FOUND YET
        FIM 1P DSP+14
        SRC 1P
        RDM
        XCH 12              / R12 = POSITION OF THE DECIMAL POINT
        FIM 1P DSP          / R3 = DIGIT POSITION
        FIM 2P ROM1         / ROWS IN, SEGMENTS A-D OUT
        FIM 3P ROM2         / SEGMENTS E-G AND POINT OUT
        LDM 2
        XCH 13              / FOURTEEN POSITIONS
        LDM 2
        XCH 8               / FIRST SHIFT LOADS A ONE
        FIM 0P 0            / R0 = 0: ROM 0 PORT, FIN READS THIS PAGE
SC1,    SRC 0P
        LD 8
        WRR                 / DATA, CLOCK LOW, DISPLAY OFF
        IAC
        WRR                 / CLOCK HIGH - THE CHAIN SHIFTS
        CLB
        WRR                 / CLOCK LOW
        XCH 8               / ALL FURTHER SHIFTS LOAD A ZERO
        SRC 1P
        RDM                 / CODE OF THIS DIGIT
        XCH 1
        FIN 7P              / R14 = SEGMENTS G F E, R15 = D C B A
        LD 3
        CLC
        SUB 12
        JCN AN SC2          / NOT THE DECIMAL POINT POSITION
        LDM 8
        CLC
        ADD 14
        XCH 14              / DECIMAL POINT ON
SC2,    SRC 2P
        LD 15
        WMP                 / SEGMENTS A-D
        SRC 3P
        LD 14
        WRR                 / SEGMENTS E-G AND POINT
        SRC 0P
        LDM 4
        WRR                 / DISPLAY ON - THIS DIGIT LIGHTS
        SRC 2P
        RDR                 / KEYBOARD ROWS (Q0-Q7 ARE COLUMNS)
        JCN AZ SC3
        XCH 9
        LD 9
        KBP                 / ROW NUMBER 1-4, 15 IF TWO KEYS
        IAC
        JCN AZ SC3          / TWO KEYS DOWN - IGNORE
        DAC
        DAC
        XCH 9               / ROW 0-3
        LD 3                / POSITION = COLUMN
        CLC
        RAL
        RAL                 / 4 * COLUMN, CARRY IF COLUMN 4-7
        XCH 10
        TCC
        IAC
        XCH 11              / 1 OR 2
        LD 10
        CLC
        ADD 9
        XCH 10              / KEY CODE
SC3,    INC 3
        ISZ 13 SC1
        SRC 0P
        CLB
        WRR                 / DISPLAY OFF UNTIL THE NEXT PASS
        BBL 0


/ --------------------------------------------------------------------
/  PRIMITIVES - THEY CALL NOTHING. R0 = REGISTER NUMBER UNLESS STATED
/  OTHERWISE.
/ --------------------------------------------------------------------
/  SHL - REGISTER * 10, A ZERO ENTERS CHARACTER 0.  SHLD - R7 ENTERS.
/  R7 = THE DIGIT LEAVING CHARACTER 15.
SHL,    CLB
        XCH 7
SHLD,   CLB
        XCH 3
        LDM 0
        XCH 6
SHL1,   SRC 1P
        RDM
        XCH 7
        WRM
        INC 3
        ISZ 6 SHL1
        BBL 0
/  SHR - REGISTER / 10, A ZERO ENTERS CHARACTER 15. R7 = THE DIGIT
/  LEAVING CHARACTER 0.
SHR,    LDM 15
        XCH 3
        CLB
        XCH 7
        LDM 0
        XCH 6
SHR1,   SRC 1P
        RDM
        XCH 7
        WRM
        LD 3
        DAC
        XCH 3
        ISZ 6 SHR1
        BBL 0
/  CLR - 16 CHARACTERS 0, SIGN +, EXPONENT 128, STATUS 3 = 0
CLR,    CLB
        XCH 3
CL1,    SRC 1P
        CLB
        WRM
        ISZ 3 CL1
        WR0
        WR2
        WR3
        LDM 8
        WR1
        BBL 0
/  ISZR - BBL 1 IF ALL 16 CHARACTERS ARE ZERO, ELSE BBL 0
ISZR,   CLB
        XCH 3
        LDM 0
        XCH 6
IZ1,    SRC 1P
        RDM
        JCN AN IZ2
        INC 3
        ISZ 6 IZ1
        BBL 1
IZ2,    BBL 0

        ORG 512

/  COPY - REGISTER 1P TO REGISTER 2P: 16 CHARACTERS AND 4 STATUS
COPY,   CLB
        XCH 3
        CLB
        XCH 5
        LDM 0
        XCH 6
CP1,    SRC 1P
        RDM
        SRC 2P
        WRM
        INC 3
        INC 5
        ISZ 6 CP1
        SRC 1P
        RD0
        SRC 2P
        WR0
        SRC 1P
        RD1
        SRC 2P
        WR1
        SRC 1P
        RD2
        SRC 2P
        WR2
        SRC 1P
        RD3
        SRC 2P
        WR3
        BBL 0
/  BADD - (1P) = (1P) + (2P). R6 = 16 - NUMBER OF DIGITS.
BADD,   CLC
BADD1,  SRC 2P
        RDM
        SRC 1P
        ADM
        DAA
        WRM
        INC 3
        INC 5
        ISZ 6 BADD1
        BBL 0
/  BSUB - (1P) = (1P) - (2P), CARRY = 1 IF NO BORROW. BSUBB: WITH A
/  BORROW COMING IN. BCMP: THE SAME, ONLY THE CARRY (1P STAYS).
BSUBB,  CLC
        JUN BSUB1
BSUB,   STC
BSUB1,  TCS
        SRC 2P
        SBM
        CLC
        SRC 1P
        ADM
        DAA
        WRM
        INC 3
        INC 5
        ISZ 6 BSUB1
        BBL 0
BCMP,   STC
BC1,    TCS
        SRC 2P
        SBM
        CLC
        SRC 1P
        ADM
        DAA
        INC 3
        INC 5
        ISZ 6 BC1
        BBL 0

/  INCK - ADD ONE AT CHARACTER R3, CARRIES MOVE UP. R6 = 16 - NUMBER OF
/  CHARACTERS FROM R3 ON.
INCK,   STC
IK1,    SRC 1P
        LDM 0
        ADM
        DAA
        WRM
        INC 3
        ISZ 6 IK1
        BBL 0
/  WLD - W = EXPONENT FIELD OF THE REGISTER.  WAD - W = W + IT.
/  WSB - W = W - IT.  WST - IT = W - 128.  WINC, WDEC, W128.
WLD,    SRC 1P
        RD1
        XCH 14
        RD2
        XCH 15
        CLB
        XCH 13
        BBL 0
WAD,    SRC 1P
        RD2
        CLC
        ADD 15
        XCH 15
        RD1
        ADD 14
        XCH 14
        TCC
        ADD 13
        XCH 13
        BBL 0
WSB,    SRC 1P
        RD2
        CMA
        STC
        ADD 15
        XCH 15
        RD1
        CMA
        ADD 14
        XCH 14
        LDM 15
        ADD 13
        XCH 13
        BBL 0
WINC,   ISZ 15 WI1
        ISZ 14 WI1
        INC 13
WI1,    BBL 0
WDEC,   LD 15
        DAC
        XCH 15
        JCN CN WD1
        LD 14
        DAC
        XCH 14
        JCN CN WD1
        LD 13
        DAC
        XCH 13
WD1,    BBL 0
WST,    SRC 1P
        LD 15
        WR2
        LDM 8
        CLC
        ADD 14
        WR1
        BBL 0
W128,   LDM 8
        CLC
        ADD 14
        XCH 14
        TCC
        ADD 13
        XCH 13
        BBL 0
/  SGNX - R12 = SIGN OF A EXCLUSIVE OR SIGN OF B
SGNX,   FIM 1P A
        SRC 1P
        RD0
        XCH 12
        FIM 1P B
        SRC 1P
        RD0
        CLC
        ADD 12
        RAR
        TCC
        XCH 12
        BBL 0

        ORG 768

/ --------------------------------------------------------------------
/  FIN - FINISH A RESULT, AS IN CALC7-10E: REGISTER IN 1P, R8 R9 THE
/  DIGITS BELOW, W THE EXPONENT + 256. SHIFT OUT, NORMALIZE, ROUND HALF
/  UP TO 13 DIGITS (AND TO 10 WITH THE SWITCH), OVERFLOW AND UNDERFLOW.
/ --------------------------------------------------------------------
FIN,    JMS ISZR
        JCN AZ FN1
        JUN FNZ             / A ZERO MANTISSA IS +0
FN1,    LDM 13
        XCH 3
        SRC 1P
        RDM
        JCN AN FNR
        INC 3
        SRC 1P
        RDM
        JCN AN FNR
        INC 3
        SRC 1P
        RDM
        JCN AN FNR
        JUN FN2
FNR,    JMS SHR             / A DIGIT ABOVE CHARACTER 12
        LD 8
        XCH 9
        LD 7
        XCH 8
        JMS WINC
        JUN FN1
FN2,    LDM 12
        XCH 3
        SRC 1P
        RDM
        JCN AN FN3          / NORMALIZED
        LD 8
        XCH 7
        JMS SHLD            / THE DIGIT BELOW ENTERS CHARACTER 0
        LD 9
        XCH 8
        CLB
        XCH 9
        JMS WDEC
        JUN FN2
FN3,    FIM 2P FLG+3
        SRC 2P
        RDM
        JCN AN FN4          / TEN DIGITS: ROUNDED ONCE, AT THE TENTH DIGIT
        LDM 4
        CLC
        SUB 8
        JCN CN FN4          / BELOW 5 - NO ROUNDING
        CLB
        XCH 3
        LDM 0
        XCH 6
        JMS INCK            / ROUND UP
        CLB
        XCH 8
        CLB
        XCH 9
        JUN FN1             / A CARRY MAY HAVE REACHED CHARACTER 13
FN4,    FIM 2P FLG+3
        SRC 2P
        RDM
        JCN AZ FN6          / GUARD DIGITS KEPT
        LDM 2
        XCH 3
        SRC 1P
        RDM                 / FIRST DIGIT BEYOND TEN
        XCH 7
        LDM 4
        CLC
        SUB 7
        JCN CN FN5          / BELOW 5
        LDM 3
        XCH 3
        LDM 3
        XCH 6
        JMS INCK            / ROUND UP AT THE TENTH DIGIT
FN5,    CLB
        XCH 3
        SRC 1P
        CLB
        WRM
        INC 3
        SRC 1P
        WRM
        INC 3
        SRC 1P
        WRM                 / NO GUARD DIGITS
        LDM 13
        XCH 3
        SRC 1P
        RDM
        JCN AZ FN6
        JMS SHR             / 9.999999999 ROUNDED UP TO 10
        JMS WINC
FN6,    LDM 12              / W + 0E9CH CARRIES IF W > 355: OVERFLOW
        CLC
        ADD 15
        LDM 9
        ADD 14
        LDM 14
        ADD 13
        JCN CN FNE
        LDM 3               / W + 0F63H CARRIES IF W >= 157
        CLC
        ADD 15
        LDM 6
        ADD 14
        LDM 15
        ADD 13
        JCN CZ FNZ          / UNDERFLOW - ZERO
        JMS WST
        BBL 0
FNE,    FIM 2P FLG
        SRC 2P
        LDM 1
        WR2                 / ERROR
        BBL 0
FNZ,    JMS CLR
        BBL 0


/ --------------------------------------------------------------------
/  ERRQ - BBL 1 IF THE ERROR FLAG IS SET
/ --------------------------------------------------------------------
ERRQ,   FIM 1P FLG
        SRC 1P
        RD2
        JCN AN EQ1
        BBL 0
EQ1,    BBL 1

/ --------------------------------------------------------------------
/  PUSH - T = Z, Z = Y, Y = X.  DROP - Y = Z, Z = T.
/ --------------------------------------------------------------------
PUSH,   FIM 1P Z
        FIM 2P T
        JMS COPY
        FIM 1P Y
        FIM 2P Z
        JMS COPY
        FIM 1P X
        FIM 2P Y
        JMS COPY
        BBL 0
DROP,   FIM 1P Z
        FIM 2P Y
        JMS COPY
        FIM 1P T
        FIM 2P Z
        JMS COPY
        BBL 0

/ --------------------------------------------------------------------
/  BEGIN - START AN ENTRY UNLESS ONE IS RUNNING: LIFT THE STACK IF THE
/  LIFT IS ON, CLEAR THE ENTRY BUFFER AND ITS COUNTERS.
/ --------------------------------------------------------------------
BEGIN,  FIM 0P FLG
        SRC 0P
        RD1
        JCN AZ BG1
        BBL 0
BG1,    LDM 1
        WR1                 / ENTRY STATE 1: MANTISSA
        RD0
        JCN AZ BG2
        JMS PUSH            / LEVEL 2 - PUSH CALLS ONLY COPY
BG2,    FIM 1P ENT
        JMS CLR
        FIM 0P ENT
        SRC 0P
        CLB
        WR1                 / EXPONENT SIGN +
        FIM 0P FLG+4
        SRC 0P
        CLB
        WRM                 / NO POINT
        INC 1
        SRC 0P
        WRM                 / NO DIGITS BEFORE IT
        INC 1
        SRC 0P
        WRM                 / NO DIGITS
        BBL 0

/ --------------------------------------------------------------------
/  CLRALL - X Y Z T AND LAST X = 0, NO ENTRY, NO PREFIX, LIFT OFF
/ --------------------------------------------------------------------
CLRALL, FIM 1P X
        JMS CLR
        FIM 1P Y
        JMS CLR
        FIM 1P Z
        JMS CLR
        FIM 1P T
        JMS CLR
        FIM 1P L
        JMS CLR
        FIM 0P FLG
        SRC 0P
        CLB
        WR0
        WR1
        WRM
        BBL 0

        ORG 1024

/ --------------------------------------------------------------------
/  JUMP TABLES OF THE KEYS. KY3 JUMPS TO JDISP WITH R4R5 = 2 * CODE.
/ --------------------------------------------------------------------
        IF SCI = 1
/  CALC7-10SC: THE SAME 8 X 4 MATRIX. X^2, FIX, SCI, STD AND CLR MOVED
/  BEHIND F (JT3 IN ROM 11); F, LN, LOG AND Y^X TOOK THEIR PLACES.
JT1,    JUN DIGIT           / 0
        JUN DIGIT           / 1
        JUN DIGIT           / 2
        JUN DIGIT           / 3
        JUN DIGIT           / 4
        JUN DIGIT           / 5
        JUN DIGIT           / 6
        JUN DIGIT           / 7
        JUN DIGIT           / 8
        JUN DIGIT           / 9
        JUN POINT           / .
        JUN CHS             / CHS
        JUN EEX             / EEX
        JUN ENTER           / ENTER
        JUN FKEY            / F
        JUN LASTX           / LASTX
JT2,    JUN OPB             / +
        JUN OPB             / -
        JUN OPB             / X
        JUN OPB             / /
        JUN RDN             / RDN
        JUN CLRK            / CLR       (A KEY OF ITS OWN, BELOW CLX)
        JUN CLX             / CLX
        JUN SWAP            / X<>Y      F: STD
        JUN INV             / 1/X       F: PI
        JUN SQRT            / SQRT      F: X^2
        JUN KYX             / Y^X       F: X-TH ROOT
        JUN PSTO            / STO       F: FIX
        JUN PRCL            / RCL       F: SCI
        JUN KLN             / LN        F: E^X
        JUN KLOG            / LOG       F: 10^X
        JUN MAIN            / FREE POSITION (R/S LATER)
        ELSE
JT1,    JUN DIGIT           / 0
        JUN DIGIT           / 1
        JUN DIGIT           / 2
        JUN DIGIT           / 3
        JUN DIGIT           / 4
        JUN DIGIT           / 5
        JUN DIGIT           / 6
        JUN DIGIT           / 7
        JUN DIGIT           / 8
        JUN DIGIT           / 9
        JUN POINT           / .
        JUN CHS             / CHS
        JUN EEX             / EEX
        JUN ENTER           / ENTER
        JUN CLX             / CLX
        JUN CLRK            / CLR
JT2,    JUN OPB             / +
        JUN OPB             / -
        JUN OPB             / X
        JUN OPB             / /
        JUN SWAP            / X<>Y
        JUN RDN             / RDN
        JUN LASTX           / LASTX
        JUN INV             / 1/X
        JUN SQRT            / SQRT
        JUN SQR             / X^2
        JUN PSTO            / STO
        JUN PRCL            / RCL
        JUN PFIX            / FIX
        JUN PSCI            / SCI
        JUN STD             / STD
        JUN MAIN            / FREE POSITION
        ENDIF
JDISP,  JIN 2P

/ --------------------------------------------------------------------
/  OPB - BINARY OPERATION, R10 = 0 PLUS, 1 MINUS, 2 TIMES, 3 DIVIDE
/ --------------------------------------------------------------------
        IF KEYS = 1
OPB,    FIM 1P FLG+8        / SAVE THE OPERATION: CALL OP READS IT
        SRC 1P
        LD 10
        WRM
        FIM 0P <KOPB        / THE KEY IS SOROBAN+ BYTE CODE (ROM 15)
        JUN SBF
        ELSE
OPB,    FIM 0P FLG+8
        SRC 0P
        LD 10
        WRM                 / SAVE THE OPERATION
        JMS ENTCV
        JMS ERRQ
        JCN AN OBX
        FIM 1P Y
        FIM 2P A
        JMS COPY
        FIM 1P X
        FIM 2P B
        JMS COPY
        FIM 0P FLG+8
        SRC 0P
        RDM
        JCN AZ OB0
        DAC
        JCN AZ OB1
        DAC
        JCN AZ OB2
        JMS FDIV
        JUN OB4
OB0,    JMS FADD
        JUN OB4
OB1,    JMS FSUB
        JUN OB4
OB2,    JMS FMUL
OB4,    JMS ERRQ
        JCN AN OBX          / ERROR - THE STACK STAYS AS IT WAS
        JMS SETL            / LAST X = X, X = A
        JMS DROP
OBX,    JUN UPD

        ENDIF
/  SETL - LAST X = X, X = A, LIFT ON
SETL,   FIM 1P X
        FIM 2P L
        JMS COPY
        FIM 1P A
        FIM 2P X
        JMS COPY
        FIM 1P FLG
        SRC 1P
        LDM 1
        WR0
        BBL 0

/ --------------------------------------------------------------------
/  UNARY OPERATIONS: 1/X, SQRT, X^2
/ --------------------------------------------------------------------
        IF KEYS = 1
INV,    FIM 0P <KINV
        JUN SBF
SQRT,   FIM 0P <KSQRT
        JUN SBF
SQR,    FIM 0P <KSQR
        JUN SBF

/ --------------------------------------------------------------------
/  THE ROUTINES OF THE KEYS (THEIR JUMPS ARE IN THE DISPATCH PAGE). THE
/  KEYS' BYTE CODE RUNS AT SUBROUTINE LEVEL 0 AND ENDS WITH SHOW; IT
/  CALLS THE FUNCTIONS, WHICH ARE BYTE CODE TOO: CALL KEEPS THE IP IN
/  FLG 14 AND 15 AND MARKS FLG 13; END AND ERR RETURN THERE.
/ --------------------------------------------------------------------
F_COP,  FIM 1P FLG+8        / CALL OP - + - X / AS THE KEY SAVED IT
        SRC 1P
        RDM
        FIM 2P <FADDBC
        JCN AZ SBCALL
        FIM 2P <FSUBBC
        DAC
        JCN AZ SBCALL
        FIM 2P <FMULBC
        DAC
        JCN AZ SBCALL
F_CDIV, FIM 2P <FDIVBC      / CALL FDIV
        JUN SBCALL
F_CMUL, FIM 2P <FMULBC      / CALL FMUL
        JUN SBCALL
F_CSQR, FIM 2P <SQRTBC      / CALL FSQRT
SBCALL, FIM 1P FLG+13       / THE IP AFTER THE CALL INTO FLG 14 15,
        SRC 1P              / FLG 13 = 1, THE IP = R4 R5
        LDM 1
        WRM
        INC 3
        SRC 1P
        LD 0
        WRM
        INC 3
        SRC 1P
        LD 1
        WRM
        LD 4
        XCH 0
        LD 5
        XCH 1
        JUN SBF
F_END,  FIM 1P FLG+13       / END: BACK TO THE CALLING BYTE CODE, IF ANY,
        SRC 1P              / ELSE TO THE CALLER OF THE 4004 CODE
        RDM
        JCN AN FEN1
        BBL 0
FEN1,   CLB
        WRM
        INC 3
        SRC 1P
        RDM
        XCH 0
        INC 3
        SRC 1P
        RDM
        XCH 1
        JUN SBF
F_JENT, JMS ENTCV           / JENT - THE ENTRY BECOMES X; BRANCH ON AN ERROR
F_JERR, JMS ERRQ            / JERR - BRANCH ON AN ERROR
        RAR
        JUN R_JC
F_MOVE, JMS SBARG           / MOV T,S - R4 = T, R5 = S (THE OPERAND BYTE)
        LD 5
        XCH 2
        CLB
        XCH 3
        CLB
        XCH 5
        JMS COPY
        JUN SBF
F_ONEA, FIM 1P A            / ONE A - A = 1
        JMS CLR
        FIM 1P A+12
        SRC 1P
        LDM 1
        WRM
        JUN SBF
F_CLRX, FIM 1P X            / CLR X
        JMS CLR
        JUN SBF
F_SETL, JMS SETL            / SETL - LAST X = X, X = A, LIFT ON
        JUN SBF
F_DROP, JMS DROP            / DROP - Y = Z, Z = T
        JUN SBF
F_PUSH, JMS PUSH            / PUSH - T = Z, Z = Y, Y = X
        JUN SBF
F_LIFQ, JMS LIFTQ           / LIFTQ - PUSH IF THE LIFT IS ON
        JUN SBF
F_ENT,  JMS ENTCV           / ENT - THE ENTRY BECOMES X (NO ERROR TEST)
        JUN SBF
F_LIF0, CLB                 / LIFT 0 - THE NEXT NUMBER REPLACES X
        FIM 1P FLG
        SRC 1P
        WR0
        JUN SBF
F_ENT0, CLB                 / ENT 0 - NO ENTRY RUNNING
        FIM 1P FLG
        SRC 1P
        WR1
        JUN SBF
F_MSTD, CLB                 / MODE STD - DISPLAY MODE STD
        FIM 1P FLG+1
        SRC 1P
        WRM
        JUN SBF
        ELSE
INV,    JMS ENTCV
        JMS ERRQ
        JCN AN UNX
        FIM 1P A
        JMS CLR
        FIM 0P A+12
        SRC 0P
        LDM 1
        WRM                 / A = 1
        FIM 1P X
        FIM 2P B
        JMS COPY
        JMS FDIV
        JUN UNE
SQRT,   JMS ENTCV
        JMS ERRQ
        JCN AN UNX
        FIM 1P X
        FIM 2P A
        JMS COPY
        JMS FSQRT
        JUN UNE
SQR,    JMS ENTCV
        JMS ERRQ
        JCN AN UNX
        FIM 1P X
        FIM 2P A
        JMS COPY
        FIM 1P X
        FIM 2P B
        JMS COPY
        JMS FMUL
UNE,    JMS ERRQ
        JCN AN UNX
        JMS SETL
        ENDIF
UNX,    JUN UPD

        ORG 2816

/ --------------------------------------------------------------------
/  STACK KEYS: X<>Y, RDN, LASTX
/ --------------------------------------------------------------------
        IF KEYS = 1
SWAP,   FIM 0P <KSWAP
        JUN SBF
RDN,    FIM 0P <KRDN
        JUN SBF
LASTX,  FIM 0P <KLAST
        JUN SBF
        ELSE
SWAP,   JMS ENTCV
        JMS ERRQ
        JCN AN SKX
        FIM 1P X
        FIM 2P C
        JMS COPY
        FIM 1P Y
        FIM 2P X
        JMS COPY
        FIM 1P C
        FIM 2P Y
        JMS COPY
        JUN LIFT1
RDN,    JMS ENTCV
        JMS ERRQ
        JCN AN SKX
        FIM 1P X
        FIM 2P C
        JMS COPY
        FIM 1P Y
        FIM 2P X
        JMS COPY
        JMS DROP
        FIM 1P C
        FIM 2P T
        JMS COPY
        JUN LIFT1
LASTX,  JMS ENTCV
        JMS ERRQ
        JCN AN SKX
        FIM 1P L
        FIM 2P C
        JMS COPY            / PUSH MAY NOT OVERWRITE IT
        JMS LIFTQ
        FIM 1P C
        FIM 2P X
        JMS COPY
        ENDIF
LIFT1,  FIM 0P FLG
        SRC 0P
        LDM 1
        WR0
        JUN UPD

SKX,    JUN UPD

/  LIFTQ - PUSH IF THE LIFT IS ON
LIFTQ,  FIM 1P FLG
        SRC 1P
        RD0
        JCN AZ LQ1
        JMS PUSH
LQ1,    BBL 0

/ --------------------------------------------------------------------
/  PREFIX KEYS STO RCL FIX SCI WAIT FOR A DIGIT.  STD AT ONCE.
/ --------------------------------------------------------------------
PSTO,   LDM 1
        JUN PSET
PRCL,   LDM 2
        JUN PSET
PFIX,   LDM 3
        JUN PSET
PSCI,   LDM 4
PSET,   FIM 0P FLG
        SRC 0P
        WRM                 / THE PREFIX
        JMS ENTCV           / THE NUMBER IS COMPLETE
        JUN UPD
        IF KEYS = 1
STD,    FIM 0P <KSTD
        JUN SBF
        ELSE
STD,    JMS ENTCV
        FIM 0P FLG+1
        SRC 0P
        CLB
        WRM                 / MODE STD
        JUN LIFT1

        ENDIF
/ --------------------------------------------------------------------
/  PFX - PREFIX R12 WITH THE DIGIT R10
/ --------------------------------------------------------------------
PFX,    LD 12
        DAC
        JCN AZ PSTO1
        DAC
        JCN AZ PRCL1        / ACC NOW 1 = FIX, 2 = SCI
        FIM 0P FLG+1
        SRC 0P
        WRM                 / DISPLAY MODE
        INC 1
        SRC 0P
        LD 10
        WRM                 / DECIMALS
        JUN LIFT1
PSTO1,  JMS MEMR            / R4 = MEMORY REGISTER, CARRY IF N > 3
        JCN CN PFX9
        FIM 1P X
        JMS COPY
        JUN LIFT1
PRCL1,  JMS MEMR
        JCN CN PFX9
        LD 4
        XCH 11              / SAVE THE REGISTER
        JMS LIFTQ
        LD 11
        XCH 2
        FIM 2P X
        JMS COPY
        JUN LIFT1
PFX9,   JUN UPD

/  MEMR - R4 = REGISTER NUMBER OF MEMORY R10, R5 = 0 (2P, AS COPY WANTS
/  ITS TARGET). CARRY IF R10 > 3.
MEMR,   LDM 12
        CLC
        ADD 10
        XCH 4
        CLB
        XCH 5
        LDM 3
        CLC
        SUB 10              / NO BORROW (CARRY) IF R10 <= 3
        CMC
        BBL 0

        ORG 3072

/ --------------------------------------------------------------------
/  ENTCV - END OF AN ENTRY: THE TYPED NUMBER BECOMES X
/  W = 256 + DIGITS BEFORE THE POINT - 1 + EXPONENT TYPED, THEN FIN
/  NORMALIZES (LEADING ZEROS OF 0.005), ROUNDS AND CHECKS THE RANGE.
/ --------------------------------------------------------------------
ENTCV,  FIM 1P FLG
        SRC 1P
        RD1
        JCN AN EC1
        BBL 0               / NO ENTRY RUNNING
EC1,    CLB
        WR1                 / ENTRY FINISHED
        FIM 1P ENT
        FIM 2P X
        JMS COPY            / DIGITS AND SIGN
        FIM 1P X+13
        SRC 1P
        CLB
        WRM
        INC 3
        SRC 1P
        WRM
        INC 3
        SRC 1P
        WRM                 / THE EXPONENT DIGITS ARE NOT PART OF IT
        FIM 1P FLG+5
        SRC 1P
        RDM
        XCH 15
        CLB
        XCH 14
        LDM 1
        XCH 13              / W = 256 + DIGITS BEFORE THE POINT
        JMS WDEC            / - 1: THE POINT FOLLOWS THE FIRST DIGIT
        FIM 1P ENT+14
        SRC 1P
        RDM
        XCH 10              / TENS OF THE EXPONENT
        FIM 1P ENT+13
        SRC 1P
        RDM
        XCH 11              / UNITS
        FIM 1P ENT
        SRC 1P
        RD1
        XCH 12              / SIGN OF THE EXPONENT
EC2,    LD 10
        JCN AZ EC4
        DAC
        XCH 10
        LDM 6
        XCH 9               / TEN STEPS
EC3,    JMS WSTEP
        ISZ 9 EC3
        JUN EC2
EC4,    LD 11
        JCN AZ EC5
        DAC
        XCH 11
        JMS WSTEP
        JUN EC4
EC5,    CLB
        XCH 8
        CLB
        XCH 9
        FIM 1P X
        SRC 1P
        CLB
        WR3
        JMS FIN
        BBL 0

/  WSTEP - W + 1, OR W - 1 IF R12 = 1
WSTEP,  LD 12
        JCN AN WS1
        JMS WINC
        BBL 0
WS1,    JMS WDEC
        BBL 0

        ORG 1280

        IF KEYS = 1
/  ROUTINES THAT RUN ONCE PER FUNCTION (THEIR JUMPS ARE IN THE DISPATCH PAGE)
F_ONED, FIM 1P D            / ONE D - D = 1
        SRC 1P
        LDM 1
        WRM
        JUN SBF
F_POSB, FIM 1P B            / POS B - SIGN OF B = +
        SRC 1P
        CLB
        WR0
        JUN SBF
F_SIGNC, FIM 1P C           / SIGN C - SIGN OF C = R12
        SRC 1P
        LD 12
        WR0
        JUN SBF
F_WLD,  FIM 1P A            / WLD A - W = EXPONENT FIELD OF A
        JMS WLD
        JUN SBF
F_WAD,  FIM 1P B            / WAD B - W = W + EXPONENT FIELD OF B
        JMS WAD
        JUN SBF
F_WSB,  FIM 1P B            / WSB B - W = W - EXPONENT FIELD OF B
        JMS WSB
        JUN SBF
F_ADDAB, FIM 1P A           / ADD A,B - A = A + B
        FIM 2P B
        JUN FADD2

        ENDIF
/  THE ENTRIES: THE SAME NAMES AS IN CALC7-10E. EACH SETS THE IP.
FSQRT,  FIM 0P <SQRTBC
        JUN SBF
FDIV,   FIM 0P <FDIVBC
        JUN SBF
FMUL,   FIM 0P <FMULBC
        JUN SBF
FADD,   FIM 0P <FADDBC
        JUN SBF
FSUB,   FIM 0P <FSUBBC
        JUN SBF


/ --------------------------------------------------------------------
/  LONG ROUTINES OF THE BYTE CODE (THEIR JUMPS ARE IN THE DISPATCH PAGE)
/ --------------------------------------------------------------------
F_CODD, CLB                 / CODD C,D - R11 = HOW OFTEN D, D + 2, D + 4
        XCH 11              / ... FIT INTO C; C = THE REST
MQ1,
        IF TICK = 1
        JMS TICKS           / THE DISPLAY AND THE KEYS IN THE INNER LOOP TOO
        ENDIF
        FIM 1P C
        FIM 2P D
        LDM 0
        XCH 6
        JMS BSUB
        JCN CZ MQ2
        INC 11
        FIM 1P D
        LDM 0
        XCH 6
        JMS INCK
        FIM 1P D
        LDM 0
        XCH 6
        JMS INCK
        JUN MQ1
MQ2,    FIM 1P C            / ONE TOO MANY - RESTORE
        FIM 2P D
        JUN FADD2
F_CSUB, CLB                 / CSUB A,B - R11 = HOW OFTEN B FITS INTO A
        XCH 11
MD1,
        IF TICK = 1
        JMS TICKS           / THE DISPLAY AND THE KEYS IN THE INNER LOOP TOO
        ENDIF
        FIM 1P A
        FIM 2P B
        LDM 0
        XCH 6
        JMS BSUB
        JCN CZ MD2
        INC 11
        JUN MD1
MD2,    FIM 1P A
        FIM 2P B
FADD2,  LDM 0
        XCH 6
        JMS BADD
        JUN SBF
F_MACK,
        IF TICK = 1
        JMS TICKS           / THE DISPLAY AND THE KEYS IN THE INNER LOOP TOO
        ENDIF
        LD 11               / MACK C,A - C = C + A * R11
        JCN AZ MM2
        DAC
        XCH 11
        FIM 1P C
        FIM 2P A
        LDM 0
        XCH 6
        JMS BADD
        JUN F_MACK
MM2,    JUN SBF


        ORG 1536
/  ALIGN A,B - THE SMALLER EXPONENT INTO B, B ALIGNED TO A (BOTH SHIFTED
/  LEFT ONE DIGIT FIRST), W SET, R8 R9 WHAT B LOST. CY = 1: B DOES NOT
/  COUNT (15 DIGITS APART OR MORE).
F_ALAB, FIM 1P A
        SRC 1P
        RD2
        XCH 11
        RD1
        XCH 10              / R10R11 = EXPONENT FIELD OF A
        FIM 1P B
        SRC 1P
        RD2
        CMA
        STC
        ADD 11
        XCH 11
        RD1
        CMA
        ADD 10
        XCH 10              / R10R11 = EA - EB, CARRY IF EA >= EB
        JCN CN ALB1
        FIM 1P A            / EXCHANGE A AND B (THROUGH C, WHICH KEEPS A)
        FIM 2P C
        JMS COPY
        FIM 1P B
        FIM 2P A
        JMS COPY
        FIM 1P C
        FIM 2P B
        JMS COPY
        LD 11               / R10R11 = - R10R11
        CMA
        CLC
        IAC
        XCH 11
        TCC
        XCH 12
        LD 10
        CMA
        CLC
        ADD 12
        XCH 10
ALB1,   LD 10
        JCN AN ALB8         / DIFFERENCE 16 OR MORE
        LD 11
        IAC
        JCN CN ALB8         / DIFFERENCE 15
        FIM 1P A
        JMS SHL             / ONE MORE DIGIT FOR BOTH
        FIM 1P B
        JMS SHL
        FIM 1P A
        JMS WLD
        JMS W128
        JMS WDEC            / W = EXPONENT OF A + 256 - 1 (THE SHIFT)
        CLB
        XCH 8
        CLB
        XCH 9
ALB4,
        IF TICK = 1
        JMS TICKS           / THE DISPLAY AND THE KEYS IN THE INNER LOOP TOO
        ENDIF
        LD 11
        JCN AZ ALB9
        DAC
        XCH 11
        FIM 1P B
        JMS SHR             / ALIGN B
        LD 8
        JCN AZ ALB5
        LDM 1
        XCH 9               / R9 = 1: A DIGIT BELOW THE LAST DROPPED ONE IS NOT 0
ALB5,   LD 7
        XCH 8
        JUN ALB4
ALB9,   CLC
        JUN SBF
ALB8,   STC
        JUN SBF
/  SUBS C,B - C = C - B WITH THE DIGITS B LOST (R8 R9): THEN C - B - 1,
/  A IS THE LARGER, R8 = THE DIGIT BELOW. CY = 0 ON BORROW.
F_SUBS, FIM 1P C
        FIM 2P B
        LDM 0
        XCH 6
        LD 8
        JCN AN SBS2
        LD 9
        JCN AZ SBS0
SBS2,   JMS BSUBB
        LDM 10
        CLC
        SUB 9               / 9 IF MORE DIGITS WERE LOST BELOW IT
        CLC
        SUB 8
        XCH 8               / AND THE DIGIT BELOW IS 10 - THE DROPPED ONE
        CLB
        XCH 9
        STC
        JUN SBF
SBS0,   JMS BSUB
        JUN SBF
/  SUB C,B,A - C = B - A
F_SUBCBA, FIM 1P B
        FIM 2P C
        JMS COPY
        FIM 1P C
        FIM 2P A
        LDM 0
        XCH 6
        JMS BSUB
        JUN SBF
/  ODD D - D = 10 * (D - 1) + 1
F_ODDD, FIM 1P D
        SRC 1P
        RDM
        DAC
        WRM
        JMS SHL
        FIM 1P D
        SRC 1P
        LDM 1
        WRM
        JUN SBF
/  WHALF - W = W / 2 + 128 (THE ROOT'S EXPONENT)
F_WHALF, CLC
        LD 13
        RAR
        XCH 13
        LD 14
        RAR
        XCH 14
        LD 15
        RAR
        XCH 15
        JMS W128
        JUN SBF
/  RDIG C,B - R8 = 5 IF THE REMAINDER C IS LARGER THAN THE ROOT B, ELSE 0
F_RDIG, FIM 1P B
        FIM 2P C
        LDM 0
        XCH 6
        JMS BCMP
        LDM 0
        JCN CN FRQ1
        LDM 5
FRQ1,   XCH 8
        CLB
        XCH 9
        JUN SBF
/  TSGN - CY = 1 IF THE SIGNS OF A AND B DIFFER
F_TSGN, FIM 1P A
        SRC 1P
        RD0
        XCH 12
        FIM 1P B
        SRC 1P
        RD0
        CLC
        SUB 12
        JCN AZ TSG1
        STC
        JUN SBF
TSG1,   CLC
        JUN SBF

F_LDKB, FIM 2P B            / LDK B - R11 = DIGIT R10 - 3 OF B
        LDM 13
        CLC
        ADD 10
        XCH 5
        SRC 2P
        RDM
        XCH 11
        JUN SBF
F_SHRRC, FIM 1P C           / SHRR C - C = C / 10; THE DIGIT LEAVING IS
        JMS SHR             / THE ROUNDING DIGIT R8, R8 MOVES TO R9
        LD 8
        XCH 9
        LD 7
        XCH 8
        JUN SBF
F_NEGB, FIM 1P B            / NEG B - SIGN OF B = NOT SIGN OF B
        SRC 1P
        RD0
        CMA
        RAR
        TCC
        WR0
        JUN SBF
F_SIGNCB, FIM 1P B          / SIGN C,B - SIGN OF C = SIGN OF B
        SRC 1P
        RD0
        FIM 1P C
        SRC 1P
        WR0
        JUN SBF

        ORG 1792
/ --------------------------------------------------------------------
/  THE DISPATCH PAGE. A FAMILY ENTERS AT ITS LABEL AND RUNS OVER ONE
/  NOP PER REGISTER INTO ITS BODY, WHICH READS THE REGISTER FROM R3.
/  THE BYTES BEFORE A FAMILY'S FIRST ENTRY TAKE SMALL ROUTINES.
/ --------------------------------------------------------------------
R_TODD, LD 15               / TODD W - CY = LOWEST BIT OF W
        RAR
        JUN SBF
SBD,    JIN 1P              / DISPATCH: THE OPCODE IS THE ADDRESS
FTSTZ,  NOP                 / TSTZ A - CY = 1 IF THE REGISTER IS ZERO
        LD 3                / TSTZ B, AND THE BODY: 1P = THE REGISTER
        XCH 2
        CLB
        XCH 3
        JMS ISZR
        RAR
        JUN SBF

        ORG 1808
R_W128, JMS W128            / W128 - W = W + 128
        JUN SBF
        ORG 1813
FCLR,   NOP                 / CLR A
        NOP                 / CLR B
        NOP                 / CLR C
        LD 3                / CLR D
        XCH 2
        CLB
        XCH 3
        JMS CLR
        JUN SBF

        ORG 1824
R_WHI,  INC 13              / WHI - W = W + 256
        JUN SBF
        IF KEYS = 1
R_END,  JUN F_END           / END - BACK TO THE CALLER (BYTE CODE OR 4004 CODE)
        ELSE
R_END,  BBL 0               / END - BACK TO THE CALLER OF THE BYTE CODE
        ENDIF
        ORG 1829
FSHL,   NOP                 / SHL A
        LD 3                / SHL B - R * 10, R7 = THE DIGIT LEAVING
        XCH 2
        CLB
        XCH 3
        JMS SHL
        JUN SBF

        ORG 1840
R_WINC, JMS WINC            / WINC - W = W + 1
        JUN SBF
        ORG 1846
FSHLK,  NOP                 / SHLK B
        LD 11               / SHLK C - R = R * 10 + K: K INTO R7, THEN SHLD
        XCH 7
        JUN FSHLD

        ORG 1856
R_WDEC, JMS WDEC            / WDEC - W = W - 1
        JUN SBF
        ORG 1863
FSHLD,  LD 3                / SHLD C - R = R * 10 + R7 (THE DIGIT SHL LEFT)
        XCH 2
        CLB
        XCH 3
        JMS SHLD
        JUN SBF

        ORG 1872
R_SGNX, JMS SGNX            / SGNX - R12 = SIGN OF A XOR SIGN OF B
        JUN SBF
        ORG 1877
FFIN,   NOP                 / FIN A - NORMALIZE AND ROUND
        NOP                 / FIN B
        LD 3                / FIN C
        XCH 2
        CLB
        XCH 3
        JMS FIN
        JUN SBF

        ORG 1888
R_CNT13, LDM 3              / CNT 13, CNT 15 - R10: THE NUMBER OF TURNS
        JUN RCNT
R_CNT15, LDM 1
RCNT,   XCH 10
        JUN SBF
R_RND0, CLB                 / RND0 - R8 = R9 = 0
        XCH 8
R_CLRS, CLB                 / CLR S - R9 = 0
        XCH 9
        JUN SBF
R_TNEG, FIM 1P A            / TNEG A - CY = SIGN OF A
        SRC 1P
        RD0
        RAR
        JUN SBF
        ORG 1910
FLDA,   NOP                 / LDA B - A = R
        LD 3                / LDA C
        XCH 2
        CLB
        XCH 3
        FIM 2P A
RCOPY,  JMS COPY
        JUN SBF
R_STAC, FIM 1P A            / STA C - C = A
        FIM 2P C
        JUN RCOPY
R_ERR,  FIM 1P FLG          / ERR - THE ERROR FLAG, BACK TO THE CALLER
        SRC 1P
        LDM 1
        WR2
        IF KEYS = 1
        JUN F_END
        ELSE
        BBL 0
        ENDIF
R_CODD, JUN F_CODD          / LONG ROUTINES: THEIR BODIES IN ROM 3 AND 4
        IF KEYS = 1         / THE KEYS NEED THE ROOM: THESE GO TO ROM 5
R_ONED, JUN F_ONED
R_POSB, JUN F_POSB
R_SIGNC, JUN F_SIGNC
R_WLD, JUN F_WLD
R_WAD, JUN F_WAD
R_WSB, JUN F_WSB
R_ADDAB, JUN F_ADDAB
        ELSE
R_ONED, FIM 1P D            / ONE D - D = 1
        SRC 1P
        LDM 1
        WRM
        JUN SBF
R_POSB, FIM 1P B            / POS B - SIGN OF B = +
        SRC 1P
        CLB
        WR0
        JUN SBF
R_SIGNC, FIM 1P C           / SIGN C - SIGN OF C = R12
        SRC 1P
        LD 12
        WR0
        JUN SBF
R_WLD,  FIM 1P A            / WLD A - W = EXPONENT FIELD OF A
        JMS WLD
        JUN SBF
R_WAD,  FIM 1P B            / WAD B - W = W + EXPONENT FIELD OF B
        JMS WAD
        JUN SBF
R_WSB,  FIM 1P B            / WSB B - W = W - EXPONENT FIELD OF B
        JMS WSB
        JUN SBF
R_ADDAB, FIM 1P A           / ADD A,B - A = A + B
        FIM 2P B
        JUN FADD2
        ENDIF
R_LDKB, JUN F_LDKB
R_SHRRC, JUN F_SHRRC
R_NEGB, JUN F_NEGB
R_SIGNCB, JUN F_SIGNCB
R_CSUB, JUN F_CSUB
R_MACK, JUN F_MACK
R_ALAB, JUN F_ALAB
R_SUBS, JUN F_SUBS
R_SUBCBA, JUN F_SUBCBA
R_ODDD, JUN F_ODDD
R_WHALF, JUN F_WHALF
R_RDIG, JUN F_RDIG
R_TSGN, JUN F_TSGN
R_JC,   JCN CN R_JMP        / BRANCHES: THE TARGET IS THE NEXT BYTE
        JUN SBSKIP
R_JNC,  JCN CZ R_JMP
        JUN SBSKIP
R_DJN,  ISZ 10 R_JMP        / R10 + 1, TAKEN UNLESS IT WRAPS TO 0
        JUN SBSKIP
R_JMP,  JUN SBTAKE
        IF KEYS = 1         / THE KEYS
R_JENT, JUN F_JENT
R_JERR, JUN F_JERR
R_MOVE, JUN F_MOVE
R_COP,  JUN F_COP
R_CDIV, JUN F_CDIV
R_CMUL, JUN F_CMUL
R_CSQR, JUN F_CSQR
R_ONEA, JUN F_ONEA
R_CLRX, JUN F_CLRX
R_SETL, JUN F_SETL
R_DROP, JUN F_DROP
R_PUSH, JUN F_PUSH
R_LIFQ, JUN F_LIFQ
R_ENT,  JUN F_ENT
R_LIF0, JUN F_LIF0
R_ENT0, JUN F_ENT0
R_MSTD, JUN F_MSTD
R_SHOW, JUN UPD             / SHOW - THE DISPLAY, THEN THE MAIN LOOP
R_SHOWL, JUN LIFT1          / SHOW LIFT - LIFT ON, THEN SHOW
        ENDIF

        ORG 2048

/ --------------------------------------------------------------------
/  FMT - FILL THE DISPLAY BUFFER. ERROR, ENTRY AS TYPED, OR X IN THE
/  DISPLAY MODE: STD UP TO TEN DIGITS (FIXED FOR EXPONENTS 0 TO 9,
/  POINT FIRST FOR -1, ELSE SCIENTIFIC), FIX N, SCI N.
/  D IS A COPY OF X, ROUNDED TO THE DIGITS SHOWN.
/ --------------------------------------------------------------------
        IF SCI = 1
FMT,    JMS FOFF            / F IS USED UP BY ANY KEY; R0 R1 = DSP
        ELSE
FMT,    FIM 0P DSP
        ENDIF
        LDM 2
        XCH 6               / FOURTEEN POSITIONS
FT1,    SRC 0P
        LDM 10
        WRM                 / BLANK
        INC 1
        ISZ 6 FT1
        SRC 0P              / CHARACTER 14
        LDM 15
        WRM                 / NO DECIMAL POINT
        FIM 0P FLG
        SRC 0P
        RD2
        JCN AZ FT2
        FIM 2P DSP+12       / ERROR
        LDM 12
        JMS PUTA
        LDM 13
        JMS PUTA
        LDM 13
        JMS PUTA
        LDM 14
        JMS PUTA
        LDM 13
        JMS PUTA
        BBL 0
FT2,    RD1
        JCN AZ FT3
        JUN FMTE            / ENTRY AS TYPED
FT3,    FIM 1P X
        FIM 2P D
        JMS COPY
        FIM 0P FLG+1
        SRC 0P
        RDM
        XCH 10              / MODE
        INC 1
        SRC 0P
        RDM
        XCH 11              / N
        JMS GETE
        LD 10
        JCN AN FT5
        FIM 1P D            / STD
        JMS ISZR
        JCN AZ FT4
        FIM 2P DSP+12       / ZERO: "0."
        CLB
        JMS PUTA
        FIM 0P DSP+14
        SRC 0P
        LDM 12
        WRM
        BBL 0
FT4,    LDM 10
        XCH 9
        JMS RNDK            / TEN DIGITS
        JMS GETE
        JMS CLSE
        JCN AZ STF
        DAC
        JCN AZ STS
        DAC
        JCN AZ STP
STS,    LDM 9
        XCH 11
        JMS WSCI
        JMS SUPZ
        JMS WEXP
        JUN FSG
STF,    LDM 9
        CLC
        SUB 15
        XCH 11              / 9 - EXPONENT DECIMALS
        JMS WFIX
        JMS SUPZ
        JUN FSG
STP,    JMS WPT
        JMS SUPZ
        JUN FSG
FT5,    DAC
        JCN AN FSC          / SCI
        JMS CLSE            / FIX
        JCN AZ FXA
        DAC
        JCN AZ FSC
        LDM 7
        CLC
        SUB 14
        JCN AN FSC          / EXPONENT BELOW -16: SCIENTIFIC
        LD 15
        CLC
        ADD 11
        JCN CZ FSC          / MORE ZEROS THAN DECIMALS: SCIENTIFIC
        IAC
        XCH 9               / K = N + EXPONENT + 1 DIGITS
        JMS RNDK
        JMS GETE
        LDM 8
        CLC
        SUB 14
        JCN AZ FXB          / ROUNDED UP TO 1
        JMS WZER
        JUN FSG
FXA,    LD 15
        CLC
        ADD 11
        JCN CN FXK          / EXPONENT + N > 15
        XCH 9
        LDM 9
        CLC
        SUB 9
        JCN CZ FXK          / MORE THAN TEN DIGITS
        LD 9
        IAC
        XCH 9
        JUN FXR
FXK,    LDM 10
        XCH 9
FXR,    JMS RNDK
        JMS GETE
        JMS CLSE
        JCN AN FSC          / ROUNDED UP TO EXPONENT 10
FXB,    LDM 9
        CLC
        SUB 15
        XCH 7               / 9 - EXPONENT
        LD 7
        CLC
        SUB 11
        JCN CN FXC
        LD 7
        XCH 11              / FEWER DECIMALS FIT
FXC,    JMS WFIX
        JUN FSG
FSC,    LD 11
        IAC
        XCH 9
        JMS RNDK
        JMS GETE
        JMS WSCI
        JMS WEXP
FSG,    FIM 0P D
        SRC 0P
        RD0
        JCN AZ FSG1
        FIM 0P DSP+13
        SRC 0P
        LDM 11
        WRM                 / MINUS
FSG1,   BBL 0

        ORG 3328

/  FMTE - THE ENTRY AS TYPED: SIGN, DIGITS, POINT, EXPONENT
FMTE,   FIM 0P ENT
        SRC 0P
        RD0
        JCN AZ FE1
        FIM 0P DSP+13
        SRC 0P
        LDM 11
        WRM                 / MINUS
FE1,    FIM 0P FLG+6
        SRC 0P
        RDM
        JCN AN FE2
        FIM 2P DSP+12       / NO DIGITS YET: "0."
        CLB
        JMS PUTA
        LDM 12
        JUN FE4
FE2,    XCH 10              / DIGITS TYPED
        FIM 1P ENT+12
        FIM 2P DSP+12
FE3,    JMS PUTD
        LD 10
        DAC
        XCH 10
        LD 10
        JCN AN FE3
        FIM 0P FLG+5
        SRC 0P
        RDM                 / DIGITS BEFORE THE POINT
        XCH 7
        LDM 13
        CLC
        SUB 7               / POINT AT POSITION 13 - DIGITS BEFORE IT
FE4,    FIM 0P DSP+14
        SRC 0P
        WRM
        FIM 0P FLG
        SRC 0P
        RD1
        DAC
        DAC
        JCN AN FE5          / NO EXPONENT
        FIM 0P ENT
        SRC 0P
        RD1
        XCH 12
        LDM 10
        CLC
        ADD 12              / BLANK OR MINUS
        FIM 2P DSP+2
        JMS PUTA
        FIM 1P ENT+14
        JMS PUTD            / TENS
        JMS PUTD            / UNITS
FE5,    BBL 0

        ORG 2304

/ --------------------------------------------------------------------
/  HELPERS OF FMT (LEVEL 2)
/ --------------------------------------------------------------------
/  GETE - R14R15 = EXPONENT FIELD OF D
GETE,   FIM 0P D
        SRC 0P
        RD1
        XCH 14
        RD2
        XCH 15
        BBL 0

/  CLSE - CLASS OF THE EXPONENT IN R14R15: BBL 0 FOR 0 TO 9 (R15 = IT),
/  BBL 1 FOR 10 OR MORE, BBL 2 FOR -1, BBL 3 FOR -2 OR LESS
CLSE,   LDM 8
        CLC
        SUB 14
        JCN AZ CE8          / HIGH NIBBLE 8: 0 TO 15
        JCN CZ CE1          / ABOVE 8: 16 OR MORE
        LDM 7
        CLC
        SUB 14
        JCN AN CE3          / BELOW 7: -17 OR LESS
        LD 15
        IAC
        JCN CN CE2          / 7FH = -1
CE3,    BBL 3
CE2,    BBL 2
CE1,    BBL 1
CE8,    LDM 9
        CLC
        SUB 15
        JCN CZ CE1          / 10 TO 15
        BBL 0

/  RNDK - ROUND D HALF UP TO R9 = K DIGITS (1-10), ZERO THE REST
RNDK,   LDM 12              / (1P: THE PRIMITIVES OF SOROBAN+ TAKE IT THERE)
        CLC
        SUB 9
        XCH 3               / R3 = 12 - K: FIRST DIGIT DROPPED
        LDM 8
        XCH 2               / REGISTER D
        SRC 1P
        RDM
        XCH 7
        LDM 4
        CLC
        SUB 7
        JCN CN RK1          / BELOW 5
        INC 3
        LD 3
        XCH 6
        JMS INCK
RK1,    CLB
        XCH 3
        LDM 3
        CLC
        ADD 9
        XCH 6               / 13 - K CHARACTERS
RK2,    SRC 1P
        CLB
        WRM
        INC 3
        ISZ 6 RK2
        LDM 13
        XCH 3
        SRC 1P
        RDM
        JCN AZ RK3
        JMS SHR             / 9.99.. BECAME 10
        SRC 1P
        RD2
        IAC
        WR2
        JCN CZ RK3
        RD1
        IAC
        WR1
RK3,    BBL 0

/  PUTA - THE CODE IN ACC AT DISPLAY POSITION R5 (2P), R5 - 1
PUTA,   SRC 2P
        WRM
        LD 5
        DAC
        XCH 5
        BBL 0

/  PUTD - DIGIT (1P) TO DISPLAY POSITION (2P), BOTH - 1
PUTD,   SRC 1P
        RDM
        SRC 2P
        WRM
        LD 3
        DAC
        XCH 3
        LD 5
        DAC
        XCH 5
        BBL 0

/  WFIX - FIXED POINT: EXPONENT R15 (0-9), R11 DECIMALS
WFIX,   FIM 1P D+12
        FIM 2P DSP+12
        LD 15
        CLC
        ADD 11
        IAC
        XCH 10              / DIGITS
WF1,    JMS PUTD
        LD 10
        DAC
        XCH 10
        LD 10
        JCN AN WF1
        LDM 12
        CLC
        SUB 15
        FIM 0P DSP+14
        SRC 0P
        WRM                 / POINT AFTER THE INTEGER DIGITS
        BBL 0

/  WPT - POINT FIRST: .DDDDDDDDDD (EXPONENT -1, STD)
WPT,    FIM 1P D+12
        FIM 2P DSP+12
        LDM 6
        XCH 10              / TEN DIGITS
WP1,    JMS PUTD
        ISZ 10 WP1
        FIM 0P DSP+14
        SRC 0P
        LDM 13
        WRM                 / POINT ON THE SIGN DIGIT
        BBL 0

/  WZER - 0.00DDD: EXPONENT -1 TO -15 IN R15 (7FH...), R11 DECIMALS
WZER,   FIM 2P DSP+12
        CLB
        JMS PUTA            / 0 BEFORE THE POINT
        FIM 0P DSP+14
        SRC 0P
        LDM 12
        WRM
        LDM 15
        CLC
        SUB 15              / ZEROS AFTER THE POINT: -EXPONENT - 1
        JCN AZ WZ2
        XCH 10
WZ1,    CLB
        JMS PUTA
        LD 10
        DAC
        XCH 10
        LD 10
        JCN AN WZ1
WZ2,    LD 15
        CLC
        ADD 11
        IAC                 / DIGITS: N + EXPONENT + 1
        XCH 10
        FIM 1P D+12
WZ3,    JMS PUTD
        LD 10
        DAC
        XCH 10
        LD 10
        JCN AN WZ3
        BBL 0

/  WSCI - D.DDD: FIRST DIGIT, POINT, R11 DECIMALS
WSCI,   FIM 1P D+12
        FIM 2P DSP+12
        JMS PUTD
        LD 11
        JCN AZ WS3
WS2,    JMS PUTD
        LD 11
        DAC
        XCH 11
        LD 11
        JCN AN WS2
WS3,    FIM 0P DSP+14
        SRC 0P
        LDM 12
        WRM
        BBL 0

/  SUPZ - STD: TRAILING ZEROS AFTER THE POINT BECOME BLANK. R5 = THE
/  POSITION BELOW THE LAST DIGIT WRITTEN.
SUPZ,   FIM 0P DSP+14
        SRC 0P
        RDM
        XCH 7               / POSITION OF THE POINT
SZ1,    INC 5
        LD 5
        CLC
        SUB 7
        JCN CN SZ2          / REACHED THE POINT
        SRC 2P
        RDM
        JCN AN SZ2
        LDM 10
        WRM
        JUN SZ1
SZ2,    BBL 0

        ORG 3584
        IF TICK = 1
/ --------------------------------------------------------------------
/  TICKS - ONE STEP OF THE DISPLAY AND THE KEYBOARD, BETWEEN TWO BYTE
/  CODE INSTRUCTIONS (THE FETCH CALLS IT), AS THE 141-PF SCANS ITS KEYS
/  BETWEEN TWO PSEUDO INSTRUCTIONS. ONE POSITION OF THE FOURTEEN PER
/  CALL: THE 4003 CHAIN SHIFTS, THE SEGMENTS OF THE DISPLAY BUFFER GO
/  OUT, THE DIGIT LIGHTS; AT POSITIONS 0-7 THE ROWS ARE READ. A NEW KEY
/  IS KEPT FOR THE MAIN LOOP. IT KEEPS R7 AND THE CARRY (THEY LIVE FROM
/  ONE INSTRUCTION TO THE NEXT) AND R0 R1, THE IP; IT USES R2-R6.
/  FLG 9 THE CARRY, 10 THE KEY KEPT, 11 ITS STATE (0 WAITING, 1 OR 2 A
/  KEY KEPT, 15 THE KEY THAT STARTED THE CALCULATION IS STILL DOWN),
/  12 THE POSITION, 13 A KEY SEEN IN THIS PASS, 14 THE TOGGLE: ONLY EVERY
/  SECOND CALL DOES THE WORK.
/ --------------------------------------------------------------------
SEGT2,  DB 3FH, 06H, 5BH, 4FH, 66H, 6DH, 7DH, 07H   / THE SEGMENT TABLE AGAIN: FIN READS
        DB 7FH, 6FH, 00H, 40H, 79H, 50H, 5CH, 00H   / IN ITS OWN PAGE, AT OFFSET 0-15
TICKS,  FIM 1P FLG+14        / EVERY SECOND CALL ONLY: THE TOGGLE IN FLG 14 (CMA
        SRC 1P              / LEAVES THE CARRY ALONE)
        RDM
        CMA
        WRM
        JCN AN TKGO
        BBL 0
TKGO,   TCC
        FIM 1P FLG+9
        SRC 1P
        WRM                 / THE CARRY
        LD 0
        XCH 5
        LD 1
        XCH 6               / THE IP INTO R5 R6: FIN NEEDS R0 R1
        FIM 1P FLG+12
        SRC 1P
        RDM
        XCH 4               / R4 = THE POSITION
        LD 4
        IAC
        XCH 2
        LDM 14
        CLC
        SUB 2
        JCN AN TKN
        XCH 2               / 14 BECOMES 0
TKN,    LD 2
        WRM                 / THE NEXT POSITION
        FIM 0P 0
        SRC 0P              / ROM 0 PORT
        LD 4
        JCN AZ TK0
        CLB
        JUN TK1
TK0,    LDM 2               / THE FIRST POSITION LOADS THE ONE
TK1,    WRR                 / DATA, CLOCK LOW, DISPLAY OFF
        IAC
        WRR                 / CLOCK HIGH - THE CHAIN SHIFTS
        CLB
        WRR
        FIM 1P DSP
        LD 4
        XCH 3
        SRC 1P
        RDM
        XCH 1               / R0 R1 = SEGT2 + THE CODE OF THIS POSITION
        FIN 1P              / R2 = SEGMENTS G F E, R3 = D C B A
        FIM 0P DSP+14
        SRC 0P
        RDM
        CLC
        SUB 4
        JCN AN TK2
        LDM 8
        CLC
        ADD 2
        XCH 2               / THE DECIMAL POINT
TK2,    FIM 0P ROM1
        SRC 0P
        LD 3
        WMP                 / SEGMENTS A-D
        FIM 0P ROM2
        SRC 0P
        LD 2
        WRR                 / SEGMENTS E-G AND POINT
        FIM 0P 0
        SRC 0P
        LDM 4
        WRR                 / DISPLAY ON - THIS DIGIT LIGHTS
        LD 4
        JCN AN TK3
        FIM 0P FLG+13       / A NEW PASS: WITHOUT A KEY IN THE LAST ONE THE
        SRC 0P              / KEY THAT STARTED THE CALCULATION IS UP
        RDM
        XCH 2
        CLB
        WRM
        LD 2
        JCN AN TK3
        FIM 0P FLG+11
        SRC 0P
        RDM
        IAC
        JCN AN TK3
        WRM                 / 15 + 1 = 0: WAITING FOR A KEY
TK3,    LDM 7
        CLC
        SUB 4
        JCN CZ TK4          / POSITIONS 8-13 ARE NO KEY COLUMNS
        FIM 0P ROM1
        SRC 0P
        RDR                 / THE ROWS OF THIS COLUMN
        JCN AZ TK4
        KBP
        IAC
        JCN AZ TK4          / TWO KEYS - IGNORE
        DAC
        DAC
        XCH 2               / R2 = THE ROW
        FIM 0P FLG+13
        SRC 0P
        LDM 1
        WRM                 / A KEY SEEN IN THIS PASS
        LD 4
        CLC
        RAL
        RAL
        XCH 4               / R4 = 4 * (COLUMN MOD 4), CARRY: COLUMN 4-7
        TCC
        IAC
        XCH 3               / R3 = THE TABLE, 1 OR 2
        LD 4
        CLC
        ADD 2
        XCH 4               / R4 = THE KEY CODE
        FIM 0P FLG+11
        SRC 0P
        RDM
        JCN AN TK4          / A KEY IS KEPT ALREADY, OR BLOCKED
        LD 3
        WRM
        FIM 0P FLG+10
        SRC 0P
        LD 4
        WRM                 / KEPT FOR THE MAIN LOOP
TK4,    FIM 0P FLG+9
        SRC 0P
        RDM
        RAR                 / THE CARRY BACK
        LD 5
        XCH 0
        LD 6
        XCH 1               / THE IP BACK
        BBL 0
        ENDIF


/  WEXP - EXPONENT OF R14R15 AT POSITIONS 2 (SIGN), 1, 0
WEXP,   LDM 10
        XCH 12              / BLANK
        LDM 7
        CLC
        SUB 14
        JCN CZ WE1          / 128 OR MORE: POSITIVE
        LDM 11
        XCH 12              / MINUS
        LD 15
        CMA
        CLC
        IAC
        XCH 15              / 128 - FIELD: LOW
        TCC
        XCH 13
        LDM 7
        CLC
        SUB 14
        CLC
        ADD 13
        XCH 14              / HIGH
        JUN WE2
WE1,    LDM 8
        CLC
        ADD 14
        XCH 14              / FIELD - 128
WE2,    CLB
        XCH 13              / TENS
WE3,    LDM 10
        XCH 7
        LD 15
        CLC
        SUB 7
        XCH 6               / LOW - 10
        LDM 15
        ADD 14              / HIGH - BORROW; CARRY IF NO BORROW
        JCN CZ WE4
        XCH 14
        LD 6
        XCH 15
        INC 13
        JUN WE3
WE4,    FIM 2P DSP+2
        LD 12
        JMS PUTA
        LD 13
        JMS PUTA
        LD 15
        JMS PUTA
        BBL 0

/ --------------------------------------------------------------------
/  THE INTERPRETER (ROM 15): THE IP IS R0 R1.
/ --------------------------------------------------------------------
        ORG 3840
        IF TICK = 1
SBF,    JMS TICKS           / BETWEEN TWO INSTRUCTIONS: ONE STEP FOR THE DISPLAY AND
        FIN 1P              / THE KEYS (THE INNER LOOPS OF THE LONG ROUTINES TOO)
        ELSE
SBF,    FIN 1P              / R2 R3 = THE OPCODE
        ENDIF
        ISZ 1 SBF1          / IP + 1
        INC 0
SBF1,   JUN SBD
SBTAKE, FIN 0P              / BRANCH TAKEN: THE IP IS THE TARGET BYTE
        JUN SBF
SBSKIP, ISZ 1 SBF           / NOT TAKEN: OVER THE TARGET BYTE
        INC 0
        JUN SBF
        IF KEYS = 1
SBARG,  FIN 2P              / R4 R5 = THE OPERAND BYTE AT THE IP; IP + 1
        ISZ 1 SBA1
        INC 0
SBA1,   BBL 0
        ENDIF

        OP TSTZ #       = FTSTZ         / CY = 1 IF THE REGISTER IS ZERO
        OP CLR #        = FCLR
        OP SHL #        = FSHL          / R * 10, R7 = THE DIGIT LEAVING
        OP SHLK #       = FSHLK         / R * 10 + K
        OP SHLD #       = FSHLD         / R * 10 + R7
        OP FIN #        = FFIN          / NORMALIZE AND ROUND
        OP LDA #        = FLDA          / A = R
        OP STA C        = R_STAC        / C = A
        OP TNEG A       = R_TNEG
        OP TODD W       = R_TODD
        OP WLD A        = R_WLD
        OP W128         = R_W128
        OP WHI          = R_WHI
        OP WAD B        = R_WAD
        OP WINC         = R_WINC
        OP WSB B        = R_WSB
        OP WDEC         = R_WDEC
        OP WHALF        = R_WHALF
        OP SGNX         = R_SGNX
        OP CNT 13       = R_CNT13
        OP CNT 15       = R_CNT15
        OP ONE D        = R_ONED
        OP ODD D        = R_ODDD
        OP CODD C,D     = R_CODD
        OP CSUB A,B     = R_CSUB
        OP MACK C,A     = R_MACK
        OP LDK B        = R_LDKB
        OP SHRR C       = R_SHRRC
        OP RDIG C,B     = R_RDIG
        OP POS B        = R_POSB
        OP SIGN C       = R_SIGNC
        OP SIGN C,B     = R_SIGNCB
        OP RND0         = R_RND0
        OP CLR S        = R_CLRS
        OP NEG B        = R_NEGB
        OP ALIGN A,B    = R_ALAB
        OP TSGN         = R_TSGN
        OP SUBS C,B     = R_SUBS
        OP SUB C,B,A    = R_SUBCBA
        OP ADD A,B      = R_ADDAB
        OP JMP @        = R_JMP
        IF KEYS = 1         / THE KEYS (SUBROUTINE LEVEL 0)
        OP JENT @       = R_JENT        / THE ENTRY BECOMES X; BRANCH ON AN ERROR
        OP JERR @       = R_JERR        / BRANCH ON AN ERROR
        OP MOV %,%      = R_MOVE        / ANY REGISTER TO ANY: TWO BYTES
        OP CALL OP      = R_COP         / + - X / AS SAVED BY THE KEY
        OP CALL FDIV    = R_CDIV
        OP CALL FMUL    = R_CMUL
        OP CALL FSQRT   = R_CSQR
        OP ONE A        = R_ONEA        / A = 1
        OP CLR X        = R_CLRX
        OP SETL         = R_SETL        / LAST X = X, X = A, LIFT ON
        OP DROP         = R_DROP
        OP PUSH         = R_PUSH
        OP LIFTQ        = R_LIFQ
        OP ENT          = R_ENT
        OP LIFT 0       = R_LIF0
        OP ENT 0        = R_ENT0
        OP MODE STD     = R_MSTD
        OP SHOW         = R_SHOW
        OP SHOW LIFT    = R_SHOWL
        ENDIF
        OP JC @         = R_JC
        OP JNC @        = R_JNC
        OP DJN @        = R_DJN
        OP END          = R_END
        OP ERR          = R_ERR

        VM SOROBAN
/  THE SQUARE ROOT: REMAINDER C = C * 100 + THE NEXT TWO DIGITS;
/  SUBTRACT D = 20 * ROOT + 1, + 3, + 5 ... AS LONG AS IT GOES; THE
/  COUNT IS THE NEXT ROOT DIGIT. THIRTEEN ROOT DIGITS INTO B.
SQRTBC, TSTZ A
        JC SQEND            / ROOT OF 0 = 0
        TNEG A
        JC SQERR            / NEGATIVE - ERROR
        WLD A
        W128                / W = EXPONENT + 256
        SHL A
        SHL A
        TODD W
        JNC SQ2
        WDEC                / ODD: ONE MORE SHIFT, EXPONENT - 1
        SHL A
SQ2,    WHALF
        CLR B
        CLR C
        CLR D
        ONE D
        CNT 13
SQ3,    SHL A
        SHLD C
        SHL A
        SHLD C              / C = C * 100 + THE NEXT TWO DIGITS
        CODD C,D
        SHLK B              / THE ROOT DIGIT
        ODD D
        DJN SQ3
        RDIG C,B
        POS B
        FIN B
SQMOV,  LDA B
SQEND,  END
SQERR,  ERR

/  THE DIVISION, A = A / B: SUBTRACT B AS LONG AS IT GOES, THE COUNT IS
/  THE NEXT QUOTIENT DIGIT; FIFTEEN DIGITS INTO C.
FDIVBC, TSTZ B
        JC SQERR            / DIVISION BY ZERO
        TSTZ A
        JC DVZERO
        SGNX
        WLD A
        WHI
        WSB B
        WDEC
        WDEC                / W = EA - EB + 256 - 2
        CLR C
        CNT 15
DV1,    CSUB A,B
        SHLK C
        SHL A
        DJN DV1
        SIGN C
        RND0
MLFIN,  FIN C
        LDA C
        END
DVZERO, CLR A               / ALSO THE MULTIPLICATION BY ZERO
        END

/  THE MULTIPLICATION, A = A * B: FOR EVERY DIGIT OF B FROM THE LAST
/  C = (C + A * DIGIT) / 10.
FMULBC, TSTZ A
        JC DVZERO
        TSTZ B
        JC DVZERO
        SGNX
        WLD A
        WAD B
        WINC                / W = EA + EB + 256 + 1
        CLR C
        RND0
        CNT 13
ML1,    LDK B
        MACK C,A
        SHRR C
        DJN ML1
        SIGN C
        FIN C
        LDA C
        END

/  THE ADDITION AND SUBTRACTION, A = A + B, A = A - B
FSUBBC, NEG B               / A - B = A + (-B)
FADDBC, TSTZ B
        JC SQEND            / A + 0 = A
        TSTZ A
        JC SQMOV            / 0 + B = B
        ALIGN A,B
        JC SQEND            / 15 DIGITS APART OR MORE: B DOES NOT COUNT
        TSGN
        JC ADS
        ADD A,B
        CLR S
        FIN A
        END
ADS,    STA C               / DIFFERENT SIGNS
        SUBS C,B
        JC MLFIN
        SUB C,B,A           / B WAS THE LARGER
        SIGN C,B
        JMP MLFIN

        IF KEYS = 1
/ --------------------------------------------------------------------
/  THE KEYS. THEY RUN AT LEVEL 0 AND END WITH SHOW (THE DISPLAY). AFTER
/  AN ERROR THE STACK STAYS AS IT WAS.
/ --------------------------------------------------------------------
KINV,   JENT KX             / THE ENTRY BECOMES X (ON AN ERROR: SHOW)
        ONE A
        MOV B,X
        CALL FDIV
        JMP KUN
KSQRT,  JENT KX
        MOV A,X
        CALL FSQRT
        JMP KUN
KSQR,   JENT KX
        MOV A,X
        MOV B,X
        CALL FMUL
        JMP KUN
KOPB,   JENT KX
        MOV A,Y
        MOV B,X
        CALL OP             / + - X / AS THE KEY SAVED IT
        JERR KX
        DROP                / Y = Z, Z = T (X AND LAST X ARE NOT TOUCHED)
KUN,    JERR KX             / ERROR: THE STACK STAYS AS IT WAS
        SETL                / LAST X = X, X = A, LIFT ON
KX,     SHOW
KSWAP,  JENT KX
        MOV C,X
        MOV X,Y
        MOV Y,C
        SHOW LIFT
KRDN,   JENT KX
        MOV C,X
        MOV X,Y
        DROP
        MOV T,C
        SHOW LIFT
KLAST,  JENT KX
        MOV C,L             / PUSH MAY NOT OVERWRITE IT
        LIFTQ
        MOV X,C
        SHOW LIFT
KENTR,  JENT KX
        PUSH
        LIFT 0              / THE NEXT NUMBER REPLACES X
        SHOW
KCLX,   CLR X
        LIFT 0
        ENT 0               / THE ENTRY IS ABANDONED
        SHOW
KSTD,   ENT
        MODE STD
        SHOW LIFT
        ENDIF
        VM OFF

        IF SCI = 1
/ ====================================================================
/  CALC7-10SC, STEP 2 - LN X AND E^X ON THE FLOATING-POINT REGISTERS.
/  THE KEYS KLN AND KEXP RUN AT LEVEL 0 LIKE SQRT; THE CORE LOOPS ARE
/  THOSE OF STEP 1 (asm/sc_bench.asm). A FIXED-POINT REGISTER (UNITS IN
/  CHARACTER 14) IS A FLOATING-POINT REGISTER WITH W = 254 FOR FIN.
/  SCRATCH WHILE A KEY COMPUTES: ENT (THE ENTRY IS DONE) AND L (SETL
/  WRITES LAST X ONLY AT THE END).
/ ====================================================================
        ORG 2991
/  KLN - X = LN X.  LN X = LN M + E LN 10, M IN [1, 10).
KLN,    LDM 0               / THE FUNCTION IN FLG 7: 0 LN, 1 LOG, 2 Y^X, 3 X-TH ROOT
        FIM 1P FLG+7
        SRC 1P
        WRM
KLN0,   JMS ENTCV
        JMS ERRQ
        JCN AN KLX
        JMS SW13            / INSIDE ALWAYS 13 DIGITS
        JMS KLSRC           / A = X (LN, LOG) OR Y (Y^X, ROOT)
        FIM 1P A
        JMS ISZR
        JCN AN KLE          / LN 0
        SRC 1P
        RD0
        JCN AN KLE          / LN OF A NEGATIVE NUMBER
        JMS LNEXP           / ENT = E AS A NUMBER
        FIM 1P A
        JMS SHL
        JMS SHL             / A = M IN FIXED POINT
        JMS LNM
        JMS LNPOST          / A = LN M, FLOATING POINT
        FIM 1P ENT
        JMS ISZR
        JCN AZ KLN1
        JUN KLT             / E = 0: LN M IS LN X
KLN1,   JUN KLN2
KLE,    FIM 1P FLG
        SRC 1P
        LDM 1
        WR2                 / ERROR
KLX,    JUN UNX

        ORG 1235
KLN2,   FIM 1P A
        FIM 2P L
        JMS COPY            / L = LN M
        FIM 1P ENT
        FIM 2P A
        JMS COPY            / A = E
        JMS LN10F           / B = LN 10
        JMS FMUL
        FIM 1P L
        FIM 2P B
        JMS COPY
        JMS FADD            / A = E LN 10 + LN M
        JUN KLT

        ORG 225
KLX3,   JMS SWRD
        FIM 1P A            / LN M ROUNDED AGAIN AS THE SWITCH SAYS
        JMS WLD             / W = E + 128 ...
        LDM 8
        CLC
        ADD 14
        XCH 14
        TCC
        XCH 13              / ... + 128 = E + 256
        FIM 4P 0
        JMS FIN
        JUN UNE

        ORG 1381
/  KEXP - X = E^X.  |X| = N LN 10 + R, R IN [0, LN 10), ALL IN FIXED
/  POINT (14 DIGITS AFTER THE POINT): N BY SUBTRACTING LN 10, COUNTED IN
/  ENT (CHARACTERS 0 1 = UNITS, TENS, 2 = SIGN, 4 = HUNDREDS). E^X =
/  E^R * 10^N. A NEGATIVE X: E^-|X| = E^(LN 10 - R) * 10^-(N + 1).
KEXPA,  JMS SW13            / THE ARGUMENT IS IN L
        FIM 1P ENT
        JMS CLR
        FIM 1P L
        FIM 2P C
        JMS COPY
        JMS RFIX            / C = |X| MOD 100, FIXED POINT
        FIM 1P L
        JMS WLD             / W = E + 128
        LDM 7
        CLC
        SUB 14
        JCN CN KX0          / E BELOW 0: NO HUNDREDS
        CMA                 / HI - 8
        JCN AN KXBIG        / E >= 16
        LDM 2
        CLC
        SUB 15
        JCN CZ KXBIG        / E >= 3: |X| >= 1000
        LD 15
        DAC
        DAC
        JCN AN KX0          / E < 2: NO HUNDREDS
        FIM 1P L+12
        SRC 1P
        RDM
        DAC
        JCN AZ KXH1         / 1XX
        DAC
        JCN AN KXBIG        / 3XX OR MORE
        FIM 6P 0AAH         / 2XX: 86 TIMES LN 10 = 198.02...
        JUN KXH
KXH1,   FIM 6P 0D5H         / 1XX: 43 TIMES LN 10 = 99.01...
KXH,    JMS KXSUB           / R12 R13 COUNT UP TO 256
        ISZ 13 KXH
        ISZ 12 KXH
KX0,    JUN KXR
KXBIG,  FIM 1P L
        SRC 1P
        RD0
        JCN AZ KXE          / E^1000 OR SO: OVERFLOW
        JMS SWRD
        FIM 1P A
        JMS CLR             / E^-1000: ZERO
        JUN KXEND
KXE,    JMS SWRD
        FIM 1P FLG
        SRC 1P
        LDM 1
        WR2
KXX,    JUN UNX

/  KXW - W = 254 + N (- 1), THEN FIN: THE EXPONENT OF THE RESULT
KXW,    FIM 7P 0FEH
        LDM 0
        XCH 13
        FIM 1P ENT
        SRC 1P
        RDM
        XCH 11              / UNITS
        INC 3
        SRC 1P
        RDM
        XCH 10              / TENS
        INC 3
        SRC 1P
        RDM
        XCH 12              / SIGN
KW1,    LD 10
        JCN AN KW2
        LD 11
        JCN AZ KW4
KW2,    LD 11
        JCN AN KW3
        LDM 10
        XCH 11
        LD 10
        DAC
        XCH 10
KW3,    LD 11
        DAC
        XCH 11
        LD 12
        JCN AN KW5
        JMS WINC
        JUN KW1
KW5,    JMS WDEC
        JUN KW1
KW4,    FIM 1P ENT+3
        SRC 1P
        RDM
        JCN AZ KW6
        JMS WDEC            / R WAS MOVED UP BY LN 10
KW6,    JMS SWRD
        FIM 1P A
        FIM 4P 0
        SRC 1P
        LDM 0
        WR0
        JMS FIN
        JUN KXEND

        ORG 409
/  KXR - |X| MOD 100 IN FIXED POINT, THEN LN 10 SUBTRACTED AS LONG AS IT
/  FITS (THE HUNDREDS WERE TAKEN BY KXH: MOD 100 THEY WRAP RIGHT)
KXR,
KR1,    JMS KXTRY           / C >= LN 10: C - LN 10, N + 1
        JCN AN KR1
        FIM 1P L
        SRC 1P
        RD0
        JCN AZ KR3          / X >= 0
        FIM 1P ENT+2
        SRC 1P
        LDM 1
        WRM                 / N NEGATIVE
        FIM 1P C
        JMS ISZR
        JCN AN KR3          / R = 0: E^-|X| = 10^-N
        FIM 1P C
        FIM 2P A
        JMS COPY
        FIM 1P C
        JMS CLR
        FIM 0P <LN10K
        JMS ADDK
        FIM 1P C
        FIM 2P A
        FIM 3P C
        JMS FXSUB           / R = LN 10 - R
        JMS NINC            / N + 1 (A MAGNITUDE)
KR3,    JMS EXPR            / A = E^R
        FIM 1P ENT+4
        SRC 1P
        RDM
        JCN AN KR4
        JUN KXW             / N BELOW 100
KR4,    JUN KXBIG
/  KXSUB - C = C - LN 10 (MOD 100), N + 1;  KXTRY - THE SAME IF C >= LN 10
KXSUB,  FIM 0P <LN10K
        JMS SUBK
        JUN KT1
KXTRY,  FIM 0P <LN10K
        JMS SUBK
        JCN CN KT1
        BBL 0
KT1,    FIM 1P D
        FIM 2P C
        JMS COPY
        JMS NINC
        BBL 1
        ORG 2020
/  NINC - ENT = ENT + 1 (UNITS, TENS, HUNDREDS IN CHARACTER 4)
NINC,   FIM 1P ENT
        SRC 1P
        RDM
        IAC
        DAA
        WRM
        JCN CZ NI1
        INC 3
        SRC 1P
        RDM
        IAC
        DAA
        WRM
        JCN CZ NI1
        FIM 1P ENT+4
        SRC 1P
        LDM 1
        WRM
NI1,    BBL 0

        ORG 680
/  LNEXP - ENT = THE DECIMAL EXPONENT OF A AS A NUMBER
LNEXP,  FIM 1P ENT
        JMS CLR
        FIM 1P A
        SRC 1P
        RD1
        XCH 10
        RD2
        XCH 11              / F = E + 128
        LDM 7
        CLC
        SUB 10
        JCN CN LXN          / BELOW 128: E NEGATIVE
        CMA                 / 15 - (7 - HI) = HI - 8
        XCH 10              / E = F - 128
        LDM 0
        XCH 12
        JUN LX1
LXN,    LDM 0
        CLC
        SUB 11
        XCH 11
        LDM 8
        CMC                 / SUB TAKES THE BORROW INVERTED
        SUB 10
        XCH 10              / |E| = 128 - F
        LDM 1
        XCH 12
LX1,    FIM 7P 0            / R14 R15 = |E| IN DECIMAL
LX2,    LD 10
        JCN AN LX3
        LD 11
        JCN AZ LX4
LX3,    LD 11
        DAC
        XCH 11
        JCN CN LX5
        LD 10
        DAC
        XCH 10
LX5,    LD 15
        IAC
        DAA
        XCH 15
        JCN CZ LX2
        INC 14
        JUN LX2
LX4,    FIM 1P ENT+12
        LD 14
        JCN AZ LX6
        SRC 1P
        WRM
        FIM 1P ENT+11
        SRC 1P
        LD 15
        WRM
        LDM 1
        WR2                 / EXPONENT 1
        JUN LX7
LX6,    LD 15
        JCN AZ LX8          / E = 0: ENT STAYS 0
        SRC 1P
        WRM
LX7,    LD 12
        WR0
LX8,    BBL 0

        ORG 2682
/  LNPOST - A = LN 10 - (C + (10 - A) / 10) = LN M, ROUNDED (FIN)
LNPOST, FIM 1P D
        JMS CLR
        FIM 1P D+15
        SRC 1P
        LDM 1
        WRM                 / D = 10
        FIM 1P D
        FIM 2P A
        FIM 3P B
        JMS FXSUB           / B = 10 - A
        FIM 1P B
        JMS SHR             / ... / 10
        FIM 1P C
        FIM 2P B
        JMS FXADD           / C = C + B
        FIM 1P C
        FIM 2P B
        JMS COPY            / B = C
        FIM 1P C
        JMS CLR
        FIM 0P <LN10K
        JMS ADDK            / C = LN 10
        FIM 1P C
        FIM 2P B
        FIM 3P A
        JMS FXSUB           / A = LN M
        JCN CN FIXFL
        FIM 1P A            / BELOW 0 BY THE ROUNDING OF THE TABLE (M = 1): 0
        JMS CLR
        BBL 0
FIXFL,  FIM 1P A            / A: FIXED POINT TO A ROUNDED NUMBER
        FIM 4P 0
        SRC 1P
        LDM 0
        WR0
        FIM 7P 0FEH
        LDM 0
        XCH 13              / W = 254
        JMS FIN
        BBL 0
/  LN10F - B = LN 10, ROUNDED; C = LN 10 IN FIXED POINT
LN10F,  FIM 1P C
        JMS CLR
        FIM 0P <LN10K
        JMS ADDK
        FIM 1P C
        FIM 2P B
        JMS COPY
        FIM 1P B
        FIM 4P 0
        SRC 1P
        LDM 0
        WR0
        FIM 7P 0FEH
        LDM 0
        XCH 13
        JMS FIN
        BBL 0
/  FXSUB - 3P = 1P - 2P;  FXADD - 1P = 1P + 2P (16 DIGITS)
FXSUB,  STC
FXS1,   SRC 2P
        RDM
        XCH 10
        SRC 1P
        RDM
        XCH 11
        TCS
        SUB 10
        CLC
        ADD 11
        DAA
        SRC 3P
        WRM
        INC 5
        INC 7
        ISZ 3 FXS1
        BBL 0
FXADD,  CLC
FXA1,   SRC 2P
        RDM
        XCH 10
        SRC 1P
        RDM
        ADD 10
        DAA
        WRM
        INC 5
        ISZ 3 FXA1
        BBL 0

        ORG 3167
/  LNM - PSEUDO DIVISION (STEP 1): A = M -> C = SUM, A = LAST X <= 10
LNM,    FIM 0P <TABLE
        FIM 6P 0
        FIM 1P C
        JMS CLR
LN1,    JMS TICKS
        JMS ADDSH
        JMS LE10
        JCN AN LN2
        FIM 1P B
        FIM 2P A
        JMS COPY
        JMS ADDK
        LDM 8
        CLC
        ADD 1
        XCH 1
        JUN LN1
LN2,    LDM 8
        CLC
        ADD 1
        XCH 1
        JCN CZ LN3
        INC 0
LN3,    INC 12
        LDM 14
        CLC
        SUB 12
        JCN AN LN1
        BBL 0
/  EXPR - PSEUDO MULTIPLICATION (STEP 1): C = R -> A = E^R
EXPR,   FIM 0P <TABLE
        FIM 6P 0
        FIM 1P A
        JMS CLR
        FIM 1P A+14
        SRC 1P
        LDM 1
        WRM
EX1,    JMS TICKS
        JMS SUBK
        JCN CZ EX2
        FIM 1P D
        FIM 2P C
        JMS COPY
        JMS ADDSH
        FIM 1P B
        FIM 2P A
        JMS COPY
        LDM 8
        CLC
        ADD 1
        XCH 1
        JUN EX1
EX2,    LD 1
        JCN AN EX3
        INC 0
EX3,    INC 12
        LDM 14
        CLC
        SUB 12
        JCN AN EX1
        BBL 0
/  ADDSH - B = A + A SHIFTED RIGHT BY K (R12)
ADDSH,  FIM 1P A
        FIM 2P A
        LD 12
        XCH 5
        FIM 3P B
        FIM 5P 0
        CLC
AS1,    SRC 2P
        RDM
        XCH 10
        SRC 1P
        RDM
        ADD 10
        DAA
        SRC 3P
        WRM
        INC 3
        INC 7
        ISZ 5 AS1
        LD 3
        JCN AZ AS3
AS2,    SRC 1P
        RDM
        ADD 11
        DAA
        SRC 3P
        WRM
        INC 7
        ISZ 3 AS2
AS3,    BBL 0
/  LE10 - BBL 0 IF B <= 10
LE10,   FIM 1P B+15
        SRC 1P
        RDM
        JCN AZ LEY
        DAC
        JCN AN LEN
        FIM 1P B
LE1,    SRC 1P
        RDM
        JCN AN LEN
        INC 3
        LDM 15
        CLC
        SUB 3
        JCN AN LE1
LEY,    BBL 0
LEN,    BBL 1

        ORG 3408
TABLE,  DB 95H,59H,05H,18H,47H,31H,69H,00H     / K = 0   0.69314718055995
        DB 32H,04H,98H,17H,10H,53H,09H,00H     / K = 1   0.09531017980432
        DB 17H,53H,08H,33H,50H,99H,00H,00H     / K = 2   0.00995033085317
        DB 08H,33H,03H,50H,99H,09H,00H,00H     / K = 3   0.00099950033308
        DB 33H,00H,50H,99H,99H,00H,00H,00H     / K = 4   0.00009999500033
        DB 00H,50H,99H,99H,09H,00H,00H,00H     / K = 5   0.00000999995000
        DB 50H,99H,99H,99H,00H,00H,00H,00H     / K = 6   0.00000099999950
        DB 00H,00H,00H,10H,00H,00H,00H,00H     / K = 7   0.00000010000000
        DB 00H,00H,00H,01H,00H,00H,00H,00H     / K = 8   0.00000001000000
        DB 00H,00H,10H,00H,00H,00H,00H,00H     / K = 9   0.00000000100000
        DB 00H,00H,01H,00H,00H,00H,00H,00H     / K = 10  0.00000000010000
        DB 00H,10H,00H,00H,00H,00H,00H,00H     / K = 11  0.00000000001000
        DB 00H,01H,00H,00H,00H,00H,00H,00H     / K = 12  0.00000000000100
        DB 10H,00H,00H,00H,00H,00H,00H,00H     / K = 13  0.00000000000010
LN10K,  DB 05H,94H,29H,09H,85H,25H,30H,02H     / LN 10 = 2.30258509299405
/  ADDK - C = C + THE CONSTANT AT 0P;  SUBK - D = C - IT, CY = C >= IT
ADDK,   FIM 1P C
        CLC
AK1,    FIN 4P
        SRC 1P
        RDM
        ADD 9
        DAA
        WRM
        INC 3
        SRC 1P
        RDM
        ADD 8
        DAA
        WRM
        INC 1
        ISZ 3 AK1
        BBL 0
SUBK,   FIM 1P C
        FIM 2P D
        STC
SK1,    FIN 4P
        SRC 1P
        RDM
        XCH 10
        TCS
        SUB 9
        CLC
        ADD 10
        DAA
        SRC 2P
        WRM
        INC 3
        INC 5
        SRC 1P
        RDM
        XCH 10
        TCS
        SUB 8
        CLC
        ADD 10
        DAA
        SRC 2P
        WRM
        INC 5
        INC 1
        ISZ 3 SK1
        BBL 0

/  RFIX - C (0 <= C < LN 10) TO FIXED POINT: SHIFTED UNTIL E = -2
        ORG 2268
RFIX,   FIM 1P C
        JMS WLD             / W = E + 128
RF1,    FIM 5P 7EH
        LD 15
        CLC
        SUB 11
        XCH 9
        LD 14
        CMC                 / SUB TAKES THE BORROW INVERTED
        SUB 10              / W - 126, CY = W >= 126
        JCN CZ RF3
        JCN AN RF2
        LD 9
        JCN AZ RF4          / E = -2: DONE
RF2,    JMS SHL             / E ABOVE -2: LEFT
        JMS WDEC
        JUN RF1
RF3,    JMS SHR             / BELOW: RIGHT
        JMS WINC
        JUN RF1
RF4,    BBL 0

        ORG 2528
/  SW13 - ROUND TO 13 DIGITS FOR NOW;  SWRD - FLG 3 = THE SWITCH AGAIN
SW13,   FIM 1P FLG+3
        SRC 1P
        LDM 0
        WRM
        BBL 0
SWRD,   FIM 1P ROM3
        SRC 1P
        RDR
        RAR
        TCC
        FIM 1P FLG+3
        SRC 1P
        WRM
        BBL 0

        ORG 2545
/  KLOG, KYX, KXRY - LOG X, Y^X, Y^(1/X): LN, THEN AS FLG 7 SAYS (KLT)
KLOG,   LDM 1
        JUN KLF
KYX,    LDM 2
        JUN KLF
KXRY,   LDM 3
KLF,    FIM 1P FLG+7
        SRC 1P
        WRM
        JUN KLN0

        ORG 3965
/  KLT - AFTER LN: LN ROUNDED; LOG = / LN 10; Y^X, ROOT: * OR / X, THEN E^
KLT,    FIM 1P FLG+7
        SRC 1P
        RDM
        JCN AN KLT1
        JUN KLX3
KLT1,   DAC
        JCN AN KLT2
        JMS LN10F           / LOG
        JMS SWRD
        JMS FDIV
        JUN UNE
KLT2,   FIM 1P X
        FIM 2P B
        JMS COPY            / B = X
        FIM 1P FLG+7
        SRC 1P
        RDM
        RAR
        JCN CN KLT3
        JMS FMUL            / X LN Y
        JUN KLT4
KLT3,   JMS FDIV            / LN Y / X
KLT4,   JMS ERRQ
        JCN AN KLT5
        FIM 1P A
        FIM 2P L
        JMS COPY
        JUN KEXPA
KLT5,   JUN UNX
/  KEXP, KT10 - E^X, 10^X = E^(X LN 10)
KEXP,   LDM 0
        JUN KEF
KT10,   LDM 4
KEF,    FIM 1P FLG+7
        SRC 1P
        WRM
        JMS ENTCV
        JMS ERRQ
        JCN AN KLT5
        JMS SW13
        FIM 1P X
        FIM 2P A
        JMS COPY            / A = X
        FIM 1P FLG+7
        SRC 1P
        RDM
        JCN AZ KEF1
        JMS LN10F           / 10^X: A = X LN 10
        JMS FMUL
KEF1,   FIM 1P A
        FIM 2P L
        JMS COPY            / L = THE ARGUMENT OF E^
        JUN KEXPA
/  KPI - X = PI (THE STACK LIFTS)
KPI,    JMS ENTCV
        JMS ERRQ
        JCN AN KLT5
        JMS LIFTQ
        FIM 1P A
        JMS CLR             / EXPONENT 0
        FIM 0P <PIK
        FIM 1P A
KP1,    FIN 4P
        SRC 1P
        LD 9
        WRM
        INC 3
        SRC 1P
        LD 8
        WRM
        INC 1
        ISZ 3 KP1
        JMS SETL
        JUN UPD
PIK,    DB 90H,35H,65H,92H,15H,14H,03H,00H     / PI = 3.141592653590

        ORG 488
/  KLSRC - A = X, OR Y FOR Y^X AND THE X-TH ROOT (FLG 7 = 2, 3)
KLSRC,  FIM 2P A
        FIM 1P FLG+7
        SRC 1P
        RDM
        RAR
        RAR
        FIM 1P X
        JCN CZ KLS1
        FIM 1P Y
KLS1,   JUN COPY

        ORG 243
/  KXEND - AFTER E^: Y^X AND THE ROOT DROP THE STACK (OB4)
KXEND,  FIM 1P FLG+7
        SRC 1P
        RDM
        RAR
        RAR
        JCN CZ KXE1
        JUN OB4
KXE1,   JUN UNE

        ORG 1261
/  FSEL - AFTER F, CODES 22 - 30 GO TO JT3: R4 + 12 MOVES THE OFFSET
/  2 * CODE (2CH - 3CH) TO ECH - FCH OF ROM 11
FSEL,   FIM 0P DSP
        SRC 0P
        RD0                 / F PENDING: DSP STATUS 0 (UNUSED BY THE DISPLAY)
        JCN AZ FS9          / NO F
        LD 11
        DAC
        JCN AZ FS9          / CODES 0 - 15: F HAS NO MEANING THERE
        LDM 5
        CLC
        SUB 10
        JCN CN FS9          / CODES 16 - 21: NONE EITHER
        JUN FSB
FS9,    JUN JDISP

        ORG 3045
FSB,    LDM 12
        CLC
        ADD 4
        XCH 4
        JIN 2P
        ORG 3052
JT3,    JUN CLX             / 22 CLX   -> CLX (NO GOLD FUNCTION)
        JUN STD             / 23 X<>Y  -> STD
        JUN KPI             / 24 1/X   -> PI
        JUN SQR             / 25 SQRT  -> X^2
        JUN KXRY            / 26 Y^X   -> X-TH ROOT
        JUN PFIX            / 27 STO   -> FIX
        JUN PSCI            / 28 RCL   -> SCI
        JUN KEXP            / 29 LN    -> E^X
        JUN KT10            / 30 LOG   -> 10^X

        ORG 3821
/  FKEY - F: PENDING FOR THE NEXT KEY (DSP STATUS 0 = 1; FMT CLEARS IT,
/  SO THE FLAG IS SET AFTER THE DISPLAY); F AGAIN CANCELS
FKEY,   FIM 0P DSP
        SRC 0P
        RD0
        JCN AN FK1
        JMS FMT
        FIM 0P DSP
        SRC 0P
        LDM 1
        WR0
        JUN MAIN
FK1,    JUN UPD

        ORG 504
FOFF,   FIM 0P DSP
        SRC 0P
        LDM 0
        WR0                 / F USED UP
        BBL 0
        ENDIF
