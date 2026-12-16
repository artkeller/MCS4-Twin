# MCS4-Twin - the 141-PF in the browser: web/mcs4_141.js (4004 board and native VM) against the Python models
# Version: P1V3R15 | Magic: MCS4TWIN-P1V3R15-20261217 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Runs tests/demo141_check.mjs in node (skipped with a note if node is missing): every case on the JS 4004
# board and on the JS VM; the tapes (text and red) and the lamps must equal the Python 4004 board, and the
# JS 4004 and the JS VM must have the same state before every pseudo instruction (what demo.html shows).
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4.board_141pf import Busicom141PF   # noqa: E402
from mcs4 import demo141                     # noqa: E402
from mcs4 import hosttools                   # noqa: E402

fails = 0
if open(demo141.path(), encoding="utf-8").read() != demo141.module():
    print("FAIL web/demo141_data.js is not up to date - run: (cd py && python3 -m mcs4.demo141)")
    fails += 1
if open(demo141.bundle_path(), encoding="utf-8").read() != demo141.bundle():
    print("FAIL web/mcs4_141_bundle.js is not up to date - run: (cd py && python3 -m mcs4.demo141)")
    fails += 1
node = hosttools.node()          # also finds a Node.js just installed by winget (PATH of a new window)
if not node:
    print("Browser engines: FAILED - Node.js not found (build.sh / build.cmd install it; or nodejs.org)")
    sys.exit(1)
ROM = open(os.path.join(ROOT, "rom", "busicom141pf.bin"), "rb").read()
CASES = [(0, "FL", "12.3*4.56="), (2, "5/4", "12.3*4.56="), (2, "IN", "40/6="), (3, "IN", "15.3+56.789-3.456+="),
         (0, "FL", "123/6/.789="), (8, "FL", "2[SQRT]"), (0, "FL", "5[M+]3[M+][RM]"), (0, "FL", "10/3=[EX][DIAMOND]"),
         (2, "IN", "1[DIAMOND]1+2+3+[DIAMOND]"), (0, "FL", "12345*2%"), (8, "FL", "1234567[M+]"),
         (2, "FL", "1/3=[M+]1/3=[M+]1/3=[M+][RM]"), (0, "FL", "7/0=[C]1+1="), (2, "5/4", "9[CE]8[EX]7=[C]")]
res = json.loads(subprocess.check_output([node, os.path.join(HERE, "demo141_check.mjs"), json.dumps(CASES)]).decode())
steps = 0
for (dp, rnd, keys), r in zip(CASES, res):
    b = Busicom141PF(ROM, dp=dp, rounding=rnd)
    b.power_on()
    b.type(keys)
    py = [[l.text(), l.red] for l in b.paper if l.text().strip()]
    if r["board"] != py or r["lamps"] != b.lamps:
        fails += 1
        print("MISMATCH JS 4004 %r\n  py %s\n  js %s" % (keys, py, r["board"]))
    if not r["same"]:
        fails += 1
        print("MISMATCH JS states %r: the 4004 and the VM differ before a pseudo instruction" % keys)
    steps += r["fetches"]
    if r["vm"] != py or r["vmlamps"] != b.lamps:
        fails += 1
        print("MISMATCH JS VM %r\n  py %s\n  js %s" % (keys, py, r["vm"]))
print("Browser engines: %s" % ("FAILED: %d" % fails if fails else
      "%d cases - JS 4004 and JS VM print the same tapes and lamps as the Python 4004, "
      "the same state before each of %d pseudo instructions (the proof of demo.html)" % (len(CASES), steps)))
sys.exit(1 if fails else 0)
