#!/usr/bin/env python3
# MCS4-Twin - check board manifests against their firmware (structure, ROM, ports, RAM, tests)
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Usage:  python3 py/mcs4_analyze.py boards/calc7.board.json [more manifests ...] [--json]
#         python3 py/mcs4_analyze.py --all            every manifest in boards/
#         python3 py/mcs4_analyze.py designs/stop2/stop2.board.json --accept acceptance/stopwatch.accept.json
#                                                     also your own acceptance tests (format mcs4-accept/1)
# Exit code 0 if every manifest (and its acceptance) passes, 1 otherwise. Description: docs/BOARD_MANIFEST.md
import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from mcs4 import board_manifest              # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check MCS-4 board manifests against their firmware")
    ap.add_argument("manifests", nargs="*")
    ap.add_argument("--all", action="store_true", help="every manifest in boards/")
    ap.add_argument("--json", action="store_true", help="report as JSON")
    ap.add_argument("--accept", metavar="FILE", help="acceptance tests to run against every manifest given")
    args = ap.parse_args(argv)
    paths = list(args.manifests)
    if args.all:
        paths += sorted(glob.glob(os.path.join(ROOT, "boards", "*.board.json")))
    if not paths:
        ap.error("no manifest given")
    reports = []
    for p in paths:
        reports.append(board_manifest.analyze(p, ROOT))
        if args.accept:
            reports.append(board_manifest.acceptance(p, args.accept, ROOT))
    if args.json:
        print(json.dumps([r.as_dict() for r in reports], indent=2))
    else:
        print("\n\n".join(r.text() for r in reports))
    return 0 if all(r.ok for r in reports) else 1


if __name__ == "__main__":
    raise SystemExit(main())
