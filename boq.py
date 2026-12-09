"""
boq.py — Bill of Quantities  (SELL SIDE)
=========================================
The head of a second document chain, parallel to quotation → proforma → tax
invoice and deliberately not part of it:

    BOQ ──► RA bill 1 ──► RA bill 2 ──► …          (ra.py, Phase 3)

A **quotation** is an offer to sell goods, priced per line, invoiced once (or a
few times) against the whole. A **BOQ** is the priced schedule of a *project*:
one to two hundred lines, split into systems (sections A/B/C…), each line
carrying a quantity broken down by the area or floor it is installed on, and
each line priced twice — once to *supply* the material and once to *install*
it. It is billed progressively as the work happens, through Running Account
bills, which is why it needs its own chain rather than a render mode of the
quotation.

Three things about the shape that are easy to get wrong
-------------------------------------------------------
1. **Areas belong to the SECTION, not to the BOQ.** The client's own workbook
   declares `External` + `L0` for section A, `T1` for section B, and none at
   all for section C. A BOQ-wide area list cannot represent that, so the
   printed document renders **one table per section**, each with its own
   colgroup and column heads.
2. **`parent_item_no` is a SPECIFICATION hierarchy, not a BOM depth.** A header
   line carries ~1500 characters of specification and no quantity; the lines
   under it carry the quantities and the rates. This is not
   `line_item["depth"]` from the quotation — that means "component of an
   assembly", and the two will collide the first time a BOQ line is itself an
   assembly. They are kept as separate fields on purpose.
3. **`item_no` is a STRING, everywhere, always.** The source workbook stores
   item 4.1 as `4.0999999999999996` and 4.4 as `4.4000000000000004`. Read one
   as a float and it prints as either the wrong number or seventeen digits of
   noise on a document a customer signs.

What is reused, and from where
-------------------------------
The printed sheet is the quotation's sheet — `VIEW_DOC_STYLES` gives the A4
frame, the repeating letterhead band and every print rule, and `_inr` /
`_fmt_qty` / `_amount_in_words` / `_meta` are the document's own formatters.
`BOQ_STYLES` layers after it and introduces no new font, type size or border
weight, exactly as `PROFORMA_STYLES` and `PURCHASE_STYLES` do. It changes
exactly one thing about the page: **it prints landscape.** See the note above
`BOQ_STYLES` for why that is forced rather than chosen — and the note above
`BOQ_DOC_STYLES` for the one place it is not forced: a touch device, whose
print service chooses the paper itself, gets a column set that fits portrait.

Import direction (§3.4 of the handover — one way, never reversed):

    boq.py ──► quotation.py   document toolkit only
    boq.py ──► address.py     customer picker
    boq.py ──► pipeline.py    esc / parse_money / fy_of / fy_ref
    boq.py ──► dashboard.py   BASE_STYLES / _nav
    boq.py ──► spec.py        the specification library (the picker)
    boq.py ──► demo_data.py   seed data only

`boq.py` must **not** import `ra.py` — the view page links out with `url_for`
and reads `STORE["ra_bills"]` directly, which is the same one-way trick
`quotation.py` uses for proformas. It must not import `proforma.py` or
`purchase.py` either: a BOQ has no proforma, and a project bills through RA.

⚠ **Nor `boqimport.py`** (Import BOQ from Excel, 29 September 2026). That
module imports THIS one and renders `/boq/create` prefilled through
`create_boq(imported=…)`; the form's *Import from Excel* button reaches it with
`url_for("boqimport.upload")`, a string. Asserted in
`tests/test_import_directions.py`.
"""

import json
import math
import re
import uuid
from datetime import date as _date
from decimal import ROUND_HALF_UP, Decimal

from flask import Blueprint, redirect, request, url_for

import branding as B
import cascade
import demo_data as DD
import hsnfill as HF   # the ONE HSN rule — the leaf (29 Oct 2026)
import pipeline as P
import formdraft as FD  # an unsaved form survives Back — Resume / Discard (31 Oct 2026)
import itemfind as IF  # type-to-search on the spec / size dropdowns — the leaf (1 Dec 2026)
import roundoff as RO  # the paisa and the rupee round-off tick, the leaf (31 Oct 2026)
import series as SER   # the document-number FLOOR and the one scan per series (25 Sep 2026)
import boqexcess as BX  # billing above the BOQ quantity, with a reason — the leaf (17 Nov 2026)
import units as _UN   # the shared unit list — the leaf (29 Oct 2026)
from address import INDIAN_STATES, picker_options, picker_payload
from chrome import BASE_STYLES, TABLE_FIT_STYLES, _nav
from spec import ensure_demo_specs, spec_by_code, variant_of, _valid_tax_code
from store import STORE

# The document's own formatters and stylesheet — see the module docstring.
from quotation import (
    QUOTATION_STYLES,
    VIEW_DOC_STYLES,
    _amount_in_words,
    _fmt_qty,
    _inr,
    _meta,
    _DEL_TERMS,
    _PAY_TERMS,
)

boq_bp = Blueprint("boq", __name__, url_prefix="/boq")


# =============================================================================
# BUSINESS RULES — tune here, not in a branch
# =============================================================================

_REF_SERIES = "BOQ"

# No 16-character cap. That is Rule 46(b)'s limit on a *tax invoice* number;
# a BOQ is a priced schedule, not a statutory record. It still wants an
# FY-scoped, non-repeating series, because it is the key every RA bill raised
# against the project quotes back — same reasoning as the purchase order.
_REF_CAP = 64

# GST on a works contract is 18% for both the goods and the service leg unless
# the project qualifies for a concessional rate. Captured per line (supply and
# installation are different supplies and can be taxed differently), defaulted
# here so 120 lines do not have to be typed one at a time. The BOQ itself does
# NOT compute tax — see PRINT_TAX below.
DEFAULT_GST_RATE = 18.0

# The BOQ prints BASIC values only. The client's own summary sheet says "TAXES
# WILL BE EXTRA" on its face, and the liability falls due as the work is
# billed, not when the schedule is agreed. Printing a tax total here would
# state a liability that does not exist yet.
#
# ⚠ Updated per DOMAIN.md §4: An RA bill is headed TAX INVOICE and carries a
#   per-line tax block for progressive claims. The BOQ itself remains basic
#   values only (TAXES WILL BE EXTRA).
PRINT_TAX = False

# The client's remark column (column N in their workbook) holds internal
# pricing notes — "2000/nos extra for Tamper switch", "Mohali 300 mm dia and
# Banglore 450 mm dia". They are captured, and they are shown on screen and in
# the import report, but they do NOT print: the same judgement that keeps the
# deal-desk fields off the quotation. Flip this if the client wants them on the
# customer's copy.
PRINT_REMARKS = False

# A rate column that is zero on every line of the whole BOQ is a column of
# nothing, and on a landscape sheet already fighting for width the description
# needs the millimetres more than an empty column does. Same judgement as the
# PI's `.pay-box`, which breaks the figure down only when there is arithmetic
# to show.
HIDE_EMPTY_ESCALATION = True

# The most lines one BOQ may carry.
#
# This is a *persistence* limit wearing a validation hat. The whole record is
# stored as one JSON document in a single MySQL column (ABOUT.md §4), so a BOQ
# large enough to be refused by the server is a record that can never be
# written — and since a failed sync now retries on every request rather than
# giving up (§4), such a record would be re-offered and re-refused forever. The
# cap is what stops it existing in the first place.
#
# 600 against a real schedule of 97: the client's largest workbook is under 150
# lines, and a project big enough to need four times that is two projects. It
# is a deliberate limit, not a guess at a technical ceiling — the technical
# ceiling is higher and is not the reason for the number.
#
# ⚠ A line-count cap does not by itself guarantee the POST stays under Flask's
#   MAX_FORM_MEMORY_SIZE (500,000 bytes). The demo's 97 lines serialise at ~701
#   bytes each, so 600 typical lines is ~420 KB and fits; 600 lines all
#   carrying full 1500-character specification paragraphs would not. That case
#   is what the 413 handler in app.py catches, and it is the one path where the
#   backstop is doing real work rather than only catching a bypass.
MAX_LINES = 600

# The most bytes of `boq_json` one BOQ may post, measured on the DECODED string
# as `request.form` hands it back.
#
# This is the cap that actually binds, and it exists because MAX_LINES alone
# cannot keep the request under Flask's MAX_FORM_MEMORY_SIZE (500,000 bytes).
# Two facts make that so:
#
#   1. The form limit applies to the **URL-encoded body on the wire**, not to
#      the JSON. `application/x-www-form-urlencoded` percent-escapes every
#      quote, brace, comma, colon, space and newline, and JSON is made of those.
#   2. So the wire is bigger than the payload, by a factor that depends on the
#      content. Measured:
#
#        real demo BOQ (97 lines)  701 B/line JSON  ->  955 B/line encoded (1.36x)
#        terse synthetic lines     455 B/line JSON  ->  685 B/line encoded (1.51x)
#
# At 955 encoded bytes a line, a real-shaped BOQ reaches 500,000 bytes at ~523
# lines — BELOW MAX_LINES. A 524-line schedule would therefore 413 before any
# validation ran, losing the editor, which is exactly what the cap exists to
# prevent.
#
# 300,000 decoded x the worst observed 1.51 expansion = 453,000 bytes on the
# wire, leaving ~47 KB for the twenty other form fields (`notes` is a textarea
# and is the only one that can be large). The check therefore always fires
# before Werkzeug does, for any content shape this app has seen.
#
# The two caps bind on different schedules and both are needed: MAX_LINES
# catches many terse lines, this catches fewer verbose ones. For the client's
# real data shape this one binds first, at ~428 lines.
#
# ⚠ Not a security boundary. A hostile payload of nothing but escaped quotes
#   expands 3x and would still 413 — MAX_FORM_MEMORY_SIZE stays at 500,000 and
#   remains the real limit, with the 413 handler behind it. This is a
#   usability boundary: it keeps an HONEST BOQ from ever hitting that wall.
MAX_JSON_BYTES = 300_000

# Section codes offered by the create form. Free text is still accepted — a
# project can run to more sections than this — but these are what the client's
# workbooks actually use.
_SECTION_CODES = ["A", "B", "C", "D", "E", "F", "G", "H"]

# ⚠ **NO LONGER WHAT THE EDITOR OFFERS** (29 October 2026, CLIENT_CHANGES.md
#   §0 **fifty-ninth** block, B3): the dropdown is `units.py`'s shared list,
#   handed to the editor as `BOQ_UNITS`. This stays because it is the record of
#   what the client's own sheets carry, and `tools/clean_units.py` reads it to
#   know which legacy strings to offer a mapping for. **Nothing here is
#   rewritten on any record.**
_UNITS = ["Nos", "Nos.", "Mtrs", "Mtrs.", "Kgs.", "Set", "Lot", "Lump Sum",
          "Sq.Mtrs", "Ltrs", "Job"]

# What the base-rate column is called on the printed sheet. The client's own
# workbooks price against a rate schedule agreed on another project ("Mohali
# Rates") and then apply an escalation, so the label is per-BOQ data rather
# than a constant.
DEFAULT_RATE_BASIS = "Base Rate"

# ── A BOQ as it is — blank stays blank, 0 stays 0 (6 October 2026) ──────────
#
# CLIENT_CHANGES.md §0, forty-fifth block, A1–A8. Every BOQ saved from this
# date carries `"blank_model": "as_is"`, and on such a record:
#
#   * a box left BLANK is stored ABSENT (`None`) — quantity, unit rate, base
#     rate, escalation, discount — and a typed 0 is stored as 0;
#   * a line's amount is quantity × net rate when BOTH are present, and absent
#     otherwise (a 0 in either is an amount of 0);
#   * the print shows a blank as a blank cell and a 0 as 0 in the house format.
#
# ⚠ **A record WITHOUT the key is a CLOSED HISTORICAL SET, and it is never
#   migrated.** Until this date the save wrote 0 for a blank (ABOUT.md §7
#   gap 42), so on those records a 0 may have been a blank — and the two cannot
#   be told apart. They are read exactly as they always were: a 0 rate prints
#   blank, a 0 area cell prints blank, a `None` base rate prints "-". Nothing
#   infers which of their zeros were once blanks; the marker is a WRITTEN fact
#   about the records that carry it, the `rate_model` / `grid_model` rule.
BLANK_MODEL_KEY = "blank_model"
BLANK_MODEL = "as_is"


def is_as_is(boq: dict) -> bool:
    """Was this BOQ saved under the as-is rules (blank absent, 0 a typed 0)?"""
    return isinstance(boq, dict) and boq.get(BLANK_MODEL_KEY) == BLANK_MODEL


# ── The RATE BASIS — which track(s) the rates are for (21 November 2026) ────
#
# CLIENT_CHANGES.md §0, eighty-third block (prod hotfix). ⚠ **Not
# `rate_basis_label`**, which is the heading of the base-rate column ("Mohali
# Rates") and is untouched. `rate_basis` says what a line's rates ARE:
#
#   split              Supply and Installation priced separately — every BOQ
#                      before this block, and the default. Prints as it did.
#   supply_only        rates are on the Supply track only.
#   installation_only  rates are on the Installation track only.
#   sitc               ONE combined rate (Supply, Installation, Testing and
#                      Commissioning), STORED ON THE SUPPLY TRACK, the
#                      installation rate blank. Printed as one "Supply +
#                      Installation (SITC)" pair; RA bills it on the supply leg.
#
# ⚠ **A missing value reads as `split`, and nothing backfills it.** Changing the
#   basis never changes an amount — only labels and which columns print — and
#   `rate_basis_problems()` refuses a basis that would hide a non-zero rate.
RATE_BASIS_KEY = "rate_basis"
RATE_BASES = ("split", "supply_only", "installation_only", "sitc")
DEFAULT_RATE_BASIS_KIND = "split"
RATE_BASIS_LABELS = {
    "split": "Supply and Installation (separate rates)",
    "supply_only": "Supply only",
    "installation_only": "Installation only",
    "sitc": "Supply + Installation (SITC) — one combined rate",
}
SITC_TRACK_LABEL = "Supply + Installation (SITC)"


def rate_basis_of(boq) -> str:
    """The record's rate basis — `split` when absent or not one of the four."""
    v = boq.get(RATE_BASIS_KEY) if isinstance(boq, dict) else None
    return v if v in RATE_BASES else DEFAULT_RATE_BASIS_KIND


def rate_basis_value(raw) -> str:
    """A posted basis, or "" when it is not one of the four."""
    v = str(raw or "").strip()
    return v if v in RATE_BASES else ""


def supply_leg_label(boq) -> str:
    """What the SUPPLY leg is called on this BOQ's links: "Supply (SITC)" on
    an SITC schedule, where the supply leg carries the combined rate."""
    return "Supply (SITC)" if rate_basis_of(boq) == "sitc" else "Supply"


def _nonzero(v) -> bool:
    try:
        return v is not None and abs(float(v)) >= 0.005
    except (TypeError, ValueError):
        return bool(str(v).strip())


def _track_priced(li: dict, track: str) -> bool:
    """Does this line carry a non-zero unit rate OR base rate on `track`?"""
    return (_nonzero(li.get(f"{track}_rate"))
            or _nonzero(li.get(f"{track}_base_rate")))


def rate_basis_problems(lines, basis: str) -> str:
    """
    Why `basis` cannot be saved over `lines`, or "". `sitc` and `supply_only`
    are refused while any line carries a non-zero INSTALLATION rate (unit or
    base); `installation_only` while any carries a non-zero SUPPLY rate. The
    message names the item numbers (escaped — it is rendered as markup).
    Nothing is ever zeroed to make a basis fit.
    """
    other = {"sitc": "install", "supply_only": "install",
             "installation_only": "supply"}.get(basis)
    if not other:
        return ""
    bad = []
    for k, li in enumerate(lines or []):
        if not isinstance(li, dict) or li.get("is_header"):
            continue
        if _track_priced(li, other):
            sec = str(li.get("section") or "")
            no = _item_no(li.get("item_no")) or f"line {k + 1}"
            bad.append(f"{sec} {no}".strip())
    if not bad:
        return ""
    shown = ", ".join(bad[:30]) + (f" and {len(bad) - 30} more" if len(bad) > 30 else "")
    track = "an installation" if other == "install" else "a supply"
    return P.esc(f"Rate basis “{RATE_BASIS_LABELS[basis]}” cannot be saved: "
                 f"{len(bad)} line{'' if len(bad) == 1 else 's'} carr"
                 f"{'ies' if len(bad) == 1 else 'y'} {track} rate — item"
                 f"{'' if len(bad) == 1 else 's'} {shown}. Clear those rates "
                 f"yourself or choose another basis; nothing is changed for you.")


# =============================================================================
# HELPERS — identity and numbers
# =============================================================================

def _may_set_number() -> bool:
    """May this user type a document number? (2 Nov 2026 — `purchase.py`'s.)"""
    import auth as _AUTH
    return _AUTH.has_perm("docnum.override")


def _may_edit_settings() -> bool:
    """May this user edit /settings, and so save a term to the terms library
    from a BOQ form (26 Nov 2026)? The registry's own answer."""
    import auth as _A
    return _A.can_reach("settings.edit_settings")


def _actor_id() -> str:
    """The id of whoever is saving — never their display name (gap 41)."""
    import auth as _AUTH
    return str((_AUTH.current_user() or {}).get("id") or "")


def _next_ref(datestr: str) -> str:
    """
    Next BOQ number — 'SF/BOQ/26-27/0001'.

    FY-scoped and max+1 within that year, the same shape and the same shared
    helpers as the tax invoice and the purchase order. Scanning only same-FY
    records is what lets the series restart each April without colliding, and
    max+1 (never `len()+1`) is what stops a deleted record re-issuing a number
    that has already reached a customer.

    ⚠ **The scan moved to `series.py` on 25 September 2026 and the rule gained
      a FLOOR** (ABOUT.md §7 gap 36). `SER.next_seq()` is
      `max(existing max in this FY + 1, floor)`; with no floor set it is
      byte-identical to the loop that used to stand here. The leaf is imported
      rather than `settings.py`, because **this module may not import
      `settings.py`** — `tests/test_import_directions.py` refuses that arrow,
      and it is the constraint that decided where the floors live.
    """
    fy = P.fy_of(datestr)
    return P.fy_ref(B.COMPANY_SHORT, _REF_SERIES, fy,
                    SER.next_seq("BOQ", fy), cap=_REF_CAP)


# The one pattern the importer writes, and the ONLY one read back
# (29 October 2026, CLIENT_CHANGES.md §0 **fifty-ninth** block, A3). It is
# `boqimport._with_make()`'s own output, which is `"Make: <value>"` as a
# `;`-separated segment of the remark, and it is the same regex the line
# editor's `makeOf()` already runs in the browser (`BOQ_DOC_SCRIPT`) — ported
# here character for character rather than re-derived, so the server and the
# editor cannot disagree about what a make is.
#
# ⚠ **The anchor is load-bearing.** `(?:^|;)` means a segment must START with
#   `Make:` for its value to be one. "Make: Jindal" is a make; "pipe to be
#   supplied, Make: as approved" is NOT — it is prose that happens to contain
#   the word, and reading it would be the guess §7 gap 81 refused to take.
#   `;` is the separator `_with_make()` and `_with_note()` both join on, so
#   the anchor is exactly as wide as what the importer writes.
_MAKE_IN_REMARK = re.compile(r"(?:^|;)\s*Make:\s*([^;\n]+)", re.IGNORECASE)


def make_from_remark(remark) -> str:
    """
    The brand(s) the BOQ importer wrote into a line's remark, or `""`.

    **ABOUT.md §7 gap 81, closed by instruction** (29 October 2026). A BOQ line
    has no make FIELD and this pass does not add one — the fifty-third block
    was right that a remark is free text. What changed is that Manas took the
    decision the gap was waiting for: read the importer's **own explicit
    pattern** and nothing wider.

    Several makes are joined with ` / ` and never dropped, which is `makeOf()`'s
    rule: the client's own sheets carry a line priced on two brands.

    ⚠ **Never guesses.** No match is `""`, and `""` means *leave the box
      blank* — not "no make", which is the same thing here but for a different
      reason, and not a value anything writes to a record. The parse is only
      ever a **prefill into a form box the operator can see and clear**; what
      is saved is what the form posted (`boqpick.picked_lines(with_make=True)`).
    """
    out = []
    for m in _MAKE_IN_REMARK.finditer(str(remark or "")):
        v = " ".join(m.group(1).split())
        if v and v not in out:
            out.append(v)
    return " / ".join(out)


def make_prefill(lines) -> dict:
    """
    `{line_id: make}` for every non-header line whose remark carries one.

    A line with no make is **absent**, not `""`, so a caller can tell "the
    schedule knows a brand" from "the operator cleared the box" — which is
    exactly the distinction a rejected POST depends on.
    """
    out = {}
    for li in lines or []:
        if li.get("is_header"):
            continue
        make = make_from_remark(li.get("remark"))
        if make:
            out[_line_id(li.get("line_id"))] = make
    return out


def chain_root(boq_id: str) -> dict:
    """
    The record at the ROOT of this id's revision chain — the one with no
    `supersedes` — or `{}`.

    Walks `supersedes` back with a visited set, exactly as `revision_chain()`
    does and for its reason: a cycle is unreachable through any route that
    exists, and a loop here would hang a page.
    """
    boqs = STORE.get("boqs") or {}
    cur, seen = str(boq_id or ""), set()
    while cur and cur in boqs and cur not in seen:
        seen.add(cur)
        prev = str(boqs[cur].get("supersedes") or "")
        if not prev or prev not in boqs:
            return boqs[cur]
        cur = prev
    return boqs.get(cur) or {}


def _revision_ref(prev_id: str) -> str:
    """
    A revision's number: **`<root ref>/1`, `/2`, …** — 29 October 2026,
    CLIENT_CHANGES.md §0 **fifty-ninth** block, B4.

    **It no longer takes the next number in the series**, which is what made
    a chain of three revisions look like three separate schedules in the
    client's own book. `SF/BOQ/26-27/0019` revised is
    `SF/BOQ/26-27/0019/1`, then `/2`.

    The root is the chain's root, not the record being superseded — so
    revising a revision still numbers off the original. The suffix is **the
    smallest positive integer no BOQ already uses**, scanned over every
    record rather than counted off the chain, so:

    * a revision deleted out of the middle does **not** hand its number back
      to the next one (the series' own rule, one level down);
    * a chain that already holds a revision raised BEFORE this pass — whose
      ref is a plain series number — gets `/1` next, because nothing is using
      it. Those older refs are a **closed historical set** and are never
      rewritten.

    ⚠ **Falls back to the series** when the root has no usable ref at all,
      which is a record written by hand or by a test. A revision with no
      number is worse than a revision numbered the old way.
    """
    root = chain_root(prev_id)
    base = P.root_ref(root.get("ref"))
    if not base:
        return ""
    used = {str(b.get("ref") or "") for b in (STORE.get("boqs") or {}).values()}
    n = 1
    while f"{base}/{n}" in used:
        n += 1
    return f"{base}/{n}"


def _item_no(raw) -> str:
    """
    An item number, as a STRING — 4.1 stays "4.1" and never becomes 4.0999….

    The source workbooks store these as floats, and the two the client's Sify
    sheet holds are `4.0999999999999996` and `4.4000000000000004`. A float that
    reaches the document prints seventeen digits of binary noise next to a
    quantity somebody is going to be paid against. The form posts strings, so
    this is a guard rather than a conversion — but it is the guard that stops a
    hand-written dict or a future importer putting a float in the record.
    """
    if isinstance(raw, bool):
        return ""
    if isinstance(raw, float):
        # %.10g is short of a double's 17 significant digits, so the dust is
        # dropped and 4.0999999999999996 formats back to "4.1".
        return f"{raw:.10g}"
    if isinstance(raw, int):
        return str(raw)
    return str(raw or "").strip()


# =============================================================================
# THE LINE IDENTIFIER
# =============================================================================
#
# `line_id` is the key an RA claim is matched on. It is OPAQUE and
# SERVER-MINTED, and both halves of that are load-bearing:
#
#   * **Opaque.** It is not derived from `item_no`, `section`, `description` or
#     any other displayed field. Those are values the client's staff edit
#     freely, and a key made of editable fields re-attributes every claim
#     against a line the moment somebody fixes a typo in it.
#   * **Not positional.** An index would re-attribute every claim below any
#     inserted line — the same defect wearing a different hat.
#
# It exists because `item_no` cannot do this job and never could. In the
# client's own 97-line Sify schedule, 87 priced lines carry only 77 distinct
# item numbers: item numbers restart per section (item `4` is in both A and B),
# and section A carries item `17` **twice**, on a flexible sprinkler drop at
# Rs 1,800 and a 150 mm butterfly valve at Rs 14,572.50. Keying the over-claim
# guard on `item_no` collapsed those ten lines together, which both waved
# Rs 1,99,122.50 of over-claim through and blocked Rs 84,071.00 of legitimate
# claim. See `tests/test_boq_line_ids.py`.
#
# Uniqueness is required WITHIN one BOQ record only. Claims are always scoped to
# a parent BOQ, so a collision across records is harmless and there is
# deliberately no global registry to keep.
#
# Nothing outside the code ever needs to read it: it is not shown on the form,
# not printed on the document, and not part of any reference the client quotes
# back. `item_no` remains the display label everywhere it already appeared.
_LINE_ID_LEN = 12
_LINE_ID_RE = re.compile(r"^[0-9a-f]{12}$")


def _new_line_id() -> str:
    """A fresh opaque line key — 12 hex characters from uuid4."""
    return uuid.uuid4().hex[:_LINE_ID_LEN]


def _line_id(raw) -> str:
    """
    A posted line id, or "" if it is absent or malformed.

    "" means *mint one*. A malformed id is never echoed back and never
    trusted — it is treated exactly as a missing one, because a browser that
    sent something this shape does not match is a browser whose id we have no
    reason to believe.
    """
    if isinstance(raw, bool) or not isinstance(raw, (str, int)):
        return ""
    s = str(raw).strip().lower()
    return s if _LINE_ID_RE.match(s) else ""


def _num(raw, default: float = 0.0) -> float:
    """A number off the form. Blank or unparseable falls back, never raises."""
    if raw is None:
        return default
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return float(raw)
    s = str(raw).strip().replace(",", "")
    if not s:
        return default
    try:
        return float(s)
    except ValueError:
        return default


def _opt_num(raw):
    """
    A number that is allowed to be absent.

    Returns `None` for a blank cell **and for a literal "-"**. In the client's
    workbooks a "-" in a base-rate cell does not mean zero and is not an error:
    it means the rate was negotiated directly rather than escalated off the
    base schedule. Collapsing that to 0.0 would state that the material is
    free.
    """
    if raw is None:
        return None
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return float(raw)
    s = str(raw).strip().replace(",", "")
    if not s or s in ("-", "--", "—", "–"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


_BLANK_TEXT = ("", "-", "--", "—", "–")


class _NotANumber(Exception):
    """Text typed into a numeric box — the save's refusal, already worded."""


def typed_num(raw, pct: bool = False) -> tuple:
    """
    `(value, bad)` for one numeric box on the BOQ form (6 October 2026,
    CLIENT_CHANGES.md §0, forty-fifth block, A3).

    * Blank, `None` and a bare dash are `(None, False)` — **ABSENT, never 0**.
      The dash is the client's own "-": nothing written.
    * A number is `(value, False)` — thousands commas allowed, and on a
      percentage box (`pct`) a trailing "%", because people type "15%".
    * Anything else is `(None, True)`: **text typed into a numeric box**, which
      the save refuses, naming the line. It is the one thing about a line's
      figures that still may — a blank never does.

    ⚠ This replaced three readers on the save path, each of which turned a
      blank into a figure: `_num()` (blank and text → 0), `_esc_pct()` (a blank
      escalation beside a base rate → 0) and `_derived_rate()` (a blank unit
      rate beside a base → base × (1 + esc), filled in on the server). A blank
      rate now saves blank; the form's "suggests … use" link still offers the
      escalated figure, and a cost import still fills it on load (the
      thirty-ninth block's ruling, `bootCost()`).
    """
    if raw is None:
        return None, False
    if isinstance(raw, bool):
        return None, True
    if isinstance(raw, (int, float)):
        v = float(raw)
        return (v, False) if math.isfinite(v) else (None, True)
    s = str(raw).strip().replace(",", "")
    if pct and s.endswith("%"):
        s = s[:-1].strip()
    if s in _BLANK_TEXT:
        return None, False
    try:
        v = float(s)
    except ValueError:
        return None, True
    return (v, False) if math.isfinite(v) else (None, True)


# =============================================================================
# THE DISCOUNT AND THE NET RATE — 6 October 2026 (CLIENT_CHANGES.md §0,
# forty-fourth block, R3)
# =============================================================================
#
# A line may carry a discount per track — `supply_disc_pct` /
# `install_disc_pct`, a % from 0 to 100. **ABSENT means no discount**, and the
# key is written only when somebody typed a figure (0 included): a 0 nobody
# typed is a fact nobody stated. The model, per track:
#
#     unit rate   `supply_rate` — the LIST rate, stored as entered (§3 prop. 5)
#     net rate    round(unit × (100 − disc) / 100, 2) — what is BILLED
#     amount      quantity × net rate — what every total sums
#
# ⚠ **`net_rate()` is the ONE place a BOQ line is priced.** Every reader that
#   needs what a line is billed at goes through it — the save's amounts, the
#   printed Net Rate column, the editor's mirror (`_BOQ_JS` `netRate()`, held
#   in step by tests/test_boq_import_picker.py) and the RA bill's approved rate
#   (`ra.approved_rates()`). ABOUT.md §3 records the audit of every reader.
#
# ⚠ **Rounding: HALF UP, Excel's ROUND — from 6 October 2026, later** (the
#   §0 forty-fifth block, A8). The client's sheets are computed in Excel, and
#   its ROUND takes a figure to 15 significant digits and then rounds a half
#   AWAY from zero: 2.50 less 15% is 2.125 and nets to **2.13**, where
#   Python's `round()` (half to even on the binary value, the forty-fourth
#   block's rule) gave 2.12 and raised a false "does not match the sheet".
#   So: the product as a float, written to 15 significant digits, then
#   `Decimal.quantize(0.01, ROUND_HALF_UP)`. **Only the net rate changed** —
#   every other rounding in the app is as it was (ABOUT.md §7 gap 62 records
#   that the amount, quantity × rate, is still printed by `_inr()`'s own
#   rounding, which can differ from Excel's on an exact half). `_BOQ_JS`
#   `round2()` is the same rule in the browser; a Node test holds the two
#   equal, the exact halves included. Written as `unit × (100 − disc) / 100`
#   rather than `unit × (1 − disc/100)` because `100 − disc` is exact for
#   every discount anybody types.
#
# ⚠ **No discount, no arithmetic.** With the key absent — or a typed 0 — the
#   net rate IS the stored unit rate, unrounded, so a BOQ with no discount
#   prices exactly as it always did: every stored amount, every total and every
#   printed figure is byte-identical (the print goldens hold that).
#
# ⚠ **No unit rate, no net rate** (A4). A blank unit rate (`None`, an as-is
#   record) nets to `None` — not 0 — and a line with no net rate has no amount
#   and cannot be claimed on an RA bill (A6).

DISC_KEYS = {"supply": "supply_disc_pct", "install": "install_disc_pct"}

DISC_REFUSAL = "a discount must be a % from 0 to 100"


def _track(track: str) -> str:
    """"supply" or "install" — `ra.py`'s leg name "installation" accepted."""
    return "install" if str(track or "") in ("install", "installation") else "supply"


def disc_value(raw) -> tuple:
    """
    `(value, bad)` for a typed discount box.

    Blank, a dash and `None` are `(None, False)` — no discount. A number from 0
    to 100, with or without a trailing "%" (people type "10%"), is
    `(value, False)`. Anything else — text, a negative figure, more than 100 —
    is `(None, True)`: **refused on save**, never read as "no discount", because
    a discount silently dropped is a price silently raised.
    """
    if raw is None:
        return None, False
    if isinstance(raw, bool):
        return None, True
    if isinstance(raw, (int, float)):
        v = float(raw)
    else:
        s = str(raw).strip().replace(",", "")
        if s.endswith("%"):
            s = s[:-1].strip()
        if not s or s in ("-", "--", "—", "–"):
            return None, False
        try:
            v = float(s)
        except ValueError:
            return None, True
    if v != v or v in (float("inf"), float("-inf")) or v < 0 or v > 100:
        return None, True
    return v, False


def disc_of(line: dict, track: str):
    """The discount % a stored line carries on `track`, or None (none)."""
    if not isinstance(line, dict):
        return None
    v, bad = disc_value(line.get(DISC_KEYS[_track(track)]))
    return None if bad else v


def round_half_up(x: float, places: int = 2) -> float:
    """Excel's ROUND (A8): `x` to 15 significant digits, then a half rounds
    AWAY from zero. 2.125 → 2.13; 5.025 (5.02499… in binary) → 5.03."""
    q = Decimal(1).scaleb(-places)
    return float(Decimal(f"{float(x):.15g}").quantize(q, rounding=ROUND_HALF_UP))


def net_of(unit, disc):
    """The arithmetic alone: a unit rate less a discount %, to the paisa,
    HALF UP — or the unit rate itself, untouched, when there is no discount.
    No unit rate (`None`, a blank box) is no net rate: `None`."""
    unit, _bad = typed_num(unit)          # a stored float, or an editor string
    if unit is None:
        return None
    if disc is None or float(disc) == 0.0:
        return unit
    return round_half_up(unit * (100.0 - float(disc)) / 100.0)


def net_rate(line: dict, track: str):
    """
    What this line is BILLED at on `track` ("supply" | "install" |
    "installation") — its unit rate less its discount, or `None` when the line
    has no unit rate on that track (a blank, A4). **The one helper** — see the
    note above.
    """
    t = _track(track)
    return net_of((line or {}).get(f"{t}_rate"), disc_of(line, t))


def amount_of(qty, net):
    """A line's amount on one track (A4): quantity × net rate when BOTH are
    present, else `None` — never 0 for a blank. A 0 in either is 0."""
    if qty is None or net is None:
        return None
    return float(net) * float(qty)


def _paise_or_none(amount):
    """A line amount to the paisa, HALF UP — `None` (no amount, A4) stays
    `None` (31 Oct 2026, Part B)."""
    return None if amount is None else RO.paise(amount)


def grand_of(boq: dict) -> tuple:
    """
    `(total, round_off, grand)` — the schedule's TOTAL BASIC VALUE, and, on a
    BOQ whose "Round off to nearest rupee" tick is on, the whole-rupee grand
    total and the signed difference (31 Oct 2026, Part A — the GRAND TOTAL
    only; no line, section or leg is rounded).

    ⚠ **Derived from the lines, like every BOQ total** (§3, property 7) — the
    stored `round_off` is the record of what the save computed, and this is
    what the sheet prints, so the printed sheet cannot contradict its lines.
    ⚠ **A BOQ without `round_off_on` was never rounded and is not now**:
    `round_off` 0 and `grand == total`, and the print draws no row.
    """
    _sup, _ins, total = boq_totals(boq)
    if not RO.is_on(boq, legacy=False):
        return total, 0.0, total
    grand, ro = RO.apply(total, True)
    return total, ro, grand


def lines_without_cost(boq: dict) -> int:
    """
    How many priced lines carry NO base rate on a track they are billed on —
    their COST is not recorded (6 October 2026, the §0 forty-fourth block, R3).

    The base rate is the cost basis (§3); a line whose unit rate stands alone
    — R2 makes that normal — has a selling price and no cost. Anything that
    weighs revenue against cost must say so rather than read the missing cost
    as zero, which would show the whole selling price as margin. A track a
    line is not billed on (net rate 0) needs no cost.
    """
    n = 0
    for li in boq.get("line_items") or []:
        if not isinstance(li, dict) or li.get("is_header"):
            continue
        if any((net_rate(li, t) or 0.0) > 0 and li.get(f"{t}_base_rate") is None
               for t in ("supply", "install")):
            n += 1
    return n


def lines_not_priced(boq: dict) -> list:
    """
    The lines with NO unit rate on either track — both boxes left blank
    (6 October 2026, the §0 forty-fifth block, A6) — in schedule order, as
    `(section, item_no)`.

    Blank is a valid answer, not an error: such a line saves, prints a blank
    rate and a blank amount, and cannot be claimed on an RA bill until a
    revision gives it a rate. ⚠ **A rate of 0 is a rate** — priced at nil —
    and so is every 0 on a record saved before this date, where a 0 may have
    been a blank and cannot be told apart (`is_as_is()`): nothing is guessed.
    """
    return [(str(li.get("section") or ""), _item_no(li.get("item_no")))
            for li in boq.get("line_items") or []
            if isinstance(li, dict) and not li.get("is_header")
            and li.get("supply_rate") is None and li.get("install_rate") is None]


def lines_without_qty(boq: dict) -> list:
    """The lines whose quantity was left blank (`total_qty` absent, A3), as
    `(section, item_no)`. A typed 0 is a quantity."""
    return [(str(li.get("section") or ""), _item_no(li.get("item_no")))
            for li in boq.get("line_items") or []
            if isinstance(li, dict) and not li.get("is_header")
            and li.get("total_qty") is None]


def lines_without_amount(boq: dict, code: str = None) -> int:
    """
    How many lines carry NO amount on EITHER track — a blank quantity, or no
    rate on any track — and so add nothing to any total (A4). `code` limits
    it to one section. A supply-only line has a supply amount and is not
    counted: it is in the total it belongs to. Every line of a record saved
    before 6 October 2026 has a figure (`0.0` for a blank), so this is 0 there.
    """
    return sum(1 for li in boq.get("line_items") or []
               if isinstance(li, dict) and not li.get("is_header")
               and (code is None or li.get("section") == code)
               and li.get("supply_amount") is None and li.get("install_amount") is None)


def blank_summary(n_rate: int, n_qty: int) -> str:
    """The quiet screen-only note (A3): "N lines have no rate, M lines have no
    quantity" — either half left out at 0, and "" when both are. Plain text."""
    bits = []
    if n_rate:
        bits.append(f"{n_rate} line{'s have' if n_rate != 1 else ' has'} no rate")
    if n_qty:
        bits.append(f"{n_qty} line{'s have' if n_qty != 1 else ' has'} no quantity")
    return ", ".join(bits)


def excludes_note(n: int) -> str:
    """A4's words for a total that skipped lines, or ""."""
    return (f"excludes {n} line{'s' if n != 1 else ''} with no amount" if n else "")


def any_discount(boq: dict, track: str) -> bool:
    """Does any line of this BOQ carry a discount on `track`? Decides whether
    the sheet draws that track's Disc % and Net Rate columns at all. A typed 0
    is no discount: it changes no figure, so it earns no column."""
    return any(isinstance(li, dict) and not li.get("is_header")
               and (disc_of(li, track) or 0.0) > 0
               for li in boq.get("line_items") or [])


# =============================================================================
# HELPERS — the record
# =============================================================================

def _json_for_script(obj) -> str:
    """
    JSON safe to embed in a <script> block.

    `json.dumps` does not escape `<`, and a spec clause containing the seven
    characters `</script>` therefore CLOSES the script element early — every
    byte after it is parsed as HTML, which is script injection through a field
    a user is invited to paste a specification into. This page embeds 56
    clauses, the whole address book and the entire editor model, so it happens
    three times over.

    `<` and friends are ordinary JSON string escapes: the browser decodes
    them back to the original characters, so nothing about the data changes —
    only its spelling on the wire. `ensure_ascii` (on by default) has already
    escaped U+2028/U+2029, the other pair that terminates a JS line.

    ⚠ The same pattern is used by `quotation._product_catalog_json()` and by
      every `json.dumps(picker_payload())` in the app. They are untouched here
      because the quotation chain is live — recorded in ABOUT.md §7.
    """
    # The body moved to `pipeline.json_for_script()` when `quotation.py` needed
    # the same fix and could not import this module (ABOUT.md §2b: the arrow
    # runs boq -> quotation). Byte-for-byte the same three replacements; this
    # name is kept because comments here and ABOUT.md §7 gap 9e cite it.
    return P.json_for_script(obj)


def _sel_keep(name: str, options, default: str, current=None) -> str:
    """
    A dropdown that never silently rewrites a value it does not recognise.

    `quotation._sel_opts()` marks an option selected only on an exact match, so
    a stored value absent from the list renders as "nothing selected" and the
    browser then posts the FIRST option. On this form that is not theoretical:
    the Sify schedule's payment terms are "Material Payment 50% Advance & 50%
    After Delivery Or as per OEM Conditions." — the client's own wording, and
    not one of `quotation._PAY_TERMS`. Loading the demo through `_sel_opts`
    would quietly change it to "100% Against Proforma Invoice".

    So an unrecognised value is prepended and kept selected, exactly as
    `proforma._sel_keep()` does for the same reason one document further along.

    ⚠ This duplicates that function. `boq.py` may not import `proforma.py`
    (§3.4), and the shared home is `quotation.py`, which both may import — move
    it there the next time that file is open, and delete both copies.
    """
    cur = current if current is not None else default
    opts = list(options)
    if cur and cur not in opts:
        opts = [cur] + opts
    inner = "".join(
        f'<option{" selected" if o == cur else ""}>{P.esc(o)}</option>'
        for o in opts
    )
    return f'<select id="{name}" name="{name}">{inner}</select>'


def _sections_of(boq: dict) -> list:
    return boq.get("sections") or []


def _areas_of(boq: dict, code: str) -> list:
    for s in _sections_of(boq):
        if s.get("code") == code:
            return list(s.get("areas") or [])
    return []


def _lines_of(boq: dict, code: str) -> list:
    return [li for li in boq.get("line_items", []) if li.get("section") == code]


# =============================================================================
# THE PARENT RULE — which line a child belongs to (30 September 2026)
# =============================================================================
#
# The parent of a line is the line in the SAME SECTION whose `item_no` equals
# the line's `parent_item_no`. Item numbers restart in every section (ABOUT.md
# §3), so a match on the number alone puts C 3.a under A's item 3. Where more
# than one line in the section carries the number — the client's own sheets
# repeat numbers — the NEAREST ONE ABOVE the child wins, because a schedule is
# read top-down and a child is written under its parent; with none above, the
# nearest below.
#
# ⚠ This is the ONE resolver. `boqpick.families()` and `picked_lines()`,
#   `ra._families()` and `/ra/print`'s header lookup all read it, and `_BOQ_JS`'s
#   `parentIndexAll()` is the same rule in the browser, kept in step by
#   tests/test_boq_child_context.py. A reader that matches on its own is how
#   two screens come to disagree about what a child line is part of.

def parent_index(lines: list) -> list:
    """
    The parent of every line, by position — aligned with `lines`:

      None  the line names no parent (`parent_item_no` blank)
      -1    it names one and no line in its section carries that number
      j     the index of its parent in `lines`

    The parent may be any line, header or priced. Readers that only care about
    specification families (the fold, the header row on a print) check
    `is_header` on the answer themselves.
    """
    by_key = {}
    for j, li in enumerate(lines):
        if not isinstance(li, dict):
            continue
        ino = _item_no(li.get("item_no"))
        if ino:
            by_key.setdefault((str(li.get("section") or ""), ino), []).append(j)
    out = []
    for i, li in enumerate(lines):
        if not isinstance(li, dict):
            out.append(None)
            continue
        p = _item_no(li.get("parent_item_no"))
        if not p:
            out.append(None)
            continue
        above = below = -1
        for j in by_key.get((str(li.get("section") or ""), p), ()):
            if j < i:
                above = j
            elif j > i and below < 0:
                below = j
        out.append(above if above >= 0 else below)
    return out


_LUMP_UNITS = {"ls", "lumpsum", "lot", "lots", "job", "jobs"}
_PCT_CHARGE = re.compile(r"@\s*\d+(?:\.\d+)?\s*%")


def library_payload(boq: dict) -> list:
    """
    A BOQ as CLAUSES for the Specification library — `spec.learn_from_clauses()`
    (31 October 2026, CLIENT_CHANGES.md §0 sixty-first block).

    One clause per specification header, carrying the sizes under it
    (`header_of()`, THE parent rule), and one clause per stand-alone line. A
    header with nothing learnable under it is skipped — a clause is not a thing
    anybody buys. ⚠ **Installation-only lines are left out** (a positive
    installation rate and no supply rate is labour), the rule `buypick.py`
    applies to the purchase order. Rates are the line's BASE rates — the cost
    basis (§3) — never its escalated selling rate.
    """
    lines = [li for li in (boq.get("line_items") or []) if isinstance(li, dict)]
    parents = header_of(lines)

    def _learnable(li):
        if li.get("is_header"):
            return False
        sup, ins = net_rate(li, "supply"), net_rate(li, "install")
        if (sup is None or sup <= 0) and (ins is not None and ins > 0):
            return False
        desc = " ".join(str(li.get("description") or "").split())
        # ⚠ Lump-sum scopes and percentage charges are not things to pick
        #   (31 Oct 2026, from the first prod dry run): a unit of LS / Lot /
        #   Job ("Design in BIM", "Fire NOC", "as per DBR"), or a line that
        #   charges "@ 20%" of a schedule's own total. Not learned.
        unit = re.sub(r"[\s.]", "", str(li.get("unit") or "")).lower()
        if unit in _LUMP_UNITS or _PCT_CHARGE.search(desc):
            return False
        return bool(desc)

    def _variant(li, label):
        return {"label": label, "unit": str(li.get("unit") or ""),
                "s_base": li.get("supply_base_rate"),
                "i_base": li.get("install_base_rate")}

    def _tax(li):
        return {"supply_hsn": str(li.get("supply_hsn") or ""),
                "install_sac": str(li.get("install_sac") or ""),
                "supply_gst_rate": li.get("supply_gst_rate"),
                "install_gst_rate": li.get("install_gst_rate")}

    families: dict = {}
    order = []
    for i, li in enumerate(lines):
        if li.get("is_header"):
            families.setdefault(i, [])
            order.append(("h", i))
        elif i in parents:
            families.setdefault(parents[i], []).append(i)
        else:
            order.append(("s", i))

    clauses = []
    for kind, i in order:
        if kind == "h":
            kids = [k for k in families.get(i, []) if _learnable(lines[k])]
            if not kids:
                continue
            first = lines[kids[0]]
            clauses.append({
                "spec_text": str(lines[i].get("description") or "").strip(),
                **_tax(first),
                "variants": [_variant(lines[k], " ".join(str(lines[k].get("description")
                                                             or "").split()))
                             for k in kids],
            })
        else:
            li = lines[i]
            if not _learnable(li):
                continue
            clauses.append({
                "spec_text": str(li.get("description") or "").strip(),
                **_tax(li),
                "variants": [_variant(li, "")],
            })
    return clauses


def learn_into_library(boq: dict) -> dict:
    """
    Add a just-saved BOQ's items to the Specification library. ⚠ **Never
    blocks the BOQ**: any failure here is caught and reported, and the BOQ the
    user just saved stands exactly as saved.
    """
    from spec import learn_from_clauses
    try:
        return learn_from_clauses(library_payload(boq), boq_ref=str(boq.get("ref") or ""))
    except Exception as exc:                      # pragma: no cover — defensive
        print(f"  !! BOQ {boq.get('ref')}: library learning failed — "
              f"{type(exc).__name__}: {exc}")
        return {}


def header_of(lines: list) -> dict:
    """
    `{child index: header index}` — every line whose parent, by the rule above,
    is a SPECIFICATION HEADER. The fold and the printed header row are built
    from this; a child whose parent is a priced line has no family to fold into.
    """
    parents = parent_index(lines)
    return {i: p for i, p in enumerate(parents)
            if p is not None and p >= 0 and lines[p].get("is_header")}


def section_totals(boq: dict, code: str) -> tuple:
    """
    (supply, installation) for one section — COMPUTED, never stored.

    A stored section subtotal is a second copy of a figure that is already
    implied by the lines, and the two disagree the first time a line is edited.
    The record stores only the BOQ-level trio (§4.3), and even those are
    recomputed here for the document so the printed sheet cannot contradict its
    own lines.

    ⚠ **Present amounts only** (6 October 2026, A4): a line with no amount — a
    blank quantity or a blank rate — adds nothing, by the `or 0.0` below. The
    screen says how many it skipped (`lines_without_amount()`); the print does
    not.
    """
    supply = install = 0.0
    for li in _lines_of(boq, code):
        if li.get("is_header"):
            continue
        supply  += float(li.get("supply_amount") or 0.0)
        install += float(li.get("install_amount") or 0.0)
    return supply, install


def boq_totals(boq: dict) -> tuple:
    """(supply, installation, subtotal) across every section."""
    supply = install = 0.0
    for s in _sections_of(boq):
        sup, ins = section_totals(boq, s.get("code"))
        supply  += sup
        install += ins
    return supply, install, supply + install


def _any_escalation(boq: dict, key: str) -> bool:
    """Does any line in this BOQ actually carry an escalation on this track?"""
    return any(float(li.get(key) or 0.0) != 0.0
               for li in boq.get("line_items", []))


# =============================================================================
# SEED
# =============================================================================

def _seed_line(row: dict, sections_by_code: dict) -> dict:
    """
    One `demo_data.BOQ_LINES` entry as a §4.2 line item.

    The seed table names a spec and, for a size family, a variant — so the
    demo BOQ is built along the same path a user takes through the picker
    rather than by a private back door. The description comes from the library
    (`spec_text` for a header or an unsized line, the variant label for a
    child) and is **copied**, which is what a real line does too.

    The rates come off the seed table, not off the spec, and that is
    deliberate: twelve lines in this schedule differ from
    base x (1 + escalation) for a documented commercial reason. Re-deriving
    them from the library defaults would quietly erase those decisions and the
    subtotals would stop matching the client's sheet.
    """
    spec = spec_by_code(row["spec"])
    code = row["section"]

    if row.get("header"):
        return {
            # Deterministic, from the generator — see demo_data's line_id note.
            # A regenerated seed must produce the same ids or a re-seed would
            # orphan every claim raised against the demo BOQ.
            "line_id":        _line_id(row.get("line_id")) or _new_line_id(),
            "item_no":        _item_no(row["item_no"]),
            "parent_item_no": "",
            "section":        code,
            "is_header":      True,
            "description":    spec["spec_text"] if spec else "",
            "remark":         "",
            "unit":           "",
            "area_qty":       {},
            "total_qty":      0.0,
            "supply_base_rate": None, "supply_escalation_pct": 0.0,
            "supply_rate": 0.0, "supply_amount": 0.0,
            "supply_hsn": "", "supply_gst_rate": 0.0,
            "install_base_rate": None, "install_escalation_pct": 0.0,
            "install_rate": 0.0, "install_amount": 0.0,
            "install_sac": "", "install_gst_rate": 0.0,
        }

    variant = variant_of(spec, row["variant"]) if spec else None
    # A child of a size family is described by its variant label; a standalone
    # line by the clause itself. That is exactly what the picker does.
    description = (row["variant"] or "").strip()
    if not description:
        description = spec["spec_text"] if spec else ""

    qty = float(row.get("total_qty") or 0.0)
    s_rate = float(row.get("s_rate") or 0.0)
    i_rate = float(row.get("i_rate") or 0.0)

    return {
        "line_id":        _line_id(row.get("line_id")) or _new_line_id(),
        "item_no":        _item_no(row["item_no"]),
        "parent_item_no": _item_no(row.get("parent") or ""),
        "section":        code,
        "is_header":      False,
        "description":    description,
        "remark":         row.get("remark") or "",
        "unit":           (variant or {}).get("unit", ""),
        # Only areas the section actually declares, and only where the sheet
        # carried a figure — a blank cell means the item is not on that floor.
        "area_qty":       {k: float(v) for k, v in (row.get("areas") or {}).items()
                           if k in sections_by_code.get(code, [])},
        "total_qty":      qty,

        "supply_base_rate":      row.get("s_base"),
        "supply_escalation_pct": float(row.get("s_pct") or 0.0),
        "supply_rate":           s_rate,
        "supply_amount":         s_rate * qty,
        "supply_hsn":            (spec or {}).get("supply_hsn", ""),
        "supply_gst_rate":       float((spec or {}).get("supply_gst_rate") or DEFAULT_GST_RATE),

        "install_base_rate":      row.get("i_base"),
        "install_escalation_pct": float(row.get("i_pct") or 0.0),
        "install_rate":           i_rate,
        "install_amount":         i_rate * qty,
        "install_sac":            (spec or {}).get("install_sac", ""),
        "install_gst_rate":       float((spec or {}).get("install_gst_rate") or DEFAULT_GST_RATE),
    }


def ensure_demo_boq() -> None:
    """
    Seed one complete BOQ on first call; a no-op afterwards.

    This is the Sify Bangalore schedule — three sections, 97 lines, the area
    breakdown each section actually declares — generated from the client's own
    workbook. It exists so the system can be shown working without anybody
    typing 120 lines first, and so every downstream phase has something real to
    run against.

    Guarded by `STORE["_boq_seeded"]`, which is deliberately **not persisted**:
    dropping the database and restarting refills it. The record carries a fixed
    UUID, so re-running never produces a second copy and a BOQ the user has
    since edited is left alone.

    It depends on the library, so `ensure_demo_specs()` runs first — the lines
    are built from specs by code, the same path the picker takes.

    ⚠ **GATED BY `SAMRUDDHI_DEMO_DATA`, WHICH DEFAULTS TO OFF** (25 September
      2026, ABOUT.md §7 gap 35). This is the single worst record to find on a
      client's server: a **97-line, ₹91.9 lakh priced schedule headed with
      another company's name** — project "Sify Bangalore", account "Prudent
      Teqtis Pvt Ltd". `auth.demo_data_on()` is the one reader, imported in
      the function body exactly as `purchase._catalogue_hidden()` reaches the
      catalogue switch.

      ⚠ **`ensure_demo_specs()` is NOT gated with it, must not be, and runs
      ABOVE the return.** The spec library is a **genuine default** — it is
      what the BOQ picker and, since 12 September, the quotation picker are
      written from, so an empty library is an empty picker on a fresh install.
      Five `boq.py` routes reach the library **only** through this function,
      so seeding it after the flag check would leave the picker empty on
      exactly the install this flag is for. The one line of ordering is the
      whole of that.
    """
    import auth

    ensure_demo_specs()
    if not auth.demo_data_on():
        return
    if STORE.get("_boq_seeded"):
        return

    bid = DD.BOQ_META["id"]
    if bid in STORE["boqs"]:
        STORE["_boq_seeded"] = True
        return

    sections = [dict(s, areas=list(s["areas"])) for s in DD.BOQ_SECTIONS]
    areas_by_code = {s["code"]: s["areas"] for s in sections}

    boq = {
        **DD.BOQ_META,
        "to": "\n".join(x for x in [
            DD.BOQ_META.get("account_name"),
            ", ".join(y for y in [DD.BOQ_META.get("bill_city"),
                                  DD.BOQ_META.get("bill_state")] if y),
        ] if x),
        "ship_same": False,
        "ship_acct_name": DD.BOQ_META.get("project_name", ""),
        "ship_addr": DD.BOQ_META.get("site_location", ""),
        "ship_city": DD.BOQ_META.get("bill_city", ""),
        "ship_state": DD.BOQ_META.get("bill_state", ""),
        "ship_pin": "",
        "sections":   sections,
        "line_items": [_seed_line(r, areas_by_code) for r in DD.BOQ_LINES],
        "supply_subtotal": 0.0, "install_subtotal": 0.0, "subtotal": 0.0,
        "company_branch": "", "auth_signatory": "",
    }

    # Computed from the lines by the same helper the document uses, so the
    # stored trio cannot disagree with what prints.
    sup, ins, tot = boq_totals(boq)
    boq["supply_subtotal"], boq["install_subtotal"], boq["subtotal"] = sup, ins, tot

    STORE["boqs"][bid] = boq
    STORE["_boq_seeded"] = True


def backfill_line_ids(store: dict = None) -> dict:
    """
    Mint `line_id` on every BOQ line that predates the field. One-time, explicit.

    Returns `{"boqs", "lines", "claims_without_ids"}` — records touched, lines
    filled, and RA claim rows that carry no `line_id` and therefore match
    nothing.

    **Explicit and idempotent, not lazy-on-read.** A lazy mint would hand out a
    different id every time a record was loaded without being saved, which is
    the one behaviour that would be worse than no id at all. Run this once;
    running it again fills nothing and reports zero.

    It only ever fills a **blank**. An id already on a line is never replaced —
    that id may already have claims matched against it, and reissuing it is
    exactly the orphaning this whole change exists to prevent. Uniqueness is
    enforced within each record, so a record that somehow carries the same id
    twice gets the duplicate re-minted.

    ⚠ **It cannot repair RA claims that predate the field**, and deliberately
    does not try. Matching an existing claim back to a line would have to go
    through `item_no` — and `item_no` is ambiguous on exactly the lines that
    matter (the client's section A carries item `17` twice), so a guess would
    silently attach a claim to the wrong item at the wrong rate. Those rows are
    counted and reported instead. At the time this migration was written there
    were **zero** RA bills in existence — there is no route that creates one
    yet — so the count is expected to be 0 and a non-zero answer means someone
    needs to look before trusting the guard.
    """
    store = store if store is not None else STORE
    touched_boqs = 0
    filled = 0

    for boq in (store.get("boqs") or {}).values():
        seen = set()
        touched_here = False
        for li in boq.get("line_items") or []:
            if not isinstance(li, dict):
                continue
            lid = _line_id(li.get("line_id"))
            if not lid or lid in seen:
                lid = _new_line_id()
                while lid in seen:
                    lid = _new_line_id()
                li["line_id"] = lid
                filled += 1
                touched_here = True
            seen.add(lid)
        if touched_here:
            touched_boqs += 1

    orphan_claims = 0
    for bill in (store.get("ra_bills") or {}).values():
        for c in bill.get("claims") or []:
            if not _line_id(c.get("line_id")):
                orphan_claims += 1

    return {"boqs": touched_boqs, "lines": filled,
            "claims_without_ids": orphan_claims}


# =============================================================================
# REVISIONS — carrying ids forward, and what a revision may not remove
# =============================================================================

def revision_blockers(prev_lines: list, new_lines: list,
                      claims_by_line_id: dict) -> list:
    """
    Lines a revision would delete that already carry RA claims. Empty is a pass.

    A revision creates a **new BOQ record** and posts the previous revision's
    lines with their ids, so a surviving line keeps its id by the ordinary
    `_clean_lines()` round trip and a genuinely new line mints one. That is the
    whole point of the identifier: an RA bill raised against revision 1 still
    matches its lines after revision 2, even if every item number moved.

    What needs a guard is **deletion**. Dropping a line that has been claimed
    against leaves a claim with no approved quantity behind it — the balance
    arithmetic has nothing to hold, and a bill already submitted to the main
    contractor becomes unbacked. If the work genuinely is not happening, the
    correction belongs in a claim, not in the schedule the claim was measured
    against. Deleting an **unclaimed** line stays free.

    Pure by design, and that is an import-direction decision rather than a
    stylistic one: `claims_by_line_id` is passed in ({line_id: [ra_no, …]},
    which `ra.claims_by_line_id()` builds) because **boq.py must never import
    ra.py** (ABOUT.md §2b). The revision route, when it is built, reads
    `STORE["ra_bills"]` directly — the same one-way trick `view_boq()` already
    uses for the RA chips.
    """
    surviving = {_line_id(li.get("line_id")) for li in new_lines or []}
    surviving.discard("")

    out = []
    for li in prev_lines or []:
        lid = _line_id(li.get("line_id"))
        if not lid or lid in surviving:
            continue
        ra_nos = claims_by_line_id.get(lid) or []
        if not ra_nos:
            continue                       # unclaimed: deleting it is free
        out.append({"line_id": lid,
                    "item_no": _item_no(li.get("item_no")),
                    "section": str(li.get("section") or ""),
                    "description": str(li.get("description") or ""),
                    "ra_nos": sorted(ra_nos)})
    return out





def boq_identity(boq: dict) -> tuple:
    """
    What makes two BOQ records the same PROJECT for the same PARTY.

    `(project_name, account_name)`, both normalised. It is a **text** match
    because the record carries no foreign key to either: the address picker
    writes `account_name` and the `bill_*` block onto the BOQ as plain strings
    and there is no `customer_id` to key on.

    Why this pair and nothing else:

    - **`account_name` alone is too broad.** One main contractor runs many
      sites at once, so every Prudent Teqtis schedule would be offered as a
      predecessor for an unrelated project.
    - **`project_name` alone is too loose the other way.** "Tower B" is not a
      unique thing in the world; it is only a project when it belongs to
      somebody.
    - **`site_location` is deliberately excluded.** It is the field most likely
      to be typed differently between revisions — "Bangalore" against
      "Bangalore, Karnataka" — and it discriminates nothing the pair above does
      not already.
    - **`bill_gstin` is deliberately excluded.** It is optional and it is blank
      on the seeded BOQ (ABOUT.md §7 gap 16), so keying on it would offer no
      candidate at all in precisely the case a demo runs.

    Normalising case and internal whitespace is what makes it survive the
    realistic failure, which is the same name re-typed slightly differently.
    """
    return (P.norm_name(boq.get("project_name")),
            P.norm_name(boq.get("account_name")))


def superseded_ids() -> set:
    """Every BOQ id that some other BOQ already claims to supersede."""
    return {str(b.get("supersedes") or "")
            for b in (STORE.get("boqs") or {}).values()
            if str(b.get("supersedes") or "")}


def revision_candidates(project_name=None, account_name=None) -> list:
    """
    `[(id, boq)]` a new BOQ may legitimately supersede — latest revision first.

    Two filters, and both matter:

    1. **Same project and party**, when one is given — see `boq_identity()`.
       Passing neither returns every eligible BOQ, which is what a blank create
       form has to render: it does not yet know whose project this is, and the
       POST is where the match is actually enforced.
    2. **Not already superseded.** A second revision claiming the same parent
       forks the chain, and `ra.revision_chain()` says plainly that a fork
       "should not happen" — it orders the descendants deterministically rather
       than resolving them, because there is no right answer. Cheap to refuse
       here; impossible to unpick afterwards.

    Ordered by `rev_no` then date, descending, so the tip of a chain is the
    first thing offered.
    """
    want = None
    if project_name is not None or account_name is not None:
        want = (P.norm_name(project_name), P.norm_name(account_name))

    blocked = superseded_ids()
    rows = []
    for bid, b in (STORE.get("boqs") or {}).items():
        if bid in blocked:
            continue
        if want is not None and boq_identity(b) != want:
            continue
        rows.append((bid, b))

    rows.sort(key=lambda kv: (int(_num(kv[1].get("rev_no"), 0)),
                              str(kv[1].get("date") or ""),
                              str(kv[1].get("ref") or "")),
              reverse=True)
    return rows


def _ancestor_ids(boq_id: str) -> set:
    """
    `boq_id` and every revision behind it, walking `supersedes` back to the root.

    **Backward only, and that is sufficient rather than lazy.** `ra.revision_chain()`
    walks both ways because it is asked about an arbitrary member of an existing
    chain. This is only ever asked about the record a NEW revision is about to
    supersede, and `revision_candidates()` refuses anything already superseded —
    so the id handed here is the tip, and forward has nothing in it.

    Carries a seen-set for the same reason `revision_chain()` does: a
    `supersedes` cycle is not reachable through any route that exists, and a
    hand-edited record still must not hang the create form.
    """
    boqs = STORE.get("boqs") or {}
    out, cur = set(), str(boq_id or "")
    while cur and cur in boqs and cur not in out:
        out.add(cur)
        cur = str((boqs.get(cur) or {}).get("supersedes") or "")
    return out


def claims_against_chain(boq_id: str) -> dict:
    """
    `{line_id: [ra_no, …]}` over every RA bill raised against this chain.

    The map `revision_blockers()` takes. It is built **here**, reading
    `STORE["ra_bills"]` directly, because **boq.py may never import ra.py**
    (ABOUT.md §2b) — the same one-way trick `view_boq()` already uses to render
    the RA chips, and exactly what §5 said the revision route would do when it
    was built.

    It agrees with `ra.claims_by_line_id()` by construction: same key, same
    zero-quantity skip, same chain. `tests/test_boq_revisions.py` asserts the
    two return the same thing on a real chain, so the duplication cannot drift
    silently.
    """
    ids = _ancestor_ids(boq_id)
    if not ids:
        return {}

    out = {}
    for bill in (STORE.get("ra_bills") or {}).values():
        if str(bill.get("boq_id") or "") not in ids:
            continue
        ra_no = int(_num(bill.get("ra_no"), 0))
        for c in bill.get("claims") or []:
            lid = _line_id(c.get("line_id"))
            if not lid or float(_num(c.get("qty"), 0.0)) <= 0:
                continue
            out.setdefault(lid, [])
            if ra_no not in out[lid]:
                out[lid].append(ra_no)
    return out


def revision_blocker_message(v: dict) -> str:
    """One blocked deletion, in words the person revising it can act on."""
    bills = ", ".join(f"RA{n}" for n in v["ra_nos"])
    plural = "bills" if len(v["ra_nos"]) != 1 else "bill"
    return (f"Item {v['item_no']} (section {v['section']}) cannot be removed — "
            f"it has already been claimed on {plural} {bills}. Reduce its "
            f"quantity instead, or correct the position in the next claim.")


# =============================================================================
# THE PRINTED BOQ — stylesheet
# =============================================================================
#
# A plain string, not an f-string, so its CSS braces are written once. Only the
# HTML below needs doubling. `DASH_STYLES` established this and it is worth
# copying for any block this size.
#
# ── WHY THIS SHEET PRINTS LANDSCAPE ──────────────────────────────────────────
# The fixed columns — Sr, Total Qty, Unit, base rate, escalation, supply rate,
# supply amount, install base, install rate, install amount — come to ~167mm
# before a single area column or a single character of description. A4 portrait
# gives 192mm of printable width against the app's 9mm side margins. Two area
# columns take it to 195mm, which is already over, and the description column
# is the one that has to hold ~1500 characters of specification.
#
# The alternative was dropping the area breakdown to fit portrait. That is
# worse: the area columns are the only place `total_qty` is substantiated, and
# `sum(area_qty) == total_qty` is the reconciliation the importer exists to
# run. A sheet that cannot be checked against the workbook it came from is not
# a document, it is a summary. Landscape also scales — the column count is a
# property of the *section*, and a project with five floors would break any
# portrait layout tuned for two.
#
# Everything here is an override layered after VIEW_DOC_STYLES, never an edit
# to it: the quotation, PI, TI and PO sheets are untouched and still portrait.
#
# ⚠ Forced on a desktop browser only. A phone's print service picks the paper
# itself and Chrome for Android scales the landscape page box onto it — see
# BOQ_DOC_STYLES below, which is where the sheet learns to fit a portrait page.
# =============================================================================

BOQ_STYLES = """
<style>
  /* ── Landscape ─────────────────────────────────────────────────────────
     Later @page rule of equal specificity wins, so this replaces the
     `size:A4 portrait` in VIEW_DOC_STYLES for this page only. */
  @media print {
    @page { size:A4 landscape; margin:9mm 8mm 8mm; }
  }
  .boq-outer { max-width:297mm; }

  /* ── Screen furniture ──────────────────────────────────────────────── */
  .boq-panel {
    background:var(--surface); border:1px solid var(--border);
    border-radius:var(--radius); padding:1.3rem 1.5rem;
    box-shadow:var(--shadow-sm); margin-bottom:1.4rem;
  }
  .bp-head {
    display:flex; align-items:flex-start; justify-content:space-between;
    gap:1rem; flex-wrap:wrap; margin-bottom:1rem;
    padding-bottom:.8rem; border-bottom:1px solid var(--border);
  }
  .bp-title { font-size:.73rem; font-weight:700; text-transform:uppercase;
              letter-spacing:.09em; color:var(--brand); }
  .bp-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:1rem; }
  .bp-cell { min-width:0; }
  .bp-lbl  { font-size:.7rem; font-weight:700; text-transform:uppercase;
             letter-spacing:.06em; color:var(--muted); }
  .bp-val  { font-size:1.15rem; font-weight:700; margin-top:.2rem; }
  .bp-sub  { font-size:.75rem; color:var(--muted); margin-top:.15rem; }

  /* Running Account bills raised against this BOQ. Mirrors .pi-strip on the
     quotation deal panel — same shape, same purpose, one chain over. */
  .ra-block { margin-top:1.1rem; padding-top:.9rem; border-top:1px dashed var(--border); }
  .ra-lbl   { font-size:.7rem; font-weight:700; text-transform:uppercase;
              letter-spacing:.06em; color:var(--muted); }
  .ra-strip { display:flex; flex-wrap:wrap; gap:.45rem; margin-top:.5rem; }
  .ra-chip  {
    font-size:.75rem; font-weight:600; color:var(--navy); background:#eef2ff;
    border:1px solid #c7d2fe; border-radius:999px; padding:.25rem .7rem;
    text-decoration:none;
  }
  .ra-chip:hover { background:#e0e7ff; }

  /* ── The document ──────────────────────────────────────────────────── */
  .boq-doc .doc-sub-boq {
    text-align:center; font-size:var(--fs-sm); color:var(--doc-soft);
    padding:2px 0 3px; border-bottom:var(--rule-box);
  }

  /* One table per section. Each carries its own column heads because the area
     columns are a property of the section, not of the BOQ — a single table
     whose column count changes halfway down is not a table. */
  .sec-block { margin-top:4mm; }
  .sec-block:first-of-type { margin-top:0; }

  .sec-head {
    border:var(--rule-box); border-bottom:none;
    padding:3px 5px; font-weight:700; font-size:var(--fs-md);
  }
  .sec-code { display:inline-block; min-width:7mm; }

  .boq-table {
    width:100%; border-collapse:collapse; table-layout:fixed;
    font-size:var(--fs-xs);
  }
  /* Every property the document cares about is declared, never inherited:
     BASE_STYLES and QUOTATION_STYLES both ship bare `th`/`td` rules and load
     either side of this sheet. Omitting one is how the heads silently come out
     uppercase and grey. */
  .boq-table th {
    background:#c9c9c9; border:var(--rule); padding:2px 3px;
    font-weight:700; text-align:center;
    font-family:inherit; font-size:var(--fs-xs); color:var(--doc-ink);
    text-transform:none; letter-spacing:normal; white-space:normal;
    vertical-align:middle;
  }
  .boq-table td {
    border:var(--rule); padding:2px 3px; vertical-align:top;
    font-family:inherit; font-size:var(--fs-xs); color:var(--doc-ink);
    text-transform:none; letter-spacing:normal;
  }

  .b-sno   { width:12mm; text-align:center; }
  .b-desc  { text-align:left; overflow-wrap:break-word; }
  .b-area  { width:14mm; text-align:right; font-variant-numeric:tabular-nums; }
  .b-qty   { width:15mm; text-align:right; font-variant-numeric:tabular-nums; }
  .b-unit  { width:13mm; text-align:center; }
  .b-base  { width:16mm; text-align:right; font-variant-numeric:tabular-nums; }
  .b-esc   { width:11mm; text-align:center; }
  .b-rate  { width:18mm; text-align:right; font-variant-numeric:tabular-nums; }
  .b-amt   { width:24mm; text-align:right; font-variant-numeric:tabular-nums; }

  /* Hierarchy by weight and indent, never by fill — it has to survive a
     printer with background graphics switched off. */
  .row-spec .b-desc { font-weight:700; }
  .b-child          { padding-left:8px; }

  .row-secsum td {
    font-weight:700; font-size:var(--fs-sm);
    border-top:var(--rule-box); border-bottom:var(--rule-box);
  }
  .secsum-lbl { text-align:right; }

  .boq-grand { margin-top:4mm; border:var(--rule-box); }
  .boq-grand table { width:100%; border-collapse:collapse; }
  .boq-grand td {
    border:none; padding:3px 5px; font-weight:700; font-size:var(--fs-md);
    font-family:inherit; color:var(--doc-ink); text-transform:none;
  }
  .bg-lbl { text-align:right; }
  .bg-amt { width:24mm; text-align:right; font-variant-numeric:tabular-nums; }
  .bg-tag { width:26mm; text-align:center; font-size:var(--fs-sm); font-weight:400; }

  .boq-words { border-top:var(--rule); padding:3px 5px; font-weight:700;
               font-size:var(--fs-sm); }
  .boq-taxnote { padding:3px 5px; font-size:var(--fs-sm); font-weight:700; }

  @media print {
    /* Repeat the column heads of every section table on page 2+. Without this
       a 120-line BOQ has three pages of unlabelled numbers. */
    .boq-table > thead { display:table-header-group; }
    .boq-table th { -webkit-print-color-adjust:exact; print-color-adjust:exact; }
    .boq-table tr, .sec-head, .boq-grand { break-inside:avoid; page-break-inside:avoid; }
    .sec-head { break-after:avoid; page-break-after:avoid; }
    .boq-outer { max-width:none; }
  }

  /* MUST stay scoped to `screen`. A4 landscape at 96dpi is ~1123px, so an
     unscoped max-width breakpoint would fire on paper and print the phone
     layout — see the same note in VIEW_DOC_STYLES. */
  @media screen and (max-width:760px) {
    .boq-outer { max-width:100%; }
    .boq-table { table-layout:auto; min-width:900px; }
    .sec-wrap  { overflow-x:auto; }
  }

  /* ── The line editor ───────────────────────────────────────────────── */
  .sec-editor { display:flex; flex-direction:column; gap:.6rem; }
  .sec-row {
    display:grid; grid-template-columns:80px 1fr 1.2fr 34px; gap:.6rem;
    align-items:end;
  }
  .line-card {
    border:1px solid var(--border); border-radius:10px;
    padding:.9rem 1rem; margin-bottom:.8rem; background:var(--bg);
  }
  .line-card.is-spec { border-left:3px solid var(--navy); background:#f8fafc; }
  /* ── The open line panel ─────────────────────────────────────────────
     Four bands in the order a line is made — where/what, how much, rates —
     then a fold for the tax codes and the internal remark. The rate table
     and the fold are what keep 22 controls from landing at once. */
  .lc-head {
    display:flex; align-items:center; justify-content:space-between;
    gap:.6rem; margin-bottom:.8rem;
  }
  .lc-no { font-size:.72rem; font-weight:700; text-transform:uppercase;
           letter-spacing:.07em; color:var(--muted); }
  .lc-no b { text-transform:none; color:var(--brand);
             font-family:'SFMono-Regular',Consolas,monospace; }
  .lc-head-r { display:flex; align-items:center; gap:.9rem; }
  .lc-hdr {
    display:inline-flex; align-items:center; gap:.4rem; cursor:pointer;
    font-size:.8rem; font-weight:500; text-transform:none; letter-spacing:0;
    color:var(--text);
  }
  .lbl-sub { font-weight:500; text-transform:none; letter-spacing:0;
             color:var(--muted); }

  /* Numbering on the left, the picker on the right of a hairline. */
  .lc-ident {
    display:grid; gap:.9rem; align-items:end;
    grid-template-columns:84px 92px 92px minmax(0,1.7fr) minmax(0,1.1fr);
  }
  .lc-ident .lc-src { border-left:1px solid var(--border); padding-left:.9rem; }
  .lc-desc { margin-top:.8rem; }
  .lc-band { margin-top:.8rem; }

  .lc-track {
    font-size:.68rem; font-weight:700; text-transform:uppercase;
    letter-spacing:.06em; color:var(--muted); margin:.9rem 0 .35rem;
  }
  .lc-areas {
    display:flex; flex-wrap:wrap; gap:.6rem; align-items:end;
    padding:.5rem .6rem; border:1px dashed var(--border); border-radius:8px;
    background:var(--surface);
  }
  .lc-area { width:96px; }
  .lc-none { font-size:.78rem; color:var(--muted); font-style:italic;
             padding-bottom:.55rem; }

  /* Two legs down, three figures across. */
  .lc-rates {
    display:grid; grid-template-columns:104px 140px 110px minmax(240px,1fr);
    max-width:760px; column-gap:.9rem; row-gap:.5rem; align-items:start;
    margin-top:.9rem;
  }
  .lc-rh { font-size:.68rem; font-weight:700; text-transform:uppercase;
           letter-spacing:.06em; color:var(--muted); }
  .lc-rl { font-size:.8rem; font-weight:600; color:var(--navy); padding-top:.6rem; }
  .lc-rc::before {
    content:attr(data-lbl); display:none; font-size:.68rem; font-weight:700;
    text-transform:uppercase; letter-spacing:.06em; color:var(--muted);
    margin-bottom:.3rem;
  }

  /* The fold. Closed by default; its summary line carries the values. */
  .lc-more { margin-top:.9rem; border-top:1px dashed var(--border); padding-top:.5rem; }
  .lc-more summary {
    display:flex; align-items:baseline; gap:.6rem; cursor:pointer;
    list-style:none; font-size:.74rem; user-select:none;
  }
  .lc-more summary::-webkit-details-marker { display:none; }
  .lc-more summary::before { content:'▸'; color:var(--muted); font-size:.7rem; }
  .lc-more[open] summary::before { content:'▾'; }
  .lc-more-lbl { font-weight:700; text-transform:uppercase; letter-spacing:.06em;
                 color:var(--muted); white-space:nowrap; }
  .lc-more-sum { color:var(--muted); min-width:0; overflow:hidden;
                 text-overflow:ellipsis; white-space:nowrap; }
  .lc-more-body { padding-top:.7rem; }

  @media screen and (max-width:800px) {
    .lc-ident { grid-template-columns:1fr 1fr 1fr; }
    .lc-ident .lc-src,
    .lc-ident .lc-src + .form-group { grid-column:1/-1; border-left:0; padding-left:0; }
  }
  @media screen and (max-width:520px) {
    .lc-ident { grid-template-columns:1fr 1fr; }
    .lc-head { flex-wrap:wrap; }
    .lc-rates { grid-template-columns:repeat(3,1fr); column-gap:.5rem; }
    .lc-rh { display:none; }
    .lc-rl { grid-column:1/-1; padding-top:.3rem; }
    .lc-rc::before { display:block; }
  }
  .btn-row {
    font-size:.75rem; font-weight:600; color:var(--brand);
    background:var(--brand-lt); border:1px solid #c7d2fe; border-radius:6px;
    padding:.3rem .75rem; cursor:pointer;
  }
  .btn-row:hover { background:#c7d2fe; }
  /* The demo-load banner. Blue, not amber: nothing is wrong, but the user has
     to know that a form which just filled itself has saved nothing. */
  .demo-banner {
    background:#eff6ff; border:1px solid #bfdbfe; border-radius:8px;
    padding:.75rem 1rem; font-size:.82rem; color:#1e3a8a;
    margin-bottom:1.4rem; line-height:1.5;
  }

  /* ── Navigating a long schedule ────────────────────────────────────
     97 lines as stacked panels is unusable. A line shows a one-line
     summary; the panel opens only for the line being worked on. */
  .jump-bar {
    position:sticky; top:60px; z-index:20;
    display:flex; align-items:center; gap:.4rem; flex-wrap:wrap;
    background:var(--surface); border:1px solid var(--border);
    border-radius:10px; padding:.5rem .7rem; margin-bottom:1rem;
    box-shadow:var(--shadow-sm);
  }
  .jb-lbl { font-size:.68rem; font-weight:700; text-transform:uppercase;
            letter-spacing:.06em; color:var(--muted); margin-right:.2rem; }
  .jb-btn {
    font-size:.75rem; font-weight:700; color:var(--navy); background:var(--bg);
    border:1px solid var(--border); border-radius:6px; padding:.25rem .6rem;
    cursor:pointer; min-width:28px;
  }
  .jb-btn:hover { background:var(--brand-lt); border-color:#c7d2fe; }
  .jb-sp { flex:1 1 auto; }

  /* Form-only advisory bands. Amber, not red: amber in this app means
     "incomplete but working" (ABOUT.md §5), which is exactly what both of
     these are. A repeated item number is an ambiguity on the printed sheet,
     not a billing fault — claims key on the line's own id, so two lines
     sharing a number stay separate. A priced line at quantity 0 is a line
     awaiting measurement, which is a legitimate state.

     Neither ever reaches the printed sheet. The print is the client-facing
     document and a band on it would assert a defect in his schedule where
     there is none. */
  .form-hint {
    display:flex; gap:.55rem; align-items:flex-start;
    background:#fffbeb; border:1px solid #fcd34d; border-left:3px solid var(--saffron);
    border-radius:8px; padding:.6rem .8rem; margin-bottom:1rem;
    font-size:.78rem; line-height:1.5; color:#78350f;
  }
  .fh-icon { color:var(--saffron); font-size:.95rem; line-height:1.3; }
  .fh-sec { color:#92400e; font-weight:600; }

  .sec-group { margin-bottom:.9rem; border:1px solid var(--border);
               border-radius:10px; overflow:hidden; }
  .sec-bar {
    display:flex; align-items:center; gap:.6rem; cursor:pointer;
    padding:.6rem .8rem; background:var(--bg); user-select:none;
  }
  .sec-bar:hover { background:#eef2ff; }
  .sec-bar-warn { background:#fef2f2; cursor:default; }
  .sec-bar-warn:hover { background:#fef2f2; }
  .sb-code {
    font-weight:700; font-size:.8rem; min-width:22px; text-align:center;
    background:var(--navy); color:#fff; border-radius:5px; padding:.05rem .35rem;
  }
  .sec-bar-warn .sb-code { background:#991b1b; }
  .sb-title { font-weight:600; font-size:.86rem; flex:1 1 auto; min-width:0;
              overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  .sb-count { font-size:.74rem; color:var(--muted); white-space:nowrap; }
  .sec-lines { padding:.5rem; background:var(--surface); }

  /* The summary row — the actual deliverable. Scannable at a glance. */
  .ls-row {
    display:flex; align-items:center; gap:.6rem; cursor:pointer;
    padding:.4rem .55rem; border-radius:6px; user-select:none;
    font-size:.82rem; line-height:1.35;
  }
  .ls-row:hover { background:#f1f5f9; }
  .ls-chev { width:12px; flex:0 0 12px; color:var(--muted); font-size:.7rem; }
  .ls-no {
    font-family:'SFMono-Regular',Consolas,monospace; font-weight:700;
    font-size:.76rem; color:var(--brand); flex:0 0 54px;
  }
  .ls-desc { flex:1 1 auto; min-width:0; overflow:hidden;
             text-overflow:ellipsis; white-space:nowrap; }
  .ls-qty  { flex:0 0 82px; text-align:right; color:var(--muted);
             font-variant-numeric:tabular-nums; white-space:nowrap; }
  .ls-rate { flex:0 0 88px; text-align:right;
             font-variant-numeric:tabular-nums; white-space:nowrap; }
  .ls-tag  { flex:0 0 178px; text-align:right; font-size:.72rem;
             color:var(--navy); font-weight:600; }

  .line-card { padding:0; margin-bottom:.15rem; background:transparent;
               border:1px solid transparent; border-radius:8px; }
  .line-card.is-open { border-color:var(--border); background:var(--bg);
                       margin-bottom:.7rem; }
  .line-card.is-spec > .ls-row { font-weight:700; }
  .line-card.is-spec.is-open { border-left:3px solid var(--navy); }
  .line-card.is-child > .ls-row { padding-left:1.6rem; }
  .lc-body { padding:.8rem 1rem 1rem; border-top:1px solid var(--border); }

  /* A row that was just inserted. Inserting a spec family no longer moves the
     page — the picker has to stay under the cursor, because inserting one is
     something you do six times in a row — so this ring is what says where the
     family landed. It rings rather than fills so it reads the same on an open
     card, a closed one and a child row, none of which share a background. */
  @keyframes lc-flash {
    0%   { box-shadow:0 0 0 2px #f59e0b; }
    100% { box-shadow:0 0 0 2px rgba(245,158,11,0); }
  }
  .line-card.just-added { animation:lc-flash 1.6s ease-out; }
  @media (prefers-reduced-motion: reduce) {
    .line-card.just-added { animation:none; box-shadow:0 0 0 2px #f59e0b; }
  }

  /* Bulk insert — a spec expanded into a header row plus one child per size. */
  .bulk-bar {
    display:flex; gap:.7rem; align-items:end; flex-wrap:wrap;
    padding:.9rem 1rem; border:1px dashed var(--border); border-radius:10px;
    background:var(--bg);
  }
  .btn-del {
    font-size:.75rem; font-weight:700; color:#991b1b; background:#fef2f2;
    border:1px solid #fecaca; border-radius:6px; padding:.3rem .6rem;
    cursor:pointer;
  }
  .btn-del:hover { background:#fee2e2; }
  .derived {
    font-size:.68rem; color:var(--muted); margin-top:.15rem; min-height:1em;
  }
  .derived b { color:var(--navy); }
</style>
"""


# =============================================================================
# THE SHEET ON A NARROWER PAGE — `BOQ_DOC_STYLES` and `BOQ_DOC_SCRIPT`
# =============================================================================
#
# Loaded by `/boq/view` and `/boq/print` ONLY. Eight screen pages load
# `BOQ_STYLES` for its panel furniture and four of them are golden-pinned on
# it (`tests/test_page_golden.py`), so a rule that only the two document
# routes need lives here rather than moving four digests for a table those
# pages never draw — `purchase.FROM_BOQ_STYLES`'s arrangement, one module over.
#
# ── WHAT WENT WRONG ON A PHONE (20 September 2026) ───────────────────────────
# `BOQ_STYLES` asks for `@page { size:A4 landscape }`. A desktop browser
# obliges. A phone's print service chooses the paper itself — portrait — and
# Chrome for Android then lays the sheet out at the CSS page size and SCALES
# the whole 297×210 page box into the portrait sheet: every page 55% full and
# every figure at 73%. The owner's PDF measured exactly that — 210 × (215.9 ÷
# 297) = 153mm of a 279mm Letter page.
#
# So on a touch device the script below withdraws the size request and the
# sheet is printed on the paper the phone actually has, and the stylesheet
# carries a second column set that FITS a portrait page. The landscape sheet
# is unchanged for every desktop browser: same `<col>` widths, restated as
# classes so that a media query can reach them, which an inline width cannot.
#
# The same portrait figures draw the document on a phone SCREEN, where it is
# shown as the page it prints as — scaled to the screen, pinch to read —
# rather than the quotation's reflow (stacked letterhead, one-column header,
# a 900px table scrolling sideways inside a 390px page). A schedule is read
# as a page or not at all.
# =============================================================================

BOQ_DOC_STYLES = """
<style>
  /* The landscape widths BOQ_STYLES has always printed at, on the <col>. */
  .boq-table col.cw-sno  { width:12mm; }
  .boq-table col.cw-area { width:14mm; }
  .boq-table col.cw-qty  { width:15mm; }
  .boq-table col.cw-unit { width:13mm; }
  .boq-table col.cw-base { width:16mm; }
  .boq-table col.cw-esc  { width:11mm; }
  .boq-table col.cw-rate { width:18mm; }
  .boq-table col.cw-amt  { width:24mm; }

  /* A PORTRAIT page — and a phone screen, which draws the same page. The fixed
     columns fall from 152mm to 119mm on a two-area section, so the description
     keeps 75mm of A4's 194mm and a 1,500-character clause still fits on one
     page. 19mm holds a bold eight-figure subtotal; 15mm holds "Installation".
     The max-width half MUST stay scoped to `screen` — see BOQ_STYLES. */
  @media print and (orientation:portrait), screen and (max-width:760px) {
    .boq-table col.cw-sno  { width:8mm; }
    .boq-table col.cw-area { width:11mm; }
    .boq-table col.cw-qty  { width:11mm; }
    .boq-table col.cw-unit { width:10mm; }
    .boq-table col.cw-base { width:13mm; }
    .boq-table col.cw-esc  { width:9mm; }
    .boq-table col.cw-rate { width:15mm; }
    .boq-table col.cw-amt  { width:19mm; }
    .boq-table th, .boq-table td { padding:2px; }
  }

  /* A PHONE SCREEN: an A4 portrait sheet scaled to the column it sits in.
     `--sheet-zoom` is set by BOQ_DOC_SCRIPT; the fallback fits a 365px column.
     Every rule below undoes one VIEW_DOC_STYLES / BOQ_STYLES phone reflow that
     is right for a quotation and wrong for a page drawn at full width. */
  @media screen and (max-width:760px) {
    .boq-doc { zoom:var(--sheet-zoom, .46); padding:9mm 8mm 7mm; }
    .boq-doc .lh { flex-direction:row; align-items:flex-end; }
    .boq-doc .doc-header { grid-template-columns:42% 29% 29%; }
    .boq-doc .dh-cell + .dh-cell { border-left:var(--rule); border-top:none; }
    .boq-doc .boq-table { table-layout:fixed; min-width:0; }
  }
</style>
"""

# Plain string, interpolated as a value — nothing in it needs doubling.
BOQ_DOC_SCRIPT = """
<script>
  (function () {
    /* A touch device prints on whatever paper its print service chooses, and
       asking for landscape gets the landscape page box scaled onto portrait
       paper. Withdraw the request; BOQ_DOC_STYLES fits whichever paper comes.
       The margins in BOQ_STYLES' @page rule are kept — only `size` moves. */
    if (window.matchMedia && window.matchMedia('(pointer: coarse)').matches) {
      var s = document.createElement('style');
      s.textContent = '@media print { @page { size:auto; } }';
      document.head.appendChild(s);
    }
    /* The sheet on a phone screen: an A4 portrait page (210mm = 794px at
       96dpi) scaled to the column it sits in. Read only below 760px. */
    function fit() {
      var outer = document.querySelector('.boq-outer');
      if (!outer) return;
      document.documentElement.style.setProperty(
        '--sheet-zoom', Math.min(1, outer.clientWidth / 794).toFixed(4));
    }
    window.addEventListener('load', fit);
    window.addEventListener('resize', fit);
  })();
</script>
"""

# `/boq/print` ONLY (25 November 2026, §0 ninetieth block): the Make column's
# width and the PORTRAIT re-layout. Constants of their own, never rules in
# `BOQ_STYLES` (four page goldens hash it) or `BOQ_DOC_STYLES` (`/boq/view`
# loads it too): `/boq/view` draws neither column nor page.
BOQ_PRINT_STYLES = """
<style>
  .boq-table col.cw-make { width:22mm; }
  .b-make { text-align:left; overflow-wrap:break-word; }
  @media print and (orientation:portrait), screen and (max-width:760px) {
    .boq-table col.cw-make { width:16mm; }
  }
</style>
"""

# The PORTRAIT print (R5/R6). Loaded after every other sheet, so its `@page`
# size wins and its widths are the last word on both paper and screen. The
# fixed columns of a split section with a Make column come to 128mm of A4
# portrait's 190mm, leaving the description 62mm; without Make, 80mm.
BOQ_PORTRAIT_STYLES = """
<style>
  @media print { @page { size:A4 portrait; } }
  .boq-outer { max-width:210mm; }
  .boq-portrait col.cw-sno  { width:9mm; }
  .boq-portrait col.cw-make { width:18mm; }
  .boq-portrait col.cw-qty  { width:12mm; }
  .boq-portrait col.cw-unit { width:11mm; }
  .boq-portrait col.cw-rate { width:17mm; }
  .boq-portrait col.cw-amt  { width:22mm; }
  .boq-portrait th, .boq-portrait td { padding:2px; }
  .boq-portrait td.b-qty, .boq-portrait td.b-rate, .boq-portrait td.b-amt {
    white-space:nowrap; }
  .boq-portrait .b-sub { font-size:var(--fs-xs); color:var(--doc-soft);
                         margin-top:1px; font-weight:400; }
</style>
"""

# `/boq/view` ONLY (30 September 2026): its notes are screen furniture and
# never print, even when the internal copy is printed from the browser. A
# constant of its own, never a rule in `BOQ_STYLES` (four page goldens hash
# that) or `BOQ_DOC_STYLES` (the print golden hashes that); `/boq/print` does
# not load it and draws no note.
#
# ⚠ 6 October 2026 (the §0 forty-fifth block, A3/A4): the amber "N lines have
#   a quantity but no rate" note is replaced by a QUIET one — "N lines have no
#   rate, M lines have no quantity" — and each total that skipped lines says
#   "excludes N lines with no amount" (`.skip-note`). Grey, not amber: a blank
#   is a valid answer, not a thing to fix.
BOQ_VIEW_STYLES = """
<style>
  .quiet-note { margin:0 0 1rem; padding:.45rem .8rem; font-size:.82rem;
                color:var(--muted); background:var(--surface, #f8fafc);
                border:1px solid var(--border); border-radius:8px; }
  .skip-note { margin:.2rem 0 .6rem; font-size:.74rem; color:var(--muted);
               text-align:right; }
  @media print { .unpriced-note, .quiet-note, .skip-note { display:none !important; } }

  /* Raise from this BOQ (22 October 2026) — every document the schedule
     starts, grouped by the job it belongs to rather than laid out as one row
     of equal buttons. Screen only. */
  .raise-bar { display:flex; flex-wrap:wrap; gap:.6rem 1.4rem;
               margin:-.2rem 0 1.1rem; align-items:flex-start; }
  .rb-group  { display:flex; flex-wrap:wrap; gap:.45rem; align-items:center; }
  .rb-lbl    { font-size:.7rem; font-weight:700; letter-spacing:.06em;
               text-transform:uppercase; color:var(--muted); margin-right:.15rem; }
  .rb-off    { opacity:.5; cursor:not-allowed; }
  .rb-hint   { flex-basis:100%; font-size:.78rem; color:var(--muted); }
  @media print { .raise-bar { display:none !important; } }
</style>
"""


# =============================================================================
# THE PRINTED BOQ — rendering
# =============================================================================

def _rate_cell(rate, as_is: bool = False) -> str:
    """
    A rate, or a blank cell when the track is not priced on this line.

    On an AS-IS record (6 October 2026, A5) the cell is what was entered: a
    blank (`None`) prints blank and a 0 prints **0.00** — the client wrote 0.

    On a record saved BEFORE that date a 0 prints blank, exactly as it always
    did: there a 0 may have been a blank, and a line that is installation-only
    stored 0.0 as its supply rate — printing 0.00 there would say the material
    is free. Those records are never migrated (`is_as_is()`).
    """
    if rate is None:
        return ""
    if as_is:
        return _inr(rate)
    return _inr(rate) if rate else ""


def _qty_cell(qty) -> str:
    """A quantity in the house format, or a blank cell for a blank (A5) —
    never "0" for a quantity nobody wrote. A 0 is "0"."""
    return "" if qty is None else _fmt_qty(float(qty))


def _amt_cell(amount) -> str:
    """An amount, or a blank cell when the line has none (A4/A5): a blank
    quantity or a blank rate is no amount, and it is not 0.00."""
    return "" if amount is None else _inr(amount)


def _base_cell(base, as_is: bool = False) -> str:
    """
    A base rate, or "-" when the rate was entered directly.

    "-" is the client's own convention and it carries meaning: this line was
    negotiated rather than escalated off the base schedule. It is not zero and
    it is not missing data, so it prints as itself.

    ⚠ On an AS-IS record a blank base prints BLANK (A5: never "-"): the
    client's "-" is read as nothing written (A1), so there is no "-" to give
    back. A record saved before 6 October 2026 keeps its "-".
    """
    if base is None:
        return "" if as_is else "-"
    return _inr(base)


def _esc_cell(pct, as_is: bool = False) -> str:
    """An escalation %: blank for none. On an as-is record a typed 0 is "0%"."""
    if pct is None:
        return ""
    pct = float(pct)
    return f"{pct:g}%" if (pct or as_is) else ""


def _disc_cell(pct, as_is: bool = False) -> str:
    """A discount % on the sheet — `_esc_cell()`'s format: blank for none."""
    return _esc_cell(pct, as_is)


def _section_table(boq: dict, sec: dict, show_s_esc: bool, show_i_esc: bool,
                   show_rate_breakup: bool = False, show_s_disc: bool = False,
                   show_i_disc: bool = False, screen_notes: bool = False,
                   show_supply: bool = True, show_install: bool = True,
                   supply_name: str = "Supply", show_make: bool = False) -> str:
    """
    One section: its title band, its own column heads, its lines, its subtotal.

    `show_rate_breakup` decides whether HOW a rate was arrived at is shown
    beside the rate itself — the base rate columns and the escalation columns.
    It is **display only**: `supply_rate` / `install_rate` and every amount are
    printed exactly as stored either way, so the two variants of this table can
    never disagree about money.

    It defaults to **False** because the issued document is the common case
    (§5, the BOQ print) — the client does not want the negotiation basis on the
    sheet that leaves the building. `/boq/view` passes True, which is what keeps
    those figures on screen for whoever is pricing the job.

    ⚠ Every colspan below is derived from `n_supply_cols` / `n_install_cols`
      rather than written as a number, because dropping three columns silently
      breaks any span that was counted by hand. `test_boq_print_columns.py`
      asserts every row of every section sums to the header width.

    ⚠ **`show_s_disc` / `show_i_disc` (6 October 2026, the §0 forty-fourth
      block, R3)** add a **Disc %** and a **Net Rate** column after that
      track's U/ Rate, on the view AND the print — the net rate is what the
      line is billed at, so it is not part of the withheld breakup. Both
      default False and `_document_html()` passes True only for a track where
      a line carries a discount (`any_discount()`), so a BOQ with none renders
      **byte-identical**: every addition below is an empty string then.

    ⚠ **As it is (6 October 2026, the §0 forty-fifth block, A5).** A blank
      quantity, rate, amount, base, escalation or discount prints a BLANK cell
      — never "0", "0.00", "-", "None" or "nan" — and on an as-is record a 0
      prints as 0 in the house format. A record saved before that date prints
      byte-identically (`is_as_is()` is False for it). `screen_notes` — passed
      by `/boq/view` alone — adds "excludes N lines with no amount" under a
      subtotal that skipped lines; the print never draws it.

    ⚠ **The rate basis (21 November 2026, §0 83rd block)** — `show_supply` /
      `show_install` drop a whole track (its rate, base, escalation, discount
      and amount columns, and its share of every span), and `supply_name`
      renames the supply track ("Supply + Installation (SITC)"). All three
      default to the split sheet, so a `split` BOQ is **byte-identical**: each
      piece below is the same string it always was unless a track is hidden.

    ⚠ **`show_make` (25 November 2026, §0 ninetieth block)** adds a **Make**
      column straight after Description, filled from the remark's own
      `Make: X` part (`make_from_remark()`) and nothing else of the remark.
      `/boq/print` passes it only on a BOQ where a line carries a make
      (`any_make()`); every other caller and every other BOQ is unchanged.
    """
    code   = sec.get("code") or ""
    areas  = list(sec.get("areas") or [])
    lines  = _lines_of(boq, code)
    basis  = boq.get("rate_basis_label") or DEFAULT_RATE_BASIS
    as_is  = is_as_is(boq)

    # The base rate columns and the escalation columns stand or fall together —
    # an escalation percentage with nothing to apply it to is not a column, it
    # is a riddle. So the breakup flag gates both, and HIDE_EMPTY_ESCALATION
    # still narrows further within it.
    show_base  = show_rate_breakup
    show_s_esc = show_s_esc and show_rate_breakup
    show_i_esc = show_i_esc and show_rate_breakup

    # [base] [, esc] , rate [, disc, net] — the rate column is the only one
    # always present.
    n_supply_cols  = (1 + (1 if show_base else 0) + (1 if show_s_esc else 0)
                      + (2 if show_s_disc else 0))
    n_install_cols = (1 + (1 if show_base else 0) + (1 if show_i_esc else 0)
                      + (2 if show_i_disc else 0))
    # A hidden track contributes NO columns: rate, breakup, discount AND its
    # amount (`s_amt_cols` / `i_amt_cols`) — every span below adds these.
    if not show_supply:
        n_supply_cols, show_s_esc, show_s_disc = 0, False, False
    if not show_install:
        n_install_cols, show_i_esc, show_i_disc = 0, False, False
    s_amt_cols = 1 if show_supply else 0
    i_amt_cols = 1 if show_install else 0

    # ── Column widths ──────────────────────────────────────────────────
    # An explicit <colgroup>, per section, because the column COUNT is a
    # property of the section.
    #
    # This is not decoration. Under `table-layout:fixed` the browser takes its
    # widths from `<col>` elements if they exist and otherwise from the cells
    # of the FIRST row — and the first row here spans the area columns with a
    # single `colspan` "Area / Floor" head. Without a colgroup, `.b-area`'s
    # 14mm is divided across however many areas the section declares, so a
    # two-area section prints its quantity columns at 7mm each. It renders,
    # it just renders wrong, which is the kind of fault that is only ever
    # noticed on paper.
    #
    # The widths are CLASSES, not inline styles, so that `BOQ_DOC_STYLES` can
    # restate them for a portrait page — an inline width cannot be overridden
    # by a media query.
    cols = ['<col class="cw-sno"/>', '<col class="cw-desc"/>']
    if show_make:
        cols += ['<col class="cw-make"/>']
    mk = 1 if show_make else 0
    cols += ['<col class="cw-area"/>'] * len(areas)                 # one per area
    cols += ['<col class="cw-qty"/>', '<col class="cw-unit"/>']
    if show_supply:
        if show_base:
            cols += ['<col class="cw-base"/>']                      # supply base
        if show_s_esc:
            cols += ['<col class="cw-esc"/>']
        cols += ['<col class="cw-rate"/>']                          # supply rate
        if show_s_disc:
            # The existing width classes — no new rule in any stylesheet, so no
            # page golden that loads one can move (R6).
            cols += ['<col class="cw-esc"/>', '<col class="cw-rate"/>']  # disc %, net
        cols += ['<col class="cw-amt"/>']                           # supply amount
    if show_install:
        if show_base:
            cols += ['<col class="cw-base"/>']                      # install base
        if show_i_esc:
            cols += ['<col class="cw-esc"/>']
        cols += ['<col class="cw-rate"/>']                          # install rate
        if show_i_disc:
            cols += ['<col class="cw-esc"/>', '<col class="cw-rate"/>']
        cols += ['<col class="cw-amt"/>']                           # install amount
    colgroup = "<colgroup>" + "".join(cols) + "</colgroup>"

    # ── Column heads ───────────────────────────────────────────────────
    area_ths = "".join(f'<th class="b-area">{P.esc(a)}</th>' for a in areas)

    s_esc_th = '<th class="b-esc">Esc. %</th>' if show_s_esc else ""
    i_esc_th = '<th class="b-esc">Esc. %</th>' if show_i_esc else ""

    # A section with no area breakdown gets no area columns at all — nothing to
    # show and nothing to reconcile against.
    area_group_th = (f'<th class="b-area" colspan="{len(areas)}">Area / Floor</th>'
                     if areas else "")

    # Two header SHAPES, and which one is used follows from what is left to
    # group. With the breakup shown, "Supply" and "Installation" each span two
    # or three sub-columns and the second row names them. With it hidden each
    # side is a single U/ Rate column, and a group head spanning one column is
    # furniture that says nothing — so the grouping collapses into the column
    # itself, which is where the track name has to go instead.
    #
    # The second row then survives only to carry the area names, and a section
    # declaring no areas (the client's own section C) has nothing left to put in
    # it. An empty <tr> in a thead is not harmless: `.boq-table th` is filled
    # grey, so it prints as a blank band under the heads on every page.
    grouped   = n_supply_cols > 1 or n_install_cols > 1
    need_row2 = grouped or bool(areas)
    rs        = ' rowspan="2"' if need_row2 else ""

    if grouped:
        supply_th  = f'<th colspan="{n_supply_cols}">{supply_name}</th>'
        install_th = f'<th colspan="{n_install_cols}">Installation</th>'
        # Grouped used to mean "the breakup is shown", so the base heads were
        # unconditional; a discount groups the PRINT too (R3), which shows no
        # base column. With the breakup shown and no discount these are the
        # same bytes as before.
        base_th    = f'<th class="b-base">{P.esc(basis)}</th>' if show_base else ""
        disc_ths   = '<th class="b-esc">Disc %</th><th class="b-rate">Net Rate</th>'
        s_rate_ths = (f'{base_th}{s_esc_th}'
                      f'<th class="b-rate">U/ Rate</th>{disc_ths if show_s_disc else ""}'
                      if show_supply else "")
        i_rate_ths = (f'{base_th}{i_esc_th}'
                      f'<th class="b-rate">U/ Rate</th>{disc_ths if show_i_disc else ""}'
                      if show_install else "")
        rate_ths   = s_rate_ths + i_rate_ths
    else:
        supply_th  = f'<th class="b-rate"{rs}>{supply_name}<br/>U/ Rate</th>'
        install_th = f'<th class="b-rate"{rs}>Installation<br/>U/ Rate</th>'
        rate_ths   = ""
    # The amount heads, and a hidden track's heads gone with it.
    s_amt_th = (f'<th class="b-amt"{rs}>'
                f'{"Supply Amount" if supply_name == "Supply" else "Amount (SITC)"}</th>')
    i_amt_th = f'<th class="b-amt"{rs}>Installation Amount</th>'
    if not show_supply:
        supply_th = s_amt_th = ""
    if not show_install:
        install_th = i_amt_th = ""

    row2_html = f"<tr>{area_ths}{rate_ths}</tr>" if need_row2 else ""

    head_html = f"""
      <thead>
        <tr>
          <th class="b-sno"{rs}>Sr.</th>
          <th class="b-desc"{rs}>Description</th>{f'<th class="b-make"{rs}>Make</th>' if show_make else ""}
          {area_group_th}
          <th class="b-qty"{rs}>Total Qty</th>
          <th class="b-unit"{rs}>Unit</th>
          {supply_th}
          {s_amt_th}
          {install_th}
          {i_amt_th}
        </tr>
        {row2_html}
      </thead>"""

    # ── Lines ──────────────────────────────────────────────────────────
    body = ""
    for li in lines:
        is_header = bool(li.get("is_header"))
        row_cls   = "row-spec" if is_header else "row-line"
        # A specification hierarchy, NOT a BOM depth — see the module docstring.
        child_cls = " b-child" if (li.get("parent_item_no") or "").strip() else ""

        desc = P.esc(li.get("description"))
        if PRINT_REMARKS and li.get("remark"):
            desc += f'<br><i>{P.esc(li.get("remark"))}</i>'

        if is_header:
            # A specification header carries the paragraph and nothing else:
            # no quantity, no rate, no amount. Spanning the numeric columns is
            # what makes that visible rather than leaving a row of blanks that
            # reads as missing data.
            #   description itself + areas + qty + unit
            #   + supply([base][,esc],rate) + supply amount
            #   + install([base][,esc],rate) + install amount
            span = (1 + mk + len(areas) + 2 + n_supply_cols + s_amt_cols
                    + n_install_cols + i_amt_cols)
            body += f"""
            <tr class="{row_cls}">
              <td class="b-sno">{P.esc(_item_no(li.get("item_no")))}</td>
              <td class="b-desc{child_cls}" colspan="{span}">{desc}</td>
            </tr>"""
            continue

        area_qty = li.get("area_qty") or {}
        area_tds = ""
        for a in areas:
            v = area_qty.get(a)
            # A blank cell means the item does not appear on that floor. It is
            # not a zero, and printing 0 would put an item everywhere. On an
            # as-is record a TYPED 0 is kept (only typed figures are stored)
            # and prints 0 (A5).
            shown = (_fmt_qty(v) if v is not None else "") if as_is else (_fmt_qty(v) if v else "")
            area_tds += f'<td class="b-area">{shown}</td>'

        s_base_td = (f'<td class="b-base">{_base_cell(li.get("supply_base_rate"), as_is)}</td>'
                     if show_base else "")
        i_base_td = (f'<td class="b-base">{_base_cell(li.get("install_base_rate"), as_is)}</td>'
                     if show_base else "")
        s_esc_td = (f'<td class="b-esc">{_esc_cell(li.get("supply_escalation_pct"), as_is)}</td>'
                    if show_s_esc else "")
        i_esc_td = (f'<td class="b-esc">{_esc_cell(li.get("install_escalation_pct"), as_is)}</td>'
                    if show_i_esc else "")
        # Disc % and the NET rate, read through `net_rate()` — the one helper.
        # Every line of a discounted track shows its net rate, discounted or
        # not, so the column is the rate the line is billed at, top to bottom.
        s_disc_tds = (f'<td class="b-esc">{_disc_cell(disc_of(li, "supply"), as_is)}</td>'
                      f'<td class="b-rate">{_rate_cell(net_rate(li, "supply"), as_is)}</td>'
                      if show_s_disc else "")
        i_disc_tds = (f'<td class="b-esc">{_disc_cell(disc_of(li, "install"), as_is)}</td>'
                      f'<td class="b-rate">{_rate_cell(net_rate(li, "install"), as_is)}</td>'
                      if show_i_disc else "")

        s_rate_td = f'<td class="b-rate">{_rate_cell(li.get("supply_rate"), as_is)}</td>'
        s_amt_td  = f'<td class="b-amt">{_amt_cell(li.get("supply_amount"))}</td>'
        i_rate_td = f'<td class="b-rate">{_rate_cell(li.get("install_rate"), as_is)}</td>'
        i_amt_td  = f'<td class="b-amt">{_amt_cell(li.get("install_amount"))}</td>'
        if not show_supply:
            s_base_td = s_esc_td = s_rate_td = s_disc_tds = s_amt_td = ""
        if not show_install:
            i_base_td = i_esc_td = i_rate_td = i_disc_tds = i_amt_td = ""

        body += f"""
        <tr class="{row_cls}">
          <td class="b-sno">{P.esc(_item_no(li.get("item_no")))}</td>
          <td class="b-desc{child_cls}">{desc}</td>{f'<td class="b-make">{P.esc(make_from_remark(li.get("remark")))}</td>' if show_make else ""}
          {area_tds}
          <td class="b-qty">{_qty_cell(li.get("total_qty"))}</td>
          <td class="b-unit">{P.esc(li.get("unit"))}</td>
          {s_base_td}
          {s_esc_td}
          {s_rate_td}{s_disc_tds}
          {s_amt_td}
          {i_base_td}
          {i_esc_td}
          {i_rate_td}{i_disc_tds}
          {i_amt_td}
        </tr>"""

    # ── Section subtotal — COMPUTED, never stored ──────────────────────
    sup, ins = section_totals(boq, code)
    # Label spans everything up to the supply amount, exactly as the client's
    # own sheet merges A:I for its "BASIC VALUE SUBTOTAL (A)" row.
    sum_span = 2 + mk + len(areas) + 2 + n_supply_cols
    if show_supply and show_install:
        sum_tail = f"""<td class="b-amt">{_inr(sup)}</td>
      <td colspan="{n_install_cols}"></td>
      <td class="b-amt">{_inr(ins)}</td>"""
    elif show_supply:
        sum_tail = f'<td class="b-amt">{_inr(sup)}</td>'
    else:
        # Installation only: the label runs up to the installation amount.
        sum_span = 2 + mk + len(areas) + 2 + n_install_cols
        sum_tail = f'<td class="b-amt">{_inr(ins)}</td>'
    body += f"""
    <tr class="row-secsum">
      <td class="secsum-lbl" colspan="{sum_span}">BASIC VALUE SUBTOTAL ({P.esc(code)}) &gt;&gt;&gt;&gt;</td>
      {sum_tail}
    </tr>"""

    # A4, on the SCREEN only: the subtotal says what it skipped. Spliced with
    # no whitespace of its own, so the print — which never passes
    # `screen_notes` — is byte-identical.
    skipped = lines_without_amount(boq, code) if screen_notes else 0
    skip_html = (f'<div class="skip-note">Subtotal ({P.esc(code)}) '
                 f'{excludes_note(skipped)}</div>' if skipped else "")

    return f"""
    <div class="sec-block">
      <div class="sec-head">
        <span class="sec-code">{P.esc(code)}</span>{P.esc(sec.get("title"))}
      </div>
      <div class="sec-wrap">
        <table class="boq-table">{colgroup}{head_html}<tbody>{body}</tbody></table>
      </div>{skip_html}
    </div>"""


def any_make(boq: dict) -> bool:
    """Does any priced line's remark carry a `Make: X` (25 Nov 2026)? The
    printed BOQ draws its Make column only then."""
    return any(make_from_remark(li.get("remark"))
               for li in boq.get("line_items") or []
               if isinstance(li, dict) and not li.get("is_header"))


def _area_subline(li: dict, areas: list, as_is: bool) -> str:
    """The area / floor quantities as one small line under a description, for
    the PORTRAIT sheet (25 Nov 2026): "Ground 10 · First 5". Exactly the
    figures the landscape sheet prints in its area columns, by the same rule
    (a blank is no figure; on an as-is record a typed 0 is 0)."""
    area_qty = li.get("area_qty") or {}
    parts = []
    for a in areas:
        v = area_qty.get(a)
        shown = (_fmt_qty(v) if v is not None else "") if as_is else (_fmt_qty(v) if v else "")
        if shown:
            parts.append(f"{P.esc(a)} {shown}")
    return " &middot; ".join(parts)


def _section_table_portrait(boq: dict, sec: dict, show_supply: bool = True,
                            show_install: bool = True, supply_name: str = "Supply",
                            show_make: bool = False, show_s_disc: bool = False,
                            show_i_disc: bool = False) -> str:
    """
    One section on an A4 PORTRAIT page (25 November 2026, §0 ninetieth block,
    R6). A RE-LAYOUT, not the landscape table shrunk:

        Sr. | Description | [Make] | Qty | Unit | Supply Rate | Supply Amount
            | Installation Rate | Installation Amount

    and every figure the landscape print shows is still on the page:

    * the **area / floor quantities** become a small line under the
      description (`_area_subline()`), never dropped;
    * a track with a **discount** keeps its U/ Rate in the rate column and
      prints "Disc 5% · Net 950.00" under the description, so the net rate
      the amount is billed at is on the sheet;
    * the rate basis hides a whole track exactly as on landscape.

    The cells are the landscape cells' own helpers (`_rate_cell()`,
    `_qty_cell()`, `_amt_cell()`), and the subtotal is the same
    `section_totals()`, so the two orientations cannot print different money.
    Print-only: `/boq/view` never draws this table.
    """
    code  = sec.get("code") or ""
    areas = list(sec.get("areas") or [])
    lines = _lines_of(boq, code)
    as_is = is_as_is(boq)
    sitc  = supply_name != "Supply"

    cols = ['<col class="cw-sno"/>', '<col class="cw-desc"/>']
    if show_make:
        cols.append('<col class="cw-make"/>')
    cols += ['<col class="cw-qty"/>', '<col class="cw-unit"/>']
    if show_supply:
        cols += ['<col class="cw-rate"/>', '<col class="cw-amt"/>']
    if show_install:
        cols += ['<col class="cw-rate"/>', '<col class="cw-amt"/>']
    n_cols = len(cols)
    colgroup = "<colgroup>" + "".join(cols) + "</colgroup>"

    heads = ['<th class="b-sno">Sr. No.</th>', '<th class="b-desc">Description</th>']
    if show_make:
        heads.append('<th class="b-make">Make</th>')
    heads += ['<th class="b-qty">Qty</th>', '<th class="b-unit">Unit</th>']
    if show_supply:
        heads += [f'<th class="b-rate">{"Supply Rate" if not sitc else supply_name + "<br/>U/ Rate"}</th>',
                  f'<th class="b-amt">{"Supply Amount" if not sitc else "Amount (SITC)"}</th>']
    if show_install:
        heads += ['<th class="b-rate">Installation Rate</th>',
                  '<th class="b-amt">Installation Amount</th>']
    head_html = "<thead><tr>" + "".join(heads) + "</tr></thead>"

    body = ""
    for li in lines:
        child_cls = " b-child" if (li.get("parent_item_no") or "").strip() else ""
        desc = P.esc(li.get("description"))
        sno = P.esc(_item_no(li.get("item_no")))
        if li.get("is_header"):
            body += (f'<tr class="row-spec"><td class="b-sno">{sno}</td>'
                     f'<td class="b-desc{child_cls}" colspan="{n_cols - 1}">{desc}</td></tr>')
            continue
        subs = []
        area_line = _area_subline(li, areas, as_is)
        if area_line:
            subs.append(area_line)
        for on, track, lbl in ((show_supply and show_s_disc, "supply",
                                "SITC" if sitc else "Supply"),
                               (show_install and show_i_disc, "install", "Installation")):
            if on:
                d = _disc_cell(disc_of(li, track), as_is)
                n = _rate_cell(net_rate(li, track), as_is)
                bits = ([f"Disc {d}"] if d else []) + ([f"Net {n}"] if n else [])
                if bits:
                    subs.append(f"{lbl}: " + " &middot; ".join(bits))
        sub_html = "".join(f'<div class="b-sub">{x}</div>' for x in subs)
        cells = [f'<td class="b-sno">{sno}</td>',
                 f'<td class="b-desc{child_cls}">{desc}{sub_html}</td>']
        if show_make:
            cells.append(f'<td class="b-make">{P.esc(make_from_remark(li.get("remark")))}</td>')
        cells += [f'<td class="b-qty">{_qty_cell(li.get("total_qty"))}</td>',
                  f'<td class="b-unit">{P.esc(li.get("unit"))}</td>']
        if show_supply:
            cells += [f'<td class="b-rate">{_rate_cell(li.get("supply_rate"), as_is)}</td>',
                      f'<td class="b-amt">{_amt_cell(li.get("supply_amount"))}</td>']
        if show_install:
            cells += [f'<td class="b-rate">{_rate_cell(li.get("install_rate"), as_is)}</td>',
                      f'<td class="b-amt">{_amt_cell(li.get("install_amount"))}</td>']
        body += '<tr class="row-line">' + "".join(cells) + "</tr>"

    sup, ins = section_totals(boq, code)
    lead = 2 + (1 if show_make else 0) + 2
    lbl = f"BASIC VALUE SUBTOTAL ({P.esc(code)}) &gt;&gt;&gt;&gt;"
    if show_supply and show_install:
        tail = (f'<td class="b-amt">{_inr(sup)}</td><td></td>'
                f'<td class="b-amt">{_inr(ins)}</td>')
        span = lead + 1
    elif show_supply:
        tail, span = f'<td class="b-amt">{_inr(sup)}</td>', lead + 1
    else:
        tail, span = f'<td class="b-amt">{_inr(ins)}</td>', lead + 1
    body += (f'<tr class="row-secsum"><td class="secsum-lbl" colspan="{span}">'
             f'{lbl}</td>{tail}</tr>')

    return f"""
    <div class="sec-block">
      <div class="sec-head">
        <span class="sec-code">{P.esc(code)}</span>{P.esc(sec.get("title"))}
      </div>
      <div class="sec-wrap">
        <table class="boq-table boq-portrait">{colgroup}{head_html}<tbody>{body}</tbody></table>
      </div>
    </div>"""


# =============================================================================
# FORM — parsing and validation
# =============================================================================

def _parse_payload(raw: str) -> tuple:
    """
    Read the editor's hidden JSON into (sections, lines, error).

    The line editor is a browser-side model serialised on submit, the same
    shape of thing as the quotation's `selections_json`. A BOQ line carries
    seventeen fields and a variable number of area quantities, so parallel
    form-field lists (purchase.py's pattern) would not survive the area columns
    changing when the section changes.
    """
    if not (raw or "").strip():
        return [], [], "Add at least one section and one line item."
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        return [], [], "The line item data could not be read. Please re-enter the lines."

    sections = data.get("sections") or []
    lines    = data.get("lines") or []
    if not isinstance(sections, list) or not isinstance(lines, list):
        return [], [], "The line item data could not be read. Please re-enter the lines."
    return sections, lines, ""


def _clean_sections(raw_sections: list) -> tuple:
    """(sections, error) — codes present, unique, and areas de-duplicated in order."""
    out, seen = [], set()
    for s in raw_sections:
        if not isinstance(s, dict):
            continue
        code = str(s.get("code") or "").strip()
        if not code:
            return [], "Every section needs a code (A, B, C …)."
        if code in seen:
            return [], f"Section code &quot;{P.esc(code)}&quot; is used twice."
        seen.add(code)

        # Ordered and de-duplicated: the order drives the column order on the
        # printed sheet, and a repeated area name would render two columns that
        # can never be told apart.
        areas, seen_a = [], set()
        for a in (s.get("areas") or []):
            a = str(a or "").strip()
            if a and a not in seen_a:
                seen_a.add(a)
                areas.append(a)

        out.append({"code": code,
                    "title": str(s.get("title") or "").strip(),
                    "areas": areas})

    if not out:
        return [], "Add at least one section."
    return out, ""


def _clean_lines(raw_lines: list, sections: list, payload_bytes: int = 0) -> tuple:
    """
    (line_items, error, error_index) — one §4.2 line item per editor row.

    `error_index` is the 0-based position of the offending row, or -1. The
    editor collapses every line by default, so a rejected POST that only said
    "line 47 needs a description" would hide the very row it is complaining
    about. The index is what lets the re-render force that one open.

    Rates are stored **as entered**, never recomputed from the escalation.
    Amounts *are* computed, always, so a stored amount can never disagree with
    the rate and quantity printed beside it.

    ⚠ **As it is (6 October 2026, CLIENT_CHANGES.md §0, forty-fifth block,
      A3/A4) — and ABOUT.md §7 gap 42 is CLOSED by it.** Every box a line
      carries may be blank: item number, description, unit, quantity, unit
      rate, base rate, escalation, discount, remark. A blank is stored ABSENT
      (`None`), a typed 0 as 0, and the amount is quantity × net rate only when
      both are present (`amount_of()`). The only thing about a line's figures
      that is still refused is **text typed into a numeric box**
      (`typed_num()`), named by its line. Unchanged: a negative quantity or
      rate is refused, a discount outside 0–100 is refused (R3), an HSN/SAC
      of the wrong shape is refused, and a line in a section that does not
      exist is refused — none of those is a blank. Rules this pass REMOVED:
      "Line N needs an item number", "Line N needs a description", a blank
      quantity or rate stored as 0, a blank escalation beside a base stored as
      0, and a blank unit rate filled in on the server from base + escalation.
    """
    # The line cap is checked FIRST, before any per-line work. Every other rule
    # here describes one row; this one describes the schedule, and validating
    # 5000 rows to then reject the lot for being 5000 rows is work nobody asked
    # for. It reports the first line past the limit as the offender, so the
    # re-render opens the row where the BOQ stopped being acceptable rather
    # than the last one the user happened to add.
    if len(raw_lines) > MAX_LINES:
        over = len(raw_lines) - MAX_LINES
        return ([],
                f"This BOQ has {len(raw_lines)} lines and the limit is "
                f"{MAX_LINES}. Line {MAX_LINES + 1} is the first one over it — "
                f"remove {over} line{'s' if over != 1 else ''}, or split the "
                f"schedule into a second BOQ.",
                MAX_LINES)

    # …and the size cap, which binds on a schedule of few but very long lines
    # where the line count never does. `err_idx` is -1 deliberately: no single
    # line is at fault, so forcing one open would point the user at a row that
    # is not the problem. See MAX_JSON_BYTES for why the limit is where it is.
    if payload_bytes > MAX_JSON_BYTES:
        return ([],
                f"This schedule is too large to save — {payload_bytes // 1024} KB "
                f"of line data against a limit of {MAX_JSON_BYTES // 1024} KB. "
                f"No single line is at fault; it is the schedule as a whole. "
                f"Shorten the longest descriptions, or split it into a second BOQ.",
                -1)

    by_code = {s["code"]: s for s in sections}
    out = []

    # THE LINE-ID ROUND TRIP — the one thing in this function that, if it
    # breaks, breaks silently and destroys claim history.
    #
    # This function builds a fresh dict out of named keys by construction, which
    # is what keeps the editor's `_open` / `_spec` UI state out of the record.
    # The same property means an id that is not explicitly carried across is an
    # id that is DROPPED — and a dropped id is re-minted on the next save, which
    # orphans every RA claim against that BOQ with no error anywhere. So the id
    # is read off the posted line and preserved verbatim.
    #
    # `used` enforces uniqueness within this one record. A duplicate is NOT a
    # rejection: it is what a copy-pasted row in the editor looks like, which is
    # a legitimate action producing a genuinely new line. First occurrence keeps
    # the id, the rest are minted fresh.
    used = set()
    for idx, li in enumerate(raw_lines, start=1):
        if not isinstance(li, dict):
            continue

        code = str(li.get("section") or "").strip()
        if code not in by_code:
            return [], f"Line {idx} is in section &quot;{P.esc(code)}&quot;, which is not defined above.", idx - 1

        # Both may be blank (A3). A message names the line by its item number,
        # as it always did — escaped, since the message is rendered as markup
        # — or by its position when it has none.
        item_no = _item_no(li.get("item_no"))
        description = str(li.get("description") or "").strip()
        name = f"Line {P.esc(item_no) if item_no else idx}"

        # Keep a well-formed, not-yet-used id verbatim; mint in every other
        # case. Headers get one too: they carry no quantity and nothing claims
        # against them, but a revision has to carry every surviving line
        # forward and a uniform rule is one fewer thing to get wrong.
        lid = _line_id(li.get("line_id"))
        if not lid or lid in used:
            lid = _new_line_id()
            while lid in used:                    # uuid4 collision; never seen
                lid = _new_line_id()
        used.add(lid)

        is_header = bool(li.get("is_header"))

        # A specification header carries the paragraph and nothing else. Zeroing
        # here rather than hiding it in the renderer means the record itself is
        # honest — nothing downstream has to remember to skip these rows.
        if is_header:
            out.append({
                "line_id":        lid,
                "item_no":        item_no,
                "parent_item_no": _item_no(li.get("parent_item_no")),
                "section":        code,
                "is_header":      True,
                "description":    description,
                "remark":         str(li.get("remark") or "").strip(),
                "unit":           "",
                "area_qty":       {},
                "total_qty":      0.0,
                "supply_base_rate": None, "supply_escalation_pct": 0.0,
                "supply_rate": 0.0, "supply_amount": 0.0,
                "supply_hsn": "", "supply_gst_rate": 0.0,
                "install_base_rate": None, "install_escalation_pct": 0.0,
                "install_rate": 0.0, "install_amount": 0.0,
                "install_sac": "", "install_gst_rate": 0.0,
            })
            continue

        # ── Every numeric box, read as it is (A3) ─────────────────────
        # Blank → absent, a number → itself, TEXT → refused, naming the line
        # and the box: the one value refusal left on a line's figures.
        def num_box(raw, label, pct=False):
            v, bad = typed_num(raw, pct=pct)
            if bad:
                raise _NotANumber(f"{name}: &quot;{P.esc(str(raw).strip()[:40])}&quot; "
                                  f"in {label} is not a number. Type a number, or leave "
                                  f"it blank.")
            return v

        try:
            # ── Quantities ────────────────────────────────────────────
            areas = by_code[code]["areas"]
            raw_aq = li.get("area_qty") or {}
            area_qty = {}
            for a in areas:
                v = num_box(raw_aq.get(a) if isinstance(raw_aq, dict) else None,
                            f"the {P.esc(a)} quantity")
                # Only what was actually entered. A blank means "not on this
                # floor", which is different from "none of them here".
                if v is not None:
                    area_qty[a] = v

            if areas:
                # With an area breakdown the total IS the breakdown. Letting the
                # two be typed independently on a *create* form invites a
                # contradiction at the moment of entry. No area figure at all is
                # a BLANK total (A3) — not 0.
                total_qty = sum(area_qty.values()) if area_qty else None
            else:
                total_qty = num_box(li.get("total_qty"), "Total Qty")

            # ── Rates ─────────────────────────────────────────────────
            # Base, escalation and unit rate are each stored as entered —
            # blank absent (A3). ⚠ Nothing is derived on the server any more:
            # a blank unit rate beside a base rate saves BLANK (it used to be
            # filled in as base × (1 + esc)), and a blank escalation beside a
            # base saves blank (it used to be 0). The form still OFFERS the
            # escalated figure ("suggests … use"), and a cost import still
            # fills it on load — the thirty-ninth block's ruling.
            s_base = num_box(li.get("supply_base_rate"), "the supply base rate")
            s_pct  = num_box(li.get("supply_escalation_pct"), "the supply escalation %", pct=True)
            s_rate = num_box(li.get("supply_rate"), "the supply unit rate")
            i_base = num_box(li.get("install_base_rate"), "the installation base rate")
            i_pct  = num_box(li.get("install_escalation_pct"),
                             "the installation escalation %", pct=True)
            i_rate = num_box(li.get("install_rate"), "the installation unit rate")
            s_gst  = num_box(li.get("supply_gst_rate"), "the supply GST %", pct=True)
            i_gst  = num_box(li.get("install_gst_rate"), "the installation GST %", pct=True)
        except _NotANumber as exc:
            return [], str(exc), idx - 1

        # Negative figures keep the rule they always had: refused.
        if total_qty is not None and total_qty < 0:
            return [], f"{name} has a negative quantity.", idx - 1
        if (s_rate is not None and s_rate < 0) or (i_rate is not None and i_rate < 0):
            return [], f"{name} has a negative rate.", idx - 1

        # The discount per track (R3). Absent unless typed; a typed figure
        # outside 0–100, or one that is not a number, is refused — never read
        # as "no discount".
        s_disc, s_bad = disc_value(li.get("supply_disc_pct"))
        i_disc, i_bad = disc_value(li.get("install_disc_pct"))
        if s_bad or i_bad:
            return [], f"{name}: {DISC_REFUSAL}.", idx - 1

        hsn = str(li.get("supply_hsn") or "").strip()
        sac = str(li.get("install_sac") or "").strip()
        # Shape-only, and only when filled — exactly as the catalogue validates
        # it. A blank is allowed here and flagged downstream, because the BOQ is
        # priced long before anybody classifies the goods.
        if hsn and not _valid_tax_code(hsn):
            return [], f"{name}: HSN must be 4, 6 or 8 digits.", idx - 1
        if sac and not _valid_tax_code(sac):
            return [], f"{name}: SAC must be 4, 6 or 8 digits.", idx - 1

        row = {
            "line_id":        lid,
            "item_no":        item_no,
            "parent_item_no": _item_no(li.get("parent_item_no")),
            "section":        code,
            "is_header":      False,
            "description":    description,
            "remark":         str(li.get("remark") or "").strip(),
            "unit":           str(li.get("unit") or "").strip(),
            "area_qty":       area_qty,
            "total_qty":      total_qty,

            "supply_base_rate":      s_base,
            "supply_escalation_pct": s_pct,
            "supply_rate":           s_rate,
            # quantity × the NET rate (R3) when both are present, else absent
            # (A4) — with no discount the net rate IS `supply_rate`, unrounded.
            # ⚠ To the PAISA, HALF UP, when computed (31 Oct 2026, Part B) —
            #   12.345 × 100.07 is 1,235.36415 and a portal refuses a third
            #   decimal. The section and grand totals sum these stored
            #   figures, so the sheet foots to the paisa. Records saved before
            #   are not rewritten.
            "supply_amount":         _paise_or_none(amount_of(total_qty, net_of(s_rate, s_disc))),
            "supply_hsn":            hsn,
            # GST is not a figure the client's sheet gives (the importer never
            # reads it): a blank box still takes the house default, as it
            # always has.
            "supply_gst_rate":       DEFAULT_GST_RATE if s_gst is None else s_gst,

            "install_base_rate":      i_base,
            "install_escalation_pct": i_pct,
            "install_rate":           i_rate,
            "install_amount":         _paise_or_none(amount_of(total_qty, net_of(i_rate, i_disc))),
            "install_sac":            sac,
            "install_gst_rate":       DEFAULT_GST_RATE if i_gst is None else i_gst,
        }
        # Written ONLY when a figure was typed (0 included): absent is "no
        # discount", and a 0 nobody typed would be a fact nobody stated.
        if s_disc is not None:
            row["supply_disc_pct"] = s_disc
        if i_disc is not None:
            row["install_disc_pct"] = i_disc
        out.append(row)

    if not out:
        return [], "Add at least one line item.", -1
    return out, "", -1


# =============================================================================
# BOXES A REFUSED SAVE FOUND WRONG — on /boq/create (30 Sep 2026; 6 Oct 2026)
# =============================================================================
#
# ⚠ **GUIDANCE ONLY. Nothing here changes what the save accepts** — that is
#   `_clean_lines()` above. These functions only say which boxes the page
#   should light up, and they run on the SERVER so a refused POST re-renders
#   with the same marks the browser was showing. `_BOQ_JS`'s `errMet()` is
#   the same rule, kept in step by `tests/test_boq_import_guided.py`.
#
# One source of marks, a UI key that rides in `boq_json` and never reaches a
# record (`_clean_lines()` builds each line from named keys):
#   `_err`   what THIS refused POST's own per-line rules found — rewritten on
#            every refused POST, for every line, imported or typed
# `_needs` is written here on each render: the fields of it still wrong.

# ⚠ **6 October 2026 — the §0 forty-fifth block, A3: NOTHING here marks a
#   blank any more.** What an import asked for (`_need`), the red quantity
#   block (`_block`), the "N fields need you" bar, the jump to the first field
#   on load, the stopped save and "Not priced (₹0)" are all gone: a blank is a
#   valid saved state, so there is nothing to answer. `_need` and `_block` are
#   no longer written by the importer and are IGNORED here if an old page
#   posts them. What is left is `_err` — the boxes a refused save found
#   WRONG (text in a numeric box, a negative figure, a discount outside 0–100,
#   an HSN/SAC of the wrong shape, a section that does not exist), never a box
#   found empty.

# The numeric boxes `_clean_lines()` reads with `typed_num()`, and whether each
# is a percentage (a trailing "%" allowed).
_NUM_BOXES = (("supply_base_rate", False), ("supply_escalation_pct", True),
              ("supply_rate", False), ("supply_gst_rate", True),
              ("install_base_rate", False), ("install_escalation_pct", True),
              ("install_rate", False), ("install_gst_rate", True))


def line_problems(li: dict, sections_by_code: dict) -> list:
    """
    The fields `_clean_lines()` would refuse on this one line, as field names —
    the SAME rules, but every one of them rather than the first. Used only to
    mark boxes on a refused POST; the refusal itself is still
    `_clean_lines()`'s. **A blank box is never one of them** (A3).
    """
    out = []
    code = str(li.get("section") or "").strip()
    if code not in sections_by_code:
        out.append("section")
    if li.get("is_header"):
        return out
    areas = (sections_by_code.get(code) or {}).get("areas") or []
    if areas:
        aq = li.get("area_qty") if isinstance(li.get("area_qty"), dict) else {}
        # An area box carries the quantity's mark (the first one does).
        if any(typed_num(aq.get(a))[1] for a in areas):
            out.append("total_qty")
    else:
        q, bad = typed_num(li.get("total_qty"))
        if bad or (q is not None and q < 0):
            out.append("total_qty")
    for f, pct in _NUM_BOXES:
        v, bad = typed_num(li.get(f), pct=pct)
        if bad or (f in ("supply_rate", "install_rate") and v is not None and v < 0):
            out.append(f)
    # The discount (6 October 2026, R3): `_clean_lines()` refuses a figure
    # outside 0–100 and anything that is not a number.
    for f in ("supply_disc_pct", "install_disc_pct"):
        if disc_value(li.get(f))[1]:
            out.append(f)
    for f in ("supply_hsn", "install_sac"):
        v = str(li.get(f) or "").strip()
        if v and not _valid_tax_code(v):
            out.append(f)
    return out


def _err_met(li: dict, field: str, sections_by_code: dict) -> bool:
    return field not in line_problems(li, sections_by_code)


def annotate_needs(lines: list, sections: list, with_errors: bool) -> int:
    """
    Write `_needs` (the boxes still WRONG) onto every line dict, and — on a
    refused POST (`with_errors`) — rewrite `_err` from the posted values.
    Returns how many boxes are wrong. Lines that are not dicts are left alone;
    `_clean_lines()` skips them too.

    ⚠ `_need` (what an import asked for) is IGNORED from 6 October 2026, A3:
      a blank is never asked about. An import writes none any more.
    """
    by_code = {}
    for s in sections:
        if isinstance(s, dict):
            by_code[str(s.get("code") or "").strip()] = s
    total = 0
    for li in lines:
        if not isinstance(li, dict):
            continue
        if with_errors:
            li["_err"] = line_problems(li, by_code)
        fields = []
        for f in li.get("_err") or []:
            if isinstance(f, str) and f not in fields and not _err_met(li, f, by_code):
                fields.append(f)
        li["_needs"] = fields
        total += len(fields)
    return total


def _to_block(form) -> str:
    """The printable customer address block, same construction as a quotation."""
    parts = []
    for key in ("account_name", "bill_addr"):
        v = (form.get(key) or "").strip()
        if v:
            parts.append(v)
    city  = ", ".join(x for x in [(form.get("bill_city") or "").strip(),
                                  (form.get("bill_state") or "").strip()] if x)
    pin   = (form.get("bill_pin") or "").strip()
    if city or pin:
        parts.append(f"{city} - {pin}".strip(" -"))
    if (form.get("bill_phone") or "").strip():
        parts.append(f"Ph: {form['bill_phone'].strip()}")
    if (form.get("bill_gstin") or "").strip():
        parts.append(f"GSTIN: {form['bill_gstin'].strip()}")
    return "\n".join(parts)


# =============================================================================
# RENDERING — why these views do not call render_template_string()
# =============================================================================
#
# Every page in this module is a fully interpolated HTML string by the time the
# view returns it. Nothing is passed as Jinja context — ABOUT.md §1 says so
# explicitly — so handing the finished string back to Jinja parses it a second
# time for no benefit and one large cost: any `{{ … }}` or `{% … %}` that
# reached the output from USER INPUT is then executed as a template.
#
# That is not theoretical here. `pipeline.esc()` escapes `< > & " '` and
# deliberately not braces, so a spec clause reading `{{ config }}` renders the
# Flask config — including SECRET_KEY — and a clause reading `{% for x in y %}`
# raises a TemplateSyntaxError that 500s every page carrying that text. The BOQ
# create form embeds all 56 clauses in its picker payload, so one malformed
# clause takes the whole form down for everybody.
#
# Returning the string directly is what Flask does with any `str` a view
# returns. It removes the second parse, and with it the injection. HTML
# escaping still does its own job — this changes nothing about XSS.
#
# ⚠ Six more modules — proforma, invoice, purchase, address, settings, dashboard
#   — took this same one-line fix in a later pass. It is still OPEN in
#   `quotation.py` and `product.py`, and the one-liner does not reach either:
#   quotation.py builds its pages with `.format()` and has attribute, <script>
#   and option-text sinks besides; product.py does not escape at all. Each wants
#   its own pass — ABOUT.md §7.9d.
# =============================================================================

def _page(html: str) -> str:
    """A finished page. See the note above — deliberately not Jinja-rendered."""
    return html


# =============================================================================
# ROUTES
# =============================================================================

@boq_bp.route("/")
def list_boqs():
    ensure_demo_boq()
    boqs     = STORE["boqs"]
    dash_url = url_for("dashboard.index")
    new_url  = url_for("boq.create_boq")

    msg      = request.args.get("msg")
    msg_type = request.args.get("type", "success")
    alert_html = ""
    if msg:
        icon = "&#10003;" if msg_type == "success" else "&#10007;"
        alert_html = f'<div class="alert alert-{P.esc(msg_type)}">{icon} {P.esc(msg)}</div>'

    query = (request.args.get("q") or "").strip().lower()
    rows  = []
    for bid, b in boqs.items():
        if query:
            hay = " ".join(str(b.get(k) or "") for k in
                           ("ref", "project_name", "account_name", "site_location")).lower()
            if query not in hay:
                continue
        rows.append((bid, b))
    rows.sort(key=lambda kv: kv[1].get("ref", ""), reverse=True)

    total_supply = total_install = 0.0
    for _bid, b in boqs.items():
        s, i, _t = boq_totals(b)
        total_supply  += s
        total_install += i

    tiles_html = f"""
    <div class="pipe-tiles">
      <div class="pipe-tile t-open">
        <div class="pt-lbl">Total BOQ Value</div>
        <div class="pt-val">&#8377;&nbsp;{total_supply + total_install:,.0f}</div>
        <div class="pt-sub">{len(boqs)} bill{"s" if len(boqs) != 1 else ""} of quantities · basic value, taxes extra</div>
      </div>
      <div class="pipe-tile">
        <div class="pt-lbl">Supply</div>
        <div class="pt-val">&#8377;&nbsp;{total_supply:,.0f}</div>
        <div class="pt-sub">material</div>
      </div>
      <div class="pipe-tile">
        <div class="pt-lbl">Installation</div>
        <div class="pt-val">&#8377;&nbsp;{total_install:,.0f}</div>
        <div class="pt-sub">labour &amp; erection</div>
      </div>
    </div>"""

    if rows:
        rows_html = ""
        for bid, b in rows:
            sup, ins, tot = boq_totals(b)
            n_lines = sum(1 for li in b.get("line_items", []) if not li.get("is_header"))
            n_secs  = len(_sections_of(b))
            # A4 (6 October 2026, later): a total that skipped lines says so,
            # on the screen. Only when it did — so a register with no blank in
            # it renders the bytes it always did (the `/boq/` page golden).
            n_skip = lines_without_amount(b)
            skip = (f'<div style="font-size:.72rem;font-weight:400;color:var(--muted);">'
                    f'{excludes_note(n_skip)}</div>' if n_skip else "")
            rows_html += f"""
            <tr>
              <td class="td-ref">{P.esc(b.get('ref'))}</td>
              <td class="td-muted td-date">{P.esc(b.get('date'))}</td>
              <td class="td-cust">{P.esc(b.get('project_name'))}</td>
              <td>{P.esc(b.get('account_name'))}</td>
              <td class="td-muted col-h">{n_secs} section{"s" if n_secs != 1 else ""} · {n_lines} line{"s" if n_lines != 1 else ""}</td>
              <td class="td-muted col-h">&#8377;&nbsp;{sup:,.0f}</td>
              <td class="td-muted col-h">&#8377;&nbsp;{ins:,.0f}</td>
              <td style="font-weight:700;color:var(--brand);">&#8377;&nbsp;{tot:,.0f}{skip}</td>
              <td class="acts"><a href="{url_for('boq.view_boq', id=bid)}" class="btn-view">&#128269; View</a></td>
            </tr>"""
        table_html = f"""
        <div class="table-wrap tbl-fit"><table>
          <thead><tr>
            <th>BOQ No.</th><th class="nowrap">Date</th><th>Project</th><th>Customer</th>
            <th class="col-h">Size</th><th class="col-h num">Supply</th>
            <th class="col-h num">Installation</th><th class="num">Total</th><th class="acts"></th>
          </tr></thead>
          <tbody>{rows_html}</tbody>
        </table></div>"""
    elif boqs:
        table_html = f"""
        <div class="empty-state">
          <div style="font-size:2rem;">&#128269;</div><br>
          <strong>No BOQs match that search</strong>
          <a href="{url_for('boq.list_boqs')}" class="btn"
             style="display:inline-block;margin-top:1.1rem;">Show all</a>
        </div>"""
    else:
        table_html = f"""
        <div class="empty-state">
          <div style="font-size:2rem;">&#128203;</div><br>
          <strong>No bills of quantities yet</strong>
          <p style="margin-top:.4rem;font-size:.88rem;">
            A BOQ is the priced schedule for a project — sections, areas, and a
            supply and installation rate per line. It bills through RA bills.
          </p>
          <a href="{new_url}" class="btn" style="display:inline-block;margin-top:1.1rem;">+ Create BOQ</a>
        </div>"""

    template = f"""<!DOCTYPE html><html lang="en">
    <head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
    <title>{B.page_title("Bills of Quantities")}</title>{B.HEAD_ICON}
    {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{BOQ_STYLES}{TABLE_FIT_STYLES}
    <style>
      /* Nine columns squeeze the register, and a reference, a date or a
         button that breaks mid-value reads as broken. Text columns may wrap;
         these may not. Page-local: BOQ_STYLES is also loaded by the print
         sheet, whose bytes are golden-hashed. */
      .td-ref, .td-date, .btn-view {{ white-space:nowrap; }}
    </style></head>
    <body>{_nav()}
    <main>
      {alert_html}
      <div class="page-top">
        <h1>BOQ <span>Register</span>
          <span style="font-size:.73rem;font-weight:500;color:var(--muted);margin-left:.5rem;">
            showing {len(rows)} of {len(boqs)}
          </span>
        </h1>
        <div style="display:flex;gap:.7rem;">
          <a href="{dash_url}" class="btn btn-ghost">&#8592; Dashboard</a>
          <a href="{new_url}" class="btn">+ Create BOQ</a>
        </div>
      </div>
      {tiles_html}
      <div class="filter-bar">
        <form method="GET" action="{url_for('boq.list_boqs')}">
          <input type="search" name="q" value="{P.esc(query)}"
                 placeholder="BOQ no., project, customer or site"/>
          <button type="submit" class="filter-tab">Search</button>
        </form>
      </div>
      {table_html}
      <footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE} · BOQ register</p></footer>
    </main></body></html>"""
    return _page(template)


def _document_html(boq: dict, show_rate_breakup: bool = False,
                   screen_notes: bool = False, cover: str = "",
                   portrait: bool = False, show_make: bool = False) -> str:
    """
    The A4 sheet — letterhead, header block, section tables, totals, signature.

    Shared by `/boq/view` and `/boq/print` so the two can never drift apart.
    They differ in exactly one thing, and it is this argument: the view shows
    the rate breakup because whoever is pricing the job needs it, and the print
    does not because it is the copy that goes to the client (§5).

    Everything else — the totals, the amount in words, the letterhead, the
    signature block — is built once, here. `boq_totals()` recomputes from the
    lines rather than reading the stored trio, so a printed sheet can never
    contradict its own lines (§3, property 7).

    ⚠ `screen_notes` (6 October 2026, A4) — `/boq/view` only — adds the
      "excludes N lines with no amount" lines under each subtotal and the
      grand total that skipped any. Never on the print, which does not pass it.

    ⚠ **`cover`, `portrait`, `show_make` (25 Nov 2026, §0 ninetieth block)** —
      `/boq/print` only. `cover` is the PRICE SUMMARY page
      (`_summary_cover()`), placed first in the frame's body so the repeating
      letterhead heads it; `portrait` draws every section through
      `_section_table_portrait()`; `show_make` adds the Make column. All three
      default off, so `/boq/view` draws exactly the sheet it drew.
    """
    sup, ins, total = boq_totals(boq)

    # Escalation columns only earn their millimetres when something is actually
    # escalated — see HIDE_EMPTY_ESCALATION. `_section_table` ANDs this with
    # `show_rate_breakup`, so the two narrowings compose rather than fight.
    show_s_esc = (not HIDE_EMPTY_ESCALATION) or _any_escalation(boq, "supply_escalation_pct")
    show_i_esc = (not HIDE_EMPTY_ESCALATION) or _any_escalation(boq, "install_escalation_pct")

    # Disc % and Net Rate — only for a track where a line carries a discount
    # (6 October 2026, R3). With none, `_section_table()` is called exactly as
    # it always was and the sheet is byte-identical.
    disc_flags = {}
    if any_discount(boq, "supply"):
        disc_flags["show_s_disc"] = True
    if any_discount(boq, "install"):
        disc_flags["show_i_disc"] = True

    if screen_notes:
        disc_flags["screen_notes"] = True
    # The RATE BASIS (21 Nov 2026, §0 83rd block). `split` passes nothing new,
    # so its sheet is byte-identical; the other three hide the empty track,
    # and SITC renames the supply track to the combined one.
    basis = rate_basis_of(boq)
    if basis in ("sitc", "supply_only"):
        disc_flags["show_install"] = False
    elif basis == "installation_only":
        disc_flags["show_supply"] = False
    if basis == "sitc":
        disc_flags["supply_name"] = SITC_TRACK_LABEL
    if show_make:
        disc_flags["show_make"] = True
    if portrait:
        _pf = {k: v for k, v in disc_flags.items()
               if k in ("show_supply", "show_install", "supply_name", "show_make",
                        "show_s_disc", "show_i_disc")}
        sections_html = "".join(_section_table_portrait(boq, s, **_pf)
                                for s in _sections_of(boq))
    else:
        sections_html = "".join(
            _section_table(boq, s, show_s_esc, show_i_esc, show_rate_breakup, **disc_flags)
            for s in _sections_of(boq)
        )
    skipped = lines_without_amount(boq) if screen_notes else 0
    grand_skip = (f'<div class="skip-note">Total {excludes_note(skipped)}</div>'
                  if skipped else "")

    codes    = " + ".join(P.esc(s.get("code")) for s in _sections_of(boq))
    grand_lbl = f"TOTAL ({codes}) &gt;&gt;&gt;&gt;" if codes else "TOTAL &gt;&gt;&gt;&gt;"

    tax_note = ""
    if not PRINT_TAX:
        tax_note = ('<div class="boq-taxnote">GST EXTRA AS APPLICABLE. '
                    'Taxes fall due on the Running Account bill raised against this schedule.</div>')

    # The round-off (31 Oct 2026) — two rows, ONLY on a BOQ whose tick is on
    # and whose total is not already whole. Every BOQ saved before draws
    # exactly the sheet it drew.
    _t, ro, rounded = grand_of(boq)
    round_rows, words_total = "", total
    if abs(ro) >= 0.005:
        words_total = rounded
        round_rows = f"""
        <tr>
          <td class="bg-lbl">ROUND OFF</td>
          <td class="bg-tag"></td><td class="bg-amt"></td>
          <td class="bg-tag"></td><td class="bg-amt">{RO.label(ro)}</td>
        </tr>
        <tr>
          <td class="bg-lbl">GRAND TOTAL</td>
          <td class="bg-tag"></td><td class="bg-amt"></td>
          <td class="bg-tag"></td><td class="bg-amt">{_inr(rounded)}</td>
        </tr>"""

    # The track pair on the grand total — both on a `split` BOQ (the bytes it
    # always printed); one, in the same five-cell row, on the other three.
    g_sup = f'<td class="bg-tag">Supply</td><td class="bg-amt">{_inr(sup)}</td>'
    g_ins = f'<td class="bg-tag">Installation</td><td class="bg-amt">{_inr(ins)}</td>'
    g_none = '<td class="bg-tag"></td><td class="bg-amt"></td>'
    if basis == "sitc":
        g_sup, g_ins = (f'<td class="bg-tag">{SITC_TRACK_LABEL}</td>'
                        f'<td class="bg-amt">{_inr(sup)}</td>'), g_none
    elif basis == "supply_only":
        g_ins = g_none
    elif basis == "installation_only":
        g_sup = g_none
    grand_html = f"""
    <div class="boq-grand">
      <table>
        <tr>
          <td class="bg-lbl">{grand_lbl}</td>
          {g_sup}
          {g_ins}
        </tr>
        <tr>
          <td class="bg-lbl">TOTAL BASIC VALUE</td>
          <td class="bg-tag"></td><td class="bg-amt"></td>
          <td class="bg-tag"></td><td class="bg-amt">{_inr(total)}</td>
        </tr>{round_rows}
      </table>
      <div class="boq-words">{_amount_in_words(words_total)}</div>
      {tax_note}{grand_skip}
    </div>"""

    # ── Header meta, two columns ───────────────────────────────────────
    meta_col_1 = (
        # `quotation._meta()` does NOT escape — it belongs to a module that
        # largely does not (ABOUT.md §7.7), and importing a helper does not
        # import its discipline. Every value handed to it here is user input
        # heading for a printed document, so it is escaped at the call site.
        # ⚠ **The ROOT number, never the revision suffix** (29 Oct 2026, §0
        #   fifty-ninth block, B4). The client's own book has one number per
        #   schedule; which revision it is, is the `Revision` row below and
        #   every screen. `/boq/view` draws this same sheet, and the suffix
        #   is in its heading and its action bar.
        _meta("BOQ No.",       P.esc(P.root_ref(boq.get("ref")))) +
        _meta("Project",       P.esc(boq.get("project_name"))) +
        _meta("Site",          P.esc(boq.get("site_location"))) +
        _meta("Payment Terms", P.esc(boq.get("payment_terms")))
    )
    # "Rate Basis" is INTERNAL-ONLY, for the same reason the base rate and the
    # escalation columns are (§5). Naming the schedule the pricing was derived
    # from — "Mohali Rates", another project's rate contract — on the very sheet
    # where those figures were removed hands back the thing that was withheld:
    # it tells the client there is a reference schedule and what to ask for.
    # `rate_basis_label` stays on the record and on `/boq/view`.
    rate_basis_meta = (_meta("Rate Basis", P.esc(boq.get("rate_basis_label")))
                       if show_rate_breakup else "")

    meta_col_2 = (
        _meta("Date",              P.esc(boq.get("date"))) +
        _meta("Revision",          str(int(_num(boq.get("rev_no"), 0)))) +
        rate_basis_meta +
        _meta("Terms of Delivery", P.esc(boq.get("delivery_terms")))
    )

    to_lines   = [ln for ln in (boq.get("to") or "").strip().split("\n")]
    to_display = ""
    if to_lines and to_lines[0].strip():
        rest = "\n".join(to_lines[1:]).strip()
        to_display = f'<span class="dh-name">{P.esc(to_lines[0])}</span>'
        if rest:
            to_display += f"\n{P.esc(rest)}"

    ship_parts = []
    if not boq.get("ship_same"):
        sname = boq.get("ship_acct_name") or boq.get("account_name") or ""
        if sname:
            ship_parts.append(sname)
        if boq.get("ship_addr"):
            ship_parts.append(boq["ship_addr"])
        scity = ", ".join(x for x in [boq.get("ship_city", ""), boq.get("ship_state", "")] if x)
        if scity or boq.get("ship_pin"):
            ship_parts.append(f"{scity} - {boq.get('ship_pin','')}".strip(" -"))
    ship_html = ""
    if ship_parts:
        ship_html = ('<div class="dh-ship"><span class="dh-lbl">Site / Ship To</span>'
                     f'<div class="dh-body">{P.esc(chr(10).join(ship_parts))}</div></div>')

    notes_html = ""
    if (boq.get("notes") or "").strip():
        notes_html = (f'<div class="tnc-section"><div class="tnc-title">Notes</div>'
                      f'<div style="white-space:pre-wrap;">{P.esc(boq.get("notes"))}</div></div>')

    # ⚠ **"For <company>" prints ONCE, on the right, over the signatory**
    #   (22 October 2026, CLIENT_CHANGES.md §0 fifty-first block). The left
    #   cell used to say it a second time — the only sheet in the app that did;
    #   every other one carries GSTIN / PAN there or nothing. The empty cell is
    #   kept so `.sig-block`'s space-between still pushes the signature right.
    #   Both values are escaped HERE, so the sheet interpolates them as they
    #   are — escaping them again printed `&amp;amp;` for an `&` in a branch.
    comp_br   = P.esc(boq.get("company_branch")) or P.esc(B.COMPANY_NAME)
    signatory = P.esc(boq.get("auth_signatory")) or P.esc(B.COMPANY_SIGNATORY)

    return f"""
<div class="doc-outer boq-outer">
<div class="quotation-doc boq-doc">

  <table class="page-frame">
    <thead><tr><td>
      {B.letterhead_top()}
      <div class="lh-rule"></div>
      <div class="lh-addr">Registered Address: {B.field(B.COMPANY_ADDR, "registered address")}</div>
      <div class="lh-contact">
        Phone: {B.field(B.COMPANY_PHONE, "phone")}<span class="sep">|</span>
        Email: {B.field(B.COMPANY_EMAIL, "e-mail")}
        {f'<span class="sep">|</span>Web: {P.esc(B.COMPANY_WEB)}' if B.COMPANY_WEB else ''}
      </div>
    </td></tr></thead>

    <tfoot><tr><td>
      <div class="lh-foot">
        {P.esc(B.COMPANY_LEGAL or B.COMPANY_NAME)} &middot; BOQ {P.esc(boq.get('ref'))}
        &middot; basic value, taxes extra
      </div>
    </td></tr></tfoot>

    <tbody><tr><td>
{cover}
      <div class="doc-box">
        <div class="doc-title">BILL OF QUANTITIES</div>
        <div class="doc-sub-boq">
          Priced schedule of work &middot; billed progressively through Running Account bills
        </div>

        <div class="doc-header">
          <div class="dh-cell">
            <span class="dh-lbl">To</span>
            <div class="dh-body">{to_display}</div>
            {ship_html}
          </div>
          <div class="dh-cell">{meta_col_1}</div>
          <div class="dh-cell">{meta_col_2}</div>
        </div>
      </div>

      {sections_html}
      {grand_html}
      {notes_html}

      <div class="sig-block">
        <div></div>
        <div>
          <div class="sig-for">For {comp_br}</div>
          <div class="sig-name">{signatory}</div>
        </div>
      </div>
      <div class="sig-note">
        Quantities are provisional and billed as executed. Rates are firm for the
        duration of the project unless varied in writing.
      </div>

    </td></tr></tbody>
  </table>

</div>
</div>"""


def _summary_cover(boq: dict) -> str:
    """
    The PRICE SUMMARY page for the printed BOQ (25 November 2026, §0 ninetieth
    block) — `pricesummary.summary_html()` fed with THIS chain's own figures:
    one row per section from `section_totals()`, the totals from
    `boq_totals()` and the round off from `grand_of()`, the same three calls
    the detail sheet prints from, so the cover matches the sheet to the paisa.

    The columns follow the rate basis the sheet already prints: Supply and
    Installation on `split`, ONE "Supply + Installation (SITC)" column on
    `sitc`, one track on `supply_only` / `installation_only`. An empty
    section prints 0.00, never hidden. The BOQ prints no tax
    (`PRINT_TAX`), so the cover carries the /settings tax line. The terms are
    the BOQ's OWN snapshot, never the live /settings list.
    """
    import pricesummary as PS
    cfg = PS.settings_of()
    basis = rate_basis_of(boq)
    if basis == "sitc":
        heads, pick = [SITC_TRACK_LABEL], (lambda a, b: [a])
    elif basis == "supply_only":
        heads, pick = ["Supply Amount"], (lambda a, b: [a])
    elif basis == "installation_only":
        heads, pick = ["Installation Amount"], (lambda a, b: [b])
    else:
        heads, pick = ["Supply Amount", "Installation Amount"], (lambda a, b: [a, b])
    rows = []
    for i, sec in enumerate(_sections_of(boq)):
        sup, ins = section_totals(boq, sec.get("code"))
        rows.append((str(sec.get("code") or "").strip() or PS.section_letter(i),
                     str(sec.get("title") or ""), pick(_inr(sup), _inr(ins))))
    sup, ins, total = boq_totals(boq)
    totals = [("Total", pick(_inr(sup), _inr(ins)))]
    blank = [None] * (len(heads) - 1)
    if len(heads) > 1:
        totals.append(("Total Basic Value", blank + [_inr(total)]))
    _t, ro, rounded = grand_of(boq)
    if abs(ro) >= 0.005:
        totals += [("Round Off", blank + [RO.label(ro)]),
                   ("Grand Total", blank + [_inr(rounded)])]
    to_name = (str(boq.get("to") or "").strip().split("\n") or [""])[0].strip() \
        or str(boq.get("account_name") or "").strip()
    project = str(boq.get("project_name") or "").strip()
    return PS.summary_html(
        title=cfg["title"], to_name=to_name,
        subject=(project + " Quotation") if project else "",
        heads=heads, rows=rows, totals=totals,
        tax_line=cfg["tax_line"], terms=PS.terms_of(boq))


@boq_bp.route("/view/<id>")
def view_boq(id: str):
    """
    The BOQ on screen — the operations panel, the RA chips, and the sheet.

    Also the **entry point to every document raised from a schedule** — the
    *Raise from this BOQ* bar: draft PO, purchase order, challan, measurement,
    the three RA bills (supply, installation, and both on one merged tax
    invoice), the proforma invoice and the tax invoice — offered only on the
    tip of a revision chain. That bar and `Revise` branch on a single
    `is_tip`, so they cannot disagree.

    This is the INTERNAL view, so it passes `show_rate_breakup=True`: the base
    rate and the escalation percentage stay visible to whoever is pricing or
    revising the job. `/boq/print` is the copy that leaves the building and
    passes False. See §5.
    """
    ensure_demo_boq()
    boq = STORE["boqs"].get(id)
    if not boq:
        return redirect(url_for("boq.list_boqs", msg="BOQ not found.", type="error"))

    sup, ins, total = boq_totals(boq)

    # ── Running Account bills raised against this BOQ (screen only) ─────
    # STORE["ra_bills"] is read directly and the link is built with url_for —
    # `ra.py` imports THIS module, so importing it back would be a cycle. Same
    # one-way trick quotation.py uses for proformas. The collection does not
    # exist until Phase 3, hence the defensive .get().
    ra_rows = sorted(
        ((rid, r) for rid, r in (STORE.get("ra_bills") or {}).items()
         if r.get("boq_id") == id),
        key=lambda kv: int(kv[1].get("ra_no") or 0),
    )
    ra_html = ""
    if ra_rows:
        # A CANCELLED bill shows its number and says so, and shows no figure.
        # A withdrawn claim printed here at its full value alongside the live
        # ones invites the reader to add the strip up and get a total the
        # project does not owe — the same call `/ra/`'s register makes.
        #
        # The status string is matched LITERALLY rather than importing
        # `ra.STATUSES`: boq.py may never import ra.py (§2b), and this is
        # `dashboard._metrics()`'s precedent for `PO_STATUSES`. If the
        # vocabulary is ever renamed, this is the second place to change.
        # ⚠ **THE CHIP IS `claim_subtotal`, AND IT MAY NEVER BE `grand_total`
        #   AGAIN** — ABOUT.md §7 gap 31, closed 8 September 2026.
        #
        #   These chips sit inches from the *Total Basic Value* tile, which is
        #   tax-EXCLUSIVE and says "taxes extra" underneath itself. Rendering a
        #   tax-INCLUSIVE `grand_total` beside it invited the only comparison
        #   the layout affords — add the strip up, read it against the tile —
        #   and made every BOQ claimed to completion look ~18% over-claimed.
        #   That is not hypothetical: `SF/BOQ/26-27/0006` (project Work2) was
        #   investigated as an over-claim on 3 September 2026 and was billed
        #   exactly to its schedule. Its ₹9,585 of claims read as ₹11,310
        #   because ₹1,725 of GST was being compared against a figure that
        #   excludes GST.
        #
        #   `claim_subtotal` is the claim before tax and before deductions, and
        #   it is **the same field, by the same expression, that
        #   `dashboard._billing_metrics()` sums** — which is why that page
        #   always showed Work2 correctly at 100% while this one cried over.
        #   The two screens now answer with the same number because they read
        #   the same number. `net_payable` is NOT the alternative: it nets off
        #   retention, and money withheld from a claim was still claimed
        #   against the schedule.
        #
        #   `tests/test_dashboard_boq_ra.py` asserts the two agree on
        #   Work2-shaped data; changing this line back fails it.
        def _chip(rid, r) -> str:
            void = str(r.get("status") or "").strip().lower() == "cancelled"
            money = ("cancelled" if void else
                     f'&#8377;&nbsp;{float(r.get("claim_subtotal") or 0):,.0f}')
            style = ' style="opacity:.55;"' if void else ""
            return (f'<a class="ra-chip" href="{url_for("ra.view_ra", id=rid)}"'
                    f'{style}>RA{P.esc(r.get("ra_no"))} &middot; '
                    f'{P.esc(r.get("ref"))} &middot; {money}</a>')

        chips = "".join(_chip(rid, r) for rid, r in ra_rows)
        # The unit is written on the strip for the same reason it is written
        # under the tile: the two figures are only comparable because they are
        # the same kind of number, and a reader cannot see that from a bare ₹.
        ra_html = f"""
        <div class="ra-block">
          <span class="ra-lbl">Running Account bills raised</span>
          <div class="ra-strip">{chips}</div>
          <div class="bp-sub" style="margin-top:.4rem;">claimed basic value &middot; taxes extra</div>
        </div>"""

    # ── Proforma and tax invoices raised FROM this BOQ (22 October 2026) ──
    # The same one-way trick as the RA strip: STORE read directly, url_for for
    # the link — `boq.py` may import neither `proforma.py` nor `invoice.py`.
    # The figure is the document's own `subtotal`, the basic value, for the
    # RA chip's reason (gap 31): it sits beside a tax-exclusive tile. A
    # cancelled tax invoice says so and shows no figure, as a cancelled bill.
    inv_chips = []
    for pid, pi in sorted((STORE.get("proformas") or {}).items(),
                          key=lambda kv: str(kv[1].get("ref") or "")):
        if pi.get("boq_id") == id:
            inv_chips.append(
                f'<a class="ra-chip" href="{url_for("proforma.view_proforma", id=pid)}">'
                f'{P.esc(pi.get("ref"))} &middot; &#8377;&nbsp;'
                f'{float(pi.get("subtotal") or 0):,.0f}</a>')
    for tid, ti in sorted((STORE.get("invoices") or {}).items(),
                          key=lambda kv: str(kv[1].get("ref") or "")):
        if ti.get("boq_id") == id:
            void = str(ti.get("status") or "").strip().lower() == "cancelled"
            money = ("cancelled" if void else
                     f'&#8377;&nbsp;{float(ti.get("subtotal") or 0):,.0f}')
            style = ' style="opacity:.55;"' if void else ""
            inv_chips.append(
                f'<a class="ra-chip" href="{url_for("invoice.view_invoice", id=tid)}"'
                f'{style}>{P.esc(ti.get("ref"))} &middot; {money}</a>')
    if inv_chips:
        ra_html += f"""
        <div class="ra-block">
          <span class="ra-lbl">Proforma &amp; tax invoices raised</span>
          <div class="ra-strip">{"".join(inv_chips)}</div>
          <div class="bp-sub" style="margin-top:.4rem;">basic value &middot; taxes extra</div>
        </div>"""

    msg      = request.args.get("msg")
    msg_type = request.args.get("type", "success")
    alert_html = ""
    if msg:
        icon = "&#10003;" if msg_type == "success" else "&#10007;"
        alert_html = f'<div class="alert alert-{P.esc(msg_type)}">{icon} {P.esc(msg)}</div>'

    # Read ONCE, and both controls below branch on it — so this page cannot
    # offer to revise a record it refuses to bill, or the other way round.
    is_tip = id not in superseded_ids()

    # Revising is offered only on the TIP of a chain. A second revision claiming
    # the same parent forks it, and `ra.revision_chain()` cannot say which
    # branch a claim belongs to — so the button disappears once this record has
    # been revised, and says what replaced it instead.
    revise_btn = ""
    if not is_tip:
        newer = next((b for b in STORE["boqs"].values()
                      if str(b.get("supersedes") or "") == id), None)
        revise_btn = (f'<span class="btn btn-ghost" style="opacity:.65;cursor:default;">'
                      f'Revised by {P.esc((newer or {}).get("ref"))}</span>')
    else:
        revise_btn = (f'<a href="{url_for("boq.create_boq", revise=id)}" '
                      f'class="btn btn-ghost">&#8635;&nbsp;Revise</a>')
    # The in-place EDIT (2 Nov 2026, Part 2) — beside Revise, on every BOQ, for
    # whoever the registry lets reach it. Presentation, not the gate.
    import auth as _AUTH_E
    if _AUTH_E.can_reach("boq.edit_boq"):
        revise_btn = (f'<a href="{url_for("boq.edit_boq", id=id)}" '
                      f'class="btn btn-ghost">&#9998;&nbsp;Edit</a>' + revise_btn)

    # ── Start an RA bill against this BOQ ────────────────────────────────
    # A LINK and nothing else. `/ra/create` already builds the whole prefilled
    # claim grid from this BOQ — approved qty, claimed to date, balance, rate —
    # so no part of the entry form lives here, and this is the same one-way
    # `url_for` trick as the RA chips above: `boq.py` may never import `ra.py`
    # (§2b). Without it the only way in was `/ra`'s own BOQ picker, which meant
    # leaving the schedule you were looking at to go and find it again.
    #
    # **One button per leg**, because a bill covers one leg by construction —
    # the leg is chosen before any quantity is entered and a claim row has none
    # of its own. These are the two the picker itself offers. The third RA chip
    # (22 October 2026, below) is not a third leg: it is the merged document.
    #
    # Offered only on the TIP, for the reason the picker filters to the latest
    # revision: a claim is measured against what is approved NOW, and a bill
    # raised against a superseded revision would be measured against a schedule
    # that has already been replaced.
    #
    # ⚠ The picker filters its listing with `ra.latest_revision()` and this
    # module cannot call that without importing `ra.py`, so it uses the tip
    # predicate it already owns. The two agree on every chain reachable through
    # the form — `revision_candidates()` refuses to fork one — and diverge only
    # on a hand-edited fork. Not duplicated here on purpose; see ABOUT.md §7
    # gap 16b for where the shared predicate should live.
    #
    # ⚠ The **Delivery Challan** link rides the same `is_tip` gate, and for the
    # same reason rather than for symmetry: a challan records goods moving
    # against a schedule, and a superseded revision is not the schedule anybody
    # is building from. `/dc/create` refuses one at the route as well — a link
    # is not a guard.
    #
    # ⚠ **Raise Purchase Order** rides the same gate as its neighbours, and for
    # the same reason rather than for symmetry: a superseded revision is not the
    # schedule anybody is building from, so it is not the schedule anybody
    # should be buying for. `/purchase/from-boq` refuses one at the route as
    # well — a link is not a guard.
    #
    # It sits beside **Draft PO** because the two are the ends of one decision:
    # the draft goes out rate-less to be priced, this one is the real order in
    # the ordinary register with the ordinary series. `boq.py` may never import
    # `purchase.py`, so this is `url_for` and nothing else — the same one-way
    # trick as the RA chips, the draft PO and the challan above it.
    # ⚠ **The Measurement chip and CC-2 C1.** A measurement is the installation
    # leg's proof, exactly as the challan is the supply leg's, so it rides the
    # same `is_tip` gate as its neighbours and for the same reason: a superseded
    # revision is not the schedule anybody is measuring against.
    # `/measurement/create` refuses one at the route as well — a link is not a
    # guard.
    #
    # ⚠ **The two RA chips LINK only when the step before them exists**, which
    # is C1's order of working; until then each is drawn greyed with no link
    # and says which step is missing (22 October 2026 — until then it was not
    # drawn at all). THIS IS PRESENTATION AND NOT THE GATE. `ra._c1_refusal()`
    # refuses the typed URL, and `tests/test_c1_order_of_working.py` hits each
    # address directly to prove it. Greying a button is not access control
    # (B5's rule); what it does is stop somebody clicking into a refusal they
    # could have been spared, while still showing that the bill exists.
    #
    # `boq.py` may import neither `ra.py` nor `challan.py` nor `measurement.py`
    # (§2b), so both conditions are read off STORE directly — the same one-way
    # trick every other chip in this bar uses. Whether a sheet COUNTS is
    # `approval.accepted()`'s answer — the same predicate
    # `measurement.feeds_ceiling()` gives `ra.overclaims()` — read through a
    # function-body import of the bottom-of-graph module rather than a literal
    # `== "approved"`, so this chip and the gate cannot disagree about the
    # switch (12 September 2026).
    #
    # ⚠ **EVERY DOCUMENT IS RAISED FROM HERE, and the RA set is THREE — 22
    #   October 2026** (CLIENT_CHANGES.md §0, fifty-first block, Manas's
    #   answers). The client's words: *"every document could be raised from
    #   BoQ only and RA especially all 3 types, Supply, Installation and then
    #   Supply and Installation both"* — and, asked, *"proforma as well … even
    #   TI"*. So the bar below carries all of them, grouped by job:
    #
    #   - **RA · Supply & Installation is the MERGED RA** (CC-2 C3, the
    #     client's own ₹500 + ₹700 = ₹1,200 example) — one tax invoice over an
    #     issued supply bill and an issued installation bill. It opens
    #     `/merged/create` with this schedule already chosen; nothing about the
    #     merge changed.
    #   - **The three RA chips are always DRAWN**, and a chip whose step is
    #     missing is drawn greyed, with no link, and says what to raise first
    #     — Manas's answer, so the client can see the three types exist. A
    #     greyed chip is a `<span>`, never an `<a>`: it cannot be clicked into
    #     the refusal, and the refusal is still `ra._c1_refusal()`'s.
    #   - **Proforma Invoice and Tax Invoice** open `/proforma/from-boq` and
    #     `/invoice/from-boq` — the real documents in their own series, ABOUT.md
    #     §5. `boq.py` imports neither; `url_for` only, as everywhere here.
    #
    #   Each control is drawn only for somebody `auth.can_reach()` says the
    #   gate would admit — the owner's rule (22 September 2026): a control that
    #   can only produce a refusal is not drawn. Presentation, not the gate.
    import approval as _AP
    import auth as _AUTH
    _chain = _ancestor_ids(id) | {id}
    _has_dc = any(str(dc.get("boq_id") or "") in _chain
                  for dc in (STORE.get("delivery_challans") or {}).values())
    _has_ms = any(str(m.get("boq_id") or "") in _chain and _AP.accepted(m)
                  for m in (STORE.get("measurements") or {}).values())
    # An issued bill per leg is what `/merged/create` can pair. Read off STORE
    # with the status matched literally, the chip's own precedent above —
    # `boq.py` may not import `ra.py` or `merged_ra.py`. A status that is
    # neither draft nor cancelled reads as issued, which is `ra.status_of()`'s
    # own default. The merge page still says which bill is unavailable and why.
    _issued_legs = {str(r.get("leg") or "")
                    for r in (STORE.get("ra_bills") or {}).values()
                    if str(r.get("boq_id") or "") in _chain
                    and str(r.get("status") or "").strip().lower()
                    not in ("draft", "cancelled")}
    _has_pair = {"supply", "installation"} <= _issued_legs

    def _raise(endpoint: str, href: str, label: str, live: bool = True,
               why: str = "") -> str:
        """
        One control: a link, a greyed chip that says why, or nothing.

        The URL is built at the call site with a LITERAL endpoint, so the
        reachability sweep and `tests/test_import_directions.py` can see every
        link this bar draws; `endpoint` is what `can_reach()` is asked about.
        """
        if not _AUTH.can_reach(endpoint):
            return ""
        if not live:
            return (f'<span class="btn btn-ghost rb-off" aria-disabled="true" '
                    f'title="{P.esc(why)}">&#43;&nbsp;{label}</span>')
        return (f'<a href="{href}" '
                f'class="btn btn-ghost">&#43;&nbsp;{label}</a>')

    def _group(title: str, *controls) -> str:
        inner = "".join(c for c in controls if c)
        return (f'<div class="rb-group"><span class="rb-lbl">{title}</span>'
                f'{inner}</div>') if inner else ""

    raise_html = ""
    if is_tip:
        why_dc = "Raise a delivery challan first — supply is claimed against material that has gone out."
        why_ms = "Raise a measurement sheet first — installation is claimed against work measured."
        # ⚠ **RA · Supply & Installation now RAISES both legs** (28 October
        #   2026, §0's fifty-eighth block, item 6), instead of only merging
        #   two that already exist. `/raboth/create` writes the supply leg,
        #   the installation leg and the merged tax invoice in ONE POST,
        #   atomically — so the chip is never greyed for want of two issued
        #   bills, and `why_pair` is kept only for the case where this
        #   schedule already HAS a live merge on both legs, which
        #   `/merged/create` still owns.
        why_pair = ("Needs an issued RA &middot; Supply and an issued RA &middot; Installation "
                    "first — this one invoice stacks the two.")
        # ⚠ **ALL THREE RA CHIPS ARE LIVE FROM 28 OCTOBER 2026** (§0's
        #   fifty-eighth block, item 6). The C1 PREREQUISITE is switched off
        #   (`ra.C1_PREREQUISITE`), so a claim no longer waits for a delivery
        #   challan or a measurement sheet to exist — and **greying a chip the
        #   gate would now admit is the converse of this bar's own rule**: a
        #   control is hidden or greyed only where it could produce nothing
        #   but a refusal, and here it would produce a form.
        #
        #   `_has_dc` / `_has_ms` are still read, and are still what the hint
        #   below is written from: the step is no longer REQUIRED but it is
        #   still the better order, and the bar says so instead of refusing.
        #   Re-arming `ra.C1_PREREQUISITE` is one line there and this bar then
        #   wants its `live=` arguments back — they are kept in the hint
        #   wording so nothing has to be reinvented.
        # "RA · Supply (SITC)" on an SITC schedule (21 Nov 2026, §0 83rd
        # block): the combined rate is billed on the supply leg.
        # ⚠ **An RA action the RATE BASIS makes impossible is drawn
        #   DISABLED with a one-line reason** (23 November 2026, §0
        #   eighty-seventh block, item 4b). A schedule whose basis carries no
        #   installation rate (SITC, Supply only) can only refuse an
        #   installation claim, and one with no supply rate (Installation
        #   only) a supply claim — and RA · Supply & Installation needs both.
        #   The `rate_basis_problems()` invariant guarantees the missing track
        #   is empty, so the basis alone decides. Presentation only: the
        #   server-side refusal (no line priced on the leg) is unchanged. A
        #   `split` schedule — every BOQ saved before 21 November — draws
        #   exactly what it did.
        _basis = rate_basis_of(boq)
        _no_leg, _why_basis = "", ""
        if _basis in ("sitc", "supply_only"):
            _no_leg = "installation"
            _why_basis = ("Not possible on this BOQ: its rate basis is "
                          + P.esc(RATE_BASIS_LABELS[_basis])
                          + " — it carries no installation rate"
                          + (", and the combined rate is billed on "
                             "RA · Supply (SITC)" if _basis == "sitc" else "")
                          + ".")
        elif _basis == "installation_only":
            _no_leg = "supply"
            _why_basis = ("Not possible on this BOQ: its rate basis is "
                          "Installation only — it carries no supply rate.")
        ra_sup = _raise("ra.create_ra",
                        url_for("ra.create_ra", boq=id, leg="supply"),
                        f"RA &middot; {supply_leg_label(boq)}",
                        live=_no_leg != "supply", why=_why_basis)
        ra_ins = _raise("ra.create_ra",
                        url_for("ra.create_ra", boq=id, leg="installation"),
                        "RA &middot; Installation",
                        live=_no_leg != "installation", why=_why_basis)
        # ⚠ **ONE call site, and the endpoint it asks `can_reach()` about is
        #   the route it links to.** `raboth.create_both` is classified
        #   `ra.create`, the same permission the two single-leg chips need, so
        #   nobody is offered a control the gate would refuse.
        ra_both = _raise("raboth.create_both",
                         url_for("raboth.create_both", boq=id),
                         "RA &middot; Supply &amp; Installation",
                         live=not _no_leg, why=_why_basis)
        groups = "".join((
            _group("Purchase",
                   _raise("po_draft.create_po",
                          url_for("po_draft.create_po", boq=id),
                          "Product Inquiry"),
                   _raise("purchase.from_boq",
                          url_for("purchase.from_boq", boq_id=id), "Raise Purchase Order")),
            _group("Site",
                   _raise("challan.create_dc",
                          url_for("challan.create_dc", boq=id), "Delivery Challan"),
                   _raise("measurement.create_ms",
                          url_for("measurement.create_ms", boq=id), "Measurement")),
            _group("RA bills", ra_sup, ra_ins, ra_both),
            _group("Invoices",
                   _raise("proforma.from_boq",
                          url_for("proforma.from_boq", boq_id=id), "Proforma Invoice"),
                   _raise("invoice.from_boq",
                          url_for("invoice.from_boq", boq_id=id), "Tax Invoice")),
            # 26 Nov 2026 (§0 ninety-second block): a payment is recorded
            # against the BOQ's running account, optionally tagged to a bill.
            # Links only (`receipt.py` imports `ra.py`, which imports this).
            _group("Payments",
                   _raise("receipt.new_receipt",
                          url_for("receipt.new_receipt", boq=id), "Record payment"),
                   _raise("receipt.statement",
                          url_for("receipt.statement", boq=id),
                          "Statement of account").replace("&#43;&nbsp;", "", 1)),
        ))
        # The reasons are printed, not only put in a tooltip: the owner works
        # from a phone, and a phone has no hover.
        # ⚠ **The hint is now ADVICE, not a list of refusals** (28 October
        #   2026). It names the step that is missing and says the claim can be
        #   raised anyway and against what — which is the honest thing to put
        #   in front of somebody now that the order is a recommendation. A
        #   greyed chip would say the same thing by refusing, and the client
        #   asked for it not to.
        advice = []
        if not _has_dc:
            advice.append("RA &middot; Supply: no delivery challan on this "
                          "schedule yet &mdash; the claim can still be raised "
                          "and is capped at the BOQ quantity")
        if not _has_ms:
            advice.append("RA &middot; Installation: no approved measurement "
                          "sheet yet &mdash; the claim can still be raised and "
                          "is capped at the BOQ quantity until there is one")
        # The basis reason is PRINTED as well as put in the chip's title —
        # the owner works from a phone, and a phone has no hover.
        if _no_leg and (ra_sup or ra_ins or ra_both):
            advice.insert(0, _why_basis)
        hint_html = ""
        if advice:
            hint_html = ('<div class="rb-hint">&#9432;&nbsp;'
                         + " &middot; ".join(advice) + "</div>")
        if groups:
            raise_html = f'\n<div class="raise-bar">{groups}{hint_html}</div>\n'

    # ── Delete ───────────────────────────────────────────────────────────
    # Drawn only for somebody the gate would actually let through — the same
    # rule as the nav and the register rows (`auth.can_reach()`, ABOUT.md §2g).
    # ⚠ **This is presentation, not the gate.** `/boq/delete/<id>` is in
    # `ROUTE_PERMISSIONS` and refuses a typed URL on its own; hiding the button
    # only spares a click into a refusal. ⚠ It is **no longer in
    # `auth.OWNER_ONLY`** (21 October 2026, CLIENT_CHANGES.md §0 fifty-second
    # block) — `boq.delete` alone now decides, so this button is drawn for a
    # Director too, and `cascade.py` still names the closure before it.
    #
    # Offered on the tip only, and for the route's own reason rather than for
    # symmetry with its neighbours: `delete_boq()` refuses a superseded record
    # outright, because the newer revision's `supersedes` would dangle.
    del_btn = ""
    if is_tip and _AUTH.can_reach("boq.delete_boq"):
        del_btn = (f'\n    <a href="{url_for("boq.delete_boq", id=id)}" '
                   f'class="btn btn-ghost" '
                   f'style="color:#b91c1c;border-color:#fecaca;">'
                   f'&#128465;&nbsp;Delete</a>')

    n_lines = sum(1 for li in boq.get("line_items", []) if not li.get("is_header"))
    # A4: a total that skipped lines says so — on the screen only.
    n_skip = lines_without_amount(boq)
    panel_skip = f" &middot; {excludes_note(n_skip)}" if n_skip else ""
    panel_html = f"""
    <div class="boq-panel">
      <div class="bp-head">
        <div>
          <div class="bp-title">Project Schedule</div>
          <div style="margin-top:.35rem;font-weight:700;">{P.esc(boq.get('project_name'))}</div>
          <div class="bp-sub">{P.esc(boq.get('site_location'))}</div>
        </div>
      </div>
      <div class="bp-grid">
        <div class="bp-cell">
          <div class="bp-lbl">Supply</div>
          <div class="bp-val">&#8377;&nbsp;{sup:,.0f}</div>
        </div>
        <div class="bp-cell">
          <div class="bp-lbl">Installation</div>
          <div class="bp-val">&#8377;&nbsp;{ins:,.0f}</div>
        </div>
        <div class="bp-cell">
          <div class="bp-lbl">Total Basic Value</div>
          <div class="bp-val" style="color:var(--brand);">&#8377;&nbsp;{total:,.0f}</div>
          <div class="bp-sub">taxes extra{panel_skip}</div>
        </div>
        <div class="bp-cell">
          <div class="bp-lbl">Size</div>
          <div class="bp-val">{n_lines}</div>
          <div class="bp-sub">priced lines in {len(_sections_of(boq))} section(s)</div>
        </div>
      </div>
      {ra_html}
    </div>"""

    # ── Blanks, said quietly (6 October 2026, the §0 forty-fifth block, A3) ──
    # "N lines have no rate, M lines have no quantity" — grey, never amber,
    # never a block: a blank is what the client wrote. Screen only
    # (`BOQ_VIEW_STYLES` hides it in print; `/boq/print` never draws it).
    # ⚠ It REPLACES the 30 September amber note "N lines have a quantity but
    #   no rate", which read a 0 rate as no rate. A 0 is a rate now (A1), and on
    #   a record saved before this date a 0 cannot be told from a blank, so it
    #   is not counted (`lines_not_priced()`).
    quiet = blank_summary(len(lines_not_priced(boq)), len(lines_without_qty(boq)))
    unpriced_html = (f'<div class="quiet-note" id="blank-note">{P.esc(quiet)}.</div>'
                     if quiet else "")

    # ── HSN / SAC (29 October 2026, §0 fifty-ninth block, A1) ────────────
    # ⚠ **Both notes sit ABOVE the document**, which `BOQ_VIEW_STYLES` and
    #   `PRINT_EDGE_CSS` withhold from paper, so neither reaches the printed
    #   schedule. The button is drawn only for a reader the gate admits and
    #   only on the tip, and the note only when a code is actually missing —
    #   so a complete schedule renders byte-for-byte what it did.
    hsn_btn, hsn_note = "", ""
    if is_tip:
        _entries = _hsn_entries(boq)
        if _AUTH.can_reach("boq.fill_hsn"):
            hsn_btn = (f'\n    <a href="{url_for("boq.fill_hsn", id=id)}" '
                       f'class="btn btn-ghost">HSN / SAC</a>')
            hsn_note = HF.screen_note(_entries,
                                      url_for("boq.fill_hsn", id=id), "schedule")
        else:
            hsn_note = HF.screen_note(_entries, "", "schedule")

    # The page edge (26 Oct 2026): margin 0, kept inside the page — LAST, after
    # BOQ_STYLES' landscape @page, whose margin it replaces. In the function
    # body: the BOQ takes one constant from the print leaf, not a module edge.
    import docsheet as _DS

    template = f"""<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title(str(boq.get('ref') or '') + " BOQ")}</title>
  {B.HEAD_ICON}
  {BASE_STYLES}{VIEW_DOC_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{BOQ_STYLES}{BOQ_DOC_STYLES}{BOQ_VIEW_STYLES}{HF.NOTE_CSS if hsn_note else ""}{_DS.PRINT_EDGE_STYLES}
  {BOQ_DOC_SCRIPT}
</head>
<body>
{_nav()}
<main>

<div class="screen-acts">
  <h1 style="font-size:1.35rem;font-weight:700;letter-spacing:-.3px;">
    BOQ <span style="color:var(--brand);">{P.esc(boq.get('ref'))}</span>
  </h1>
  <div style="display:flex;gap:.7rem;flex-wrap:wrap;">
    <a href="{url_for('boq.list_boqs')}" class="btn btn-ghost">&#8592; All BOQs</a>
    <a href="{url_for('boq.create_boq')}" class="btn btn-ghost">+ New</a>
    {revise_btn}{hsn_btn}{del_btn}
    <a href="{url_for('boq.print_boq', id=id)}" class="btn">&#128438;&nbsp;Print</a>
  </div>
</div>
{raise_html}
{alert_html}{_editlog_band(boq)}{BX.boq_band_html(chain_ids(id))}
{panel_html}
{unpriced_html}
{hsn_note}

{_document_html(boq, show_rate_breakup=True, screen_notes=True)}

<footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE}</p></footer>
</main></body></html>"""
    return _page(template)


@boq_bp.route("/print/<id>")
def print_boq(id: str):
    """
    The issued BOQ — the sheet that goes to the client, and nothing else.

    It renders the same `_document_html()` as `/boq/view` with one difference:
    `show_rate_breakup=False`, so the base rate columns and the escalation
    columns are not emitted at all. That is a decision the client made on
    10 Aug 2026 — the escalated U/ Rate is what was agreed and what they are
    billed against; how it was arrived at is our side of the negotiation. See
    ABOUT.md §5.

    **Nothing about the record changes.** `supply_base_rate`,
    `install_base_rate` and both escalation percentages stay on every line, stay
    in the database, and stay on `/boq/view`. This route omits three columns
    from one table; it does not compute anything differently, and
    `test_boq_print_columns.py` pins the subtotals to prove it.

    No `_nav()` and no operations panel — the `.no-print` bar is the only screen
    furniture, exactly as `ra.print_ra()` does it one chain over.
    """
    ensure_demo_boq()
    boq = STORE["boqs"].get(id)
    if not boq:
        return redirect(url_for("boq.list_boqs", msg="BOQ not found.", type="error"))

    import docsheet as _DS   # the page edge, as `view_boq()` takes it
    import auth as _AUTH
    import pricesummary as PS

    # The PRICE SUMMARY cover and the ORIENTATION (25 Nov 2026, §0 ninetieth
    # block). The BOQ's own default is landscape, the page it always printed,
    # so a BOQ nobody touches prints the same detail layout as before.
    orient   = PS.orientation_of(boq, PS.LANDSCAPE)
    portrait = orient == PS.PORTRAIT
    cover    = _summary_cover(boq) if PS.is_on(boq) else ""
    switch   = PS.orientation_toolbar(
        url_for("boq.set_print_orientation", id=id), orient,
        _AUTH.can_reach("boq.set_print_orientation"))
    # The amber payment note (26 Nov 2026): screen only, and only when the
    # cover prints the terms it adds up.
    if cover:
        switch = PS.payment_note_html(PS.terms_of(boq)) + switch

    template = f"""<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title(str(boq.get('ref') or '') + " BOQ")}</title>
  {B.HEAD_ICON}
  {BASE_STYLES}{VIEW_DOC_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{BOQ_STYLES}{BOQ_DOC_STYLES}{_DS.PRINT_EDGE_STYLES}{BOQ_PRINT_STYLES}{PS.SUMMARY_CSS if cover else ""}{BOQ_PORTRAIT_STYLES if portrait else ""}
  <style>
    @media print {{ .no-print {{ display:none !important; }} }}
  </style>
  {BOQ_DOC_SCRIPT}
</head>
<body>
<main>

<div class="screen-acts no-print">
  <h1 style="font-size:1.35rem;font-weight:700;letter-spacing:-.3px;">
    BOQ <span style="color:var(--brand);">{P.esc(boq.get('ref'))}</span>
  </h1>
  <div style="display:flex;gap:.7rem;flex-wrap:wrap;">
    <a href="{url_for('boq.view_boq', id=id)}" class="btn btn-ghost">&#8592; Back to BOQ</a>
    <a href="{url_for('boq.list_boqs')}" class="btn btn-ghost">All BOQs</a>
    {switch}
    <button class="btn" onclick="window.print()">&#128438;&nbsp;Print</button>
  </div>
</div>

{_document_html(boq, show_rate_breakup=False, cover=cover, portrait=portrait,
                show_make=any_make(boq))}

</main></body></html>"""
    return _page(template)


@boq_bp.route("/print/<id>/orientation", methods=["POST"])
def set_print_orientation(id: str):
    """
    The Portrait / Landscape switch on `/boq/print` (25 Nov 2026, §0
    ninetieth block, R5): stores `print_orientation` on the BOQ and goes back
    to the print. A print preference, not content: no edit-log row, no
    revision, and anything but the two values is refused with nothing written.
    """
    import pricesummary as PS
    boq = STORE["boqs"].get(id)
    if not boq:
        return redirect(url_for("boq.list_boqs", msg="BOQ not found.", type="error"))
    v = PS.orientation_value(request.form.get(PS.FIELD_ORIENT))
    if v:
        import editlog as _EL
        _EL.record(boq, PS.orientation_change(boq, v, PS.LANDSCAPE), _actor_id())
        boq[PS.FIELD_ORIENT] = v
    return redirect(url_for("boq.print_boq", id=id))


# =============================================================================
# CREATE — the line editor
# =============================================================================
#
# The editor is a browser-side model serialised into one hidden field on
# submit, the same shape of thing as the quotation's `selections_json` and for
# the same reason: the area quantity boxes on a line depend on which section
# the line is in, so the field set is not fixed and parallel form-field lists
# (purchase.py's simpler pattern) cannot express it.
#
# `_BOQ_JS` is a PLAIN string, not an f-string, so its braces are written once
# — the DASH_STYLES precedent. It is interpolated into the page as a value, so
# nothing in here needs doubling. It also no longer has to dodge `{{` and `{%`:
# this module returns finished HTML rather than re-rendering it through Jinja
# (see "why these views do not call render_template_string" below). The
# spaced-out object literals are left as they are — they read better anyway.
# =============================================================================

def _spec_catalog_json() -> str:
    """
    The specification library, shaped for the picker.

    Sent whole rather than fetched per keystroke — 56 clauses is a few hundred
    KB and the app has no API layer; the address book is embedded the same way
    (`address.picker_payload()`). `variants` comes across in full because the
    variant dropdown has to repopulate when the spec changes, with no round
    trip.

    Note what is NOT sent: nothing that would let the browser write back. The
    picker copies values onto a line and the line owns them from then on.
    """
    ensure_demo_specs()
    return _json_for_script({
        sid: {
            "code":       s.get("code") or "",
            "title":      s.get("title") or "",
            "category":   s.get("category") or "Other",
            "spec_text":  s.get("spec_text") or "",
            "supply_hsn": s.get("supply_hsn") or "",
            "install_sac": s.get("install_sac") or "",
            "supply_gst_rate":  s.get("supply_gst_rate") or "",
            "install_gst_rate": s.get("install_gst_rate") or "",
            "variants": [{
                "label":  v.get("label") or "",
                "unit":   v.get("unit") or "",
                "s_base": v.get("default_supply_base_rate"),
                "i_base": v.get("default_install_base_rate"),
            } for v in (s.get("variants") or [])],
        }
        for sid, s in STORE["specs"].items()
    })


def _demo_form_payload() -> tuple:
    """
    The seeded BOQ, shaped for the create form's editor.

    Reads the seeded *record* rather than `demo_data` directly, so what the form
    loads is exactly what `/boq/view` shows: one source, no second copy of the
    schedule to drift.
    """
    ensure_demo_boq()
    return _form_payload_from(STORE["boqs"].get(DD.BOQ_META["id"]))


def _form_payload_from(src: dict) -> tuple:
    """
    Any BOQ record, shaped for the create form's editor.

    Returns `(boot, prefill)` — the editor's JSON model, and the plain form
    fields (project, customer, terms) that sit outside it.

    The record's line items are converted back into the editor's shape, which is
    a lossless round trip because the editor's fields are a superset of what a
    line stores — the one asymmetry is `total_qty`, which the editor derives
    from the area boxes whenever the section declares areas, so it is only
    carried across for sections that declare none.

    Nothing is written to STORE. This fills the form; the user still presses
    Create, and can edit anything first.

    ⚠ **`line_id` is carried, and that is what makes `?revise=` correct** as
      well as `?demo=1`. A revision posts the previous revision's lines with
      their ids, so a surviving line keeps its id through `_clean_lines()` and
      every RA claim raised against the old revision still matches it. Dropping
      the id here would re-mint all of them and orphan the whole claim history —
      silently, which is the whole reason §3 property 0 exists.
    """
    if not src:
        return {"sections": [{"code": "A", "title": "", "areas": []}], "lines": []}, {}

    areas_by_code = {s["code"]: (s.get("areas") or []) for s in src["sections"]}

    def _s(v):
        """A stored number as the string the editor holds. None stays blank."""
        if v is None:
            return ""
        return f"{v:g}" if isinstance(v, float) else str(v)

    lines = []
    for li in src["line_items"]:
        row = {
            # Carried so the editor posts it back and `_clean_lines()` keeps it.
            # Without this the prefilled form re-mints every id on save and
            # every claim against the demo BOQ is orphaned.
            "line_id":        li.get("line_id", ""),
            "item_no":        li["item_no"],
            "parent_item_no": li["parent_item_no"],
            "section":        li["section"],
            "is_header":      bool(li["is_header"]),
            "description":    li["description"],
            "remark":         li.get("remark", ""),
            "unit":           li.get("unit", ""),
            "area_qty":       {k: _s(v) for k, v in (li.get("area_qty") or {}).items()},
            # Derived from the area boxes when the section has any, so sending
            # it would be sending a figure the editor is about to recompute.
            "total_qty":      "" if areas_by_code.get(li["section"]) else _s(li["total_qty"]),
            "supply_base_rate":      _s(li["supply_base_rate"]),
            "supply_escalation_pct": _s(li["supply_escalation_pct"]),
            "supply_rate":           _s(li["supply_rate"]),
            "supply_hsn":            li.get("supply_hsn", ""),
            "supply_gst_rate":       _s(li["supply_gst_rate"]),
            "install_base_rate":      _s(li["install_base_rate"]),
            "install_escalation_pct": _s(li["install_escalation_pct"]),
            "install_rate":           _s(li["install_rate"]),
            "install_sac":            li.get("install_sac", ""),
            "install_gst_rate":       _s(li["install_gst_rate"]),
            # 6 October 2026 (R3). Absent on the record reads as a blank box.
            "supply_disc_pct":        _s(li.get("supply_disc_pct")),
            "install_disc_pct":       _s(li.get("install_disc_pct")),
        }
        if row["is_header"]:
            # A header carries the clause and nothing else; blanking the rest
            # keeps the editor's own rule ("a header has no numbers") true of
            # what it is handed, not just of what it saves.
            for k in ("unit", "total_qty", "supply_base_rate", "supply_escalation_pct",
                      "supply_rate", "supply_hsn", "supply_gst_rate",
                      "install_base_rate", "install_escalation_pct",
                      "install_rate", "install_sac", "install_gst_rate",
                      "supply_disc_pct", "install_disc_pct"):
                row[k] = ""
            row["area_qty"] = {}
        lines.append(row)

    boot = {
        "sections": [{"code": s["code"], "title": s.get("title", ""),
                      "areas": list(s.get("areas") or [])} for s in src["sections"]],
        "lines": lines,
    }

    prefill = {
        "project_name":     src.get("project_name", ""),
        "site_location":    src.get("site_location", ""),
        "rate_basis_label": src.get("rate_basis_label", ""),
        # Carried forward by a revision and shown by the edit (21 Nov 2026).
        RATE_BASIS_KEY:     rate_basis_of(src),
        "account_name":     src.get("account_name", ""),
        "contact_person":   src.get("contact_person", ""),
        "bill_city":        src.get("bill_city", ""),
        "bill_state":       src.get("bill_state", ""),
        "bill_gstin":       src.get("bill_gstin", ""),
        "payment_terms":    src.get("payment_terms", ""),
        "delivery_terms":   src.get("delivery_terms", ""),
        "notes":            src.get("notes", ""),
    }
    return boot, prefill


# The import flags on the editor (Import BOQ from Excel, 29 September 2026).
#
# ⚠ **A separate constant, emitted by `/boq/create` alone, and NOT a rule in
#   `BOQ_STYLES`.** Eight screen pages load `BOQ_STYLES` and four of them are
#   golden-pinned in `tests/test_page_golden.py`; a rule only the editor draws
#   would move four digests for markup those pages never render — the
#   `BOQ_DOC_STYLES` precedent. It is on every `/boq/create`, imported or not,
#   because the flags ride inside `boq_json` and survive a rejected POST.
BOQ_IMPORT_STYLES = """
<style>
  .ls-flag { display:inline-block; margin-right:.45rem; padding:0 .4rem;
             border-radius:999px; font-size:.7rem; font-weight:700;
             background:#fef3c7; color:#92400e; border:1px solid #fcd34d; }
  .lc-flags { margin:0 0 .8rem; padding:.5rem .7rem .5rem 1.6rem; font-size:.8rem;
              background:#fffbeb; border:1px solid #fcd34d; border-radius:8px; }

  /* A box a refused save found WRONG (30 September 2026; from 6 October 2026
     never a box found empty — A3): a ring and an outer glow in the app's own
     accent, a "!" badge so the mark does not rest on colour alone, and a soft
     pulse — off under reduced motion. */
  /* The glow is branding.RED (#D5121A) at partial strength: --brand-lt is
     the pale tint used for surfaces and does not read as a glow on white. */
  .needs { border-color:var(--brand) !important;
           box-shadow:0 0 0 2px var(--brand), 0 0 12px 3px rgba(213,18,26,.32);
           animation:needs-pulse 1.8s ease-in-out infinite; }
  @keyframes needs-pulse {
    0%, 100% { box-shadow:0 0 0 2px var(--brand), 0 0 6px 1px rgba(213,18,26,.22); }
    50%      { box-shadow:0 0 0 2px var(--brand), 0 0 18px 5px rgba(213,18,26,.40); }
  }
  @media (prefers-reduced-motion: reduce) { .needs { animation:none; } }
  .has-needs { position:relative; }
  .has-needs::after { content:"!"; position:absolute; top:-.4rem; right:-.4rem;
                      width:1.15rem; height:1.15rem; border-radius:50%;
                      background:var(--brand); color:#fff; font-size:.72rem;
                      font-weight:800; line-height:1.15rem; text-align:center;
                      pointer-events:none; box-shadow:0 0 0 2px #fff; }
  .chip-auto, .chip-ls { display:inline-block; margin-left:.3rem; padding:0 .38rem;
                         border-radius:999px; font-size:.66rem; font-weight:700;
                         letter-spacing:.02em; vertical-align:middle; text-transform:none; }
  .chip-auto { background:#eef2ff; color:#3730a3; border:1px solid #c7d2fe; }
  .chip-ls   { background:#fef3c7; color:#92400e; border:1px solid #fcd34d; }
  /* "RO" on the sheet (1 October 2026) — grey, the "not priced" chip's colours. */
  .chip-ro   { display:inline-block; margin-left:.3rem; padding:0 .38rem;
               border-radius:999px; font-size:.66rem; font-weight:700;
               letter-spacing:.02em; vertical-align:middle;
               background:#f1f5f9; color:#475569; border:1px solid #cbd5e1; }
  /* What a child line belongs to (30 September 2026): the collapsed header's
     "<parent> ›", and the strip above Description — its text clamped to two
     lines, a click opens it. A parent that cannot be found is soft amber. */
  .ls-ctx { flex:0 1 auto; max-width:38%; min-width:0; overflow:hidden;
            text-overflow:ellipsis; white-space:nowrap; color:var(--muted);
            font-size:.78rem; font-weight:400; }
  .ls-ctx:empty { display:none; }
  .ls-ctx.is-miss { color:#b45309; }
  .lc-ctx { display:flex; flex-wrap:wrap; align-items:baseline; gap:.2rem .45rem;
            margin-top:.8rem; padding:.45rem .65rem; font-size:.78rem; line-height:1.45;
            background:var(--surface, #fff); border:1px solid var(--border);
            border-left:3px solid var(--navy); border-radius:8px; color:var(--navy); }
  .lc-ctx.is-none { display:none; }
  .lc-ctx.is-miss { background:#fffbeb; border-color:#fcd34d;
                    border-left-color:var(--saffron); color:#92400e; }
  .lc-ctx-lbl { font-weight:700; white-space:nowrap; }
  .lc-ctx-txt { flex:1 1 16rem; min-width:0; overflow:hidden; cursor:pointer;
                display:-webkit-box; -webkit-box-orient:vertical;
                -webkit-line-clamp:2; line-clamp:2; }
  .lc-ctx.is-open .lc-ctx-txt { display:block; -webkit-line-clamp:unset;
                                line-clamp:none; overflow:visible; }
  .lc-ctx.is-miss .lc-ctx-txt { cursor:default; }
  .lc-ctx-make { font-weight:600; white-space:nowrap; }
  .lc-flags .lc-flags-ctx { list-style:none; margin-left:-.9rem; font-weight:700;
                            color:var(--navy); }

  /* The quiet note (6 October 2026, the §0 forty-fifth block, A3): "N lines
     have no rate, M lines have no quantity". Grey — a blank is an answer. It
     replaced the red band, the "Not priced (₹0)" button and the soft amber
     ring on a blank unit, each a mark on a blank. */
  .quiet-note { margin:0 0 1rem; padding:.45rem .8rem; font-size:.82rem;
                color:var(--muted); background:var(--surface, #f8fafc);
                border:1px solid var(--border); border-radius:8px; }
  .lc-kidunit { display:flex; flex-wrap:wrap; align-items:end; gap:.6rem;
                margin-top:.8rem; padding:.5rem .6rem; border:1px dashed var(--border);
                border-radius:8px; background:var(--surface); }
  .lc-kidunit .form-group { width:170px; margin:0; }
  .lc-kidunit-note { font-size:.74rem; color:var(--muted); padding-bottom:.45rem; }

  /* The rate table's fourth figure, Disc % (6 October 2026, R3). Restated
     HERE, not in BOQ_STYLES: four register pages hash BOQ_STYLES
     (tests/test_page_golden.py), and the editor is the one page that draws
     this table. Loaded after BOQ_STYLES, so the later rule wins. */
  .lc-rates { grid-template-columns:104px 130px 100px minmax(200px,1fr) 120px;
              max-width:900px; }
  @media screen and (max-width:520px) {
    .lc-rates { grid-template-columns:repeat(2,1fr); }
  }
</style>
"""


_BOQ_JS = """
<script>
/* ═══ THE BOQ EDITOR ════════════════════════════════════════════════════
   MODEL is the single source of truth. Every input writes into it and the
   affected block re-renders from it; nothing is ever read back out of the
   DOM. On submit the whole thing is serialised into #boq_json.

   Re-rendering the whole editor on every keystroke would lose the caret, so
   only the changes that alter the SHAPE of a row (its section, or whether it
   is a specification header) trigger a re-render. Plain value edits write
   into MODEL and stop there. */

var MODEL = BOQ_BOOT;
var SPECS = BOQ_SPECS;
var ADDR_BOOK = BOQ_ADDR;
/* The shared unit list (29 Oct 2026, §0 fifty-ninth block, B3) — `units.py`,
   the leaf, so the dropdown here and every server-rendered form offer the
   same seven plus whatever an Owner added at /settings. */
var UNIT_LIST = BOQ_UNITS;
/* The guided fix (30 September 2026) — {imported, refused}, set by the page in
   a script block of its own. Absent (a test harness, an old page) is {}. */
var GUIDE = (typeof BOQ_GUIDE !== 'undefined' && BOQ_GUIDE) || {};

function el(id) { return document.getElementById(id); }

function esc(s) {
  return String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function secByCode(code) {
  for (var i = 0; i < MODEL.sections.length; i++) {
    if (MODEL.sections[i].code === code) return MODEL.sections[i];
  }
  return null;
}

function num(v) { var n = parseFloat(String(v).replace(/,/g, '')); return isNaN(n) ? 0 : n; }

/* ── Sections ─────────────────────────────────────────────────────────
   Areas are typed as a comma-separated list because they are short labels
   ("External", "L0", "T1") and a repeating-row editor for two of them is
   more furniture than the job needs. */
function renderSections() {
  var h = '';
  for (var i = 0; i < MODEL.sections.length; i++) {
    var s = MODEL.sections[i];
    h += '<div class="sec-row">'
      +   '<div class="form-group"><label>Code</label>'
      +     '<input type="text" value="' + esc(s.code) + '" placeholder="A"'
      +      ' oninput="setSec(' + i + ',&quot;code&quot;,this.value)"/></div>'
      +   '<div class="form-group"><label>Section Title</label>'
      +     '<input type="text" value="' + esc(s.title) + '"'
      +      ' placeholder="WET SPRINKLER SYSTEM, As per Technical Specifications Part-A"'
      +      ' oninput="setSec(' + i + ',&quot;title&quot;,this.value)"/></div>'
      +   '<div class="form-group"><label>Areas / Floors (comma separated)</label>'
      +     '<input type="text" value="' + esc((s.areas || []).join(', ')) + '"'
      +      ' placeholder="External, L0   &#8212; leave blank for none"'
      +      ' onchange="setAreas(' + i + ',this.value)"/></div>'
      +   '<button type="button" class="btn-del" onclick="delSec(' + i + ')">&#10007;</button>'
      + '</div>';
  }
  el('sec-editor').innerHTML = h;
  renderPickers();
}

/* Both bulk-insert dropdowns are built here rather than server-side: the
   section list is edited in the browser, so a select rendered once on the
   server goes stale the moment a section is added or renamed. */
function renderPickers() {
  var spec = el('bulk-spec'), sec = el('bulk-section');
  if (spec && !spec.innerHTML) spec.innerHTML = specOptions('');
  if (sec) {
    var keep = sec.value;
    sec.innerHTML = secOptions(keep);
    if (keep) sec.value = keep;
  }
}

function setSec(i, key, val) {
  var old = MODEL.sections[i].code;
  MODEL.sections[i][key] = val.trim();
  if (key === 'code') {
    /* Re-point every line that was in the old section, so renaming a section
       does not orphan the lines that live in it. */
    for (var j = 0; j < MODEL.lines.length; j++) {
      if (MODEL.lines[j].section === old) MODEL.lines[j].section = val.trim();
    }
    renderLines();
    renderPickers();
  } else if (key === 'title') {
    /* The group bar below shows the title; patch that one span rather than
       re-rendering, so the caret stays in the box being typed into. */
    var grp = el('secgrp-' + i);
    var bar = grp && grp.querySelector('.sb-title');
    if (bar) bar.textContent = trunc(val.trim(), 74) || '(untitled section)';
  }
}

function setAreas(i, val) {
  var parts = val.split(','), out = [], seen = {};
  for (var k = 0; k < parts.length; k++) {
    var a = parts[k].trim();
    if (a && !seen[a]) { seen[a] = 1; out.push(a); }
  }
  MODEL.sections[i].areas = out;
  renderLines();   /* the area boxes on every line in this section change */
}

function addSec() {
  MODEL.sections.push({code: '', title: '', areas: []});
  renderSections();
  renderLines();
}

function delSec(i) {
  MODEL.sections.splice(i, 1);
  renderSections();
  renderLines();
}

/* ── Lines ────────────────────────────────────────────────────────── */

/* What a freshly inserted line is quantified at before anyone types. One,
   because a schedule line is one of something until site measurement says
   otherwise, and a row that arrives at 0 contributes nothing and trips the
   zero-quantity band on every insert. It is a TYPED total, so it can only be
   offered where a typed total exists: a section with an area breakdown
   derives its total from the area boxes, and which floor a "1" belongs on
   is not the editor's to guess — those lines start blank. */
var DEFAULT_QTY = '1';

/* The starting total for a line in section `code` — see DEFAULT_QTY. */
function defaultQty(code) {
  var sec = secByCode(code);
  return (sec && sec.areas && sec.areas.length) ? '' : DEFAULT_QTY;
}

/* The quantity a line stands at, resolved the way the server resolves it:
   with an area breakdown the total IS the breakdown, whatever `total_qty`
   holds, and only a section declaring no areas takes the typed figure.
   Reading the typed figure first — "typed if present, else derived" — counted
   a total carried in from another section that the server was about to
   ignore, so the section bar and the summary quoted a quantity the record
   would never hold. */
function qtyOf(L) {
  var areas = (secByCode(L.section) || {}).areas || [];
  if (areas.length) return totalOf(L, areas);
  return (L.total_qty === '' || L.total_qty == null) ? '' : String(L.total_qty);
}

function blankLine(code) {
  var first = MODEL.sections[0];
  if (code == null) code = first ? first.code : '';
  return {
    /* A line the user just added is the one they are about to fill in. */
    _open: true,
    _spec: '', _variant: null, _auto: {},
    /* Blank means "the server mints one". The browser never invents a line id:
       the server is the only authority on it, so a new line, a copied row and
       a hand-edited payload all take the same path. Lines loaded into the
       editor from an existing BOQ arrive carrying theirs, and it rides back
       untouched inside MODEL on submit — that round trip is what keeps RA
       claims attached across an edit. */
    line_id: '',
    item_no: '', parent_item_no: '', section: code,
    is_header: false, description: '', remark: '', unit: '',
    area_qty: {}, total_qty: defaultQty(code),
    supply_base_rate: '', supply_escalation_pct: '', supply_rate: '',
    supply_hsn: '', supply_gst_rate: '',
    install_base_rate: '', install_escalation_pct: '', install_rate: '',
    install_sac: '', install_gst_rate: '',
    supply_disc_pct: '', install_disc_pct: ''
  };
}

/* ── The discount and the NET rate (6 October 2026, R3) ─────────────────
   boq.py's disc_value() / net_of() / net_rate(), rule for rule — the server
   is the authority and recomputes every amount on save; this is what the
   form SHOWS while you type. tests/test_boq_import_picker.py holds the two
   in step, the exact-half case included. */

/* A typed discount: null for blank or a dash (no discount), the number for
   0–100 with or without a trailing "%", and NaN for anything the save would
   refuse. */
function discNum(v) {
  var s = String(v == null ? '' : v).replace(/,/g, '').trim();
  if (s.charAt(s.length - 1) === '%') s = s.slice(0, -1).trim();
  if (s === '' || s === '-' || s === '--' || s === '\\u2014' || s === '\\u2013') return null;
  if (/^[+-]?0[xob]/i.test(s)) return NaN;
  var n = Number(s);
  return (isFinite(n) && n >= 0 && n <= 100) ? n : NaN;
}

/* Excel's ROUND (6 October 2026, the §0 forty-fifth block, A8) — boq.py's
   round_half_up(): the figure to 15 significant digits, then a half rounds
   AWAY from zero, worked on the DIGITS so binary noise cannot move it:
   2.125 -> 2.13, and 5.025 (5.0249999… in binary) -> 5.03. It replaced
   Python's round() here (half to even, 2.125 -> 2.12), which gave a figure
   the client's Excel sheet does not show. */
function round2(x) {
  if (!isFinite(x)) return x;
  var neg = x < 0, s = Math.abs(x).toPrecision(15);
  if (s.indexOf('e') >= 0) { var v0 = Number(Math.abs(x).toFixed(2)); return neg ? -v0 : v0; }
  var p = s.split('.'), ip = p[0], fp = (p[1] || '') + '000';
  var digits = (ip + fp.slice(0, 2)).split('');
  if (fp.charAt(2) >= '5') {
    var k = digits.length - 1;
    while (k >= 0) {
      if (digits[k] === '9') { digits[k] = '0'; k--; continue; }
      digits[k] = String(Number(digits[k]) + 1);
      break;
    }
    if (k < 0) digits.unshift('1');
  }
  var all = digits.join('');
  var v = Number(all.slice(0, -2) + '.' + all.slice(-2));
  return neg ? -v : v;
}

/* A box as the server's typed_num() reads it: null for blank or a dash (A3:
   absent, never 0), else the number. */
function boxNum(v) { return typedNum(v); }

/* What the line is billed at on this leg: the unit rate less its discount,
   to the paisa — or the unit rate untouched when there is none. A BLANK unit
   rate is no net rate: null (A4), never 0. */
function netRate(L, leg) {
  var u = boxNum(L[leg + '_rate']);
  if (u === null) return null;
  var d = discNum(L[leg + '_disc_pct']);
  if (d === null || isNaN(d) || d === 0) return u;
  return round2(u * (100 - d) / 100);
}

/* A line's amount on one leg (A4): quantity x net rate when BOTH are present,
   else null — boq.py's amount_of(). */
function amountOf(L, leg) {
  var q = boxNum(qtyOf(L)), n = netRate(L, leg);
  return (q === null || n === null) ? null : q * n;
}

function secOptions(cur) {
  var h = '';
  for (var i = 0; i < MODEL.sections.length; i++) {
    var c = MODEL.sections[i].code;
    h += '<option value="' + esc(c) + '"' + (c === cur ? ' selected' : '') + '>'
      +  esc(c || '(unnamed)') + '</option>';
  }
  return h;
}

/* ── The spec picker ───────────────────────────────────────────────────

   WHAT A PICK DOES TO A ROW — the rule, stated once.

   Every field on a line is in exactly one of three states:

     empty   nothing in it
     auto    what is in it was put there by the picker
     typed   the user edited it by hand

   and the picker obeys one sentence: **a pick overwrites empty and auto, and
   never overwrites typed.**

   From which:

     1. Choosing a SPEC fills description, HSN, SAC and both GST rates.
     2. Choosing a spec also RESETS the variant: unit and the two base rates
        belonged to a variant of the *previous* spec, so any of them still
        marked auto is cleared. Anything typed survives.
     3. Choosing a VARIANT fills unit, both base rates, and sets the
        description to the variant's label.
     4. An UNSIZED spec (one blank-labelled variant) applies its variant
        immediately — there is no size left to choose.
     5. Typing in a field marks it typed for good. Later picks leave it alone.

   Before this was specified, every fill was "only if the box is empty", which
   is right for a blank row and wrong for a re-selection: once a row had been
   populated once, changing the spec did nothing and choosing a variant did
   nothing, so a row could sit there showing one spec in the picker and another
   spec's description and unit. The `_auto` map is what tells a value the
   picker put there from a value a human chose.

   `_spec`, `_variant` and `_auto` live ON the line — not in a lookup keyed by
   row index, which is what they used to be. An index-keyed map silently
   desyncs the moment a line is deleted: every row below it inherits the
   previous row's spec. They are stripped in saveJSON(), so none of it reaches
   the record — a BOQ line still carries no spec_id (see spec.delete_spec). */

function autoMap(L) {
  if (!L._auto) L._auto = {};
  return L._auto;
}

/* Write a value AND remember the picker was the one that wrote it. */
function setAuto(L, key, value) {
  L[key] = value;
  autoMap(L)[key] = true;
}

/* May a pick write here? Empty or previously auto-filled: yes. Typed: no. */
function canFill(L, key) {
  var v = L[key];
  return v === '' || v === null || v === undefined || !!autoMap(L)[key];
}

/* Undo the picker's own fills for these fields, leaving typed values alone. */
function clearAuto(L, keys) {
  var a = autoMap(L);
  for (var k = 0; k < keys.length; k++) {
    if (a[keys[k]]) {
      L[keys[k]] = '';
      delete a[keys[k]];
    }
  }
}

/* Fields a VARIANT owns — cleared when the spec changes under them. */
var VARIANT_FIELDS = ['unit', 'supply_base_rate', 'install_base_rate'];

function specOptions(cur) {
  var h = '<option value="">&#8212; fill from spec library &#8212;</option>';
  var cats = {}, order = [];
  for (var sid in SPECS) {
    var c = SPECS[sid].category || 'Other';
    if (!cats[c]) { cats[c] = []; order.push(c); }
    cats[c].push(sid);
  }
  order.sort();
  for (var k = 0; k < order.length; k++) {
    h += '<optgroup label="' + esc(order[k]) + '">';
    var ids = cats[order[k]];
    for (var j = 0; j < ids.length; j++) {
      h += '<option value="' + esc(ids[j]) + '"'
        +  (ids[j] === cur ? ' selected' : '') + '>'
        +  esc(SPECS[ids[j]].title) + '</option>';
    }
    h += '</optgroup>';
  }
  return h;
}

/* Options carry the variant's INDEX, not its label. Five of the seeded labels
   are multi-line pump specifications; matching those back by string through an
   HTML attribute is fragile for no benefit, and an index cannot be mangled by
   escaping, whitespace or newline normalisation. */
function variantOptions(sid, chosen) {
  var sp = SPECS[sid];
  if (!sp) return '<option value="">&#8212;</option>';
  var h = '<option value="">&#8212; choose a size &#8212;</option>';
  for (var v = 0; v < sp.variants.length; v++) {
    var lab = sp.variants[v].label;
    /* A label may be several lines long; the dropdown wants one. */
    var shown = String(lab || '(unsized)').replace(/\\s+/g, ' ');
    if (shown.length > 70) shown = shown.slice(0, 68) + '\\u2026';
    h += '<option value="' + v + '"' + (v === chosen ? ' selected' : '') + '>'
      +  esc(shown) + '</option>';
  }
  return h;
}

function isUnsized(sp) {
  return sp && sp.variants.length === 1 && !sp.variants[0].label;
}

/* `icls` is a class for the INPUT itself (the soft unit outline); `cls` is the
   wrapper's. A box the guided fix rings keeps its `needs` class beside it. */
function fld(i, key, label, val, ph, cls, icls) {
  var na = needAttr(i, key);
  if (icls) {
    na = na.indexOf(' class="needs"') >= 0
      ? na.replace(' class="needs"', ' class="needs ' + icls + '"')
      : na + ' class="' + icls + '"';
  }
  return '<div class="form-group ' + (cls || '') + needWrap(i, key) + '"><label>' + label + '</label>'
    + '<input type="text" value="' + esc(val) + '" placeholder="' + esc(ph || '') + '"'
    + ' oninput="setLine(' + i + ',&quot;' + key + '&quot;,this.value)"' + na + '/></div>';
}

/* ── The UNIT DROPDOWN (29 October 2026, §0 fifty-ninth block, B3) ───────
   The seven shared units plus whatever an Owner added at /settings, handed
   across in UNIT_LIST by `units.payload()` — one list, so this editor and
   every server-rendered form offer the same thing.

   ⚠ **A unit already on a line is KEPT as an option, marked "as written".**
     Every unit on every existing BOQ was typed into a free-text box, and the
     client's own sheets say `Nos.`, `Mtrs.`, `Kgs.`, `Lump Sum`, `Job`,
     `Sq.Mtrs` and `Ltrs` — none of them one of the seven. Opening such a line
     and saving it writes the same string back. That is B3's own rule:
     *existing free-text units stay as they are.*

   The UQC rides in UNIT_LIST and is deliberately not shown: it is the GST
   portal's code, not the client's word, and no document prints one. */
function unitOpts(cur) {
  var c = normU(cur), h = '<option value=""></option>', known = false;
  for (var i = 0; i < UNIT_LIST.length; i++) {
    var lab = UNIT_LIST[i].label;
    if (normU(lab) === c) { known = true; }
    h += '<option value="' + esc(lab) + '"'
      +  (normU(lab) === c ? ' selected' : '') + '>' + esc(lab) + '</option>';
  }
  if (cur && !known) {
    h += '<option value="' + esc(cur) + '" selected>' + esc(cur)
      +  ' \u2014 as written</option>';
  }
  return h;
}

function normU(s) {
  return String(s == null ? '' : s).replace(/\\s+/g, ' ').trim().toLowerCase();
}

/* The unit field, as a dropdown. `fld()`'s wrapper, its own control. */
function unitFld(i, label, val, cls) {
  return '<div class="form-group ' + (cls || '') + needWrap(i, 'unit') + '">'
    + '<label>' + label + '</label>'
    + '<select aria-label="Unit"'
    + ' onchange="setLine(' + i + ',&quot;unit&quot;,this.value)"'
    + needAttr(i, 'unit') + '>' + unitOpts(val) + '</select></div>';
}

/* A rate-table cell: a bare input whose visible label is the column head above
   it, so it carries the label as aria-label instead. */
function cell(i, key, val, ph, aria) {
  return '<input type="text" value="' + esc(val) + '" placeholder="' + esc(ph || '') + '"'
    + ' aria-label="' + esc(aria) + '"'
    + ' oninput="setLine(' + i + ',&quot;' + key + '&quot;,this.value)"' + needAttr(i, key) + '/>';
}

/* One leg of the rate table: the row label, then base rate, escalation and
   unit rate. The unit-rate cell also holds the escalation hint that hint()
   writes into `sd<i>` / `id<i>`. Each cell carries its column head as
   data-lbl for the narrow layout, where the head row is hidden and the cells
   label themselves. */
function rateRow(i, label, leg, L, phBase, phPct, phRate, hintId, phDisc) {
  var base = leg + '_base_rate', pct = leg + '_escalation_pct', rate = leg + '_rate';
  var disc = leg + '_disc_pct';
  /* The fourth figure across (6 October 2026, R3): the discount, with the net
     rate and the amount it gives written under it by netHint(). */
  return '<div class="lc-rl">' + label + '</div>'
    + '<div class="lc-rc" data-lbl="Base rate">'
    +   cell(i, base, L[base], phBase, label + ' base rate') + '</div>'
    + '<div class="lc-rc" data-lbl="Escalation %">'
    +   cell(i, pct, L[pct], phPct, label + ' escalation %') + '</div>'
    + '<div class="lc-rc' + needWrap(i, rate) + '" data-lbl="Unit rate">'
    +   cell(i, rate, L[rate], phRate, label + ' unit rate')
    +   '<div class="derived" id="' + hintId + i + '"></div></div>'
    + '<div class="lc-rc' + needWrap(i, disc) + '" data-lbl="Disc %">'
    +   cell(i, disc, L[disc], phDisc || 'disc %', label + ' discount %')
    +   '<div class="derived" id="' + (leg === 'supply' ? 'sn' : 'in') + i + '"></div></div>';
}

/* Under each Disc % box: the net rate and the amount it gives — written only
   while a discount is typed, so a line without one reads as it always did. */
function netHint(i) {
  var L = MODEL.lines[i];
  if (!L || L.is_header) return;
  var legs = [['sn', 'supply'], ['in', 'install']];
  for (var p = 0; p < legs.length; p++) {
    var box = el(legs[p][0] + i);
    if (!box) continue;
    var d = discNum(L[legs[p][1] + '_disc_pct']);
    var txt = '';
    if (d !== null && isNaN(d)) {
      txt = 'a discount is a % from 0 to 100';
    } else if (d) {
      var n = netRate(L, legs[p][1]), a = amountOf(L, legs[p][1]);
      /* A blank rate or quantity has no net rate or no amount: said so. */
      txt = n === null ? 'no unit rate'
          : 'net <b>' + (money(n) || '0.00') + '</b> &#183; amount '
            + (a === null ? 'none (no quantity)' : (money(a) || '0.00'));
    }
    box.innerHTML = txt;
  }
}


/* The fields behind the panel's fold, and the one-line summary its <summary>
   shows while closed. The summary is rendered from MODEL and re-patched by
   setLine() as these fields are typed into, so a value typed behind the fold
   and then folded away is still on the face of the row. */
var MORE_KEYS = {supply_hsn: 1, supply_gst_rate: 1, install_sac: 1,
                 install_gst_rate: 1, remark: 1};

function legSummary(codeName, code, gst, leg) {
  var hasGst = gst !== '' && gst != null;
  if (!code && !hasGst) return '';
  var t = code ? codeName + ' ' + esc(code) : leg;
  return hasGst ? t + ' @ ' + esc(gst) + '%' : t;
}

function moreSummary(L) {
  var bits = [];
  var s = legSummary('HSN', L.supply_hsn, L.supply_gst_rate, 'supply');
  var n = legSummary('SAC', L.install_sac, L.install_gst_rate, 'installation');
  if (s) bits.push(s);
  if (n) bits.push(n);
  if (L.remark) bits.push('&#8220;' + esc(trunc(L.remark, 48)) + '&#8221;');
  return bits.length ? bits.join(' &nbsp;&middot;&nbsp; ') : 'none set';
}

/* ── Navigating 97 lines ───────────────────────────────────────────────

   A BOQ is long. Rendered as stacked full-height blocks it is less usable
   than the spreadsheet it replaces, so the editor renders a **one-line
   summary** per line — item no, description, quantity, rate — and opens the
   full panel only for the line being worked on.

   The summary is the point. Collapsing is just what makes it readable.

   Open/closed state lives ON the line (`_open`) and ON the section
   (`_open`), never in a map keyed by row index: an index-keyed map desyncs
   the moment a line is deleted, which is exactly the bug the spec picker
   had. Absent means closed, so a freshly loaded BOQ opens fully collapsed
   and `_demo_form_payload()` needs to say nothing about it.

   A header row's toggle folds the whole family: item 24 closed takes
   24.a-24.i with it, because that is how the schedule reads on paper. */

function isOpen(x) { return !!(x && x._open); }

/* The lines belonging to a section, with their MODEL.lines indexes intact —
   handlers address a line by its real index, not its position in a group. */
function linesOf(code) {
  var out = [];
  for (var i = 0; i < MODEL.lines.length; i++) {
    if (MODEL.lines[i].section === code) out.push(i);
  }
  return out;
}

/* ── THE PARENT RULE (30 September 2026) ─────────────────────────────────
   The parent of a line is the line in the SAME SECTION whose item_no equals
   its parent_item_no — item numbers restart per section, so the number alone
   would put C 3.a under A's item 3. Where the section repeats the number, the
   NEAREST ONE ABOVE the child wins (a child is written under its parent);
   with none above, the nearest below. One answer per line:

     null   the line names no parent
     -1     it names one, and no line in its section carries that number
     j      the parent's index in MODEL.lines

   boq.py's `parent_index()` is the same rule on the server, where the fold on
   every document raised from a schedule and /ra/print's header row read it;
   tests/test_boq_child_context.py holds the two in step. */
function itemKey(sec, ino) { return String(sec == null ? '' : sec) + '\\u0000' + ino; }
function trimmed(v) { return String(v == null ? '' : v).trim(); }

function parentIndexAll() {
  var by = {}, out = [], i, k;
  for (i = 0; i < MODEL.lines.length; i++) {
    var ino = trimmed(MODEL.lines[i].item_no);
    if (!ino) continue;
    k = itemKey(MODEL.lines[i].section, ino);
    (by[k] || (by[k] = [])).push(i);
  }
  for (i = 0; i < MODEL.lines.length; i++) {
    var p = trimmed(MODEL.lines[i].parent_item_no);
    if (!p) { out.push(null); continue; }
    var c = by[itemKey(MODEL.lines[i].section, p)] || [], above = -1, below = -1;
    for (var q = 0; q < c.length; q++) {
      if (c[q] < i) above = c[q];
      else if (c[q] > i && below < 0) below = c[q];
    }
    out.push(above >= 0 ? above : below);
  }
  return out;
}

/* Computed once per render (renderLines sets it) and afresh everywhere else —
   a keystroke in Item No. or Under item can move any line's parent. */
var PAR = null;
function parentAt(i) { return (PAR || parentIndexAll())[i]; }

/* Every line whose parent is line i, by index. */
function kidsOf(i) {
  var all = PAR || parentIndexAll(), out = [];
  for (var j = 0; j < all.length; j++) if (all[j] === i) out.push(j);
  return out;
}

/* Children of a HEADER — the fold. A priced parent folds nothing. */
function childrenOf(i) {
  var P = MODEL.lines[i];
  if (!P || !P.is_header || !trimmed(P.item_no)) return [];
  return kidsOf(i);
}

function money(v) {
  var n = num(v);
  if (!n) return '';
  return n.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2});
}

/* A figure AS IT IS (A5): blank for null, and a 0 is "0.00" — money() shows
   a 0 as nothing, which on a line's own rate would read as a blank. */
function figure2(v) {
  if (v === null || v === undefined || v === '') return '';
  var n = Number(v);
  if (!isFinite(n)) return '';
  return n.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2});
}

function trunc(s, n) {
  /* \\s, doubled: _BOQ_JS is a normal Python string, so a single backslash
     here would be an invalid Python escape and would not survive. */
  s = String(s || '').replace(/\\s+/g, ' ').trim();
  return s.length > n ? s.slice(0, n - 1) + '…' : s;
}

/* ── What a child line belongs to (30 September 2026) ───────────────────
   A child row reads "2Kg" and "Under item 3", and item numbers restart in
   every section — so on its own nobody can tell what it is pricing. Every
   child card therefore carries its parent: a read-only strip above its
   Description ("Part of C·3: <the parent's description> · Make KANEX"), its
   collapsed header ("3.a  <parent, ~40 chars> › 2Kg"), the sticky bar
   ("4 of 11 · C 3.a Clean Agent… › 2Kg · rate") and its flag banner. All of
   it is worked out HERE, live, from the parent rule above: typing in the
   parent's description, this line's Under item or Item No., or moving it
   to another section, updates it without a re-render (`refreshCtx()`).
   A parent that cannot be found is a soft amber strip, never a block. */

/* The brand(s) off the parent's remark, where the importer writes them —
   "Make: KANEX", or "…; Make: Jindal". Several are joined, never dropped. */
function makeOf(remark) {
  var re = /(?:^|;)\\s*Make:\\s*([^;\\n]+)/gi, m, out = [];
  var s = String(remark == null ? '' : remark);
  while ((m = re.exec(s)) !== null) {
    var v = m[1].trim();
    if (v && out.indexOf(v) < 0) out.push(v);
  }
  return out.join(' / ');
}

function oneLine(s) { return String(s == null ? '' : s).replace(/\\s+/g, ' ').trim(); }

/* null (not a child), {missing, pno, sec} or {p, pno, sec, desc, make}. */
function ctxOf(i, par) {
  var L = MODEL.lines[i];
  if (!L) return null;
  var p = par ? par[i] : parentAt(i);
  if (p === null || p === undefined) return null;
  var c = {pno: trimmed(L.parent_item_no), sec: trimmed(L.section), missing: p < 0};
  if (p >= 0) {
    c.p = p;
    c.desc = oneLine(MODEL.lines[p].description);
    c.make = makeOf(MODEL.lines[p].remark);
  }
  return c;
}

function ctxCls(i, c) {
  if (!c) return 'lc-ctx is-none';
  return 'lc-ctx' + (c.missing ? ' is-miss' : '') + (MODEL.lines[i]._ctx ? ' is-open' : '');
}

function ctxInner(i, c) {
  if (!c) return '';
  if (c.missing) {
    return '<span class="lc-ctx-lbl">&#9888; Under item ' + esc(c.pno) + ':</span> '
      + '<span class="lc-ctx-txt">no such item in section ' + esc(c.sec || '?') + '</span>';
  }
  return '<span class="lc-ctx-lbl">Part of ' + esc(c.sec || '?') + '&middot;' + esc(c.pno) + ':</span> '
    + '<span class="lc-ctx-txt" onclick="toggleCtx(' + i + ')" title="Click to show or fold'
    + ' the whole description">' + (esc(c.desc) || '<i>(no description yet)</i>') + '</span>'
    + (c.make ? ' <span class="lc-ctx-make">&middot; Make ' + esc(c.make) + '</span>' : '');
}

/* The strip above Description. Drawn on EVERY open line, empty and hidden
   when the line is not a child, so typing an Under item can fill it in
   place. */
function ctxStrip(i) {
  var c = ctxOf(i);
  return '<div class="' + ctxCls(i, c) + '" id="ctx' + i + '">' + ctxInner(i, c) + '</div>';
}

/* Its two-line clamp opens and folds on a click; the state is `_ctx` on the
   line, like `_open`, so a re-render keeps it. */
function toggleCtx(i) {
  var L = MODEL.lines[i];
  L._ctx = !L._ctx;
  var e = el('ctx' + i);
  if (e) e.className = ctxCls(i, ctxOf(i));
}

/* The collapsed header's context: "<parent, ~40 chars> ›". */
function ctxSummary(c) {
  if (!c) return '';
  if (c.missing) return 'under ' + esc(c.pno) + ' &#8212; not in ' + esc(c.sec || '?') + ' &rsaquo;';
  return esc(trunc(c.desc, 40) || '(no description)') + ' &rsaquo;';
}

/* "C 3.a Clean Agent (HFC-236)… › 2Kg" — the sticky bar and a child's flag
   banner say where a line is in these words. */
function whereOf(i) {
  var L = MODEL.lines[i];
  if (!L) return '';
  var c = ctxOf(i);
  var h = esc(trimmed(L.section) || '?') + ' ' + esc(trimmed(L.item_no) || ('line ' + (i + 1)));
  if (c && c.missing) h += ' (under ' + esc(c.pno) + ', not found) &rsaquo;';
  else if (c) h += ' ' + esc(trunc(c.desc, 28) || '(no description)') + ' &rsaquo;';
  var own = trunc(L.description, 28);
  return own ? h + ' ' + esc(own) : h;
}

/* Re-draw every context in place — strips, collapsed headers, flag banners
   and the "Unit for all N sizes" counts — from one pass of the rule. Nodes
   that are not on the page are skipped; nothing re-renders. */
function refreshCtx() {
  var par = parentIndexAll(), kids = {};
  for (var j = 0; j < par.length; j++) {
    if (par[j] !== null && par[j] >= 0) kids[par[j]] = (kids[par[j]] || 0) + 1;
  }
  for (var k = 0; k < MODEL.lines.length; k++) {
    var c = ctxOf(k, par);
    var s = el('lsc' + k);
    if (s) {
      s.innerHTML = ctxSummary(c);
      s.className = 'ls-ctx' + (c && c.missing ? ' is-miss' : '');
    }
    var box = el('ctx' + k);
    if (box) { box.innerHTML = ctxInner(k, c); box.className = ctxCls(k, c); }
    var f = el('fctx' + k);
    if (f) f.innerHTML = c ? whereOf(k) : '';
    var n = el('kun' + k);
    if (n) n.innerHTML = String(kids[k] || 0);
  }
}

/* ── Import notes (Import BOQ from Excel, 29 September 2026) ──────────────
   A line opened from an uploaded workbook may carry `_flags` — what the
   reader said about the row: the sheet's amount against the BOQ's, a lump
   sum to look at. UI state: it rides inside `boq_json` like `_open`, survives
   a rejected POST, and never reaches the record because `_clean_lines()`
   builds each line from named keys.

   ⚠ **No line is RED and nothing stops the save any more** (6 October 2026,
   the §0 forty-fifth block, A3). `_block` — "the sheet gave no quantity as a
   number, so the form will not submit until one is typed" — is gone with the
   rule behind it: a blank quantity now saves BLANK (ABOUT.md §7 gap 42,
   closed), and an import no longer writes the key. A note is amber, and only
   a note. */
function flagChip(L) {
  var f = L._flags || [];
  if (!f.length) return '';
  return '<span class="ls-flag" title="' + esc(f.join('\\n')) + '">&#9873; '
    + f.length + ' note' + (f.length === 1 ? '' : 's') + '</span>';
}

/* The one-line summary — enough to scan a schedule and spot a wrong line.
   A child's reads "3.a  <parent, ~40 chars> › 2Kg": the context is a span of
   its own BESIDE the description, so the description stays what it was. */
function lineSummary(i, L) {
  var kids = L.is_header ? childrenOf(i) : [];
  var qty = L.is_header ? '' : qtyOf(L);
  var chev = isOpen(L) ? '▾' : '▸';
  var c = ctxOf(i);

  return '<div class="ls-row" onclick="toggleLine(' + i + ')">'
    +   '<span class="ls-chev">' + chev + '</span>'
    +   '<span class="ls-no">' + esc(L.item_no || '—') + srcChip(L) + '</span>'
    +   '<span class="ls-ctx' + (c && c.missing ? ' is-miss' : '') + '" id="lsc' + i + '">'
    +     ctxSummary(c) + '</span>'
    +   '<span class="ls-desc">' + flagChip(L) + esc(trunc(L.description, 96)) + '</span>'
    +   (L.is_header
        ? '<span class="ls-tag">spec' + (kids.length ? ' · ' + kids.length + ' items' : '') + '</span>'
        : '<span class="ls-qty">' + esc(qty) + (qty ? ' ' + esc(L.unit || '') : '') + '</span>'
          + '<span class="ls-rate">' + figure2(netRate(L, 'supply')) + '</span>'
          + '<span class="ls-rate">' + figure2(netRate(L, 'install')) + '</span>')
    + '</div>';
}

/* The open panel. Four bands, in the order a line is actually made: WHERE it
   sits and WHAT it is, HOW MUCH, the RATES — then, folded, the tax codes and
   the internal remark. Every field the flat stack used to show is still here;
   the rate table and the fold are what keep 22 controls from landing at once.
   The tax codes fold because the spec pick fills them and they are rarely
   touched by hand; the remark folds because it never prints. */
function lineBody(i, L) {
  var sec = secByCode(L.section);
  var areas = (sec && sec.areas) || [];
  var imp = isImported(L);
  var h = '<div class="lc-body">';

  /* The row type sits on the panel's top edge rather than in a field row: it
     is a property of the whole row, and flipping it changes the panel's shape. */
  h += '<div class="lc-head">'
    +   '<span class="lc-no">Line ' + (i + 1)
    +     (L.item_no ? ' &middot; item <b>' + esc(L.item_no) + '</b>' : '') + '</span>'
    +   '<span class="lc-head-r">'
    +     '<label class="lc-hdr" title="A row that carries the specification paragraph'
    +      ' and no quantity or rate">'
    +       '<input type="checkbox" id="hdr' + i + '"' + (L.is_header ? ' checked' : '')
    +        ' onchange="setHeader(' + i + ',this.checked)"/>Specification header</label>'
    /* Styled on the element (8 Dec 2026): BOQ_STYLES is shared with pages
       that are golden-pinned and never draw this button. */
    +     '<button type="button" class="btn-ins" onclick="insertBelow(' + i + ')"'
    +      ' style="font-size:.75rem;font-weight:700;color:#1e3a8a;background:#eff6ff;'
    +      'border:1px solid #bfdbfe;border-radius:6px;padding:.3rem .6rem;'
    +      'cursor:pointer;margin-right:.4rem;"'
    +      ' title="Add a new line directly under this one">+ Line below</button>'
    +     '<button type="button" class="btn-del" onclick="delLine(' + i + ')">Remove</button>'
    +   '</span>'
    + '</div>';

  /* What the import reader said about this row, in full, above its fields.
     A child's banner opens with where the line is — the sticky bar's words —
     because "Row 70: a quantity but no rate" on a card reading "2Kg" does not
     say what is unpriced. */
  if (L._flags && L._flags.length) {
    var fl = '';
    if (parentAt(i) !== null) {
      fl += '<li class="lc-flags-ctx" id="fctx' + i + '">' + whereOf(i) + '</li>';
    }
    for (var q = 0; q < L._flags.length; q++) fl += '<li>' + esc(L._flags[q]) + '</li>';
    h += '<ul class="lc-flags">' + fl + '</ul>';
  }

  /* Where it sits, then what it is. The picker leads the description because
     the picker is what writes it. */
  var picked = L._spec || '';
  var sp = SPECS[picked];
  h += '<div class="lc-ident">'
    +   '<div class="form-group' + needWrap(i, 'section') + '"><label>Section</label>'
    +     '<select onchange="setSection(' + i + ',this.value)"' + needAttr(i, 'section') + '>'
    +       secOptions(L.section) + '</select></div>'
    +   fld(i, 'item_no', 'Item No.' + srcChip(L), L.item_no, itemPlaceholder(i))
    +   fld(i, 'parent_item_no', 'Under item', L.parent_item_no, '4')
    +   '<div class="form-group lc-src"><label>Spec library</label>'
    +     '<select onchange="fillFromSpec(' + i + ',this.value)" data-find="item">'
    +       specOptions(picked) + '</select></div>'
    +   '<div class="form-group"><label>Variant</label>'
    +     (sp && !isUnsized(sp)
        ? '<select onchange="fillFromVariant(' + i + ',this.value)" data-find="item">'
          + variantOptions(picked, L._variant) + '</select>'
        : '<select disabled data-find="item"><option>' + (sp ? '(unsized)' : '&#8212;') + '</option></select>')
    +   '</div>'
    + '</div>';

  /* Above Description: what this line is part of — see ctxStrip(). */
  h += ctxStrip(i);

  h += '<div class="form-group lc-desc' + needWrap(i, 'description') + '"><label>Description / Specification</label>'
    +   '<textarea placeholder="Supply, Fabrication, Installation, Testing of ..."'
    +    ' oninput="setLine(' + i + ',&quot;description&quot;,this.value)"' + needAttr(i, 'description') + '>'
    +    esc(L.description) + '</textarea></div>';

  /* A parent with children: one unit for all of its sizes — see kidUnitBand(). */
  h += kidUnitBand(i, L);

  if (L.is_header) {
    /* A header carries the clause and nothing else — no quantity, no rate, and
       the server zeroes its tax codes — so only the remark is left to show. */
    h += '<div class="fg2 lc-band">'
      +  fld(i, 'remark', 'Remark <span class="lbl-sub">internal &#8212; does not print</span>',
             L.remark, '2000/nos extra for tamper switch')
      +  '</div>';
    return h + '</div>';
  }

  /* Quantities. With an area breakdown the total IS the breakdown, so it is
     shown derived rather than typed — two independently typed figures that
     must agree are two figures that can disagree. The unit sits beside the
     total because "12 Nos." is one fact, not two. */
  h += '<div class="lc-track">Quantity</div><div class="lc-areas">';
  if (areas.length) {
    for (var a = 0; a < areas.length; a++) {
      var an = areas[a];
      /* A quantity the import asked for is marked on the FIRST area box when
         the section breaks its total down — the total itself is not typed. */
      h += '<div class="form-group lc-area' + (a ? '' : needWrap(i, 'total_qty')) + '"><label>' + esc(an) + '</label>'
        +  '<input type="text" value="'
        +   esc(L.area_qty[an] == null ? '' : L.area_qty[an]) + '"'
        +  ' oninput="setArea(' + i + ',' + JSON.stringify(an).replace(/"/g, '&quot;')
        +  ',this.value)"' + (a ? '' : needAttr(i, 'total_qty')) + '/></div>';
    }
    h += '<div class="form-group lc-area"><label>Total Qty</label>'
      +  '<div class="readonly-field" id="tq' + i + '">'
      +   esc(totalOf(L, areas)) + '</div></div>';
  } else {
    h += '<div class="form-group lc-area' + needWrap(i, 'total_qty') + '"><label>Total Qty</label>'
      +  '<input type="text" value="' + esc(L.total_qty) + '"'
      +  ' oninput="setLine(' + i + ',&quot;total_qty&quot;,this.value)"' + needAttr(i, 'total_qty') + '/></div>';
  }
  /* A blank unit is a blank unit (A3): no outline. The soft amber ring an
     imported line used to get here was a mark on a blank, and is gone. */
  h += unitFld(i, 'Unit', L.unit, 'lc-area');
  if (!areas.length) {
    h += '<span class="lc-none">This section declares no areas '
      +  '&#8212; the total stands alone.</span>';
  }
  h += '</div>';

  /* Rates as one small table — two legs down, three figures across — so the
     eye reads a grid rather than ten labelled boxes. */
  /* An imported line's blank boxes say what goes in them in words: grey
     example figures on a blank box read as values already filled in. The
     typed form keeps its examples. (A ringed rate box used to say "type
     rate" — there is no such ring any more, A3.) */
  h += '<div class="lc-rates">'
    +   '<div class="lc-rh">Rates</div><div class="lc-rh">Base rate</div>'
    +   '<div class="lc-rh">Escalation %</div><div class="lc-rh">Unit rate</div>'
    +   '<div class="lc-rh">Disc %</div>'
    +   (imp
        ? rateRow(i, 'Supply', 'supply', L, 'rate', 'esc %', 'rate', 'sd', 'disc %')
          + rateRow(i, 'Installation', 'install', L, 'rate', 'esc %', 'rate', 'id', 'disc %')
        : rateRow(i, 'Supply', 'supply', L, '1760  or  -', '15', '2024', 'sd', 'disc %')
          + rateRow(i, 'Installation', 'install', L, '1200  or  -', '0', '1200', 'id', 'disc %'))
    + '</div>';

  /* The fold. Open/closed lives on the line as `_more`, like `_open`, so a
     re-render does not slam it shut under the user; its summary line says what
     is behind it, so nothing is hidden — only tucked away. */
  h += '<details class="lc-more"' + (L._more ? ' open' : '')
    +   ' ontoggle="MODEL.lines[' + i + ']._more=this.open">'
    +   '<summary><span class="lc-more-lbl">Tax codes &amp; internal remark</span>'
    +     '<span class="lc-more-sum" id="ms' + i + '">' + moreSummary(L) + '</span></summary>'
    +   '<div class="lc-more-body">'
    +     '<div class="fg4">'
    +       fld(i, 'supply_hsn', 'HSN <span class="lbl-sub">supply</span>',
               L.supply_hsn, '73090090')
    +       fld(i, 'supply_gst_rate', 'GST % <span class="lbl-sub">supply</span>',
               L.supply_gst_rate, '18')
    +       fld(i, 'install_sac', 'SAC <span class="lbl-sub">installation</span>',
               L.install_sac, '995461')
    +       fld(i, 'install_gst_rate', 'GST % <span class="lbl-sub">installation</span>',
               L.install_gst_rate, '18')
    +     '</div>'
    +     '<div class="fg2 lc-band">'
    +       fld(i, 'remark', 'Remark <span class="lbl-sub">internal &#8212; does not print</span>',
               L.remark, '2000/nos extra for tamper switch', 'span-all')
    +     '</div>'
    +   '</div>'
    + '</details>';

  return h + '</div>';
}

function lineCard(i, L, extraClass) {
  return '<div class="line-card' + (L.is_header ? ' is-spec' : '')
    + (isOpen(L) ? ' is-open' : '') + (extraClass || '') + '" data-line="' + i + '">'
    + lineSummary(i, L)
    + (isOpen(L) ? lineBody(i, L) : '')
    + '</div>';
}

/* [supply, installation, lines with no amount] for one section. At the NET
   rate (R3); PRESENT amounts only (A4) — a line with a blank quantity or a
   blank rate adds nothing, and one with no amount on EITHER track is counted
   so the bar can say the total skipped it (boq.py's lines_without_amount()). */
function sectionTotals(code) {
  var s = 0, ins = 0, skip = 0;
  var idx = linesOf(code);
  for (var k = 0; k < idx.length; k++) {
    var L = MODEL.lines[idx[k]];
    if (L.is_header) continue;
    var a = amountOf(L, 'supply'), b = amountOf(L, 'install');
    if (a !== null) s += a;
    if (b !== null) ins += b;
    if (a === null && b === null) skip++;
  }
  return [s, ins, skip];
}

function renderLines() {
  var h = '';
  var placed = {};
  /* One pass of the parent rule for the whole render; dropped at the end,
     because the next keystroke may change any line's parent. */
  PAR = parentIndexAll();

  for (var si = 0; si < MODEL.sections.length; si++) {
    var S = MODEL.sections[si];
    var idx = linesOf(S.code);
    for (var k = 0; k < idx.length; k++) placed[idx[k]] = true;
    var tot = sectionTotals(S.code);

    h += '<div class="sec-group" id="secgrp-' + si + '">'
      +   '<div class="sec-bar" onclick="toggleSection(' + si + ')">'
      +     '<span class="ls-chev">' + (isOpen(S) ? '▾' : '▸') + '</span>'
      +     '<span class="sb-code">' + esc(S.code || '?') + '</span>'
      +     '<span class="sb-title">' + esc(trunc(S.title, 74) || '(untitled section)') + '</span>'
      +     '<span class="sb-count">' + idx.length + ' line' + (idx.length === 1 ? '' : 's')
      +       (tot[2] ? ' &middot; total excludes ' + tot[2] + ' with no amount' : '') + '</span>'
      +     '<span class="ls-rate">' + money(tot[0]) + '</span>'
      +     '<span class="ls-rate">' + money(tot[1]) + '</span>'
      +   '</div>';

    if (isOpen(S)) {
      h += '<div class="sec-lines">';
      if (!idx.length) {
        h += '<div class="lc-none" style="padding:.6rem .8rem;">No lines in this section yet.</div>';
      }
      var hidden = {};
      for (var k2 = 0; k2 < idx.length; k2++) {
        var i = idx[k2], L = MODEL.lines[i];
        /* A closed header folds its children away with it. */
        if (L.is_header && !isOpen(L)) {
          var kids = childrenOf(i);
          for (var c = 0; c < kids.length; c++) hidden[kids[c]] = true;
        }
      }
      for (var k3 = 0; k3 < idx.length; k3++) {
        var i2 = idx[k3], L2 = MODEL.lines[i2];
        if (hidden[i2]) continue;
        var cls = L2.parent_item_no ? ' is-child' : '';
        h += lineCard(i2, L2, cls);
      }
      h += '</div>';
    }
    h += '</div>';
  }

  /* Lines whose section no longer exists would otherwise be invisible — and
     an invisible line still posts and still counts. Show them. */
  var orphans = [];
  for (var o = 0; o < MODEL.lines.length; o++) if (!placed[o]) orphans.push(o);
  if (orphans.length) {
    h += '<div class="sec-group orphan-group">'
      +  '<div class="sec-bar sec-bar-warn">'
      +    '<span class="sb-code">!</span>'
      +    '<span class="sb-title">' + orphans.length + ' line(s) in a section that no longer exists'
      +    ' &mdash; give them a section or remove them</span></div>'
      +  '<div class="sec-lines">';
    for (var o2 = 0; o2 < orphans.length; o2++) {
      h += lineCard(orphans[o2], MODEL.lines[orphans[o2]], '');
    }
    h += '</div></div>';
  }

  PAR = null;
  el('line-editor').innerHTML = h;
  renderJump();
  renderBlankNote();
  renderDupWarn();
  renderZeroQty();
  for (var k4 = 0; k4 < MODEL.lines.length; k4++) {
    if (isOpen(MODEL.lines[k4])) { hint(k4); netHint(k4); }
  }
}

/* ── Open / close ─────────────────────────────────────────────────────── */

function toggleLine(i) {
  var L = MODEL.lines[i];
  L._open = !isOpen(L);
  renderLines();
}

function toggleSection(si) {
  var S = MODEL.sections[si];
  S._open = !isOpen(S);
  renderLines();
}

function setAllOpen(open) {
  for (var s = 0; s < MODEL.sections.length; s++) MODEL.sections[s]._open = open;
  for (var i = 0; i < MODEL.lines.length; i++) MODEL.lines[i]._open = open;
  renderLines();
}

function expandAll() { setAllOpen(true); }
function collapseAll() { setAllOpen(false); }

/* ── Saying where a new row landed without moving the page ───────────
   Both insert paths used to end with a jump to the bottom of the document,
   which threw the user past the whole rest of the form and — for the bulk bar,
   which sits above the list — put the control they were using off screen after
   every single click. The rows flash instead. Everything from index `from`
   onwards is new, because both paths append. */
function flashLines(from, to) {
  var host = el('line-editor'), first = null;
  if (!host || !host.querySelectorAll) return null;
  var cards = host.querySelectorAll('.line-card');
  for (var c = 0; c < cards.length; c++) {
    var n = parseInt(cards[c].getAttribute('data-line'), 10);
    if (isNaN(n) || n < from || (to != null && n > to)) continue;
    if (!first) first = cards[c];
    /* Re-adding the class to a card already mid-flash does nothing until the
       animation is torn down and reflowed. */
    cards[c].classList.remove('just-added');
    void cards[c].offsetWidth;
    cards[c].classList.add('just-added');
  }
  return first;
}

/* Jump to a section: open it, render, then scroll to it. */
function jumpTo(si) {
  if (si === '' || si === null) return;
  si = parseInt(si, 10);
  var S = MODEL.sections[si];
  if (!S) return;
  S._open = true;
  renderLines();
  var node = el('secgrp-' + si);
  if (node && node.scrollIntoView) node.scrollIntoView({block: 'start'});
}

/* ── Duplicate item numbers — a WARNING, never a block ──────────────────

   The client's own Sify schedule has one: section A carries item 17 twice, on
   a flexible sprinkler drop and a 150 mm butterfly valve. It is in THEIR
   source workbook, not something this app introduced, and it is theirs to
   decide about — so this surfaces the ambiguity and refuses to act on it.

   It cannot break anything, because a claim is matched on the line's opaque
   `line_id` and never on the item number. That is exactly why this is a
   warning: before the identifier existed, two lines sharing an item number
   silently collapsed into one in the over-claim guard. Now they do not, and
   the only remaining cost is that two rows on the printed sheet read alike —
   which is a thing to tell somebody, not a thing to refuse to save. */
function renderDupWarn() {
  var box = el('dup-warn');
  if (!box) return;

  var seen = {}, dupes = [];
  for (var i = 0; i < MODEL.lines.length; i++) {
    var L = MODEL.lines[i];
    var ino = String(L.item_no || '').trim();
    if (!ino) continue;
    var k = String(L.section || '') + '\\u0000' + ino;
    if (seen[k]) {
      if (seen[k] === 1) { dupes.push({sec: L.section, ino: ino}); seen[k] = 2; }
    } else {
      seen[k] = 1;
    }
  }

  if (!dupes.length) { box.innerHTML = ''; return; }

  var list = '';
  for (var d = 0; d < dupes.length; d++) {
    list += (d ? ', ' : '') + esc(dupes[d].ino)
         +  ' <span class="fh-sec">(section ' + esc(dupes[d].sec || '?') + ')</span>';
  }
  box.innerHTML =
    '<div class="form-hint">'
  +   '<span class="fh-icon">&#9888;</span>'
  +   '<span><b>Repeated item number' + (dupes.length === 1 ? '' : 's') + ':</b> ' + list
  +   '. Two lines in the same section share a number, so they will print alike '
  +   'and be hard to tell apart on a measurement sheet. '
  +   '<b>This does not affect billing</b> &mdash; each line is tracked separately '
  +   'and claims cannot run together. Saving is not blocked.</span>'
  + '</div>';
}

/* ── Priced lines carrying no quantity — a HINT, never an error ─────────

   A line with a base rate, an escalation and a unit rate but Total Qty 0
   contributes 0.00 to the amount and 0.00 to the subtotal. A schedule made
   only of those shows a full set of rates against a grand total of zero, and
   nothing on the page says why — which reads as a broken form rather than as
   what it is.

   It is a hint and not an error because quantity 0 is a LEGITIMATE state: BOQ
   quantities are provisional and billed as executed (the printed footer
   already says so), so a line awaiting site measurement is correct, not
   incomplete.

   HEADERS ARE NOT COUNTED. A specification header carries the clause and no
   quantity by design (§4.2), so flagging it would be pure noise and would
   train the user to ignore the band.

   The RA consequence is the part worth knowing at entry time rather than
   later: `ra.approved_by_line()` reads `total_qty`, so a line approved at 0
   has nothing to claim against and EVERY RA claim on it is refused by the
   over-claim block. Better learned here than when the first RA bill will not
   save. */
function renderZeroQty() {
  var box = el('zeroqty-hint');
  if (!box) return;

  var n = 0, priced = 0;
  for (var i = 0; i < MODEL.lines.length; i++) {
    var L = MODEL.lines[i];
    if (L.is_header) continue;
    priced++;
    /* The same resolution `lineSummary()` and `sectionTotals()` use: with an
       area breakdown the total IS the breakdown, so read it from the boxes.
       ⚠ A TYPED 0 only (6 October 2026, A3): a blank quantity is no
       quantity, not 0, and is counted by the quiet note instead. */
    if (boxNum(qtyOf(L)) === 0) n++;
  }

  if (!n || !priced) { box.innerHTML = ''; return; }

  var isAll = (n === priced);
  box.innerHTML =
    '<div class="form-hint">'
  +   '<span class="fh-icon">&#9888;</span>'
  +   '<span><b>' + (isAll ? 'Every priced line has' : n + ' priced line'
        + (n === 1 ? ' has' : 's have')) + ' a quantity of 0.</b> '
  +   'They carry rates but contribute <b>nothing</b> to the total'
  +   (isAll ? ', which is why it reads 0.00' : '') + '. '
  +   'That is a valid state for work awaiting site measurement &mdash; '
  +   'quantities are provisional and billed as executed. '
  +   'Note that an RA bill cannot claim against a line approved at 0.'
  +   '</span>'
  + '</div>';
}

/* ── Boxes a refused save found WRONG — never a box found empty ──────────
   ⚠ **6 October 2026, CLIENT_CHANGES.md §0, forty-fifth block, A3.** This
   used to be "the guided fix": every field an import asked for (`_need`) was
   RINGED, glowed, pulsed and carried a "!" badge, a sticky bar counted
   "N fields need you" with Prev / Next, a form opened from an import jumped
   to the first one, Save was stopped while any was blank, and a rate could be
   answered "Not priced (₹0)". All of that existed because a value was BLANK,
   and a blank is now a valid answer — so all of it is gone, and `_need` is
   ignored if an old page posts it.

   What is left is `_err`: the boxes the server's last refused save found
   WRONG — text typed into a numeric box, a negative figure, a discount
   outside 0–100, an HSN/SAC of the wrong shape, a section that no longer
   exists — plus the Date and Project Name when blank, the two header boxes
   that still stop a save. Each is ringed until it is put right; Save takes
   the user to the first one still wrong instead of posting a form the server
   will refuse again. `errMet()` is boq.py's `line_problems()` rule for rule,
   and tests/test_boq_import_guided.py holds the two in step. */
var NEED_ORDER = ['section', 'item_no', 'description', 'total_qty', 'rate',
                  'supply_base_rate', 'supply_escalation_pct', 'supply_rate',
                  'install_base_rate', 'install_escalation_pct', 'install_rate',
                  'supply_disc_pct', 'install_disc_pct',
                  'supply_hsn', 'supply_gst_rate', 'install_sac', 'install_gst_rate'];
var MARK_KEYS = ['section', 'total_qty',
                 'supply_base_rate', 'supply_escalation_pct', 'supply_rate',
                 'install_base_rate', 'install_escalation_pct', 'install_rate',
                 'supply_disc_pct', 'install_disc_pct',
                 'supply_hsn', 'supply_gst_rate', 'install_sac', 'install_gst_rate'];
var NEED_AT = -1;          /* where the last jump took the user */
var TAX_CODE = /^(?:\\d{4}|\\d{6}|\\d{8})$/;

/* A typed figure, keeping BLANK apart from 0: null for blank, a dash or text —
   exactly what boq.py's typed_num() returns None for. */
function typedNum(v) {
  var s = String(v == null ? '' : v).replace(/,/g, '').trim();
  if (s === '' || s === '-' || s === '--' || s === '\\u2014' || s === '\\u2013') return null;
  if (/^[+-]?0[xob]/i.test(s)) return null;
  var n = Number(s);
  return isFinite(n) ? n : null;
}

/* Is this box TEXT the save will refuse? boq.py's typed_num()[1]: blank and a
   dash are fine (absent), a number is fine (a trailing "%" on a percentage
   box), anything else is not a number. */
function numBad(v, pct) {
  var s = String(v == null ? '' : v).replace(/,/g, '').trim();
  if (pct && s.charAt(s.length - 1) === '%') s = s.slice(0, -1).trim();
  if (s === '' || s === '-' || s === '--' || s === '\\u2014' || s === '\\u2013') return false;
  if (/^[+-]?0[xob]/i.test(s)) return true;
  return !isFinite(Number(s));
}

var PCT_BOX = {supply_escalation_pct: 1, install_escalation_pct: 1,
               supply_gst_rate: 1, install_gst_rate: 1};

/* Is this line imported? `_row` (the sheet row) is on every line an import
   wrote and on no other. Its blank boxes say what goes in them in words. */
function isImported(L) { return !!L && L._row !== undefined && L._row !== null && L._row !== ''; }

/* "Unit for all N sizes" — on every line with children: one unit box (the
   line's own widget) and Apply, which fills ONLY the children whose unit is
   blank. A unit already typed on a child is never overwritten. */
function kidUnitBand(i, L) {
  var kids = kidsOf(i);
  if (!kids.length) return '';
  var blank = 0, imp = isImported(L);
  for (var k = 0; k < kids.length; k++) {
    var K = MODEL.lines[kids[k]];
    if (trimmed(K.unit) === '') blank++;
    if (isImported(K)) imp = true;
  }
  return '<div class="lc-kidunit">'
    +   '<div class="form-group"><label>Unit for all <span id="kun' + i + '">' + kids.length
    +     '</span> sizes</label>'
    +     '<select aria-label="Unit for all sizes under this item"'
    +      ' onchange="setKidUnit(' + i + ',this.value)">'
    +      unitOpts(L._kidunit || '') + '</select></div>'
    +   '<button type="button" class="jb-btn" onclick="applyKidUnit(' + i + ')">Apply</button>'
    +   '<span class="lc-kidunit-note">' + (blank
          ? 'fills the ' + blank + ' with no unit &#8212; a unit already typed is kept'
          : 'every size has a unit') + '</span>'
    + '</div>';
}

function setKidUnit(i, v) { MODEL.lines[i]._kidunit = v; }

function applyKidUnit(i) {
  var L = MODEL.lines[i];
  var v = trimmed(L && L._kidunit);
  if (!v) return 0;
  var kids = kidsOf(i), n = 0;
  for (var k = 0; k < kids.length; k++) {
    var K = MODEL.lines[kids[k]];
    if (trimmed(K.unit) !== '') continue;
    K.unit = v;
    delete autoMap(K).unit;   /* the user's own choice: a later pick keeps it */
    n++;
  }
  renderLines();
  return n;
}

function errMet(L, f) {
  if (f === 'section') return !!secByCode(String(L.section || '').trim());
  /* A blank item number or description is a valid answer (A3). */
  if (f === 'item_no' || f === 'description') return true;
  if (L.is_header) return true;
  if (f === 'total_qty') {
    var sec = secByCode(String(L.section || '').trim());
    if (sec && sec.areas && sec.areas.length) {
      for (var a = 0; a < sec.areas.length; a++) {
        if (numBad((L.area_qty || {})[sec.areas[a]], false)) return false;
      }
      return true;
    }
    if (numBad(L.total_qty, false)) return false;
    var q = typedNum(L.total_qty);
    return q === null || q >= 0;
  }
  if (f === 'supply_rate' || f === 'install_rate') {
    if (numBad(L[f], false)) return false;
    var r = typedNum(L[f]);
    return r === null || r >= 0;
  }
  if (f === 'supply_base_rate' || f === 'install_base_rate' || PCT_BOX[f]) {
    return !numBad(L[f], !!PCT_BOX[f]);
  }
  /* boq.py's disc_value(): blank or a dash is no discount, 0–100 is one, and
     anything else is refused on save (6 October 2026, R3). */
  if (f === 'supply_disc_pct' || f === 'install_disc_pct') return !isNaN(discNum(L[f]));
  if (f === 'supply_hsn' || f === 'install_sac') {
    var v = String(L[f] || '').trim();
    return !v || TAX_CODE.test(v);
  }
  return true;
}

function needsOf(L) {
  var out = [], k, f;
  if (!L) return out;
  var err = L._err || [];
  for (k = 0; k < err.length; k++) {
    f = err[k];
    if (NEED_ORDER.indexOf(f) < 0 || out.indexOf(f) >= 0) continue;
    if (!errMet(L, f)) out.push(f);
  }
  out.sort(function (a, b) { return NEED_ORDER.indexOf(a) - NEED_ORDER.indexOf(b); });
  return out;
}

/* Which rendered box carries a mark: "rate" (either unit rate) marks the
   supply one. */
function needKeyOf(f) { return f === 'rate' ? 'supply_rate' : f; }

function needFor(i, key) {
  var n = needsOf(MODEL.lines[i]);
  if (n.indexOf(key) >= 0) return key;
  if (key === 'supply_rate' && n.indexOf('rate') >= 0) return 'rate';
  return '';
}

/* The locator a box carries. The tax codes go by a short alias: their field
   names appear once in the panel and tests/test_editor_nav.py counts them. */
var LF_ALIAS = {supply_hsn: 'hsn', install_sac: 'sac'};
function lfOf(key) { return LF_ALIAS[key] || key; }

function needAttr(i, key) {
  var f = needFor(i, key);
  return ' data-lf="' + i + ':' + lfOf(key) + '"'
    + (f ? ' data-needs="' + f + '" class="needs"' : '');
}

function needWrap(i, key) { return needFor(i, key) ? ' has-needs' : ''; }

function markedEl(i, key) {
  if (!document.querySelector) return null;
  return document.querySelector('[data-lf="' + i + ':' + lfOf(key) + '"]');
}

function toggleMark(e, f) {
  if (!e || !e.classList) return;
  var wrap = e.parentNode;
  if (f) {
    e.setAttribute('data-needs', f);
    e.classList.add('needs');
    if (wrap && wrap.classList) wrap.classList.add('has-needs');
  } else {
    e.removeAttribute('data-needs');
    e.classList.remove('needs');
    if (wrap && wrap.classList) wrap.classList.remove('has-needs');
  }
}

/* A value was typed: re-mark this line's boxes WITHOUT a re-render, which
   would take the caret with it. A box put right loses its ring. */
function refreshNeeds(i) {
  for (var k = 0; k < MARK_KEYS.length; k++) {
    toggleMark(markedEl(i, MARK_KEYS[k]), needFor(i, MARK_KEYS[k]));
  }
}

/* Form fields the server marked on a refused save (the date, the project). */
function formNeeds() {
  var out = [];
  if (!document.querySelectorAll) return out;
  var els = document.querySelectorAll('[data-needs-form]');
  for (var k = 0; k < els.length; k++) {
    if (String(els[k].value || '').trim() === '') out.push({el: els[k]});
  }
  return out;
}

function needList() {
  var out = formNeeds();
  for (var i = 0; i < MODEL.lines.length; i++) {
    var n = needsOf(MODEL.lines[i]);
    for (var k = 0; k < n.length; k++) out.push({i: i, f: n[k]});
  }
  return out;
}

/* Open whatever hides line i: the line, its section, its header. Returns
   whether anything changed, so the caller knows to re-render. */
function openNeedPath(i) {
  var L = MODEL.lines[i], changed = false;
  if (!isOpen(L)) { L._open = true; changed = true; }
  var S = secByCode(L.section);
  if (S && !isOpen(S)) { S._open = true; changed = true; }
  /* Its header, by THE parent rule — the one fold that can hide it. */
  var p = parentAt(i);
  if (p !== null && p >= 0) {
    var P = MODEL.lines[p];
    if (P.is_header && !isOpen(P)) { P._open = true; changed = true; }
  }
  return changed;
}

function reducedMotion() {
  return typeof window !== 'undefined' && window.matchMedia
    && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/* Take the user to box k of the list: open what hides it, centre it, focus
   it. Used by Save, when a box a refused save found wrong is still wrong. */
function showNeed(list, k) {
  var t = list[k];
  NEED_AT = k;
  var target = t.el;
  if (!target) {
    if (openNeedPath(t.i)) renderLines();
    target = markedEl(t.i, needKeyOf(t.f));
  }
  if (!target) return;
  if (target.scrollIntoView) {
    target.scrollIntoView({block: 'center', behavior: reducedMotion() ? 'auto' : 'smooth'});
  }
  if (target.focus) target.focus({preventScroll: true});
}

/* Before the first render: every line with a box still wrong is opened, so
   its marked boxes exist on the page. */
function bootNeeds() {
  for (var i = 0; i < MODEL.lines.length; i++) {
    if (needsOf(MODEL.lines[i]).length) openNeedPath(i);
  }
}

/* After it: wire the server-marked form fields so a typed value clears the
   ring. ⚠ Nothing jumps anywhere on load any more — an import used to take
   the user to the first blank (A3). */
function startNeeds() {
  if (document.querySelectorAll) {
    var els = document.querySelectorAll('[data-needs-form]');
    for (var k = 0; k < els.length; k++) {
      els[k].addEventListener('input', function () {
        toggleMark(this, String(this.value || '').trim() ? '' : this.getAttribute('data-needs-form'));
      });
    }
  }
}

/* The source of an item number and a lump sum, on the row and in its panel:
   "auto" = worked out from the sheet's structure; "LS · review" = an amount
   with no quantity or rate, taken as 1 LS. Chips, not marks: no glow. */
function srcChip(L) {
  var h = '';
  if (L._item_src === 'auto') {
    h += ' <span class="chip-auto" title="Worked out from the sheet&#39;s structure &#8212; check it">auto</span>';
  }
  if (L._ls) {
    h += ' <span class="chip-ls" title="An amount with no quantity or rate on the sheet, taken as 1 LS">LS &middot; review</span>';
  }
  /* 1 October 2026: "RO" in the sheet's quantity — quantity 0, rates kept.
     Grey, like "not priced": it is what the sheet says, not a problem. */
  if (L._ro) {
    h += ' <span class="chip-ro" title="Rate only (RO) on the source sheet: quantity 0, rates kept">rate only</span>';
  }
  return h;
}

/* The suggested item number (30 September 2026): under a parent, the next
   free child in the SAME convention the spec-library insert and the importer
   use — 24.a, 24.b … 24.z, 24.aa. It used to read "4.1" whatever the row. */
function subLabel(n) {
  var s = '';
  n = n + 1;
  while (n) {
    var r = (n - 1) % 26;
    s = String.fromCharCode(97 + r) + s;
    n = Math.floor((n - 1) / 26);
  }
  return s;
}

function nextChildNo(p, code, self) {
  var top = 0;
  for (var j = 0; j < MODEL.lines.length; j++) {
    if (j === self) continue;
    var C = MODEL.lines[j];
    if (C.section !== code) continue;
    var ino = String(C.item_no || '');
    if (ino.indexOf(p + '.') !== 0) continue;
    var t = ino.slice(p.length + 1).toLowerCase();
    if (!/^[a-z]+$/.test(t)) continue;
    var n = 0;
    for (var c = 0; c < t.length; c++) n = n * 26 + (t.charCodeAt(c) - 96);
    top = Math.max(top, n);
  }
  return p + '.' + subLabel(top);
}

function itemPlaceholder(i) {
  var L = MODEL.lines[i];
  var p = String((L && L.parent_item_no) || '').trim();
  return p ? nextChildNo(p, L.section, i) : '4.a';
}

/* ── The quiet note (6 October 2026, the §0 forty-fifth block, A3) ──────
   "N lines have no rate, M lines have no quantity" — grey, live, and never a
   block: it REPLACES the red band that listed imported lines waiting for a
   quantity and stopped the save. boq.py's blank_summary(); "no rate" is no
   unit rate on either track (a 0 is a rate), "no quantity" a blank one. */
function renderBlankNote() {
  var box = el('blank-note');
  if (!box) return;
  var nr = 0, nq = 0;
  for (var i = 0; i < MODEL.lines.length; i++) {
    var L = MODEL.lines[i];
    if (!L || L.is_header) continue;
    if (typedNum(L.supply_rate) === null && typedNum(L.install_rate) === null) nr++;
    if (typedNum(qtyOf(L)) === null) nq++;
  }
  var bits = [];
  if (nr) bits.push(nr + ' line' + (nr === 1 ? ' has' : 's have') + ' no rate');
  if (nq) bits.push(nq + ' line' + (nq === 1 ? ' has' : 's have') + ' no quantity');
  box.innerHTML = bits.length ? '<div class="quiet-note">' + bits.join(', ') + '.</div>' : '';
}

function renderJump() {
  var box = el('jump-bar');
  if (!box) return;
  var h = '<span class="jb-lbl">Jump to</span>';
  for (var s = 0; s < MODEL.sections.length; s++) {
    var S = MODEL.sections[s];
    h += '<button type="button" class="jb-btn" onclick="jumpTo(' + s + ')">'
      +  esc(S.code || '?') + '</button>';
  }
  h += '<span class="jb-sp"></span>'
    +  '<button type="button" class="jb-btn" onclick="expandAll()">Expand all</button>'
    +  '<button type="button" class="jb-btn" onclick="collapseAll()">Collapse all</button>';
  box.innerHTML = h;
}

function totalOf(L, areas) {
  var t = 0, any = false;
  for (var a = 0; a < areas.length; a++) {
    var v = L.area_qty[areas[a]];
    if (v !== '' && v != null) { t += num(v); any = true; }
  }
  return any ? String(Math.round(t * 1000) / 1000) : '';
}

/* base x (1 + escalation / 100), to the paisa — THE form's base + escalation
   computation, written once. `hint()` suggests it beside a blank rate box and
   `useRate()` types it; `bootCost()` types it into a cost import's blank unit
   rates on load (1 October 2026), so an import writes no second formula. */
function suggestRate(base, pct) {
  return Math.round(num(base) * (1 + num(pct) / 100) * 100) / 100;
}

/* A line imported from a COST sheet (1 October 2026) arrives with its base
   rate and its escalation filled and its unit rate blank, the track named in
   `_cost`. Before the first render, each such blank unit rate is filled from
   `suggestRate()` — exactly what pressing "use" beside it would type — and the
   key is dropped, so a rate cleared by hand afterwards stays cleared. */
function bootCost() {
  for (var i = 0; i < MODEL.lines.length; i++) {
    var L = MODEL.lines[i];
    if (!L || !L._cost) continue;
    for (var t = 0; t < L._cost.length; t++) {
      var leg = L._cost[t];
      var base = L[leg + '_base_rate'], rate = L[leg + '_rate'];
      if ((rate === '' || rate == null) && base !== '' && base != null
          && String(base).trim() !== '-') {
        L[leg + '_rate'] = String(suggestRate(base, L[leg + '_escalation_pct']));
      }
    }
    delete L._cost;
  }
}

/* The escalated rate is a SUGGESTION, never imposed — purchase.py's fillRate()
   makes the same call about a catalogue price. The client's own sheets carry a
   dozen lines where the agreed rate deliberately differs from
   base x (1 + escalation), so overwriting the box would destroy real data. The
   hint says so rather than correcting it. */
function hint(i) {
  var L = MODEL.lines[i];
  if (!L || L.is_header) return;
  var pairs = [['sd', 'supply_base_rate', 'supply_escalation_pct', 'supply_rate'],
               ['id', 'install_base_rate', 'install_escalation_pct', 'install_rate']];
  for (var p = 0; p < pairs.length; p++) {
    var box = el(pairs[p][0] + i);
    if (!box) continue;
    var base = L[pairs[p][1]], pct = L[pairs[p][2]], rate = L[pairs[p][3]];
    var txt = '';
    if (base !== '' && base != null && String(base).trim() !== '-') {
      var d = suggestRate(base, pct);
      if (rate === '' || rate == null) {
        txt = 'suggests <b>' + d + '</b> &#8212; <a href="#" onclick="useRate('
            + i + ',&quot;' + pairs[p][3] + '&quot;,' + d + ');return false;">use</a>';
      } else if (trimmed(pct) !== '' && Math.abs(num(rate) - d) > 0.005) {
        /* ⚠ Only when an escalation was TYPED (6 October 2026, R2). With a
           base and no escalation the unit rate typed or imported stands, and
           saying "escalation implies <the base> — rate differs" on every such
           line read as the form demanding an escalation. */
        txt = 'escalation implies ' + d + ' &#8212; rate differs, kept as entered';
      }
    }
    box.innerHTML = txt;
  }
}

function useRate(i, key, v) {
  MODEL.lines[i][key] = String(v);
  renderLines();
}

function setLine(i, key, val) {
  var L = MODEL.lines[i];
  L[key] = val;
  /* The user has now had their say about this field. Rule 5: a later pick
     leaves it alone. Deleting the flag rather than setting a "typed" one keeps
     the map small and makes `canFill` a single lookup. */
  delete autoMap(L)[key];
  if (key === 'supply_base_rate' || key === 'supply_escalation_pct'
   || key === 'supply_rate' || key === 'install_base_rate'
   || key === 'install_escalation_pct' || key === 'install_rate') {
    hint(i);
  }
  /* The net rate and its amount follow the rate, the discount and the
     quantity (R3), without a re-render. */
  if (key === 'supply_rate' || key === 'install_rate' || key === 'supply_disc_pct'
   || key === 'install_disc_pct' || key === 'total_qty') {
    netHint(i);
  }
  /* Typed behind the fold: keep the fold's own summary line telling the truth
     without a re-render, which would take the caret with it. */
  if (MORE_KEYS[key]) {
    var ms = el('ms' + i);
    if (ms) ms.innerHTML = moreSummary(L);
  }
  /* The quiet note follows a quantity or a rate as it is typed (A3). */
  if (key === 'total_qty' || key === 'supply_rate' || key === 'install_rate') {
    renderBlankNote();
  }
  if (key === 'parent_item_no') {
    var ino = markedEl(i, 'item_no');
    if (ino) ino.setAttribute('placeholder', itemPlaceholder(i));
  }
  /* What a child line is part of follows the typing, without a re-render:
     the parent's description or Make, this line's Under item, or any Item
     No. that a child might now resolve to (the parent rule). */
  if (key === 'description' || key === 'remark' || key === 'item_no'
      || key === 'parent_item_no') {
    refreshCtx();
  }
  refreshNeeds(i);
}

function setArea(i, area, val) {
  MODEL.lines[i].area_qty[area] = val;
  var sec = secByCode(MODEL.lines[i].section);
  var box = el('tq' + i);
  if (box && sec) box.textContent = totalOf(MODEL.lines[i], sec.areas || []);
  renderBlankNote();
  netHint(i);
  refreshNeeds(i);
}

function setSection(i, code) {
  MODEL.lines[i].section = code;
  /* An area quantity keyed to a name the new section does not declare would be
     dropped silently on save, so it is dropped here, where the user can see
     it happen. */
  var sec = secByCode(code), keep = {};
  var areas = (sec && sec.areas) || [];
  for (var a = 0; a < areas.length; a++) {
    var n = areas[a];
    if (MODEL.lines[i].area_qty[n] != null) keep[n] = MODEL.lines[i].area_qty[n];
  }
  MODEL.lines[i].area_qty = keep;
  /* Arriving in a section that takes a typed total with nothing typed is the
     same state as a fresh insert, and gets the same default. A typed figure
     is left alone, and a line bound for an area section keeps whatever it
     carried: `qtyOf()` never reads it there, and it is still in place if the
     line is moved back.
     ⚠ NOT an IMPORTED line (6 October 2026, A1/A2): a blank there is what
     the client's sheet said, and a moved row landing at 1 would be a figure
     nobody wrote. (It used to be only an imported line the sheet had left
     blank by a flag, `_block`, which no longer exists.) */
  if (!areas.length && !isImported(MODEL.lines[i])
      && (MODEL.lines[i].total_qty === '' || MODEL.lines[i].total_qty == null)) {
    MODEL.lines[i].total_qty = DEFAULT_QTY;
  }
  renderLines();
}

function setHeader(i, on) {
  MODEL.lines[i].is_header = on;
  renderLines();
}

/* Choosing a SPEC. See "WHAT A PICK DOES TO A ROW" above.

   A rate in the library is a reference default from another project, not what
   was agreed on this one — purchase.py's fillRate() makes the same call about
   a vendor's price, and handover §4.2 rule 4 says the BOQ stores what was
   entered. "Never overwrites typed" is that rule; "overwrites auto" is what
   makes changing your mind work. */
function fillFromSpec(i, sid) {
  var L = MODEL.lines[i];
  L._spec = sid;
  L._variant = null;

  var sp = SPECS[sid];
  if (!sp) { renderLines(); return; }

  /* Whatever a variant of the PREVIOUS spec left behind is no longer true of
     this row. Typed values are the user's and stay. */
  clearAuto(L, VARIANT_FIELDS);

  if (canFill(L, 'description'))      setAuto(L, 'description', sp.spec_text);
  if (canFill(L, 'supply_hsn'))       setAuto(L, 'supply_hsn', sp.supply_hsn);
  if (canFill(L, 'install_sac'))      setAuto(L, 'install_sac', sp.install_sac);
  if (canFill(L, 'supply_gst_rate'))  setAuto(L, 'supply_gst_rate', String(sp.supply_gst_rate));
  if (canFill(L, 'install_gst_rate')) setAuto(L, 'install_gst_rate', String(sp.install_gst_rate));

  /* Nothing left to choose, so apply it now. */
  if (isUnsized(sp)) { applyVariant(i, 0); }

  renderLines();
}

/* Choosing a VARIANT, by index. */
function fillFromVariant(i, idx) {
  if (idx === '' || idx === null || idx === undefined) return;
  applyVariant(i, parseInt(idx, 10));
  renderLines();
}

function applyVariant(i, idx) {
  var L = MODEL.lines[i];
  var sp = SPECS[L._spec];
  if (!sp) return;
  var v = sp.variants[idx];
  if (!v) return;

  L._variant = idx;
  if (canFill(L, 'unit')) setAuto(L, 'unit', v.unit);
  if (canFill(L, 'supply_base_rate') && v.s_base !== null && v.s_base !== '') {
    setAuto(L, 'supply_base_rate', String(v.s_base));
  }
  if (canFill(L, 'install_base_rate') && v.i_base !== null && v.i_base !== '') {
    setAuto(L, 'install_base_rate', String(v.i_base));
  }
  /* On the printed sheet the child row of a size family says the variant
     label, and the header above it carries the clause. An unsized spec has no
     label, so its description stays the clause itself. */
  if (v.label && canFill(L, 'description')) {
    setAuto(L, 'description', v.label);
  }
}

/* ── Insert a whole size family ────────────────────────────────────────
   One click turns a spec into the shape their sheet actually uses: a header
   row carrying the clause, then one child row per size, numbered N, N.a,
   N.b … An unsized spec has nothing to expand, so it inserts one plain line.
   Building item 24 by hand is otherwise ten rows of typing. */
function insertFamily() {
  var sid = el('bulk-spec').value;
  var code = el('bulk-section').value;
  var sp = SPECS[sid];
  if (!sp) return;

  var next = nextItemNo(code);
  var from = MODEL.lines.length;
  /* Land the family somewhere visible: open its section, and open the header
     so its children show as summaries. The children themselves stay closed —
     ten expanded panels is the problem this is here to avoid. */
  var S = secByCode(code);
  if (S) S._open = true;

  if (isUnsized(sp)) {
    var one = blankLine(code);
    one._open = false;
    one.item_no = String(next);
    setAuto(one, 'description', sp.spec_text);
    applySpecFields(one, sp, sid);
    applyVariantFields(one, sp.variants[0], 0);
    MODEL.lines.push(one);
  } else {
    var head = blankLine(code);
    head.item_no = String(next);
    head.is_header = true;
    head._open = true;
    head._spec = sid;
    setAuto(head, 'description', sp.spec_text);
    MODEL.lines.push(head);

    var letters = 'abcdefghijklmnopqrstuvwxyz';
    for (var v = 0; v < sp.variants.length; v++) {
      var kid = blankLine(code);
      kid._open = false;
      kid.item_no = String(next) + '.' + letters.charAt(v);
      kid.parent_item_no = String(next);
      setAuto(kid, 'description', sp.variants[v].label);
      applySpecFields(kid, sp, sid);
      applyVariantFields(kid, sp.variants[v], v);
      MODEL.lines.push(kid);
    }
  }
  el('bulk-spec').value = '';
  if (window.itemFind) { itemFind.sync(el('bulk-spec')); }
  renderLines();
  /* The viewport does not move: the next insert is another selection in the
     picker directly above, and the section bar's line count updates in place. */
  flashLines(from);
  var pick = el('bulk-spec');
  if (pick && pick.focus) pick.focus();
}

function applySpecFields(L, sp, sid) {
  L._spec = sid;
  setAuto(L, 'supply_hsn', sp.supply_hsn);
  setAuto(L, 'install_sac', sp.install_sac);
  setAuto(L, 'supply_gst_rate', String(sp.supply_gst_rate));
  setAuto(L, 'install_gst_rate', String(sp.install_gst_rate));
}

function applyVariantFields(L, v, idx) {
  L._variant = idx;
  setAuto(L, 'unit', v.unit);
  if (v.s_base !== null && v.s_base !== '') setAuto(L, 'supply_base_rate', String(v.s_base));
  if (v.i_base !== null && v.i_base !== '') setAuto(L, 'install_base_rate', String(v.i_base));
}

/* The next whole number free in this section — 24 when 1..23 are taken. */
function nextItemNo(code) {
  var top = 0;
  for (var i = 0; i < MODEL.lines.length; i++) {
    if (MODEL.lines[i].section !== code) continue;
    var m = /^(\\d+)/.exec(String(MODEL.lines[i].item_no || ''));
    if (m) top = Math.max(top, parseInt(m[1], 10));
  }
  return top + 1;
}

function addLine() {
  var from = MODEL.lines.length;
  var L = blankLine();
  MODEL.lines.push(L);
  /* Adding a line to a section the user has collapsed would put it somewhere
     they cannot see. */
  var S = secByCode(L.section);
  if (S) S._open = true;
  renderLines();
  /* `nearest` is the whole point: a row already on screen does not move the
     page at all, and one below the fold is brought just far enough up to read.
     A new line opens expanded and is there to be typed into, so unlike the
     bulk bar this one does follow it. */
  var card = flashLines(from);
  if (card && card.scrollIntoView) card.scrollIntoView({block: 'nearest'});
}

function delLine(i) {
  MODEL.lines.splice(i, 1);
  renderLines();
}

/* ── A line directly UNDER this one (8 December 2026, CLIENT_CHANGES.md §0
   ninety-fifth block) ──────────────────────────────────────────────────────
   The client's sheet lists an Air Release Valve and leaves out the Ball Valve
   that is fitted under it; their operator adds it right below, not at the end
   of the section. `addLine()` can only append.

   The new line is a CHILD of the line it was asked from - `parent_item_no`
   is that line's item number and its own is the next free letter
   (`nextChildNo()`: 10 -> 10.a, then 10.b), which is exactly what typing the
   "Under item" box by hand gives. Asked from a line that is ITSELF a child,
   it is that line's next sibling (10.a -> 10.b, never 10.a.a). It goes after
   the line and after any children already under it, so a second insert
   lands below the first.

   ⚠ Order is the array's: `line_items` is saved in MODEL.lines order and
     printed in it. Nothing here renumbers an existing line - the client's own
     numbers on an imported sheet stay as they came. */
function insertBelow(i) {
  var A = MODEL.lines[i];
  if (!A) return;
  var L = blankLine(A.section);
  var own = trimmed(A.item_no), p = trimmed(A.parent_item_no);
  var anchor = p || own;
  if (anchor) {
    L.parent_item_no = anchor;
    L.item_no = nextChildNo(anchor, A.section, -1);
  }
  var at = i + 1;
  if (!p && own) {
    var kids = kidsOf(i);
    for (var k = 0; k < kids.length; k++) if (kids[k] >= at) at = kids[k] + 1;
  }
  MODEL.lines.splice(at, 0, L);
  var S = secByCode(L.section);
  if (S) S._open = true;
  renderLines();
  var card = flashLines(at, at);
  if (card && card.scrollIntoView) card.scrollIntoView({block: 'nearest'});
}

/* The editor's own bookkeeping — `_spec`, `_variant`, `_auto`, `_open` — is UI
   state and must never reach the record: a BOQ line carries no spec_id
   (handover §4.2) and certainly no scroll position.

   It IS posted, though, and deliberately. The record is kept clean on the
   SERVER, by construction: `_clean_lines()` and `_clean_sections()` build a
   fresh dict out of named keys, so an underscore key cannot get in whatever
   the browser sends, and `test_no_ui_state_reaches_the_record` asserts it.
   Stripping here as well would throw the state away on a rejected POST — the
   user would get their input back with every line slammed shut and the
   picker's typed/auto memory wiped, which is the opposite of the
   always-return-the-user's-input contract this form is held to.

   ⚠ **A blank never stops it** (6 October 2026, CLIENT_CHANGES.md §0,
   forty-fifth block, A3). It used to refuse while an imported line waited for
   its quantity (`isBlocked`) and while any field an import asked for was
   empty (`needList()` over `_need`); both are gone with the rules behind
   them. What still stops it is a box the server's LAST refused save found
   wrong and that is still wrong — text in a numeric box, a negative figure,
   a discount out of range — which the server would only refuse again: it
   takes the user to the first one instead. */
function saveJSON() {
  var list = needList();
  if (list.length) {
    showNeed(list, 0);
    return false;
  }
  el('boq_json').value = JSON.stringify(MODEL);
  return true;
}

function toggleShipSame(same) {
  var box = el('ship-fields');
  if (box) box.style.display = same ? 'none' : '';
}

/* ── Address book picker — same behaviour as the quotation form ────── */
function setSelectValue(e, value) {
  if (!e || !value) return;
  var found = Array.prototype.some.call(e.options, function (o) { return o.value === value; });
  if (!found) {
    var opt = document.createElement('option');
    opt.value = value; opt.textContent = value;
    e.appendChild(opt);
  }
  e.value = value;
}

function applyAddr(kind, sel) {
  var a = ADDR_BOOK[sel.value];
  if (!a) return;
  var set = function (id, v) { var e = el(id); if (e && v) e.value = v; };
  var street = [a.line1, a.line2, a.landmark].filter(Boolean).join('\\n');
  var addrEl = el(kind + '_addr');
  if (addrEl) addrEl.value = street;
  set(kind + '_city', a.city);
  set(kind + '_pin', a.pincode);
  set(kind + '_phone', a.phone);
  set(kind + '_gstin', a.gstin);
  setSelectValue(el(kind + '_state'), a.state);
  if (kind === 'bill') {
    set('account_name', a.company);
    set('contact_person', a.contact_name);
  } else {
    set('ship_acct_name', a.company);
    var same = el('ship_same_chk');
    if (same && same.checked) { same.checked = false; toggleShipSame(false); }
  }
}

bootCost();
renderSections();
bootNeeds();
renderLines();
startNeeds();
</script>
"""


# =============================================================================
# IN-PLACE EDIT — 2 November 2026 (CLIENT_CHANGES.md §0 block of that date,
# Part 2; ABOUT.md §7 gap 105 closed)
# =============================================================================
#
# `/boq/edit/<id>` is `/boq/create`'s own form, prefilled from the record and
# saved ONTO it: sections, lines and sub-items (add / remove / move / every
# column, base / escalation / discount included), the party, the project, the
# terms, the round-off tick and the ROOT's number (forward only). A revision
# is still made through `?revise=`, with `revision_blockers()` and the
# over-claim guard exactly as they were.
#
# ⚠ **Lock 2, and nothing else.** A line claimed on any RA bill of the chain
#   cannot be DELETED (`revision_blockers()`, reused rather than restated) and
#   its quantity cannot go BELOW what the live bills claim on it
#   (`claimed_qty_by_line()`). Everything else is editable in place.
# ⚠ Every in-place edit is logged (`editlog`, a BOQ is a sent schedule — the
#   proforma's precedent) with the screen-only band on `/boq/view`; the print
#   carries none.

BOQ_EDIT_FIELDS = (("ref", "BOQ No."), ("date", "Date"), ("project_name", "Project name"),
                   ("site_location", "Site"), ("account_name", "Customer"),
                   ("contact_person", "Contact person"), ("to", "Billing address"),
                   ("bill_gstin", "Customer GSTIN"), ("ship_acct_name", "Ship-to name"),
                   ("ship_addr", "Ship-to address"), ("ship_city", "Ship-to city"),
                   ("ship_pin", "Ship-to PIN"), ("rate_basis_label", "Rate basis"),
                   ("rate_basis", "Rates are for (Supply / Installation / SITC)"),
                   ("payment_terms", "Payment terms"), ("delivery_terms", "Terms of delivery"),
                   ("notes", "Note"), ("project_id", "Project"),
                   ("round_off_on", "Round off to nearest rupee"),
                   ("subtotal", "Subtotal"))


def chain_ids(boq_id: str) -> set:
    """Every BOQ id in this id's revision chain — root, ancestors AND descendants."""
    root = str((chain_root(boq_id) or {}).get("id") or boq_id or "")
    out = set()
    for bid in (STORE.get("boqs") or {}):
        if str((chain_root(bid) or {}).get("id") or "") == root:
            out.add(bid)
    return out


def claimed_qty_by_line(boq_id: str) -> dict:
    """
    `{line_id: qty}` claimed on every LIVE (not cancelled) RA bill of this
    BOQ's whole chain — lock 2's floor. Read straight off `STORE["ra_bills"]`
    because boq.py may never import ra.py (ABOUT.md §2b), the same one-way
    trick `claims_against_chain()` uses.
    """
    ids = chain_ids(boq_id)
    out: dict = {}
    for bill in (STORE.get("ra_bills") or {}).values():
        if str(bill.get("boq_id") or "") not in ids:
            continue
        if str(bill.get("status") or "").strip().lower() == "cancelled":
            continue
        for c in bill.get("claims") or []:
            lid = _line_id(c.get("line_id"))
            q = float(_num(c.get("qty"), 0.0))
            if lid and q > 0:
                out[lid] = out.get(lid, 0.0) + q
    return out


def _editlog_band(boq: dict) -> str:
    """The screen-only edit band on `/boq/view`, or "" (2 Nov 2026)."""
    import editlog as _EL
    return _EL.band(boq, "bill of quantities")


def _boq_log_lines(lines: list) -> list:
    """A BOQ's lines in `editlog.line_text()`'s shape — words, qty, both rates."""
    out = []
    for li in lines or []:
        rates = " / ".join(f"{k.split('_')[0]} {li.get(k):g}" for k in ("supply_rate", "install_rate")
                           if isinstance(li.get(k), (int, float)))
        out.append({"is_header": bool(li.get("is_header")),
                    "name": f"{li.get('item_no') or ''} {li.get('description') or ''}".strip(),
                    "qty": li.get("total_qty"), "unit": li.get("unit"),
                    "price": rates, "total": ""})
    return out


def _edit_prefill(boq: dict) -> tuple:
    """`(boot, prefill)` for the edit form — `_form_payload_from()` plus what an
    edit has to show that a revision does not (the date, the ship-to block,
    the billing address as stored)."""
    boot, prefill = _form_payload_from(boq)
    acct = str(boq.get("account_name") or "")
    to_lines = [l for l in str(boq.get("to") or "").split("\n")]
    if to_lines and to_lines[0].strip() == acct.strip():
        to_lines = to_lines[1:]
    to_lines = [l for l in to_lines if not l.startswith("GSTIN: ")]
    prefill.update({
        "date": boq.get("date", ""), "rev_no": str(int(_num(boq.get("rev_no"), 0))),
        "supersedes": boq.get("supersedes", ""),
        "bill_addr": "\n".join(to_lines), "bill_city": "", "bill_state": "",
        "bill_pin": "",
        "ship_same": "1" if boq.get("ship_same") else "",
        "ship_acct_name": boq.get("ship_acct_name", ""),
        "ship_addr": boq.get("ship_addr", ""), "ship_city": boq.get("ship_city", ""),
        "ship_pin": boq.get("ship_pin", ""),
        "company_branch": boq.get("company_branch", ""),
        "auth_signatory": boq.get("auth_signatory", ""),
        "project_id": boq.get("project_id", ""),
    })
    return boot, prefill


@boq_bp.route("/edit/<id>", methods=["GET", "POST"])
def edit_boq(id: str):
    """The in-place edit — see the section note above."""
    boq = (STORE.get("boqs") or {}).get(id)
    if not boq:
        return redirect(url_for("boq.list_boqs", msg="BOQ not found.", type="error"))
    return create_boq(editing=boq)


@boq_bp.route("/create", methods=["GET", "POST"])
def create_boq(imported: dict = None, editing: dict = None):
    """
    ⚠ `imported` is the ONE seam Import BOQ from Excel uses (29 September
      2026). Flask never passes it — `/boq/create` has no URL variables — so a
      request to this route is exactly what it always was. `boqimport.py`
      calls this function from its own GET route with `{"boot", "prefill",
      "banner_html"}`, and it then renders like `?demo=1`: the editor filled,
      a banner saying what arrived and that nothing is saved, and the ordinary
      Save. Only two things differ on that page: the banner, and an explicit
      `action` on the form — rendered at `/boq/import/<token>/form`, a form
      with no action would post back there instead of here. The POST path
      below never sees `imported` and is unchanged.

    ⚠ **ONE function-body `import project` and TWO one-line calls into it** —
      §0's fifty-eighth block, item 1, 28 October 2026. The whole of *"the
      project makes itself from this schedule"* lives in `project.py`; this
      file holds the call sites and no rule, marked CALL SITE 1 OF 2 (the
      picker) and CALL SITE 2 OF 2 (what the POST stores). The touch is
      deliberately this small because `boq.py` is also being edited on an
      unpushed office-PC line and has to merge by hand.

      The import is in the body rather than at module level for
      `project._untagged_line()`'s reason from the other side: `project.py` is
      a LEAF and the graph is kept shallow on purpose
      (`tests/test_import_directions.py`). It is bound once, here, because
      CALL SITE 2 runs on the POST before CALL SITE 1 renders.
    """
    import project as _PJ
    ensure_demo_specs()

    error = ""
    sections: list = []
    lines: list = []
    blockers: list = []
    form_needs: list = []

    # A Resume (formdraft.py, §0 sixty-fourth block, Part 4) only REDRAWS:
    # the page below re-reads the posted form exactly as a refused save does;
    # nothing is checked, nothing is saved, no number is spent.
    if request.method == "POST" and not FD.is_resume(request.form) and editing is not None:
        form = request.form
        err_idx = -1
        raw_json = form.get("boq_json", "")
        raw_sections, raw_lines, error = _parse_payload(raw_json)
        if not error and not (form.get("date") or "").strip():
            error = "The BOQ needs a date."
        if not error and not (form.get("project_name") or "").strip():
            error = "The BOQ needs a project name."
        if not error:
            sections, error = _clean_sections(raw_sections)
        if not error:
            lines, error, err_idx = _clean_lines(
                raw_lines, sections, len(raw_json.encode("utf-8")))
        # LOCK 2 — a claimed line is not deleted, and its quantity does not go
        # below what the live bills claim on it.
        if not error:
            blockers = revision_blockers(editing.get("line_items") or [], lines,
                                         claims_against_chain(editing["id"]))
            if blockers:
                error = ("This edit removes lines that have already been "
                         "claimed against.")
        if not error:
            floor = claimed_qty_by_line(editing["id"])
            for li in lines:
                lid = _line_id(li.get("line_id"))
                if lid in floor and not li.get("is_header"):
                    q = li.get("total_qty")
                    if q is None or float(q) + 1e-9 < floor[lid]:
                        error = (f"Item {P.esc(_item_no(li.get('item_no')))} has "
                                 f"{floor[lid]:g} already claimed on RA bills, so its "
                                 f"quantity cannot go below {floor[lid]:g} (it is "
                                 f"{'blank' if q is None else f'{float(q):g}'} here).")
                        break
        # The RATE BASIS (21 Nov 2026, §0 83rd block). A POST from a page that
        # offers no select (an older page, a script) keeps the record's own.
        # Refused — never "fixed" — when a hidden track still carries a rate.
        basis = rate_basis_value(form.get(RATE_BASIS_KEY)) or rate_basis_of(editing)
        if not error:
            error = rate_basis_problems(lines, basis)
        # The ROOT's number, forward only; a revision's is its root's.
        _new_ref = str(editing.get("ref") or "")
        if not error and not editing.get("supersedes"):
            import docnum as _DN
            _own_n = _DN.root_ordinal_of(_new_ref)
            _fy = _DN.fy_of_ref(_new_ref, editing.get("fy"))
            _n, error = _DN.validate(_DN.BOQ, _fy, form.get("doc_no_seq"), _own_n,
                                     _may_set_number())
            if not error and _n != _own_n:
                _new_ref = P.fy_ref(B.COMPANY_SHORT, _REF_SERIES, _fy, _n, cap=_REF_CAP)
        if not error:
            import editlog as _EL
            before = {k: v for k, v in editing.items() if k != _EL.FIELD}
            before_lines = [dict(li) for li in editing.get("line_items") or []]
            prev_rec = STORE["boqs"].get(str(editing.get("supersedes") or ""))
            new_pid = _PJ.project_id_for_boq(form, prev_rec)
            editing.update({
                "date": (form.get("date") or "").strip(),
                "project_id": new_pid,
                "project_name": (form.get("project_name") or "").strip(),
                "site_location": (form.get("site_location") or "").strip(),
                "account_name": (form.get("account_name") or "").strip(),
                "contact_person": (form.get("contact_person") or "").strip(),
                "to": _to_block(form),
                "bill_gstin": (form.get("bill_gstin") or "").strip(),
                "ship_same": bool(form.get("ship_same")),
                "ship_acct_name": (form.get("ship_acct_name") or "").strip(),
                "ship_addr": (form.get("ship_addr") or "").strip(),
                "ship_city": (form.get("ship_city") or "").strip(),
                "ship_state": (form.get("ship_state") or "").strip(),
                "ship_pin": (form.get("ship_pin") or "").strip(),
                "rate_basis_label": (form.get("rate_basis_label") or "").strip() or DEFAULT_RATE_BASIS,
                "sections": sections, "line_items": lines,
                "payment_terms": (form.get("payment_terms") or "").strip(),
                "delivery_terms": (form.get("delivery_terms") or "").strip(),
                "notes": (form.get("notes") or "").strip(),
                "company_branch": (form.get("company_branch") or "").strip(),
                "auth_signatory": (form.get("auth_signatory") or "").strip(),
                BLANK_MODEL_KEY: BLANK_MODEL,
            })
            # Written only when it CHANGES or the record already carries it, so
            # an old BOQ edited for something else gains no key and no log row.
            if basis != rate_basis_of(before) or RATE_BASIS_KEY in before:
                editing[RATE_BASIS_KEY] = basis
            sup, ins, tot = boq_totals(editing)
            editing["supply_subtotal"], editing["install_subtotal"] = sup, ins
            editing["subtotal"] = tot
            editing[RO.FIELD] = RO.form_choice(form, legacy=RO.is_on(editing, False))
            import pricesummary as _PS
            _PS.apply_form(editing, form, creating=False,
                           may_save_library=_may_edit_settings())
            _t, editing["round_off"], _g = grand_of(editing)
            if _new_ref != str(before.get("ref") or ""):
                # The root renumbered: every revision of it follows (`<root>/N`).
                old_ref = str(before.get("ref") or "")
                editing["ref"] = _new_ref
                _DN.note_used(_DN.BOQ, _fy, _n)
                _DN.record_override(editing, old_ref, _new_ref, _actor_id())
                for b in (STORE.get("boqs") or {}).values():
                    r_ = str(b.get("ref") or "")
                    if b is not editing and r_.startswith(old_ref + "/"):
                        b["ref"] = _new_ref + r_[len(old_ref):]
            changes = (_EL.diff(before, editing, BOQ_EDIT_FIELDS)
                       + _EL.line_diff(_boq_log_lines(before_lines),
                                       _boq_log_lines(editing["line_items"]))
                       # the summary tick and the BOQ's own terms (26 Nov 2026)
                       + _PS.log_changes(before, editing))
            _EL.record(editing, changes, _actor_id())
            learn_into_library(editing)
            n = len(changes)
            return redirect(url_for("boq.view_boq", id=editing["id"], type="success",
                                    msg=(f"BOQ {editing['ref']} updated — {n} change"
                                         f"{'' if n == 1 else 's'} logged." if n
                                         else "Nothing changed.")))
        sections = raw_sections if isinstance(raw_sections, list) else []
        lines = raw_lines if isinstance(raw_lines, list) else []
        if 0 <= err_idx < len(lines) and isinstance(lines[err_idx], dict):
            lines[err_idx]["_open"] = True
        annotate_needs(lines, sections, with_errors=True)
        form_needs = [k for k in ("date", "project_name")
                      if not (form.get(k) or "").strip()]

    if request.method == "POST" and not FD.is_resume(request.form) and editing is None:
        form = request.form

        # Validation, in order — nothing is written to STORE until every one
        # of these passes, so a rejected POST leaves no half-built record.
        err_idx = -1
        raw_json = form.get("boq_json", "")
        raw_sections, raw_lines, error = _parse_payload(raw_json)

        if not error and not (form.get("date") or "").strip():
            error = "The BOQ needs a date."
        if not error and not (form.get("project_name") or "").strip():
            error = "The BOQ needs a project name."
        # ⚠ The account name may be BLANK from 6 October 2026 (the §0
        #   forty-fifth block, A3: only the project name and the date may stop
        #   a save on the header). A sheet often names no client, and the
        #   importer never invents one (R4) — so this refusal stopped an
        #   imported BOQ from saving as the client wrote it.

        if not error:
            sections, error = _clean_sections(raw_sections)
        if not error:
            # The byte length of what was POSTed, not of a re-serialisation of
            # it: whitespace and key order in the browser's own JSON are part of
            # what has to fit on the wire, and re-dumping it here would measure
            # a string nobody sent.
            lines, error, err_idx = _clean_lines(
                raw_lines, sections, len(raw_json.encode("utf-8")))

        # ── The revision link ──────────────────────────────────────────────
        #
        # Everything below this comment is what makes a revision a real thing
        # rather than a field nothing writes. Until it existed, `supersedes`
        # was always "" — so `ra.claimed_by_line()` walked a chain of one, every
        # revision reset every line's claimed quantity to zero, and the
        # over-claim block guarded nothing on precisely the schedules that had
        # been revised. That failure was **silent**: no error, no warning, just
        # a guard quietly passing everything.
        prev_id  = (form.get("supersedes") or "").strip()
        rev_no   = int(_num(form.get("rev_no"), 0))
        blockers = []

        # THE assertion. A revision number above zero says "this replaces
        # something"; with nothing named, the record claims to be a revision and
        # behaves like an original. Refusing is what turns the silent failure
        # into a visible one.
        if not error and rev_no > 0 and not prev_id:
            error = (f"This is marked Revision {rev_no} but no BOQ was chosen "
                     f"for it to supersede. A revision must name the schedule "
                     f"it replaces — RA bills are measured across the whole "
                     f"chain, and a revision with no link restarts every "
                     f"line's claimed quantity at zero. Pick the previous BOQ, "
                     f"or set the revision number back to 0.")

        prev = None
        if not error and prev_id:
            prev = STORE["boqs"].get(prev_id)
            if prev is None:
                error = "The BOQ this revision supersedes no longer exists."
            elif prev_id in superseded_ids():
                error = (f"BOQ {P.esc(prev.get('ref'))} has already been "
                         f"revised. Revise the latest revision instead — two "
                         f"revisions of one schedule fork the chain, and the "
                         f"over-claim guard cannot answer which branch a claim "
                         f"belongs to.")
            elif boq_identity(prev) != (P.norm_name(form.get("project_name")),
                                        P.norm_name(form.get("account_name"))):
                error = (f"BOQ {P.esc(prev.get('ref'))} is for a different "
                         f"project or customer "
                         f"({P.esc(prev.get('project_name'))} — "
                         f"{P.esc(prev.get('account_name'))}). A revision "
                         f"replaces a schedule for the same project and the "
                         f"same party.")

        # A line already claimed against cannot be dropped by a revision. The
        # rule and its reasoning live in `revision_blockers()`; this is the
        # call site it was written for and never had.
        if not error and prev is not None:
            blockers = revision_blockers(prev.get("line_items") or [], lines,
                                         claims_against_chain(prev_id))
            if blockers:
                error = ("This revision removes lines that have already been "
                         "claimed against.")

        # The RATE BASIS (21 Nov 2026, §0 83rd block): the posted select; a
        # revision posted with none carries its predecessor's forward.
        basis = (rate_basis_value(form.get(RATE_BASIS_KEY))
                 or (rate_basis_of(prev) if prev is not None else DEFAULT_RATE_BASIS_KIND))
        if not error:
            error = rate_basis_problems(lines, basis)

        if not error:
            datestr = (form.get("date") or "").strip()
            bid     = str(uuid.uuid4())

            # ⚠ **A REVISION IS NUMBERED OFF ITS CHAIN ROOT from 29 October
            #   2026** (CLIENT_CHANGES.md §0 **fifty-ninth** block, B4):
            #   `<root ref>/1`, `/2`. It no longer spends a series number,
            #   which is what made a chain of three revisions look like three
            #   separate schedules in the client's book. An ORIGINAL is
            #   unchanged — `_next_ref()`, FY-scoped, max+1 with its floor.
            #   The fallback is deliberate: if the root carries no usable ref
            #   (a hand-written record), the series is better than nothing.
            ref = (_revision_ref(prev_id) if prev_id else "") or _next_ref(datestr)
            # ⚠ **The ROOT number is typeable on an original from 2 November
            #   2026** (CLIENT_CHANGES.md §0 block of that date, Part 4; §7 gap
            #   104 closed for the BOQ root). Forward only, through
            #   `docnum.validate()` over `root_ordinal_of()` — so a revision's
            #   `/N` never counts as a root. A revision is never retyped: its
            #   number IS its root's.
            _typed_n = _default_n = 0
            if not prev_id:
                import docnum as _DN
                _fy = P.fy_of(datestr)
                _default_n = SER.next_seq("BOQ", _fy)
                _typed_n, _num_err = _DN.validate(
                    _DN.BOQ, _fy, form.get("doc_no_seq"), _default_n, _may_set_number())
                if _num_err:
                    error = _num_err
                else:
                    ref = P.fy_ref(B.COMPANY_SHORT, _REF_SERIES, _fy, _typed_n,
                                   cap=_REF_CAP)

        if not error:

            boq = {
                "id":   bid,
                "ref":  ref,
                "fy":   P.fy_of(datestr),
                "date": datestr,
                "rev_no": int(_num(form.get("rev_no"), 0)),

                # The previous BOQ id this one supersedes, or "" for an
                # original. A revision is a NEW record rather than an edit,
                # because RA bills are measured against a specific revision and
                # an issued claim's basis must never move under it. `ra.py`
                # walks this field to sum a line's claims across the whole
                # chain — without that, a revision would reset every line's
                # claimed quantity to zero and defeat the over-claim block.
                # Written by the selector on this form, and validated above:
                # same project and party, not already superseded, and no
                # claimed line dropped. See PHASE4_RA_DESIGN.md §4.
                "supersedes": prev_id,

                # The project this BOQ belongs to, or "" if none has been
                # assigned.  A revision inherits its ancestor's project_id —
                # the field is not separately editable on a revision, because
                # changing it on one revision and not another would split a
                # chain across two P&Ls.  Nothing in this pass makes the
                # field mandatory: existing BOQs carry "" until backfilled.
                # ⚠ **CALL SITE 2 OF 2 (§0 fifty-eighth block, item 1).**
                #   The three answers — a revision takes its CHAIN ROOT's
                #   project and ignores the form, the sentinel makes or finds
                #   one by name, anything else is the id a person picked — all
                #   live in `project.project_id_for_boq()`. A revision still
                #   never gets its own, which is why it can never make a
                #   second project. The old expression, verbatim:
                #       (prev.get("project_id", "") if prev else
                #        (form.get("project_id") or "").strip())
                "project_id": _PJ.project_id_for_boq(form, prev),

                "project_name":  (form.get("project_name") or "").strip(),
                "site_location": (form.get("site_location") or "").strip(),

                "account_name":   (form.get("account_name") or "").strip(),
                "contact_person": (form.get("contact_person") or "").strip(),
                "to":             _to_block(form),
                "bill_gstin":     (form.get("bill_gstin") or "").strip(),
                "ship_same":      bool(form.get("ship_same")),
                "ship_acct_name": (form.get("ship_acct_name") or "").strip(),
                "ship_addr":      (form.get("ship_addr") or "").strip(),
                "ship_city":      (form.get("ship_city") or "").strip(),
                "ship_state":     (form.get("ship_state") or "").strip(),
                "ship_pin":       (form.get("ship_pin") or "").strip(),

                "rate_basis_label": (form.get("rate_basis_label") or "").strip() or DEFAULT_RATE_BASIS,
                "sections":   sections,
                "line_items": lines,

                # Stored per §4.3 for the register and the dashboard. The
                # document recomputes them from the lines every render, so a
                # stored figure can never contradict the sheet it sits on.
                "supply_subtotal":  0.0,
                "install_subtotal": 0.0,
                "subtotal":         0.0,

                "payment_terms":   (form.get("payment_terms") or "").strip(),
                "delivery_terms":  (form.get("delivery_terms") or "").strip(),
                "notes":           (form.get("notes") or "").strip(),
                "company_branch":  (form.get("company_branch") or "").strip(),
                "auth_signatory":  (form.get("auth_signatory") or "").strip(),

                # The written fact that on THIS record a blank is absent and a
                # 0 is a typed 0 (6 October 2026, A1–A5) — see BLANK_MODEL.
                # Every record saved before it lacks the key and is read as it
                # always was; nothing backfills it.
                BLANK_MODEL_KEY:   BLANK_MODEL,

                # Which track(s) the rates are for (21 Nov 2026) — see RATE_BASES.
                RATE_BASIS_KEY:    basis,
            }
            sup, ins, tot = boq_totals(boq)
            boq["supply_subtotal"]  = sup
            boq["install_subtotal"] = ins
            boq["subtotal"]         = tot
            # "Round off to nearest rupee" (31 Oct 2026) — the GRAND total
            # only. A POST from no form offering the tick (an import, a test)
            # reads unticked: a BOQ was never rounded before today.
            boq[RO.FIELD] = RO.form_choice(form, legacy=False)
            _t, boq["round_off"], _g = grand_of(boq)
            # The price summary tick and the terms SNAPSHOT (25 Nov 2026): a
            # form without the editor (an import, a script) copies /settings.
            import pricesummary as _PS
            _PS.apply_form(boq, form, creating=True,
                           may_save_library=_may_edit_settings())

            STORE["boqs"][bid] = boq
            if _typed_n:
                # The ledger and the trail of a hand-typed root (2 Nov 2026).
                _DN.note_used(_DN.BOQ, _fy, _typed_n)
                _DN.record_override(boq, P.fy_ref(B.COMPANY_SHORT, _REF_SERIES, _fy,
                                                  _default_n, cap=_REF_CAP),
                                    boq["ref"], _actor_id())
            # Every saved BOQ's items join the Specification library (31 Oct
            # 2026, §0 sixty-first block) — add-only, after the save, and never
            # able to block it.
            learned = learn_into_library(boq)
            n_new = len(learned.get("added") or [])     # sizes, new clauses' included
            note = (f" {n_new} new item{'' if n_new == 1 else 's'} added to the "
                    f"Spec library." if n_new else "")
            return redirect(url_for("boq.view_boq", id=bid,
                                    msg=f"BOQ {boq['ref']} created.{note}", type="success"))

        # Rejected: re-render with what the user actually typed, exactly as the
        # quotation form does. The editor boots from the posted JSON, so no
        # work is lost — including which rows were open.
        sections = raw_sections if isinstance(raw_sections, list) else []
        lines    = raw_lines if isinstance(raw_lines, list) else []

        # …and force the offending row open. Every line is collapsed by
        # default, so a complaint about line 47 that leaves line 47 shut is
        # worse than no validation at all.
        if 0 <= err_idx < len(lines) and isinstance(lines[err_idx], dict):
            lines[err_idx]["_open"] = True
            bad_section = lines[err_idx].get("section")
            for sec in sections:
                if isinstance(sec, dict) and sec.get("code") == bad_section:
                    sec["_open"] = True

        # …and MARK every box this save refused, on every line, plus whatever
        # an import still asks for — computed HERE from the posted values, so
        # the page comes back with the same rings the browser was showing
        # (the guided fix, 30 September 2026). Guidance only: the refusal
        # above is the authority and nothing here changes what is accepted.
        annotate_needs(lines, sections, with_errors=True)
        form_needs = [k for k in ("date", "project_name")
                      if not (form.get(k) or "").strip()]

    # Filled by ?demo=1 below. Bound here so `_v` closes over something real
    # whichever branch runs.
    prefill: dict = {}

    def _v(key: str, default: str = "") -> str:
        """
        A form field's value: the user's own input first, then the demo
        prefill, then the module default. Same precedence idea as
        `proforma._v()` — what the user typed always wins.
        """
        if request.method == "POST":
            return P.esc(request.form.get(key, ""))
        if key in prefill:
            return P.esc(prefill[key])
        return P.esc(default)

    def _sel(name, options, default):
        """A dropdown that survives a rejected POST and a demo prefill alike."""
        cur = None
        if request.method == "POST":
            cur = request.form.get(name)
        elif name in prefill and prefill[name]:
            cur = prefill[name]
        return _sel_keep(name, options, default, cur)

    alert_html = ""
    if error:
        alert_html = f'<div class="alert alert-error">&#10007; {error}</div>'


    # A fresh form opens with the shape of a real BOQ already in place — one
    # section and one line — because an empty editor gives no clue what a
    # section or an area even is here.
    boot = {"sections": sections, "lines": lines}
    if not sections and not lines:
        boot = {"sections": [{"code": "A", "title": "", "areas": []}], "lines": []}

    # ?demo=1 loads the whole seeded Sify schedule into the editor — 3 sections,
    # 97 lines, every rate and area quantity. Nobody can hand-build a BOQ of
    # that size to try the form out, and a form that cannot be exercised cannot
    # be reviewed. It fills the EDITOR, not the database: the user still has to
    # press Create, and can change anything first.
    prefill = {}
    if request.method == "GET" and request.args.get("demo"):
        boot, prefill = _demo_form_payload()

    # ?revise=<id> opens the form as the NEXT revision of an existing BOQ: its
    # lines (with their ids — see `_form_payload_from`), its project and party,
    # its terms, `rev_no` bumped, and the supersedes selector already pointing
    # at it. This is the path a revision is actually made through; the bare
    # selector below is what makes it possible to do by hand.
    revise_src = None
    if request.method == "GET" and request.args.get("revise"):
        revise_src = STORE["boqs"].get(request.args.get("revise"))
        if revise_src is not None:
            boot, prefill = _form_payload_from(revise_src)
            prefill["rev_no"]     = str(int(_num(revise_src.get("rev_no"), 0)) + 1)
            prefill["supersedes"] = revise_src["id"]

    if request.method == "GET" and request.args.get("project_id"):
        prefill["project_id"] = request.args.get("project_id")

    # The in-place edit (2 Nov 2026): the record itself, as the editor.
    if editing is not None and request.method == "GET":
        boot, prefill = _edit_prefill(editing)

    # Import from Excel (29 September 2026). Last, so it wins over anything a
    # query string asked for; the banner is already escaped by boqimport.py.
    import_banner = ""
    form_action = (f' action="{url_for("boq.edit_boq", id=editing["id"])}"'
                   if editing is not None else "")
    if imported is not None and request.method == "GET":
        boot = imported["boot"]
        prefill = dict(imported.get("prefill") or {})
        import_banner = imported.get("banner_html", "")
        form_action = f' action="{url_for("boq.create_boq")}"'
        annotate_needs(boot.get("lines") or [], boot.get("sections") or [],
                       with_errors=False)

    # The marks on the two header fields a refused save found empty — the
    # date and the project name, the only header boxes that still stop a save
    # (A3). ⚠ The "N fields need you" sticky bar that used to sit here is
    # GONE (6 October 2026, the §0 forty-fifth block): a blank is a valid
    # answer, so there is nothing to count. A refused save still names its
    # line in the alert, opens it, and rings the box that is wrong.
    def _fmark(key: str) -> str:
        """The mark on a header field this refused save found empty."""
        if key not in form_needs:
            return ""
        return f' data-needs-form="{key}" data-needs="{key}" class="needs"'

    def _fwrap(key: str) -> str:
        return " has-needs" if key in form_needs else ""

    # Where the page came from. Written INSIDE the page's one script block
    # (tests/test_hardening.py counts them), ahead of `_BOQ_JS`, which reads it
    # only if it is there — a harness that loads `_BOQ_JS` alone gets {}.
    # `imported` no longer takes the user anywhere on load (A3); it is kept
    # because an imported line's blank boxes say what goes in them in words.
    guide_js = ("var BOQ_GUIDE = " + _json_for_script(
        {"imported": imported is not None and request.method == "GET",
         "refused": bool(error)}) + ";")

    # ── The supersedes selector ────────────────────────────────────────────
    #
    # Candidates are narrowed to the same project and party whenever the form
    # already knows who that is — a rejected POST carries it, and ?revise= sets
    # it. A blank form does not know yet, so it lists everything eligible and
    # the POST is where the match is enforced. Restricting only the dropdown
    # would be decoration; the check in the handler is the restriction.
    if request.method == "POST":
        _proj, _acct = request.form.get("project_name"), request.form.get("account_name")
    elif prefill.get("project_name") or prefill.get("account_name"):
        _proj, _acct = prefill.get("project_name"), prefill.get("account_name")
    else:
        _proj = _acct = None

    _chosen = (request.form.get("supersedes") if request.method == "POST"
               else prefill.get("supersedes")) or ""

    _opts = ['<option value="">&#8212; None: this is an original schedule &#8212;</option>']
    for _cid, _cb in revision_candidates(_proj, _acct):
        _sel_attr = " selected" if _cid == _chosen else ""
        _opts.append(
            f'<option value="{P.esc(_cid)}"{_sel_attr}>'
            f'{P.esc(_cb.get("ref"))} &middot; rev {int(_num(_cb.get("rev_no"), 0))}'
            f' &middot; {P.esc(_cb.get("project_name"))}'
            f' &middot; {P.esc(_cb.get("account_name"))}</option>')
    supersedes_html = ('<select id="supersedes" name="supersedes">'
                       + "".join(_opts) + "</select>")
    if editing is not None:
        # An in-place edit never changes what a record supersedes.
        _sup = STORE["boqs"].get(str(editing.get("supersedes") or "")) or {}
        supersedes_html = (f'<input type="hidden" name="supersedes" '
                           f'value="{P.esc(editing.get("supersedes") or "")}"/>'
                           f'<div class="readonly-field">'
                           f'{P.esc(_sup.get("ref")) or "Original schedule"}</div>')
        _chosen = str(editing.get("supersedes") or "")

    # ── The ROOT number (2 Nov 2026, Part 4) — on an original only. A
    #    revision is numbered off its root (`<root>/N`) and never retyped, so
    #    the box is not drawn while the form is a revision. Its own styles
    #    ride inside the string, so a form without the box is unchanged.
    _root_number_html = ""
    if not _chosen:
        import docnum as _DN
        _today = (request.form.get("date") if request.method == "POST" else "") \
            or str(_date.today())
        _root_number_html = (
            f'{_DN.NUMBER_STYLES}<div class="form-group"><label for="doc_no_seq">BOQ No.</label>'
            + _DN.number_field(_DN.BOQ, (editing.get("ref") if editing is not None
                                         else _next_ref(_today)),
                               may_override=_may_set_number(),
                               typed=(request.form.get("doc_no_seq")
                                      if request.method == "POST" else ""))
            + '<small class="field-hint">A revision keeps its root\'s number '
              'and adds /1, /2.</small></div>')

    # ── The project selector ───────────────────────────────────────────────
    #
    # ⚠ **THIS CONTROL IS THE OTHER HALF OF A LINK THAT WAS ONLY EVER HALF
    #   BUILT** (ABOUT.md §7 gap 33, closed 9 September 2026). The route has
    #   read `?project_id=` into its prefill and the POST branch has read
    #   `form.get("project_id")` since the projects collection landed, but the
    #   rendered form carried no control of that name — so the two halves never
    #   met and **every BOQ raised through this screen stored `project_id: ""`**.
    #   The only linkage on the live database was written by
    #   `tools/backfill_projects.py`, which will never run on a client box.
    #
    # ⚠ **Read from `STORE["projects"]` directly, and that is the house
    #   pattern rather than a shortcut.** `attendance.py`, `charge.py`,
    #   `dashboard.py`, `measurement.py`, `proforma.py` and `purchase.py` all
    #   reach project data this way, and `tests/test_import_directions.py`
    #   names it in terms for two of them — *"a charge reads STORE['projects']
    #   directly"*. `boq.py` also carries a module-level `import project` from
    #   commit 119f9d8 that **nothing in this file has ever used**; introducing
    #   a second pattern by reaching through it would make this the one module
    #   that gets project data a different way. See the options block below.
    #
    # **Optional, deliberately.** A BOQ may legitimately precede its project —
    # a schedule is often priced before the job is opened — so this is not a
    # required field and an unattached BOQ stays a valid record. The detach and
    # attach controls on `/projects/view/<id>` are how one is corrected later,
    # because there is no `/boq/edit` route in this application.
    #
    # ⚠ **28 October 2026 (§0 fifty-eighth block, item 1): the control, its
    #   options and its DEFAULT are `project.py`'s, and this is CALL SITE 1 OF
    #   2 in this file.** The picker now leads with *New project from this
    #   BOQ* and defaults to it, because the field sitting on *None* is why
    #   every schedule on the client's box was filed nowhere. Both old options
    #   are still offered, in the same order, after it.
    #
    #   The paragraph above is now partly superseded and is kept as the record
    #   of why this control exists at all: project data is still read straight
    #   out of `STORE["projects"]` — by `project.py`, which is a LEAF and does
    #   that itself. The import is in the function body, which is
    #   `_untagged_line()`'s shape from the other side and keeps this file's
    #   touch to one import and two one-line calls, deliberately small because
    #   `boq.py` is also being edited on an unpushed line. The import is at
    #   the top of this function; see its docstring.
    _proj_cur = ((request.form.get("project_id") if request.method == "POST"
                  else prefill.get("project_id")) or "").strip()
    project_html = _PJ.boq_project_options(_proj_cur)

    # The RATE BASIS select (21 Nov 2026, §0 83rd block): what was posted, else
    # the prefill (an import's choice, a revision's predecessor, the edited
    # record), else `split`.
    _basis_cur = (rate_basis_value(request.form.get(RATE_BASIS_KEY))
                  if request.method == "POST" else
                  rate_basis_value(prefill.get(RATE_BASIS_KEY))) or DEFAULT_RATE_BASIS_KIND
    basis_html = (f'<select id="{RATE_BASIS_KEY}" name="{RATE_BASIS_KEY}">' + "".join(
        f'<option value="{k}"{" selected" if k == _basis_cur else ""}>'
        f'{P.esc(RATE_BASIS_LABELS[k])}</option>' for k in RATE_BASES) + "</select>")

    # A refused revision names every line it would have dropped and the bills
    # that claimed them. `revision_blocker_message()` writes each one in words
    # the person revising it can act on — the alert alone would say "some lines"
    # and leave them to find out which.
    blockers_html = ""
    if blockers:
        _items = "".join(f"<li>{P.esc(revision_blocker_message(v))}</li>"
                         for v in blockers)
        blockers_html = f"""
    <div class="alert alert-error" style="display:block;">
      <div style="font-weight:700;margin-bottom:.4rem;">
        &#10007; {len(blockers)} line{'s' if len(blockers) != 1 else ''} cannot be removed by this revision
      </div>
      <ul style="margin:.2rem 0 0 1.1rem;padding:0;font-weight:400;">{_items}</ul>
    </div>"""

    # Loading the demo has to be visibly a *demo*, and it has to say that
    # nothing is saved yet — otherwise the obvious reading of a form that just
    # filled itself with 97 lines is that a BOQ now exists.
    demo_banner = ""
    if request.method == "GET" and request.args.get("demo"):
        n_lines = len(boot.get("lines", []))
        n_secs  = len(boot.get("sections", []))
        demo_banner = (
            '<div class="demo-banner">'
            f'&#128203; Loaded the <b>Sify Bangalore</b> demo schedule &mdash; '
            f'{n_secs} sections, {n_lines} lines, with the rates and area '
            'quantities from the client&rsquo;s own workbook. '
            '<b>Nothing has been saved.</b> Edit anything you like, then press '
            'Create BOQ &mdash; or just leave the page.'
            '</div>')

    js = (_BOQ_JS
          .replace("<script>", "<script>\n" + guide_js, 1)
          .replace("BOQ_BOOT", _json_for_script(boot))
          .replace("BOQ_SPECS", _spec_catalog_json())
          .replace("BOQ_ADDR", _json_for_script(picker_payload()))
          .replace("BOQ_UNITS", _json_for_script(_UN.payload())))

    today = _date.today().isoformat()

    # The PRICE SUMMARY tick and the document's own terms (25 Nov 2026, §0
    # ninetieth block): what was posted; else the record being edited, or the
    # BOQ a revision is raised from; else a COPY of the /settings default.
    import pricesummary as PS
    _ps_src = editing if editing is not None else revise_src
    _ps_cats = []
    if request.method == "POST":
        _ps_on = PS.form_on(request.form, True)
        _ps_terms, _ps_cats = PS.form_section_args(request.form, PS.default_terms())
    elif _ps_src is not None:
        _ps_on = PS.is_on(_ps_src)
        _ps_terms = (PS.terms_of(_ps_src) if PS.has_terms(_ps_src)
                     else PS.default_terms())
    else:
        _ps_on, _ps_terms = True, PS.default_terms()
    _ps_section = PS.form_section_html(_ps_on, _ps_terms,
                                       may_save_library=_may_edit_settings(),
                                       save_cats=_ps_cats)

    template = f"""<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title("Edit " + str(editing.get("ref")) if editing is not None else "Create BOQ")}</title>{B.HEAD_ICON}
  {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{BOQ_STYLES}{BOQ_IMPORT_STYLES}
</head>
<body>
{_nav()}
<main>
  {alert_html}
  <div class="page-top">
    <h1>{"Edit" if editing is not None else "Create"} <span>{P.esc(editing.get("ref")) if editing is not None else "BOQ"}</span></h1>
    <div style="display:flex;gap:.7rem;">
      <a href="{url_for('boq.list_boqs')}" class="btn btn-ghost">&#8592; All BOQs</a>
      <a href="{url_for('boqimport.upload')}" class="btn btn-ghost">
        &#128229;&nbsp;Import from Excel
      </a>
      <a href="{url_for('boq.create_boq', demo=1)}" class="btn btn-ghost">
        &#128203;&nbsp;Use demo data
      </a>
    </div>
  </div>
  {blockers_html}
  {demo_banner}
  {import_banner}

  <form method="POST"{form_action} onsubmit="return saveJSON()">
    <input type="hidden" id="boq_json" name="boq_json"/>

    <div class="form-section">
      <div class="section-title">&#128203; BOQ Details</div>
      <div class="fg4">
        <div class="form-group{_fwrap('date')}">
          <label for="date">Date</label>
          <input type="date" id="date" name="date" value="{_v('date', today)}"{_fmark('date')} required/>
        </div>
{_root_number_html}
        <div class="form-group">
          <label for="rev_no">Revision No.</label>
          <input type="text" id="rev_no" name="rev_no" value="{_v('rev_no', '0')}" placeholder="0"/>
        </div>
        <div class="form-group span2">
          <label for="supersedes">Supersedes</label>
          {supersedes_html}
        </div>
        <div class="form-group span2{_fwrap('project_name')}">
          <label for="project_name">Project Name <span style="font-weight:500;text-transform:none;">(printed on the sheet)</span></label>
          <input type="text" id="project_name" name="project_name"
                 value="{_v('project_name')}" placeholder="Sify Bangalore"{_fmark('project_name')} required/>
        </div>
        <div class="form-group span2">
          <label for="site_location">Site Location</label>
          <input type="text" id="site_location" name="site_location"
                 value="{_v('site_location')}" placeholder="Bangalore, Karnataka"/>
        </div>
        <div class="form-group span2">
          <label for="project_id">File under project <span style="font-weight:500;text-transform:none;">(optional)</span></label>
          {project_html}
        </div>
        <div class="form-group span2">
          <label for="rate_basis_label">Rate Basis Label</label>
          <input type="text" id="rate_basis_label" name="rate_basis_label"
                 value="{_v('rate_basis_label', DEFAULT_RATE_BASIS)}" placeholder="Mohali Rates"/>
        </div>
        <div class="form-group span2">
          <label for="{RATE_BASIS_KEY}">Rate basis <span style="font-weight:500;text-transform:none;">(the rates are for)</span></label>
          {basis_html}
        </div>
      </div>
      <p style="margin-top:.7rem;font-size:.78rem;color:var(--muted);">
        <b>Rate basis</b> says what each line&#39;s rate covers. <b>SITC</b> is one
        combined Supply + Installation rate, kept on the Supply track and printed as a
        single &ldquo;Supply + Installation (SITC)&rdquo; column; RA bills it on the
        supply leg. Changing it never changes an amount, and a basis that would hide a
        rate is refused with the item numbers.
      </p>
      <p style="margin-top:.7rem;font-size:.78rem;color:var(--muted);">
        The rate basis is what the base-rate column is headed on the printed sheet.
        These schedules are commonly priced off a rate contract agreed on another
        project and then escalated.
      </p>
      <p style="margin-top:.5rem;font-size:.78rem;color:var(--muted);">
        <b>Supersedes</b> links this schedule to the one it replaces. A revision is a
        new record, never an edit, because RA bills are measured against a specific
        revision. The link is what lets the over-claim guard sum a line&#39;s claims
        across the whole chain &mdash; <b>a Revision No. above 0 must name one</b>,
        or every line&#39;s claimed quantity silently restarts at zero.
      </p>
      <p style="margin-top:.5rem;font-size:.78rem;color:var(--muted);">
        <b>Project Name</b> is the title printed on the sheet and shown in the
        register. <b>File under project</b> is different: it files this
        schedule&#39;s claims under a job on the dashboard and on the project page.
        It is <b>optional</b> &mdash; a schedule is often priced before the job is
        opened, and an unattached BOQ is a valid record whose claims simply roll up
        under <i>Unassigned</i>. There is no BOQ edit screen, so a BOQ filed against
        the wrong project is corrected from <b>the project page</b>, which can
        detach it and attach it elsewhere.
        <b>A revision inherits its predecessor&#39;s project</b> and this control is
        ignored on one &mdash; changing it on one revision and not another would
        split a chain across two projects.
      </p>
    </div>

    <div class="form-section">
      <div class="section-title">&#127970; Customer</div>
      <div class="addr-pick">
        <select id="bill_pick" onchange="applyAddr('bill', this)">{picker_options("— fill from address book —", selected=str(prefill.get("bill_pick") or "") if import_banner else "")}</select>
        <a href="{url_for('address.list_addresses')}" target="_blank" rel="noopener" class="addr-pick-link">
          &#128214; manage address book
        </a>
      </div>
      <div class="fg2">
        <div class="form-group">
          <label for="account_name">Account Name</label>
          <input type="text" id="account_name" name="account_name"
                 value="{_v('account_name')}" placeholder="Prudent Teqtis Pvt Ltd"/>
        </div>
        <div class="form-group">
          <label for="contact_person">Contact Person</label>
          <input type="text" id="contact_person" name="contact_person"
                 value="{_v('contact_person')}" placeholder="Mr. Name, Designation"/>
        </div>
        <div class="form-group span-all">
          <label for="bill_addr">Address</label>
          <textarea id="bill_addr" name="bill_addr"
                    placeholder="Plot/Door No., Street, Area">{_v('bill_addr')}</textarea>
        </div>
      </div>
      <div class="fg4" style="margin-top:.7rem;">
        <div class="form-group">
          <label for="bill_state">State</label>
          {_sel("bill_state", list(INDIAN_STATES), "Maharashtra")}
        </div>
        <div class="form-group">
          <label for="bill_city">City</label>
          <input type="text" id="bill_city" name="bill_city" value="{_v('bill_city')}" placeholder="Mumbai"/>
        </div>
        <div class="form-group">
          <label for="bill_pin">Pincode</label>
          <input type="text" id="bill_pin" name="bill_pin" value="{_v('bill_pin')}" placeholder="400001"/>
        </div>
        <div class="form-group">
          <label for="bill_gstin">GSTIN</label>
          <input type="text" id="bill_gstin" name="bill_gstin" value="{_v('bill_gstin')}"
                 placeholder="27AABCX1234A1ZX"
                 style="font-family:'SFMono-Regular',Consolas,monospace;letter-spacing:.04em;"/>
        </div>
      </div>
      <div class="check-row" style="margin-top:.8rem;">
        <input type="checkbox" name="ship_same" value="1" id="ship_same_chk"
               onchange="toggleShipSame(this.checked)"/>
        <label for="ship_same_chk">Site address same as billing</label>
      </div>
      <div id="ship-fields">
        <div class="addr-pick" style="margin-top:.7rem;">
          <select id="ship_pick" onchange="applyAddr('ship', this)">{picker_options("— fill site address from book —")}</select>
        </div>
        <div class="fg4">
          <div class="form-group span2">
            <label for="ship_acct_name">Site / Consignee</label>
            <input type="text" id="ship_acct_name" name="ship_acct_name" value="{_v('ship_acct_name')}"/>
          </div>
          <div class="form-group span2">
            <label for="ship_addr">Site Address</label>
            <input type="text" id="ship_addr" name="ship_addr" value="{_v('ship_addr')}"/>
          </div>
          <div class="form-group">
            <label for="ship_state">State</label>
            {_sel("ship_state", list(INDIAN_STATES), "Maharashtra")}
          </div>
          <div class="form-group">
            <label for="ship_city">City</label>
            <input type="text" id="ship_city" name="ship_city" value="{_v('ship_city')}"/>
          </div>
          <div class="form-group">
            <label for="ship_pin">Pincode</label>
            <input type="text" id="ship_pin" name="ship_pin" value="{_v('ship_pin')}"/>
          </div>
        </div>
      </div>
    </div>

    <div class="form-section">
      <div class="section-title">&#128209; Sections &amp; Areas</div>
      <p style="margin-bottom:1rem;font-size:.82rem;color:var(--muted);">
        A section is a system (A &mdash; sprinklers, B &mdash; hydrants, C &mdash; pumps).
        <b>Areas belong to the section, not to the BOQ</b> &mdash; one section may break its
        quantities down by floor while another does not break them down at all.
        Leave the area list blank for a section that carries only a total quantity.
      </p>
      <div class="sec-editor" id="sec-editor"></div>
      <button type="button" class="btn-row" style="margin-top:.8rem;" onclick="addSec()">
        + Add section
      </button>
    </div>

    <div class="form-section">
      <div class="section-title">&#128221; Line Items</div>
      <p style="margin-bottom:1rem;font-size:.82rem;color:var(--muted);">
        Tick <b>Specification header</b> for a row that carries the specification
        paragraph and no quantity; put its item number in <b>Under Item</b> on the
        rows beneath it. A base rate of <b>-</b> means the rate was agreed directly
        rather than escalated.
      </p>
      <div class="bulk-bar">
        <div class="form-group" style="flex:2 1 320px;">
          <label for="bulk-spec">Insert a spec as a whole family</label>
          <select id="bulk-spec"{IF.ATTR}></select>
        </div>
        <div class="form-group" style="flex:0 0 90px;">
          <label for="bulk-section">Into</label>
          <select id="bulk-section"></select>
        </div>
        <button type="button" class="btn-row" onclick="insertFamily()">
          + Insert header &amp; variants
        </button>
      </div>
      <p style="margin:.5rem 0 1.1rem;font-size:.78rem;color:var(--muted);">
        A sized spec inserts one <b>header row</b> carrying the clause plus one child
        row per size, numbered <b>24</b>, <b>24.a</b>, <b>24.b</b>&hellip; &mdash; the
        shape a BOQ is actually written in. An unsized spec inserts a single line.
      </p>

      <div class="jump-bar" id="jump-bar"></div>
      <div id="blank-note"></div>
      <div id="dup-warn"></div>
      <div id="zeroqty-hint"></div>
      <div id="line-editor"></div>
      <button type="button" class="btn-row" style="margin-top:.4rem;" onclick="addLine()">
        + Add line
      </button>
    </div>

    <div class="form-section">
      <div class="section-title">&#128196; Terms</div>
      <div class="fg2">
        <div class="form-group">
          <label for="payment_terms">Payment Terms</label>
          {_sel("payment_terms", _PAY_TERMS, _PAY_TERMS[0])}
        </div>
        <div class="form-group">
          <label for="delivery_terms">Terms of Delivery</label>
          {_sel("delivery_terms", _DEL_TERMS, "FOR Site")}
        </div>
        <div class="form-group span-all">
          <label for="notes">Notes</label>
          <textarea id="notes" name="notes"
                    placeholder="Anything that belongs on the schedule itself">{_v('notes')}</textarea>
        </div>
        <div class="form-group">
          <label for="company_branch">Company Branch</label>
          <input type="text" id="company_branch" name="company_branch" value="{_v('company_branch')}"/>
        </div>
        <div class="form-group">
          <label for="auth_signatory">Authorised Signatory</label>
          <input type="text" id="auth_signatory" name="auth_signatory" value="{_v('auth_signatory')}"
                 placeholder="{P.esc(B.COMPANY_SIGNATORY)}"/>
        </div>
        {RO.checkbox_html(RO.form_choice(request.form, legacy=False) if request.method == "POST" else (RO.is_on(editing, False) if editing is not None else True),
                          "The grand total only &mdash; no line, section or leg is rounded.")}
      </div>
    </div>
{_ps_section}

    <div style="display:flex;gap:.8rem;justify-content:flex-end;margin-bottom:2rem;">
      <a href="{url_for('boq.list_boqs')}" class="btn btn-ghost">Cancel</a>
      <button type="submit" class="btn">{"Save changes" if editing is not None else "Create BOQ"}</button>
    </div>
  </form>
  {FD.script('form[onsubmit="return saveJSON()"]', "bill of quantities", resumed=request.method == "POST" and FD.is_resume(request.form))}

  <footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE}</p></footer>
</main>
{IF.assets()}
{js}
</body></html>"""
    return _page(template)


def _hsn_entries(boq: dict) -> list:
    """
    Every fillable tax code on this schedule — **TWO per priced line**.

    ⚠ A BOQ line is the one record in this application that carries two codes,
      and they are different taxes on different things: `supply_hsn` is the
      HSN of the **goods** and `install_sac` is the SAC of the **service**.
      `ra.build_claim()` snapshots whichever one the leg needs, and a blank
      SAC on an installation claim costs the customer input tax credit exactly
      as a blank HSN does on a supply one. So both are offered, each as its
      own entry with its own key.

    A specification header carries neither by design (DOMAIN.md §2.2) and is
    skipped, the way every other reader here skips it.
    """
    out, sno = [], 0
    for n, li in enumerate(boq.get("line_items") or []):
        if li.get("is_header"):
            continue
        sno += 1
        label = _item_no(li.get("item_no"))
        desc = str(li.get("description") or "")
        out.append(HF.entry(f"li:{n}:s", sno, label, desc, li,
                            field="supply_hsn", code_label="HSN"))
        out.append(HF.entry(f"li:{n}:i", sno, label, desc, li,
                            field="install_sac", code_label="SAC"))
    return out


@boq_bp.route("/hsn/<id>", methods=["GET", "POST"])
def fill_hsn(id: str):
    """
    Fill a blank HSN or SAC on a saved BOQ (29 October 2026, §0 **fifty-ninth**
    block, A1).

    ⚠ **FILL BLANKS ONLY, and there is no draft branch here.** A BOQ has no
      draft state: it is approved by the customer the moment it is written, and
      every RA bill on the chain is measured against it. So `HF.editable()` is
      asked with `is_draft=False` and a code already on a line stays as it is.
      The full editor at `/boq/create?revise=<id>` is where a code is
      *changed* — that mints a new revision, which is the only thing that may
      move a schedule's own figures.

    ⚠ **This is the ONLY route in this module that writes to a saved BOQ's
      lines, and it writes nothing but a tax code.** No quantity, no rate, no
      base rate, no escalation, no discount, no description, no amount and no
      total is reachable from here, which is why it does not need to recompute
      a single figure: `supply_hsn` and `install_sac` are in no arithmetic
      anywhere (`amount_of()`, `net_rate()`, the stored trio). That is what
      makes it safe on a schedule that already has claims against it.

    ⚠ **It reaches no document already raised.** An RA bill, a tax invoice and
      a proforma each snapshot the code at raise (CLIENT_CHANGES.md §1.2) and
      have their own fill pages; what is filled here is what the **next**
      document off this schedule carries.

    ⚠ **A SUPERSEDED revision is refused** — the same predicate every other
      control on `/boq/view` branches on. Nobody is measuring against it, and
      the tip is where a code is wanted.

    `boq.create` — the permission that already means "write a BOQ's lines".
    **No permission was minted.**
    """
    boq = STORE["boqs"].get(id)
    if not boq:
        return redirect(url_for("boq.list_boqs",
                                msg="That BOQ no longer exists.", type="error"))
    if id in superseded_ids():
        return redirect(url_for("boq.view_boq", id=id, type="error",
                                msg="That schedule has been superseded. Fill "
                                    "the code on the current revision."))
    here = url_for("boq.fill_hsn", id=id)
    entries = _hsn_entries(boq)

    # The register's own banner idiom — `boq.py` has no `_alert()` helper.
    msg = (request.args.get("msg") or "").strip()
    msg_type = request.args.get("type", "success")
    alert_html = ""
    if msg:
        icon = "&#10003;" if msg_type == "success" else "&#10007;"
        alert_html = f'<div class="alert alert-{P.esc(msg_type)}">{icon} {P.esc(msg)}</div>'

    if request.method == "POST":
        import auth as _AUTH
        who = str((_AUTH.current_user() or {}).get("username") or "")
        msg, err = HF.apply_post(request.form, entries, False, boq, who,
                                 "schedule")
        return redirect(url_for("boq.fill_hsn", id=id, msg=msg or err,
                                type="error" if err else "success"))

    return _page(f"""<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title(str(boq.get('ref') or '') + " HSN")}</title>
  {B.HEAD_ICON}
  {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{BOQ_STYLES}{HF.NOTE_CSS}
</head>
<body>
{_nav()}
<main>
  <div class="page-top">
    <h1>HSN / SAC &middot; <span>{P.esc(boq.get('ref'))}</span></h1>
    <div style="display:flex;gap:.7rem;">
      <a href="{url_for('boq.view_boq', id=id)}" class="btn btn-ghost">&#8592; Back to the BOQ</a>
      <a href="{url_for('boq.create_boq', revise=id)}" class="btn btn-ghost">&#8635;&nbsp;Revise instead</a>
    </div>
  </div>

  {alert_html}

  <form method="POST" action="{here}">
  <div class="form-section">
    <div class="section-title">Fill a blank code</div>
    <p class="form-hint"><span>Two codes per line: the <b>HSN</b> of the goods
      on the supply leg and the <b>SAC</b> of the service on the installation
      leg. Only a <b>blank</b> one can be filled here &mdash; a code already on
      a line is changed by <b>revising</b> the schedule, which is the only
      thing that may move what an RA bill is measured against. What you fill
      reaches the <b>next</b> document raised from this BOQ and no document
      already raised; each of those has its own page. Nothing else on the
      schedule &mdash; no quantity, no rate, no amount &mdash; is reachable
      from here.</span></p>
    {HF.rows_html(entries, here, is_draft=False)}
    <div class="set-actions" style="display:flex;gap:.75rem;margin-top:1.2rem;">
      <button type="submit" class="btn">Save codes</button>
      <a href="{url_for('boq.view_boq', id=id)}" class="btn btn-ghost">Cancel</a>
    </div>
  </div>
  </form>
  {HF.trail_html(boq)}

  <footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE}</p></footer>
</main></body></html>""")


@boq_bp.route("/delete/<id>", methods=["GET", "POST"])
def delete_boq(id: str):
    """
    Delete a BOQ and everything raised from it.

    **This is the largest blast radius in the app.** A BOQ is the root of the
    whole execution chain: RA bills hang off it, receipts hang off those,
    delivery challans, measurement sheets, draft POs and real POs all carry its
    id. `cascade.impact_of("boqs", id)` walks the lot and the confirmation page
    below prints the count before anything is destroyed — this route never
    deletes something the page did not name.

    ⚠ **A revision chain is NOT cascaded into.** `supersedes` links two BOQs
    that are the same job at two points in time, not a parent and a child that
    exists because of it, so deleting revision 2 leaves revision 1 standing
    (and vice versa). What it does do is refuse to strand a chain: deleting a
    record that has been superseded is refused, because the newer revision's
    `supersedes` would dangle and `ra.revision_chain()` walks that link.

    ⚠ **A Tax Invoice anywhere downstream refuses the whole operation**, not
    part of it — `cascade.py`'s hard stop. A BOQ cannot normally reach one
    (the invoice chain hangs off quotations, not BOQs), but the check is made
    the same way for every route rather than reasoned about per type.

    GET renders the confirmation and destroys nothing; POST destroys. Per
    ABOUT.md §7.9f this route ships its own GET-does-not-mutate test — the
    `url_map` sweep proves only that the rule accepts POST.
    """
    ensure_demo_boq()
    boq = STORE["boqs"].get(id)
    if not boq:
        return redirect(url_for("boq.list_boqs",
                                msg="That BOQ no longer exists.", type="error"))

    # A superseded record is refused: the newer revision's `supersedes` points
    # here, and `ra.revision_chain()` walks that link to total what has been
    # claimed across the chain. Deleting the ancestor would silently shorten
    # every claim history built on it.
    newer = next((b for b in STORE["boqs"].values()
                  if str(b.get("supersedes") or "") == id), None)
    if newer is not None:
        return redirect(url_for(
            "boq.view_boq", id=id, type="error",
            msg=(f"Revised by {newer.get('ref')} — delete that revision first. "
                 f"Deleting this one would strand its claim history.")))

    report = cascade.impact_of("boqs", id)

    if request.method == "POST":
        if report["blocked"] is not None:
            return redirect(url_for(
                "boq.view_boq", id=id, type="error",
                msg=("A tax invoice has been raised downstream — cancel it "
                     "instead. A GST number cannot leave a gap.")))
        ref = str(boq.get("ref") or "")
        destroyed = cascade.delete_cascade("boqs", id)
        extra = (f" {len(destroyed)} dependent record"
                 f"{'' if len(destroyed) == 1 else 's'} went with it."
                 if destroyed else "")
        return redirect(url_for("boq.list_boqs",
                                msg=f"BOQ {ref} deleted.{extra}", type="success"))

    sup, ins, total = boq_totals(boq)
    n_lines = sum(1 for li in boq.get("line_items", []) if not li.get("is_header"))
    blocked = report["blocked"] is not None

    confirm_form = "" if blocked else f"""
  <form method="POST" action="{url_for('boq.delete_boq', id=id)}"
        style="display:flex;gap:.7rem;">
    <button type="submit" class="btn">Delete {P.esc(boq.get('ref'))}</button>
    <a href="{url_for('boq.view_boq', id=id)}" class="btn btn-ghost">Keep it</a>
  </form>"""

    back_only = f"""
  <div style="display:flex;gap:.7rem;">
    <a href="{url_for('boq.view_boq', id=id)}" class="btn btn-ghost">&#8592; Back to the BOQ</a>
  </div>""" if blocked else ""

    return _page(f"""<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title("Delete " + str(boq.get('ref') or '') + " BOQ")}</title>
  {B.HEAD_ICON}
  {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{BOQ_STYLES}{cascade.CASCADE_STYLES}
</head>
<body>
{_nav()}
<main>
  <div class="page-top">
    <h1>Delete <span style="color:var(--brand);">{P.esc(boq.get('ref'))}</span></h1>
  </div>

  <div class="cas-box">
    <h2>&#9888; This cannot be undone</h2>
    <div class="cas-line">
      You are about to delete <b>{P.esc(boq.get('ref'))}</b> &mdash;
      {P.esc(boq.get('project_name'))} at {P.esc(boq.get('site_location'))}.<br/>
      It carries <b>{n_lines} priced line{"" if n_lines == 1 else "s"}</b>
      totalling <b>&#8377;&nbsp;{total:,.0f}</b>
      (supply &#8377;&nbsp;{sup:,.0f}, installation &#8377;&nbsp;{ins:,.0f}).
    </div>
  </div>
{cascade.impact_html(report)}
{confirm_form}{back_only}

  <footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE}</p></footer>
</main>
</body></html>""")
