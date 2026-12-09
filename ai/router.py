"""
ai/router.py — which ONE area a question belongs to.

Deterministic keyword matching first, in English and the common Hinglish
words staff actually type. Only when no keyword matches does the caller fall
back to one small-model call (`classify_prompt()`), and only when THAT fails
does the assistant say what it can answer.

Why keywords first: a router is the one step every question pays for. A
dictionary lookup costs nothing, never times out and never misroutes the same
question two different ways.
"""

import re

DOMAINS = ("projects", "billing", "boq", "purchasing", "attendance")

LABELS = {
    "projects":   "Projects and profit & loss",
    "billing":    "RA bills, receipts and money owed to us",
    "boq":        "Bills of quantities",
    "purchasing": "Purchase orders, product inquiries and delivery challans",
    "attendance": "Attendance and labour cost",
}

# Each entry is matched as a whole word (or a whole phrase). Keep them lower-case.
KEYWORDS = {
    "projects": ["project", "projects", "profit", "loss", "margin", "p&l", "pnl",
                 "munafa", "fayda", "faayda", "nuksan", "nuksaan", "kamai",
                 "job cost", "planned cost", "actual cost"],
    "billing": ["ra", "ra bill", "ra bills", "running account", "bill", "bills", "billed",
                "invoice", "invoices", "outstanding", "receivable", "receivables",
                "payment", "payments", "received", "receipt", "receipts", "collection",
                "due", "dues", "owed", "owe", "baki", "baaki", "udhaar", "udhar",
                "paisa", "paise", "vasuli", "wasooli", "tds", "retention"],
    "boq": ["boq", "boqs", "bill of quantities", "bills of quantities", "schedule",
            "revision", "revisions", "contract value", "line item", "line items",
            "quantities"],
    "purchasing": ["po", "pos", "purchase", "purchases", "purchase order", "purchase orders",
                   "vendor", "vendors", "supplier", "suppliers", "inquiry", "inquiries",
                   "enquiry", "product inquiry", "challan", "challans", "dc", "dcs",
                   "delivery", "dispatch", "dispatched", "kharid", "kharidi", "spend",
                   "spent", "bought"],
    "attendance": ["attendance", "labour", "labor", "worker", "workers", "wage", "wages",
                   "present", "absent", "overtime", "ot", "hajri", "haziri", "mazdoor",
                   "majdoor", "kaamgar", "salary", "manpower", "muster", "employee",
                   "employees"],
}

# Words that turn up in questions about EVERY area ("labour cost by project",
# "outstanding on the Ganesh project") count half, so the specific word decides.
GENERIC = {"project", "projects", "bill", "bills", "balance", "due", "issued",
           "delivery", "employee", "employees", "spend", "received", "billed"}

_COMPILED = {d: [(re.compile(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])"),
                  0.5 if k in GENERIC else 1.0) for k in ks]
             for d, ks in KEYWORDS.items()}


def scores(question: str) -> dict:
    q = (question or "").lower()
    return {d: sum(w for rx, w in pats if rx.search(q)) for d, pats in _COMPILED.items()}


def route(question: str) -> str:
    """
    The area by keywords, or "" when none matched or two areas tie at the top.

    A tie is not broken by list order: "PO and RA for project 2" could be
    either, and guessing is what the model fallback is for.
    """
    s = scores(question)
    best = max(s.values())
    if best == 0:
        return ""
    top = [d for d, v in s.items() if v == best]
    return top[0] if len(top) == 1 else ""


def classify_prompt(prev_domain: str = "") -> str:
    lines = "\n".join(f"- {d}: {LABELS[d]}" for d in DOMAINS)
    follow = (f"\nThe previous question was about '{prev_domain}'. If this one is a "
              f"follow-up to it (e.g. 'and for the other project?'), reply {prev_domain}."
              if prev_domain in DOMAINS else "")
    return ("You sort a business question into exactly one area. Reply with the "
            "area name only, one word, nothing else. If none fits (a greeting, "
            "small talk, anything else), reply: none.\n"
            f"Areas:\n{lines}{follow}")


def parse_classification(text: str) -> str:
    t = (text or "").strip().lower()
    for d in DOMAINS:
        if re.search(r"(?<![a-z])" + d + r"(?![a-z])", t):
            return d
    return ""


def help_text() -> str:
    return ("I can make a delivery challan, product inquiry, purchase order or expense "
            "entry for you (say what and for whom), and answer questions about: "
            + "; ".join(LABELS[d] for d in DOMAINS) + ".")


# =============================================================================
# MAKING A DOCUMENT (9 December 2026, CLIENT_CHANGES.md §0 ninety-sixth block)
# =============================================================================
#
# A request is a DRAFT when it names a document AND asks for one to be made.
# "How many DCs this month?" names one and is a question; "Prudent sathi DC
# banav" names one and asks for it. Both lists carry Marathi in roman letters
# AND in Devanagari, because Chrome's Marathi speech recognition writes
# Devanagari - English trade words included ("डीसी", "पीओ").
#
# ⚠ Devanagari is matched as a SUBSTRING: it has no case and `\b` does not
#   work on it in `re`. Latin words are matched as whole words, as above.

DRAFT_KINDS = ("dc", "inquiry", "po", "expense")

KIND_WORDS = {
    "dc": ["dc", "d.c", "d c", "challan", "chalan", "delivery challan",
           "डीसी", "चलन", "चालान", "चलान", "डिलिव्हरी चलन"],
    "inquiry": ["inquiry", "enquiry", "product inquiry", "rfq", "inquiries",
                "इन्क्वायरी", "इंक्वायरी", "एन्क्वायरी", "चौकशी"],
    "po": ["po", "p.o", "purchase order", "purchase orders", "order to vendor",
           "पीओ", "पी ओ", "परचेस ऑर्डर", "पर्चेस ऑर्डर", "खरेदी ऑर्डर"],
    "expense": ["expense", "expenses", "kharcha", "kharch", "kharche", "charge",
                "खर्च", "खर्चा", "खर्चात", "एक्सपेन्स"],
}

# Words that ask for something to be MADE (or, for an expense, entered).
MAKE_WORDS = ["make", "create", "draft", "prepare", "raise", "generate", "new",
              "add", "book", "enter", "put", "record",
              "banav", "banva", "bana", "banao", "banado", "bana do", "banaa",
              "tayar", "taiyar", "kar", "karo", "kara", "taak", "tak", "taka",
              "nond", "lih", "likh",
              "बनव", "बनवा", "बनवून", "बना", "तयार", "कर", "करा", "टाक", "टाका",
              "नोंद", "लिही", "काढ"]

_LAT = re.compile(r"[a-z]")


def _has(q: str, word: str) -> bool:
    if _LAT.search(word):
        return re.search(r"(?<![a-z0-9])" + re.escape(word) + r"(?![a-z0-9])", q) is not None
    return word in q


def draft_kind(text: str) -> str:
    """The document a request asks to have MADE, or "" when it is a question
    (or names no document, or names two)."""
    q = (text or "").lower()
    if not any(_has(q, w) for w in MAKE_WORDS):
        return ""
    hits = [k for k in DRAFT_KINDS if any(_has(q, w) for w in KIND_WORDS[k])]
    # "PO" inside "product inquiry from the PO" is not two documents: an
    # inquiry is the more specific word.
    if "inquiry" in hits and "po" in hits:
        hits.remove("po")
    return hits[0] if len(hits) == 1 else ""


BILL_WORDS = ["bill", "invoice", "proforma", "pi", "ti", "ra bill", "tax invoice",
              "बिल", "इन्व्हॉइस", "प्रोफॉर्मा"]


def asks_for_bill(text: str) -> bool:
    """A request to MAKE a bill — not drafted by the AI in this version."""
    q = (text or "").lower()
    return (any(_has(q, w) for w in MAKE_WORDS) and any(_has(q, w) for w in BILL_WORDS)
            and not draft_kind(text))
