"""
ai/agent.py — one question in, one answer out, and one row in `ai_calls`.

    caps and guards ─► route ─► at most MAX_TOOL_CALLS tool calls ─► answer
                    ─► grounding check ─► (one rewrite) ─► (table fallback) ─► log

`answer()` never raises to the page: a provider failure becomes a polite
message and an `error` on the log row.
"""

import datetime
import os
import time
import uuid

import ai.ai_tools as T
import ai.config as C
import ai.drafts as D
import ai.ground as G
import ai.pricing as PR
import ai.providers as PV
import ai.router as R
from store import STORE

LOG = "ai_calls"
MAX_TOOL_CALLS = 3
HISTORY_TURNS = 2
FALLBACK_ROWS = 20
CONTEXT_DIR = os.path.join(os.path.dirname(__file__), "context")

BASE_RULES = """You are the assistant inside a business management app for a project contractor in India.
You answer questions about the company's own data, using ONLY the tools you are given.

Rules:
1. Call a tool before you state any figure. Never answer a figure from memory.
2. Never calculate, add up, convert or round figures. Quote every amount and quantity
   EXACTLY as the tool wrote it (for example "Rs 21,69,996"). Do not convert to lakh or crore.
   If a total is needed and the tool did not give it, say the tool did not give a total.
3. Mention the document numbers (BOQ, RA bill, PO, challan) the figures come from.
4. Keep it short: 1 to 4 sentences, or at most 8 short bullet points.
5. If a tool returns an "error" with a list of names, ask the user which one they mean.
6. If the tools cannot answer the question, say so plainly. Do not guess.
7. Reply in the user's own style: English, or Hinglish if they wrote Hinglish.
"""


# =============================================================================
# THE LOG AND THE CAPS
# =============================================================================

def log() -> dict:
    return STORE.setdefault(LOG, {})


def _now() -> datetime.datetime:
    return datetime.datetime.now()


def usage_today() -> int:
    day = _now().strftime("%Y-%m-%d")
    return sum(1 for r in log().values()
               if str(r.get("at", "")).startswith(day) and r.get("model_calls", 0) > 0)


def spend_this_month() -> float:
    month = _now().strftime("%Y-%m")
    return round(sum(float(r.get("est_cost_usd") or 0.0) for r in log().values()
                     if str(r.get("at", "")).startswith(month)), 6)


def cap_refusal() -> str:
    if usage_today() >= C.daily_call_cap():
        return "The assistant has reached today's question limit. It will be back tomorrow."
    cap = C.monthly_usd_cap()
    if cap and spend_this_month() >= cap:
        return "The assistant has reached this month's usage limit."
    return ""


def spend_this_month_inr() -> float:
    return round(spend_this_month() * C.usd_inr(), 2)


def over_warning() -> bool:
    """Past the monthly WARNING figure (₹, default 500). Warns; never blocks."""
    return spend_this_month_inr() >= C.monthly_inr_warn()


# =============================================================================
# ROUTING
# =============================================================================

def pick_domain(question: str, prev_domain: str = "") -> str:
    """
    Keywords; a tie that includes the last area stays in the last area;
    otherwise "" and the caller asks a model.

    ⚠ A question with NO keyword is never assumed to be a follow-up: "hello"
      after a question about dues must not be answered with the dues. The
      model decides, told what the last area was (`R.classify_prompt(prev)`).
    """
    s = R.scores(question)
    best = max(s.values())
    top = [d for d, v in s.items() if v == best and v > 0]
    if len(top) == 1:
        return top[0]
    if prev_domain and prev_domain in top:
        return prev_domain
    return ""


def context_of(domain: str) -> str:
    with open(os.path.join(CONTEXT_DIR, f"{domain}.md"), encoding="utf8") as fh:
        return fh.read()


def system_prompt(domain: str, user: dict) -> str:
    today = _now().strftime("%Y-%m-%d (%A)")
    who = user.get("display_name") or user.get("username") or "a user"
    return (f"{BASE_RULES}\nToday is {today}. You are talking to {who}.\n\n"
            f"--- AREA BRIEFING ---\n{context_of(domain)}")


# =============================================================================
# ONE QUESTION
# =============================================================================

class _Meter:
    def __init__(self):
        self.t_in = self.t_out = self.calls = 0
        self.cost = 0.0
        self.priced = True
        self.models = []

    def add(self, reply):
        self.t_in += reply.tokens_in
        self.t_out += reply.tokens_out
        self.calls += 1
        c, ok = PR.cost(reply.model, reply.tokens_in, reply.tokens_out)
        self.cost += c
        self.priced = self.priced and ok
        if reply.model not in self.models:
            self.models.append(reply.model)


def _history_messages(history: list) -> list:
    msgs = []
    for h in (history or [])[-HISTORY_TURNS:]:
        if h.get("question") and h.get("answer"):
            msgs.append({"role": "user", "text": h["question"]})
            msgs.append({"role": "assistant", "text": h["answer"]})
    return msgs


def _fallback_rows(results: list) -> list:
    """The rows of the last tool result that had any, flattened for a table."""
    for res in reversed(results):
        rows = (res or {}).get("rows")
        if rows:
            flat = []
            for r in rows[:FALLBACK_ROWS]:
                flat.append({k: (", ".join(f"{a}: {b}" for a, b in v.items()) if isinstance(v, dict)
                                 else ", ".join(map(str, v)) if isinstance(v, list) else v)
                             for k, v in r.items()})
            return flat
    return []


def answer(question: str, user: dict, perms: set, history: list = None,
           demo_data_on: bool = False) -> dict:
    """
    The whole turn. Returns the log row it wrote:
    {id, question, answer, fallback_rows, domain, grounded, error, kind, ...}.
    """
    started = time.monotonic()
    question = (question or "").strip()[:500]
    meter = _Meter()
    rec = {"id": str(uuid.uuid4()), "at": _now().strftime("%Y-%m-%d %H:%M:%S"),
           "user_id": user.get("id"), "user_name": user.get("display_name") or user.get("username"),
           "provider": C.provider(), "question": question, "answer": "", "fallback_rows": [],
           "domain": "", "tools_called": [], "grounded": None, "kind": "answer", "error": ""}

    def finish(kind="answer", text="", error=""):
        rec.update({"kind": kind, "answer": text or rec["answer"], "error": error,
                    "model": ", ".join(meter.models), "model_calls": meter.calls,
                    "tokens_in": meter.t_in, "tokens_out": meter.t_out,
                    "est_cost_usd": round(meter.cost, 6), "priced": meter.priced,
                    "latency_ms": int((time.monotonic() - started) * 1000)})
        log()[rec["id"]] = rec
        return rec

    if not question:
        return finish("refused", "Type a question first.")
    refusal = C.free_tier_refusal(demo_data_on) or "; ".join(C.problems()) or cap_refusal()
    if refusal:
        return finish("refused", refusal)

    prev = next((h.get("domain") for h in reversed(history or []) if h.get("domain")), "")
    domain = pick_domain(question, prev)
    try:
        if not domain:
            reply = PV.ask_model(R.classify_prompt(prev), [{"role": "user", "text": question}],
                                 None, C.model_small())
            meter.add(reply)
            domain = R.parse_classification(reply.text)
        if not domain:
            return finish("help", R.help_text())
        rec["domain"] = domain

        tools = T.for_domain(domain, perms)
        if not tools:
            return finish("refused", "Your role may not see information in this area.")
        system = system_prompt(domain, user)
        msgs = _history_messages(history) + [{"role": "user", "text": question}]
        results = []
        text = ""
        for step in range(MAX_TOOL_CALLS + 1):
            offer = T.schema(tools) if step < MAX_TOOL_CALLS else None
            reply = PV.ask_model(system, msgs, offer, C.model_small())
            meter.add(reply)
            if reply.kind != "tool" or offer is None:
                text = reply.text
                break
            call = reply.tool_call
            result = T.run(domain, call["name"], call.get("args") or {}, perms)
            results.append(result)
            rec["tools_called"].append(call["name"])
            msgs.append({"role": "assistant", "tool_call": call})
            msgs.append({"role": "tool", "id": call.get("id"), "name": call["name"],
                         "result": result})

        allowed = G.allowed_from(results, question, _now().strftime("%Y-%m-%d"))
        bad = G.ungrounded(text, allowed)
        if bad:
            msgs.append({"role": "assistant", "text": text})
            msgs.append({"role": "user", "text": (
                "Your answer contains figures that are not in the tool results: "
                + ", ".join(bad) + ". Rewrite it using only figures exactly as the tools "
                "wrote them. Do not calculate or convert anything.")})
            reply = PV.ask_model(system, msgs, None, C.model_strong())
            meter.add(reply)
            text = reply.text
            bad = G.ungrounded(text, allowed)
        if bad:
            rec["grounded"] = False
            rec["fallback_rows"] = _fallback_rows(results)
            heads = [r.get("headline") for r in results if (r or {}).get("headline")]
            text = ("Summary unavailable: the written answer could not be checked against "
                    "the data, so here are the figures as the app holds them."
                    + (" " + heads[-1] if heads else ""))
        else:
            rec["grounded"] = True
        return finish("answer", text or "I could not find an answer to that.")
    except PV.ProviderError as e:
        msg = str(e) if e.kind == "busy" else "The assistant could not reach the model right now."
        return finish("error", msg, f"{e.kind}: {e}")



# =============================================================================
# MAKING A DOCUMENT (9 December 2026, CLIENT_CHANGES.md §0 ninety-sixth block)
# =============================================================================

def _draft_system(kind: str, user: dict) -> str:
    today = _now().strftime("%Y-%m-%d (%A)")
    who = user.get("display_name") or user.get("username") or "the Director"
    return (f"{D.DRAFT_RULES}\nToday is {today}. You are working for {who}.\n\n"
            f"--- HOW SF MAKES THIS DOCUMENT ---\n{D.doc_brief(kind)}")


def draft(text: str, kind: str, user: dict, perms: set, rec: dict, meter) -> tuple:
    """
    `(draft dict or None, message)`. Lookups, then ONE submit; a draft that
    fails `validate()` goes back once to the strong model with the problems.
    """
    k = D.KINDS[kind]
    if k["perm"] not in perms:
        return None, f"Your role may not create a {k['label'].lower()}."
    tools = D.lookup_schema(k["lookups"]) + [D.submit_schema(kind)]
    system = _draft_system(kind, user)
    msgs = [{"role": "user", "text": text}]
    model = C.model_small()
    retried = False
    for _step in range(D.MAX_STEPS + 2):
        reply = PV.ask_model(system, msgs, tools, model)
        meter.add(reply)
        if reply.kind != "tool":
            msgs.append({"role": "assistant", "text": reply.text or "(no tool call)"})
            msgs.append({"role": "user", "text": f"Call submit_{kind} now with the draft."})
            continue
        call = reply.tool_call
        msgs.append({"role": "assistant", "tool_call": call})
        rec["tools_called"].append(call["name"])
        if call["name"] == f"submit_{kind}":
            d = D.parse_args(call.get("args"))
            problems = D.validate(kind, d)
            if not problems:
                return d, ""
            if retried:
                return None, ("I could not make a clean draft: " + "; ".join(problems)
                              + ". Say it again with the BOQ or party name.")
            retried = True
            model = C.model_strong()
            msgs.append({"role": "tool", "id": call.get("id"), "name": call["name"],
                         "result": {"ok": False, "problems": problems,
                                    "fix": "Use the lookups again and submit a corrected draft."}})
            continue
        result = D.run_lookup(call["name"], call.get("args") or {})
        msgs.append({"role": "tool", "id": call.get("id"), "name": call["name"], "result": result})
    return None, "I could not finish that draft. Try saying it with fewer items at a time."


def handle(text: str, user: dict, perms: set, history: list = None,
           demo_data_on: bool = False) -> dict:
    """The one entry point for the page: a DRAFT request, else a question."""
    kind = R.draft_kind(text)
    if not kind:
        if R.asks_for_bill(text):
            rec = answer("", user, perms)
            rec.update({"question": (text or "").strip()[:500], "kind": "help",
                        "answer": ("Bills (proforma, tax invoice and RA) are not drafted by "
                                   "the AI yet. I can make a delivery challan, product inquiry, "
                                   "purchase order or an expense entry.")})
            return rec
        return answer(text, user, perms, history=history, demo_data_on=demo_data_on)

    started = time.monotonic()
    meter = _Meter()
    text = (text or "").strip()[:800]
    rec = {"id": str(uuid.uuid4()), "at": _now().strftime("%Y-%m-%d %H:%M:%S"),
           "user_id": user.get("id"), "user_name": user.get("display_name") or user.get("username"),
           "provider": C.provider(), "question": text, "answer": "", "fallback_rows": [],
           "domain": f"draft:{kind}", "tools_called": [], "grounded": None, "kind": "draft",
           "error": "", "draft": None}

    def finish(kind_="draft", msg="", error=""):
        rec.update({"kind": kind_, "answer": msg, "error": error,
                    "model": ", ".join(meter.models), "model_calls": meter.calls,
                    "tokens_in": meter.t_in, "tokens_out": meter.t_out,
                    "est_cost_usd": round(meter.cost, 6), "priced": meter.priced,
                    "latency_ms": int((time.monotonic() - started) * 1000)})
        log()[rec["id"]] = rec
        return rec

    refusal = C.free_tier_refusal(demo_data_on) or "; ".join(C.problems()) or cap_refusal()
    if refusal:
        return finish("refused", refusal)
    try:
        d, msg = draft(text, kind, user, perms, rec, meter)
    except PV.ProviderError as e:
        m = str(e) if e.kind == "busy" else "The assistant could not reach the model right now."
        return finish("error", m, f"{e.kind}: {e}")
    if d is None:
        return finish("refused" if msg.startswith("Your role") else "error", msg)
    rec["draft"] = D.imported_of(kind, d, D.banner(kind, text, d.get("questions") or ""))
    label = D.KINDS[kind]["label"]
    q = str(d.get("questions") or "").strip()
    return finish("draft", f"{label} drafted. Open it, check it and save it yourself."
                  + (f" Please decide: {q}" if q else ""))
