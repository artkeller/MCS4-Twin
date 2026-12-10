# MCS4-Twin - AI connector and designer loop, without network and without a real model
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# 1. Designer loop with recorded answers: a faulty first answer, an incomplete one, a correct one.
# 2. Anthropic and OpenAI-compatible providers against a fake server on 127.0.0.1: request format,
#    headers, answer parsing, error handling. No key ever reaches a file.
# 3. Streaming (server-sent events), prompt-cache marker, token counting, continuation of an answer cut
#    off at the output limit, and a clear error when the whole limit went into reasoning.
import copy
import json
import os
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "py"))
import mcs4_design                                  # noqa: E402
from mcs4 import ai                                 # noqa: E402

fails = 0


def check(name, got, want):
    global fails
    if got != want:
        fails += 1
        print("FAIL %-52s got %r, want %r" % (name, got, want))


with open(os.path.join(ROOT, "asm", "calc8.asm"), encoding="utf-8") as f:
    SRC = f.read()
with open(os.path.join(ROOT, "boards", "calc8.board.json"), encoding="utf-8") as f:
    MANIFEST = json.load(f)


def answer(manifest, notes="A calculator on the calc8 layout.", source=SRC):
    return "=== NOTES ===\n%s\n\n```asm\n%s```\n\n```json\n%s\n```\n" % (notes, source, json.dumps(manifest, indent=2))


# ---- 1. designer loop with recorded answers --------------------------------------------------
bad = copy.deepcopy(MANIFEST)
bad["chips"] = [c for c in bad["chips"] if c["id"] != "ROM2"]          # page 2 and its port missing
with tempfile.TemporaryDirectory() as tmp:
    rec = os.path.join(tmp, "answers")
    os.makedirs(rec)
    for i, text in enumerate([answer(bad), "Sorry, here is only the source:\n```asm\nNOP\n```\n", answer(MANIFEST)]):
        with open(os.path.join(rec, "%02d.md" % (i + 1)), "w", encoding="utf-8") as f:
            f.write(text)
    prov = ai.from_settings({"provider": "replay", "replay": rec}, env={})
    log = []
    report, out = mcs4_design.design("Build a calculator", "t_calc", prov, rounds=4,
                                     out_root=os.path.join(tmp, "designs"), log=log.append)
    check("designer: passes in the end", report.ok, True)
    check("designer: three rounds used", prov.n, 3)
    check("designer: files written", sorted(os.listdir(out)),
          ["NOTES.md", "PROVENANCE.md", "round-01.answer.md", "round-02.answer.md", "round-03.answer.md",
           "t_calc.asm", "t_calc.board.json"])
    with open(os.path.join(out, "PROVENANCE.md"), encoding="utf-8") as f:
        p = f.read()
    check("provenance: names the provider", "replay/files" in p, True)
    check("provenance: round 1 failed on page 2", "ROM page 2" in p, True)
    check("provenance: round 2 incomplete", "no ```json block" in p, True)
    check("provenance: passed in round 3", "passed in round 3" in p, True)
    check("provenance: origin against the built-in firmwares", "ROM identical to calc8" in p, True)
    check("system prompt: tells how tests are run", "freshly powered-on board" in mcs4_design.system_prompt(), True)
    check("provenance: tokens per round and total", ("Tokens: 1 request" in p, "Total: 3 request" in p), (True, True))
    with open(os.path.join(out, "round-02.answer.md"), encoding="utf-8") as f:
        check("raw answer kept", f.read().startswith("Sorry, here is only the source"), True)

    # an answer cut off at the output limit is continued and joined, not thrown away
    full = answer(MANIFEST)
    cut = os.path.join(tmp, "cut")
    os.makedirs(cut)
    for i, part in enumerate([full[:7000] + "<<CUT>>", full[7000:20000] + "<<CUT>>", full[20000:]]):
        with open(os.path.join(cut, "%02d.md" % (i + 1)), "w", encoding="utf-8") as f:
            f.write(part)
    pc = ai.from_settings({"provider": "replay", "replay": cut}, env={})
    rc, outc = mcs4_design.design("Build a calculator", "t_cut", pc, rounds=1,
                                  out_root=os.path.join(tmp, "designs"), log=lambda s: None)
    check("continuation: passes in round 1", rc.ok, True)
    check("continuation: three requests joined", [u["stop"] for u in pc.usage], ["max_tokens", "max_tokens", "end_turn"])
    # the feedback of round 1 told the model exactly what was wrong
    check("feedback: carries the analyzer errors", "ROM page 2" in mcs4_design.feedback(
        report=__import__("mcs4.board_manifest", fromlist=["x"]).analyze(bad, ROOT)), True)
    # rounds used up
    r2, out2 = mcs4_design.design("Build a calculator", "t_fail", ai.ReplayProvider(rec), rounds=1,
                                  out_root=os.path.join(tmp, "designs"), log=lambda s: None)
    check("designer: not passed after its rounds", r2.ok, False)
    with open(os.path.join(out2, "PROVENANCE.md"), encoding="utf-8") as f:
        check("provenance: says not passed", "not passed after 1 rounds" in f.read(), True)

# ---- acceptance tests: hidden from the model, run after its own ----------------------------------
class Recording(ai.ReplayProvider):
    def __init__(self, folder):
        super().__init__(folder)
        self.seen = []

    def _once(self, system, messages):
        self.seen.append(system + "\n".join(m["content"] for m in messages))
        return super()._once(system, messages)


ACC_OK = os.path.join(ROOT, "acceptance", "calc8.accept.json")
with tempfile.TemporaryDirectory() as tmp:
    ACC_FAIL = os.path.join(tmp, "short.accept.json")             # a short stand-in for a stopwatch file
    with open(ACC_FAIL, "w", encoding="utf-8") as f:
        json.dump({"format": "mcs4-accept/1", "model": "calc8", "tests": [
            {"keys": "0~300 0", "expect": "00000003", "note": "no drift"}]}, f)
    rec = os.path.join(tmp, "a")
    os.makedirs(rec)
    for i in range(3):
        with open(os.path.join(rec, "%02d.md" % (i + 1)), "w", encoding="utf-8") as f:
            f.write(answer(MANIFEST))
    quiet = lambda s: None                                       # noqa: E731
    pr = Recording(rec)
    r, out = mcs4_design.design("Build a calculator", "t_acc", pr, rounds=3,
                                out_root=os.path.join(tmp, "d"), log=quiet, acceptance=ACC_OK)
    check("acceptance: passes, own checks and acceptance", (r.ok, r.acceptance.ok, r.passed), (True, True, True))
    with open(os.path.join(out, "PROVENANCE.md"), encoding="utf-8") as f:
        p = f.read()
    check("provenance: acceptance file, hidden, results", ("calc8.accept.json, 8 tests, SHA-256" in p,
          "hidden from the model" in p, "| `C9/0=` | EEEEEEEE | EEEEEEEE | passed |" in p), (True, True, True))
    pr = Recording(rec)
    r, out = mcs4_design.design("Build a stopwatch", "t_acc2", pr, rounds=3,
                                out_root=os.path.join(tmp, "d"), log=quiet, acceptance=ACC_FAIL)
    check("acceptance failed: own checks pass, not passed overall", (r.ok, r.acceptance.ok, r.passed), (True, False, False))
    check("acceptance failed: session stops, no second request", pr.n, 1)
    check("hidden acceptance never reaches the model", any("0~300" in x or "no drift" in x for x in pr.seen), False)
    with open(os.path.join(out, "PROVENANCE.md"), encoding="utf-8") as f:
        check("provenance: failed acceptance stated", "FAILED the acceptance tests" in f.read(), True)
    pr = Recording(rec)
    r, out = mcs4_design.design("Build a stopwatch", "t_acc3", pr, rounds=2, out_root=os.path.join(tmp, "d"),
                                log=quiet, acceptance=ACC_FAIL, show_acceptance=True)
    check("show acceptance: failures go back to the model", (pr.n, "0~300" in pr.seen[1]), (2, True))
    check("show acceptance: still not passed", r.passed, False)
    check("no acceptance: passed means own checks", mcs4_design.design(
        "x", "t_acc4", ai.ReplayProvider(rec), rounds=1, out_root=os.path.join(tmp, "d"), log=quiet)[0].passed, True)
    try:
        mcs4_design.design("x", "t_acc5", ai.ReplayProvider(rec), rounds=1, out_root=os.path.join(tmp, "d"),
                           log=quiet, acceptance=os.path.join(ROOT, "boards", "calc8.board.json"))
        check("wrong acceptance file refused", False, True)
    except ai.AIError as e:
        check("wrong acceptance file refused", "mcs4-accept/1" in str(e), True)

check("parse: notes, source, manifest", [bool(x) for x in mcs4_design.parse(answer(MANIFEST))[:3]], [True, True, True])
check("parse: broken JSON reported", "not valid JSON" in " ".join(
    mcs4_design.parse("```asm\nNOP\n```\n```json\n{oops\n```")[3]), True)
check("system prompt: has the appendix", "4040 only (14)" in mcs4_design.system_prompt(), True)


# ---- 2. providers against a fake server ---------------------------------------------------------
seen = {}


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        seen.update(path=self.path, headers={k.lower(): v for k, v in self.headers.items()}, body=body)
        if self.path == "/v1/messages":
            out = {"content": [{"type": "text", "text": "hello from fake claude"}], "stop_reason": "end_turn"}
        elif self.path == "/v1/chat/completions":
            out = {"choices": [{"message": {"role": "assistant", "content": "hello from fake ollama"}}]}
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b'{"error":"not found"}')
            return
        data = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


srv = HTTPServer(("127.0.0.1", 0), Fake)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]
os.environ.pop("HTTPS_PROXY", None)
os.environ["NO_PROXY"] = "127.0.0.1,localhost"
os.environ["no_proxy"] = "127.0.0.1,localhost"

p = ai.from_settings({"provider": "anthropic", "model": "claude-test", "api_key": "sk-test-123", "base_url": base}, env={})
check("anthropic: answer text", p.complete("SYS", [{"role": "user", "content": "hi"}]), "hello from fake claude")
check("anthropic: endpoint", seen["path"], "/v1/messages")
check("anthropic: key header", seen["headers"].get("x-api-key"), "sk-test-123")
check("anthropic: version header", seen["headers"].get("anthropic-version"), "2023-06-01")
check("anthropic: body", (seen["body"]["model"], seen["body"]["system"][0]["text"], seen["body"]["messages"][0]["content"]),
      ("claude-test", "SYS", "hi"))
check("anthropic: system prompt cached", seen["body"]["system"][0].get("cache_control"), {"type": "ephemeral"})
check("anthropic: streaming requested", (seen["body"]["stream"], seen["body"]["max_tokens"]), (True, 32000))

p = ai.from_settings({"provider": "openai", "model": "qwen-test", "base_url": base + "/v1", "api_key": "k"}, env={})
check("openai: answer text", p.complete("SYS", [{"role": "user", "content": "hi"}]), "hello from fake ollama")
check("openai: endpoint", seen["path"], "/v1/chat/completions")
check("openai: system message first", seen["body"]["messages"][0], {"role": "system", "content": "SYS"})
check("openai: bearer", seen["headers"].get("authorization"), "Bearer k")

try:
    ai.from_settings({"provider": "anthropic"}, env={})
    check("anthropic without key refused", False, True)
except ai.AIError as e:
    check("anthropic without key refused", "no API key" in str(e), True)
try:
    ai.from_settings({}, env={})
    check("no provider refused", False, True)
except ai.AIError as e:
    check("no provider refused", "no AI provider" in str(e), True)
p = ai.from_settings({"provider": "openai", "model": "m", "base_url": base + "/nothing"}, env={})
try:
    p.complete("S", [{"role": "user", "content": "x"}])
    check("openai: HTTP error reported", False, True)
except ai.AIError as e:
    check("openai: HTTP error reported", "HTTP 404" in str(e), True)

# ---- 3. streaming, continuation, reasoning that eats the whole limit -----------------------------
SCRIPT = []          # per request: list of (kind, value) for the fake stream
reqs = []


class Stream(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        reqs.append(body)
        text, stop, thinking = SCRIPT.pop(0)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()

        def ev(name, obj):
            self.wfile.write(("event: %s\ndata: %s\n\n" % (name, json.dumps(obj))).encode())
        ev("message_start", {"type": "message_start", "message": {"usage": {
            "input_tokens": 100, "output_tokens": 1, "cache_read_input_tokens": 900, "cache_creation_input_tokens": 0}}})
        ev("ping", {"type": "ping"})
        if thinking:
            ev("content_block_start", {"type": "content_block_start", "index": 0, "content_block": {"type": "thinking"}})
            ev("content_block_delta", {"type": "content_block_delta", "index": 0,
                                       "delta": {"type": "thinking_delta", "thinking": "hmm " * 50}})
        for i in range(0, len(text), 5):
            ev("content_block_delta", {"type": "content_block_delta", "index": 1,
                                       "delta": {"type": "text_delta", "text": text[i:i + 5]}})
        ev("message_delta", {"type": "message_delta", "delta": {"stop_reason": stop}, "usage": {"output_tokens": 50}})
        ev("message_stop", {"type": "message_stop"})


s2 = HTTPServer(("127.0.0.1", 0), Stream)
threading.Thread(target=s2.serve_forever, daemon=True).start()
sb = "http://127.0.0.1:%d" % s2.server_address[1]
p = ai.from_settings({"provider": "anthropic", "model": "c", "api_key": "k", "base_url": sb, "max_tokens": 64}, env={})
SCRIPT[:] = [("Hello, wor", "max_tokens", True), ("ld!", "end_turn", False)]
check("stream: cut-off answer continued and joined", p.complete("S", [{"role": "user", "content": "x"}]), "Hello, world!")
check("stream: continuation request carries the partial text",
      [m["role"] for m in reqs[1]["messages"]], ["user", "assistant", "user"])
check("stream: partial text sent back", reqs[1]["messages"][1]["content"], "Hello, wor")
check("stream: usage counted", p.totals(), {"requests": 2, "input": 200, "output": 100, "cache_read": 1800, "cache_write": 0})
check("effort and thinking not sent by default", ("output_config" in reqs[0], "thinking" in reqs[0]), (False, False))

SCRIPT[:] = [("", "max_tokens", True)]
try:
    p.complete("S", [{"role": "user", "content": "x"}])
    check("stream: thinking ate the limit reported", False, True)
except ai.AIError as e:
    check("stream: thinking ate the limit reported", ("MCS4_AI_MAX_TOKENS" in str(e), "between_tools" in str(e)), (True, True))

p_e = ai.from_settings({"provider": "anthropic", "model": "c", "api_key": "k", "base_url": sb,
                        "effort": "medium", "thinking": "between_tools"}, env={})
SCRIPT[:] = [("ok", "end_turn", False)]
p_e.complete("S", [{"role": "user", "content": "x"}])
check("effort and thinking sent", (reqs[-1].get("output_config"), reqs[-1].get("thinking")),
      ({"effort": "medium"}, {"type": "between_tools"}))
check("effort shown in the provider name", p_e.describe(), "anthropic/c (effort medium, thinking between_tools)")
try:
    ai.from_settings({"provider": "anthropic", "api_key": "k", "effort": "huge"}, env={})
    check("unknown effort refused", False, True)
except ai.AIError as e:
    check("unknown effort refused", "effort 'huge' unknown" in str(e), True)

p_b = ai.from_settings({"provider": "anthropic", "model": "c", "api_key": "k", "base_url": sb, "budget": 50}, env={})
SCRIPT[:] = [("abc", "end_turn", False)]
p_b.complete("S", [{"role": "user", "content": "x"}])
n = len(reqs)
try:
    p_b.complete("S", [{"role": "user", "content": "x"}])
    check("budget stops the next request", False, True)
except ai.AIError as e:
    check("budget stops the next request", ("budget reached: 50 of 50" in str(e), len(reqs)), (True, n))
s2.shutdown()
srv.shutdown()

print("AI connector and designer: %s" % ("FAILED: %d" % fails if fails else "passed"))
sys.exit(1 if fails else 0)
