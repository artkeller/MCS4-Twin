# MCS4-Twin - provider-neutral AI connector (Anthropic API, OpenAI-compatible servers, replay for tests)
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# One interface, several back ends:
#   anthropic   Claude through the Anthropic Messages API (https://api.anthropic.com), streamed
#   openai      any server with the OpenAI chat-completions interface: Ollama, LocalAI, vLLM,
#               llama.cpp server and others, local or remote (base URL required)
#   replay      answers read from files, in order; for tests and for reproducing a session
#
# Settings come from the environment or from a JSON file outside the repository, never from the code
# (they are instance data). Keys are never written to logs or transcripts.
#   MCS4_AI_PROVIDER    anthropic | openai | replay
#   MCS4_AI_MODEL       e.g. claude-sonnet-5-5, or the model name of the local server
#   MCS4_AI_BASE_URL    openai: e.g. http://127.0.0.1:11434/v1 (Ollama), or http://127.0.0.1:<port>/api
#                       (Open WebUI in front of Ollama, with an Open WebUI API key); anthropic: optional
#   MCS4_AI_API_KEY     key for the provider; for anthropic also ANTHROPIC_API_KEY
#   MCS4_AI_REPLAY      replay: folder with the answer files 01.md, 02.md, ...
#   MCS4_AI_TIMEOUT     seconds without data before a request is given up (default 300; openai 1800, since
#                       a local model may compute a long answer for many minutes before sending it)
#   MCS4_AI_MAX_TOKENS  output limit per request (default 32000)
#   MCS4_AI_CONTINUE    how often a cut-off answer is continued (default 3)
#   MCS4_AI_BUDGET      most output tokens (thinking included) of one session; no new request after
#                       that (unset = no limit). Output tokens are the expensive ones.
#   MCS4_AI_EFFORT      anthropic: low | medium | high | xhigh | max (output_config.effort); unset = model default
#   MCS4_AI_THINKING    anthropic: adaptive | between_tools | disabled (thinking.type); unset = model default
#
# Thinking: current Claude models think before they answer, and the thinking counts against the output
# limit although its text is not returned. Claude Sonnet 5.5 thinks adaptively at effort "high" by
# default; a hard request can use the whole limit on thinking and return no text at all. Remedies, from
# the Claude API documentation: a larger limit (Sonnet 5.5 allows 128000), a lower effort, or
# MCS4_AI_THINKING=between_tools, which skips the thinking before the answer (accepted up to effort high).
#
# Long answers: a firmware source is long. If the model stops at the output limit, the connector does
# not throw the text away; it asks the model to continue exactly where it stopped and joins the parts.
# Every request is counted (input, output, cache tokens) in provider.usage, so the caller can show
# what a session cost. The system prompt is marked for prompt caching, so repeated rounds read it
# from the cache instead of paying for it again in full.
#
# Each API call starts empty: a model knows nothing of earlier chats, so everything it needs to know
# travels in the system prompt (see prompts/ and py/mcs4_design.py).
# Standard library only; HTTPS_PROXY and the like are honoured by urllib.
import json
import os
import re
import time
import urllib.error
import urllib.request

ANTHROPIC_URL = "https://api.anthropic.com"
ANTHROPIC_VERSION = "2023-06-01"
MAX_TOKENS = 32000
CONTINUATIONS = 3
EFFORTS = ("low", "medium", "high", "xhigh", "max")
THINKING = ("adaptive", "between_tools", "disabled")
CONTINUE_TEXT = ("Your answer was cut off at the output limit. Continue exactly where it stopped, with the next "
                 "character. Do not repeat anything, do not comment, do not start the answer again.")


class AIError(Exception):
    pass


_THINK = re.compile(r"<think>.*?</think>\s*|^\s*<think>.*\Z", re.S)


def strip_thinking(text):
    """Removes <think>...</think> blocks that reasoning models (DeepSeek-R1, Qwen3 and others) put into
    the answer text on some servers; drafts in them must not be taken for the answer. An unclosed
    <think> at the start means the answer never came."""
    return _THINK.sub("", text or "")


class Provider:
    name = "base"

    def __init__(self, model, timeout=300, max_tokens=MAX_TOKENS, continuations=CONTINUATIONS, budget=None):
        self.model = model
        self.budget = budget     # most output tokens of the session, None = no limit
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.continuations = continuations
        self.usage = []          # one dict per request: input, output, cache_read, cache_write, stop

    def describe(self):
        return "%s/%s" % (self.name, self.model)

    def totals(self):
        t = {"requests": len(self.usage)}
        for u in self.usage:
            for k in ("input", "output", "cache_read", "cache_write"):
                t[k] = t.get(k, 0) + (u.get(k) or 0)
        return t

    def complete(self, system, messages):
        """system: text; messages: [{"role": "user"|"assistant", "content": text}]. Returns the answer text.
        A cut-off answer is continued up to self.continuations times and returned joined."""
        self._check_budget()
        text, stop = self._once(system, messages)
        parts = [text]
        n = 0
        while stop == "max_tokens" and text and n < self.continuations:
            n += 1
            joined = "".join(parts)
            self._check_budget()
            more, stop = self._once(system, messages + [{"role": "assistant", "content": joined},
                                                        {"role": "user", "content": CONTINUE_TEXT}])
            text = more
            parts.append(more)
        joined = "".join(parts)
        if not joined.strip():
            if stop == "max_tokens":
                raise AIError("%s: the output limit of %d tokens was used up by the model's thinking before any "
                              "text came. Raise MCS4_AI_MAX_TOKENS (Claude Sonnet 5.5 allows up to 128000), "
                              "lower MCS4_AI_EFFORT (e.g. medium), or set MCS4_AI_THINKING=between_tools."
                              % (self.name, self.max_tokens))
            raise AIError("%s: empty answer (stop reason %s)" % (self.name, stop))
        if stop == "max_tokens":
            self.usage[-1]["note"] = "still cut off after %d continuations" % n
        return joined

    def _check_budget(self):
        if self.budget is not None:
            spent = self.totals().get("output", 0)
            if spent >= self.budget:
                raise AIError("budget reached: %d of %d output tokens spent, no further request sent "
                              "(MCS4_AI_BUDGET, --budget)" % (spent, self.budget))

    def _once(self, system, messages):
        """One request. Returns (text, stop) and appends to self.usage."""
        raise NotImplementedError

    def _open(self, url, body, headers):
        """POST with retries on 429/5xx and connection errors; returns the open response."""
        data = json.dumps(body).encode("utf-8")
        last = None
        for attempt in range(3):
            req = urllib.request.Request(url, data=data, method="POST",
                                         headers=dict(headers, **{"content-type": "application/json"}))
            try:
                return urllib.request.urlopen(req, timeout=self.timeout)
            except urllib.error.HTTPError as e:
                detail = e.read().decode("utf-8", "replace")[:500]
                hint = (" - check MCS4_AI_BASE_URL and the model name" if e.code in (404, 405) else
                        " - check the API key" if e.code in (401, 403) else "")
                last = AIError("%s: HTTP %d at %s %s%s" % (self.name, e.code, url, detail, hint))
                if e.code not in (429, 500, 502, 503, 529):
                    raise last
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                last = AIError("%s: no connection to %s (%s)" % (self.name, url.split("/v1")[0], e))
            time.sleep(2 * (attempt + 1))
        raise last

    def _post(self, url, body, headers):
        with self._open(url, body, headers) as r:
            return json.loads(r.read().decode("utf-8"))


class AnthropicProvider(Provider):
    name = "anthropic"

    def __init__(self, model, key, base_url=None, effort=None, thinking=None, **kw):
        super().__init__(model, **kw)
        if not key:
            raise AIError("anthropic: no API key (MCS4_AI_API_KEY or ANTHROPIC_API_KEY)")
        if effort and effort not in EFFORTS:
            raise AIError("anthropic: effort %r unknown, use one of %s" % (effort, ", ".join(EFFORTS)))
        if thinking and thinking not in THINKING:
            raise AIError("anthropic: thinking %r unknown, use one of %s" % (thinking, ", ".join(THINKING)))
        self.key = key
        self.base = (base_url or ANTHROPIC_URL).rstrip("/")
        self.effort = effort
        self.thinking = thinking

    def describe(self):
        extra = [x for x in (self.effort and "effort " + self.effort, self.thinking and "thinking " + self.thinking) if x]
        return "%s/%s%s" % (self.name, self.model, " (%s)" % ", ".join(extra) if extra else "")

    def _once(self, system, messages):
        body = {"model": self.model, "max_tokens": self.max_tokens, "stream": True,
                "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                "messages": messages}
        if self.effort:
            body["output_config"] = {"effort": self.effort}
        if self.thinking:
            body["thinking"] = {"type": self.thinking}
        headers = {"x-api-key": self.key, "anthropic-version": ANTHROPIC_VERSION, "accept": "text/event-stream"}
        u = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "stop": None, "model": None}
        text = []
        with self._open(self.base + "/v1/messages", body, headers) as r:
            if "text/event-stream" not in (r.headers.get("content-type") or ""):
                # a server that ignores streaming answers with one JSON document
                out = json.loads(r.read().decode("utf-8"))
                self._usage(u, out.get("usage") or {})
                u["model"] = out.get("model")
                u["stop"] = out.get("stop_reason")
                text = [b.get("text", "") for b in out.get("content", []) if b.get("type") == "text"]
            else:
                for ev in _sse(r):
                    t = ev.get("type")
                    if t == "message_start":
                        self._usage(u, (ev.get("message") or {}).get("usage") or {})
                        u["model"] = (ev.get("message") or {}).get("model")
                    elif t == "content_block_delta" and (ev.get("delta") or {}).get("type") == "text_delta":
                        text.append(ev["delta"].get("text", ""))
                    elif t == "message_delta":
                        u["stop"] = (ev.get("delta") or {}).get("stop_reason") or u["stop"]
                        self._usage(u, ev.get("usage") or {})
                    elif t == "error":
                        self.usage.append(u)
                        err = ev.get("error") or {}
                        raise AIError("anthropic: %s %s" % (err.get("type"), err.get("message")))
        self.usage.append(u)
        return "".join(text), u["stop"]

    @staticmethod
    def _usage(u, src):
        for k, v in (("input_tokens", "input"), ("output_tokens", "output"),
                     ("cache_read_input_tokens", "cache_read"), ("cache_creation_input_tokens", "cache_write")):
            if src.get(k) is not None:
                u[v] = src[k]


def _sse(resp):
    """Server-sent events of an open response, as dicts (data lines parsed as JSON)."""
    data = []
    for raw in resp:
        line = raw.decode("utf-8", "replace").rstrip("\r\n")
        if not line:
            if data:
                payload = "\n".join(data)
                data = []
                if payload.strip() and payload.strip() != "[DONE]":
                    try:
                        yield json.loads(payload)
                    except ValueError:
                        pass
            continue
        if line.startswith("data:"):
            data.append(line[5:].lstrip())
    if data:
        try:
            yield json.loads("\n".join(data))
        except ValueError:
            pass


class OpenAICompatibleProvider(Provider):
    name = "openai"

    def __init__(self, model, base_url, key=None, **kw):
        super().__init__(model, **kw)
        if not base_url:
            raise AIError("openai: base URL missing (MCS4_AI_BASE_URL, e.g. http://127.0.0.1:11434/v1)")
        self.base = base_url.rstrip("/")
        self.key = key

    def _once(self, system, messages):
        body = {"model": self.model, "max_tokens": self.max_tokens,
                "messages": [{"role": "system", "content": system}] + messages}
        headers = {"authorization": "Bearer " + self.key} if self.key else {}
        out = self._post(self.base + "/chat/completions", body, headers)
        try:
            choice = out["choices"][0]
            text = strip_thinking(choice["message"]["content"] or "")
        except (KeyError, IndexError, TypeError):
            raise AIError("openai: unexpected answer %s" % json.dumps(out)[:300])
        us = out.get("usage") or {}
        stop = "max_tokens" if choice.get("finish_reason") == "length" else choice.get("finish_reason")
        self.usage.append({"input": us.get("prompt_tokens", 0) or 0, "output": us.get("completion_tokens", 0) or 0,
                           "cache_read": 0, "cache_write": 0, "stop": stop, "model": out.get("model")})
        return text, stop


class ReplayProvider(Provider):
    name = "replay"

    def __init__(self, folder, **kw):
        super().__init__("files", **kw)
        self.files = sorted(os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".md"))
        self.n = 0

    def _once(self, system, messages):
        if self.n >= len(self.files):
            raise AIError("replay: no answer %d in %s" % (self.n + 1, os.path.dirname(self.files[0]) if self.files else "?"))
        with open(self.files[self.n], encoding="utf-8") as f:
            self.n += 1
            text = f.read()
        # a file ending in the marker <<CUT>> plays an answer cut off at the output limit
        stop = "end_turn"
        if text.rstrip().endswith("<<CUT>>"):
            text, stop = text.rstrip()[:-len("<<CUT>>")], "max_tokens"
        self.usage.append({"input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "stop": stop, "model": "replay"})
        return text, stop


_URL = re.compile(r"https?://[A-Za-z0-9.\-\[\]:]+(/[A-Za-z0-9._\-/]*)?")


def check_base_url(url):
    """A base URL is refused if it is not a plain http(s) address, e.g. after a terminal pasted control
    characters or a stray ~ into the shell variable."""
    if url and not _URL.fullmatch(url):
        raise AIError("MCS4_AI_BASE_URL looks damaged: %r. Expected e.g. http://127.0.0.1:8080/api - "
                      "a terminal paste can add control characters or a trailing ~; type the line again."
                      % url)
    return url


def from_settings(settings=None, env=None):
    """Creates the provider from a dict (e.g. a JSON file) and the environment; the dict wins."""
    env = os.environ if env is None else env
    s = dict(settings or {})
    get = lambda key, var, default=None: s.get(key) or env.get(var) or default   # noqa: E731
    kind = get("provider", "MCS4_AI_PROVIDER")
    # local models are slow: a long answer can take many minutes, so they get a longer default timeout
    kw = {"timeout": int(get("timeout", "MCS4_AI_TIMEOUT", 1800 if kind == "openai" else 300)),
          "max_tokens": int(get("max_tokens", "MCS4_AI_MAX_TOKENS", MAX_TOKENS)),
          "continuations": int(get("continuations", "MCS4_AI_CONTINUE", CONTINUATIONS)),
          "budget": int(get("budget", "MCS4_AI_BUDGET")) if get("budget", "MCS4_AI_BUDGET") else None}
    check_base_url(get("base_url", "MCS4_AI_BASE_URL"))
    if kind == "anthropic":
        return AnthropicProvider(get("model", "MCS4_AI_MODEL", "claude-sonnet-5-5"),
                                 get("api_key", "MCS4_AI_API_KEY") or env.get("ANTHROPIC_API_KEY"),
                                 get("base_url", "MCS4_AI_BASE_URL"),
                                 effort=get("effort", "MCS4_AI_EFFORT"), thinking=get("thinking", "MCS4_AI_THINKING"), **kw)
    if kind == "openai":
        return OpenAICompatibleProvider(get("model", "MCS4_AI_MODEL"), get("base_url", "MCS4_AI_BASE_URL"),
                                        get("api_key", "MCS4_AI_API_KEY"), **kw)
    if kind == "replay":
        folder = get("replay", "MCS4_AI_REPLAY")
        if not folder or not os.path.isdir(folder):
            raise AIError("replay: folder with answer files missing (MCS4_AI_REPLAY)")
        return ReplayProvider(folder, **kw)
    raise AIError("no AI provider configured: set MCS4_AI_PROVIDER to anthropic, openai or replay")
