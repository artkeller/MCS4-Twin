# Contributing

MCS4-Twin · P1V3R67 · (C) 2026 Thomas Walloschke, secon trust consult

Thank you for your interest. Issues and pull requests are welcome, in English please.

## Before a pull request

- Run `./build.sh --no-start` (Linux/macOS) or `build.cmd --no-start` (Windows). It assembles the firmwares, runs all tests and writes the SBOM. A pull request must pass it; the CI workflow runs the same on Ubuntu and Windows.
- Python: standard library only, Python 3.8 or later. C++: C++11 without heap or STL in `cpp/`, so that the core keeps running on ESP32 and ESP8266.
- The Python core is the reference model. A change to `py/mcs4/cpu.py` or a board needs the same change in `cpp/`; `tests/test_twins.py` compares both character by character.
- Firmware changes: keep the assembly fully commented, as Intel's own listings were. If the ROM image changes, say so in `VERSION.md`.
- New files carry the header line with version, magic and IDs like the existing files.

## Languages

English is the language of the repository and the default of the interface. German and Japanese are alternatives. Corrections to the Japanese texts by native speakers are especially welcome – they were written without a native review:

- Interface texts: `py/mcs4/ui_text.py`
- Content (history, documents, displays, design study): `py/mcs4/content_ja.py`
- Execution log messages: `py/mcs4/trace_calc8.py`
- Landing page: `web/index.html`

A new language needs a block in `ui_text.py`, a module `content_<code>.py`, an entry per message in `trace_calc8.py`, the entry in `content.LANGS` and a block in the landing page. The tests check that every language has every key.

## Historical accuracy

Every statement in the timeline and the design study names its source. Please add a source for new statements; Bitsavers scans, data sheets and contemporary articles are preferred.

## Trademarks

No third-party logos. Name trademarks in `NOTICE.md`.

## Licence

By contributing you agree that your contribution is licensed under the Apache License 2.0 of this project (see LICENSE and NOTICE.md).
