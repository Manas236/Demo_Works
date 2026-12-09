"""
ai/config.py — every setting the assistant reads, from the environment.

A LEAF: imports `os` and nothing else, so `chrome.py` can ask `enabled()` from
inside a function body without pulling the assistant into the app shell.

Read on every call rather than once at import, so a test sets a value with
`monkeypatch.setenv` and an operator's `.env` change lands on restart.

    AI_ENABLED          true / false (default false). Off: no rail link, and
                        /ask says the assistant is switched off.
    AI_PROVIDER         gemini | anthropic | openrouter | fake
    AI_MODEL_SMALL      the model used for routing and ordinary answers
    AI_MODEL_STRONG     used ONLY when the small model's answer fails a check
                        (grounding, or a draft that does not validate);
                        blank means the provider's default (Sonnet on
                        anthropic) or else the small model
    AI_TIER             free | paid (default paid). See `free_tier_refusal()`.
    GEMINI_API_KEY / ANTHROPIC_API_KEY / OPENROUTER_API_KEY
    AI_DAILY_CALL_CAP   requests per day, all users together (default 200) — a
                        runaway guard, far above any real day
    AI_MONTHLY_INR_WARN the monthly figure that raises a WARNING to the Owner
                        and nothing else (default 500). SF (9 Dec 2026): warn,
                        keep running — Yogesh is never blocked by it
    AI_MONTHLY_USD_CAP  a HARD monthly stop in dollars; 0 or blank = none
                        (default none, per the same ruling)
    AI_USD_INR          the rupee rate the log and the warning use (default
                        88). An ESTIMATE for display; set it to today's rate
"""

import os

PROVIDERS = ("gemini", "anthropic", "openrouter", "fake")

KEY_VARS = {"gemini": "GEMINI_API_KEY", "anthropic": "ANTHROPIC_API_KEY",
            "openrouter": "OPENROUTER_API_KEY", "fake": ""}

DEFAULT_MODELS = {"gemini": "gemini-3.1-flash-lite", "anthropic": "claude-haiku-5-5",
                  "openrouter": "", "fake": "fake-small"}

# The escalation model, used only when the small model's answer fails the
# app's own checks (8 December 2026: Haiku first, Sonnet when it fails).
DEFAULT_STRONG = {"anthropic": "claude-sonnet-5-5", "fake": "fake-strong"}


def _get(name: str, default: str = "") -> str:
    return (os.environ.get(name) or default).strip()


def _flag(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _num(name: str, default: float) -> float:
    try:
        return float(_get(name) or default)
    except ValueError:
        return default


def enabled() -> bool:
    return _flag("AI_ENABLED", False)


def provider() -> str:
    p = _get("AI_PROVIDER", "gemini").lower()
    return p if p in PROVIDERS else ""


def model_small() -> str:
    return _get("AI_MODEL_SMALL") or DEFAULT_MODELS.get(provider(), "")


def model_strong() -> str:
    return _get("AI_MODEL_STRONG") or DEFAULT_STRONG.get(provider(), "") or model_small()


def tier() -> str:
    return "free" if _get("AI_TIER", "paid").lower() == "free" else "paid"


def api_key() -> str:
    var = KEY_VARS.get(provider(), "")
    return _get(var) if var else ""


def daily_call_cap() -> int:
    return int(_num("AI_DAILY_CALL_CAP", 200))


def monthly_usd_cap() -> float:
    """0 = no hard stop (SF's ruling, 9 Dec 2026: warn, keep running)."""
    return max(0.0, _num("AI_MONTHLY_USD_CAP", 0.0))


def usd_inr() -> float:
    return _num("AI_USD_INR", 88.0) or 88.0


def monthly_inr_warn() -> float:
    return _num("AI_MONTHLY_INR_WARN", 500.0)


# ⚠ **Why a free tier is refused outside a demo box.** Free API tiers may keep
#   what is sent to them and use it to train and improve the provider's
#   products, with human reviewers reading it (Gemini's free tier says exactly
#   that). A real client's vendors, rates, GSTINs and wages must never reach
#   one. A demo box (`QMS_DEMO_DATA=true`, the existing demo switch, read
#   through `auth.demo_data_on()` by the caller) holds only invented data, so
#   a free key is acceptable there for development and testing.
def free_tier_refusal(demo_data_on: bool) -> str:
    if tier() == "free" and not demo_data_on:
        return ("The assistant is set to a FREE model tier, which may use what is "
                "sent to it for training. Free tiers are allowed only on a demo box "
                "with invented data. Set AI_TIER=paid with a paid key.")
    return ""


def problems() -> list:
    """What stops the assistant answering, in words an Owner can act on."""
    out = []
    if not provider():
        out.append("AI_PROVIDER must be one of: " + ", ".join(PROVIDERS))
    elif provider() != "fake" and not api_key():
        out.append(f"{KEY_VARS[provider()]} is not set")
    if provider() == "openrouter" and not model_small():
        out.append("AI_MODEL_SMALL must name an OpenRouter model")
    return out
