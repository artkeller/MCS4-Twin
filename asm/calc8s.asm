/ ====================================================================
/  CALC8S - EIGHT DIGIT CALCULATOR, KEYBOARD AND DISPLAY DECOUPLED
/
/  VERSION  P1V1R42          MAGIC  MCS4TWIN-P1V1R42-20261210
/  ID       P=MCS4TWIN O=SECON-TC
/  (C) 2026 THOMAS WALLOSCHKE, SECON TRUST CONSULT
/
/  SAME CHIPS AND SAME ARITHMETIC AS CALC8, NO EXTRA PARTS.
/
/  CALC8  REWRITES ALL EIGHT INDICATORS IN EVERY PASS, BECAUSE THE
/         4003 LINE THAT DRIVES A KEYBOARD COLUMN ALSO OPENS THE LATCH
/         OF AN INDICATOR.
/  CALC8S DRIVES THE KEYBOARD COLUMNS FROM THE PORT OF ROM 2. THE 4003
/         SERVES THE INDICATORS ONLY. THE MAIN LOOP READS THE KEYBOARD
/         AND LEAVES THE INDICATORS ALONE. AFTER A KEY, ONE PASS WRITES
/         THE EIGHT DIGITS OF X.
/
/  THE INDICATOR LATCH IS OPEN WHILE ITS ENABLE INPUT IS LOW. INSTEAD
/  OF INVERTERS, THE PROGRAM KEEPS THE 4003 FULL OF ONES AND WALKS A
/  SINGLE ZERO THROUGH IT. WHEN THE ZERO LEAVES A STAGE, THAT INDICATOR
/  HOLDS THE DIGIT ON THE DATA BUS. BETWEEN UPDATES THE ZERO RESTS IN
/  STAGE Q8, WHICH DRIVES NOTHING.
/
/  CPU      4004 (RUNS UNCHANGED ON THE 4040)
/  ROM      3 X 4001       RAM  1 X 4002       I/O  1 X 4003
/
/  PORT ASSIGNMENT
/    ROM 0 PORT (OUT)  BIT 0  CP    SHIFT CLOCK OF THE 4003
/                      BIT 1  DATA  SERIAL DATA INTO THE 4003
/                      BIT 2  EN    OUTPUT ENABLE OF THE 4003
/                      BIT 3        MINUS INDICATOR LAMP
/    ROM 1 PORT (IN)   BIT 0-3      KEYBOARD ROWS 0-3
/    ROM 2 PORT (OUT)  BIT 0-3      KEYBOARD COLUMNS 0-3
/    RAM 0 PORT (OUT)  BIT 0-3      DATA BUS TO ALL EIGHT INDICATORS
/    4003 Q0-Q7                     LATCH ENABLE OF INDICATOR 0-7, LOW
/
/  RAM ASSIGNMENT AS IN CALC8. REGISTER 3 CHARACTERS 0-7 STAY ZERO,
/  CLEAR NO LONGER WIPES THEM.
/
/  INDEX REGISTER USAGE AS IN CALC8. IN KSCAN: 1 COLUMN, 8 COLUMN BIT,
/  13 LOOP COUNTER. IN DUPD: 6 LOOP COUNTER, 12 BASE VALUE OF THE ROM 0
/  PORT (ENABLE AND MINUS LAMP).
/
/  DEEPEST NESTING: OPER - EXEC - PREP - CLRREG.
/ ====================================================================

XREG = 0                    / RAM ADDRESS OF X, DIGIT 0
YREG = 16                   / RAM ADDRESS OF Y, DIGIT 0
TREG = 32                   / RAM ADDRESS OF T, DIGIT 0
ZREG = 48                   / RAM ADDRESS OF THE ZERO REGISTER AND FLAGS
ZKEY = 63                   / ZREG CHARACTER 15: KEY CODE KEPT ACROSS EXEC
ROM1 = 16                   / SRC VALUE SELECTING THE PORT OF ROM 1
ROM2 = 32                   / SRC VALUE SELECTING THE PORT OF ROM 2
DEBN = 12                   / IDLE SCANS BEFORE THE NEXT KEY IS ACCEPTED

        ORG 0

/ --------------------------------------------------------------------
/  POWER ON - THE CONTENT OF THE 4003 IS UNKNOWN. TEN SHIFTS FILL IT
/  WITH ONES, SO THAT ALL INDICATOR LATCHES HOLD. THEN THE REGISTERS
/  ARE CLEARED AND ALL EIGHT DIGITS ARE WRITTEN.
/ --------------------------------------------------------------------
START,  FIM 0P 0            / SELECTS THE PORT OF ROM 0
        SRC 0P
        LDM 6
        XCH 6               / TEN SHIFTS
FILL,   LDM 6
        WRR                 / DATA HIGH, CLOCK LOW, OUTPUTS ON
        LDM 7
        WRR                 / CLOCK HIGH - SHIFT IN A ONE
        ISZ 6 FILL
        LDM 6
        WRR                 / CLOCK LOW
        FIM 0P ZREG
        JMS CLRREG          / ZERO CONSTANT AND ALL FLAGS = 0
        JMS CLEAR           / CLEAR X, Y, T AND THE CALCULATOR FLAGS
        JMS DUPD            / WRITE ALL EIGHT INDICATORS

/ --------------------------------------------------------------------
/  MAIN LOOP - SCAN THE KEYBOARD ONLY. THE INDICATORS KEEP THEIR
/  CONTENT AND ARE NOT TOUCHED HERE. A KEY IS ACCEPTED ONCE. THE
/  KEYBOARD MUST THEN BE FOUND IDLE IN DEBN CONSECUTIVE SCANS.
/ --------------------------------------------------------------------
MAIN,   JMS KSCAN           / R10 = KEY CODE, R11 = 1 IF A KEY IS DOWN
        FIM 0P ZREG
        SRC 0P
        RD3                 / DEBOUNCE COUNTER
        XCH 9               / KEEP IT IN R9
        LD 11               / KEY DOWN ?
        JCN AZ NOKEY        / NO
KEYDN,  LDM DEBN
        WR3                 / RELOAD THE DEBOUNCE COUNTER
        LD 9
        JCN AN MAIN         / KEY WAS ALREADY DOWN - IGNORE
        JUN KEY             / NEW KEY - HANDLE IT (RETURNS TO UPDM)
NOKEY,  LD 9
        JCN AZ MAIN         / COUNTER ALREADY EXPIRED
        DAC                 / COUNT ONE IDLE SCAN
        WR3
        JUN MAIN

/ --------------------------------------------------------------------
/  UPDM - AFTER A KEY: WRITE THE INDICATORS ONCE, THEN SCAN ON
/ --------------------------------------------------------------------
UPDM,   JMS DUPD
        JUN MAIN

/ --------------------------------------------------------------------
/  KSCAN - ONE PASS OVER THE FOUR KEYBOARD COLUMNS
/  THE COLUMNS ARE DRIVEN ONE AT A TIME FROM THE PORT OF ROM 2, THE
/  ROWS ARE READ FROM THE PORT OF ROM 1. THE 4003 IS NOT TOUCHED.
/  RETURNS  R10 KEY CODE, R11 = 1 IF A KEY WAS FOUND
/ --------------------------------------------------------------------
KSCAN,  CLB
        XCH 11              / NO KEY FOUND YET
        FIM 0P 0            / R1 = COLUMN NUMBER
        FIM 2P ROM1         / POINTER TO THE KEYBOARD INPUT PORT
        FIM 3P ROM2         / POINTER TO THE KEYBOARD COLUMN PORT
        LDM 12
        XCH 13              / FOUR COLUMNS
        LDM 1
        XCH 8               / COLUMN BIT, COLUMN 0 FIRST
KS1,    SRC 3P
        LD 8
        WRR                 / DRIVE THIS COLUMN
        SRC 2P
        RDR                 / READ THE FOUR KEYBOARD ROWS
        JCN AZ KNEXT        / NO KEY IN THIS COLUMN
        XCH 9               / SAVE THE ROWS
        LD 9
        KBP                 / ROW NUMBER 1-4, 15 IF TWO KEYS
        IAC
        JCN AZ KNEXT        / TWO KEYS DOWN - IGNORE
        DAC
        DAC                 / ROW NUMBER 0-3
        XCH 9
        LD 1                / COLUMN NUMBER
        CLC
        RAL
        RAL                 / TIMES FOUR
        CLC
        ADD 9               / PLUS ROW
        XCH 10              / KEY CODE
        LDM 1
        XCH 11              / KEY FOUND
KNEXT,  LD 8
        CLC
        RAL
        XCH 8               / NEXT COLUMN BIT
        INC 1               / NEXT COLUMN
        ISZ 13 KS1
        SRC 3P
        CLB
        WRR                 / ALL COLUMNS OFF
        BBL 0

/ --------------------------------------------------------------------
/  KEY - HANDLE A NEW KEY, CODE IN R10. ENTERED BY JUMP FROM MAIN.
/ --------------------------------------------------------------------
KEY,    LD 10
        IAC
        JCN AN KEY1         / NOT THE CLEAR KEY
        JMS CLEAR
        JUN UPDM
KEY1,   FIM 0P ZREG
        SRC 0P
        RD2                 / ERROR FLAG
        JCN AN KEYX         / AFTER AN ERROR ONLY CLEAR IS ACCEPTED
        LDM 6
        CLC
        ADD 10              / CARRY IS SET IF THE CODE IS 10 OR MORE
        JCN CN OPER         / OPERATION KEY, ACC = CODE - 10
/                             DIGIT KEY
        RD1                 / NEW NUMBER FLAG
        JCN AZ DIGIT1
        CLB
        WR1                 / A NUMBER IS NOW BEING ENTERED
        FIM 0P XREG
        JMS CLRREG          / X = 0, SIGN PLUS
DIGIT1, FIM 0P XREG+7
        SRC 0P
        RDM                 / MOST SIGNIFICANT DIGIT
        JCN AN KEYX         / EIGHT DIGITS ALREADY ENTERED
DIGSH,  FIM 0P XREG
        LDM 8
        XCH 6
DIGIT2, SRC 0P              / SHIFT X LEFT ONE DIGIT, NEW DIGIT ENTERS
        RDM
        XCH 10              / ACC = INCOMING DIGIT, R10 = OUTGOING
        WRM
        INC 1
        ISZ 6 DIGIT2
KEYX,   JUN UPDM

/ --------------------------------------------------------------------
/  OPER - OPERATION KEY. ACC = 0 PLUS, 1 MINUS, 2 TIMES, 3 DIVIDE,
/  4 EQUALS. A PENDING OPERATION IS EXECUTED FIRST (CHAIN OPERATION).
/ --------------------------------------------------------------------
OPER,   IAC
        XCH 10              / R10 = 1 PLUS ... 5 EQUALS
        RD0                 / PENDING OPERATION
        JCN AZ OPER2        / NONE
        RD1                 / WAS A NEW OPERAND ENTERED ?
        JCN AZ OPER1        / YES - EXECUTE
        LDM 11
        CLC
        ADD 10              / ZERO IF THE KEY IS EQUALS
        JCN AN OPER2        / OPERATION AFTER OPERATION - REPLACE
OPER1,  FIM 0P ZKEY
        SRC 0P
        LD 10
        WRM                 / KEEP THE KEY: EXEC USES R10
        JMS EXEC            / X = Y (OP) X
        FIM 0P ZKEY
        SRC 0P
        RDM
        XCH 10              / KEY CODE BACK IN R10
OPER2,  LDM 11
        CLC
        ADD 10
        JCN AZ OPER3        / EQUALS - NOTHING IS LEFT PENDING
        FIM 0P XREG
        FIM 1P YREG
        JMS COPY            / Y = X
        LD 10
        JUN OPER4
OPER3,  CLB
OPER4,  FIM 0P ZREG
        SRC 0P
        WR0                 / PENDING OPERATION
        LDM 1
        WR1                 / NEXT DIGIT STARTS A NEW NUMBER
        JUN UPDM

/ --------------------------------------------------------------------
/  CLEAR - RESET X, Y, T AND THE FLAGS (NOT THE DEBOUNCE COUNTER,
/  NOT THE ZERO CONSTANT)
/ --------------------------------------------------------------------
CLEAR,  FIM 0P XREG
        JMS CLRREG
        FIM 0P YREG
        JMS CLRREG
        FIM 0P TREG
        JMS CLRREG
        FIM 0P ZREG         / CHARACTERS 0-7 STAY ZERO
        SRC 0P
        CLB
        WR0                 / NO PENDING OPERATION
        WR2                 / ERROR FLAG = 0
        LDM 1
        WR1                 / NEW NUMBER FLAG = 1
        BBL 0

/ --------------------------------------------------------------------
/  CLRREG - CLEAR 16 DIGITS AND STATUS 0 OF THE REGISTER IN 0P
/  ENTER WITH R1 = 0. RETURNS WITH ACC = 0 AND R1 = 0.
/ --------------------------------------------------------------------
CLRREG, SRC 0P
        CLB
        WRM
        ISZ 1 CLRREG
        WR0                 / SIGN PLUS
        BBL 0

/ --------------------------------------------------------------------
/  COPY - COPY 8 DIGITS AND THE SIGN FROM (0P) TO (1P)
/ --------------------------------------------------------------------
COPY,   LDM 8
        XCH 6
COPY1,  SRC 0P
        RDM
        SRC 1P
        WRM
        INC 1
        INC 3
        ISZ 6 COPY1
        SRC 0P
        RD0
        SRC 1P
        WR0
        BBL 0

        ORG 256

/ --------------------------------------------------------------------
/  EXEC - EXECUTE THE PENDING OPERATION, X = Y (OP) X
/ --------------------------------------------------------------------
EXEC,   FIM 0P ZREG
        SRC 0P
        RD0
        DAC
        JCN AZ XADD
        DAC
        JCN AZ XSUB
        DAC
        JCN AZ XMUL0
        JUN XDIV
XMUL0,  JUN XMUL

/ --------------------------------------------------------------------
/  XSUB - SUBTRACT. THE SIGN OF X IS INVERTED, THEN X IS ADDED.
/ --------------------------------------------------------------------
XSUB,   FIM 0P XREG
        SRC 0P
        RD0
        RAR                 / SIGN INTO CARRY
        CMC
        TCC
        WR0

/ --------------------------------------------------------------------
/  XADD - SIGNED ADDITION OF Y AND X IN SIGN AND MAGNITUDE FORM
/ --------------------------------------------------------------------
XADD,   FIM 0P XREG
        SRC 0P
        RD0
        XCH 8               / R8 = SIGN OF X
        FIM 0P YREG
        SRC 0P
        RD0
        XCH 9               / R9 = SIGN OF Y
        LD 8
        CLC
        SUB 9
        JCN AN XADD2        / SIGNS DIFFER
        FIM 0P YREG         / EQUAL SIGNS - ADD THE MAGNITUDES
        FIM 1P XREG
        LDM 8
        XCH 6
        JMS BADD            / X = X + Y
        JCN CN ERROR        / CARRY OUT OF DIGIT 8 - OVERFLOW
        BBL 0
XADD2,  FIM 0P XREG
        FIM 1P YREG
        FIM 2P XREG
        LDM 8
        XCH 6
        JMS BSUB            / X = Y - X
        JCN CN XADD3        / NO BORROW - RESULT TAKES THE SIGN OF Y
        FIM 0P XREG
        FIM 1P ZREG
        FIM 2P XREG
        LDM 8
        XCH 6
        JMS BSUB            / X = 0 - X  (TENS COMPLEMENT)
        LD 8                / RESULT TAKES THE SIGN OF X
        JUN XADD4
XADD3,  LD 9
XADD4,  FIM 0P XREG
        SRC 0P
        WR0

/ --------------------------------------------------------------------
/  NORM - A RESULT OF ZERO IS ALWAYS POSITIVE
/ --------------------------------------------------------------------
NORM,   FIM 0P XREG
        LDM 8
        XCH 6
NORM1,  SRC 0P
        RDM
        JCN AN NORM2
        INC 1
        ISZ 6 NORM1
        WR0                 / ALL DIGITS ZERO - SIGN PLUS
NORM2,  BBL 0

/ --------------------------------------------------------------------
/  ERROR - OVERFLOW OR DIVISION BY ZERO. THE DISPLAY SHOWS EEEEEEEE.
/ --------------------------------------------------------------------
ERROR,  FIM 0P XREG
        LDM 8
        XCH 6
ERROR1, SRC 0P
        LDM 14              / HEXADECIMAL E
        WRM
        INC 1
        ISZ 6 ERROR1
        CLB
        WR0                 / SIGN PLUS
        FIM 0P ZREG
        SRC 0P
        LDM 1
        WR2                 / SET THE ERROR FLAG
        BBL 0

/ --------------------------------------------------------------------
/  BADD - DECIMAL ADD   (1P) = (1P) + (0P)
/  R6 = 16 - NUMBER OF DIGITS. RETURNS WITH THE CARRY OF THE LAST DIGIT.
/ --------------------------------------------------------------------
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

/ --------------------------------------------------------------------
/  BSUB - DECIMAL SUBTRACT   (2P) = (1P) - (0P)
/  R6 = 16 - NUMBER OF DIGITS. RETURNS CARRY = 1 IF NO BORROW OCCURRED.
/  EACH DIGIT IS FORMED AS 9 (OR 10) MINUS SUBTRAHEND PLUS MINUEND.
/ --------------------------------------------------------------------
BSUB,   STC                 / NO BORROW INTO DIGIT 0
BSUB1,  TCS                 / 10 IF NO BORROW, ELSE 9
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
/  PREP - PREPARE MULTIPLY AND DIVIDE
/  T = 0, SIGN OF T = SIGN OF X EXCLUSIVE OR SIGN OF Y
/ --------------------------------------------------------------------
PREP,   FIM 0P TREG
        JMS CLRREG
        FIM 0P XREG
        SRC 0P
        RD0
        XCH 9
        FIM 0P YREG
        SRC 0P
        RD0
        CLC
        ADD 9               / 0, 1 OR 2
        RAR
        TCC                 / LOW BIT IS THE EXCLUSIVE OR
        FIM 0P TREG
        SRC 0P
        WR0
        BBL 0

        ORG 512

/ --------------------------------------------------------------------
/  XMUL - MULTIPLY BY REPEATED ADDITION
/  FOR EVERY DIGIT I OF X, Y IS ADDED X(I) TIMES TO T STARTING AT
/  DIGIT I. NINE DIGITS ARE ADDED SO THAT THE CARRY IS ABSORBED.
/ --------------------------------------------------------------------
XMUL,   JMS PREP
        CLB
        XCH 7               / R7 = DIGIT NUMBER I
        LDM 8
        XCH 8               / EIGHT MULTIPLIER DIGITS
XMUL1,  CLB
        XCH 4
        LD 7
        XCH 5               / 2P POINTS TO X(I)
        SRC 2P
        RDM
        JCN AZ XMUL3        / DIGIT IS ZERO - NOTHING TO ADD
        CMA
        IAC
        XCH 9               / R9 = 16 - X(I)
XMUL2,  FIM 0P YREG
        LDM 2
        XCH 2
        LD 7
        XCH 3               / 1P POINTS TO T(I)
        LDM 7
        XCH 6               / NINE DIGITS
        JMS BADD            / T = T + Y * 10 ** I
        ISZ 9 XMUL2
XMUL3,  INC 7
        ISZ 8 XMUL1
        FIM 0P TREG+8       / THE UPPER EIGHT DIGITS MUST BE ZERO
        LDM 8
        XCH 6
XMUL4,  SRC 0P
        RDM
        JCN AN XERR         / PRODUCT EXCEEDS EIGHT DIGITS
        INC 1
        ISZ 6 XMUL4
        FIM 0P TREG
        FIM 1P XREG
        JMS COPY            / X = T, INCLUDING THE SIGN
        JUN NORM
XERR,   JUN ERROR

/ --------------------------------------------------------------------
/  XDIV - DIVIDE Y BY X, INTEGER QUOTIENT, BY RESTORING DIVISION
/  T IS THE PARTIAL REMAINDER. THE DIGITS OF Y ARE SHIFTED INTO T
/  FROM THE TOP. X IS SUBTRACTED UNTIL A BORROW OCCURS, THE COUNT
/  REPLACES THE DIGIT OF Y, WHICH BECOMES THE QUOTIENT.
/ --------------------------------------------------------------------
XDIV,   JMS PREP
        FIM 0P XREG         / DIVISION BY ZERO ?
        LDM 8
        XCH 6
XDIV0,  SRC 0P
        RDM
        JCN AN XDIV1
        INC 1
        ISZ 6 XDIV0
        JUN ERROR
XDIV1,  LDM 7
        XCH 7               / R7 = DIGIT NUMBER I, STARTING AT THE TOP
        LDM 8
        XCH 8               / EIGHT DIVIDEND DIGITS
XDIV2,  LDM 1
        XCH 4
        LD 7
        XCH 5               / 2P POINTS TO Y(I)
        SRC 2P
        RDM
        XCH 10              / DIGIT TO BE SHIFTED INTO T
        FIM 0P TREG
        LDM 7
        XCH 6               / NINE DIGITS
XDIV3,  SRC 0P              / T = T * 10 + Y(I)
        RDM
        XCH 10
        WRM
        INC 1
        ISZ 6 XDIV3
        CLB
        XCH 9               / R9 = QUOTIENT DIGIT
XDIV4,  FIM 0P XREG
        FIM 1P TREG
        FIM 2P TREG
        LDM 7
        XCH 6
        JMS BSUB            / T = T - X
        JCN CZ XDIV5        / BORROW - ONE SUBTRACTION TOO MANY
        INC 9
        JUN XDIV4
XDIV5,  FIM 0P XREG
        FIM 1P TREG
        LDM 7
        XCH 6
        JMS BADD            / RESTORE, T = T + X
        LDM 1
        XCH 4
        LD 7
        XCH 5
        SRC 2P
        LD 9
        WRM                 / QUOTIENT DIGIT REPLACES Y(I)
        LD 7
        DAC
        XCH 7               / NEXT LOWER DIGIT
        ISZ 8 XDIV2
        FIM 0P YREG
        FIM 1P XREG
        JMS COPY            / X = QUOTIENT
        FIM 0P TREG
        SRC 0P
        RD0                 / SIGN PREPARED BY PREP
        FIM 0P XREG
        SRC 0P
        WR0
        JUN NORM

/ --------------------------------------------------------------------
/  DUPD - WRITE THE EIGHT DIGITS OF X AND THE MINUS LAMP
/  A ZERO IS SHIFTED INTO Q0 AND WALKS TO Q8. WHILE IT STANDS IN STAGE
/  I, INDICATOR I IS OPEN AND THE DIGIT I OF X IS ON THE DATA BUS.
/  THE NEXT SHIFT CLOSES THE LATCH. AN UNCHANGED DIGIT IS WRITTEN WITH
/  THE SAME VALUE, SO IT DOES NOT CHANGE ON THE INDICATOR.
/  EVERY WRITE TO THE ROM 0 PORT CARRIES THE ENABLE BIT AND THE MINUS
/  LAMP, KEPT IN R12.
/ --------------------------------------------------------------------
DUPD,   FIM 0P XREG
        SRC 0P
        RD0                 / SIGN OF X, 0 OR 1
        CLC
        RAL
        RAL
        RAL                 / 0 OR 8 - THE MINUS LAMP BIT
        XCH 12
        LDM 4               / ENABLE BIT
        CLC
        ADD 12
        XCH 12              / R12 = ENABLE + MINUS LAMP
        LD 12
        WRR                 / DATA LOW, CLOCK LOW
        IAC
        WRR                 / CLOCK HIGH - A ZERO ENTERS Q0
        LDM 8
        XCH 6               / EIGHT DIGITS
DUPD2,  SRC 0P
        RDM                 / DIGIT I OF X
DWRT,   WMP                 / ONTO THE BUS - INDICATOR I IS OPEN
        LD 12
        IAC
        IAC
        WRR                 / DATA HIGH, CLOCK LOW
        IAC
        WRR                 / CLOCK HIGH - INDICATOR I HOLDS, ZERO MOVES ON
        INC 1
        ISZ 6 DUPD2
DEND,   LD 12
        WRR                 / CLOCK LOW - THE ZERO RESTS IN Q8
        BBL 0

        END
