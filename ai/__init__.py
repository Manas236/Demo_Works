"""
ai/ — the "Ask" assistant (8 December 2026): read-only questions about the
business data, answered in plain language for a Director or the Owner.

The shape, and why (ABOUT.md §2r has the long form):

    question ─► router.py      picks ONE area by keywords (a model call only if none match)
             ─► context/*.md   that area's one-page briefing, and only that one
             ─► ai_tools.py    3-5 read-only tools for that area, each a thin
                               wrapper over the app's own query functions
             ─► agent.py       at most 3 tool calls, then the answer
             ─► ground.py      every figure in the answer must appear in a tool
                               result; one retry, then the raw table instead
             ─► ask.py         (top level) /ask (ai.ask) and /ask/log (ai.log, Owner only)

Built for CHEAP models on purpose: a small model is reliable with one page of
context and four tools, and unreliable with thirty. The model never does
arithmetic and never writes SQL; Python computes every rupee and the model
picks the tool and phrases the answer.

Nothing in this package writes a business record. The only collection it
writes is its own `ai_calls` log.
"""
