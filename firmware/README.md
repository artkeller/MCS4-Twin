# firmware/ - the touch firmware of this release

Version: P1V3R49 | Magic: MCS4TWIN-P1V3R49-20261219 | ID: P=MCS4TWIN O=SECON-TC
(C) 2026 Thomas Walloschke, secon trust consult

`mcs4_touch_28b_<version>.bin` is the merged image for the Waveshare ESP32-S3-Touch-LCD-2.8B (flash at address 0), with its SHA-256. It is written here by `esp32/idf/build_touch.sh`, which keeps exactly the image of the current version and removes older ones.

The easiest way to flash it is the browser: [project page](https://artkeller.github.io/MCS4-Twin/demo.html#flash), Chrome or Edge, one click. Afterwards "Logs & Console" shows the boot log (picture in `docs/ESP32_S3_TOUCH_28B.md`).

It is kept in Git on purpose: the project page on GitHub Pages and the twin (`/firmware/manifest.json`) offer it to the web flasher, and GitHub Actions does not rebuild it. Flash by hand: `python3 -m esptool --chip esp32s3 write-flash 0x0 mcs4_touch_28b_<version>.bin` (see `docs/ESP32_S3_TOUCH_28B.md`).

ESP32 is a trademark of Espressif Systems; Waveshare is a trademark of Waveshare Electronics. Not affiliated.
