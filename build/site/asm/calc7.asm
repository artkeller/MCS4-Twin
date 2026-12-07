/ ====================================================================
/  CALC7 - EIGHT DIGIT FLOATING POINT CALCULATOR, SEVEN SEGMENT DISPLAY
/
/  VERSION  P1V1R14          MAGIC  MCS4TWIN-P1V1R14-20261207
/  ID       P=MCS4TWIN O=SECON-TC
/  (C) 2026 THOMAS WALLOSCHKE, SECON TRUST CONSULT
/
/  CPU      4004
/  ROM      7 X 4001   (PROGRAM, PORTS OF ROM 0-2 USED)
/  RAM      2 X 4002   (128 CHARACTERS)
/  I/O      1 X 4003   (DIGIT SELECT AND KEYBOARD COLUMNS)
/  DISPLAY  9 SEVEN SEGMENT LED DIGITS, RED, MULTIPLEXED: SIGN AND 8
/           DIGITS WITH DECIMAL POINT. SEGMENT AND DIGIT DRIVERS.
/  KEYBOARD 20 POSITIONS IN A 5 X 4 MATRIX, 18 KEYS USED
/
/  NUMBERS  12 DIGITS INTERNALLY, 8 DIGITS SHOWN WITH A FLOATING
/           DECIMAL POINT, ROUNDED HALF UP. NO EXPONENT ON THE DISPLAY.
/           MORE THAN 8 INTEGER DIGITS IS AN ERROR.
/
/  PORT ASSIGNMENT
/    ROM 0 PORT (OUT)  BIT 0  CP    SHIFT CLOCK OF THE 4003
/                      BIT 1  DATA  SERIAL DATA INTO THE 4003
/                      BIT 2  EN    OUTPUT ENABLE OF THE 4003 = DISPLAY ON
/    ROM 1 PORT (IN)   BIT 0-3      KEYBOARD ROWS 0-3
/    ROM 2 PORT (OUT)  BIT 0-3      SEGMENTS E, F, G, DECIMAL POINT
/    RAM 0 PORT (OUT)  BIT 0-3      SEGMENTS A, B, C, D
/    4003 Q0-Q8                     DIGIT DRIVERS, Q0 = RIGHTMOST DIGIT,
/                                   Q8 = SIGN POSITION
/    4003 Q0-Q4                     KEYBOARD COLUMNS 0-4
/
/  KEYS (COLUMN, ROW)
/    COLUMN 0  0 1 2 3     COLUMN 1  4 5 6 7     COLUMN 2  8 9 + -
/    COLUMN 3  X / = C     COLUMN 4  .  CE
/
/  THE DISPLAY IS MULTIPLEXED. EVERY PASS OF THE MAIN LOOP LIGHTS THE
/  NINE DIGITS ONE AFTER THE OTHER AND READS THE KEYBOARD WHILE A
/  COLUMN IS DRIVEN. DURING A CALCULATION THE LOOP STANDS STILL AND THE
/  DISPLAY IS DARK - IT IS SWITCHED OFF AT THE END OF EVERY PASS.
/
/  NUMBER REGISTER (X, Y, T, U, W)
/    CHARACTERS 0-11   MANTISSA N, CHARACTER 0 = LEAST SIGNIFICANT DIGIT
/    CHARACTERS 12-15  ZERO, USED FOR CARRIES DURING A CALCULATION
/    STATUS 0          SIGN, 1 = NEGATIVE
/    STATUS 1          P = NUMBER OF DECIMAL PLACES, 0-15
/    VALUE = N / 10 ** P. NORMALIZED: CHARACTER 11 NOT ZERO, OR P = 15.
/
/  RAM ASSIGNMENT (BANK 0)
/    4002 NO. 0  REGISTER 0  X   ENTRY AND RESULT
/                REGISTER 1  Y   FIRST OPERAND
/                REGISTER 2  T   PRODUCT, QUOTIENT
/                REGISTER 3  FLAGS  STATUS 0 PENDING OPERATION,
/                            1 NEW NUMBER, 2 ERROR, 3 DEBOUNCE COUNTER
/    4002 NO. 1  REGISTER 0  U   REMAINDER OF THE DIVISION
/                REGISTER 1  D   DISPLAY BUFFER: CHARACTERS 0-8 CODE OF
/                            EACH DIGIT, CHARACTER 9 DECIMAL POINT POSITION
/                REGISTER 2  W   WORK COPY OF X FOR THE DISPLAY
/                REGISTER 3  E   ENTRY STATE: STATUS 0 POINT TYPED,
/                            1 INTEGER DIGITS TYPED, 2 KEY CODE SAVED
/
/  DISPLAY CODES  0-9 DIGITS, 10 BLANK, 11 MINUS, 12 E, 13 R, 14 O
/
/  SUBROUTINE LEVELS (THE 4004 HOLDS THREE RETURN ADDRESSES)
/    LEVEL 1  SCAN7, FMT, EXEC (FADD, FSUB, FMUL, FDIV), CLEAR, NEWX
/    LEVEL 2  NORM, FIT, AND ANY PRIMITIVE
/    LEVEL 3  PRIMITIVES: SHL, SHR, ADD1, CMP, ISZ0, CLR, COPY, HSCAN,
/             SIGN, ADDV, DECV, INCV, BADD, BSUB. THEY CALL NOTHING.
/ ====================================================================

XREG = 0                    / X
YREG = 16                   / Y
TREG = 32                   / T
FLAG = 48                   / FLAGS
UREG = 64                   / U  (SECOND 4002)
DREG = 80                   / DISPLAY BUFFER
WREG = 96                   / W
EREG = 112                  / ENTRY STATE
ROM1 = 16                   / SRC VALUE FOR THE PORT OF ROM 1 AND RAM 0
ROM2 = 32                   / SRC VALUE FOR THE PORT OF ROM 2
DEBN = 4                    / IDLE SCANS BEFORE THE NEXT KEY IS ACCEPTED

        ORG 0

/ --------------------------------------------------------------------
/  POWER ON
/ --------------------------------------------------------------------
START,  FIM 0P FLAG
        JMS CLR
        SRC 0P
        CLB
        WR2                 / NO ERROR
        WR3                 / DEBOUNCE COUNTER = 0
        JMS CLEAR
        JMS FMT

/ --------------------------------------------------------------------
/  MAIN LOOP - LIGHT THE NINE DIGITS, READ THE KEYBOARD, DEBOUNCE
/ --------------------------------------------------------------------
MAIN,   JMS SCAN7           / R10 = KEY CODE, R11 = 1 OR 2 IF A KEY IS DOWN
        FIM 0P FLAG
        SRC 0P
        RD3                 / DEBOUNCE COUNTER
        XCH 9
        LD 11               / KEY DOWN ?
        JCN AZ NOKEY
KEYDN,  LDM DEBN
        WR3                 / RELOAD THE DEBOUNCE COUNTER
        LD 9
        JCN AN MAIN         / KEY WAS ALREADY DOWN - IGNORE
        JUN KEY
NOKEY,  LD 9
        JCN AZ MAIN
        DAC                 / COUNT ONE IDLE SCAN
        WR3
        JUN MAIN

/ --------------------------------------------------------------------
/  UPD7 - AFTER A KEY: PREPARE THE DISPLAY BUFFER, THEN SCAN ON
/ --------------------------------------------------------------------
UPD7,   JMS FMT
UPDX,   JUN MAIN

/ --------------------------------------------------------------------
/  KEY - NEW KEY. R11 = 1: COLUMN 0-3, CODE IN R10. R11 = 2: COLUMN 4,
/  ROW IN R10. ENTERED BY JUMP FROM MAIN.
/ --------------------------------------------------------------------
KEY,    LD 11
        DAC
        JCN AN KEY4         / COLUMN 4
        LD 10
        IAC
        JCN AN KEY1         / NOT THE CLEAR KEY
        JMS CLEAR
        JUN UPD7
KEY1,   FIM 0P FLAG
        SRC 0P
        RD2
        JCN AN KEYX         / AFTER AN ERROR ONLY CLEAR IS ACCEPTED
        LDM 6
        CLC
        ADD 10              / CARRY IF THE CODE IS 10 OR MORE
        JCN CN OPER         / OPERATION KEY, ACC = CODE - 10
        JUN DIGIT
KEY4,   FIM 0P FLAG
        SRC 0P
        RD2
        JCN AN KEYX
        LD 10
        JCN AZ POINT        / ROW 0 - DECIMAL POINT
        DAC
        JCN AZ CENT         / ROW 1 - CLEAR ENTRY
KEYX,   JUN MAIN

/ --------------------------------------------------------------------
/  DIGIT - DIGIT KEY, DIGIT IN R10
/  AT MOST EIGHT DIGITS ARE SHOWN: INTEGER DIGITS (AT LEAST ONE) PLUS
/  DECIMAL PLACES. LEADING ZEROS ARE NOT COUNTED.
/ --------------------------------------------------------------------
DIGIT,  FIM 0P FLAG
        SRC 0P
        RD1                 / NEW NUMBER FLAG
        JCN AZ DG1
        CLB
        WR1
        JMS NEWX            / X = 0, NO POINT, NO DIGITS
DG1,    FIM 0P EREG
        SRC 0P
        RD0
        XCH 8               / R8 = POINT TYPED
        RD1
        XCH 9               / R9 = INTEGER DIGITS TYPED
        FIM 0P XREG
        SRC 0P
        RD1
        XCH 7               / R7 = DECIMAL PLACES TYPED
        LD 8
        JCN AZ DG3
        LD 9                / AFTER THE POINT
        JCN AN DG2
        LDM 1
DG2,    CLC
        ADD 7               / DIGITS SHOWN = MAX(INTEGER DIGITS, 1) + P
        XCH 7
        LDM 7
        CLC
        SUB 7
        JCN CZ KEYX         / EIGHT DIGITS ALREADY - IGNORE
        JUN DIGSH
DG3,    LDM 7               / BEFORE THE POINT
        CLC
        SUB 9
        JCN CZ KEYX         / EIGHT INTEGER DIGITS ALREADY - IGNORE
        LD 9
        JCN AN DIGSH
        LD 10
        JCN AZ UPD7         / LEADING ZERO - NOTHING CHANGES
DIGSH,  FIM 0P XREG
        JMS SHL             / X = X * 10
        FIM 0P XREG
        SRC 0P
        LD 10
        WRM                 / NEW DIGIT
        LD 8
        JCN AZ DG4
        RD1
        IAC
        WR1                 / ONE MORE DECIMAL PLACE
        JUN UPD7
DG4,    FIM 0P EREG
        SRC 0P
        RD1
        IAC
        WR1                 / ONE MORE INTEGER DIGIT
        JUN UPD7

/ --------------------------------------------------------------------
/  POINT - DECIMAL POINT KEY.  CENT - CLEAR ENTRY.
/ --------------------------------------------------------------------
POINT,  FIM 0P FLAG
        SRC 0P
        RD1
        JCN AZ PT1
        CLB
        WR1
        JMS NEWX
PT1,    FIM 0P EREG
        SRC 0P
        LDM 1
        WR0                 / POINT TYPED (A SECOND POINT CHANGES NOTHING)
        JUN UPD7
CENT,   JMS NEWX
        FIM 0P FLAG
        SRC 0P
        CLB
        WR1                 / X = 0 IS THE OPERAND
        JUN UPD7

/ --------------------------------------------------------------------
/  OPER - OPERATION KEY. ACC = 0 PLUS, 1 MINUS, 2 TIMES, 3 DIVIDE,
/  4 EQUALS. A PENDING OPERATION IS EXECUTED FIRST (CHAIN OPERATION).
/  THE KEY CODE IS SAVED IN RAM, BECAUSE EXEC USES ALL REGISTERS.
/ --------------------------------------------------------------------
OPER,   IAC
        XCH 10              / R10 = 1 PLUS ... 5 EQUALS
        FIM 0P EREG
        SRC 0P
        LD 10
        WR2                 / SAVE THE KEY
        FIM 0P FLAG
        SRC 0P
        RD0                 / PENDING OPERATION
        JCN AZ OPER2        / NONE
        RD1                 / WAS A NEW OPERAND ENTERED ?
        JCN AZ OPER1        / YES - EXECUTE
        LDM 11
        CLC
        ADD 10              / ZERO IF THE KEY IS EQUALS
        JCN AN OPER2        / OPERATION AFTER OPERATION - REPLACE
OPER1,  JMS EXEC            / X = Y (OP) X
        FIM 0P FLAG
        SRC 0P
        RD2
        JCN AN UPD7         / ERROR - SHOW IT
OPER2,  FIM 0P EREG
        SRC 0P
        RD2
        XCH 10              / THE KEY AGAIN
        LDM 11
        CLC
        ADD 10
        JCN AZ OPER3        / EQUALS - NOTHING IS LEFT PENDING
        FIM 0P XREG
        FIM 1P YREG
        JMS COPY            / Y = X
        LD 10
        JUN OPER4
OPER3,  CLB
OPER4,  FIM 0P FLAG
        SRC 0P
        WR0                 / PENDING OPERATION
        LDM 1
        WR1                 / NEXT DIGIT STARTS A NEW NUMBER
        JUN UPD7

        ORG 256

/ --------------------------------------------------------------------
/  SEGMENT TABLE, READ BY FIN. MUST START AT THE BEGINNING OF THE PAGE
/  THAT HOLDS SCAN7. HIGH NIBBLE: SEGMENTS G F E, LOW: D C B A.
/ --------------------------------------------------------------------
SEGT,   DB 3FH, 06H, 5BH, 4FH, 66H, 6DH, 7DH, 07H
        DB 7FH, 6FH, 00H, 40H, 79H, 50H, 5CH, 00H

/ --------------------------------------------------------------------
/  SCAN7 - ONE PASS OVER THE NINE DIGITS
/  FOR EVERY DIGIT: DISPLAY OFF, SHIFT THE 4003 ONE STAGE, PUT THE
/  SEGMENTS OF THIS DIGIT ON THE TWO SEGMENT PORTS, DISPLAY ON, READ
/  THE KEYBOARD ROWS. A SINGLE ONE BIT WALKS FROM Q0 TO Q8.
/  RETURNS  R10 = CODE (COLUMN 0-3: 4 * COLUMN + ROW, COLUMN 4: ROW),
/           R11 = 0 NO KEY, 1 COLUMN 0-3, 2 COLUMN 4
/ --------------------------------------------------------------------
SCAN7,  CLB
        XCH 11              / NO KEY FOUND YET
        FIM 1P DREG+9
        SRC 1P
        RDM
        XCH 12              / R12 = POSITION OF THE DECIMAL POINT
        FIM 1P DREG         / R3 = DIGIT POSITION
        FIM 2P ROM1         / ROWS IN, SEGMENTS A-D OUT
        FIM 3P ROM2         / SEGMENTS E-G AND POINT OUT
        LDM 7
        XCH 13              / NINE POSITIONS
        LDM 2
        XCH 8               / FIRST SHIFT LOADS A ONE
        FIM 0P 0            / R0 = 0: ROM 0 PORT, FIN READS THIS PAGE
SC1,    SRC 0P
        LD 8
        WRR                 / DATA, CLOCK LOW, DISPLAY OFF
        IAC
        WRR                 / CLOCK HIGH - THE 4003 SHIFTS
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
        RDR                 / KEYBOARD ROWS (Q0-Q4 ARE COLUMNS)
SCPOS,  JCN AZ SC3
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
        RAL                 / 4 * COLUMN, CARRY IF COLUMN 4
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
/  PRIMITIVES - THEY CALL NOTHING. R0 = REGISTER (HIGH NIBBLE OF THE
/  RAM ADDRESS) UNLESS STATED OTHERWISE.
/ --------------------------------------------------------------------
/  SHL - REGISTER * 10, 16 CHARACTERS. R7 = DIGIT LEAVING CHARACTER 15
SHL,    CLB
        XCH 1
        CLB
        XCH 7               / A ZERO ENTERS CHARACTER 0
        LDM 0
        XCH 6
SHL1,   SRC 0P
        RDM
        XCH 7
        WRM
        INC 1
        ISZ 6 SHL1
        BBL 0

/  SHR - REGISTER / 10, 16 CHARACTERS. R7 = DIGIT LEAVING CHARACTER 0
SHR,    LDM 15
        XCH 1
        CLB
        XCH 7               / A ZERO ENTERS CHARACTER 15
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

/  ADD1 - ADD ONE TO CHARACTERS 0-12
ADD1,   CLB
        XCH 1
        LDM 3
        XCH 6
        STC
AD1,    SRC 0P
        LDM 0
        ADM
        DAA
        WRM
        INC 1
        ISZ 6 AD1
        BBL 0

/  ISZ0 - BBL 1 IF CHARACTERS 0-12 ARE ALL ZERO, ELSE BBL 0
ISZ0,   CLB
        XCH 1
        LDM 3
        XCH 6
IZ1,    SRC 0P
        RDM
        JCN AN IZ2
        INC 1
        ISZ 6 IZ1
        BBL 1
IZ2,    BBL 0

/  CLR - CLEAR 16 CHARACTERS, SIGN AND P
CLR,    CLB
        XCH 1
CL1,    SRC 0P
        CLB
        WRM
        ISZ 1 CL1
        WR0
        WR1
        BBL 0

/  HSCAN - R10 = HIGHEST NON-ZERO CHARACTER 0-12, 15 IF NONE
HSCAN,  LDM 12
        XCH 1
HS1,    SRC 0P
        RDM
        JCN AN HS2
        LD 1
        DAC
        JCN CZ HS3          / CHARACTER 0 WAS ZERO TOO
        XCH 1
        JUN HS1
HS2,    LD 1
        XCH 10
        BBL 0
HS3,    LDM 15
        XCH 10
        BBL 0

        ORG 512

/  COPY - REGISTER (0P) TO REGISTER (1P): 16 CHARACTERS, SIGN AND P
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
        BBL 0

/  CMP - COMPARE CHARACTERS 12-0 OF (0P) = A AND (1P) = B
/  BBL 0 EQUAL, BBL 1 A > B, BBL 2 A < B
CMP,    LDM 12
        XCH 1
        LDM 12
        XCH 3
        LDM 3
        XCH 6
CM1,    SRC 0P
        RDM
        XCH 7               / DIGIT OF A
        SRC 1P
        RDM                 / DIGIT OF B
        CLC
        SUB 7               / B - A
        JCN AN CM2
        LD 1
        DAC
        XCH 1
        LD 3
        DAC
        XCH 3
        ISZ 6 CM1
        BBL 0
CM2,    JCN CN CM3          / NO BORROW - B IS GREATER
        BBL 1
CM3,    BBL 2

/  SIGN - R15 = SIGN OF X EXCLUSIVE OR SIGN OF Y
SIGN,   FIM 0P XREG
        SRC 0P
        RD0
        XCH 15
        FIM 0P YREG
        SRC 0P
        RD0
        CLC
        ADD 15
        RAR
        TCC
        XCH 15
        BBL 0

/  ADDV, DECV, INCV - THE 8 BIT EXPONENT V IN R8 (HIGH) AND R9 (LOW)
/  ADDV ADDS R7. V = P + 16, SO THAT IT NEVER BECOMES NEGATIVE.
ADDV,   LD 9
        CLC
        ADD 7
        XCH 9
        TCC
        ADD 8
        XCH 8
        BBL 0
DECV,   LD 9
        DAC
        XCH 9
        JCN CN DV1
        LD 8
        DAC
        XCH 8
DV1,    BBL 0
INCV,   LD 9
        IAC
        XCH 9
        JCN CZ IV1
        LD 8
        IAC
        XCH 8
IV1,    BBL 0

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

/ --------------------------------------------------------------------
/  CLEAR - X = Y = 0, NO OPERATION, NO ERROR, NEW NUMBER
/  NEWX  - X = 0, NO POINT, NO DIGITS TYPED
/ --------------------------------------------------------------------
CLEAR,  FIM 0P YREG
        JMS CLR
        FIM 0P FLAG
        SRC 0P
        CLB
        WR0
        WR2
        LDM 1
        WR1
NEWX,   FIM 0P XREG
        JMS CLR
        FIM 0P EREG
        SRC 0P
        CLB
        WR0
        WR1
        BBL 0

/ --------------------------------------------------------------------
/  NORM - NORMALIZE THE REGISTER IN R0: SHIFT LEFT UNTIL CHARACTER 11
/  IS NOT ZERO OR P = 15. ZERO BECOMES +0 WITH P = 0.
/  CHARACTERS 12-15 MUST BE ZERO.
/ --------------------------------------------------------------------
NORM,   JMS ISZ0
        JCN AZ NO1
        SRC 0P
        CLB
        WR0
        WR1
        BBL 0
NO1,    LDM 11
        XCH 1
        SRC 0P
        RDM                 / MOST SIGNIFICANT DIGIT
        JCN AN NO2          / NORMALIZED
        RD1
        IAC
        JCN CN NO2          / P IS 15 - NO FURTHER SHIFT
        WR1                 / P = P + 1
        JMS SHL
        JUN NO1
NO2,    BBL 0

/ --------------------------------------------------------------------
/  EXEC - X = Y (OP) X FOR THE PENDING OPERATION
/ --------------------------------------------------------------------
EXEC,   FIM 0P FLAG
        SRC 0P
        RD0
        DAC
        JCN AZ EX1
        DAC
        JCN AZ EX2
        DAC
        JCN AZ EX3
        JUN FDIV
EX1,    JUN FADD
EX2,    JUN FSUB
EX3,    JUN FMUL

        ORG 768

/ --------------------------------------------------------------------
/  FIT - BRING A RESULT INTO SHAPE. REGISTER IN R0, R12 = LAST DIGIT
/  DROPPED SO FAR (0 IF NONE).
/  1. DIGITS IN CHARACTERS 12-15 ARE SHIFTED OUT TO THE RIGHT, P - 1.
/  2. ROUND HALF UP WITH THE LAST DROPPED DIGIT.
/  3. NORMALIZE. 4. MORE THAN EIGHT INTEGER DIGITS SETS THE ERROR FLAG.
/ --------------------------------------------------------------------
FIT,    LDM 12
        XCH 1
FT1,    SRC 0P
        RDM
        JCN AN FTSH         / DIGIT ABOVE THE MANTISSA
        INC 1
        LD 1
        JCN AN FT1          / UNTIL CHARACTER 15 (R1 WRAPS TO 0)
        JUN FTRND
FTSH,   RD1
        JCN AZ FTERR        / P = 0 - THE NUMBER IS TOO LARGE
        DAC
        WR1
        JMS SHR
        LD 7
        XCH 12
        JUN FIT
FTRND,  LDM 4
        CLC
        SUB 12              / 4 - DROPPED DIGIT, BORROW IF 5 OR MORE
        JCN CN FTNRM
        CLB
        XCH 12
        JMS ADD1            / ROUND UP
        JUN FIT             / A CARRY MAY HAVE REACHED CHARACTER 12
FTNRM,  JMS ISZ0
        JCN AZ FTL
        SRC 0P
        CLB
        WR0
        WR1                 / ZERO IS +0 WITH P = 0
        BBL 0
FTL,    LDM 11
        XCH 1
        SRC 0P
        RDM
        JCN AN FTR          / NORMALIZED - CHECK THE RANGE
        RD1
        IAC
        JCN CN FTOK         / P = 15: A SMALL NUMBER
        WR1
        JMS SHL
        JUN FTL
FTR,    RD1
        XCH 7
        LDM 3
        CLC
        SUB 7               / 3 - P, NO BORROW IF P < 4
        JCN CN FTERR        / 12 - P > 8 INTEGER DIGITS
FTOK,   BBL 0
FTERR,  FIM 0P FLAG
        SRC 0P
        LDM 1
        WR2                 / ERROR FLAG
        BBL 0

/ --------------------------------------------------------------------
/  FDIV - X = Y / X. RESTORING DIVISION, 14 QUOTIENT DIGITS INTO T.
/  U IS THE REMAINDER. P = 13 + PY - PX, AS V = PY + (15 - PX) + 14.
/  BOTH NUMBERS ARE NORMALIZED COMPLETELY, SO EACH DIGIT IS 0-9.
/  A FIRST DIGIT OF 0 LEAVES 13 DIGITS, ELSE 14: ONE OR TWO ARE
/  SHIFTED OUT, THE LAST ONE ROUNDS.
/ --------------------------------------------------------------------
FDIV,   FIM 0P YREG
        JMS NORM
        FIM 0P XREG
        JMS NORM
        FIM 0P XREG
        JMS ISZ0
        JCN AN FDER         / DIVISION BY ZERO
        FIM 0P YREG
        JMS ISZ0
        JCN AN FDZ
        JMS SIGN
        FIM 4P 14           / V = 14
        FIM 0P YREG
        SRC 0P
        RD1
        XCH 7
        JMS ADDV            / + PY
        FIM 0P XREG
        SRC 0P
        RD1
        CMA
        XCH 7
        JMS ADDV            / + 15 - PX
FDN1,   FIM 0P YREG+11      / NORMALIZE BEYOND P = 15: A SHIFT OF Y
        SRC 0P              / ADDS ONE TO V, A SHIFT OF X SUBTRACTS ONE
        RDM
        JCN AN FDN2
        FIM 0P YREG
        JMS SHL
        JMS INCV
        JUN FDN1
FDN2,   FIM 0P XREG+11
        SRC 0P
        RDM
        JCN AN FDN3
        FIM 0P XREG
        JMS SHL
        JMS DECV
        JUN FDN2
FDN3,   FIM 0P YREG
        FIM 1P UREG
        JMS COPY            / REMAINDER = Y
        FIM 0P TREG
        JMS CLR             / QUOTIENT = 0
        LDM 2
        XCH 13              / FOURTEEN QUOTIENT DIGITS
FD1,    CLB
        XCH 14              / QUOTIENT DIGIT = 0
FD2,    FIM 0P XREG
        FIM 1P UREG
        FIM 2P UREG
        LDM 3
        XCH 6
        JMS BSUB            / U = U - X
        JCN CZ FD3          / BORROW - ONE SUBTRACTION TOO MANY
        INC 14
        JUN FD2
FD3,    FIM 0P XREG
        FIM 1P UREG
        LDM 3
        XCH 6
        JMS BADD            / RESTORE U
        FIM 0P TREG
        JMS SHL
        FIM 0P TREG
        SRC 0P
        LD 14
        WRM                 / THE NEW DIGIT ENTERS T
        FIM 0P UREG
        JMS SHL             / U = U * 10
        ISZ 13 FD1
        FIM 0P TREG+13
        SRC 0P
        RDM
        XCH 14              / FIRST QUOTIENT DIGIT
        FIM 0P TREG
        JMS SHR
        LD 7
        XCH 12
        JMS DECV
        LD 14
        JCN AZ FDX          / FIRST DIGIT 0 - TWELVE DIGITS LEFT
        FIM 0P TREG
        JMS SHR
        LD 7
        XCH 12
        JMS DECV
FDX,    JUN FEXP            / LOCAL JUMPS TO THE PAGE OF FMUL
FDZ,    JUN FZERO
FDER,   JUN ERROR

        ORG 1024

/ --------------------------------------------------------------------
/  FSUB - CHANGE THE SIGN OF X, THEN ADD
/  FADD - X = Y + X. THE NUMBER WITH MORE DECIMAL PLACES IS SHIFTED
/  RIGHT (AND ROUNDED) UNTIL BOTH HAVE THE SAME P. EQUAL SIGNS ADD
/  THE MANTISSAS, DIFFERENT SIGNS SUBTRACT THE SMALLER FROM THE LARGER.
/ --------------------------------------------------------------------
FSUB,   FIM 0P XREG
        SRC 0P
        RD0
        RAR
        CMC
        TCC
        WR0
FADD,   FIM 0P YREG
        JMS NORM
        FIM 0P XREG
        JMS NORM
        FIM 0P XREG
        JMS ISZ0
        JCN AZ FA1          / X IS NOT ZERO
        FIM 0P YREG
        FIM 1P XREG
        JMS COPY            / Y + 0 = Y
        BBL 0
FA1,    FIM 0P YREG
        JMS ISZ0
        JCN AZ FA2
        BBL 0               / 0 + X = X
FA2,    FIM 0P YREG
        SRC 0P
        RD1
        XCH 8               / R8 = P OF Y
        FIM 0P XREG
        SRC 0P
        RD1
        XCH 9               / R9 = P OF X
        LD 9
        CLC
        SUB 8               / PX - PY
        JCN CN FA3          / PX >= PY - SHIFT X
        LD 8
        CLC
        SUB 9
        XCH 13              / PY - PX SHIFTS OF Y
        LDM 1
        XCH 14              / REGISTER Y
        JUN FA4
FA3,    XCH 13              / PX - PY SHIFTS OF X
        LDM 0
        XCH 14              / REGISTER X
        LD 8
        XCH 9               / THE RESULT HAS P OF Y
FA4,    CLB
        XCH 12              / NO DIGIT DROPPED YET
FA5,    LD 13
        JCN AZ FA6
        DAC
        XCH 13
        LD 14
        XCH 0
        JMS SHR
        LD 7
        XCH 12
        JUN FA5
FA6,    LDM 4
        CLC
        SUB 12
        JCN CN FA7          / NO ROUNDING OF THE SHIFTED NUMBER
        LD 14
        XCH 0
        JMS ADD1
FA7,    FIM 0P XREG
        SRC 0P
        RD0
        XCH 10              / SIGN OF X
        FIM 0P YREG
        SRC 0P
        RD0
        XCH 11              / SIGN OF Y
        LD 10
        CLC
        SUB 11
        JCN AN FA8          / SIGNS DIFFER
        FIM 0P YREG
        FIM 1P XREG
        LDM 3
        XCH 6
        JMS BADD            / X = X + Y, 13 DIGITS
        LD 10
        JUN FA9
FA8,    FIM 0P XREG
        FIM 1P YREG
        JMS CMP
        JCN AZ FAZ          / EQUAL MAGNITUDES - THE RESULT IS ZERO
        DAC
        JCN AN FA10         / X < Y
        FIM 0P YREG
        FIM 1P XREG
        FIM 2P XREG
        LDM 3
        XCH 6
        JMS BSUB            / X = X - Y
        LD 10
        JUN FA9
FA10,   FIM 0P XREG
        FIM 1P YREG
        FIM 2P XREG
        LDM 3
        XCH 6
        JMS BSUB            / X = Y - X
        LD 11
FA9,    FIM 0P XREG
        SRC 0P
        WR0                 / SIGN
        LD 9
        WR1                 / P
        CLB
        XCH 12
        JMS FIT
        BBL 0
FAZ,    FIM 0P XREG
        JMS CLR
        BBL 0

        ORG 1280

/ --------------------------------------------------------------------
/  FMUL - X = Y * X. SHIFT AND ADD FROM THE LOWEST MULTIPLIER DIGIT:
/  T = (T + Y * DIGIT) / 10 FOR EACH OF THE 12 DIGITS OF X. T KEEPS THE
/  UPPER HALF OF THE PRODUCT, THE LAST DROPPED DIGIT ROUNDS.
/  P = PY + PX - 12, AS V = P + 16 = PY + PX + 4. BOTH NUMBERS ARE
/  FIRST NORMALIZED COMPLETELY, ALSO BEYOND P = 15 (V KEEPS COUNT).
/ --------------------------------------------------------------------
FMUL,   FIM 0P YREG
        JMS NORM
        FIM 0P XREG
        JMS NORM
        FIM 0P XREG
        JMS ISZ0
        JCN AN FZERO
        FIM 0P YREG
        JMS ISZ0
        JCN AN FZERO
        JMS SIGN            / R15 = SIGN OF THE RESULT
        FIM 4P 4            / V = 4
        FIM 0P YREG
        SRC 0P
        RD1
        XCH 7
        JMS ADDV            / + PY
        FIM 0P XREG
        SRC 0P
        RD1
        XCH 7
        JMS ADDV            / + PX
FMN1,   FIM 0P YREG+11      / NORMALIZE BEYOND P = 15: EVERY SHIFT
        SRC 0P              / ADDS ONE TO V
        RDM
        JCN AN FMN2
        FIM 0P YREG
        JMS SHL
        JMS INCV
        JUN FMN1
FMN2,   FIM 0P XREG+11
        SRC 0P
        RDM
        JCN AN FMN3
        FIM 0P XREG
        JMS SHL
        JMS INCV
        JUN FMN2
FMN3,   FIM 0P TREG
        JMS CLR
        CLB
        XCH 12
        FIM 2P XREG         / R5 = MULTIPLIER DIGIT
        LDM 4
        XCH 13              / TWELVE DIGITS
FM1,    SRC 2P
        RDM
        JCN AZ FM3          / DIGIT ZERO - NOTHING TO ADD
        CMA
        IAC
        XCH 14              / 16 - DIGIT
FM2,    FIM 0P YREG
        FIM 1P TREG
        LDM 3
        XCH 6
        JMS BADD            / T = T + Y
        ISZ 14 FM2
FM3,    FIM 0P TREG
        JMS SHR             / T = T / 10
        LD 7
        XCH 12              / LAST DROPPED DIGIT
        INC 5
        ISZ 13 FM1
        JUN FEXP

/ --------------------------------------------------------------------
/  FEXP - FINISH A PRODUCT OR QUOTIENT IN T. V IN R8:R9, R12 = LAST
/  DROPPED DIGIT, R15 = SIGN.
/  V > 31 (P > 15): SHIFT RIGHT. ROUND. V < 16 (P < 0): SHIFT LEFT
/  IF THERE IS ROOM, ELSE THE NUMBER IS TOO LARGE. THEN FIT, X = T.
/ --------------------------------------------------------------------
FEXP,   LDM 1
        CLC
        SUB 8               / 1 - HIGH NIBBLE, NO BORROW IF V < 32
        JCN CN FE2
        FIM 0P TREG
        JMS SHR
        LD 7
        XCH 12
        JMS DECV
        JUN FEXP
FE2,    LDM 4
        CLC
        SUB 12
        JCN CN FE3          / NO ROUNDING
        CLB
        XCH 12
        FIM 0P TREG
        JMS ADD1
FE3,    LD 8
        JCN AN FE5          / V >= 16
        FIM 0P TREG+11
        SRC 0P
        RDM
        JCN AN ERROR        / NO ROOM - TOO LARGE
        FIM 0P TREG+12
        SRC 0P
        RDM
        JCN AN ERROR
        FIM 0P TREG
        JMS SHL
        JMS INCV
        JUN FE3
FE5,    FIM 0P TREG
        SRC 0P
        LD 15
        WR0                 / SIGN
        LD 9
        WR1                 / P = V - 16
        CLB
        XCH 12
        JMS FIT
        FIM 0P FLAG
        SRC 0P
        RD2
        JCN AN FE6          / ERROR - LEAVE X ALONE
        FIM 0P TREG
        FIM 1P XREG
        JMS COPY            / X = T
FE6,    BBL 0
FZERO,  FIM 0P XREG
        JMS CLR             / RESULT ZERO
        BBL 0
ERROR,  FIM 0P FLAG
        SRC 0P
        LDM 1
        WR2                 / ERROR FLAG
        BBL 0

        ORG 1536

/ --------------------------------------------------------------------
/  FMT - FILL THE DISPLAY BUFFER FROM X
/  W = X. I = INTEGER DIGITS, F = 8 - MAX(I, 1) DECIMAL PLACES FIT.
/  MORE PLACES ARE CUT OFF AND THE LAST CUT DIGIT ROUNDS (A CARRY CAN
/  ADD AN INTEGER DIGIT, SO THE STEP REPEATS). A RESULT LOSES ITS
/  TRAILING ZEROS, A NUMBER BEING TYPED KEEPS THEM. LEADING ZEROS ARE
/  BLANK, THE MINUS SIGN STANDS IN POSITION 8.
/ --------------------------------------------------------------------
FMT,    FIM 0P FLAG
        SRC 0P
        RD2
        JCN AN FMERR        / ERROR FLAG
        RD1
        XCH 13              / 1 = RESULT: STRIP TRAILING ZEROS
        FIM 0P XREG
        FIM 1P WREG
        JMS COPY
FMA,    FIM 0P WREG
        JMS HSCAN           / R10 = HIGHEST DIGIT, 15 = NONE
        SRC 0P
        RD1
        XCH 9               / R9 = P
        LD 10
        IAC
        JCN CN FMI0         / NO DIGIT AT ALL
        CLC
        SUB 9               / H + 1 - P
        JCN CZ FMI0         / NO INTEGER DIGITS
        JUN FMI1
FMI0,   CLB
FMI1,   XCH 11              / R11 = I
        LD 11
        JCN AN FMI2
        LDM 1
FMI2,   XCH 7               / R7 = MAX(I, 1)
        LDM 8
        CLC
        SUB 7               / F = 8 - MAX(I, 1)
        JCN CZ FMERR        / MORE THAN EIGHT INTEGER DIGITS
        XCH 14              / R14 = F
        LD 14
        CLC
        SUB 9               / F - P
        JCN CN FMB          / P <= F - NOTHING TO CUT
        LD 9
        CLC
        SUB 14
        XCH 15              / P - F DIGITS TO CUT
FMC,    FIM 0P WREG
        JMS SHR
        LD 9
        DAC
        XCH 9
        LD 15
        DAC
        XCH 15
        LD 15
        JCN AN FMC
        FIM 0P WREG
        SRC 0P
        LD 9
        WR1                 / P = F
        LDM 4
        CLC
        SUB 7               / LAST CUT DIGIT 5 OR MORE ?
        JCN CN FMA
        FIM 0P WREG
        JMS ADD1            / ROUND UP
        JUN FMA
FMB,    LD 13
        JCN AZ FMD          / NUMBER BEING TYPED - KEEP TRAILING ZEROS
FMS,    LD 9
        JCN AZ FMD
        FIM 0P WREG
        SRC 0P
        RDM                 / LAST DECIMAL PLACE
        JCN AN FMD
        JMS SHR             / DROP A TRAILING ZERO
        LD 9
        DAC
        XCH 9
        JUN FMS
FMD,    FIM 0P WREG
        SRC 0P
        LD 9
        WR1
        JMS HSCAN
        LD 10
        IAC
        JCN CN FMT1         / ZERO - TOP POSITION = P
        LD 9
        CLC
        SUB 10              / P - H
        JCN CN FMT1         / P >= H
        LD 10
        JUN FMT2
FMT1,   LD 9
FMT2,   XCH 14              / R14 = HIGHEST POSITION SHOWN
        FIM 0P WREG
        FIM 1P DREG
        LDM 8
        XCH 6               / EIGHT DIGIT POSITIONS
FMF,    LD 14
        CLC
        SUB 1               / TOP - POSITION
        JCN CZ FMBL         / ABOVE THE TOP - BLANK
        SRC 0P
        RDM
        JUN FMW
FMBL,   LDM 10
FMW,    SRC 1P
        WRM
        INC 1
        INC 3
        ISZ 6 FMF
        FIM 0P WREG
        SRC 0P
        RD0                 / SIGN
        JCN AZ FMP
        LD 10
        IAC
        JCN CN FMP          / ZERO HAS NO SIGN
        LDM 11
        JUN FMQ
FMP,    LDM 10
FMQ,    SRC 1P              / POSITION 8
        WRM
        INC 3
        SRC 1P
        LD 9
        WRM                 / POSITION OF THE DECIMAL POINT
        BBL 0

/  FMERR - SHOW "ERROR" AND SET THE ERROR FLAG
FMERR,  FIM 0P FLAG
        SRC 0P
        LDM 1
        WR2
        FIM 1P DREG
        LDM 12
        XCH 6               / FOUR BLANK POSITIONS
FE1,    SRC 1P
        LDM 10
        WRM
        INC 3
        ISZ 6 FE1
        SRC 1P
        LDM 13
        WRM                 / R
        INC 3
        SRC 1P
        LDM 14
        WRM                 / O
        INC 3
        SRC 1P
        LDM 13
        WRM                 / R
        INC 3
        SRC 1P
        WRM                 / R
        INC 3
        SRC 1P
        LDM 12
        WRM                 / E
        INC 3
        SRC 1P
        LDM 15
        WRM                 / NO DECIMAL POINT
        BBL 0

        END
