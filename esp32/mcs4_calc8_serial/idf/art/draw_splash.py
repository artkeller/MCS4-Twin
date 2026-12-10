#!/usr/bin/env python3
# MCS4-Twin - draws the start screen of the touch version as a data sheet of 1971
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Style of technical brochures and data sheets of the early 1970s: tinted paper with a graph grid,
# earth-tone stripes (chocolate brown, burnt orange, harvest gold), sans-serif type with small spaced
# technical labels, thin rules, boxes, a dimensioned drawing. The chip is an original illustration of the
# C4004 (white ceramic, traces showing through the glaze, gold-plated leads, gold lid marked 4004) -
# no photograph, no manufacturer logo. Font: Montserrat (SIL Open Font License 1.1, as shipped with LVGL).
#   python3 esp32/idf/art/draw_splash.py <Montserrat-Medium.ttf> <out.png> [scale]
# scale 2 draws the page at 960 x 1280, so that it stays sharp when zoomed in on the board.
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 3                                     # supersampling
K = int(sys.argv[3]) if len(sys.argv) > 3 else 1    # output scale
W, H = 480, 640
PAPER = (234, 220, 192)
GRID_MINOR, GRID_MAJOR = (222, 205, 172), (208, 188, 150)
BROWN, BROWN_MID, BROWN_LIGHT = (74, 44, 23), (120, 82, 50), (150, 112, 76)
ORANGE, GOLD = (200, 84, 30), (227, 167, 47)
CERAMIC, CERAMIC_EDGE = (246, 242, 232), (196, 188, 170)
LEAD_HI, LEAD, LEAD_LO = (246, 222, 140), (214, 172, 72), (150, 112, 40)
LID_HI, LID, LID_LO = (236, 204, 118), (205, 164, 70), (140, 104, 36)

font_path, out = sys.argv[1], sys.argv[2]


def F(px):
    return ImageFont.truetype(font_path, int(px * S))


def s(*v):
    return tuple(int(round(x * S)) for x in v)


img = Image.new("RGB", (W * S, H * S), PAPER)
d = ImageDraw.Draw(img)

# paper: a little grain, then the graph grid (minor 8 px, major 40 px)
rnd = random.Random(1971)
grain = Image.new("L", (W, H))
grain.putdata([128 + rnd.randint(-6, 6) for _ in range(W * H)])
grain = grain.resize(img.size)
img = Image.composite(img, Image.new("RGB", img.size, (226, 211, 182)), grain.point(lambda v: 255 if v > 126 else 0))
d = ImageDraw.Draw(img)
for x in range(0, W + 1, 8):
    d.line(s(x, 0, x, H), fill=GRID_MAJOR if x % 40 == 0 else GRID_MINOR, width=S if x % 40 == 0 else 1)
for y in range(0, H + 1, 8):
    d.line(s(0, y, W, y), fill=GRID_MAJOR if y % 40 == 0 else GRID_MINOR, width=S if y % 40 == 0 else 1)

# stripes, top and bottom
for i, c in enumerate((BROWN, ORANGE, GOLD)):
    d.rectangle(s(0, i * 7, W, i * 7 + 7), fill=c)
    d.rectangle(s(0, H - 21 + i * 7, W, H - 14 + i * 7), fill=(GOLD, ORANGE, BROWN)[i])


def spaced(text, xy, size, fill, spacing=0.18, anchor="mm"):
    """Upper-case technical label with letter spacing, centred on xy (anchor mm) or left (lm)."""
    f = F(size)
    widths = [d.textlength(ch, font=f) for ch in text]
    total = sum(widths) + spacing * size * S * (len(text) - 1)
    x = xy[0] * S - (total / 2 if anchor == "mm" else 0)
    for ch, w in zip(text, widths):
        d.text((x, xy[1] * S), ch, font=f, fill=fill, anchor="lm")
        x += w + spacing * size * S
    return total / S


def centred(text, y, size, fill, bold=False):
    d.text(s(W / 2, y), text, font=F(size), fill=fill, anchor="mm", stroke_width=(S // 2 if bold else 0),
           stroke_fill=fill)


spaced("MCS-4 MICRO COMPUTER SET", (24, 30), 9, BROWN_MID, anchor="lm")
spaced("DATA SHEET  1971", (W - 24 - 104, 30), 9, BROWN_MID, anchor="lm")
d.line(s(24, 39, W - 24, 39), fill=BROWN_MID, width=S)

# ---- the chip: C4004, 16-pin ceramic DIP, 2.54 mm lead pitch ------------------------------------
cx, cy = W / 2, 118
pitch = 32
bw, bh = 8 * pitch + 6, 66
bx0, by0, bx1, by1 = cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2
xs = [bx0 + 3 + pitch / 2 + i * pitch for i in range(8)]

# shadow on the paper
sh = Image.new("L", img.size, 0)
ImageDraw.Draw(sh).rounded_rectangle(s(bx0 + 5, by0 + 9, bx1 + 5, by1 + 9), radius=5 * S, fill=120)
sh = sh.filter(ImageFilter.GaussianBlur(6 * S))
img = Image.composite(Image.new("RGB", img.size, (150, 120, 84)), img, sh)
d = ImageDraw.Draw(img)

# gold-plated leads
for x in xs:
    for y0, y1, top in ((by0 - 20, by0 + 3, True), (by1 - 3, by1 + 20, False)):
        d.rounded_rectangle(s(x - 6, y0, x + 6, y1), radius=2 * S, fill=LEAD, outline=LEAD_LO, width=S)
        d.line(s(x - 3, y0 + 2, x - 3, y1 - 2), fill=LEAD_HI, width=2 * S)
        if top:
            d.rectangle(s(x - 6, y0, x + 6, y0 + 3), fill=LEAD_LO)
        else:
            d.rectangle(s(x - 6, y1 - 3, x + 6, y1), fill=LEAD_LO)

# ceramic body
d.rounded_rectangle(s(bx0, by0, bx1, by1), radius=5 * S, fill=CERAMIC, outline=CERAMIC_EDGE, width=S)
d.pieslice(s(bx0 - 11, cy - 11, bx0 + 11, cy + 11), -90, 90, fill=(214, 206, 190))

# traces under the glaze: from every pin a short straight run inward, then fanning in to the die cavity in the
# centre - the outer pins wrap round to the short sides of the cavity, as on the ceramic packages of the time.
# Own layer, blurred and blended in, so they shimmer through the white ceramic.
lid = (cx - 30, cy - 20, cx + 30, cy + 20)
cav = (lid[0] - 7, lid[1] - 7, lid[2] + 7, lid[3] + 7)


def target(i, top):
    """Point on the cavity edge for pin i (0..7) of the upper or lower row, in perimeter order, so that no two
    traces cross: the two outer pins of each row end on the short sides, the six inner ones on the long side."""
    sy = -1 if top else 1
    if i in (0, 1):
        return cav[0], cy + sy * (3 if i == 0 else 14)
    if i in (6, 7):
        return cav[2], cy + sy * (3 if i == 7 else 14)
    ey = cav[1] if top else cav[3]
    return cav[0] + 10 + (i - 2) * (cav[2] - cav[0] - 20) / 3, ey


tr = Image.new("L", img.size, 0)
td = ImageDraw.Draw(tr)
for i, x in enumerate(xs):
    for top in (True, False):
        y0 = by0 + 1 if top else by1 - 1
        y1 = by0 + 5 if top else by1 - 5
        tx, ty_ = target(i, top)
        td.line(s(x, y0, x, y1, tx, ty_), fill=255, width=3 * S, joint="curve")
        td.ellipse(s(tx - 2, ty_ - 2, tx + 2, ty_ + 2), fill=255)
tr = tr.filter(ImageFilter.GaussianBlur(1.0 * S)).point(lambda v: int(v * 0.62))
img = Image.composite(Image.new("RGB", img.size, (184, 160, 112)), img, tr)
d = ImageDraw.Draw(img)

# the die cavity: a faint ring of the seal round the lid
d.rounded_rectangle(s(*cav), radius=4 * S, outline=(214, 200, 168), width=2 * S)

# the gold lid over the die, marked 4004
d.rounded_rectangle(s(*lid), radius=3 * S, fill=LID, outline=LID_LO, width=S)
d.rounded_rectangle(s(lid[0] + 3, lid[1] + 3, lid[2] - 3, lid[1] + 9), radius=2 * S, fill=LID_HI)
d.text(s(cx, cy + 3), "4004", font=F(17), fill=LID_LO, anchor="mm")
d.text(s(cx - 0.6, cy + 2.4), "4004", font=F(17), fill=(170, 132, 52), anchor="mm")

# dimension lines, as in a drawing
def arrow_line(x0, y0, x1, y1):
    d.line(s(x0, y0, x1, y1), fill=BROWN_MID, width=S)
    for (ax, ay, dx) in ((x0, y0, 1), (x1, y1, -1)):
        d.polygon(s(ax, ay, ax + 5 * dx, ay - 2.5, ax + 5 * dx, ay + 2.5), fill=BROWN_MID)


ty = by0 - 30
d.line(s(xs[0], by0 - 22, xs[0], ty - 4), fill=BROWN_LIGHT, width=S)
d.line(s(xs[1], by0 - 22, xs[1], ty - 4), fill=BROWN_LIGHT, width=S)
arrow_line(xs[0], ty, xs[1], ty)
d.text(s((xs[0] + xs[1]) / 2, ty - 7), "2.54", font=F(9), fill=BROWN_MID, anchor="mm")
d.line(s(bx1 + 8, by0, bx1 + 22, by0), fill=BROWN_LIGHT, width=S)
d.line(s(bx1 + 8, by1, bx1 + 22, by1), fill=BROWN_LIGHT, width=S)
d.line(s(bx1 + 16, by0, bx1 + 16, by1), fill=BROWN_MID, width=S)
spaced("16-PIN", (bx1 - 48, by1 + 33), 8, BROWN_MID, anchor="lm")
spaced("CERAMIC DIP", (bx1 - 48, by1 + 43), 8, BROWN_MID, anchor="lm")
spaced("C4004", (bx0, by1 + 33), 8, BROWN_MID, anchor="lm")
spaced("FIG. 1", (bx0, by1 + 43), 8, BROWN_LIGHT, anchor="lm")

# ---- title -------------------------------------------------------------------------------------
centred("INTEL 4004", 214, 30, BROWN, bold=True)
centred("the first microprocessor  ·  November 1971", 242, 15, ORANGE)

# ---- three figures in boxes --------------------------------------------------------------------
boxes = (("2,300", "TRANSISTORS"), ("10 µm", "SILICON GATE"), ("740 kHz", "CLOCK"))
bwid, gap, top = 132, 12, 262
x0 = (W - 3 * bwid - 2 * gap) / 2
for i, (big, small) in enumerate(boxes):
    x = x0 + i * (bwid + gap)
    d.rectangle(s(x, top, x + bwid, top + 50), outline=BROWN, width=S)
    d.rectangle(s(x, top, x + bwid, top + 4), fill=(ORANGE, GOLD, BROWN_MID)[i])
    d.text(s(x + bwid / 2, top + 23), big, font=F(17), fill=BROWN, anchor="mm")
    spaced(small, (x + bwid / 2, top + 40), 7.5, BROWN_MID)

# ---- homage ------------------------------------------------------------------------------------
hy = 342
w = spaced("IN HONOUR OF THE FOUR WHO MADE IT", (W / 2, hy), 9.5, BROWN)
d.line(s(24, hy, W / 2 - w / 2 - 10, hy), fill=BROWN_MID, width=S)
d.line(s(W / 2 + w / 2 + 10, hy, W - 24, hy), fill=BROWN_MID, width=S)
people = (("Federico Faggin", "led the design – silicon gate made one chip possible"),
          ("Marcian “Ted” Hoff", "proposed one programmable processor"),
          ("Stanley Mazor", "architecture and instruction set, with Hoff"),
          ("Masatoshi Shima", "Busicom – logic of the calculator and the chip"))
y = hy + 24
for name, role in people:
    centred(name, y, 16, BROWN, bold=True)
    centred(role, y + 17, 11.5, BROWN_MID)
    y += 37

# ---- the announcement of 1971 ------------------------------------------------------------------
qy = 504
d.rectangle(s(40, qy, W - 40, qy + 46), outline=BROWN_MID, width=S)
d.rectangle(s(40, qy, 46, qy + 46), fill=ORANGE)
centred("“Announcing a new era of integrated electronics”", qy + 17, 13.5, BROWN)
spaced("INTEL ADVERTISEMENT, ELECTRONIC NEWS, 15 NOV 1971", (W / 2, qy + 34), 7, BROWN_MID, spacing=0.12)
centred("The 4004 was made for the Busicom 141-PF calculator.", qy + 60, 11.5, BROWN_MID)
centred("What follows is not the 141-PF but a design study.", qy + 76, 11.5, ORANGE)

# ---- foot --------------------------------------------------------------------------------------
d.line(s(24, H - 46, W - 24, H - 46), fill=BROWN_MID, width=S)
d.text(s(24, H - 36), "Intel and MCS-4 are trademarks of Intel Corporation; not affiliated. Drawing, not a photograph.",
       font=F(8), fill=BROWN_LIGHT, anchor="lm")
d.text(s(24, H - 27), "(C) 2026 Thomas Walloschke, secon trust consult", font=F(10), fill=BROWN, anchor="lm")
spaced("TAP TO CONTINUE", (W - 24 - 112, H - 27), 9, ORANGE, anchor="lm")

img.resize((W * K, H * K), Image.LANCZOS).save(out, optimize=True)
print("written %s (%d x %d)" % (out, W * K, H * K))
