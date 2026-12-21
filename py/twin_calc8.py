#!/usr/bin/env python3
# MCS4-Twin - digital twin of the CALC8 calculator family (script run and user interface)
# Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Script run (for people and AI agents):
#   python3 twin_calc8.py --keys "12*34="            display as text
#   python3 twin_calc8.py --keys "12*34=" --json     state as JSON
#   python3 twin_calc8.py --keys "12*34=" --svg a.svg   display as image
#   python3 twin_calc8.py --keys "12*34=" --trace  execution log with times
# Browser user interface, emulation at original speed:
#   python3 twin_calc8.py --serve            port 4004, or --serve PORT
#   python3 twin_calc8.py --fw calc8s ...    firmware CALC8S (changed digits only)
# Tabs: Calculator, Lab, Block diagram (live), CPU, Design study, Display, History, Documents.
# /141pf: the Busicom 141-PF with its original ROM - calculator (keyboard, switches, lamps, paper strip,
# drum), lab (logic analyzer), block diagram from the manifest, CPU with the pseudo-code machine, source.
# Python standard library only, nothing to install.
import argparse
import collections
import json
import os
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "..", "web")          # landing page, served at /landing/
LANDING_IMAGES = {"busicom141pf_twin.jpg": "image/jpeg", "busicom141pf_touch.png": "image/png",
                  "busicom141pf_lab.jpg": "image/jpeg", "busicom141pf_block.jpg": "image/jpeg",
                  "touch_landscape.png": "image/png", "touch_splash.jpg": "image/jpeg", "flash_console.jpg": "image/jpeg",
                  "card_calc8.jpg": "image/jpeg", "card_calc8s.jpg": "image/jpeg", "card_calc7.jpg": "image/jpeg",
                  "card_calc10e.jpg": "image/jpeg", "vm141_touch.png": "image/png", "vm141_trace.jpg": "image/jpeg",
                  # step by step in the browser (static, also on GitHub Pages): page, engines, data, picture
                  "demo.html": "text/html; charset=utf-8", "mcs4_141.js": "text/javascript; charset=utf-8",
                  "demo141_data.js": "text/javascript; charset=utf-8", "mcs4_141_bundle.js": "text/javascript; charset=utf-8", "vm_layers.svg": "image/svg+xml",
                  "dna.gif": "image/gif"}
sys.path.insert(0, HERE)
import mcs4                                              # noqa: E402

FIRMWARE = os.path.join(HERE, "..", "firmware")                     # the release image, tracked in Git
TOUCH_DIST = os.path.join(HERE, "..", "esp32", "idf", "dist")       # local builds
PAGES = "https://artkeller.github.io/MCS4-Twin/"


def touch_firmware():
    """The touch firmware of this release for the web flasher: (file name, local path or None).
    Local: firmware/ (in Git, written by esp32/idf/build_touch.sh), else esp32/idf/dist. Missing: the copy on GitHub Pages."""
    name = "mcs4_touch_28b_%s.bin" % mcs4.VERSION
    for d in (FIRMWARE, TOUCH_DIST):
        path = os.path.join(d, name)
        if os.path.isfile(path):
            return name, path
    return name, None


def touch_manifest(local=True):
    """ESP Web Tools manifest: the merged image at offset 0. local=False or no local image: absolute URL on
    GitHub Pages (Pages allows cross-origin reads)."""
    name, path = touch_firmware()
    part = name if (local and path) else PAGES + "firmware/" + name
    return {"name": "MCS4-Twin for the Waveshare ESP32-S3-Touch-LCD-2.8B", "version": mcs4.VERSION,
            "new_install_prompt_erase": True, "builds": [{"chipFamily": "ESP32-S3", "parts": [{"path": part, "offset": 0}]}]}
from mcs4 import asm as asmdef, content, render, trace_calc8, ui_text     # noqa: E402
from mcs4.asm import assemble_file                       # noqa: E402
from mcs4.load import JobLog, JobLogRPN, LoadMeter, ranges_for        # noqa: E402
from mcs4.board_calc7 import Calc7Board                  # noqa: E402
from mcs4.board_calc10e import Calc10EBoard, KEYS as KEYS10E, KEYS_SC, IDLE_OPER as IDLE_OPER10E, IDLE_OPER_S, IDLE_OPER_SP, IDLE_OPER_SC   # noqa: E402
from mcs4.board_calc8 import Calc8Board                  # noqa: E402
from mcs4.cpu import CYCLES_PER_SECOND                   # noqa: E402
from mcs4.trace_calc8 import Calc8Trace                 # noqa: E402
from mcs4.trace_10e import Calc10ETrace                 # noqa: E402
from mcs4.twin141 import Twin141, default_rom as rom141, default_asm as asm141, source_lines  # noqa: E402
from mcs4 import vm141                                    # noqa: E402

FACTOR_MIN, FACTOR_MAX = 0.0001, 1.0    # selectable speed: 0.01 % to 100 % of the original


FIRMWARES = {
    "calc8": "CALC8: hex displays with memory, rewritten in every pass (wiring as in 1972)",
    "calc8s": "CALC8S: key columns on ROM 2, displays written only after a key, no extra parts",
    "calc7": "CALC7: nine multiplexed seven-segment digits, 12-digit floating point (market solution 1972)",
    "calc10e": "CALC7-10E: the evolution of CALC7 - ten digits with exponent, RPN stack, square root, guard digits",
}
SCRIPT_FIRMWARES = ("calc8", "calc8s", "calc7")        # script mode; CALC7-10E has py/mcs4_10e.py
LINE7 = ("calc7", "calc10e")                           # the CALC7 line: seven segments, floating point
ALL_KEYS = "0123456789+-*/=C.E"
SOROBAN10E = "calc10e_s"                               # the firmware of CALC7-10E with the engine on SOROBAN
SOROBAN10EP = "calc10e_sp"                             # ... and on SOROBAN+ (the interpreter planned in, TICK)
SC10E = "calc10sc"                                     # CALC7-10SC: asm/calc10sc.asm, /S+ with SCI = 1 (docs/CALC7_10SC.md)
ENGINES10E = ("4004", "soroban", "soroban+", "sc")     # the four ROMs of the CALC7-10E board
ENGINE_ROM = {"soroban": SOROBAN10E, "soroban+": SOROBAN10EP, "sc": SC10E}


def load_firmwares(asm_dir):
    """Assembles all known firmwares; returns {name: assembler result}."""
    out = {name: assemble_file(os.path.join(asm_dir, name + ".asm")) for name in FIRMWARES}
    for name in (SOROBAN10E, SOROBAN10EP):            # CALC7-10E/S and /S+: the same board, other ROMs
        path = os.path.join(asm_dir, name + ".asm")
        if os.path.isfile(path):
            out[name] = assemble_file(path)
    path = os.path.join(asm_dir, SC10E + ".asm")        # generated from calc10e_sp.asm (packaging/make_sc_asm.py)
    if os.path.isfile(path):
        out[SC10E] = assemble_file(path)
    return out


def make_board(asm, fw, model):
    if fw == "calc7":
        board = Calc7Board(asm.binary(), model)
    elif fw == "calc10e":
        sc = "KLN" in asm.symbols
        idle = IDLE_OPER_SC if sc else IDLE_OPER_SP if "TICKS" in asm.symbols else IDLE_OPER_S if "SBNEXT" in asm.symbols else IDLE_OPER10E
        board = Calc10EBoard(asm.binary(), model, idle, keys=KEYS_SC if sc else None)
    else:
        board = Calc8Board(asm.binary(), model, variant=fw)
    # load meter: cycles outside the scan loop declared in boards/<fw>.board.json, jobs per key
    ranges = ranges_for(asm, fw)
    board.joblog = None
    if ranges:
        board.cpu.meter = LoadMeter(ranges)
        board.joblog = (JobLogRPN if fw == "calc10e" else JobLog)(board.cpu.meter)
        press = board.key_down

        def key_down(ch, press=press, log=board.joblog):
            log.key_down(ch if len(ch) > 1 else ch.upper())
            return press(ch)
        board.key_down = key_down
    board.cpu.run_cycles(2000)
    return board


def make_trace(board, fw, symbols):
    return (Calc10ETrace if fw == "calc10e" else Calc8Trace)(board, symbols)


# debounce counter of the firmware (status character): CALC8/CALC7 register 3, CALC7-10E register FLG (11)
DEBOUNCE_STAT = {"calc10e": 11 * 4 + 3}


class Twin:
    """Runs the board in a background thread, paced against the clock."""

    def __init__(self, firmwares, fw, model, matrix):
        self.firmwares = firmwares
        self.model = model
        self.matrix = matrix
        self.lock = threading.Lock()
        self.fw = fw
        self.engine = "4004"        # CALC7-10E: the ROM - CALC7-10E ("4004"), /S ("soroban") or /S+ ("soroban+")
        self.board = make_board(firmwares[fw], fw, model)
        self.trace = make_trace(self.board, fw, firmwares[fw].symbols)
        self.factor = 1.0
        self.paused = False
        self.speed = 0.0
        self.running = True
        self._rebase = True
        self._acc = 0.0             # cycle credit, including fractions at low speed
        # Key buffer ("lab assistant"): holds a tapped key until the
        # scan has seen it, and waits out the debounce time between two keys
        self.queue = []             # tapped keys not yet pressed
        self.held = ""              # key currently pressed by the buffer
        self._phase = 0             # 1 = waiting for a read, 2 = holding one more pass
        self._mark = 0
        self._idle_mark = 0
        self.bus_log = collections.deque(maxlen=64)
        self._io_reset()

    def load(self, fw):
        """Switches firmware and board; emulation restarts at power-on."""
        if fw not in self.firmwares or fw in (SOROBAN10E, SOROBAN10EP, SC10E):
            return False
        with self.lock:
            self.fw = fw
            asm = self.firmwares[self._image(fw)]
            switch = self.board.switch if fw == "calc10e" and hasattr(self.board, "switch") else 0
            self.board = make_board(asm, fw, self.model)
            if fw == "calc10e":
                self.board.switch = switch
            self.trace = make_trace(self.board, fw, asm.symbols)
            self.queue = []
            self.held = ""
            self._phase = 0
            self._mark = self._idle_mark = 0
            self._rebase = True
            self._io_reset()
            self.bus_log.clear()
        return True

    # ---- CPU accesses to the chips (for the pills in the block diagram) ----
    IO_NAMES = {0x0: ("ram", "wr", "WRM"), 0x1: ("ram", "port", "WMP"), 0x2: ("rom", "port", "WRR"),
                0x4: ("ram", "wr", "WR0"), 0x5: ("ram", "wr", "WR1"), 0x6: ("ram", "wr", "WR2"),
                0x7: ("ram", "wr", "WR3"), 0x8: ("ram", "rd", "SBM"), 0x9: ("ram", "rd", "RDM"),
                0xA: ("rom", "port", "RDR"), 0xB: ("ram", "rd", "ADM"), 0xC: ("ram", "rd", "RD0"),
                0xD: ("ram", "rd", "RD1"), 0xE: ("ram", "rd", "RD2"), 0xF: ("ram", "rd", "RD3")}

    def _io_reset(self):
        """Counters since the last state request: per ROM instruction fetches and port accesses,
        per RAM reads, writes and port; plus the share of cycles with valid display data."""
        self.io_rom = [[0, 0] for _ in range(16)]
        self.io_ram = [[0, 0, 0] for _ in range(4)]
        self.io_live = 0
        self.io_total = 0
        self.io_events = []

    # ---- Data bus D0-D3 in the eight phases of a machine cycle (slow motion and step only) ----
    TWO_WORD = (0x1, 0x4, 0x5, 0x7)          # JCN, JUN, JMS, ISZ; FIM handled separately

    def _bus_pre(self, cpu):
        pc = cpu.addr[cpu.sp]
        mi = (cpu.cm << 8) | cpu.src
        regs = (cpu.acc, cpu.cy, cpu.cm, tuple(cpu._rg(i) for i in range(16)))
        return (pc, cpu.rom[pc], cpu.rom[(pc + 1) & 0xFFF], cpu.acc, cpu.ram[mi], cpu.cycles, regs)

    # What an instruction changes inside the 4004 - registers, accumulator, carry, program flow.
    # None of this travels over the bus; the page shows it in grey on request ("show internal").
    # Per OPR (and OPA for E/F): the registers the instruction writes, read back after execution.
    _IN_F = {0x0: "ac", 0x1: "c", 0x2: "ac", 0x3: "c", 0x4: "a", 0x5: "ac", 0x6: "ac", 0x7: "ac",
             0x8: "ac", 0x9: "ac", 0xA: "c", 0xB: "ac", 0xC: "a", 0xD: "m"}

    @classmethod
    def _internal(cls, cpu, pre, words):
        """List of [name, value]: registers written (value after execution) and the program flow
        (jmp / nojmp / call / ret with the address). Empty for pure bus instructions (SRC, writes)."""
        pc, op = pre[0], pre[1]
        acc0, cy0, cm0, r0 = pre[6]
        opr, opa = op >> 4, op & 15
        npc = cpu.addr[cpu.sp]
        seq = (pc + words) & 0xFFF
        out = []

        def reg(n):
            out.append(["R%d" % n, cpu._rg(n)])

        def pair(n):
            out.append(["R%dR%d" % (n & 14, (n & 14) + 1), (cpu._rg(n & 14) << 4) | cpu._rg((n & 14) + 1)])

        def regs(kinds):
            if "a" in kinds:
                out.append(["ACC", cpu.acc])
            if "c" in kinds:
                out.append(["CY", cpu.cy])
            if "m" in kinds:
                out.append(["CM", cpu.cm])

        def cond():
            out.append(["jmp", npc] if npc != seq else ["nojmp", None])
        if opr == 0x0 and opa == 0:
            out.append(["nop", None])
        elif opr == 0x1:
            cond()
        elif opr == 0x2 and not opa & 1:
            pair(opa)                                               # FIM
        elif opr == 0x3:
            if opa & 1:
                out.append(["jmp", npc])                            # JIN
            else:
                pair(opa)                                           # FIN
        elif opr == 0x4:
            out.append(["jmp", npc])
        elif opr == 0x5:
            out.append(["call", npc])
        elif opr == 0x6:
            reg(opa)
        elif opr == 0x7:
            reg(opa)
            cond()
        elif opr in (0x8, 0x9):
            regs("ac")
        elif opr in (0xA, 0xD):
            regs("a")
        elif opr == 0xB:
            regs("a")
            reg(opa)
        elif opr == 0xC:
            regs("a")
            out.append(["ret", npc])
        elif opr == 0xE:
            if opa in (0x8, 0xB):
                regs("ac")
            elif opa in (0x9, 0xA) or opa >= 0xC:
                regs("a")
        elif opr == 0xF and opa in cls._IN_F:
            regs(cls._IN_F[opa])
        elif not (opr == 0x2 and opa & 1):
            # 4040 additions and anything else: what changed, read from the registers
            if cpu.acc != acc0:
                out.append(["ACC", cpu.acc])
            if cpu.cy != cy0:
                out.append(["CY", cpu.cy])
            if cpu.cm != cm0:
                out.append(["CM", cpu.cm])
            for i in range(16):
                if cpu._rg(i) != r0[i]:
                    reg(i)
            if npc != seq:
                out.append(["jmp", npc])
        return out

    def _bus_post(self, cpu, pre):
        """Reconstructs the bus contents per phase as in the MCS-4 manual: A1-A3 address
        (4004 to the ROMs), M1/M2 instruction (ROM to 4004), X2/X3 data for SRC and I/O.
        Per phase [value, direction, source, target]; direction o = 4004 drives, i = chip drives;
        None = no transfer on the bus."""
        pc, op, b2, acc0, ram0, c0 = pre[:6]
        opr, opa = op >> 4, op & 15

        def fetch(addr, byte):
            chip = "rom%d" % (addr >> 8)
            return [[addr & 15, "o", "cpu", "rom"], [(addr >> 4) & 15, "o", "cpu", "rom"],
                    [addr >> 8, "o", "cpu", "rom"], [byte >> 4, "i", chip, "cpu"],
                    [byte & 15, "i", chip, "cpu"], None, None, None]
        ph = fetch(pc, op)
        src = cpu.src
        ramc = "ram%d" % (((cpu.cm << 2) | (src >> 6)) & 3)
        romc = "rom%d" % (src >> 4)
        if opr == 0x2 and opa & 1:                                  # SRC to all RAMs and ROMs
            ph[6] = [src >> 4, "o", "cpu", "io"]
            ph[7] = [src & 15, "o", "cpu", "io"]
        elif opr == 0xE:
            if opa in (0x0, 0x1, 0x4, 0x5, 0x6, 0x7):              # WRM WMP WR0-WR3
                ph[6] = [acc0, "o", "cpu", ramc]
            elif opa == 0x2:                                        # WRR
                ph[6] = [acc0, "o", "cpu", romc]
            elif opa in (0x8, 0xB):                                 # SBM ADM
                ph[6] = [ram0, "i", ramc, "cpu"]
            elif opa == 0xA:                                        # RDR
                ph[6] = [cpu.acc, "i", romc, "cpu"]
            elif opa == 0x9 or opa >= 0xC:                          # RDM RD0-RD3
                ph[6] = [cpu.acc, "i", ramc, "cpu"]
        out = [{"c": c0, "pc": pc, "w": 1, "ph": ph}]
        if opr in self.TWO_WORD or (opr == 0x2 and not opa & 1):    # second instruction word
            a2 = (pc + 1) & 0xFFF
            out.append({"c": c0 + 1, "pc": pc, "w": 2, "ph": fetch(a2, b2)})
        elif opr == 0x3 and not opa & 1:                            # FIN: table value
            a2 = ((pc + 1) & 0xF00) | (cpu.r[0] << 4) | cpu.r[1]
            out.append({"c": c0 + 1, "pc": pc, "w": 2, "fin": 1, "ph": fetch(a2, cpu.rom[a2])})
        # the instruction executes in the X phases of its last cycle (for two-word ones the second)
        out[-1]["in"] = self._internal(cpu, pre, len(out) if not out[-1].get("fin") else 1)
        self.bus_log.extend(out)

    def _probe(self, cpu):
        """Assigns the next instruction to a chip before it executes."""
        pc = cpu.addr[cpu.sp]
        op = cpu.rom[pc]
        self.io_rom[pc >> 8][0] += 1
        if op >> 4 == 0xE:
            what = self.IO_NAMES.get(op & 15)
            if what:
                kind, acc, name = what
                src = cpu.src
                if kind == "rom":
                    chip = src >> 4
                    self.io_rom[chip][1] += 1
                else:
                    chip = ((cpu.cm << 2) | (src >> 6)) & 3
                    self.io_ram[chip][{"rd": 0, "wr": 1, "port": 2}[acc]] += 1
                if len(self.io_events) < 12:
                    self.io_events.append([kind, chip, acc, name, pc, src])


    def loop(self):
        cpu = self.board.cpu
        last = time.perf_counter()
        mark_t, mark_c = last, cpu.cycles
        while self.running:
            now = time.perf_counter()
            with self.lock:
                cpu = self.board.cpu
                if self._rebase:
                    self._rebase = False
                    self._acc = 0.0
                    self.speed = self.factor
                    mark_t, mark_c = now, cpu.cycles
                elif not self.paused:
                    # top up the cycle credit (catch up at most 0.25 s) and run it;
                    # a two-cycle instruction may overdraw the credit by one cycle
                    self._acc += min(now - last, 0.25) * CYCLES_PER_SECOND * self.factor
                    n = 0
                    hooks = self.trace.hooks
                    b = self.board
                    live = "_lit" if self.fw in LINE7 else "_open"
                    self.trace.fine = fine = self.factor <= 0.0101
                    while self._acc >= 1.0:
                        h = hooks.get(cpu.addr[cpu.sp])
                        if h:
                            h()
                        self._probe(cpu)
                        pre = self._bus_pre(cpu) if fine else None
                        c = cpu.step()
                        if pre:
                            self._bus_post(cpu, pre)
                        self._acc -= c
                        self.io_total += c
                        if getattr(b, live):
                            self.io_live += c
                        n += 1
                        if n & 31 == 0:
                            self._service_latch()
                self._service_latch()
            last = now
            if now - mark_t >= 1.0:
                self.speed = (cpu.cycles - mark_c) / ((now - mark_t) * CYCLES_PER_SECOND)
                mark_t, mark_c = now, cpu.cycles
            time.sleep(0.002)

    QUEUE_MAX = 32      # key buffer: enough for a full calculation with two eight-digit numbers
    IDLE_READS = 8      # after debouncing, one more full quiet pass
    HOLD_READS = 8      # one full pass after the first read
    DEBOUNCE = 15       # status character 3 in register 3: debounce counter of both firmwares

    def _service_latch(self):
        """Advances the key buffer; call only while holding the lock."""
        b = self.board
        if b.keys or b.cpu.stat[DEBOUNCE_STAT.get(self.fw, self.DEBOUNCE)]:
            self._idle_mark = b.reads       # start counting only once the firmware is ready again
        if self._phase == 0:
            if self.queue and not b.keys and b.reads - self._idle_mark >= self.IDLE_READS:
                self.held = self.queue.pop(0)
                b.key_down(self.held)
                self.trace.add("LABOR", "lab_down", (self.held,))
                self._mark = b.hits
                self._phase = 1
        elif self._phase == 1:
            if b.hits > self._mark:
                self._mark = b.reads + self.HOLD_READS
                self._phase = 2
        elif b.reads >= self._mark:
            b.key_up(self.held)
            self.trace.add("LABOR", "lab_up", (self.held,))
            self.held = ""
            self._phase = 0

    def state(self):
        with self.lock:
            b = self.board
            cpu = b.cpu
            st = cpu.stat
            io = {"rom": self.io_rom[:16], "ram": self.io_ram, "bus": list(self.bus_log),
                  "live": round(self.io_live / self.io_total, 3) if self.io_total else None,
                  "ev": self.io_events}
            self._io_reset()
            load = b.joblog.view() if b.joblog else None
            if self.fw in LINE7:
                out = (self._state10e if self.fw == "calc10e" else self._state7)(b, cpu, st)
                out["io"] = io
                out["load"] = load
                return out
            return {"io": io, "load": load,
                "latch": list(b.latch), "minus": b.minus, "display": b.display(),
                "cycles": cpu.cycles, "seconds": cpu.cycles / CYCLES_PER_SECOND,
                "speed": 0.0 if self.paused else self.speed, "factor": self.factor,
                "paused": self.paused, "model": cpu.model, "matrix": self.matrix, "version": mcs4.VERSION,
                "dir": os.path.abspath(os.path.join(HERE, "..")),
                "sr": b.sr, "en": b.en, "cp": b.cp, "bus": b.bus, "keys": b.keys,
                "rows": b.rows(), "queue": list(self.queue), "held": self.held,
                "rom_port": list(cpu.rom_port[:3]),
                "fw": self.fw, "variant": b.variant, "cols": b.cols, "strobes": b.strobes,
                "pc": cpu.pc, "acc": cpu.acc, "cy": cpu.cy, "src": cpu.src,
                "r": list(cpu.r), "addr": list(cpu.addr), "sp": cpu.sp,
                "x": list(cpu.ram[0:16]), "y": list(cpu.ram[16:32]), "t": list(cpu.ram[32:48]),
                "flags": {"sx": st[0], "sy": st[4], "st": st[8], "op": st[12] if st[12] < 5 else 0,
                          "neu": st[13], "err": st[14], "deb": st[15]},
            }

    def _state7(self, b, cpu, st):
        def reg(base):
            si = (base >> 4) * 4
            return {"d": list(cpu.ram[base:base + 16]), "s": st[si], "p": st[si + 1]}
        now = cpu.cycles
        return {
            "fw": self.fw, "variant": "calc7", "model": cpu.model, "matrix": self.matrix,
            "version": mcs4.VERSION, "dir": os.path.abspath(os.path.join(HERE, "..")),
            "display": b.display(), "segs": list(b.pattern),
            "age": [min(now - t, 10 ** 7) for t in b.last_on], "lit": (b.sr & 0x1FF) if b.en else 0,
            "cycles": now, "seconds": now / CYCLES_PER_SECOND, "speed": 0.0 if self.paused else self.speed,
            "factor": self.factor, "paused": self.paused, "strobes": b.strobes,
            "sr": b.sr, "en": b.en, "cp": b.cp, "seg_lo": b.seg_lo, "seg_hi": b.seg_hi,
            "keys": b.keys, "rows": b.rows(), "queue": list(self.queue), "held": self.held,
            "rom_port": list(cpu.rom_port[:3]), "pc": cpu.pc, "acc": cpu.acc, "cy": cpu.cy,
            "src": cpu.src, "r": list(cpu.r), "addr": list(cpu.addr), "sp": cpu.sp,
            "regs": {"X": reg(0x00), "Y": reg(0x10), "T": reg(0x20), "U": reg(0x40), "W": reg(0x60)},
            "dbuf": list(cpu.ram[0x50:0x5A]),
            "flags": {"op": st[12] if st[12] < 5 else 0, "neu": st[13], "err": st[14], "deb": st[15],
                      "point": st[28], "intd": st[29]},
        }

    def _state10e(self, b, cpu, st):
        """CALC7-10E: fourteen positions, the 20-stage 4003 chain, 31 keys, the switch, and the 4002s with
        their 13-digit numbers (as in RAM: sign in status 0, exponent + 128 in status 1-2)."""
        now = cpu.cycles

        def num(r):
            base, si = r * 16, r * 4
            d = [cpu.ram[base + 12 - i] for i in range(13)]
            e = st[si + 1] * 16 + st[si + 2] - 128
            return {"d": d, "s": st[si], "e": e, "z": not any(d)}
        flg = 11 * 16
        return {
            "fw": self.fw, "variant": "calc10e", "model": cpu.model, "matrix": self.matrix,
            "engine": self.engine, "listing": self._image(self.fw),
            "fkey": bool(self.fw == "calc10e" and self.engine == "sc" and self.board.cpu.stat[9 * 4]),   # f pending (DSP status 0)
            "version": mcs4.VERSION, "dir": os.path.abspath(os.path.join(HERE, "..")),
            "display": b.display(), "segs": list(b.pattern),
            "age": [min(now - t, 10 ** 7) for t in b.last_on], "lit": (b.sr & 0x3FFF) if b.en else 0,
            "cycles": now, "seconds": now / CYCLES_PER_SECOND, "speed": 0.0 if self.paused else self.speed,
            "factor": self.factor, "paused": self.paused, "strobes": b.strobes,
            "sr": b.sr, "en": b.en, "cp": b.cp, "seg_lo": b.seg_lo, "seg_hi": b.seg_hi, "switch": b.switch,
            "keys": b.keys, "rows": b.rows(), "cols": b._col_mask(), "queue": list(self.queue), "held": self.held,
            "rom_port": list(cpu.rom_port[:4]), "ram_port": cpu.ram_port[0] if hasattr(cpu, "ram_port") else 0,
            "pc": cpu.pc, "acc": cpu.acc, "cy": cpu.cy,
            "src": cpu.src, "r": list(cpu.r), "addr": list(cpu.addr), "sp": cpu.sp,
            "nums": {n: num(r) for n, r in (("X", 0), ("Y", 1), ("Z", 2), ("T", 3), ("LAST X", 4), ("A", 5),
                                             ("B", 6), ("C", 7), ("D", 8), ("M0", 12), ("M1", 13), ("M2", 14),
                                             ("M3", 15))},
            "ram16": [list(cpu.ram[r * 16:r * 16 + 16]) + list(st[r * 4:r * 4 + 4]) for r in range(16)],
            "flags": {"lift": st[44], "entry": st[45], "err": st[46], "deb": st[47],
                      "prefix": cpu.ram[flg], "mode": cpu.ram[flg + 1], "n": cpu.ram[flg + 2]},
        }

    def tap(self, text):
        """A key sequence for the key buffer, e.g. '12[ENTER]3+' (CALC7-10E) or '12*34=' (the others)."""
        keys = Calc10EBoard.tokens(text) if self.fw == "calc10e" else [c for c in text if not c.isspace()]
        with self.lock:
            if self.fw == "calc10e":
                ok = all(k in self.board.keynames and k for k in keys)
            else:
                keys = ["." if k == "," else k.upper() for k in keys]
                ok = all(len(k) == 1 and k in self.board.keys_text for k in keys)
            if not keys or not ok or len(self.queue) + len(keys) > self.QUEUE_MAX * 2:
                return False
            self.queue.extend(keys)
        return True

    def _image(self, fw):
        if fw != "calc10e":
            return fw
        name = ENGINE_ROM.get(self.engine)
        return name if name in self.firmwares else fw

    def set_engine(self, engine):
        """CALC7-10E: the ROM of the same board - CALC7-10E (4004 code), CALC7-10E/S (parts in SOROBAN byte code,
        docs/SOROBAN.md) or CALC7-10E/S+ (the interpreter planned in, docs/SOROBAN_PLUS.md). Like a power-on
        with the other ROM; the switch stays. True/False select /S or CALC7-10E (as before)."""
        if engine is True:
            engine = "soroban"
        elif engine is False or engine is None:
            engine = "4004"
        if self.fw != "calc10e" or engine not in ENGINES10E:
            return False
        if engine != "4004" and ENGINE_ROM[engine] not in self.firmwares:
            return False
        self.engine = engine
        return self.load("calc10e")

    def set_switch(self, ten):
        """CALC7-10E: rounding switch, 1 = ten digits only (as pocket calculators of the 1970s)."""
        with self.lock:
            if self.fw != "calc10e":
                return False
            self.board.switch = 1 if ten else 0
        return True

    def key(self, k, down, latch=False):
        if self.fw == "calc10e":
            if not k or k not in self.board.keynames:
                return False
            with self.lock:
                if latch:
                    if len(self.queue) >= self.QUEUE_MAX:
                        return False
                    self.queue.append(k)
                else:
                    (self.board.key_down if down else self.board.key_up)(k)
            return True
        if k == ",":
            k = "."
        if len(k) != 1 or k.upper() not in self.board.keys_text:
            return False
        with self.lock:
            if latch:
                if len(self.queue) >= self.QUEUE_MAX:
                    return False        # buffer full: the key is rejected, not silently dropped
                self.queue.append(k.upper())
            else:
                (self.board.key_down if down else self.board.key_up)(k)
        return True

    def set_speed(self, req):
        with self.lock:
            if "factor" in req:
                f = float(req["factor"])
                if not FACTOR_MIN <= f <= FACTOR_MAX:
                    return False
                self.factor = f
            if "paused" in req:
                self.paused = bool(req["paused"])
            self._rebase = True
        return True

    def step(self, n):
        with self.lock:
            if not self.paused or not 1 <= n <= 1000:
                return False
            self.trace.fine = True
            cpu = self.board.cpu
            for _ in range(n):
                h = self.trace.hooks.get(cpu.addr[cpu.sp])
                if h:
                    h()
                self._probe(cpu)
                pre = self._bus_pre(cpu)
                c = cpu.step()
                self._bus_post(cpu, pre)
                self.io_total += c
                if getattr(self.board, "_lit" if self.fw in LINE7 else "_open"):
                    self.io_live += c
                self._service_latch()
        return True

    def trace_since(self, n):
        with self.lock:
            return [dict(l) for l in self.trace.since(n)]

    def trace_clear(self):
        with self.lock:
            self.trace.clear()
        return True


def build_asm_page(firmwares, back, back_key):
    """Assembler page: the source of every firmware line by line with address and bytes, symbols and
    sizes, highlighted in the browser. back/back_key: target and label of the way back (the twin, or
    the project page on GitHub Pages, see packaging/make_site.py)."""
    firmwares = dict(firmwares)
    p141 = os.path.join(HERE, "..", "asm", "busicom141pf.asm")      # the 141-PF of 1971: our disassembly, with
    if "busicom141pf" not in firmwares and os.path.isfile(p141):    # Busicom's pseudo code in our mnemonics
        firmwares["busicom141pf"] = assemble_file(p141)
    asm_data = {name: {"lines": a.code_lines, "symbols": a.symbols, "bytes": len(a.image)}
                for name, a in firmwares.items()}
    m4040 = set(asmdef.NOARG_4040)
    mnemonics = {"m4004": sorted((set(asmdef.NOARG) | set(asmdef.REG) | set(asmdef.DATA4) | set(asmdef.PAIR) |
                                  set(asmdef.TWO_BYTE)) - m4040),
                 "m4040": sorted(m4040), "cond": sorted(asmdef.COND)}
    with open(os.path.join(HERE, "mcs4", "asm_page.html"), encoding="utf-8") as f:
        page = f.read()
    return (page.replace("__ASMDATA__", json.dumps(asm_data).replace("</", "<\\/"))
            .replace("__MNEMONICS__", json.dumps(mnemonics))
            .replace("__UITEXT__", json.dumps({"ui": ui_text.UI}).replace("</", "<\\/"))
            .replace("__BACK__", back).replace("__BACKKEY__", back_key)
            .replace("__MAGIC__", mcs4.MAGIC).replace("__YEAR__", time.strftime("%Y")))


def landing_html():
    """The start page with its Background section filled in: the whole design study (all acts and what
    concerns them all), the timeline and the documents - the parts that belong to no single board."""
    with open(os.path.join(WEB, "index.html"), encoding="utf-8") as f:
        page = f.read()
    c = content.as_dict()
    # outlook and epilogue have sections of their own on the start page: not twice
    keep = [i for i, sec in enumerate(content.DESIGN) if not sec["title"].startswith(("Outlook", "Epilogue"))]
    bg = {"langs": c["langs"], "design_board": [c["design_board"][i] for i in keep]}
    for code, _ in content.LANGS:
        bg[code] = {k: c[code][k] for k in ("history", "docs", "sources")}
        bg[code]["design"] = [c[code]["design"][i] for i in keep]
    return page.replace("__BACKGROUND__", json.dumps(bg).replace("</", "<\\/"))


def make_handler(twin):
    listing = {name: asm.code_lines for name, asm in twin.firmwares.items()}
    with open(os.path.join(HERE, "mcs4", "twin_page.html"), encoding="utf-8") as f:
        page = f.read()
    fonts = json.dumps({m: [render.glyph(m, v) for v in range(16)] for m in sorted(render.FONTS)})
    page = (page.replace("__FONTS__", fonts).replace("__MATRIX__", twin.matrix)
            .replace("__LISTING__", json.dumps(listing).replace("</", "<\\/"))
            .replace("__CONTENT__", json.dumps(content.as_dict()).replace("</", "<\\/"))
            .replace("__FIRMWARES__", json.dumps(FIRMWARES))
            .replace("__UITEXT__", json.dumps({"ui": ui_text.UI, "trmsg": trace_calc8.MSG,
                                               "trblock": trace_calc8.BLOCK}).replace("</", "<\\/"))
            .replace("__KEYS__", ALL_KEYS).replace("__MAGIC__", mcs4.MAGIC)
            .replace("__YEAR__", time.strftime("%Y"))).encode("utf-8")

    asm_page = build_asm_page(twin.firmwares, "/", "asm_back").encode("utf-8")
    # V2: the board bar on every board page, right after <body>
    with open(os.path.join(HERE, "mcs4", "boardbar.html"), encoding="utf-8") as f:
        boardbar = f.read().replace("__MAGIC__", mcs4.MAGIC)

    def with_bar(html):
        i = html.index(">", html.index("<body")) + 1
        return html[:i] + "\n" + boardbar + html[i:]
    page = with_bar(page.decode("utf-8")).encode("utf-8")
    # Busicom 141-PF: a page and an engine of its own (started with the first request of the page)
    with open(os.path.join(HERE, "mcs4", "twin141_page.html"), encoding="utf-8") as f:
        page141 = with_bar(f.read().replace("__MAGIC__", mcs4.MAGIC).replace("__YEAR__", time.strftime("%Y"))).encode("utf-8")
    t141 = getattr(twin, "t141", None) or Twin141(rom141())
    twin.t141 = t141
    src141 = json.dumps(source_lines(asm141())).encode()
    with open(rom141(), "rb") as f:
        _r141 = f.read()
    vm141json = json.dumps({**vm141.table_json(), "lst": vm141.lst(_r141).split("\n"),
                            "keys": {"%03X" % a: k for a, k in vm141.key_entries(_r141).items()}}).encode()
    with open(os.path.join(HERE, "..", "boards", "busicom141pf.board.json"), "rb") as f:
        manifest141 = f.read()
    asm_files = {"/asm/%s.asm" % name: os.path.join(HERE, "..", "asm", name + ".asm") for name in FIRMWARES}
    asm_files["/asm/busicom141pf.asm"] = os.path.join(HERE, "..", "asm", "busicom141pf.asm")
    for name in (SOROBAN10E, SOROBAN10EP, SC10E):       # the other ROMs of the CALC7-10E board
        asm_files["/asm/%s.asm" % name] = os.path.join(HERE, "..", "asm", name + ".asm")

    landing = landing_html().encode("utf-8")

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, ctype, body):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            p0, _, qs = self.path.partition("?")
            if p0 in ("/", "/index.html"):                  # V2: the start page with the board cards
                self._send(200, "text/html; charset=utf-8", landing)
            elif p0 in ("/b/calc8", "/b/calc8s", "/b/calc7", "/b/calc10e"):   # ?lang=en|de|ja: page language
                self._send(200, "text/html; charset=utf-8", page)
            elif p0 == "/b/141pf":
                self._send(200, "text/html; charset=utf-8", page141)
            elif p0 in ("/twin", "/141pf", "/141pf/", "/10e", "/10e/"):     # the addresses of V1 forward
                self.send_response(301)
                self.send_header("Location", {"/twin": "/b/calc8", "/141pf": "/b/141pf", "/141pf/": "/b/141pf",
                                              "/10e": "/b/calc10e", "/10e/": "/b/calc10e"}[p0] + ("?" + qs if qs else ""))
                self.end_headers()
                return
            elif p0 in ("/demo", "/demo/"):                  # step by step in the browser
                self.send_response(302)
                self.send_header("Location", "/landing/demo.html" + ("?" + qs if qs else ""))
                self.end_headers()
                return
            elif p0 in ("/firmware/manifest.json", "/landing/firmware/manifest.json"):   # the web flasher of demo.html
                self._send(200, "application/json", json.dumps(touch_manifest(), indent=1).encode("utf-8"))
            elif p0 in ("/firmware/" + touch_firmware()[0], "/landing/firmware/" + touch_firmware()[0]):
                path = touch_firmware()[1]
                if path:
                    with open(path, "rb") as f:
                        self._send(200, "application/octet-stream", f.read())
                else:
                    self._send(404, "text/plain", b"not found")
            elif p0[1:] in LANDING_IMAGES or p0 == "/lab.gif":   # images of the start page, also at /
                name = p0[1:]
                self._file(name, "image/gif" if name == "lab.gif" else LANDING_IMAGES[name])
            elif self.path.split("?")[0] in ("/landing", "/landing/", "/landing/index.html"):
                if self.path.split("?")[0] == "/landing":
                    self.send_response(301)
                    self.send_header("Location", "/landing/")
                    self.end_headers()
                    return
                self._send(200, "text/html; charset=utf-8", landing)
            elif self.path.split("?")[0] in ("/asm", "/asm/", "/asm/index.html"):
                if self.path.split("?")[0] == "/asm":
                    self.send_response(301)
                    self.send_header("Location", "/asm/" + self.path[4:])
                    self.end_headers()
                    return
                self._send(200, "text/html; charset=utf-8", asm_page)
            elif self.path in asm_files:                    # fixed names only, no path from the request
                with open(asm_files[self.path], "rb") as f:
                    body = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Disposition", 'attachment; filename="%s"' % self.path[5:])
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/landing/lab.gif":
                self._file("lab.gif", "image/gif")
            elif p0[len("/landing/"):] in LANDING_IMAGES and p0.startswith("/landing/"):
                name = p0[len("/landing/"):]
                self._file(name, LANDING_IMAGES[name])
            elif self.path == "/favicon.ico":
                self._send(204, "image/x-icon", b"")
            elif self.path.split("?")[0] == "/141pf/state":
                q = dict(x.partition("=")[::2] for x in self.path.partition("?")[2].split("&") if x)
                try:
                    since, ev = int(q.get("since") or 0), int(q.get("ev") or 0)
                except ValueError:
                    since, ev = 0, 0
                st = t141.state(since, q.get("detail", ""), ev)
                st["version"] = mcs4.VERSION
                self._send(200, "application/json", json.dumps(st).encode())
            elif self.path == "/141pf/asm":
                self._send(200, "application/json", src141)
            elif self.path == "/141pf/vm":
                self._send(200, "application/json", vm141json)
            elif self.path == "/141pf/manifest":
                self._send(200, "application/json", manifest141)
            elif self.path == "/state":
                self._send(200, "application/json", json.dumps(twin.state()).encode())
            elif self.path.startswith("/trace"):
                try:
                    n = int(self.path.partition("since=")[2] or 0)
                except ValueError:
                    n = 0
                self._send(200, "application/json", json.dumps(twin.trace_since(n)).encode())
            elif self.path == "/display.svg":
                s = twin.state()
                if s["fw"] in LINE7:
                    lit = [a < 1000 for a in s["age"]]
                    body = render.svg7(s["segs"], lit)
                else:
                    body = render.svg(s["latch"], s["minus"], twin.matrix)
                self._send(200, "image/svg+xml", body.encode())
            else:
                self._send(404, "text/plain", b"not found")

        def _file(self, name, ctype):
            """Serves a landing page file from web/ (fixed names, no path taken from the request)."""
            try:
                with open(os.path.join(WEB, name), "rb") as f:
                    self._send(200, ctype, f.read())
            except OSError:
                self._send(404, "text/plain", b"not found")

        def do_HEAD(self):
            """HEAD for the web flasher's check of the firmware image (demo.html asks before anyone clicks)."""
            p0 = self.path.split("?")[0]
            name, path = touch_firmware()
            ok = p0 in ("/firmware/" + name, "/landing/firmware/" + name) and path
            self.send_response(200 if ok else 404)
            self.send_header("Content-Type", "application/octet-stream" if ok else "text/plain")
            self.send_header("Content-Length", str(os.path.getsize(path)) if ok else "0")
            self.end_headers()

        def do_POST(self):
            ok = False
            try:
                n = min(int(self.headers.get("Content-Length", "0")), 200)
                req = json.loads(self.rfile.read(n))
                if self.path == "/key":
                    ok = twin.key(str(req["k"]), bool(req.get("down")), bool(req.get("latch")))
                elif self.path == "/speed":
                    ok = twin.set_speed(req)
                elif self.path == "/firmware":
                    ok = twin.load(str(req["name"]))
                elif self.path == "/trace/clear":
                    ok = twin.trace_clear()
                elif self.path == "/shutdown":
                    # shutdown for service.sh/service.cmd, e.g. when a new release takes over;
                    # only from this machine
                    ok = self.client_address[0] in ("127.0.0.1", "::1")
                    if ok:
                        threading.Thread(target=self.server.shutdown, daemon=True).start()
                elif self.path == "/tap":
                    ok = twin.tap(str(req["k"]))
                elif self.path == "/switch":
                    ok = twin.set_switch(bool(req.get("ten")))
                elif self.path == "/engine":
                    ok = twin.set_engine(req.get("engine", bool(req.get("soroban"))))
                elif self.path == "/141pf/tap":
                    why = t141.tap(str(req["k"]))
                    if why:
                        self._send(400, "application/json", json.dumps({"ok": False, "error": why}).encode())
                        return
                    ok = True
                elif self.path == "/141pf/check":
                    names, why = t141.check(str(req.get("k", "")))
                    sw = t141.switches_of(str(req.get("k", "")))[1] if not why else {}
                    self._send(200, "application/json", json.dumps({"ok": not why, "error": why or "",
                                                                     "keys": names or [], "switches": sw or {}}).encode())
                    return
                elif self.path == "/141pf/feed":
                    ok = t141.feed(bool(req.get("down")))
                elif self.path == "/141pf/switch":
                    ok = t141.set_switch(req.get("dp"), req.get("rounding"))
                elif self.path == "/141pf/speed":
                    ok = t141.set_speed(req.get("factor"), req.get("paused"))
                elif self.path == "/141pf/reset":
                    ok = t141.reset()
                elif self.path == "/141pf/tear":
                    ok = t141.tear_off()
                elif self.path == "/141pf/step":
                    ok = (t141.step_vm(req.get("vm")) if req.get("vm") else
                          t141.step(req.get("n", 1), req.get("cycles", 0)))
                elif self.path == "/step":
                    ok = twin.step(int(req.get("n", 1)))
            except (ValueError, KeyError, TypeError, AttributeError):
                ok = False
            self._send(200 if ok else 400, "application/json", json.dumps({"ok": ok}).encode())

        def log_message(self, *args):
            pass

    return Handler


def main(argv=None):
    ap = argparse.ArgumentParser(description="Digital twin of the Intel 4004 calculator CALC8")
    ap.add_argument("--fw", choices=SCRIPT_FIRMWARES, default="calc8",
                    help="firmware: calc8 (refresh in every pass), calc8s (key columns on "
                         "ROM 2, display only after a key) or calc7 (seven-segment, floating point)")
    ap.add_argument("--pidfile", help="with --serve: write the process ID to this file (for service.sh/service.cmd)")
    ap.add_argument("--asm", help="own assembler source instead of the firmware (port layout as --fw)")
    ap.add_argument("--model", type=int, choices=(4004, 4040), default=4004)
    ap.add_argument("--matrix", choices=sorted(render.FONTS), default="5x7",
                    help="dot matrix of the display")
    ap.add_argument("--keys", help="key sequence, e.g. \"12*34=\" (keys: 0-9 + - * / = C, "
                                   "calc7 also . and E for CE)")
    ap.add_argument("--json", action="store_true", help="result of the script run as JSON")
    ap.add_argument("--svg", metavar="FILE", help="save the display as an SVG image")
    ap.add_argument("--trace", action="store_true",
                    help="print the execution log of the script run (blocks, debouncing, times)")
    ap.add_argument("--serve", type=int, nargs="?", const=4004, metavar="PORT",
                    help="browser user interface, port 4004 if none is given")
    ap.add_argument("--bind", default="127.0.0.1", help="address for --serve")
    args = ap.parse_args(argv)

    firmwares = load_firmwares(os.path.join(HERE, "..", "asm"))
    if args.asm:
        firmwares[args.fw] = assemble_file(args.asm)
    asm = firmwares[args.fw]
    board = make_board(asm, args.fw, args.model)

    if args.serve is not None:
        twin = Twin(firmwares, args.fw, args.model, args.matrix)
        try:
            srv = ThreadingHTTPServer((args.bind, args.serve), make_handler(twin))
        except OSError as e:
            # port taken (usually the twin is already running) or not allowed: clear message, no traceback
            print("Port %d is not free (%s)." % (args.serve, e.strerror or e))
            print("Is the twin already running? Then it is at http://127.0.0.1:%d/" % args.serve)
            print("Otherwise choose another port: --serve 4005")
            return 2
        threading.Thread(target=twin.loop, daemon=True).start()
        def _term(*_):
            raise KeyboardInterrupt        # stopped by the service: clean up as with Ctrl+C
        try:
            signal.signal(signal.SIGTERM, _term)
        except (AttributeError, ValueError):
            pass
        if args.pidfile:
            with open(args.pidfile, "w") as f:
                f.write("%d\n" % os.getpid())
        print("%s" % mcs4.ident())
        print("Twin running: http://%s:%d/  (start page with the boards; stop with Ctrl+C)" % (args.bind, args.serve))
        print("Boards:       http://%s:%d/b/calc8  calc8s  calc7  calc10e  141pf" % (args.bind, args.serve))
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            if args.pidfile:
                try:
                    os.remove(args.pidfile)
                except OSError:
                    pass
        twin.running = False
        return 0

    if args.keys is None and not args.svg:
        ap.print_help()
        return 2
    keyset = board.keys_text + ("," if args.fw == "calc7" else "")
    bad = [c for c in (args.keys or "") if not c.isspace() and c.upper() not in keyset]
    if bad:
        print("Unknown key(s): %s - allowed are %s" % ("".join(bad), board.keys_text))
        return 2
    if args.trace:
        from mcs4.board_calc8 import HOLD_CYCLES, IDLE_DIGIT, IDLE_OPER
        tr = Calc8Trace(board, asm.symbols)
        for ch in (args.keys or ""):
            if ch.isspace():
                continue
            board.key_down(ch)
            tr.run_cycles(HOLD_CYCLES)
            board.key_up(ch)
            tr.run_cycles(IDLE_DIGIT if ch.isdigit() or ch in ".," else IDLE_OPER)
        for line in tr.lines:
            print(Calc8Trace.text(line))
        print()
    else:
        board.type(args.keys or "")
    calc7 = args.fw == "calc7"
    if calc7:
        board.cpu.run_cycles(3000)          # let one multiplex pass show
        lit = [board.glow(i) for i in range(9)]
    if args.svg:
        with open(args.svg, "w", encoding="utf-8") as f:
            if calc7:
                f.write(render.svg7(board.pattern, lit, "Keys: %s" % (args.keys or "-")))
            else:
                f.write(render.svg(board.latch, board.minus, args.matrix,
                                   "Keys: %s" % (args.keys or "-")))
    if args.json:
        cpu = board.cpu
        print(json.dumps({"keys": args.keys, "display": board.value() if calc7 else board.display().strip(),
                          "minus": None if calc7 else board.minus,
                          "digits": None if calc7 else list(reversed(board.latch)),
                          "cycles": cpu.cycles, "seconds": round(cpu.cycles / CYCLES_PER_SECOND, 4),
                          "model": cpu.model, "firmware": args.fw, "display_strobes": board.strobes,
                          "max_stack_depth": cpu.max_depth,
                          "version": mcs4.VERSION}))
    else:
        print(render.ascii7(board.pattern, lit) if calc7 else render.ascii_art(board.latch, board.minus, args.matrix))
        print("\nDisplay: [%s]   %d cycles = %.3f s original time"
              % (board.display(), board.cpu.cycles, board.cpu.cycles / CYCLES_PER_SECOND))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
