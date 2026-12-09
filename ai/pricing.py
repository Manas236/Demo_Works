"""
ai/pricing.py — what one call costs, ESTIMATED, in US dollars.

⚠ **Check these against the provider's own pricing page before you price the
  assistant to a client.** Prices change (Gemini's page already lists rises
  for some models from 1 January 2027). The figure is an estimate for the cap
  and the log; the provider's invoice is the truth.

A model missing from the table is costed at `UNKNOWN`, a deliberately HIGH
rate, so an unpriced model can never slip under the monthly cap. The log marks
such a call "unpriced".

On a FREE tier every call is costed at zero.
"""

import ai.config as C

# model -> (USD per 1M input tokens, USD per 1M output tokens), paid tier.
# Checked 8 December 2026 against ai.google.dev/gemini-api/docs/pricing and
# Anthropic's published Haiku 5.5 rates. ⚠ Haiku 5.5 is priced by PROMPT
# LENGTH: these are the rates for a prompt of up to 100,000 tokens, which every
# question here is (about 2,000-4,000); above that they are five times higher.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5": (4.00, 20.00),
    "gemini-3.1-flash-lite": (0.25, 1.50),
    "fake-small": (0.0, 0.0),
    "fake-strong": (0.0, 0.0),
}

UNKNOWN = (3.00, 15.00)


def rate_of(model: str) -> tuple:
    """(input, output, priced?) for one model."""
    if model in PRICES:
        i, o = PRICES[model]
        return i, o, True
    return UNKNOWN[0], UNKNOWN[1], False


def cost(model: str, tokens_in: int, tokens_out: int) -> tuple:
    """(estimated USD, priced?) for one call."""
    if C.tier() == "free":
        return 0.0, True
    i, o, priced = rate_of(model)
    return round((tokens_in * i + tokens_out * o) / 1_000_000, 6), priced
