/ ====================================================================
/  CALC7-10SC STEP 1 - THE CORE OF LN AND E^X IN 4004 CODE
/  (docs/CALC7_10SC.md)
/
/  NOT A CALCULATOR YET: THE PSEUDO DIVISION AND PSEUDO MULTIPLICATION
/  OF THE HP POCKET CALCULATORS, ON THE 4004, IN FIXED POINT. NOTHING
/  BUT SHIFTS, DECIMAL ADDS AND SUBTRACTS AND A TABLE OF FOURTEEN
/  CONSTANTS LN(1 + 10^-K) IN ROM.
/
/    LNM    A = M IN [1, 10)  ->  C = SUM OF THE CONSTANTS USED, A = THE
/           LAST X BELOW 10. LN M = LN 10 - C - (10 - A) / 10.
/    EXPR   C = R IN [0, LN 10)  ->  A = E^R (C = THE REMAINDER, ABOUT 0)
/
/  FIXED POINT: 16 DIGITS, CHARACTER 15 = TENS, 14 = UNITS, 13 - 0 =
/  THE FOURTEEN DIGITS AFTER THE POINT. TESTED DIGIT FOR DIGIT AGAINST
/  THE SAME INTEGER MODEL IN PYTHON (tests/test_sc_core.py).
/
/  VERSION  P1V3R59          MAGIC  MCS4TWIN-P1V3R59-20261220
/  ID       P=MCS4TWIN O=SECON-TC
/  (C) 2026 THOMAS WALLOSCHKE, SECON TRUST CONSULT
/
/  REGISTERS OF THE 4004
/    0P        TABLE POINTER (FIN): CONSTANT K AT TABLE + 8 K
/    1P 2P 3P  RAM POINTERS (REGISTER NUMBER, CHARACTER)
/    R8 R9     TWO DIGITS OF THE CONSTANT (FIN 4P)
/    R10 R11   A DIGIT, ZERO
/    R12       K
/  SUBROUTINE LEVELS: CALLER 0, LNM / EXPR 1, THE PRIMITIVES 2.
/ ====================================================================
A    = 80                   / REGISTER NUMBER * 16, FOR FIM
B    = 96
C    = 112
D    = 128

        ORG 0
        NOP

        ORG 256
/ --------------------------------------------------------------------
/  LNM - PSEUDO DIVISION: WHILE A * (1 + 10^-K) <= 10, A = THAT, C =
/  C + LN(1 + 10^-K); THEN THE NEXT K. FOURTEEN K.
/ --------------------------------------------------------------------
LNM,    FIM 0P 0            / CONSTANT 0
        FIM 6P 0            / K = 0
        FIM 1P C
        JMS CLRR            / C = 0
LN1,    JMS ADDSH           / B = A + A SHIFTED RIGHT BY K
        JMS LE10
        JCN AN LN2          / ABOVE 10: THE NEXT K
        FIM 1P B
        FIM 2P A
        JMS COPY            / A = B
        JMS ADDK            / C = C + LN(1 + 10^-K); THE POINTER MOVED BY 8
        LDM 8
        CLC
        ADD 1
        XCH 1               / BACK BY 8 (MOD 16, IT NEVER LEFT ITS 16 BYTES)
        JUN LN1
LN2,    LDM 8               / NEXT CONSTANT: POINTER + 8
        CLC
        ADD 1
        XCH 1
        JCN CZ LN3
        INC 0
LN3,    INC 12
        LDM 14
        CLC
        SUB 12
        JCN AN LN1          / K = 0 .. 13
        BBL 0

/ --------------------------------------------------------------------
/  EXPR - PSEUDO MULTIPLICATION: WHILE C >= LN(1 + 10^-K), C = C - THAT,
/  A = A * (1 + 10^-K); THEN THE NEXT K. A STARTS AT 1.
/ --------------------------------------------------------------------
EXPR,   FIM 0P 0
        FIM 6P 0
        FIM 1P A
        JMS CLRR
        FIM 1P A+14
        SRC 1P
        LDM 1
        WRM                 / A = 1
EX1,    JMS SUBK            / D = C - K; CARRY = 1: C >= K
        JCN CZ EX2
        FIM 1P D
        FIM 2P C
        JMS COPY            / C = D
        JMS ADDSH
        FIM 1P B
        FIM 2P A
        JMS COPY            / A = A + A SHIFTED RIGHT BY K
        LDM 8
        CLC
        ADD 1
        XCH 1               / THE POINTER BACK BY 8
        JUN EX1
EX2,    LD 1                / SUBK MOVED THE POINTER BY 8 ALREADY:
        JCN AN EX3          / THE NEXT CONSTANT, UNLESS IT WRAPPED
        INC 0               / TO 0 - THEN THE NEXT 16 BYTES
EX3,    INC 12
        LDM 14
        CLC
        SUB 12
        JCN AN EX1
        BBL 0

/ --------------------------------------------------------------------
/  ADDSH - B = A + A SHIFTED RIGHT BY K DIGITS (K IN R12), DECIMAL
/ --------------------------------------------------------------------
ADDSH,  FIM 1P A            / R3 = I
        FIM 2P A
        LD 12
        XCH 5               / R5 = I + K
        FIM 3P B
        FIM 5P 0            / R11 = 0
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
        ISZ 5 AS1           / UNTIL I + K PASSES 15
        LD 3
        JCN AZ AS3          / K = 0: ALL SIXTEEN DONE
AS2,    SRC 1P              / THE HIGH DIGITS: ONLY THE CARRY
        RDM
        ADD 11
        DAA
        SRC 3P
        WRM
        INC 7
        ISZ 3 AS2
AS3,    BBL 0

/ --------------------------------------------------------------------
/  LE10 - ACC = 0 IF B <= 10, ELSE 1
/ --------------------------------------------------------------------
LE10,   FIM 1P B+15
        SRC 1P
        RDM
        JCN AZ LEY          / TENS 0: BELOW 10
        DAC
        JCN AN LEN          / TENS 2 OR MORE
        FIM 1P B
LE1,    SRC 1P              / TENS 1: ONLY 10 EXACTLY
        RDM
        JCN AN LEN
        INC 3
        LDM 15
        CLC
        SUB 3
        JCN AN LE1
LEY,    BBL 0
LEN,    BBL 1

/ --------------------------------------------------------------------
/  COPY - REGISTER 1P TO REGISTER 2P;  CLRR - REGISTER 1P = 0
/ --------------------------------------------------------------------
COPY,   SRC 1P
        RDM
        SRC 2P
        WRM
        INC 5
        ISZ 3 COPY
        BBL 0
CLRR,   SRC 1P
        LDM 0
        WRM
        ISZ 3 CLRR
        BBL 0

        ORG 512
/ --------------------------------------------------------------------
/  THE TABLE: LN(1 + 10^-K), K = 0 .. 13, SIXTEEN DIGITS EACH IN EIGHT
/  BYTES, LOW DIGITS FIRST (HIGH NIBBLE = THE ODD DIGIT). FIN READS IT
/  FROM THIS PAGE, SO ADDK AND SUBK LIVE HERE TOO.
/ --------------------------------------------------------------------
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

/ --------------------------------------------------------------------
/  ADDK - C = C + THE CONSTANT AT 0P;  SUBK - D = C - THE CONSTANT,
/  CARRY = 1 IF C >= IT. BOTH MOVE THE POINTER BY 8 (MOD 16).
/ --------------------------------------------------------------------
ADDK,   FIM 1P C
        CLC
AK1,    FIN 4P              / R8 = ODD DIGIT, R9 = EVEN DIGIT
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
        STC                 / NO BORROW
SK1,    FIN 4P
        SRC 1P
        RDM
        XCH 10
        TCS                 / 10 - BORROW
        SUB 9
        CLC
        ADD 10
        DAA                 / C DIGIT - K DIGIT, CARRY = NO BORROW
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
