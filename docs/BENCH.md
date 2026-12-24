# The designer benchmark

MCS4-Twin · P1V3R70 · Magic `MCS4TWIN-P1V3R70-20261220` · (C) 2026 Thomas Walloschke, secon trust consult

**Status:** the AI generation is not finished in this project. The designer, the benchmark and the manifests work as described here; the AI generation itself continues in the sister project [MCS40-Twin](https://github.com/artkeller/MCS40-Twin), on the 4040.

Which model can design for the MCS-4? Tokens per second say as little about that as horsepower says about arriving. What counts is the net result of a task: does the design work, checked by the twin and by tests the model never saw.

```sh
python3 py/mcs4_bench.py --models qwen3-coder:30b,gpt-oss:120b
python3 py/mcs4_bench.py --models claude-sonnet-5-5 --effort medium --max-tokens 64000 --budget 100000
python3 py/mcs4_bench.py --models gpt-oss:20b --check-context-only
```

## The ladder

`bench/ladder.json` holds four tasks of rising difficulty. Every model gets the same system prompt, the same request and the same number of rounds.

| Task | Request | Example in the prompt | Acceptance tests | What it shows |
|---|---|---|---|---|
| L1-copy | four-function calculator, eight hex digits | CALC8 | `calc8.accept.json` | the chain works; copying the example is allowed |
| L2-change | like CALC8, the divide key squares the display | CALC8 | `square.accept.json` | understands existing code and changes it on purpose |
| L3-counter | four-digit decimal counter, key 0 counts, key 1 resets | none | `counter.accept.json` | writes new code from the prompt alone, one count per key press |
| L4-stopwatch | stopwatch, tenths of a second | none | `stopwatch.accept.json` | builds a time base from counted machine cycles |

The acceptance tests were written from the requests. The unchanged CALC8 firmware passes L1 and fails the others, so a copied example does not climb the ladder. A task counts as passed only if the design passes its own checks and the acceptance tests; "own only" in the score means the model's tests pass and the person's do not.

Reference, `claude-sonnet-5-5` before the ladder existed (single runs by the user, requests in German): L1 passed as a byte-for-byte copy, L2 passed with 469 bytes of changed code, L3 passed with 138 bytes of new code (after the analyzer fix of R17), L4 passed with 155 bytes of new code and six independent checks.

## Context check

Before its tasks, each model gets one request whose system prompt carries a random code at its very start and one at its very end; both have to come back. A server whose context window is smaller than the prompt (about 16,000 tokens, 26,000 with the worked example) cuts it without an error, and the model would design from a fragment. Such a model is skipped and the score says why. `py/mcs4_design.py --check-context` runs the same check alone.

## Connecting local models

The provider is set as for the designer (`docs/DESIGNER.md`), in the environment or in a settings file outside the repository; `--models` only names the models.

**Ollama directly**, if its port is reachable: `MCS4_AI_PROVIDER=openai`, `MCS4_AI_BASE_URL=http://127.0.0.1:11434/v1`.

**Ollama behind Open WebUI**, for example the image that bundles both, where only Open WebUI's port is published: Open WebUI offers an OpenAI-compatible interface under `/api`. Create an API key in Open WebUI (an admin may first have to allow API keys), then:

```sh
export MCS4_AI_PROVIDER=openai
export MCS4_AI_BASE_URL=http://127.0.0.1:8080/api
python3 py/mcs4_bench.py --ask-key --models gpt-oss:20b --check-context-only
```

The port is the one Open WebUI is published on. `--ask-key` asks for the key without echo, so it stays out of the shell history and the environment.

**Pasting into a terminal:** some terminals send control characters with pasted text (bracketed paste); a variable can end up as `http://127.0.0.1:8080/api~`. The connector refuses such an address and names it; type the line again or paste one line at a time. HTTP 404 or 405 errors name the address that was used.

**Context length:** Ollama uses a small context window unless told otherwise. Set it per model to at least 32768, in Open WebUI under the model's advanced parameters (`num_ctx`), or for the whole Ollama server with its environment setting for the context length. The context check shows whether it worked. A larger window costs memory; not every model fits with every window.

**Time:** local models can compute for many minutes before they answer. The timeout for OpenAI-compatible servers is 1800 seconds per request (`MCS4_AI_TIMEOUT`).

**Reasoning models** (DeepSeek-R1, Qwen3, gpt-oss and others) may put their thinking into the answer as `<think>…</think>`. It is removed before the answer is read, and the last code blocks of an answer count, so a draft is not taken for the design.

## Results

`bench-results/<time>/` (in `.gitignore`): `SCORE.md` with an overview and the details (own checks, acceptance, rounds, tokens, seconds, origin of the ROM), `score.json` for further processing, and one design folder per model and task with the raw answers and `PROVENANCE.md`, which records the SHA-256 of the system prompt and the model as the server reported it. The score files are written after every task, so an interrupted run keeps what it measured.

Costs arise only with paid APIs; with a local model the benchmark costs time and electricity.
