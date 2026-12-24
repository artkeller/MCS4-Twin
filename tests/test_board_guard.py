# MCS4-Twin - compiles and runs the PC test of the touch board check (tests/board_guard/test_guard.cpp)
# Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""Same compiler search as the twin comparison (py/mcs4/cxx.py); exit 2 when there is none."""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4 import cxx as cxxmod                # noqa: E402

cxx = cxxmod.find()
if not cxx:
    print("Board check on the PC: " + cxxmod.HINT)
    sys.exit(2)
with tempfile.TemporaryDirectory() as tmp:
    exe = cxx.compile([os.path.join(HERE, "board_guard", "test_guard.cpp")], os.path.join(tmp, "test_guard"),
                      includes=[os.path.join(ROOT, "esp32", "idf", "mcs4_touch_28b", "main")], warnings=True)
    sys.exit(subprocess.call([exe]))
