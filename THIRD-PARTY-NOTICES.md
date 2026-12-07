# Third-party notices

MCS4-Twin · P1V1R14 · (C) 2026 Thomas Walloschke, secon trust consult

The twin itself uses only the Python standard library. The following third-party software is used **at build time only**, to make the SBOM report (`packaging/report.py`). It is not part of what runs, and appears in the SBOM with scope `excluded`.

## Kept in this repository

| Software | Version | Licence | Where |
|---|---|---|---|
| CycloneDX Sunshine (Luca Capacci, contributor Mattia Fierro) | commit `beaab3faf2bab234069a8677fc627de2f0f01a3d` | Apache-2.0 | `packaging/third_party/sunshine/` with its `LICENSE` and `PROVENANCE.md` |

## Downloaded by the build and embedded into the report

Fetched from the npm registry, checked against `packaging/webassets.lock.json`, embedded into `build/sbom/mcs4-twin.sbom.html`. Each library keeps its own licence header inside the report.

| Package | Version | Licence |
|---|---|---|
| bootstrap | 5.3.2 | MIT |
| jquery | 3.7.1 | MIT |
| datatables.net | 1.13.7 | MIT |
| datatables.net-bs5 | 1.13.7 | MIT |
| datatables.net-buttons | 2.4.2 | MIT |
| jszip | 3.10.1 | MIT OR GPL-3.0-or-later (used under MIT) |
| pdfmake | 0.2.8 | MIT (the embedded Roboto fonts: Apache-2.0) |
| echarts | 5.5.1 | Apache-2.0 |

The full licence texts are in the packages themselves (npm registry) and, for Apache-2.0, in `packaging/third_party/sunshine/LICENSE`.

## Data and documents

The interface links to scans of original Intel documents on Bitsavers and to data sheets of their respective owners; nothing of them is copied into this repository. The BSI property names in the SBOM follow the BSI CycloneDX property taxonomy (Apache-2.0).
