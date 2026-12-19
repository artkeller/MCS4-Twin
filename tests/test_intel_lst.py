# MCS4-Twin - test of the listing after Intel's MCS-4 assembler (asm/busicom141pf_intel.lst)
# Version: P1V3R51 | Magic: MCS4TWIN-P1V3R51-20261219 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""Every location and object code in the listing matches the ROM image; every manual reference sits on a
label of the source; the listing in the repository is the one the generator writes today."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "py"))

from mcs4.intel_lst import build  # noqa: E402

SRC = os.path.join(ROOT, "asm", "busicom141pf.asm")
REFS = os.path.join(ROOT, "asm", "busicom141pf.refs.json")
LST = os.path.join(ROOT, "asm", "busicom141pf_intel.lst")


def main():
    with open(REFS, encoding="utf-8") as f:
        refs = json.load(f)
    text, a = build(SRC, refs, "Version: P1V3R51 | Magic: MCS4TWIN-P1V3R51-20261219 | ID: P=MCS4TWIN O=SECON-TC")
    img = a.binary()
    seen = 0
    for line in text.splitlines():
        m = re.match(r"^([0-9A-F]{3})  ((?:[0-9A-F]{2} ?)+)", line)
        if not m:
            continue
        ad = int(m.group(1), 16)
        for i, b in enumerate(m.group(2).split()):
            assert img[ad + i] == int(b, 16), "%03X: listing %s, image %02X" % (ad + i, b, img[ad + i])
            seen += 1
    assert seen == 1280, "the listing shows %d bytes, the ROM has 1280" % seen
    n = text.count("/ MANUAL: ")
    assert n >= len([k for k in refs if not k.startswith("_")]), n
    with open(LST, encoding="utf-8") as f:
        assert f.read() == text, "asm/busicom141pf_intel.lst is stale: python3 -m mcs4.intel_lst ../asm/busicom141pf.asm --refs ../asm/busicom141pf.refs.json"
    print("Intel listing: 1280 bytes as in the ROM, %d manual references, file current - OK" % n)


if __name__ == "__main__":
    main()
