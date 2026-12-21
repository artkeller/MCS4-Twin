# web/ - the sources of the project page

Version: P1V3R62 | Magic: MCS4TWIN-P1V3R62-20261220 | ID: P=MCS4TWIN O=SECON-TC
(C) 2026 Thomas Walloschke, secon trust consult

**Do not publish this folder as it is.** `index.html` here is a template: the twin serves it at `/landing/` and fills in the background section; its links point to the twin's server.

The page at **https://artkeller.github.io/MCS4-Twin/** is built from this folder by `packaging/make_site.py` (into `build/site`) and published by the workflow `.github/workflows/pages.yml` on every push to `main` that touches `web/`, `asm/`, `py/` or `firmware/`. It adds the background section, switches the page to GitHub Pages mode, writes `asm/` and copies the touch firmware from `firmware/` together with its `manifest.json` for the web flasher.

Generated here, do not edit by hand: `mcs4_141_bundle.js` and `demo141_data.js` (`py/mcs4/demo141.py`).
