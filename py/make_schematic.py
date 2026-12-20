#!/usr/bin/env python3
# MCS4-Twin - draws the block schematics of the three calculators CALC8, CALC8S and CALC7 as SVG
# Version: P1V3R61 | Magic: MCS4TWIN-P1V3R61-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Usage: python3 make_schematic.py ../docs
#        writes calc8_schematic.svg, calc8s_schematic.svg, calc7_schematic.svg and calc10e_schematic.svg
# The drawings show chips, buses and port assignment as the firmware in asm/
# expects them. They are not circuit diagrams with pin numbers; those are in
# the data sheets of the chips.
import os
import sys

W, H = 1460, 900
MAGIC = "MCS4TWIN-P1V3R61-20261220"


class Sheet:
    def __init__(self):
        self.o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
                  % (W, H, W, H),
                  '<style>text{font-family:Helvetica,Arial,sans-serif;fill:#111}.t{font-size:15px;'
                  'font-weight:bold}.s{font-size:12px}.h{font-size:20px;font-weight:bold}'
                  '.n{font-size:11px;fill:#444}.r{font-size:11px;fill:#a01010}</style>',
                  '<rect width="100%" height="100%" fill="#fbfaf6"/>']

    def box(self, x, y, w, h, title, lines=(), fill="#ffffff"):
        self.o.append('<rect x="%d" y="%d" width="%d" height="%d" fill="%s" stroke="#111" stroke-width="2"/>'
                      % (x, y, w, h, fill))
        self.o.append('<text x="%d" y="%d" class="t" text-anchor="middle">%s</text>' % (x + w / 2, y + 24, title))
        for i, s in enumerate(lines):
            self.o.append('<text x="%d" y="%d" class="s" text-anchor="middle">%s</text>'
                          % (x + w / 2, y + 44 + 16 * i, s))

    def line(self, x1, y1, x2, y2, bus=False, color="#111"):
        self.o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="%s"/>'
                      % (x1, y1, x2, y2, color, "4.5" if bus else "1.6"))

    def poly(self, pts, bus=False):
        self.o.append('<polyline points="%s" fill="none" stroke="#111" stroke-width="%s"/>'
                      % (" ".join("%d,%d" % p for p in pts), "4.5" if bus else "1.6"))

    def dot(self, x, y):
        self.o.append('<circle cx="%d" cy="%d" r="4" fill="#111"/>' % (x, y))

    def text(self, x, y, s, cls="s", anchor="start"):
        self.o.append('<text x="%d" y="%d" class="%s" text-anchor="%s">%s</text>' % (x, y, cls, anchor, s))

    def inverter(self, x, y):
        """Inverter (triangle with circle), input below at y + 22, output above at y."""
        self.o.append('<polygon points="%d,%d %d,%d %d,%d" fill="#fff" stroke="#111" stroke-width="1.6"/>'
                      % (x - 8, y + 22, x + 8, y + 22, x, y + 8))
        self.o.append('<circle cx="%d" cy="%d" r="3.5" fill="#fff" stroke="#111" stroke-width="1.6"/>' % (x, y + 4))

    def lamp(self, x, y, label):
        self.o.append('<circle cx="%d" cy="%d" r="14" fill="#fff" stroke="#111" stroke-width="2"/>' % (x, y))
        self.line(x - 10, y - 10, x + 10, y + 10)
        self.line(x + 10, y - 10, x - 10, y + 10)
        self.text(x + 22, y - 3, label[0], "n")
        self.text(x + 22, y + 11, label[1], "n")

    def title(self, head, sub, legend):
        self.text(40, 48, head, "h")
        self.text(40, 72, sub)
        for i, s in enumerate(legend):
            self.text(40, 104 + 18 * i, s)

    def cpu_and_buses(self, ram_end=1135, rams=1):
        """Clock, reset, CPU and the four buses at the bottom; shared by all three calculators."""
        self.YD, self.YROM, self.YRAM, self.YCTL = 650, 685, 715, 750
        self.line(290, self.YD, 1195, self.YD, bus=True)
        self.line(330, self.YROM, 1310, self.YROM)
        self.line(365, self.YRAM, ram_end, self.YRAM)
        self.line(400, self.YCTL, 1310, self.YCTL)
        self.text(1215, self.YD + 4, "D0-D3  data bus, 4 bits")
        self.text(1320, self.YROM + 4, "CM-ROM")
        self.text(ram_end + 55, self.YRAM + 4, "CM-RAM0" if rams == 1 else "CM-RAM0, CM-RAM1")
        self.text(1320, self.YCTL + 4, "SYNC, T1, T2, RESET")
        self.box(40, 440, 150, 70, "Clock", ["2 phases, 740 kHz"])
        self.box(40, 540, 150, 45, "Reset", [])
        self.line(190, 475, 250, 475)
        self.line(190, 562, 250, 562)
        self.text(196, 468, "T1, T2", "n")
        self.text(196, 555, "RESET", "n")
        self.box(250, 420, 170, 180, "4004  CPU", ["Accumulator, carry", "16 index registers",
                                                   "3 return addresses", "10.8 µs per cycle", "",
                                                   "D   CM-ROM  CM-RAM  SYNC"], "#eef3fb")
        for x, y in ((290, self.YD), (330, self.YROM), (365, self.YRAM), (400, self.YCTL)):
            self.line(x, 600, x, y)
            self.dot(x, y)

    def chip(self, x0, name, lines, ram=False, w=150):
        self.box(x0, 420, w, 180, name, lines, "#fdf3e3" if ram else "#f4f9ee")
        for dx, y in ((35, self.YD), (75, self.YRAM if ram else self.YROM), (115, self.YCTL)):
            self.line(x0 + dx, 600, x0 + dx, y)
            self.dot(x0 + dx, y)

    def sr4003(self, x, label):
        self.box(x, 240, 230, 90, "4003  Shift register", [label, "CP        DATA        E"], "#f6eefb")
        for dx, name in ((65, "CP"), (115, "DATA"), (165, "E")):
            self.line(x + dx, 330, x + dx, 420)
            self.text(x + dx + 5, 380, name, "n")

    def footer(self, notes):
        for i, s in enumerate(notes):
            self.text(40, 800 + 18 * i, s)
        self.text(40, H - 16, "(C) 2026 Thomas Walloschke, secon trust consult", "n")
        self.text(W - 40, H - 16, MAGIC, "n", "end")
        self.o.append("</svg>")
        return "\n".join(self.o)


def hex_displays(s, enable_y, data_y, invert):
    """Eight hex displays DS7..DS0 top right, data and latch."""
    s.line(780, data_y, 1356, data_y, bus=True)
    s.line(1164, 420, 1164, data_y, bus=True)
    s.dot(1164, data_y)
    s.text(1174, 300, "Display data", "n")
    s.text(1174, 314, "4 bits, to all", "n")
    s.text(1174, 328, "eight displays", "n")
    for n in range(8):
        bx = 760 + 82 * n
        digit = 7 - n
        s.box(bx, 60, 70, 90, "DS%d" % digit, ["Hex", "5 x 7"], "#fbeeee")
        s.line(bx + 20, 150, bx + 20, data_y)
        s.dot(bx + 20, data_y)
        if invert:
            s.line(bx + 50, 150, bx + 50, 156)
            s.inverter(bx + 50, 152)
            s.line(bx + 50, 174, bx + 50, enable_y)
        else:
            s.line(bx + 50, 150, bx + 50, enable_y)
        s.dot(bx + 50, enable_y)
        s.text(bx + 55, enable_y + 17, "Q%d" % digit, "n")
    s.text(760, 46, "Display, digit 7 (left) to digit 0 (right): data to all, "
                    "latch (LE) while the input is 0")


def calc8():
    s = Sheet()
    s.title("CALC8 - calculator with the MCS-4 chip set",
            "Block schematic: chips, buses and port assignment as in asm/calc8.asm",
            ["1 x 4004   CPU, 4 bits, 46 instructions",
             "3 x 4001   ROM 256 x 8 bits, one 4-bit port each",
             "1 x 4002   RAM 80 x 4 bits, one 4-bit output port",
             "1 x 4003   shift register, 10 stages (8 used)",
             "2 x 7404   inverters (8 of 12 used) ahead of the latch inputs",
             "8 x hex display, dot matrix, with latch and decoder",
             "16 keys as a 4 x 4 matrix, two-phase clock 740 kHz"])
    s.cpu_and_buses()
    s.chip(520, "4001  ROM 0", ["Addresses 000-0FF", "Port: 3 outputs", "", "IO0  IO1  IO2"])
    s.chip(700, "4001  ROM 1", ["Addresses 100-1FF", "Port: 4 inputs", "", "IO0-IO3"])
    s.chip(880, "4001  ROM 2", ["Addresses 200-2FF", "Port: 1 output", "", "IO0"])
    s.chip(1060, "4002  RAM 0", ["4 registers x 20 characters", "Port: 4 outputs", "", "O0-O3"], ram=True)
    s.sr4003(480, "Q0-Q7 upward")
    YDATA, YSTB = 180, 205
    s.line(595, 240, 595, YSTB, bus=True)
    s.line(595, YSTB, 1386, YSTB, bus=True)
    s.text(604, 228, "Q0-Q7", "n")
    hex_displays(s, YSTB, YDATA, invert=True)
    s.text(752, 170, "2 x 7404", "r", "end")
    s.box(735, 250, 215, 130, "Key matrix 4 x 4", ["Column 0: 0 1 2 3", "Column 1: 4 5 6 7",
                                                   "Column 2: 8 9 + -", "Column 3: x / = C"])
    s.line(745, YSTB, 745, 250)
    s.dot(745, YSTB)
    s.text(751, 238, "Q0-Q3", "n")
    s.line(775, 380, 775, 420, bus=True)
    s.text(783, 404, "Rows 0-3", "n")
    s.poly([(955, 420), (955, 404), (1010, 404), (1010, 349)])
    s.lamp(1010, 335, ("Minus", "lamp"))
    return s.footer([
        "Per column: put the digit on the display bus (WMP), clock the 4003 one stage, enable the outputs (E).",
        "A 1 walks through the 4003. The displays latch at 0, hence one inverter per digit (marked in red); "
        "the same Q line drives a key column, ROM 1 reads the rows.",
        "Not drawn: supply (pMOS: VSS = +5 V, VDD = -10 V), level shifting to displays and keys, "
        "decoupling diodes of the key matrix.",
    ])


def calc8s():
    s = Sheet()
    s.title("CALC8S - the same chips, without a single extra gate",
            "Block schematic as in asm/calc8s.asm: key columns from ROM 2, a zero walks through the 4003",
            ["1 x 4004   CPU, 4 bits, 46 instructions",
             "3 x 4001   ROM 256 x 8 bits, one 4-bit port each",
             "1 x 4002   RAM 80 x 4 bits, one 4-bit output port",
             "1 x 4003   shift register, 10 stages (9 used, Q8 = park position)",
             "no 7404, no NAND: the Q lines go straight to the displays",
             "8 x hex display, dot matrix, with latch and decoder",
             "16 keys as a 4 x 4 matrix, two-phase clock 740 kHz"])
    s.cpu_and_buses()
    s.chip(520, "4001  ROM 0", ["Addresses 000-0FF", "Port: 4 outputs", "", "CP DATA E Minus"])
    s.chip(700, "4001  ROM 1", ["Addresses 100-1FF", "Port: 4 inputs", "", "IO0-IO3"])
    s.chip(880, "4001  ROM 2", ["Addresses 200-2FF", "Port: 4 outputs", "", "Key columns 0-3"])
    s.chip(1060, "4002  RAM 0", ["4 registers x 20 characters", "Port: 4 outputs", "", "O0-O3"], ram=True)
    s.sr4003(480, "Q0-Q7 upward, Q8 free")
    YDATA, YSTB = 180, 205
    s.line(595, 240, 595, YSTB, bus=True)
    s.line(595, YSTB, 1386, YSTB, bus=True)
    s.text(604, 228, "Q0-Q7", "n")
    hex_displays(s, YSTB, YDATA, invert=False)
    s.box(735, 250, 215, 130, "Key matrix 4 x 4", ["Column 0: 0 1 2 3", "Column 1: 4 5 6 7",
                                                   "Column 2: 8 9 + -", "Column 3: x / = C"])
    s.line(775, 380, 775, 420, bus=True)
    s.text(783, 404, "Rows 0-3", "n")
    s.poly([(955, 420), (955, 392), (1000, 392), (1000, 315), (950, 315)], bus=True)
    s.text(1008, 360, "Columns 0-3", "n")
    s.text(1008, 374, "from ROM 2", "n")
    s.poly([(670, 420), (670, 395), (685, 395), (685, 386)])
    s.o.append('<circle cx="685" cy="372" r="14" fill="#fff" stroke="#111" stroke-width="2"/>')
    s.line(675, 362, 695, 382)
    s.line(695, 362, 675, 382)
    s.text(704, 406, "Minus", "n")
    return s.footer([
        "A zero walks through the 4003; each display is open while its Q line is 0. "
        "At rest the zero sits on Q8 and no display is open.",
        "After a key, DUPD writes all eight digits once (a display passed over must see the right digit), "
        "then quiet. Without a key: not a single latch event.",
        "The keyboard no longer hangs off the 4003 but off the ROM 2 port. Not drawn: supply, "
        "level shifting, decoupling diodes.",
    ])


def calc7():
    s = Sheet()
    s.title("CALC7 - red multiplexed seven-segment display, floating point",
            "Block schematic as in asm/calc7.asm: nine digits, shared segments, digit select by the 4003",
            ["1 x 4004   CPU, 4 bits, 46 instructions",
             "7 x 4001   ROM 256 x 8 bits (1,386-byte program), ports of ROM 0, 1, 2",
             "2 x 4002   RAM: arithmetic registers and display buffer",
             "1 x 4003   shift register, 10 stages (9 used)",
             "8 segment drivers (a-g, point), 9 digit drivers",
             "9 x red LED seven-segment digit, common cathode",
             "18 keys as a 5 x 4 matrix, two-phase clock 740 kHz"])
    s.cpu_and_buses(ram_end=1195, rams=2)
    s.chip(450, "4001  ROM 0", ["000-0FF", "Port: 3 outputs", "", "CP DATA E"], w=120)
    s.chip(580, "4001  ROM 1", ["100-1FF", "Port: 4 inputs", "", "Key rows"], w=120)
    s.chip(710, "4001  ROM 2", ["200-2FF", "Port: 4 outputs", "", "e f g point"], w=120)
    s.chip(840, "4001  ROM 3-6", ["300-6FF", "program only", "", "4 chips"], w=120)
    s.chip(970, "4002  RAM 0", ["Registers X Y T U", "Port: 4 outputs", "", "a b c d"], ram=True, w=120)
    s.chip(1100, "4002  RAM 1", ["Register W, buffer", "Port: unused", "", ""], ram=True, w=120)
    # 4003: CP, DATA, E come from ROM 0
    s.box(390, 240, 230, 90, "4003  Shift register", ["Q0-Q8 upward", "CP        DATA        E"], "#f6eefb")
    for dx, name, x2 in ((65, "CP", 485), (115, "DATA", 510), (165, "E", 535)):
        s.poly([(390 + dx, 330), (390 + dx, 380), (x2, 380), (x2, 420)])
        s.text(390 + dx + 4, 372, name, "n")
    # digit drivers and displays
    YQ = 205
    s.line(505, 240, 505, YQ, bus=True)
    s.line(505, YQ, 1420, YQ, bus=True)
    s.text(514, 228, "Q0-Q8", "n")
    s.o.append('<rect x="700" y="158" width="715" height="30" fill="#fff" stroke="#111" stroke-width="2"/>')
    s.text(1057, 178, "9 digit drivers (Q = 1: digit cathode to ground)", "s", "middle")
    YSEG = 60
    for n in range(9):
        bx = 700 + 80 * n
        pos = 8 - n
        s.box(bx, 70, 70, 76, "SG" if pos == 8 else "DS%d" % pos, ["8.", "red"], "#fbeeee")
        s.line(bx + 50, 146, bx + 50, 158)
        s.line(bx + 50, 188, bx + 50, YQ)
        s.dot(bx + 50, YQ)
        s.text(bx + 55, YQ + 17, "Q%d" % pos, "n")
        s.line(bx + 20, 70, bx + 20, YSEG)
        s.dot(bx + 20, YSEG)
    s.line(720, YSEG, 1420, YSEG, bus=True)
    s.text(700, 46, "Segment lines a-g and point to all digits (anode), via 8 segment drivers")
    s.poly([(1420, YSEG), (1420, 400), (1050, 400), (1050, 420)], bus=True)
    s.poly([(1420, 400), (1420, 410), (790, 410), (790, 420)], bus=True)
    s.text(1300, 392, "a b c d from RAM 0", "n")
    s.text(1300, 424, "e f g point from ROM 2", "n")
    s.box(1380, 230, 80, 60, "Segment", ["drivers, 8 x"], "#ffffff")
    # key matrix: columns on Q0-Q4, rows on ROM 1
    s.box(640, 250, 230, 130, "Key matrix 5 x 4", ["Columns on Q0-Q4", "Q0: 0 1 2 3   Q1: 4 5 6 7",
                                                     "Q2: 8 9 + -   Q3: x / = C", "Q4: . CE"])
    s.line(660, YQ, 660, 250)
    s.dot(660, YQ)
    s.poly([(700, 380), (700, 400), (640, 400), (640, 420)], bus=True)
    s.text(646, 396, "Rows 0-3", "n")
    return s.footer([
        "Per pass: segment pattern of the digit on the RAM 0 and ROM 2 ports, 4003 one step on, E on; "
        "the same Q line selects a key column.",
        "At the end of each pass E switches all digits off. During a calculation (up to 0.26 s) the display stays "
        "dark - that saves scanning in every loop.",
        "Floating point: 12 digits internally, 8 shown, rounded half up. Not drawn: supply, "
        "series resistors, decoupling diodes.",
    ])


def calc10e():
    """CALC7-10E, the evolution of CALC7: the same principle grown to fourteen positions, two 4003, an
    8 x 4 key matrix, a rounding switch and the fifteen ROMs of the RPN firmware."""
    s = Sheet()
    s.title("CALC7-10E - CALC7 evolved: 14 digits, RPN",
            "As in asm/calc10e.asm: the CALC7 principle grown, two 4003",
            ["1 x 4004   CPU, 4 bits, 46 instructions",
             "15 x 4001  ROM 256 x 8 bits (2,503-byte program), ports of ROM 0, 1, 2, 3",
             "4 x 4002   RAM: stack X Y Z T, LAST X, work, display buffer, flags, memories",
             "2 x 4003   shift registers in a chain, 20 stages (14 used)",
             "8 segment drivers (a-g, point), 14 digit drivers",
             "14 x LED seven-segment digit: sign, 10 mantissa, exponent sign and 2 digits",
             "31 keys as an 8 x 4 matrix, rounding switch, two-phase clock 740 kHz"])
    s.cpu_and_buses(ram_end=1195, rams=1)
    s.chip(450, "4001  ROM 0", ["000-0FF", "Port: 3 outputs", "", "CP DATA E"], w=110)
    s.chip(570, "4001  ROM 1", ["100-1FF", "Port: 4 inputs", "", "Key rows"], w=110)
    s.chip(690, "4001  ROM 2", ["200-2FF", "Port: 4 outputs", "", "e f g point"], w=110)
    s.chip(810, "4001  ROM 3", ["300-3FF", "Port: 1 input", "", "Rounding switch"], w=110)
    s.chip(930, "4001  ROM 4-14", ["400-EFF", "program only", "", "11 chips"], w=120)
    s.chip(1060, "4002  RAM 0-3", ["X Y Z T  L A B C", "D DSP ENT FLG  M0-M3", "Port RAM 0:", "a b c d"], ram=True, w=150)
    # 4003 chain: CP, DATA, E from ROM 0; Q9 of the first feeds the second
    s.box(330, 240, 270, 90, "4003 x 2  Shift registers", ["Q0-Q9 and Q10-Q19 in a chain", "CP        DATA        E"], "#f6eefb")
    for dx, name, x2 in ((65, "CP", 485), (115, "DATA", 505), (165, "E", 525)):
        s.poly([(330 + dx, 330), (330 + dx, 380), (x2, 380), (x2, 420)])
        s.text(330 + dx + 4, 372, name, "n")
    YQ = 205
    s.line(470, 240, 470, YQ, bus=True)
    s.line(470, YQ, 1440, YQ, bus=True)
    s.text(478, 228, "Q0-Q13", "n")
    s.o.append('<rect x="620" y="158" width="815" height="30" fill="#fff" stroke="#111" stroke-width="2"/>')
    s.text(1027, 178, "14 digit drivers (Q = 1: digit cathode to ground)", "s", "middle")
    YSEG = 60
    for n in range(14):
        bx = 620 + 58 * n
        pos = 13 - n
        s.box(bx, 70, 52, 76, "SG" if pos == 13 else "D%d" % pos, ["8.", ""], "#fbeeee")
        s.line(bx + 36, 146, bx + 36, 158)
        s.line(bx + 36, 188, bx + 36, YQ)
        s.dot(bx + 36, YQ)
        s.line(bx + 14, 70, bx + 14, YSEG)
        s.dot(bx + 14, YSEG)
    s.line(634, YSEG, 1440, YSEG, bus=True)
    s.text(620, 46, "Segment lines a-g and point to all digits (anode), via 8 segment drivers")
    s.poly([(1440, YSEG), (1440, 400), (1120, 400), (1120, 420)], bus=True)
    s.poly([(1440, 400), (1440, 410), (770, 410), (770, 420)], bus=True)
    s.text(1300, 392, "a b c d from RAM 0", "n")
    s.text(1300, 424, "e f g point from ROM 2", "n")
    # key matrix: columns on Q0-Q7, rows on ROM 1; the switch on ROM 3
    s.box(620, 250, 260, 130, "Key matrix 8 x 4", ["Columns on Q0-Q7 (31 keys)", "digits . CHS EEX ENTER CLx CLR",
                                                     "+ - x / x-y swap R-down LAST x 1/x", "sqrt x^2 STO RCL FIX SCI STD"])
    s.line(640, YQ, 640, 250)
    s.dot(640, YQ)
    s.poly([(680, 380), (680, 400), (600, 400), (600, 420)], bus=True)
    s.text(606, 396, "Rows 0-3", "n")
    s.box(900, 290, 120, 50, "Switch", ["13 / 10 digits"], "#ffffff")
    s.poly([(960, 340), (960, 395), (860, 395), (860, 420)])
    return s.footer([
        "Per pass: fourteen steps - segment pattern of the position on the RAM 0 and ROM 2 ports, the chain one step on, "
        "E on; Q0-Q7 also select a key column. As in CALC7, the display stays dark while it computes.",
        "Arithmetic on 13 digits (10 shown, 3 guard digits), exponent -99 to +99; with the switch on 10 digits every "
        "result is rounded once to ten. Reverse Polish Notation: each operator computes at once.",
        "Not drawn: supply, series resistors, decoupling diodes.",
    ])


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    if out.endswith(".svg"):                  # old call with a file name: take its directory
        out = os.path.dirname(out) or "."
    for name, fn in (("calc8", calc8), ("calc8s", calc8s), ("calc7", calc7), ("calc10e", calc10e)):
        path = os.path.join(out, "%s_schematic.svg" % name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(fn())
        print("written:", path)


if __name__ == "__main__":
    main()
