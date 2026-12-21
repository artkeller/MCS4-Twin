#!/usr/bin/env python3
# MCS4-Twin - static copy of the landing page for GitHub Pages
# Version: P1V3R62 | Magic: MCS4TWIN-P1V3R62-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Usage:  python3 packaging/make_site.py [-o build/site]
#
# Writes index.html, lab.gif, the screenshots of the 141-PF and the touch board, .nojekyll and asm/ (the assembler page with the three sources). The page is the landing page of the twin with
# SITE.pages switched on: no twin runs on GitHub Pages, so "Open the twin" becomes
# "View on GitHub". Everything else (three languages, texts, layout) is identical.
# The folder can be uploaded as it is, or deployed by .github/workflows/pages.yml.
# Standard library only.
import argparse
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "py"))
import twin_calc8                               # noqa: E402
import mcs4                                     # noqa: E402
SWITCH = "const SITE = { pages: false,"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Static landing page for GitHub Pages")
    ap.add_argument("-o", "--out", default=os.path.join(ROOT, "build", "site"))
    args = ap.parse_args(argv)
    page = twin_calc8.landing_html()            # with the Background section filled in
    if page.count(SWITCH) != 1:
        print("Site: switch '%s' not found in web/index.html" % SWITCH)
        return 1
    page = page.replace(SWITCH, "const SITE = { pages: true,")
    page = page.replace("Served by the twin at /landing/; also works when opened as a file.",
                        "Static copy for GitHub Pages, written by packaging/make_site.py.")
    if os.path.isdir(args.out) and os.path.isfile(os.path.join(args.out, "index.html")):
        shutil.rmtree(args.out)                 # a fresh site each time: no picture or firmware of an earlier release stays behind
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    for name in ["lab.gif"] + sorted(twin_calc8.LANDING_IMAGES):
        shutil.copyfile(os.path.join(ROOT, "web", name), os.path.join(args.out, name))
    open(os.path.join(args.out, ".nojekyll"), "w").close()
    # the touch firmware for the web flasher of demo.html (ESP Web Tools): the image of this release
    name, binary = twin_calc8.touch_firmware()
    fw_dir = os.path.join(args.out, "firmware")
    os.makedirs(fw_dir, exist_ok=True)
    if binary:
        shutil.copyfile(binary, os.path.join(fw_dir, name))
        print("Site: firmware/%s and manifest.json for the web flasher" % name)
    else:
        print("Site: no touch firmware in firmware/ or esp32/idf/dist - the manifest points to the copy on GitHub Pages")
    with open(os.path.join(fw_dir, "manifest.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(twin_calc8.touch_manifest(), f, indent=1)
    # the assembler page of the twin, static: data assembled now, the way back leads to the project page
    asm_dir = os.path.join(args.out, "asm")
    os.makedirs(asm_dir, exist_ok=True)
    firmwares = twin_calc8.load_firmwares(os.path.join(ROOT, "asm"))
    with open(os.path.join(asm_dir, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(twin_calc8.build_asm_page(firmwares, "../", "asm_home"))
    for name in list(firmwares) + ["busicom141pf"]:
        if name == twin_calc8.SC10E:           # CALC7-10SC has no file of its own: /S+ with SCI = 1
            with open(os.path.join(ROOT, "asm", twin_calc8.SOROBAN10EP + ".asm"), encoding="utf-8") as f:
                src = f.read()
            with open(os.path.join(asm_dir, name + ".asm"), "w", encoding="utf-8", newline="\n") as f:
                f.write(src.replace("SCI  = 0 ", "SCI  = 1 ", 1))
            continue
        shutil.copyfile(os.path.join(ROOT, "asm", name + ".asm"), os.path.join(asm_dir, name + ".asm"))
    print("Site: %s (index.html, lab.gif, %d pictures, asm/) - ready for GitHub Pages" % (os.path.relpath(args.out, ROOT), len(twin_calc8.LANDING_IMAGES)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
