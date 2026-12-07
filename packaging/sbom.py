#!/usr/bin/env python3
# MCS4-Twin - software bill of materials (SBOM), CycloneDX 1.6 with the BSI TR-03183-2 properties
# Version: P1V1R14 | Magic: MCS4TWIN-P1V1R14-20261207 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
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
LICENCE = "MIT"
REPO = "https://github.com/artkeller/MCS4-Twin"

# Shipped files: (path pattern, CycloneDX type, group, executable, structured, description)
# "executable": the file is run or interpreted as is (scripts, firmware images, the page).
SHIPPED = [
    ("py/twin_calc8.py", "application", "twin", True, True, "Digital twin server and script runner"),
    ("py/mcs4_run.py", "application", "tools", True, True, "Assemble and run any 4004/4040 program"),
    ("py/make_schematic.py", "application", "tools", True, True, "Draws the block schematics"),
    ("py/mcs4/*.py", "library", "twin", True, True, None),
    ("py/mcs4/twin_page.html", "file", "twin", True, True, "User interface of the twin"),
    ("py/mcs4/asm_page.html", "file", "twin", True, True, "Source page with syntax highlighting"),
    ("web/index.html", "file", "landing", True, True, "Landing page"),
    ("web/lab.gif", "file", "landing", False, False, "Animated excerpt of the lab"),
    ("asm/*.asm", "file", "firmware-source", False, True, None),
    ("build/*.bin", "firmware", "firmware", True, False, None),
    ("cpp/*.hpp", "library", "cpp-core", False, True, None),
    ("cpp/*_rom.h", "file", "cpp-core", False, True, None),
    ("cpp/host_main.cpp", "file", "cpp-core", False, True, "Command-line host for the C++ core"),
    ("esp32/mcs4_calc8_serial/mcs4_calc8_serial.ino", "file", "esp32", False, True,
     "Arduino sketch for ESP32/ESP8266"),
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
    fingerprint = hashlib.sha256("".join(c["hashes"][0]["content"] for c in comps).encode()).hexdigest()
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
