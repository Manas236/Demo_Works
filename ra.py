"""
ra.py — Running Account Bills
=============================
The second link in the BOQ chain, and the module the client is actually paying
for:

    BOQ ──► RA bill 1 ──► RA bill 2 ──► …

A **BOQ** is the priced schedule of a project — what was approved. An **RA bill**
is a claim against it: for each line, how much of the approved quantity has been
executed this period, at what rate, and what remains unbilled. The client's own
annexure is nine of them against one 97-line schedule.

⚠ **AN RA BILL IS HEADED TAX INVOICE AND CARRIES A PER-LINE TAX BLOCK (DOMAIN.md §4).**

It carries party GSTINs, state codes, a tax invoice reference, main contractor's
PO/WO reference, per-line HSN/SAC codes, CGST/SGST (or IGST) tax amounts, a Rounding Off
adjustment, and stored monetary totals.

It must **not import `quotation._tax_lines()`** (which is document-level arithmetic)
nor `invoice.py`. `ra.py` computes its own per-line tax block. `tests/test_ra_record.py`
asserts this isolation at AST level.

What this module is built around
--------------------------------
**The over-claim block.** A cumulative claim across every RA bill must never
exceed the approved BOQ quantity for that line. Their live spreadsheet has three
lines already billed into negative balance, and catching that is what this
system was sold to do. The block is hard: there is no override anywhere in the
UI, and `OVERCLAIM_TOLERANCE` is the only dial, defaulting to zero.

**The revision chain.** Because the block is hard, the only way through it when
the approved schedule genuinely changes is a BOQ *revision* -- a new BOQ record
carrying `supersedes`. Claims therefore have to be summed across the whole
chain, or a revision would silently reset every line's claimed quantity to zero
and the block would guard nothing. `claimed_by_line()` is that sum and is the
single place anything asks the question.

Import direction
----------------
    ra.py ──► boq.py        _line_id, _item_no, _num, _opt_num — the schedule's
                            own guards, and the key a claim is matched on
    ra.py ──► dashboard.py  BASE_STYLES / _nav
    ra.py ──► pipeline.py   esc / parse_money / fy_of / fy_ref
    ra.py ──► dcbill.py     billed_by / billing_index / SOURCE_KEY — the one
                            "is this challan billed?" predicate (4 Oct 2026)
    ra.py ──► store, branding

`boq.py` must **never** import this module — its view page links out with
`url_for` and reads `STORE["ra_bills"]` directly, the same one-way trick used
four times already. It must not import `proforma.py`, `invoice.py`,
`purchase.py` or `product.py` either.
"""

import json
import uuid
from datetime import date as _date

from flask import Blueprint, redirect, request, url_for

import approval
import boq as BQ
import branding as B
import hsnfill as HF   # the ONE HSN rule — the leaf (29 Oct 2026)
# CC-2 **C1/C2**. The one-way arrow CC-2 states in its own words — *"approved
# measurements become the source of installation quantity on RA-Installation"*.
# `measurement.py` must never import this module back; it is refused at AST
# level in `tests/test_import_directions.py`.
import measurement as MS
import pipeline as P
import formdraft as FD  # an unsaved form survives Back — Resume / Discard (31 Oct 2026)
import docnum as DN    # the typed RA number, forward only per BOQ chain (31 Oct 2026)
import tinum as TN     # the tax invoice number as Tally gave it — the leaf (17 Nov 2026)
import boqexcess as BX  # billing above the BOQ quantity, with a reason — the leaf (17 Nov 2026)
import dcqty as DQ   # Qty (Mtr) / Qty (Nos): the billing quantity is the line's own unit (17 Nov 2026)
import series as SER   # the document-number FLOOR and the one scan per series (25 Sep 2026)
# "Is this challan billed, and by which bill?" — ONE predicate, in a leaf both
# this module and `challan.py` import, because neither may import the other
# (CLIENT_CHANGES.md §0, fortieth block, ruling C). See `dcbill.py`.
import dcbill as DCB
from chrome import BASE_STYLES, TABLE_FIT_STYLES, _nav
from store import STORE

# The form's widgets and page furniture, exactly as boq.py takes them, so the
# two forms are the same form. `_tax_lines` is deliberately NOT among them and
# never will be — but **not** because "an RA bill is a claim document, not a tax
# invoice". That premise is dead: the client's real as-submitted RA2 is headed
# TAX INVOICE, this module carries its own per-line tax block, and `/ra/print`
# renders the document as one (DOMAIN.md §4).
#
# The prohibition survives that inversion untouched, on its own three reasons
# (DOMAIN.md §4.9): `_tax_lines` is document-total arithmetic with no per-line
# concept, it decides no tax head, and it lives in a file that may not be
# edited. `tests/test_ra_record.py` asserts the absence at AST level.
from quotation import QUOTATION_STYLES, VIEW_DOC_STYLES, _inr, _amount_in_words

# The printed A4 sheet, shared with every other document this office issues —
# letterhead, party block, items-table shell, totals rows, bank block,
# signature. `docsheet.py` is a LEAF: it imports nothing that prints, so this
# arrow does NOT reopen the `invoice.py` prohibition above. Neither module
# imports the other; both import the leaf (ABOUT.md §2d).
import docsheet as DS
from docsheet import _meta

ra_bp = Blueprint("ra", __name__, url_prefix="/ra")

# =============================================================================
# BUSINESS RULES — module-level constants, never buried in a branch
# =============================================================================

# The two billing legs. One integer RA sequence per project covers both: the
# client's own run is supply on 1,2,3,5,7,9 and installation on 4,6,8, which is
# ONE series whose bills happen to alternate, not two interleaved series.
LEGS = ("supply", "installation")

# How much a CUMULATIVE claim may exceed the approved BOQ quantity, as a
# fraction of it. 0.0 is a pure hard block and is the default.
#
# Three things about this constant are the whole point:
#
#   1. At 0.0 the behaviour is EXACTLY a hard block. No epsilon, no "close
#      enough", no special case. Tested at 0.0 and at 0.01.
#   2. It applies to the CUMULATIVE claim, never per bill. A 1% per-bill
#      allowance compounds to 9% across the client's nine RA runs and becomes
#      the over-claim it exists to prevent. Cumulative is the only place it can
#      live without defeating itself.
#   3. There is NO UI for it. Not a field, not a query parameter, not a per-line
#      tick box. Changing it is a deliberate edit here, the `REQUIRE_PO_FOR_WON`
#      precedent (ABOUT.md §9).
#
# Why it exists at zero: two of the three over-claims in the client's live sheet
# are 0.06 on a quantity of 12 — 0.5%, site-measurement rounding on a pipe run —
# and the third is 11.54 on 35, which is a real over-claim. Whether the first
# two should pass is a commercial decision, so it gets a named dial rather than
# a number buried in a comparison.
OVERCLAIM_TOLERANCE = 0.0

# IEEE-754 hygiene, and deliberately NOT a commercial tolerance. Summing
# 1.1 + 2.2 + 8.7 gives 12.000000000000002, and reporting that as an over-claim
# of two femtometres against an approved 12 would be a bug. Six orders of
# magnitude below the two decimal places real quantities carry, so it cannot
# absorb anything a human would call an over-claim.
#
# ⚠ **The figure lives in `pipeline.py` from 9 September 2026, not here.** It was
#   a literal in this module, another in `measurement.py` and a third inline in
#   `challan.py:283`, agreeing by coincidence while a comment claimed they were
#   one figure. The name is kept — `_QTY_EPSILON` is what the comparison at
#   line 1216 and `tests/test_qty_float_precision.py` both read — so this is now
#   an alias and no longer an independent value.
_QTY_EPSILON = P.QTY_EPSILON

# Rates are money at two decimal places; half a paisa apart is the same rate.
_RATE_EPSILON = 0.005

# How money arrived. Defined HERE rather than in receipt.py because
# `view_ra()` renders the mode on the bill's own receipts panel, and receipt.py
# imports ra.py — putting the list there would need the import reversed.
#
# `adjustment` is the one that is not a payment: a credit note, a debit note
# settled against the bill, or a contra entry. It is on the list because the
# client's main contractor settles retention and material recoveries that way
# and the money genuinely stops being outstanding — recording it as `cash`
# would put a bank movement in the ledger that never happened.
RECEIPT_MODES = ("neft", "rtgs", "cheque", "upi", "cash", "adjustment")

RECEIPT_MODE_LABELS = {
    "neft": "NEFT", "rtgs": "RTGS", "cheque": "Cheque",
    "upi": "UPI", "cash": "Cash", "adjustment": "Adjustment",
}

# The one payment mode that is not a payment. Five of the six modes above are a
# bank or a cash movement; `adjustment` is a settlement against the bill with no
# money in transit, which is why it is the only one anything has to branch on.
ADJUSTMENT_MODE = "adjustment"


def is_adjustment(receipt: dict) -> bool:
    """
    Is this receipt a settlement rather than a payment? — 28 August 2026.

    **One function rather than six `== "adjustment"` comparisons**, for the
    reason `_receipts_refusal()` exists: `client.py` keeps adjustments out of
    **Received** and `ra.py` keeps them inside **Outstanding**, so the two are
    reading the same fact from opposite sides and must not be able to disagree
    about what the fact is.

    Written to be safe on a record entered by hand or restored from a dump: the
    mode is lower-cased and stripped before the comparison, because
    `receipt._validate()` normalises on the way in but nothing normalises a row
    that arrives any other way.
    """
    return str((receipt or {}).get("mode") or "").strip().lower() == ADJUSTMENT_MODE

# =============================================================================
# THE LIFECYCLE — three states, and the lock that used to be certification's job
# =============================================================================
#
# Certification was doing two unrelated jobs at once: it was the main
# contractor's RULING on a claim, and it was the only thing stopping a bill that
# had already gone out from being silently edited or deleted. The client asked
# for the ruling to be removed (CLIENT_CHANGES.md item 3). The lock is not
# theirs to remove and it is not the same thing, so it is rebuilt here as an
# explicit lifecycle rather than inherited from a field that no longer exists.
#
#   draft      ours, not yet sent. Editable, deletable (subject to the receipts
#              guard), and it PRINTS WITH A DRAFT MARKER so a working copy can
#              never be mistaken for an issued document.
#   issued     it has gone to the main contractor. `edit_ra` and `delete_ra`
#              both refuse; the document prints clean; money may be receipted
#              against it. This is the state the lock exists for.
#   cancelled  withdrawn. Locked, carries its reason and date, excluded from
#              every total and from outstanding, and CANNOT BE UN-CANCELLED —
#              an un-cancel would make the withdrawal deniable.
#
# **`ra_no` is never reused.** A cancelled RA3 stays RA3 and the next bill is
# RA4, for the reason a GST serial is never reissued: the number has been quoted
# in somebody else's ledger, and a second document bearing it is indistinguish-
# able from the first. `next_ra_no()` is max+1 over EVERY bill in the chain
# including the cancelled ones, which is what makes that true by construction.
STATUSES = ("draft", "issued", "cancelled")

# The most claim lines one RA bill may post.
#
# DERIVED from boq.MAX_LINES rather than chosen, and that relationship is the
# point: the RA form renders every line of the approved BOQ, so a BOQ that is
# legal at 600 lines must produce an RA post that is legal at 600 lines. A
# smaller number here would make a valid BOQ unbillable through its own form.
MAX_RA_LINES = BQ.MAX_LINES

# The most bytes of `ra_json` one RA bill may post, measured on the DECODED
# string as `request.form` hands it back.
#
# **Measured, not copied from boq.py.** An RA line carries no specification
# text — just an opaque id, a quantity and a rate — so the byte budget is a
# different problem from the BOQ's. Against the seeded 97-line Sify schedule
# (87 priced lines), every line filled:
#
#     JSON decoded        6,896 B   ->   79.3 B/line
#     URL-encoded on wire 11,084 B  ->  127.4 B/line   (1.61x expansion)
#
# A BOQ line measures 701 B/line, so an RA line is ~8.8x smaller. The 1.61x
# expansion is *worse* than the BOQ's observed 1.36-1.51x, because an RA line
# is almost entirely punctuation and short numerals with no prose to dilute the
# percent-escaping — which is exactly why the constant is measured rather than
# scaled from boq's.
#
# At the line cap: 600 x 79.3 = 46 KB decoded, 75 KB on the wire.
#
# 150,000 is therefore ~3.2x the worst honest payload at today's line cap, while
# 150,000 x 1.61 = 241,500 bytes on the wire leaves ~258 KB of Flask's 500,000
# MAX_FORM_MEMORY_SIZE for the twenty other form fields. The check always fires
# before Werkzeug does.
#
# (This used to carry a second figure for the certified quantity and rate that a
# later step was going to add to each posted line. Certification is gone and
# nothing posts a second pair, so the headroom is the plain 3.2x.)
#
# ⚠ Not a security boundary, exactly as boq.MAX_JSON_BYTES is not. It is a
#   usability boundary: it keeps an honest RA bill from ever hitting the wall
#   where the 413 handler takes the editor away.
MAX_RA_JSON_BYTES = 150_000

_REF_SERIES = "RA"

# No 16-character cap.
#
# ⚠ **THE CONCLUSION IS UNCHANGED AND ITS REASON IS NOT.** This comment used
#   to read *"That is Rule 46(b)'s limit on a TAX INVOICE number, and this
#   document is not one"* — and the second half of that sentence is a **dead
#   premise**. The `[AMENDED 8 Aug 2026]` note in `PHASE4_RA_DESIGN.md` §5,
#   carried into §7, rules that an RA bill **IS** a tax invoice. CC-2's **BQ2**
#   recorded the contradiction and required whoever answered it to correct this
#   line. The first block of 2 September 2026 in `CLIENT_CHANGES.md` §0 is that
#   answer, and this is that correction.
#
# ⚠ **THE RULING SPLITS THE QUESTION rather than picking a side**, which is
#   why `ref` keeps its 64 characters while the premise under it changes:
#
#     * `ref` is **our document number** — the key a payment gets filed
#       against, and the thing quoted in correspondence. It is not the
#       statutory serial, so Rule 46(b) does not reach it. `PHASE4_RA_DESIGN.md`
#       §5 was right about `ref`.
#     * `tax_invoice_ref` is **the statutory serial**, it is a different field
#       on this same record, and it **does** inherit Rule 46(b)'s 16 characters.
#       §2 was right about the tax invoice number. The two sections of that file
#       were never arguing about the same field.
#
#   `merged_ra._REF_CAP = 16` is where the 16 is enforced, on the one document
#   that mints a tax invoice serial today. **Do not "reconcile" the two numbers
#   — they govern different fields**, and lowering this one would shorten every
#   RA reference in the database for no statutory reason at all.
#
# The series still has to be unique and non-repeating, because it is the key a
# payment gets filed against.
_REF_CAP = 64


# ⚠ **THE STATUTORY SERIAL, AND IT IS A DIFFERENT SERIES FROM `ref`**
#   (3 September 2026, under the first `CLIENT_CHANGES.md` §0 block of that
#   date — the one the 2 September block asked for in advance).
#
#   The comment above settles that `tax_invoice_ref` is the field Rule 46(b)
#   governs. Until this pass **nothing minted one for a single-leg bill**: the
#   field was typed by hand, and `print_ra()` fell back
#   `tax_invoice_ref` → `ref` → a string built from `ra_no` when it was left
#   blank — so on a bill with the field empty the printed Tax Invoice No. **was**
#   derived from `ra_no`, which is the one thing [DOMAIN.md §4.2](DOMAIN.md)
#   forbids. C3 closed that for the merged document only and said so in terms.
#
# ⚠ **`RI`, and it must never become `TI` or `MI`.** Three counters mint tax
#   invoice numbers in this application and each needs a series of its own:
#   `invoice.py` mints `SF/TI/…` for the sell-side tax invoice and
#   `merged_ra.py` mints `SF/MI/…` for the merged document. Two counters under
#   one series would put **the same statutory serial on two different
#   documents**, which is the precise failure Rule 46(b) exists to prevent and
#   is strictly worse than the ambiguity being resolved. Multiple invoice series
#   are permitted provided each is consecutive and unique within the year, which
#   a separate counter under a distinct series gives by construction.
#
# ⚠ **The import prohibitions are NOT relaxed to share a counter.** `ra.py` may
#   not import `invoice.py` (the load-bearing one) and does not import
#   `merged_ra.py` (which imports this module). Each counter reads its own
#   collection; none reads another's.
#
#   16 characters, because this one IS the statutory serial —
#   `SF/RI/26-27/0001` is exactly 16, the same budget `merged_ra._REF_CAP`
#   works to. **Do not "reconcile" this with `_REF_CAP` above: they govern
#   different fields.**
_TAXREF_SERIES = "RI"
_TAXREF_CAP = 16


# =============================================================================
# THE RECORD
# =============================================================================
#
# STORE["ra_bills"][uuid] = {
#   "id": uuid,
#   "ref": "SF/RA/26-27/0004",   # OUR document number. Not a statutory serial.
#   "fy": "26-27",
#   "date": "2026-08-05",
#
#   # Which revision this was measured against. An issued bill's basis must
#   # never move, so the id is to a SPECIFIC revision and the ref/rev are
#   # stored rather than looked up — the bill still prints correctly as a
#   # historical document if the BOQ is removed.
#   "boq_id": uuid, "boq_ref": "SF/BOQ/26-27/0001", "boq_rev_no": 0,
#
#   "ra_no": 5,                  # the client's sequence within the project
#   "leg": "supply" | "installation",
#
#   # Copied from the BOQ at issue, for the same reason.
#   "project_name": str, "site_location": str,
#   "account_name": str, "contact_person": str, "to": str, "bill_gstin": str,
#
#   "claims": [ ...see below... ],
#   "claim_subtotal": float,
#   "deductions": [ {code, label, basis, pct, amount} ],
#   "deduction_total": float,
#   "net_payable": float,        # claim_subtotal - deduction_total, ALWAYS
#
#   # THE LIFECYCLE — see STATUSES above for what each state permits.
#   "status": "draft" | "issued" | "cancelled",
#   "issued_on": "2026-08-12",   # "" until it is issued
#   "cancelled_on": "",          # "" unless cancelled
#   "cancel_reason": "",         # why, in the operator's own words
#
#   "notes": str, "company_branch": str, "auth_signatory": str,
# }
#
# A claim row:
#
#   {"line_id": "a3f19c0b7e42",  # THE MATCH KEY — opaque, from the BOQ line
#    "item_no": "24.b",          # the DISPLAY label; not unique, never matched on
#    "section": "B",
#    "description": str, "unit": "Mtrs",
#    "approved_qty": 700.0,      # frozen: the BOQ quantity when this was issued
#    "approved_rate": 2024.0,    # frozen
#    "prev_qty": 120.0,          # cumulative claimed BEFORE this bill, frozen
#    "qty": 80.0,                # claimed in THIS bill
#    "rate": 2024.0,             # as entered — may differ from approved_rate
#    "amount": 161920.0,         # qty * rate, always computed
#    "balance_qty": 500.0,       # approved - prev - this, frozen
#    "rate_varies": False}       # rate != approved_rate at issue
#
# Five properties this shape exists to guarantee:
#
# 1. **The figures are frozen.** `approved_qty`, `approved_rate`, `prev_qty` and
#    `balance_qty` are stored, not recomputed at render. RA3 stated a balance
#    that was true on its date, and issuing RA5 must not rewrite a document the
#    client already holds — exactly `proforma.prior_invoiced`'s rule.
#    The GUARD at entry uses the live figures; the DOCUMENT uses the frozen ones.
# 2. **`rate` is stored as entered and may disagree with `approved_rate`.** It
#    does on 10 cells of the client's own annexure. Rates legitimately move on
#    approved variations, so this warns and never blocks — but a rate silently
#    disagreeing with the approved BOQ is one of the two failure modes this
#    system was sold to catch, so `rate_varies` is a stored fact about the bill.
# 3. **`deductions` is bill-level and exists from day one, empty.** Retention,
#    mobilisation-advance recovery and cess all fit one shape. `amount` is
#    always stored — computed from `pct` when the basis is a percentage — so an
#    issued bill cannot change its own figures later.
# 4. **`net_payable == claim_subtotal - deduction_total`, always**, including on
#    every bill with an empty deductions list.
# 5. **`ra_no` is unique across the whole REVISION CHAIN**, not per record, and
#    is never reused — a cancelled RA3 keeps the number and RA4 is next. A
#    revision must not restart the client's sequence at RA1 either.
# 6. **`line_id` is what a claim is matched on, and `item_no` never is.** Item
#    numbers restart per section and the client's own schedule repeats one
#    inside a section, so matching on them collapsed ten lines together and
#    broke the guard in both directions at once. The id is opaque, minted by
#    `boq._new_line_id()`, and carried forward unchanged across revisions —
#    which is what lets a revision renumber freely without detaching history.


# =============================================================================
# LIFECYCLE PREDICATES — the one place a bill's state is read
# =============================================================================

def status_of(bill) -> str:
    """
    This bill's lifecycle state, normalised to one of `STATUSES`.

    **Anything unrecognised reads as `issued`, and that default is the safe
    one.** A record written before the field existed has no `status` key at all,
    and the two states this app used to write in its place — `submitted` and
    `certified` — both mean *it has gone to the main contractor*. Defaulting
    those to `draft` would silently reopen every historical bill to editing and
    deletion, which is the exact failure the lock exists to prevent; defaulting
    them to `issued` locks them, which is what they always were.

    `draft` survives the normalisation because it means the same thing it always
    did. `tools/strip_certification.py` is what rewrites the stored rows, so no
    bill relies on this default for long — but the default has to be right on
    its own, because a fixture or a hand-edited record never runs the migration.
    """
    s = str((bill or {}).get("status") or "").strip().lower()
    return s if s in STATUSES else "issued"


def is_draft(bill) -> bool:
    return status_of(bill) == "draft"


def is_issued(bill) -> bool:
    return status_of(bill) == "issued"


def is_cancelled(bill) -> bool:
    """
    Has this bill been withdrawn?

    The single predicate every total, every balance and the over-claim guard
    consult. A cancelled bill is not a bill that claims less — it is a bill that
    claims nothing, so it is excluded rather than zeroed.
    """
    return status_of(bill) == "cancelled"


# =============================================================================
# THE REVISION CHAIN
# =============================================================================

def revision_chain(boq_id: str) -> list:
    """
    Every BOQ id in this BOQ's revision chain, oldest first.

    A revision is a new BOQ record carrying `supersedes: <previous id>`, never
    an edit — an issued RA bill is measured against a specific revision and its
    basis must not move. So "the claims against this project" is not "the
    claims against this record", and every question this module asks has to be
    asked of the chain.

    Walks back to the root, then forward collecting descendants. Both walks
    carry a seen-set: a `supersedes` cycle is not reachable through any route
    that exists, but a hand-edited record must not be able to hang a page — the
    same judgement `product._render_tree()` makes about its BOM.

    A fork (two revisions claiming the same parent) should not happen and is
    not rejected here; the descendants are ordered by `rev_no` then id so the
    answer is at least deterministic.
    """
    boqs = STORE.get("boqs") or {}
    if boq_id not in boqs:
        return []

    seen = set()
    cur = boq_id
    while cur not in seen:
        seen.add(cur)
        prev = str((boqs.get(cur) or {}).get("supersedes") or "")
        if not prev or prev not in boqs or prev in seen:
            break
        cur = prev
    root = cur

    chain = [root]
    frontier = [root]
    collected = {root}
    while frontier:
        children = []
        for parent in frontier:
            for rid, b in boqs.items():
                if rid in collected:
                    continue
                if str(b.get("supersedes") or "") == parent:
                    collected.add(rid)
                    children.append(rid)
        children.sort(key=lambda r: (int((boqs[r] or {}).get("rev_no") or 0), r))
        chain.extend(children)
        frontier = children
    return chain


def latest_revision(boq_id: str) -> str:
    """The id of the newest revision in this BOQ's chain, or ""."""
    chain = revision_chain(boq_id)
    return chain[-1] if chain else ""


# =============================================================================
# APPROVED vs CLAIMED — the two halves of the block
# =============================================================================

def approved_by_line(boq_id: str) -> dict:
    """
    {(line_id, leg): approved_qty} from the LATEST revision in the chain.

    **Keyed on `line_id`, not `item_no`.** `item_no` is a display label and is
    not unique: it restarts per section, and the client's own section A carries
    item `17` twice on two different items priced eight times apart. Keying
    here collapsed 87 priced lines into 77 guard entries and made the block both
    too loose and too tight on the same schedule — Rs 1,99,122.50 of over-claim
    permitted and Rs 84,071.00 of legitimate claim refused. `boq._new_line_id()`
    is what fixed it; `tests/test_boq_line_ids.py` holds the arithmetic.

    The latest revision, not the one billed against: a revision exists precisely
    to change what is approved, and the block has to be measured against what is
    approved *now*. What each issued bill was measured against is frozen on its
    own claim rows.

    Both legs get the line's `total_qty`. A BOQ line carries one quantity and
    two rates (§3), and the client's annexure tracks a separate balance for
    each leg against that same quantity — 11 lines are claimed on both.
    Specification headers carry no quantity and are skipped.

    ⚠ **A BLANK quantity takes the rate-only line's rule** (6 October 2026,
      CLIENT_CHANGES.md §0, forty-fifth block, A6). A rate-only line ("RO" on
      the sheet) is approved at 0, so `overclaims()` refuses every claim on it
      on the supply leg — *"0 approved … over"* — until a revision gives it a
      quantity; on the installation leg the approved MEASUREMENT is the
      ceiling, whatever the BOQ says. An as-is BOQ stores a blank quantity as
      `None`, and the `or 0.0` below reads it exactly as the RO line's 0: the
      SAME rule, not a new one. `tests/test_boq_as_is.py` holds the two equal.
    """
    latest = latest_revision(boq_id)
    if not latest:
        return {}
    boq = (STORE.get("boqs") or {}).get(latest) or {}

    out = {}
    for li in boq.get("line_items") or []:
        if li.get("is_header"):
            continue
        lid = BQ._line_id(li.get("line_id"))
        if not lid:
            continue
        qty = float(li.get("total_qty") or 0.0)
        for leg in LEGS:
            out[(lid, leg)] = qty
    return out


def approved_rates(boq_id: str) -> dict:
    """
    {(line_id, leg): approved_rate} from the latest revision.

    ⚠ **The NET rate from 6 October 2026** (CLIENT_CHANGES.md §0, forty-fourth
      block, R3): the unit rate less the line's discount, through
      `boq.net_rate()` — what the line is billed at, so it is what a claim is
      prefilled with, frozen as `approved_rate` and compared by `rate_varies()`.
      A line with no discount nets to its stored rate exactly, so every bill
      on a schedule without one is the figure it always was. **A bill already
      saved does not move**: its claim rows are the snapshot (§3 *RA Bill*).

    ⚠ **`None` is a line with NO rate on that leg** (6 October 2026, the §0
      forty-fifth block, A6): its unit rate was left blank on an as-is BOQ.
      Such a line is not claimable — `no_rate_lines()` — until a revision gives
      it a rate, which this, reading the LATEST revision, then picks up. A 0
      is a rate (priced at nil) and stays claimable, as it always was.
    """
    latest = latest_revision(boq_id)
    if not latest:
        return {}
    boq = (STORE.get("boqs") or {}).get(latest) or {}

    out = {}
    for li in boq.get("line_items") or []:
        if li.get("is_header"):
            continue
        lid = BQ._line_id(li.get("line_id"))
        if not lid:
            continue
        out[(lid, "supply")] = BQ.net_rate(li, "supply")
        out[(lid, "installation")] = BQ.net_rate(li, "installation")
    return out


NO_RATE_MESSAGE = "No rate on the BOQ. Add it in a revision."


def no_rate_lines(boq_id: str, leg: str, rates: dict = None) -> set:
    """
    The `line_id`s with NO rate on `leg` on the latest revision — a unit rate
    left blank on an as-is BOQ (A6). They are not claimable: the claim grid
    greys them with `NO_RATE_MESSAGE`, `clean_claims()` refuses a POST naming
    one, and the challan / measurement prefill skips them and lists them.
    """
    if rates is None:
        rates = approved_rates(boq_id)
    return {lid for (lid, lg), r in rates.items() if lg == leg and r is None}


def approved_labels(boq_id: str) -> dict:
    """
    {line_id: item_no} from the latest revision — the DISPLAY label.

    The guard keys on `line_id`; every message a human reads still says
    "Item 24.d", because that is what is written on the measurement sheet in
    their hand. Nothing outside the code ever sees a line id.
    """
    latest = latest_revision(boq_id)
    if not latest:
        return {}
    boq = (STORE.get("boqs") or {}).get(latest) or {}
    out = {}
    for li in boq.get("line_items") or []:
        lid = BQ._line_id(li.get("line_id"))
        if lid:
            out[lid] = BQ._item_no(li.get("item_no"))
    return out


def _merge_is_live(m: dict) -> bool:
    """
    Is this merged document live? **The one place that question is answered.**

    ⚠ **An unrecognised status reads as LIVE**, matching `merged_ra.status_of()`.
    That is the safe direction here and not a default chosen for tidiness: a
    cancelled merged document exists precisely to **release both its legs**, so
    a record whose status cannot be read must not silently release them.

    Extracted 3 September 2026 because there are now **two** readers in this
    module — `_live_merge_holding()` and `claimed_by_line()` — and two copies of
    a rule are two copies to keep in step.
    `tests/test_merged_ra.py::test_the_two_sides_agree_on_what_a_live_merge_is`
    holds this against `merged_ra.py`'s own answer over every status value.
    """
    return str(m.get("status") or "").strip().lower() != "cancelled"


def claimed_by_line(boq_id: str, exclude_ra_id: str = None,
                    before_ra_no: int = None) -> dict:
    """
    {(line_id, leg): qty} summed over every RA bill in the revision chain.

    ⚠ **`before_ra_no` (27 Nov 2026, §0 ninety-third block) is the "EARLIER"
    reading, and only that.** Given, only bills with a LOWER `ra_no` are
    summed (and the merged-record safety walk below is skipped, its rows
    carry no number). That is what a bill's "already claimed on earlier RA
    bills" means once an RA number can be typed into a gap: RA2 raised after
    RA4 has RA1 before it, not RA3 and RA4. The over-claim GUARD never passes
    it: the BOQ cap is cumulative, so `overclaims()` still sums every other
    live bill whatever its number. Omitted, this function is exactly what it
    was.

    **This is the single place anything asks how much has been claimed**, and it
    is derived rather than stored on purpose. A maintained counter has to be
    updated on every create, revision and delete, and any path that misses one
    leaves the number silently wrong — and this number *is* the over-claim
    guard, so a stale one is worse than none because it is trusted.

    It costs a pass over the claim rows: ~620 of them at the client's present
    volume (9 bills × 69 claimed lines), which is microseconds. It stays cheap
    to roughly 50,000 rows, about 80× where they are.

    `exclude_ra_id` leaves one bill out, so an edit can ask "what would the
    cumulative be without my own current figures in it".

    **DRAFT AND ISSUED BILLS BOTH COUNT; CANCELLED ONES DO NOT.** Both halves of
    that are load-bearing and neither is obvious:

    - **A draft counts.** It is not yet a document, but its quantity is
      committed the moment it is saved, and two drafts each claiming the whole
      remaining balance of a line would otherwise both pass — the guard would
      see nothing until the second was issued, by which point the first has
      already been sent. Counting drafts is what makes the second one refuse.
    - **A cancelled bill does not.** Cancelling releases its quantity back onto
      every line it claimed, which is the entire point of having a cancel: a
      claim that has been withdrawn is not competing for the approved quantity,
      and leaving it in the sum would permanently sterilise the quantity of
      every mistake anybody ever withdrew.

    **Keyed on `line_id`.** A claim row carrying no id matches nothing and is
    skipped rather than falling back to `item_no` — a fallback would resurrect
    exactly the collapse this key exists to end, on the lines where item numbers
    are ambiguous, and would do it silently. `boq.backfill_line_ids()` counts
    such rows so they are visible instead.

    ⚠ **IT WALKS `merged_ras` AS WELL AS `ra_bills`, AND ON CORRECT DATA THAT
    SECOND WALK FINDS NOTHING** (3 September 2026). CC-2 warns that copying
    claim rows onto a merged record *"would make the over-claim guard count the
    same quantity twice"* — and until this pass **the guard could not see one**:
    a merged document lives in `STORE["merged_ras"]` and this function read only
    `STORE["ra_bills"]`.
    `tests/test_merged_ra.py::test_merging_does_not_move_the_overclaim_guard`
    said so in its own docstring, having been mutation-tested on 2 September
    2026 and found to pass while a **neighbouring shape test** caught the
    defect. A test that cannot fail for its own reason is not a guard.

    So the invariant is now enforced where it is stated rather than nearby.
    `merged_ra.py` never writes a `claims` key, so this loop is a no-op on every
    correct record and costs one dict lookup; the day one appears — a
    "simplifying" pass, a hand-edited row, a restore from a dump — the quantity
    is **counted** and the over-claim block refuses it, instead of the same
    quantity being claimable a second time in silence.

    ⚠ **A row found there is counted against BOTH legs the document spans**, and
    that is deliberate. A claim row carries no `leg` of its own — `build_claim()`
    uses the leg to pick a rate and does not store it — so there is nothing to
    attribute it by, and a merged document is exactly the record that covers
    both. Guessing one leg would let the other through. This is a hard block on
    somebody's money, so where the data is already malformed the guard errs
    toward **refusing**, and it errs loudly rather than picking a side.

    ⚠ **`ra.py` does not import `merged_ra.py`** — that module imports this one,
    so the arrow would be a cycle at boot. `STORE["merged_ras"]` is read
    directly, the one-way trick this file already runs for `STORE["receipts"]`
    and `_live_merge_holding()`.
    """
    ids = set(revision_chain(boq_id))
    if not ids:
        return {}

    out = {}
    for rid, bill in (STORE.get("ra_bills") or {}).items():
        if exclude_ra_id and rid == exclude_ra_id:
            continue
        if str(bill.get("boq_id") or "") not in ids:
            continue
        if is_cancelled(bill):
            continue                  # withdrawn — its quantity is released
        if before_ra_no is not None and int(bill.get("ra_no") or 0) >= int(before_ra_no or 0):
            continue                  # not EARLIER than the bill asking
        leg = bill.get("leg")
        for c in bill.get("claims") or []:
            lid = BQ._line_id(c.get("line_id"))
            if not lid:
                continue
            key = (lid, leg)
            out[key] = out.get(key, 0.0) + float(c.get("qty") or 0.0)

    if before_ra_no is not None:
        return out

    # CC-2's double-count warning, enforced rather than assumed. See above.
    for doc in (STORE.get("merged_ras") or {}).values():
        if str(doc.get("boq_id") or "") not in ids:
            continue
        if not _merge_is_live(doc):
            continue                  # cancelled — it released both its legs
        rows = doc.get("claims") or []
        if not rows:
            continue                  # the correct case, and the only one today
        legs = [lg for lg, key in (("supply", "supply_ra_id"),
                                   ("installation", "installation_ra_id"))
                if doc.get(key)]
        for c in rows:
            lid = BQ._line_id(c.get("line_id"))
            if not lid:
                continue
            qty = float(c.get("qty") or 0.0)
            for lg in legs:
                out[(lid, lg)] = out.get((lid, lg), 0.0) + qty
    return out


def claims_by_line_id(boq_id: str) -> dict:
    """
    {line_id: [ra_no, …]} — which bills have claimed against each line.

    Built for `boq.revision_blockers()`, which must refuse to delete a line that
    already carries a claim. It is passed *in* to that function rather than
    imported by it, because boq.py may never import this module (ABOUT.md §2b).

    ⚠ **A CANCELLED bill still counts here, unlike in `claimed_by_line()`**, and
      the difference is deliberate. That function answers *how much quantity is
      committed*, so a withdrawn claim must release it. This one answers *has
      this line ever appeared on a bill*, and a cancelled bill is still a
      document that went out naming the line — deleting the line out of the
      schedule would leave it describing something the BOQ no longer contains.
      Releasing a quantity and erasing a history are different acts.
    """
    ids = set(revision_chain(boq_id))
    if not ids:
        return {}

    out = {}
    for _rid, bill in (STORE.get("ra_bills") or {}).items():
        if str(bill.get("boq_id") or "") not in ids:
            continue
        ra_no = int(bill.get("ra_no") or 0)
        for c in bill.get("claims") or []:
            lid = BQ._line_id(c.get("line_id"))
            if not lid or float(c.get("qty") or 0.0) <= 0:
                continue
            out.setdefault(lid, [])
            if ra_no not in out[lid]:
                out[lid].append(ra_no)
    return out


def bills_of(boq_id: str) -> list:
    """Every RA bill in the chain, ordered by ra_no. (id, bill) pairs."""
    ids = set(revision_chain(boq_id))
    rows = [(rid, b) for rid, b in (STORE.get("ra_bills") or {}).items()
            if str(b.get("boq_id") or "") in ids]
    rows.sort(key=lambda kv: int(kv[1].get("ra_no") or 0))
    return rows


def ra_nos_in_use(boq_id: str, exclude_ra_id: str = None) -> set:
    """
    Every RA number a bill on this chain carries, CANCELLED bills included
    (27 Nov 2026, §0 ninety-third block). The set a typed RA number must stay
    out of: `docnum.validate_ra_no()` reads it on create and on edit, and the
    create route reads it again immediately before the write. `exclude_ra_id`
    leaves the bill being renumbered out, so it never collides with itself.
    """
    return {int(b.get("ra_no") or 0) for rid, b in bills_of(boq_id)
            if not (exclude_ra_id and rid == exclude_ra_id)}


# =============================================================================
# THE PARTY LOCK — which bills freeze a BOQ's customer fields
# =============================================================================
#
# ⚠ **This NARROWS a rule set on 10 August 2026, and the narrowing is the
#   point.** The lock originally counted bills of **any** status, cancelled
#   included. Because a cancelled bill can never be deleted and can never be
#   un-cancelled (ABOUT.md §3, "The lifecycle"), one of them froze that BOQ's
#   customer name **permanently, with no escape** — and a party name that
#   cannot be corrected keeps that client split across two rows of `/client/`
#   forever.
#
# A cancelled bill is excluded from every total, from `claimed_by_line()`, from
# outstanding and from the receipts guard *by design*. It should not be the one
# thing freezing master data.
#
# **What does not change:** every bill still carries its own frozen party
# snapshot, taken at save, and no printed document moves when a BOQ's live
# fields are edited. The cancelled bill goes on printing the name it was issued
# with, which is what a withdrawn document is *for*. `party_drift()` below is
# what surfaces the disagreement afterwards rather than hiding it.

def party_lock_bills(boq_id: str) -> list:
    """
    The bills that freeze a BOQ's party fields — **draft and issued only**.

    Same shape as `bills_of()`. A cancelled bill is not here, and one on its own
    therefore leaves the fields editable. Read by `client.edit_party()` on both
    the GET and the POST, so the page and the guard cannot say different things
    — `can_receipt()`'s arrangement, one rule stated once.
    """
    return [(rid, b) for rid, b in bills_of(boq_id) if not is_cancelled(b)]


# The six fields `create_ra()` copies off the BOQ at save. Named once here so
# the drift check and the snapshot cannot fall out of step.
PARTY_FIELDS = (("account_name",  "Customer"),
                ("contact_person", "Contact person"),
                ("to",             "Billing address"),
                ("bill_gstin",     "Customer GSTIN"),
                ("project_name",   "Project"),
                ("site_location",  "Site"))


def party_drift(bill: dict) -> list:
    """
    Where this bill's frozen party snapshot disagrees with the live BOQ.

    Returns `[(label, on_the_bill, on_the_boq), …]`, empty when they agree or
    when the schedule is gone.

    **Exactly `prev_balance_drift()`'s shape and exactly its reason.** A bill
    that has gone out states what it stated; editing the BOQ afterwards must
    never restate it. But a disagreement nobody can see is worse than one
    everybody can, so `/ra/view` shows both figures and says plainly that the
    document is deliberately not restated. DOMAIN.md §6: surface it, name it,
    never silently correct it.

    A field blank on the bill and blank on the BOQ is not drift. A field blank
    on **one** of them is: that is the case where somebody filled in a GSTIN
    the issued document went out without.
    """
    boq = (STORE.get("boqs") or {}).get(str(bill.get("boq_id") or ""))
    if not boq:
        return []
    out = []
    for key, label in PARTY_FIELDS:
        was = str(bill.get(key) or "").strip()
        now = str(boq.get(key) or "").strip()
        if was != now:
            out.append((label, was, now))
    return out


# =============================================================================
# RECEIPTS — money actually RECEIVED, and the balance that carries forward
# =============================================================================
#
# A receipt lives in `STORE["receipts"]`, its OWN collection, keyed to the bill
# it pays. It is never a list on the RA bill and never a list on the BOQ —
# CLIENT_CHANGES.md §1.3. The BOQ record is the one that binds against
# `boq.MAX_JSON_BYTES` at ~428 lines, and anything appended to it eats that
# headroom and pushes the failure into the schedule editor, where the operator
# loses work that has nothing to do with the thing that grew. `ra_bills` is its
# own collection for the same reason; this is that rule applied once more.
#
# The arithmetic lives HERE, in ra.py, rather than in receipt.py, for an
# import-direction reason: `create_ra()` has to snapshot the carried balance at
# the moment a bill is saved, so ra.py needs the figure. If the figure lived in
# receipt.py, ra.py would have to import it — and receipt.py already imports
# ra.py for the bill and the chain. `receipt.py ──► ra.py` and never the
# reverse; that is the same one-way arrangement `boq.py`/`ra.py` already run.

# =============================================================================
# THE BOQ RUNNING ACCOUNT — 26 November 2026, CLIENT_CHANGES.md §0 92nd block
# =============================================================================
#
# The client call: *"Against an RA we only get the option 'party paid against
# this RA'. We get payments that are extra, less, more. If excess shows in
# minus that's fine, but it must get added into the next bill."*
#
# So a receipt is recorded against the BOQ — the whole REVISION CHAIN — and
# only OPTIONALLY tagged to one RA bill. Per chain:
#
#   Billed      = grand totals (incl. round-off) of ISSUED, not cancelled RA
#                 bills, plus every not-cancelled tax invoice `invoice.py`
#                 raised with a stored `boq_id` on the chain (read raw from
#                 STORE["invoices"]: the one-way trick, invoice.py is never imported).
#   Credited    = amount + TDS + retention held + other deduction + the A5
#                 write-off, for every receipt that is not a Retention release.
#   Outstanding = Billed - Credited. Negative is EXCESS RECEIVED, and that is
#                 what carries into the next RA as "Less: excess received
#                 earlier".
#   Retention receivable = retention held - Retention release receipts.
#
# ⚠ **Tax figures never change.** The carried balance is a MEMO below the
#   grand total, snapshotted onto the bill at create (`build_bill()`), exactly
#   as `prev_balance` always was. A bill carrying `balance_model:
#   "boq_account"` was snapshotted by THIS rule; a bill without the key is a
#   closed historical set and prints exactly as it was issued.
#
# ⚠ A draft is NOT billed (it has not gone out). Its own snapshot can be
#   re-taken with `/ra/refresh-balance/<id>` while it is a draft, logged.

RECEIPT_TYPES = ("against_bills", "advance", "retention_release")
RECEIPT_TYPE_LABELS = {"against_bills": "Against bills", "advance": "Advance",
                       "retention_release": "Retention release"}
RETENTION_RELEASE = "retention_release"
BALANCE_MODEL_KEY = "balance_model"
BALANCE_MODEL = "boq_account"
# The deduction figures a receipt may carry, in the order a form shows them.
# `write_off` is A5's (27 Aug 2026), kept: an allowance short is a deduction.
RECEIPT_DEDUCTIONS = (("tds", "TDS deducted"), ("retention_held", "Retention held"),
                      ("other_deduction", "Other deduction"),
                      ("write_off", "Written off"))


def receipt_type_of(receipt: dict) -> str:
    """The receipt's type; a receipt written before the field reads as
    `against_bills`, which is what every one of them was."""
    t = str((receipt or {}).get("type") or "").strip().lower()
    return t if t in RECEIPT_TYPES else "against_bills"


def _money(v) -> float:
    try:
        return float(v or 0.0)
    except (TypeError, ValueError):
        return 0.0


def receipt_deductions(receipt: dict) -> float:
    """TDS + retention held + other deduction + write-off on one receipt."""
    return round(sum(_money((receipt or {}).get(k)) for k, _l in RECEIPT_DEDUCTIONS), 2)


def receipt_credit(receipt: dict) -> float:
    """What one receipt takes off the bills: amount plus its deductions. A
    Retention release takes off nothing — the retention was credited when it
    was held, and the release only settles the retention receivable."""
    if receipt_type_of(receipt) == RETENTION_RELEASE:
        return 0.0
    return round(_money((receipt or {}).get("amount")) + receipt_deductions(receipt), 2)


def chain_receipts(boq_id: str) -> list:
    """
    Every receipt on one BOQ's revision chain, oldest first, `(id, receipt)`.
    A receipt belongs to the chain by its own `boq_id`, or — for a record
    written before receipts carried the link reliably — by the bill it is
    tagged to. Each receipt is counted once.
    """
    chain = set(revision_chain(boq_id))
    if not chain:
        return []
    bills = {rid for rid, b in (STORE.get("ra_bills") or {}).items()
             if str(b.get("boq_id") or "") in chain}
    rows = [(rid, r) for rid, r in (STORE.get("receipts") or {}).items()
            if str(r.get("boq_id") or "") in chain
            or (r.get("ra_id") and str(r.get("ra_id")) in bills)]
    rows.sort(key=lambda kv: (str(kv[1].get("date") or ""), str(kv[1].get("ref") or ""), kv[0]))
    return rows


def _ti_is_live(ti: dict) -> bool:
    return str((ti or {}).get("status") or "").strip().lower() != "cancelled"


def billed_docs(boq_id: str, exclude_ra_id: str = None) -> list:
    """
    The DEBITS of one chain's account, oldest first: every ISSUED, not
    cancelled RA bill (its grand total plus a merged set's round-off, carried
    on the supply leg) and every not-cancelled tax invoice with a stored
    `boq_id` on the chain. Dicts: kind, id, ref, date, amount, label.
    """
    chain = set(revision_chain(boq_id))
    out = []
    for rid, b in bills_of(boq_id):
        if exclude_ra_id and rid == exclude_ra_id:
            continue
        if not is_issued(b):
            continue
        out.append({"kind": "ra", "id": rid, "ref": str(b.get("ref") or ""),
                    "ti_ref": str(b.get("tax_invoice_ref") or ""),
                    "date": str(b.get("date") or ""),
                    "amount": round(_money(b.get("grand_total")) + set_round_off(b), 2),
                    "label": f"RA{int(b.get('ra_no') or 0)} {b.get('leg') or ''}".strip()})
    for iid, t in (STORE.get("invoices") or {}).items():
        if str(t.get("boq_id") or "") in chain and _ti_is_live(t):
            out.append({"kind": "ti", "id": iid, "ref": str(t.get("ref") or ""),
                        "ti_ref": str(t.get("ref") or ""),
                        "date": str(t.get("date") or ""),
                        "amount": round(_money(t.get("grand_total")), 2),
                        "label": "Tax invoice"})
    out.sort(key=lambda d: (d["date"], d["ref"]))
    return out


def account_of(boq_id: str, exclude_ra_id: str = None,
               before_ra_no: int = None, as_of: str = None) -> dict:
    """
    The live running account of one BOQ chain. Every figure is DERIVED here,
    never stored; the one place a figure is frozen is the RA bill's own
    `prev_balance`, at create. `exclude_ra_id` leaves one bill out of Billed
    (the bill being snapshotted, which is a draft and not billed anyway).

    ⚠ **`before_ra_no` (27 Nov 2026, §0 ninety-third block) is the account a
    bill numbered RA`n` CARRIES IN**: RA bills with a LOWER number only, and
    no receipt tagged to a bill numbered `n` or above. An untagged receipt
    and a BOQ tax invoice carry no RA number and stay in. With the default
    max+1 number every other bill is lower, so the figure is exactly the old
    one; it differs only for a number typed into a gap. `as_of`, when given,
    also leaves out receipts and tax invoices dated after it, so an issued
    bill's own snapshot date can be compared like for like. Both omitted,
    this function is exactly what it was.
    """
    docs = billed_docs(boq_id, exclude_ra_id=exclude_ra_id)
    rows = chain_receipts(boq_id)
    if before_ra_no is not None or as_of:
        nos = {rid: int(b.get("ra_no") or 0) for rid, b in bills_of(boq_id)}
        cut = int(before_ra_no or 0)
        if before_ra_no is not None:
            docs = [d for d in docs if d["kind"] != "ra" or nos.get(d["id"], 0) < cut]
            rows = [(i, r) for i, r in rows
                    if not (str(r.get("ra_id") or "") in nos
                            and nos[str(r.get("ra_id"))] >= cut)]
        if as_of:
            docs = [d for d in docs if d["kind"] == "ra" or d["date"] <= str(as_of)]
            rows = [(i, r) for i, r in rows if str(r.get("date") or "") <= str(as_of)]
    billed = round(sum(d["amount"] for d in docs), 2)
    received = round(sum(_money(r.get("amount")) for _i, r in rows
                         if receipt_type_of(r) != RETENTION_RELEASE), 2)
    released = round(sum(_money(r.get("amount")) for _i, r in rows
                         if receipt_type_of(r) == RETENTION_RELEASE), 2)
    tds = round(sum(_money(r.get("tds")) for _i, r in rows
                    if receipt_type_of(r) != RETENTION_RELEASE), 2)
    held = round(sum(_money(r.get("retention_held")) for _i, r in rows
                     if receipt_type_of(r) != RETENTION_RELEASE), 2)
    other = round(sum(_money(r.get("other_deduction")) + _money(r.get("write_off"))
                      for _i, r in rows if receipt_type_of(r) != RETENTION_RELEASE), 2)
    credited = round(sum(receipt_credit(r) for _i, r in rows), 2)
    return {"billed": billed, "received": received, "tds": tds,
            "retention_held": held, "retention_released": released,
            "other": other, "credited": credited,
            "outstanding": round(billed - credited, 2),
            "retention_receivable": round(held - released, 2),
            "docs": docs, "receipts": rows}


def snapshot_balance(boq_id: str, exclude_ra_id: str = None,
                     before_ra_no: int = None, as_of: str = None) -> tuple:
    """
    `(balance, refs)` — the figure `build_bill()` freezes onto a new bill and
    `/ra/refresh-balance` re-freezes onto a draft: the chain's live
    outstanding, signed (negative = excess received), and the documents it
    came from (every billed document on the chain, for the screen).
    `before_ra_no` / `as_of` as `account_of()` (27 Nov 2026): every caller
    passes the bill's own number, so the carry-in is the LOWER-numbered bills.
    """
    acct = account_of(boq_id, exclude_ra_id=exclude_ra_id,
                      before_ra_no=before_ra_no, as_of=as_of)
    refs = [d["ref"] for d in acct["docs"] if d["ref"]]
    bal = acct["outstanding"]
    if abs(bal) < 0.005:
        return 0.0, []
    return bal, refs


def account_memo_html(grand_total: float, prev_balance: float, as_of=None) -> str:
    """
    The printed memo of a running-account bill (26 Nov 2026), in the
    `.memo-box` furniture the old memo already uses — no new style. Nil prints
    nothing. Positive: "Previous balance outstanding". Negative: "Less: excess
    received earlier". Then "Net receivable"; when the excess is larger than
    this bill, Net receivable is nil and the rest is named as carried forward.
    Shared with `merged_ra.py`'s print, so a set says it in the same words.
    """
    prev = round(float(prev_balance or 0.0), 2)
    if abs(prev) < 0.005:
        return ""
    net = round(float(grand_total or 0.0) + prev, 2)
    if prev > 0:
        first = ("<span><b>Previous balance outstanding</b></span>"
                 f'<span class="memo-amt">{_inr(prev)}</span>')
    else:
        first = ("<span><b>Less: excess received earlier</b></span>"
                 f'<span class="memo-amt">{_inr(-prev)}</span>')
    rows = (f'\n    <div class="memo-row">{first}</div>'
            f'\n    <div class="memo-row memo-due"><span><b>Net receivable</b></span>'
            f'<span class="memo-amt">{_inr(max(net, 0.0))}</span></div>')
    if net < -0.005:
        rows += (f'\n    <div class="memo-row"><span><b>Excess received, carried '
                 f'forward</b></span><span class="memo-amt">{_inr(-net)}</span></div>')
    when = f" as on {_esc(as_of)}" if as_of else ""
    return f"""
  <div class="memo-box">{rows}
    <div class="memo-note">Running account of this BOQ{when}. Memorandum only: the balance is carried for information, is <b>not</b> re-claimed on this bill and carries no GST. The tax figures above are this bill's alone.</div>
  </div>"""


def _ti_fact_html(bill: dict) -> str:
    """
    The bill's TAX INVOICE on `/ra/view` (26 Nov 2026, §0 ninety-second block,
    client call item 3): its own number with a link to its print, and, when it
    is a leg of a merged set, the merged tax invoice's number and link. Read
    raw from `STORE["merged_ras"]` (merged_ra.py imports this module).
    """
    rid = str(bill.get("id") or "")
    parts = []
    own = str(bill.get("tax_invoice_ref") or "").strip()
    if own:
        parts.append(f'<a href="{url_for("ra.print_ra", id=rid)}">{_esc(own)}</a>')
    for mid, m in sorted((STORE.get("merged_ras") or {}).items(),
                         key=lambda kv: str(kv[1].get("ref") or "")):
        if rid not in (str(m.get("supply_ra_id") or ""), str(m.get("installation_ra_id") or "")):
            continue
        ref = str(m.get("tax_invoice_ref") or m.get("ref") or "")
        dead = str(m.get("status") or "").strip().lower() == "cancelled"
        label = f"<s>{_esc(ref)}</s> (cancelled)" if dead else _esc(ref)
        parts.append(f'merged: <a href="{url_for("merged_ra.print_merged", id=mid)}">{label}</a>')
    body = " &middot; ".join(parts) if parts else "none"
    return f'<div class="ra-fact"><b>Tax invoice</b><span>{body}</span></div>'


def is_account_model(bill: dict) -> bool:
    """Was this bill's carried balance frozen by the running-account rule?"""
    return str((bill or {}).get(BALANCE_MODEL_KEY) or "") == BALANCE_MODEL


def balance_label(outstanding: float) -> str:
    """How a balance is NAMED on a screen: never a bare minus."""
    if outstanding < -0.005:
        return "Excess received"
    if outstanding > 0.005:
        return "Outstanding"
    return "Settled"


def receipts_for(ra_id: str) -> list:
    """Every receipt against one bill, oldest first. (id, receipt) pairs."""
    ra_id = str(ra_id or "")
    if not ra_id:
        return []
    rows = [(rid, r) for rid, r in (STORE.get("receipts") or {}).items()
            if str(r.get("ra_id") or "") == ra_id]
    rows.sort(key=lambda kv: (str(kv[1].get("date") or ""), kv[0]))
    return rows


def received_against(ra_id: str) -> float:
    """Total received against one bill. 0.0 when nothing has been."""
    return round(sum(float(r.get("amount") or 0.0)
                     for _rid, r in receipts_for(ra_id)), 2)


def written_off_against(ra_id: str) -> float:
    """
    Total **written off** against one bill — CLIENT_CHANGES-2.md A5.

    Deliberately a second function beside `received_against()` rather than a
    figure folded into it. Money that arrived and money the contractor allowed
    short are two different facts: the first is a bank movement and belongs in
    the client register's **Received** column, the second is a reduction in what
    is owed and does not. Summing them together is precisely the defect the A5
    field exists to stop being necessary (PROGRESS.md §6-D).

    A receipt written before 27 August 2026 has no `write_off` key at all, and
    reads as 0.0 — no backfill, the same contract `proforma.prior_invoiced` and
    `tax_slabs` hold to.
    """
    return round(sum(float(r.get("write_off") or 0.0)
                     for _rid, r in receipts_for(ra_id)), 2)


def outstanding_of(bill: dict) -> float:
    """
    What is still unpaid on one bill: its own `grand_total` minus what has
    been received against it.

    **Signed, and deliberately not clamped at zero.** An overpayment produces a
    negative outstanding and carries forward as a credit. Clamping it would
    state that money we are holding is not money we are holding — the same
    class of silent correction DOMAIN.md §6 forbids everywhere else in this
    module.

    **A CANCELLED bill is outstanding 0.00**, not its grand total. It was
    withdrawn, so nothing is owed on it — carrying its value forward would state
    a debt on a document we have said is void.

    `grand_total` is read off the bill, never recomputed: it is the figure the
    bill was issued for.
    """
    if not bill:
        return 0.0
    if is_cancelled(bill):
        return 0.0
    rid = str(bill.get("id") or "")
    # **Less what was received AND less what was written off** (A5). A short
    # allowance the contractor has agreed is not money we are still owed, and
    # leaving it here is what left 10,000 sitting in outstanding forever.
    gross = float(bill.get("grand_total") or 0.0) + set_round_off(bill)
    # ⚠ 26 Nov 2026 (§0 ninety-second block): a receipt TAGGED to this bill
    #   also takes off its TDS, retention held and other deduction, and a
    #   Retention release tagged to it takes off nothing. Every receipt before
    #   the block carries none of those keys and is `against_bills`, so this
    #   is exactly the old arithmetic on every existing record.
    extra = round(sum(_money(r.get("tds")) + _money(r.get("retention_held"))
                      + _money(r.get("other_deduction"))
                      for _i, r in receipts_for(rid)
                      if receipt_type_of(r) != RETENTION_RELEASE), 2)
    release = round(sum(_money(r.get("amount")) + _money(r.get("write_off"))
                        for _i, r in receipts_for(rid)
                        if receipt_type_of(r) == RETENTION_RELEASE), 2)
    return round(gross - received_against(rid) - written_off_against(rid)
                 - extra + release, 2)


def set_round_off(bill: dict) -> float:
    """
    The whole-rupee round-off of the LIVE merged set this bill is the SUPPLY
    leg of — 0.0 for every other bill (ABOUT.md §7 gap 99, closed 31 October
    2026, §0 sixty-fourth block, Part 6).

    A Supply + Installation set is rounded ONCE, on the merged tax invoice
    (`raboth.py`); the legs keep their exact totals. The customer pays the
    rounded figure, so measured against the legs alone a fully paid set read
    up to ₹0.50 over or under. The difference is carried on the supply leg
    here — once, never split — so the set's outstanding is measured against
    the merged invoice's ROUNDED total and a fully paid set reads 0.00, on
    `merged_ra.balance()`, on the receipts register and in the previous
    balance carried onto the next bill alike.

    Read from `STORE["merged_ras"]` directly: `merged_ra.py` imports this
    module, never the reverse. A cancelled merge rounds nothing. A set with
    no round-off (every merge assembled before 31 October 2026, and every
    unticked one) has `grand_total == sum of the legs` and answers 0.0, so
    nothing it touched moves.
    """
    rid = str((bill or {}).get("id") or "")
    if not rid:
        return 0.0
    for doc in (STORE.get("merged_ras") or {}).values():
        if str(doc.get("supply_ra_id") or "") != rid:
            continue
        if str(doc.get("status") or "").strip().lower() == "cancelled":
            continue
        other = (STORE.get("ra_bills") or {}).get(str(doc.get("installation_ra_id") or "")) or {}
        legs = float(bill.get("grand_total") or 0.0) + float(other.get("grand_total") or 0.0)
        return round(float(doc.get("grand_total") or 0.0) - legs, 2)
    return 0.0


def previous_balance(boq_id: str, before_ra_no: int,
                     exclude_ra_id: str = None) -> tuple:
    """
    (balance, refs) — what is still unpaid on every EARLIER bill of this
    project, and which bills it came from.

    **Summed across the whole REVISION CHAIN**, not against one BOQ record, and
    that is the same requirement `claimed_by_line()` carries and for the same
    reason: a revision is a new record, so a balance summed against the record
    alone would reset to zero the moment the schedule is revised, and the figure
    carried onto the next bill would silently understate what the client owes.
    A receipt against a bill raised on revision 0 still counts once revision 1
    is the live schedule, because the money was still received.

    "Earlier" is `ra_no <`, never a date and never insertion order. `ra_no` is
    server-assigned and unique across the chain, so it is the only ordering here
    that cannot be made ambiguous by two bills sharing a date.

    **Cancelled bills carry nothing forward**, and that falls out of
    `outstanding_of()` returning 0.00 for one rather than being a second check
    here: a nil outstanding is already skipped as settled. One rule, one place.

    Returns a **live** figure. The whole point of the caller is that it freezes
    the answer onto the bill it is creating — see `create_ra()`. Nothing that
    renders an issued document may call this.
    """
    total, refs = 0.0, []
    for rid, b in bills_of(boq_id):
        if exclude_ra_id and rid == exclude_ra_id:
            continue
        if int(b.get("ra_no") or 0) >= int(before_ra_no or 0):
            continue
        out = outstanding_of(b)
        if abs(out) < 0.005:          # settled in full — nothing to carry
            continue
        total += out
        refs.append(str(b.get("ref") or ""))
    return round(total, 2), refs


def prev_balance_drift(bill: dict) -> tuple:
    """
    (stored, live, differs) — has the carried balance moved since it was frozen?

    A receipt that is corrected or removed after a later bill has already
    snapshotted its effect **does not restate that bill** — the figure is stored
    on the bill and nothing here writes to it. This function exists so the
    divergence is *visible* rather than merely harmless: the screen says the
    document stated one figure and the ledger now computes another, and leaves
    both standing.

    That is the house stance, not a compromise. `rate_varies` does exactly this
    for a claim rate that disagrees with the approved BOQ rate, and DOMAIN.md §6
    is the general rule: surface it, name it, never silently correct it.

    A bill written before the field has no `prev_balance` key. It reports no
    drift rather than a drift from zero — it never made the statement, so there
    is nothing to have moved. Same contract as `tax_slabs`.
    """
    if not bill or "prev_balance" not in bill:
        return 0.0, 0.0, False
    stored = float(bill.get("prev_balance") or 0.0)
    if is_account_model(bill):
        # ⚠ 26 Nov 2026: a running-account snapshot is re-taken on a DRAFT
        #   (`/ra/refresh-balance`), so a draft is compared with the live
        #   account of the bills numbered BELOW it.
        # ⚠ 27 Nov 2026 (§0 ninety-third block): an ISSUED bill drifts in
        #   ONE case only: the set of RA bills numbered BELOW it is no longer
        #   the set its snapshot carried (a gap number raised below it, or a
        #   bill renumbered across it). Money arriving or corrected later is
        #   still the account moving on by design (26 Nov) and drifts nothing.
        #   The live figure is then the lower-number account as on the
        #   bill's own snapshot date. A cancelled bill reports nothing.
        if is_cancelled(bill):
            return stored, stored, False
        boq_id, rid = str(bill.get("boq_id") or ""), str(bill.get("id") or "")
        n = int(bill.get("ra_no") or 0)
        if is_draft(bill):
            live, _refs = snapshot_balance(boq_id, rid, before_ra_no=n)
            return stored, live, abs(stored - live) >= 0.005
        as_of = str(bill.get("prev_balance_as_of") or bill.get("date") or "") or None
        acct = account_of(boq_id, exclude_ra_id=rid, before_ra_no=n, as_of=as_of)
        chain_refs = {str(b.get("ref") or "") for _i, b in bills_of(boq_id)}
        live_set = {d["ref"] for d in acct["docs"] if d["kind"] == "ra"}
        was_set = {str(r) for r in (bill.get("prev_balance_refs") or [])
                   if str(r) in chain_refs}
        if live_set == was_set:
            return stored, stored, False
        live = 0.0 if abs(acct["outstanding"]) < 0.005 else acct["outstanding"]
        return stored, live, abs(stored - live) >= 0.005
    live, _refs = previous_balance(str(bill.get("boq_id") or ""),
                                   int(bill.get("ra_no") or 0),
                                   exclude_ra_id=str(bill.get("id") or ""))
    return stored, live, abs(stored - live) >= 0.005


def claimed_drift(bill: dict) -> list:
    """
    `[(item_no, stored, live)]` — the claim rows whose frozen "already
    claimed" (`prev_qty`) no longer equals what the bills numbered BELOW this
    one claim now (27 Nov 2026, §0 ninety-third block).

    The stored figure is never rewritten; this exists so the difference is
    SEEN, the way `prev_balance_drift()` and `party_drift()` make theirs seen.
    It appears when a number is raised into a gap below this bill or a bill
    is renumbered across it. A cancelled bill is withdrawn and reports none.
    """
    if not bill or is_cancelled(bill):
        return []
    live = claimed_by_line(str(bill.get("boq_id") or ""),
                           exclude_ra_id=str(bill.get("id") or ""),
                           before_ra_no=int(bill.get("ra_no") or 0))
    leg = bill.get("leg")
    out = []
    for c in bill.get("claims") or []:
        lid = BQ._line_id(c.get("line_id"))
        if not lid:
            continue
        stored = float(c.get("prev_qty") or 0.0)
        now = float(live.get((lid, leg), 0.0))
        if abs(round(stored - now, 6)) > _QTY_EPSILON:
            out.append((BQ._item_no(c.get("item_no")), stored, now))
    return out


def bills_snapshotting_after(boq_id: str, ra_no: int) -> list:
    """
    Later bills in the chain that already froze a carried balance — the ones a
    change to this bill's receipts can no longer reach.

    Used to name them on the receipt delete confirmation, so the operator is
    told what the correction will *not* do before confirming it.
    """
    return [b for _rid, b in bills_of(boq_id)
            if int(b.get("ra_no") or 0) > int(ra_no or 0)
            and "prev_balance" in b]


def receipts_exist_for(ra_id: str) -> int:
    """How many receipts are filed against this bill."""
    return len(receipts_for(ra_id))


def next_ra_no(boq_id: str) -> int:
    """
    The next RA number for this project — max+1 across the whole chain.

    Chain-scoped, so a revision cannot restart the client's sequence at RA1.
    max+1 rather than len+1 is `proforma._next_ref()`'s rule: a gap must never
    re-issue a number that has already been on a claim the client holds.

    **Cancelled bills are counted here, on purpose.** They are the whole reason
    max+1 is stated rather than assumed: cancelling RA3 must leave RA3 spent, so
    the next bill is RA4. `bills_of()` returns every bill in the chain and this
    reads all of them, which is what makes the number un-reusable by
    construction rather than by a rule somebody has to remember.

    The user never types this. That is what makes "RA5 before RA4" and "two
    RA6s" impossible rather than merely rejected — there is no input to reject.
    """
    highest = 0
    for _rid, b in bills_of(boq_id):
        highest = max(highest, int(b.get("ra_no") or 0))
    return highest + 1


def next_ref(datestr: str) -> str:
    """
    Next RA document number — 'SF/RA/26-27/0004'.

    FY-scoped and max+1 within the year, sharing `pipeline.fy_of` / `fy_ref`
    with the BOQ, the PO and the tax invoice. **No 16-character cap and no
    statutory meaning**: this is a claim document, not a tax invoice.

    ⚠ **The scan moved to `series.py` on 25 September 2026 and the rule gained
      a FLOOR** (ABOUT.md §7 gap 36) — `max(existing max in this FY + 1,
      floor)`, byte-identical with no floor set. `RA` and `RI` take **separate
      floors** for the same reason they take separate counters: they are
      different fields on the same record and only one of them is statutory.
    """
    fy = P.fy_of(datestr)
    return P.fy_ref(B.COMPANY_SHORT, _REF_SERIES, fy,
                    SER.next_seq("RA", fy), cap=_REF_CAP)


def next_tax_invoice_ref(datestr: str) -> str:
    """
    The next single-leg RA tax invoice number — `SF/RI/26-27/0001`.

    **THE STATUTORY SERIAL**, and a different series from `ref` — see the note
    above `_TAXREF_SERIES` for why it is `RI` and why it may never be `TI` or
    `MI`. Capped at 16 characters under Rule 46(b), through the same
    `P.fy_ref()` cap `invoice.py` and `merged_ra.py` both work to.

    FY-scoped and **max+1 within the year, not len+1**: a gap left by a deleted
    bill must never re-issue a number that has already been quoted in somebody
    else's ledger. Every series in this application follows that rule and this
    one is a **statutory** serial, where it is not a preference.

    ⚠ **Cancelled bills are counted**, exactly as `next_ra_no()` counts them and
    for the identical reason — a cancelled bill's serial is **spent**, not
    returned to the pool. `merged_ra.next_tax_invoice_ref()` says the same thing
    one document along.

    ⚠ **It reads `tax_invoice_ref`, never `ref`.** The two series count
    independently, which is the whole of DOMAIN.md §4.2. Seeding this counter
    off `ra_no` or off the RA reference would re-create by arithmetic exactly
    the derivation that section forbids.

    ⚠ **A bill carrying a hand-typed value in a foreign shape is skipped, not
    parsed.** Only a tail that is all digits advances the counter, so a legacy
    `SF/TI/26-27/0007` typed into this field by an operator contributes nothing
    to the `RI` sequence — it is not an `RI` number and must not move one.

    ⚠ **The scan moved to `series.py` on 25 September 2026 and the rule gained
      a FLOOR** (ABOUT.md §7 gap 36) — `max(existing max in this FY + 1,
      floor)`, byte-identical with no floor set.

      ⚠ **It is the ONLY series in that registry that matches on the SERIES
        SEGMENT rather than on the record's `fy` key** (`series.SERIES_PREFIX`),
        and the paragraph above is why: a bill's `fy` is right for that bill,
        while the `tax_invoice_ref` typed onto it may belong to another series
        entirely. Flattening the three scan modes into one would re-open
        exactly the defect this docstring exists to describe.

      ⚠ **`ra.py` STILL MAY NOT IMPORT `invoice.py`, and does not.** The leaf
        is a leaf: it imports `store` and nothing else, and reads the
        collections directly — the house one-way trick. The three tax-invoice
        counters (`TI` / `RI` / `MI`) were measured against each other on
        25 September 2026 and **cannot collide** — `pipeline.fy_ref()` drops
        the company prefix but never the series — so they were deliberately
        NOT unified, and each keeps its own floor.
    """
    fy = P.fy_of(datestr)
    return P.fy_ref(B.COMPANY_SHORT, _TAXREF_SERIES, fy,
                    SER.next_seq("RI", fy), cap=_TAXREF_CAP)


# =============================================================================
# THE BLOCK
# =============================================================================

def rate_varies(rate, approved_rate) -> bool:
    """
    Does this claim rate disagree with the approved BOQ rate for the line?

    A warning, never a block — rates legitimately move on approved variations,
    and the client's own annexure carries ten cells where they do. But a rate
    that silently disagrees with the approved schedule is one of the two things
    this system exists to catch, so it is surfaced at entry and stored on the
    row rather than left to be noticed.
    """
    return abs(float(rate or 0.0) - float(approved_rate or 0.0)) > _RATE_EPSILON


def overclaims(boq_id: str, leg: str, claims: list,
               exclude_ra_id: str = None) -> list:
    """
    Every claim row that would breach the approved quantity. Empty is a pass.

    The hard block. Each entry is a dict carrying the whole arithmetic —
    approved, previously claimed, this claim, cumulative, allowed and the
    overage — because "line 24.d is over" is not something anyone can act on and
    "35 approved, 46.54 claimed, 11.54 over" is.

    Two reasons a row appears:

    - `"overclaim"` — cumulative would exceed the approved quantity.
    - `"not_in_boq"` — the line is not in the approved schedule at all, so
      there is no quantity to claim against. Reported here rather than
      elsewhere because it is the same answer: this claim is not permitted
      against the approved BOQ.

    The comparison rounds at `_QTY_EPSILON` to kill float noise. With
    `OVERCLAIM_TOLERANCE` at 0.0 this is exactly `cumulative > approved`.

    Matching is on `line_id`; `item_no` is carried into the message as the
    label the operator reads off their measurement sheet. A claim posted with
    no id, or an id absent from the approved revision, is `"not_in_boq"` — the
    same answer, because in both cases there is no approved quantity to claim
    against.

    ⚠ **THE INSTALLATION CEILING IS THE APPROVED MEASUREMENT, NOT THE BOQ
    QUANTITY** — CC-2 **C2**, 29 August 2026: *"Approved measurements become the
    source of installation quantity on RA-Installation."* That sentence is
    implemented here and nowhere else, so the cumulative arithmetic is not
    duplicated: `claimed_by_line()` stays the single place anything asks how
    much has been claimed, and the only thing that moved is the number it is
    compared against.

    ⚠ **A project with NO approved measurement keeps the BOQ ceiling.** This
    arithmetic is **unchanged** and has never changed; what changed on 28
    October 2026 is what it describes.

    Originally it was a grandfather rule, and this paragraph read, verbatim:

        A project with NO approved measurement keeps the BOQ ceiling, and that
        is the whole of the grandfather rule at the arithmetic level. Requiring
        a measurement here would break every live installation bill raised
        before this module existed — the same shape of problem as `created_by`,
        and it gets the same treatment. The exception **cannot grow**, because
        `/ra/create?leg=installation` refuses a BOQ with no approved
        measurement (`_c1_refusal()`), so an empty answer from
        `MS.approved_qty_by_line()` can only describe a project that already
        existed. `tests/test_measurement_pin.py` is what pins that, and it is
        the point of the rule.

    ⚠ **That last argument is now false and the behaviour is deliberate rather
    than residual.** `C1_PREREQUISITE` is False (§0's fifty-eighth block, item
    6), so a BOQ with no sheet opens the installation form — and an empty
    answer from `MS.approved_qty_by_line()` now describes a project nobody has
    measured **yet**, which is the ordinary case the client asked for. The
    claim is still guarded, by the **approved BOQ quantity**, cumulatively
    across the chain; what is gone is the ORDERING requirement and nothing
    else. ⚠ **The moment one approved sheet exists on the chain, the ceiling
    becomes the measured quantity for every line** — the rule below, untouched
    — so a project does not drift between the two. `tests/test_measurement_pin.py`
    still pins the sheet's cap, and `tests/test_ra_no_prereq_oct28.py` pins
    both halves of the switch.

    ⚠ **Once ONE approved measurement exists on a chain, every line's ceiling
    comes from it** — including a line the sheet did not measure, whose ceiling
    is therefore zero. That is the rule, not an edge case: installation quantity
    comes from measurement, and a line nobody measured has no measured quantity
    to claim.

    **The supply leg is untouched.** Its ceiling is still the approved BOQ
    quantity, because supply is proven by a delivery challan and CC-2 asks for
    no quantity to flow from one to the other. C1's supply guard is an ordering
    check at the route, not a ceiling here — see `_c1_refusal()`.
    """
    approved = approved_by_line(boq_id)
    prior = claimed_by_line(boq_id, exclude_ra_id=exclude_ra_id)
    labels = approved_labels(boq_id)

    # GUARD 2 (CC-2 C2). Non-empty only when an approved measurement exists on
    # this chain; empty means "this project predates measurement" — see above.
    # `approved` is left alone and a SEPARATE ceiling is derived from it, so the
    # "is this line in the schedule at all" question below still reads the BOQ:
    # a line that was never measured is a different refusal from a line that was
    # never in the schedule, and one message must not wear the other's words.
    # ⚠ **The chain is handed in, not re-derived.** `claimed_by_line()` above
    #   walks `revision_chain()`, which goes both ways; `measurement.py` defaults
    #   to `boq._ancestor_ids()`, which goes backward only. On the tip the two
    #   agree, but `edit_ra()` asks about a bill whose `boq_id` may be a
    #   superseded revision — and there the ceiling and the sum would be measured
    #   over different sets of records, which is the one thing a guard must never
    #   do.
    measured = (MS.approved_qty_by_line(boq_id, chain=set(revision_chain(boq_id)))
                if leg == "installation" else {})

    out = []
    for c in claims or []:
        lid = BQ._line_id(c.get("line_id"))
        qty = float(c.get("qty") or 0.0)
        if qty <= 0:
            continue

        # The label the human sees: the approved revision's item number where
        # the line is known, otherwise whatever the claim carried.
        item = labels.get(lid) or BQ._item_no(c.get("item_no"))

        key = (lid, leg)
        if not lid or key not in approved:
            out.append({"item_no": item, "line_id": lid, "leg": leg,
                        "reason": "not_in_boq",
                        "approved": 0.0, "previously": prior.get(key, 0.0),
                        "this": qty, "cumulative": qty, "allowed": 0.0,
                        "over": qty})
            continue

        app = approved[key]
        previously = prior.get(key, 0.0)
        cumulative = previously + qty

        if measured:
            app = measured.get(lid, 0.0)
            if app <= 0.0:
                # In the schedule, but no approved measurement covers it. Its
                # own refusal, because "0 approved" would be a lie about the BOQ
                # and would send the operator to revise a schedule that is fine.
                out.append({"item_no": item, "line_id": lid, "leg": leg,
                            "reason": "not_measured",
                            "approved": 0.0, "previously": previously,
                            "this": qty, "cumulative": cumulative,
                            "allowed": 0.0, "over": cumulative})
                continue

        allowed = app * (1.0 + OVERCLAIM_TOLERANCE)
        if round(cumulative - allowed, 6) > _QTY_EPSILON:
            out.append({"item_no": item, "line_id": lid, "leg": leg,
                        "reason": "overmeasured" if measured else "overclaim",
                        "approved": app, "previously": previously,
                        "this": qty, "cumulative": cumulative,
                        "allowed": allowed, "over": cumulative - allowed})
        elif measured:
            # ⚠ 26 Nov 2026, CLIENT_CHANGES.md §0 ninety-second block. A sheet
            #   may now measure ABOVE the BOQ (with its own reason), so a claim
            #   within the measured ceiling can still be above the SCHEDULE.
            #   Before this it was saved silently; now it is the ordinary
            #   "overclaim" row against the BOQ quantity — a WARNING that needs
            #   one reason for the bill, exactly as on the supply leg. The
            #   measured cap above is unchanged and still hard.
            boq_allowed = approved[key] * (1.0 + OVERCLAIM_TOLERANCE)
            if round(cumulative - boq_allowed, 6) > _QTY_EPSILON:
                out.append({"item_no": item, "line_id": lid, "leg": leg,
                            "reason": "overclaim",
                            "approved": approved[key], "previously": previously,
                            "this": qty, "cumulative": cumulative,
                            "allowed": boq_allowed,
                            "over": cumulative - boq_allowed})
    return out


def overclaim_message(v: dict) -> str:
    """
    One over-claim, in words the person entering it can act on.

    Four reasons now, and the last two are C2's. Naming them separately is the
    point: *"Item 24.d is over"* is not something anyone can act on, and each of
    these sends the reader somewhere different — to the schedule, to the site,
    or to the earlier bills.
    """
    q = BQ._fmt_qty
    if v["reason"] == "not_in_boq":
        return (f"Item {v['item_no']} is not in the approved BOQ, so there is "
                f"nothing to claim against it.")
    if v["reason"] == "not_measured":
        # Worded by measurement.py, which knows whether anybody can approve a
        # sheet today (12 September 2026). The reason and the guard are unchanged.
        return MS.not_measured_message(v["item_no"])
    # ⚠ 27 Nov 2026, §0 ninety-third block: "on the other RA bills", not
    #   "earlier": this is the CUMULATIVE check, which counts every other
    #   live bill on the schedule whatever its number. Reworded without the
    #   em dash.
    if v["reason"] == "overmeasured":
        return (f"Item {v['item_no']} (installation): {q(v['approved'])} "
                f"measured and approved, {q(v['previously'])} already claimed "
                f"on the other RA bills on this schedule, {q(v['this'])} claimed "
                f"here, so {q(v['cumulative'])} in total, {q(v['over'])} over "
                f"the measurement.")
    return (f"Item {v['item_no']} ({v['leg']}): {q(v['approved'])} approved, "
            f"{q(v['previously'])} already claimed on the other RA bills on this "
            f"schedule, {q(v['this'])} claimed here, so {q(v['cumulative'])} in "
            f"total, {q(v['over'])} over.")


# =============================================================================
# ARITHMETIC
# =============================================================================

def compute_deductions(deductions: list, claim_subtotal: float) -> tuple:
    """
    (rows, total) — every deduction with its `amount` resolved.

    A percentage deduction's amount is computed **once, here, and stored**, so
    the printed document never recomputes it and an issued bill cannot change
    its own figures when a constant moves later. Same rule as `supply_rate` on a
    BOQ line and `prior_invoiced` on a proforma.

    Empty in Phase 1 and that is expected — the shape exists so that retention,
    mobilisation-advance recovery and cess drop in without the print format or
    the balance arithmetic having to be reopened.
    """
    rows, total = [], 0.0
    for d in deductions or []:
        basis = str(d.get("basis") or "amount")
        pct = float(d.get("pct") or 0.0)
        if basis == "percent":
            amount = round(claim_subtotal * pct / 100.0, 2)
        else:
            amount = round(float(d.get("amount") or 0.0), 2)
        rows.append({"code": str(d.get("code") or "").strip(),
                     "label": str(d.get("label") or "").strip(),
                     "basis": basis, "pct": pct, "amount": amount})
        total += amount
    return rows, round(total, 2)


def bill_totals(claims: list, deductions: list) -> tuple:
    """(claim_subtotal, deduction_rows, deduction_total, net_payable)."""
    subtotal = round(sum(float(c.get("amount") or 0.0) for c in claims or []), 2)
    rows, total = compute_deductions(deductions, subtotal)
    return subtotal, rows, total, round(subtotal - total, 2)


def _RO():
    """`roundoff`, the leaf (31 Oct 2026)."""
    import roundoff
    return roundoff


def compute_rounding_off(unrounded_total: float) -> tuple:
    """
    (rounding_off, rounded_grand_total)

    Rounds unrounded_total to nearest whole rupee. Delta is stored as rounding_off.
    """
    # HALF UP (31 Oct 2026, §0 sixty-second block): `round()` sent .50 to the
    # even rupee, so a bill ending in exactly 50 paise rounded DOWN half the
    # time. `roundoff.rupee()` is the one rule every document now shares.
    import roundoff as RO
    grand = RO.rupee(unrounded_total)
    rounding = round(grand - unrounded_total, 2)
    return rounding, grand


def _declared_rate(tax_type: str, cgst_rate: float, sgst_rate: float,
                   igst_rate: float) -> float:
    """
    The single GST rate the BILL declares, as the form states it.

    Only ever a **fallback** for a claim row that does not carry its own
    `gst_rate` — see `_gst_rate_of`. Under `cgst_sgst` the declared rate is the
    two halves added back together, because 9 + 9 is an 18% supply.
    """
    if str(tax_type or "").strip().lower() == "igst":
        return float(igst_rate or 0.0)
    return float(cgst_rate or 0.0) + float(sgst_rate or 0.0)


def _gst_rate_of(claim: dict, fallback: float) -> float:
    """
    The rate one claim row is taxed at — its own `gst_rate`, or the bill's.

    `build_claim()` has always snapshotted `gst_rate` off the BOQ line, so every
    row this app has ever written carries one. The fallback exists for rows that
    predate the field or were built by hand: they are taxed at the bill-level
    rate, which is **exactly what they got before this function read the field
    at all**. That is what lets per-line rates land with no migration and no
    change to a single stored bill.

    ⚠ A rate of **0.0 that is actually present is honoured as 0%**, not treated
      as missing. Nil-rated work is a real slab, and `build_claim()` cannot
      produce a stored 0.0 by accident — it folds a falsy BOQ rate to 18.0 —
      so a zero here was put there on purpose.
    """
    raw = claim.get("gst_rate")
    if raw is None or raw == "":
        return fallback
    try:
        return round(float(raw), 3)
    except (TypeError, ValueError):
        return fallback


def _head_split(tax_type: str, rate: float) -> tuple:
    """
    (cgst_rate, sgst_rate, igst_rate) for one slab — the HEAD, unchanged.

    **This function decides nothing.** Which head applies is `tax_type`, which
    comes off the bill exactly as it always has; all this does is split one
    slab's rate across it. An 18% intra-state supply is CGST 9 + SGST 9; the
    same supply inter-state is IGST 18.

    ⚠ Whether a given bill is intra- or inter-state is **still not derived
      anywhere** — see ABOUT.md §7 gap 15. `tax_type` defaults to `cgst_sgst`
      and no form offers the choice. That question is open pending the client's
      CA and is deliberately untouched here.

    Any other `tax_type` yields no tax at all, which is what the bill-level
    arithmetic did before this change and is preserved rather than tidied.
    """
    tax_type = str(tax_type or "").strip().lower()
    if tax_type == "cgst_sgst":
        half = rate / 2.0
        return half, half, 0.0
    if tax_type == "igst":
        return 0.0, 0.0, rate
    return 0.0, 0.0, 0.0


def tax_slabs(claims: list, tax_type: str = "cgst_sgst", cgst_rate: float = 9.0,
              sgst_rate: float = 9.0, igst_rate: float = 18.0) -> list:
    """
    The bill's claim rows grouped by the GST rate each one stores.

    One row per distinct rate, ascending, carrying the taxable value, the head
    split, the tax, and the distinct HSN/SAC codes that fall in it — which is
    the shape a rate-wise tax table on the document wants, and the shape a
    GSTR-1 HSN summary will want later (§7 gap 9c).

    The per-slab amounts here are rounded to the paisa **for display**. The
    document's own totals are NOT summed from them — `compute_tax_totals()`
    rounds once, from the unrounded values, so that accumulated per-slab
    rounding cannot drift the grand total against the claim subtotal.
    """
    fallback = _declared_rate(tax_type, cgst_rate, sgst_rate, igst_rate)

    buckets = {}
    for c in claims or []:
        rate = _gst_rate_of(c, fallback)
        b = buckets.setdefault(rate, {"taxable": 0.0, "hsn": set(), "lines": 0})
        b["taxable"] += float(c.get("amount") or 0.0)
        b["lines"] += 1
        code = str(c.get("hsn_sac") or "").strip()
        if code:
            b["hsn"].add(code)

    slabs = []
    for rate in sorted(buckets):
        b = buckets[rate]
        taxable = round(b["taxable"], 2)
        c_r, s_r, i_r = _head_split(tax_type, rate)
        slabs.append({
            "gst_rate":      rate,
            "taxable_value": taxable,
            "cgst_rate":     c_r,
            "sgst_rate":     s_r,
            "igst_rate":     i_r,
            "cgst_amount":   round(taxable * c_r / 100.0, 2),
            "sgst_amount":   round(taxable * s_r / 100.0, 2),
            "igst_amount":   round(taxable * i_r / 100.0, 2),
            # The slab's own total is its heads ADDED, not the rate applied
            # again. `round(x * 18/100)` and `2 x round(x * 9/100)` can differ
            # by a paisa, and if they do it is the printed slab row that stops
            # footing against the CGST and SGST totals underneath it.
            "tax_amount":    round(round(taxable * c_r / 100.0, 2)
                                   + round(taxable * s_r / 100.0, 2)
                                   + round(taxable * i_r / 100.0, 2), 2),
            "hsn_sac":       sorted(b["hsn"]),
            "line_count":    b["lines"],
        })
    return slabs


def compute_tax_totals(claims: list, deductions: list, tax_type: str = "cgst_sgst",
                       cgst_rate: float = 9.0, sgst_rate: float = 9.0,
                       igst_rate: float = 18.0, round_on: bool = True) -> dict:
    """
    claim_subtotal, deductions, net_payable, tax, rounding_off and grand_total.

    **Tax is computed per RATE SLAB, off the `gst_rate` each claim row stores.**
    `build_claim()` has snapshotted that field since the record shape was
    written; until this function read it, the bill-level `cgst_rate` /
    `sgst_rate` / `igst_rate` were applied to every line regardless. That was
    right on a single-rate bill and wrong on one mixing 18% goods with 12% or
    5% work — wrong on a statutory document (ABOUT.md §7 gap 14).

    What did **not** change, and must not be changed here:

    - **The head.** `tax_type` still decides CGST+SGST versus IGST, still
      defaults to `cgst_sgst`, and is still not derived from a place of supply.
      Gap 15 is open pending the client's CA. `_head_split()` only splits a rate
      across the head it is given.
    - **Every existing key**, and what it means. `tax_slabs` is added alongside.
    - **Stored bills.** Nothing here recomputes one; `print_ra()` renders the
      frozen figures off the record, as it always has.

    ⚠ **Rounded once PER SLAB, then summed.** `cgst_amount` / `sgst_amount` /
      `igst_amount` are the sums of the rounded slab figures, so the rate-wise
      column on the printed sheet adds up to the document total exactly. That
      is a GSTR-1 requirement, not a preference: the return is filed rate-wise
      and the document is what those lines are read off. See the note at the
      arithmetic below for why this beats rounding once at document level.

      It is still exactly **one** rounding per slab. The old per-LINE rounding
      accumulated 87 of them on the seeded schedule and is what neither scheme
      may go back to.

    Identity: `grand_total == net_payable + tax_amount + rounding_off`.
    """
    subtotal, drows, dtotal, net_payable = bill_totals(claims, deductions)
    tax_type = str(tax_type or "cgst_sgst").strip().lower()

    slabs = tax_slabs(claims, tax_type, cgst_rate, sgst_rate, igst_rate)

    # ROUND PER SLAB, then sum the ROUNDED slabs — so the rate-wise column on
    # the printed sheet adds up to the document total, exactly.
    #
    # This is the reverse of what this function did when per-slab tax first
    # landed, and the reason is GSTR-1. The return is filed **rate-wise**: each
    # slab's taxable value and tax are reported as their own line, and the
    # document is the source those lines are read off. If the slab figures are
    # display roundings of numbers the total was never computed from, the
    # document's own column does not foot — and a tax invoice whose CGST column
    # does not add to its CGST total is a document that gets queried.
    #
    # The paise this gives up are the smaller cost. Rounding once at document
    # level is arithmetically tighter by up to a paisa per slab, but it is
    # tighter against a figure nobody files, and it makes the filed figures
    # inconsistent with the sheet they came from.
    #
    # ⚠ It stays exactly ONE rounding per slab. The old per-LINE rounding — 87
    #   of them accumulating on the seeded schedule — is what this must not go
    #   back to, and the pinned literals in `tests/test_ra_tax_slabs.py` are
    #   what hold it. A single-slab bill is arithmetically identical either way
    #   (one term to round), which is why every figure the client has actually
    #   been sent is untouched by this change.
    cgst_amount = round(sum(s["cgst_amount"] for s in slabs), 2)
    sgst_amount = round(sum(s["sgst_amount"] for s in slabs), 2)
    igst_amount = round(sum(s["igst_amount"] for s in slabs), 2)
    tax_amount = round(cgst_amount + sgst_amount + igst_amount, 2)

    raw_total = net_payable + tax_amount
    if round_on:
        rounding_off, grand_total = compute_rounding_off(raw_total)
    else:
        # The bill's "Round off to nearest rupee" tick is OFF (31 Oct 2026):
        # the exact two-decimal figure, and a round-off of 0.
        rounding_off, grand_total = 0.0, _RO().paise(raw_total)

    # The document-level rates keep their existing meaning: what the tax line on
    # the sheet is labelled with. On a single-slab bill that is the slab, so a
    # 12% bill can no longer print "CGST @ 9%" over an amount charged at 6% —
    # which is what echoing the form back would now do, since the line rate is
    # the one the amount is computed from. With no slabs, or with more than one,
    # there is no single rate to state and the declared values stand; the
    # rate-wise table is what a multi-slab document prints instead.
    if len(slabs) == 1:
        out_cgst_rate = slabs[0]["cgst_rate"] or float(cgst_rate)
        out_sgst_rate = slabs[0]["sgst_rate"] or float(sgst_rate)
        out_igst_rate = slabs[0]["igst_rate"] or float(igst_rate)
    else:
        out_cgst_rate = float(cgst_rate)
        out_sgst_rate = float(sgst_rate)
        out_igst_rate = float(igst_rate)

    return {
        "claim_subtotal": subtotal,
        "deductions": drows,
        "deduction_total": dtotal,
        "net_payable": net_payable,
        "tax_type": tax_type,
        "cgst_rate": out_cgst_rate,
        "sgst_rate": out_sgst_rate,
        "igst_rate": out_igst_rate,
        "cgst_amount": cgst_amount,
        "sgst_amount": sgst_amount,
        "igst_amount": igst_amount,
        "tax_amount": tax_amount,
        "tax_slabs": slabs,
        "rounding_off": rounding_off,
        "grand_total": grand_total,
    }


def previous_bill_po_defaults(boq_id: str) -> tuple:
    """(po_ref, po_date) from the most recent bill for this BOQ, or ('', '')."""
    rows = bills_of(boq_id)
    if not rows:
        return "", ""
    prev_bill = rows[-1][1]
    return str(prev_bill.get("po_ref") or ""), str(prev_bill.get("po_date") or "")


def build_claim(boq_line: dict, qty, rate, prev_qty: float,
                approved_rate: float, leg: str = "supply",
                hsn_sac: str = None, gst_rate: float = None) -> dict:
    """
    One claim row, with every figure that has to survive on the document frozen.

    `amount` is always computed from qty × rate, so a stored amount can never
    disagree with the figures printed beside it — `boq._clean_lines()` makes the
    same call about its own amounts.

    **`item_no` and `hsn_sac` are SNAPSHOTS, taken here and never re-derived.**
    """
    q = float(BQ._num(qty, 0.0))
    r = float(BQ._num(rate, 0.0))
    approved_qty = float(boq_line.get("total_qty") or 0.0)

    if hsn_sac is None:
        hsn_sac = str(boq_line.get("install_sac" if leg == "installation" else "supply_hsn") or "").strip()
    if gst_rate is None:
        gst_rate = float(boq_line.get("install_gst_rate" if leg == "installation" else "supply_gst_rate") or 18.0)

    return {
        "line_id":       BQ._line_id(boq_line.get("line_id")),
        "item_no":       BQ._item_no(boq_line.get("item_no")),
        "section":       str(boq_line.get("section") or ""),
        "description":   str(boq_line.get("description") or ""),
        "unit":          str(boq_line.get("unit") or ""),
        "hsn_sac":       hsn_sac,
        "gst_rate":      gst_rate,
        "approved_qty":  approved_qty,
        "approved_rate": float(approved_rate or 0.0),
        "prev_qty":      float(prev_qty or 0.0),
        "qty":           q,
        "rate":          r,
        # To the paisa HALF UP when computed (31 Oct 2026, Part B).
        "amount":        _RO().paise(q * r),
        "balance_qty":   round(approved_qty - float(prev_qty or 0.0) - q, 6),
        "rate_varies":   rate_varies(r, approved_rate),
    }


def new_id() -> str:
    return str(uuid.uuid4())


# =============================================================================
# THE POSTED PAYLOAD
# =============================================================================

def _parse_payload(raw: str) -> tuple:
    """(lines, error) from the editor's hidden JSON."""
    if not (raw or "").strip():
        return [], "No claim lines were posted. Please re-enter them."
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        return [], "The claim data could not be read. Please re-enter the lines."
    lines = data.get("lines") if isinstance(data, dict) else None
    if not isinstance(lines, list):
        return [], "The claim data could not be read. Please re-enter the lines."
    return lines, ""


def clean_claims(raw_lines: list, boq: dict, leg: str, prev: dict,
                 payload_bytes: int = 0) -> tuple:
    """
    (claims, error, error_line_id) — the posted lines as stored claim rows.

    The RA counterpart of `boq._clean_lines()`, sharing its contract —
    reject-and-re-render losslessly, name the offending line so the editor can
    force it open — but not its rules. A BOQ is a schedule being authored; an
    RA bill is a claim against a fixed line set, so what is validated is
    different.

    **The caps are enforced HERE, never in the persistence layer.** `db.sync()`
    runs from `teardown_request`, after the response has been built, so a cap
    there cannot reject anything — it can only fail silently forever on a
    record that is already in memory. Same reasoning as `boq.MAX_JSON_BYTES`.

    **Sparse storage, complete display.** Every line of the BOQ is rendered on
    the form so the operator can work down a measurement sheet, but a line
    claimed at zero is DROPPED here rather than stored. It keeps `ra_bills`
    small, keeps `claimed_by_line()` cheap, and means an untouched line never
    asserts a claim of zero it never made.
    """
    if len(raw_lines) > MAX_RA_LINES:
        over = len(raw_lines) - MAX_RA_LINES
        return ([],
                f"This claim has {len(raw_lines)} lines and the limit is "
                f"{MAX_RA_LINES}. Remove {over} line{'s' if over != 1 else ''}.",
                "")

    if payload_bytes > MAX_RA_JSON_BYTES:
        return ([],
                f"This claim is too large to save — {payload_bytes // 1024} KB "
                f"of line data against a limit of {MAX_RA_JSON_BYTES // 1024} KB. "
                f"No single line is at fault; it is the claim as a whole.",
                "")

    # The approved schedule this claim is measured against, keyed by line_id.
    by_id = {}
    for li in boq.get("line_items") or []:
        if li.get("is_header"):
            continue
        lid = BQ._line_id(li.get("line_id"))
        if lid:
            by_id[lid] = li
    rates = approved_rates(str(boq.get("id") or ""))
    no_rate = no_rate_lines("", leg, rates)

    out, seen = [], set()
    for li in raw_lines:
        if not isinstance(li, dict):
            continue
        lid = BQ._line_id(li.get("line_id"))

        # A line the approved schedule does not contain has no quantity to be
        # claimed against. Rejected outright rather than silently dropped: a
        # posted id that is not in the BOQ means the form and the record
        # disagree, and saving the half we understand would hide that.
        if not lid or lid not in by_id:
            return ([], "This claim refers to a line that is not in the "
                        "approved BOQ. Reload the form and enter it again.", "")
        if lid in seen:
            return ([], "The same BOQ line was claimed twice in one bill.", lid)
        seen.add(lid)

        # A6 (6 October 2026): a line with NO rate on this leg is not
        # claimable, and a POST naming it is refused, naming the line — the
        # grid greys it and posts no input for it, so only a hand-made
        # payload reaches here.
        if lid in no_rate:
            return ([], f"Item {BQ._item_no(by_id[lid].get('item_no')) or '(no number)'} "
                        f"({leg}): {NO_RATE_MESSAGE} It cannot be claimed until then.", lid)

        qty = BQ._num(li.get("qty"), 0.0)
        if qty < 0:
            src = by_id[lid]
            return ([], f"Item {BQ._item_no(src.get('item_no'))} has a negative "
                        f"claim quantity.", lid)
        if qty == 0:
            continue                      # sparse storage — see the docstring

        src = by_id[lid]
        rate = BQ._num(li.get("rate"), 0.0)
        if rate < 0:
            return ([], f"Item {BQ._item_no(src.get('item_no'))} has a negative "
                        f"rate.", lid)

        hsn_sac = str(src.get("install_sac" if leg == "installation" else "supply_hsn") or "").strip()
        gst_rate = float(src.get("install_gst_rate" if leg == "installation" else "supply_gst_rate") or 18.0)

        out.append(build_claim(src, qty, rate, prev.get((lid, leg), 0.0),
                               rates.get((lid, leg), 0.0), leg=leg,
                               hsn_sac=hsn_sac, gst_rate=gst_rate))

    if not out:
        return [], "Nothing has been claimed — enter a quantity on at least one line.", ""
    return out, "", ""


# =============================================================================
# MUTABILITY — two independent gates on one record
# =============================================================================
#
# A bill's claim is closed to edits by EITHER of two unrelated facts, and it is
# worth keeping them apart in your head because they answer different questions
# and neither implies the other:
#
#   `claim_is_frozen()`  POSITION IN THE CHAIN. A mid-chain bill cannot be
#                        edited even as a draft, because `claimed_by_line()`
#                        sums the whole chain and moving a figure here silently
#                        restates every downstream balance.
#   `status_of()`        WHETHER IT HAS LEFT THE BUILDING. An issued bill cannot
#                        be edited even when it is the latest, because it is a
#                        document somebody else is holding.
#
# The status gate is reported FIRST wherever both apply, because "you already
# sent this" is the fact the operator can act on and "a later bill exists" is
# not the reason they are being stopped.

# ⚠ **THE LATEST-BILL-ONLY RESTRICTION IS DELIBERATE AND STAYS** — ruled on
#   28 August 2026 under the override block of that date, and recorded here
#   because this is the function that enforces it.
#
#   CC-2's A6 narrows the client's unqualified "edit and delete in RA" to draft
#   only. The code adds a second narrowing CC-2 does not carry: a draft that is
#   not the highest `ra_no` is refused both operations.
#
#   **It was put to the client-facing owner as a candidate for lifting and was
#   deliberately kept.** RA bills are cumulative — `claimed_by_line()` sums the
#   whole chain — so editing bill 3 while bill 5 exists corrupts every claim
#   downstream of it, including ones already printed and handed over. The client
#   asked without qualification because the chain arithmetic is not his to know.
#   This is **correct behaviour, not a shortfall**, and A6 closes as *built with
#   a stated limitation* rather than as partial.
#
#   What the 28 August pass changed is the **refusals**, not the rule: both now
#   explain why and name cancelling forward as the supported route. Arbitrary
#   mid-chain editing is **new scope** and is priced nowhere — see
#   `CLIENT_CHANGES-2.md` A6 and PROGRESS.md §6-A.

def is_latest_bill(boq_id: str, ra_id: str) -> bool:
    """Is this the highest-numbered bill in the project's chain?"""
    rows = bills_of(boq_id)
    if not rows:
        return False
    highest = max(int(b.get("ra_no") or 0) for _rid, b in rows)
    bill = (STORE.get("ra_bills") or {}).get(ra_id) or {}
    return int(bill.get("ra_no") or 0) == highest and any(
        rid == ra_id for rid, _b in rows)


def claim_is_frozen(bill: dict) -> bool:
    """
    Is this bill's CLAIM closed to edits? True once a later bill exists.

    `claimed_by_line()` sums the whole chain, so editing a mid-chain bill
    silently changes every downstream balance — including ones already printed
    and handed to the main contractor. Latest-only bounds the recompute to one
    bill and keeps printed history true.

    **This is only half the question.** It says nothing about whether the bill
    has been issued — `can_edit()` is what asks both.
    """
    if not bill:
        return True
    return not is_latest_bill(str(bill.get("boq_id") or ""), str(bill.get("id") or ""))


def frozen_reason(bill: dict) -> str:
    """
    Why this bill's claim cannot be edited, in words, or "".

    **Rewritten 28 August 2026 to name the supported route** — CLIENT_CHANGES-2
    A6, under the override block of that date. The restriction itself is
    unchanged and was deliberately kept; see the note above `is_latest_bill()`.
    What changed is that a refusal now finishes the sentence: it says *why* this
    bill is frozen, *which* bills froze it, and *what to do instead*.

    A refusal that only says no leaves the operator to guess, and the guess that
    is available — raise a correction on the next bill without telling anybody
    the earlier one was wrong — is worse than either supported answer.
    """
    if not claim_is_frozen(bill):
        return ""
    later = [int(b.get("ra_no") or 0)
             for _rid, b in bills_of(str(bill.get("boq_id") or ""))
             if int(b.get("ra_no") or 0) > int(bill.get("ra_no") or 0)]
    if not later:
        return "This bill's claim can no longer be edited."
    names = ", ".join(f"RA{n}" for n in sorted(later))
    plural = len(later) == 1
    return (f"RA{bill.get('ra_no')}'s claim is frozen because {names} "
            f"{'has' if plural else 'have'} been raised against this "
            f"BOQ. RA bills are cumulative: {names} "
            f"{'took its' if plural else 'took their'} opening position from "
            f"this bill's closing one, so editing RA{bill.get('ra_no')} now "
            f"would silently restate every claim after it \u2014 including "
            f"figures already sent out to the main contractor.\n\n"
            f"What to do instead: work forward, not back. Cancel "
            f"{names} and then this bill, newest first, and reissue \u2014 "
            f"cancelling keeps each number spent and records why. If the "
            f"correction can wait, put it on the next claim, where it is "
            f"visible to the contractor rather than applied behind a document "
            f"he has.")


# =============================================================================
# CC-2 C1 — THE ORDER OF WORKING
# =============================================================================
# CC-2 states the chain and nothing about how it is held:
#
#     BoQ -> Delivery Challan -> RA-Supply
#     BoQ -> Measurement      -> RA-Installation
#
#     Supply is proven by a delivery challan. Installation is proven by a
#     measurement.
#
# ⚠ **REFUSED BY URL, NOT BY HIDING A BUTTON.** That is B5's established rule
#   and it is ours, not C1's — C1 states a domain model. `/boq/view` does hide
#   the two chips when the step before them is missing, and hiding is
#   presentation: `/ra/create?boq=…&leg=installation` is a typeable address and
#   this is the gate on it. `tests/test_c1_order_of_working.py` requests each
#   address directly.
#
# ⚠ **THE TWO LEGS ARE NOT SYMMETRICAL, and the asymmetry is deliberate.**
#   The installation leg gets an ordering guard AND a quantity ceiling
#   (`overclaims()`), because CC-2 says the approved measurement *is* the source
#   of the quantity. The supply leg gets the ordering guard ALONE: CC-2 says a
#   challan proves the supply, and says nothing about a quantity flowing from
#   one to the other. Deriving a supply ceiling from dispatch would be inventing
#   a rule — and it would be the wrong one, because
#   `challan.BLOCK_OVER_DISPATCH` is False on purpose, so dispatch figures are
#   not guarded tightly enough to be the ceiling on a claim.
#
# ⚠ **`ra.py` does NOT import `challan.py`.** It reads
#   `STORE["delivery_challans"]` directly — the one-way trick used between
#   boq/ra, boq/challan, boq/po_draft and ra/receipt. The prohibition on
#   `challan -> ra` exists because "a challan records goods moved, an RA bill
#   records money claimed; they diverge and neither answers the other's
#   questions", and that argument cuts both ways; the existence check here needs
#   one dict lookup, not the challan module. `measurement.py` IS imported,
#   because a quantity actually flows along that arrow and CC-2 says so.


def challan_exists(boq_id: str) -> bool:
    """
    Is there any delivery challan on this BOQ's revision chain?

    Chain-scoped for `claimed_by_line()`'s reason: a revision is a new BOQ
    record, so a per-record answer would report "no challan" the moment a
    schedule was revised — silently, and only on the revised projects.
    """
    chain = set(revision_chain(boq_id))
    if not chain:
        return False
    return any(str(dc.get("boq_id") or "") in chain
               for dc in (STORE.get("delivery_challans") or {}).values())


# ⚠ **THE C1 PREREQUISITE IS SWITCHED OFF IN CODE — 28 October 2026**
#   (CLIENT_CHANGES.md §0, the **fifty-eighth** block, item 6). The client's
#   report from the Yogesh meeting: a claim should be one click from the
#   schedule and should not be held up waiting for a delivery challan or a
#   measurement sheet to exist first.
#
# ⚠ **A SWITCH, NOT A DELETION — `approval.LADDER_ON`'s shape**, which this
#   repo already uses for exactly this kind of decision. The gate, its two
#   messages and `challan_exists()` all stay; re-arming the rule is this one
#   line, with no revert spread across the module and the tests.
#
# ⚠ **ONLY THE PREREQUISITE IS RELAXED. THE MEASUREMENT CAP STILL BINDS**, and
#   that is the whole of what this change is and is not:
#
#       with an approved sheet on the chain → `overclaims()` caps the
#           installation claim at the MEASURED quantity, exactly as before
#       with none                           → it caps at the BOQ quantity
#
#   The second line is `overclaims()`'s `measured == {}` path, and **it is not
#   touched by one character**. What changes is that it is now reachable on a
#   new project instead of describing only an old one.
#
# ⚠ **SO THE PARAGRAPH `overclaims()` CARRIED ABOUT THAT PATH IS NOW FALSE AND
#   HAS BEEN REWRITTEN.** It said the exception *"cannot grow, because
#   `/ra/create?leg=installation` refuses a BOQ with no approved
#   measurement"*. That refusal is this flag, and with it off the no-sheet
#   ceiling is the DESIGNED behaviour for a project nobody has measured yet,
#   not a legacy exception. It is the BOQ — the approved schedule — so nothing
#   is unguarded; what is gone is the ORDERING requirement, which is what the
#   client asked for. `tests/test_measurement_pin.py` still pins that a sheet
#   caps, and `tests/test_c1_order_of_working.py` runs the whole gate with the
#   flag ON, the way the approval tests run the ladder on.
C1_PREREQUISITE = False


def c1_prerequisite_on() -> bool:
    """Is the C1 ordering gate armed? Read through here and nowhere else —
    `approval.ladder_on()`'s arrangement, so a test can turn it on and every
    reader agrees."""
    return bool(C1_PREREQUISITE)


# The BOQ-quantity cap is a WARNING since 17 Nov 2026 (§0 81st block,
# boqexcess.py): a claim above it is saved with one reason for the bill.


class ReasonNeeded(str):
    """
    A save bounced ONLY because the above-BOQ reason is blank (27 Nov 2026,
    §0 ninety-third block). It is still the error string `_validate()` has
    always returned, so every caller that formats or joins it gets plain
    text (and plain red) back; `_entry_form()` alone recognises the type and
    draws it as an amber instruction that scrolls to and focuses the box.
    """


def _also(error, more: str):
    """Add a second refusal to the first. Two refusals are a plain error."""
    if not more:
        return error
    if not error:
        return more
    return f"{error} {more}"


def cap_note_html(boq_id: str, leg: str) -> str:
    """
    **WHICH CEILING THIS CLAIM IS MEASURED AGAINST** — one line above the
    grid, on create and on edit. §0's **fifty-eighth** block, item 6: *"show
    which cap applies on the form."*

    It exists because the C1 prerequisite is off (`C1_PREREQUISITE`). While a
    measurement sheet was a precondition, the installation ceiling was always
    the measured quantity and there was nothing to tell anybody. Now the form
    opens either way, and the same grid is guarded by **two different
    numbers** depending on a record that is not on this page. An operator
    typing into it is owed the answer before the refusal, not after it.

    ⚠ **It REPORTS and never decides.** The ceiling is `overclaims()`'s, read
    through the same `MS.approved_qty_by_line()` call with the same chain, so
    this line and the guard cannot say different things. Nothing here is a
    second rule, and nothing reads this function back.
    """
    # ⚠ 27 Nov 2026, §0 ninety-third block: the heading said "capped at the
    #   BOQ quantity" while the body said billing above it is allowed. The
    #   heading is now what the guard does, and each body describes the caps
    #   that are still HARD, read off `overclaims()`, `dc_overclaims()` and
    #   `boqexcess.py` (no em dash in this text).
    chain = set(revision_chain(boq_id))
    head = ('<div class="form-hint" style="margin:.6rem 0;">'
            '&#9432;&nbsp;<b>Billing above BOQ quantity is allowed.</b> '
            'When the total claimed on this line across every bill on this '
            'schedule would pass its BOQ quantity, the form asks for one '
            'reason for the bill, and the bill cannot be saved without it. ')
    if leg == "installation":
        measured = MS.approved_qty_by_line(boq_id, chain=chain) or {}
        if measured:
            return (head + 'An approved measurement sheet exists on this '
                    'schedule, so the <b>approved measured quantity is a hard '
                    'limit</b> on each line: a claim above it is refused, and a '
                    'line the sheet did not measure cannot be claimed at all.'
                    '</div>')
        return (head + 'No approved measurement sheet exists on this schedule '
                'yet, so nothing else limits this claim. Once one is approved, '
                'the measured quantity becomes a hard limit for every line.'
                '</div>')
    return (head + 'A manual supply bill is not limited by delivery challans. '
            'A bill raised from ticked challans cannot claim more than those '
            'challans dispatched on any line: that limit is a hard one.</div>')


def _c1_refusal(boq_id: str, leg: str):
    """
    The C1 gate, or None. A redirect carrying the reason and the way forward.

    ⚠ **Returns None for everything while `C1_PREREQUISITE` is False** — see
    the block above. Everything below is the rule as it stands for the day it
    is switched back on, and is not dead: `tests/test_c1_order_of_working.py`
    exercises every line of it.

    A redirect rather than a 403, for `approval._refusal()`'s two reasons: it is
    the house shape for a per-record business rule, and `auth._gate()` refuses
    with a 403, so returning one here would make `/ra/create` look permanently
    unreachable to `tests/test_nav_visibility.py`'s sweep. What is refused is
    this schedule, today — not the route.

    ⚠ **A project with existing bills and no proof document is NOT rescued
    here.** The guard is on raising a NEW claim, so a bill that already exists
    keeps its typed quantity and goes on rendering. That is deliberate and it is
    the pin: the exception is closed at the moment this shipped and every claim
    raised afterwards has to have the step before it. Widening this to let an
    old project carry on is how the exception would grow.
    """
    if not c1_prerequisite_on():
        return None
    if leg == "installation":
        # The same chain `overclaims()` measures against — see the note there.
        if not MS.has_approved_measurement(boq_id,
                                           chain=set(revision_chain(boq_id))):
            # The wording follows the approval switch and is measurement.py's
            # (12 September 2026) — this call site changed, the rule did not.
            return redirect(url_for(
                "boq.view_boq", id=boq_id, type="error",
                msg=MS.c1_installation_message()))
        return None

    if leg == "supply" and not challan_exists(boq_id):
        return redirect(url_for(
            "boq.view_boq", id=boq_id, type="error",
            msg="Supply is claimed against material that has gone out. Raise a "
                "delivery challan for this project first, then this claim can "
                "be made."))
    return None


# =============================================================================
# RAISED FROM CHALLANS, OR FROM THE MEASUREMENT — 4 October 2026
# =============================================================================
# CLIENT_CHANGES.md §0, fortieth block — Manas's rulings, final:
#
#   A  RA SUPPLY from ticked challans. The prefill per `line_id` is the sum
#      across the ticked challans; a quantity may be lowered, never raised
#      above that sum, and that is REFUSED ON THE POST (`dc_overclaims()`,
#      called from `_validate()`). The BOQ cumulative block runs on top of it,
#      untouched.
#   B  RA INSTALLATION from the measurement. The prefill per `line_id` is the
#      UNBILLED REMAINDER — `MS.approved_qty_by_line()` less what non-cancelled
#      bills already claimed, clamped at nil (`unbilled_remainder()`). The
#      measurement cap inside `overclaims()` keeps guarding the POST and is
#      neither weakened nor copied here.
#   C  A billed challan is marked and blocked — `dcbill.billed_by()`, the one
#      predicate, read here and in `challan.py`.
#
# ⚠ **The supply asymmetry of C1 (the note above `challan_exists()`) still
#   holds on the MANUAL path, unchanged.** `overclaims()` puts no dispatch
#   ceiling on a supply claim and `tests/test_c1_order_of_working.py` holds
#   that. The challan cap below is a SEPARATE check that runs only when the
#   operator chose to raise the bill from challans, because ruling A says a
#   bill raised from challans may not claim more than they carried.
#
# ⚠ **Matching is on `line_id` and nothing else.** A challan row or a sheet row
#   whose id is not a priced line on the tip revision — a line deleted by a
#   revision, a row with no id — is listed on the form as *Unmatched, not
#   prefilled* and can never be billed through this path: the claim grid holds
#   the tip's lines only and `clean_claims()` refuses any other id.
#
# ⚠ **`ra.py` still does not import `challan.py`.** The challan records are
#   read out of `STORE` directly — `challan_exists()`'s one-way read, used
#   again. Only the billed predicate needed a home both modules could reach.

# The key an installation bill raised FROM the measurement carries: the ids of
# the sheets that counted toward the ceiling when it was raised, oldest first.
# Written once at create, like `dcbill.SOURCE_KEY`; absent means manual.
SOURCE_MS_KEY = "source_ms_ids"


def _qty_value(q: float) -> str:
    """
    A quantity as an input's value, without `_fmt_qty()`'s six-figure rounding.

    ⚠ **Deliberately not `BQ._fmt_qty()`** (ABOUT.md §7 gap 45). A prefill that
    rounded a dispatched 1234.5678 up to 1234.57 would be refused by the very
    cap it was computed from. Fifteen significant figures keep the value and
    still drop float noise (`3.3000000000000003` reads `3.3`).
    """
    return f"{float(q or 0.0):.15g}"


def _tip_line_ids(boq: dict) -> set:
    """The priced (non-header) line ids of this BOQ — the lines a claim may name."""
    return {BQ._line_id(li.get("line_id")) for li in boq.get("line_items") or []
            if not li.get("is_header") and BQ._line_id(li.get("line_id"))}


def challans_on_chain(boq_id: str) -> list:
    """
    `[(id, challan)]` raised anywhere on this BOQ's revision chain, oldest first.

    Chain-scoped for `challan_exists()`'s reason — a revision is a new record —
    and read out of `STORE` directly for the same reason as it: `ra.py` does
    not import `challan.py`.
    """
    chain = set(revision_chain(boq_id))
    # ⚠ A challan carrying NO BOQ line — only extra items (17 Nov 2026, §0
    #   seventy-fifth block) — has nothing a bill could claim, so it is never
    #   offered as unbilled. A no-BOQ challan is on no chain already.
    rows = [(cid, dc) for cid, dc in (STORE.get("delivery_challans") or {}).items()
            if str(dc.get("boq_id") or "") in chain
            and any(isinstance(r, dict) and not r.get("is_header")
                    and BQ._line_id(r.get("line_id"))
                    for r in dc.get("items") or [])]
    rows.sort(key=lambda kv: (str(kv[1].get("date") or ""),
                              str(kv[1].get("ref") or ""), str(kv[0])))
    return rows


def resolve_challans(boq_id: str, wanted) -> tuple:
    """
    `(picked, problems)` — the ticked challan ids that may be billed here, as
    `[(id, challan)]`, and one plain sentence per id that may not.

    Three refusals, each naming the challan: it no longer exists; it was raised
    against a schedule that is not on this one's revision chain; or it is
    already billed — **`dcbill.billed_by()`, the one predicate**, and the
    sentence names the bill. A repeated id is taken once.
    """
    chain = set(revision_chain(boq_id))
    dcs = STORE.get("delivery_challans") or {}
    picked, problems, seen = [], [], set()
    for raw in wanted or []:
        cid = str(raw or "").strip()
        if not cid or cid in seen:
            continue
        seen.add(cid)
        dc = dcs.get(cid)
        if not dc:
            problems.append("One of the ticked challans no longer exists. Tick "
                            "again from the list.")
            continue
        ref = str(dc.get("ref") or "")
        if str(dc.get("boq_id") or "") not in chain:
            problems.append(
                f"Challan {ref} was raised against "
                f"{dc.get('boq_ref') or 'another schedule'}, which is not this "
                f"schedule or a revision of it.")
            continue
        held = DCB.billed_by(cid)
        if held:
            _rid, bill = held
            problems.append(
                f"Challan {ref} is already billed in {bill.get('ref') or 'another bill'} "
                f"(RA{bill.get('ra_no')}). A challan is billed once — cancel "
                f"{bill.get('ref') or 'that bill'} to free it.")
            continue
        picked.append((cid, dc))
    return picked, problems


def dispatched_in(dcs: list) -> dict:
    """
    `{line_id: qty}` summed over the rows of THESE challans — ruling A's cap.

    Not `challan.dispatched_by_line()`, which answers a different question
    (everything that ever left the yard against the chain) in a module this
    one may not import. Headers carry no quantity and rows with no id match
    nothing, exactly as there.
    """
    out = {}
    for dc in dcs or []:
        for row in dc.get("items") or []:
            if row.get("is_header"):
                continue
            lid = BQ._line_id(row.get("line_id"))
            if not lid:
                continue
            # The quantity in the BOQ line's OWN unit (dcqty.py, 17 Nov 2026).
            out[lid] = out.get(lid, 0.0) + DQ.billing_qty(row)
    return out


def dc_overclaims(claims: list, caps: dict) -> list:
    """
    Every claim row above what the ticked challans dispatched on its line.

    Ruling A's guard, and the reason it runs on the POST: the form's prefill
    and its live warning are presentation, and a typed URL or an edited
    payload would walk straight past them. A line no ticked challan carried
    has a cap of nil. Rounded at `_QTY_EPSILON`, `overclaims()`'s own rule.
    """
    out = []
    for c in claims or []:
        qty = float(c.get("qty") or 0.0)
        if qty <= 0:
            continue
        lid = BQ._line_id(c.get("line_id"))
        cap = float(caps.get(lid, 0.0))
        if round(qty - cap, 6) > _QTY_EPSILON:
            out.append({"item_no": BQ._item_no(c.get("item_no")),
                        "line_id": lid, "this": qty, "cap": cap})
    return out


def dc_overclaim_message(v: dict) -> str:
    """One breach of the challan cap, in words the operator can act on."""
    q = BQ._fmt_qty
    if v["cap"] <= _QTY_EPSILON:
        return (f"Item {v['item_no']}: none of the ticked challans carried this "
                f"line, so a bill raised from them cannot claim it. Leave it at "
                f"0, or raise it on a manual RA bill.")
    return (f"Item {v['item_no']}: {q(v['this'])} claimed here, but the ticked "
            f"challans dispatched {q(v['cap'])} — a bill raised from challans "
            f"may not claim more than they carried.")


def dc_shortfalls(claims: list, caps: dict) -> list:
    """
    `[line_id]` billed BELOW what the ticked challans dispatched — a line left
    at nothing included. Not a refusal: ruling A asks for a warning, because
    the challans still count as billed and the shortfall can only go on a
    manual bill.
    """
    claimed = {BQ._line_id(c.get("line_id")): float(c.get("qty") or 0.0)
               for c in claims or []}
    return [lid for lid, cap in caps.items()
            if cap > _QTY_EPSILON and cap - claimed.get(lid, 0.0) > _QTY_EPSILON]


def unbilled_remainder(boq_id: str, claimed: dict = None) -> dict:
    """
    `{line_id: qty}` still to be claimed on the installation leg — ruling B.

    What the measurement counts for the line (`MS.approved_qty_by_line()`,
    over the SAME chain `overclaims()` hands it) less the installation
    quantity already on non-cancelled bills (`claimed_by_line()`, the single
    place that sum is taken). **Clamped at nil**: a line that is fully
    claimed, or claimed past the measurement by a bill the cap grandfathered,
    is left out rather than going negative. So the prefill can never exceed
    the ceiling the POST is checked against.
    """
    chain = set(revision_chain(boq_id))
    measured = MS.approved_qty_by_line(boq_id, chain=chain)
    if claimed is None:
        claimed = claimed_by_line(boq_id)
    out = {}
    for lid, qty in measured.items():
        left = float(qty) - float(claimed.get((lid, "installation"), 0.0))
        if left > _QTY_EPSILON:
            out[lid] = left
    return out


def counting_sheets(boq_id: str) -> list:
    """
    `[(id, sheet)]` on the chain that count toward the installation ceiling,
    oldest first — `MS.feeds_ceiling()`'s reading, which is the one
    `approved_qty_by_line()` sums. These are what a bill raised from the
    measurement records in `source_ms_ids`.
    """
    chain = set(revision_chain(boq_id))
    rows = [(mid, m) for mid, m in MS.sheets_on_chain(boq_id, chain)
            if MS.feeds_ceiling(m)]
    rows.reverse()
    return rows


def unmatched_rows(sources: list, tip: set) -> list:
    """
    Every row of these challans or sheets whose `line_id` is not a priced line
    on the tip revision — what the form lists as *Unmatched, not prefilled*.

    A row with no id, and a row whose line a later revision deleted, both land
    here. Nothing is matched by description, item number or position.
    """
    out = []
    for _sid, rec in sources or []:
        for row in rec.get("items") or []:
            if row.get("is_header"):
                continue
            lid = BQ._line_id(row.get("line_id"))
            if lid and lid in tip:
                continue
            out.append({"source": str(rec.get("ref") or ""),
                        "item_no": str(row.get("item_no") or ""),
                        "description": str(row.get("description") or ""),
                        "unit": str(row.get("unit") or ""),
                        "qty": float(row.get("qty") or 0.0)})
    return out


def _no_rate_skipped_html(boq: dict, rows: list) -> str:
    """
    The lines a challan or the measurement would have prefilled but that have
    NO rate on this leg (A6) — named with the quantity left out, or nothing.
    Spliced with no whitespace of its own, like every seam on this form.
    """
    if not rows:
        return ""
    label = {BQ._line_id(li.get("line_id")): BQ._item_no(li.get("item_no"))
             for li in boq.get("line_items") or [] if not li.get("is_header")}
    items = ", ".join(f'{_esc(label.get(lid) or "(no number)")} '
                      f'({BQ._fmt_qty(float(q))})' for lid, q in rows)
    n = len(rows)
    return (f'<div class="form-hint"><span class="fh-icon">&#9888;</span>'
            f'<span><b>Not prefilled &mdash; no rate on the BOQ</b>: {items}. '
            f'{"This line" if n == 1 else "These lines"} cannot be claimed until a '
            f'revision of the BOQ gives {"it" if n == 1 else "them"} a rate.</span></div>')


def _unmatched_html(rows: list, noun: str) -> str:
    """The *Unmatched, not prefilled* list, or nothing. Every field escaped."""
    if not rows:
        return ""
    items = "".join(
        f'<li><b>{_esc(r["source"]) or "&mdash;"}</b> &middot; item '
        f'{_esc(r["item_no"]) or "&mdash;"} &middot; '
        f'{_esc(" ".join(r["description"].split())[:140]) or "&mdash;"} '
        f'&middot; {BQ._fmt_qty(r["qty"])} {_esc(r["unit"])}</li>'
        for r in rows)
    n = len(rows)
    return (f'<div class="form-hint"><span class="fh-icon">&#9888;</span>'
            f'<span><b>Unmatched, not prefilled</b> &mdash; {n} '
            f'{noun} row{"" if n == 1 else "s"} name{"s" if n == 1 else ""} no '
            f'priced line on this revision of the schedule, so '
            f'{"it is" if n == 1 else "they are"} left out of this bill and '
            f'cannot be billed through it.<ul style="margin:.4rem 0 0 1.1rem;">'
            f'{items}</ul></span></div>')


def _dc_picker_html(boq_id: str, available: list, picked_ids: set,
                    billed: list) -> str:
    """
    The challan picker on the supply form — a GET form of its own, above the
    claim form (forms do not nest). Ticking and pressing the button reloads
    the page with the new prefill; nothing is saved by it.

    `table.claims` and `.cl-wrap` are this page's own grid styles, so the
    picker introduces no stylesheet; the column widths are on the header row
    because `table.claims` is `table-layout:fixed` (the BOQ picker's note).
    A billed challan is absent from the list and named underneath it.

    ⚠ **No explicit `<tbody>`**, and on purpose: the browser implies one, and
    the claim grid's `<tbody>` stays the FIRST on the page — which is what
    `tests/test_ra_step4.py` and its neighbours read as "the claim grid".
    """
    rows = "".join(
        f'<tr><td style="text-align:center;"><input type="checkbox" name="dc" '
        f'value="{_esc(cid)}"{" checked" if cid in picked_ids else ""} '
        f'aria-label="Bill challan {_esc(dc.get("ref"))}"/></td>'
        f'<td class="cl-no">{_esc(dc.get("ref")) or "&mdash;"}</td>'
        f'<td>{_esc(dc.get("date")) or "&mdash;"}</td>'
        f'<td class="cl-desc">{_esc(dc.get("dispatch_to")) or "&mdash;"}</td>'
        f'<td class="cl-num">{_esc(dc.get("boq_rev_no") or 0)}</td>'
        f'<td class="cl-num">{sum(1 for r in dc.get("items") or [] if not r.get("is_header"))}</td></tr>'
        for cid, dc in available)
    if not rows:
        rows = ('<tr><td colspan="6" style="color:var(--muted);">Every challan '
                'on this project is already billed.</td></tr>')
    billed_note = ""
    if billed:
        listed = "; ".join(
            f'{_esc(dc.get("ref")) or "&mdash;"} in '
            f'<a href="{url_for("ra.view_ra", id=rid)}">{_esc(bill.get("ref")) or "&mdash;"}</a>'
            for _cid, dc, rid, bill in billed)
        billed_note = (f'<p style="font-size:.75rem;color:var(--muted);margin:.5rem 0 0;">'
                       f'Already billed, so not listed: {listed}.</p>')
    return f"""
  <div class="form-section">
    <div class="section-title">&#128666; Raise from delivery challans</div>
    <p style="font-size:.8rem;color:var(--muted);margin:.2rem 0 .8rem;">
      Tick the challans this bill is for and press <b>Prefill</b>. Each line is
      filled with what the ticked challans dispatched on it, and no line may be
      claimed above that. Tick none to enter a manual bill, exactly as before.
    </p>
    <form method="GET" action="{url_for('ra.create_ra')}">
      <input type="hidden" name="boq" value="{_esc(boq_id)}"/>
      <input type="hidden" name="leg" value="supply"/>
      <div class="cl-wrap"><table class="claims">
        <thead><tr><th style="width:52px;"></th><th style="width:110px;">Challan</th>
        <th style="width:110px;">Date</th><th>Dispatch to</th>
        <th style="width:88px;text-align:right;">BOQ rev</th>
        <th style="width:88px;text-align:right;">Lines</th></tr></thead>
        {rows}
      </table></div>
      <div style="margin-top:.6rem;"><button type="submit" class="btn btn-ghost">Prefill from the ticked challans</button></div>
    </form>
    {billed_note}
  </div>"""


# The live warning on a bill raised from challans. A template with two
# substitution points rather than an f-string, `boqpick._JS_TEMPLATE`'s
# reasoning: it is browser JavaScript full of braces. It reads `LINE_IDS`,
# `el()` and `num()` from `_RA_JS`, which the page emits first, and it never
# blocks — the POST is the guard (`dc_overclaims()`).
_DC_LIVE_JS = r"""
<script>
var DC_CAPS = __CAPS__;
var DC_LABELS = __LABELS__;
function dcCheck() {
  var over = [], short = [];
  for (var i = 0; i < LINE_IDS.length; i++) {
    var lid = LINE_IDS[i], q = el('q_' + lid);
    if (!q) continue;
    var qty = num(q.value), cap = DC_CAPS[lid] || 0;
    if (qty - cap > 1e-6) over.push(DC_LABELS[lid] || '?');
    else if (cap > 1e-6 && cap - qty > 1e-6) short.push(DC_LABELS[lid] || '?');
  }
  var o = el('dc-over'), s = el('dc-short-list'), w = el('dc-short');
  if (o) {
    o.style.display = over.length ? '' : 'none';
    o.textContent = over.length + (over.length === 1 ? ' line is' : ' lines are')
      + ' above what the ticked challans dispatched and will be refused on save: '
      + over.join(', ');
  }
  if (w && s) {
    w.style.display = short.length ? '' : 'none';
    s.textContent = short.join(', ');
  }
}
document.addEventListener('input', dcCheck);
dcCheck();
</script>
"""


def _dc_live_js(boq: dict, caps: dict) -> str:
    """The live over/short warning, wired to this BOQ's lines."""
    tip = _tip_line_ids(boq)
    labels = {BQ._line_id(li.get("line_id")): BQ._item_no(li.get("item_no"))
              for li in boq.get("line_items") or []
              if not li.get("is_header") and BQ._line_id(li.get("line_id"))}
    return (_DC_LIVE_JS
            .replace("__CAPS__", P.json_for_script(
                {lid: q for lid, q in caps.items() if lid in tip}))
            .replace("__LABELS__", P.json_for_script(labels)))


def _dc_warning_html(refs: list) -> str:
    """
    Ruling A's warning, shown BEFORE save: plain words, and the two live
    slots `_DC_LIVE_JS` fills.
    """
    named = ", ".join(_esc(r) or "&mdash;" for r in refs)
    return f"""
  <div class="frozen-note"><span>&#128666;</span><span><b>Raised from challans
    {named}.</b> Each line is prefilled with what they dispatched. A line may be
    lowered, never raised above that &mdash; a higher figure is refused on save.
    The schedule's own over-claim check still applies on top.</span></div>
  <div class="form-hint"><span class="fh-icon">&#9888;</span><span><b>Billing a
    line below what was dispatched?</b> The ticked challans still count as
    billed once this bill is saved, and the shortfall can then only go on a
    manual RA bill.<span id="dc-short" style="display:none;"> Below dispatch
    now: <b id="dc-short-list"></b>.</span></span></div>
  <p id="dc-over" class="alert error" style="display:none;"></p>"""


def _ms_note_html(sheets: list, gridonly: list) -> str:
    """
    Ruling B's note: where the prefill came from, and which counting sheets
    contribute nothing to it (a joint grid with no BOQ lines behind it).
    """
    refs = ", ".join(_esc(m.get("ref")) or "&mdash;" for _mid, m in sheets)
    html = f"""
  <div class="frozen-note"><span>&#128207;</span><span><b>Prefilled from the
    measurement</b> ({refs or "no sheet counts yet"}). Each line carries the
    unbilled remainder &mdash; what was measured, less the installation already
    claimed on bills that are not cancelled. Lines with nothing left are not
    prefilled. Lower any figure freely; the measurement stays the ceiling on
    save.</span></div>"""
    if gridonly:
        names = ", ".join(_esc(m.get("ref")) or "&mdash;" for m in gridonly)
        html += (f'<div class="form-hint"><span class="fh-icon">&#9888;</span>'
                 f'<span><b>{names}</b> {"carries" if len(gridonly) == 1 else "carry"} '
                 f'a joint measurement grid but no BOQ lines, so '
                 f'{"it prefills" if len(gridonly) == 1 else "they prefill"} nothing. '
                 f'A grid column is a pipe size at a location, not a line of the '
                 f'schedule, and nothing maps one onto the other.</span></div>')
    return html


def _source_band_html(bill: dict) -> str:
    """
    `/ra/view` and `/ra/edit`: where this bill was raised from, or nothing.

    Read off the bill's own `source_dc_ids` / `source_ms_ids`. A bill without
    either key is a manual or pre-feature bill and gets no band — that is the
    written meaning of absent, and nothing is inferred. A challan or sheet
    deleted since is named as gone rather than silently dropped. This is a
    SCREEN band; `/ra/print` never reads it.
    """
    dc_ids = bill.get(DCB.SOURCE_KEY)
    ms_ids = bill.get(SOURCE_MS_KEY)
    if isinstance(dc_ids, list):
        dcs = STORE.get("delivery_challans") or {}
        links = ", ".join(
            (f'<a href="{url_for("challan.view_dc", id=cid)}">'
             f'{_esc(dcs[cid].get("ref")) or "&mdash;"}</a>')
            if cid in dcs else "a challan since deleted"
            for cid in (str(x or "") for x in dc_ids))
        return (f'<div class="frozen-note"><span>&#128666;</span><span><b>Raised '
                f'from delivery challans</b> {links or "&mdash;"}. No line on it '
                f'may be claimed above what they dispatched; while this bill is '
                f'not cancelled they count as billed.</span></div>')
    if isinstance(ms_ids, list):
        sheets = STORE.get("measurements") or {}
        links = ", ".join(
            (f'<a href="{url_for("measurement.view_ms", id=mid)}">'
             f'{_esc(sheets[mid].get("ref")) or "&mdash;"}</a>')
            if mid in sheets else "a sheet since deleted"
            for mid in (str(x or "") for x in ms_ids))
        return (f'<div class="frozen-note"><span>&#128207;</span><span><b>Raised '
                f'from the measurement</b> {links or "&mdash;"} &mdash; prefilled '
                f'with the unbilled remainder. The measurement is the ceiling, as '
                f'on every installation bill.</span></div>')
    return ""


def _frees_challans_html(bill: dict) -> str:
    """
    The cancel confirmation's one extra sentence on a bill raised from
    challans: cancelling frees them. Nothing is written to a challan — the
    freeing is `dcbill.bill_is_live()` reading the new status. Nothing at all
    on any other bill, so its confirmation page is unchanged.
    """
    ids = bill.get(DCB.SOURCE_KEY)
    if not isinstance(ids, list) or not ids:
        return ""
    dcs = STORE.get("delivery_challans") or {}
    refs = ", ".join(_esc(dcs[c].get("ref")) or "&mdash;" if c in dcs
                     else "a challan since deleted"
                     for c in (str(x or "") for x in ids))
    return (f"<br/><br/>It was raised from challans <b>{refs}</b>. Cancelling it "
            f"<b>frees them</b> &mdash; they can be billed again.")


def _receipts_refusal(bill: dict, done: str, doing: str) -> str:
    """
    The one sentence that refuses an action because money is filed against the
    bill. Shared by `can_delete()` and `can_cancel()` so the two cannot drift
    into describing the same fact two different ways.

    `done` / `doing` are the past participle and the gerund — "deleted" /
    "deleting it" — passed in rather than derived, because a sentence built by
    string-surgery on a verb is a sentence nobody can read in the source.
    """
    n = receipts_exist_for(str(bill.get("id") or ""))
    return (
        f"RA{bill.get('ra_no')} has {n} receipt{'' if n == 1 else 's'} recorded "
        f"against it totalling {_inr(received_against(str(bill.get('id') or '')))}, "
        f"so it cannot be {done}. Money has been received against this claim, and "
        f"{doing} would leave that payment filed against a document that no "
        f"longer stands. Remove the receipts first if they were entered in error.")


def can_edit(bill: dict) -> tuple:
    """
    (allowed, reason) — may this bill's CLAIM be edited?

    Both gates, in the order a person can act on:

    1. **Cancelled is final.** A withdrawn bill is locked, and there is no
       un-cancel anywhere in this module.
    2. **Issued is closed.** The main contractor is holding it. This is the lock
       certification used to provide as a side effect of being a status; it is
       now the status's actual job.
    3. **Mid-chain is closed** — `claim_is_frozen()`, for the separate reason
       that editing here restates every later bill's balance.
    """
    if not bill:
        return False, "That RA bill no longer exists."
    if is_cancelled(bill):
        return False, cancelled_reason(bill)
    if is_issued(bill):
        return False, (
            f"RA{bill.get('ra_no')} has been issued, so its claim can no longer "
            f"be edited. The main contractor is holding this document and its "
            f"figures must go on saying what they said when it was sent. "
            f"Correct the position in the next claim, or cancel this bill and "
            f"raise a fresh one.")
    if claim_is_frozen(bill):
        return False, frozen_reason(bill)
    return True, ""


def cancelled_reason(bill: dict) -> str:
    """Why a cancelled bill is locked, naming when and why it was withdrawn."""
    when = str(bill.get("cancelled_on") or "").strip()
    why = str(bill.get("cancel_reason") or "").strip()
    return (f"RA{bill.get('ra_no')} was cancelled"
            f"{' on ' + when if when else ''}"
            f"{' — ' + why if why else ''}. A cancelled bill is locked and "
            f"cannot be un-cancelled: the withdrawal is a fact somebody else "
            f"has been told about. Raise a new bill instead; it will take the "
            f"next number, not this one.")


def can_delete(bill: dict) -> tuple:
    """
    (allowed, reason) — may this bill be deleted?

    Four conditions, each refusing with a sentence rather than hiding a button:

    - **Never one with money receipted against it.** A receipt is keyed to the
      bill it pays, so deleting the bill orphans the payment: the money stays
      in the ledger pointing at a document that no longer exists, and it
      silently stops being counted in the balance carried onto the next bill.
      Checked first because it is the most specific fact and the one with an
      obvious remedy. It is *mostly* unreachable now that a receipt can only be
      recorded against an issued bill and an issued bill refuses deletion
      anyway — kept because a guard that depends on another guard for its
      correctness is one refactor away from being wrong.
    - **Never a cancelled one.** Cancelling is how a bill is withdrawn without
      destroying it; deleting it afterwards would throw away the record of the
      withdrawal and free the number.
    - **Never an issued one.** It has left the building. Cancel it instead —
      that is what cancel is for, and it keeps `ra_no` spent.
    - **Only the highest-numbered bill**, so removing one cannot leave a gap in
      the sequence or restate a later bill's balance.
    """
    if not bill:
        return False, "That RA bill no longer exists."
    if receipts_exist_for(str(bill.get("id") or "")):
        return False, _receipts_refusal(bill, "deleted", "deleting it")
    if is_cancelled(bill):
        return False, (
            f"RA{bill.get('ra_no')} was cancelled, so it cannot be deleted. The "
            f"cancellation is the record of what was withdrawn and why, and "
            f"RA{bill.get('ra_no')} stays spent either way — deleting it would "
            f"destroy the first and free the second.")
    if is_issued(bill):
        return False, (
            f"RA{bill.get('ra_no')} has been issued, so it cannot be deleted. "
            f"The main contractor is holding it, and a document that has gone "
            f"out is withdrawn by cancelling it — which keeps the number spent "
            f"and records why — not by removing it from our own books.")
    if claim_is_frozen(bill):
        # Rewritten 28 August 2026 for the same reason `frozen_reason()` was:
        # the refusal was correct and stopped one sentence short of useful.
        later = [int(b.get("ra_no") or 0)
                 for _rid, b in bills_of(str(bill.get("boq_id") or ""))
                 if int(b.get("ra_no") or 0) > int(bill.get("ra_no") or 0)]
        names = ", ".join(f"RA{n}" for n in sorted(later))
        return False, (
            f"Only the latest bill can be deleted, and RA{bill.get('ra_no')} is "
            f"not it — {names} "
            f"{'sits' if len(later) == 1 else 'sit'} after it. RA bills are "
            f"cumulative, so removing RA{bill.get('ra_no')} now would leave a "
            f"gap in the sequence and change every later bill's balance.\n\n"
            f"What to do instead: work forward, not back. Deal with {names} "
            f"first, newest first — cancel one that has been issued, which "
            f"keeps its number spent and records why, or delete one that is "
            f"still a draft. RA{bill.get('ra_no')} becomes the latest bill "
            f"again once nothing sits after it.")
    return True, ""


def can_issue(bill: dict) -> tuple:
    """(allowed, reason) — may this draft be issued to the main contractor?"""
    if not bill:
        return False, "That RA bill no longer exists."
    if is_cancelled(bill):
        return False, cancelled_reason(bill)
    if is_issued(bill):
        return False, (
            f"RA{bill.get('ra_no')} has already been issued"
            f"{' on ' + str(bill.get('issued_on')) if bill.get('issued_on') else ''}"
            f". Issuing it a second time would restate its date without changing "
            f"anything the main contractor holds.")
    return True, ""


def _live_merge_holding(ra_id: str):
    """
    The **live** merged document holding this bill (CC-2 **C3**), or `None`.

    ⚠ **Read straight out of `STORE`, deliberately.** `merged_ra.py` imports
    this module for the revision chain, the status predicates and the
    outstanding arithmetic, so importing it back would be a cycle at boot. This
    is the one-way trick `receipts_for()` above already uses on
    `STORE["receipts"]`, one document further along.

    ⚠ **Live only.** Cancelling a merged document is exactly how both its legs
    are released, so a cancelled row must not go on blocking them — that is
    CC-2's rule, not a convenience: *"Cancel the merged document first, which
    releases both legs."* `merged_ra.live_merge_of()` is the same question asked
    from the other side and the two must agree;
    `tests/test_merged_ra.py::test_the_two_sides_agree_on_what_a_live_merge_is`
    holds them together over every status value.
    """
    ra_id = str(ra_id or "")
    if not ra_id:
        return None
    for m in (STORE.get("merged_ras") or {}).values():
        # Unrecognised reads as live, matching `merged_ra.status_of()`: a record
        # whose status cannot be read must not silently release its two legs.
        # ⚠ **The rule moved into `_merge_is_live()` on 3 September 2026** and is
        #   not restated here, because `claimed_by_line()` is now a second reader
        #   of it and two copies would drift.
        if not _merge_is_live(m):
            continue
        if ra_id in (str(m.get("supply_ra_id") or ""),
                     str(m.get("installation_ra_id") or "")):
            return m
    return None


def can_cancel(bill: dict) -> tuple:
    """
    (allowed, reason) — may this bill be cancelled?

    A draft or an issued bill may both be cancelled. A **cancelled** one may
    not: there is no un-cancel and no re-cancel, because either would make the
    withdrawal something that could be quietly taken back.

    **A bill with receipts against it is refused**, in the same shape and for
    the same reason `can_delete()` refuses one: cancelling it would state that
    nothing is owed on a document money has already been paid against, and
    `outstanding_of()` would drop that payment's bill out of the ledger's
    arithmetic. Reverse the receipts first, deliberately.
    """
    if not bill:
        return False, "That RA bill no longer exists."
    if is_cancelled(bill):
        return False, cancelled_reason(bill)
    if receipts_exist_for(str(bill.get("id") or "")):
        return False, _receipts_refusal(bill, "cancelled", "cancelling it")

    # ⚠ **CC-2 C3's invariant, and it is enforced HERE rather than in
    #   `merged_ra.py`, because this is where cancelling happens.** *"A source
    #   bill inside a live merged document cannot be cancelled. Cancel the
    #   merged document first, which releases both legs."* Without this, a
    #   cancelled leg would leave a live tax invoice standing over a claim that
    #   claims nothing — the invoice would be for money no bill supports.
    #
    # ⚠ `STORE["merged_ras"]` is read DIRECTLY and `merged_ra.py` is not
    #   imported. That module imports this one, so the arrow runs one way and
    #   this is the same one-way trick `ra.py` already uses for receipts and
    #   `boq.py` uses for bills. `tests/test_import_directions.py` holds it.
    held = _live_merge_holding(str(bill.get("id") or ""))
    if held is not None:
        return False, (
            f"RA{int(bill.get('ra_no') or 0)} is inside live merged document "
            f"{held.get('tax_invoice_ref')}, which has raised a tax invoice over "
            f"it. Cancel that document first — doing so releases both of its "
            f"bills, and this one can then be cancelled on its own.")

    return True, ""


def set_merge_of(bill: dict):
    """
    The LIVE merged tax invoice of the Supply + Installation SET this bill is
    a leg of, or `None` (31 Oct 2026, Part D).

    A set is three documents raised by one action at `/raboth/create` and
    stamped with one `RAISED_AS_BOTH` id. ⚠ **A leg of a set is never
    cancelled alone**: `/ra/cancel/<leg>` sends the operator to the merged
    document's own cancel, which withdraws all three with one reason — and a
    POST to cancel the leg alone is refused there by `can_cancel()` (the live
    merge holds it), so there is no path that cancels one leg of a pair.
    A merge ASSEMBLED by hand carries no set id and is not this.
    """
    sid = set_of(bill)
    if not sid:
        return None
    held = _live_merge_holding(str((bill or {}).get("id") or ""))
    if held is not None and set_of(held) == sid:
        return held
    return None


def can_receipt(bill: dict) -> tuple:
    """
    (allowed, reason) — may money be recorded against this bill?

    **Only against an ISSUED one.** A draft has not been sent to anybody, so
    there is nothing it could have been paid against; recording money against
    one would be filing a real payment under a document that does not yet
    exist, and the payment would then block the draft's own deletion. A
    cancelled bill has been withdrawn and owes nothing.

    It lives HERE rather than in `receipt.py` for the same import-direction
    reason `RECEIPT_MODES` does: `receipt.py ──► ra.py` and never the reverse,
    and `/ra/view` renders the control that states this rule beside the button
    it disables. One rule, one place, both sides of the arrow.
    """
    if not bill:
        return False, "That RA bill no longer exists."
    if is_cancelled(bill):
        return False, (
            f"RA{bill.get('ra_no')} was cancelled, so no payment can be "
            f"recorded against it. A withdrawn claim is owed nothing. If money "
            f"did arrive, it belongs against whichever bill replaced this one.")
    if not is_issued(bill):
        return False, (
            f"RA{bill.get('ra_no')} is still a draft, so no payment can be "
            f"recorded against it — it has not been sent to the main "
            f"contractor, so there is nothing for him to have paid. Issue it "
            f"first, then record the receipt.")
    return True, ""


def apply_issue(bill: dict, on: str = "") -> dict:
    """
    Mark a bill issued. Writes `status` and `issued_on` and **nothing else** —
    no figure on the bill moves, which is what makes "issuing does not restate a
    claim" true by construction rather than by a check.
    """
    bill["status"] = "issued"
    bill["issued_on"] = str(on or "").strip() or _date.today().isoformat()
    return bill


def apply_cancel(bill: dict, reason: str, on: str = "") -> dict:
    """
    Withdraw a bill. Writes `status`, `cancelled_on` and `cancel_reason`, and
    **nothing else** — every claimed figure stays exactly as issued.

    The bill is not emptied and its quantities are not zeroed. A cancelled bill
    still prints, carrying its CANCELLED overprint, because it is the record of
    what was withdrawn; what changes is that `claimed_by_line()` stops counting
    it and `outstanding_of()` reports nil against it.
    """
    bill["status"] = "cancelled"
    bill["cancelled_on"] = str(on or "").strip() or _date.today().isoformat()
    bill["cancel_reason"] = str(reason or "").strip()
    return bill


# =============================================================================
# THE RA ENTRY FORM — stylesheet
# =============================================================================
#
# A plain string, not an f-string, so its CSS braces are written once. Layered
# after BASE_STYLES + QUOTATION_STYLES, which carry the page furniture and the
# form widgets, so this sheet only holds what is genuinely new: the claim grid.
#
# ⚠ There is no print sheet here. The printed RA bill is step 4, and nothing in
#   this file should grow one — a claim grid tuned for entry is not a document.
RA_STYLES = """
<style>
  .ra-meta {
    display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr));
    gap:.9rem; margin-bottom:1rem;
  }
  .ra-fact { background:var(--bg); border:1px solid var(--border);
             border-radius:8px; padding:.55rem .7rem; }
  .ra-fact b { display:block; font-size:.66rem; text-transform:uppercase;
               letter-spacing:.06em; color:var(--muted); font-weight:700; }
  .ra-fact span { font-size:.86rem; font-weight:600; color:var(--navy); }

  /* The claim grid. Fixed layout: 87 rows must not reflow as the operator
     types, or the row under the cursor moves. */
  .cl-wrap { overflow-x:auto; border:1px solid var(--border); border-radius:10px; }
  table.claims { width:100%; border-collapse:collapse; font-size:.78rem;
                 table-layout:fixed; min-width:920px; }
  table.claims th {
    background:var(--bg); text-align:left; font-size:.66rem; font-weight:700;
    text-transform:uppercase; letter-spacing:.05em; color:var(--muted);
    padding:.5rem .55rem; border-bottom:1px solid var(--border);
    position:sticky; top:0; z-index:5;
  }
  table.claims td { padding:.4rem .55rem; border-bottom:1px solid #eef2f7;
                    vertical-align:middle; }
  table.claims tr:hover td { background:#f8fafc; }
  .cl-no    { width:70px;  font-weight:700; color:var(--navy); }

  /* The description column of a CLAIM ENTRY table.
     **Deliberately not nowrap-with-ellipsis.** The operator is holding a paper
     measurement sheet and matching a row on it to a row here. Hover-to-reveal
     fails on a touch screen, and fails again when the two documents are being
     read side by side — which is the only way this form is ever used. Once the
     specification families fold, the visible rows are few enough to afford two
     lines each, so child lines wrap and only the parent header is clamped. */
  .cl-desc  { min-width:180px; max-width:280px; }
  .cl-desc .cl-clamp {
    display:-webkit-box; -webkit-box-orient:vertical;
    -webkit-line-clamp:2; line-clamp:2;
    overflow:hidden; line-height:1.35; max-height:2.7em;
  }
  /* The parent header row IS clamped to one line — it carries a specification
     paragraph of up to ~1400 characters, and a paragraph is not a table row.
     Same treatment boq.py's summary row gives it, same class name. */
  .ls-desc  { display:block; overflow:hidden; text-overflow:ellipsis;
              white-space:nowrap; }
  .cl-unit  { width:62px;  color:var(--muted); }
  .cl-num   { width:88px;  text-align:right; font-variant-numeric:tabular-nums; }
  .cl-in    { width:104px; }
  .cl-in input {
    width:100%; padding:.3rem .4rem; font-size:.78rem; text-align:right;
    border:1px solid var(--border); border-radius:6px;
    font-variant-numeric:tabular-nums;
  }
  .cl-in input:focus { outline:2px solid var(--navy); outline-offset:-1px; }
  .cl-amt { width:110px; text-align:right; font-weight:700; color:var(--navy);
            font-variant-numeric:tabular-nums; }

  /* A line with nothing left to claim. Shown, never hidden: a line that is
     exhausted is the state most likely to be mis-claimed, so hiding it hides
     exactly the fact the operator needs. */
  tr.cl-done td { background:#fafafa; color:var(--muted); }
  tr.cl-done .cl-no { color:var(--muted); }
  .cl-bal-0 { color:#b45309; font-weight:700; }

  /* A specification header — context, never claimable, and the fold point.
     ────────────────────────────────────────────────────────────────────────
     The family tree, ported from boq.py's line editor: the same `.ls-row`
     affordances (`cursor:pointer; user-select:none`), the same `is-spec` /
     `is-child` class names, the same chevron, the same `spec · N items` tag,
     and the same collapsed-on-arrival behaviour. Item 4 shut takes 4.1–4.8
     with it, because that is how the schedule reads on paper — 40 of the
     Sify BOQ's 97 rows are children of one of its 10 headers.

     ONE difference from boq.py, in MECHANISM only, and it is forced rather
     than chosen: boq.py re-renders from a browser-side model and simply does
     not emit a folded child, but this grid is server-rendered and every row
     carries the two <input>s that make up the POST body. So a folded row is
     HIDDEN, never removed. Collapsing must not be able to change what saves. */
  tr.cl-head td { background:#f1f5f9; font-weight:700; color:var(--navy); }
  tr.cl-head { cursor:pointer; user-select:none; }
  tr.cl-head:hover td { background:#e2e8f0; }
  tr.cl-head.is-spec .cl-no { border-left:3px solid var(--navy); }
  tr.cl-line.is-child .cl-no { padding-left:1.6rem; }
  .ls-chev { display:inline-block; width:12px; color:var(--muted);
             font-size:.7rem; }
  .ls-tag  { float:right; font-size:.72rem; color:var(--navy);
             font-weight:600; white-space:nowrap; padding-left:.8rem; }

  /* Expand-all / collapse-all. boq.py hangs these off its sticky jump bar;
     this grid has no sections to jump between, so they stand alone. */
  .cl-tools { display:flex; align-items:center; gap:.6rem; flex-wrap:wrap;
              margin:0 0 .5rem; font-size:.75rem; color:var(--muted); }
  .cl-tools .sp { flex:1 1 auto; }

  .cl-over input { border-color:var(--brand); background:#fef2f2; }
  .cl-warn input { border-color:var(--saffron); background:#fffbeb; }

  .ra-foot {
    display:flex; justify-content:flex-end; gap:2rem; align-items:baseline;
    padding:.8rem 1rem; background:var(--bg); border:1px solid var(--border);
    border-top:0; border-radius:0 0 10px 10px;
  }
  .ra-foot b { font-size:.7rem; text-transform:uppercase; letter-spacing:.06em;
               color:var(--muted); }
  .ra-tot { font-size:1.15rem; font-weight:800; color:var(--navy);
            font-variant-numeric:tabular-nums; }

  .ded-empty { font-size:.78rem; color:var(--muted); font-style:italic;
               padding:.6rem .8rem; background:var(--bg);
               border:1px dashed var(--border); border-radius:8px; }

  .frozen-note {
    display:flex; gap:.55rem; align-items:flex-start; background:#eff6ff;
    border:1px solid #bfdbfe; border-left:3px solid var(--navy);
    border-radius:8px; padding:.6rem .8rem; margin-bottom:1rem;
    font-size:.78rem; line-height:1.5; color:#1e3a8a;
  }
  .del-box { border:1px solid #fecaca; background:#fef2f2; border-radius:10px;
             padding:1rem 1.1rem; margin-bottom:1.2rem; }
  .del-box h2 { margin:0 0 .5rem; font-size:1rem; color:var(--brand); }
  .del-line { font-size:.82rem; line-height:1.6; }
</style>
"""


# =============================================================================
# THE PRINTED BILL — the sheet's own layer
# =============================================================================
#
# `/ra/print` renders on the shared A4 sheet (`docsheet.py`), so this stylesheet
# layers *after* it and introduces **no new font, no new type size and no new
# border weight** — it uses only the `--fs-*` and `--rule-*` `VIEW_DOC_STYLES`
# already defines. That is the same restraint `PROFORMA_STYLES`,
# `INVOICE_STYLES` and `PURCHASE_STYLES` hold to, and it is the reason the four
# documents read as one office's paperwork.
#
# It replaced a page that broke every one of those rules: a `.doc-paper` card in
# Inter over a slate palette, its own border weights, its own table, and a
# `.doc-header` rule that silently overrode `VIEW_DOC_STYLES`' class of the same
# name.

# The columns. Deliberately the SAME EIGHT-COLUMN GEOMETRY as the tax invoice
# and the purchase order, so `docsheet.sum_row()` and `total_row()` line up
# against it and the three sheets have the same rhythm. Only two labels differ,
# and both differ because this document says something the others do not:
# "Item No" is the BOQ's display label (never a key — DOMAIN.md §2.2), and the
# quantity is *this bill's* claim rather than a quantity supplied.
RA_COLUMNS = (("c-sno", "S.No"), ("c-partno", "Item No"),
              ("c-desc", "Description of Work Executed"), ("c-hsn", "HSN/SAC"),
              ("c-qty", "Claim Qty"), ("c-unit", "Unit"),
              ("c-price", "Rate"), ("c-total", "Amount"))

RA_DOC_STYLES = """
<style>
  .quotation-doc.ra-doc { position:relative; }
  .quotation-doc .doc-sub-ra {
    text-align:center; font-size:var(--fs-sm); color:var(--doc-soft);
    padding-bottom:2mm;
  }

""" + DS.LIFECYCLE_CSS + """
  /* The carried-balance memo. Framed OUTSIDE `.doc-box`, deliberately: it is a
     statement about earlier bills, not a charge on this one, and it must not
     read as part of the tax computation it sits under. */
  .quotation-doc .memo-box {
    border:var(--rule-box); margin-top:5mm;
    print-color-adjust:exact; -webkit-print-color-adjust:exact;
  }
  .quotation-doc .memo-row {
    display:flex; justify-content:space-between; gap:6mm;
    padding:2px 6px; border-bottom:var(--rule-hair);
  }
  .quotation-doc .memo-row.memo-due { font-weight:700; border-bottom:none; }
  .quotation-doc .memo-amt { font-variant-numeric:tabular-nums; font-weight:700; }
  .quotation-doc .memo-note {
    padding:2px 6px; border-top:var(--rule); color:var(--doc-soft);
    font-size:var(--fs-xs);
  }
</style>
"""


# =============================================================================
# PAGE HELPER
# =============================================================================
#
# `render_template_string` is deliberately absent. Values are pre-interpolated
# by Python and never passed as Jinja context, so a second parse would only
# execute `{{ }}` that arrived in user input — pure downside (ABOUT.md §7.9d).
# This module was written after that was settled and never had one.

def _page(html: str) -> str:
    """A finished page. Deliberately not Jinja-rendered."""
    return html


def _esc(v) -> str:
    return P.esc("" if v is None else str(v))


def _qty(v) -> str:
    return BQ._fmt_qty(v)


# =============================================================================
# THE LINE EDITOR — a smaller model than the BOQ's, on purpose
# =============================================================================
#
# `boq._BOQ_JS` is built around sections, areas, the spec picker and escalation.
# An RA form is a different animal: **the line set is FIXED**. It comes from the
# approved BOQ and the user must not be able to add to it, remove from it or
# reorder it. What they enter is one quantity and one rate per line.
#
# So this reuses the *contract* rather than the code — a JSON model posted in a
# hidden field, stripped and rebuilt server-side by named keys — and not the
# editor itself. Dragging the spec picker into a form that must refuse to pick
# anything would be the wrong kind of reuse.
#
# The model carries `line_id` and nothing else identifying: no item number, no
# description, no position. The server resolves the id against the approved BOQ
# and snapshots the item number itself, so a posted label cannot disagree with
# the schedule and cannot be spoofed.
#
# A **raw** string, unlike `boq._BOQ_JS`, because `money()` carries a regex with
# `\B` and `\d` in it. In a normal triple-quoted string Python reads those as
# invalid escapes (a SyntaxWarning today, an error later) and hands JavaScript
# something it did not write. Raw is the fix; there is nothing here that wants
# Python-level escape processing.
_RA_JS = r"""
<script>
function el(id) { return document.getElementById(id); }
function num(v) { var n = parseFloat(String(v).replace(/,/g, '')); return isNaN(n) ? 0 : n; }

function money(n) {
  var s = (Math.round(n * 100) / 100).toFixed(2), p = s.split('.');
  var x = p[0], last3 = x.slice(-3), rest = x.slice(0, -3);
  if (rest) last3 = ',' + last3;
  return rest.replace(/\B(?=(\d{2})+(?!\d))/g, ',') + last3 + '.' + p[1];
}

/* Recompute one row, then the bill. Called on every keystroke, which is what
   makes the over-claim visible while it is being typed rather than on save. */
function recalc(lid) {
  var q = el('q_' + lid), r = el('r_' + lid);
  if (!q || !r) return;
  var qty = num(q.value), rate = num(r.value);

  var amt = el('a_' + lid);
  if (amt) amt.textContent = money(qty * rate);

  var row = el('row_' + lid);
  var approved = num(row.getAttribute('data-approved'));
  var prev     = num(row.getAttribute('data-prev'));
  var appRate  = num(row.getAttribute('data-rate'));

  /* The over-claim is on the CUMULATIVE quantity, never on this bill alone.
     A per-bill check would pass nine times and still end 9% over. */
  var over = (prev + qty) - approved > 1e-6;
  q.parentNode.className = 'cl-in' + (over ? ' cl-over' : '');

  /* Rate divergence WARNS and never blocks — rates legitimately move on
     approved variations, and ten cells of the client's own annexure do. */
  var varies = qty > 0 && Math.abs(rate - appRate) > 0.005;
  r.parentNode.className = 'cl-in' + (varies ? ' cl-warn' : '');

  var bal = el('b_' + lid);
  if (bal) {
    var left = approved - prev - qty;
    bal.textContent = money(left);
    bal.className = 'cl-num' + (left <= 1e-6 ? ' cl-bal-0' : '');
  }
  total();
}

function total() {
  var t = 0, n = 0, over = 0;
  for (var i = 0; i < LINE_IDS.length; i++) {
    var lid = LINE_IDS[i];
    var q = el('q_' + lid), r = el('r_' + lid);
    if (!q) continue;
    var qty = num(q.value);
    if (qty > 0) { n++; t += qty * num(r.value); }
    var row = el('row_' + lid);
    if (qty > 0 && (num(row.getAttribute('data-prev')) + qty)
                   - num(row.getAttribute('data-approved')) > 1e-6) over++;
  }
  el('ra-total').textContent = money(t);
  el('ra-count').textContent = n + (n === 1 ? ' line' : ' lines');
  var w = el('ra-over');
  if (w) {
    w.style.display = over ? '' : 'none';
    w.textContent = over + (over === 1 ? ' line is' : ' lines are')
                  + ' over the approved quantity and will be refused on save.';
  }
}

/* ── The specification family tree ──────────────────────────────────────
   Ported from boq.py: a closed header folds its family away with it, item 4
   shut takes 4.1-4.8 with it, and everything arrives shut.

   Open/closed state lives on the HEADER ROW, keyed by its line_id — never in
   a map keyed by row index. That is the desync boq.py's `_open` was moved
   onto the line to avoid, and a claim grid is exactly where it would bite,
   because two rows in one section can share an item number.

   `FAMILIES` is computed server-side for the same reason `_duplicate_items()`
   is: on this form the line set is fixed and cannot be edited.

   A folded row is HIDDEN, not removed. Every <input> stays in the document
   and therefore in the POST body, open or shut — `saveJSON()` below reads
   values and never visibility, and there is a test that fires these toggles
   against the rendered page and diffs the payload. */

function isFamilyOpen(hlid) {
  var head = el('head_' + hlid);
  return !!(head && head.getAttribute('data-open') === '1');
}

function setFamily(hlid, open) {
  var head = el('head_' + hlid);
  if (!head) return;
  head.setAttribute('data-open', open ? '1' : '0');
  var chev = el('chev_' + hlid);
  if (chev) chev.textContent = open ? '▾' : '▸';
  var kids = FAMILIES[hlid] || [];
  for (var i = 0; i < kids.length; i++) {
    var row = el('row_' + kids[i]);
    if (row) row.style.display = open ? '' : 'none';
  }
}

function toggleFamily(hlid) { setFamily(hlid, !isFamilyOpen(hlid)); }

function setAllFamilies(open) {
  for (var hlid in FAMILIES) {
    if (Object.prototype.hasOwnProperty.call(FAMILIES, hlid)) {
      setFamily(hlid, open);
    }
  }
}

function expandAll()   { setAllFamilies(true); }
function collapseAll() { setAllFamilies(false); }

/* Only lines with a quantity are posted. Sparse storage: an untouched line
   must not assert a claim of zero it never made. The server drops zeros too —
   this is a courtesy to the wire, not the rule.

   Note what this does NOT consult: whether a row is visible. A folded family
   posts exactly what an open one does. */
function saveJSON() {
  var lines = [];
  for (var i = 0; i < LINE_IDS.length; i++) {
    var lid = LINE_IDS[i];
    var q = el('q_' + lid);
    if (!q || num(q.value) <= 0) continue;
    lines.push({line_id: lid, qty: q.value, rate: (el('r_' + lid) || {}).value || ''});
  }
  el('ra_json').value = JSON.stringify({lines: lines});
  return true;
}

total();
</script>
"""


# =============================================================================
# FORM FRAGMENTS
# =============================================================================

def _duplicate_items(boq: dict) -> list:
    """
    Item numbers appearing more than once in one section of this BOQ.

    The same band the BOQ form carries, and it belongs here for the same
    reason: the operator will see two rows both labelled 17 in section A and
    needs to be told they are separate items, guarded separately, and that
    picking either one is unambiguous to the system.

    Computed server-side rather than in JS, because on this form the line set
    is fixed — it comes from the approved BOQ and cannot be edited here.
    """
    seen, dupes = {}, []
    for li in boq.get("line_items") or []:
        if li.get("is_header"):
            continue
        key = (str(li.get("section") or ""), BQ._item_no(li.get("item_no")))
        if not key[1]:
            continue
        seen[key] = seen.get(key, 0) + 1
        if seen[key] == 2:
            dupes.append(key)
    return dupes


def _dup_band(boq: dict) -> str:
    dupes = _duplicate_items(boq)
    if not dupes:
        return ""
    listed = ", ".join(
        f'{_esc(ino)} <span class="fh-sec">(section {_esc(sec)})</span>'
        for sec, ino in dupes)
    plural = "" if len(dupes) == 1 else "s"
    return f"""
    <div class="form-hint">
      <span class="fh-icon">&#9888;</span>
      <span><b>Repeated item number{plural}:</b> {listed}. Two lines in this
      schedule share a number, so they look alike on a measurement sheet.
      <b>They are separate items here</b> &mdash; each is tracked and guarded
      against its own approved quantity, and entering a quantity against one
      cannot touch the other.</span>
    </div>"""


def _trunc(s: str, n: int = 96) -> str:
    s = " ".join(str(s or "").split())
    return s[:n-1] + "…" if len(s) > n else s


def _families(boq: dict) -> dict:
    """
    `{header_line_id: [child_line_id, ...]}` for this BOQ's specification
    families — boq.py's `childrenOf()`, computed here instead of in JS.

    Server-side for the same reason `_duplicate_items()` is: on this form the
    line set is fixed. It comes from the approved BOQ and nothing on the page
    can add to it, remove from it or reorder it, so there is no state for the
    browser to keep and nothing for it to recompute.

    The match is boq.py's — **`boq.header_of()`, THE parent rule: same
    section, and `parent_item_no` equal to the header's `item_no`, the nearest
    one above on a repeated number.** Section is part of the key because item
    numbers restart per section (ABOUT.md §3), so item 4 in A and item 4 in B
    are different headers and 4.1 in B must not fold under A's. (Until 30
    September 2026 this was its own `(section, item_no)` dict, which kept the
    LAST of two headers sharing a number and folded both families under it.)
    """
    lines = boq.get("line_items") or []
    out = {}
    for li in lines:
        if not li.get("is_header"):
            continue
        item = BQ._item_no(li.get("item_no"))
        lid = BQ._line_id(li.get("line_id"))
        if item and lid:
            out[lid] = []

    for i, h in BQ.header_of(lines).items():
        if lines[i].get("is_header"):
            continue
        lid = BQ._line_id(lines[i].get("line_id"))
        hlid = BQ._line_id(lines[h].get("line_id"))
        if lid and hlid in out:
            out[hlid].append(lid)
    return out


def _claim_rows(boq: dict, leg: str, prev: dict, entered: dict) -> str:
    """
    Every line of the approved BOQ, in BOQ order, as claim-grid rows.

    **All of them, never a shortlist.** The operator works from a site
    measurement sheet against item numbers, not from a filtered view, and
    hiding an exhausted line hides the fact that it is exhausted — which is the
    state most likely to be mis-claimed. A line with nothing left is shown
    greyed with its balance called out, not removed.

    Specification headers are rendered as context and carry no inputs: a header
    holds the clause and no quantity, so there is nothing to claim against it.
    They are also the **fold point** — see `RA_STYLES` and `_RA_JS`. A family
    arrives collapsed, and opens on arrival only when one of its children
    already carries a figure: that is boq.py's "a rejected POST forces the
    offending line open" contract, and it is also what makes `/ra/edit` show
    the lines the bill actually claimed rather than a wall of shut headers.

    **Folded is hidden, never dropped.** Every row of the approved BOQ is in
    the document whatever is open, so the POST body does not depend on what the
    operator happened to have expanded.
    """
    rates = approved_rates(str(boq.get("id") or ""))
    no_rate = no_rate_lines("", leg, rates)
    families = _families(boq)
    child_of = {kid: hlid for hlid, kids in families.items() for kid in kids}
    open_family = {hlid for hlid, kids in families.items()
                   if any(BQ._num((entered.get(k) or {}).get("qty"), 0.0) > 0
                          for k in kids)}
    out = []

    for li in boq.get("line_items") or []:
        item = _esc(BQ._item_no(li.get("item_no")))
        raw_desc = str(li.get("description") or "")

        if li.get("is_header"):
            # One line only: this is a specification paragraph, and the fold is
            # what makes the schedule scannable. The whole text stays in `title`.
            desc_truncated = _esc(_trunc(raw_desc, 96))
            hlid = BQ._line_id(li.get("line_id"))
            kids = families.get(hlid) or []
            is_open = hlid in open_family
            tag = (f'<span class="ls-tag">spec &middot; {len(kids)} '
                   f'item{"" if len(kids) == 1 else "s"}</span>') if kids else \
                  '<span class="ls-tag">spec</span>'
            # A header with no family is not a fold point — no chevron, no
            # click target, nothing to promise the operator that never happens.
            click = f' id="head_{hlid}" data-open="{"1" if is_open else "0"}"' \
                    f' onclick="toggleFamily(\'{hlid}\')"' if kids and hlid else ""
            chev = (f'<span class="ls-chev" id="chev_{hlid}">'
                    f'{"&#9662;" if is_open else "&#9656;"}</span>') if kids and hlid else ""
            out.append(
                f'<tr class="cl-head is-spec"{click}>'
                f'<td class="cl-no">{chev}{item}</td>'
                f'<td colspan="8">{tag}'
                f'<span class="ls-desc" title="{_esc(raw_desc)}">{desc_truncated}</span>'
                f'</td></tr>')
            continue

        lid = BQ._line_id(li.get("line_id"))
        if not lid:
            continue

        parent_lid = child_of.get(lid)
        child_cls = " is-child" if parent_lid else ""
        hide = (' style="display:none;"'
                if parent_lid and parent_lid not in open_family else "")

        approved = float(li.get("total_qty") or 0.0)
        claimed = float(prev.get((lid, leg), 0.0))
        balance = approved - claimed

        # A6 (6 October 2026): NO rate on this leg — greyed, with the reason,
        # and no input, so nothing about it is posted. It stays in the grid,
        # for the reason every line does: the operator works down a sheet.
        if lid in no_rate:
            out.append(f"""
        <tr class="cl-line{child_cls} cl-done cl-norate" id="row_{lid}"{hide}>
          <td class="cl-no">{item}</td>
          <td class="cl-desc"><span class="cl-clamp" title="{_esc(raw_desc)}">{_esc(" ".join(raw_desc.split()))}</span></td>
          <td class="cl-unit">{_esc(li.get("unit") or "")}</td>
          <td class="cl-num">{_qty(approved)}</td>
          <td class="cl-num">{_qty(claimed)}</td>
          <td class="cl-num">{_qty(balance)}</td>
          <td class="cl-norate-msg" colspan="3" style="font-style:italic;">{_esc(NO_RATE_MESSAGE)}</td>
        </tr>""")
            continue

        app_rate = float(rates.get((lid, leg)) or 0.0)

        row = entered.get(lid) or {}
        q_val = _esc(row.get("qty", ""))
        r_val = _esc(row.get("rate", "")) if "rate" in row else (
            f"{app_rate:g}" if app_rate else "")
        amt = BQ._num(row.get("qty"), 0.0) * BQ._num(r_val, 0.0)

        # A fourth and fifth copy of the tolerance lived here as bare `1e-6`
        # literals until 9 September 2026 — found by the AST sweep in
        # `tests/test_qty_float_precision.py`, not by the pass that went looking
        # for the other three. These two only choose a CSS class, so the stakes
        # are a greyed-out row rather than a refusal; they are converted anyway,
        # because "the ones that matter use the constant" is how three copies
        # became five.
        done = " cl-done" if balance <= _QTY_EPSILON else ""
        bal_cls = "cl-num cl-bal-0" if balance <= _QTY_EPSILON else "cl-num"

        out.append(f"""
        <tr class="cl-line{child_cls}{done}" id="row_{lid}"{hide}
            data-approved="{approved:g}" data-prev="{claimed:g}" data-rate="{app_rate:g}">
          <td class="cl-no">{item}</td>
          <td class="cl-desc"><span class="cl-clamp" title="{_esc(raw_desc)}">{_esc(" ".join(raw_desc.split()))}</span></td>
          <td class="cl-unit">{_esc(li.get("unit") or "")}</td>
          <td class="cl-num">{_qty(approved)}</td>
          <td class="cl-num">{_qty(claimed)}</td>
          <td class="{bal_cls}" id="b_{lid}">{_qty(balance)}</td>
          <td class="cl-in"><input type="text" inputmode="decimal" id="q_{lid}"
              value="{q_val}" oninput="recalc('{lid}')" aria-label="Claim quantity"/></td>
          <td class="cl-in"><input type="text" inputmode="decimal" id="r_{lid}"
              value="{r_val}" oninput="recalc('{lid}')" aria-label="Rate"/></td>
          <td class="cl-amt" id="a_{lid}">{_inr(amt)}</td>
        </tr>""")

    return "".join(out)


def _claim_ids(boq: dict) -> str:
    ids = [BQ._line_id(li.get("line_id")) for li in boq.get("line_items") or []
           if not li.get("is_header") and BQ._line_id(li.get("line_id"))]
    return json.dumps(ids)


def _family_tools(boq: dict) -> str:
    """The expand-all / collapse-all bar, or nothing when there is no family."""
    families = {h: k for h, k in _families(boq).items() if k}
    if not families:
        return ""
    n = len(families)
    rows = sum(len(k) for k in families.values())
    return f"""
      <div class="cl-tools">
        <span>{n} specification famil{"y" if n == 1 else "ies"} &middot;
        {rows} line{"" if rows == 1 else "s"} folded under {"it" if n == 1 else "them"}.
        Every line is still on the page and still saves &mdash; folding only hides it.</span>
        <span class="sp"></span>
        <button type="button" class="btn-row" onclick="expandAll()">Expand all</button>
        <button type="button" class="btn-row" onclick="collapseAll()">Collapse all</button>
      </div>"""


def _deductions_block(bill: dict = None) -> str:
    """
    The bill-level deductions list — rendered, and empty, exactly as designed.

    It exists from day one because retention, mobilisation-advance recovery and
    cess all fit one shape, and retrofitting a deduction block after the print
    format exists means every issued document was produced by a renderer with
    nowhere to put it. The entry UI is not part of this step.
    """
    rows = (bill or {}).get("deductions") or []
    if not rows:
        return ('<div class="ded-empty">No deductions on this bill. '
                'Retention, mobilisation-advance recovery and cess will be '
                'entered here.</div>')
    body = "".join(
        f'<tr><td>{_esc(d.get("label"))}</td>'
        f'<td class="cl-amt">{_inr(d.get("amount") or 0.0)}</td></tr>'
        for d in rows)
    return f'<table class="claims"><tbody>{body}</tbody></table>'


# =============================================================================
# ROUTES
# =============================================================================

def _chain_key(boq_id: str) -> str:
    """The id the RA-number ledger files a chain under — its root BOQ's."""
    return str(BQ.chain_root(boq_id).get("id") or boq_id or "")


def _ra_may_set_number() -> bool:
    """May this user type a document number? (`docnum.override`)"""
    import auth
    return auth.has_perm("docnum.override")


def _ra_auth():
    """`auth`, reached in a function body as this module always reaches it."""
    import auth
    return auth


def _ra_may_renumber() -> bool:
    """
    May this user change an EXISTING bill's RA number? (27 Nov 2026, §0
    ninety-third block.) The same permission as editing the bill, `ra.edit`,
    which is the permission `/ra/edit/<id>` is gated by.
    """
    import auth
    return auth.has_perm("ra.edit")


def _apply_renumber(bill: dict, old: int, new: int) -> None:
    """
    Move a bill to RA`new` and append `{old, new, by, at}` to its
    `ra_no_history` (tinum's kind "ra", the 17 Nov 2026 tax invoice number
    pattern). ⚠ **The number and the history ONLY.** No claim row, no
    `prev_qty`, no `prev_balance`, no total on this or any other bill is
    touched: those are snapshots, and `claimed_drift()` / `prev_balance_drift()`
    are how a difference the new order creates is shown instead.
    """
    bill["ra_no"] = int(new)
    DN.note_ra_no(_chain_key(str(bill.get("boq_id") or "")), new)
    TN.record_change(bill, f"RA{int(old)}", f"RA{int(new)}",
                     str((_ra_auth().current_user() or {}).get("id") or ""),
                     kind="ra")


def _renumber_form(bill: dict, locked_why: str):
    """
    `/ra/edit/<id>` for a live bill whose CLAIM is locked (issued, or a later
    bill exists, or the approval gate refuses it): the RA number alone.
    """
    rid = str(bill.get("id") or "")
    boq_id = str(bill.get("boq_id") or "")
    own = int(bill.get("ra_no") or 0)
    error, typed = "", ""
    if request.method == "POST":
        typed = request.form.get("ra_no_typed") or ""
        new, error = DN.validate_ra_no(ra_nos_in_use(boq_id, exclude_ra_id=rid),
                                       typed, own, _ra_may_renumber())
        if not error and DN.ra_no_taken(ra_nos_in_use(boq_id, exclude_ra_id=rid), new):
            error = DN.RA_NO_TAKEN.format(n=new)
        if not error:
            if new == own:
                return redirect(url_for("ra.view_ra", id=rid, type="success",
                                        msg=f"RA{own}: number unchanged."))
            _apply_renumber(bill, own, new)
            return redirect(url_for("ra.view_ra", id=rid, type="success",
                                    msg=f"RA{own} is now RA{new}. Its figures are unchanged."))
    return _shell(f"RA{own} number", f"""
  <div class="page-top">
    <h1>RA{own} <span>&middot; RA number</span></h1>
    <a href="{url_for('ra.view_ra', id=rid)}" class="btn btn-ghost">&#8592; Back</a>
  </div>
  {_alert(error)}
  <div class="frozen-note"><span>&#128274;</span><span>{_esc(locked_why)}</span></div>
  {DN.NUMBER_STYLES}
  <form method="POST" action="{url_for('ra.edit_ra', id=rid)}">
    <div class="form-section">
      <div class="form-group" style="max-width:16rem;margin:.6rem 0;">
        <label for="ra_no_typed">RA No.</label>
        {DN.ra_no_field(own, may_override=_ra_may_renumber(), typed=typed)}
      </div>
      <p style="font-size:.8rem;color:var(--muted);margin:.4rem 0 0;">
        Only the number changes. The claim, the figures and the previous
        balance this bill was saved with stay exactly as they are, on this
        bill and on every other. The change is recorded on the bill.</p>
    </div>
    <button type="submit" class="btn">Save RA number</button>
  </form>""")


def _in_live_merge(bill) -> bool:
    """
    Is this bill a leg of a LIVE merged RA? (17 Nov 2026, §0 seventy-ninth
    block.) Such a leg carries no statutory serial of its own — the merged
    document carries the one number — so it is never offered the Tally box.
    `STORE["merged_ras"]` read directly: `merged_ra.py` imports this module.
    """
    rid = str((bill or {}).get("id") or "")
    for doc in (STORE.get("merged_ras") or {}).values():
        if rid and rid in (str(doc.get("supply_ra_id") or ""),
                           str(doc.get("installation_ra_id") or "")):
            if str(doc.get("status") or "").strip().lower() != "cancelled":
                return True
    return False


def _ti_box(value: str = "", bill=None) -> str:
    """The Tally tax invoice number box, or "" on a leg of a live merge."""
    if bill is not None and _in_live_merge(bill):
        return ""
    return TN.field_html(value, may=_ra_auth().may_type_ti_number(),
                         hint=("The number Tally Prime gave. Leave blank on a new "
                               "bill to take the next automatic number. A number "
                               "already on another live tax invoice is refused.")
                         if bill is None else "")


def _ra_editlog():
    """`editlog`, the leaf (31 Oct 2026)."""
    import editlog
    return editlog


def _shell(title: str, body: str) -> str:
    return _page(f"""<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title(title)}</title>{B.HEAD_ICON}
  {BASE_STYLES}{QUOTATION_STYLES}{BQ.BOQ_STYLES}{RA_STYLES}
</head>
<body>
{_nav()}
<main>
{body}
</main>
</body></html>""")


def _alert(msg: str, kind: str = "error") -> str:
    """
    A banner. **Escapes its own message — every caller passes plain text.**

    Escaping here rather than at each call site is deliberate: the messages
    this renders are built from BOQ data. `overclaim_message()` interpolates an
    item number, and an item number is a free-text field somebody types on the
    BOQ form — so `<script>` in a line's item number reaches this banner. It
    did, until this escaped.

    That makes this the one choke point, and it is why no caller may pass HTML
    through it. `_flash()` passes the raw query parameter for the same reason.
    """
    return f'<div class="alert {_esc(kind)}">{_esc(msg)}</div>' if msg else ""


def _flash() -> str:
    """A redirect's ?msg=&type= banner. Raw — `_alert()` does the escaping."""
    msg = (request.args.get("msg") or "").strip()
    if not msg:
        return ""
    kind = "success" if request.args.get("type") == "success" else "error"
    return _alert(msg, kind)


def _boq_facts(boq: dict, leg: str, ra_no) -> str:
    """
    The five facts above the claim grid.

    `ra_no` is **the integer**, and this function owns the `RA` prefix. It used
    to be handed the caller's page heading — an already-formatted `"RA3"` from
    `_entry_form` and a bare `3` from everywhere else — and printed `RARA3`.
    That was patched by sniffing for a leading `"RA"`, which left one parameter
    with two contracts and the next caller free to pick the wrong one. The
    caller passes the number; there is nothing left to sniff.
    """
    rows = bills_of(str(boq.get("id") or ""))
    live = sum(1 for _rid, b in rows if not is_cancelled(b))
    void = len(rows) - live
    run = (f"{live} raised" + (f", {void} cancelled" if void else "")) if rows \
        else "none yet"
    label = f"RA{int(ra_no or 0)}"       # int() by intent: a pre-formatted
                                         # string is now a loud TypeError here
                                         # rather than a quiet "RARA3" on screen
    return f"""
    <div class="ra-meta">
      <div class="ra-fact"><b>Project</b><span>{_esc(boq.get("project_name"))}</span></div>
      <div class="ra-fact"><b>BOQ</b><span>{_esc(boq.get("ref"))} &middot; rev {_esc(boq.get("rev_no") or 0)}</span></div>
      <div class="ra-fact"><b>Customer</b><span>{_esc(boq.get("account_name"))}</span></div>
      <div class="ra-fact"><b>This bill</b><span>{_esc(label)} &middot; {_esc(leg)}</span></div>
      <div class="ra-fact"><b>Bills on this project</b><span>{_esc(run)}</span></div>
    </div>"""


def _entry_form(boq: dict, leg: str, prev: dict, entered: dict, error: str,
                action: str, ra_no: int, back_url: str, date_val: str,
                notes_val: str, submit_label: str, frozen_note: str = "",
                source_html: str = "", hidden_html: str = "",
                tail_html: str = "", top_html: str = "",
                cap_html: str = "", round_on: bool = True) -> str:
    """
    The claim grid, shared by create and edit — one form, two entry points.

    `ra_no` is **the integer**. The page heading is derived from it here; it is
    not a second parameter that could disagree with it, and it is not what gets
    handed to `_boq_facts()`.

    The next three are the 4 October 2026 seams — the challan picker and the
    source notes above the form, the hidden `dc` / `ms` fields inside it, the
    live warning after the page script. ⚠ **Each is spliced in with no
    whitespace of its own**, so with all three empty this function emits the
    bytes it always emitted: the manual form is unchanged, byte for byte.

    `top_html` (18 October 2026) is the *Import from Excel* button beside Back
    on the create form — spliced the same way, and "" on edit.

    `cap_html` (28 October 2026, §0 fifty-eighth block, item 6) is
    `cap_note_html()`'s one line saying WHICH ceiling guards this grid —
    spliced with no whitespace of its own, so `""` leaves this function
    emitting exactly the bytes it emitted before. Both entry points pass it:
    the question *"what am I capped at?"* is the same on create and on edit.
    """
    heading = f"RA{int(ra_no or 0)}"
    back = f'<a href="{back_url}" class="btn btn-ghost">&#8592; Back</a>'
    if top_html:
        back = f'<div style="display:flex;gap:.7rem;">{top_html}\n    {back}</div>'
    top_msg = _alert(error)
    if isinstance(error, ReasonNeeded):
        # 27 Nov 2026: bounced only for the missing reason. An instruction in
        # the amber `.form-hint` furniture, then the reason box is scrolled to
        # and focused. Doubled braces: f-string territory (CLAUDE.md).
        top_msg = (f'<div class="form-hint ra-reason-needed" role="status">'
                   f'<span class="fh-icon">&#9888;</span><span>{_esc(error)}</span></div>'
                   f'<script>document.addEventListener("DOMContentLoaded", function () {{'
                   f' var box = document.getElementById({P.json_for_script(BX.REASON_FIELD)});'
                   f' if (!box) {{ return; }}'
                   f' box.scrollIntoView({{block: "center"}}); box.focus(); }});</script>')
    return _shell(heading, f"""
  <div class="page-top">
    <h1>{heading}</h1>
    {back}
  </div>
  {top_msg}{cap_html}
  {frozen_note}
  {_boq_facts(boq, leg, ra_no)}
  {_dup_band(boq)}{source_html}
  <form method="POST" action="{action}" onsubmit="return saveJSON()">
    <input type="hidden" name="ra_json" id="ra_json"/>{hidden_html}
    <div class="form-section">
      <div class="fg2">
        <div class="form-group"><label for="date">Date</label>
          <input type="date" id="date" name="date" value="{_esc(date_val)}"/></div>
        <div class="form-group"><label for="leg_shown">Leg</label>
          <input type="text" id="leg_shown" value="{_esc(leg + (" (SITC)" if leg == "supply" and BQ.rate_basis_of(boq) == "sitc" else ""))}" disabled
                 title="A bill covers one leg. Start a separate bill for the other."/></div>
      </div>
    </div>
    <div class="form-section">
      <div class="section-title">&#128200; Claim</div>
      <p id="ra-over" class="alert error" style="display:none;"></p>
      {_family_tools(boq)}
      <div class="cl-wrap">
        <table class="claims">
          <thead><tr>
            <th>Item</th><th>Description</th><th>Unit</th>
            <th style="text-align:right;">Approved</th>
            <th style="text-align:right;">Claimed to date</th>
            <th style="text-align:right;">Balance</th>
            <th style="text-align:right;">This claim</th>
            <th style="text-align:right;">Rate</th>
            <th style="text-align:right;">Amount</th>
          </tr></thead>
          <tbody>{_claim_rows(boq, leg, prev, entered)}</tbody>
        </table>
      </div>
      <div class="ra-foot">
        <span><b>Lines claimed</b> <span id="ra-count">0 lines</span></span>
        <span><b>Claim total</b> <span class="ra-tot" id="ra-total">0.00</span></span>
      </div>
    </div>
    <div class="form-section">
      <div class="section-title">&#9986; Deductions</div>
      {_deductions_block()}
    </div>
    <div class="form-section">
      <div class="form-group"><label for="notes">Notes</label>
        <textarea id="notes" name="notes" rows="2">{_esc(notes_val)}</textarea></div>
      {_RO().checkbox_html(round_on, "On the bill's grand total, which is the tax invoice's.")}
    </div>
    <button type="submit" class="btn">{submit_label}</button>
  </form>
  <script>var LINE_IDS = {_claim_ids(boq)};
var FAMILIES = {json.dumps(_families(boq))};</script>
  {_RA_JS}{tail_html}""")


def _posted(raw_lines: list) -> dict:
    """Posted rows keyed by line_id, so a rejected save re-renders losslessly."""
    out = {}
    for r in raw_lines or []:
        if not isinstance(r, dict):
            continue
        lid = BQ._line_id(r.get("line_id"))
        if lid:
            out[lid] = r
    return out


# ⚠ **The "mint no statutory serial" sentinel** (28 October 2026, §0's
#   fifty-eighth block, item 6). Passed by `raboth.py` for both legs of a
#   Supply & Installation set: only the merged document carries a tax invoice
#   number. A value no operator can type, so a typed serial cannot collide
#   with it.
NO_TAX_INVOICE = "\x00no-tax-invoice"

# ⚠ **The mark that makes three documents ONE SET** (28 October 2026, §0's
#   fifty-eighth block, item 6). Stamped by `raboth.py` on both legs and on
#   the merged record; read here and by `merged_ra.cancel_merged()`, which is
#   why it is declared in THIS module rather than in `raboth.py`: it is a
#   field on an RA bill, and `ra.py` and `merged_ra.py` must not import
#   `raboth.py` — that module imports both of them.
#
# ⚠ **A bill without it was raised on its own and is never touched by the set
#   rules. Nothing is backfilled.**
RAISED_AS_BOTH = "raised_as_both"


def set_of(doc) -> str:
    """The Supply & Installation set this record belongs to, or `""`."""
    return str((doc or {}).get(RAISED_AS_BOTH) or "")


def legs_of_set(set_id: str) -> list:
    """`[(id, bill), …]` — the two RA bills of one set, supply first."""
    sid = str(set_id or "")
    if not sid:
        return []
    rows = [(rid, b) for rid, b in (STORE.get("ra_bills") or {}).items()
            if set_of(b) == sid]
    rows.sort(key=lambda kv: 0 if str(kv[1].get("leg") or "") == "supply" else 1)
    return rows


def build_bill(rid: str, boq: dict, leg: str, claims: list, date_val: str,
               notes_val: str = "", tax_invoice_ref: str = "",
               po_ref: str = "", po_date: str = "", tax_type: str = "cgst_sgst",
               cgst_rate: float = 9.0, sgst_rate: float = 9.0,
               igst_rate: float = 18.0, round_on: bool = True,
               ra_no: int = 0) -> dict:
    """
    **THE ONE PLACE AN RA BILL RECORD IS BUILT.**

    `ra_no` (31 Oct 2026, §0 sixty-fourth block, Part 3) is a number the
    operator TYPED and `docnum.validate_ra_no()` already accepted; 0 means the
    automatic `next_ra_no()`, which is every caller but `/ra/create`. Returns the dict; writes
    nothing.

    ⚠ **EXTRACTED VERBATIM from `create_ra()`'s write block on 28 October
    2026** (§0's **fifty-eighth** block, item 6) so that the *Supply &
    Installation* route can raise two legs through this exact code instead of
    describing the record a second time. The body below is that block,
    unchanged except that `rid` is handed in rather than minted here and the
    record is returned rather than assigned into `STORE`. Every comment in it
    is the original's and every rule it states still holds.

    ⚠ **A SECOND WRITE PATH FOR AN RA BILL IS THE DEFECT THIS AVOIDS.** Two
    places building this record is two places for the tax block, the frozen
    previous balance and the statutory serial to drift — and the drift would
    only show on a document the client is already holding.

    ⚠ **`tax_invoice_ref` is minted only when it is left blank**, which is the
    original rule (*"a typed value still wins"*). The atomic two-leg route
    passes a sentinel of its own so that **no leg mints one at all**: a merged
    RA carries the single statutory serial and three serials over one billing
    is exactly what Rule 46 exists to prevent. See `NO_TAX_INVOICE`.

    ⚠ **It reads `STORE` for `next_ra_no()`, `next_ref()` and
    `previous_balance()`**, so two bills built in one request must be WRITTEN
    between the two calls or they take the same number. `raboth.py` does
    exactly that, after validating both.
    """
    # `boq_id` was the route's own local; it is the schedule's id and is read
    # off the record here so the builder takes one argument fewer and the two
    # can never be handed a BOQ and somebody else's id.
    boq_id = str(boq.get("id") or "")
    tax_info = compute_tax_totals(claims, [], tax_type=tax_type,
                                  cgst_rate=cgst_rate, sgst_rate=sgst_rate,
                                  igst_rate=igst_rate, round_on=round_on)

    # THE SNAPSHOT. What earlier bills of this project still owe is
    # frozen onto this bill HERE, at the moment it is created, and is
    # never recomputed afterwards — not on edit, and above all not at
    # print time.
    #
    # This is the exact defect class that already shipped once in this
    # module: `print_ra()` was a loop over the live `boq["line_items"]`,
    # so revising the schedule silently rewrote a document the client
    # had already been sent. A previous-balance recomputed from live
    # receipts is the same bug with a different source — entering a
    # receipt against RA1 in October would rewrite the balance printed
    # on RA2 in August. A printed document is driven by its own stored
    # rows, full stop (CLIENT_CHANGES.md §1.2).
    this_ra_no = int(ra_no or 0) or next_ra_no(boq_id)
    # ⚠ 26 Nov 2026, §0 ninety-second block: the figure frozen here is the
    #   chain's RUNNING ACCOUNT (`account_of()`), not the sum of earlier bills'
    #   own balances — so an advance, an overpayment and the deductions all
    #   reach the next bill. The bill is marked `balance_model: "boq_account"`
    #   below, and that mark is what prints the new memo. `previous_balance()`
    #   is kept: it is the reading of every bill created before the block.
    # ⚠ 27 Nov 2026 (§0 ninety-third block): the bills numbered BELOW this
    #   one, so a gap number carries in only what came before it.
    prev_balance, prev_balance_refs = snapshot_balance(boq_id, rid,
                                                       before_ra_no=this_ra_no)

    # THE STATUTORY SERIAL, minted here and nowhere else.
    #
    # ⚠ **MINTED AT CREATION, NEVER AT PRINT.** C3 mints the merged
    #   document's serial at creation for the same reason: a print route
    #   that writes is a print route that changes a document by being
    #   looked at, and the number would then depend on who opened it
    #   first. `print_ra()` reads this field and does not compute one.
    #
    # ⚠ **A TYPED VALUE STILL WINS.** The field stays typeable — the
    #   operator may be transcribing a serial from a book the client
    #   keeps — and minting only fills it when it is left blank, which
    #   is the case DOMAIN.md §4.2 names and the only one that was
    #   falling back to `ra_no`.
    # ⚠ **`NO_TAX_INVOICE` — the one value that means "mint NOTHING".** A
    #   blank still mints, which is the original rule and the ordinary case;
    #   this sentinel is how `raboth.py` raises a leg that must carry no
    #   statutory serial at all, because the merged document over it carries
    #   the only one. Three serials over one billing is what Rule 46 exists to
    #   prevent, and GSTR-1 would report the two legs as phantom invoices.
    #   It is stored as "" — the record carries no number, which is the truth
    #   about it — so nothing downstream needs to know the sentinel exists.
    if tax_invoice_ref == NO_TAX_INVOICE:
        tax_invoice_ref = ""
    else:
        tax_invoice_ref = tax_invoice_ref or next_tax_invoice_ref(date_val)

    rec = {
        "id": rid,
        "ref": next_ref(date_val),
        "fy": P.fy_of(date_val),
        "date": date_val,
        "tax_invoice_ref": tax_invoice_ref,
        "tax_invoice_date": date_val,
        "po_ref": po_ref,
        "po_date": po_date,
        "boq_id": boq_id,
        "boq_ref": boq.get("ref", ""),
        "boq_rev_no": int(boq.get("rev_no") or 0),
        "ra_no": this_ra_no,
        "leg": leg,
        "project_name": boq.get("project_name", ""),
        "site_location": boq.get("site_location", ""),
        "account_name": boq.get("account_name", ""),
        "contact_person": boq.get("contact_person", ""),
        "to": boq.get("to", ""),
        "bill_gstin": boq.get("bill_gstin", ""),
        "claims": claims,
        "claim_subtotal": tax_info["claim_subtotal"],
        "deductions": tax_info["deductions"],
        "deduction_total": tax_info["deduction_total"],
        "net_payable": tax_info["net_payable"],
        "tax_type": tax_info["tax_type"],
        "cgst_rate": tax_info["cgst_rate"],
        "sgst_rate": tax_info["sgst_rate"],
        "igst_rate": tax_info["igst_rate"],
        "cgst_amount": tax_info["cgst_amount"],
        "sgst_amount": tax_info["sgst_amount"],
        "igst_amount": tax_info["igst_amount"],
        "tax_amount": tax_info["tax_amount"],
        # The rate-wise breakdown, frozen with the rest of the bill.
        # Stored rather than re-derived at print time for the same
        # reason `cgst_amount` is: the document must not depend on the
        # BOQ's GST rates never being edited. A bill written before this
        # field simply has no key, renders exactly as it always did, and
        # is never backfilled — see ABOUT.md §7 gap 14.
        "tax_slabs": tax_info["tax_slabs"],
        "rounding_off": tax_info["rounding_off"],
        "grand_total": tax_info["grand_total"],
        # The bill's "Round off to nearest rupee" tick (31 Oct 2026).
        "round_off_on": bool(round_on),
        # The carried balance, frozen above. It is a MEMO on this
        # document and nothing more: it is deliberately absent from
        # `claim_subtotal`, from every tax figure, from `net_payable`
        # and from `grand_total`, and it is invisible to the over-claim
        # guard because it is not a quantity on a line.
        #
        # ⚠ ASSUMPTION, NOT CONFIRMED BY THE CLIENT: an unpaid amount is
        #   NOT re-billed as a claim row on the next RA bill. It is
        #   stated on the face of the bill and left there. If they come
        #   back and say the arrears should be re-claimed, this is the
        #   field that changes and the change is not cosmetic — a
        #   re-billed arrear would enter `claim_subtotal`, be taxed a
        #   second time on a value already taxed once, and inflate the
        #   cumulative claim against the approved schedule until the
        #   over-claim block refused a bill for the wrong reason.
        #   CLIENT_CHANGES.md item 8 and §3 carry the open question.
        "prev_balance": prev_balance,
        "prev_balance_refs": prev_balance_refs,
        BALANCE_MODEL_KEY: BALANCE_MODEL,
        "prev_balance_as_of": date_val,
        # A new bill is a DRAFT. It is editable, deletable and prints
        # with a DRAFT marker until somebody deliberately issues it at
        # `/ra/issue/<id>` — the lock comes down there, not here.
        "status": "draft",
        "issued_on": "", "cancelled_on": "", "cancel_reason": "",
        "notes": notes_val,
        "company_branch": "", "auth_signatory": "",
    }
    return rec


def _validate(raw: str, boq: dict, leg: str, prev: dict,
              exclude_ra_id: str = None, dc_caps: dict = None,
              excess_reason: str = None, excess_out: list = None) -> tuple:
    """
    (claims, error) — parse, clean and run the block. One path for create and edit.

    The order is deliberate: shape, then per-line rules, then the cumulative
    block last, because the block is the expensive one and the only one that
    needs the whole claim set at once.

    `dc_caps` is ruling A's cap (4 October 2026) — `{line_id: dispatched}` on
    the challans a bill is raised from, and `None` on every other bill, the
    manual path included, which therefore runs exactly as it always did. It is
    checked BEFORE the cumulative block and replaces none of it.
    """
    raw_lines, error = _parse_payload(raw)
    if error:
        return [], raw_lines, error

    claims, error, _bad = clean_claims(raw_lines, boq, leg, prev,
                                       payload_bytes=len(raw))
    if error:
        return [], raw_lines, error

    # RULING A — a bill raised from challans may not claim more than they
    # carried. A refusal, on the POST, because the form's prefill and its live
    # warning are presentation and a typed payload walks past both.
    if dc_caps is not None:
        over = dc_overclaims(claims, dc_caps)
        if over:
            msg = " ".join(dc_overclaim_message(v) for v in over[:4])
            if len(over) > 4:
                msg += f" ({len(over) - 4} more not shown.)"
            return [], raw_lines, msg

    # THE BLOCK. Cumulative across the whole revision chain, hard, and with no
    # override anywhere in this file. The message carries the full arithmetic
    # because "line 24.d is over" is not something anybody can act on.
    breaches = overclaims(str(boq.get("id") or ""), leg, claims,
                          exclude_ra_id=exclude_ra_id)
    # ⚠ 17 Nov 2026, §0 EIGHTY-FIRST block (boqexcess.py): the BOQ-QUANTITY
    #   ceiling (reason "overclaim") is a WARNING that needs one reason for
    #   the bill; every other reason — the measurement cap, a line not in the
    #   schedule — is still the hard block, word for word. `excess_out`, when
    #   given, receives the above-BOQ rows so the caller can draw the amber
    #   warning and stamp the snapshot.
    hard = [v for v in breaches if v["reason"] != "overclaim"]
    soft = [v for v in breaches if v["reason"] == "overclaim"]
    if excess_out is not None:
        excess_out[:] = soft
    if hard:
        msg = " ".join(overclaim_message(v) for v in breaches[:4])
        if len(breaches) > 4:
            msg += f" ({len(breaches) - 4} more not shown.)"
        return [], raw_lines, msg
    if soft and not str(excess_reason or "").strip():
        # 27 Nov 2026: new wording (no em dash), and marked `ReasonNeeded`
        # so the form says it in amber as the next step, not as a red error.
        n = len(soft)
        msg = (f"One step left: {n} line{'' if n == 1 else 's'} would be billed "
               f"above the BOQ quantity. That is allowed. Type the reason in the "
               f"amber box \u201cReason for billing above BOQ\u201d below and save "
               f"again. ")
        msg += " ".join(overclaim_message(v) for v in soft[:4])
        if n > 4:
            msg += f" ({n - 4} more not shown.)"
        return [], raw_lines, ReasonNeeded(msg)

    return claims, raw_lines, ""


_STATUS_BADGE_STYLE = ("padding:2px 8px;border-radius:12px;font-size:0.75rem;"
                       "font-weight:600;")

# Amber for draft, green for issued, red for cancelled — the house severity
# scale (ABOUT.md §5): amber means *incomplete but working*, red means *this is
# not a live document*. A draft is amber rather than grey because it is a state
# somebody has to act on, not a neutral one.
_STATUS_BADGES = {
    "draft":     ("Draft",     "#fffbeb", "#b45309", "#fde68a"),
    "issued":    ("Issued",    "#ecfdf5", "#047857", "#a7f3d0"),
    "cancelled": ("Cancelled", "#fef2f2", "#b91c1c", "#fecaca"),
}


def status_badge(bill: dict) -> str:
    """The bill's lifecycle state as a chip. One renderer, used everywhere."""
    label, bg, fg, border = _STATUS_BADGES[status_of(bill)]
    return (f'<span class="status-badge st-{status_of(bill)}" '
            f'style="background:{bg};color:{fg};border:1px solid {border};'
            f'{_STATUS_BADGE_STYLE}">{label}</span>')


@ra_bp.route("/")
def list_ras():
    """
    The Running Account Bills register.

    Mirrors the BOQ register's structure, styling, and nav placement.
    Lists all RA bills grouped/sorted by BOQ and ra_no.
    """
    BQ.ensure_demo_boq()
    bills = STORE.get("ra_bills") or {}
    dash_url = url_for("dashboard.index")
    create_url = url_for("ra.create_ra")
    # C3. `url_for` and nothing else — merged_ra.py imports THIS module, so the
    # arrow runs one way and the link is how the register reaches it.
    merge_url = url_for("merged_ra.list_merged")

    msg = request.args.get("msg")
    msg_type = request.args.get("type", "success")
    alert_html = _alert(msg, msg_type) if msg else ""

    query = (request.args.get("q") or "").strip().lower()
    rows = []
    for rid, b in bills.items():
        if query:
            hay = " ".join(str(b.get(k) or "") for k in
                           ("ref", "project_name", "account_name", "site_location", "boq_ref")).lower()
            if query not in hay:
                continue
        rows.append((rid, b))

    # Sort so bills for the same BOQ read in ra_no order
    # ⚠ A SET's two legs must be ADJACENT and supply first, or the merged
    #   header row would sit above the wrong bill. Within one schedule the
    #   set sorts at its lowest `ra_no` and its legs keep their order; every
    #   other bill sorts exactly as it did.
    def _order(kv):
        rid, b = kv
        sid = set_of(b)
        if sid:
            legs = legs_of_set(sid)
            first = min((int(x.get("ra_no") or 0) for _i, x in legs),
                        default=int(b.get("ra_no") or 0))
            return (str(b.get("boq_id") or ""), first,
                    0 if str(b.get("leg") or "") == "supply" else 1)
        return (str(b.get("boq_id") or ""), int(b.get("ra_no") or 0), 0)

    rows.sort(key=_order)

    # **Cancelled bills are excluded from both tiles.** A withdrawn claim is not
    # a smaller claim, so it contributes nothing rather than contributing its
    # figures — the same rule `claimed_by_line()` and `outstanding_of()` follow.
    # The count of them is still shown, because a total that silently drops
    # records is a total nobody can reconcile against the table beneath it.
    live = [b for _rid, b in bills.items() if not is_cancelled(b)]
    n_void = len(bills) - len(live)
    total_claimed = sum(float(b.get("net_payable") or 0.0) for b in live)
    total_outstanding = sum(outstanding_of(b) for b in live)

    tiles_html = f"""
    <div class="pipe-tiles">
      <div class="pipe-tile t-open">
        <div class="pt-lbl">Total Claimed Net Payable</div>
        <div class="pt-val">&#8377;&nbsp;{total_claimed:,.0f}</div>
        <div class="pt-sub">{len(live)} live running account bill{"s" if len(live) != 1 else ""}{f" &middot; {n_void} cancelled, excluded" if n_void else ""}</div>
      </div>
      <div class="pipe-tile">
        <div class="pt-lbl">Total Outstanding</div>
        <div class="pt-val">&#8377;&nbsp;{total_outstanding:,.0f}</div>
        <div class="pt-sub">still unpaid across the live bills</div>
      </div>
    </div>"""

    if rows:
        table_rows_html = ""
        for rid, b in rows:
            boq_id = str(b.get("boq_id") or "")
            is_latest = is_latest_bill(boq_id, rid)
            latest_badge = '<span style="background:#e0e7ff;color:#3730a3;border:1px solid #c7d2fe;padding:2px 6px;border-radius:10px;font-size:0.7rem;font-weight:600;">Latest</span>' if is_latest else ""
            view_url = url_for("ra.view_ra", id=rid)
            print_url = url_for("ra.print_ra", id=rid)
            boq_link = url_for("boq.view_boq", id=boq_id) if boq_id in STORE.get("boqs", {}) else "#"

            # A cancelled bill's money reads as a dash, not as a figure. Printing
            # its net payable in the same column as the live ones invites the
            # reader to add the column up and get a number the tile above does
            # not agree with.
            void = is_cancelled(b)
            net_cell = "&mdash;" if void else \
                f"&#8377;&nbsp;{float(b.get('net_payable') or 0.0):,.2f}"
            out_cell = "&mdash;" if void else f"&#8377;&nbsp;{outstanding_of(b):,.2f}"

            # ── A SET RAISED AS ONE READS AS ONE ROW (28 October 2026) ──
            #
            # §0's fifty-eighth block, item 6: *"the register shows the
            # combined bill as one row, legs collapsed under it."* The legs
            # are still their own records and still their own rows — what
            # changes is that the SUPPLY leg's row carries the merged tax
            # invoice above it and the installation leg's row is indented
            # under it, so the three read as the one billing they are.
            #
            # ⚠ **Nothing is hidden and no figure moves.** A row that vanished
            # would make this register's two tiles impossible to reconcile
            # against the table under them, which is the rule the cancelled
            # bills already follow one column along. `merged_ra.py` is NOT
            # imported — `STORE["merged_ras"]` is read directly, the one-way
            # trick this module already uses for it in `_live_merge_holding()`.
            set_id = set_of(b)
            set_html = ""
            indent = ""
            if set_id:
                leg_is_supply = str(b.get("leg") or "") == "supply"
                if leg_is_supply:
                    m = next((x for x in (STORE.get("merged_ras") or {}).values()
                              if set_of(x) == set_id), None)
                    if m is not None:
                        m_void = str(m.get("status") or "live").lower() == "cancelled"
                        set_html = (
                            f'<tr{" style=\"opacity:.6;\"" if m_void else ""}>'
                            f'<td class="td-ref" colspan="9">'
                            f'<a href="{url_for("merged_ra.view_merged", id=m.get("id"))}">'
                            f'<b>&#9660; {_esc(m.get("tax_invoice_ref"))}</b></a> '
                            f'<span style="font-size:.75rem;color:var(--muted);">'
                            f'Supply &amp; Installation, raised as one &middot; '
                            f'the two legs below are this one billing and carry '
                            f'no invoice number of their own'
                            f'{" &middot; cancelled" if m_void else ""}</span>'
                            f'</td></tr>')
                indent = ' style="padding-left:1.6rem;"'
            table_rows_html += set_html
            table_rows_html += f"""
            <tr{' style="opacity:.6;"' if void else ''}>
              <td class="td-ref"{indent}><a href="{view_url}">RA{_esc(b.get('ra_no'))}</a> <span style="font-size:0.75rem;color:var(--muted);">({_esc(b.get('ref'))})</span></td>
              <td><span class="fh-sec">{_esc(b.get('leg'))}</span></td>
              <td class="td-muted">{_esc(b.get('date'))}</td>
              <td><a href="{boq_link}">{_esc(b.get('boq_ref'))}</a></td>
              <td class="td-num" style="font-weight:600;">{net_cell}</td>
              <td class="td-num">{out_cell}</td>
              <td>{status_badge(b)}{(" " + MS.pre_measurement_chip(b)) if MS.is_pre_measurement(b) else ""}</td>
              <td>{latest_badge}</td>
              <td class="acts">
                <a href="{view_url}" class="btn-view">&#128269; View</a>
                <a href="{print_url}" class="btn-view" style="margin-left:0.3rem;">&#128438; Print</a>
              </td>
            </tr>"""

        table_html = f"""
        <div class="table-wrap tbl-fit"><table>
          <thead><tr>
            <th>RA Bill</th><th class="shrink">Leg</th><th class="nowrap">Date</th><th class="nowrap">BOQ Ref</th>
            <th class="num" style="text-align:right;">Claimed Net</th><th class="num" style="text-align:right;">Outstanding</th>
            <th class="shrink">Status</th><th class="shrink">Latest?</th><th class="acts"></th>
          </tr></thead>
          <tbody>{table_rows_html}</tbody>
        </table></div>"""
    elif bills:
        table_html = f"""
        <div class="empty-state">
          <div style="font-size:2rem;">&#128269;</div><br>
          <strong>No RA bills match that search</strong>
          <a href="{url_for('ra.list_ras')}" class="btn"
             style="display:inline-block;margin-top:1.1rem;">Show all</a>
        </div>"""
    else:
        table_html = f"""
        <div class="empty-state">
          <div style="font-size:2rem;">&#128203;</div><br>
          <strong>No Running Account bills yet</strong>
          <p style="margin-top:.4rem;font-size:.88rem;">
            An RA bill is a progressive claim for work executed against an approved BOQ schedule.
          </p>
          <a href="{create_url}" class="btn" style="display:inline-block;margin-top:1.1rem;">+ Create RA Bill</a>
        </div>"""

    template = f"""<!DOCTYPE html><html lang="en">
    <head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
    <title>{B.page_title("Running Account Bills")}</title>{B.HEAD_ICON}
    {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{BQ.BOQ_STYLES}{RA_STYLES}{TABLE_FIT_STYLES}</head>
    <body>{_nav()}
    <main>
      {alert_html}
      <div class="page-top">
        <h1>RA <span>Register</span>
          <span style="font-size:.73rem;font-weight:500;color:var(--muted);margin-left:.5rem;">
            showing {len(rows)} of {len(bills)}
          </span>
        </h1>
        <div style="display:flex;gap:.7rem;">
          <a href="{dash_url}" class="btn btn-ghost">&#8592; Dashboard</a>
          <!-- CC-2 C3: "Build the merge action ON THE RA REGISTER from day one.
               The draft-PO -> PO bridge was initially shipped without its entry
               point; do not repeat that." This is that entry point, and
               test_the_merge_action_is_on_the_ra_register is what holds it. -->
          <a href="{merge_url}" class="btn btn-ghost">&#129527; Merged bills</a>
          <a href="{create_url}" class="btn">+ Create RA Bill</a>
        </div>
      </div>
      {tiles_html}
      <div class="filter-bar">
        <form method="GET" action="{url_for('ra.list_ras')}">
          <input type="search" name="q" value="{_esc(query)}"
                 placeholder="RA no., project, customer or site"/>
          <button type="submit" class="filter-tab">Search</button>
        </form>
      </div>
      {table_html}
      <footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE} · RA register</p></footer>
    </main></body></html>"""
    return BQ._page(template)


# =============================================================================
# THE LIFECYCLE ROUTES
# =============================================================================
#
# Both follow `delete_ra()`'s shape exactly, which is the shape `9d060ee` set
# for every state-changing route in this app: **the GET renders a confirmation
# page and mutates nothing; the change happens only inside the POST branch.**
#
# ⚠ There is deliberately **no `onclick="return confirm(...)"` anywhere here.**
#   A browser confirm() is not a guard — it never runs for a link-prefetching
#   browser, a crawler, a chat client unfurling a pasted URL, or the back
#   button, and each of those issues a plain GET. That is exactly what
#   `9d060ee` removed from three delete routes, and re-introducing it on a
#   route that issues or voids a tax invoice would be worse than where it was.
#
# ABOUT.md §7.9f's standing rule is written for delete routes and the `url_map`
# sweep only walks rules whose path contains "delete", so **neither of these is
# covered by it**. Each therefore ships its own hand-written test asserting a
# GET leaves the bill's status unchanged — `test_a_get_on_issue_changes_nothing`
# and `test_a_get_on_cancel_changes_nothing`.

def _confirm_page(title: str, heading: str, body: str, action: str,
                  submit_label: str, back_url: str, extra: str = "") -> str:
    """The confirmation page both lifecycle routes render on a GET."""
    return _shell(title, f"""
  <div class="page-top"><h1>{heading}</h1></div>
  <div class="del-box">
    <div class="del-line">{body}</div>
  </div>
  <form method="POST" action="{action}" style="display:flex;gap:.7rem;align-items:flex-end;flex-wrap:wrap;">
    {extra}
    <button type="submit" class="btn">{submit_label}</button>
    <a href="{back_url}" class="btn btn-ghost">Go back</a>
  </form>""")


@ra_bp.route("/refresh-balance/<id>", methods=["POST"])
def refresh_balance(id: str):
    """
    Re-take a DRAFT bill's carried balance from the live running account
    (26 Nov 2026, §0 ninety-second block). POST only. An ISSUED or cancelled
    bill is refused: what it stated is what went out. The change is written
    to the bill's edit log, who / when / before / after.
    """
    bill = (STORE.get("ra_bills") or {}).get(id)
    if not bill:
        return redirect(url_for("ra.list_ras", msg="That RA bill no longer exists.",
                                type="error"))
    if not is_draft(bill):
        return redirect(url_for("ra.view_ra", id=id, type="error",
                                msg="Only a draft bill's balance can be refreshed. "
                                    "An issued bill keeps the balance it went out with."))
    was = float(bill.get("prev_balance") or 0.0)
    was_model = is_account_model(bill)
    bal, refs = snapshot_balance(str(bill.get("boq_id") or ""), id,
                                 before_ra_no=int(bill.get("ra_no") or 0))
    today = _date.today().isoformat()
    bill["prev_balance"], bill["prev_balance_refs"] = bal, refs
    bill[BALANCE_MODEL_KEY] = BALANCE_MODEL
    bill["prev_balance_as_of"] = today
    import auth as _AUTH
    changes = []
    if abs(was - bal) >= 0.005 or not was_model:
        changes.append(("Previous balance (running account)", f"{was:.2f}", f"{bal:.2f}"))
    _ra_editlog().record(bill, changes,
                         str((_AUTH.current_user() or {}).get("id") or ""))
    return redirect(url_for("ra.view_ra", id=id, type="success",
                            msg=(f"Balance refreshed: {bal:,.2f}." if changes
                                 else "Balance checked: unchanged.")))


@ra_bp.route("/issue/<id>", methods=["GET", "POST"])
def issue_ra(id: str):
    """
    Issue a draft bill to the main contractor — the point the lock comes down.

    After this the claim cannot be edited and the bill cannot be deleted; the
    only way back is a cancellation, which keeps `ra_no` spent. That is the
    whole reason this is a deliberate act with its own confirmation rather than
    a status dropdown: it is the moment the document stops being ours.
    """
    bill = STORE["ra_bills"].get(id)
    if not bill:
        return redirect(url_for("ra.list_ras",
                                msg="That RA bill no longer exists.", type="error"))

    allowed, why = can_issue(bill)
    if not allowed:
        return redirect(url_for("ra.view_ra", id=id, msg=why, type="error"))

    if request.method == "POST":
        apply_issue(bill, on=(request.form.get("issued_on") or "").strip())
        return redirect(url_for("ra.view_ra", id=id,
                                msg=f"RA{bill.get('ra_no')} issued.",
                                type="success"))

    n_lines = len(bill.get("claims") or [])
    today = _date.today().isoformat()
    return _confirm_page(
        title=f"Issue RA{bill.get('ra_no')}",
        heading=f"Issue <span>RA{_esc(bill.get('ra_no'))}</span>",
        body=f"""
      You are about to issue <b>RA{_esc(bill.get('ra_no'))}</b>
      ({_esc(bill.get('ref'))}, {_esc(bill.get('leg'))}) against
      {_esc(bill.get('boq_ref'))}. It claims
      <b>{n_lines} line{"" if n_lines == 1 else "s"}</b> totalling
      <b>{_inr(bill.get('grand_total') or 0.0)}</b>.<br/><br/>
      Once issued, <b>its claim can no longer be edited and it cannot be
      deleted</b>. Its printed document drops the DRAFT marker, and money may be
      recorded against it. To withdraw it afterwards you cancel it, which keeps
      the number <b>RA{_esc(bill.get('ra_no'))}</b> spent &mdash; the next bill
      will be RA{int(bill.get('ra_no') or 0) + 1} either way.""",
        action=url_for("ra.issue_ra", id=id),
        submit_label=f"Issue RA{_esc(bill.get('ra_no'))}",
        back_url=url_for("ra.view_ra", id=id),
        extra=f"""
    <div class="form-group" style="margin:0;"><label for="issued_on">Issued on</label>
      <input type="date" id="issued_on" name="issued_on" value="{_esc(today)}"/></div>""")


@ra_bp.route("/cancel/<id>", methods=["GET", "POST"])
def cancel_ra(id: str):
    """
    Withdraw a bill. **There is no route back**, and that is the point.

    Cancelling is not deleting. The record stays, its figures stay exactly as
    issued, the document still prints (over a CANCELLED overprint), and
    `ra_no` stays spent — cancelled RA3 is still RA3 and the next bill is RA4,
    the same reasoning that stops a GST serial being reissued.

    What changes is arithmetic: `claimed_by_line()` stops counting it, so the
    quantity it claimed goes back onto every line's balance, and
    `outstanding_of()` reports nil against it so it leaves the ledger's totals.
    """
    bill = STORE["ra_bills"].get(id)
    if not bill:
        return redirect(url_for("ra.list_ras",
                                msg="That RA bill no longer exists.", type="error"))

    # ⚠ A LEG OF A SUPPLY + INSTALLATION SET IS CANCELLED WITH ITS SET, never
    #   alone (31 Oct 2026, Part D): both legs and the merged tax invoice, one
    #   required reason, on the merged document's own cancel page. Nothing
    #   is written here, on either verb — a POST is sent there too.
    held = set_merge_of(bill)
    if held is not None:
        return redirect(url_for(
            "merged_ra.cancel_merged", id=held.get("id"), type="error",
            msg=(f"RA{int(bill.get('ra_no') or 0)} was raised as one Supply "
                 f"& Installation bill with {held.get('tax_invoice_ref')}, so "
                 f"it is cancelled with it: both bills and the tax invoice, "
                 f"together. One leg cannot be cancelled alone.")))

    allowed, why = can_cancel(bill)
    if not allowed:
        return redirect(url_for("ra.view_ra", id=id, msg=why, type="error"))

    error = ""
    if request.method == "POST":
        reason = (request.form.get("cancel_reason") or "").strip()
        if not reason:
            # A cancellation with no reason is a hole in the record six months
            # later, when the only remaining question is why the number is
            # missing from the run. Required, and refused in words.
            error = ("Say why this bill is being cancelled. A cancelled RA "
                     "number stays spent forever, so the reason is the only "
                     "thing that will explain the gap later.")
        else:
            apply_cancel(bill, reason,
                         on=(request.form.get("cancelled_on") or "").strip())
            return redirect(url_for("ra.view_ra", id=id,
                                    msg=f"RA{bill.get('ra_no')} cancelled.",
                                    type="success"))

    n_lines = len(bill.get("claims") or [])
    today = _date.today().isoformat()
    state = "issued" if is_issued(bill) else "a draft"
    return _shell(f"Cancel RA{bill.get('ra_no')}", f"""
  <div class="page-top"><h1>Cancel <span>RA{_esc(bill.get('ra_no'))}</span></h1></div>
  {_alert(error)}
  <div class="del-box">
    <h2>&#9888; This cannot be undone</h2>
    <div class="del-line">
      You are about to cancel <b>RA{_esc(bill.get('ra_no'))}</b>
      ({_esc(bill.get('ref'))}, {_esc(bill.get('leg'))}), currently {state},
      raised on {_esc(bill.get('date'))} against {_esc(bill.get('boq_ref'))}.
      It claims <b>{n_lines} line{"" if n_lines == 1 else "s"}</b> totalling
      <b>{_inr(bill.get('grand_total') or 0.0)}</b>.<br/><br/>
      The bill is <b>not deleted</b>. It keeps its figures, still prints as a
      record with a CANCELLED overprint, and <b>keeps the number
      RA{_esc(bill.get('ra_no'))}</b> &mdash; the next bill will be
      RA{int(bill.get('ra_no') or 0) + 1}, exactly as if this one still stood.
      <br/><br/>
      What changes: the quantities it claimed go <b>back onto the balance</b> of
      every line, and it drops out of every total and out of outstanding.
      <b>There is no un-cancel.</b>{_frees_challans_html(bill)}
    </div>
  </div>
  <form method="POST" action="{url_for('ra.cancel_ra', id=id)}">
    <div class="form-section">
      <div class="fg2">
        <div class="form-group"><label for="cancel_reason">Why is it being cancelled?</label>
          <input type="text" id="cancel_reason" name="cancel_reason"
                 value="{_esc(request.form.get('cancel_reason') or '')}"
                 placeholder="e.g. quantities remeasured, superseded by RA4"/></div>
        <div class="form-group"><label for="cancelled_on">Cancelled on</label>
          <input type="date" id="cancelled_on" name="cancelled_on" value="{_esc(today)}"/></div>
      </div>
    </div>
    <div style="display:flex;gap:.7rem;">
      <button type="submit" class="btn">Cancel RA{_esc(bill.get('ra_no'))}</button>
      <a href="{url_for('ra.view_ra', id=id)}" class="btn btn-ghost">Keep it</a>
    </div>
  </form>""")


@ra_bp.route("/create", methods=["GET", "POST"])
def create_ra(imported: dict = None):
    """
    Raise a new RA bill against a BOQ.

    `ra_no` is assigned HERE, on save, and never typed. That is what makes
    "RA5 before RA4" and "two RA6s" impossible rather than merely rejected —
    there is no input to reject.

    **One leg per bill, by construction.** The leg is a property of the bill,
    chosen once before any quantity is entered; a claim row carries a quantity
    and a rate and has no leg of its own. There is no shape in which a
    mixed-leg bill can be expressed, which is a stronger guarantee than a UI
    that merely discourages one.

    `imported` (18 October 2026) is the one seam Import from Excel renders this
    form through, on a GET: the schedule, the leg, and the claim quantities
    the sheet matched, keyed on `line_id`. ⚠ **It is the MANUAL path** — no
    challan, no sheet, no source key written — and it is a PREFILL, nothing
    more: the over-claim block, the C1 refusal and every cap check the POST
    exactly as they check a typed bill. Flask never passes it.
    """
    BQ.ensure_demo_boq()
    boqs = STORE["boqs"]

    # ── 4 Oct 2026: the SOURCE of the bill — challans (ruling A) or the
    #    measurement (ruling B). On a GET it arrives in the query string (a
    #    `dc=` per ticked challan, or `ms=<sheet>` from /measurement/view); on
    #    the POST it arrives ONLY in the form's hidden fields, so the action
    #    URL stays the one the manual path has always used.
    if imported:
        dc_wanted, ms_id = [], ""
    elif request.method == "POST":
        dc_wanted = [x for x in request.form.getlist("dc") if str(x or "").strip()]
        ms_id = (request.form.get("ms") or "").strip()
    else:
        dc_wanted = [x for x in request.args.getlist("dc") if str(x or "").strip()]
        ms_id = (request.args.get("ms") or "").strip()

    boq_id = ((imported or {}).get("boq_id") or request.values.get("boq") or "").strip()
    # The two buttons name only their own record, so the schedule is the TIP of
    # that record's chain — the revision a claim is raised against.
    if not boq_id and (ms_id or dc_wanted):
        origin = ((STORE.get("measurements") or {}).get(ms_id) if ms_id else
                  (STORE.get("delivery_challans") or {}).get(str(dc_wanted[0])))
        if not origin:
            return redirect(url_for(
                "ra.create_ra", type="error",
                msg=("That measurement sheet no longer exists." if ms_id else
                     "That challan no longer exists.")))
        boq_id = latest_revision(str(origin.get("boq_id") or ""))

    leg = ((imported or {}).get("leg") or request.values.get("leg")
           or ("installation" if ms_id else "supply")).strip()
    if leg not in LEGS:
        leg = "supply"

    # No BOQ chosen yet — pick one. Only the LATEST revision of each chain is
    # offered: a claim is measured against what is approved now, and raising a
    # bill against a superseded revision would measure it against a schedule
    # that has already been replaced.
    if boq_id in boqs and boq_id in BQ.superseded_ids():
        msg = f"BOQ {boqs[boq_id].get('ref')} is superseded. Claims must be raised against the latest revision."
        return redirect(url_for("ra.create_ra", msg=msg, type="error"))

    if boq_id not in boqs:
        latest_ids = {latest_revision(bid) for bid in boqs}
        rows = "".join(
            f'<tr><td class="cl-no">{_esc(b.get("ref"))}</td>'
            f'<td class="cl-desc">{_esc(b.get("project_name"))}</td>'
            f'<td class="cl-num">{_esc(b.get("rev_no") or 0)}</td>'
            f'<td class="cl-num">{len(bills_of(bid))}</td>'
            f'<td class="cl-amt">{_inr(b.get("subtotal") or 0.0)}</td>'
            f'<td style="white-space:nowrap;"><a class="btn btn-ghost" href="{url_for("ra.create_ra", boq=bid, leg="supply")}">{BQ.supply_leg_label(b)}</a>'
            f' <a class="btn btn-ghost" href="{url_for("ra.create_ra", boq=bid, leg="installation")}">Installation</a></td></tr>'
            for bid, b in sorted(boqs.items(), key=lambda kv: kv[1].get("ref", ""))
            if bid in latest_ids)
        empty = '<tr><td colspan="6">No BOQs yet.</td></tr>'
        return _shell("New RA bill", f"""
  <div class="page-top">
    <h1>New <span>RA bill</span></h1>
    <a href="{url_for('boq.list_boqs')}" class="btn btn-ghost">&#8592; All BOQs</a>
  </div>
  {_flash()}
  <div class="form-section">
    <div class="section-title">&#128203; Which schedule is this a claim against?</div>
    <p style="font-size:.8rem;color:var(--muted);margin:.2rem 0 1rem;">
      Pick the BOQ, then the leg. <b>A bill covers one leg</b> &mdash; supply or
      installation, never both. The RA number is assigned when you save.
    </p>
    <div class="cl-wrap"><table class="claims">
      <!-- table.claims is table-layout:fixed, so the widths come from THIS
           row: without them six equal columns, the numbers right-aligned
           under left-aligned heads and the two leg buttons wrapped in a cell
           too narrow for them. -->
      <thead><tr><th style="width:150px;">BOQ</th><th>Project</th>
      <th style="width:88px;text-align:right;">Rev</th>
      <th style="width:88px;text-align:right;">RA bills</th>
      <th style="width:110px;text-align:right;">Value</th>
      <th style="width:230px;">Raise a claim</th></tr></thead>
      <tbody>{rows or empty}</tbody>
    </table></div>
  </div>""")

    # ── CC-2 C1 — THE ORDER OF WORKING, refused BY URL ──────────────────────
    refusal = _c1_refusal(boq_id, leg)
    if refusal:
        return refusal

    boq = boqs[boq_id]
    prev = claimed_by_line(boq_id)
    today = _date.today().isoformat()
    error, entered = "", {}
    date_val = today
    notes_val = ""

    # ── 4 Oct 2026: raised FROM challans (A) or FROM the measurement (B) ──
    #
    # `picked` / `sheets` empty is the MANUAL path, and on it every one of the
    # values below stays empty: no cap reaches `_validate()`, no source key is
    # written, and `_entry_form()` emits the page it always emitted.
    picked, sheets = [], []
    source_html = hidden_html = tail_html = ""
    dc_caps = None
    dc_problems = []
    if leg == "supply":
        # The picker is on every supply form. A billed challan is left out of
        # it — `dcbill.billing_index()`, the same walk `billed_by()` reads.
        index = DCB.billing_index()
        on_chain = challans_on_chain(boq_id)
        available = [(cid, dc) for cid, dc in on_chain if cid not in index]
        billed = [(cid, dc) + index[cid] for cid, dc in on_chain if cid in index]
        picked, dc_problems = resolve_challans(boq_id, dc_wanted)
        source_html = _dc_picker_html(boq_id, available,
                                      {cid for cid, _dc in picked}, billed)
        if picked:
            dc_caps = dispatched_in([dc for _cid, dc in picked])
            source_html += _dc_warning_html([dc.get("ref") for _c, dc in picked])
            source_html += _unmatched_html(
                unmatched_rows(picked, _tip_line_ids(boq)), "challan")
            hidden_html = "".join(f'<input type="hidden" name="dc" value="{_esc(cid)}"/>'
                                  for cid, _dc in picked)
            tail_html = _dc_live_js(boq, dc_caps)
    elif ms_id:
        sheet = (STORE.get("measurements") or {}).get(ms_id)
        why = ""
        if not sheet:
            why = "That measurement sheet no longer exists."
        elif str(sheet.get("boq_id") or "") not in set(revision_chain(boq_id)):
            why = (f"Measurement {sheet.get('ref')} was raised against "
                   f"{sheet.get('boq_ref') or 'another schedule'}, which is not "
                   f"this schedule or a revision of it.")
        elif not MS.feeds_ceiling(sheet):
            why = (f"Measurement {sheet.get('ref')} "
                   f"{'was rejected' if approval.is_rejected(sheet) else 'has not been approved'}"
                   f", so it does not count toward installation claims and there "
                   f"is nothing to raise from it.")
        if why:
            return redirect(url_for("boq.view_boq", id=boq_id, type="error", msg=why))
        sheets = counting_sheets(boq_id)
        tip = _tip_line_ids(boq)
        gridonly = [m for _mid, m in sheets
                    if MS.is_joint(m) and not any(
                        BQ._line_id(r.get("line_id")) for r in m.get("items") or []
                        if not r.get("is_header"))]
        source_html = (_ms_note_html(sheets, gridonly)
                       + _unmatched_html(unmatched_rows(sheets, tip), "measurement"))
        hidden_html = f'<input type="hidden" name="ms" value="{_esc(ms_id)}"/>'

    if request.method == "GET":
        # The PREFILL. A line nothing feeds is not prefilled, and a line that is
        # not a priced line on this revision never is (`unmatched_rows()`).
        # ⚠ Nor is a line with NO RATE on this leg (6 October 2026, A6): it
        #   cannot be claimed, so it is skipped the same way and LISTED, so a
        #   dispatched or measured quantity is never dropped without a word.
        feed = {}
        if picked:
            feed = {lid: q for lid, q in dc_caps.items() if q > _QTY_EPSILON}
        elif sheets:
            feed = unbilled_remainder(boq_id, prev)
        if picked or sheets:
            tip = _tip_line_ids(boq)
            no_rate = no_rate_lines(boq_id, leg)
            entered = {lid: {"qty": _qty_value(q)} for lid, q in feed.items()
                       if lid in tip and lid not in no_rate}
            source_html += _no_rate_skipped_html(
                boq, [(lid, q) for lid, q in feed.items() if lid in tip and lid in no_rate])
        elif imported:
            # Import from Excel (18 October 2026): the quantities the sheet
            # matched, and a rate only where the sheet gave one — a line the
            # sheet named nothing for keeps the approved rate, as typed bills
            # do. Never a line that is not a priced line on this revision.
            # ⚠ Merge of 23 October 2026: a line with NO RATE on this leg (A6,
            #   the office line's forty-fifth block) is skipped and LISTED here
            #   exactly as the challan / measurement prefill skips it — the POST
            #   would refuse it anyway (`clean_claims()`).
            tip = _tip_line_ids(boq)
            no_rate = no_rate_lines(boq_id, leg)
            rows = {lid: dict(row) for lid, row in (imported.get("entered") or {}).items()
                    if lid in tip and isinstance(row, dict)}
            entered = {lid: r for lid, r in rows.items() if lid not in no_rate}
            skipped = []
            for lid, r in rows.items():
                if lid in no_rate:
                    try:
                        skipped.append((lid, float(r.get("qty"))))
                    except (TypeError, ValueError):
                        skipped.append((lid, 0.0))
            source_html += ((imported.get("banner_html") or "")
                            + _no_rate_skipped_html(boq, skipped))
        # A ticked challan that may not be billed is named, and left unticked.
        error = " ".join(dc_problems)
        # 26 Nov 2026, §0 ninety-second block: raised from a challan or a sheet
        # that went ABOVE the BOQ, the prefill is above it too — so the amber
        # box is drawn now, carrying the source document's own reason. It is
        # editable and still required: the POST reads only what is posted.
        if (picked or sheets) and entered:
            pre = [{"line_id": lid, "qty": float(r.get("qty") or 0.0)}
                   for lid, r in entered.items()]
            pre_excess = [v for v in overclaims(boq_id, leg, pre)
                          if v["reason"] == "overclaim"]
            srcs = [dc for _c, dc in picked] if picked else [m for _m, m in sheets]
            reasons = []
            for d in srcs:
                why = str(d.get(BX.REASON_KEY) or "").strip()
                if why and why not in reasons:
                    reasons.append(why)
            if pre_excess:
                hidden_html += BX.warning_html(pre_excess, "; ".join(reasons))

    if request.method == "POST":
        date_val = (request.form.get("date") or today).strip()
        notes_val = (request.form.get("notes") or "").strip()
        excess_reason = BX.read_reason(request.form)
        excess = []
        # The RA number FIRST (27 Nov 2026, §0 ninety-third block): any
        # positive number no bill on this schedule carries, cancelled bills
        # included. It is read before the claim because "already claimed on
        # earlier RA bills" means the bills numbered BELOW this one, so the
        # snapshot depends on it. The over-claim guard inside `_validate()`
        # still sums every other live bill, whatever its number.
        typed_ra_no, ra_no_err = DN.validate_ra_no(
            ra_nos_in_use(boq_id), request.form.get("ra_no_typed"),
            next_ra_no(boq_id), _ra_may_set_number())
        if not ra_no_err:
            prev = claimed_by_line(boq_id, before_ra_no=typed_ra_no)
        claims, raw_lines, error = _validate(
            request.form.get("ra_json", ""), boq, leg, prev, dc_caps=dc_caps,
            excess_reason=excess_reason, excess_out=excess)
        entered = _posted(raw_lines)
        # RULING C — a POST naming a challan that may not be billed here is
        # refused, and the message names the bill that holds it.
        if dc_problems:
            claims, error = [], " ".join(dc_problems)
        # A Resume (formdraft.py, §0 sixty-fourth block, Part 4) only REDRAWS:
        # the typed quantities come back through `entered`, no refusal is
        # shown and nothing is saved.
        if FD.is_resume(request.form):
            error = "__resume__"
        # The RA number's refusal (read above) — checked in the SAVE path,
        # never on a GET. A refusal on the claim is reported first, as before.
        error = _also(error, ra_no_err) if isinstance(error, ReasonNeeded) \
            else (error or ra_no_err)

        # The tax invoice number as Tally gave it (17 Nov 2026, §0 seventy-
        # ninth block): any non-blank value, not forward-only; blank mints the
        # automatic number as before; a number on another live TI is refused.
        tax_invoice_ref, ti_err = TN.validate(
            request.form.get(TN.FIELD), coll="ra_bills", required=False,
            may=_ra_auth().may_type_ti_number())
        error = _also(error, ti_err) if isinstance(error, ReasonNeeded) \
            else (error or ti_err)
        def_po_ref, def_po_date = previous_bill_po_defaults(boq_id)
        po_ref = (request.form.get("po_ref") if request.form.get("po_ref") is not None else def_po_ref).strip()
        po_date = (request.form.get("po_date") if request.form.get("po_date") is not None else def_po_date).strip()
        tax_type = (request.form.get("tax_type") or "cgst_sgst").strip()
        cgst_rate = float(BQ._num(request.form.get("cgst_rate"), 9.0))
        sgst_rate = float(BQ._num(request.form.get("sgst_rate"), 9.0))
        igst_rate = float(BQ._num(request.form.get("igst_rate"), 18.0))

        # The uniqueness check AGAIN, immediately before the write: a second
        # request that took the same number since the check above is refused
        # with the same words (27 Nov 2026). One worker, one thread, so this
        # read and the write below cannot interleave with another request.
        if not error and DN.ra_no_taken(ra_nos_in_use(boq_id), typed_ra_no):
            error = DN.RA_NO_TAKEN.format(n=typed_ra_no)
        if not error:
            rid = new_id()
            # ⚠ The record is built by `build_bill()` — the ONE place an RA
            #   bill is described (28 October 2026). This block used to be
            #   inline here; it moved so the two-leg route could raise its
            #   legs through the same code rather than a second copy of it.
            STORE["ra_bills"][rid] = build_bill(
                rid, boq, leg, claims, date_val, notes_val,
                tax_invoice_ref=tax_invoice_ref, po_ref=po_ref,
                po_date=po_date, tax_type=tax_type, cgst_rate=cgst_rate,
                sgst_rate=sgst_rate, igst_rate=igst_rate,
                round_on=_RO().form_choice(request.form, legacy=True),
                ra_no=typed_ra_no)
            # Above the BOQ quantity (§0 81st block): the snapshot, only when
            # there is one — a bill within its schedule carries no new key.
            BX.stamp(STORE["ra_bills"][rid], excess, excess_reason)
            DN.note_ra_no(_chain_key(boq_id), typed_ra_no)
            # 4 Oct 2026 — WHERE THE BILL WAS RAISED FROM, written ONCE, here,
            # and never by `edit_ra()`. Only on a bill raised from challans or
            # from the measurement: a manual bill carries NEITHER key, and
            # absent is the written meaning "manual / pre-feature" — nothing is
            # inferred from it and nothing is backfilled. The bill's own claim
            # rows stay the source of truth for print; no document re-reads a
            # challan or a sheet to render.
            msg = "RA bill saved."
            if picked:
                STORE["ra_bills"][rid][DCB.SOURCE_KEY] = [cid for cid, _dc in picked]
                short = dc_shortfalls(claims, dc_caps)
                if short:
                    refs = ", ".join(str(dc.get("ref") or "") for _c, dc in picked)
                    msg += (f" {len(short)} line{'' if len(short) == 1 else 's'} "
                            f"{'was' if len(short) == 1 else 'were'} billed below "
                            f"what the challans dispatched. Challans {refs} still "
                            f"count as billed; the shortfall can only go on a "
                            f"manual RA bill.")
            elif sheets:
                STORE["ra_bills"][rid][SOURCE_MS_KEY] = [mid for mid, _m in sheets]
            # B6 — the creator, captured at the write site. See approval.py.
            approval.stamp_creator(STORE["ra_bills"][rid])
            return redirect(url_for("ra.view_ra", id=rid,
                                    msg=msg, type="success"))
        if error == "__resume__":
            error = ""

    ra_no = next_ra_no(boq_id)
    # Import from Excel (18 October 2026) — claim quantities off the client's
    # own annexure. Drawn unconditionally on this form: `docimport.upload_ra`
    # carries `ra.create`, this route's own permission, and
    # `tests/test_doc_import.py` holds the two equal.
    top_html = (f'<a href="{url_for("docimport.upload_ra", boq=boq_id, leg=leg)}" '
                f'class="btn btn-ghost">&#128229; Import from Excel</a>')
    # ⚠ The one-click "Supply + Installation together" toggle (31 Oct 2026,
    #   Part D). `/raboth/create` carries `ra.create`, this route's own
    #   permission (`auth.ROUTE_PERMISSIONS`), so it is drawn unconditionally
    #   like the import button. It is a LINK, not a mode of this form: both
    #   legs and one merged tax invoice are raised by `raboth.py`, whose
    #   validate-both-then-write order this form cannot reproduce.
    #   `url_for` takes a STRING endpoint, so no import arrow is drawn.
    top_html += (f' <a href="{url_for("raboth.create_both", boq=boq_id)}" '
                 f'class="btn btn-ghost ra-both-toggle">&#8644; Supply + '
                 f'Installation together</a>')
    hidden_html += (
        '<div class="form-group" style="max-width:16rem;margin:.6rem 0;">'
        '<label for="ra_no_typed">RA No.</label>'
        + DN.ra_no_field(ra_no, may_override=_ra_may_set_number(),
                         typed=(request.form.get("ra_no_typed") or "")
                         if request.method == "POST" else "")
        + "</div>"
        + _ti_box((request.form.get(TN.FIELD) or "") if request.method == "POST" else ""))
    if request.method == "POST":
        hidden_html += BX.warning_html(excess, excess_reason)
    return _entry_form(
        boq, leg, prev, entered, error,
        action=url_for("ra.create_ra", boq=boq_id, leg=leg),
        ra_no=ra_no,
        back_url=url_for("boq.view_boq", id=boq_id),
        date_val=date_val, notes_val=notes_val,
        submit_label="Save RA bill",
        source_html=source_html, hidden_html=hidden_html,
        tail_html=tail_html + FD.script(
            'form[action*="/ra/create"]', "RA bill",
            resumed=request.method == "POST" and FD.is_resume(request.form)),
        top_html=top_html, cap_html=cap_note_html(boq_id, leg),
        round_on=_RO().form_choice(request.form, legacy=True)
        if request.method == "POST" else True)


# =============================================================================
# THE TAX INVOICE ON AN ISSUED BILL — text fields only (31 Oct 2026, §0 64th)
# =============================================================================
#
# Manas's ruling, 31 October 2026: the tax invoice an RA bill generates may be
# corrected after issue in its TEXT fields — the party, the addresses, the PO
# no. and date, the dates and the note. **Quantity, rate and amount follow the
# RA bill and are not on this form** (they are the claim, and an issued claim
# is locked by `can_edit()`); the HSN/SAC codes have their own page,
# `/ra/hsn/<id>`, linked from here. The invoice NUMBER is locked. Each change
# is logged on the bill (`editlog`) and the screen-only band is drawn on
# `/ra/view`; `/ra/print` carries no band.
#
# ⚠ Editing the party here makes the bill disagree with its BOQ, and
#   `party_drift()` then says so on `/ra/view` — exactly its job.

TEXT_FIELDS = (("account_name", "Customer"), ("contact_person", "Contact person"),
               ("to", "Billing address"), ("bill_gstin", "Customer GSTIN"),
               ("project_name", "Project"), ("site_location", "Site"),
               ("po_ref", "Customer PO No."), ("po_date", "Customer PO date"),
               ("date", "Bill date"), ("tax_invoice_date", "Tax invoice date"),
               ("notes", "Note"))


def can_edit_text(bill: dict) -> tuple:
    """`(allowed, why)` — only an ISSUED, live bill; a draft has its full edit."""
    if not bill:
        return False, "That RA bill no longer exists."
    if is_cancelled(bill):
        return False, cancelled_reason(bill)
    if not is_issued(bill):
        return False, "A draft bill is corrected through Edit claim."
    return True, ""


@ra_bp.route("/edit-text/<id>", methods=["GET", "POST"])
def edit_text(id: str):
    """Correct the text of an issued bill's tax invoice. See above."""
    import editlog as EL
    import auth as _AUTH
    bill = STORE["ra_bills"].get(id)
    allowed, why = can_edit_text(bill)
    if not allowed:
        return redirect(url_for("ra.view_ra", id=id, msg=why, type="error")
                        if bill else url_for("ra.create_ra", msg=why, type="error"))
    error = ""
    vals = {k: str(bill.get(k) or "") for k, _l in TEXT_FIELDS}
    # The Tally number on an ISSUED bill (17 Nov 2026, §0 seventy-ninth block).
    ti_was = str(bill.get("tax_invoice_ref") or "")
    ti_val = ti_was
    if request.method == "POST":
        vals = EL.posted_text(request.form, TEXT_FIELDS)
        if TN.FIELD in request.form and not _in_live_merge(bill):
            ti_val, error = TN.validate(request.form.get(TN.FIELD), current=ti_was,
                                        coll="ra_bills", rec_id=id,
                                        required=bool(ti_was),
                                        may=_AUTH.may_type_ti_number())
            if error:
                ti_val = (request.form.get(TN.FIELD) or "").strip()
        fy = P.fy_of(bill.get("date") or "")
        for key in ("date", "tax_invoice_date"):
            if vals[key] and fy and P.fy_of(vals[key]) != fy:
                error = (f"The tax invoice number belongs to financial year {_esc(fy)} "
                         f"and cannot change, so its dates stay inside that year.")
        if not vals["date"]:
            error = error or "The bill date is required."
        if not error:
            n = EL.apply_text(bill, vals, TEXT_FIELDS,
                              str((_AUTH.current_user() or {}).get("id") or ""))
            if TN.record_change(bill, ti_was, ti_val,
                                str((_AUTH.current_user() or {}).get("id") or "")):
                TN.keep_counter("RI", str(bill.get("fy") or ""),
                                lambda: bill.__setitem__("tax_invoice_ref", ti_val))
                n += 1
            return redirect(url_for("ra.view_ra", id=id, type="success",
                                    msg=(f"Invoice details updated — {n} change"
                                         f"{'' if n == 1 else 's'} logged." if n
                                         else "Nothing changed.")))
    err_html = (f'<div class="alert alert-error">&#10007; {error}</div>' if error else "")
    ref = _esc(bill.get("tax_invoice_ref") or bill.get("ref"))
    return _shell(f"Edit RA{bill.get('ra_no')} invoice details", f"""
  <div class="page-top">
    <h1>RA{_esc(bill.get('ra_no'))} <span>&middot; tax invoice details</span></h1>
    <a href="{url_for('ra.view_ra', id=id)}" class="btn btn-ghost">&#8592; Back to the bill</a>
  </div>
  {err_html}
  <div class="form-hint" style="margin:0 0 1rem;"><span class="fh-icon">&#9888;</span>
    <span>This bill has been issued. Only the <b>text</b> of its tax invoice
    <b>{ref}</b> can be corrected here &mdash; quantity, rate and amount follow
    the RA bill and cannot change. The tax invoice number may be set to the one Tally Prime gave. Every change is
    <b>logged</b> and shown on screen; the printed copy carries no mark.
    HSN/SAC codes: <a href="{url_for('ra.fill_hsn', id=id)}">HSN / SAC page</a>.</span></div>
  <form method="POST" action="{url_for('ra.edit_text', id=id)}">
    {_ti_box(ti_val, bill)}
    {EL.text_fields_html(TEXT_FIELDS, vals)}
    <div style="display:flex;gap:.7rem;margin-top:1.2rem;">
      <button type="submit" class="btn">Save changes</button>
      <a href="{url_for('ra.view_ra', id=id)}" class="btn btn-ghost">Cancel</a>
    </div>
  </form>""")


@ra_bp.route("/edit/<id>", methods=["GET", "POST"])
def edit_ra(id: str):
    """
    Edit a bill's CLAIM — allowed only while it is a DRAFT and the latest bill
    for its BOQ.

    Two independent gates, both in `can_edit()`:

    - **Status.** An issued bill is a document the main contractor is holding
      and a cancelled one is withdrawn; neither may have its figures moved.
      This is the lock that used to fall out of certification being a status,
      rebuilt as its own thing.
    - **Position.** `claimed_by_line()` sums the whole chain, so editing a
      mid-chain bill silently changes every downstream balance, including ones
      already printed and handed over. Latest-only bounds the recompute to one
      bill and keeps printed history true.
    """
    bill = STORE["ra_bills"].get(id)
    if not bill:
        return redirect(url_for("ra.create_ra",
                                msg="That RA bill no longer exists.", type="error"))

    # A CANCELLED bill is locked outright, its number included.
    if is_cancelled(bill):
        return redirect(url_for("ra.view_ra", id=id, msg=cancelled_reason(bill),
                                type="error"))

    allowed, why = can_edit(bill)
    # B7 (ours — see approval.can_modify). LAYERED ON TOP of can_edit(), not
    # replacing it: can_edit() refuses an issued or mid-chain bill, this refuses
    # an approved or part-approved one, and a bill has to pass both. The two ask
    # different questions and neither answer implies the other.
    may, why_not = approval.can_modify("ra", bill) if allowed else (True, "")
    if not allowed or not may:
        # A CLAIM posted at a locked bill is refused exactly as it always was.
        if request.method == "POST" and "ra_json" in request.form:
            return redirect(url_for("ra.view_ra", id=id, msg=why or why_not,
                                    type="error"))
        # 27 Nov 2026, §0 ninety-third block: the claim is locked, but the RA
        # NUMBER of any live bill may still be corrected. Only the number.
        return _renumber_form(bill, why or why_not)

    boq_id = str(bill.get("boq_id") or "")
    boq = STORE["boqs"].get(boq_id)
    if not boq:
        return redirect(url_for("ra.view_ra", id=id,
                                msg="The BOQ this bill was raised against is gone.",
                                type="error"))

    leg = bill.get("leg", "supply")
    # This bill's own figures are excluded, and (27 Nov 2026) only bills
    # numbered BELOW it are summed: that is what "claimed to date" before this
    # bill means once a number can sit in a gap. The guard in `_validate()`
    # still sums every other live bill.
    own_ra = int(bill.get("ra_no") or 0)
    prev = claimed_by_line(boq_id, exclude_ra_id=id, before_ra_no=own_ra)

    # 4 Oct 2026, ruling A — a draft raised FROM challans keeps its cap when it
    # is edited, or creating it and then editing it would walk round the cap.
    # The cap is re-read from the challans the bill names: a challan's lines
    # are never edited (`/dc/edit` touches the consignee and dispatch fields
    # only), so this is the figure the bill was raised against — unless a
    # challan has since been deleted, in which case its quantity is gone from
    # the cap and the band names it as gone. `source_dc_ids` is NOT rewritten
    # here; it was written once, by `create_ra()`.
    dc_caps = None
    tail_html = ""
    src_ids = bill.get(DCB.SOURCE_KEY)
    if isinstance(src_ids, list):
        dcs = STORE.get("delivery_challans") or {}
        dc_caps = dispatched_in([dcs[c] for c in (str(x or "") for x in src_ids)
                                 if c in dcs])
        tail_html = _dc_live_js(boq, dc_caps)
    source_html = _source_band_html(bill)
    if isinstance(src_ids, list):
        source_html += '\n  <p id="dc-over" class="alert error" style="display:none;"></p>'

    error = ""
    entered = {c["line_id"]: {"qty": BQ._fmt_qty(c.get("qty")),
                              "rate": f'{float(c.get("rate") or 0.0):g}'}
               for c in bill.get("claims") or [] if c.get("line_id")}
    date_val = bill.get("date", "")
    notes_val = bill.get("notes", "")
    # Above the BOQ quantity (§0 81st block): a bill saved so reopens with its
    # warning and its reason, re-snapshotted on this save.
    excess = list(bill.get(BX.LINES_KEY) or [])
    excess_reason = str(bill.get(BX.REASON_KEY) or "")

    if request.method == "POST":
        date_val = (request.form.get("date") or date_val).strip()
        notes_val = (request.form.get("notes") or "").strip()
        excess_reason = BX.read_reason(request.form)
        # The RA number on EDIT (27 Nov 2026, §0 ninety-third block): its own
        # always passes; any other positive number no other bill on this
        # schedule carries (cancelled included) is accepted, under the edit
        # permission itself. Read first: the claim's "earlier" set follows it.
        new_ra, ra_err = DN.validate_ra_no(
            ra_nos_in_use(boq_id, exclude_ra_id=id),
            request.form.get("ra_no_typed"), own_ra, _ra_may_renumber())
        if not ra_err:
            prev = claimed_by_line(boq_id, exclude_ra_id=id, before_ra_no=new_ra)
        claims, raw_lines, error = _validate(
            request.form.get("ra_json", ""), boq, leg, prev, exclude_ra_id=id,
            dc_caps=dc_caps, excess_reason=excess_reason, excess_out=excess)
        entered = _posted(raw_lines)
        if ra_err:
            new_ra, error = own_ra, _also(error, ra_err) if isinstance(
                error, ReasonNeeded) else (error or ra_err)
        # The Tally number (17 Nov 2026): read only when the form drew the box.
        ti_was = str(bill.get("tax_invoice_ref") or "")
        ti_now = ti_was
        if not error and TN.FIELD in request.form and not _in_live_merge(bill):
            ti_now, error = TN.validate(request.form.get(TN.FIELD), current=ti_was,
                                        coll="ra_bills", rec_id=id,
                                        required=bool(ti_was),
                                        may=_ra_auth().may_type_ti_number())

        if not error:
            if new_ra != own_ra:
                _apply_renumber(bill, own_ra, new_ra)
            tax_invoice_ref = ti_now
            TN.record_change(bill, ti_was, ti_now,
                             str((_ra_auth().current_user() or {}).get("id") or ""))
            po_ref = (request.form.get("po_ref") if request.form.get("po_ref") is not None else bill.get("po_ref", "")).strip()
            po_date = (request.form.get("po_date") if request.form.get("po_date") is not None else bill.get("po_date", "")).strip()
            tax_type = (request.form.get("tax_type") or bill.get("tax_type") or "cgst_sgst").strip()
            cgst_rate = float(BQ._num(request.form.get("cgst_rate"), bill.get("cgst_rate", 9.0)))
            sgst_rate = float(BQ._num(request.form.get("sgst_rate"), bill.get("sgst_rate", 9.0)))
            igst_rate = float(BQ._num(request.form.get("igst_rate"), bill.get("igst_rate", 18.0)))

            # The tick (31 Oct 2026): what the edit form posted, else the
            # bill's stored choice; a bill without one rounded (legacy True).
            round_on = _RO().form_choice(request.form,
                                         legacy=_RO().is_on(bill, True))
            tax_info = compute_tax_totals(claims, bill.get("deductions") or [],
                                          tax_type=tax_type, cgst_rate=cgst_rate,
                                          sgst_rate=sgst_rate, igst_rate=igst_rate,
                                          round_on=round_on)
            if "round_off_on" in bill or request.form.get(_RO().MARK) is not None:
                bill["round_off_on"] = round_on
            bill["claims"] = claims
            bill["claim_subtotal"] = tax_info["claim_subtotal"]
            bill["deductions"] = tax_info["deductions"]
            bill["deduction_total"] = tax_info["deduction_total"]
            bill["net_payable"] = tax_info["net_payable"]
            bill["tax_type"] = tax_info["tax_type"]
            bill["cgst_rate"] = tax_info["cgst_rate"]
            bill["sgst_rate"] = tax_info["sgst_rate"]
            bill["igst_rate"] = tax_info["igst_rate"]
            bill["cgst_amount"] = tax_info["cgst_amount"]
            bill["sgst_amount"] = tax_info["sgst_amount"]
            bill["igst_amount"] = tax_info["igst_amount"]
            bill["tax_amount"] = tax_info["tax_amount"]
            bill["tax_slabs"] = tax_info["tax_slabs"]
            bill["rounding_off"] = tax_info["rounding_off"]
            bill["grand_total"] = tax_info["grand_total"]
            BX.stamp(bill, excess, excess_reason)
            TN.keep_counter("RI", str(bill.get("fy") or ""),
                            lambda: bill.__setitem__("tax_invoice_ref", tax_invoice_ref))
            bill["po_ref"] = po_ref
            bill["po_date"] = po_date
            bill["date"] = date_val
            bill["notes"] = notes_val
            # `prev_balance` / `prev_balance_refs` are deliberately NOT in this
            # list and must not be added to it. They were frozen by
            # `create_ra()` and they are a statement about OTHER bills, so
            # editing this bill's own claim has no business moving them — and
            # this bill may already have been printed and sent. Recomputing
            # here would make "the snapshot never moves" true only until
            # somebody opened the edit form. `prev_balance_drift()` is how a
            # stale figure is surfaced instead.
            return redirect(url_for("ra.view_ra", id=id,
                                    msg="RA bill updated.", type="success"))

    _ra_box = (
        DN.NUMBER_STYLES
        + '<div class="form-group" style="max-width:16rem;margin:.6rem 0;">'
        '<label for="ra_no_typed">RA No.</label>'
        + DN.ra_no_field(int(bill.get("ra_no") or 0), may_override=_ra_may_renumber(),
                         typed=(request.form.get("ra_no_typed") or "")
                         if request.method == "POST" else "")
        + "</div>"
        + _ti_box((request.form.get(TN.FIELD) if request.method == "POST"
                   else None) or str(bill.get("tax_invoice_ref") or ""), bill)
        + BX.warning_html(excess, excess_reason))
    return _entry_form(
        boq, leg, prev, entered, error,
        action=url_for("ra.edit_ra", id=id),
        hidden_html=_ra_box,
        ra_no=bill.get("ra_no"),
        back_url=url_for("ra.view_ra", id=id),
        date_val=date_val, notes_val=notes_val,
        submit_label="Save changes",
        source_html=source_html, tail_html=tail_html,
        cap_html=cap_note_html(boq_id, leg),
        round_on=_RO().form_choice(request.form, legacy=_RO().is_on(bill, True))
        if request.method == "POST" else _RO().is_on(bill, True))


@ra_bp.route("/view/<id>")
def view_ra(id: str):
    """
    One RA bill on screen.

    **Not the printed document** — that is step 4, and this deliberately is not
    it: no A4 sheet, no letterhead, no `VIEW_DOC_STYLES`. This is the page you
    land on after saving, and the one `boq.view_boq()`'s RA chips point at.

    Item numbers here are the ones SNAPSHOT on each claim row, not the BOQ's
    current numbers. A revision may renumber freely, and this page is a record
    of what was claimed — so it shows what the bill said when it was made, and
    flags any line whose number has since moved rather than silently adopting
    the new one.
    """
    bill = STORE["ra_bills"].get(id)
    if not bill:
        return redirect(url_for("ra.create_ra",
                                msg="That RA bill no longer exists.", type="error"))

    boq_id = str(bill.get("boq_id") or "")
    live = approved_labels(boq_id)

    rows = []
    for c in bill.get("claims") or []:
        lid = c.get("line_id", "")
        snap = BQ._item_no(c.get("item_no"))
        now = live.get(lid, "")
        # The snapshot is what prints. A divergence is shown beside it rather
        # than replacing it — the document said 17 and must go on saying 17.
        moved = (f' <span class="fh-sec" title="Renumbered by a later BOQ '
                 f'revision">(now {_esc(now)})</span>') if now and now != snap else ""
        warn = ' &#9888;' if c.get("rate_varies") else ""
        rows.append(
            f'<tr><td class="cl-no">{_esc(snap)}{moved}</td>'
            f'<td class="cl-desc">{_esc(c.get("description"))[:160]}</td>'
            f'<td class="cl-unit">{_esc(c.get("unit"))}</td>'
            f'<td class="cl-num">{_qty(c.get("approved_qty"))}</td>'
            f'<td class="cl-num">{_qty(c.get("prev_qty"))}</td>'
            f'<td class="cl-num">{_qty(c.get("qty"))}</td>'
            f'<td class="cl-num">{_inr(c.get("rate") or 0.0)}{warn}</td>'
            f'<td class="cl-num">{_qty(c.get("balance_qty"))}</td>'
            f'<td class="cl-amt">{_inr(c.get("amount") or 0.0)}</td></tr>')

    varies = sum(1 for c in bill.get("claims") or [] if c.get("rate_varies"))
    rate_note = ""
    if varies:
        rate_note = (
            f'<div class="form-hint"><span class="fh-icon">&#9888;</span>'
            f'<span><b>{varies} line{"" if varies == 1 else "s"} claimed at a '
            f'rate that differs from the approved BOQ.</b> That is allowed &mdash; '
            f'rates legitimately move on approved variations &mdash; and is '
            f'recorded on the bill rather than blocked.</span></div>')

    # The lock notice. Whichever gate is shut, the reason is stated in words at
    # the top of the page rather than being left to a greyed-out button — a
    # control that vanishes teaches nothing about why.
    can_ed, edit_why = can_edit(bill)
    lock_html = (f'<div class="frozen-note"><span>&#128274;</span>'
                 f'<span>{_esc(edit_why)}</span></div>') if not can_ed else ""

    def _gated(label: str, endpoint: str, allowed: bool, why: str) -> str:
        """
        A control that is **always present**, and carries its refusal when it is
        not available. The house rule: refuse with the reason on the control
        rather than hiding it, because a button that vanishes teaches nothing
        about why it went.
        """
        if allowed:
            return f'<a class="btn btn-ghost" href="{url_for(endpoint, id=id)}">{label}</a>'
        return (f'<span class="btn btn-ghost" style="opacity:.55;cursor:not-allowed;" '
                f'title="{_esc(why)}">{label}</span>')

    del_allowed, del_why = can_delete(bill)
    iss_allowed, iss_why = can_issue(bill)
    can_allowed, can_why = can_cancel(bill)

    del_btn = _gated("Delete", "ra.delete_ra", del_allowed, del_why)
    edit_btn = _gated("Edit claim", "ra.edit_ra", can_ed, edit_why)
    # 27 Nov 2026, §0 ninety-third block: a live bill whose claim is locked
    # can still have its RA NUMBER corrected, at the same route. Drawn only
    # when the claim edit is shut, so a draft's page is as it was.
    if not can_ed and not is_cancelled(bill) and _ra_auth().can_reach("ra.edit_ra"):
        edit_btn += (f'<a class="btn btn-ghost" href="{url_for("ra.edit_ra", id=id)}">'
                     f'&#9998; RA number</a>')
    # 31 Oct 2026, §0 sixty-fourth block, Part 2 — the issued bill's tax
    # invoice text. Drawn ONLY on an issued, live bill (so a draft's page and
    # a cancelled one's are byte-for-byte as they were), and only for a
    # reader the gate admits. Beside it, the edit-after-issue band.
    if can_edit_text(bill)[0] and _ra_auth().can_reach("ra.edit_text"):
        edit_btn += (f'<a class="btn btn-ghost" href="{url_for("ra.edit_text", id=id)}">'
                     f'&#9998; Invoice details</a>')
    issue_btn = _gated("&#10003; Issue", "ra.issue_ra", iss_allowed, iss_why)
    cancel_btn = _gated("&#10007; Cancel", "ra.cancel_ra", can_allowed, can_why)
    if set_merge_of(bill) is not None:
        # A leg of a set: the control names what it really does (Part D).
        cancel_btn = (f'<a class="btn btn-ghost" href="{url_for("ra.cancel_ra", id=id)}">'
                      f'&#10007; Cancel both legs &amp; the tax invoice</a>')
    print_btn = f'<a class="btn" href="{url_for("ra.print_ra", id=id)}" style="background:#0284c7;color:#fff;border:none;">&#128438; Print / Tax Invoice</a>'
    # HSN / SAC (29 October 2026, §0 fifty-ninth block, A1). `_gated()`'s own
    # rule: present with its refusal on it rather than hidden. A cancelled
    # bill's claims are the record of what was withdrawn.
    hsn_ok = not is_cancelled(bill)
    hsn_btn = _gated("HSN / SAC", "ra.fill_hsn", hsn_ok,
                     "A cancelled bill's claims are the record of what was "
                     "withdrawn and are not editable.")
    hsn_note = (HF.screen_note(_hsn_entries(bill),
                               url_for("ra.fill_hsn", id=id) if hsn_ok else "",
                               "RA bill") if hsn_ok else "")

    # The cancellation band. Loud, at the top, and it names the reason — a
    # cancelled bill that looks like a live one on screen is how somebody sends
    # a withdrawn claim a second time.
    cancelled_html = ""
    if is_cancelled(bill):
        cancelled_html = (
            f'<div class="alert error"><b>RA{_esc(bill.get("ra_no"))} is '
            f'cancelled.</b> Withdrawn on '
            f'{_esc(bill.get("cancelled_on") or "an unrecorded date")}'
            f'{" &mdash; " + _esc(bill.get("cancel_reason")) if bill.get("cancel_reason") else ""}. '
            f'Its quantities have been released back onto the BOQ balances and '
            f'it is excluded from every total. The number RA{_esc(bill.get("ra_no"))} '
            f'stays spent and is never reissued.</div>')

    # ── Receipts against this bill ──────────────────────────────────────────
    #
    # A CURRENT-STATE screen, so unlike the printed document it is computed
    # live. That split is the whole design: `/ra/print` prints what the bill
    # said, this page shows where the money actually stands today, and
    # `prev_balance_drift()` below is what makes it visible when the two have
    # come apart. `url_for("receipt.…")` and a direct read of the receipts
    # collection keep the arrow one-way — ra.py does not import receipt.py.
    rc_rows = receipts_for(id)
    rc_received = received_against(id)
    rc_outstanding = outstanding_of(bill)
    rc_body = "".join(
        f'<tr><td class="cl-no">{_esc(r.get("ref"))}</td>'
        f'<td class="cl-desc">{_esc(r.get("date"))}</td>'
        f'<td class="cl-unit">{_esc(RECEIPT_MODE_LABELS.get(str(r.get("mode") or ""), r.get("mode") or ""))}</td>'
        f'<td class="cl-desc">{_esc(r.get("instrument_ref")) or "&mdash;"}</td>'
        f'<td class="cl-amt">{_inr(r.get("amount") or 0.0)}</td>'
        # A5. An em dash where there is none, so an ordinary ledger looks
        # exactly as it did and a write-off cannot hide inside one.
        f'<td class="cl-amt">{_inr(r.get("write_off")) if r.get("write_off") else "&mdash;"}</td>'
        f'<td><a class="btn btn-ghost" href="{url_for("receipt.edit_receipt", id=rid)}">Edit</a> '
        f'<a class="btn btn-ghost" href="{url_for("receipt.delete_receipt", id=rid)}">Delete</a></td></tr>'
        for rid, r in rc_rows)
    rc_empty = ('<tr><td colspan="7" style="color:var(--muted);">'
                'Nothing received against this bill yet.</td></tr>')

    # **Money is only ever received against an ISSUED bill.** A draft has not
    # been sent, so nothing can have been paid against it; a cancelled one has
    # been withdrawn. `receipt.new_receipt()` refuses both at the route — this
    # is the same rule stated on the control, so the operator is told before
    # clicking rather than after. The button is disabled, never hidden.
    if is_issued(bill):
        rc_add_btn = (f'<a class="btn" href="{url_for("receipt.new_receipt", ra=id)}">'
                      f'&#43; Record a payment</a>')
    else:
        rc_add_btn = (
            f'<span class="btn" style="opacity:.55;cursor:not-allowed;" '
            f'title="{_esc(can_receipt(bill)[1])}">&#43; Record a payment</span>')

    # The drift notice. A receipt corrected after a later bill froze its effect
    # does not restate that bill — this says so rather than letting the two
    # figures disagree in silence. DOMAIN.md §6: surface it, never correct it.
    stored_pb, live_pb, pb_drifted = prev_balance_drift(bill)
    drift_note = ""
    if pb_drifted and is_account_model(bill) and is_draft(bill):
        drift_note = (
            f'<div class="form-hint"><span class="fh-icon">&#9888;</span>'
            f'<span><b>The BOQ running account has moved since this draft took '
            f'its balance:</b> it carries {_esc(_inr(stored_pb))}, the account '
            f'now stands at {_esc(_inr(live_pb))}. Use <b>Refresh balance</b> '
            f'before issuing it.</span></div>')
    elif pb_drifted and is_account_model(bill):
        # 27 Nov 2026, §0 ninety-third block: an ISSUED running-account bill
        # whose earlier bills changed (a gap number raised below it, or a bill
        # renumbered across it). The receipts band's shape and stance.
        drift_note = (
            f'<div class="form-hint"><span class="fh-icon">&#9888;</span>'
            f'<span><b>This bill was issued carrying a balance of '
            f'{_esc(_inr(stored_pb))}; the bills numbered below RA'
            f'{_esc(bill.get("ra_no"))} now give {_esc(_inr(live_pb))}.</b> '
            f'The figure on the issued document is deliberately <b>not</b> '
            f'restated: a document already sent says what it said. Correct '
            f'the position on the next bill.</span></div>')
    elif pb_drifted and not is_account_model(bill):
        drift_note = (
            f'<div class="form-hint"><span class="fh-icon">&#9888;</span>'
            f'<span><b>This bill was issued stating a previous balance of '
            f'{_esc(_inr(stored_pb))}; the ledger now computes '
            f'{_esc(_inr(live_pb))}.</b> A receipt has been corrected or removed '
            f'since. The figure printed on the bill is deliberately left as '
            f'issued &mdash; a document already sent is not restated. Correct '
            f'the position on the next bill.</span></div>')

    # The SAME band, one field over. A BOQ's party fields can now be corrected
    # while a cancelled bill stands against it (`party_lock_bills()`), so this
    # is the surface that stops the correction being silent. Deliberately the
    # receipts band's shape and wording rather than a second design: an
    # operator who has met one has met both.
    # 27 Nov 2026, §0 ninety-third block: the SAME band for the frozen
    # "already claimed" (Previous) column. "Earlier" is the bills numbered
    # below this one; when that set has changed since the bill was saved,
    # both figures are named and the stored one is left standing.
    cl_rows = claimed_drift(bill)
    if cl_rows:
        pairs = "; ".join(
            f'item {_esc(item) or "(no number)"}: on this bill '
            f'<b>{_esc(_qty(was))}</b>, on the bills below RA'
            f'{_esc(bill.get("ra_no"))} now <b>{_esc(_qty(now))}</b>'
            for item, was, now in cl_rows)
        drift_note += (
            f'<div class="form-hint ra-claimed-drift"><span class="fh-icon">&#9888;</span>'
            f'<span><b>The quantity already claimed before this bill has changed '
            f'since it was saved.</b> {pairs}. The bill carries its own figures, '
            f'frozen at save, and the issued document is deliberately <b>not</b> '
            f'restated. The cumulative BOQ check still counts every bill on this '
            f'schedule.</span></div>')

    party_rows = party_drift(bill)
    if party_rows:
        pairs = "; ".join(
            f'{_esc(label)} &mdash; on this bill '
            f'<b>{_esc(was) or "(blank)"}</b>, on the schedule now '
            f'<b>{_esc(now) or "(blank)"}</b>'
            for label, was, now in party_rows)
        drift_note += (
            f'<div class="form-hint"><span class="fh-icon">&#9888;</span>'
            f'<span><b>The schedule\'s customer details have been edited since '
            f'this bill was issued.</b> {pairs}. The bill carries its own copy, '
            f'frozen at save, and is deliberately <b>not</b> restated &mdash; a '
            f'document already sent says what it said. The current details are '
            f'what a new bill would carry.</span></div>')

    pb_html = ""
    if is_account_model(bill):
        # 26 Nov 2026: the running-account snapshot, named, never a bare minus.
        refresh = ""
        if is_draft(bill):
            refresh = (f'<form method="POST" action="{url_for("ra.refresh_balance", id=id)}" '
                       f'style="display:inline;margin-left:.5rem;">'
                       f'<button class="btn btn-ghost" type="submit">&#8635; Refresh balance'
                       f'</button></form>')
        pb_html = (
            f'<span><b>BOQ balance carried onto this bill '
            f'({_esc(balance_label(stored_pb))})</b> '
            f'<span class="ra-tot">{_inr(abs(stored_pb))}</span>{refresh}</span>'
            f'<span style="color:var(--muted);font-size:.72rem;">'
            f'running account as on {_esc(bill.get("prev_balance_as_of") or bill.get("date"))}'
            f'</span>')
    elif "prev_balance" in bill:
        refs = [str(r) for r in (bill.get("prev_balance_refs") or []) if str(r or "").strip()]
        pb_html = (
            f'<span><b>Previous balance carried onto this bill</b> '
            f'<span class="ra-tot">{_inr(stored_pb)}</span></span>'
            f'<span style="color:var(--muted);font-size:.72rem;">'
            f'{_esc(", ".join(refs)) if refs else "nothing outstanding when this bill was raised"}'
            f'</span>')

    return _shell(f"RA{bill.get('ra_no')}", f"""
  <div class="page-top">
    <h1>RA{_esc(bill.get('ra_no'))} <span>&middot; {_esc(bill.get('leg'))}</span></h1>
    <div style="display:flex;gap:.7rem;">
      <a href="{url_for('boq.view_boq', id=boq_id)}" class="btn btn-ghost">&#8592; BOQ</a>
      {edit_btn}{issue_btn}{hsn_btn}{cancel_btn}{print_btn}{del_btn}
    </div>
  </div>
  {_flash()}
  {HF.NOTE_CSS if hsn_note else ""}{hsn_note}{_ra_editlog().band(bill, "tax invoice")}{TN.history_html(bill)}{TN.history_html(bill, kind="ra")}{BX.band_html(bill)}
  {cancelled_html}
  {lock_html}
  {rate_note}
  {drift_note}
  {MS.pre_measurement_marker(bill)}{_source_band_html(bill)}
  {approval.panel("ra", bill)}
  <div class="ra-meta">
    <div class="ra-fact"><b>Our reference</b><span>{_esc(bill.get('ref'))}</span></div>
    <div class="ra-fact"><b>Date</b><span>{_esc(bill.get('date'))}</span></div>
    <div class="ra-fact"><b>Against</b><span>{_esc(bill.get('boq_ref'))} &middot; rev {_esc(bill.get('boq_rev_no'))}</span></div>
    <div class="ra-fact"><b>Project</b><span>{_esc(bill.get('project_name'))}</span></div>
    <div class="ra-fact"><b>Status</b><span>{status_badge(bill)}</span></div>
    {_ti_fact_html(bill)}
    <div class="ra-fact"><b>{"Cancelled on" if is_cancelled(bill) else "Issued on"}</b><span>{_esc((bill.get('cancelled_on') if is_cancelled(bill) else bill.get('issued_on')) or '') or "&mdash;"}</span></div>
  </div>
  <div class="form-section">
    <div class="section-title">&#128200; Claim</div>
    <div class="cl-wrap"><table class="claims">
      <thead><tr>
        <th>Item</th><th>Description</th><th>Unit</th>
        <th style="text-align:right;">Approved</th>
        <th style="text-align:right;">Previous</th>
        <th style="text-align:right;">This claim</th>
        <th style="text-align:right;">Rate</th>
        <th style="text-align:right;">Balance</th>
        <th style="text-align:right;">Amount</th>
      </tr></thead>
      <tbody>{"".join(rows)}</tbody>
    </table></div>
    <div class="ra-foot">
      <span><b>Claim total</b> <span class="ra-tot">{_inr(bill.get('claim_subtotal') or 0.0)}</span></span>
      <span><b>Deductions</b> <span class="ra-tot">{_inr(bill.get('deduction_total') or 0.0)}</span></span>
      <span><b>Net payable</b> <span class="ra-tot">{_inr(bill.get('net_payable') or 0.0)}</span></span>
    </div>
  </div>
  <div class="form-section">
    <div class="section-title">&#9986; Deductions</div>
    {_deductions_block(bill)}
  </div>
  <div class="form-section">
    <div class="section-title">&#128176; Receipts against this bill</div>
    <div class="cl-wrap"><table class="claims">
      <thead><tr>
        <th>Receipt</th><th>Received on</th><th>Mode</th><th>Instrument</th>
        <th style="text-align:right;">Amount</th>
        <th style="text-align:right;">Written off</th><th></th>
      </tr></thead>
      <tbody>{rc_body or rc_empty}</tbody>
    </table></div>
    <div class="ra-foot">
      <span><b>Bill grand total</b> <span class="ra-tot">{_inr(bill.get('grand_total') or 0.0)}</span></span>
      <span><b>Received</b> <span class="ra-tot">{_inr(rc_received)}</span></span>
      <span><b>Outstanding on this bill</b> <span class="ra-tot">{_inr(rc_outstanding)}</span></span>
      {pb_html}
    </div>
    <div style="margin-top:.8rem;">
      {rc_add_btn}
      <a class="btn btn-ghost" href="{url_for('receipt.list_receipts', boq=boq_id)}">Project ledger</a>
      <a class="btn btn-ghost" href="{url_for('receipt.statement', boq=boq_id)}">Statement of account</a>
    </div>
    <p style="font-size:.75rem;color:var(--muted);margin-top:.6rem;">
      Outstanding is computed live from the receipts ledger. The
      <b>previous balance printed on a bill</b> is not &mdash; that is frozen on
      the bill when it is raised, and a receipt entered afterwards never
      rewrites a document already sent.
    </p>
  </div>
  <p style="font-size:.75rem;color:var(--muted);">
    This is a working view. <a href="{url_for('ra.print_ra', id=id)}">Click here to view/print the Tax Invoice</a>.
  </p>""")


@ra_bp.route("/print/<id>")
def print_ra(id: str):
    """
    The printed RA bill tax invoice document.

    Modeled on the client's as-submitted RA2.pdf (DOMAIN.md §4), and rendered
    **on the same A4 sheet as every other document this office issues** —
    `docsheet.py` supplies the letterhead, the party block, the items-table
    shell, the totals rows, the amount in words, the bank block and the
    signature panel. It used to carry a layout entirely of its own (a
    `.doc-paper` card in Inter over a slate palette) which matched nothing else
    the client receives; the sheet is the fix, and the change is measured by
    `tests/test_print_golden.py`.

    What is **not** shared, and stays here because it is this chain's:

    - the two independent series — a Tax Invoice No. and an RA Bill No. on one
      page, counting separately (DOMAIN.md §4.2);
    - **per-line HSN/SAC**, snapshotted onto each claim row, and the per-slab
      CGST/SGST/IGST block computed off the rate each row stores. That is the
      difference the `invoice.py` prohibition rests on, and folding it into the
      shared layer would have smuggled the coupling back in (ABOUT.md §2d);
    - the sparse table — **only claimed lines**, with a parent specification
      line printed above its sub-items carrying no quantity and no rate
      (DOMAIN.md §4.6);
    - the previous-balance memo, below the Grand Total and outside the tax
      computation;
    - the DRAFT / CANCELLED overprint.

    **Every value on this page comes from the bill's own record.** That is the
    whole point of the snapshot: an issued tax invoice must render identically
    after the BOQ it was measured against is revised. The only thing read from
    the live BOQ is the specification-header *relation* — see the line table
    below — and `test_ra_print_immutability.py` asserts the property end to end.

    ⚠ **Place of supply is still absent and is not to be added here.** It is a
    Rule 46 field and its absence is real, but it decides CGST+SGST against
    IGST and that determination is pending the client's CA — ABOUT.md §7 gap
    15, CLIENT_CHANGES.md §3.1. Rendering this document on the statutory sheet
    does not make the question answered.
    """
    bill = STORE["ra_bills"].get(id)
    if not bill:
        return redirect(url_for("ra.list_ras", msg="That RA bill no longer exists.", type="error"))

    # ── CC-2 B7 — an unapproved document may be viewed, but not printed ─────
    #
    # Refused BY URL, not by hiding the Print button: hiding is not a gate
    # (B5), and `/ra/print/<id>` is a typeable address. `/ra/view/<id>` is
    # untouched and goes on rendering — B7 permits the viewing and refuses only
    # the printing.
    #
    # ⚠ **NARROWED 29 August 2026 (fifth override block): a DRAFT and a
    # CANCELLED bill print, and no other unapproved state does.** Pass D read
    # B7 strictly and took both away that morning; the block reversed it the
    # same day. The DRAFT overprint below is itself the safeguard B7 wants — a
    # working copy that cannot be mistaken for an issued document — so gating
    # the print removed the safeguard's purpose along with it, and a cancelled
    # bill is the audit record of a withdrawn claim rather than a claim. What
    # remains gated is the case B7 is actually about: an **issued** bill that
    # has not been approved. `approval.DOCUMENTS["ra"]["print_exempt_states"]`
    # is the whole of the exemption; ABOUT.md §2i carries the reasoning.
    may_print, why_not = approval.can_print("ra", bill)
    if not may_print:
        return redirect(url_for("ra.view_ra", id=id, msg=why_not, type="error"))

    boq_id = str(bill.get("boq_id") or "")
    boq = STORE["boqs"].get(boq_id) or {}
    claims = bill.get("claims") or []

    # Tax & monetary details (from stored record)
    tax_type = bill.get("tax_type", "cgst_sgst")
    cgst_rate = float(bill.get("cgst_rate") or 9.0)
    sgst_rate = float(bill.get("sgst_rate") or 9.0)
    igst_rate = float(bill.get("igst_rate") or 18.0)

    cgst_amount = float(bill.get("cgst_amount") or 0.0)
    sgst_amount = float(bill.get("sgst_amount") or 0.0)
    igst_amount = float(bill.get("igst_amount") or 0.0)
    tax_amount = float(bill.get("tax_amount") or (cgst_amount + sgst_amount + igst_amount))

    claim_subtotal = float(bill.get("claim_subtotal") or 0.0)
    deductions = bill.get("deductions") or []
    deduction_total = float(bill.get("deduction_total") or 0.0)
    net_payable = float(bill.get("net_payable") or (claim_subtotal - deduction_total))
    rounding_off = float(bill.get("rounding_off") or 0.0)
    grand_total = float(bill.get("grand_total") or (net_payable + tax_amount + rounding_off))

    # The carried balance — read off THIS BILL'S OWN RECORD, never recomputed
    # from `STORE["receipts"]`. That is the whole contract: entering, editing or
    # deleting a receipt after this bill was issued must leave the printed page
    # byte-identical, and `tests/test_receipts.py` asserts exactly that against
    # the rendered document.
    #
    # A bill written before the field has no key and prints no memo block at
    # all — not a zero. It never made the statement, and printing "Previous
    # Balance: 0.00" on it would be this document asserting a position it was
    # never issued with. Same contract as `tax_slabs` above.
    has_prev_balance = "prev_balance" in bill
    prev_balance = float(bill.get("prev_balance") or 0.0)
    total_with_prev = round(grand_total + prev_balance, 2)

    # `quotation._amount_in_words()` already returns its own "INR " prefix —
    # the document printed "INR INR Nine Lakh …" until this stopped adding one.
    words = _amount_in_words(grand_total)

    # ── The lifecycle overprint ────────────────────────────────────────────
    #
    # **Only an ISSUED bill prints clean.** The other two states each get a
    # diagonal watermark and a band under the title, and both are `@media print`
    # -visible on purpose: the entire risk here is a working copy or a withdrawn
    # claim reaching the main contractor's desk looking like a live tax invoice.
    #
    # `print-color-adjust:exact` on the band, because a browser with backgrounds
    # switched off would otherwise print the paper's most important sentence as
    # black text on white — indistinguishable from the document body. The
    # watermark is drawn with a border and a colour rather than a fill so it
    # survives that setting regardless.
    status = status_of(bill)
    overprint_html = ""
    if status != "issued":
        if status == "cancelled":
            mark = "CANCELLED"
            band = (f"This bill was cancelled"
                    f"{' on ' + _esc(bill.get('cancelled_on')) if bill.get('cancelled_on') else ''}"
                    f"{' &mdash; ' + _esc(bill.get('cancel_reason')) if bill.get('cancel_reason') else ''}. "
                    f"It is not a demand for payment. The number "
                    f"RA{_esc(bill.get('ra_no'))} is not reissued.")
        else:
            mark = "DRAFT"
            band = ("This is a DRAFT and has not been issued. Its figures may "
                    "still change and it is not a demand for payment.")
        overprint_html = f"""
        <div class="lc-mark lc-{status}">{mark}</div>
        <div class="lc-band lc-{status}">{band}</div>"""

    # References
    #
    # ⚠ **THE FALLBACK IS A CLOSED HISTORICAL SET AND IT IS NOT REACHABLE FOR
    #   ANY BILL RAISED AFTER 3 SEPTEMBER 2026.** `create_ra()` mints
    #   `tax_invoice_ref` from `next_tax_invoice_ref()` whenever the operator
    #   leaves it blank, so from that date every new bill carries one and the
    #   first `or` always short-circuits. What survives here is the reading for
    #   records written **before** it — and for those, DOMAIN.md §4.2's
    #   prohibition is still being broken: `ref` is our document number, not a
    #   statutory serial, and the last branch is built from `ra_no` outright.
    #
    # ⚠ **IT SURVIVES DELIBERATELY, AND REMOVING IT WOULD BE THE WORSE BUG.**
    #   These bills have been printed and sent. A tax invoice number that has
    #   been quoted in somebody else's books cannot be silently replaced — and
    #   printing a dash where a number used to be is the same act with a
    #   different result. **The owner decides whether any of them is backfilled**
    #   (first `CLIENT_CHANGES.md` §0 block of 3 September 2026, which reserves
    #   that decision in terms and authorises no backfill tool). This is the same
    #   treatment `pre_measurement` and `created_by` give their own grandfathered
    #   sets: count the set, close it, and leave the records alone.
    #
    #   `tests/test_ra_tax_invoice_ref.py` pins **both** halves — that a new bill
    #   never reaches this line, and that a legacy bill still renders exactly
    #   what it rendered before.
    tax_inv_ref = bill.get("tax_invoice_ref") or bill.get("ref") or f"SF/RA/{bill.get('fy') or '26-27'}/{int(bill.get('ra_no') or 1):04d}"
    tax_inv_date = bill.get("tax_invoice_date") or bill.get("date") or ""
    # (`po_ref` / `po_date` are rendered below as `po_ref_disp` / `po_date_disp`,
    # which escape as well as defaulting. There is deliberately no second,
    # unescaped pair of the same name sitting here waiting to be picked up.)

    # Company & Customer details.
    #
    # No `or boq.get(...)` fallback on any of these. `create_ra()` copies all six
    # onto the bill at issue precisely so the document does not depend on the
    # schedule still saying the same thing; reading the live BOQ when the copy is
    # blank reintroduces exactly that dependency, and it does it silently on the
    # only bills where it can matter. A blank copy prints an em dash and says so.
    #
    # The seller half is read from `branding`, which is where `/settings` puts
    # the company identity — the same module and the same render-time read the
    # bank block below already uses. It carried a hardcoded GSTIN and a
    # hardcoded State until this, and printed both on the face of a tax invoice
    # — a document saying the company supplies from somewhere it has never
    # traded. `tests/test_ra_seller_identity.py` fails if either comes back,
    # which is why neither is named here even in a comment.
    # There is no fallback behind these on purpose: a fallback is how a literal
    # survives, and an identity this document cannot read is a thing the
    # operator must see and go fix at /settings.
    #
    # The State is DERIVED from the GSTIN rather than stored beside it — the
    # first two digits are the State of registration by construction, so there
    # is no second field to disagree with the first. `invoice._supplier_state()`
    # reaches the same answer the same way on the sell side; the table itself
    # lives in `pipeline.py` because neither chain may import the other.
    seller_gstin_disp = _esc(B.COMPANY_GSTIN or "") or "&mdash;"
    seller_state_disp = _esc(P.gstin_state_label(B.COMPANY_GSTIN)) or "&mdash;"
    seller_addr_disp = _esc(B.COMPANY_ADDR or "") or "&mdash;"
    buyer_name_disp = _esc(bill.get("account_name") or "") or "&mdash;"
    buyer_gstin_disp = _esc(bill.get("bill_gstin") or "") or "&mdash;"
    project_name_disp = _esc(bill.get("project_name") or "") or "&mdash;"
    site_location_disp = _esc(bill.get("site_location") or "") or "&mdash;"
    contact_person_disp = _esc(bill.get("contact_person") or "") or "&mdash;"
    to_address_disp = _esc(bill.get("to") or "") or "&mdash;"
    po_ref_disp = _esc(bill.get("po_ref") or "") or "&mdash;"
    po_date_disp = _esc(bill.get("po_date") or "") or "&mdash;"

    # ── The line table ─────────────────────────────────────────────────────
    #
    # **Driven by `bill["claims"]`, never by the BOQ's live `line_items`.** This
    # is an issued tax invoice, and every figure, unit, description, item number
    # and HSN/SAC on it is the snapshot taken at save (ABOUT.md §3) — the same
    # rule `/ra/view` already follows. Iterating the BOQ instead made the
    # document a view of the *current* schedule three ways at once: it printed
    # the live item number over the snapshot, it reordered with the BOQ, and a
    # line dropped from the BOQ vanished from the table while its amount stayed
    # inside the Claim Subtotal — an invoice whose rows did not add up to its
    # own total.
    #
    # The BOQ is consulted for exactly ONE thing: **which specification header a
    # claimed line sits under.** That is a relation (`parent_item_no`), not a
    # value, and no claim row carries it. Nothing else is read from there.
    # It is `boq.parent_index()`, THE parent rule (30 September 2026) — same
    # section, nearest above on a repeated number — and not a lookup of its own.
    live_lines = boq.get("line_items") or []
    live_parents = BQ.parent_index(live_lines)
    live_at = {}
    for k, li in enumerate(live_lines):
        if li.get("is_header"):
            continue
        lid = BQ._line_id(li.get("line_id"))
        if lid:
            live_at[lid] = k

    table_rows_html = ""
    last_header_key = None
    for idx, c in enumerate(claims, 1):
        # The header lookup. Only the relation crosses over — the claim's own
        # id resolves to its BOQ line, whose parent (by the rule) is the header.
        at = live_at.get(BQ._line_id(c.get("line_id")))
        header_key = live_parents[at] if at is not None else None
        hdr = (live_lines[header_key]
               if header_key is not None and header_key >= 0
               and live_lines[header_key].get("is_header") else None)

        if hdr is not None and header_key != last_header_key:
            # Printed in full, never truncated — `boq.view_boq()` prints the
            # same paragraph in full, and an ellipsis in the middle of a
            # specification clause on a tax invoice is a document that says
            # something other than what was agreed.
            #
            # `.row-assembly` is the sheet's own class for a row that heads a
            # group, so a specification clause looks here exactly like an
            # assembly does on a tax invoice. It carries **no quantity and no
            # rate** (DOMAIN.md §2.2): it is a heading with legal weight, not a
            # billable line, and the six numeric columns are spanned rather
            # than left as a row of blanks that reads as missing data.
            table_rows_html += f"""
        <tr class="row-assembly">
          <td class="c-sno"></td>
          <td class="c-partno">{_esc(BQ._item_no(hdr.get("item_no")))}</td>
          <td colspan="6" class="c-desc">{_esc((hdr.get("description") or "").strip())}</td>
        </tr>"""
        last_header_key = header_key

        hsn_sac = (c.get("hsn_sac") or "").strip()
        # ⚠ **A blank code prints an EM-DASH from 29 October 2026**
        #   (CLIENT_CHANGES.md §0 **fifty-ninth** block, A1) — an intended
        #   print change that moved this bill's golden. It printed the house
        #   amber chip until then, which is for a statutory detail only
        #   `/settings` can answer; a claim's missing SAC is fillable on the
        #   bill itself from the same pass (`/ra/hsn/<id>`). Rule 46(g) still
        #   holds and the screen note above the sheet still says so — it is
        #   just never printed. The line it replaced, verbatim:
        #       hsn_display = _esc(hsn_sac) if hsn_sac else B.field("", "HSN/SAC code")
        hsn_display = HF.print_cell(hsn_sac)
        qty = float(c.get("qty") or 0.0)
        rate = float(c.get("rate") or 0.0)
        amt = float(c.get("amount") or (qty * rate))

        table_rows_html += f"""
        <tr class="row-item">
          <td class="c-sno">{idx}</td>
          <td class="c-partno">{_esc(BQ._item_no(c.get('item_no')))}</td>
          <td class="c-desc">{_esc(c.get('description'))}</td>
          <td class="c-hsn">{hsn_display}</td>
          <td class="c-qty">{BQ._fmt_qty(qty)}</td>
          <td class="c-unit">{_esc(c.get('unit'))}</td>
          <td class="c-price">{_inr(rate)}</td>
          <td class="c-total">{_inr(amt)}</td>
        </tr>"""

    # Deductions block rows
    deductions_rows_html = ""
    for d in deductions:
        lbl = d.get("label") or d.get("code") or "Deduction"
        damt = float(d.get("amount") or 0.0)
        deductions_rows_html += DS.sum_row(f"Less: {_esc(lbl)}", f"&#8722;&nbsp;{_inr(damt)}")

    # Tax block rows
    #
    # A bill at ONE rate — which is every bill the client has actually sent us —
    # prints exactly the markup it always has: `CGST @ 9%` over its amount. That
    # is the format they recognise and it is deliberately not modernised.
    #
    # A bill mixing rates cannot state a single one, so it gains a rate-wise
    # breakdown above the totals and the total lines drop their rate label. The
    # slabs are read off the RECORD (`tax_slabs`, frozen at save) and never
    # recomputed here — the same rule as every other figure on this sheet. A
    # bill written before that field has no key, so `slabs` is empty, `multi` is
    # False, and it renders byte-for-byte as it did the day it was issued.
    slabs = bill.get("tax_slabs") or []
    multi = len(slabs) > 1

    igst_label = "Total IGST" if multi else f"IGST @ {igst_rate:g}%"
    cgst_label = "Total CGST" if multi else f"CGST @ {cgst_rate:g}%"
    sgst_label = "Total SGST" if multi else f"SGST @ {sgst_rate:g}%"

    if tax_type == "igst":
        tax_rows_html = DS.sum_row(igst_label, _inr(igst_amount))
    else:
        tax_rows_html = (DS.sum_row(cgst_label, _inr(cgst_amount)) +
                         DS.sum_row(sgst_label, _inr(sgst_amount)))

    if multi:
        slab_rows_html = ""
        for s in slabs:
            codes = ", ".join(s.get("hsn_sac") or [])
            hsn_note = f" &middot; {_esc(codes)}" if codes else ""
            rate_pct = float(s.get("gst_rate") or 0.0)
            if tax_type == "igst":
                heads = f"IGST {float(s.get('igst_rate') or 0.0):g}%"
                head_amt = float(s.get("igst_amount") or 0.0)
            else:
                heads = (f"CGST {float(s.get('cgst_rate') or 0.0):g}% + "
                         f"SGST {float(s.get('sgst_rate') or 0.0):g}%")
                head_amt = float(s.get("tax_amount") or 0.0)
            # The slab's taxable value and its tax, on one row. GSTR-1 is filed
            # rate-wise off exactly these figures, so each is the *stored* one
            # and the column adds to the total beneath it.
            slab_rows_html += DS.sum_row(
                f"Taxable @ {rate_pct:g}% ({heads}){hsn_note} &mdash; "
                f"{_inr(float(s.get('taxable_value') or 0.0))}",
                _inr(head_amt))
        tax_rows_html = slab_rows_html + tax_rows_html

    # The previous-balance memo. Rendered BELOW the Grand Total and visually
    # outside the tax computation, because that is what it is: a statement of
    # what is still outstanding on earlier bills, not a charge on this one.
    #
    # It is not added into any taxable figure, and the "Total Due" beneath it is
    # arithmetic over two figures both stored on this record — it is not a new
    # taxable value and carries no tax of its own. The arrears were taxed on the
    # bill that first claimed them; taxing them again here would charge GST
    # twice on one supply.
    #
    # Nothing prints when the stored balance is nil, and nothing prints at all
    # on a bill written before the field: silence is the correct rendering of
    # "this document made no such statement".
    prev_balance_html = ""
    if is_account_model(bill):
        # ⚠ 26 Nov 2026, §0 ninety-second block — a bill snapshotted from the
        #   BOQ's RUNNING ACCOUNT prints the client's wording, below the grand
        #   total and outside the tax block. Every bill without the mark
        #   (every bill created before the block) takes the branch below,
        #   untouched, so its print is byte-identical to the day it issued.
        prev_balance_html = account_memo_html(grand_total, prev_balance,
                                              bill.get("prev_balance_as_of"))
    elif has_prev_balance and abs(prev_balance) >= 0.005:
        refs = [str(r) for r in (bill.get("prev_balance_refs") or []) if str(r or "").strip()]
        refs_note = (" &middot; " + _esc(", ".join(refs))) if refs else ""
        prev_balance_html = f"""
  <div class="memo-box">
    <div class="memo-row">
      <span><b>Previous Balance Outstanding</b>{refs_note}</span>
      <span class="memo-amt">{_inr(prev_balance)}</span>
    </div>
    <div class="memo-row memo-due">
      <span><b>Total Due (this bill + previous balance)</b></span>
      <span class="memo-amt">{_inr(total_with_prev)}</span>
    </div>
    <div class="memo-note">Memorandum only. The previous balance is carried forward for information and is <b>not</b> re-claimed as a line item on this bill. It was claimed and taxed on the bill that raised it, so no GST is charged on it here.</div>
  </div>"""

    rounding_html = ""
    if abs(rounding_off) > 1e-4:
        rounding_html = DS.sum_row("Rounding Off", f"{rounding_off:+,.2f}")

    # ── The header meta ────────────────────────────────────────────────────
    #
    # **The two series sit side by side and count independently** (DOMAIN.md
    # §4.2). The Tax Invoice No. is the seller's statutory serial across all
    # work; `ra_no` is this claim's position in this project's run. One is not
    # derived from the other and they must not be printed as if they were.
    meta_col_1 = (
        _meta("Tax Invoice No.",     _esc(tax_inv_ref)) +
        _meta("RA Bill No.",         f"RA{_esc(bill.get('ra_no'))} "
                                     f"({_esc(bill.get('leg'))})") +
        # ⚠ **The BOQ's ROOT number** (29 Oct 2026, §0 fifty-ninth block, B4) —
        #   the client's book has one number per schedule. Which revision this
        #   bill is measured against is the `(Rev N)` beside it, which is the
        #   stored `boq_rev_no` and is untouched: **the suffix is a display of
        #   the same fact and printing both would say it twice.**
        _meta("Against BOQ",         f"{_esc(P.root_ref(bill.get('boq_ref')))} "
                                     f"(Rev {_esc(bill.get('boq_rev_no'))})") +
        _meta("Buyer's PO / WO No.", po_ref_disp) +
        _meta("Buyer's GSTIN",       buyer_gstin_disp)
    )
    meta_col_2 = (
        _meta("Date",                 _esc(tax_inv_date)) +
        _meta("Contact Person",       contact_person_disp) +
        _meta("Buyer's PO / WO Date", po_date_disp) +
        _meta("Our GSTIN",            seller_gstin_disp) +
        _meta("Our State",            seller_state_disp)
    )

    # The project and the site, under the buyer. A site is a first-class field
    # in this business, not a label — they run several concurrently (DOMAIN.md
    # §1) — and the client's own bill names it on the face.
    site_html = DS.secondary_block(
        "Project / Site",
        "\n".join(x for x in [bill.get("project_name") or "",
                              bill.get("site_location") or ""] if x.strip()))

    # ── Totals ─────────────────────────────────────────────────────────────
    totals_html = (
        DS.sum_row("Claim Subtotal", _inr(claim_subtotal)) +
        deductions_rows_html +
        DS.sum_row("Taxable Value (net payable)", _inr(net_payable)) +
        tax_rows_html +
        rounding_html +
        DS.total_row("Grand Total (inclusive of taxes)",
                     BQ._fmt_qty(sum(float(c.get("qty") or 0.0) for c in claims)),
                     _inr(grand_total))
    )

    # ── The copies (30 September 2026) ─────────────────────────────────────
    #
    # This sheet is headed TAX INVOICE, so it goes out as Rule 48's set —
    # `docsheet.COPIES_TAX_INVOICE`, the tuple the tax invoice itself uses,
    # through the leaf; `ra.py` still does not import `invoice.py`. Every copy
    # is the same render of the same stored bill, the lifecycle overprint
    # included, so a DRAFT or CANCELLED bill is marked on every copy.
    copy_choice = DS.copy_choice(request.args.get("copy"), DS.COPIES_TAX_INVOICE)
    copy_switch = DS.copy_toolbar(
        lambda k: url_for("ra.print_ra", id=id, copy=k),
        DS.COPIES_TAX_INVOICE, copy_choice)

    def _sheet(copy_label: str) -> str:
        return f"""<div class="quotation-doc ra-doc">

{DS.sheet_open()}

  <div class="doc-box">
    {overprint_html}
    {DS.doc_title("TAX INVOICE", copy_label)}
    <div class="doc-sub-ra">Running Account bill &middot; claim for work executed</div>

{DS.party_block("To", DS.name_block(bill.get("to")) or buyer_name_disp,
                site_html, meta_col_1, meta_col_2)}

{DS.items_table(RA_COLUMNS, table_rows_html + totals_html)}

{DS.amount_words("Grand Total (in words)", grand_total)}
  </div>
{prev_balance_html}
{DS.bank_block(f"Please quote tax invoice no. <b>{_esc(tax_inv_ref)}</b> "
               f"and RA{_esc(bill.get('ra_no'))} on the remittance advice.")}

{DS.sig_block(_esc(bill.get("company_branch")), _esc(bill.get("auth_signatory")))}

{DS.sheet_close()}

</div>"""

    html = f"""<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title(f"TAX INVOICE — RA{bill.get('ra_no')}")}</title>
  {B.HEAD_ICON}
  {DS.SHEET_STYLES}{DS.DOCSHEET_STYLES}{RA_DOC_STYLES}{DS.COPY_STYLES}
</head>
<body>
<main>

<div class="screen-acts">
  <h1 style="font-size:1.35rem;font-weight:700;letter-spacing:-.3px;">
    Tax Invoice <span style="color:var(--brand);">{_esc(tax_inv_ref)}</span>
    {status_badge(bill)}
  </h1>
  <div style="display:flex;gap:.7rem;flex-wrap:wrap;align-items:center;">
    {copy_switch}
    <a href="{url_for('ra.view_ra', id=id)}" class="btn btn-ghost">&#8592;&nbsp;Back to RA{_esc(bill.get('ra_no'))}</a>
    <a href="{url_for('ra.list_ras')}" class="btn btn-ghost">RA Register</a>
    <button class="btn" onclick="window.print()">&#128438;&nbsp;Print</button>
  </div>
</div>

<div class="doc-outer">
{DS.copies(_sheet, DS.COPIES_TAX_INVOICE, copy_choice)}
</div>

<footer style="margin-top:1.75rem;">
  <p>{B.COMPANY_NAME} · {B.APP_SUBTITLE} · RA bill tax invoice</p>
</footer>
</main>
</body></html>"""
    return _page(html)


def _hsn_entries(bill: dict) -> list:
    """
    Every claim row that can carry an HSN/SAC, numbered as the sheet numbers
    them. The key is `hsn_sac` — an RA claim's own field name, which is why
    `hsnfill.entry()` takes the field rather than assuming one.
    """
    out = []
    for n, c in enumerate(bill.get("claims") or []):
        out.append(HF.entry(f"cl:{n}", n + 1, BQ._item_no(c.get("item_no")),
                            str(c.get("description") or ""), c,
                            field="hsn_sac", code_label="HSN/SAC"))
    return out


@ra_bp.route("/hsn/<id>", methods=["GET", "POST"])
def fill_hsn(id: str):
    """
    Fill an HSN/SAC on an RA bill (29 October 2026, §0 **fifty-ninth** block,
    A1).

    ⚠ **This bill IS a tax invoice** — it is headed TAX INVOICE and carries its
      own statutory serial (INTRODUCTION.md §8, DOMAIN.md §4.2), so it is one
      of the documents A1 names by name. The rule is therefore the one from
      `hsnfill.editable()` with the bill's own lifecycle behind it: **any code
      while the bill is a DRAFT; once ISSUED, only a blank one may be filled.**
      `status_of()` is the predicate, the same one `can_edit()` reads.

    ⚠ **A CANCELLED bill is refused.** Its claims are the record of what was
      withdrawn.

    ⚠ **The merged RA has no page of its own and needs none** — it holds no
      claims (`merged_ra.py`: copying them in would make the over-claim guard
      count a quantity twice) and stacks its two source bills' rows at render,
      so a code filled here appears on it. That is the one-way trick, not an
      omission.

    `ra.edit` — the permission of the act this belongs to, and the one that
    already means "change what a bill says". **No permission was minted.**
    """
    bill = STORE["ra_bills"].get(id)
    if not bill:
        return redirect(url_for("ra.list_ras",
                                msg="That RA bill no longer exists.", type="error"))
    if is_cancelled(bill):
        return redirect(url_for("ra.view_ra", id=id, type="error",
                                msg="That bill is cancelled. Its claims are "
                                    "the record of what was withdrawn and are "
                                    "not editable."))
    draft = is_draft(bill)
    here = url_for("ra.fill_hsn", id=id)
    entries = _hsn_entries(bill)

    if request.method == "POST":
        import auth as _AUTH
        who = str((_AUTH.current_user() or {}).get("username") or "")
        msg, err = HF.apply_post(request.form, entries, draft, bill, who,
                                 "RA bill")
        return redirect(url_for("ra.fill_hsn", id=id, msg=msg or err,
                                type="error" if err else "success"))

    rule = ("This bill is still a <b>draft</b>, so any code on it can be "
            "changed." if draft else
            "This bill is <b>issued</b>, so only a <b>blank</b> code can be "
            "filled &mdash; one already printed has gone to the customer and "
            "stays as it is.")
    return _shell(f"RA{bill.get('ra_no')} HSN", f"""
  <div class="page-top">
    <h1>HSN / SAC <span>&middot; RA{_esc(bill.get('ra_no'))}</span></h1>
    <div style="display:flex;gap:.7rem;">
      <a href="{url_for('ra.view_ra', id=id)}" class="btn btn-ghost">&#8592; Back to the bill</a>
    </div>
  </div>
  {_flash()}
  {HF.NOTE_CSS}
  <form method="POST" action="{here}">
  <div class="form-section">
    <div class="section-title">Fill a code</div>
    <p class="form-hint"><span>{rule} A blank prints as a dash. No quantity,
      rate or amount is reachable from here, and every fill is recorded
      below.</span></p>
    {HF.rows_html(entries, here, is_draft=draft)}
    <div class="set-actions" style="display:flex;gap:.75rem;margin-top:1.2rem;">
      <button type="submit" class="btn">Save codes</button>
      <a href="{url_for('ra.view_ra', id=id)}" class="btn btn-ghost">Cancel</a>
    </div>
  </div>
  </form>
  {HF.trail_html(bill)}
""")


@ra_bp.route("/delete/<id>", methods=["GET", "POST"])
def delete_ra(id: str):
    """
    Delete an RA bill — a DRAFT, the highest-numbered one only.

    `can_delete()` holds the four refusals: receipts against it, cancelled,
    issued, or not the latest. An issued bill is withdrawn by **cancelling**
    it — which keeps `ra_no` spent and records why — never by deleting it.

    **POST-only for the deletion itself.** The GET is a confirmation page that
    names the bill and shows the claimed total being removed, because a link
    that deletes is a link a crawler, a prefetch or a back button can fire.

    ⚠ **This docstring used to claim "there is no GET path in this app that
      destroys anything". That was false when it was written** — `/address/
      delete`, `/product/delete` and `/spec/delete` all destroyed on GET,
      guarded only by a browser `confirm()`, which none of those three actors
      ever sees. All three now follow this route's pattern, so **the claim is
      true of the four delete routes that exist today.**

      Be precise about what holds it true, because this docstring used to lean
      on the sweep for more than the sweep proves.
      `test_no_registered_route_destroys_on_get` walks every registered rule
      whose path contains "delete" and asserts it **accepts POST**. That catches
      a GET-only delete route — the failure mode that existed — but it cannot
      catch a route that accepts both methods and still destroys on GET.

      What actually holds the property, per route, is four hand-written tests
      that issue a real GET and assert the store is unchanged:
      `test_get_on_address_delete_destroys_nothing`,
      `test_get_on_spec_delete_destroys_nothing` and
      `test_get_on_product_delete_destroys_nothing` in
      `tests/test_delete_methods.py`, and `test_a_get_never_deletes_anything`
      in `tests/test_ra_routes.py` for this route. **They do not generalise to a
      fifth route** — a new delete route has to bring its own. See ABOUT.md §7.9f
      for the standing rule.

    After a delete the next bill takes max(ra_no)+1 from what remains, so the
    sequence stays contiguous and a number the client has already seen on a
    claim is never reissued.
    """
    bill = STORE["ra_bills"].get(id)
    if not bill:
        return redirect(url_for("ra.create_ra",
                                msg="That RA bill no longer exists.", type="error"))

    allowed, why = can_delete(bill)
    boq_id = str(bill.get("boq_id") or "")

    # B7, layered on can_delete() the same way it is layered on can_edit().
    # Deleting an approved bill is a stronger act than editing one, so it
    # cannot be the looser of the two.
    if allowed:
        allowed, why = approval.can_modify("ra", bill)

    if not allowed:
        # Refused with the reason, and the button is never hidden — a control
        # that vanishes teaches nothing about why.
        return redirect(url_for("ra.view_ra", id=id, msg=why, type="error"))

    if request.method == "POST":
        STORE["ra_bills"].pop(id, None)
        return redirect(url_for("boq.view_boq", id=boq_id,
                                msg=f"RA{bill.get('ra_no')} deleted.",
                                type="success"))

    n_lines = len(bill.get("claims") or [])
    return _shell(f"Delete RA{bill.get('ra_no')}", f"""
  <div class="page-top"><h1>Delete <span>RA{_esc(bill.get('ra_no'))}</span></h1></div>
  <div class="del-box">
    <h2>&#9888; This cannot be undone</h2>
    <div class="del-line">
      You are about to delete <b>RA{_esc(bill.get('ra_no'))}</b>
      ({_esc(bill.get('ref'))}, {_esc(bill.get('leg'))}), raised on
      {_esc(bill.get('date'))} against {_esc(bill.get('boq_ref'))}.<br/>
      It claims <b>{n_lines} line{"" if n_lines == 1 else "s"}</b> totalling
      <b>{_inr(bill.get('claim_subtotal') or 0.0)}</b>.<br/><br/>
      Those quantities go back onto the balance of every line it claimed, and
      the next bill raised will take the number <b>RA{_esc(bill.get('ra_no'))}</b>
      again.
    </div>
  </div>
  <form method="POST" action="{url_for('ra.delete_ra', id=id)}"
        style="display:flex;gap:.7rem;">
    <button type="submit" class="btn">Delete RA{_esc(bill.get('ra_no'))}</button>
    <a href="{url_for('ra.view_ra', id=id)}" class="btn btn-ghost">Keep it</a>
  </form>""")
