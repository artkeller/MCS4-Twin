# MCS4-Twin - Busicom 141-PF: the dark lab (its log, its page, the way in)
# Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""The dark lab at /b/141pf/dark. Checked: the engine's log records keys, pseudo instructions, hammers, printed
lines and jobs in the order they happen; the page carries the grades measured/derived/open, the disclaimer and the
copyright; no menu links to it, and the only way in is the small picture in the 141-PF's lab tab."""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from mcs4.twin141 import Twin141, default_rom   # noqa: E402

fails = []


def check(name, ok, info=""):
    print("  %-62s %s%s" % (name, "ok" if ok else "FAIL", "" if ok else "  " + str(info)))
    if not ok:
        fails.append(name)


def main():
    print("Busicom 141-PF - the dark lab")
    t = Twin141(default_rom())
    t.set_speed(paused=True)
    t.thread = True                                   # no engine thread: the test steps the board itself
    t.ensure_running = lambda: None
    check("key sequence accepted", t.tap("2[SQRT]") is None)
    for _ in range(1400):                             # about 1400 drum sectors, 39 s of 4004 time
        t.step(cycles=2593)
        if any(e[2] == "LINE" and "1.41421" in e[3] for e in t.board.dlog):
            break
    st = t.state(0, "dark", 0, 0)
    log = st["dlog"]
    kinds = {e[2] for e in log}
    check("log has keys, pseudo code, hammers, lines and jobs", {"KEY", "VM", "HAMMER", "LINE", "JOB"} <= kinds, sorted(kinds))
    check("serials rise one by one", all(b[0] == a[0] + 1 for a, b in zip(log, log[1:])))
    check("cycles never go back", all(b[1] >= a[1] for a, b in zip(log, log[1:])))
    keys = [(e[3], e[4]) for e in log if e[2] == "KEY"]
    check("keys down and up in order: 2, then SQRT", keys[:4] == [("2", 1), ("2", 0), ("SQRT", 1), ("SQRT", 0)], keys[:4])
    lines = [e[3] for e in log if e[2] == "LINE"]
    check("the root is printed", any("1.4142135623730" in x for x in lines), lines)
    vm = [e for e in log if e[2] == "VM"]
    check("pseudo instructions carry IP, byte and page", vm and all(len(e) == 6 and e[5] in (3, 4) for e in vm))
    check("the square root runs in ROM 4", any(e[5] == 4 for e in vm))
    check("hammer columns 0-17", all(0 <= e[3] < 18 for e in log if e[2] == "HAMMER"))
    later = t.state(0, "dark", 0, st["dserial"])["dlog"]
    check("asking with the last serial gives nothing new", later == [], len(later))
    check("state has CPU, lab and time for the page", "cpu" in st and "lab" in st and "time" in st["lab"])
    check("slider speeds down to 0.01 % accepted", t.set_speed(factor=0.0001) and t.set_speed(factor=0.0037))
    check("below 0.01 % refused", not t.set_speed(factor=0.00001))
    t.step(n=4)
    bus = t.state(0, "dark", 0, 0)["bus"]
    check("single step records the eight bus phases", bus and all(len(c["ph"]) == 8 for c in bus), len(bus))
    check("A1-A3 address from the 4004, M1-M2 instruction from a ROM", all(c["ph"][0][2] == "cpu" and c["ph"][3][2].startswith("rom") for c in bus))
    t.set_speed(factor=1.0, paused=False)
    check("at full speed no bus recording", not t.board.fine)

    page = open(os.path.join(ROOT, "py", "mcs4", "twin141_dark.html"), encoding="utf-8").read()
    check("page: grades measured, derived, open", all(w in page for w in ('gm:"measured"', 'gd:"derived"', 'go:"open"')))
    check("page: disclaimer in three languages", page.count("disc:") == 3 and "Possible forensic result" in page)
    check("page: copyright bottom left", "(C) __YEAR__ Thomas Walloschke, secon trust consult" in page)
    check("page: not for search engines", 'name="robots" content="noindex"' in page)
    lab = open(os.path.join(ROOT, "py", "mcs4", "twin141_page.html"), encoding="utf-8").read()
    check("the way in: one small picture in the lab tab", lab.count('href="/b/141pf/dark"') == 1 and 'id="psst"' in lab)
    others = [os.path.join(ROOT, "py", "mcs4", f) for f in ("boardbar.html", "twin_page.html")] + [os.path.join(ROOT, "web", "index.html")]
    check("no menu or start page links to it", not any("/b/141pf/dark" in open(f, encoding="utf-8").read() for f in others if os.path.isfile(f)))
    print("dark lab: %s" % ("passed" if not fails else "FAILED (%d)" % len(fails)))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
