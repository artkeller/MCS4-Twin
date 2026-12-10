# Security

MCS4-Twin · P1V1R42 · Magic `MCS4TWIN-P1V1R42-20261210` · (C) 2026 Thomas Walloschke, secon trust consult

## Reporting a vulnerability

Please report vulnerabilities by e-mail to **contact@secon-tc.eu**, not in a public issue. Include the release (for example `P1V1R42`, shown in the twin's footer and in `VERSION.md`), the operating system and the steps to reproduce. You will get an answer within ten working days. Fixes are published as a new release; the reporter is credited unless they prefer not to be.

Supported: the latest release only.

## What the twin exposes

- The twin is a small HTTP server from the Python standard library. By default it listens on **127.0.0.1:4004** only. `--bind` or `MCS4_BIND` can make it reachable from the network; there is no authentication and no TLS, so do that only on a network you trust.
- `POST /shutdown` is accepted from 127.0.0.1 and ::1 only.
- The server delivers fixed files (the interface page, the landing page and its GIF); no path from a request is used to open a file.
- Requests change only the in-memory emulation (keys, speed, firmware). Nothing is written to disk except `run/twin.pid` and `run/twin.log` by the service scripts.
- The service scripts never ask for elevated rights: a systemd user service on Linux, a Startup entry on Windows.

## Software bill of materials (SBOM)

Every build writes `build/sbom/mcs4-twin.cdx.json`:

- Format CycloneDX 1.6, timestamp and serial number per build (`SOURCE_DATE_EPOCH` is honoured).
- One component per shipped file (scripts, Python modules, interface, landing page, assembler sources, the three ROM images as `firmware`, C++ core, ESP sketch) with SHA-256 and SHA-512.
- The properties of BSI TR-03183-2 (taxonomy v0.1.2) on every component: `bsi:component:executable`, `bsi:component:archive`, `bsi:component:structured`, `bsi:component:filename`, `bsi:component:effectiveLicence`.
- Runtime dependencies: none outside the Python standard library (Python itself is not shipped and is named in the metadata).
- Build tools kept in this repository – CycloneDX Sunshine and the web libraries embedded into the report – are listed with scope `excluded`; they never run as part of the twin.
- Vulnerabilities are not part of the SBOM (TR-03183-2, section 8.1.14). With no third-party runtime components there is nothing to match against a vulnerability database; the build tools are pinned by hash.

`build/sbom/mcs4-twin.sbom.html` is a report of the same SBOM made with [CycloneDX Sunshine](https://github.com/CycloneDX/Sunshine). It is self-contained and loads nothing from the internet.

### How the report is made, and why it can be trusted

1. `packaging/third_party/sunshine/sunshine.py` is an unchanged copy of Sunshine at a fixed commit; `packaging/report.py` checks its SHA-256 before every run (see `packaging/third_party/sunshine/PROVENANCE.md`).
2. Sunshine's page normally loads Bootstrap, jQuery, DataTables, JSZip, pdfmake and ECharts from CDNs. `report.py` takes these files from the npm registry instead (package tarballs over HTTPS), checks each against `packaging/webassets.lock.json` (SHA-256) and embeds them. A file that does not match stops the report.
3. The downloaded files are cached in `packaging/third_party/webassets/` (not in Git). `--offline` uses only that cache; `--relock` downloads again and rewrites the lock – use it only for a deliberate update and review the change of the lock file.

Build options: `./build.sh --no-report`, `--offline`, `--relock` (the same for `build.cmd`). A missing report does not fail the build; a missing or inconsistent SBOM does.

To check an SBOM by hand:

```sh
python3 packaging/sbom.py -o /tmp/check.cdx.json        # rebuild it
python3 -m json.tool build/sbom/mcs4-twin.cdx.json | less
sha256sum build/calc8.bin                                # compare with the SBOM entry
```

Optional, with the CycloneDX CLI (not needed for the build): `cyclonedx validate --input-file build/sbom/mcs4-twin.cdx.json`.
