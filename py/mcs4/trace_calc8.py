# MCS4-Twin - execution log (trace) for the firmwares CALC8, CALC8S and CALC7: blocks, times
# Version: P1V1R14 | Magic: MCS4TWIN-P1V1R14-20261207 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# The log hangs off the labels of the assembler program (MAIN, NOKEY,
# KEYDN, KEY, EXEC ...). When the program counter reaches such a label,
# a line is written. Similar lines in a row (empty scans, held key)
# are merged into one line with a counter.
# Time is measured in machine cycles of the original; the ring buffer holds
# 1000 lines. If a label is missing in another firmware, only that line
# is left out.
#
# Multilingual: every line carries a message key "mk" and the values "ma".
# The user interface builds the text in its language from MSG; "m" holds the
# English text for script mode and files. The program block "b" is a key as
# well (BLOCK). Another language is one more entry per message.
from collections import deque

BLOCK = {
    "START": {"de": "START", "en": "START", "ja": "開始"}, "TASTE": {"de": "TASTE", "en": "KEY", "ja": "キー"},
    "SPALTE": {"de": "SPALTE", "en": "COLUMN", "ja": "列"}, "ANZEIGE": {"de": "ANZEIGE", "en": "DISPLAY", "ja": "表示"},
    "MULTIPLEX": {"de": "MULTIPLEX", "en": "MULTIPLEX", "ja": "多重化"}, "ENTPRELLEN": {"de": "ENTPRELLEN", "en": "DEBOUNCE", "ja": "チャタ除去"},
    "ABTASTUNG": {"de": "ABTASTUNG", "en": "SCAN", "ja": "走査"}, "ZIFFER": {"de": "ZIFFER", "en": "DIGIT", "ja": "数字"},
    "RECHENTASTE": {"de": "RECHENTASTE", "en": "OPERATOR", "ja": "演算キー"}, "LÖSCHEN": {"de": "LÖSCHEN", "en": "CLEAR", "ja": "クリア"},
    "RECHNUNG": {"de": "RECHNUNG", "en": "CALC", "ja": "計算"}, "FEHLER": {"de": "FEHLER", "en": "ERROR", "ja": "エラー"},
    "LABOR": {"de": "LABOR", "en": "LAB", "ja": "ラボ"},
}

MSG = {
    "start": {"de": "Protokoll beginnt", "en": "log starts",
              "ja": "ログ開始"},
    "key_done": {"de": "verarbeitet, zurück in die Hauptschleife", "en": "processed, back to the main loop",
                 "ja": "処理完了、メインループへ戻る"},
    "col8": {"de": "Q%d: DS%d <- %X, Zeilen %s", "en": "Q%d: DS%d <- %X, rows %s",
             "ja": "Q%d: DS%d <- %X、行 %s"},
    "col8k": {"de": "Q%d: DS%d <- %X, Zeilen %s (Taste)", "en": "Q%d: DS%d <- %X, rows %s (key)",
              "ja": "Q%d: DS%d <- %X、行 %s（キー）"},
    "kcol": {"de": "Spalte %d über ROM 2, Zeilen %s", "en": "column %d via ROM 2, rows %s",
             "ja": "列 %d を ROM 2 経由、行 %s"},
    "kcolk": {"de": "Spalte %d über ROM 2, Zeilen %s (Taste)", "en": "column %d via ROM 2, rows %s (key)",
              "ja": "列 %d を ROM 2 経由、行 %s（キー）"},
    "dupd_begin": {"de": "eine Null wandert von Q0 nach Q8, jede Anzeige öffnet einmal",
                   "en": "a zero walks from Q0 to Q8, each display opens once",
                   "ja": "0 が Q0 から Q8 へ移動し、各表示器が 1 回だけ開く"},
    "dupd_write": {"de": "Q%d = 0: DS%d übernimmt %X", "en": "Q%d = 0: DS%d latches %X",
                   "ja": "Q%d = 0: DS%d が %X を取り込む"},
    "dupd_end": {"de": "alle %d Stellen einmal geschrieben, danach Ruhe bis zur nächsten Taste",
                 "en": "all %d digits written once, then quiet until the next key",
                 "ja": "全 %d 桁を 1 回書き込み、次のキーまで静止"},
    "pos": {"de": "Q%d: Stelle %d leuchtet '%s'", "en": "Q%d: position %d shows '%s'",
            "ja": "Q%d: 桁 %d に '%s' を表示"},
    "posc": {"de": "Q%d: Stelle %d leuchtet '%s', Spalte %d, Zeilen %s",
             "en": "Q%d: position %d shows '%s', column %d, rows %s",
             "ja": "Q%d: 桁 %d に '%s' を表示、列 %d、行 %s"},
    "posck": {"de": "Q%d: Stelle %d leuchtet '%s', Spalte %d, Zeilen %s (Taste)",
              "en": "Q%d: position %d shows '%s', column %d, rows %s (key)",
              "ja": "Q%d: 桁 %d に '%s' を表示、列 %d、行 %s（キー）"},
    "buf": {"de": "Puffer aufbereitet: [%s]", "en": "buffer prepared: [%s]",
            "ja": "バッファ整形: [%s]"},
    "deb": {"de": "Tastatur frei, Zähler %d -> %d", "en": "keyboard free, counter %d -> %d",
            "ja": "キーボード空き、カウンタ %d -> %d"},
    "deb0": {"de": "Tastatur frei, Zähler %d -> %d: nächste Taste zugelassen",
             "en": "keyboard free, counter %d -> %d: next key allowed",
             "ja": "キーボード空き、カウンタ %d -> %d: 次のキーを受付"},
    "idle": {"de": "ohne Taste", "en": "no key",
             "ja": "キーなし"},
    "idle_fine": {"de": "Durchlauf ohne Taste beendet", "en": "pass ended without a key",
                  "ja": "キーなしで 1 周終了"},
    "held": {"de": "Taste %s liegt an, Zähler wieder %d", "en": "key %s still down, counter back to %d",
             "ja": "キー %s 押下中、カウンタを %d に戻す"},
    "keydn": {"de": "%s erkannt: Spalte %d, Zeile %d - angenommen",
              "en": "%s detected: column %d, row %d - accepted",
              "ja": "%s を検出: 列 %d、行 %d - 受付"},
    "digit": {"de": "%d wird in X geschoben", "en": "%d shifted into X",
              "ja": "%d を X へシフト"},
    "oper": {"de": "%s", "en": "%s",
             "ja": "%s"},
    "clear": {"de": "alle Register und Merker", "en": "all registers and flags",
              "ja": "全レジスタとフラグ"},
    "exec_begin": {"de": "Y %s X beginnt, keine Abtastung bis zum Ende",
                   "en": "Y %s X starts, no scanning until it ends",
                   "ja": "Y %s X 開始、終了まで走査なし"},
    "error": {"de": "Überlauf oder Division durch null, Anzeige zeigt den Fehler",
              "en": "overflow or division by zero, the display shows the error",
              "ja": "オーバーフローまたは 0 除算、表示はエラー"},
    "exec_end": {"de": "Y %s X fertig", "en": "Y %s X done",
                 "ja": "Y %s X 完了"},
    "exec_endp": {"de": "Y %s X fertig: %s", "en": "Y %s X done: %s",
                  "ja": "Y %s X 完了: %s"},
    "lab_down": {"de": "Taste %s gedrückt (aus dem Tastenpuffer)", "en": "key %s pressed (from the key buffer)",
                 "ja": "キー %s を押す（キーバッファから）"},
    "lab_up": {"de": "Taste %s losgelassen", "en": "key %s released",
               "ja": "キー %s を離す"},
}


OPNAME = {1: "+", 2: "-", 3: "x", 4: "/"}
KEYNAME = {"*": "x"}


class Calc8Trace:
    SIZE = 1000

    def __init__(self, board, symbols):
        self.board = board
        self.cpu = board.cpu
        self.lines = deque(maxlen=self.SIZE)
        self.seq = 0
        self.fine = False           # log every column separately (low speed)
        self.hooks = {}
        self._in_key = None         # cycle in which key handling started
        self._exec = None           # running calculation: [start cycle, operation, counter]
        self._first = True
        self.debn = symbols.get("DEBN", 4)      # reload value of the debounce counter
        self._dupd = None                        # running display refresh: [start cycle, digits]
        table = {
            "MAIN": self._main, "SCAN2": self._column, "NOKEY": self._nokey, "KEYDN": self._keydn,
            "KEY": self._key, "DIGSH": self._digit, "OPER": self._oper, "CLEAR": self._clear,
            "EXEC": self._exec_begin, "OPER2": self._exec_end, "ERROR": self._error,
            "PREP": lambda: self._count("PREP"), "BADD": lambda: self._count("BADD"),
            "BSUB": lambda: self._count("BSUB"), "COPY": lambda: self._count("COPY"),
            "NORM": lambda: self._count("NORM"),
            "KNEXT": self._kcolumn, "DUPD": self._dupd_begin, "DWRT": self._dupd_write,
            "DEND": self._dupd_end, "SCPOS": self._position, "UPD7": self._upd_begin,
            "UPDX": self._upd_end, "FTERR": self._error, "FMERR": self._error,
            "SHL": lambda: self._count("SHL"), "SHR": lambda: self._count("SHR"),
            "FADD": lambda: self._count("FADD"), "FMUL": lambda: self._count("FMUL"),
            "FDIV": lambda: self._count("FDIV"),
        }
        self.calc7 = "SCAN7" in symbols
        self._upd = None
        for name, fn in table.items():
            if name in symbols:
                self.hooks[symbols[name]] = fn

    # ---- lines ----------------------------------------------------------
    def add(self, block, key, args=(), cycles=None, kind=None):
        """New line from message key and values; with kind, similar
        lines in a row are merged."""
        if self._first:
            self._first = False
            self.add("START", "start")
        args = list(args)
        tpl = MSG.get(key)              # unknown key: free text, used as is
        text = (tpl["en"] % tuple(args) if args else tpl["en"]) if tpl else key
        if not tpl:
            key = None
        now = self.cpu.cycles
        last = self.lines[-1] if self.lines else None
        if kind and last and last.get("k") == kind:
            last["x"] += 1
            last["d"] = now - last["c"]
            last["m"] = text
            last["mk"] = key
            last["ma"] = args
            last["v"] += 1
            return
        self.seq += 1
        line = {"n": self.seq, "c": now, "b": block, "m": text, "mk": key, "ma": args,
                "d": cycles, "x": 1, "v": 0}
        if kind:
            line["k"] = kind
            line["d"] = 0
        self.lines.append(line)

    def since(self, n):
        """Lines numbered > n; always the newest line, because it may still change."""
        out = [l for l in self.lines if l["n"] > n]
        if not out and self.lines:
            out = [self.lines[-1]]
        return out

    def clear(self):
        self.lines.clear()

    # ---- program labels -------------------------------------------------
    def _main(self):
        if self._in_key is not None:
            self.add("TASTE", "key_done", (), self.cpu.cycles - self._in_key)
            self._in_key = None

    def _column(self):
        if self.fine:
            col = self.cpu.r[1]
            rows = self.board.last_rows
            self.add("SPALTE", "col8k" if rows else "col8", (col, col, self.board.bus, format(rows, "04b")))

    def _kcolumn(self):
        if self.fine:
            rows = self.board.last_rows
            self.add("SPALTE", "kcolk" if rows else "kcol", (self.cpu.r[1], format(rows, "04b")))

    def _dupd_begin(self):
        self._dupd = [self.cpu.cycles, []]
        if self.fine:
            self.add("ANZEIGE", "dupd_begin")

    def _dupd_write(self):
        if self._dupd is not None:
            self._dupd[1].append(self.cpu.r[1])
            if self.fine:
                self.add("ANZEIGE", "dupd_write", (self.cpu.r[1], self.cpu.r[1], self.cpu.acc))

    def _dupd_end(self):
        if self._dupd is None:
            return
        start, digits = self._dupd
        self._dupd = None
        self.add("ANZEIGE", "dupd_end", (len(digits),), self.cpu.cycles - start)

    def _position(self):
        if self.fine:
            i = self.cpu.r[3]
            code = self.cpu.r[1]
            ch = "0123456789 -Ero "[code]
            dp = "." if self.cpu.r[14] & 8 else ""
            rows = self.board.last_rows
            shown = (ch.strip() or " ") + dp
            if i < 5:
                self.add("MULTIPLEX", "posck" if rows else "posc", (i, i, shown, i, format(rows, "04b")))
            else:
                self.add("MULTIPLEX", "pos", (i, i, shown))

    def _upd_begin(self):
        if self._exec:
            self._exec_end()            # error: CALC7 jumps past OPER2
        self._upd = self.cpu.cycles

    def _upd_end(self):
        if self._upd is None:
            return
        ram = self.cpu.ram
        codes = [ram[0x50 + i] for i in range(9)]
        dp = ram[0x59]
        text = ""
        for i in range(8, -1, -1):
            text += "0123456789 -Ero "[codes[i]]
            if i == dp:
                text += "."
        self.add("ANZEIGE", "buf", (text,), self.cpu.cycles - self._upd)
        self._upd = None

    def _nokey(self):
        n = self.cpu.r[9]
        if n:
            self.add("ENTPRELLEN", "deb0" if n == 1 else "deb", (n, n - 1))
        elif not self.fine:
            self.add("ABTASTUNG", "idle", kind="idle")
        else:
            self.add("ABTASTUNG", "idle_fine")

    def _keyname(self):
        code = self.cpu.r[10]
        if self.calc7 and self.cpu.r[11] == 2:
            code += 16
        keys = self.board.keys_text
        ch = keys[code] if code < len(keys) else "?"
        return code, {"*": "x", "E": "CE"}.get(ch, ch)

    def _keydn(self):
        code, name = self._keyname()
        if self.cpu.r[9]:
            self.add("ENTPRELLEN", "held", (name, self.debn), kind="held%d" % code)
        else:
            self.add("TASTE", "keydn", (name, code >> 2, code & 3))

    def _key(self):
        self._in_key = self.cpu.cycles

    def _digit(self):
        self.add("ZIFFER", "digit", (self.cpu.r[10],))

    def _oper(self):
        self.add("RECHENTASTE", "oper", ("+-x/="[self.cpu.acc] if self.cpu.acc < 5 else "?",))

    def _clear(self):
        self.add("LÖSCHEN", "clear")

    def _exec_begin(self):
        op = OPNAME.get(self.cpu.stat[12], "?")
        self._exec = [self.cpu.cycles, op, {}]
        self.add("RECHNUNG", "exec_begin", (op,))

    def _count(self, name):
        if self._exec:
            c = self._exec[2]
            c[name] = c.get(name, 0) + 1

    def _error(self):
        self.add("FEHLER", "error")

    def _exec_end(self):
        if not self._exec:
            return
        start, op, counts = self._exec
        self._exec = None
        parts = ", ".join("%d x %s" % (v, k) if v > 1 else k for k, v in counts.items())
        if parts:
            self.add("RECHNUNG", "exec_endp", (op, parts), self.cpu.cycles - start)
        else:
            self.add("RECHNUNG", "exec_end", (op,), self.cpu.cycles - start)

    # ---- run with log (script mode) ----------------------------------------
    def run_cycles(self, n):
        cpu, hooks = self.cpu, self.hooks
        end = cpu.cycles + n
        while cpu.cycles < end:
            h = hooks.get(cpu.addr[cpu.sp])
            if h:
                h()
            cpu.step()

    @staticmethod
    def text(line):
        """One line as text: original time, block, message, duration."""
        t = line["c"] / 92500.0
        dur = ""
        if line["d"]:
            dur = "%6d cy = %7.1f ms" % (line["d"], line["d"] * 8000.0 / 740000.0)
        times = " (%d x)" % line["x"] if line["x"] > 1 else ""
        return "%9.3f s  %-11s %-58s %s" % (t, BLOCK.get(line["b"], {}).get("en", line["b"]), line["m"] + times, dur)
