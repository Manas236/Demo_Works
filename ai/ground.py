"""
ai/ground.py — every figure in an answer must come from a tool result.

The model is told to quote figures exactly as the tools gave them. This is the
check that it did. A number in the answer that matches no number in the turn's
tool results (or the question itself) is an UNGROUNDED figure: a sum the model
did in its head, a rounding into lakh it was told not to do, or an invention.

The agent's response to a failure (agent.py): one rewrite, then the raw tool
rows as a table with "summary unavailable". A wrong rupee figure in a
confident sentence is the one failure this assistant must not have.

Matching rules, and why each:

* commas and currency are stripped, so "Rs 21,69,996" matches 2169996.0;
* the sign is ignored — a document number like 26-27 must not read as minus 27;
* a figure of 1,000 or more may differ by under one rupee, because the tools
  hold paise and the answer is in whole rupees;
* whole numbers 0 to 12 always pass: "two bills", "3 projects", month numbers.
"""

import json
import re

_NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")
FREE_SMALL = 12


def numbers_in(text: str) -> list:
    out = []
    for m in _NUM.finditer(str(text or "")):
        raw = m.group(0).rstrip(",")
        try:
            out.append((raw, float(raw.replace(",", ""))))
        except ValueError:
            continue
    return out


def allowed_from(tool_results: list, question: str = "", extra: str = "") -> set:
    blob = json.dumps(tool_results, ensure_ascii=False, default=str) + " " + question + " " + extra
    return {v for _raw, v in numbers_in(blob)}


def _close(a: float, allowed: set) -> bool:
    for b in allowed:
        if abs(a - b) < 0.01 or (b >= 1000 and abs(a - b) < 1.0):
            return True
    return False


def ungrounded(answer: str, allowed: set) -> list:
    """The figures in `answer` that no tool result supports, as written."""
    bad = []
    for raw, v in numbers_in(answer):
        if v == int(v) and 0 <= v <= FREE_SMALL:
            continue
        if not _close(v, allowed):
            bad.append(raw)
    return bad
