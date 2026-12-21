# MCS4-Twin - the ESP sketches compiled and run on the PC (Arduino mock, simulated clock)
# Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC
# (C) 2026 Thomas Walloschke, secon trust consult - Apache License 2.0
"""Builds the serial ESP sketches for this PC and checks their displays.
Same compiler search as the twin comparison (py/mcs4/cxx.py); exit 2 when there is none."""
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
    print("ESP sketch on the PC: " + cxxmod.HINT)
    sys.exit(2)
tmp = tempfile.mkdtemp()
mock = os.path.join(ROOT, "tests", "arduino_mock")

exe = cxx.compile([os.path.join(mock, "run_sketch.cpp")], os.path.join(tmp, "sketch_host"),
                  includes=[mock, os.path.join(ROOT, "esp32", "mcs4_calc8_serial")])
out = subprocess.check_output([exe, "12*34="]).decode().replace("\r\n", "\n")
if "[ 00000408]" not in out:
    print("FAIL: the ESP sketch does not give 408")
    print(out)
    sys.exit(1)
print("ESP sketch on the PC (simulated clock): 12*34= gives 408")

exe = cxx.compile([os.path.join(mock, "run_twin_sketch.cpp")], os.path.join(tmp, "twin_sketch_host"),
                  includes=[mock, os.path.join(ROOT, "esp32", "mcs4_twin_serial")])
out = subprocess.check_output([exe, "12*34=#71/3*3=#s5-8="]).decode().replace("\r\n", "\n")
a, b, c = out.find("CALC8 [ 00000408]"), out.find("CALC7 [        1.]"), out.find("CALC8S [-00000003]")
if not (0 <= a < b < c):
    print("FAIL: the headless ESP sketch does not give the expected displays")
    print(out)
    sys.exit(1)
print("Headless ESP sketch on the PC: CALC8 408, CALC7 1/3*3 = 1, CALC8S 5-8 = -3")
