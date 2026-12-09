"""
ai/providers.py — ONE entry point to every model provider: `ask_model()`.

Swapping providers is a config change (`AI_PROVIDER`), never a code change:
every provider's reply is normalised to the same `Reply`, and the rest of the
package never sees a provider's own JSON.

    gemini       Google's generateContent API (function calling)
    anthropic    Anthropic's Messages API (tool use)
    openrouter   OpenAI-compatible chat completions (tool calls)
    fake         deterministic, no network: the test suite and the offline eval

Plain HTTP through the standard library (`urllib`), like `gst_lookup.py`, so
the assistant adds NO dependency to requirements.txt.

The message list this module takes, provider-neutral:

    {"role": "user",      "text": "..."}
    {"role": "assistant", "text": "..."}
    {"role": "assistant", "tool_call": {"id", "name", "args", "raw"}}
    {"role": "tool",      "id": ..., "name": ..., "result": {...}}

`raw` is the provider's own assistant turn, replayed byte for byte on the next
request. Gemini needs that: its newer models attach a `thoughtSignature` to a
function call and refuse the follow-up request if it is not sent back.

⚠ **Every outbound call goes through `_open()`.** The tests replace it with a
  refusal, so no test can reach a real provider. No retry beyond one, and NO
  key rotation: a 429 is reported as "busy", never worked around.
"""

import json
import time
import urllib.error
import urllib.request
from collections import namedtuple

import ai.config as C

TIMEOUT_S = 30
RETRY_PAUSE_S = 2.0
MAX_OUTPUT_TOKENS = 800

Reply = namedtuple("Reply", "kind text tool_call tokens_in tokens_out model")


class ProviderError(Exception):
    """`kind` is busy | auth | failed. The message never carries a key."""

    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind


# Set by tests (and nothing else) to script the fake provider:
# a callable (system, messages, tools, model) -> Reply.
FAKE_SCRIPT = None


# =============================================================================
# HTTP
# =============================================================================

def _open(req, timeout):
    """The ONE outbound call. Replaced by the test suite."""
    return urllib.request.urlopen(req, timeout=timeout)


def _post(url: str, headers: dict, body: dict) -> dict:
    data = json.dumps(body).encode("utf8")
    last = None
    for attempt in (1, 2):
        req = urllib.request.Request(url, data=data, method="POST",
                                     headers={"Content-Type": "application/json", **headers})
        try:
            with _open(req, TIMEOUT_S) as resp:
                return json.loads(resp.read().decode("utf8"))
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf8", "replace")[:300]
            except Exception:
                pass
            if e.code == 429:
                raise ProviderError("busy", "The model provider is busy (rate limit). "
                                            "Try again in a minute.")
            if e.code in (401, 403):
                raise ProviderError("auth", f"The provider refused the API key (HTTP {e.code}).")
            if e.code >= 500 and attempt == 1:
                last = e
                time.sleep(RETRY_PAUSE_S)
                continue
            raise ProviderError("failed", f"HTTP {e.code}: {detail}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if attempt == 1:
                last = e
                time.sleep(RETRY_PAUSE_S)
                continue
            raise ProviderError("failed", f"Could not reach the provider: {type(e).__name__}")
    raise ProviderError("failed", f"Could not reach the provider: {type(last).__name__}")


# =============================================================================
# GEMINI
# =============================================================================

def _gemini_schema(params: dict):
    """Gemini refuses an OBJECT with no properties, so a no-argument tool sends none."""
    return params if (params or {}).get("properties") else None


def _gemini_body(system, messages, tools):
    contents = []
    for m in messages:
        if m["role"] == "user":
            contents.append({"role": "user", "parts": [{"text": m["text"]}]})
        elif m["role"] == "assistant" and "tool_call" in m:
            contents.append(m["tool_call"]["raw"])
        elif m["role"] == "assistant":
            contents.append({"role": "model", "parts": [{"text": m["text"]}]})
        elif m["role"] == "tool":
            contents.append({"role": "user", "parts": [{"functionResponse": {
                "name": m["name"], "response": {"result": m["result"]}}}]})
    body = {"systemInstruction": {"parts": [{"text": system}]},
            "contents": contents,
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": MAX_OUTPUT_TOKENS}}
    if tools:
        decls = []
        for t in tools:
            d = {"name": t["name"], "description": t["description"]}
            schema = _gemini_schema(t.get("parameters"))
            if schema:
                d["parameters"] = schema
            decls.append(d)
        body["tools"] = [{"functionDeclarations": decls}]
    return body


def _gemini(system, messages, tools, model) -> Reply:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    out = _post(url, {"x-goog-api-key": C.api_key()}, _gemini_body(system, messages, tools))
    usage = out.get("usageMetadata") or {}
    t_in = int(usage.get("promptTokenCount") or 0)
    t_out = int(usage.get("candidatesTokenCount") or 0) + int(usage.get("thoughtsTokenCount") or 0)
    cands = out.get("candidates") or []
    if not cands:
        reason = (out.get("promptFeedback") or {}).get("blockReason") or "no answer"
        raise ProviderError("failed", f"The model returned nothing ({reason}).")
    content = cands[0].get("content") or {"role": "model", "parts": []}
    parts = content.get("parts") or []
    for p in parts:
        if "functionCall" in p:
            fc = p["functionCall"]
            return Reply("tool", "", {"id": fc.get("id") or fc.get("name"), "name": fc.get("name"),
                                      "args": fc.get("args") or {},
                                      "raw": {"role": "model", "parts": parts}},
                         t_in, t_out, model)
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    return Reply("text", text.strip(), None, t_in, t_out, model)


# =============================================================================
# ANTHROPIC
# =============================================================================

def _anthropic_body(system, messages, tools, model):
    msgs = []
    for m in messages:
        if m["role"] == "user":
            msgs.append({"role": "user", "content": m["text"]})
        elif m["role"] == "assistant" and "tool_call" in m:
            msgs.append(m["tool_call"]["raw"])
        elif m["role"] == "assistant":
            msgs.append({"role": "assistant", "content": m["text"]})
        elif m["role"] == "tool":
            msgs.append({"role": "user", "content": [{
                "type": "tool_result", "tool_use_id": m["id"],
                "content": json.dumps(m["result"], ensure_ascii=False, default=str)}]})
    # No "temperature": current Claude models refuse it with HTTP 400
    # ("`temperature` is deprecated for this model"), seen on prod 9 Dec 2026.
    body = {"model": model, "max_tokens": MAX_OUTPUT_TOKENS,
            "system": system, "messages": msgs}
    if tools:
        body["tools"] = [{"name": t["name"], "description": t["description"],
                          "input_schema": t.get("parameters") or {"type": "object", "properties": {}}}
                         for t in tools]
    return body


def _anthropic(system, messages, tools, model) -> Reply:
    out = _post("https://api.anthropic.com/v1/messages",
                {"x-api-key": C.api_key(), "anthropic-version": "2023-06-01"},
                _anthropic_body(system, messages, tools, model))
    usage = out.get("usage") or {}
    t_in = int(usage.get("input_tokens") or 0)
    t_out = int(usage.get("output_tokens") or 0)
    blocks = out.get("content") or []
    for b in blocks:
        if b.get("type") == "tool_use":
            return Reply("tool", "", {"id": b.get("id"), "name": b.get("name"),
                                      "args": b.get("input") or {},
                                      "raw": {"role": "assistant", "content": blocks}},
                         t_in, t_out, model)
    text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
    return Reply("text", text.strip(), None, t_in, t_out, model)


# =============================================================================
# OPENROUTER (OpenAI-compatible)
# =============================================================================

def _openai_body(system, messages, tools, model):
    msgs = [{"role": "system", "content": system}]
    for m in messages:
        if m["role"] == "user":
            msgs.append({"role": "user", "content": m["text"]})
        elif m["role"] == "assistant" and "tool_call" in m:
            msgs.append(m["tool_call"]["raw"])
        elif m["role"] == "assistant":
            msgs.append({"role": "assistant", "content": m["text"]})
        elif m["role"] == "tool":
            msgs.append({"role": "tool", "tool_call_id": m["id"],
                         "content": json.dumps(m["result"], ensure_ascii=False, default=str)})
    body = {"model": model, "messages": msgs, "temperature": 0.1,
            "max_tokens": MAX_OUTPUT_TOKENS}
    if tools:
        body["tools"] = [{"type": "function", "function": {
            "name": t["name"], "description": t["description"],
            "parameters": t.get("parameters") or {"type": "object", "properties": {}}}}
            for t in tools]
    return body


def _openrouter(system, messages, tools, model) -> Reply:
    out = _post("https://openrouter.ai/api/v1/chat/completions",
                {"Authorization": f"Bearer {C.api_key()}"},
                _openai_body(system, messages, tools, model))
    usage = out.get("usage") or {}
    t_in = int(usage.get("prompt_tokens") or 0)
    t_out = int(usage.get("completion_tokens") or 0)
    choices = out.get("choices") or []
    if not choices:
        raise ProviderError("failed", "The model returned nothing.")
    msg = choices[0].get("message") or {}
    calls = msg.get("tool_calls") or []
    if calls:
        fn = calls[0].get("function") or {}
        try:
            args = json.loads(fn.get("arguments") or "{}")
        except ValueError:
            args = {}
        raw = {"role": "assistant", "content": msg.get("content") or "", "tool_calls": calls[:1]}
        return Reply("tool", "", {"id": calls[0].get("id"), "name": fn.get("name"),
                                  "args": args if isinstance(args, dict) else {}, "raw": raw},
                     t_in, t_out, model)
    return Reply("text", (msg.get("content") or "").strip(), None, t_in, t_out, model)


# =============================================================================
# FAKE — deterministic, offline
# =============================================================================

def _words(s: str) -> set:
    return {w for w in "".join(ch.lower() if ch.isalnum() else " " for ch in s).split() if len(w) > 2}


def _fake(system, messages, tools, model) -> Reply:
    """
    Without a script: on a fresh question, call the tool whose name and
    description share the most words with the question; once a tool has
    answered, reply with that tool's own `headline`, so the answer is always
    grounded. Good enough to measure routing and tool choice offline.
    """
    if FAKE_SCRIPT is not None:
        return FAKE_SCRIPT(system, messages, tools, model)
    last_user = max(i for i, m in enumerate(messages) if m["role"] == "user")
    after = messages[last_user + 1:]
    tool_msgs = [m for m in after if m["role"] == "tool"]
    if tools and not tool_msgs:
        q = _words(messages[last_user]["text"])
        best = max(tools, key=lambda t: (len(q & _words(t["name"] + " " + t["description"])),
                                         -tools.index(t)))
        return Reply("tool", "", {"id": "fake-1", "name": best["name"], "args": {},
                                  "raw": {"role": "assistant", "content": ""}},
                     len(system) // 4, 10, model)
    headline = ""
    if tool_msgs:
        headline = str((tool_msgs[-1]["result"] or {}).get("headline") or "")
    return Reply("text", ("Here is what I found. " + headline).strip(), None,
                 len(system) // 4, 30, model)


_BACKENDS = {"gemini": _gemini, "anthropic": _anthropic, "openrouter": _openrouter,
             "fake": _fake}


def ask_model(system: str, messages: list, tools: list = None, model: str = "") -> Reply:
    """One model turn. Raises ProviderError; never returns a provider's own JSON."""
    name = C.provider()
    if name not in _BACKENDS:
        raise ProviderError("failed", "AI_PROVIDER is not set to a known provider.")
    return _BACKENDS[name](system, messages, tools or [], model or C.model_small())
