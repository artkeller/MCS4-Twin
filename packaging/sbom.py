#!/usr/bin/env python3
# MCS4-Twin - software bill of materials (SBOM), CycloneDX 1.6 with the BSI TR-03183-2 properties
# Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Usage:  python3 packaging/sbom.py [-o build/sbom/mcs4-twin.cdx.json]
#
# Lists every file this project ships as a component with SHA-256 and SHA-512, and
# sets the five BSI properties per component (bsi:component:executable, :archive,
# :structured, :filename, :effectiveLicence; taxonomy v0.1.2 for TR-03183-2 v2.1.0).
# The twin needs nothing but the Python standard library, so there are no third-party
# runtime components. Build-time tools kept in this repository (CycloneDX Sunshine and
# the web libraries of its report) are listed with scope "excluded": they are not part
# of what runs. Vulnerabilities are not part of the SBOM (TR-03183-2, section 8.1.14).
# Standard library only. Deterministic: the same tree gives the same SBOM, apart from
# the timestamp, which follows SOURCE_DATE_EPOCH when that is set.
import argparse
import hashlib
import json
import os
import sys
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "py"))
import mcs4                                     # noqa: E402

SUPPLIER = {"name": "secon trust consult", "contact": [{"email": "contact@secon-tc.eu"}]}
AUTHOR = "Thomas Walloschke"
LICENCE = "Apache-2.0"
REPO = "https://github.com/artkeller/MCS4-Twin"

# Shipped files: (path pattern, CycloneDX type, group, executable, structured, description)
# "executable": the file is run or interpreted as is (scripts, firmware images, the page).
SHIPPED = [
    ("py/twin_calc8.py", "application", "twin", True, True, "Digital twin server and script runner"),
    ("py/mcs4_run.py", "application", "tools", True, True, "Assemble and run any 4004/4040 program"),
    ("py/make_schematic.py", "application", "tools", True, True, "Draws the block schematics"),
    ("py/mcs4_analyze.py", "application", "tools", True, True, "Checks board manifests against their firmware"),
    ("py/mcs4_romdiff.py", "application", "tools", True, True, "Compares two firmwares by their assembled ROM"),
    ("py/mcs4_bench.py", "application", "tools", True, True, "Runs the designer ladder over several models"),
    ("py/mcs4_design.py", "application", "tools", True, True, "AI designer loop, checked by the twin"),
    ("py/mcs4_disasm.py", "application", "tools", True, True,
     "Disassembles a 4004/4040 ROM image into assembler source; checks the round trip"),
    ("py/mcs4_141pf.py", "application", "tools", True, True,
     "Busicom 141-PF in the terminal: the original ROM on the board model, paper strip as text"),
    ("rom/busicom141pf.bin", "firmware", "historic-rom", False, True,
     "Busicom 141-PF program of 1971, 5 x 4001 (1280 bytes); binaries recovered by T. McNerney and F. Huettig "
     "with the Computer History Museum, not a copyrighted work; checked against four published copies"),
    ("rom/README.md", "file", "historic-rom", False, True, "Origin and checks of the historic ROM images"),
    ("asm/busicom141pf.hints.json", "file", "firmware-source", False, True,
     "Data ranges, names and notes for the disassembly of the Busicom 141-PF"),
    ("boards/*.board.json", "file", "boards", False, True, None),
    ("prompts/*.md", "file", "prompts", False, True, None),
    ("acceptance/*.accept.json", "file", "acceptance", False, True, None),
    ("bench/*.json", "file", "bench", False, True, None),
    ("py/mcs4/*.py", "library", "twin", True, True, None),
    ("py/mcs4/twin_page.html", "file", "twin", True, True, "User interface of the twin"),
    ("py/mcs4/asm_page.html", "file", "twin", True, True, "Source page with syntax highlighting"),
    ("py/mcs4/twin141_page.html", "file", "twin", True, True,
     "Busicom 141-PF page of the twin: keyboard, switches, lamps, paper strip, drum"),
    ("web/index.html", "file", "landing", True, True, "Landing page"),
    ("web/lab.gif", "file", "landing", False, False, "Animated excerpt of the lab"),
    ("asm/*.asm", "file", "firmware-source", False, True, None),
    ("build/*.bin", "firmware", "firmware", True, False, None),
    ("cpp/*.hpp", "library", "cpp-core", False, True, None),
    ("cpp/*_rom.h", "file", "cpp-core", False, True, None),
    ("cpp/host_main.cpp", "file", "cpp-core", False, True, "Command-line host for the C++ core"),
    ("esp32/mcs4_calc8_serial/mcs4_calc8_serial.ino", "file", "esp32", False, True,
     "Arduino sketch for ESP32/ESP8266, CALC8"),
    ("esp32/mcs4_twin_serial/mcs4_twin_serial.ino", "file", "esp32", False, True,
     "Arduino sketch for ESP32/ESP8266, all three calculators, headless"),
    ("esp32/idf/mcs4_touch_28b/main/*.cpp", "file", "esp32-touch", False, True, None),
    ("esp32/idf/mcs4_touch_28b/main/*.h", "file", "esp32-touch", False, True, None),
    ("esp32/idf/mcs4_touch_28b/main/img_splash.c", "file", "esp32-touch", False, True,
     "The start screen as an LVGL image (RGB565, 960 x 1280, twice the panel, for zooming), generated"),
    ("esp32/idf/mcs4_touch_28b/sdkconfig.defaults", "file", "esp32-touch", False, True,
     "Build settings of the touch firmware (ESP32-S3, PSRAM, LVGL)"),
    ("esp32/idf/mcs4_touch_28b/partitions.csv", "file", "esp32-touch", False, True, "Partition table, 16 MB flash"),
    ("esp32/idf/art/draw_splash.py", "application", "esp32-touch", True, True,
     "Draws the start screen, 1971 data sheet style, with the C4004 (own illustration, no photograph, no logo)"),
    ("esp32/idf/art/make_splash.sh", "application", "esp32-touch", True, True,
     "Draws the start screen and converts it into the LVGL image"),
    ("esp32/idf/art/splash.png", "file", "esp32-touch", False, False, "The start screen picture, preview 480 x 640"),
    ("esp32/idf/art/splash2x.png", "file", "esp32-touch", False, False, "The start screen picture, 960 x 1280, source of img_splash.c"),
    ("esp32/idf/build_touch.sh", "application", "scripts", True, True,
     "Builds the touch firmware for the ESP32-S3-Touch-LCD-2.8B"),
    ("esp32/idf/flash_touch.sh", "application", "scripts", True, True,
     "Flashes the touch firmware; finds the board's port by the Espressif USB vendor ID (Linux, macOS)"),
    ("esp32/idf/flash_touch.ps1", "application", "scripts", True, True,
     "Flashes the touch firmware; finds the board's COM port by the Espressif USB vendor ID (Windows)"),
    ("build.sh", "application", "scripts", True, True, "Build and test, Linux/macOS"),
    ("build.cmd", "application", "scripts", True, True, "Build and test, Windows"),
    ("service.sh", "application", "scripts", True, True, "Service control, Linux/macOS"),
    ("service.cmd", "application", "scripts", True, True, "Service control, Windows"),
]
DESCRIPTIONS = {
    "calc8.bin": "ROM image CALC8: hex displays with memory, refresh in every pass",
    "calc8s.bin": "ROM image CALC8S: key columns on ROM 2, displays written after a key",
    "calc7.bin": "ROM image CALC7: multiplexed seven-segment display, floating point",
}

# Kept in the repository for the build only (report), never run by the twin
TOOLS = [
    {"name": "sunshine", "group": "CycloneDX", "version": "beaab3faf2bab234069a8677fc627de2f0f01a3d",
     "licence": "Apache-2.0", "file": "packaging/third_party/sunshine/sunshine.py",
     "url": "https://github.com/CycloneDX/Sunshine",
     "description": "SBOM visualisation, used by packaging/report.py"},
]


# Compiled into the touch firmware (esp32/idf), fetched at these pinned versions by build_touch.sh
FIRMWARE_DEPS = [
    {"name": "lvgl", "group": "LVGL", "version": "9.2.2", "commit": "7f07a129e8d77f4984fff8e623fd5be18ff42e74",
     "licence": "MIT", "url": "https://github.com/lvgl/lvgl", "purl": "pkg:github/lvgl/lvgl@v9.2.2",
     "description": "Graphics library of the touch firmware"},
    {"name": "Montserrat", "group": "The Montserrat Project Authors", "version": "LVGL 9.2.2 copy",
     "commit": "lvgl/scripts/built_in_font/Montserrat-Medium.ttf", "licence": "OFL-1.1",
     "url": "https://github.com/lvgl/lvgl", "purl": "pkg:github/lvgl/lvgl@v9.2.2#scripts/built_in_font",
     "file": "esp32/idf/mcs4_touch_28b/main/font_keys_30.c",
     "description": "Key font of the touch firmware: Montserrat Medium 30 px with the signs ÷ × −, "
                    "converted with lv_font_conv 1.5.2"},
    {"name": "Montserrat-14", "group": "The Montserrat Project Authors", "version": "LVGL 9.2.2 copy",
     "commit": "lvgl/scripts/built_in_font/Montserrat-Medium.ttf", "licence": "OFL-1.1",
     "url": "https://github.com/lvgl/lvgl", "purl": "pkg:github/lvgl/lvgl@v9.2.2#scripts/built_in_font",
     "file": "esp32/idf/mcs4_touch_28b/main/font_ui_14.c",
     "description": "Label font of the landscape load view: Montserrat Medium 14 px with the signs ÷ × − µ °, "
                    "converted with lv_font_conv 1.5.2"},
    {"name": "Montserrat-22", "group": "The Montserrat Project Authors", "version": "LVGL 9.2.2 copy",
     "commit": "lvgl/scripts/built_in_font/Montserrat-Medium.ttf", "licence": "OFL-1.1",
     "url": "https://github.com/lvgl/lvgl", "purl": "pkg:github/lvgl/lvgl@v9.2.2#scripts/built_in_font",
     "file": "esp32/idf/mcs4_touch_28b/main/font_keys_22.c",
     "description": "Key font of the Busicom 141-PF and CALC7-10E keyboards: Montserrat Medium 22 px with the signs "
                    "÷ × − √ ◇ ² ↓ ↔, converted with lv_font_conv 1.5.3"},
    {"name": "DejaVu Sans Mono Bold", "group": "DejaVu fonts", "version": "2.37",
     "commit": "DejaVuSansMono-Bold.ttf", "licence": "Bitstream-Vera",
     "url": "https://dejavu-fonts.github.io", "purl": "pkg:generic/dejavu-fonts@2.37",
     "file": "esp32/idf/mcs4_touch_28b/main/font_paper_18.c",
     "description": "Paper font of the Busicom 141-PF: monospaced 18 px so the 18 drum columns line up, "
                    "with × ÷ √ ◇, converted with lv_font_conv 1.5.2"},
    {"name": "Montserrat-DejaVu-gold-14", "group": "The Montserrat Project Authors; DejaVu fonts",
     "version": "LVGL 9.2.2 copy", "commit": "lvgl/scripts/built_in_font/Montserrat-Medium.ttf, DejaVuSans.ttf",
     "licence": "OFL-1.1 AND Bitstream-Vera", "url": "https://github.com/lvgl/lvgl",
     "purl": "pkg:github/lvgl/lvgl@v9.2.2#scripts/built_in_font",
     "file": "esp32/idf/mcs4_touch_28b/main/font_gold_14.c",
     "description": "Gold labels of the CALC7-10SC keyboard: Montserrat Medium 14 px, the superscript x from "
                    "DejaVu Sans, made with packaging/make_lvfont.py (Pillow/FreeType)"},
    {"name": "Montserrat-DejaVu-sup-22", "group": "The Montserrat Project Authors; DejaVu fonts",
     "version": "LVGL 9.2.2 copy", "commit": "lvgl/scripts/built_in_font/Montserrat-Medium.ttf, DejaVuSans.ttf",
     "licence": "OFL-1.1 AND Bitstream-Vera", "url": "https://github.com/lvgl/lvgl",
     "purl": "pkg:github/lvgl/lvgl@v9.2.2#scripts/built_in_font",
     "file": "esp32/idf/mcs4_touch_28b/main/font_sup_22.c",
     "description": "Fallback of the 22 px key font for CALC7-10SC: superscript x (DejaVu Sans) and pi "
                    "(Montserrat), made with packaging/make_lvfont.py (Pillow/FreeType)"},
    {"name": "esp-idf", "group": "Espressif", "version": "5.5.6", "commit": "v5.5.6",
     "licence": "Apache-2.0", "url": "https://github.com/espressif/esp-idf",
     "purl": "pkg:github/espressif/esp-idf@v5.5.6",
     "description": "SDK of the touch firmware: FreeRTOS, drivers for RGB LCD, I2C, SPI, LEDC, USB console"},
]


def digests(path):
    h256, h512 = hashlib.sha256(), hashlib.sha512()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h256.update(block)
            h512.update(block)
    return [{"alg": "SHA-256", "content": h256.hexdigest()}, {"alg": "SHA-512", "content": h512.hexdigest()}]


def bsi(filename, executable, structured, licence, archive=False):
    return [
        {"name": "bsi:component:executable", "value": "executable" if executable else "non-executable"},
        {"name": "bsi:component:archive", "value": "archive" if archive else "no archive"},
        {"name": "bsi:component:structured", "value": "structured" if structured else "unstructured"},
        {"name": "bsi:component:filename", "value": filename},
        {"name": "bsi:component:effectiveLicence", "value": licence},
    ]


def licence_entry(spdx):
    """A single SPDX id as "license", anything else as an SPDX "expression"."""
    spdx = spdx.strip()
    if spdx.startswith("(") and spdx.endswith(")"):
        spdx = spdx[1:-1]
    return {"expression": spdx} if " " in spdx else {"license": {"id": spdx}}


def effective(spdx):
    """Effective licence under a choice ("A OR B"): this project uses the first option."""
    return spdx.strip("()").split(" OR ")[0].strip()


def expand(pattern):
    folder, name = os.path.split(pattern)
    full = os.path.join(ROOT, folder)
    if "*" not in name:
        return [pattern] if os.path.isfile(os.path.join(ROOT, pattern)) else []
    pre, post = name.split("*", 1)
    return sorted(os.path.join(folder, f).replace(os.sep, "/") for f in os.listdir(full)
                  if f.startswith(pre) and f.endswith(post) and os.path.isfile(os.path.join(full, f)))


def build(version):
    comps, missing = [], []
    for pattern, ctype, group, exe, structured, desc in SHIPPED:
        files = expand(pattern)
        if not files:
            missing.append(pattern)
        for rel in files:
            name = os.path.basename(rel)
            comps.append({
                "type": ctype, "bom-ref": "mcs4-twin:" + rel, "supplier": SUPPLIER, "group": group,
                "name": rel, "version": version,
                "description": desc or DESCRIPTIONS.get(name, "Source file " + name),
                "hashes": digests(os.path.join(ROOT, rel)),
                "licenses": [{"license": {"id": LICENCE}}],
                "copyright": "(C) 2026 Thomas Walloschke, secon trust consult",
                "properties": bsi(name, exe, structured, LICENCE),
            })
    for t in TOOLS:
        path = os.path.join(ROOT, t["file"])
        if not os.path.isfile(path):
            missing.append(t["file"])
            continue
        comps.append({
            "type": "application", "bom-ref": "tool:%s/%s" % (t["group"], t["name"]), "scope": "excluded",
            "supplier": {"name": t["group"]}, "group": t["group"], "name": t["name"], "version": t["version"],
            "description": t["description"], "hashes": digests(path),
            "licenses": [{"license": {"id": t["licence"]}}],
            "externalReferences": [{"type": "vcs", "url": t["url"]}],
            "properties": bsi(os.path.basename(path), True, True, t["licence"]),
        })
    for d in FIRMWARE_DEPS:
        comps.append({
            "type": "library", "bom-ref": "firmware:%s/%s@%s" % (d["group"], d["name"], d["version"]),
            "scope": "required", "supplier": {"name": d["group"]}, "group": d["group"], "name": d["name"],
            "version": d["version"], "purl": d["purl"], "description": d["description"],
            "licenses": [{"license": {"id": d["licence"]}}],
            "externalReferences": [{"type": "vcs", "url": d["url"], "comment": "commit or tag " + d["commit"]}],
            "properties": bsi(d["name"], False, True, d["licence"]) +
            [{"name": "mcs4:used-in", "value": "esp32/idf/mcs4_touch_28b (touch firmware image)"}],
        })
        if d.get("file"):
            comps[-1]["hashes"] = digests(os.path.join(ROOT, d["file"]))
            comps[-1]["properties"].append({"name": "mcs4:file", "value": d["file"]})
    lock = os.path.join(HERE, "webassets.lock.json")
    if os.path.isfile(lock):
        with open(lock, encoding="utf-8") as f:
            for a in json.load(f)["assets"]:
                comps.append({
                    "type": "library", "bom-ref": "tool:npm/%s@%s/%s" % (a["package"], a["version"], a["file"]),
                    "scope": "excluded", "name": a["package"], "version": a["version"],
                    "purl": "pkg:npm/%s@%s" % (a["package"].replace("@", "%40"), a["version"]),
                    "description": "Web library embedded into the SBOM report: " + a["file"],
                    "hashes": [{"alg": "SHA-256", "content": a["sha256"]}],
                    "licenses": [licence_entry(a["licence"])],
                    "properties": bsi(os.path.basename(a["file"]), True, True, effective(a["licence"])),
                })
    return comps, missing


def main(argv=None):
    ap = argparse.ArgumentParser(description="Write the CycloneDX 1.6 SBOM of MCS4-Twin")
    ap.add_argument("-o", "--out", default=os.path.join(ROOT, "build", "sbom", "mcs4-twin.cdx.json"))
    args = ap.parse_args(argv)
    version = mcs4.VERSION
    comps, missing = build(version)
    if missing:
        print("SBOM: missing files: %s (run the build first)" % ", ".join(missing))
        return 1
    epoch = int(os.environ.get("SOURCE_DATE_EPOCH", time.time()))
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))
    # components referenced by commit (fetched at build time) count with their reference
    fingerprint = hashlib.sha256("".join(c["hashes"][0]["content"] if c.get("hashes") else c["bom-ref"]
                                         for c in comps).encode()).hexdigest()
    shipped = [c["bom-ref"] for c in comps if c.get("scope") != "excluded"]
    bom = {
        "$schema": "http://cyclonedx.org/schema/bom-1.6.schema.json",
        "bomFormat": "CycloneDX", "specVersion": "1.6",
        "serialNumber": "urn:uuid:%s" % uuid.uuid5(uuid.NAMESPACE_URL, REPO + "#" + fingerprint),
        "version": 1,
        "metadata": {
            "timestamp": stamp,
            "lifecycles": [{"phase": "build"}],
            "tools": {"components": [{"type": "application", "name": "mcs4-twin sbom.py", "version": version,
                                      "supplier": SUPPLIER}]},
            "authors": [{"name": AUTHOR, "email": "contact@secon-tc.eu"}],
            "supplier": SUPPLIER, "manufacturer": SUPPLIER,
            "component": {
                "type": "application", "bom-ref": "mcs4-twin", "supplier": SUPPLIER,
                "name": "mcs4-twin", "version": version,
                "description": "Digital twin of the Intel 4004 with a mini lab, three calculator firmwares and a "
                               "C++ core for ESP32",
                "licenses": [{"license": {"id": LICENCE}}],
                "copyright": "(C) 2026 Thomas Walloschke, secon trust consult",
                "externalReferences": [{"type": "vcs", "url": REPO}],
                "properties": bsi("mcs4-twin", True, True, LICENCE, archive=False) + [
                    {"name": "mcs4twin:magic", "value": mcs4.MAGIC},
                    {"name": "mcs4twin:project", "value": mcs4.PROJECT_ID},
                    {"name": "mcs4twin:organisation", "value": mcs4.ORG_ID},
                    {"name": "mcs4twin:runtime", "value": "Python 3.8 or later, standard library only (not shipped)"},
                ],
            },
            "licenses": [{"license": {"id": "CC0-1.0"}}],
        },
        "components": comps,
        "dependencies": [{"ref": "mcs4-twin", "dependsOn": shipped}] + [{"ref": r, "dependsOn": []} for r in shipped],
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(bom, f, indent=2, ensure_ascii=False)
        f.write("\n")
    n_tools = len(comps) - len(shipped)
    print("SBOM: %s (%d shipped components, %d build tools, CycloneDX 1.6, BSI TR-03183-2)"
          % (os.path.relpath(args.out, ROOT), len(shipped), n_tools))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
