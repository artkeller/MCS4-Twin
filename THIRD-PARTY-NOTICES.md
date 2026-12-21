# Third-party notices

MCS4-Twin · P1V3R62 · (C) 2026 Thomas Walloschke, secon trust consult

The twin itself uses only the Python standard library. The SBOM report (`packaging/report.py`) uses third-party software **at build time only**; it is not part of what runs and appears in the SBOM with scope `excluded`. The touch firmware links ESP-IDF, LVGL and converted fonts (below).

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

## In the touch firmware (ESP32-S3)

Linked into `mcs4_touch_28b_*.bin`; LVGL is pinned in `esp32/idf/build_touch.sh`, the ESP-IDF version is given in `docs/ESP32_S3_TOUCH_28B.md`; both are listed in the SBOM.

| Software | Version | Licence | Where |
|---|---|---|---|
| ESP-IDF (Espressif) | 5.5.6 | Apache-2.0 | fetched by the build, not kept in this repository |
| LVGL | 9.2.2 | MIT | fetched by the build, not kept in this repository |
| Montserrat (The Montserrat Project Authors), as shipped with LVGL | – | OFL-1.1 | converted with lv_font_conv into `font_keys_30.c`, `font_keys_22.c`, `font_ui_14.c` |
| DejaVu Sans Mono Bold (DejaVu fonts) | 2.37 | Bitstream Vera licence; DejaVu changes public domain | converted with lv_font_conv into `font_paper_18.c` (paper of the 141-PF) |
| Montserrat and DejaVu Sans, as shipped with LVGL | – | OFL-1.1; Bitstream Vera licence | converted with `packaging/make_lvfont.py` (Pillow/FreeType) into `font_gold_14.c` and `font_sup_22.c` (CALC7-10SC keys: gold labels, superscript x, π) |

## The Busicom 141-PF

- **ROM** `rom/busicom141pf.bin`: recovered by Tim McNerney and Fred Huettig with the Computer History Museum (2005). The original binary code is not a copyrighted work and may be freely distributed (legal notice of the annotated listing at 4004.com). Provenance and the four matching sources in `rom/README.md`.
- **Facts only, no code or text copied:** the annotated listing by Lajos Kintli, Barry Silverman, Brian Silverman and Tim McNerney (4004.com, CC BY-NC-SA 2.5); Tim McNerney's simulator of the Model 102 printer (CC BY-NC-SA); Chen Steenvoorden's emulator emu-rs. Our source, labels, comments and board model are our own; the sources are credited in `docs/BUSICOM_141PF.md`.
- **Unicom 141 Series Calculator Operating Instructions** (archive.org, Public Domain Mark): the worked examples serve as acceptance tests; the keyboard of the twin and the touch board is drawn after its keyboard chart.

## Data and documents

The interface and the landing page link to scans of original Intel documents and trade magazines on Bitsavers, to museum pages and to data sheets of their respective owners; nothing of them is copied into this repository. The BSI property names in the SBOM follow the BSI CycloneDX property taxonomy (Apache-2.0).
