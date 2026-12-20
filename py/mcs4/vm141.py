# MCS4-Twin - Busicom 141-PF: the machine inside the machine - the pseudo-code VM of 1971, named
# Version: P1V3R54 | Magic: MCS4TWIN-P1V3R54-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# The 141-PF program computes by interpreting a pseudo code (ROM 3, 305H-3FFH; square root in ROM 4,
# 428H-446H). How the VM works (our reading of the ROM, checked by measurement on the twin):
#   fetch    PSFETCH (300H): FIN 1P - the pseudo IP is R0R1, the byte goes to R2R3. FIN reads in its own
#            page, so the fetch must live in page 3 and the pseudo program in one page of 256 bytes.
#   execute  PSEXEC (100H): JIN 1P - the byte is the address of its routine in page 1. No decoder.
#            Every routine starts with ACC = 0 (the fetch ends in BBL 0).
#   operand  chains such as INC 8; INC 8; ... in front of a routine: the entry point (= the opcode)
#            chooses the RAM register. One byte holds operation and operand.
#   branch   the routine ends in BBL 0 (next byte) or BBL 1 (the next byte is a target): CY = 1 jumps
#            (PSJUMP: FIN 0P - the IP loads itself), CY = 0 skips the target byte.
#   key      table 081H-0A0H: key -> function (low nibble) and parameter (high nibble); table
#            0A1H-0AFH: 15 functions -> entry address in page 3.
#   R4/R5    Q and P: the key's parameter nibbles. "Rp" is RAM register 4 + P (the key picks
#            CONST, SUBTOT, TOTAL or MEMORY).
#   CNT      R10R11, a counter of decimal places and digits. R13 counts quotient digits.
#   F        status character 2 of a register: its flag nibble. dp = status character 1 (decimal
#            places), sign = status character 0.
#   pulse    ENGINE (04BH) runs the next pseudo instruction only while the drum's sector pulse is
#            active; otherwise it scans the keys once and waits for the next pulse.
#   ROM 4    opcode EDH jumps to a second copy of the interpreter in ROM 4 (400H) whose page-4 table
#            at 450H-4AAH mostly jumps back into the routines of page 1 - the square root extends the
#            instruction set without changing a byte of ROM 0-3.
# Mnemonics are our own. The 2009 annotated listing by Barry Silverman, Brian Silverman, Tim McNerney
# and Lajos Kintli (www.4004.com, CC BY-NC-SA 2.5) has an opcode table and the full pseudo listing
# with names of its own; nothing of it is copied here. Run "python3 -m mcs4.vm141 --md" for the table
# in docs/BUSICOM_141PF_VM.md and "--lst" for asm/busicom141pf_pseudo.lst.
import sys

REG = ["KEYBUF", "WORK", "DIVD", "RESULT", "CONST", "SUBTOT", "TOTAL", "MEMORY"]
NEXT, BRANCH, EXIT = "n", "b", "x"
P3_LO, P3_HI = 0x305, 0x3FF          # pseudo code of the calculator
P4_LO, P4_HI = 0x428, 0x446          # pseudo code of the square root (ROM 4)
ENTRY_TABLE = 0x0A1                  # 15 functions -> entry in page 3
SQRT_ENTRY = 0x428


def _op(mn, args, kind, en, de, ja, fx=None):
    return {"mn": mn, "args": args, "kind": kind, "en": en, "de": de, "ja": ja, "fx": fx}


def _page1():
    o = {}
    # moves: WORK -> register (entry chain IAC; IAC; ADD 6 picks the target)
    o[0x01] = _op("MOV", "Rp,WORK", NEXT, "Rp := WORK (Rp = register 4+P, chosen by the key)",
                  "Rp := WORK (Rp = Register 4+P, von der Taste gewählt)", "Rp := WORK（Rp はキーが選ぶレジスタ 4+P）")
    for code, r in ((0x02, 4), (0x03, 3), (0x04, 2)):
        o[code] = _op("MOV", REG[r] + ",WORK", NEXT, "%s := WORK, with sign and decimal places" % REG[r],
                      "%s := WORK, mit Vorzeichen und Nachkommastellen" % REG[r], "%s := WORK（符号と小数桁も）" % REG[r],
                      ("mov", r, 1))
    # moves: register -> WORK (INC 6 chain picks the source)
    for code, r in ((0x09, 7), (0x0A, 6), (0x0B, 5), (0x0C, 4), (0x0D, 3), (0x0E, 2)):
        o[code] = _op("MOV", "WORK," + REG[r], NEXT, "WORK := %s, with sign and decimal places" % REG[r],
                      "WORK := %s, mit Vorzeichen und Nachkommastellen" % REG[r], "WORK := %s（符号と小数桁も）" % REG[r],
                      ("mov", 1, r))
    o[0x1E] = _op("ADD", "Rp,WORK", NEXT, "Rp := Rp + WORK, digit by digit in BCD (ADD, DAA)",
                  "Rp := Rp + WORK, Ziffer für Ziffer in BCD (ADD, DAA)", "Rp := Rp + WORK、BCD で 1 桁ずつ（ADD, DAA）")
    o[0x21] = _op("ADD", "DIVD,WORK", NEXT, "DIVD := DIVD + WORK in BCD", "DIVD := DIVD + WORK in BCD", "DIVD := DIVD + WORK（BCD）")
    o[0x2C] = _op("SUB", "WORK,Rp", BRANCH, "WORK := WORK - Rp in BCD; no underflow: R13 + 1 and jump",
                  "WORK := WORK - Rp in BCD; ohne Unterlauf: R13 + 1 und springen", "WORK := WORK - Rp（BCD）。桁借りなしなら R13+1 して分岐")
    o[0x31] = _op("SUB", "Rp,WORK", BRANCH, "Rp := Rp - WORK in BCD; no underflow: R13 + 1 and jump",
                  "Rp := Rp - WORK in BCD; ohne Unterlauf: R13 + 1 und springen", "Rp := Rp - WORK（BCD）。桁借りなしなら R13+1 して分岐")
    o[0x34] = _op("SUB", "DIVD,WORK", BRANCH, "DIVD := DIVD - WORK in BCD; no underflow: R13 + 1 (one more quotient digit) and jump - the heart of x and /",
                  "DIVD := DIVD - WORK in BCD; ohne Unterlauf: R13 + 1 (eine Quotientenstelle mehr) und springen - das Herz von x und /",
                  "DIVD := DIVD - WORK（BCD）。桁借りなしなら R13+1（商の桁を 1 つ）して分岐。乗除算の心臓")
    # clear (INC 8 chain)
    for code, r in ((0x44, 7), (0x45, 6), (0x46, 5), (0x47, 4), (0x48, 3), (0x49, 2), (0x4A, 1)):
        o[code] = _op("CLR", REG[r], NEXT, "%s := 0, sign and decimal places too" % REG[r],
                      "%s := 0, auch Vorzeichen und Nachkommastellen" % REG[r], "%s := 0（符号と小数桁も）" % REG[r], ("clr", r))
    for code, r in ((0x51, 3), (0x52, 2), (0x53, 1)):
        o[code] = _op("SHL", REG[r], NEXT, "%s one digit to the left (x 10); R13 goes in at M0, M15 comes out into R13" % REG[r],
                      "%s eine Stelle nach links (x 10); R13 kommt bei M0 hinein, M15 geht nach R13" % REG[r],
                      "%s を 1 桁左へ（×10）。R13 が M0 に入り M15 が R13 へ" % REG[r], ("shl", r))
    o[0x5A] = _op("SHR", "RESULT,M14", NEXT, "RESULT M14...M0 one digit to the right; R13 goes in at M14",
                  "RESULT M14…M0 eine Stelle nach rechts; R13 kommt bei M14 hinein", "RESULT の M14…M0 を 1 桁右へ。R13 が M14 に入る")
    for code, r in ((0x5D, 3), (0x5E, 2), (0x5F, 1)):
        o[code] = _op("SHR", REG[r], NEXT, "%s one digit to the right (/ 10); R13 goes in at M15" % REG[r],
                      "%s eine Stelle nach rechts (/ 10); R13 kommt bei M15 hinein" % REG[r],
                      "%s を 1 桁右へ（÷10）。R13 が M15 に入る" % REG[r], ("shr", r))
    for code, r in ((0x6C, 3), (0x6D, 2), (0x6E, 1)):
        o[code] = _op("JFZ", REG[r], BRANCH, "jump if the flag F of %s is 0" % REG[r],
                      "springen, wenn das Flag F von %s 0 ist" % REG[r], "%s のフラグ F が 0 なら分岐" % REG[r])
    for code, r in ((0x74, 4), (0x75, 3), (0x76, 2), (0x77, 1)):
        o[code] = _op("JF0", REG[r], BRANCH, "jump if bit 0 of flag F of %s is set" % REG[r],
                      "springen, wenn Bit 0 des Flags F von %s gesetzt ist" % REG[r], "%s のフラグ F のビット 0 が 1 なら分岐" % REG[r])
    o[0x7B] = _op("JF3", "DIVD", BRANCH, "jump if bit 3 of flag F of DIVD is set", "springen, wenn Bit 3 des Flags F von DIVD gesetzt ist",
                  "DIVD のフラグ F のビット 3 が 1 なら分岐")
    for code, r in ((0x7F, 5), (0x80, 4), (0x81, 3), (0x82, 2)):
        o[code] = _op("CLF", REG[r], NEXT, "flag F of %s := 0" % REG[r], "Flag F von %s := 0" % REG[r], "%s のフラグ F := 0" % REG[r])
    for code, r in ((0x85, 5), (0x86, 4), (0x87, 3)):
        o[code] = _op("SETF", REG[r] + ",1", NEXT, "flag F of %s := 1" % REG[r], "Flag F von %s := 1" % REG[r], "%s のフラグ F := 1" % REG[r])
    o[0x8A] = _op("SETF", "RESULT,8", NEXT, "flag F of RESULT := 8", "Flag F von RESULT := 8", "RESULT のフラグ F := 8")
    o[0x8D] = _op("SETF", "DIVD,Q", NEXT, "flag F of DIVD := Q (the key's high nibble)", "Flag F von DIVD := Q (oberes Nibble der Taste)",
                  "DIVD のフラグ F := Q（キーの上位ニブル）")
    o[0x90] = _op("ORF", "DIVD,8", NEXT, "set bit 3 of flag F of DIVD", "Bit 3 des Flags F von DIVD setzen", "DIVD のフラグ F のビット 3 を立てる")
    o[0x97] = _op("JNOV", "Rp", BRANCH, "jump if M15 and M14 of Rp are 0 (no overflow)", "springen, wenn M15 und M14 von Rp 0 sind (kein Überlauf)",
                  "Rp の M15 と M14 が 0（あふれなし）なら分岐")
    o[0x9A] = _op("JNOV", "WORK", BRANCH, "jump if M15 and M14 of WORK are 0", "springen, wenn M15 und M14 von WORK 0 sind", "WORK の M15 と M14 が 0 なら分岐")
    o[0x9E] = _op("JNOV", "DIVD", BRANCH, "jump if M15 and M14 of DIVD are 0", "springen, wenn M15 und M14 von DIVD 0 sind", "DIVD の M15 と M14 が 0 なら分岐")
    o[0xA0] = _op("JZ", "DIVD", BRANCH, "R13 := 0; jump if DIVD is 0", "R13 := 0; springen, wenn DIVD 0 ist", "R13 := 0。DIVD が 0 なら分岐")
    o[0xA2] = _op("JZ", "WORK", BRANCH, "jump if WORK is 0", "springen, wenn WORK 0 ist", "WORK が 0 なら分岐")
    o[0xA7] = _op("JMP", "", BRANCH, "jump (CMC; BBL 1 - the program enters it with CY = 0)", "springen (CMC; BBL 1 - das Programm kommt mit CY = 0)",
                  "分岐（CMC; BBL 1。CY = 0 で入る）")
    o[0xA9] = _op("JGE10", "R13", BRANCH, "jump if R13 > 9 (DAA sets CY)", "springen, wenn R13 > 9 (DAA setzt CY)", "R13 > 9 なら分岐（DAA が CY を立てる）")
    o[0xAC] = _op("DJZ", "R13", BRANCH, "R13 - 1; jump if it was 0", "R13 - 1; springen, wenn es 0 war", "R13 - 1。0 だったなら分岐")
    o[0xAE] = _op("JMP0", "R13", BRANCH, "R13 := 0 and jump", "R13 := 0 und springen", "R13 := 0 にして分岐")
    o[0xB1] = _op("JLE7", "P", BRANCH, "jump if P <= 7", "springen, wenn P <= 7", "P <= 7 なら分岐")
    o[0xB4] = _op("JGE4", "Q", BRANCH, "jump if Q >= 4", "springen, wenn Q >= 4", "Q >= 4 なら分岐")
    o[0xB7] = _op("SHRP", "P", BRANCH, "P := P / 2; jump if the bit shifted out was 0", "P := P / 2; springen, wenn das herausgeschobene Bit 0 war",
                  "P := P / 2。押し出したビットが 0 なら分岐")
    o[0xBC] = _op("JQ0", "Q", BRANCH, "jump if bit 0 of Q is set", "springen, wenn Bit 0 von Q gesetzt ist", "Q のビット 0 が 1 なら分岐")
    o[0xBF] = _op("STDP", "Rp", NEXT, "decimal places of Rp := CNT", "Nachkommastellen von Rp := CNT", "Rp の小数桁 := CNT")
    o[0xC2] = _op("STDP", "WORK", NEXT, "decimal places of WORK := CNT", "Nachkommastellen von WORK := CNT", "WORK の小数桁 := CNT")
    o[0xC6] = _op("LDDP", "WORK", NEXT, "CNT := decimal places of WORK", "CNT := Nachkommastellen von WORK", "CNT := WORK の小数桁")
    o[0xCA] = _op("INC", "CNT", NEXT, "CNT + 1", "CNT + 1", "CNT + 1")
    o[0xCE] = _op("JLE13", "CNT", BRANCH, "jump if CNT <= 13", "springen, wenn CNT <= 13", "CNT <= 13 なら分岐")
    o[0xCF] = _op("JZ", "CNT", BRANCH, "jump if CNT is 0", "springen, wenn CNT 0 ist", "CNT が 0 なら分岐")
    o[0xD4] = _op("JSGN", "Rp", BRANCH, "jump if the signs of Rp and WORK differ", "springen, wenn die Vorzeichen von Rp und WORK verschieden sind",
                  "Rp と WORK の符号が異なれば分岐")
    o[0xD7] = _op("NUM", "Q", NEXT, "begin a number: if CONST's flag is 0, mark it and clear WORK; R13 := Q; CNT := decimal places of WORK",
                  "Zahl beginnen: ist das Flag von CONST 0, markieren und WORK löschen; R13 := Q; CNT := Nachkommastellen von WORK",
                  "数の入力開始：CONST のフラグが 0 なら印を付け WORK を消去。R13 := Q、CNT := WORK の小数桁")
    o[0xD9] = _op("TOT", "", NEXT, "WORK := TOTAL; SUBTOT and TOTAL := 0 (the total key)", "WORK := TOTAL; SUBTOT und TOTAL := 0 (die Summentaste)",
                  "WORK := TOTAL。SUBTOT と TOTAL := 0（合計キー）")
    o[0xDB] = _op("JMPP3", "", BRANCH, "P := 3 and jump", "P := 3 und springen", "P := 3 にして分岐")
    o[0xDD] = _op("DEC", "CNT", NEXT, "CNT - 1", "CNT - 1", "CNT - 1")
    o[0xDF] = _op("DPSW", "WORK", NEXT, "decimal places of WORK := the decimal point switch; CNT := CNT - the places WORK had",
                  "Nachkommastellen von WORK := Kommaschalter; CNT := CNT - die Stellen, die WORK hatte",
                  "WORK の小数桁 := 小数点スイッチ。CNT := CNT - WORK の元の桁数")
    o[0xE1] = _op("DPDIV", "", NEXT, "CNT := 13 - CNT + places of DIVD - places of WORK (decimal places of a quotient)",
                  "CNT := 13 - CNT + Stellen von DIVD - Stellen von WORK (Nachkommastellen eines Quotienten)",
                  "CNT := 13 - CNT + DIVD の桁 - WORK の桁（商の小数桁）")
    o[0xE3] = _op("DPMUL", "", NEXT, "CNT := CNT + places of WORK + places of DIVD (decimal places of a product)",
                  "CNT := CNT + Stellen von WORK + Stellen von DIVD (Nachkommastellen eines Produkts)", "CNT := CNT + WORK の桁 + DIVD の桁（積の小数桁）")
    o[0xE5] = _op("SGN", "RESULT", NEXT, "sign of RESULT := sign of DIVD xor sign of WORK; R13 := 15",
                  "Vorzeichen von RESULT := Vorzeichen von DIVD xor WORK; R13 := 15", "RESULT の符号 := DIVD と WORK の符号の排他的論理和。R13 := 15")
    o[0xE7] = _op("NEG", "WORK", NEXT, "invert the sign of WORK", "Vorzeichen von WORK umkehren", "WORK の符号を反転")
    o[0xE9] = _op("RND", "WORK", NEXT, "round: if R13 >= 5, add 1 to WORK from digit R9 up", "runden: ist R13 >= 5, WORK ab Stelle R9 um 1 erhöhen",
                  "丸め：R13 >= 5 なら WORK の R9 桁目から 1 を足す")
    o[0xEB] = _op("FEED", "", NEXT, "advance the paper one empty line", "Papier um eine leere Zeile vorschieben", "紙を 1 行送る")
    o[0xED] = _op("SQRT", "", EXIT, "jump into ROM 4: the square root VM", "Sprung in ROM 4: die Wurzel-VM", "ROM 4 へ：平方根の VM")
    o[0xEF] = _op("END", "CONST,SUBTOT,TOTAL", EXIT, "flags F of CONST, SUBTOT, TOTAL := 0; CNT := 0; back to the main loop",
                  "Flags F von CONST, SUBTOT, TOTAL := 0; CNT := 0; zurück in die Hauptschleife", "CONST, SUBTOT, TOTAL のフラグ := 0、CNT := 0、メインループへ")
    o[0xF1] = _op("END", "RESULT,CONST", EXIT, "flags F of RESULT, CONST := 0; CNT := 0; back to the main loop",
                  "Flags F von RESULT, CONST := 0; CNT := 0; zurück in die Hauptschleife", "RESULT, CONST のフラグ := 0、CNT := 0、メインループへ")
    o[0xF3] = _op("END", "RESULT", EXIT, "flag F of RESULT := 0; CNT := 0; back to the main loop",
                  "Flag F von RESULT := 0; CNT := 0; zurück in die Hauptschleife", "RESULT のフラグ := 0、CNT := 0、メインループへ")
    for code in range(0xF9, 0x100):
        n = 0xFF - code
        o[code] = _op("PRN", str(n), NEXT, "print a line from WORK, mode %d (INC 15 chain); waits for the drum" % n,
                      "eine Zeile aus WORK drucken, Modus %d (INC-15-Kette); wartet auf die Walze" % n,
                      "WORK から 1 行印字、モード %d（INC 15 の連鎖）。ドラムを待つ" % n)
    o[0x00] = _op("(JIN)", "", NEXT, "JIN into itself - never reached (follows a jump)", "JIN auf sich selbst - wird nie erreicht (steht hinter einem Sprung)",
                  "自分自身への JIN。到達しない（分岐の後ろ）")
    return o


def _page4():
    o = {}
    o[0x51] = _op("PRN", "+1", NEXT, "print, mode R15 + 1 (into page 1)", "drucken, Modus R15 + 1 (nach Seite 1)", "印字、モード R15 + 1（ページ 1 へ）")
    o[0x53] = _op("CLR", "RESULT", NEXT, "RESULT := 0", "RESULT := 0", "RESULT := 0", ("clr", 3))
    o[0x55] = _op("CLR", "WORK", NEXT, "WORK := 0", "WORK := 0", "WORK := 0", ("clr", 1))
    for code, r in ((0x57, 3), (0x58, 2), (0x59, 1)):
        o[code] = _op("SHL", REG[r], NEXT, "%s one digit to the left (page 1)" % REG[r], "%s eine Stelle nach links (Seite 1)" % REG[r],
                      "%s を 1 桁左へ（ページ 1）" % REG[r], ("shl", r))
    o[0x5B] = _op("MOV", "DIVD,WORK", NEXT, "DIVD := WORK (page 1)", "DIVD := WORK (Seite 1)", "DIVD := WORK（ページ 1）", ("mov", 2, 1))
    o[0x5D] = _op("SUB", "DIVD,WORK", BRANCH, "DIVD := DIVD - WORK; no underflow: R13 + 1 and jump (page 1)",
                  "DIVD := DIVD - WORK; ohne Unterlauf: R13 + 1 und springen (Seite 1)", "DIVD := DIVD - WORK。桁借りなしなら R13+1 して分岐（ページ 1）")
    o[0x5F] = _op("ADD", "DIVD,WORK", NEXT, "DIVD := DIVD + WORK (page 1)", "DIVD := DIVD + WORK (Seite 1)", "DIVD := DIVD + WORK（ページ 1）")
    o[0x61] = _op("JZ", "WORK", BRANCH, "jump if WORK is 0 (page 1)", "springen, wenn WORK 0 ist (Seite 1)", "WORK が 0 なら分岐（ページ 1）")
    o[0x63] = _op("JNOV", "WORK", BRANCH, "jump if M15 and M14 of WORK are 0 (page 1)", "springen, wenn M15 und M14 von WORK 0 sind (Seite 1)",
                  "WORK の M15 と M14 が 0 なら分岐（ページ 1）")
    o[0x65] = _op("LDDP", "WORK", NEXT, "CNT := decimal places of WORK; R13 := 0", "CNT := Nachkommastellen von WORK; R13 := 0",
                  "CNT := WORK の小数桁、R13 := 0")
    o[0x6A] = _op("HALF", "CNT", BRANCH, "CNT := (CNT + 13) / 2, rounded down - a root has half the decimal places; jump if CNT was even",
                  "CNT := (CNT + 13) / 2, abgerundet - eine Wurzel hat die halben Nachkommastellen; springen, wenn CNT gerade war",
                  "CNT := (CNT + 13) / 2。根の小数桁は半分。CNT が偶数なら分岐")
    o[0x7A] = _op("INCD", "WORK,R15", NEXT, "WORK := WORK + 1 at digit R15 (BCD carry upwards)",
                  "WORK := WORK + 1 an Stelle R15 (BCD-Übertrag nach oben)", "WORK の R15 桁目に 1 を足す（BCD 繰り上がり）")
    o[0x85] = _op("DECD", "WORK,R15", NEXT, "WORK := WORK - 1 at digit R15 (BCD borrow upwards)",
                  "WORK := WORK - 1 an Stelle R15 (BCD-Borgen nach oben)", "WORK の R15 桁目から 1 を引く（BCD 桁借り）")
    o[0x93] = _op("INCJ", "CNT", BRANCH, "CNT + 1 and jump", "CNT + 1 und springen", "CNT + 1 して分岐")
    o[0x96] = _op("JMP", "", BRANCH, "jump", "springen", "分岐")
    o[0x98] = _op("DJNZ", "R15", BRANCH, "R15 - 1; jump if it was not 0", "R15 - 1; springen, wenn es nicht 0 war", "R15 - 1。0 でなかったなら分岐")
    o[0x9C] = _op("SHR", "WORK", NEXT, "WORK one digit to the right (page 1)", "WORK eine Stelle nach rechts (Seite 1)", "WORK を 1 桁右へ（ページ 1）", ("shr", 1))
    o[0x9F] = _op("RET", "340", EXIT, "flag F of DIVD := 0; back to the calculator's pseudo code at 340H",
                  "Flag F von DIVD := 0; zurück in den Pseudocode des Rechners bei 340H", "DIVD のフラグ := 0。電卓の疑似コード 340H へ戻る")
    o[0xA7] = _op("MOV", "CONST,WORK", NEXT, "CONST := WORK (page 1)", "CONST := WORK (Seite 1)", "CONST := WORK（ページ 1）", ("mov", 4, 1))
    o[0xA9] = _op("MOV", "DIVD,WORK", NEXT, "DIVD := WORK (page 1)", "DIVD := WORK (Seite 1)", "DIVD := WORK（ページ 1）", ("mov", 2, 1))
    return o


OPS1 = _page1()
OPS4 = _page4()


def op_info(page, code):
    """page 3 (calculator) or 4 (square root)."""
    return (OPS4 if page == 4 else OPS1).get(code)


def text(page, code):
    i = op_info(page, code)
    if not i:
        return "?%02X" % code
    return (i["mn"] + " " + i["args"]).strip()


def entries(rom):
    return [0x300 | rom[ENTRY_TABLE + i] for i in range(15)]


def listing(rom, page=3):
    """The pseudo program as (address, bytes, mnemonic, target or None, kind)."""
    lo, hi = (P3_LO, P3_HI) if page == 3 else (P4_LO, P4_HI)
    base = 0x300 if page == 3 else 0x400
    out, a = [], lo
    while a <= hi:
        code = rom[a]
        i = op_info(page, code)
        kind = i["kind"] if i else NEXT
        if kind == BRANCH and a + 1 <= hi:
            out.append((a, [code, rom[a + 1]], text(page, code), base | rom[a + 1], kind))
            a += 2
        else:
            out.append((a, [code], text(page, code), None, kind))
            a += 1
    return out


def key_entries(rom):
    """{entry address in page 3: [key names]} from the two key tables (081H-0A0H, 0A1H-0AFH)."""
    from .board_141pf import KEYMAP
    out = {}
    for name, (col, row) in KEYMAP.items():
        fn = rom[0x081 + col * 4 + row] & 15
        if fn:
            out.setdefault(0x300 | rom[0xA0 + fn], []).append(name)
    return out


def lst(rom):
    """asm/busicom141pf_pseudo.lst - our listing of the pseudo code."""
    ent = key_entries(rom)
    lines = ["/ BUSICOM 141-PF - THE PSEUDO CODE OF 1971, OUR OWN LISTING (generated by py/mcs4/vm141.py)",
             "/ Version: P1V3R54 | Magic: MCS4TWIN-P1V3R54-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>",
             "/ (C) 2026 Thomas Walloschke, secon trust consult - for this listing and its mnemonics",
             "/ The bytes are the original program; opcode = address of its routine in page 1 (page 4 for the",
             "/ square root). Branches take the next byte as target: CY = 1 jumps, CY = 0 skips it.",
             "/ Entries marked >> are where the keys start (key tables 081H-0A0H and 0A1H-0AFH); L marks a jump target.",
             ""]
    targets = {t for (_, _, _, t, _) in listing(rom, 3) if t} | {t for (_, _, _, t, _) in listing(rom, 4) if t}
    for page in (3, 4):
        lines.append("/ ---- page %d: %s ----" % (page, "the calculator" if page == 3 else "the square root (ROM 4, entered by SQRT)"))
        for a, bs, mn, tgt, kind in listing(rom, page):
            mark = ">>" if a in ent else ("L " if a in targets else "  ")
            extra = (" %03XH" % tgt) if tgt is not None else ""
            name = ("   / keys " + " ".join(ent[a])) if a in ent else ""
            lines.append("%s %03X  %-6s %-22s%s" % (mark, a, " ".join("%02X" % b for b in bs), mn + extra, name))
        lines.append("")
    return "\n".join(lines) + "\n"


def md():
    """docs/BUSICOM_141PF_VM.md: the opcode table."""
    out = ["# The pseudo-code VM of the Busicom 141-PF - opcode table", "",
           "Version: P1V3R54 | Magic: MCS4TWIN-P1V3R54-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>  ",
           "(C) 2026 Thomas Walloschke, secon trust consult - generated by `python3 -m mcs4.vm141 --md`", "",
           "How the VM works is explained in [BUSICOM_141PF.md](BUSICOM_141PF.md#the-machine-inside-the-machine). Kinds: "
           "**n** next instruction, **b** branch (the next byte is the target; CY = 1 jumps, CY = 0 skips it), "
           "**x** leaves the VM. Rp = RAM register 4 + P (P, Q = low and high nibble of the key's parameter), "
           "CNT = R10R11, F = status character 2 (flag), decimal places = status character 1.", "",
           "Mnemonics are our own, derived from the ROM and checked by measurement on the twin (tests/test_141pf.py). "
           "The 2009 annotated listing by Silverman, Silverman, McNerney and Kintli (www.4004.com) has an opcode table "
           "and a pseudo listing with names of its own; we did not copy them. Our assembler writes the pseudo code in these "
           "mnemonics (directive VM): [VM141_ASM.md](VM141_ASM.md).", "",
           "## Page 1 - the calculator", "", "| Opcode | Mnemonic | Kind | Effect |", "|---|---|---|---|"]
    for code in sorted(OPS1):
        i = OPS1[code]
        out.append("| %02X | `%s` | %s | %s |" % (code, (i["mn"] + " " + i["args"]).strip(), i["kind"], i["en"]))
    out += ["", "## Page 4 - the square root (ROM 4)", "", "| Opcode | Mnemonic | Kind | Effect |", "|---|---|---|---|"]
    for code in sorted(OPS4):
        i = OPS4[code]
        out.append("| 4:%02X | `%s` | %s | %s |" % (code, (i["mn"] + " " + i["args"]).strip(), i["kind"], i["en"]))
    out += ["", "Trademarks: Busicom is a name of Busicom Corporation; Intel is a trademark of Intel Corporation. Not affiliated.", ""]
    return "\n".join(out)


def table_json():
    """For the twin page: opcodes with mnemonic, kind and the three texts."""
    def pack(o):
        return {"%02X" % k: [(v["mn"] + " " + v["args"]).strip(), v["kind"], v["en"], v["de"], v["ja"]] for k, v in o.items()}
    return {"p1": pack(OPS1), "p4": pack(OPS4)}


if __name__ == "__main__":
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    rom = open(os.path.join(here, "..", "..", "rom", "busicom141pf.bin"), "rb").read()
    if "--md" in sys.argv:
        sys.stdout.write(md())
    elif "--lst" in sys.argv:
        sys.stdout.write(lst(rom))
    else:
        sys.stdout.write(lst(rom))
