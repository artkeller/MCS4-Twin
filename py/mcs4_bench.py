#!/usr/bin/env python3
# MCS4-Twin - designer benchmark: the same ladder of tasks for several models, scored by the twin
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Every model gets the same system prompt, the same requests and the same number of rounds; every
# design is checked by the assembler, the analyzer and acceptance tests the model never sees. What
# counts is the net result of a task, not tokens per second.
#
#   python3 py/mcs4_bench.py --models qwen3-coder:30b,gpt-oss:120b
#   python3 py/mcs4_bench.py --models claude-sonnet-5-5 --tasks L1-copy,L2-change --budget 60000
#   python3 py/mcs4_bench.py --models gpt-oss:20b --check-context-only
#
# The provider (anthropic or openai) and its address and key come from the environment or --settings,
# as for py/mcs4_design.py; --models only names the models. Before its tasks, each model gets a
# context check: if the server cuts the system prompt, the model is skipped instead of designing from
# a fragment. Results go to bench-results/<time>/: SCORE.md, score.json, and one design folder per
# model and task with its raw answers and PROVENANCE.md. Description: docs/BENCH.md
import argparse
import getpass
import datetime
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import mcs4                                       # noqa: E402
import mcs4_design                                # noqa: E402
import mcs4_romdiff                               # noqa: E402
from mcs4 import ai, board_manifest               # noqa: E402

LADDER = os.path.join(ROOT, "bench", "ladder.json")


def load_ladder(path):
    with open(path, encoding="utf-8") as f:
        lad = json.load(f)
    if lad.get("format") != "mcs4-bench/1" or not lad.get("tasks"):
        raise SystemExit("bench: %s is not a ladder (format mcs4-bench/1)" % path)
    return lad


def slug(text):
    return re.sub(r"[^A-Za-z0-9_-]+", "-", text).strip("-")[:40]


def run_task(task, settings, model, out_root, log):
    """One task for one model. Returns a result dict for the score table."""
    prov = ai.from_settings(dict(settings, model=model))
    name = slug("%s-%s" % (task["id"], model))
    acc = os.path.join(ROOT, task["acceptance"]) if task.get("acceptance") else None
    t0 = time.time()
    res = {"task": task["id"], "model": model, "design": name, "own": False, "acceptance": None,
           "rounds": 0, "input": 0, "output": 0, "seconds": 0, "origin": "", "error": ""}
    try:
        report, out = mcs4_design.design(task["request"], name, prov, task.get("rounds", 3), task.get("example"),
                                         out_root=out_root, log=log, acceptance=acc)
        res["own"] = bool(report and report.ok)
        if report is not None and report.acceptance is not None:
            res["acceptance"] = report.acceptance.ok
        asm_path = os.path.join(out, name + ".asm")
        if os.path.exists(asm_path):
            try:
                if task.get("example"):
                    r = mcs4_romdiff.compare(os.path.join(ROOT, "asm", task["example"] + ".asm"), asm_path)
                    res["origin"] = "%s, %d%% like %s" % (r["verdict"], round(100 * r["similar"]), task["example"])
                else:
                    nm, r = mcs4_romdiff.closest(asm_path)
                    res["origin"] = "%s, %d%% like %s" % (r["verdict"], round(100 * r["similar"]), nm)
            except Exception:                    # a broken source is reported by the analyzer already
                pass
    except ai.AIError as e:
        res["error"] = str(e)
    t = prov.totals()
    res.update(rounds=_rounds(out_root, name), input=t.get("input", 0),
               output=t.get("output", 0), seconds=round(time.time() - t0))
    res["passed"] = bool(res["own"] and res["acceptance"] is not False and (not acc or res["acceptance"]))
    return res


def _rounds(out_root, name):
    folder = os.path.join(out_root, name)
    return len([f for f in os.listdir(folder) if f.startswith("round-")]) if os.path.isdir(folder) else 0


def score_md(results, checks, ladder, settings_desc, started):
    lines = ["# MCS4-Twin designer benchmark", "",
             "MCS4-Twin %s · Magic `%s` · (C) 2026 Thomas Walloschke, secon trust consult" % (mcs4.VERSION, mcs4.MAGIC), "",
             "| Field | Value |", "|---|---|",
             "| Ladder | %s |" % ladder.get("title", ""),
             "| Provider | %s |" % settings_desc,
             "| Started | %s |" % started,
             "| Finished | %s |" % _now(), "",
             "A task counts as passed only if the design passes its own checks and the acceptance tests, which "
             "the model never sees. Origin: how much of the ROM matches the worked example or the closest "
             "built-in firmware.", ""]
    if checks:
        lines += ["## Context check", "", "| Model | Result |", "|---|---|"]
        lines += ["| %s | %s |" % (m, t) for m, (ok, t) in checks.items()]
        lines.append("")
    models = list(dict.fromkeys(r["model"] for r in results))
    tasks = list(dict.fromkeys(r["task"] for r in results))
    if results:
        lines += ["## Overview", "", "| Model | " + " | ".join(tasks) + " | Passed |",
                  "|---|" + "---|" * (len(tasks) + 1)]
        for m in models:
            row = [r for r in results if r["model"] == m]
            cell = {r["task"]: ("**passed**" if r["passed"] else
                                "own only" if r["own"] else
                                "error" if r["error"] else "failed") for r in row}
            lines.append("| %s | %s | %d of %d |" % (m, " | ".join(cell.get(t, "-") for t in tasks),
                                                     sum(r["passed"] for r in row), len(row)))
        lines += ["", "## Details", "",
                  "| Model | Task | Own checks | Acceptance | Rounds | Input tokens | Output tokens | Seconds | Origin | Note |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        for r in results:
            lines.append("| %s | %s | %s | %s | %d | %d | %d | %d | %s | %s |" % (
                r["model"], r["task"], "passed" if r["own"] else "failed",
                {True: "passed", False: "**failed**", None: "-"}[r["acceptance"]], r["rounds"], r["input"],
                r["output"], r["seconds"], r["origin"] or "-", r["error"].replace("|", "/")[:120] or ""))
    lines.append("")
    return "\n".join(lines)


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def main(argv=None):
    ap = argparse.ArgumentParser(description="MCS-4 designer benchmark over several models")
    ap.add_argument("--models", required=True, help="comma-separated model names of the configured provider")
    ap.add_argument("--tasks", help="comma-separated task ids (default: the whole ladder)")
    ap.add_argument("--ladder", default=LADDER, help="ladder file (default bench/ladder.json)")
    ap.add_argument("--ask-key", action="store_true",
                    help="ask for the API key without echo (kept out of shell history and environment)")
    ap.add_argument("--settings", help="JSON file with provider settings (kept outside the repository)")
    ap.add_argument("--budget", type=int, help="most output tokens per task, thinking included")
    ap.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"], help="anthropic only")
    ap.add_argument("--max-tokens", type=int, help="output limit per request")
    ap.add_argument("--out", help="result folder (default bench-results/<time>)")
    ap.add_argument("--no-context-check", action="store_true", help="skip the context check")
    ap.add_argument("--check-context-only", action="store_true", help="only run the context check")
    args = ap.parse_args(argv)

    ladder = load_ladder(args.ladder)
    tasks = ladder["tasks"]
    if args.tasks:
        wanted = [t.strip() for t in args.tasks.split(",") if t.strip()]
        unknown = [t for t in wanted if t not in {x["id"] for x in tasks}]
        if unknown:
            ap.error("unknown task(s): %s (ladder has %s)" % (", ".join(unknown), ", ".join(x["id"] for x in tasks)))
        tasks = [t for t in tasks if t["id"] in wanted]
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    settings = {}
    if args.settings:
        with open(args.settings, encoding="utf-8") as f:
            settings = json.load(f)
    for key in ("budget", "effort", "max_tokens"):
        if getattr(args, key):
            settings[key] = getattr(args, key)
    if args.ask_key:
        settings["api_key"] = getpass.getpass("API key: ")
    try:
        probe = ai.from_settings(dict(settings, model=models[0]))
    except ai.AIError as e:
        print("Bench: %s" % e)
        return 2
    desc = probe.describe().rsplit("/", 1)[0]
    started = _now()
    out_root = args.out or os.path.join(ROOT, "bench-results", datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    os.makedirs(out_root, exist_ok=True)

    checks, results = {}, []

    def save():
        with open(os.path.join(out_root, "SCORE.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(score_md(results, checks, ladder, desc, started))
        with open(os.path.join(out_root, "score.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump({"version": mcs4.VERSION, "magic": mcs4.MAGIC, "provider": desc, "started": started,
                       "context_checks": {m: {"ok": ok, "text": t} for m, (ok, t) in checks.items()},
                       "results": results}, f, indent=2)
            f.write("\n")

    for model in models:
        if not args.no_context_check:
            print("== %s: context check ..." % model, flush=True)
            try:
                ok, text = mcs4_design.context_check(ai.from_settings(dict(settings, model=model)),
                                                     mcs4_design.system_prompt("calc8"))
            except ai.AIError as e:
                ok, text = False, "context check not possible: %s" % e
            checks[model] = (ok, text)
            print("   " + text, flush=True)
            save()
            if not ok or args.check_context_only:
                continue
        if args.check_context_only:
            continue
        for task in tasks:
            print("== %s: %s ..." % (model, task["id"]), flush=True)
            res = run_task(task, settings, model, out_root, log=lambda s: print("   " + s.replace("\n", "\n   "), flush=True))
            results.append(res)
            print("   -> %s (%d s, %d output tokens)%s" % (
                "PASSED" if res["passed"] else "own checks only" if res["own"] else "not passed",
                res["seconds"], res["output"], "  " + res["error"] if res["error"] else ""), flush=True)
            save()
    save()
    score = os.path.abspath(os.path.join(out_root, "SCORE.md"))
    print("\nScore: %s" % (os.path.relpath(score, ROOT) if score.startswith(ROOT + os.sep) else score))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
