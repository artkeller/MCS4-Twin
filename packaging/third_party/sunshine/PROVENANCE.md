# CycloneDX Sunshine - provenance

<!-- MCS4-Twin | Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC (record written with P1V1R15, 8 December 2026) -->

| Item | Value |
|---|---|
| Project | CycloneDX Sunshine, SBOM visualisation tool |
| Source | https://github.com/CycloneDX/Sunshine |
| Commit | `beaab3faf2bab234069a8677fc627de2f0f01a3d` |
| File | `sunshine.py`, unchanged |
| SHA-256 | `a2ca519f3b19c684d58dfa33f2066718d9364b12de62d15dda6b1f320f26a7a7` |
| Licence | Apache License 2.0, see `LICENSE` in this folder |
| Authors | Luca Capacci, contributor Mattia Fierro |
| Use | Build time only: `packaging/report.py` turns the SBOM into an HTML report. The twin itself never runs it. |

`packaging/report.py` checks the SHA-256 above before every run and refuses a changed file.
Sunshine imports `requests` for its optional CVE enrichment; that option is not used, so
`report.py` provides an empty stand-in module and nothing needs to be installed.

To update: replace `sunshine.py` and `LICENSE` with the files of a newer commit, enter the
new commit and SHA-256 here and in `packaging/report.py` and `packaging/sbom.py`, then run
`python3 packaging/report.py` and look at the report.
