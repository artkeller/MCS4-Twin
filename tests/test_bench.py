# MCS4-Twin - designer benchmark against a fake OpenAI-compatible server (as Ollama or Open WebUI)
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Two fake models: "good" answers every design request with the CALC8 firmware (inside a <think>
# block it first drafts a wrong one), "short" loses the start of long prompts like a server with a
# small context window. Checks: context check, skipping, the copy task
# passes, the counter task passes only its own checks (the acceptance tests catch the copy), score files.
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "py"))
import mcs4_bench                                  # noqa: E402
import mcs4_design                                 # noqa: E402
from mcs4 import ai                                # noqa: E402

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
ANSWER = ("<think>First draft:\n```asm\nJUN 0\n```\n```json\n{\"broken\": true}\n```\n</think>\n"
          "=== NOTES ===\nCALC8 again.\n\n```asm\n%s```\n\n```json\n%s\n```\n" % (SRC, json.dumps(MANIFEST, indent=2)))


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if not self.path.endswith("/chat/completions"):
            self.send_response(405)
            self.end_headers()
            self.wfile.write(b'{"detail":"Method Not Allowed"}')
            return
        system = body["messages"][0]["content"]
        user = body["messages"][-1]["content"]
        model = body["model"]
        if model == "short":
            system = system[-4000:]                    # the server kept only the end of the prompt
        if "context check" in user:
            text = " ".join(re.findall(r"Context check code \d: (\S+)", system))
        else:
            text = ANSWER
        out = {"model": model + ":latest", "choices": [{"message": {"role": "assistant", "content": text},
                                                        "finish_reason": "stop"}],
               "usage": {"prompt_tokens": len(system) // 4, "completion_tokens": len(text) // 4}}
        data = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


srv = HTTPServer(("127.0.0.1", 0), Fake)
threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ.update(MCS4_AI_PROVIDER="openai", MCS4_AI_BASE_URL="http://127.0.0.1:%d/api" % srv.server_address[1],
                  MCS4_AI_API_KEY="test-key", NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost")
os.environ.pop("HTTPS_PROXY", None)

# context check alone
p = ai.from_settings({"model": "good"})
ok, text = mcs4_design.context_check(p, mcs4_design.system_prompt("calc8"))
check("context check passes on a full window", ok, True)
ok, text = mcs4_design.context_check(ai.from_settings({"model": "short"}), mcs4_design.system_prompt("calc8"))
check("context check finds a cut prompt", (ok, "start" in text and "num_ctx" in text), (False, True))

with tempfile.TemporaryDirectory() as tmp:
    with contextlib.redirect_stdout(io.StringIO()):            # the run's own progress output stays quiet
        rc = mcs4_bench.main(["--models", "good,short", "--tasks", "L1-copy,L3-counter", "--out", tmp])
    check("bench: exit code", rc, 0)
    with open(os.path.join(tmp, "score.json"), encoding="utf-8") as f:
        sc = json.load(f)
    res = {(r["model"], r["task"]): r for r in sc["results"]}
    check("bench: short model skipped after its context check",
          (sc["context_checks"]["short"]["ok"], [k for k in res if k[0] == "short"]), (False, []))
    check("bench: copy task passes", (res[("good", "L1-copy")]["own"], res[("good", "L1-copy")]["acceptance"],
                                      res[("good", "L1-copy")]["passed"]), (True, True, True))
    check("bench: copy recognised", res[("good", "L1-copy")]["origin"].startswith("identical"), True)
    check("bench: think draft ignored, one round", res[("good", "L1-copy")]["rounds"], 1)
    c = res[("good", "L3-counter")]
    check("bench: counter task, own checks pass but acceptance fails", (c["own"], c["acceptance"], c["passed"]),
          (True, False, False))
    with open(os.path.join(tmp, "SCORE.md"), encoding="utf-8") as f:
        md = f.read()
    check("score: overview row", "| good | **passed** | own only | 1 of 2 |" in md, True)
    check("score: context check listed", "context check FAILED" in md, True)
    with open(os.path.join(tmp, "L1-copy-good", "PROVENANCE.md"), encoding="utf-8") as f:
        pv = f.read()
    check("provenance: prompt hash and served model", ("SHA-256" in pv, "good:latest" in pv), (True, True))
    check("no key in any result file", any("test-key" in open(os.path.join(dp, fn), encoding="utf-8", errors="replace").read()
                                           for dp, _, fns in os.walk(tmp) for fn in fns), False)

# a damaged base URL (terminal paste artefacts) is named, not sent
for bad in ("http://127.0.0.1:8080/api~", "\x1b[200~http://127.0.0.1:8080/api", "127.0.0.1:8080/api"):
    try:
        ai.from_settings({"provider": "openai", "model": "m", "base_url": bad}, env={})
        check("damaged base URL refused: %r" % bad, False, True)
    except ai.AIError as e:
        check("damaged base URL refused: %r" % bad, "MCS4_AI_BASE_URL" in str(e), True)
try:
    ai.from_settings({"provider": "openai", "model": "m", "base_url": "http://127.0.0.1:%d/nothing" % srv.server_address[1]},
                     env={})._post("http://127.0.0.1:%d/nothing/x" % srv.server_address[1], {}, {})
    check("HTTP error names the address", False, True)
except ai.AIError as e:
    check("HTTP error names the address", ("HTTP 405 at" in str(e), "/nothing/x" in str(e), "MCS4_AI_BASE_URL" in str(e)),
          (True, True, True))
srv.shutdown()

print("Designer benchmark: %s" % ("FAILED: %d" % fails if fails else "passed"))
sys.exit(1 if fails else 0)
