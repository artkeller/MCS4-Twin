#!/usr/bin/env python3
# MCS4-Twin - SBOM report: a self-contained HTML page made with CycloneDX Sunshine
# Version: P1V1R14 | Magic: MCS4TWIN-P1V1R14-20261207 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Usage:  python3 packaging/report.py [--offline] [--relock]
#           [-i build/sbom/mcs4-twin.cdx.json] [-o build/sbom/mcs4-twin.sbom.html]
#
# 1. Checks the vendored Sunshine (packaging/third_party/sunshine/sunshine.py) against the
#    pinned SHA-256 below; a changed file stops the report.
# 2. Runs Sunshine on the SBOM. Sunshine imports "requests" only for its CVE enrichment,
#    which is not used here, so a stub stands in and nothing has to be installed.
# 3. Replaces the CDN links in Sunshine's page with the web libraries themselves. They come
#    from the npm registry (package tarballs, HTTPS) into packaging/third_party/webassets/
#    and must match packaging/webassets.lock.json byte for byte (SHA-256). The finished
#    report therefore opens offline and loads nothing from the internet.
#    --offline uses only that local cache; if a file is missing the report is skipped.
#    --relock downloads again and rewrites the lock file (only after a deliberate update).
# Standard library only. The proxy settings of the environment (HTTPS_PROXY) apply.
import argparse
import hashlib
import io
import json
import os
import re
import runpy
import sys
import tarfile
import types
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "py"))
import mcs4                                     # noqa: E402

SUNSHINE = os.path.join(HERE, "third_party", "sunshine", "sunshine.py")
SUNSHINE_COMMIT = "beaab3faf2bab234069a8677fc627de2f0f01a3d"
SUNSHINE_SHA256 = "a2ca519f3b19c684d58dfa33f2066718d9364b12de62d15dda6b1f320f26a7a7"
LOCK = os.path.join(HERE, "webassets.lock.json")
CACHE = os.path.join(HERE, "third_party", "webassets")
REGISTRY = "https://registry.npmjs.org/%s/-/%s-%s.tgz"

# CDN address in Sunshine's page -> (npm package, version, file in the package)
ASSETS = [
    ("https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css",
     "bootstrap", "5.3.2", "dist/css/bootstrap.min.css"),
    ("https://cdn.datatables.net/1.13.7/css/dataTables.bootstrap5.min.css",
     "datatables.net-bs5", "1.13.7", "css/dataTables.bootstrap5.min.css"),
    ("https://code.jquery.com/jquery-3.7.1.js", "jquery", "3.7.1", "dist/jquery.js"),
    ("https://cdn.datatables.net/1.13.7/js/jquery.dataTables.min.js",
     "datatables.net", "1.13.7", "js/jquery.dataTables.min.js"),
    ("https://cdn.datatables.net/1.13.7/js/dataTables.bootstrap5.min.js",
     "datatables.net-bs5", "1.13.7", "js/dataTables.bootstrap5.min.js"),
    ("https://cdn.datatables.net/buttons/2.4.2/js/dataTables.buttons.min.js",
     "datatables.net-buttons", "2.4.2", "js/dataTables.buttons.min.js"),
    ("https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js", "jszip", "3.10.1", "dist/jszip.min.js"),
    ("https://cdnjs.cloudflare.com/ajax/libs/pdfmake/0.2.8/pdfmake.min.js", "pdfmake", "0.2.8", "build/pdfmake.min.js"),
    ("https://cdnjs.cloudflare.com/ajax/libs/pdfmake/0.2.8/vfs_fonts.js", "pdfmake", "0.2.8", "build/vfs_fonts.js"),
    ("https://cdn.datatables.net/buttons/2.4.2/js/buttons.html5.min.js",
     "datatables.net-buttons", "2.4.2", "js/buttons.html5.min.js"),
    ("https://cdn.datatables.net/buttons/2.4.2/js/buttons.print.min.js",
     "datatables.net-buttons", "2.4.2", "js/buttons.print.min.js"),
    ("https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js",
     "bootstrap", "5.3.2", "dist/js/bootstrap.bundle.min.js"),
    ("https://fastly.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js", "echarts", "5.5.1", "dist/echarts.min.js"),
]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def cache_path(pkg, ver, path):
    return os.path.join(CACHE, "%s@%s" % (pkg, ver), *path.split("/"))


def fetch_package(pkg, ver):
    """Downloads one npm tarball; returns {file in package: bytes} and the package licence."""
    url = REGISTRY % (pkg, pkg.split("/")[-1], ver)
    with urllib.request.urlopen(url, timeout=60) as r:
        blob = r.read()
    files, licence = {}, "NOASSERTION"
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tar:
        for m in tar.getmembers():
            if not m.isfile():
                continue
            name = m.name.split("/", 1)[1] if "/" in m.name else m.name
            data = tar.extractfile(m).read()
            files[name] = data
            if name == "package.json":
                lic = json.loads(data.decode("utf-8")).get("license")
                licence = lic if isinstance(lic, str) else "NOASSERTION"
    return files, licence


def load_lock():
    if not os.path.isfile(LOCK):
        return {}
    with open(LOCK, encoding="utf-8") as f:
        return {(a["package"], a["version"], a["file"]): a for a in json.load(f)["assets"]}


def provide_assets(offline, relock):
    """Fills the cache and checks every file against the lock. Returns {cdn url: bytes} or None."""
    lock = {} if relock else load_lock()
    if not lock and not relock:
        print("Report: %s is missing; create it once with --relock" % os.path.relpath(LOCK, ROOT))
        return None
    wanted = {}
    for url, pkg, ver, path in ASSETS:
        wanted.setdefault((pkg, ver), []).append((url, path))
    out, new_lock = {}, []
    for (pkg, ver), items in wanted.items():
        have = all(os.path.isfile(cache_path(pkg, ver, p)) for _, p in items)
        licence = None
        if relock or not have:
            if offline:
                print("Report: %s@%s is not in the local cache and --offline is set; report skipped" % (pkg, ver))
                return None
            try:
                files, licence = fetch_package(pkg, ver)
            except Exception as e:                      # network, proxy, certificate
                print("Report: download of %s@%s failed (%s); report skipped" % (pkg, ver, e))
                return None
            for _, p in items:
                if p not in files:
                    print("Report: %s is not in %s@%s; report skipped" % (p, pkg, ver))
                    return None
                os.makedirs(os.path.dirname(cache_path(pkg, ver, p)), exist_ok=True)
                with open(cache_path(pkg, ver, p), "wb") as f:
                    f.write(files[p])
        for url, p in items:
            with open(cache_path(pkg, ver, p), "rb") as f:
                data = f.read()
            digest = sha256(data)
            if relock:
                new_lock.append({"package": pkg, "version": ver, "file": p, "sha256": digest,
                                 "licence": licence or "NOASSERTION", "source": REGISTRY % (pkg, pkg, ver)})
            else:
                entry = lock.get((pkg, ver, p))
                if entry is None or entry["sha256"] != digest:
                    print("Report: %s@%s/%s does not match the lock file (SHA-256); report skipped" % (pkg, ver, p))
                    return None
            out[url] = data
    if relock:
        with open(LOCK, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"comment": "Web libraries embedded into the SBOM report by packaging/report.py; "
                                  "files from the npm registry, checked by SHA-256. Rewrite only with --relock.",
                       "magic": mcs4.MAGIC, "assets": new_lock}, f, indent=2)
            f.write("\n")
        print("Report: lock file rewritten with %d files" % len(new_lock))
    return out


def run_sunshine(sbom, html_out):
    with open(SUNSHINE, "rb") as f:
        digest = sha256(f.read())
    if digest != SUNSHINE_SHA256:
        print("Report: Sunshine does not match its pinned SHA-256 (%s); report skipped" % digest)
        return False
    stub = types.ModuleType("requests")                  # enrichment (-e) is never used here
    saved = sys.modules.get("requests"), sys.argv
    sys.modules["requests"] = stub
    sys.argv = [SUNSHINE, "-i", sbom, "-o", html_out]
    try:
        runpy.run_path(SUNSHINE, run_name="__main__")
    except SystemExit as e:
        if e.code not in (None, 0):
            print("Report: Sunshine ended with %s" % e.code)
            return False
    finally:
        if saved[0] is None:
            sys.modules.pop("requests", None)
        else:
            sys.modules["requests"] = saved[0]
        sys.argv = saved[1]
    return os.path.isfile(html_out)


def embed(page, assets):
    def tag(m):
        url = m.group(2)
        if url not in assets:
            return m.group(0)
        body = assets[url].decode("utf-8").replace("</script", "<\\/script")
        if m.group(1) == "link":
            return "<style>/* %s */\n%s\n</style>" % (url.rsplit("/", 1)[-1], body)
        return "<script>/* %s */\n%s\n</script>" % (url.rsplit("/", 1)[-1], body)
    page = re.sub(r'<(link) rel="stylesheet" href="([^"]+)">', tag, page)
    page = re.sub(r'<(script) src="([^"]+)"></script>', tag, page)
    return page


FOOTER = ('<div style="position:fixed;left:0;bottom:30px;padding:4px 10px;font:12px sans-serif;color:#555;'
          'background:rgba(255,255,255,.9);z-index:9999">(C) 2026 Thomas Walloschke, secon trust consult'
          ' &middot; MCS4-Twin SBOM report &middot; %s</div>')


def main(argv=None):
    ap = argparse.ArgumentParser(description="SBOM report of MCS4-Twin (CycloneDX Sunshine, self-contained HTML)")
    ap.add_argument("-i", "--input", default=os.path.join(ROOT, "build", "sbom", "mcs4-twin.cdx.json"))
    ap.add_argument("-o", "--out", default=os.path.join(ROOT, "build", "sbom", "mcs4-twin.sbom.html"))
    ap.add_argument("--offline", action="store_true", help="use only the local cache of the web libraries")
    ap.add_argument("--relock", action="store_true", help="download the web libraries again and rewrite the lock")
    args = ap.parse_args(argv)
    if not os.path.isfile(args.input):
        print("Report: %s not found; run packaging/sbom.py first" % args.input)
        return 1
    assets = provide_assets(args.offline, args.relock)
    if assets is None:
        return 0 if args.offline else 1
    raw = args.out + ".tmp"
    if not run_sunshine(args.input, raw):
        return 1
    with open(raw, encoding="utf-8") as f:
        page = f.read()
    os.remove(raw)
    page = embed(page, assets)
    left = [u for u in re.findall(r'(?:src|href)="(https?://[^"]+\.(?:js|css))"', page)]
    if left:
        print("Report: still loads from the internet: %s" % ", ".join(left))
        return 1
    end = page.rfind("</body>")                      # the page's own end tag (libraries contain the text too)
    page = page[:end] + FOOTER % mcs4.MAGIC + "\n" + page[end:]
    page = page.replace("<head>", "<head>\n<!-- MCS4-Twin SBOM report | Version: %s | Magic: %s | "
                        "ID: P=%s O=%s | Sunshine %s -->" % (mcs4.VERSION, mcs4.MAGIC, mcs4.PROJECT_ID,
                                                          mcs4.ORG_ID, SUNSHINE_COMMIT[:12]), 1)
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print("Report: %s (%d KB, opens offline)" % (os.path.relpath(args.out, ROOT), len(page.encode()) // 1024))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
