# The MCS-4 designer

MCS4-Twin · P1V3R67 · Magic `MCS4TWIN-P1V3R67-20261220` · (C) 2026 Thomas Walloschke, secon trust consult

**Status:** the AI generation is not finished in this project. The designer, the benchmark and the manifests work as described here; the AI generation itself continues in the sister project [MCS40-Twin](https://github.com/artkeller/MCS40-Twin), on the 4040.

You describe what to build, an AI model of your choice designs firmware and board, and the twin checks the result. Every error the assembler or the analyzer finds goes back to the model, until the design passes or the rounds are used up. Nothing is accepted on the model's word, and at the end a human still reviews the design.

```sh
python3 py/mcs4_design.py "Build a four-function calculator with eight hex displays" --name mycalc
python3 py/mcs4_design.py --prompt-file request.txt --name mycalc --rounds 5 --example calc8
python3 py/mcs4_design.py --print-system        # the complete system prompt, to read or to paste elsewhere
```

## What the model gets

An API call starts empty: no model remembers earlier chats or knows this project. Everything it needs travels in the system prompt:

- `prompts/mcs4_designer.md`: role, the four chips after the MCS-4 Users Manual, the hard rules (three stack levels, page boundaries, only real instructions, comments in Intel style, at least five tests, no invention) and the answer format. Edit this file to change the designer; the code does not hold any prompt text.
- A generated appendix: the 46 instructions of the 4004 and the 14 of the 4040 taken from the assembler itself, its syntax, the manifest format from `docs/BOARD_MANIFEST.md`, and the three board manifests of the twin. Generated from the code, so the prompt cannot drift away from what the assembler accepts.
- With `--example calc8` (or `calc8s`, `calc7`) also that firmware as a worked example. That roughly doubles the prompt (about 33,000 characters instead of 15,000) and helps smaller models a lot.

## The loop

1. The model answers with notes, the complete source in an `asm` block and the complete manifest in a `json` block.
2. The designer writes them to `designs/<name>/` and runs the analyzer (`docs/BOARD_MANIFEST.md`): structure, assembly, ROM pages, ports, RAM, stack depth, and the model's own test cases on the twin.
3. If anything fails, the model receives the findings and the facts the twin measured, and answers again in full.
4. The designer compares the assembled ROM with the worked example (or, without one, with the closest of the three built-in firmwares) and records the origin: *identical* (taken over unchanged), *changed* (with the share and the first difference) or *new*. A design that passes only because the example was copied is visible at once. By hand: `python3 py/mcs4_romdiff.py asm/calc8.asm designs/<name>/<name>.asm`.
5. `designs/<name>/PROVENANCE.md` records the request, provider and model, the twin's version, every round with its report, and the result. API keys never appear there.

The tests run when the design keeps the port layout of one of the three board models (`calc8`, `calc8s`, `calc7`). Any other layout is checked in neutral mode: structure, ROM, ports and RAM yes, display tests no. A generic board that runs any layout is the next step of the project.

`designs/` is in `.gitignore`. Commit a design deliberately once you have reviewed it.

## Choosing the model

The provider is instance data: it is set in the environment or in a JSON file passed with `--settings`, kept outside the repository. See also `py/mcs4/ai.py`.

**Claude through the Anthropic API:**

```sh
export MCS4_AI_PROVIDER=anthropic
export MCS4_AI_MODEL=claude-sonnet-5-5
export ANTHROPIC_API_KEY=...            # Claude Console: platform.claude.com, Settings > API keys
```

**A local model with an OpenAI-compatible server** (Ollama, LocalAI, vLLM, llama.cpp server):

```sh
export MCS4_AI_PROVIDER=openai
export MCS4_AI_BASE_URL=http://127.0.0.1:11434/v1      # Ollama; LocalAI and vLLM use their own port
export MCS4_AI_MODEL=qwen2.5-coder:32b                 # whatever the server offers
```

**Ollama behind Open WebUI** (only Open WebUI's port published): `MCS4_AI_BASE_URL=http://127.0.0.1:<port>/api` with an Open WebUI API key in `MCS4_AI_API_KEY` or asked for with `--ask-key`; see `docs/BENCH.md`. Check first that the model receives the whole prompt: `python3 py/mcs4_design.py --check-context --example calc8`.

Windows (cmd): `set MCS4_AI_PROVIDER=openai` and so on, or PowerShell: `$env:MCS4_AI_PROVIDER="openai"`.

## Acceptance tests: the model does not grade itself

The model writes the test cases of its own manifest, so "passed" alone means: the firmware does what the model expected of it. Your own acceptance tests check what *you* expect:

```sh
python3 py/mcs4_design.py "Eine Stoppuhr auf dem calc8-Layout: ..." --name stop3 --acceptance acceptance/stopwatch.accept.json
```

- The file (format `mcs4-accept/1`, see `docs/BOARD_MANIFEST.md`) is never put into the prompt. Its tests run after the design has passed its own checks.
- A design counts as passed only when it passes both. If it passes its own tests and fails yours, the session stops at once, without further paid rounds; the console says "passed its own tests, FAILED acceptance", and `PROVENANCE.md` holds the file name, its SHA-256, and a table of every acceptance test with expected and shown display.
- `--show-acceptance` sends failed acceptance tests back to the model like any other finding, so it can correct the design. The tests are then no longer hidden from it, and `PROVENANCE.md` says so.
- Write the tests from the request, not from the design. `acceptance/stopwatch.accept.json` holds the six checks that confirmed the first stopwatch, `acceptance/calc8.accept.json` eight calculations for the calc8 and calc8s layouts.

## Long answers, tokens and cost

A firmware source is long: the CALC8 source alone is about 18,000 characters, CALC7 about 33,000. Answer, source and manifest together can exceed what a model writes in one answer. The connector handles that:

- Requests to the Anthropic API are streamed, with an output limit of 32,000 tokens per request (`MCS4_AI_MAX_TOKENS` or `--max-tokens`). Check the limit your model allows.
- If an answer stops at the limit, the connector asks the model to continue exactly where it stopped, up to three times (`MCS4_AI_CONTINUE`), and joins the parts. Nothing paid for is thrown away.
- If a model spends the whole limit on its own reasoning and writes no text, the designer stops with that message; raise the limit.
- The system prompt is marked for prompt caching: later rounds and continuations within a few minutes read it from the cache at a fraction of the price.
- Every raw answer is kept as `designs/<name>/round-NN.answer.md`, and `PROVENANCE.md` is written after each round.
- The console shows input, output and cache tokens per round and in total, and `PROVENANCE.md` records them, so you can compare with the bill in the Claude Console (Usage).

**Thinking.** Current Claude models think before they answer, and that thinking counts against the output limit although its text is not returned. Claude Sonnet 5.5 thinks adaptively at effort `high` unless told otherwise; on a hard request it can spend the whole limit on thinking and return no text. Three controls, all optional, passed to the API exactly as given:

```sh
python3 py/mcs4_design.py "..." --name x --effort medium            # output_config.effort: low medium high xhigh max
python3 py/mcs4_design.py "..." --name x --thinking between_tools   # no thinking before the answer (up to effort high)
python3 py/mcs4_design.py "..." --name x --max-tokens 64000         # Claude Sonnet 5.5 allows up to 128000
```

Or in the environment: `MCS4_AI_EFFORT`, `MCS4_AI_THINKING`, `MCS4_AI_MAX_TOKENS`. Keep them the same within a session: changing the effort between requests can invalidate the prompt cache.

**Budget.** `--budget 60000` (or `MCS4_AI_BUDGET`) is the most output tokens, thinking included, that one session may spend; when it is reached, no further request is sent and the console shows what was spent. Output tokens are the expensive ones.

A first run with the CALC8 example typically takes one or two rounds of 10,000 to 30,000 output tokens. Start with `--rounds 2` and look at the answers before spending more.

**Replay**, for tests and for reproducing a session: `MCS4_AI_PROVIDER=replay`, `MCS4_AI_REPLAY=<folder>` with the answers as `01.md`, `02.md`, … in order.

A local model has to prove that it can write correct 4004 code; the loop shows that quickly. Expect small models to need the worked example and more rounds, and some never to pass. That is the point of the checks: they measure the model instead of trusting it.

## What is tested, and what is not

Tested without network (`tests/test_designer.py`): the loop with recorded answers (a faulty design, an incomplete answer, a correct design, an answer cut off twice), the provenance file with token counts, the kept raw answers, the request format of both providers against a fake server on 127.0.0.1 (endpoint, headers, body, error handling, refusal without key), and streaming with continuation and the reasoning-ate-the-limit case.

**Live, with `claude-sonnet-5-5`** (user's runs, 2026-12-08 and 09):

- R15: failed, the answer was cut off at the then limit of 16,000 tokens and not kept. Fixed in R16.
- R16, "a four-function calculator with eight hex digits" with the CALC8 example: passed in round 1, but the ROM was byte for byte the example's. A request the example already fulfils proves only the chain, not the model.
- R16, "like CALC8, but the divide key squares the display" with the CALC8 example: passed in round 1 with 469 bytes instead of 533, a real change.
- R16, "a four-digit decimal counter" without example: failed in three rounds. The tests ran one after another on the same board without power-on, which the prompt did not say, so every test counted on from the previous one; the model could not find a fault in its code and spent round 3 entirely on reasoning. Fixed in R17: every test starts from power-on, and the prompt describes exactly how the keys are pressed.
- R16 again, the stored counter analyzed by R17: passed, 6 of 6 tests, ROM 7 % similar to CALC8. Written without an example, and correct from the start.
- R17, "a stopwatch, key 0 starts and stops, C resets, display in tenths of a second": round 1 spent the whole 32,000 tokens on thinking and returned no text. The test format had no way to let time pass, so no sensible test case could be written. Fixed in R18: waits `~N` and lists of accepted displays in tests, effort, thinking and budget controls.
- R18, the same stopwatch with `--effort medium --max-tokens 64000`: passed in round 1, 155 bytes of new code (5 % similar to the nearest built-in firmware), about 29,400 output tokens. Six independent checks by the user, run afterwards in the twin, all exact: 5 s → 50, 10 s → 100 (decimal, not hex), reset, display holds after stop, counts on after a pause, 60 s → 600 without drift. Those checks became `acceptance/stopwatch.accept.json` and the reason for acceptance tests in R19.
