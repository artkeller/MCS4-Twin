#!/usr/bin/env python3
# MCS4-Twin - AI designer: from a request to firmware, board manifest and tests, checked by the twin
# Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Usage:  python3 py/mcs4_design.py "Build a four-function calculator with eight hex displays" --name mycalc
#         python3 py/mcs4_design.py --prompt-file request.txt --name mycalc --rounds 5 --example calc8
#         python3 py/mcs4_design.py --print-system          show the complete system prompt and stop
#
# The loop: the model answers with notes, assembler source and manifest; the twin assembles and
# analyzes (py/mcs4/board_manifest.py); every error goes back to the model, until the design passes or
# the rounds are used up. Nothing is accepted on the model's word.
# Results go to designs/<name>/: <name>.asm, <name>.board.json, NOTES.md and PROVENANCE.md (who answered
# what, when, with which model; keys are never written). The provider is set in the environment or in
# --settings FILE, see py/mcs4/ai.py. Standard library only.
import argparse
import getpass
import datetime
import hashlib
import json
import os
import re
import secrets
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import mcs4                                       # noqa: E402
from mcs4 import ai, asm, board_manifest          # noqa: E402
import mcs4_romdiff                                 # noqa: E402

PROMPT = os.path.join(ROOT, "prompts", "mcs4_designer.md")
ASM_BLOCK = re.compile(r"```(?:asm|assembly|nasm)?[^\n]*\n(.*?)```", re.S)
JSON_BLOCK = re.compile(r"```json[^\n]*\n(.*?)```", re.S)


def system_prompt(example=None):
    """The prompt file plus a reference appendix generated from the code, so it cannot drift."""
    with open(PROMPT, encoding="utf-8") as f:
        text = re.sub(r"<!--.*?-->\s*", "", f.read(), flags=re.S)
    m4040 = sorted(asm.NOARG_4040)
    m4004 = sorted(set(asm.NOARG) | set(asm.REG) | set(asm.DATA4) | set(asm.PAIR) | set(asm.TWO_BYTE))
    parts = [text, "\n# Appendix (generated from MCS4-Twin %s)\n" % mcs4.VERSION,
             "## Instructions\n\n4004 (%d): %s\n\n4040 only (%d): %s\n\nJCN conditions: %s or a number 0-15\n"
             % (len(m4004), " ".join(m4004), len(m4040), " ".join(m4040), " ".join(sorted(asm.COND))),
             "## Assembler syntax\n\n```\n%s\n```\n" % _asm_syntax(),
             "## Manifest format\n\n%s\n" % _manifest_doc(),
             "## How the twin runs your test cases\n\n%s\n" % board_manifest.test_procedure()]
    for name in ("calc8", "calc8s", "calc7"):
        with open(os.path.join(ROOT, "boards", name + ".board.json"), encoding="utf-8") as f:
            parts.append("## Board model %s\n\n```json\n%s```\n" % (name, f.read()))
    if example:
        with open(os.path.join(ROOT, "asm", example + ".asm"), encoding="utf-8") as f:
            parts.append("## Worked example: firmware of %s\n\n```asm\n%s```\n" % (example, f.read()))
    return "\n".join(parts)


def _asm_syntax():
    with open(os.path.join(HERE, "mcs4", "asm.py"), encoding="utf-8") as f:
        src = f.read()
    m = re.search(r"# Syntax.*?(?=\n\nimport|\nimport)", src, re.S)
    return "\n".join(l[2:] for l in m.group(0).splitlines()) if m else ""


def _manifest_doc():
    with open(os.path.join(ROOT, "docs", "BOARD_MANIFEST.md"), encoding="utf-8") as f:
        doc = f.read()
    start = doc.find("## Format")
    end = doc.find("## What the analyzer checks")
    return doc[start:end].strip()


def parse(answer):
    """Splits an answer into notes, source and manifest; returns (notes, source, manifest, problems)."""
    problems = []
    answer = ai.strip_thinking(answer)
    # the last blocks count: a model that drafts before it answers puts its final version last
    start = answer.rfind("=== NOTES ===")
    if start > 0:
        answer = answer[start:]
    notes = answer.split("```")[0].replace("=== NOTES ===", "").strip()
    jsons = JSON_BLOCK.findall(answer)
    rest = JSON_BLOCK.sub("", answer)
    asms = ASM_BLOCK.findall(rest)
    source = asms[-1] if asms else None
    manifest = None
    if not source:
        problems.append("no ```asm block with the source")
    if not jsons:
        problems.append("no ```json block with the manifest")
    else:
        try:
            manifest = json.loads(jsons[-1])
        except ValueError as e:
            problems.append("the manifest is not valid JSON: %s" % e)
    return notes, source, manifest, problems


def feedback(problems=None, report=None, asm_error=None):
    lines = ["The twin checked your design and it does not pass yet. Fix every point below and answer "
             "again with all three parts (notes, complete source, complete manifest)."]
    for p in problems or []:
        lines.append("- format: " + p)
    if asm_error:
        lines.append("- assembler: " + asm_error)
    if report:
        lines += ["- " + e for e in report.errors]
        if report.warnings:
            lines.append("Warnings (fix if they point to a real mistake):")
            lines += ["- " + w for w in report.warnings]
        if report.facts:
            lines.append("Facts measured by the twin: " + "; ".join("%s: %s" % kv for kv in report.facts.items()))
    return "\n".join(lines)



def _rel(path):
    """The path relative to the repository, or absolute when it lies on another drive (Windows:
    the temporary folder on C:, the checkout on D:)."""
    try:
        return os.path.relpath(path, ROOT).replace(os.sep, "/")
    except ValueError:
        return os.path.abspath(path).replace(os.sep, "/")

def design(request, name, provider, rounds=4, example=None, out_root=None, log=print,
           acceptance=None, show_acceptance=False):
    """acceptance: path of an acceptance file (mcs4-accept/1). Its tests are never put into the prompt;
    they run after the design has passed its own checks. On failure the session stops, unless
    show_acceptance is set: then the failures go back to the model like any other finding (and the
    tests are no longer hidden from it). The returned report carries .acceptance and .passed."""
    out = os.path.join(out_root or os.path.join(ROOT, "designs"), name)
    os.makedirs(out, exist_ok=True)
    system = system_prompt(example)
    messages = [{"role": "user", "content": request}]
    prov = ["# Provenance of design %s" % name, "",
            "| Field | Value |", "|---|---|",
            "| Request | %s |" % request.replace("\n", " ").replace("|", "/"),
            "| Provider | %s |" % provider.describe(),
            "| Twin | MCS4-Twin %s, %s |" % (mcs4.VERSION, mcs4.MAGIC),
            "| System prompt | prompts/mcs4_designer.md + generated appendix (%d characters)%s, SHA-256 %s |"
            % (len(system), ", example " + example if example else "",
               hashlib.sha256(system.encode("utf-8")).hexdigest()[:16]),
            "| Started | %s |" % _now()]
    acc_rep = None
    if acceptance:
        acc, problems = board_manifest.load_acceptance(acceptance)
        if problems:
            raise ai.AIError("; ".join(problems))
        with open(acceptance, "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        prov.append("| Acceptance | %s, %d tests, SHA-256 %s, %s |" % (
            os.path.basename(acceptance), len(acc["tests"]), digest[:16],
            "failures shown to the model" if show_acceptance else "hidden from the model"))
    prov.append("")
    report = None
    for rnd in range(1, rounds + 1):
        log("round %d: asking %s ..." % (rnd, provider.describe()))
        before = len(provider.usage)
        try:
            answer = provider.complete(system, messages)
        finally:
            used = provider.usage[before:]
            if used:
                line = _usage_line(used)
                log("round %d: %s" % (rnd, line))
                prov.append("## Round %d (%s)\n\nTokens: %s\n" % (rnd, _now(), line))
                _write_prov(out, prov)
        # the raw answer is kept, whatever happens next: it was paid for
        with open(os.path.join(out, "round-%02d.answer.md" % rnd), "w", encoding="utf-8", newline="\n") as f:
            f.write(answer if answer.endswith("\n") else answer + "\n")
        messages.append({"role": "assistant", "content": answer})
        notes, source, manifest, problems = parse(answer)
        if problems:
            log("round %d: answer incomplete: %s" % (rnd, "; ".join(problems)))
            prov.append("Answer incomplete: %s\n" % "; ".join(problems))
            messages.append({"role": "user", "content": feedback(problems=problems)})
            continue
        asm_path = os.path.join(out, name + ".asm")
        with open(asm_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(source if source.endswith("\n") else source + "\n")
        manifest["firmware"] = _rel(asm_path)
        with open(os.path.join(out, name + ".board.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(manifest, f, indent=2)
            f.write("\n")
        with open(os.path.join(out, "NOTES.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write("# %s\n\n%s\n" % (name, notes))
        report = board_manifest.analyze(manifest, ROOT)
        log(report.text())
        prov.append("```\n%s\n```\n" % report.text())
        origin = _origin(asm_path, example)
        if origin:
            log("origin: " + origin)
            prov.append("Origin: %s\n" % origin)
        if report.ok and acceptance:
            acc_rep = board_manifest.acceptance(manifest, acceptance, ROOT)
            log(acc_rep.text())
            prov.append("Acceptance (%s):\n\n%s\n" % (
                "hidden from the model" if not show_acceptance else "failures shown to the model",
                _acceptance_table(acc_rep)))
            if not acc_rep.ok:
                if show_acceptance and rnd < rounds:
                    messages.append({"role": "user", "content": feedback(report=acc_rep)})
                    continue
                prov.append("**Result: passed its own checks in round %d, but FAILED the acceptance tests.** "
                            "The model wrote tests that its design passes, the person's tests show it does not "
                            "do what was asked. Kept for review.\n" % rnd)
                break
        if report.ok:
            prov.append("**Result: passed in round %d%s.** Accepted by the twin's checks, not by the model's word. "
                        "A human still has to review the design.\n"
                        % (rnd, ", own checks and acceptance tests" if acceptance else ""))
            break
        messages.append({"role": "user", "content": feedback(report=report)})
    else:
        prov.append("**Result: not passed after %d rounds.** The last attempt is kept for review.\n" % rounds)
    if report is not None:
        report.acceptance = acc_rep
        report.passed = report.ok and (acc_rep is None or acc_rep.ok) and (not acceptance or acc_rep is not None)
    served = sorted({u.get("model") for u in provider.usage if u.get("model")})
    if served:
        prov.append("Model as reported by the server: %s\n" % ", ".join(served))
    prov.append("Total: %s\n" % _usage_line(provider.usage))
    prov.append("Finished: %s\n" % _now())
    _write_prov(out, prov)
    log("total: %s" % _usage_line(provider.usage))
    return report, out


def context_check(provider, system):
    """Checks that the server reads the whole system prompt: a code at its start and one at its end must
    both come back. Servers with a small context window (Ollama's default) cut long prompts without
    an error, and the model would then design from a fragment. Returns (ok, text)."""
    a, b = "BEGIN-%s" % secrets.token_hex(3).upper(), "END-%s" % secrets.token_hex(3).upper()
    probe = ("Context check code 1: %s\n\n%s\n\nContext check code 2: %s\n" % (a, system, b))
    ask = [{"role": "user", "content": "This is a context check, not a design request. Reply with context "
            "check code 1 and context check code 2 from the system prompt, separated by one blank, and "
            "nothing else."}]
    saved = provider.max_tokens
    provider.max_tokens = min(saved, 8000)
    try:
        answer = provider.complete(probe, ask)
    finally:
        provider.max_tokens = saved
    got = (a in answer, b in answer)
    tokens = provider.usage[-1].get("input") if provider.usage else 0
    if all(got):
        return True, "context check passed: both ends of the %d-character prompt were read (%s input tokens)" % (
            len(probe), tokens or "?")
    lost = "start" if not got[0] else "end"
    return False, ("context check FAILED: the %s of the %d-character prompt did not reach the model (%s input "
                   "tokens counted). The server's context window is too small; on Ollama raise num_ctx "
                   "(e.g. 32768) for this model." % (lost, len(probe), tokens or "?"))


def _acceptance_table(rep):
    rows = ["| Keys | Expected | Shown | |", "|---|---|---|---|"]
    for r in getattr(rep, "results", []):
        want = " or ".join(r["expect"]) if isinstance(r["expect"], list) else r["expect"]
        rows.append("| `%s` | %s | %s | %s |" % (r["keys"], want, r["got"] if r["got"] is not None else "-",
                                                "passed" if r["ok"] else "**failed**"))
    if rep.errors and not getattr(rep, "results", []):
        rows.append("| | | | %s |" % "; ".join(rep.errors))
    return "\n".join(rows)


def _origin(asm_path, example):
    """How much of the ROM comes from the worked example (or the closest built-in firmware)."""
    try:
        if example:
            return mcs4_romdiff.line(mcs4_romdiff.compare(os.path.join(ROOT, "asm", example + ".asm"), asm_path),
                                     example + " (the worked example)")
        name, r = mcs4_romdiff.closest(asm_path)
        return "closest built-in firmware: " + mcs4_romdiff.line(r, name)
    except (asm.AsmError, OSError):
        return None


def _usage_line(usage):
    t = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
    for u in usage:
        for k in t:
            t[k] += u.get(k) or 0
    stops = ", ".join(str(u.get("stop")) for u in usage)
    s = "%d request(s), input %d, output %d" % (len(usage), t["input"], t["output"])
    if t["cache_read"] or t["cache_write"]:
        s += ", cache read %d, cache write %d" % (t["cache_read"], t["cache_write"])
    return s + " (stop: %s)" % stops


def _write_prov(out, prov):
    # written after every round, so an aborted session still leaves its record
    with open(os.path.join(out, "PROVENANCE.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(prov) + "\n")


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def main(argv=None):
    ap = argparse.ArgumentParser(description="MCS-4 designer: request -> firmware + manifest, checked by the twin")
    ap.add_argument("request", nargs="?", help="what to build, in plain words")
    ap.add_argument("--prompt-file", help="read the request from a file")
    ap.add_argument("--name", default="design", help="name of the design (folder designs/NAME)")
    ap.add_argument("--rounds", type=int, default=4, help="attempts including corrections (default 4)")
    ap.add_argument("--example", choices=["calc8", "calc8s", "calc7"], help="add that firmware as worked example")
    ap.add_argument("--acceptance", metavar="FILE",
                    help="your own acceptance tests (mcs4-accept/1), run after the model's; never shown to it")
    ap.add_argument("--show-acceptance", action="store_true",
                    help="send failed acceptance tests back to the model (they are then no longer hidden)")
    ap.add_argument("--check-context", action="store_true",
                    help="only check that the model receives the whole system prompt, then stop")
    ap.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"],
                    help="anthropic: how much the model works and thinks (default: the model's own)")
    ap.add_argument("--thinking", choices=["adaptive", "between_tools", "disabled"],
                    help="anthropic: between_tools skips the thinking before the answer")
    ap.add_argument("--budget", type=int, help="most output tokens of the whole session, thinking included")
    ap.add_argument("--max-tokens", type=int, help="output limit per request (default 32000, or MCS4_AI_MAX_TOKENS)")
    ap.add_argument("--ask-key", action="store_true",
                    help="ask for the API key without echo (kept out of shell history and environment)")
    ap.add_argument("--settings", help="JSON file with provider settings (kept outside the repository)")
    ap.add_argument("--print-system", action="store_true", help="print the complete system prompt and stop")
    args = ap.parse_args(argv)
    if args.print_system:
        print(system_prompt(args.example))
        return 0
    request = args.request
    if args.prompt_file:
        with open(args.prompt_file, encoding="utf-8") as f:
            request = f.read().strip()
    if not request and not args.check_context:
        ap.error("no request given")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", args.name):
        ap.error("--name: letters, digits, - and _ only")
    settings = None
    if args.settings:
        with open(args.settings, encoding="utf-8") as f:
            settings = json.load(f)
    provider = None
    try:
        for key in ("max_tokens", "effort", "thinking", "budget"):
            if getattr(args, key):
                settings = dict(settings or {}, **{key: getattr(args, key)})
        if args.ask_key:
            settings = dict(settings or {}, api_key=getpass.getpass("API key: "))
        provider = ai.from_settings(settings)
        if args.check_context:
            ok, text = context_check(provider, system_prompt(args.example))
            print(text)
            print("spent: %s" % _usage_line(provider.usage))
            return 0 if ok else 1
        report, out = design(request, args.name, provider, args.rounds, args.example,
                             acceptance=args.acceptance, show_acceptance=args.show_acceptance)
    except ai.AIError as e:
        print("Designer: %s" % e)
        if provider is not None and provider.usage:
            print("spent: %s" % _usage_line(provider.usage))
        return 2
    passed = bool(report and report.passed)
    if report and report.ok and report.acceptance is not None and not report.acceptance.ok:
        verdict = "passed its own tests, FAILED acceptance"
    else:
        verdict = "passed" if passed else "NOT passed"
    print("\nDesign in %s: %s" % (_rel(out), verdict))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
