# MCS4-Twin - CALC7-10SC: its own source agrees with CALC7-10E/S+
# Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""asm/calc10sc.asm is generated from asm/calc10e_sp.asm (packaging/make_sc_asm.py). Checked: the file is up to
date, it has its own head and SCI = 1, and it assembles to the same bytes as calc10e_sp.asm with SCI = 1."""
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4.asm import assemble_file   # noqa: E402

fails = []


def check(name, ok, info=""):
    print("  %-62s %s%s" % (name, "ok" if ok else "FAIL", "" if ok else "  " + str(info)))
    if not ok:
        fails.append(name)


r = subprocess.run([sys.executable, os.path.join(ROOT, "packaging", "make_sc_asm.py"), "--check"],
                   capture_output=True, text=True)
check("asm/calc10sc.asm is up to date", r.returncode == 0, r.stderr.strip())
src = open(os.path.join(ROOT, "asm", "calc10sc.asm"), encoding="utf-8").read()
check("its head names CALC7-10SC", "CALC7-10SC - THE SCIENTIFIC STAGE" in src.split("\n", 3)[1])
check("SCI = 1 in it", "SCI  = 1 " in src and "SCI  = 0 " not in src)
sc = assemble_file(os.path.join(ROOT, "asm", "calc10sc.asm"))
sp = assemble_file(os.path.join(ROOT, "asm", "calc10e_sp.asm"), {"SCI": 1})
check("same bytes as calc10e_sp.asm with SCI = 1", bytes(sc.binary()) == bytes(sp.binary()))
check("the scientific part is in it (KLN, KEXP, KYX)", all(k in sc.symbols for k in ("KLN", "KEXP", "KYX")))
print("CALC7-10SC source: %s" % ("passed" if not fails else "FAILED (%d)" % len(fails)))
sys.exit(1 if fails else 0)
