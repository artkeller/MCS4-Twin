# MCS4-Twin - dot-matrix fonts and SVG image of the display
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Three fonts for 0-9 and A-F: 5x7 (default), 4x7 and "hp".
# 5x7 and 4x7: original designs in the style of hex displays of the time, not copied from a
# manufacturer's data sheet.
# hp: the numerals 0-9 of the HP 5082-7000, HP's first solid-state numeric indicator, as shown in
# Fig. 2 of the Hewlett-Packard Journal, February 1969, "Solid-State Displays" - a 5x7 field in which
# only the outline lights, like segments made of dots. That indicator had no letters; A-F here are our
# own design in the same style. Hewlett-Packard and HP are trademarks of HP Inc.; not affiliated.

FONT_5X7 = [
    ".XXX. X...X X..XX X.X.X XX..X X...X .XXX.",   # 0
    "..X.. .XX.. ..X.. ..X.. ..X.. ..X.. .XXX.",   # 1
    ".XXX. X...X ....X ...X. ..X.. .X... XXXXX",   # 2
    ".XXX. X...X ....X ..XX. ....X X...X .XXX.",   # 3
    "...X. ..XX. .X.X. X..X. XXXXX ...X. ...X.",   # 4
    "XXXXX X.... XXXX. ....X ....X X...X .XXX.",   # 5
    "..XX. .X... X.... XXXX. X...X X...X .XXX.",   # 6
    "XXXXX ....X ...X. ..X.. .X... .X... .X...",   # 7
    ".XXX. X...X X...X .XXX. X...X X...X .XXX.",   # 8
    ".XXX. X...X X...X .XXXX ....X ...X. .XX..",   # 9
    ".XXX. X...X X...X XXXXX X...X X...X X...X",   # A
    "XXXX. X...X X...X XXXX. X...X X...X XXXX.",   # B
    ".XXX. X...X X.... X.... X.... X...X .XXX.",   # C
    "XXXX. X...X X...X X...X X...X X...X XXXX.",   # D
    "XXXXX X.... X.... XXXX. X.... X.... XXXXX",   # E
    "XXXXX X.... X.... XXXX. X.... X.... X....",   # F
]
FONT_4X7 = [
    ".XX. X..X X..X X..X X..X X..X .XX.",          # 0
    "..X. .XX. ..X. ..X. ..X. ..X. .XXX",          # 1
    ".XX. X..X ...X ..X. .X.. X... XXXX",          # 2
    ".XX. X..X ...X .XX. ...X X..X .XX.",          # 3
    "...X ..XX .X.X X..X XXXX ...X ...X",          # 4
    "XXXX X... XXX. ...X ...X X..X .XX.",          # 5
    ".XX. X... X... XXX. X..X X..X .XX.",          # 6
    "XXXX ...X ...X ..X. .X.. .X.. .X..",          # 7
    ".XX. X..X X..X .XX. X..X X..X .XX.",          # 8
    ".XX. X..X X..X .XXX ...X ...X .XX.",          # 9
    ".XX. X..X X..X XXXX X..X X..X X..X",          # A
    "XXX. X..X X..X XXX. X..X X..X XXX.",          # B
    ".XX. X..X X... X... X... X..X .XX.",          # C
    "XXX. X..X X..X X..X X..X X..X XXX.",          # D
    "XXXX X... X... XXX. X... X... XXXX",          # E
    "XXXX X... X... XXX. X... X... X...",          # F
]
FONT_HP = [
    ".XXX. X...X X...X X...X X...X X...X .XXX.",   # 0  HP Journal 2/1969, Fig. 2
    "...X. ...X. ...X. ...X. ...X. ...X. ...X.",   # 1
    ".XXX. X...X ....X .XXX. X.... X.... XXXXX",   # 2
    ".XXX. X...X ....X ..XX. ....X X...X .XXX.",   # 3
    "...X. X..X. X..X. XXXXX ...X. ...X. ...X.",   # 4
    "XXXXX X.... X.... XXXX. ....X X...X .XXX.",   # 5
    ".XXX. X.... X.... XXXX. X...X X...X .XXX.",   # 6
    "XXXXX ....X ....X ...X. ...X. ...X. ...X.",   # 7
    ".XXX. X...X X...X .XXX. X...X X...X .XXX.",   # 8
    ".XXX. X...X X...X .XXXX ....X ....X .XXX.",   # 9
    ".XXX. X...X X...X XXXXX X...X X...X X...X",   # A  own design in the same style
    "XXXX. X...X X...X XXXX. X...X X...X XXXX.",   # B
    ".XXX. X...X X.... X.... X.... X...X .XXX.",   # C
    "XXXX. X...X X...X X...X X...X X...X XXXX.",   # D
    "XXXXX X.... X.... XXXX. X.... X.... XXXXX",   # E
    "XXXXX X.... X.... XXXX. X.... X.... X....",   # F
]
FONTS = {"5x7": FONT_5X7, "4x7": FONT_4X7, "hp": FONT_HP}
FONT_NAMES = {"5x7": "5 \u00d7 7", "4x7": "4 \u00d7 7", "hp": "HP 5082-7000 (1969)"}


def glyph(matrix, value):
    """Returns the seven rows of a character as a list of strings."""
    return FONTS[matrix][value].split()


def ascii_art(latch, minus, matrix="5x7"):
    rows = []
    for y in range(7):
        line = "-- " if (minus and y == 3) else "   "
        for i in range(7, -1, -1):
            line += glyph(matrix, latch[i])[y].replace("X", "#").replace(".", " ") + "  "
        rows.append(line.rstrip())
    return "\n".join(rows)


def svg(latch, minus, matrix="5x7", caption=""):
    cols = len(glyph(matrix, 0)[0])
    pitch, rad = 9.0, 3.4
    cell_w = cols * pitch + 22
    width = 60 + 8 * cell_w + 20
    height = 7 * pitch + 78
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
           % (width, height, width, height),
           '<rect width="100%" height="100%" fill="#0b0b0c"/>',
           '<rect x="8" y="8" width="%d" height="%d" rx="6" fill="#170303" stroke="#3a0b0b"/>'
           % (width - 16, 7 * pitch + 36)]
    out.append('<rect x="24" y="%.1f" width="22" height="7" rx="2" fill="%s"/>'
               % (26 + 3 * pitch - 3, "#ff2a1c" if minus else "#2b0606"))
    for n, i in enumerate(range(7, -1, -1)):
        g = glyph(matrix, latch[i])
        x0 = 60 + n * cell_w
        for y in range(7):
            for x in range(cols):
                on = g[y][x] == "X"
                out.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>'
                           % (x0 + x * pitch + rad, 26 + y * pitch + rad, rad,
                              "#ff2a1c" if on else "#2b0606"))
    out.append('<text x="10" y="%d" font-family="monospace" font-size="11" fill="#8a8a8a">'
               '(C) 2026 Thomas Walloschke, secon trust consult%s</text>'
               % (height - 10, ("  |  " + caption) if caption else ""))
    out.append("</svg>")
    return "\n".join(out)


# ---- seven-segment (CALC7) ----------------------------------------------------
# Pattern: bit 0 = a (top), 1 = b (top right), 2 = c (bottom right), 3 = d (bottom),
# 4 = e (bottom left), 5 = f (top left), 6 = g (middle), 7 = decimal point.
SEG_POLY = {   # segment shapes in a 40 x 70 digit cell, slightly slanted as back then
    0: [(8, 4), (34, 4), (30, 9), (12, 9)],
    1: [(35, 5), (37, 33), (32, 31), (31, 10)],
    2: [(37, 37), (35, 65), (30, 60), (32, 39)],
    3: [(6, 66), (34, 66), (30, 61), (10, 61)],
    4: [(5, 65), (3, 37), (8, 39), (10, 60)],
    5: [(3, 33), (7, 5), (12, 10), (8, 31)],
    6: [(6, 35), (10, 32), (32, 32), (34, 35), (30, 38), (10, 38)],
}


def ascii7(patterns, lit=None):
    """Three text lines in the style of a seven-segment display, digit 8 on the left."""
    rows = ["", "", ""]
    for i in range(len(patterns) - 1, -1, -1):
        p = patterns[i] if (lit is None or lit[i]) else 0
        s = lambda bit, ch: ch if p & (1 << bit) else " "
        rows[0] += " " + s(0, "_") + "  "
        rows[1] += s(5, "|") + s(6, "_") + s(1, "|") + " "
        rows[2] += s(4, "|") + s(3, "_") + s(2, "|") + ("." if p & 0x80 else " ")
    return "\n".join(r.rstrip() for r in rows)


def svg7(patterns, lit=None, caption=""):
    n = len(patterns)
    cw, ch = 52, 80
    width, height = 24 + n * cw + 16, ch + 70
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
           % (width, height, width, height),
           '<rect width="100%" height="100%" fill="#0b0b0c"/>',
           '<rect x="8" y="8" width="%d" height="%d" rx="6" fill="#170303" stroke="#3a0b0b"/>'
           % (width - 16, ch + 20)]
    for k, i in enumerate(range(n - 1, -1, -1)):
        p = patterns[i] if (lit is None or lit[i]) else 0
        x0, y0 = 20 + k * cw, 15
        for bit, poly in SEG_POLY.items():
            pts = " ".join("%.1f,%.1f" % (x0 + x, y0 + y) for x, y in poly)
            out.append('<polygon points="%s" fill="%s"/>' % (pts, "#ff2a1c" if p & (1 << bit) else "#2b0606"))
        out.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s"/>'
                   % (x0 + 42, y0 + 64, "#ff2a1c" if p & 0x80 else "#2b0606"))
    out.append('<text x="10" y="%d" font-family="monospace" font-size="11" fill="#8a8a8a">'
               '(C) 2026 Thomas Walloschke, secon trust consult%s</text>'
               % (height - 10, ("  |  " + caption) if caption else ""))
    out.append("</svg>")
    return "\n".join(out)
