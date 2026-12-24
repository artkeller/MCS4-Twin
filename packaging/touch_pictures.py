# MCS4-Twin - the pictures of the touch board in the docs and on the project page, taken from the PC test
# Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult - Apache License 2.0
"""tests/touch_ui/run.sh renders the real touch interface (LVGL) on the PC into build/touch_ui/*.png.
This copies those screenshots over the pictures in docs/images and web/, so they always show the
current release (version in the corner, the 4004 | VM switch, ...). Without the PC test it does nothing."""
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "build", "touch_ui")
# extra places on the project page: (screenshot, picture in web/)
WEB = [("touch_141pf.png", "busicom141pf_touch.png"), ("touch_141vm.png", "vm141_touch.png"),
       ("touch_landscape.png", "touch_landscape.png"), ("touch_splash.png", "touch_splash.jpg")]


def main():
    if not os.path.isdir(SRC):
        print("Touch pictures: no PC test of the touch interface - pictures left as they are")
        return 0
    done = 0
    docs = os.path.join(ROOT, "docs", "images")
    for name in sorted(os.listdir(docs)):
        src = os.path.join(SRC, name)
        if name.startswith("touch_") and name.endswith(".png") and os.path.isfile(src):
            shutil.copyfile(src, os.path.join(docs, name))
            done += 1
    for shot, pic in WEB:
        src, dst = os.path.join(SRC, shot), os.path.join(ROOT, "web", pic)
        if not os.path.isfile(src):
            continue
        if pic.endswith(".jpg"):
            try:
                from PIL import Image
            except ImportError:
                continue
            Image.open(src).convert("RGB").save(dst, quality=88)
        else:
            shutil.copyfile(src, dst)
        done += 1
    print("Touch pictures: %d pictures in docs/images and web/ taken from the PC test of this release" % done)
    return 0


if __name__ == "__main__":
    sys.exit(main())
