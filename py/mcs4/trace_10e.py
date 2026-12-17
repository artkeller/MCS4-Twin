# MCS4-Twin - execution log (trace) for CALC7-10E: the same log as CALC7, on the labels of asm/calc10e.asm
# Version: P1V3R17 | Magic: MCS4TWIN-P1V3R17-20261217 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# CALC7-10E is the evolution of CALC7, so its lab shows the same: keys found by the scan, debouncing,
# the multiplex position by position in slow motion, the jobs with the routines they called, the display
# buffer. Lines, merging and the ring buffer come from Calc8Trace; only the hooks differ, because the
# 10E has its own labels and register use:
#   MAIN / NOKEY: main loop, R9 = debounce counter      KEY: new key, R10 code in its half, R11 = 1 or 2
#   SC3: end of one multiplex position, R3 = position, R14 R15 = its segments
#   DIGIT: R10 = digit     OPB: R10 = operation 0-3     INV SQRT SQR: unary operations
#   OBX / UNX: operation done (FLG status 2 = error)    UPD ... MAIN: display buffer prepared (FMT)
from .board_calc10e import KEYS, SEG_CHAR
from .trace_calc8 import MSG, Calc8Trace

MSG.update({
    "exec10_begin": {"de": "%s beginnt, keine Abtastung bis zum Ende", "en": "%s starts, no scanning until it ends",
                     "ja": "%s 開始、終了まで走査なし"},
    "exec10_end": {"de": "%s fertig", "en": "%s done", "ja": "%s 完了"},
    "exec10_endp": {"de": "%s fertig: %s", "en": "%s done: %s", "ja": "%s 完了: %s"},
    "err10": {"de": "Fehler: Überlauf, Division durch null oder Wurzel aus einer negativen Zahl - Stapel bleibt",
              "en": "error: overflow, division by zero or root of a negative number - the stack stays",
              "ja": "エラー：オーバーフロー、0 除算、負の数の平方根 - スタックはそのまま"},
    "fkey": {"de": "%s", "en": "%s", "ja": "%s"},
    "clear10": {"de": "Stapel X Y Z T, LAST X und Merker gelöscht, Speicher bleiben",
                "en": "stack X Y Z T, LAST X and flags cleared, memories kept",
                "ja": "スタック X Y Z T、LAST X、フラグをクリア、メモリは保持"},
})

OPS = {0: "Y + X", 1: "Y − X", 2: "Y × X", 3: "Y ÷ X"}
FKEYS = {"POINT": ".", "EEX": "EEX", "CHS": "CHS", "ENTER": "ENTER ↑", "CLX": "CLx", "SWAP": "x↔y",
         "RDN": "R↓", "LASTX": "LAST x", "STD": "STD", "PSTO": "STO", "PRCL": "RCL", "PFIX": "FIX",
         "PSCI": "SCI"}
ERROR_FLAG = 11 * 4 + 2           # FLG (register 11), status character 2


class Calc10ETrace(Calc8Trace):
    def __init__(self, board, symbols):
        super().__init__(board, {})          # no CALC8/CALC7 labels: the hooks are set below
        self.debn = symbols.get("DEBN", 4)
        table = {"MAIN": self._main10, "NOKEY": self._nokey, "KEY": self._key10, "SC3": self._pos10,
                 "DIGIT": self._digit, "OPB": self._opb, "INV": lambda: self._unary("1/x"),
                 "SQRT": lambda: self._unary("√x"), "SQR": lambda: self._unary("x²"),
                 "OBX": self._done, "UNX": self._done, "UPD": self._upd10, "CLRK": self._clear10}
        for name, label in FKEYS.items():
            table[name] = (lambda label=label: self.add("RECHENTASTE", "fkey", (label,)))
        for name in ("FADD", "FSUB", "FMUL", "FDIV", "FSQRT", "FIN", "BADD", "BSUB", "SHL", "SHR", "COPY"):
            table[name] = (lambda name=name: self._count(name))
        for name, fn in table.items():
            if name in symbols:
                self.hooks[symbols[name]] = fn

    def _main10(self):
        if self._upd is not None:
            self._buf10()
        self._main()

    def _key10(self):
        code = self.cpu.r[10] + (16 if self.cpu.r[11] == 2 else 0)
        name = KEYS[code] if code < len(KEYS) else "?"
        self.add("TASTE", "keydn", (name, code >> 2, code & 3))
        self._in_key = self.cpu.cycles

    def _pos10(self):
        if not self.fine:
            return
        i = self.cpu.r[3]
        segs = self.cpu.r[15] | (self.cpu.r[14] << 4)
        shown = (SEG_CHAR.get(segs & 0x7F, "?").strip() or " ") + ("." if segs & 0x80 else "")
        rows = self.board.last_rows
        if i < 8:
            self.add("MULTIPLEX", "posck" if rows else "posc", (i, i, shown, i, format(rows, "04b")))
        else:
            self.add("MULTIPLEX", "pos", (i, i, shown))

    def _opb(self):
        self._begin(OPS.get(self.cpu.r[10], "?"))

    def _unary(self, name):
        self._begin(name)

    def _begin(self, name):
        self._exec = [self.cpu.cycles, name, {}]
        self.add("RECHNUNG", "exec10_begin", (name,))

    def _done(self):
        if not self._exec:
            return
        start, name, counts = self._exec
        self._exec = None
        parts = ", ".join("%d x %s" % (v, k) if v > 1 else k for k, v in counts.items())
        if parts:
            self.add("RECHNUNG", "exec10_endp", (name, parts), self.cpu.cycles - start)
        else:
            self.add("RECHNUNG", "exec10_end", (name,), self.cpu.cycles - start)
        if self.cpu.stat[ERROR_FLAG]:
            self.add("FEHLER", "err10")

    def _clear10(self):
        self.add("LÖSCHEN", "clear10")

    def _upd10(self):
        self._upd = self.cpu.cycles

    def _buf10(self):
        text = ""
        for i in range(13, -1, -1):
            code = self.cpu.ram[0x90 + i]                  # DSP: register 9, one code per position
            text += "0123456789 -Ero "[code]
        point = self.cpu.ram[0x90 + 14]
        if 0 <= point < 14:
            k = 13 - point
            text = text[:k + 1] + "." + text[k + 1:]
        self.add("ANZEIGE", "buf", (text,), self.cpu.cycles - self._upd)
        self._upd = None
