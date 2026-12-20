# MCS4-Twin - user interface test: the twin's HTTP interface without a browser
# Version: P1V3R61 | Magic: MCS4TWIN-P1V3R61-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Starts the twin in-process on a free local port and checks page, state,
# keys, speed, pause, single step, firmware switching and languages.
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "py"))
import twin_calc8                                 # noqa: E402
from mcs4 import content, ui_text                # noqa: E402
from mcs4.asm import assemble_file                # noqa: E402
from mcs4.board_calc8 import Calc8Board           # noqa: E402

fails = 0


def check(name, got, want):
    global fails
    if got != want:
        fails += 1
        print("FAIL %-40s got %r, want %r" % (name, got, want))


firmwares = twin_calc8.load_firmwares(os.path.join(HERE, "..", "asm"))
asm = firmwares["calc8"]
twin = twin_calc8.Twin(firmwares, "calc8", 4004, "5x7")
threading.Thread(target=twin.loop, daemon=True).start()
srv = ThreadingHTTPServer(("127.0.0.1", 0), twin_calc8.make_handler(twin))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]


def get(path):
    return urllib.request.urlopen(base + path).read()


def post(path, body):
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), method="POST")
    try:
        return urllib.request.urlopen(req).status
    except urllib.error.HTTPError as e:
        return e.code


def post_json(path, body):
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), method="POST")
    return urllib.request.urlopen(req).read()


def state():
    return json.loads(get("/state"))


def get_code(path):
    try:
        return urllib.request.urlopen(base + path).status
    except urllib.error.HTTPError as e:
        return e.code


page = get("/b/calc8").decode("utf-8")
check("page without open placeholders", "__" in page.replace("__proto__", ""), False)
# V2: the start page with the board cards, the board bar on every board page, the old addresses forward
start = get("/").decode("utf-8")
check("start page: five board cards", [b for b in ("calc8", "calc8s", "calc7", "calc10e", "141pf") if 'data-b="%s" href="/b/%s"' % (b, b) in start],
      ["calc8", "calc8s", "calc7", "calc10e", "141pf"])
check("start page: card pictures served", all(get("/card_%s.jpg" % b)[:2] == b"\xff\xd8" for b in ("calc8", "calc8s", "calc7", "calc10e")), True)
check("board bar on the board pages", all('id="boardbar"' in get(u).decode("utf-8") for u in ("/b/calc8", "/b/calc8s", "/b/calc7", "/b/calc10e", "/b/141pf")), True)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def location(path):
    try:
        urllib.request.build_opener(NoRedirect).open(base + path, timeout=5)
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location")
    return 200, None


check("old addresses forward", [location(u) for u in ("/141pf?lang=de", "/10e", "/twin")],
      [(301, "/b/141pf?lang=de"), (301, "/b/calc10e"), (301, "/b/calc8")])
check("page language is English by default", '<html lang="en">' in page, True)
for word in ("Lab", "Execution log", "Design study", "Block diagram", "Display", "History", "Documents",
             "Thomas Walloschke, secon trust consult"):
    check("page contains %s" % word, word in page, True)
check("bus table: switch 'show internal' and its texts in three languages",
      ('id="bus-int"' in page, all(ui_text.UI[l].get("show_int") for l in ("en", "de", "ja"))), (True, True))
check("all document links in the page", all(d["url"] in page for d in content.DOCS), True)
check("all links are https", all(d["url"].startswith("https://") for d in content.DOCS), True)
check("listing complete", sum(1 for l in asm.code_lines if l["a"] >= 0) > 300, True)

for ch in "12*34=":
    post("/key", {"k": ch, "down": True})
    time.sleep(0.08)
    post("/key", {"k": ch, "down": False})
    time.sleep(0.45)
s = state()
check("calculation over the interface", s["display"], " 00000408")
check("RAM X in the state", s["x"][:3], [8, 0, 4])
check("unknown key", post("/key", {"k": "x", "down": True}), 400)
check("unknown speed", post("/speed", {"factor": 5}), 400)
check("speed below 0.01 %", post("/speed", {"factor": 0.00001}), 400)
tr = json.loads(get("/trace?since=0"))
check("log contains the calculation", any(l["b"] == "RECHNUNG" and l["d"] for l in tr), True)
check("log contains the debouncing", any(l["b"] == "ENTPRELLEN" for l in tr), True)
check("log continues", all(l["n"] >= tr[-1]["n"] for l in json.loads(get("/trace?since=%d" % tr[-1]["n"]))), True)
check("step without pause", post("/step", {"n": 1}), 400)

check("speed 10 %", post("/speed", {"factor": 0.1}), 200)
time.sleep(2.3)
s = state()
check("actual speed at 10 %", abs(s["speed"] - 0.1) < 0.01, True)
check("pause", post("/speed", {"paused": True}), 200)
time.sleep(0.1)
c0 = state()["cycles"]
time.sleep(0.3)
check("stands still in pause", state()["cycles"], c0)
check("single step", post("/step", {"n": 1}), 200)
check("one instruction executed", state()["cycles"] - c0 in (1, 2), True)
post("/step", {"n": 1})
bus = state()["io"]["bus"]
check("data bus: cycles of the step recorded", len(bus) >= 1 and len(bus[-1]["ph"]) == 8, True)
p = bus[-1]["ph"]
check("data bus: 4004 drives A1-A3, a ROM drives M1/M2",
      ([x[1] for x in p[:3]], [x[1] for x in p[3:5]], p[3][2].startswith("rom")), (["o"] * 3, ["i"] * 2, True))
check("data bus: A1-A3 is the instruction address", (p[2][0] << 8) | (p[1][0] << 4) | p[0][0], bus[-1]["pc"] if bus[-1]["w"] == 1 else (p[2][0] << 8) | (p[1][0] << 4) | p[0][0])
# internal effects: recorded on the last cycle of each instruction, never as bus data
post("/step", {"n": 60})
bus = state()["io"]["bus"]
last_rows = [c for c in bus if c["w"] == 2 or "in" in c]
check("internal: every executing cycle carries its list", all(isinstance(c.get("in", []), list) for c in bus), True)
check("internal: first word of a two-word instruction carries none",
      all("in" not in c for i, c in enumerate(bus[:-1]) if c["w"] == 1 and bus[i + 1]["w"] == 2 and bus[i + 1]["pc"] == c["pc"]), True)
kinds = {k for c in bus for k, v in c.get("in", [])}
check("internal: names are registers or program flow",
      all(k in ("ACC", "CY", "CM", "jmp", "nojmp", "call", "ret", "nop") or k.startswith("R") for k in kinds), True)
srcs = [c for c in bus if c["ph"][6] and c["ph"][7]]
check("internal: SRC changes nothing inside", all(c.get("in") == [] for c in srcs), True)
post("/speed", {"paused": False, "factor": 1})
time.sleep(2.3)
check("actual speed at 100 %", abs(state()["speed"] - 1.0) < 0.03, True)


def wait_buffer(limit):
    end = time.time() + limit
    while time.time() < end:
        st = state()
        if not st["queue"] and not st["held"]:
            return True
        time.sleep(0.05)
    return False


# Key buffer: tap all keys at once, at full and at low speed
jobs0 = state()["load"]["jobs"]
post("/key", {"k": "C", "latch": True})
for ch in "12+3=":
    post("/key", {"k": ch, "latch": True})
check("buffer accepts keys", len(state()["queue"]) >= 4, True)
check("buffer drained (100 %)", wait_buffer(10), True)
time.sleep(0.3)
check("calculation through the buffer", state()["display"], " 00000015")
L = state()["load"]
check("load: 320 steps of 10 ms", (len(L["steps"]), L["step_ms"]), (320, 10))
check("load: one job per key", L["jobs"] - jobs0, 6)
check("load: the addition put down to +", (L["classes"][1]["name"], L["classes"][1]["count"] >= 1), ("+", True))
check("load: shows in the last seconds", sum(L["steps"]) > 0, True)
post("/speed", {"factor": 0.1})
for ch in "C9*9=":
    post("/key", {"k": ch, "latch": True})
check("buffer drained (10 %)", wait_buffer(40), True)
time.sleep(1.5)
check("calculation through the buffer, 10 %", state()["display"], " 00000081")
post("/speed", {"paused": True})
time.sleep(0.1)
post("/key", {"k": "C", "latch": True})
st = state()
check("queued or held during pause", st["queue"] == ["C"] or st["held"] == "C", True)
for _ in range(40):
    post("/step", {"n": 1000})
    if state()["display"] == " 00000000" and not state()["held"]:
        break
check("buffer in single step", state()["display"], " 00000000")
post("/speed", {"paused": False, "factor": 1})
post("/speed", {"factor": 0.0001})
check("speed 0.01 % accepted", abs(state()["factor"] - 0.0001) < 1e-9, True)
post("/speed", {"factor": 1})
for ch in "9" * 400:
    twin.trace.add("TEST", "filler line")
twin.trace.add("TEST", "x")
for i in range(700):
    twin.trace.add("TEST", "line %d" % i)
check("ring buffer holds 1000 lines", len(json.loads(get("/trace?since=0"))), 1000)
check("clear log", (post("/trace/clear", {}), len(json.loads(get("/trace?since=0"))) < 20), (200, True))
# Switch firmware: CALC8S calculates the same and leaves the displays alone
check("load firmware CALC8S", post("/firmware", {"name": "calc8s"}), 200)
check("unknown firmware", post("/firmware", {"name": "calc9"}), 400)
time.sleep(0.3)
for ch in "C7*6=":
    post("/key", {"k": ch, "latch": True})
check("CALC8S: buffer drained", wait_buffer(10), True)
time.sleep(0.4)
st = state()
check("CALC8S calculates", (st["fw"], st["display"]), ("calc8s", " 00000042"))
s0 = st["strobes"]
time.sleep(1.0)
check("CALC8S: no latching without a key", state()["strobes"], s0)
tr = json.loads(get("/trace?since=0"))
check("CALC8S: log shows the display refresh", any(l["b"] == "ANZEIGE" and l.get("mk") == "dupd_end" for l in tr), True)
# CALC7: floating point, seven-segment patterns, multiplexing
check("load firmware CALC7", post("/firmware", {"name": "calc7"}), 200)
time.sleep(0.3)
for ch in "C12345678/1000000*1000000=":
    post("/key", {"k": ch, "latch": True})
check("CALC7: buffer drained", wait_buffer(30), True)
time.sleep(0.5)
st = state()
check("CALC7 computes 12345678/1000000*1000000", (st["fw"], st["display"].strip()), ("calc7", "12345678."))
check("CALC7 delivers nine segment patterns", (len(st["segs"]), len(st["age"])), (9, 9))
check("CALC7 registers with decimal places", sorted(st["regs"]), ["T", "U", "W", "X", "Y"])
check("CALC7 comma as point", post("/key", {"k": ",", "latch": True}), 200)
check("CALC7 key CE", post("/key", {"k": "E", "latch": True}), 200)
check("CALC7 unknown key", post("/key", {"k": "x", "latch": True}), 400)
check("CALC7 display SVG", get("/display.svg").startswith(b"<svg"), True)
time.sleep(0.2)
io = state()["io"]
check("accesses: ROM 1 supplies instructions (multiplex)", io["rom"][1][0] > 0, True)
check("accesses: ROM 1 port read (key rows)", io["rom"][1][1] > 0, True)
check("accesses: RAM 0 port written (segments a-d)", io["ram"][0][2] > 0, True)
check("display data valid, share 0..1", 0 < io["live"] <= 1, True)
post("/firmware", {"name": "calc8"})
time.sleep(0.2)
check("back to CALC8", state()["fw"], "calc8")
check("display SVG", get("/display.svg").startswith(b"<svg"), True)
st0 = state()
check("state reports version and folder (for service.sh/.cmd)", (st0["version"], os.path.isdir(st0["dir"])), (twin_calc8.mcs4.VERSION, True))
for code, _ in content.LANGS:
    pg = get("/b/calc8?lang=%s" % code)
    check("page ?lang=%s: placeholders replaced" % code, (b"__UITEXT__" in pg, b"__CONTENT__" in pg), (False, False))
tr = json.loads(get("/trace?since=0"))
check("log: message keys for translation", all(l.get("mk") for l in tr if l["b"] != "TEST"), True)
from mcs4 import ui_text, trace_calc8          # noqa: E402
check("languages: English first", [c for c, _ in content.LANGS], ["en", "de", "ja"])
for code, _ in content.LANGS:
    loc = content.localized(code)
    check("content %s: same lengths as the English base" % code,
          [len(loc[k]) for k in ("history", "docs", "displays", "display_notes", "design")],
          [len(content.HISTORY), len(content.DOCS), len(content.DISPLAYS), len(content.DISPLAY_NOTES),
           len(content.DESIGN)])
    check("UI %s: all keys present" % code, sorted(set(ui_text.UI["en"]) - set(ui_text.UI[code])), [])
    check("UI %s: no extra keys" % code, sorted(set(ui_text.UI[code]) - set(ui_text.UI["en"])), [])
    check("design study %s: markdown" % code, content.design_markdown("P1V1R0", code).startswith("#"), True)
check("log: every message in every language",
      [k for k, v in trace_calc8.MSG.items() if any(code not in v for code, _ in content.LANGS)], [])
check("log: every block name in every language",
      [k for k, v in trace_calc8.BLOCK.items() if any(code not in v for code, _ in content.LANGS)], [])
lp = get("/landing/").decode("utf-8")
check("landing: English default, three languages, GIF",
      ('<html lang="en">' in lp, all('data-set="%s"' % c in lp for c, _ in content.LANGS), "lab.gif" in lp),
      (True, True, True))
check("landing: German and Japanese texts", ("Der Mikroprozessor" in lp, "マイクロプロセッサ" in lp), (True, True))
check("landing: GIF", get("/landing/lab.gif")[:6], b"GIF89a")
check("landing: 141-PF section and outlook", ('id="busicom"' in lp, 'id="touch"' in lp, 'id="outlook"' in lp), (True, True, True))
for img, magic in (("busicom141pf_twin.jpg", b"\xff\xd8"), ("busicom141pf_touch.png", b"\x89P"),
                   ("busicom141pf_lab.jpg", b"\xff\xd8"), ("busicom141pf_block.jpg", b"\xff\xd8"),
                   ("touch_landscape.png", b"\x89P"), ("touch_splash.jpg", b"\xff\xd8")):
    check("landing image %s" % img, img in lp and get("/landing/" + img)[:2] == magic, True)
check("landing: the Fluke 6010A with its source", ("6010A" in lp, "Microcomputer_Digest_v02n02_Aug75.pdf" in lp), (True, True))
ap = get("/asm/?lang=ja").decode("utf-8")
check("assembler page: placeholders replaced", [p for p in ("__ASMDATA__", "__MNEMONICS__", "__UITEXT__", "__BACK__",
                                                            "__MAGIC__") if p in ap], [])
for name in ("calc8", "calc8s", "calc7"):
    check("assembler page: %s with lines" % name, '"%s": {"lines": [' % name in ap, True)
    check("assembler source %s.asm downloadable" % name, get("/asm/%s.asm" % name).startswith(b"/ ===="), True)
check("landing: link to the assembler page", 'class="src"' in lp, True)
# 141-PF: a typed sequence is checked; a wrong one is refused with the reason, nothing silent
chk = json.loads(post_json("/141pf/check", {"k": "[CM][C]170*25= [M+] [RM]*19%[M+]"}))
check("141-PF check: the finding's sequence is valid", (chk["ok"], len(chk["keys"])), (True, 16))
chk = json.loads(post_json("/141pf/check", {"k": "12[XY]"}))
check("141-PF check: unknown key explained", (chk["ok"], "no key [XY]" in chk["error"]), (False, True))
chk = json.loads(post_json("/141pf/check", {"k": "[M+ 3"}))
check("141-PF check: open bracket explained", (chk["ok"], "not closed" in chk["error"]), (False, True))
check("141-PF tap: a wrong sequence is refused", post("/141pf/tap", {"k": "170]*2"}) == 400, True)
chk = json.loads(post_json("/141pf/check", {"k": "[CM][C]170*25= [M+] [RM]*19%[M+][RM](DP 2,  IN)"}))
check("141-PF check: switches in parentheses", (chk["ok"], len(chk["keys"]), chk["switches"]), (True, 17, {"dp": 2, "rounding": "IN"}))
check("141-PF page: drum noise switch", 'id="drum"' in get("/b/141pf").decode("utf-8"), True)
check("141-PF page: motor level a fixed parameter, slider only with ?tune=1",
      ("const DRUM_DB = -36;" in get("/b/141pf").decode("utf-8"), 'if (TUNE)' in get("/b/141pf").decode("utf-8")), (True, True))
check("141-PF page: paper tear sound on the tear button, level tunable",
      all(x in get("/b/141pf").decode("utf-8") for x in ("function tearBuffer(", "const TEAR_DB = -3;", "Math.pow(rnd(), alpha)", 'function tearOff()', 'tearSound(PULL)', 'id="tuneteardb"')), True)
chk = json.loads(post_json("/141pf/check", {"k": "12(DP 7)"}))
check("141-PF check: a switch position that does not exist", (chk["ok"], "DP 7 does not exist" in chk["error"]), (False, True))

# ---- CALC7-10E: the evolution of CALC7, on the same page and engine as CALC7 (V3) ----
p10 = get("/b/calc10e").decode("utf-8")
check("CALC7-10E on the twin page, with the firmware button", (p10 == page, 'data-fw="calc10e"' in page), (True, True))
check("CALC7 line: one device - four display themes, rounding switch, register card",
      all(x in page for x in ("th-led", "th-bubble", "th-vfd", "th-gas", 'id="swrow"', 'id="regcard"', "body.line7")), True)
check("CALC7-10E: its own multiplex diagram and bus layout", all(x in page for x in ("function build10(sc)", 'id="blk10"', "BUSCFG")), True)
check("old CALC7-10E interface gone", [get_code(u) for u in ("/10e/state", "/10e/asm")], [404, 404])
check("firmware CALC7-10E", post("/firmware", {"name": "calc10e"}), 200)


def wait10(text):
    end = time.time() + 30
    while time.time() < end:
        st = state()
        if not st["queue"] and not st["held"] and st["display"].strip() == text:
            return st
        time.sleep(0.2)
    return st


s10 = state()
check("CALC7-10E state: 14 positions, 20-stage chain, 13 named numbers, 16 RAM registers, the switch",
      (s10["fw"], len(s10["segs"]), len(s10["nums"]), len(s10["ram16"]), s10["switch"]), ("calc10e", 14, 13, 16, 0))
check("CALC7-10E: load meter with the RPN classes", [c["name"] for c in s10["load"]["classes"]][:2], ["0-9", "ENTER"])
check("CALC7-10E tap: unknown key refused", post("/tap", {"k": "[NOPE]"}) != 200, True)
check("CALC7-10E tap: a sequence", post("/tap", {"k": "[CLR]1[ENTER]3/3*"}), 200)
s10 = wait10("1.")
x = s10["nums"]["X"]
check("CALC7-10E: 1 ENTER 3 / 3 * shows 1. with guard digits, X = 0.9999999999999 inside",
      (s10["display"].strip(), "".join(map(str, x["d"])), x["e"]), ("1.", "9" * 13, -1))
tr = json.loads(get("/trace?since=0"))
check("CALC7-10E execution log: key, division with its routines, display buffer",
      (any(l["mk"] == "keydn" for l in tr), any(l["mk"] == "exec10_endp" and "FDIV" in l["m"] for l in tr),
       any(l["mk"] == "buf" for l in tr)), (True, True, True))
check("CALC7-10E switch to ten digits", post("/switch", {"ten": 1}), 200)
post("/tap", {"k": "[CLR]1[ENTER]3/3*"})
check("CALC7-10E with ten digits only: .9999999999", wait10(".9999999999")["display"].strip(), ".9999999999")
post("/switch", {"ten": 0})
post("/speed", {"paused": True})
c0 = state()["cycles"]
check("CALC7-10E single step while paused", (post("/step", {"n": 10}), state()["cycles"] > c0), (200, True))
post("/speed", {"paused": False})
# CALC7-10E/S: the same board, the firmware with parts in SOROBAN byte code (docs/SOROBAN.md)
post("/switch", {"ten": 1})
check("CALC7-10E/S: the firmware button", post("/engine", {"soroban": True}), 200)
se = state()
check("CALC7-10E/S: engine, listing, the switch stays", (se["engine"], se["listing"], se["switch"]), ("soroban", "calc10e_s", 1))
post("/switch", {"ten": 0})
post("/tap", {"k": "[CLR]1[ENTER]3/3*"})
check("CALC7-10E/S: 1 ENTER 3 / 3 * = 1. as native", wait10("1.")["display"].strip(), "1.")
post("/tap", {"k": "[CLR]2[SQRT]"})
check("CALC7-10E/S: the root in byte code", wait10("1.414213562")["display"].strip(), "1.414213562")
check("CALC7-10E/S: the page carries its listing and the firmware button", ('"calc10e_s"' in get("/b/calc10e").decode("utf-8"), '"ENG"' in page), (True, True))
check("CALC7-10E/S+: the third ROM", (post("/engine", {"engine": "soroban+"}), state()["engine"], state()["listing"]),
      (200, "soroban+", "calc10e_sp"))
post("/tap", {"k": "[CLR]2[SQRT]"})
check("CALC7-10E/S+: the root", wait10("1.414213562")["display"].strip(), "1.414213562")
check("CALC7-10SC: the fourth ROM", (post("/engine", {"engine": "sc"}), state()["engine"], state()["listing"]),
      (200, "sc", "calc10sc"))
post("/tap", {"k": "2[F][LN]"})
check("CALC7-10SC: e^2 with the gold shift", wait10("7.389056099")["display"].strip(), "7.389056099")
check("CALC7-10SC: a key of CALC7-10E only is refused", post("/tap", {"k": "[X2]"}) != 200, True)
post("/tap", {"k": "[F]"})             # through the key queue: held as long as the board needs, on any host
t_end = time.time() + 5
while not state()["fkey"] and time.time() < t_end:
    time.sleep(0.1)
check("CALC7-10SC: f pending is in the state", state()["fkey"], True)
check("CALC7-10E/S: back to CALC7-10E", (post("/engine", {"soroban": False}), state()["engine"]), (200, "4004"))
check("CALC7-10E/S is no firmware of its own", post("/firmware", {"name": "calc10e_s"}) != 200, True)
check("switch only on CALC7-10E", (post("/firmware", {"name": "calc7"}), post("/switch", {"ten": 1}) != 200), (200, True))
post("/firmware", {"name": "calc8"})

# ---- 141-PF lab: where the time goes, the monolith, the dark room ----
lab141 = json.loads(get("/141pf/state?detail=lab"))["lab"]
check("141-PF lab: time per class and sector", (lab141["time"]["classes"], "sectors" in lab141["time"], "vm" in lab141),
      (["wait", "keys", "interp", "compute", "print"], True, True))
p141 = get("/b/141pf").decode("utf-8")
vmj = json.loads(get("/141pf/vm"))
check("141-PF VM table and listing served", ("34" in vmj["p1"], vmj["p1"]["34"][0], "ED" in vmj["p1"], "5D" in vmj["p4"],
      any("SUB DIVD,WORK" in l for l in vmj["lst"])), (True, "SUB DIVD,WORK", True, True, True))
check("141-PF page: the machine in the machine", all(x in p141 for x in ('id="vmtrace"', "function drawVmTrace(", 'id="vmsrc"', "vmstep1")), True)
check("141-PF page: the secrets in the lab and the dark room with a light switch",
      all(x in p141 for x in ('id="twotext"', "Alles in BCD", "Everything in BCD", 'id="tbars"', "function drawTime(", 'id="monotext"', "body.dark", 'id="theme"', "mcs4twin-141-theme")), True)

# ---- V3: tabs cleaned up, the Background on the start page, a fifth display type ----
check("board page: only its own tabs, the Background as a link to the start page",
      ('const TABS = ["rechner", "labor", "block", "cpu", "design", "anzeige"]' in page, 'id="tab-bg"' not in page,
       '"#background"' in page), (True, True, True))
check("board page: the design study filtered to the act of the board", "CONTENT.design_board[i]]).filter" in page, True)
check("display type Pulsar dot LED", all(x in page for x in ('"dots"', "body.th-dots", "DOTLINE")), True)
start = get("/").decode("utf-8")
bgj = json.loads(start.split('id="bgdata">')[1].split("</script>")[0])
check("start page: Background with the whole design study, timeline and documents in three languages",
      (len(bgj["en"]["design"]), len(bgj["de"]["design"]), len(bgj["ja"]["design"]), len(bgj["en"]["history"]) > 5,
       len(bgj["en"]["docs"]) > 10, bgj["design_board"].count("calc10e")), (19, 19, 19, True, True, 3))
check("start page: no doubles - entry and short timeline gone, outlook and epilogue once",
      ('id="twin"' in start, 'id="history"' in start, start.count('id="outlook"'), start.count('id="epilogue"'),
       any(sec["title"].startswith(("Outlook", "Epilogue")) for sec in bgj["en"]["design"])), (False, False, 1, 1, False))
check("start page: the chapters chimera and industrial control", ('id="chimera"' in start, 'id="control"' in start), (True, True))
check("start page: the GIF shows the lab of CALC7-10E", ('height="581"' in start, "CALC7-10E" in start), (True, True))

# ---- Busicom 141-PF page: original ROM, paper strip over HTTP ----
p141 = get("/141pf?lang=de").decode("utf-8")
check("141-PF page without open placeholders", "__" in p141.replace("__proto__", ""), False)
check("141-PF page: copyright bottom left", "Thomas Walloschke, secon trust consult" in p141, True)
check("141-PF page: input with clear button", 'id="seqx"' in p141, True)
check("main page links the 141-PF", 'href="/b/141pf"' in page, True)


def st141(since=0):
    return json.loads(get("/141pf/state?since=%d" % since))


s0 = st141()
check("141-PF state: starts with an empty paper", (s0["total"], s0["lines"]), (0, []))
check("141-PF switch: DP 7 does not exist", post("/141pf/switch", {"dp": 7}), 400)
check("141-PF switch: rounding XY does not exist", post("/141pf/switch", {"rounding": "XY"}), 400)
check("141-PF switch: DP 2, 5/4", post("/141pf/switch", {"dp": 2, "rounding": "5/4"}), 200)
check("141-PF tap: unknown key", post("/141pf/tap", {"k": "[FOO]"}), 400)
check("141-PF speed: 50 % is not offered", post("/141pf/speed", {"factor": 0.5}), 400)
check("141-PF tap: a sequence", post("/141pf/tap", {"k": "12.3*4.56="}), 200)
deadline = time.time() + 20
text = []
while time.time() < deadline:
    s = st141()
    text = [" ".join(("".join(c[0] if c else " " for c in l[:15]) + " " + " ".join(c[0] for c in l[16:] if c)).split())
            for l in s["lines"]]
    if "56.09 ^ *" in text:
        break
    time.sleep(0.2)
check("141-PF prints the manual's example 2-2 in real time", text[:3], ["12.3 \u00D7", "4.56 =", "56.09 ^ *"])
check("141-PF state: dp and rounding", (s["dp"], s["rounding"]), (2, "5/4"))
check("141-PF state: strikes counted", s["fires"] > 20, True)
n = s["total"]
s2 = st141(n)      # the printer may have advanced since: then only those new lines, never the old ones
check("141-PF state: since=total brings no lines again", (s2["since"], len(s2["lines"])), (n, s2["total"] - n))
check("141-PF tear off", post("/141pf/tear", {}), 200)
s = st141(n)
# the engine keeps running in real time: on a fast host the printer may advance the paper between the
# tear and this request, so the torn part is what counts, not that nothing came after it
check("141-PF after tearing: base moved past the old paper", s["base"] >= n, True)
check("141-PF after tearing: only lines printed since then", len(s["lines"]), s["total"] - s["base"])
# the tabs: lab (port events), CPU (4004, pseudo-code machine, RAM), source, manifest, single step
lab = json.loads(get("/141pf/state?detail=lab&ev=0"))["lab"]
check("141-PF lab: port events recorded", len(lab["events"]) > 100 and lab["ev_serial"] >= len(lab["events"]), True)
check("141-PF lab: events are (serial, cycle, port, value)", {e[2] for e in lab["events"]} <= {"R0", "R1", "R2", "M0", "M1"}, True)
check("141-PF lab: only newer events on the next request",
      all(e[0] > lab["ev_serial"] for e in json.loads(get("/141pf/state?detail=lab&ev=%d" % lab["ev_serial"]))["lab"]["events"]), True)
cpu = json.loads(get("/141pf/state?detail=cpu"))["cpu"]
check("141-PF CPU: 16 index registers, 4 address registers", (len(cpu["r"]), len(cpu["stack"])), (16, 4))
check("141-PF CPU: eight RAM registers with our names", [r["name"] for r in cpu["ram"]],
      ["KEYBUF", "WORK", "DIVD", "RESULT", "CONST", "SUBTOT", "TOTAL", "MEMORY"])
check("141-PF CPU: the result 56.09 is in WORK", cpu["ram"][1]["digits"][:4], [9, 0, 6, 5])
check("141-PF CPU: pseudo instructions come from page 3, routines lie in page 1",
      bool(cpu["vm"]) and all(0x300 <= v[2] <= 0x3FF and 0x100 <= v[4] <= 0x1FF for v in cpu["vm"]), True)
src = json.loads(get("/141pf/asm"))
check("141-PF source: our labels at their addresses", (src["labels"].get("000"), src["labels"].get("300"), src["labels"].get("100")),
      ("MAIN", "PSFETCH", "PSEXEC"))
check("141-PF source: line of PSFETCH", src["lines"][src["where"]["300"]].startswith("PSFETCH,"), True)
man = json.loads(get("/141pf/manifest"))
check("141-PF manifest served for the block diagram", (man["model"], len(man["chips"])), ("busicom141pf", 10))
check("141-PF step: refused while running", post("/141pf/step", {"n": 1}), 400)
post("/141pf/speed", {"paused": True})
c0 = json.loads(get("/141pf/state?detail=cpu"))["cycles"]
check("141-PF step: 100 instructions while paused", post("/141pf/step", {"n": 100}), 200)
c1 = json.loads(get("/141pf/state?detail=cpu"))["cycles"]
check("141-PF step: the clock moved by at least 100 cycles", c1 - c0 >= 100, True)
check("141-PF step: one sector", post("/141pf/step", {"cycles": 2593}), 200)
check("141-PF step: ... 2593 cycles", json.loads(get("/141pf/state"))["cycles"] - c1 >= 2593, True)
post("/141pf/speed", {"paused": False})
check("141-PF page has the five tabs", all('data-tab="%s"' % t in p141 for t in ("calc", "lab", "block", "cpu", "asm")), True)
check("141-PF reset", post("/141pf/reset", {}), 200)
check("141-PF after reset: no paper", st141()["total"], 0)

srv.shutdown()
twin.running = False
print("Twin interface: %s" % ("FAILED: %d" % fails if fails else "passed"))
sys.exit(1 if fails else 0)
