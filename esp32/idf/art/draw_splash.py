#!/usr/bin/env python3
# MCS4-Twin - draws the start screen of the touch version as a data sheet of 1971
# Version: P1V3R49 | Magic: MCS4TWIN-P1V3R49-20261219 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Style of technical brochures and data sheets of the early 1970s: tinted paper with a graph grid,
# earth-tone stripes (chocolate brown, burnt orange, harvest gold), sans-serif type with small spaced
# technical labels, thin rules, boxes, a dimensioned drawing. The chip is an original illustration of the
# C4004 after photographs of the real part (white ceramic, wide grey traces from every pin to the lid
# separated by thin white curves, side-brazed gold leads, gold lid stamped C4004, light pin-1 dot) -
# no photograph, no manufacturer logo. Font: Montserrat (SIL Open Font License 1.1, as shipped with LVGL).
#   python3 esp32/idf/art/draw_splash.py <Montserrat-Medium.ttf> <out.png> [scale]
# scale 2 draws the page at 960 x 1280, so that it stays sharp when zoomed in on the board.
import math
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
CERAMIC, CERAMIC_EDGE = (238, 236, 229), (186, 182, 172)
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

# gold-plated leads, side-brazed: a wide pad brazed to the side of the ceramic, then the narrower lead
for x in xs:
    for top in (True, False):
        e = by0 if top else by1
        sg = -1 if top else 1
        pad = (x - 7.5, min(e - 2 * sg, e + 7 * sg), x + 7.5, max(e - 2 * sg, e + 7 * sg))
        leg = (x - 3.5, min(e + 6 * sg, e + 21 * sg), x + 3.5, max(e + 6 * sg, e + 21 * sg))
        d.rectangle(s(*leg), fill=LEAD, outline=LEAD_LO, width=S)
        d.line(s(x - 1.5, leg[1] + 1, x - 1.5, leg[3] - 1), fill=LEAD_HI, width=S)
        d.rounded_rectangle(s(*pad), radius=1.5 * S, fill=LEAD, outline=LEAD_LO, width=S)
        d.line(s(x - 5, pad[1] + 1.5, x - 5, pad[3] - 1.5), fill=LEAD_HI, width=S)

# ceramic body, white with a grey cast
d.rounded_rectangle(s(bx0, by0, bx1, by1), radius=2.5 * S, fill=CERAMIC, outline=CERAMIC_EDGE, width=S)

# the gold lid sits in the middle of the body
lid = (bx0 + 0.22 * bw, by0 + 7, bx1 - 0.22 * bw, by1 - 7)

# grey traces: on the early C4004 the metallisation under the glaze is wide grey bands, one from every pin to
# the lid, separated only by thin white lines of bare ceramic that sweep in curves from between the pads to
# the edge of the lid. So: a grey field over the open ceramic, then the white separating curves.
TRACE = (166, 170, 178)
d.rounded_rectangle(s(bx0 + 2, by0 + 2, bx1 - 2, by1 - 2), radius=2 * S, fill=TRACE)


def bez(p0, p1, p2, p3, n=40):
    out = []
    for k in range(n + 1):
        t = k / n
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


sep = []
lw, lh = lid[2] - lid[0], lid[3] - lid[1]
for top in (True, False):
    e = by0 + 2 if top else by1 - 2
    sg = 1 if top else -1                                    # inward
    ly = lid[1] if top else lid[3]
    for k in range(7):
        x0 = (xs[k] + xs[k + 1]) / 2
        if lid[0] + 4 <= x0 <= lid[2] - 4:                   # under the long side: straight in to the lid
            tx, ty_ = x0, ly
            sep.append(bez((x0, e), (x0, e + 3 * sg), (tx, ty_ - 3 * sg), (tx, ty_)))
        elif x0 < lid[0] + 4:                                # left end: sweep round to the lid's left side
            j = k + 1
            tx, ty_ = lid[0], (lid[1] + lid[3]) / 2 - sg * (lh / 2 - 4) * (1 - j / 3)
            sep.append(bez((x0, e), (x0, e + 10 * sg), (tx - 14, ty_), (tx, ty_)))
        else:                                                # right end
            j = 7 - k
            tx, ty_ = lid[2], (lid[1] + lid[3]) / 2 - sg * (lh / 2 - 4) * (1 - j / 3)
            sep.append(bez((x0, e), (x0, e + 10 * sg), (tx + 14, ty_), (tx, ty_)))
# the ends: between pin 1 and pin 16, and between pin 8 and pin 9, one line straight to the lid
cyl = (lid[1] + lid[3]) / 2
sep.append(bez((bx0 + 2, cyl), (bx0 + 20, cyl), (lid[0] - 20, cyl), (lid[0], cyl)))
sep.append(bez((bx1 - 2, cyl), (bx1 - 8, cyl), (lid[2] + 8, cyl), (lid[2], cyl)))
for pts in sep:
    d.line([c for p_ in pts for c in s(*p_)], fill=CERAMIC, width=int(1.8 * S), joint="curve")
# a narrow white rim of bare ceramic round the lid, as the seal ring leaves it
d.rounded_rectangle(s(lid[0] - 3, lid[1] - 3, lid[2] + 3, lid[3] + 3), radius=5 * S, outline=CERAMIC, width=int(1.6 * S))

# pin-1 mark: a small light dot in the corner of the pin-1 end
d.ellipse(s(bx0 + 6, by1 - 14, bx0 + 12, by1 - 8), fill=(228, 226, 220), outline=(120, 120, 120), width=S)

# the lid: a soft shadow, the brazed seal ring, the gold plate with a bevelled rim, stamped C4004
lsh = Image.new("L", img.size, 0)
ImageDraw.Draw(lsh).rounded_rectangle(s(lid[0] + 2, lid[1] + 3, lid[2] + 2, lid[3] + 3), radius=4 * S, fill=150)
lsh = lsh.filter(ImageFilter.GaussianBlur(2 * S))
img = Image.composite(Image.new("RGB", img.size, (150, 144, 132)), img, lsh)
d = ImageDraw.Draw(img)
d.rounded_rectangle(s(lid[0] - 1.5, lid[1] - 1.5, lid[2] + 1.5, lid[3] + 1.5), radius=4.5 * S, fill=LID_LO)
d.rounded_rectangle(s(*lid), radius=4 * S, fill=LID_HI)
d.rounded_rectangle(s(lid[0] + 2.5, lid[1] + 2.5, lid[2] - 2.5, lid[3] - 2.5), radius=3 * S, fill=LID)
gr = random.Random(1157)                          # fine scratches in the gold, as on a chip handled for decades
for _ in range(18):
    x0, y0 = gr.uniform(lid[0] + 4, lid[2] - 4), gr.uniform(lid[1] + 4, lid[3] - 4)
    a_ = gr.uniform(-0.8, 0.8); ln = gr.uniform(4, 14)
    d.line(s(x0, y0, x0 + ln * math.cos(a_), y0 + ln * math.sin(a_)),
           fill=(LID_HI if gr.random() < 0.5 else (186, 146, 58)), width=1)
lcx, lcy = (lid[0] + lid[2]) / 2, (lid[1] + lid[3]) / 2
d.text(s(lcx, lcy + 1), "C4004", font=F(16), fill=(52, 40, 22), anchor="mm")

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
centred("the first commercial microprocessor  ·  November 1971", 242, 14, ORANGE)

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
centred("Its program of 1971 runs on this board, next to four design studies.", qy + 76, 11.5, ORANGE)

# ---- foot --------------------------------------------------------------------------------------
d.line(s(24, H - 46, W - 24, H - 46), fill=BROWN_MID, width=S)
d.text(s(24, H - 36), "Intel and MCS-4 are trademarks of Intel Corporation; not affiliated. Drawing, not a photograph.",
       font=F(8), fill=BROWN_LIGHT, anchor="lm")
d.text(s(24, H - 27), "(C) 2026 Thomas Walloschke, secon trust consult", font=F(10), fill=BROWN, anchor="lm")
spaced("TAP TO CONTINUE", (W - 24 - 112, H - 27), 9, ORANGE, anchor="lm")

img.resize((W * K, H * K), Image.LANCZOS).save(out, optimize=True)
print("written %s (%d x %d)" % (out, W * K, H * K))
