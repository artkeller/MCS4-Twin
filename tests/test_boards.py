# MCS4-Twin - board manifests: the six manifests pass, broken manifests fail with the right findings
# Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
import copy
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4 import board_manifest as bm        # noqa: E402

fails = 0


def check(name, got, want):
    global fails
    if got != want:
        fails += 1
        print("FAIL %-48s got %r, want %r" % (name, got, want))


paths = sorted(glob.glob(os.path.join(ROOT, "boards", "*.board.json")))
check("six manifests", [os.path.basename(p) for p in paths],
      ["busicom141pf.board.json", "calc10e.board.json", "calc10sc.board.json", "calc7.board.json", "calc8.board.json", "calc8s.board.json"])
for p in paths:
    rep = bm.analyze(p, ROOT)
    check("%s passes" % os.path.basename(p), (rep.ok, rep.errors), (True, []))
    check("%s runs all tests" % os.path.basename(p), "passed on board model" in rep.facts.get("tests", ""), True)

base = bm.load(os.path.join(ROOT, "boards", "calc7.board.json"))


def errors_of(change):
    m = copy.deepcopy(base)
    change(m)
    return " | ".join(bm.analyze(m, ROOT).errors)


check("missing 4001 for a ROM page", "ROM page 6" in errors_of(
    lambda m: m.update(chips=[c for c in m["chips"] if c["id"] != "ROM6"])), True)
check("input declared as output", "not declared as input" in errors_of(
    lambda m: m["chips"][1]["port"].update(dir="out")), True)
check("missing 4002", "RAM bank 0 chip 1" in errors_of(
    lambda m: m.update(chips=[c for c in m["chips"] if c["id"] != "RAM1"])), True)
check("wrong expected display", "test C1/3*3=" in errors_of(
    lambda m: m["tests"][0].update(expect="0.9999999")), True)
check("wiring to a missing peripheral", "no chip or peripheral KEYS" in errors_of(
    lambda m: m.update(peripherals=[p for p in m["peripherals"] if p["id"] != "KEYS"])), True)
check("wrong CPU", "written for CPU 4004" in errors_of(lambda m: m.update(cpu="4040")), True)
neutral = copy.deepcopy(base)
neutral["model"] = "calc99"
rep = bm.analyze(neutral, ROOT)
check("unknown model runs in neutral mode", (rep.ok, "skipped" in rep.facts["tests"]), (True, True))

# every test case starts from power-on: no clear key needed, nothing carries over
with open(os.path.join(ROOT, "boards", "calc8.board.json"), encoding="utf-8") as f:
    c8 = json.load(f)
c8["tests"] = [{"keys": "12", "expect": "00000012"}, {"keys": "3", "expect": "00000003"},
               {"keys": "5+", "expect": "00000005"}, {"keys": "4", "expect": "00000004"}]
rep = bm.analyze(c8, ROOT)
check("tests independent of each other", (rep.ok, rep.facts["tests"]), (True, "4 of 4 passed on board model calc8"))
c8["tests"] = []
rep = bm.analyze(c8, ROOT)
check("no tests: ports still seen", (rep.facts["tests"], "never used" in " ".join(rep.warnings)), ("0 of 0 passed on board model calc8", False))
check("test procedure from the code", ("4000 machine cycles" in bm.test_procedure(), "power-on" in bm.test_procedure()), (True, True))

# waits in a sequence, a list of accepted displays, invalid sequences
c8["tests"] = [{"keys": "1~500 2", "expect": "00000012"}, {"keys": "7", "expect": ["00000006", "00000007"]}]
rep = bm.analyze(c8, ROOT)
check("wait and list of accepted displays", (rep.ok, rep.facts["tests"]), (True, "2 of 2 passed on board model calc8"))
c8["tests"] = [{"keys": "12X", "expect": "00000012"}, {"keys": "1~99999", "expect": "00000001"}]
errs = " | ".join(bm.analyze(c8, ROOT).errors)
check("unknown key reported", "key 'X' does not exist on calc8" in errs, True)
check("too long wait reported", "longer than 60000 ms" in errs, True)
from mcs4.board_calc8 import Calc8Board, HOLD_CYCLES, IDLE_DIGIT   # noqa: E402
from mcs4 import asm as _asm                                        # noqa: E402
b = Calc8Board(_asm.assemble_file(os.path.join(ROOT, "asm", "calc8.asm")).binary(), 4004, variant="calc8")
c0 = b.cpu.cycles
bm._type(b, "~1000")
check("~1000 is one second of machine cycles", b.cpu.cycles - c0 in range(92590, 92600), True)
c0 = b.cpu.cycles
bm._type(b, "5")
check("a digit key costs hold plus pause", b.cpu.cycles - c0 in range(HOLD_CYCLES + IDLE_DIGIT, HOLD_CYCLES + IDLE_DIGIT + 10), True)

# acceptance tests against the built-in boards
for name in ("calc8", "calc8s"):
    r = bm.acceptance(os.path.join(ROOT, "boards", name + ".board.json"), os.path.join(ROOT, "acceptance", "calc8.accept.json"), ROOT)
    check("acceptance calc8 tests on %s" % name, (r.ok, r.facts["tests"]), (True, "8 of 8 acceptance tests passed on board model " + name))
r = bm.acceptance(os.path.join(ROOT, "boards", "calc7.board.json"), os.path.join(ROOT, "acceptance", "calc8.accept.json"), ROOT)
check("acceptance catches a different display", (r.ok, "display '42.'" in " ".join(r.errors)), (False, True))
with open(os.path.join(ROOT, "acceptance", "stopwatch.accept.json"), encoding="utf-8") as f:
    sw = json.load(f)
check("stopwatch acceptance file valid", bm.load_acceptance(sw)[1], [])
sw["tests"] = sw["tests"][2:3]                                # the short one: stop, then reset
r = bm.acceptance(os.path.join(ROOT, "boards", "calc8.board.json"), dict(sw, tests=[{"keys": "0~500 0", "expect": "00000005"}]), ROOT)
check("stopwatch acceptance fails on a calculator", r.ok, False)
r = bm.acceptance(os.path.join(ROOT, "boards", "calc7.board.json"), os.path.join(ROOT, "acceptance", "stopwatch.accept.json"), ROOT)
check("acceptance for another model refused", "for model calc8, the design is for calc7" in " ".join(r.errors), True)
r = bm.acceptance(os.path.join(ROOT, "boards", "calc8.board.json"), {"format": "mcs4-accept/1", "tests": [{"keys": "1"}]}, ROOT)
check("acceptance test without expect refused", "needs" in " ".join(r.errors), True)

# ROM comparison
sys.path.insert(0, os.path.join(ROOT, "py"))
import mcs4_romdiff                                  # noqa: E402
A = lambda n: os.path.join(ROOT, "asm", n + ".asm")  # noqa: E731
check("romdiff: identical", mcs4_romdiff.compare(A("calc8"), A("calc8"))["verdict"], "identical")
check("romdiff: calc8s changed from calc8", mcs4_romdiff.compare(A("calc8"), A("calc8s"))["verdict"], "changed")
check("romdiff: calc7 new against calc8", mcs4_romdiff.compare(A("calc8"), A("calc7"))["verdict"], "new")
check("romdiff: closest of calc7 is calc7", mcs4_romdiff.closest(A("calc7"))[0], "calc7")

print("Board manifests: %s" % ("FAILED: %d" % fails if fails else "passed"))
sys.exit(1 if fails else 0)
