/ ====================================================================
/  CALC7-10E/S - CALC7-10E WITH ITS SQUARE ROOT IN SOROBAN BYTE CODE
/
/  THE SAME CALCULATOR AS CALC7-10E (asm/calc10e.asm), KEY FOR KEY AND
/  DIGIT FOR DIGIT. ONE DIFFERENCE: FSQRT IS NO LONGER 4004 CODE BUT
/  BYTE CODE FOR A SMALL MACHINE OF OUR OWN, INTERPRETED BY THE 4004 -
/  BUSICOM'S METHOD OF 1971 (docs/SOROBAN.md, STEP 2). THE INTERPRETER,
/  ITS ROUTINES AND THE BYTE CODE ARE IN ROM 15, AT THE END OF THIS FILE.
/  EVERYTHING ELSE IS UNCHANGED, SO THE TWO FIRMWARES CAN BE MEASURED
/  AGAINST EACH OTHER.
/
/
/  VERSION  P1V3R35          MAGIC  MCS4TWIN-P1V3R35-20261219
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
DEBN = 4                    / IDLE SCANS BEFORE THE NEXT KEY IS ACCEPTED

        ORG 0

/ --------------------------------------------------------------------
/  POWER ON
/ --------------------------------------------------------------------
START,  FIM 0P FLG
        JMS CLR
        FIM 0P FLG
        SRC 0P
        CLB
        WR0                 / LIFT OFF
        WR1                 / NO ENTRY
        WR2                 / NO ERROR
        WR3                 / DEBOUNCE COUNTER 0
        JMS CLRALL
        FIM 0P M0
        JMS CLR
        FIM 0P M0+16
        JMS CLR
        FIM 0P M0+32
        JMS CLR
        FIM 0P M0+48
        JMS CLR
        JUN UPD

/ --------------------------------------------------------------------
/  MAIN LOOP - LIGHT THE FOURTEEN DIGITS, READ THE KEYBOARD, DEBOUNCE
/ --------------------------------------------------------------------
MAIN,   JMS SCAN            / R10 = KEY CODE, R11 = 1 OR 2 IF A KEY IS DOWN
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
KEY,    FIM 0P ROM3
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
KY4,    JUN JDISP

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
CHX,    FIM 0P X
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
ENTER,  JMS ENTCV
        JMS ERRQ
        JCN AN ENX
        JMS PUSH
        FIM 0P FLG
        SRC 0P
        CLB
        WR0                 / THE NEXT NUMBER REPLACES X
ENX,    JUN UPD
CLX,    FIM 0P X
        JMS CLR
        FIM 0P FLG
        SRC 0P
        CLB
        WR0                 / LIFT OFF
        WR1                 / ENTRY ABANDONED
        JUN UPD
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
/  SHL - REGISTER * 10, A ZERO ENTERS CHARACTER 0.
/  SHLD - THE DIGIT IN R7 ENTERS CHARACTER 0.
/  BOTH: R7 = DIGIT LEAVING CHARACTER 15.
SHL,    CLB
        XCH 7
SHLD,   CLB
        XCH 1
        LDM 0
        XCH 6
SHL1,   SRC 0P
        RDM
        XCH 7
        WRM
        INC 1
        ISZ 6 SHL1
        BBL 0

/  SHR - REGISTER / 10, A ZERO ENTERS CHARACTER 15. R7 = DIGIT LEAVING
/  CHARACTER 0.
SHR,    LDM 15
        XCH 1
        CLB
        XCH 7
        LDM 0
        XCH 6
SHR1,   SRC 0P
        RDM
        XCH 7
        WRM
        LD 1
        DAC
        XCH 1
        ISZ 6 SHR1
        BBL 0

/  CLR - THE REGISTER BECOMES ZERO: 16 CHARACTERS 0, SIGN +,
/  EXPONENT 128, STATUS 3 = 0
CLR,    CLB
        XCH 1
CL1,    SRC 0P
        CLB
        WRM
        ISZ 1 CL1
        WR0
        WR2
        WR3
        LDM 8
        WR1
        BBL 0

/  ISZR - BBL 1 IF ALL 16 CHARACTERS ARE ZERO, ELSE BBL 0
ISZR,   CLB
        XCH 1
        LDM 0
        XCH 6
IZ1,    SRC 0P
        RDM
        JCN AN IZ2
        INC 1
        ISZ 6 IZ1
        BBL 1
IZ2,    BBL 0

        ORG 512

/  COPY - REGISTER (R0) TO REGISTER (R2): 16 CHARACTERS AND 4 STATUS
COPY,   CLB
        XCH 1
        CLB
        XCH 3
        LDM 0
        XCH 6
CP1,    SRC 0P
        RDM
        SRC 1P
        WRM
        INC 1
        INC 3
        ISZ 6 CP1
        SRC 0P
        RD0
        SRC 1P
        WR0
        SRC 0P
        RD1
        SRC 1P
        WR1
        SRC 0P
        RD2
        SRC 1P
        WR2
        SRC 0P
        RD3
        SRC 1P
        WR3
        BBL 0

/  BADD - DECIMAL ADD (1P) = (1P) + (0P). R6 = 16 - NUMBER OF DIGITS.
/  RETURNS WITH THE CARRY OF THE LAST DIGIT.
BADD,   CLC
BADD1,  SRC 0P
        RDM
        SRC 1P
        ADM
        DAA
        WRM
        INC 1
        INC 3
        ISZ 6 BADD1
        BBL 0

/  BSUBB - THE SAME WITH A BORROW COMING IN: (2P) = (1P) - (0P) - 1
BSUBB,  CLC
        JUN BSUB1

/  BSUB - DECIMAL SUBTRACT (2P) = (1P) - (0P). R6 = 16 - NUMBER OF
/  DIGITS. RETURNS CARRY = 1 IF NO BORROW OCCURRED.
BSUB,   STC
BSUB1,  TCS
        SRC 0P
        SBM
        CLC
        SRC 1P
        ADM
        DAA
        SRC 2P
        WRM
        INC 1
        INC 3
        INC 5
        ISZ 6 BSUB1
        BBL 0

/  INCK - ADD ONE AT CHARACTER R1, CARRIES MOVE UP. R6 = 16 - NUMBER OF
/  CHARACTERS FROM R1 ON.
INCK,   STC
IK1,    SRC 0P
        LDM 0
        ADM
        DAA
        WRM
        INC 1
        ISZ 6 IK1
        BBL 0

/  WLD - W = EXPONENT FIELD OF THE REGISTER (STATUS 1, 2)
WLD,    SRC 0P
        RD1
        XCH 14
        RD2
        XCH 15
        CLB
        XCH 13
        BBL 0

/  WAD - W = W + EXPONENT FIELD OF THE REGISTER
WAD,    SRC 0P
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

/  WSB - W = W - EXPONENT FIELD OF THE REGISTER (12 BITS)
WSB,    SRC 0P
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

/  WINC, WDEC - W = W + 1, W = W - 1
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

/  WST - EXPONENT FIELD OF THE REGISTER = W - 128 (W MUST BE 157-355)
WST,    SRC 0P
        LD 15
        WR2
        LDM 8
        CLC
        ADD 14
        WR1
        BBL 0

/  W128 - W = W + 128
W128,   LDM 8
        CLC
        ADD 14
        XCH 14
        TCC
        ADD 13
        XCH 13
        BBL 0

        ORG 768

/ --------------------------------------------------------------------
/  FIN - FINISH A RESULT. REGISTER IN R0: MANTISSA IN CHARACTERS 0-15,
/  SIGN IN STATUS 0. R8 = DIGIT BELOW CHARACTER 0, R9 = THE ONE BELOW
/  IT. W = EXPONENT + 256 OF A MANTISSA WITH ITS POINT AFTER CHARACTER 12.
/  1. DIGITS ABOVE CHARACTER 12 ARE SHIFTED OUT TO THE RIGHT, W + 1.
/  2. NORMALIZE: SHIFT LEFT UNTIL CHARACTER 12 IS NOT ZERO, W - 1.
/  3. ROUND HALF UP TO 13 DIGITS. 4. WITH THE SWITCH ON TEN DIGITS
/  ROUND AGAIN TO 10. 5. EXPONENT ABOVE 99: ERROR. BELOW -99: ZERO.
/ --------------------------------------------------------------------
FIN,    JMS ISZR
        JCN AZ FN1
        JUN FNZ             / A ZERO MANTISSA IS +0
FN1,    LDM 13
        XCH 1
        SRC 0P
        RDM
        JCN AN FNR
        INC 1
        SRC 0P
        RDM
        JCN AN FNR
        INC 1
        SRC 0P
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
        XCH 1
        SRC 0P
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
FN3,    FIM 1P FLG+3
        SRC 1P
        RDM
        JCN AN FN4          / TEN DIGITS: ROUNDED ONCE, AT THE TENTH DIGIT
        LDM 4
        CLC
        SUB 8
        JCN CN FN4          / BELOW 5 - NO ROUNDING
        CLB
        XCH 1
        LDM 0
        XCH 6
        JMS INCK            / ROUND UP
        CLB
        XCH 8
        CLB
        XCH 9
        JUN FN1             / A CARRY MAY HAVE REACHED CHARACTER 13
FN4,    FIM 1P FLG+3
        SRC 1P
        RDM
        JCN AZ FN6          / GUARD DIGITS KEPT
        LDM 2
        XCH 1
        SRC 0P
        RDM                 / FIRST DIGIT BEYOND TEN
        XCH 7
        LDM 4
        CLC
        SUB 7
        JCN CN FN5          / BELOW 5
        LDM 3
        XCH 1
        LDM 3
        XCH 6
        JMS INCK            / ROUND UP AT THE TENTH DIGIT
FN5,    CLB
        XCH 1
        SRC 0P
        CLB
        WRM
        INC 1
        SRC 0P
        WRM
        INC 1
        SRC 0P
        WRM                 / NO GUARD DIGITS
        LDM 13
        XCH 1
        SRC 0P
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
FNE,    FIM 1P FLG
        SRC 1P
        LDM 1
        WR2                 / ERROR
        BBL 0
FNZ,    JMS CLR
        BBL 0

/ --------------------------------------------------------------------
/  ERRQ - BBL 1 IF THE ERROR FLAG IS SET
/ --------------------------------------------------------------------
ERRQ,   FIM 0P FLG
        SRC 0P
        RD2
        JCN AN EQ1
        BBL 0
EQ1,    BBL 1

/ --------------------------------------------------------------------
/  PUSH - T = Z, Z = Y, Y = X.  DROP - Y = Z, Z = T.
/ --------------------------------------------------------------------
PUSH,   FIM 0P Z
        FIM 1P T
        JMS COPY
        FIM 0P Y
        FIM 1P Z
        JMS COPY
        FIM 0P X
        FIM 1P Y
        JMS COPY
        BBL 0
DROP,   FIM 0P Z
        FIM 1P Y
        JMS COPY
        FIM 0P T
        FIM 1P Z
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
BG2,    FIM 0P ENT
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
CLRALL, FIM 0P X
        JMS CLR
        FIM 0P Y
        JMS CLR
        FIM 0P Z
        JMS CLR
        FIM 0P T
        JMS CLR
        FIM 0P L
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
JDISP,  JIN 2P

/ --------------------------------------------------------------------
/  OPB - BINARY OPERATION, R10 = 0 PLUS, 1 MINUS, 2 TIMES, 3 DIVIDE
/ --------------------------------------------------------------------
OPB,    FIM 0P FLG+8
        SRC 0P
        LD 10
        WRM                 / SAVE THE OPERATION
        JMS ENTCV
        JMS ERRQ
        JCN AN OBX
        FIM 0P Y
        FIM 1P A
        JMS COPY
        FIM 0P X
        FIM 1P B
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

/  SETL - LAST X = X, X = A, LIFT ON
SETL,   FIM 0P X
        FIM 1P L
        JMS COPY
        FIM 0P A
        FIM 1P X
        JMS COPY
        FIM 0P FLG
        SRC 0P
        LDM 1
        WR0
        BBL 0

/ --------------------------------------------------------------------
/  UNARY OPERATIONS: 1/X, SQRT, X^2
/ --------------------------------------------------------------------
INV,    JMS ENTCV
        JMS ERRQ
        JCN AN UNX
        FIM 0P A
        JMS CLR
        FIM 0P A+12
        SRC 0P
        LDM 1
        WRM                 / A = 1
        FIM 0P X
        FIM 1P B
        JMS COPY
        JMS FDIV
        JUN UNE
SQRT,   JMS ENTCV
        JMS ERRQ
        JCN AN UNX
        FIM 0P X
        FIM 1P A
        JMS COPY
        JMS FSQRT
        JUN UNE
SQR,    JMS ENTCV
        JMS ERRQ
        JCN AN UNX
        FIM 0P X
        FIM 1P A
        JMS COPY
        FIM 0P X
        FIM 1P B
        JMS COPY
        JMS FMUL
UNE,    JMS ERRQ
        JCN AN UNX
        JMS SETL
UNX,    JUN UPD

        ORG 2816

/ --------------------------------------------------------------------
/  STACK KEYS: X<>Y, RDN, LASTX
/ --------------------------------------------------------------------
SWAP,   JMS ENTCV
        JMS ERRQ
        JCN AN SKX
        FIM 0P X
        FIM 1P C
        JMS COPY
        FIM 0P Y
        FIM 1P X
        JMS COPY
        FIM 0P C
        FIM 1P Y
        JMS COPY
        JUN LIFT1
RDN,    JMS ENTCV
        JMS ERRQ
        JCN AN SKX
        FIM 0P X
        FIM 1P C
        JMS COPY
        FIM 0P Y
        FIM 1P X
        JMS COPY
        JMS DROP
        FIM 0P C
        FIM 1P T
        JMS COPY
        JUN LIFT1
LASTX,  JMS ENTCV
        JMS ERRQ
        JCN AN SKX
        FIM 0P L
        FIM 1P C
        JMS COPY            / PUSH MAY NOT OVERWRITE IT
        JMS LIFTQ
        FIM 0P C
        FIM 1P X
        JMS COPY
LIFT1,  FIM 0P FLG
        SRC 0P
        LDM 1
        WR0
        JUN UPD

SKX,    JUN UPD

/  LIFTQ - PUSH IF THE LIFT IS ON
LIFTQ,  FIM 0P FLG
        SRC 0P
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
STD,    JMS ENTCV
        FIM 0P FLG+1
        SRC 0P
        CLB
        WRM                 / MODE STD
        JUN LIFT1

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
PSTO1,  JMS MEMR            / R2 = MEMORY REGISTER, CARRY IF N > 3
        JCN CN PFX9
        FIM 0P X
        JMS COPY
        JUN LIFT1
PRCL1,  JMS MEMR
        JCN CN PFX9
        LD 2
        XCH 11              / SAVE THE REGISTER
        JMS LIFTQ
        LD 11
        XCH 0
        FIM 1P X
        JMS COPY
        JUN LIFT1
PFX9,   JUN UPD

/  MEMR - R2 = REGISTER NUMBER OF MEMORY R10, R3 = 0. CARRY IF R10 > 3.
MEMR,   LDM 12
        CLC
        ADD 10
        XCH 2
        CLB
        XCH 3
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
ENTCV,  FIM 0P FLG
        SRC 0P
        RD1
        JCN AN EC1
        BBL 0               / NO ENTRY RUNNING
EC1,    CLB
        WR1                 / ENTRY FINISHED
        FIM 0P ENT
        FIM 1P X
        JMS COPY            / DIGITS AND SIGN
        FIM 0P X+13
        SRC 0P
        CLB
        WRM
        INC 1
        SRC 0P
        WRM
        INC 1
        SRC 0P
        WRM                 / THE EXPONENT DIGITS ARE NOT PART OF IT
        FIM 0P FLG+5
        SRC 0P
        RDM
        XCH 15
        CLB
        XCH 14
        LDM 1
        XCH 13              / W = 256 + DIGITS BEFORE THE POINT
        JMS WDEC            / - 1: THE POINT FOLLOWS THE FIRST DIGIT
        FIM 0P ENT+14
        SRC 0P
        RDM
        XCH 10              / TENS OF THE EXPONENT
        FIM 0P ENT+13
        SRC 0P
        RDM
        XCH 11              / UNITS
        FIM 0P ENT
        SRC 0P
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
        FIM 0P X
        SRC 0P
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

/ --------------------------------------------------------------------
/  FSUB - A = A - B.  FADD - A = A + B.
/  BOTH NUMBERS ARE SHIFTED LEFT BY ONE DIGIT FIRST, SO THE ALIGNMENT
/  KEEPS ONE DIGIT MORE. THE NUMBER WITH THE SMALLER EXPONENT (B AFTER
/  AN EXCHANGE) IS SHIFTED RIGHT; ITS LAST DROPPED DIGIT ROUNDS A SUM.
/  DIFFERENT SIGNS SUBTRACT THE SMALLER MAGNITUDE FROM THE LARGER.
/ --------------------------------------------------------------------
FSUB,   FIM 0P B
        SRC 0P
        RD0
        CMA
        RAR
        TCC
        WR0
FADD,   FIM 0P B
        JMS ISZR
        JCN AZ FA1
        BBL 0               / A + 0 = A
FA1,    FIM 0P A
        JMS ISZR
        JCN AZ FA2
        FIM 0P B
        FIM 1P A
        JMS COPY            / 0 + B = B
        BBL 0
FA2,    FIM 0P A
        SRC 0P
        RD2
        XCH 11
        RD1
        XCH 10              / R10R11 = EXPONENT FIELD OF A
        FIM 0P B
        SRC 0P
        RD2
        CMA
        STC
        ADD 11
        XCH 11
        RD1
        CMA
        ADD 10
        XCH 10              / R10R11 = EA - EB, CARRY IF EA >= EB
        JCN CN FA3
        FIM 0P A            / EXCHANGE A AND B
        FIM 1P C
        JMS COPY
        FIM 0P B
        FIM 1P A
        JMS COPY
        FIM 0P C
        FIM 1P B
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
FA3,    LD 10
        JCN AN FAX          / DIFFERENCE 16 OR MORE - B DOES NOT COUNT
        LD 11
        IAC
        JCN CN FAX          / DIFFERENCE 15
        FIM 0P A
        JMS SHL             / ONE MORE DIGIT FOR BOTH
        FIM 0P B
        JMS SHL
        FIM 0P A
        JMS WLD
        JMS W128
        JMS WDEC            / W = EXPONENT OF A + 256 - 1 (THE SHIFT)
        CLB
        XCH 8
        CLB
        XCH 9
FA4,    LD 11
        JCN AZ FA5
        DAC
        XCH 11
        FIM 0P B
        JMS SHR             / ALIGN B
        LD 8
        JCN AZ FA4B
        LDM 1
        XCH 9               / R9 = 1: A DIGIT BELOW THE LAST DROPPED ONE IS NOT 0
FA4B,   LD 7
        XCH 8
        JUN FA4
FA5,    FIM 0P A
        SRC 0P
        RD0
        XCH 12
        FIM 0P B
        SRC 0P
        RD0
        CLC
        SUB 12
        JCN AN FAS          / DIFFERENT SIGNS
        FIM 0P B
        FIM 1P A
        LDM 0
        XCH 6
        JMS BADD            / A = A + B
        CLB
        XCH 9
        FIM 0P A
        JMS FIN
FAX,    BBL 0
FAS,    FIM 0P A
        FIM 1P C
        JMS COPY            / C = A
        FIM 0P B
        FIM 1P C
        FIM 2P C
        LDM 0
        XCH 6
        LD 8
        JCN AN FAS2
        LD 9
        JCN AZ FAS0         / NOTHING LOST - EXACT
FAS2,   JMS BSUBB           / B LOST DIGITS: C = A - B - 1, A IS LARGER
        LDM 10
        CLC
        SUB 9               / 9 IF MORE DIGITS WERE LOST BELOW IT
        CLC
        SUB 8
        XCH 8               / AND THE DIGIT BELOW IS 10 - THE DROPPED ONE
        CLB
        XCH 9
        JUN FAS1
FAS0,   JMS BSUB            / C = A - B
        JCN CN FAS1
        FIM 0P A
        FIM 1P B
        FIM 2P C
        LDM 0
        XCH 6
        JMS BSUB            / B WAS LARGER: C = B - A
        FIM 0P B
        SRC 0P
        RD0
        FIM 0P C
        SRC 0P
        WR0                 / WITH THE SIGN OF B
FAS1,   FIM 0P C
        JMS FIN
        FIM 0P C
        FIM 1P A
        JMS COPY
        BBL 0

        ORG 1536

/ --------------------------------------------------------------------
/  FMUL - A = A * B. SHIFT AND ADD FROM THE LAST DIGIT OF B: FOR EVERY
/  DIGIT C = (C + A * DIGIT) / 10. THE DROPPED DIGITS ARE EXACT, THE
/  LAST TWO ROUND. C = THE FIRST 13 OR 12 DIGITS OF THE PRODUCT.
/ --------------------------------------------------------------------
FMUL,   FIM 0P A
        JMS ISZR
        JCN AN FMZ
        FIM 0P B
        JMS ISZR
        JCN AN FMZ
        JMS SGNX            / R12 = SIGN OF THE RESULT
        FIM 0P A
        JMS WLD
        FIM 0P B
        JMS WAD
        JMS WINC            / W = EA + EB + 256 + 1
        FIM 0P C
        JMS CLR
        CLB
        XCH 8
        CLB
        XCH 9
        CLB
        XCH 10              / CHARACTER OF B: THE MULTIPLIER DIGIT
FM1,    LD 10
        XCH 5
        LDM 6               / REGISTER B
        XCH 4
        SRC 2P
        RDM
        XCH 11
FM2,    LD 11
        JCN AZ FM3
        DAC
        XCH 11
        FIM 0P A
        FIM 1P C
        LDM 0
        XCH 6
        JMS BADD            / C = C + A
        JUN FM2
FM3,    FIM 0P C
        JMS SHR
        LD 8
        XCH 9
        LD 7
        XCH 8
        INC 10
        LDM 13
        CLC
        SUB 10
        JCN AN FM1          / THIRTEEN DIGITS
        FIM 0P C
        SRC 0P
        LD 12
        WR0
        JMS FIN
        FIM 0P C
        FIM 1P A
        JMS COPY
        BBL 0
FMZ,    FIM 0P A
        JMS CLR
        BBL 0

/  SGNX - R12 = SIGN OF A EXCLUSIVE OR SIGN OF B
SGNX,   FIM 0P A
        SRC 0P
        RD0
        XCH 12
        FIM 0P B
        SRC 0P
        RD0
        CLC
        ADD 12
        RAR
        TCC
        XCH 12
        BBL 0

/ --------------------------------------------------------------------
/  FDIV - A = A / B. RESTORING DIVISION: FIFTEEN QUOTIENT DIGITS INTO C,
/  A IS THE REMAINDER. THE FIRST DIGIT IS 0 IF A < B: THEN 14 DIGITS
/  COUNT, ELSE 15. FIN SHIFTS ONE OR TWO OUT AND ROUNDS.
/ --------------------------------------------------------------------
FDIV,   FIM 0P B
        JMS ISZR
        JCN AN FDE          / DIVISION BY ZERO
        FIM 0P A
        JMS ISZR
        JCN AN FMZ
        JMS SGNX
        FIM 0P A
        JMS WLD
        INC 13              / + 256
        FIM 0P B
        JMS WSB
        JMS WDEC
        JMS WDEC            / W = EA - EB + 256 - 2
        FIM 0P C
        JMS CLR
        LDM 1
        XCH 10              / FIFTEEN QUOTIENT DIGITS
FD1,    CLB
        XCH 11
FD2,    FIM 0P B
        FIM 1P A
        FIM 2P A
        LDM 0
        XCH 6
        JMS BSUB            / A = A - B
        JCN CZ FD3
        INC 11
        JUN FD2
FD3,    FIM 0P B
        FIM 1P A
        LDM 0
        XCH 6
        JMS BADD            / ONE TOO MANY - RESTORE
        LD 11
        XCH 7
        FIM 0P C
        JMS SHLD            / THE DIGIT ENTERS THE QUOTIENT
        FIM 0P A
        JMS SHL             / REMAINDER * 10
        ISZ 10 FD1
        FIM 0P C
        SRC 0P
        LD 12
        WR0
        CLB
        XCH 8
        CLB
        XCH 9
        JMS FIN
        FIM 0P C
        FIM 1P A
        JMS COPY
        BBL 0
FDE,    FIM 0P FLG
        SRC 0P
        LDM 1
        WR2                 / ERROR
        BBL 0

        ORG 1792

/ --------------------------------------------------------------------
/  FSQRT - A = SQUARE ROOT OF A. THE METHOD IS THAT OF CALC7-10E
/  (DIGIT BY DIGIT WITH ODD NUMBERS), WRITTEN AS SOROBAN BYTE CODE IN
/  ROM 15 (SQRTBC). HERE ONLY THE ENTRY: THE PSEUDO IP 4P POINTS TO THE
/  FIRST BYTE, THE INTERPRETER TAKES OVER. ITS END RETURNS FROM HERE.
/ --------------------------------------------------------------------
FSQRT,  FIM 4P <SQRTBC         / LOW BYTE: THE CODE IS IN PAGE 15
        JUN SBNEXT

        ORG 2048

/ --------------------------------------------------------------------
/  FMT - FILL THE DISPLAY BUFFER. ERROR, ENTRY AS TYPED, OR X IN THE
/  DISPLAY MODE: STD UP TO TEN DIGITS (FIXED FOR EXPONENTS 0 TO 9,
/  POINT FIRST FOR -1, ELSE SCIENTIFIC), FIX N, SCI N.
/  D IS A COPY OF X, ROUNDED TO THE DIGITS SHOWN.
/ --------------------------------------------------------------------
FMT,    FIM 0P DSP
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
FT3,    FIM 0P X
        FIM 1P D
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
        FIM 0P D            / STD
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
RNDK,   LDM 12
        CLC
        SUB 9
        XCH 1               / R1 = 12 - K: FIRST DIGIT DROPPED
        LDM 8
        XCH 0               / REGISTER D
        SRC 0P
        RDM
        XCH 7
        LDM 4
        CLC
        SUB 7
        JCN CN RK1          / BELOW 5
        INC 1
        LD 1
        XCH 6
        JMS INCK
RK1,    CLB
        XCH 1
        LDM 3
        CLC
        ADD 9
        XCH 6               / 13 - K CHARACTERS
RK2,    SRC 0P
        CLB
        WRM
        INC 1
        ISZ 6 RK2
        LDM 13
        XCH 1
        SRC 0P
        RDM
        JCN AZ RK3
        JMS SHR             / 9.99.. BECAME 10
        SRC 0P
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

/ ====================================================================
/  ROM 15 - SOROBAN: INTERPRETER, ROUTINES, BYTE CODE
/
/  THE MACHINE. A PSEUDO INSTRUCTION IS ONE BYTE: THE LOW ADDRESS OF
/  THE ROUTINE IN THIS PAGE THAT CARRIES IT OUT (DISPATCH WITH JIN).
/  A BRANCH HAS A SECOND BYTE, ITS TARGET IN THIS PAGE. THE TABLE IS
/  WRITTEN HERE AS OP LINES; THE ASSEMBLER TAKES EACH OPCODE FROM THE
/  ADDRESS OF ITS ROUTINE AND CHECKS IT (docs/VM141_ASM.md).
/
/  REGISTERS. PSEUDO IP: 4P (R8 R9) - FREE WHILE THE ROOT IS FOUND, THE
/  ROUNDING DIGIT IS SET ONLY AT THE END. CARRY: SET BY A TEST OR AN
/  ARITHMETIC ROUTINE, READ BY THE NEXT BRANCH; FETCH AND DISPATCH
/  LEAVE IT ALONE. R7 CARRIES THE DIGIT FROM SHL TO SHLD, R10 COUNTS
/  THE ROOT DIGITS, R11 COUNTS THE ODD NUMBERS - AS IN CALC7-10E.
/
/  STACK. FSQRT IS CALLED AT LEVEL 1; THE INTERPRETER RUNS THERE TOO
/  (ONLY JUN BETWEEN ITS PARTS). ROUTINES CALL PRIMITIVES AT LEVEL 2,
/  WHICH MAY CALL LEVEL 3 (FIN). END IS BBL 0: BACK TO THE CALLER.
/ ====================================================================

        OP TSTZ A       = R_TSTZ        / CY = 1 IF A IS ZERO
        OP TNEG A       = R_TNEG        / CY = 1 IF A IS NEGATIVE
        OP WLD A        = R_WLD         / W = EXPONENT OF A + 256
        OP SHL A        = R_SHLA        / A * 10, R7 = DIGIT LEAVING
        OP TODD W       = R_TODD        / CY = 1 IF W IS ODD
        OP WDEC         = R_WDEC        / W = W - 1
        OP WHALF        = R_WHALF       / W = W / 2 + 128 (THE ROOT'S EXPONENT)
        OP CLR B        = R_CLRB
        OP CLR C        = R_CLRC
        OP CLR D        = R_CLRD
        OP ONE D        = R_ONED        / D = 1
        OP CNT 13       = R_CNT13       / R10: THIRTEEN TURNS
        OP SHLD C       = R_SHLDC       / C = C * 10 + R7
        OP CLR K        = R_CLRK        / R11 = 0
        OP INC K        = R_INCK        / R11 = R11 + 1
        OP SUB C,D      = R_SUBCD       / C = C - D, CY = 0 ON BORROW
        OP ADD C,D      = R_ADDCD       / C = C + D
        OP INC D        = R_INCD        / D = D + 1
        OP SHLK B       = R_SHLKB       / B = B * 10 + R11
        OP ODD D        = R_ODDD        / D = 10 * (D - 1) + 1
        OP JC @         = R_JC          / BRANCH IF CY = 1
        OP JNC @        = R_JNC         / BRANCH IF CY = 0
        OP JMP @        = R_JMP
        OP DJN @        = R_DJN         / R10 + 1, BRANCH UNLESS IT WRAPS TO 0
        OP END          = R_END         / BACK TO THE CALLER
        OP ERR          = R_ERR         / ERROR (AS FDIV): BACK TO THE CALLER
        OP RNDQ B       = R_RNDQ        / ROUND B BY THE REMAINDER, A = B, END

        ORG 3840

/ --------------------------------------------------------------------
/  THE INTERPRETER: FETCH, ADVANCE, DISPATCH - 10 BYTES
/ --------------------------------------------------------------------
SBNEXT, LD 8
        XCH 0
        LD 9
        XCH 1               / 0P = PSEUDO IP
        FIN 1P              / R2 R3 = THE OPCODE (FROM THIS PAGE)
        ISZ 9 SBDISP
        INC 8
SBDISP, JIN 1P              / TO THE ROUTINE: THE OPCODE IS ITS ADDRESS
SBTGT,  LD 8                / BRANCH TAKEN: IP = THE TARGET BYTE
        XCH 0
        LD 9
        XCH 1
        FIN 4P
        JUN SBNEXT
SBSKIP, ISZ 9 SBNEXT        / BRANCH NOT TAKEN: STEP OVER THE TARGET
        INC 8
        JUN SBNEXT

/ --------------------------------------------------------------------
/  THE ROUTINES. EACH ENDS WITH JUN SBNEXT, EXCEPT BRANCHES AND END.
/ --------------------------------------------------------------------
R_TSTZ, FIM 0P A
        JMS ISZR            / A = 1 IF ZERO
        RAR
        JUN SBNEXT
R_TNEG, FIM 0P A
        SRC 0P
        RD0                 / SIGN
        RAR
        JUN SBNEXT
R_WLD,  FIM 0P A
        JMS WLD
        JMS W128
        JUN SBNEXT
R_SHLA, FIM 0P A
        JMS SHL
        JUN SBNEXT
R_TODD, LD 15
        RAR
        JUN SBNEXT
R_WDEC, JMS WDEC
        JUN SBNEXT
R_WHALF, CLC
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
        JUN SBNEXT
R_CLRB, FIM 0P B
        JUN RCLR
R_CLRC, FIM 0P C
        JUN RCLR
R_CLRD, FIM 0P D
RCLR,   JMS CLR
        JUN SBNEXT
R_ONED, FIM 0P D
        SRC 0P
        LDM 1
        WRM
        JUN SBNEXT
R_CNT13, LDM 3
        XCH 10
        JUN SBNEXT
R_SHLDC, FIM 0P C
        JMS SHLD
        JUN SBNEXT
R_CLRK, CLB
        XCH 11
        JUN SBNEXT
R_INCK, INC 11
        JUN SBNEXT
R_SUBCD, FIM 0P D
        FIM 1P C
        FIM 2P C
        LDM 0
        XCH 6
        JMS BSUB
        JUN SBNEXT
R_ADDCD, FIM 0P D
        FIM 1P C
        LDM 0
        XCH 6
        JMS BADD
        JUN SBNEXT
R_INCD, FIM 0P D
        LDM 0
        XCH 6
        JMS INCK
        JUN SBNEXT
R_SHLKB, LD 11
        XCH 7
        FIM 0P B
        JMS SHLD
        JUN SBNEXT
R_ODDD, FIM 0P D
        SRC 0P
        RDM
        DAC
        WRM                 / D - 1
        JMS SHL
        FIM 0P D
        SRC 0P
        LDM 1
        WRM
        JUN SBNEXT
R_JC,   JCN CN SBTGT
        JUN SBSKIP
R_JNC,  JCN CZ SBTGT
        JUN SBSKIP
R_JMP,  JUN SBTGT
R_DJN,  ISZ 10 SBTGT
        JUN SBSKIP
R_END,  BBL 0
R_ERR,  JUN FDE
R_RNDQ, FIM 0P C            / ROUNDING DIGIT FROM THE REMAINDER - NEEDS
        FIM 1P B            / R8 R9, WHICH HOLD THE PSEUDO IP: SO THIS
        FIM 2P D            / LAST STEP ENDS THE BYTE CODE ITSELF
        LDM 0
        XCH 6
        JMS BSUB            / ROOT - REMAINDER
        LDM 0
        JCN CN RQ1
        LDM 5               / REMAINDER > ROOT: THE NEXT DIGIT IS 5 OR MORE
RQ1,    XCH 8
        CLB
        XCH 9
        FIM 0P B
        SRC 0P
        CLB
        WR0
        JMS FIN
        FIM 0P B
        FIM 1P A
        JMS COPY
        BBL 0

/ --------------------------------------------------------------------
/  THE SQUARE ROOT IN SOROBAN. REMAINDER C = C * 100 + NEXT TWO DIGITS;
/  SUBTRACT D = 20 * ROOT + 1, + 3, + 5 ... AS LONG AS IT GOES; THE
/  COUNT IS THE NEXT ROOT DIGIT. THIRTEEN ROOT DIGITS INTO B.
/ --------------------------------------------------------------------
        VM SOROBAN
SQRTBC, TSTZ A
        JC SQEND            / ROOT OF 0 = 0
        TNEG A
        JC SQERR            / NEGATIVE - ERROR
        WLD A
        SHL A
        SHL A               / EVEN EXPONENT: MANTISSA AT CHARACTERS 14-2
        TODD W
        JNC SQ2
        WDEC                / ODD: ONE MORE SHIFT, EXPONENT - 1
        SHL A
SQ2,    WHALF
        CLR B               / ROOT
        CLR C               / REMAINDER
        CLR D
        ONE D
        CNT 13
SQ3,    SHL A
        SHLD C
        SHL A
        SHLD C              / C = C * 100 + NEXT TWO DIGITS
        CLR K
SQ4,    SUB C,D
        JNC SQ5
        INC K
        INC D
        INC D               / NEXT ODD NUMBER
        JMP SQ4
SQ5,    ADD C,D             / ONE TOO MANY - RESTORE
        SHLK B              / THE ROOT DIGIT
        ODD D
        DJN SQ3
        RNDQ B              / ROUND, RESULT TO A, END
SQEND,  END
SQERR,  ERR
        VM OFF

