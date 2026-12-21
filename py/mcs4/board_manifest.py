# MCS4-Twin - board manifests: a machine-readable description of an MCS-4 board, and its analyzer
# Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# A manifest (boards/*.board.json, format "mcs4-board/1") names the firmware, the chips with their
# port wiring, the peripherals and a few test cases. The format is described in docs/BOARD_MANIFEST.md.
#
# The analyzer does not guess hardware from code. It checks the manifest against what the firmware
# really does:
#   1. structure: format, unique ids, chip types, every wiring target exists
#   2. static:    the firmware assembles for the declared CPU, every ROM page in use has a declared
#                 4001, the image fits the declared ROM, subroutine depth within the CPU's stack
#   3. dynamic:   the firmware runs the test cases in the twin; every port and RAM chip it touches
#                 must be declared, with the right direction; declared but unused ports are warnings
#   4. tests:     the display after each key sequence must equal the expected text (or one of a list);
#                 ~N in a sequence lets N milliseconds pass without a key
#   Acceptance:   acceptance() runs a person's own test cases (format mcs4-accept/1) against a design,
#                 the same way, but kept apart from the manifest: a designer never shows them to the model.
# Steps 3 and 4 need a board model. In this release the twin has four: calc8, calc8s, calc7 and
# busicom141pf (the original 141-PF ROM with printer drum; its reading is the last printed line).
# A manifest with another model is checked in neutral mode: the firmware runs without peripherals,
# port and RAM use are still recorded, the display tests are skipped and reported as such.
import json
import os
import re

from .asm import assemble_file, AsmError
from . import board_calc7, board_calc8
from .board_calc7 import Calc7Board
from .board_calc8 import Calc8Board
from . import board_141pf
from .board_141pf import Busicom141PF
from . import board_calc10e
from .board_calc10e import Calc10EBoard
from .cpu import MCS4
from .load import LoadMeter, idle_ranges

FORMAT = "mcs4-board/1"
CHIP_TYPES = {"4001", "4002", "4003", "4004", "4040"}
MODELS = ("calc8", "calc8s", "calc7", "busicom141pf", "calc10e", "calc10sc")
STACK = {"4004": 3, "4040": 7}
NEUTRAL_CYCLES = 50000


class Report:
    """Findings of one analysis: errors fail, warnings inform, notes explain."""

    def __init__(self, name):
        self.name = name
        self.errors, self.warnings, self.notes = [], [], []
        self.facts = {}

    def error(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)

    def note(self, msg):
        self.notes.append(msg)

    @property
    def ok(self):
        return not self.errors

    def as_dict(self):
        return {"name": self.name, "ok": self.ok, "errors": self.errors, "warnings": self.warnings,
                "notes": self.notes, "facts": self.facts}

    def text(self):
        out = ["%s: %s" % (self.name, "PASSED" if self.ok else "FAILED (%d errors)" % len(self.errors))]
        for k, v in self.facts.items():
            out.append("  %-18s %s" % (k, v))
        out += ["  ERROR   " + m for m in self.errors]
        out += ["  warning " + m for m in self.warnings]
        out += ["  note    " + m for m in self.notes]
        return "\n".join(out)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---- 1. structure ------------------------------------------------------------
def check_structure(m, rep):
    if m.get("format") != FORMAT:
        rep.error("format must be %r" % FORMAT)
    for key in ("name", "firmware", "cpu", "chips"):
        if key not in m:
            rep.error("missing field %r" % key)
    if m.get("cpu") not in ("4004", "4040"):
        rep.error("cpu must be 4004 or 4040")
    ids = set()
    for c in m.get("chips", []) + m.get("peripherals", []):
        cid = c.get("id")
        if not cid:
            rep.error("chip or peripheral without id")
        elif cid in ids:
            rep.error("id %s used twice" % cid)
        ids.add(cid)
    for c in m.get("chips", []):
        if c.get("type") not in CHIP_TYPES:
            rep.error("%s: unknown chip type %r" % (c.get("id"), c.get("type")))
        port = c.get("port")
        if port is not None:
            if port.get("dir") not in ("in", "out"):
                rep.error("%s: port dir must be in or out" % c["id"])
            if len(port.get("bits", [])) != 4:
                rep.error("%s: a port has exactly four bits" % c["id"])
    # every wiring target names an existing chip or peripheral
    for target in _targets(m):
        if target.split(".")[0] not in ids:
            rep.error("wiring target %s: no chip or peripheral %s" % (target, target.split(".")[0]))


def _targets(m):
    for c in m.get("chips", []):
        for bit in (c.get("port") or {}).get("bits", []):
            if bit:
                yield bit
        for outs in c.get("outputs", {}).values():
            yield from outs
    for p in m.get("peripherals", []):
        for v in p.get("latch_inputs", {}).values():
            yield v
        for v in p.get("inputs", {}).values():
            yield v
    if isinstance(m.get("test_pin"), str):
        yield m["test_pin"]


def _declared(m):
    roms = {c["index"]: c for c in m.get("chips", []) if c.get("type") == "4001"}
    rams = {(c.get("bank", 0), c["index"]): c for c in m.get("chips", []) if c.get("type") == "4002"}
    return roms, rams


# ---- 2. static ---------------------------------------------------------------
def check_static(m, root, rep):
    path = os.path.join(root, m.get("firmware", ""))
    try:
        a = assemble_file(path, m.get("defines"))       # "defines": {"SCI": 1} - an EQU of the source overridden
    except AsmError as e:
        rep.error("firmware does not assemble: %s" % e)
        return None
    except OSError as e:
        rep.error("firmware not found: %s" % e)
        return None
    if str(a.cpu) != m.get("cpu"):
        rep.error("firmware is written for CPU %s, manifest says %s" % (a.cpu, m.get("cpu")))
    roms, _ = _declared(m)
    pages = sorted({addr >> 8 for addr in a.image})
    rep.facts["ROM bytes"] = "%d in pages %s" % (len(a.image), ", ".join(str(p) for p in pages))
    rep.facts["ROM declared"] = "%d x 4001 = %d bytes" % (len(roms), 256 * len(roms))
    for p in pages:
        if p not in roms:
            rep.error("program uses ROM page %d, but no 4001 with index %d is declared" % (p, p))
    for i in roms:
        if i not in pages:
            rep.warn("4001 index %d is declared but holds no program (port only?)" % i)
    return a


# ---- 3. dynamic --------------------------------------------------------------
POWER_ON_CYCLES = 2000          # start-up before the first key of every test
SETTLE_CYCLES = 3000            # after the last key, before the display is read
QUIET_CYCLES = 20000            # run without tests, so that port use is still seen
CYCLE_US = 10.8                 # one machine cycle at 740 kHz
WAIT_MAX_MS = 60000             # longest wait in a test sequence
_TOKEN = re.compile(r"~(\d+)|\[([^\]]+)\]|(\S)")


def _keys_of(model):
    if model == "busicom141pf":
        return " ".join(board_141pf.KEYMAP)
    if model == "calc10e":
        return " ".join(board_calc10e.KEYS)
    if model == "calc10sc":
        return " ".join(k for k in board_calc10e.KEYS_SC if k)
    return board_calc7.KEYS if model == "calc7" else board_calc8.KEYS


def _key_ok(model, key):
    if model in ("calc10e", "calc10sc"):
        try:
            from .board_calc10e import KEYS as _K, KEYS_SC as _KS
            if model == "calc10sc":
                _K = [k for k in _KS if k]
            Calc10EBoard.key_index(type("K", (), {"keynames": _K})(), key)
            return True
        except ValueError:
            return False
    if model == "busicom141pf":
        try:
            Busicom141PF.key_name(key)
            return True
        except KeyError:
            return False
    return len(key) == 1 and key.upper() in _keys_of(model)


def _bad_sequence(model, keys):
    """None if the sequence is valid for the model, else the reason."""
    if not isinstance(keys, str):
        return "keys must be a text"
    for wait, name, key in _TOKEN.findall(keys):
        key = name or key
        if wait and int(wait) > WAIT_MAX_MS:
            return "wait ~%s longer than %d ms" % (wait, WAIT_MAX_MS)
        if key and not _key_ok(model, key):
            return "key %r does not exist on %s (keys: %s)" % (key, model, _keys_of(model))
    return None


def _type(board, keys):
    for wait, name, key in _TOKEN.findall(keys):
        if wait:
            _cycles(board, int(round(int(wait) * 1000 / CYCLE_US)))
        else:
            board.press(name or key)


def _cycles(board, n):
    """Runs n machine cycles; boards with time-driven inputs (the 141-PF drum) step themselves."""
    if hasattr(board, "run_cycles"):
        board.run_cycles(n)
    else:
        board.cpu.run_cycles(n)


def test_procedure():
    """How the analyzer runs test cases, as text for the designer prompt and the docs (numbers from the code)."""
    us = lambda c: "%d ms" % round(c * 10.8 / 1000)       # noqa: E731  machine cycle 10.8 us at 740 kHz
    return "\n".join([
        "- Every test case starts on a freshly powered-on board: CPU reset, all latches off, and in the "
        "twin the RAM starts at zero. Nothing carries over from one test case to the next, so a test never "
        "needs a clear key just to undo an earlier test. Real 4002 chips do not promise zero after power-on: "
        "the firmware should clear the RAM it uses.",
        "- After power-on the firmware runs %d machine cycles (%s) before the first key." % (POWER_ON_CYCLES, us(POWER_ON_CYCLES)),
        "- Each key of the sequence is held down for %d machine cycles (%s) and then released. The firmware "
        "therefore sees the same key in many scans: it must act once per press, on the change from released "
        "to pressed, and wait for release (or debounce) before it accepts the next key." % (board_calc8.HOLD_CYCLES, us(board_calc8.HOLD_CYCLES)),
        "- After release the twin waits %d cycles (%s) after a digit key (on calc7 also the decimal point) "
        "and %d cycles (%s) after any other key, so that a calculation can finish."
        % (board_calc8.IDLE_DIGIT, us(board_calc8.IDLE_DIGIT), board_calc8.IDLE_OPER, us(board_calc8.IDLE_OPER)),
        "- After the last key, %d more cycles, then the display is read and compared as text." % SETTLE_CYCLES,
        "- Key names in sequences: calc8 and calc8s `%s` (position = key code), calc7 `%s` (E = clear entry). "
        "Blanks in a sequence are ignored." % (board_calc8.KEYS, board_calc7.KEYS),
        "- `~N` in a sequence lets N milliseconds pass with no key pressed (at most %d), for designs that "
        "depend on time, e.g. `0~1000` presses key 0 and then lets one second pass. One machine cycle is "
        "%.1f us; the twin is exact to the cycle, so time measured by a firmware loop is exactly reproducible, "
        "but the key hold times and pauses above add to every interval." % (WAIT_MAX_MS, CYCLE_US),
        "- `expect` is the display text, or a list of texts of which any one passes, for results that "
        "depend on the exact moment of a key (e.g. `[\"00000010\", \"00000011\"]`).",
    ])


class _Probe:
    """Records every I/O instruction of the CPUs it is attached to: ROM ports, RAM ports, RAM data."""

    def __init__(self):
        self.rom_out, self.rom_in, self.ram_out, self.ram_data = set(), set(), set(), set()

    def attach(self, cpu):
        original = cpu._io

        def io(opa, cpu=cpu, original=original):
            if opa == 0x2:
                self.rom_out.add(cpu.src >> 4)
            elif opa == 0xA:
                self.rom_in.add(cpu.src >> 4)
            elif opa == 0x1:
                self.ram_out.add((cpu.cm, cpu.src >> 6))
            elif opa != 0x3:                      # WPM goes to program memory, not to a 4002
                self.ram_data.add((cpu.cm, cpu.src >> 6))
            return original(opa)
        cpu._io = io


def _board(model, a, cpu_model, switches=None):
    if model == "busicom141pf":
        sw = switches or {}
        return Busicom141PF(a.binary(), cpu_model, dp=sw.get("dp", 0), rounding=sw.get("rounding", "FL"))
    if model == "calc7":
        return Calc7Board(a.binary(), cpu_model)
    if model in ("calc10e", "calc10sc"):
        sc = model == "calc10sc"
        b = Calc10EBoard(a.binary(), cpu_model, board_calc10e.IDLE_OPER_SC if sc else board_calc10e.IDLE_OPER,
                         keys=board_calc10e.KEYS_SC if sc else None)
        b.switch = 1 if (switches or {}).get("ten") else 0
        return b
    return Calc8Board(a.binary(), cpu_model, variant=model)


def _reading(model, board):
    if model == "busicom141pf":
        lines = [l for l in board.paper + [board.line] if l.text().strip()]
        return " ".join(lines[-1].text().split()) if lines else ""
    return board.value() if model in ("calc7", "calc10e", "calc10sc") else board.display().strip()


def _run(model, a, cpu_model, keys, probe=None, settle=SETTLE_CYCLES, switches=None):
    """One test case on a freshly powered-on board; returns the board after the sequence."""
    board = _board(model, a, cpu_model, switches)
    if probe:
        probe.attach(board.cpu)
    if model == "busicom141pf":
        board.power_on()            # two drum revolutions, then back in the main loop
        _type(board, keys)
        board.settle()              # printing finished, lamps written
        return board
    board.cpu.run_cycles(POWER_ON_CYCLES)
    _type(board, keys)
    board.cpu.run_cycles(settle)
    return board


def _passes(got, want):
    return got == want or (isinstance(want, list) and got in want)


def check_dynamic(m, a, rep):
    model = m.get("model")
    cpu_model = int(m.get("cpu", "4004"))
    tests = m.get("tests", [])
    if model in MODELS:
        probe = _Probe()
        depth = 0
        passed = 0
        for t in tests or [{"keys": "", "expect": None}]:
            bad = _bad_sequence(model, t.get("keys"))
            if bad:
                rep.error("test %r: %s" % (t.get("keys"), bad))
                continue
            board = _run(model, a, cpu_model, t["keys"], probe, SETTLE_CYCLES if tests else QUIET_CYCLES,
                         t.get("switches"))
            depth = max(depth, board.cpu.max_depth)
            if not tests:
                break
            got = _reading(model, board)
            want = t.get("expect")
            red_ok = True
            if "red" in t and model == "busicom141pf":
                lines = [l for l in board.paper if l.text().strip()]
                red_ok = bool(lines) and lines[-1].red == bool(t["red"])
            if _passes(got, want) and red_ok:
                passed += 1
            elif not red_ok:
                rep.error("test %s: printed %r, but %s" % (t["keys"], got, "not in red" if t["red"] else "in red"))
            else:
                rep.error("test %s: display %r, expected %r (each test starts from power-on)" % (t["keys"], got, t["expect"]))
        rep.facts["tests"] = "%d of %d passed on board model %s" % (passed, len(tests), model)
    else:
        cpu = MCS4(a.binary(), cpu_model)
        probe = _Probe()
        probe.attach(cpu)
        cpu.run_cycles(NEUTRAL_CYCLES)
        depth = cpu.max_depth
        rep.facts["tests"] = "%d skipped (neutral mode)" % len(tests)
        rep.note("model %r has no board in the twin yet; the firmware ran %d cycles without peripherals, "
                 "so port and RAM use only cover the start-up path" % (model, NEUTRAL_CYCLES))
    limit = STACK[m.get("cpu", "4004")]
    if m.get("stack") == "circular":
        # the firmware leaves subroutines by jumping and relies on the 4004's circular address
        # stack (the 141-PF does); calls minus returns is then no measure of nesting
        rep.facts["stack depth"] = "not checked (manifest: circular stack, %d calls without return seen)" % depth
    else:
        rep.facts["stack depth"] = "%d of %d" % (depth, limit)
    if depth > limit and m.get("stack") != "circular":
        rep.error("subroutine depth %d exceeds the %d levels of the %s" % (depth, limit, m.get("cpu")))

    roms, rams = _declared(m)
    for chip in sorted(probe.rom_out):
        port = (roms.get(chip) or {}).get("port")
        if chip not in roms:
            rep.error("firmware writes the port of ROM %d (WRR), but no 4001 with index %d is declared" % (chip, chip))
        elif port and port.get("dir") == "in" and port.get("writes_ignored"):
            rep.note("firmware writes the input port of ROM %d (WRR); the manifest declares that the "
                     "4001 ignores it (input by mask option)" % chip)
        elif not port or port.get("dir") != "out":
            rep.error("firmware writes the port of ROM %d (WRR), but it is not declared as output" % chip)
    for chip in sorted(probe.rom_in):
        port = (roms.get(chip) or {}).get("port")
        if chip not in roms:
            rep.error("firmware reads the port of ROM %d (RDR), but no 4001 with index %d is declared" % (chip, chip))
        elif not port or port.get("dir") != "in":
            rep.error("firmware reads the port of ROM %d (RDR), but it is not declared as input" % chip)
    for key in sorted(probe.ram_out):
        port = (rams.get(key) or {}).get("port")
        if key not in rams:
            rep.error("firmware writes the port of RAM bank %d chip %d (WMP), but no such 4002 is declared" % key)
        elif not port or port.get("dir") != "out":
            rep.error("firmware writes the port of RAM bank %d chip %d (WMP), but it is not declared as output" % key)
    for key in sorted(probe.ram_data):
        if key not in rams:
            rep.error("firmware uses RAM bank %d chip %d, but no such 4002 is declared" % key)
    for i, c in sorted(roms.items()):
        port = c.get("port")
        if port and i not in probe.rom_out | probe.rom_in:
            rep.warn("port of %s is declared but never used" % c["id"])
    for key, c in sorted(rams.items()):
        if c.get("port") and key not in probe.ram_out:
            rep.warn("port of %s is declared but never used" % c["id"])
        if key not in probe.ram_data | probe.ram_out:
            rep.warn("%s is declared but never used" % c["id"])
    rep.facts["ports used"] = "ROM out %s, ROM in %s, RAM out %s" % (
        sorted(probe.rom_out), sorted(probe.rom_in), sorted("%d/%d" % k for k in probe.ram_out))


def analyze(path_or_manifest, root):
    """Analyzes one manifest. root is the repository folder (paths in the manifest are relative to it)."""
    m = load(path_or_manifest) if isinstance(path_or_manifest, str) else path_or_manifest
    rep = Report(m.get("name", "?"))
    check_structure(m, rep)
    if rep.errors:
        return rep
    a = check_static(m, root, rep)
    if a is not None:
        check_dynamic(m, a, rep)
        check_idle(m, a, rep)
    return rep


# ---- 5. load meter: the declared scan loop -------------------------------------------------------
IDLE_CHECK_CYCLES = 30000


def check_idle(m, a, rep):
    """idle_loop (optional): the labels exist, and without a key the firmware stays inside the loop -
    not one busy cycle after power-on. Then every key sets off exactly one job."""
    labels = m.get("idle_loop")
    if not labels:
        rep.note("no idle_loop declared: the load meter (busy cycles, calculation jobs) is off for this board")
        return
    try:
        ranges = idle_ranges(a.symbols, labels)
    except (ValueError, TypeError) as e:
        rep.error(str(e))
        return
    rep.facts["idle loop"] = ", ".join("%s..%s = %03XH-%03XH" % (lo, hi, r[0], r[1] - 1)
                                       for (lo, hi), r in zip(labels, ranges))
    model = m.get("model")
    if model not in MODELS:
        return
    board = _board(model, a, int(m.get("cpu", "4004")))
    meter = LoadMeter(ranges)
    board.cpu.meter = meter
    _cycles(board, POWER_ON_CYCLES + SETTLE_CYCLES)
    if model == "busicom141pf":
        board.power_on()
    busy0 = meter.busy
    _cycles(board, IDLE_CHECK_CYCLES)
    if meter.busy != busy0:
        rep.error("idle_loop: without a key the firmware leaves the declared loop (%d busy cycles in %d) - "
                  "a routine the loop calls lies outside it" % (meter.busy - busy0, IDLE_CHECK_CYCLES))


# ---- acceptance: a person's own test cases, kept apart from the manifest -------------------------
ACCEPT_FORMAT = "mcs4-accept/1"


def load_acceptance(path_or_dict):
    """Reads and checks an acceptance file; returns (dict, problems)."""
    try:
        acc = load(path_or_dict) if isinstance(path_or_dict, str) else path_or_dict
    except (OSError, ValueError) as e:
        return None, ["acceptance file not readable: %s" % e]
    problems = []
    if not isinstance(acc, dict) or acc.get("format") != ACCEPT_FORMAT:
        return None, ["acceptance file: \"format\" must be \"%s\"" % ACCEPT_FORMAT]
    tests = acc.get("tests")
    if not isinstance(tests, list) or not tests:
        problems.append("acceptance file: \"tests\" must be a non-empty list")
    else:
        for i, t in enumerate(tests):
            if not isinstance(t, dict) or not isinstance(t.get("keys"), str) or not (
                    isinstance(t.get("expect"), str) or (isinstance(t.get("expect"), list) and t["expect"]
                                                        and all(isinstance(x, str) for x in t["expect"]))):
                problems.append("acceptance test %d: needs \"keys\" (text) and \"expect\" (text or list of texts)" % (i + 1))
    if acc.get("model") is not None and acc["model"] not in MODELS:
        problems.append("acceptance file: model %r has no board in the twin" % acc["model"])
    return acc, problems


def acceptance(path_or_manifest, path_or_acceptance, root):
    """Runs acceptance tests against the design of a manifest. Returns a Report; rep.results holds one
    dict per test: keys, expect, got, ok, note."""
    m = load(path_or_manifest) if isinstance(path_or_manifest, str) else path_or_manifest
    rep = Report("ACCEPTANCE %s" % m.get("name", "?"))
    rep.results = []
    acc, problems = load_acceptance(path_or_acceptance)
    for p in problems:
        rep.error(p)
    if rep.errors:
        return rep
    if acc.get("title"):
        rep.facts["acceptance"] = acc["title"]
    model = m.get("model")
    if model not in MODELS:
        rep.error("the design uses model %r, which has no board in the twin: acceptance tests cannot run" % model)
        return rep
    if acc.get("model") and acc["model"] != model:
        rep.error("the acceptance tests are for model %s, the design is for %s" % (acc["model"], model))
        return rep
    try:
        a = assemble_file(os.path.join(root, m.get("firmware", "")), m.get("defines"))
    except (AsmError, OSError) as e:
        rep.error("firmware: %s" % e)
        return rep
    cpu_model = int(m.get("cpu", "4004"))
    passed = 0
    for t in acc["tests"]:
        bad = _bad_sequence(model, t["keys"])
        if bad:
            rep.error("acceptance test %r: %s" % (t["keys"], bad))
            rep.results.append({"keys": t["keys"], "expect": t["expect"], "got": None, "ok": False, "note": t.get("note", "")})
            continue
        got = _reading(model, _run(model, a, cpu_model, t["keys"], switches=t.get("switches")))
        ok = _passes(got, t["expect"])
        passed += ok
        rep.results.append({"keys": t["keys"], "expect": t["expect"], "got": got, "ok": ok, "note": t.get("note", "")})
        if not ok:
            rep.error("acceptance %s%s: display %r, expected %r"
                      % (t["keys"], " (%s)" % t["note"] if t.get("note") else "", got, t["expect"]))
    rep.facts["tests"] = "%d of %d acceptance tests passed on board model %s" % (passed, len(acc["tests"]), model)
    return rep
