# MCS4-Twin - Busicom 141-PF: where the time of the 4004 goes (for the lab's "secrets" view)
# Version: P1V3R54 | Magic: MCS4TWIN-P1V3R54-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""Sorts every instruction of the original 141-PF program into what it is doing for the machine.

The program of 1971 is one monolith: a single loop scans the keys, interprets the pseudo code that
does the arithmetic, fills the hammer chain and waits for the drum. Every wait is a JCN on the TEST
pin that jumps to itself - the sector pulse of the drum arrives every 28 ms. Address ranges after our
disassembly (asm/busicom141pf.asm):

    wait     JCN TZ/TN to itself: the drum decides (WAITSECT, PRSTART, PRSECTOR, PRFIRE, ...)
    keys     main loop, lamps, key code, drum sync, the key scan through the 4003, key buffer
    interp   the pseudo-code engine: fetch (300H), dispatch (JIN), jump table 1D4H-1FDH
    print    line set-up, sector wait, hammer chain fill, fire, paper advance (1FEH-2A0H)
    compute  the routines the pseudo instructions call: digits, shifts, add, subtract, square root
"""
CLASSES = ("wait", "keys", "interp", "compute", "print")
WAIT, KEYS, INTERP, COMPUTE, PRINT = range(5)

RANGES = [  # (first, last, class), later entries win
    (0x000, 0x4FF, COMPUTE),
    (0x000, 0x04A, KEYS), (0x064, 0x0FF, KEYS), (0x15F, 0x16B, KEYS),
    (0x04B, 0x063, INTERP), (0x100, 0x101, INTERP), (0x1D4, 0x1FD, INTERP), (0x300, 0x303, INTERP),
    (0x1FE, 0x2A0, PRINT),
]


def class_map(rom):
    """One class per ROM address; self-loops on TEST (JCN TZ/TN to the same address) are waits."""
    m = bytearray(4096)
    for a, b, c in RANGES:
        for x in range(a, b + 1):
            m[x] = c
    for x in range(len(rom) - 1):
        op = rom[x]
        if op in (0x11, 0x19) and ((x & 0xF00) | rom[x + 1]) == x:   # JCN TZ / TN, target = itself
            m[x] = WAIT
    return m


class TimeMeter:
    """Cycles per class, per drum sector (a ring of the last sectors) and per job (since the last key)."""

    def __init__(self, rom, keep=39):
        self.map = class_map(rom)
        self.keep = keep
        self.sectors = []                 # [[cycles per class], ...] oldest first
        self.cur = [0] * 5
        self.job = [0] * 5
        self.last_job = None              # (key, [cycles per class])
        self.job_key = ""
        self.job_cycles = 0
        self.last_sector = None

    def account(self, pc, cycles, sector):
        if sector != self.last_sector:
            if self.last_sector is not None:
                self.sectors.append(self.cur)
                if len(self.sectors) > self.keep:
                    del self.sectors[0]
            self.cur = [0] * 5
            self.last_sector = sector
        self.cur[self.map[pc & 0xFFF]] += cycles

    def account_job(self, pc, cycles, idle_pc):
        """Cycles of a job, from its key until the program is back in the main loop."""
        if self.job_key:
            c = self.map[pc & 0xFFF]
            self.job[c] += cycles
            self.job_cycles += cycles
            if pc == idle_pc and self.job_cycles > 2000:   # the key is taken, the work and its printing done
                self.last_job = (self.job_key, self.job)
                self.job_key = ""
                self.job = [0] * 5

    def key(self, name):
        """A new key starts a job."""
        if self.job_key and sum(self.job):
            self.last_job = (self.job_key, self.job)
        self.job = [0] * 5
        self.job_key = name
        self.job_cycles = 0

    def state(self):
        return {"classes": CLASSES, "sectors": self.sectors[-self.keep:], "current": self.cur,
                "job": {"key": self.job_key, "cycles": self.job},
                "last_job": {"key": self.last_job[0], "cycles": self.last_job[1]} if self.last_job else None}
