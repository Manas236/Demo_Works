"""
purchase.py — Purchase Order Module  (THE BUY SIDE)
===================================================
Blueprint  : purchase_bp
Mounted at : /purchase  (registered in app.py)

Routes
------
  GET       /purchase/               — register of purchase orders raised
  GET,POST  /purchase/create         — raise a PO on a vendor
  POST      /purchase/<id>/update    — move it along its lifecycle
  GET       /purchase/view/<id>      — the printed purchase order
  GET,POST  /purchase/pictures/<id>  — a picture beside each line (21 Oct 2026)

Why this is a separate pipeline and not a fourth link in the document chain
---------------------------------------------------------------------------
Every other document in this app is **sell side**:

    quotation  ->  proforma invoice  ->  tax invoice        money coming IN

A purchase order is **buy side** — money going OUT. It is not the same flow
with a different counterparty; it is the mirror image, and the two meet at the
*job*, never at the document:

* A proforma invoice **requests** money from a customer. A tax invoice
  **records a sale** and creates our output GST liability. Neither has anything
  to say about what we paid a vendor.
* A PO commits us to **spend**. The GST on it is **input** tax we pay and later
  claim, the opposite side of the ledger from a tax invoice.
* Its counterparty is a **vendor**, not a customer.

So there is deliberately **no link from a PO to a proforma or a tax invoice**,
and there never should be. Wiring one would be a category error.

The one link that does exist, and why it is optional
----------------------------------------------------
`quotation_id` is a **soft, optional** reference: "this PO is procuring for
QT-0012". It is not a parent the way a quotation is the parent of a PI — a PO
can stand entirely alone, because stock, consumables and spares get bought
without any deal behind them.

That single optional field is what buys job costing: quoted value against what
the job actually costs us to buy. `quotation.py` renders that panel by reading
`STORE["purchases"]` directly plus `url_for` — it must **not** import this
module.

The inversion you must hold in your head while editing this file
-----------------------------------------------------------------
On every other printed document **we are the seller**. On this one **we are the
buyer**, and three things flip:

  ┌────────────────┬─────────────────────────┬──────────────────────────┐
  │                │ quotation / PI / TI     │ purchase order           │
  ├────────────────┼─────────────────────────┼──────────────────────────┤
  │ letterhead     │ us (we issue it)        │ us (we issue it too)     │
  │ the "To" block │ the CUSTOMER            │ the VENDOR               │
  │ delivery block │ where we ship TO them   │ where they deliver TO US │
  │ the tax        │ OUTPUT tax we collect   │ INPUT tax we pay         │
  └────────────────┴─────────────────────────┴──────────────────────────┘

Getting the "To" block wrong here means posting our own address to a supplier
as the party to invoice. `_vendor_block()` and `_delivery_block()` are named
for the roles, not for the positions on the page, to make that hard to slip.

What is reused, and from where
------------------------------
Only the **document toolkit**, never the sell-side logic: `VIEW_DOC_STYLES`
gives the A4 frame, the repeating letterhead and the print rules, and `_inr` /
`_fmt_qty` / `_amount_in_words` / `_meta` / `_tax_lines` are the document's own
formatters. The financial-year helpers come from `pipeline.py`, which imports
nothing from the app — that is what lets both pipelines number their documents
`SF/../26-27/0001` without importing each other.

Import direction: purchase -> quotation (toolkit only), address, pipeline,
dashboard, branding, store. **Nothing here imports proforma or invoice, and
nothing there imports this.** Keep it that way; it is the whole point.
"""

import uuid
from datetime import date as _date, datetime as _datetime
from flask import Blueprint, request, redirect, url_for

import approval
import branding as B
import cascade
import hsnfill as HF   # the ONE HSN rule — the leaf (29 Oct 2026)
import lineimage as LI   # pictures beside a line — the leaf (21 Oct 2026)
import dcpo as DCPO      # challans raised FROM an order — the leaf (17 Nov 2026)
import pipeline as P
import units as UN   # the shared unit list — the leaf (29 Oct 2026)
import series as SER   # the document-number FLOOR and the one scan per series (25 Sep 2026)
import docnum as DN    # the MANUAL document number, forward only (27 Oct 2026)
import tinum as TN     # the number set by hand, free format — the leaf (17 Nov 2026)
import docsheet as DS
from chrome import BASE_STYLES, TABLE_FIT_STYLES, _nav
from store import STORE

# The seeded prefill list for extra (non-BOQ) purchase-order lines. A flat
# table that imports NOTHING — not store, not pipeline, not branding — so this
# arrow is one-way and `po_parts.py` sits at the bottom of the graph beside
# `demo_data.py`. ⚠ Every rate in it is an ASSUMED PLACEHOLDER; read that
# module's docstring before quoting one of its figures anywhere.
import po_parts as PP

# ── The upstream links, and why importing these two is not a cycle ───────────
#
# `boq.py` is the schedule a purchase order can now be raised against, and
# `boqpick.py` is the line picker that raising it uses. Neither imports this
# module and neither ever may — `boq.py` links out with `url_for` (the one-way
# trick this repo runs between quotation/proforma, proforma/invoice,
# quotation/purchase, boq/ra, ra/receipt and boq/challan), and `boqpick.py` is a
# leaf that renders no document at all. Both directions are asserted at AST
# level in `tests/test_import_directions.py`.
#
# ⚠ **`po_draft.py` is deliberately NOT imported**, even though
#   `/purchase/from-draft/<id>` reads a draft PO. It is a sibling document
#   module, and coupling two of those for the sake of one dict lookup is what
#   the whole `url_for` arrangement exists to avoid: this module reads
#   `STORE["purchase_orders"]` directly, and `po_draft.py` links *here* by URL.
#   The prohibition runs both ways and is tested both ways.
#
# `project.py` is permitted and is not imported either, for the same reason —
# the project is reached through `STORE["projects"]` and `url_for`.
import boq as BQ
import boqpick as BP
# The item rows' Specification library and BOQ items groups (31 Oct 2026,
# CLIENT_CHANGES.md §0 sixtieth block, ABOUT.md §7 gap 38 re-closed). A leaf:
# it is how the buy side reads the library without a `purchase → spec` edge.
import buypick as BYP
import roundoff as RO   # the one rupee round-off rule, HALF UP (31 Oct 2026)
import formdraft as FD  # an unsaved form survives Back — Resume / Discard (31 Oct 2026)
import itemfind as IF  # type-to-search on the item dropdowns — the leaf (1 Dec 2026)

# The shared A4 document toolkit — the sheet, not the sales chain. The sheet
# itself is now `docsheet.py`, which the tax invoice renders through as well:
# neither module imports the other, both import the leaf, and the separation
# this file's docstring insists on is unaffected.
from quotation import (
    QUOTATION_STYLES,     # the register and the create form; the SHEET's copy
    _amount_in_words,     # arrives inside DS.SHEET_STYLES
    _fmt_qty,
    _inr,
    _meta,
    _tax_lines,
)

# The same term vocabularies the sell-side forms offer. Shared rather than
# re-listed: "By Road Transport" must mean the same thing whichever direction
# the goods are moving.
from quotation import _DEL_TERMS, _DISPATCH, _INCOTERMS, _PAY_TERMS, _sel_opts
from address import picker_options, VENDOR_TYPES  # the merge reads the same tuple
from address import format_address_lines, is_active  # the Deliver-to picker (18 Nov 2026)

purchase_bp = Blueprint("purchase", __name__, url_prefix="/purchase")


# =============================================================================
# BUSINESS RULES — tune here, not in a branch
# =============================================================================
_REF_SERIES = "PO"

# The lifecycle of a purchase order. This is the "different procedure" that
# makes purchasing its own pipeline: a sell-side document is issued once and
# then stands, whereas a PO is a commitment that has to be chased through to
# delivery. Edit this list and the form dropdown, the register filter tabs and
# the badges all regenerate.
PO_STATUSES = [
    "Draft",               # written, not yet sent to the vendor
    "Issued",              # sent; we are committed
    "Acknowledged",        # vendor has confirmed price and delivery
    "Partially Received",  # some material in, balance pending
    "Received",            # complete
    "Cancelled",           # withdrawn before delivery
]

DEFAULT_STATUS = "Draft"

# Terminal states. Everything else is still live and counts toward committed
# spend — the buy-side equivalent of `pipeline.OPEN_STAGES`.
CLOSED_STATUSES = ("Received", "Cancelled")

# A PO that commits money but was never acknowledged by the vendor is the
# classic way a delivery date quietly slips. The register flags them.
CHASE_STATUSES = ("Issued",)

# Blank rows the line editor opens with.
DEFAULT_LINE_ROWS = 3

# ⚠ **A material purchase order carries the SUPPLY track and never the
# installation one.** A BOQ prices every line twice — once to supply the
# material and once to install it (ABOUT.md §2b) — and the installation amount
# is labour we perform, not goods we buy from a supplier. Putting it on an order
# placed on a vendor would commit us to paying somebody else for our own work.
#
# A named constant rather than an absence, so the rule is findable: this is
# `challan.PRINT_RATES` / `po_draft.PRINT_TAX`'s arrangement. Flipping it is not
# a one-line change — a labour order is a different document with a different
# counterparty — so read this comment before you do.
INCLUDE_INSTALL_TRACK = False

# The prefill for a rate box on `/purchase/from-boq`. `supply_base_rate` is what
# the job was **costed** at before any escalation, which is the closest thing
# this app holds to what we expect to pay for the material. `supply_rate` is the
# escalated figure we SELL it at and is emphatically not it — `po_draft.py`'s
# module docstring makes the same point about the sheet that goes out for
# pricing, and it is the same mistake in a different place.
RATE_PREFILL_FIELD = "supply_base_rate"

# The buy sheet's summary rows, one cell wider than the sell chain's because
# `DS.BUY_COLUMNS` carries the discount column. Bound here rather than passed
# literally at each of the three call sites, so a fourth one cannot quietly
# print a row that is a cell short and pull the Order Value out from under the
# Amount column.
_SUM_BLANKS   = DS.SUM_BLANKS   + ("c-disc",)
_TOTAL_BLANKS = DS.TOTAL_BLANKS + ("c-disc",)


# =============================================================================
# HELPERS
# =============================================================================

def _today() -> str:
    return _date.today().strftime("%Y-%m-%d")


def _now() -> str:
    return _datetime.now().strftime("%Y-%m-%d %H:%M")


def _next_ref(datestr: str) -> str:
    """
    Next purchase order number — 'SF/PO/26-27/0001'.

    FY-scoped and max+1 within that year, the same shape as the tax invoice
    series (`pipeline.fy_of` / `fy_ref` are shared). A PO carries no statutory
    numbering rule — Rule 46 governs what we *issue as a supplier*, and here we
    are the customer — but a buyer's own series still has to be unique and
    non-repeating, because it is the key the vendor quotes on their invoice and
    the key we match that invoice against.

    Scanning only same-FY records is what lets the series restart each April
    without ever colliding.

    ⚠ **The scan moved to `series.py` on 25 September 2026 and the rule gained
      a FLOOR** (ABOUT.md §7 gap 36) — `max(existing max in this FY + 1,
      floor)`, byte-identical with no floor set. The vendor quotes this number
      back on their invoice, so a go-live that restarts it at 0001 beside a
      running book is the same problem the sell side has.
    """
    return _ref_for(datestr, SER.next_seq("PO", P.fy_of(datestr)))


def _ref_for(datestr: str, seq: int) -> str:
    """
    The purchase order number for one ORDINAL — the shape, without the
    counter.

    Split out of `_next_ref()` on 27 October 2026 (CLIENT_CHANGES.md §0's
    fifty-fourth block) so a number the operator typed is spelled by the same
    code as one the series minted. The vendor quotes this number back on their
    invoice, so two spellings of it is two numbers to reconcile by hand.
    """
    # No 16-char cap: that is Rule 46's limit on a tax invoice, not ours.
    return P.fy_ref(B.COMPANY_SHORT, _REF_SERIES, P.fy_of(datestr), seq,
                    cap=64)


# ── The purchase order number, FREE FORMAT (17 Nov 2026, §0 eightieth block)
#
# Any non-blank value, trimmed, not forward-only (`tinum.py`, kind "po"); a
# number on another live purchase order is refused, naming it. Settable on
# create and, through a NUMBER-ONLY save on the order's view (`update_purchase`
# with `number_only`), in every status but Cancelled — a non-draft order gets
# no fuller editing. ⚠ The series is a scan (`series.py`, FY_FIELD): a free
# value counts only when its last `/` segment is digits, and then it can only
# move the next automatic number FORWARD, which is what stops the minter ever
# issuing a number somebody typed.

def _free_may() -> bool:
    import auth as _AUTH
    return _AUTH.may_type_ti_number()


def _free_box(value: str = "", creating: bool = True) -> str:
    return TN.field_html(
        value, may=_free_may(), kind="po",
        label="or type any order number" if creating else "Purchase Order No. (any format)",
        hint=("Optional. When typed it is this order's number, in any format, "
              "and the box above is not used. A number already on another "
              "order is refused." if creating else
              "Any format. A number already on another live order is refused; "
              "every change is logged on screen and never printed."))


def _may_set_number() -> bool:
    """
    May this user type a document number? The function-body `import auth` is
    the hatch `view_purchase()` already takes for `can_reach()`.
    """
    import auth as _AUTH
    return _AUTH.has_perm("docnum.override")


def _actor_id() -> str:
    """The id of whoever is saving — never their display name (gap 41)."""
    import auth as _AUTH
    return str((_AUTH.current_user() or {}).get("id") or "")


def _number_control(po_date: str, typed: str, may: bool) -> tuple:
    """
    `(default_seq, control_html)` for the purchase order's number field.

    ⚠ **No skip note, and that is not an omission.** The GSTR-1 warning
    belongs to the TAX INVOICE: Rule 46(b)'s consecutive series is what we
    ISSUE as a supplier. A purchase order is our own buy-side book and a gap
    in it is nobody's business but ours — `_next_ref()`'s own comment already
    says the statutory cap does not apply here, for the same reason.
    """
    seq = SER.next_seq("PO", P.fy_of(po_date))
    return seq, DN.number_field(DN.PO, _ref_for(po_date, seq),
                                may_override=may, typed=typed)


def is_open(po: dict) -> bool:
    """Still live — committed spend that has not landed or been withdrawn."""
    return (po.get("status") or DEFAULT_STATUS) not in CLOSED_STATUSES


def _status_badge(status: str) -> str:
    status = status or DEFAULT_STATUS
    slug = status.lower().replace(" ", "-")
    return f'<span class="po-badge po-{slug}">{P.esc(status)}</span>'


def _vendor_of(po: dict) -> str:
    """The party we are buying from — for list views."""
    name = (po.get("vendor_name") or "").strip()
    if name:
        return name
    first = (po.get("to") or "").strip().splitlines()
    return first[0].strip() if first else "—"


def _addr_block(addr: dict) -> str:
    """
    An address book entry as a printable multi-line block.

    Built here rather than with `address.format_address_lines()` because a PO
    wants the vendor's GSTIN and phone in the block (we have to quote them and
    ring them), and that helper deliberately renders postal lines only.
    """
    if not addr:
        return ""
    parts = []
    if addr.get("company"):      parts.append(addr["company"])
    if addr.get("contact_name"): parts.append(f'Kind Attn: {addr["contact_name"]}')
    for k in ("line1", "line2", "landmark"):
        if addr.get(k):
            parts.append(addr[k])
    city = addr.get("city") or ""
    if addr.get("pincode"):
        city = f'{city} - {addr["pincode"]}' if city else addr["pincode"]
    if city:
        parts.append(city)
    st = ", ".join(x for x in (addr.get("state"), addr.get("country") or "India") if x)
    if st:
        parts.append(st)
    if addr.get("phone"): parts.append(f'Ph: {addr["phone"]}')
    if addr.get("gstin"): parts.append(f'GSTIN: {addr["gstin"]}')
    return "\n".join(parts)


# =============================================================================
# DELIVER TO — an address-book picker above the free-text box (18 Nov 2026)
# =============================================================================
#
# The client asked to pick "Deliver to" from saved addresses. The rules:
#
# * **The textarea is still the document.** `delivery_to` is the snapshot that
#   prints, exactly as before; the picker only FILLS it (in the browser) and
#   the box stays editable for a one-off location. The print never reads the
#   picker or the book, so no printed PO moves.
# * **`deliver_to_address_id` is informational.** It is the picked id, and it
#   is kept only when the posted text is still exactly that address's
#   formatted text (`_deliver_to_id_from()`); text edited after picking stores
#   "". It is NOT in `address.REFERENCE_SOURCES`: `address.LINK_TYPES` is keyed
#   by collection and pins `purchases` to Vendor types, so registering a
#   second, any-type link on the same collection needs the merge's type rule
#   reworked — beyond the registry, so not done. A delete or merge of the
#   address leaves this id dangling; the form then shows the picker unselected
#   and the next save stores "".
# * **Every type is offered**, site / office / delivery first. An earlier
#   picker that offered only `SITE_TYPES` looked broken whenever an address had
#   been filed under another type.
# * **The formatter is the challan consignee's**, `address.format_address_lines()`
#   joined by newlines — postal lines only, no GSTIN or phone.
# * **No permission.** The options and the texts are written into the form by
#   the server, so whoever may open the PO form may use the picker; nothing
#   here needs `address.view`.
#
# ⚠ Old orders carry no `deliver_to_address_id` and are never migrated. Their
#   edit form preselects an address only when the stored text is exactly ONE
#   address's formatted text — display only, nothing is written until a save.

DELIVER_TO_ID = "deliver_to_address_id"
_DELIVER_TO_TYPE_ORDER = ("site", "office", "shipping")


def _deliver_to_text(addr: dict) -> str:
    """One address as the Deliver-to box is filled with it."""
    return "\n".join(format_address_lines(addr or {}))


def _norm_deliver_to(text) -> str:
    """A browser posts a textarea with CRLF; compare on LF, trimmed."""
    return str(text or "").replace("\r\n", "\n").replace("\r", "\n").strip()


def _deliver_to_id_from(form, stored_id: str = "") -> str:
    """
    The id to store for the posted Deliver-to: the posted id, when it names an
    address in the book (active, or the one this order already holds) AND the
    posted text is still exactly its formatted text. Otherwise "".
    """
    aid = str(form.get(DELIVER_TO_ID) or "").strip()
    addr = (STORE.get("addresses") or {}).get(aid) if aid else None
    if not isinstance(addr, dict):
        return ""
    if not is_active(addr) and aid != str(stored_id or ""):
        return ""
    if _norm_deliver_to(form.get("delivery_to")) != _norm_deliver_to(_deliver_to_text(addr)):
        return ""
    return aid


def _deliver_to_match(text) -> str:
    """The one ACTIVE address whose formatted text is exactly `text`, else ""."""
    want = _norm_deliver_to(text)
    if not want:
        return ""
    hits = [aid for aid, a in (STORE.get("addresses") or {}).items()
            if isinstance(a, dict) and is_active(a)
            and _norm_deliver_to(_deliver_to_text(a)) == want]
    return hits[0] if len(hits) == 1 else ""


def _deliver_to_picker(selected: str = "") -> str:
    """
    The `<select>` that sits directly above the Deliver-to textarea, and the
    few lines of script that fill the box from it. Every option label is
    escaped by `address.picker_options()`; the texts go in through
    `P.json_for_script()`. Plain concatenation, not an f-string — the braces
    in the script are single.

    ⚠ **The textarea is looked up WHEN THE PICK HAPPENS, never when the script
      runs** (18 Nov 2026, second hotfix). This script is inline and sits
      ABOVE `<textarea id="delivery_to">`, so at parse time the textarea does
      not exist yet. The first version looked it up there, got null and
      returned before binding anything, so picking filled nothing on all four
      forms. The listener is delegated from `document` and finds both elements
      at event time. A pick ALWAYS replaces the box, whatever was in it; the
      blank "Pick saved address" option leaves it alone.
    """
    book = STORE.get("addresses") or {}
    selected = str(selected or "")
    if selected not in book:
        selected = ""
    opts = picker_options("Pick saved address", selected=selected,
                          type_order=_DELIVER_TO_TYPE_ORDER)
    texts = {aid: _deliver_to_text(a) for aid, a in book.items()
             if isinstance(a, dict) and (is_active(a) or aid == selected)}
    return (
        '<select id="' + DELIVER_TO_ID + '" name="' + DELIVER_TO_ID + '"'
        ' aria-label="Pick a saved address for Deliver To"'
        ' style="margin-bottom:.4rem;">' + opts + '</select>\n'
        '<script>(function () {\n'
        '  var M = ' + P.json_for_script(texts) + ';\n'
        '  document.addEventListener("change", function (e) {\n'
        '    var s = e.target;\n'
        '    if (!s || s.id !== "' + DELIVER_TO_ID + '") return;\n'
        '    var t = document.getElementById("delivery_to");\n'
        '    if (!t || !s.value || !Object.prototype.hasOwnProperty.call(M, s.value)) return;\n'
        '    t.value = M[s.value];\n'
        '    t.dispatchEvent(new Event("input", { bubbles: true }));\n'
        '  });\n'
        '})();</script>'
    )


def _purchases_for(quotation_id: str) -> list:
    """Every PO raised against one quotation, oldest number first."""
    out = [(pid, po) for pid, po in STORE["purchases"].items()
           if po.get("quotation_id") == quotation_id]
    out.sort(key=lambda kv: kv[1].get("ref", ""))
    return out


def job_cost(quotation_id: str) -> dict:
    """
    What this job has cost us to buy, against what we quoted for it.

    The whole reason the optional `quotation_id` link exists. Public because
    `quotation.py` renders it on the deal panel — it reads this via a direct
    `STORE` walk rather than importing this module (see the docstring).

    **Cancelled POs are excluded from committed spend**; a withdrawn commitment
    is not a cost. They are still counted in `count` so the panel does not
    silently lose a document somebody raised.

    ⚠ **`extra_committed` is broken out on a row of its own, and that is not
      presentation.** An extra free-text line is real cost with **no BOQ line
      behind it** (29 Aug 2026). Folded silently into `committed` it would be
      invisible; dropped, it would understate what the job has cost. So it is
      reported as its own figure **as well as** inside `committed` — which is
      the honest pair, because it genuinely is part of what we have committed to
      spend and it genuinely has no schedule line to hang on.

      Read the two together: `committed` is the whole commitment, and
      `extra_committed` is how much of it answers to nothing on any schedule.
      **Never build a coverage ratio out of these** — a numerator counting extra
      lines against a BOQ's line count is comparing two different things.
    """
    committed = 0.0
    received  = 0.0
    extra_committed = 0.0
    extra_count = 0
    rows = _purchases_for(quotation_id)
    for _pid, po in rows:
        if (po.get("status") or DEFAULT_STATUS) == "Cancelled":
            continue
        val = float(po.get("grand_total") or 0.0)
        committed += val
        xl = extra_lines_of(po)
        if xl:
            extra_committed += extra_lines_total(xl)
            extra_count += len(xl)
        if po.get("status") == "Received":
            received += val

    q = STORE["quotations"].get(quotation_id) or {}
    quoted = float(q.get("grand_total") or 0.0)
    return {
        "count":     len(rows),
        "committed": committed,
        # Its own row. Part of `committed`, and reported separately because it
        # is the part of it that no schedule line accounts for.
        "extra_committed": round(extra_committed, 2),
        "extra_count":     extra_count,
        "received":  received,
        "quoted":    quoted,
        "margin":    quoted - committed,
        # Guard the divide: a quotation can legitimately total zero (everything
        # marked "included, no separate charge"), and a ZeroDivisionError on a
        # deal panel is a 500 on a page somebody opens every day.
        "margin_pct": ((quoted - committed) / quoted * 100.0) if quoted else 0.0,
    }


def _log(po: dict, note: str, status_to: str = None) -> None:
    """Append to the PO's own audit trail. Mirrors `pipeline.log_event`."""
    po.setdefault("status_history", []).append({
        "at":     _now(),
        "status": status_to if status_to is not None else po.get("status", DEFAULT_STATUS),
        "note":   note,
    })


def _history_html(po: dict) -> str:
    """Reverse-chronological trail, newest first — same idiom as the deal panel."""
    rows = list(reversed(po.get("status_history") or []))
    if not rows:
        return '<div class="po-hist-empty">Nothing recorded yet.</div>'
    out = ""
    for e in rows:
        out += (f'<div class="po-hist-row">'
                f'<span class="ph-at">{P.esc(e.get("at"))}</span>'
                f'<span class="ph-st">{_status_badge(e.get("status"))}</span>'
                f'<span class="ph-note">{P.esc(e.get("note"))}</span></div>')
    return out


# The discount column (CLIENT_CHANGES-2.md A2) is a **percentage off the rate**,
# not a rupee figure off the amount.
#
# A percentage is the form the client's own schedules already speak: DOMAIN.md
# §2.5 derives every BOQ rate as a base rate plus an **escalation percentage**,
# and a vendor's allowance comes back the same way. It also survives a quantity
# change, which a flat amount does not — edit the qty on a line discounted by
# ₹500 and the ₹500 silently becomes a different percentage of a different
# order.
#
# ⚠ **Where it sits relative to tax is the whole of the arithmetic, and it sits
#   INSIDE the tax base.** The discounted figure is what lands in the line's
#   `total`, so it is what `_totals_of()` sums into `subtotal`, and `subtotal`
#   is the sole argument `_tax_lines()` computes tax from — there is no second
#   path. A discount allowed on the order is a reduction in what the vendor
#   supplies for, so the tax they charge us follows it down; billing us tax on
#   a price we are not paying would overstate the input credit we could claim.
MAX_DISCOUNT_PCT = 100.0

# The refusal for an order carrying no line of EITHER kind — no catalogue item
# and no extra free-text part. Stated once, in `create_purchase()`, over both
# lists; see `_parse_lines()` for why it no longer lives there.
NO_LINES_ERROR = "Add at least one item or extra part to the purchase order."


def _parse_lines(form) -> tuple:
    """
    Read the repeating line-item rows off the form.

    Returns `(line_items, error)`. Rows with no product selected are skipped
    silently — the editor opens with blank rows on purpose, and an untouched
    one is not a mistake to shout about.

    ⚠ **NO catalogue line at all is NOT an error here** (12 September 2026,
    CLIENT_CHANGES.md §0 twenty-eighth block, change 3 — ABOUT.md §7 gap 38).
    Until that date this returned *"Add at least one item to the purchase
    order"* on an empty list, which made a from-scratch order of extra
    free-text lines alone impossible to raise — and, once the catalogue was
    hidden, would have made every from-scratch order impossible. The rule is
    now `create_purchase()`'s and it is stated over BOTH kinds of line: an
    order with no catalogue line and no extra line is refused there. **It
    holds whatever the catalogue switch says**, deliberately — a validity
    rule that read a display switch would make the same order valid or
    invalid depending on the day you looked at it.

    A PO is **flat**: `depth` is always 0 and an assembly's children are not
    expanded. We are buying the thing the vendor sells us; if the components
    are bought separately they are separate lines, chosen deliberately. That is
    the opposite of the quotation, where a BOM is expanded so the customer can
    see what is inside — see ABOUT.md §3.
    """
    products = STORE["products"]
    ids   = form.getlist("line_product_id")
    qtys  = form.getlist("line_qty")
    rates = form.getlist("line_rate")
    discs = form.getlist("line_discount")
    # Make (26 Oct 2026) — free text, optional, indexed like the discount: a
    # short list is a POST from a form that predates the box, and reads blank.
    makes = form.getlist("line_make")
    # A picture from the named library (23 Nov 2026, §0 eighty-eighth block),
    # indexed like the make: a POST from a form that draws no picture column
    # carries none, and its lines carry no picture — exactly as before.
    images = form.getlist("line_image")

    items = []
    for idx, (pid, qty_raw, rate_raw) in enumerate(zip(ids, qtys, rates)):
        pid = (pid or "").strip()
        if not pid:
            continue
        # A Specification library or BOQ item (31 October 2026, §0 sixtieth
        # block) — its identity re-read from the source NOW, never from the
        # browser, and kept on the line as a snapshot. A catalogue product
        # otherwise, exactly as before. Neither branch reads the switch.
        if BYP.is_pick(pid):
            ident, pick_err = BYP.resolve(pid)
            if pick_err:
                return [], pick_err
            p = {"name": ident.pop("name"), "part_no": ident.pop("part_no"),
                 "hsn": ident.pop("hsn"), "unit": ident.pop("unit")}
            src = ident
        else:
            p = products.get(pid)
            src = {}
        if not p:
            return [], "One or more selected items no longer exist in the catalogue."
        try:
            qty = float(str(qty_raw or "").strip() or 0)
        except ValueError:
            return [], f"Quantity for '{p['name']}' must be a number."
        if qty <= 0:
            return [], f"Quantity for '{p['name']}' must be greater than zero."

        rate = P.parse_money(rate_raw)
        if rate < 0:
            return [], f"Rate for '{p['name']}' cannot be negative."

        # A short `line_discount` list is the ordinary case, not a broken form:
        # every record written before A2 existed has none, and so does a POST
        # from anything that does not render the column. Missing reads as zero.
        disc, disc_err = _parse_discount(
            discs[idx] if idx < len(discs) else "", p["name"])
        if disc_err:
            return [], disc_err
        make = str(makes[idx] if idx < len(makes) else "").strip()[:BP.MAKE_MAX]

        items.append({
            "type":    "item",
            "name":    p["name"],
            "part_no": p["part_no"],
            "hsn":     p.get("hsn", ""),
            "qty":     qty,
            "unit":    p.get("unit", ""),
            "price":   rate,
            "discount_pct": disc,
            "total":   _line_total(rate, qty, disc),
            "depth":   0,
            # Snapshotted with the line; absent when blank — `LI.carry()`'s
            # rule, so a line nobody gave a make carries no empty key.
            **({"make": make} if make else {}),
            # Where a library or BOQ pick came from — a REFERENCE, never read
            # back to print. `src_*`, deliberately not `line_id` (buypick.py).
            # Absent on a catalogue line, so its shape is byte-for-byte as it was.
            **src,
        })
        # ⚠ **Only an id the library offers for THIS item** — `apply_choice()`
        #   ignores anything else, so a crafted POST attaches nothing.
        if idx < len(images) and str(images[idx] or "").strip():
            LI.apply_choice(items[-1], images[idx])

    return items, ""


def _parse_discount(raw, item_name: str) -> tuple:
    """
    `(percent, error)` for one discount box. Blank is 0, which is not a discount.

    Refused above 100 because a line cannot cost less than nothing, and refused
    below 0 because a negative discount is a price increase wearing a disguise —
    the rate box is where a higher price belongs, in the open, where the vendor
    can be shown the number we agreed.
    """
    txt = str(raw or "").strip()
    if not txt:
        return 0.0, ""
    try:
        pct = float(txt)
    except ValueError:
        return 0.0, f"Discount for '{item_name}' must be a number."
    if pct < 0:
        return 0.0, f"Discount for '{item_name}' cannot be negative."
    if pct > MAX_DISCOUNT_PCT:
        return 0.0, (f"Discount for '{item_name}' cannot be more than "
                     f"{MAX_DISCOUNT_PCT:g}%.")
    return pct, ""


# =============================================================================
# A3 — ADDITIONAL CHARGE LINES ON THE FINAL PURCHASE ORDER
# =============================================================================
#
# CLIENT_CHANGES-2.md **A3**, built under the 28 August 2026 override block in
# `CLIENT_CHANGES.md` §0. The 27 August block explicitly REFUSED this item and
# stopped it on one sentence of tax law; that sentence has now been answered and
# the answer is recorded here because it is the whole design.
#
# ⚠ **THE CHARGE IS INSIDE THE TAXABLE VALUE.** A line on a purchase order **we
#   issue to a named vendor** is part of what we are agreeing to pay *that
#   vendor*, which is consideration for that vendor's supply — s.15(2)(c) CGST
#   Act, incidental expenses charged by the supplier in respect of the supply.
#   It sits inside the taxable value and tax computes on the total including it.
#
#   The competing reading — a third-party cost we carry ourselves, our own tempo
#   and our own labour — describes a cost that **would not appear on this
#   vendor's purchase order at all**. It is a separate transaction with a
#   separate party on a separate document, and `charge.py`'s expenses ledger is
#   where it belongs. The ambiguity is real in the world and is not real on this
#   document.
#
# ⚠ **The exception is expressible anyway, and that is deliberate.** Each line
#   carries `taxable`, defaulting to **True**. The day a genuine third-party
#   freight cost has to sit on this order it can be marked outside the base
#   without another pass and without the tax-base question being reopened under
#   time pressure. A non-taxable line is added AFTER tax, never before it.
#
# **One repeater, not four fields** — CC-2's A3 note says so in as many words,
# and it is right: four hardcoded fields guarantees a fifth request. What is
# stored is a **list**, every label is free text, the first two slots are seeded
# with the client's own two heads, and the slot count below is one constant.
#
# ⚠ **What is NOT built, recorded rather than left silent:** CC-2 also asks for
#   the heads to be seeded in `/settings` and editable there. They are not.
#   Reading them would add a `purchase.py → settings.py` edge to the import
#   graph (ABOUT.md §2) for a picker whose labels are already free text. It is a
#   recorded deviation in the 28 August override block, for the client-facing
#   owner to confirm — not a thing that was forgotten.

# How many charge slots the form offers. The client asked for four — loading &
# unloading, transportation, and "2 extra charges". Raising this is a one-line
# change and nothing below counts on it being 4.
PO_CHARGE_SLOTS = 4

# The two the client named, in the two slots he named them for. The rest are
# blank; every one of them is an editable text box, so this is a prefill and not
# a vocabulary.
DEFAULT_PO_CHARGE_LABELS = ("Loading & Unloading", "Transportation", "", "")

# A charge bigger than this is a typo, not a charge — the same class of guard as
# `MAX_DISCOUNT_PCT`. Ten crore on a loading line is somebody's stray zero.
MAX_CHARGE_AMOUNT = 100000000.0


def _parse_charges(form) -> tuple:
    """
    `(charges, error)` — the additional-charge repeater off a submitted form.

    Read **by index** rather than by three parallel `getlist()` calls, because
    an unchecked checkbox posts **nothing at all**: `charge_taxable` as a list
    would arrive shorter than the labels and silently pair the wrong flag with
    the wrong line. `charge_taxable_<n>` cannot misalign.

    Row rules, and each of them is a refusal to guess:

    - **Both blank** — skipped. Empty slots are the normal case and are not an
      error; a form offering four slots for two charges must not demand four.
    - **An amount that is not a number, or is negative** — refused. A negative
      charge is a discount wearing a disguise, and A2's discount column is where
      a reduction belongs, in the open.
    - **An amount with no label** — refused. A figure on a purchase order that
      does not say what it is for is exactly what a vendor queries.
    - **A label with a zero amount** — skipped. Nothing is being charged.

    Nothing is returned until every row has been read, so a bad fourth row does
    not leave the first three half-applied.
    """
    labels = form.getlist("charge_label")
    amounts = form.getlist("charge_amount")
    rows = max(len(labels), len(amounts))

    out = []
    for n in range(rows):
        label = str(labels[n] if n < len(labels) else "").strip()[:120]
        raw = str(amounts[n] if n < len(amounts) else "").strip()

        if not label and not raw:
            continue
        if raw:
            try:
                amount = float(raw)
            except ValueError:
                return [], (f"Charge amount for "
                            f"'{label or 'line ' + str(n + 1)}' must be a number.")
        else:
            amount = 0.0
        if amount < 0:
            return [], (f"Charge amount for '{label or 'line ' + str(n + 1)}' "
                        f"cannot be negative. A reduction belongs in the "
                        f"discount column.")
        if amount > MAX_CHARGE_AMOUNT:
            return [], (f"Charge amount for '{label or 'line ' + str(n + 1)}' "
                        f"is larger than this document allows.")
        if amount and not label:
            return [], (f"Charge line {n + 1} has an amount but no label. Say "
                        f"what the vendor is being asked to charge for.")
        if not amount:
            continue

        out.append({
            "label": label,
            "amount": round(amount, 2),
            # Absent checkbox means unticked means NOT taxable. The form ships
            # every box ticked, so the default a blank form produces is the
            # taxable one — the flag defaults to true where it is created, not
            # where it is read.
            "taxable": bool(form.get(f"charge_taxable_{n}")),
        })
    return out, ""


def charges_of(po: dict) -> list:
    """
    The charge lines on an order, or `[]`.

    A purchase order raised before 28 August 2026 has no `charges` key at all
    and reads as empty — no backfill, the same contract `written_off_against()`
    and `proforma.prior_invoiced` hold to.
    """
    return list((po or {}).get("charges") or [])


def charge_totals(charges: list) -> tuple:
    """
    `(taxable, exempt)` — the charge money that goes inside the tax base and the
    charge money that goes after it.

    Two figures rather than one, because they enter the arithmetic at different
    points and folding them together is the mistake this whole item was stopped
    on for a day.
    """
    taxable = round(sum(float(c.get("amount") or 0.0)
                        for c in (charges or []) if c.get("taxable")), 2)
    exempt = round(sum(float(c.get("amount") or 0.0)
                       for c in (charges or []) if not c.get("taxable")), 2)
    return taxable, exempt


def _line_total(rate: float, qty: float, disc_pct: float) -> float:
    """
    One line's amount, net of its discount, rounded once at the end.

    Rounded **once**, on the discounted product, rather than discounting an
    already-rounded amount: two roundings on 87 lines is how a purchase order
    ends up a rupee away from the vendor's invoice for no reason anybody can
    find. `discount_pct == 0` reproduces `round(rate * qty, 2)` exactly, which
    is what every line written before A2 carries.
    """
    # ⚠ To the paisa HALF UP (31 Oct 2026, Part B) — `roundoff.paise()`, not
    #   `round()`, which rounds the binary float half to even.
    return RO.paise(rate * qty * (1.0 - (disc_pct or 0.0) / 100.0))


# =============================================================================
# EXTRA (NON-BOQ) PURCHASE-ORDER LINES
# =============================================================================
#
# ⚠ **THIS IS NOT ONE OF CLIENT_CHANGES-2.md's TWENTY PHASE 3 ITEMS.** It is a
#   client request made *after* the 19 August 2026 meeting that produced that
#   list, it carries no 3A/3B/3C tag, and it is priced in neither quotation.
#   Built under the **29 August 2026** override block in `CLIENT_CHANGES.md`
#   §0, which says in terms that no agent may record it as a Phase 3 item or
#   count it toward the board. PROGRESS.md carries it outside the bars.
#
# The requirement, in the client's words: BOQ items are not enough. When raising
# a purchase order he needs to ask the vendor for additional parts that appear
# nowhere on the BOQ. He sent a list of those parts with **no prices and no
# units**.
#
# ── THREE SEPARATE CONCEPTS LIVE ON THIS RECORD AND MUST NOT BE CONFLATED ────
#
#   There are THREE, not two, and each enters the arithmetic at its own point:
#
#   ┌───────────────┬────────────────────────────┬─────────────────────────────┐
#   │ `line_items`  │ BOQ-derived or catalogue    │ into `subtotal`             │
#   │               │ lines; carry a `line_id`    │                             │
#   │               │ when raised from a schedule │                             │
#   ├───────────────┼────────────────────────────┼─────────────────────────────┤
#   │ `extra_lines` │ **new** — free-text parts;  │ into `subtotal`, exactly    │
#   │               │ carry **NO** `line_id`      │ as a `line_items` row does  │
#   ├───────────────┼────────────────────────────┼─────────────────────────────┤
#   │ `charges`     │ A3's 4-slot labelled        │ AFTER `subtotal`, into      │
#   │               │ repeater (loading, freight) │ `taxable_value`             │
#   └───────────────┴────────────────────────────┴─────────────────────────────┘
#
# ⚠ **An extra line is a LINE, not a charge.** It is goods this company is
#   buying from this vendor, so it sits inside `subtotal` exactly as a
#   `line_items` row does. It does **not** go through `_parse_charges()` or
#   `charge_totals()`, and the fact that both are "money that was not on the
#   schedule" is not a reason to merge them: a charge is what the vendor bills
#   us *beyond* the goods, and an extra line *is* goods.
#
# ⚠ **An extra line carries NO `line_id` and must never be given one.**
#   `line_id` is a BOQ identity — the key `/purchase/from-boq` matches a row
#   back to a schedule by (§2f, and the ₹1,99,122.50 that matching on `item_no`
#   once cost). An extra line has no BOQ ancestor, so it has no such identity,
#   and minting one would make a part that is on no schedule claim to be on one.
#   `tests/test_po_extra_lines.py` asserts the key is absent.
#
# ⚠ **NOT capped at four.** `PO_CHARGE_SLOTS = 4` is A3's *fixed* repeater for
#   labelled charges. Extra lines are open-ended — the client's own list runs to
#   about 74 distinct parts — so rows are added and removed like the create
#   form's item rows, and there is no slot count here at all. There is also no
#   maximum, deliberately: `_parse_lines()` has none either, and inventing one
#   for this repeater alone would refuse an order the item editor beside it
#   would accept.
#
# ⚠ **Free text, and there is no parts master.** The owner chose this
#   explicitly. `po_parts.py` is a **typeahead prefill and nothing else** — not
#   a collection, not a document, not editable through the UI, not a vocabulary.
#   A description that matches a seeded name prefills unit and rate; anything
#   else is accepted exactly as typed, with a blank rate.


# ── THE ASSUMED-RATE RULE, STATED EXACTLY (narrowed 14 September 2026) ──────
#
#     `rate_is_assumed` is true when — and only when — the rate box was posted
#     BLANK and the server filled it from `po_parts.py`. A figure that was in
#     the box when the form was submitted is a price the operator entered,
#     whatever the figure is, **including one equal to the seeded placeholder.**
#
# The owner's ruling, 14 September 2026, in his words: *"if I have entered
# price it is not a placeholder."* Until that day the mark was a claim about
# the FIGURE — true whenever the rate equalled the seeded one, however it got
# there — and it over-reported on purpose: an order raised that morning carried
# `150mm flange` at ₹1,350 and `16 sq mm wire` at ₹175, both entered, both
# chipped "placeholder · not quoted". The owner rejected that as a false
# statement about a price he had chosen, and the rule is narrowed to the one
# limb that is a fact rather than a coincidence: **the server put the figure
# there.** `_extra_assumed()`, the arithmetic test that carried the old rule,
# is deleted rather than kept beside the new one.
#
# Still derived on the SERVER, and still from nothing the browser is trusted
# to assert: the test is whether `rate_raw` — the string as posted — is empty,
# which is the same test the fill itself turns on. There is no hidden flag and
# there must not be one; the mark IS the fill, so the two cannot disagree.
#
# ⚠ What this costs, recorded rather than hidden: a person who types the
#   placeholder figure from memory is no longer marked. That is the owner's
#   call — a typed figure is a chosen one — and the chip's wording,
#   "placeholder · not quoted", stays true of every line it still marks.
#
# ⚠ It is why NO FORM MAY WRITE THE SEEDED FIGURE INTO THE BOX'S VALUE.
#   `xlFill()` offers it as the input's `placeholder` (ghost text) plus a
#   `data-seed` the amount preview reads, and `_extra_row_html()` draws a
#   stored placeholder line back into the edit form with a **blank** box and
#   the same ghost text. A form that wrote the seed into the value would post
#   an "entered" figure on every submit — the mark would never be set while
#   JavaScript ran, and resaving an order would silently turn its placeholders
#   into prices. `tests/test_po_extra_lines.py` §6 holds both halves.


def _parse_extra_lines(form) -> tuple:
    """
    `(extra_lines, error)` — the free-text extra-line repeater off a form.

    Row rules, and each is a refusal to guess:

    - **Every field blank** — dropped silently. The editor opens with blank
      rows on purpose and an untouched one is not a mistake, which is
      `_parse_lines()`'s own contract.
    - **A description and no rate** — **kept**, with rate 0, and shown as
      incomplete. This is the client's actual case: he sent a list of parts
      with no prices, and refusing the row would make the feature useless on
      the day it is most needed. The vendor is being asked to price it.
    - **A quantity, rate or discount with no description** — refused. A figure
      on a purchase order that does not say what it is for is exactly what a
      vendor queries, and it is the same refusal `_parse_charges()` makes.
    - **A negative quantity or rate** — refused, in the words `_parse_lines()`
      uses.

    Nothing is returned until every row has been read, so a bad fourth row does
    not leave the first three half-applied.
    """
    descs  = form.getlist("extra_desc")
    units  = form.getlist("extra_unit")
    qtys   = form.getlist("extra_qty")
    rates  = form.getlist("extra_rate")
    discs  = form.getlist("extra_discount")
    hsns   = form.getlist("extra_hsn")
    # The row's picture id (21 October 2026) — a hidden box on every row, so a
    # reprice, which re-reads this repeater whole, keeps the picture on the row
    # it was set on. Not part of `rows`: a row that is only a picture id is a
    # blank row, and a picture is never what makes a row exist.
    images = form.getlist("extra_image")
    # The part's make — the vendor's brand, "SANT" (26 October 2026). Free
    # text and optional, exactly as the HSN box is.
    makes  = form.getlist("extra_make")
    rows = max(len(descs), len(units), len(qtys), len(rates), len(discs), len(hsns),
               len(makes))

    def _at(seq, n):
        return str(seq[n] if n < len(seq) else "").strip()

    out = []
    for n in range(rows):
        desc = _at(descs, n)[:200]
        unit = _at(units, n)[:30]
        # Free text, as an item row's `hsn` is — the catalogue never validated
        # one against a tariff either. Blank is allowed and prints the chip.
        hsn  = _at(hsns, n)[:8]
        make = _at(makes, n)[:BP.MAKE_MAX]
        qty_raw, rate_raw, disc_raw = _at(qtys, n), _at(rates, n), _at(discs, n)

        if not (desc or unit or qty_raw or rate_raw or disc_raw or hsn or make):
            continue

        if not desc:
            return [], (f"Extra line {n + 1} has figures but no description. "
                        f"Say what the vendor is being asked to supply.")

        try:
            qty = float(qty_raw or 0)
        except ValueError:
            return [], f"Quantity for '{desc}' must be a number."
        if qty < 0:
            return [], f"Quantity for '{desc}' cannot be negative."

        rate = P.parse_money(rate_raw)
        if rate < 0:
            return [], f"Rate for '{desc}' cannot be negative."

        # ── THE PREFILL HAPPENS HERE, ON THE SERVER, AND THAT IS THE POINT ──
        #
        # ⚠ **The browser is not the mechanism and never was.** Until
        #   29 August 2026 the seeded rate reached the form only through
        #   `xlFill()`, which meant the feature did not exist with JavaScript
        #   disabled, broken, or — as was actually the case — never executed
        #   under test at all. Worse, the page reimplemented `po_parts._norm()`
        #   in JavaScript as `xlNorm()`, and **nothing checked that the two
        #   agreed**: the day they diverged the box would prefill a rate this
        #   function then declined to mark as assumed, and an invented price
        #   would travel to a vendor with no amber chip on it. That is the exact
        #   failure the chip exists to prevent.
        #
        # So the halves are inverted. The server fills the blank box from
        # `po_parts.py` on POST; the JavaScript is a live preview that reads a
        # map **this same module renders from `PP.prefill_map()`** and resolves
        # nothing itself. There is one implementation of "matches", it is
        # `PP.lookup()`, and it is reachable by the ordinary pytest suite.
        #
        # **A BLANK box only.** `rate_raw` is the string as posted, so a typed
        # `0` is a rate somebody chose and is left exactly as typed — the same
        # "suggest, never impose" contract `fillRate()` holds one repeater
        # along. The unit follows the same rule and for the same reason.
        #
        # **And the fill IS the mark.** `rate_is_assumed` is set here, on the
        # one condition that fills — a seeded description and an empty box —
        # and nowhere else: the rule above `_parse_extra_lines()`.
        seeded = PP.lookup(desc)
        assumed = False
        if seeded and not rate_raw:
            _canonical, seed_unit, seed_rate = seeded
            rate = seed_rate
            assumed = True
            if not unit:
                unit = seed_unit

        disc, disc_err = _parse_discount(disc_raw, desc)
        if disc_err:
            return [], disc_err

        # Only an id this store minted AND still holds is kept. A posted value
        # is never trusted into a record by shape alone.
        image = LI.valid_id(_at(images, n))
        pic = {LI.KEY: image} if image and LI.exists(image) else {}

        out.append({
            "type": "extra",
            "description": desc,
            "hsn": hsn,
            "unit": unit,
            "qty": qty,
            "rate": rate,
            "discount_pct": disc,
            # Reuses `_line_total()` — the SAME arithmetic A2 put on the item
            # rows, not a second copy of it. A2's discount is inside the tax
            # base and that has to remain true of an extra line, which it does
            # because `total` is already net and `subtotal` is what
            # `_tax_lines()` sees.
            "total": _line_total(rate, qty, disc),
            "rate_is_assumed": assumed,
            # ⚠ NO `line_id`. Deliberate, load-bearing, and asserted by a test.
            #   An extra line has no BOQ ancestor and must never claim one.
            **pic,
            # Absent when blank, as the picture is.
            **({"make": make} if make else {}),
        })
    return out, ""


def extra_lines_of(po: dict) -> list:
    """
    The extra lines on an order, or `[]`.

    A purchase order raised before 29 August 2026 has no `extra_lines` key at
    all and reads as empty — no backfill, the same contract `charges_of()` and
    `proforma.prior_invoiced` hold to, and what keeps every order already in
    the database printing byte-for-byte what it always printed.
    """
    return list((po or {}).get("extra_lines") or [])


def extra_lines_total(extra_lines: list) -> float:
    """
    What the extra lines add to `subtotal`, net of their own discounts.

    Its own function because it is also the figure the job-costing summary
    needs to show on a **row of its own**: extra-line spend is real cost with
    no BOQ line behind it, and folding it into a schedule-derived figure would
    make it invisible.
    """
    return round(sum(float(r.get("total") or 0.0)
                     for r in (extra_lines or [])), 2)


def _charge_rows_html(charges: list, posted_labels=None, posted_amounts=None,
                      posted_taxable=None) -> str:
    """
    The A3 repeater, `PO_CHARGE_SLOTS` rows of label + amount + taxable.

    Filled from three sources in falling priority, which is the same contract
    `edit_purchase_rates()`'s rate boxes hold to:

    1. **What the user just posted**, so a form rejected on its fourth row comes
       back with the first three still typed in rather than emptied.
    2. **What is stored on the order**, when there is an order.
    3. **`DEFAULT_PO_CHARGE_LABELS`**, which is a prefill and not a vocabulary —
       every one of these is an editable text box.

    `posted_taxable` is the **form itself**, not a list, because an unchecked
    box posts nothing: it is asked `charge_taxable_<n>` per row. `None` means
    this is not a re-render of a POST, and the box follows the stored flag.

    **The box ships ticked on a blank row.** That is where "taxable defaults to
    true" actually lives — a charge on a purchase order we issue is inside the
    taxable value (see the section note), and the operator has to take an action
    to say otherwise.
    """
    out = ""
    for n in range(PO_CHARGE_SLOTS):
        stored = charges[n] if n < len(charges) else {}

        if posted_labels is not None and n < len(posted_labels):
            label = str(posted_labels[n])
        else:
            label = str(stored.get("label") or "")
            if not label and not stored and n < len(DEFAULT_PO_CHARGE_LABELS):
                label = DEFAULT_PO_CHARGE_LABELS[n]

        if posted_amounts is not None and n < len(posted_amounts):
            amount = str(posted_amounts[n])
        elif stored.get("amount"):
            amount = f"{float(stored['amount']):.2f}"
        else:
            amount = ""

        if posted_taxable is not None:
            taxable = bool(posted_taxable.get(f"charge_taxable_{n}"))
        elif stored:
            taxable = bool(stored.get("taxable"))
        else:
            taxable = True

        out += f"""
        <div class="chg-row">
          <input type="text" name="charge_label" value="{P.esc(label)}"
                 placeholder="what the charge is for" maxlength="120"/>
          <input type="number" name="charge_amount" value="{P.esc(amount)}"
                 min="0" step="0.01" placeholder="0.00" oninput="recalc()"/>
          <label class="chg-tax">
            <input type="checkbox" name="charge_taxable_{n}" value="1"
                   {"checked" if taxable else ""} onchange="recalc()"/>
            <span>Taxable</span>
          </label>
        </div>"""
    return out


def _charge_section_html(charges: list, posted_labels=None, posted_amounts=None,
                         posted_taxable=None) -> str:
    """
    The whole `form-section` the repeater lives in, so the create form and the
    reprice form cannot describe the same field two different ways.
    """
    rows = _charge_rows_html(charges, posted_labels, posted_amounts, posted_taxable)
    return f"""
        <div class="form-section">
          <div class="section-title">Additional charges</div>
          <div class="chg-head">
            <span>Charge</span><span>Amount (&#8377;)</span><span></span>
          </div>
          {rows}
          <small class="field-hint">Loading, transportation and anything else
            this vendor is billing us for beyond the line items. <b>Taxable</b>
            puts the charge inside the value the vendor computes GST on, which
            is what an incidental expense on their own supply is
            &mdash; s.15(2)(c). Untick it only for a cost somebody other than
            this vendor is charging us. Leave a row blank and it is not used.</small>
        </div>"""


# How many blank extra-line rows the form opens with. A floor, not a cap — the
# "+ Add part" button adds as many more as anybody wants, and `_parse_extra_lines()`
# drops every row left untouched.
DEFAULT_EXTRA_ROWS = 3


def _extra_row_html(desc="", unit="", qty="", rate="", disc="", hsn="",
                    image="", make="") -> str:
    """
    One row of the extra-line repeater. Also the `<template>` a new row clones.

    Eight cells to `.line-row`'s six, and a different set of them — a free-text
    description, an HSN and a unit where the item editor has a catalogue
    `<select>` — so it gets its own `.xl-row` grid rather than borrowing one
    that does not fit. That is the same call A3's `.chg-row` made for the same
    reason.

    ⚠ **The HSN box arrived on 14 September 2026, and it was a defect that it
      had not.** The printed order flags a blank HSN on every goods row with
      the `add HSN` chip — an item row's HSN comes from the catalogue, so the
      chip is a note about the catalogue — but an extra part has no catalogue,
      and the chip was demanding a figure no form offered a box for. It is
      optional, free text, never validated against a tariff, and `po_parts.py`
      seeds none: an HSN is statutory data, and inventing one is worse than
      leaving the box blank and letting the chip ask.

    ⚠ **The seeded rate is OFFERED, never written into the box** (14 September
      2026). A blank rate box on a seeded part carries the figure as the
      input's `placeholder` — ghost text the operator can read — and as
      `data-seed`, which the amount preview multiplies by; the box itself
      posts blank, which is the one condition that fills it on the server and
      the one condition that marks the line. Rendered here, on the server, so
      a stored placeholder line and a rejected POST show the figure with no
      keystroke and no JavaScript; `xlFill()` does the same live as the
      description changes. The rule is above `_parse_extra_lines()`.

    ⚠ **`extra_image` is on EVERY row, blank or not** (21 October 2026). It
      carries the row's picture id through a save of this repeater — the
      reprice form re-reads the extra lines whole — and the lists are read by
      position, so a row without the box would shift every picture below it
      onto the wrong part. A hidden input draws no grid cell. The picture
      itself is set on the order's Pictures page, never typed here.

    `extra_make` (26 October 2026) sits immediately after the part, where the
    printed order puts its Make column. Its grid track is `MAKE_FORM_STYLES`',
    loaded by the form pages only — `PURCHASE_STYLES` is hashed by the PO
    golden's `head`.
    """
    # Looked up on the description alone, whether or not the box carries a
    # value: ghost text is invisible behind a value, and the moment the box is
    # cleared the preview has to agree with what the server will then fill.
    # `xlFill()` keeps the same rule live.
    hit = PP.lookup(desc) if desc else None
    seed = f"{hit[2]:.2f}" if hit else ""
    return f"""
        <div class="xl-row">
          <input type="text" name="extra_desc" value="{P.esc(desc)}"
                 list="xl-parts" maxlength="200" placeholder="part, as you would say it to the vendor"
                 oninput="xlFill(this)"/>
          <input type="text" name="extra_make" value="{P.esc(make)}"
                 maxlength="{BP.MAKE_MAX}" placeholder="Make"/>
          <input type="text" name="extra_hsn" value="{P.esc(hsn)}"
                 maxlength="8" placeholder="HSN" inputmode="numeric"/>
          {UN.select_html("extra_unit", unit, blank="Unit")}
          <input type="number" name="extra_qty" value="{P.esc(qty)}"
                 min="0" step="any" placeholder="Qty" oninput="recalc()"/>
          <input type="number" name="extra_rate" value="{P.esc(rate)}"
                 min="0" step="0.01" placeholder="{seed or 'Rate'}"
                 data-seed="{seed}" oninput="recalc()"/>
          <input type="number" name="extra_discount" value="{P.esc(disc)}"
                 min="0" max="100" step="any" placeholder="0" oninput="recalc()"/>
          <input type="hidden" name="extra_image" value="{P.esc(LI.valid_id(image))}"/>
          <span class="ln-amt">&#8212;</span>
          <button type="button" class="btn-remove-line"
                  onclick="this.closest('.xl-row').remove(); recalc();">&#215;</button>
        </div>"""


def _extra_section_html(extra_lines: list, posted=None) -> str:
    """
    The whole `form-section` the extra-line repeater lives in.

    Shared by every form that raises or reprices an order — `/purchase/create`,
    `/purchase/edit/<id>`, `/purchase/from-boq/<boq_id>` and
    `/purchase/from-draft/<draft_id>` — so no two of them can describe the same
    field two different ways: `_charge_section_html()`'s contract, one repeater
    further down the form. Every page that draws it also draws
    `_po_form_script_html()`, which is the JavaScript it needs.

    Filled from three sources in falling priority, which is that same contract:

    1. **What the user just posted** (`posted` is the form), so a rejected POST
       comes back with every row still typed in rather than emptied.
    2. **What is stored on the order**, when there is an order.
    3. **Blank rows**, padded to `DEFAULT_EXTRA_ROWS`.

    ⚠ **It was drawn on `/purchase/create` and `/purchase/edit/<id>` ONLY until
      14 September 2026**, kept off the two upstream forms as a recorded
      deviation — see `_write_upstream_po()` for what changed and why.
    """
    rows_data = []
    if posted is not None:
        descs = posted.getlist("extra_desc")
        units = posted.getlist("extra_unit")
        qtys  = posted.getlist("extra_qty")
        rates = posted.getlist("extra_rate")
        discs = posted.getlist("extra_discount")
        hsns  = posted.getlist("extra_hsn")
        imgs  = posted.getlist("extra_image")
        makes = posted.getlist("extra_make")
        n_rows = max(len(descs), len(units), len(qtys), len(rates), len(discs),
                     len(hsns), len(makes))
        for n in range(n_rows):
            rows_data.append((
                descs[n] if n < len(descs) else "",
                units[n] if n < len(units) else "",
                qtys[n]  if n < len(qtys)  else "",
                rates[n] if n < len(rates) else "",
                discs[n] if n < len(discs) else "",
                hsns[n]  if n < len(hsns)  else "",
                imgs[n]  if n < len(imgs)  else "",
                makes[n] if n < len(makes) else "",
            ))
    else:
        for r in extra_lines or []:
            rows_data.append((
                str(r.get("description") or ""),
                str(r.get("unit") or ""),
                _fmt_qty(float(r.get("qty") or 0.0)) if r.get("qty") else "",
                # A placeholder line comes back with a BLANK box and the seed
                # as ghost text — `_extra_row_html()` looks it up — so that
                # saving the form again does not turn a figure nobody entered
                # into one somebody did. Type it to keep it.
                "" if r.get("rate_is_assumed") else (
                    f"{float(r.get('rate') or 0.0):.2f}" if r.get("rate") else ""),
                f"{float(r.get('discount_pct') or 0.0):g}" if r.get("discount_pct") else "",
                # Absent on every extra line written before 14 Sep 2026; reads
                # as blank, and the chip on the printed order asks for it.
                str(r.get("hsn") or ""),
                # The picture rides through a reprice on its own row.
                LI.image_of(r),
                # Absent on every extra line written before 26 Oct 2026.
                str(r.get("make") or ""),
            ))
    while len(rows_data) < DEFAULT_EXTRA_ROWS:
        rows_data.append(("", "", "", "", "", "", "", ""))

    rows = "".join(_extra_row_html(*r) for r in rows_data)
    options = "".join(f'<option value="{P.esc(n)}"></option>'
                      for n in PP.suggestions())
    return f"""
        <div class="form-section">
          <div class="section-title">Extra parts &mdash; not on the schedule</div>
          <div class="xl-head">
            <span>Part</span><span>Make</span><span>HSN</span><span>Unit</span><span>Qty</span>
            <span>Rate (&#8377;)</span><span>Disc %</span>
            <span style="text-align:right;">Amount</span><span></span>
          </div>
          <div id="xlines">{rows}</div>
          <datalist id="xl-parts">{options}</datalist>
          <button type="button" class="btn btn-ghost" onclick="addExtra()"
                  style="margin-top:.3rem;">+ Add part</button>
          <small class="field-hint">Anything you need from this vendor that is
            not a BOQ item. <b>Type the part however you say it</b> &mdash; this
            is free text, not a catalogue, and nothing here has to exist
            anywhere else first. These are <b>goods</b>, so they sit in the
            order's sub&nbsp;total beside the items above, not in the additional
            charges below.
            <br/><b>Rates are suggested, never quoted.</b> A part we have seen
            before fills in its unit and shows a placeholder rate greyed in the
            box. Leave the box empty and the order goes out at that figure,
            flagged on screen as <b>a placeholder nobody has quoted</b> &mdash;
            never on the order the vendor receives. Type a rate, the same figure
            or any other, and it is your price and is not flagged. On a part we
            have not seen, a blank rate asks the vendor to price it.
            <b>HSN</b> is optional here and is not
            checked against any tariff &mdash; leave it blank and the printed
            order marks it as still to add. <b>Make</b> is the brand you want
            &mdash; optional, printed in its own column beside the part. Leave
            a whole row blank and it is not used.</small>
        </div>"""


def _po_form_script_html() -> str:
    """
    The `<template>` a new extra row clones, and the JavaScript every
    purchase-order form shares — drawn wherever `_extra_section_html()` is.

    ⚠ **One copy, and the page supplies `recalc()`.** Until 14 September 2026
      this lived twice — on `/purchase/create` and again on
      `/purchase/edit/<id>` — and the second copy had `recalc()` stubbed to
      nothing, so the **Amount** column on the reprice form never filled and
      read "—" against a row carrying a quantity and a rate. The two upstream
      forms were about to become a third copy. Now every form draws this block
      and defines its own `recalc()` — the create form keeps its live total
      strip; the reprice form and the upstream forms fill the row amounts and
      nothing else — and the arithmetic lives here once.

    What is in it, all of it a **preview and none of it the mechanism**:

    - `XSEED` — `PP.prefill_map()` rendered through `P.json_for_script()`
      (ABOUT.md §7.9e): a finished lookup table, aliases already resolved and
      keys already normalised in Python. The browser holds no alias table and
      no rule about what "matches" — see `_parse_extra_lines()` for why
      `xlNorm()` was removed and must not come back.
    - `lineAmt(q, r, d)` — `_line_total()`'s shape in JavaScript: discount the
      product, round once. The server is the authority and recomputes every
      figure on POST; this only has to agree with what will be stored.
    - `showAmt(cell, amt)` — the Indian grouping `_inr()` prints, or "—" for
      nothing, so a cell reads the same before and after a keystroke.
    - `xlAmounts()` — fill every extra row's Amount cell and return the sum,
      for a page that keeps a total strip.
    - `xlFill(input)` — the typeahead prefill: one dictionary lookup, an empty
      unit box filled, and the rate **offered as ghost text and `data-seed`,
      never written into the box** — the box posts blank, which is what the
      server fills and marks (the rule above `_parse_extra_lines()`).
    - `addExtra()` — clone a blank row.

    `recalc()` is called from here and defined by the page. A function defined
    in a later `<script>` is fine to call, because nothing in this block runs
    before the whole page has loaded.
    """
    seed_json = P.json_for_script(PP.prefill_map())
    return f"""
      <template id="xline-tpl">{_extra_row_html()}</template>

      <script>
        /* The seeded prefill list, normalised name -> {{u: unit, r: rate}}.
           ⚠ Every `r` here is an ASSUMED PLACEHOLDER, not a quoted price — see
           po_parts.py. It is shown greyed in an empty box, filled by the
           server if the box is still empty on POST, and flagged on screen
           until somebody types a rate. Through json_for_script(), never
           json.dumps: this is JSON going into a <script> block (ABOUT.md
           §7.9e). */
        var XSEED = {seed_json};

        /* The same shape as _line_total(): discount the product, then round
           once. The server is the authority and recomputes it on POST -- a
           preview only has to agree with what will be stored. */
        function lineAmt(q, r, d) {{
          if (d < 0) d = 0;
          if (d > 100) d = 100;
          return Math.round(q * r * (1 - d / 100) * 100) / 100;
        }}

        function showAmt(cell, amt) {{
          if (!cell) return;
          cell.textContent = amt ? amt.toLocaleString('en-IN',
            {{minimumFractionDigits: 2, maximumFractionDigits: 2}}) : '\\u2014';
        }}

        /* Extra free-text lines are LINES: what this returns joins the same
           sub total the item rows join, and NOT the charge split. */
        function xlAmounts() {{
          var sub = 0;
          document.querySelectorAll('#xlines .xl-row').forEach(function (row) {{
            var q = parseFloat(row.querySelector('input[name="extra_qty"]').value) || 0;
            var rEl = row.querySelector('input[name="extra_rate"]');
            /* A blank box previews the seeded figure the server will fill on
               POST; a typed one -- a typed 0 included -- is what it says. */
            var r = rEl.value !== '' ? (parseFloat(rEl.value) || 0)
                                     : (parseFloat(rEl.dataset.seed) || 0);
            var dEl = row.querySelector('input[name="extra_discount"]');
            var amt = lineAmt(q, r, dEl ? (parseFloat(dEl.value) || 0) : 0);
            sub += amt;
            showAmt(row.querySelector('.ln-amt'), amt);
          }});
          return sub;
        }}

        function addExtra() {{
          var tpl = document.getElementById('xline-tpl');
          document.getElementById('xlines').appendChild(tpl.content.cloneNode(true));
          recalc();
        }}

        /* A LIVE PREVIEW, NOT THE MECHANISM. The server fills a blank rate
           from po_parts.py on POST, so an extra line prefills correctly with
           this script disabled, broken or never executed. All this does is put
           the figure in front of the operator before they submit.

           ⚠ It resolves NOTHING. XSEED above is a finished lookup table that
           Python built from po_parts.INDEX — aliases already resolved, keys
           already normalised — so this is one dictionary lookup. There is no
           second implementation of "matches" on this page and there must not
           be one added: a normalisation rule written here in JavaScript could
           not be checked against the Python one that decides whether a rate is
           the placeholder figure. Anything this lookup misses, the server
           still fills on POST.

           Suggest, never impose. The unit is filled into an empty box and a
           typed one is left alone -- fillRate()'s contract. The RATE is never
           written into the box at all (14 September 2026): it goes into the
           ghost text and data-seed, and the box stays blank until somebody
           types. A blank box is the one thing the server fills AND the one
           thing it marks as a placeholder, so a value written here would post
           as an entered price and the mark could never be set. Reset on a
           miss, so a stale ghost cannot preview a figure the server will not
           fill. */
        function xlFill(input) {{
          var hit = XSEED[input.value.toLowerCase().replace(/\\s+/g, ' ').trim()];
          var row = input.closest('.xl-row');
          var unit = row.querySelector('input[name="extra_unit"]');
          var rate = row.querySelector('input[name="extra_rate"]');
          if (rate) {{
            rate.placeholder = hit ? hit.r.toFixed(2) : 'Rate';
            rate.dataset.seed = hit ? hit.r.toFixed(2) : '';
          }}
          if (hit && unit && !unit.value) {{ unit.value = hit.u; }}
          recalc();
        }}
      </script>"""


def _alert(msg: str, msg_type: str) -> str:
    if not msg:
        return ""
    icon = "&#10003;" if msg_type == "success" else "&#10007;"
    return f'<div class="alert alert-{P.esc(msg_type)}">{icon} {P.esc(msg)}</div>'


# =============================================================================
# THE VENDOR — one block, three create paths
# =============================================================================
#
# `/purchase/create`, `/purchase/from-boq` and `/purchase/from-draft` all have
# to answer "who are we buying from", and they must answer it identically: the
# same picker over the same address book, the same two refusals in the same
# order, and the same five fields snapshotted onto the record. Three copies of
# that is three chances for one of them to accept a vendor the others refuse.
#
# So it is extracted here rather than written twice more, and `create_purchase()`
# was changed to call it — the extraction is the point, and a helper only the new
# routes used would be the second copy it exists to prevent. The refusal wording
# and the ordering are unchanged, deliberately, because they are what the
# existing tests read.

def _vendor_from(form) -> tuple:
    """
    Returns `(fields, error)` — the vendor block a PO record carries, or why not.

    **The address book is the only path**, unlike `po_draft.vendor_from()` which
    also takes a typed one-off supplier. That difference is real and is kept: a
    draft PO is a request for a quotation and may go to a fabricator nobody has
    filed, whereas this document commits money and quotes the vendor's GSTIN
    back at them on a record we claim input tax credit against.

    ⚠ **Still not a vendor master** — ABOUT.md §7 gap B6, which now has a third
      consumer rather than two.
    """
    vendor_id = (form.get("vendor_id") or "").strip()
    vendor = STORE["addresses"].get(vendor_id)
    if not vendor_id:
        return {}, "Choose the vendor this order goes to."
    if not vendor:
        return {}, "That vendor is no longer in the address book."
    return {
        "vendor_id":    vendor_id,
        "vendor_name":  vendor.get("company") or vendor.get("label") or "",
        "vendor_gstin": vendor.get("gstin", ""),
        "to":           _addr_block(vendor),
        "vendor_ref":   (form.get("vendor_ref") or "").strip(),
    }, ""


def _vendor_field(selected: str) -> str:
    """The vendor form group — one widget, so three forms cannot offer three."""
    return f"""<div class="form-group">
              <label for="vendor_id">Vendor *</label>
              <select id="vendor_id" name="vendor_id" required>
                {picker_options("— choose vendor —", only_types=VENDOR_TYPES, selected=selected)}
              </select>
              <small class="field-hint">From the address book, vendors only.
                Add one at <a href="{url_for("address.add_address")}">Address Book</a>
                if the supplier is not listed.</small>
            </div>"""


# =============================================================================
# THE UPSTREAM LINKS — boq_id, project_id, and line_id on every line
# =============================================================================
#
# All three are **optional**, all three default to `""` / absent, and a purchase
# order carrying none of them is the normal case rather than an incomplete one.
# That is the same contract `proforma.prior_invoiced` and `ra.tax_slabs` hold
# to: a new field defaults cleanly, nothing is backfilled, and every record
# written before it existed renders exactly as it did.
#
# ⚠ **`line_id` is the key and `item_no` is a label.** Item numbers restart per
#   section and the client's own section A carries item 17 twice — a flexible
#   sprinkler drop at ₹1,800 and a 150 mm butterfly valve at ₹14,572.50. Keying
#   on it collapsed 87 priced lines into 77 and waved ₹1,99,122.50 of over-claim
#   through on their real schedule (ABOUT.md §3 property 0). Nothing here ever
#   matches on `item_no`; it is carried for the person reading the document.

def _project_name_of(project_id: str) -> str:
    """
    The project's own name, or `""`.

    Stored on the record rather than looked up at render, so the PO still reads
    as a historical document if the project is removed — `proforma.quotation_ref`
    and `ra.boq_ref` make the same call for the same reason.
    """
    proj = (STORE.get("projects") or {}).get(str(project_id or "")) or {}
    return str(proj.get("name") or "")


def _project_of_boq(boq: dict) -> tuple:
    """
    `(project_id, project_name)` a PO inherits from the BOQ it is raised against.

    **Inherited at create and then STORED, never derived.** A PO entered from
    scratch can be tagged to a project with no BOQ behind it at all, so the link
    cannot be a lookup through `boq_id` — there would be nothing to look through.

    ⚠ A BOQ with no `project_id` gives the PO **no project**, and specifically
      does not fall back to the BOQ's free-text `project_name`. That field is a
      display label; `project_id` is the grouping key (project.py's docstring
      says so in as many words), and inventing an id-less project name here
      would put a row on no project's page while looking as though it had one.
    """
    pid = str(boq.get("project_id") or "")
    name = _project_name_of(pid)
    return (pid, name) if name else ("", "")


def _boq_lines_by_id(boq: dict) -> dict:
    """`{line_id: line}` for the BOQ, so a picked row can find its HSN and rate."""
    out = {}
    for li in boq.get("line_items") or []:
        lid = BQ._line_id(li.get("line_id"))
        if lid:
            out[lid] = li
    return out


def _po_lines_from_picked(picked: list, boq: dict) -> tuple:
    """
    Returns `(line_items, error)` — `boqpick` rows in this module's line shape.

    The rows are **snapshotted into the PO record here and now**. Nothing on the
    printed order is ever re-read from the live BOQ afterwards, which is not a
    stylistic preference: `print_ra()` looped `boq["line_items"]` instead of the
    bill's own claims, so a line deleted from the schedule vanished from the
    printed table while its amount stayed inside the printed subtotal — an
    invoice whose rows did not add up to its own total, green the whole time
    because every print test rendered against data nobody then touched
    (ABOUT.md §5, `/ra/print` reads the RECORD).

    A **specification header** comes across carrying its clause and no money, so
    the supplier can read what they are being asked to supply (DOMAIN.md §2.2).
    It has no quantity, no rate and no amount, and is excluded from both totals.
    """
    by_lid = _boq_lines_by_id(boq)
    items = []
    for row in picked:
        lid = str(row.get("line_id") or "")
        src = by_lid.get(lid) or {}
        if row.get("is_header"):
            items.append({
                "type":      "item",
                "is_header": True,
                "line_id":   lid,
                "name":      str(row.get("description") or ""),
                "part_no":   str(row.get("item_no") or ""),
                "hsn":       "",
                "qty":       0.0,
                "unit":      "",
                "price":     0.0,
                "total":     0.0,
                "depth":     0,
            })
            continue

        qty = float(row.get("qty") or 0.0)
        if qty <= 0:
            return [], (f"Quantity for item {row.get('item_no') or '(unnumbered)'} "
                        f"must be greater than zero.")
        rate = float(row.get("rate") or 0.0)
        if rate < 0:
            return [], (f"Rate for item {row.get('item_no') or '(unnumbered)'} "
                        f"cannot be negative.")

        items.append({
            "type":      "item",
            "is_header": False,
            # THE key. Carried so this row can be traced back to the schedule
            # line it was ordered against however the item numbers are later
            # renumbered by a revision.
            "line_id":   lid,
            "name":      str(row.get("description") or ""),
            "part_no":   str(row.get("item_no") or ""),
            # The BOQ line carries a supply HSN and an installation SAC. Only
            # the supply code belongs on a material order — INCLUDE_INSTALL_TRACK.
            "hsn":       str(src.get("supply_hsn") or ""),
            "qty":       qty,
            "unit":      str(row.get("unit") or ""),
            "price":     rate,
            "total":     RO.paise(rate * qty),
            "depth":     0,
            # The make typed in the picker (26 Oct 2026). A BOQ line has no
            # make FIELD of its own, so it opens at whatever the import remark
            # says and nothing otherwise (29 Oct 2026, §0 fifty-ninth block,
            # A3); absent when left blank.
            **({"make": row["make"]} if row.get("make") else {}),
            # The picture chosen from the item's library (29 Oct 2026, §0
            # fifty-ninth block, B2), with its NAME. `picked_lines()` has
            # already validated the choice against this item's own library;
            # `carry()` writes no key at all on a line without one.
            **LI.carry(row),
        })

    if not any(not r["is_header"] for r in items):
        return [], "Add at least one item to the purchase order."
    return items, ""


def _round_off_of(taxable_value: float, tax_info: dict, charges: list,
                  grand: float) -> float:
    """The signed round-off on an order — `grand` less what it rounds from."""
    _ch_taxable, ch_exempt = charge_totals(charges)
    exact = round(float(taxable_value or 0.0) + float((tax_info or {}).get("total") or 0.0)
                  + ch_exempt, 2)
    return round(float(grand or 0.0) - exact, 2)


def _totals_of(items: list, tax_type: str, cgst: float, igst: float,
               charges: list = None, extra_lines: list = None,
               round_on: bool = True) -> tuple:
    """
    `(subtotal, taxable_value, tax_info, grand_total, total_qty)` for a set of
    PO lines, their extra free-text lines and their A3 charge lines.

    The same `quotation._tax_lines()` every purchase order has always used, with
    SGST forced equal to CGST exactly as the create form forces it. The tax is
    **input** tax we pay — the opposite side of the ledger from a tax invoice —
    and none of that arithmetic is shared with the sell chain, only the
    furniture it prints inside.

    ⚠ **WHERE EACH OF THE THREE ENTERS, which is the whole of the arithmetic:**

        subtotal      = sum(line totals) + sum(extra line totals)
                                                      ← extra lines enter HERE,
                                                        as LINES, beside items
        taxable_value = subtotal + taxable charges    ← A3 enters HERE instead
        tax           = _tax_lines(taxable_value)     ← so tax follows both up
        grand_total   = taxable_value + tax + exempt charges

    **Three concepts, two entry points, and the difference is not cosmetic.**
    An extra line is *goods we are buying from this vendor*, so it belongs in
    `subtotal` exactly where a `line_items` row belongs. A charge is what the
    vendor bills us *beyond* the goods, so it joins one step later. Putting an
    extra line through `charge_totals()` would give the right grand total by the
    wrong route and print it in the wrong place on the sheet.

    `subtotal` therefore still means what it always meant — **the sum of the
    line amounts** — with the free-text lines counted as the lines they are. An
    order with no extra lines and no charges has `taxable_value == subtotal`, so
    **every stored total on every order raised before this pass is reproduced to
    the rupee**, and the printed "Taxable Value" row prints the same number it
    always did.

    A **non-taxable** charge is added after the tax and is not in the base,
    which is the one line of code the `taxable` flag buys.
    """
    subtotal = round(sum(float(r.get("total") or 0.0) for r in items)
                     + extra_lines_total(extra_lines), 2)
    ch_taxable, ch_exempt = charge_totals(charges)
    taxable_value = round(subtotal + ch_taxable, 2)
    # ⚠ Every tax head to the paisa (31 Oct 2026, Part B): `_tax_lines()` is
    #   the frozen quotation's and returns the raw products.
    tax_info = RO.paise_tax(_tax_lines(taxable_value, tax_type,
                                       cgst_rate=cgst, sgst_rate=cgst,
                                       igst_rate=igst))
    # ⚠ **Rounded to the whole rupee, HALF UP** (31 October 2026, §0
    #   sixty-second block — the client: "₹11,419.80 must print as 11,420").
    #   `roundoff.rupee()`, never `round()`, which sends .50 to the even rupee.
    #   The difference is `_round_off_of()`, stored on the order as `round_off`.
    #   From the same date, later: only when the order's own "Round off to
    #   nearest rupee" tick is on (`round_on`, stored as `round_off_on`).
    grand, _ro = RO.apply(taxable_value + float(tax_info.get("total") or 0.0)
                          + ch_exempt, round_on)
    # Extra lines are quantities of goods, so they count toward the order's
    # total quantity for the same reason they count toward its value.
    total_qty = round(sum(float(r.get("qty") or 0.0) for r in items)
                      + sum(float(r.get("qty") or 0.0)
                            for r in (extra_lines or [])), 3)
    return subtotal, taxable_value, tax_info, grand, total_qty


def _catalogue_hidden() -> bool:
    """
    Is the product catalogue switched off? `auth.blueprint_hidden()` — the one
    accessor every surface reads the switch through — imported in the function
    body exactly as `_repricer()` imports `auth`, so the arrow does not join
    the module graph for one boolean.
    """
    import auth
    return auth.blueprint_hidden("product")


def _product_options(selected: str = "", *, spec: list = None,
                     boq: list = None) -> str:
    """
    The <option> list for one line row: the placeholder, then EITHER the
    catalogue (switched on) OR the Specification library (switched off), then
    the BOQ items either way.

    Includes **support** items prominently — a pump casing or a base frame is
    exactly the sort of thing that is bought rather than sold on its own, so
    the type that the sell-side picker treats as a sub-component is a
    first-class choice here.

    ⚠ **Reads `auth.HIDDEN_BLUEPRINTS`** through `_catalogue_hidden()`. Hidden
      → no catalogue row (12 September 2026, gap 38) and, from 31 October
      2026, the Specification library in its place — the quotation's own
      arrangement. Until that date the hidden state offered the placeholder
      ALONE, which left a from-scratch order writable only as extra parts and
      is the empty dropdown the client hit (§0 sixtieth block). The catalogue
      rows themselves are byte-for-byte what they were.

    `spec` / `boq` are `buypick`'s already-built entry lists, so the create
    form builds them once for all its rows rather than once per row.
    """
    opts = '<option value="">&#8212; select item &#8212;</option>'
    hidden = _catalogue_hidden()
    if not hidden:
        for pid, p in sorted(STORE["products"].items(),
                             key=lambda kv: (kv[1].get("name") or "").lower()):
            sel  = " selected" if pid == selected else ""
            kind = (p.get("type") or "standalone")[:3].upper()
            opts += (f'<option value="{P.esc(pid)}"{sel}>'
                     f'[{kind}] {P.esc(p.get("name"))} ({P.esc(p.get("part_no"))})</option>')
    return opts + BYP.groups_html(selected, with_spec=hidden, spec=spec, boq=boq)


# =============================================================================
# CSS — purchase-only
# =============================================================================
# Plain string, not an f-string, so the CSS braces are written once. Layered
# after BASE_STYLES / QUOTATION_STYLES. Deliberately does NOT load
# PROFORMA_STYLES or INVOICE_STYLES: this is the other pipeline, and borrowing
# a sell-side sheet is how the separation would quietly rot. Anything the buy
# side needs is declared here.

PURCHASE_STYLES = """
<style>
  /* ── Print: the discount column ───────────────────────────────────────
     `.c-disc` is declared HERE and not in `QUOTATION_STYLES` beside its eight
     siblings, and that is the whole point of this constant. The sell chain's
     column widths are shared by the quotation, the proforma and the tax
     invoice, all three of which are pinned byte-for-byte; a rule added there
     moves three digests for a column only the buy sheet draws. Narrow, because
     "12.5%" is the widest thing it will ever hold. */
  .c-disc { width:14mm; text-align:right; font-variant-numeric:tabular-nums;
            font-size:var(--fs-xs); }

  /* ── Screen: form ─────────────────────────────────────────────────── */
  .field-hint {
    display:block; margin-top:.35rem; font-size:.76rem;
    color:var(--muted); line-height:1.45; font-weight:400;
    text-transform:none; letter-spacing:0;
  }

  /* The buy-side banner. A PO looks enough like the sell-side documents that
     somebody will eventually open one expecting a quotation, so the direction
     of the money is stated once, in words, at the top of the form. */
  .buy-note {
    background:var(--surface); border:1px solid var(--border);
    border-left:3px solid var(--navy); border-radius:var(--radius);
    padding:.9rem 1.2rem; margin-bottom:1.4rem; font-size:.88rem;
  }
  .buy-note b { color:var(--navy); }
  .buy-note .bn-sub { color:var(--muted); font-size:.82rem; margin-top:.25rem; }

  /* Repeating line editor — same shape as product.py's BOM child rows, which
     is the established pattern in this app for "a few rows, no JS model". */
  .line-row {
    display:grid; grid-template-columns:1fr 90px 130px 80px 120px 34px;
    gap:.55rem; align-items:center; margin-bottom:.55rem;
  }
  .line-head {
    display:grid; grid-template-columns:1fr 90px 130px 80px 120px 34px;
    gap:.55rem; font-size:.72rem; font-weight:700; color:var(--muted);
    text-transform:uppercase; letter-spacing:.05em; margin-bottom:.4rem;
  }
  .line-row .ln-amt {
    font-variant-numeric:tabular-nums; text-align:right;
    font-size:.86rem; color:var(--muted); padding-right:.2rem;
  }
  .btn-remove-line {
    background:none; border:1px solid var(--border); border-radius:7px;
    color:var(--muted); cursor:pointer; font-size:1rem; line-height:1;
    padding:.35rem .5rem;
  }
  .btn-remove-line:hover { border-color:var(--brand); color:var(--brand); }
  .po-total-strip {
    display:flex; justify-content:flex-end; gap:1.4rem; flex-wrap:wrap;
    margin-top:.9rem; padding-top:.9rem; border-top:1px solid var(--border);
    font-size:.9rem;
  }
  .po-total-strip b { font-size:1.05rem; color:var(--brand); }
  @media (max-width:640px){
    .line-row, .line-head { grid-template-columns:1fr 70px 110px; }
    .line-head span:nth-child(4), .line-head span:nth-child(5),
    .line-head span:nth-child(6),
    .line-row input[name="line_discount"],
    .line-row .ln-amt { display:none; }
  }

  /* ── Screen: status badges ────────────────────────────────────────── */
  .po-badge {
    display:inline-block; font-size:.68rem; font-weight:700;
    text-transform:uppercase; letter-spacing:.05em;
    border-radius:10px; padding:.14rem .5rem; white-space:nowrap;
    background:#EDECF1; color:#4B4459;
  }
  .po-issued             { background:var(--navy-lt); color:var(--navy); }
  .po-acknowledged       { background:#E3ECFA; color:#1B4C8C; }
  .po-partially-received { background:#FFF4D6; color:#8A5A00; }
  .po-received           { background:#E4F3E7; color:#1E6B2E; }
  .po-cancelled          { background:#F3E4E4; color:#8C2A2A; }

  /* ── Screen: the PO panel on the view page ────────────────────────── */
  .po-panel {
    background:var(--surface); border:1px solid var(--border);
    border-radius:var(--radius); padding:1.2rem 1.4rem; margin-bottom:1.5rem;
  }
  .po-panel h2 {
    font-size:.78rem; text-transform:uppercase; letter-spacing:.06em;
    color:var(--muted); margin-bottom:.9rem;
  }
  .po-panel-row { display:flex; gap:1rem; flex-wrap:wrap; align-items:flex-end; }
  /* A3's charge repeater (28 Aug 2026). Three cells against `.line-row`'s six,
     so it gets its own grid rather than borrowing one that does not fit. Screen
     only — the printed charge lines are ordinary `row-sum` rows and carry no
     rule of their own, which is why nothing here is inside the print block. */
  .chg-head, .chg-row {
    display:grid; grid-template-columns:1fr 150px 120px; gap:.6rem;
    align-items:center;
  }
  .chg-head {
    font-size:.72rem; text-transform:uppercase; letter-spacing:.05em;
    color:var(--muted); padding:0 0 .35rem;
  }
  .chg-row { padding:.22rem 0; }
  .chg-row input[type="text"], .chg-row input[type="number"] { margin:0; }
  .chg-tax {
    display:flex; gap:.4rem; align-items:center;
    font-size:.82rem; color:var(--muted); margin:0;
  }
  .chg-tax input { margin:0; }
  @media (max-width:640px) {
    .chg-head { display:none; }
    .chg-row { grid-template-columns:1fr; }
  }
  /* The extra free-text line repeater (29 Aug 2026). Eight cells against
     `.line-row`'s six and a different set of them — a typed description, an
     HSN (14 Sep 2026) and a typed unit where the item editor has a catalogue
     <select> — so it gets its own grid rather than stretching one that does
     not fit. Screen only. */
  .xl-head, .xl-row {
    display:grid; grid-template-columns:1fr 100px 80px 80px 110px 70px 110px 34px;
    gap:.55rem; align-items:center;
  }
  .xl-head {
    font-size:.72rem; font-weight:700; color:var(--muted);
    text-transform:uppercase; letter-spacing:.05em; margin-bottom:.4rem;
  }
  .xl-row { margin-bottom:.55rem; }
  .xl-row input { margin:0; }
  @media (max-width:640px){
    .xl-head { display:none; }
    .xl-row { grid-template-columns:1fr 70px 90px; }
    .xl-row input[name="extra_unit"], .xl-row input[name="extra_discount"],
    .xl-row input[name="extra_hsn"], .xl-row .ln-amt { display:none; }
  }

  /* ⚠ THE ASSUMED-RATE MARKER IS SCREEN ONLY, AND THE PRINT RULE BELOW IS THE
     WHOLE POINT OF IT. It says "the figure beside me was seeded from
     po_parts.py and nobody has replaced it yet" — which is a note to ourselves
     about our own guess. The vendor receives the ORDER, not our record of
     having invented the price, so it is `display:none` at print exactly as
     `.po-panel` is. Same amber and same shape as the blank-identity
     `.todo-chip` it is modelled on, because the app already has one visual
     language for "this still needs real data". */
  .xl-assumed {
    display:inline-block; margin-left:.4em;
    background:#FFF4D6; color:#8A5A00; border:1px dashed #E0A93B;
    border-radius:5px; padding:0 .38em;
    font-size:.82em; font-weight:600; font-style:normal;
    letter-spacing:0; white-space:nowrap;
  }
  @media print { .xl-assumed { display:none !important; } }

  .po-hist { margin-top:1.1rem; border-top:1px solid var(--border); padding-top:.8rem; }
  .po-hist-row {
    display:flex; gap:.7rem; align-items:baseline; flex-wrap:wrap;
    font-size:.82rem; padding:.28rem 0;
  }
  .po-hist-row .ph-at { color:var(--muted); font-variant-numeric:tabular-nums; }
  .po-hist-row .ph-note { color:var(--text); }
  .po-hist-empty { font-size:.83rem; color:var(--muted); }

  /* A1's reprice trail (28 Aug 2026). Inside .po-panel deliberately, so the
     rule below hides it from the printed sheet along with everything else on
     the panel: what the vendor holds is the order, not our record of having
     changed it. */
  .po-reprice { margin-top:1.1rem; border-top:1px solid var(--border); padding-top:.8rem; }
  .po-reprice-t {
    font-size:.72rem; text-transform:uppercase; letter-spacing:.06em;
    color:var(--muted); margin-bottom:.5rem;
  }
  .rp-entry { padding:.35rem 0; }
  .rp-when { font-size:.78rem; color:var(--muted); font-variant-numeric:tabular-nums; }
  .rp-line {
    display:flex; gap:.7rem; align-items:baseline; flex-wrap:wrap;
    font-size:.82rem; padding:.15rem 0 .15rem .9rem;
  }
  .rp-line .rp-item { color:var(--text); }
  .rp-line .rp-move { font-variant-numeric:tabular-nums; font-weight:600; }
  .rp-line .rp-disc { color:var(--muted); font-variant-numeric:tabular-nums; }
  @media print { .po-panel { display:none; } }

  /* ── Print: the PO document ───────────────────────────────────────── */
  /* Scoped inside .quotation-doc so it inherits that sheet's type scale
     (--fs-*) and rule weights (--rule-*). No new font, size or border weight —
     the same restraint PROFORMA_STYLES and INVOICE_STYLES hold to. */

  /* States the direction of the transaction on the face of the document. A
     supplier receiving this must not be able to mistake it for our quotation. */
  .quotation-doc .doc-sub-po {
    text-align:center; font-size:var(--fs-sm); font-weight:700;
    padding:2px 6px; border-bottom:var(--rule-box);
  }
  .quotation-doc .doc-sub-po .dp-src { font-weight:400; color:var(--doc-soft); }

  .quotation-doc .po-status-strip {
    display:flex; flex-wrap:wrap; gap:0 8mm;
    padding:2px 6px; border-bottom:var(--rule);
  }
  .quotation-doc .po-status-strip .ps-l { color:var(--doc-soft); }
  .quotation-doc .po-status-strip .ps-v { font-weight:700; }

  .quotation-doc .po-instr { border:var(--rule-box); margin-top:5mm; }
  .quotation-doc .po-instr-title {
    font-weight:700; font-size:var(--fs-md); padding:2px 6px;
    border-bottom:var(--rule);
  }
  .quotation-doc .po-instr-body { padding:4px 6px; }

  .quotation-doc .po-note { margin-top:4mm; }
  .quotation-doc .po-note .pn-lbl { font-weight:700; }

  /* .jobcost / .jc-* / .po-chip / .po-strip are defined in QUOTATION_STYLES.
     The quotation's deal panel renders the job-costing block and cannot import
     this module (purchase -> quotation, never back), so by the rule in
     ABOUT.md §2 the class belongs to the upstream sheet. Every page here loads
     QUOTATION_STYLES, so this module gets them for free. */
</style>
"""


# =============================================================================
# CSS — the two BOQ-side create forms ONLY
# =============================================================================
#
# ⚠ **This is deliberately a SEPARATE constant from `PURCHASE_STYLES`, and the
#   reason is measurable.** `PURCHASE_STYLES` is loaded by `/purchase/view`,
#   which `tests/test_print_golden.py` hashes byte-for-byte — so a rule added
#   there for a form moves the digest of a printed document that did not change.
#   The two pages below are the only ones that draw a picker or a rate column,
#   so their rules load only on them.
#
# `BP.PICKER_CSS` is spliced in at the top exactly as `po_draft.PO_STYLES`
# splices it, because `challan.CHALLAN_STYLES` established that a second
# consumer wraps the same raw CSS afresh rather than importing the first
# consumer's sheet. `.pk-rate` is added *here* rather than to `PICKER_CSS` for
# the same golden reason — `/po/create` renders no rate column and must not
# carry a rule for one.
FROM_BOQ_STYLES = "\n<style>\n" + BP.PICKER_CSS + """
  .pk-rate { width:112px; }
  .pk-rate input {
    width:100%; padding:.28rem .4rem; border:1px solid var(--border);
    border-radius:6px; font:inherit; text-align:right;
  }

  /* The amber band. Same shape and same severity as ra.py's over-claim and
     party-drift bands, and the same rule behind it (DOMAIN.md §6): surface it,
     name it, never silently correct it. Amber, not red — nothing is broken,
     but nothing here may go out unread. */
  .up-warn {
    background:#FFF8E6; border:1px solid #E8C86A; border-left:3px solid #C79200;
    border-radius:var(--radius); padding:.85rem 1.1rem; margin-bottom:1.2rem;
    font-size:.86rem; line-height:1.6;
  }
  .up-warn b { color:#7A5A00; }
  .up-warn .uw-chips { margin-top:.45rem; display:flex; gap:.4rem; flex-wrap:wrap; }

  /* The from-draft line table. product.py's repeating-row pattern, which this
     module's own line editor already uses — there is nothing to PICK when
     converting a draft, because the draft IS the selection. */
  .dl-head, .dl-row {
    display:grid; grid-template-columns:74px 1fr 70px 96px 112px;
    gap:.55rem; align-items:center;
  }
  .dl-head {
    font-size:.7rem; font-weight:700; color:var(--muted);
    text-transform:uppercase; letter-spacing:.06em; margin-bottom:.4rem;
  }
  .dl-row { padding:.35rem 0; border-bottom:1px solid var(--border); }
  .dl-row input {
    width:100%; padding:.28rem .4rem; border:1px solid var(--border);
    border-radius:6px; font:inherit; text-align:right;
  }
  .dl-no { font-weight:600; font-size:.84rem; }
  .dl-desc { font-size:.84rem; }
  .dl-unit { font-size:.84rem; color:var(--muted); }
  .dl-avail { font-size:.84rem; color:var(--muted); text-align:right;
              font-variant-numeric:tabular-nums; }
  .dl-spec { grid-column:1 / -1; font-size:.82rem; color:var(--muted);
             font-weight:600; padding:.4rem 0 .1rem; }
  @media (max-width:640px){
    .dl-head, .dl-row { grid-template-columns:60px 1fr 90px 100px; }
    .dl-head span:nth-child(4), .dl-row .dl-avail { display:none; }
  }
</style>
"""


# =============================================================================
# CSS — the Make column on the FORMS (26 October 2026)
# =============================================================================
#
# CLIENT_CHANGES.md §0, the fifty-third block, change 2. Every form that writes
# a purchase-order line gains a **Make** box immediately after the part — where
# the printed order puts the column — so each repeating grid gains one track.
#
# ⚠ **A separate constant, loaded AFTER the sheets it overrides, on the form
#   pages only** — `FROM_BOQ_STYLES`' reasoning exactly: `PURCHASE_STYLES` is
#   loaded by `/purchase/view` and the pinned `/purchase/` register, so a track
#   added there would move a printed document's `head` for a box no printed
#   document draws. The printed column's own width is `docsheet.MAKE_CSS`,
#   inside the items block.
#
# On a phone the Make box is hidden with the HSN, unit and discount boxes the
# narrow layout already drops — the same rule, one box more.
MAKE_FORM_STYLES = """
<style>
  .line-row, .line-head {
    grid-template-columns:1fr 120px 90px 130px 80px 120px 34px;
  }
  .xl-head, .xl-row {
    grid-template-columns:1fr 110px 100px 80px 80px 110px 70px 110px 34px;
  }
  /* ⚠ 7 tracks from 29 Oct 2026 (§0 fifty-ninth block, B2): the item's
     picture, chosen from its library. A hidden box draws no cell, so a row
     that offers nothing still fills six — which is why the track is sized to
     collapse (`minmax(0,auto)`) rather than reserved. */
  .dl-head, .dl-row { grid-template-columns:74px 1fr 110px minmax(0,auto) 70px 96px 112px; }
  .dl-row select[name="dl_image"] { max-width:140px; }
  .dl-row input[name="dl_make"] { text-align:left; }
  @media (max-width:640px){
    .line-row, .line-head { grid-template-columns:1fr 70px 110px; }
    .line-head span:nth-child(4) { display:block; }
    .line-head span:nth-child(2), .line-head span:nth-child(5),
    .line-head span:nth-child(6), .line-head span:nth-child(7),
    .line-row input[name="line_make"],
    .xl-row input[name="extra_make"],
    .dl-head span:nth-child(3), .dl-row input[name="dl_make"] { display:none; }
    .xl-row { grid-template-columns:1fr 70px 90px; }
    .dl-head, .dl-row { grid-template-columns:60px 1fr 90px 100px; }
  }
</style>
"""


# The reprice form's item grid with an HSN track (28 Oct 2026). Scoped to
# `.rp-hsn`, which only `/purchase/edit` draws, so the create form's grid and
# every printed page stay byte-identical.
REPRICE_HSN_STYLES = """
<style>
  .rp-hsn .line-row, .rp-hsn .line-head {
    grid-template-columns:1fr 110px 90px 80px 120px 70px 110px 34px;
  }
  @media (max-width:640px){
    .rp-hsn .line-row, .rp-hsn .line-head { grid-template-columns:1fr 70px 110px; }
    .rp-hsn .line-head span:nth-child(3), .rp-hsn .line-head span:nth-child(8),
    .rp-hsn .line-row input[name="line_hsn"] { display:none; }
    .rp-hsn .line-head span:nth-child(5) { display:block; }
  }
</style>
"""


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
# That is not theoretical. `pipeline.esc()` escapes `< > & " '` and deliberately
# not braces, so a PO whose `notes` reads `{{ config }}` prints the Flask config
# — including SECRET_KEY — onto a document that goes out to a supplier, and one
# reading `{% for x in y %}` raises a TemplateSyntaxError that 500s the page.
# Both are stored, and `update_purchase()` changes status only (ABOUT.md §5), so
# neither can be edited off the record.
#
# Returning the string directly is what Flask does with any `str` a view
# returns. It removes the second parse, and with it the injection. HTML
# escaping still does its own job — this changes nothing about XSS.
#
# ⚠ Still open in `quotation.py` and `product.py`, and this one-liner does not
#   reach either: quotation.py builds its pages with `.format()` and has
#   attribute, <script> and option-text sinks besides; product.py does not
#   escape at all. Each wants its own pass — ABOUT.md §7.9d.
# =============================================================================

def _page(html: str) -> str:
    """A finished page. See the note above — deliberately not Jinja-rendered."""
    return html


# =============================================================================
# ROUTES
# =============================================================================

@purchase_bp.route("/")
def list_purchases():
    """Register of purchase orders raised, newest number first."""
    purchases = STORE["purchases"]

    status_f = (request.args.get("status") or "").strip()
    rows = sorted(purchases.items(), key=lambda kv: DN.ref_sort_key(kv[1].get("ref")), reverse=True)
    if status_f:
        rows = [(k, v) for k, v in rows
                if (v.get("status") or DEFAULT_STATUS) == status_f]

    dash_url   = url_for("dashboard.index")
    create_url = url_for("purchase.create_purchase")

    committed = sum(float(p.get("grand_total") or 0.0)
                    for p in purchases.values() if is_open(p))
    landed    = sum(float(p.get("grand_total") or 0.0)
                    for p in purchases.values() if p.get("status") == "Received")
    chasing   = sum(1 for p in purchases.values()
                    if (p.get("status") or DEFAULT_STATUS) in CHASE_STATUSES)

    tiles_html = ""
    if purchases:
        tiles_html = f"""
        <div class="pipe-tiles">
          <div class="pipe-tile t-open">
            <div class="pt-lbl">Committed Spend</div>
            <div class="pt-val">&#8377;&nbsp;{committed:,.0f}</div>
            <div class="pt-sub">on {sum(1 for p in purchases.values() if is_open(p))} open order(s)</div>
          </div>
          <div class="pipe-tile">
            <div class="pt-lbl">Material Received</div>
            <div class="pt-val">&#8377;&nbsp;{landed:,.0f}</div>
            <div class="pt-sub">orders marked complete</div>
          </div>
          <div class="pipe-tile">
            <div class="pt-lbl">Awaiting Acknowledgement</div>
            <div class="pt-val">{chasing}</div>
            <div class="pt-sub">issued, vendor has not confirmed</div>
          </div>
        </div>"""

    # Filter tabs reuse .filter-bar / .filter-tab from P.PIPELINE_STYLES — the
    # same widget the quotation register uses, so the two registers behave
    # identically even though they belong to opposite pipelines.
    tabs = (f'<a href="{url_for("purchase.list_purchases")}" '
            f'class="filter-tab{"" if status_f else " active"}">All '
            f'({len(purchases)})</a>')
    for s in PO_STATUSES:
        n = sum(1 for p in purchases.values()
                if (p.get("status") or DEFAULT_STATUS) == s)
        if not n:
            continue
        on = " active" if status_f == s else ""
        tabs += (f'<a href="{url_for("purchase.list_purchases", status=s)}" '
                 f'class="filter-tab{on}">{P.esc(s)} ({n})</a>')
    tabs_html = (f'<div class="filter-bar"><div class="filter-tabs">{tabs}</div></div>'
                 if purchases else "")

    if rows:
        rows_html = ""
        for pid, po in rows:
            view_url = url_for("purchase.view_purchase", id=pid)
            job = ""
            if po.get("quotation_id") in STORE["quotations"]:
                job = (f'<a class="btn-view" href="'
                       f'{url_for("quotation.view_quotation", id=po["quotation_id"])}">'
                       f'{P.esc(po.get("quotation_ref"))}</a>')
            elif po.get("quotation_ref"):
                job = P.esc(po.get("quotation_ref"))
            else:
                job = '<span class="td-muted">stock</span>'
            rows_html += f"""
            <tr>
              <td class="td-ref">{P.esc(po.get('ref'))}</td>
              <td class="td-muted">{P.esc(po.get('date'))}</td>
              <td class="td-cust">{P.esc(_vendor_of(po))}</td>
              <td class="col-h">{job}</td>
              <td class="col-h">{P.esc(po.get('delivery_date'))}</td>
              <td>{_status_badge(po.get('status'))}</td>
              <td class="td-total">&#8377;&nbsp;{float(po.get('grand_total') or 0):,.0f}</td>
              <!-- B6 - the approval state and ladder actions. SCREEN ONLY, and
                   deliberately on the LIST rather than on /purchase/view/<id>:
                   that route renders the A4 sheet itself and is pinned
                   byte-for-byte by tests/test_print_golden.py. -->
              <td class="shrink">{approval.cell("purchase", po)}</td>
              <td class="acts"><a href="{view_url}" class="btn-view">&#128269; View</a></td>
            </tr>"""
        table_html = f"""
        <div class="table-wrap tbl-fit"><table>
          <thead><tr>
            <th>PO No.</th><th class="nowrap">Date</th><th>Vendor</th>
            <th class="col-h">For Job</th><th class="col-h nowrap">Wanted By</th>
            <th class="shrink">Status</th><th class="num">Order Value</th><th class="shrink">Approval</th><th class="acts"></th>
          </tr></thead>
          <tbody>{rows_html}</tbody>
        </table></div>"""
    elif purchases:
        table_html = ('<div class="empty-state"><strong>No purchase orders '
                      f'with status &ldquo;{P.esc(status_f)}&rdquo;</strong></div>')
    else:
        table_html = f"""
        <div class="empty-state">
          <div style="font-size:2rem;">&#128230;</div><br>
          <strong>No purchase orders yet</strong>
          <p style="margin-top:.4rem;font-size:.88rem;">
            This is the <b>buy side</b> &mdash; what we order from our vendors,
            separate from the quotation &rarr; proforma &rarr; tax invoice chain.
            Link a PO to a quotation and the deal shows what the job is costing.</p>
          <a href="{create_url}" class="btn" style="display:inline-block;margin-top:1.1rem;">
            Raise the first purchase order</a>
        </div>"""

    template = f"""<!DOCTYPE html><html lang="en">
    <head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
    <title>{B.page_title("Purchase Orders")}</title>{B.HEAD_ICON}
    {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{PURCHASE_STYLES}{TABLE_FIT_STYLES}</head>
    <body>{_nav()}
    <main>
      {_alert(request.args.get("msg"), request.args.get("type", "success"))}
      <div class="page-top">
        <h1>Purchase <span>Orders</span>
          <span style="font-size:.73rem;font-weight:500;color:var(--muted);margin-left:.5rem;">
            {len(purchases)} raised &middot; buy side
          </span>
        </h1>
        <div style="display:flex;gap:.7rem;">
          <a href="{dash_url}" class="btn btn-ghost">&#8592; Dashboard</a>
          <a href="{create_url}" class="btn">+ New purchase order</a>
        </div>
      </div>
      {tiles_html}
      {tabs_html}
      {table_html}
      <footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE} · purchase order register</p></footer>
    </main></body></html>"""
    return _page(template)


def _create_picture_offers(spec_entries: list, boq_entries: list,
                           hidden: bool) -> dict:
    """
    `{item value: [[image id, name], …]}` — what the named picture library
    offers each item on `/purchase/create`'s dropdown (23 November 2026,
    CLIENT_CHANGES.md §0 **eighty-eighth** block).

    Keyed by the dropdown's VALUE so the page's script can follow the item
    the operator picks; each value is resolved to the line it will become
    (`buypick.resolve()`, or the catalogue product) and asked
    `lineimage.library_for()` — the same identity `apply_choice()` checks on
    the POST, so what is offered is exactly what is accepted. `{}` while the
    library is empty, so a deployment with no pictures computes nothing.
    """
    if not (STORE.get(LI.COLLECTION) or {}):
        return {}
    out = {}
    probes = []
    for e in list(spec_entries or []) + list(boq_entries or []):
        ident, err = BYP.resolve(e["value"])
        if not err and ident:
            probes.append((e["value"], {"part_no": ident.get("part_no") or "",
                                        "name": ident.get("name") or ""}))
    if not hidden:
        for pid, p in (STORE.get("products") or {}).items():
            probes.append((pid, {"part_no": p.get("part_no") or "",
                                 "name": p.get("name") or ""}))
    for value, line in probes:
        offers = LI.library_for(line)
        if offers:
            out[str(value)] = [[iid, name] for iid, name in offers]
    return out


def _create_picture_script(offers: dict) -> str:
    """
    The create form's picture select follows the picked item — `""` when the
    library offers nothing, so the page is byte-for-byte what it was.

    ⚠ It DECIDES nothing: the POST re-checks every id with
    `lineimage.apply_choice()` against the line's own identity. It opens at
    the item's newest library picture — *"the same item reuses the same
    picture"* — and the operator may choose another or none.
    """
    if not offers:
        return ""
    return f"""<script>
        var PICS = {P.json_for_script(offers)};
        /* Wrap fillRate(): every row's item select already calls it. */
        var _fillRateNoPic = fillRate;
        fillRate = function (sel) {{
          _fillRateNoPic(sel);
          var box = sel.closest('.line-row').querySelector('select[name="line_image"]');
          if (!box) return;
          var list = PICS[sel.value] || [];
          while (box.firstChild) {{ box.removeChild(box.firstChild); }}
          var none = document.createElement('option');
          none.value = ''; none.textContent = '\u2014 no picture \u2014';
          box.appendChild(none);
          for (var i = 0; i < list.length; i++) {{
            var o = document.createElement('option');
            o.value = list[i][0];
            /* textContent, never innerHTML — a picture name is free text. */
            o.textContent = list[i][1] || ('picture ' + list[i][0].slice(0, 8));
            box.appendChild(o);
          }}
          box.value = list.length ? list[0][0] : '';
          box.hidden = !list.length;
        }};
      </script>"""


@purchase_bp.route("/create", methods=["GET", "POST"])
def create_purchase(imported: dict = None):
    """
    Raise a purchase order on a vendor.

    Unlike the sell-side documents this is **entered from scratch, not derived**
    — there is no upstream record to freeze a copy of, because the decision to
    buy is ours. The optional `quotation_id` says which job it is for, and is
    genuinely optional: stock and consumables are bought with no deal behind
    them.

    `imported` (18 October 2026) is the one seam Import from Excel renders this
    form through, on a GET: the sheet's rows as the extra-parts repeater's
    POSTED shape (a MultiDict of `extra_desc` / `extra_qty` / …, every value
    the text the sheet held), so they reach the box exactly as
    `_extra_section_html()` hands back a refused POST. Flask never passes it,
    and the POST never reads it: `_parse_extra_lines()` — the server prefill,
    the placeholder mark, the no-`line_id` rule — reads the rows as it reads
    typed ones.
    """
    from product import ensure_demo_products
    ensure_demo_products()
    BYP.ensure_seeded()

    f     = request.form
    error = ""
    may_number = _may_set_number()
    seq_used = default_seq = 0
    # A Resume of an unsaved draft (31 Oct 2026, formdraft.py) is a POST that
    # only REDRAWS the form from what was typed — it never validates or saves.
    resuming = request.method == "POST" and FD.is_resume(f)

    if request.method == "POST" and not resuming:
        po_date   = (f.get("date") or "").strip()
        qid       = (f.get("quotation_id") or "").strip()
        status    = (f.get("status") or DEFAULT_STATUS).strip()

        # One vendor block, shared with the two BOQ-side create paths. The two
        # refusals and their order are exactly what they always were.
        vendor_fields, vendor_err = _vendor_from(f)

        tax_type  = (f.get("tax_type") or "exempt").strip()
        cgst = P.parse_money(f.get("cgst_rate"))
        igst = P.parse_money(f.get("igst_rate"))

        items, line_err = _parse_lines(f)
        charges, charge_err = _parse_charges(f)
        extra_lines, extra_err = _parse_extra_lines(f)

        if not po_date:
            error = "Purchase order date is required."
        elif vendor_err:
            error = vendor_err
        elif status not in PO_STATUSES:
            error = "Invalid status."
        elif qid and qid not in STORE["quotations"]:
            error = "That quotation no longer exists. Leave the job blank to raise a stock order."
        elif line_err:
            error = line_err
        elif extra_err:
            error = extra_err
        elif charge_err:
            error = charge_err
        elif not items and not extra_lines:
            # The one refusal `_parse_lines()` used to make on its own, now
            # stated over both kinds of line — and only here, so an order of
            # extra parts alone is a valid order whatever the catalogue switch
            # says (gap 38). A charge is not a line: an order carrying nothing
            # but a transport charge is buying nothing.
            error = NO_LINES_ERROR

        if not error:
            # Through `_totals_of()` rather than repeating its three lines here.
            # They were a verbatim copy of it before 28 August 2026, and A3 has
            # to enter the arithmetic in **one** place or the create form and
            # the reprice form compute a different tax base from the same order.
            # The extra free-text lines enter through the same single door, and
            # this route deliberately keeps no private copy of that sum either.
            # SGST always mirrors CGST, exactly as the quotation form forces it.
            round_on = RO.form_choice(f, legacy=True)
            (subtotal, taxable_value, tax_info,
             grand, total_qty) = _totals_of(items, tax_type, cgst, igst,
                                            charges, extra_lines, round_on)

            # ⚠ **In the SAVE path, never on a GET** — §0's fifty-fourth
            #   block, item A point 9.
            default_seq = SER.next_seq("PO", P.fy_of(po_date))
            # The free-format box (17 Nov 2026): when typed it IS the number.
            free, num_err = TN.validate(f.get(TN.DOC_FIELD), coll="purchases",
                                        kind="po", required=False, may=_free_may())
            if not free and not num_err:
                seq_used, num_err = DN.validate(DN.PO, P.fy_of(po_date),
                                                f.get("doc_no_seq"), default_seq,
                                                may_number)
            error = error or num_err

        if not error:
            q   = STORE["quotations"].get(qid) or {}
            pid = str(uuid.uuid4())
            po = {
                "id":   pid,
                "ref":  free or _ref_for(po_date, seq_used),
                "fy":   P.fy_of(po_date),
                "date": po_date,

                # ── Who we are buying FROM. Not a customer. ───────────────
                **vendor_fields,

                # ── Optional soft links upstream. NEVER hard parents. ─────
                # Every one of these may be "" and that is the normal case for
                # an order entered from scratch — stock and consumables get
                # bought with no deal, no schedule and no project behind them.
                # Any code walking purchases must assume nothing.
                "quotation_id":  qid,
                "quotation_ref": q.get("ref", ""),
                "project_id":    (f.get("project_id") or "").strip(),
                "project_name":  _project_name_of((f.get("project_id") or "").strip()),
                "boq_id":        "",
                "boq_ref":       "",
                "boq_rev_no":    0,
                "draft_id":      "",
                "draft_ref":     "",

                # ── What we are buying ────────────────────────────────────
                "line_items": items,
                # Free-text parts that are on no schedule (29 Aug 2026). LINES,
                # not charges: they are inside `subtotal` beside `line_items`,
                # and not one of them carries a `line_id`.
                "extra_lines": extra_lines,
                "subtotal":   subtotal,
                # A3. `subtotal` is the lines — both kinds; `taxable_value` is
                # those plus the taxable charges, and is what the tax was
                # computed on.
                "charges":       charges,
                "taxable_value": taxable_value,
                "tax_type":   tax_type,
                "tax_info":   tax_info,
                "grand_total": grand,
                # The rupee round-off (31 Oct 2026); its own printed row.
                "round_off":   _round_off_of(taxable_value, tax_info, charges, grand),
                RO.FIELD:      round_on,
                "total_qty":  total_qty,

                # ── Where and when we want it ─────────────────────────────
                "delivery_date":    (f.get("delivery_date") or "").strip(),
                "delivery_to":      (f.get("delivery_to") or "").strip(),
                # The picked address, kept only while the text is still its
                # formatted text (18 Nov 2026). Informational; never printed.
                DELIVER_TO_ID:      _deliver_to_id_from(f),
                "payment_terms":    (f.get("payment_terms") or "").strip(),
                "delivery_terms":   (f.get("delivery_terms") or "").strip(),
                "dispatch_through": (f.get("dispatch_through") or "").strip(),
                "incoterms":        (f.get("incoterms") or "").strip(),

                "status":         status,
                "status_history": [],
                "notes":          (f.get("notes") or "").strip(),
                "company_branch": (f.get("company_branch") or "").strip(),
                "auth_signatory": (f.get("auth_signatory") or "").strip(),
            }
            _log(po, f"Purchase order {po['ref']} raised on "
                     f"{po['vendor_name'] or 'vendor'} for &#8377;{grand:,.0f}.",
                 status_to=status)
            STORE["purchases"][pid] = po
            # B6 — the creator, captured at the write site. See approval.py.
            approval.stamp_creator(po)

            # Buying material for a job is a real event in that deal's life, so
            # it goes on the quotation's audit trail — the one place the two
            # pipelines touch. It does not change the sales stage.
            if q:
                P.log_event(q, f"Purchase order {po['ref']} raised on "
                               f"{P.esc(po['vendor_name'])} for &#8377;{grand:,.0f}.")

            if not free:
                DN.note_used(DN.PO, po["fy"], seq_used)
            DN.record_override(po, _ref_for(po_date, default_seq), po["ref"],
                               _actor_id())

            return redirect(url_for("purchase.view_purchase", id=pid,
                                    msg=f"Purchase order {po['ref']} created.",
                                    type="success"))

    # A3's repeater. On a rejected POST it comes back carrying what was typed;
    # on a fresh GET it comes back carrying `DEFAULT_PO_CHARGE_LABELS` and no
    # amounts, which is a prefill nobody has to use.
    if request.method == "POST":
        charge_section = _charge_section_html(
            [], f.getlist("charge_label"), f.getlist("charge_amount"), f)
        extra_section = _extra_section_html([], posted=f)
    elif imported:
        charge_section = _charge_section_html([])
        extra_section = _extra_section_html([], posted=imported.get("extra"))
    else:
        charge_section = _charge_section_html([])
        extra_section = _extra_section_html([])
    banner_html = (imported or {}).get("banner_html") or ""

    # ── Field values: the user's own input on a failed POST, else default ──
    # The AI draft (9 Dec 2026, §0 ninety-sixth block) may name the header
    # on a GET, through the same seam; a named value wins over the default.
    head = (imported or {}).get("data") or {}

    def _v(name: str, fallback: str = "") -> str:
        if request.method == "POST":
            return (f.get(name) or "").strip()
        if head.get(name) not in (None, ""):
            return str(head[name]).strip()
        return str(fallback or "").strip()

    v_date   = _v("date", _today())
    v_vendor = _v("vendor_id")
    # ?quotation_id=… lets the quotation's "Raise PO" button pre-select the job.
    # Only honoured on GET; on POST the form field is authoritative.
    v_qid    = _v("quotation_id", request.args.get("quotation_id", ""))
    q        = STORE["quotations"].get(v_qid) or {}
    v_pid    = _v("project_id", q.get("project_id", ""))
    v_vref   = _v("vendor_ref")
    v_del_d  = _v("delivery_date")
    v_del_to = _v("delivery_to", B.COMPANY_ADDR)
    v_notes  = _v("notes")
    v_tax    = _v("tax_type", "cgst_sgst")
    v_cgst   = _v("cgst_rate", "9")
    v_igst   = _v("igst_rate", "18")

    # Rebuild the line rows the user had, then pad to DEFAULT_LINE_ROWS.
    prior_ids   = f.getlist("line_product_id") if request.method == "POST" else []
    prior_qtys  = f.getlist("line_qty")        if request.method == "POST" else []
    prior_rates = f.getlist("line_rate")       if request.method == "POST" else []
    prior_discs = f.getlist("line_discount")   if request.method == "POST" else []
    prior_makes = f.getlist("line_make")       if request.method == "POST" else []
    prior_imgs  = f.getlist("line_image")      if request.method == "POST" else []
    # `zip` on four lists would silently drop every row if the discount list
    # came in short, so it is indexed separately and a missing one reads blank.
    # The make (26 Oct 2026) the same way, and the picture (23 Nov 2026).
    rows_data = [(i, q, r, prior_discs[n] if n < len(prior_discs) else "",
                  prior_makes[n] if n < len(prior_makes) else "",
                  prior_imgs[n] if n < len(prior_imgs) else None)
                 for n, (i, q, r) in enumerate(zip(prior_ids, prior_qtys, prior_rates))]
    while len(rows_data) < DEFAULT_LINE_ROWS:
        rows_data.append(("", "", "", "", "", None))

    # The two buypick sources, built ONCE for every row on the page (31 Oct
    # 2026). The library only while the catalogue is hidden; the BOQ items
    # either way.
    hidden = _catalogue_hidden()
    spec_entries = BYP.spec_entries() if hidden else []
    boq_entries = BYP.boq_entries()

    # ⚠ **The full option list is written ONCE**, in `<template id="item-opts">`,
    #   and copied into each empty row's dropdown by `fillOptions()` on load and
    #   on + Add item. Written into every row, the client's live BOQs put the
    #   page past half a megabyte. A row that comes back from a refused POST
    #   with an item chosen is written in full server-side, so its choice is
    #   never lost to a script.
    all_options = _product_options("", spec=spec_entries, boq=boq_entries)
    placeholder_only = '<option value="">&#8212; select item &#8212;</option>'
    # Pictures from the named library (23 Nov 2026, §0 eighty-eighth block):
    # `{item value: [[image id, name], …]}`, newest first. EMPTY — and then no
    # control, no script, byte-for-byte the old form — while no item on offer
    # has a picture in the library.
    pic_offers = _create_picture_offers(spec_entries, boq_entries, hidden)

    def _pic_select(sel: str, posted) -> str:
        offers = pic_offers.get(sel) or []
        want = (offers[0][0] if offers else "") if posted is None else str(posted or "")
        opts = ['<option value="">&#8212; no picture &#8212;</option>'] + [
            f'<option value="{iid}"{" selected" if iid == want else ""}>'
            f'{P.esc(name or "picture " + iid[:8])}</option>' for iid, name in offers]
        return (f'<select name="line_image" aria-label="Picture" '
                f'title="Picture from the library" style="font-size:.8rem;"'
                f'{"" if offers else " hidden"}>{"".join(opts)}</select>')

    def _pick_cell(sel: str = "", posted_img=None) -> str:
        # Type-to-search (1 Dec 2026, §0 ninety-fourth block): the select is
        # enhanced IN THE BROWSER by `itemfind.py` — it stays here, named and
        # posted, and the box the script draws has no `name`. Styled on the
        # element: PURCHASE_STYLES is also the printed order's stylesheet and
        # a rule added there would move the pinned PO print golden.
        opts = (_product_options(sel, spec=spec_entries, boq=boq_entries)
                if sel else placeholder_only)
        return (f'<div style="display:flex;flex-direction:column;gap:.3rem;min-width:0;">'
                f'<select name="line_product_id" onchange="fillRate(this)"{IF.ATTR}>'
                f'{opts}</select>'
                + (_pic_select(sel, posted_img) if pic_offers else "")
                + f'</div>')

    lines_html = ""
    for sel, qty, rate, disc, make, img in rows_data:
        lines_html += f"""
        <div class="line-row">
          {_pick_cell(sel, img)}
          <input type="text" name="line_make" value="{P.esc(make)}" maxlength="{BP.MAKE_MAX}" placeholder="Make"/>
          <input type="number" name="line_qty" value="{P.esc(qty)}" min="0" step="any" placeholder="Qty"/>
          <input type="number" name="line_rate" value="{P.esc(rate)}" min="0" step="0.01" placeholder="Rate"/>
          <input type="number" name="line_discount" value="{P.esc(disc)}" min="0" max="100" step="any" placeholder="0"/>
          <span class="ln-amt">&#8212;</span>
          <button type="button" class="btn-remove-line"
                  onclick="this.closest('.line-row').remove(); recalc();">&#215;</button>
        </div>"""

    # Rates the vendor charges us are NOT the catalogue's base_price (that is a
    # sell price), so the picker only suggests it — the field stays editable and
    # is never overwritten once the user has typed something. While the
    # catalogue is hidden the map is empty, for the reason `_product_options()`
    # offers no row: nothing on this page may draw a catalogue item (gap 38).
    #
    # From 31 October 2026 the map also carries the library and BOQ picks'
    # COST rates (buypick.py says why each is a cost), keyed by the pick's
    # value, and a second map carries a BOQ line's make. Through
    # `json_for_script()`, never hand-built: a key is now text from a record.
    rate_map = ({} if hidden else
                {pid: round(float(p.get("base_price") or 0), 2)
                 for pid, p in STORE["products"].items()})
    pick_rates, pick_makes = BYP.prefill_maps(with_spec=hidden,
                                              spec=spec_entries, boq=boq_entries)
    rate_map.update(pick_rates)
    catalog_rates = P.json_for_script(rate_map)
    catalog_makes = P.json_for_script(pick_makes)

    # The item editor says so on its face while the catalogue is hidden — where
    # the items now come from, and that anything else is an extra part.
    items_note = ("" if not hidden else
                  '<p style="font-size:.82rem;color:var(--muted);margin:-.3rem 0 .6rem;">'
                  'The product catalogue is switched off. Pick items from the '
                  '<strong>Specification library</strong> or your <strong>BOQ items</strong> '
                  '&mdash; type in the search box above a row to find one. Anything '
                  'in neither goes in as <strong>extra parts</strong> below.</p>')

    q_opts = '<option value="">&#8212; none / stock purchase &#8212;</option>'
    for qid_, q_ in sorted(STORE["quotations"].items(),
                           key=lambda kv: DN.ref_sort_key(kv[1].get("ref")), reverse=True):
        sel = " selected" if qid_ == v_qid else ""
        q_opts += (f'<option value="{P.esc(qid_)}"{sel}>{P.esc(q_.get("ref"))} '
                   f'&middot; {P.esc(q_.get("account_name") or "unnamed")}</option>')

    p_opts = '<option value="">&#8212; none &#8212;</option>'
    for proj_id, proj in sorted(STORE["projects"].items(),
                                key=lambda kv: kv[1].get("name", "").lower()):
        sel = " selected" if proj_id == v_pid else ""
        p_opts += f'<option value="{P.esc(proj_id)}"{sel}>{P.esc(proj.get("name"))}</option>'

    status_opts = "".join(
        f'<option{" selected" if s == _v("status", DEFAULT_STATUS) else ""}>{s}</option>'
        for s in PO_STATUSES if s != "Cancelled"
    )

    _default_seq, po_number_html = _number_control(
        v_date, f.get("doc_no_seq") if request.method == "POST" else "",
        may_number)

    template = f"""<!DOCTYPE html><html lang="en">
    <head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
    <title>{B.page_title("New Purchase Order")}</title>{B.HEAD_ICON}
    {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{PURCHASE_STYLES}{MAKE_FORM_STYLES}{DN.NUMBER_STYLES}</head>
    <body>{_nav()}
    <main>
      <div class="page-top">
        <h1>New <span>Purchase Order</span></h1>
        <div style="display:flex;gap:.7rem;">
          <a href="{url_for("docimport.upload_purchase")}" class="btn btn-ghost">&#128229; Import parts from Excel</a>
          <a href="{url_for("purchase.list_purchases")}" class="btn btn-ghost">&#8592; All Purchase Orders</a>
        </div>
      </div>

      {_alert(error, "error")}{banner_html}

      <div class="buy-note">
        This is the <b>buy side</b> &mdash; an order <b>we place on a vendor</b>,
        not a document for a customer.
        <div class="bn-sub">The GST here is <b>input tax we pay</b>, the opposite
          side of the ledger from a tax invoice. Nothing on this page touches a
          proforma or a tax invoice.</div>
      </div>

      <form method="POST" action="{url_for("purchase.create_purchase")}">

        <div class="form-section">
          <div class="section-title">Order</div>
          <div class="fg3">
            <div class="form-group">
              <label for="doc_no_seq">Purchase Order No.</label>
              {po_number_html}
              {_free_box(request.form.get(TN.DOC_FIELD) or "")}
            </div>
            <div class="form-group">
              <label for="date">PO Date *</label>
              <input type="date" id="date" name="date" value="{P.esc(v_date)}" required/>
            </div>
            <div class="form-group">
              <label for="vendor_id">Vendor *</label>
              <select id="vendor_id" name="vendor_id" required>
                {picker_options("— choose vendor —", only_types=VENDOR_TYPES, selected=v_vendor)}
              </select>
              <small class="field-hint">From the address book, vendors only.
                Add one at <a href="{url_for("address.add_address")}">Address Book</a>
                if the supplier is not listed.</small>
            </div>
            <div class="form-group">
              <label for="status">Status</label>
              <select id="status" name="status">{status_opts}</select>
              <small class="field-hint">Start as Draft while you are still
                pricing it; Issued once it has gone to the vendor.</small>
            </div>
            <div class="form-group">
              <label for="quotation_id">For Job <span style="font-weight:500;text-transform:none;">(optional)</span></label>
              <select id="quotation_id" name="quotation_id">{q_opts}</select>
              <small class="field-hint">Link it to the quotation this material is
                for and the deal shows quoted value against what it costs us.
                Leave blank for stock.</small>
            </div>
            <div class="form-group">
              <label for="project_id">Project <span style="font-weight:500;text-transform:none;">(optional)</span></label>
              <select id="project_id" name="project_id">{p_opts}</select>
            </div>
            <div class="form-group">
              <label for="vendor_ref">Vendor's Offer / Quote Ref</label>
              <input type="text" id="vendor_ref" name="vendor_ref" value="{P.esc(v_vref)}"
                     placeholder="their quotation no., if any"/>
            </div>
            <div class="form-group">
              <label for="delivery_date">Wanted By</label>
              <input type="date" id="delivery_date" name="delivery_date" value="{P.esc(v_del_d)}"/>
            </div>
          </div>
        </div>

        <div class="form-section">
          <div class="section-title">Items ordered</div>
          {items_note}
          <div class="line-head">
            <span>Item</span><span>Make</span><span>Qty</span><span>Rate (&#8377;)</span>
            <span>Disc %</span>
            <span style="text-align:right;">Amount</span><span></span>
          </div>
          <div id="lines">{lines_html}</div>
          <button type="button" class="btn btn-ghost" onclick="addLine()"
                  style="margin-top:.3rem;">+ Add item</button>
          <div class="po-total-strip">
            <span>Taxable Value <b id="po-sub">&#8377; 0</b></span>
            <span>Tax <b id="po-tax">&#8377; 0</b></span>
            <span>Order Value <b id="po-grand">&#8377; 0</b></span>
          </div>
        </div>

        {extra_section}

        {charge_section}

        <div class="form-section">
          <div class="section-title">Tax the vendor will charge us</div>
          <div class="fg3">
            <div class="form-group">
              <label for="tax_type">Tax Type</label>
              <select id="tax_type" name="tax_type" onchange="recalc()">
                <option value="cgst_sgst"{" selected" if v_tax == "cgst_sgst" else ""}>CGST + SGST (intra-state)</option>
                <option value="igst"{" selected" if v_tax == "igst" else ""}>IGST (inter-state)</option>
                <option value="exempt"{" selected" if v_tax == "exempt" else ""}>Exempt / Nil</option>
              </select>
            </div>
            <div class="form-group">
              <label for="cgst_rate">CGST % <span style="font-weight:500;text-transform:none;">(SGST matches)</span></label>
              <input type="number" id="cgst_rate" name="cgst_rate" value="{P.esc(v_cgst)}"
                     min="0" step="any" oninput="recalc()"/>
            </div>
            <div class="form-group">
              <label for="igst_rate">IGST %</label>
              <input type="number" id="igst_rate" name="igst_rate" value="{P.esc(v_igst)}"
                     min="0" step="any" oninput="recalc()"/>
            </div>
          </div>
          {RO.checkbox_html(RO.form_choice(f, legacy=True) if request.method == "POST" else True)}
        </div>

        <div class="form-section">
          <div class="section-title">Terms &amp; delivery</div>
          <div class="fg2">
            <div class="form-group">
              <label for="payment_terms">Payment Terms</label>
              {_sel_opts("payment_terms", _PAY_TERMS, _PAY_TERMS[0], _v("payment_terms"))}
            </div>
            <div class="form-group">
              <label for="delivery_terms">Terms of Delivery</label>
              {_sel_opts("delivery_terms", _DEL_TERMS, _DEL_TERMS[0], _v("delivery_terms"))}
            </div>
            <div class="form-group">
              <label for="dispatch_through">Dispatch Through</label>
              {_sel_opts("dispatch_through", _DISPATCH, _DISPATCH[0], _v("dispatch_through"))}
            </div>
            <div class="form-group">
              <label for="incoterms">Incoterms</label>
              {_sel_opts("incoterms", _INCOTERMS, _INCOTERMS[0], _v("incoterms"))}
            </div>
            <div class="form-group span2">
              <label for="delivery_to">Deliver To</label>
              {_deliver_to_picker(_v(DELIVER_TO_ID))}
              <textarea id="delivery_to" name="delivery_to" rows="3"
                placeholder="our stores, or the project site">{P.esc(v_del_to)}</textarea>
              <small class="field-hint">Where the vendor sends the material.
                Defaults to our registered address.</small>
            </div>
            <div class="form-group span2">
              <label for="notes">Note on the order <span style="font-weight:500;text-transform:none;">(optional)</span></label>
              <input type="text" id="notes" name="notes" value="{P.esc(v_notes)}"
                     placeholder="e.g. Urgent — required at site by month end"/>
            </div>
          </div>
        </div>

        <div class="form-actions">
          <button type="submit" class="btn">Raise Purchase Order</button>
          <a href="{url_for("purchase.list_purchases")}" class="btn btn-ghost">Cancel</a>
        </div>
      </form>

      <template id="line-tpl">
        <div class="line-row">
          {_pick_cell()}
          <input type="text" name="line_make" maxlength="{BP.MAKE_MAX}" placeholder="Make"/>
          <input type="number" name="line_qty" min="0" step="any" placeholder="Qty"/>
          <input type="number" name="line_rate" min="0" step="0.01" placeholder="Rate"/>
          <input type="number" name="line_discount" min="0" max="100" step="any" placeholder="0"/>
          <span class="ln-amt">&#8212;</span>
          <button type="button" class="btn-remove-line"
                  onclick="this.closest('.line-row').remove(); recalc();">&#215;</button>
        </div>
      </template>

      <template id="item-opts">{all_options}</template>

      {_po_form_script_html()}
      {IF.assets()}
      {FD.script('form[action$="/purchase/create"]', "purchase order", resumed=resuming)}

      <script>
        var RATES = {catalog_rates};
        var MAKES = {catalog_makes};

        /* Copy the one full option list into a row's dropdown that has only
           its placeholder. A row already carrying a choice is left alone. */
        function fillOptions(sel) {{
          var src = document.getElementById('item-opts');
          if (!src || !sel || sel.options.length > 1) return;
          sel.innerHTML = src.innerHTML;
        }}
        document.querySelectorAll('#lines select[name="line_product_id"]').forEach(fillOptions);

        function addLine() {{
          var tpl = document.getElementById('line-tpl');
          var frag = tpl.content.cloneNode(true);
          frag.querySelectorAll('select[name="line_product_id"]').forEach(fillOptions);
          document.getElementById('lines').appendChild(frag);
          bind();
        }}

        /* Suggest the catalogue price, never impose it: base_price is what we
           SELL at, and what a vendor charges us is a different number. Only an
           empty rate box is filled, so a typed figure is never overwritten.
           A library or BOQ pick suggests its COST rate the same way, and a BOQ
           line's make fills an empty Make box. */
        function fillRate(sel) {{
          var row = sel.closest('.line-row');
          var rate = row.querySelector('input[name="line_rate"]');
          if (rate && !rate.value && RATES[sel.value] !== undefined) {{
            rate.value = Number(RATES[sel.value]).toFixed(2);
          }}
          var make = row.querySelector('input[name="line_make"]');
          if (make && !make.value && MAKES[sel.value] !== undefined) {{
            make.value = MAKES[sel.value];
          }}
          recalc();
        }}

        function recalc() {{
          var sub = 0;
          document.querySelectorAll('#lines .line-row').forEach(function (row) {{
            var q = parseFloat(row.querySelector('input[name="line_qty"]').value) || 0;
            var r = parseFloat(row.querySelector('input[name="line_rate"]').value) || 0;
            var dEl = row.querySelector('input[name="line_discount"]');
            /* lineAmt() is _line_total()'s shape, shared with every other
               purchase-order form — see _po_form_script_html(). */
            var amt = lineAmt(q, r, dEl ? (parseFloat(dEl.value) || 0) : 0);
            sub += amt;
            showAmt(row.querySelector('.ln-amt'), amt);
          }});

          /* Extra free-text lines are LINES: they join `sub`, the same figure
             the item rows above join, and NOT the charge split below. */
          sub += xlAmounts();

          /* A3: the same split the server does in _totals_of(). A taxable
             charge joins the base BEFORE tax; an untaxed one is added after it.
             The strip is a preview and the server is the authority, but a
             preview that ignored the charges would disagree with the document
             it is previewing. */
          var chTax = 0, chEx = 0;
          document.querySelectorAll('.chg-row').forEach(function (row) {{
            var a = parseFloat(row.querySelector('input[name="charge_amount"]').value) || 0;
            if (a <= 0) return;
            var box = row.querySelector('input[type="checkbox"]');
            if (box && box.checked) {{ chTax += a; }} else {{ chEx += a; }}
          }});
          var base = Math.round((sub + chTax) * 100) / 100;

          var type = document.getElementById('tax_type').value;
          var tax = 0;
          if (type === 'cgst_sgst') {{
            tax = base * (parseFloat(document.getElementById('cgst_rate').value) || 0) / 100 * 2;
          }} else if (type === 'igst') {{
            tax = base * (parseFloat(document.getElementById('igst_rate').value) || 0) / 100;
          }}

          var f = function (v) {{ return '\\u20B9 ' + v.toLocaleString('en-IN',
            {{maximumFractionDigits: 0}}); }};
          document.getElementById('po-sub').textContent   = f(base);
          document.getElementById('po-tax').textContent   = f(tax);
          document.getElementById('po-grand').textContent = f(base + tax + chEx);
        }}

        /* Only the item rows need this: every extra-line input carries its own
           inline oninput (recalc, or xlFill on the description), so a row added
           by cloning the template is live the moment it lands. */
        function bind() {{
          /* The type-to-search box itemfind draws (.if-box) is not a money
             field, so it is never bound to recalc(). */
          document.querySelectorAll('#lines input:not(.if-box)').forEach(function (el) {{
            el.oninput = recalc;
          }});
        }}

        bind();
        recalc();
      </script>{_create_picture_script(pic_offers)}

      <footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE} · purchase order</p></footer>
    </main></body></html>"""
    return _page(template)


# =============================================================================
# RAISING A REAL PO FROM THE BOQ CHAIN
# =============================================================================
#
# Until this existed, work raised from a bill of quantities dead-ended at a
# **draft** PO (`SF/DPO/nnnn`) — a rate-less sheet sent to a supplier to be
# priced, with no way back. The priced copy came in on paper and was re-keyed
# into `/purchase/create` from scratch, with no link between the two documents
# and, more expensively, **no link from the money we actually spent to the
# project we spent it on** (ABOUT.md §7, the largest open gap in that list).
#
# Two routes close it, and both land in the ordinary register with the ordinary
# `SF/PO/26-27/nnnn` series:
#
#   /purchase/from-boq/<boq_id>       tick the lines, price them, order them
#   /purchase/from-draft/<draft_id>   the draft comes back priced; make it real
#
# Neither introduces a draft state, an approval step or a status of its own. The
# record they write is the same record `/purchase/create` writes, with three
# optional fields filled in — which is why a PO that has none of them is
# completely unaffected and renders byte-for-byte what it always did.

def _form_values(f, is_post: bool, **defaults) -> dict:
    """
    The order's own fields — the user's input on a rejected POST, else defaults.

    `create_purchase()`'s `_v()` contract, which is `address._validate()`'s:
    **a rejected form re-renders with what was typed** and nothing is written.
    """
    def v(name, fallback=""):
        if is_post:
            return (f.get(name) or "").strip()
        return str(fallback or "").strip()

    return {
        "date":             v("date", defaults.get("date") or _today()),
        "vendor_id":        v("vendor_id", defaults.get("vendor_id", "")),
        "status":           v("status", DEFAULT_STATUS),
        "vendor_ref":       v("vendor_ref", defaults.get("vendor_ref", "")),
        "delivery_date":    v("delivery_date"),
        "delivery_to":      v("delivery_to",
                              defaults.get("delivery_to") or B.COMPANY_ADDR),
        # The Deliver-to picker's selection: what was posted on a redraw, and
        # nothing on a GET — the carried-over text is not matched to the book.
        DELIVER_TO_ID:      v(DELIVER_TO_ID),
        "tax_type":         v("tax_type", "cgst_sgst"),
        "cgst_rate":        v("cgst_rate", "9"),
        "igst_rate":        v("igst_rate", "18"),
        "payment_terms":    v("payment_terms"),
        "delivery_terms":   v("delivery_terms"),
        "dispatch_through": v("dispatch_through"),
        "incoterms":        v("incoterms"),
        "notes":            v("notes", defaults.get("notes", "")),
        # The typed document number, carried back onto a rejected form like
        # every other field here (27 October 2026). Blank on a GET, which is
        # what makes `_number_control()` fall back to the prefill.
        "doc_no_seq":       v("doc_no_seq"),
        # "Round off to nearest rupee" (31 Oct 2026) — ticked by default.
        RO.FIELD:           (RO.form_choice(f, legacy=True) if is_post else True),
    }


def _upstream_form(*, title: str, action: str, back_html: str, intro_html: str,
                   banner_html: str, lines_section: str, extra_section: str,
                   charge_section: str, data: dict, error: str,
                   onsubmit: str = "true") -> str:
    """
    One form, two routes.

    The order's own fields — date, vendor, status, tax, terms — are identical
    whichever upstream document the lines came from, so they are written once.
    Only the **lines** differ: `/from-boq` renders `boqpick`'s grid, `/from-draft`
    renders the draft's own rows, because there is nothing left to pick once a
    draft has been raised.

    Every widget is the shared one: `_vendor_field()` for the supplier, and
    `_sel_opts` over `_PAY_TERMS` / `_DEL_TERMS` / `_DISPATCH` / `_INCOTERMS` for
    the terms — "By Road Transport" must mean the same thing whichever way the
    goods move, and whichever form asked. **The two repeaters are the shared
    ones too** (14 September 2026): `extra_section` is `_extra_section_html()`
    and `charge_section` is `_charge_section_html()`, drawn between the lines
    and the tax exactly where `/purchase/create` draws them, with
    `_po_form_script_html()` behind them. This form keeps no total strip, so
    its `recalc()` fills the row amounts and nothing else.
    """
    status_opts = "".join(
        f'<option{" selected" if s == data["status"] else ""}>{s}</option>'
        for s in PO_STATUSES if s != "Cancelled"
    )
    # The same control `/purchase/create` renders, from the same function, so
    # the three create paths cannot drift apart on the one field whose value
    # a vendor quotes back at us.
    _default_seq, po_number_html = _number_control(
        data["date"], data.get("doc_no_seq", ""), _may_set_number())
    return _page(f"""<!DOCTYPE html><html lang="en">
    <head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
    <title>{B.page_title(title)}</title>{B.HEAD_ICON}
    {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{PURCHASE_STYLES}{FROM_BOQ_STYLES}{MAKE_FORM_STYLES}{DN.NUMBER_STYLES}</head>
    <body>{_nav()}
    <main>
      <div class="page-top">
        <h1>{title}</h1>
        <div style="display:flex;gap:.7rem;flex-wrap:wrap;">{back_html}</div>
      </div>

      {_alert(error, "error")}
      {banner_html}

      <div class="buy-note">
        This is the <b>buy side</b> &mdash; a <b>real purchase order we place on a
        vendor</b>, in the ordinary register and the ordinary series.
        <div class="bn-sub">{intro_html}</div>
      </div>

      <form method="POST" action="{action}" onsubmit="return {onsubmit};">
        <input type="hidden" name="po_json" id="po_json" value=""/>

        <div class="form-section">
          <div class="section-title">Order</div>
          <div class="fg3">
            <div class="form-group">
              <label for="doc_no_seq">Purchase Order No.</label>
              {po_number_html}
              {_free_box(request.form.get(TN.DOC_FIELD) or "")}
            </div>
            <div class="form-group">
              <label for="date">PO Date *</label>
              <input type="date" id="date" name="date" value="{P.esc(data['date'])}" required/>
            </div>
            {_vendor_field(data["vendor_id"])}
            <div class="form-group">
              <label for="status">Status</label>
              <select id="status" name="status">{status_opts}</select>
              <small class="field-hint">The ordinary lifecycle &mdash; Draft while
                you are still pricing it, Issued once it has gone to the vendor.
                There is no extra approval step on this path.</small>
            </div>
            <div class="form-group">
              <label for="vendor_ref">Vendor's Offer / Quote Ref</label>
              <input type="text" id="vendor_ref" name="vendor_ref"
                     value="{P.esc(data['vendor_ref'])}"
                     placeholder="their quotation no., if any"/>
            </div>
            <div class="form-group">
              <label for="delivery_date">Wanted By</label>
              <input type="date" id="delivery_date" name="delivery_date"
                     value="{P.esc(data['delivery_date'])}"/>
            </div>
          </div>
        </div>

        {lines_section}

        {extra_section}

        {charge_section}

        <div class="form-section">
          <div class="section-title">Tax the vendor will charge us</div>
          <div class="fg3">
            <div class="form-group">
              <label for="tax_type">Tax Type</label>
              <select id="tax_type" name="tax_type">
                <option value="cgst_sgst"{" selected" if data["tax_type"] == "cgst_sgst" else ""}>CGST + SGST (intra-state)</option>
                <option value="igst"{" selected" if data["tax_type"] == "igst" else ""}>IGST (inter-state)</option>
                <option value="exempt"{" selected" if data["tax_type"] == "exempt" else ""}>Exempt / Nil</option>
              </select>
            </div>
            <div class="form-group">
              <label for="cgst_rate">CGST % <span style="font-weight:500;text-transform:none;">(SGST matches)</span></label>
              <input type="number" id="cgst_rate" name="cgst_rate"
                     value="{P.esc(data['cgst_rate'])}" min="0" step="any"/>
            </div>
            <div class="form-group">
              <label for="igst_rate">IGST %</label>
              <input type="number" id="igst_rate" name="igst_rate"
                     value="{P.esc(data['igst_rate'])}" min="0" step="any"/>
            </div>
          </div>
          {RO.checkbox_html(bool(data.get(RO.FIELD, True)))}
        </div>

        <div class="form-section">
          <div class="section-title">Terms &amp; delivery</div>
          <div class="fg2">
            <div class="form-group">
              <label for="payment_terms">Payment Terms</label>
              {_sel_opts("payment_terms", _PAY_TERMS, _PAY_TERMS[0], data["payment_terms"])}
            </div>
            <div class="form-group">
              <label for="delivery_terms">Terms of Delivery</label>
              {_sel_opts("delivery_terms", _DEL_TERMS, _DEL_TERMS[0], data["delivery_terms"])}
            </div>
            <div class="form-group">
              <label for="dispatch_through">Dispatch Through</label>
              {_sel_opts("dispatch_through", _DISPATCH, _DISPATCH[0], data["dispatch_through"])}
            </div>
            <div class="form-group">
              <label for="incoterms">Incoterms</label>
              {_sel_opts("incoterms", _INCOTERMS, _INCOTERMS[0], data["incoterms"])}
            </div>
            <div class="form-group span2">
              <label for="delivery_to">Deliver To</label>
              {_deliver_to_picker(data.get(DELIVER_TO_ID, ""))}
              <textarea id="delivery_to" name="delivery_to" rows="3"
                placeholder="our stores, or the project site">{P.esc(data['delivery_to'])}</textarea>
            </div>
            <div class="form-group span2">
              <label for="notes">Note on the order <span style="font-weight:500;text-transform:none;">(optional)</span></label>
              <input type="text" id="notes" name="notes" value="{P.esc(data['notes'])}"
                     placeholder="e.g. Urgent — required at site by month end"/>
            </div>
          </div>
        </div>

        <div class="form-actions">
          <button type="submit" class="btn">Raise Purchase Order</button>
          {back_html}
        </div>
      </form>
      {FD.script('form[action="' + action + '"]', "purchase order", resumed=request.method == "POST" and FD.is_resume(request.form))}

      {_po_form_script_html()}

      <script>
        /* No live total strip on this form: the lines come from a schedule
           whose money the server computes on POST, and the only figures
           previewed are the extra parts' own row amounts. `recalc()` is what
           the shared widgets call, so it exists here and does exactly that. */
        function recalc() {{ xlAmounts(); }}
        recalc();
      </script>

      <footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE} · purchase order</p></footer>
    </main></body></html>""")


def _write_upstream_po(*, data: dict, vendor_fields: dict, items: list,
                       seq: int, boq: dict = None, project_id: str = "",
                       project_name: str = "", draft: dict = None,
                       origin: str = "", extra_lines: list = None,
                       charges: list = None) -> dict:
    """
    Write the purchase order. **One record shape, whichever route got here.**

    It is the same record `create_purchase()` writes — same collection, same
    `SF/PO/26-27/nnnn` series, same lifecycle, same audit trail. The only
    difference is that three optional fields are filled in. There is no draft
    flag, no approval gate and no status this app would have to teach anybody to
    clear; a purchase order raised from a schedule is a purchase order.

    `extra_lines` and `charges` are what `_parse_extra_lines()` and
    `_parse_charges()` returned for the route's form — the same two lists
    `create_purchase()` stores, entering the arithmetic through the same
    `_totals_of()` and nowhere else.

    ⚠ **Both were hard-wired to `[]` here until 14 September 2026, as a
      recorded deviation.** The reasoning was that the two upstream forms are
      picker flows whose job is to carry a schedule across without re-entry,
      and that a free-text surface on a picker is a second design; a part on
      no schedule, or a transport charge, was to be added afterwards on
      `/purchase/edit/<id>`. The owner rejected that on 14 September 2026,
      having raised an order from a draft and found the two sections missing
      from the very form that goes to the vendor while the reprice form
      beside it carried both: an order is written once, and sending it out
      and then reopening it to add the loading charge is the re-entry the
      route exists to avoid. So the repeaters are on all four forms now, and
      the schedule line rule is unchanged — `/from-boq` still refuses nothing
      ticked and `/from-draft` still refuses a draft with no lines; the extra
      parts ride on an order that has a schedule behind it, and an order of
      extra parts alone belongs on `/purchase/create`.
    """
    boq = boq or {}
    # The Deliver-to picker's id (18 Nov 2026), kept only while the text is
    # still that address's formatted text — `create_purchase()`'s rule.
    deliver_to_id = _deliver_to_id_from(
        {"delivery_to": data["delivery_to"], DELIVER_TO_ID: data.get(DELIVER_TO_ID, "")})
    tax_type = data["tax_type"]
    cgst = P.parse_money(data["cgst_rate"])
    igst = P.parse_money(data["igst_rate"])
    # Always lists, so every order this module creates carries both keys —
    # `charges_of()` and `extra_lines_of()` tolerate their absence only for
    # records written before the keys existed.
    charges = list(charges or [])
    extra_lines = list(extra_lines or [])
    round_on = bool(data.get(RO.FIELD, True))
    (subtotal, taxable_value, tax_info,
     grand, total_qty) = _totals_of(items, tax_type, cgst, igst,
                                    charges, extra_lines, round_on)

    pid = str(uuid.uuid4())
    po = {
        "id":   pid,
        "ref":  _ref_for(data["date"], seq),
        "fy":   P.fy_of(data["date"]),
        "date": data["date"],

        **vendor_fields,

        # ── The upstream links. All optional; all STORED, never derived. ──
        "quotation_id":  "",
        "quotation_ref": "",
        "boq_id":        str(boq.get("id") or ""),
        "boq_ref":       str(boq.get("ref") or ""),
        "boq_rev_no":    int(boq.get("rev_no") or 0),
        "project_id":    project_id,
        "project_name":  project_name,
        "draft_id":      str((draft or {}).get("id") or ""),
        "draft_ref":     str((draft or {}).get("ref") or ""),

        "line_items":  items,
        "extra_lines": extra_lines,
        "subtotal":    subtotal,
        "charges":       charges,
        "taxable_value": taxable_value,
        "tax_type":    tax_type,
        "tax_info":    tax_info,
        "grand_total": grand,
        "round_off":   _round_off_of(taxable_value, tax_info, charges, grand),
        RO.FIELD:      round_on,
        "total_qty":   total_qty,

        "delivery_date":    data["delivery_date"],
        "delivery_to":      data["delivery_to"],
        DELIVER_TO_ID:      deliver_to_id,
        "payment_terms":    data["payment_terms"],
        "delivery_terms":   data["delivery_terms"],
        "dispatch_through": data["dispatch_through"],
        "incoterms":        data["incoterms"],

        "status":         data["status"],
        "status_history": [],
        "notes":          data["notes"],
        "company_branch": "",
        "auth_signatory": "",
    }
    _log(po, f"Purchase order {po['ref']} raised on "
             f"{po.get('vendor_name') or 'vendor'} for &#8377;{grand:,.0f}"
             f"{origin}.",
         status_to=data["status"])
    STORE["purchases"][pid] = po
    # B6 — the creator, captured at the write site. This helper is the
    # write site for BOTH /purchase/from-boq and /purchase/from-draft, so
    # stamping here covers the pair without a second call.
    approval.stamp_creator(po)
    return po


@purchase_bp.route("/from-boq/<boq_id>", methods=["GET", "POST"])
def from_boq(boq_id: str):
    """
    Raise a **real** purchase order against a bill of quantities.

    The grid is `boqpick.py`'s — the same one `/po/create` and `/dc/create`
    render, imported rather than copied a third time, which is the entire reason
    that leaf exists. What this route adds to it is a **rate box per line**,
    prefilled from the schedule's `supply_base_rate` and editable.

    Three rules worth knowing before editing:

    * **The installation track is excluded** (`INCLUDE_INSTALL_TRACK`). A BOQ
      line is priced to supply and to install; only the first is goods we buy.
    * **Matching is on `line_id`.** `item_no` is a display label and is not
      unique even within a section — the seeded Sify schedule has 87 priced
      lines and 77 distinct item numbers.
    * **A superseded revision is refused at the route**, exactly as `/ra/create`
      and `/dc/create` refuse one. `/boq/view` also hides the link, but a link
      is not a guard.
    """
    boq = (STORE.get("boqs") or {}).get(boq_id)
    if not boq:
        return redirect(url_for("boq.list_boqs",
                                msg="Choose a bill of quantities to order against.",
                                type="error"))
    if boq_id in BQ.superseded_ids():
        return redirect(url_for("boq.view_boq", id=boq_id,
                                msg="That schedule has been superseded. Raise the "
                                    "purchase order against the current revision.",
                                type="error"))

    project_id, project_name = _project_of_boq(boq)
    is_post = request.method == "POST"
    f = request.form
    data = _form_values(f, is_post)
    error = ""
    chosen = qty_of = rate_of = make_of = image_of = None
    # A Resume (formdraft.py, §0 sixty-fourth block, Part 4) only REDRAWS.
    resuming = is_post and FD.is_resume(f)

    if is_post and not resuming:
        vendor_fields, error = _vendor_from(f)
        if not data["date"]:
            error = "Purchase order date is required."
        elif data["status"] not in PO_STATUSES:
            error = error or "Invalid status."

        picked, line_err = ([], "") if error else BP.picked_lines(
            f.get("po_json") or "", boq, with_pcs=False, with_rate=True,
            with_make=True, with_image=True, max_lines=BQ.MAX_LINES,
            empty_msg=("No lines are ticked. A purchase order with nothing on "
                       "it is not a document — tick at least one line, or cancel."),
            cap_msg="Raise more than one order.")
        error = error or line_err

        items, shape_err = ([], "") if error else _po_lines_from_picked(picked, boq)
        error = error or shape_err

        # The two repeaters, in the order `create_purchase()` reads them and
        # after the schedule lines, so the message names the first thing wrong
        # from the top of the form down.
        extra_lines, extra_err = ([], "") if error else _parse_extra_lines(f)
        error = error or extra_err
        charges, charge_err = ([], "") if error else _parse_charges(f)
        error = error or charge_err

        # ⚠ **In the SAVE path, never on a GET** — §0's fifty-fourth block,
        #   item A point 9. Both upstream routes go through here.
        if not error:
            default_seq = SER.next_seq("PO", P.fy_of(data["date"]))
            # The free-format box (17 Nov 2026): when typed it IS the number.
            free, num_err = TN.validate(f.get(TN.DOC_FIELD), coll="purchases",
                                        kind="po", required=False, may=_free_may())
            seq_used = default_seq
            if not free and not num_err:
                seq_used, num_err = DN.validate(DN.PO, P.fy_of(data["date"]),
                                                f.get("doc_no_seq"), default_seq,
                                                _may_set_number())
            error = error or num_err

        if not error:
            po = _write_upstream_po(
                data=data, vendor_fields=vendor_fields, items=items, boq=boq,
                seq=seq_used,
                project_id=project_id, project_name=project_name,
                origin=f", against {boq.get('ref') or 'a schedule'}",
                extra_lines=extra_lines, charges=charges)
            if free:
                po["ref"] = free       # the typed number; no series number spent
            else:
                DN.note_used(DN.PO, po["fy"], seq_used)
            DN.record_override(po, _ref_for(data["date"], default_seq),
                               po["ref"], _actor_id())
            return redirect(url_for("purchase.view_purchase", id=po["id"],
                                    msg=f"Purchase order {po['ref']} created "
                                        f"against {boq.get('ref') or 'the schedule'}.",
                                    type="success"))

        # Hand the operator back exactly what they ticked and typed.
        (chosen, qty_of, rate_of, make_of,
         image_of) = _replay_picked(f.get("po_json") or "")
    if resuming:
        (chosen, qty_of, rate_of, make_of,
         image_of) = _replay_picked(f.get("po_json") or "")

    extra_section, charge_section = _upstream_repeaters(f, is_post)

    boq_ref = P.esc(boq.get("ref") or "")
    proj_bit = (f' &middot; project <b>{P.esc(project_name)}</b>'
                if project_name else
                ' &middot; <span style="color:var(--muted);">this schedule is not '
                'attached to a project, so the order will carry none</span>')

    lines_section = BP.grid_html(
        boq,
        title="Lines to order",
        intro_html=f"""        <p style="font-size:.82rem;color:var(--muted);margin:-.4rem 0 .9rem;">
          Every line is ticked to start with, because most orders are the whole
          schedule. Untick what this supplier is not supplying, and change a
          quantity where you want less than the schedule shows.
          <b>Rates open at the schedule's supply base rate</b> &mdash; what the job
          was costed at — and are yours to edit; what you leave in the box is what
          is stored. The <b>installation</b> rates are labour and are deliberately
          not offered here.
        </p>""",
        qty_label="Order qty",
        qty_aria="Order quantity",
        empty_note=("Nothing is ticked. A purchase order with no lines on it "
                    "is not a document."),
        payload_id="po_json",
        doc_word="purchase order",
        chosen=chosen,
        qty_of=qty_of,
        with_rate=True,
        rate_of=rate_of,
        rate_label="Rate (&#8377;)",
        rate_aria="Rate",
        with_make=True,
        make_of=make_of,
        # The item's picture, from the library (29 Oct 2026, §0 fifty-ninth
        # block, B2) — a select over `lineimage`'s own store, never a file box.
        with_image=True, image_of=image_of)

    back_html = (f'<a href="{url_for("boq.view_boq", id=boq_id)}" '
                 f'class="btn btn-ghost">&#8592; {boq_ref}</a>')
    return _upstream_form(
        title="Purchase Order from BOQ",
        action=url_for("purchase.from_boq", boq_id=boq_id),
        back_html=back_html,
        intro_html=(f'Against <b>{boq_ref}</b> &middot; '
                    f'{P.esc(boq.get("project_name") or "")}{proj_bit}.'),
        banner_html="",
        lines_section=lines_section,
        extra_section=extra_section,
        charge_section=charge_section,
        data=data,
        error=error,
        onsubmit="saveJSON()")


def _upstream_repeaters(f, is_post: bool, extra_prefill: list = None) -> tuple:
    """
    `(extra_section, charge_section)` for the two upstream forms.

    On a rejected POST both come back carrying what was typed; on a GET the
    extra rows are blank and the charge rows carry `DEFAULT_PO_CHARGE_LABELS`
    with no amounts — a prefill nobody has to use. Neither route has a stored
    order to fill from, which is the one way this differs from
    `edit_purchase_rates()`'s call to the same two widgets.
    """
    if is_post:
        return (_extra_section_html([], posted=f),
                _charge_section_html([], f.getlist("charge_label"),
                                     f.getlist("charge_amount"), f))
    # `extra_prefill` (17 Nov 2026): a product inquiry's extra items, carried
    # into this order's extra lines on the GET. `None` / `[]` is the blank
    # repeater every other caller has always had.
    return _extra_section_html(extra_prefill or []), _charge_section_html([])


def _replay_picked(raw: str) -> tuple:
    """
    `(chosen, qty_of, rate_of, make_of, image_of)` off a rejected POST, so
    nothing typed is lost.

    `po_draft.create_po()`'s arrangement, with the rate column added — and the
    make (26 October 2026) and the picture chosen from the item's library
    (29 October 2026, §0 fifty-ninth block, B2). A form that throws the
    operator's ticks away on a validation failure is worse than no validation
    on a 97-line schedule.
    """
    import json
    try:
        rows = (json.loads(raw or "{}").get("lines") or [])
    except (ValueError, TypeError):
        rows = []
    rows = [r for r in rows if isinstance(r, dict)]
    return ({BQ._line_id(r.get("line_id")) for r in rows},
            {BQ._line_id(r.get("line_id")): r.get("qty") for r in rows},
            {BQ._line_id(r.get("line_id")): r.get("rate") for r in rows},
            {BQ._line_id(r.get("line_id")): str(r.get("make") or "")[:BP.MAKE_MAX]
             for r in rows},
            {BQ._line_id(r.get("line_id")): str(r.get("image") or "")
             for r in rows})


@purchase_bp.route("/from-draft/<draft_id>", methods=["GET", "POST"])
def from_draft(draft_id: str):
    """
    Turn a priced draft PO into a real one.

    ⚠ **This route lives here and not in `po_draft.py`, deliberately.** It
    writes a `purchases` record, so it belongs to the module that owns that
    shape; putting it there would force `po_draft.py` to import this module and
    couple two document modules for no reason at all. `po_draft.py` links here
    by URL — the one-way trick, used a seventh time.

    **The draft is kept, never deleted.** It is the record of what was sent out
    for pricing, and destroying it the moment it succeeds would throw away the
    only evidence of what was asked and of whom.

    **Converting twice is allowed and warned about.** Two purchase orders off one
    request for quotation is an ordinary thing when an order is split between
    suppliers or placed in two lots, so this warns in an amber band naming the
    orders already raised — `ra.prev_balance_drift()`'s and `ra.party_drift()`'s
    shape — and lets it through. DOMAIN.md §6: surface it, name it, never
    silently refuse it.
    """
    drafts = STORE.get("purchase_orders") or {}
    draft = drafts.get(draft_id)
    if not draft:
        return redirect(url_for("po_draft.list_pos",
                                msg="That product inquiry no longer exists.", type="error"))

    # The BOQ may legitimately be gone; the draft is a snapshot and still
    # converts. Its rates then have no base to fall back on, which is stated on
    # the form rather than silently producing zeros.
    boq = (STORE.get("boqs") or {}).get(str(draft.get("boq_id") or "")) or {}
    base_of = {}
    for lid, li in _boq_lines_by_id(boq).items():
        base = li.get(RATE_PREFILL_FIELD)
        base_of[lid] = None if base is None else float(base)

    project_id, project_name = _project_of_boq(boq)
    # An inquiry raised WITHOUT a BOQ (17 Nov 2026, §0 seventy-sixth block)
    # names its own project, snapshotted; the order inherits it from there.
    if not draft.get("boq_id") and draft.get("project_id"):
        own = str(draft.get("project_id") or "")
        if _project_name_of(own):
            project_id, project_name = own, _project_name_of(own)

    # Only rows with something to buy. A draft carries its specification headers
    # for the supplier to read, and those come across unchanged.
    # ⚠ **An EXTRA item (17 Nov 2026) is not one of these rows.** It has no
    #   `line_id` — every posted value below is keyed on one, so two extras
    #   would land on the same key — and it is on no schedule. It is carried
    #   into this order's EXTRA-LINE repeater instead (`_draft_extra_prefill()`),
    #   prefilled on the GET and saved by `_parse_extra_lines()` like any part
    #   typed there. The BOQ-line path below is exactly what it was.
    extras_of_draft = [r for r in draft.get("items") or [] if _is_draft_extra(r)]
    rows = [r for r in draft.get("items") or [] if not _is_draft_extra(r)]

    is_post = request.method == "POST"
    f = request.form
    # The draft's own vendor prefills the picker ONLY when it came from the
    # address book. A typed one-off supplier has no id to select, and this
    # document may not carry one — see `_vendor_from()`.
    data = _form_values(f, is_post,
                        vendor_id=(draft.get("vendor_id") or ""),
                        delivery_to=draft.get("delivery_to") or "",
                        notes=draft.get("notes") or "")
    error = ""
    posted_qty, posted_rate, posted_make, posted_image = {}, {}, {}, {}

    if is_post:
        posted_qty = dict(zip(f.getlist("dl_line_id"), f.getlist("dl_qty")))
        posted_rate = dict(zip(f.getlist("dl_line_id"), f.getlist("dl_rate")))
        # The make (26 Oct 2026), opened at the draft line's own and editable.
        posted_make = dict(zip(f.getlist("dl_line_id"), f.getlist("dl_make")))
        # The picture chosen from the item's library (29 Oct 2026, B2).
        posted_image = dict(zip(f.getlist("dl_line_id"), f.getlist("dl_image")))
    # A Resume (formdraft.py, §0 sixty-fourth block, Part 4) only REDRAWS:
    # the posted lines above are kept, nothing below runs.
    resuming = is_post and FD.is_resume(f)
    if is_post and not resuming:

        vendor_fields, error = _vendor_from(f)
        if not data["date"]:
            error = "Purchase order date is required."
        elif data["status"] not in PO_STATUSES:
            error = error or "Invalid status."

        items = []
        if not error:
            for row in rows:
                lid = str(row.get("line_id") or "")
                if row.get("is_header"):
                    items.append({
                        "type": "item", "is_header": True, "line_id": lid,
                        "name": str(row.get("description") or ""),
                        "part_no": str(row.get("item_no") or ""),
                        "hsn": "", "qty": 0.0, "unit": "", "price": 0.0,
                        "total": 0.0, "depth": 0,
                    })
                    continue
                qty = BQ._num(posted_qty.get(lid), None)
                if qty is None or qty < 0:
                    qty = float(row.get("qty") or 0.0)
                if qty <= 0:
                    error = (f"Quantity for item {row.get('item_no') or '(unnumbered)'} "
                             f"must be greater than zero.")
                    break
                rate = BQ._num(posted_rate.get(lid), None)
                if rate is None or rate < 0:
                    rate = _draft_rate_of(row, base_of)
                make = str(posted_make[lid] if lid in posted_make
                           else row.get("make") or "").strip()[:BP.MAKE_MAX]
                src = _boq_lines_by_id(boq).get(lid) or {}
                # ⚠ **The DRAFT's own code first, the schedule's second**
                #   (29 October 2026, §0 fifty-ninth block, A2). The draft
                #   snapshots the schedule's HSN at create and it is editable
                #   on the draft from the same pass, so the draft is the more
                #   recent answer and the one the supplier was asked about. It
                #   is also the ONLY answer for a line somebody ADDED to the
                #   draft by hand, which is on no BOQ at all. The expression
                #   it replaces, verbatim:
                #       "hsn": str(src.get("supply_hsn") or ""),
                items.append({
                    "type": "item", "is_header": False, "line_id": lid,
                    "name": str(row.get("description") or ""),
                    "part_no": str(row.get("item_no") or ""),
                    "hsn": (str(row.get("hsn") or "").strip()
                            or str(src.get("supply_hsn") or "")),
                    "qty": float(qty), "unit": str(row.get("unit") or ""),
                    "price": float(rate),
                    "total": RO.paise(float(rate) * float(qty)),
                    "depth": 0,
                    # The draft line's picture, when it has one (21 Oct 2026):
                    # the supplier priced the part in the picture, so the
                    # order placed on them shows the same one. No key at all
                    # on a line without one. ⚠ **Its NAME travels with it**
                    # (29 Oct 2026, §0 fifty-ninth block, B2) — the new
                    # document is its own snapshot and prints the name it was
                    # raised with. A different picture chosen on this form is
                    # applied just below, validated against the draft's line.
                    **LI.carry(row),
                    # The make, the same way (26 Oct 2026).
                    **({"make": make} if make else {}),
                })
                if lid in posted_image:
                    # ⚠ Validated against the DRAFT's row, so the only
                    #   pictures this form can attach are that item's own.
                    LI.apply_choice(items[-1], posted_image[lid], row)
            if (not error and not any(not r["is_header"] for r in items)
                    and not extras_of_draft):
                error = "This product inquiry has no lines to order."

        # The two repeaters, after the draft's own lines — `from_boq()`'s
        # order, which is `create_purchase()`'s.
        extra_lines, extra_err = ([], "") if error else _parse_extra_lines(f)
        error = error or extra_err
        # An inquiry whose only lines were extras (17 Nov 2026) must still
        # order something: its extras arrive in the repeater just parsed.
        if (not error and extras_of_draft and not extra_lines
                and not any(not r["is_header"] for r in items)):
            error = "This product inquiry has no lines to order."
        charges, charge_err = ([], "") if error else _parse_charges(f)
        error = error or charge_err

        # ⚠ **In the SAVE path, never on a GET** — §0's fifty-fourth block,
        #   item A point 9. Both upstream routes go through here.
        if not error:
            default_seq = SER.next_seq("PO", P.fy_of(data["date"]))
            # The free-format box (17 Nov 2026): when typed it IS the number.
            free, num_err = TN.validate(f.get(TN.DOC_FIELD), coll="purchases",
                                        kind="po", required=False, may=_free_may())
            seq_used = default_seq
            if not free and not num_err:
                seq_used, num_err = DN.validate(DN.PO, P.fy_of(data["date"]),
                                                f.get("doc_no_seq"), default_seq,
                                                _may_set_number())
            error = error or num_err

        if not error:
            po = _write_upstream_po(
                data=data, vendor_fields=vendor_fields, items=items, boq=boq,
                seq=seq_used,
                project_id=project_id, project_name=project_name, draft=draft,
                origin=f", converted from draft {draft.get('ref') or ''}".rstrip(),
                extra_lines=extra_lines, charges=charges)
            if free:
                po["ref"] = free       # the typed number; no series number spent
            else:
                DN.note_used(DN.PO, po["fy"], seq_used)
            DN.record_override(po, _ref_for(data["date"], default_seq),
                               po["ref"], _actor_id())
            # The link back, on the draft. A LIST, not a scalar: converting twice
            # is permitted, and a single field would let the second conversion
            # quietly erase the first one's trail.
            draft.setdefault("converted_po_ids", []).append(po["id"])
            return redirect(url_for("purchase.view_purchase", id=po["id"],
                                    msg=f"Purchase order {po['ref']} created from "
                                        f"draft {draft.get('ref') or 'PO'}.",
                                    type="success"))

    # ── The lines. Not the picker: a draft IS the selection. ──────────────
    lines_html = ""
    for row in rows:
        lid = P.esc(str(row.get("line_id") or ""))
        if row.get("is_header"):
            lines_html += (f'<div class="dl-row"><div class="dl-spec">'
                           f'{P.esc(row.get("item_no") or "")} &middot; '
                           f'{P.esc(str(row.get("description") or "")[:160])}</div></div>')
            continue
        raw_lid = str(row.get("line_id") or "")
        qty_v = posted_qty.get(raw_lid)
        if qty_v is None:
            qty_v = BQ._fmt_qty(float(row.get("qty") or 0.0))
        rate_v = posted_rate.get(raw_lid)
        if rate_v is None:
            r = _draft_rate_of(row, base_of, blank_when_unknown=True)
            rate_v = "" if r is None else f"{float(r):.2f}"
        make_v = posted_make.get(raw_lid)
        if make_v is None:
            make_v = str(row.get("make") or "")
        # ⚠ **The item's picture, from the library** (29 October 2026, §0
        #   fifty-ninth block, B2). A select over `lineimage`'s own store —
        #   never a file box, for the measured reason in `select_html()`. It
        #   opens at the DRAFT line's own picture, which is what the supplier
        #   priced; `""` when the item has nothing to offer and the line
        #   carries nothing, so an order off a draft with no pictures renders
        #   byte-for-byte what it did.
        probe = dict(row)
        if raw_lid in posted_image:
            LI.apply_choice(probe, posted_image[raw_lid], row)
        img_sel = LI.select_html(probe, "dl_image", "Picture",
                                 style="max-width:140px;font-size:.78rem;")
        img_cell = img_sel or ('<input type="hidden" name="dl_image" '
                               f'value="{P.esc(LI.image_of(row))}"/>')
        lines_html += f"""
        <div class="dl-row">
          <span class="dl-no">{P.esc(row.get("item_no") or "")}</span>
          <span class="dl-desc">{P.esc(" ".join(str(row.get("description") or "").split())[:180])}</span>
          <input type="text" name="dl_make" value="{P.esc(make_v)}"
                 maxlength="{BP.MAKE_MAX}" placeholder="Make" aria-label="Make"/>
          {img_cell}
          <span class="dl-unit">{P.esc(row.get("unit") or "")}</span>
          <input type="hidden" name="dl_line_id" value="{lid}"/>
          <input type="text" inputmode="decimal" name="dl_qty" value="{P.esc(qty_v)}"
                 aria-label="Order quantity"/>
          <input type="text" inputmode="decimal" name="dl_rate" value="{P.esc(rate_v)}"
                 aria-label="Rate"/>
        </div>"""

    rate_note = ("Rates open at the schedule's supply base rate and are yours to "
                 "edit." if boq else
                 "This inquiry was raised without a bill of quantities; its items "
                 "are in <b>Extra lines</b> below." if not draft.get("boq_id") else
                 "The bill of quantities behind this draft is no longer in the "
                 "system, so there is no base rate to open with — every rate has "
                 "to be typed.")
    lines_section = f"""
      <div class="form-section">
        <div class="section-title">Lines carried from the draft</div>
        <p style="font-size:.82rem;color:var(--muted);margin:-.4rem 0 .9rem;">
          Every line on the draft comes across with its BOQ line id, so this order
          stays traceable to the schedule it was measured from. {rate_note}
          The draft itself is <b>kept</b> — it is the record of what was sent out
          to be priced.
        </p>
        <div class="dl-head">
          <span>Item</span><span>Description</span><span>Make</span><span>Unit</span>
          <span style="text-align:right;">Qty</span>
          <span style="text-align:right;">Rate (&#8377;)</span>
        </div>
        {lines_html or ('<p style="font-size:.85rem;color:var(--muted);">No BOQ lines &mdash; this inquiry&rsquo;s items are in <b>Extra lines</b> below.</p>' if extras_of_draft else '<p style="font-size:.85rem;color:var(--muted);">This product inquiry carries no lines.</p>')}
      </div>"""

    # ── The amber band, on a second conversion ────────────────────────────
    banner_html = ""
    already = [pid_ for pid_ in (draft.get("converted_po_ids") or [])
               if pid_ in STORE["purchases"]]
    if already:
        chips = "".join(
            f'<a class="po-chip" href="{url_for("purchase.view_purchase", id=pid_)}">'
            f'{P.esc(STORE["purchases"][pid_].get("ref"))}</a>'
            for pid_ in already)
        banner_html = (
            f'<div class="up-warn">'
            f'<b>Draft {P.esc(draft.get("ref"))} has already been converted.</b> '
            f'{len(already)} purchase order{"" if len(already) == 1 else "s"} '
            f'already exist{"s" if len(already) == 1 else ""} against it, so '
            f'converting again will order this material a second time.'
            f'<br/>That is not blocked, because splitting one request for '
            f'quotation across two orders is an ordinary thing — but check the '
            f'quantities below before you raise it.'
            f'<div class="uw-chips">{chips}</div></div>')

    typed_note = ""
    if not draft.get("vendor_id") and draft.get("vendor_name"):
        typed_note = (f' The draft went to <b>{P.esc(draft.get("vendor_name"))}</b>, '
                      f'who is not in the address book — a real order has to name a '
                      f'vendor from it, so add them first or pick whoever is '
                      f'actually supplying.')

    extra_section, charge_section = _upstream_repeaters(
        f, is_post, extra_prefill=_draft_extra_prefill(extras_of_draft))

    back_html = (f'<a href="{url_for("po_draft.view_po", id=draft_id)}" '
                 f'class="btn btn-ghost">&#8592; {P.esc(draft.get("ref"))}</a>')
    return _upstream_form(
        title="Purchase Order from Draft",
        action=url_for("purchase.from_draft", draft_id=draft_id),
        back_html=back_html,
        intro_html=(f'Converted from draft <b>{P.esc(draft.get("ref"))}</b>'
                    f'{" &middot; " + P.esc(boq.get("ref")) if boq.get("ref") else ""}'
                    f'{" &middot; project <b>" + P.esc(project_name) + "</b>" if project_name else ""}.'
                    f'{typed_note}'),
        banner_html=banner_html,
        lines_section=lines_section,
        extra_section=extra_section,
        charge_section=charge_section,
        data=data,
        error=error)


def _is_draft_extra(row) -> bool:
    """
    An inquiry's EXTRA item (17 Nov 2026) — `extra` True and no `line_id`.
    The test `po_draft.is_extra()` makes, written here because this module may
    never import `po_draft.py`.
    """
    return bool(isinstance(row, dict) and row.get("extra")
                and not str(row.get("line_id") or "").strip())


def _draft_extra_prefill(extras: list) -> list:
    """
    An inquiry's extra items as this order's EXTRA LINES, for the GET
    (17 Nov 2026, §0 seventy-sixth block).

    The rate opens at the Specification library's **supply base rate** for a
    line picked from it — re-read NOW, so a library edited since the inquiry
    shows today's figure — and **blank** otherwise, for the operator to type.
    The library is read, never written. The make, the unit, the quantity and
    the picture are the inquiry's own; the HSN is the library clause's.
    """
    out = []
    specs = STORE.get("specs") or {}
    for r in extras or []:
        rate, hsn = None, ""
        spec = specs.get(str(r.get("src_spec_id") or ""))
        if spec:
            hsn = str(spec.get("supply_hsn") or "")
            try:
                variant = (spec.get("variants") or [])[int(r.get("src_vidx"))]
                base = variant.get("default_supply_base_rate")
                rate = None if base in (None, "") else float(base)
            except (TypeError, ValueError, IndexError):
                rate = None
        out.append({"description": str(r.get("description") or ""),
                    "unit": str(r.get("unit") or ""),
                    "qty": float(r.get("qty") or 0.0),
                    "rate": rate, "hsn": hsn,
                    **LI.carry(r),
                    **({"make": r["make"]} if r.get("make") else {})})
    return out


def _draft_rate_of(row: dict, base_of: dict, blank_when_unknown: bool = False):
    """
    A converted line's opening rate — **the draft first, the BOQ second**.

    A draft PO carries no rates today (`po_draft.PRINT_RATES` is False and the
    whole document exists so the supplier fills them in), so in practice this
    always falls through to the schedule's supply base rate. It reads the draft
    first anyway, because ABOUT.md §7 gap B7 names capturing the supplier's
    quoted rates against a draft as the natural next piece of work — and when
    that lands, a rate the supplier actually quoted must beat what we costed the
    job at rather than being silently ignored.
    """
    quoted = row.get("rate")
    if quoted is not None:
        parsed = BQ._num(quoted, None)
        if parsed is not None and parsed >= 0:
            return float(parsed)
    base = base_of.get(str(row.get("line_id") or ""))
    if base is None:
        return None if blank_when_unknown else 0.0
    return float(base)


@purchase_bp.route("/<id>/update", methods=["POST"])
def update_purchase(id: str):
    """
    Move a purchase order along its lifecycle.

    Status only. The commercial content of an issued PO is not editable here —
    a vendor has already been told a price and a quantity, and changing them
    behind the document is how a dispute starts. An amendment means a fresh PO.
    """
    po = STORE["purchases"].get(id)
    if not po:
        return redirect(url_for("purchase.list_purchases",
                                msg="Purchase order not found.", type="error"))

    # ── The NUMBER-ONLY save (17 Nov 2026, §0 eightieth block) ──────────
    # Every status but Cancelled; nothing but the number moves.
    if request.form.get("number_only"):
        if str(po.get("status") or "").strip().lower() == "cancelled":
            return redirect(url_for("purchase.view_purchase", id=id, type="error",
                                    msg="A cancelled purchase order's number is locked."))
        was = str(po.get("ref") or "")
        now, err = TN.validate(request.form.get(TN.DOC_FIELD), current=was,
                               coll="purchases", rec_id=id, kind="po",
                               may=_free_may())
        if err:
            return redirect(url_for("purchase.view_purchase", id=id, msg=err,
                                    type="error"))
        if not TN.record_change(po, was, now, _actor_id(), kind="po"):
            return redirect(url_for("purchase.view_purchase", id=id,
                                    msg="Nothing changed.", type="success"))
        TN.keep_counter("PO", str(po.get("fy") or P.fy_of(po.get("date") or "")),
                        lambda: po.__setitem__("ref", now))
        return redirect(url_for("purchase.view_purchase", id=id, type="success",
                                msg=f"Purchase order number changed from {was} to {now}."))

    new_status = (request.form.get("status") or "").strip()
    note       = (request.form.get("note") or "").strip()

    if new_status not in PO_STATUSES:
        return redirect(url_for("purchase.view_purchase", id=id,
                                msg="Invalid status.", type="error"))

    old = po.get("status") or DEFAULT_STATUS
    po["status"] = new_status
    if new_status != old:
        _log(po, note or f"Status changed from {old} to {new_status}.",
             status_to=new_status)
    elif note:
        _log(po, note, status_to=new_status)

    return redirect(url_for("purchase.view_purchase", id=id,
                            msg="Purchase order updated.", type="success"))


# =============================================================================
# A1 — THE RATE ON AN ORDER THAT ALREADY EXISTS
# =============================================================================
#
# CLIENT_CHANGES-2.md **A1**, built under the 27 August 2026 override block in
# `CLIENT_CHANGES.md` §0. The rate was already editable **at creation** — the
# box is on `/purchase/create`, on `/purchase/from-boq` and on
# `/purchase/from-draft`, and `RATE_PREFILL_FIELD` only ever suggested a
# figure. What was missing, and what this is, is editing it **afterwards**.
#
# ⚠ **The DRAFT-ONLY narrowing was LIFTED on 28 August 2026**, under the
#   override block of that date in `CLIENT_CHANGES.md` §0. From 27 August this
#   route refused every status but `Draft`, and the commercial question that
#   narrowing left open — *"whether A1-as-sold covers editing the rate on an
#   issued PO"* — was put and answered.
#
#   **The answer, and the reasoning, because it overturns a decision this file
#   used to argue for:** the reason anybody wants an editable base rate is that
#   a wrong rate has **already gone out**. A restriction to Drafts leaves
#   exactly that case unsolved, which removes the feature's purpose — a Draft
#   rate was never locked in the first place, it is simply a form you have not
#   submitted. The objection the narrowing protected — `update_purchase()`'s
#   *"a vendor has already been told a price and a quantity, and changing them
#   behind the document is how a dispute starts"* — is answered by **recording**
#   the change rather than forbidding it. The dispute starts when the change is
#   invisible, not when it is made.
#
#   **So nothing is overwritten silently.** Every reprice that moves a figure
#   writes a `reprice_log` entry — who, when, and old rate → new rate on each
#   line that actually moved — and `/purchase/view` renders it under the order.
#   See `_record_reprice()` below.
#
# ⚠ **One status is still refused: `Cancelled`.** A withdrawn order is not a
#   live purchase order, and repricing one would restate a document we have
#   said is void. That is the same rule `ra.cancelled_reason()` states for a
#   cancelled bill, for the same reason, and it is the only status this route
#   turns away.
#
# **Rates and discounts, and nothing else.** Not the quantity, not the vendor,
# not the lines. "Base rate editable" is a field unlock, and a form that also
# re-derived the line list would have to answer what happens to the `line_id`
# on a BOQ-derived order — which is the key the whole `/purchase/from-boq`
# arrangement turns on (see `_po_lines_from_picked`). Lines stay exactly as
# they were ordered; only what we agreed to pay for them moves.


def _edit_project_field(po: dict) -> str:
    """
    The project picker on `/purchase/edit` (31 Oct 2026, C4) — for an order
    raised from scratch. An order raised from a BOQ follows its schedule's
    project and is NOT filed by hand, so it gets a sentence instead of a box.
    """
    if po.get("boq_id"):
        return (f'<p class="field-hint">Project: follows schedule '
                f'{P.esc(po.get("boq_ref")) or "(no ref)"} &mdash; attach or '
                f'detach the BOQ on its project page to move it.</p>')
    cur = str(po.get("project_id") or "")
    opts = '<option value="">&#8212; none &#8212;</option>'
    for proj_id, proj in sorted((STORE.get("projects") or {}).items(),
                                key=lambda kv: str(kv[1].get("name", "")).lower()):
        sel = " selected" if proj_id == cur else ""
        opts += f'<option value="{P.esc(proj_id)}"{sel}>{P.esc(proj.get("name"))}</option>'
    return (f'<div class="form-group"><label for="project_id">Project '
            f'<span style="font-weight:500;text-transform:none;">(optional)</span>'
            f'</label><select id="project_id" name="project_id">{opts}</select></div>')


def can_edit_rates(po: dict) -> tuple:
    """
    `(allowed, reason)` for editing the commercial content of an order.

    Returns the refusal in words rather than a bare False, because it is shown
    to the operator. Same contract as `ra.can_edit()`.

    **One refusal, and it is not about the vendor having been told.** A live
    order in any status may be repriced, because the case the feature exists for
    is precisely a rate that has already gone out (see the section note above).
    A **Cancelled** order is refused: it is not a live order, it is a document
    withdrawn on the record, and repricing it would restate something we have
    told somebody is void.
    """
    status = (po or {}).get("status") or DEFAULT_STATUS
    if status == "Cancelled":
        return False, (f"{po.get('ref') or 'This order'} was cancelled, so it "
                       f"cannot be repriced. The withdrawal is a fact the "
                       f"vendor has been told; raise a fresh purchase order "
                       f"instead of restating a void one.")
    return True, ""


def _repricer() -> str:
    """
    Who is repricing, for the record. Falls back to a name, never to silence.

    `auth.py` is a bottom-of-graph module and imports nothing that prints, so
    this arrow is one-way and safe — `dashboard.py` already pulls it in, which
    makes it transitively present here either way. Imported inside the function
    rather than at module level for the same reason `dashboard.index()` imports
    the seeders that way: a module-level arrow here would be a new edge on the
    graph in ABOUT.md §2 for one string.
    """
    import auth
    user = auth.current_user() or {}
    return str(user.get("display_name") or user.get("username") or "unknown")


def _record_reprice(po: dict, before: list, note: str) -> list:
    """
    Append one `reprice_log` entry naming every line whose money moved.

    `before` is `[(name, part_no, rate, discount_pct), ...]` captured **before**
    `_reprice()` wrote anything, in `_priced_rows()` order — the same order the
    form was generated from, so the two zip without a key.

    **Only lines that actually moved are recorded**, and an entry is written
    only when at least one did. A submit that changes nothing is not a reprice
    and a log full of "no change" rows is a log nobody reads. Returns the list
    of moved rows so the caller can say how many there were.

    Rounded to 2dp before comparison: `128000.0` and `128000.004` are the same
    rate and a float that came back off a form should not be able to invent a
    history entry.
    """
    moved = []
    for (name, part_no, old_rate, old_disc), (_i, row) in zip(before, _priced_rows(po)):
        new_rate = round(float(row.get("price") or 0.0), 2)
        new_disc = round(float(row.get("discount_pct") or 0.0), 4)
        if (round(old_rate, 2), round(old_disc, 4)) == (new_rate, new_disc):
            continue
        moved.append({
            "name": name, "part_no": part_no,
            "rate_from": round(old_rate, 2), "rate_to": new_rate,
            "disc_from": round(old_disc, 4), "disc_to": new_disc,
        })
    if not moved:
        return []
    po.setdefault("reprice_log", []).append({
        "at":     _now(),
        "by":     _repricer(),
        "status": po.get("status") or DEFAULT_STATUS,
        "note":   note,
        "lines":  moved,
    })
    return moved


def _reprice_html(po: dict) -> str:
    """
    The reprice history, newest first, or "" when there is none.

    Returns the **empty string** on an order that has never been repriced, so
    an order that predates 28 August 2026 renders exactly the bytes it always
    did — which is what keeps `/purchase/view`'s golden still.

    Rendered as one row per changed line under a header naming who and when,
    because "who changed it" and "what it changed from" are the two questions
    anybody looking at a repriced order is asking and splitting them across two
    panels answers neither.
    """
    log = po.get("reprice_log") or []
    if not log:
        return ""
    out = ""
    for e in reversed(log):
        lines = ""
        for ln in e.get("lines") or []:
            disc_bit = ""
            if float(ln.get("disc_from") or 0) or float(ln.get("disc_to") or 0):
                disc_bit = (f'<span class="rp-disc">disc '
                            f'{float(ln.get("disc_from") or 0):g}%'
                            f' &#8594; {float(ln.get("disc_to") or 0):g}%</span>')
            lines += (f'<div class="rp-line">'
                      f'<span class="rp-item">{P.esc(ln.get("name"))}</span>'
                      f'<span class="rp-move">{_inr(ln.get("rate_from") or 0)}'
                      f' &#8594; {_inr(ln.get("rate_to") or 0)}</span>'
                      f'{disc_bit}</div>')
        note = (f' &middot; {P.esc(e.get("note"))}') if e.get("note") else ""
        out += (f'<div class="rp-entry">'
                f'<div class="rp-when">{P.esc(e.get("at"))} &middot; '
                f'{P.esc(e.get("by"))} &middot; order was '
                f'{P.esc(e.get("status"))}{note}</div>{lines}</div>')
    return out


# The HSN box's cap: the extra lines' `[:8]` (`_parse_extra_lines()`), and the
# longest code GST knows, an 8-digit HSN.
#
# ⚠ **Re-exported from `hsnfill.py` from 29 October 2026** (§0 fifty-ninth
#   block, A1) rather than redeclared, so the cap on this form, on the extra
#   parts' box and on every other document's fill page is one number. The
#   literal it replaces was `8`.
HSN_MAX = HF.HSN_MAX


def is_draft(po: dict) -> bool:
    """Is this order still a Draft? The one state in which nothing has gone out."""
    return (po.get("status") or DEFAULT_STATUS) == "Draft"


def hsn_editable(po: dict, row: dict, field: str = "hsn") -> bool:
    """
    May this line's HSN be changed?

    **Any HSN while the order is a Draft; only a BLANK one after that.** The
    26 October 2026 ruling for documents already created is "fill blanks only
    — an HSN already printed is never overwritten", and a Draft PO is the one
    state in which nothing has gone to a vendor yet — the same line
    `edit_purchase_rates()` draws for the document number. One predicate, read
    by the form (read-only box) and by `_reprice()` (refusal), so the two
    cannot disagree.

    ⚠ **The rule itself moved to `hsnfill.editable()` on 29 October 2026**
      (§0 fifty-ninth block, A1) so that the BOQ, the spec library, the
      proforma, the tax invoice, the RA bill and the product inquiry read the
      SAME predicate rather than a copy of it. **The answer for a purchase
      order is unchanged** — `tests/test_po_hsn_edit.py` holds that, with
      every assertion it was written with. The body it replaced, verbatim:
          if (po.get("status") or DEFAULT_STATUS) == "Draft":
              return True
          return not str(row.get("hsn") or "").strip()
    """
    # ⚠ **2 November 2026 (§0 block of that date, Part 1): "HSN editable at
    #   every status."** A live order's HSN is now editable whatever its
    #   status, so this answers True for every order `can_edit_rates()`
    #   admits — the Draft-only rule above is reversed for the purchase
    #   order by ruling. The body it replaced, verbatim:
    #       return HF.editable(is_draft(po), (row or {}).get(field))
    return can_edit_rates(po or {})[0]


def _extra_hsn_refusal(po: dict, posted: list) -> str:
    """
    "" when every posted extra part respects the fill-blanks-only rule, else
    the refusal — and nothing has been written when it returns one.

    Matched by **normalised description**, because `_parse_extra_lines()`
    re-reads this repeater whole and its rows are not positional. A stored row
    that carried a printed code and still carries the same description may not
    have that code changed; everything else is free.
    """
    if is_draft(po) or hsn_editable(po, {}):
        # Every live order's HSN is editable from 2 Nov 2026 (`hsn_editable()`).
        return ""
    printed = {}
    for row in extra_lines_of(po):
        code = HF.stored(row, "hsn")
        if code:
            printed.setdefault(P.norm_name(row.get("description")), code)
    for row in posted or []:
        was = printed.get(P.norm_name(row.get("description")))
        if was and HF.stored(row, "hsn") != was:
            label = str(row.get("description") or "this part")[:60]
            return HF.refusal(f"'{label}'", was, "order")
    return ""


def _priced_rows(po: dict) -> list:
    """
    `(index, row)` for every line that carries money.

    Specification headers carried down from a BOQ clause are skipped: they have
    no quantity, no rate and no amount, and a rate box against one would write a
    figure into a row that contributes nothing to either total.
    """
    return [(i, r) for i, r in enumerate(po.get("line_items") or [])
            if not r.get("is_header")]


def _reprice(po: dict, form) -> str:
    """
    Apply the posted rates and discounts to `po` in place. Returns "" or an error.

    **Positional**, against `_priced_rows()` in order, and the count must match
    exactly. The form is generated from this same list and cannot add or remove
    a line, so a short or long post is a tampered one or a stale tab — and
    silently zipping it against whatever arrived would reprice the wrong line.
    Nothing is written until every row has been read and validated.
    """
    rows  = _priced_rows(po)
    rates = form.getlist("line_rate")
    discs = form.getlist("line_discount")
    # Make (26 Oct 2026) — positional like the rates. A post carrying none at
    # all is a tab opened before the box existed, and leaves every make as it
    # is; a post carrying the wrong number is refused with the rates' sentence.
    makes = form.getlist("line_make")
    # HSN (28 Oct 2026) — positional like the make, and absent from a tab
    # opened before the box existed, which then leaves every HSN as it is.
    # ⚠ The rule is the one taken on 26 Oct 2026 for documents already
    #   created: while the order is a DRAFT it has not gone to the vendor and
    #   the HSN is ours to change; from Issued onward a blank may be FILLED
    #   and a printed HSN is never overwritten (`hsn_editable()`).
    hsns = form.getlist("line_hsn")

    if (len(rates) != len(rows) or (makes and len(makes) != len(rows))
            or (hsns and len(hsns) != len(rows))):
        return ("That order has changed since this form was opened. "
                "Reopen it and try again.")

    # A3's charge lines are re-read whole rather than diffed: the repeater posts
    # every slot every time, so what arrives IS the new list. Validated before
    # any row is written, for the same reason the rates are.
    charges, charge_err = _parse_charges(form)
    if charge_err:
        return charge_err

    # The extra free-text lines the same way, and for a second reason: unlike
    # the item rows they are **not** positional. This repeater can gain and lose
    # rows on the edit form, so there is no stable list to diff against and what
    # arrives IS the new list. That is also why a description and a quantity are
    # editable here while a `line_items` row's are not — an item row is a
    # snapshot of something upstream, and an extra line has no upstream at all.
    extra_lines, extra_err = _parse_extra_lines(form)
    if extra_err:
        return extra_err
    # ⚠ **An extra part's HSN obeys the same fill-blanks-only rule from
    #   29 October 2026** (§0 fifty-ninth block, A1: *"the rule everywhere"*),
    #   and it is matched on the **description**, not on the position. This
    #   repeater gains and loses rows, so position is not identity here — but a
    #   row whose description is unchanged is the same part, and an HSN already
    #   printed beside that description is the one the vendor has. A row that
    #   was added, removed or re-described is not matched and takes whatever
    #   was typed, because there is no printed code for it to contradict.
    err = _extra_hsn_refusal(po, extra_lines)
    if err:
        return err

    staged = []
    for n, (_idx, row) in enumerate(rows):
        name = str(row.get("name") or "this line")
        rate = P.parse_money(rates[n])
        if rate < 0:
            return f"Rate for '{name}' cannot be negative."
        disc, err = _parse_discount(discs[n] if n < len(discs) else "", name)
        if err:
            return err
        make = str(makes[n]).strip()[:BP.MAKE_MAX] if makes else None
        hsn = None
        if hsns:
            typed = str(hsns[n]).strip()[:HSN_MAX]
            stored = str(row.get("hsn") or "").strip()
            if typed != stored:
                if not hsn_editable(po, row):
                    return (f"HSN for '{name}' is already printed as "
                            f"{stored} and this order is no longer a Draft, "
                            f"so it cannot be changed. Only a blank HSN can "
                            f"be filled in.")
                hsn = typed
        staged.append((row, rate, disc, make, hsn))

    for row, rate, disc, make, hsn in staged:
        if hsn is not None:
            row["hsn"] = hsn
        row["price"] = rate
        row["discount_pct"] = disc
        row["total"] = _line_total(rate, float(row.get("qty") or 0.0), disc)
        if make is not None:
            # Absent when blank — the line shape `_parse_lines()` writes.
            if make:
                row["make"] = make
            else:
                row.pop("make", None)

    # The same three figures the create form writes, from the same helper, using
    # the rates already stored on the order. The tax TYPE is not editable here:
    # whether a vendor charges CGST+SGST or IGST is a fact about where they are,
    # not a price we negotiated, and it was settled when the order was raised.
    po["charges"] = charges
    po["extra_lines"] = extra_lines

    tax_info = po.get("tax_info") or {}
    # The tick (31 Oct 2026): what the reprice form posted, else the order's
    # own stored choice — a legacy order (no `round_off_on`) rounded, so
    # legacy reads True, which is what `_totals_of()` did before the tick.
    round_on = RO.form_choice(form, legacy=RO.is_on(po, True))
    (subtotal, taxable_value, new_tax,
     grand, total_qty) = _totals_of(
        po.get("line_items") or [],
        po.get("tax_type", "exempt"),
        float(tax_info.get("cgst_rate") or 0.0),
        float(tax_info.get("igst_rate") or 0.0),
        charges, extra_lines, round_on)
    po["subtotal"]      = subtotal
    po["taxable_value"] = taxable_value
    po["tax_info"]      = new_tax
    po["grand_total"]   = grand
    po["round_off"]     = _round_off_of(taxable_value, new_tax, charges, grand)
    if RO.FIELD in po or form.get(RO.MARK) is not None:
        po[RO.FIELD] = round_on
    po["total_qty"]     = total_qty
    return ""


# =============================================================================
# FULL EDIT — the purchase order's edit form IS its create form (2 Nov 2026)
# =============================================================================
#
# CLIENT_CHANGES.md §0, the 2 November 2026 block ("Manas, 2 Nov 2026: full
# editing on all documents, quotation numbering + Resume"), Part 1. Until this
# date `/purchase/edit/<id>` was a REPRICE screen — rates, discounts, make and
# HSN on the stored rows, plus the extra parts — and the vendor, the dates, the
# terms, the quantities and the lines themselves could not be changed. The
# client asked (28 Oct) for every column of every document. This is that, for
# the purchase order:
#
# * **Every header field the create form has** — vendor (the address book, the
#   create form's only path), vendor's ref, date, wanted-by, the job, the
#   project (an order raised from scratch; a BOQ order follows its schedule),
#   payment / delivery terms, dispatch, Incoterms, deliver-to, the note, the
#   tax head and its rates, the round-off tick and the number (forward only).
# * **Every line column** — description, part no, make, HSN (the full eight
#   digits), qty, unit, rate, discount — and lines added, removed and moved.
# * **Lines added from every source any PO create path offers** — the order's
#   own BOQ (`boqpick`'s line, carrying `line_id`, with the quantity still to
#   order beside it), the BOQ items and the Specification library (`buypick`'s
#   picks, carrying `src_*` references only), free text, and — as on create —
#   extra parts and Import from Excel.
#
# **Locked only when Cancelled** (lock 4: a PO tracks no received quantity per
# line, so nothing else locks). Every rate movement on a line that existed is
# still written to `reprice_log`, which prints under the order (saved prints
# depend on it); every other change after the order left Draft goes to the
# screen-only `edit_log` (`editlog.py`) and the amber band on `/purchase/view`.
#
# ⚠ **The old reprice POST shape still works.** A POST without `line_k` — a tab
#   opened before this date, or a test written against the reprice screen —
#   goes through `_reprice()` exactly as it did. The full editor always posts
#   `line_k`, one per row.

PO_EDIT_FIELDS = (
    ("date", "PO date"), ("vendor_name", "Vendor"), ("vendor_gstin", "Vendor GSTIN"),
    ("to", "Vendor address"), ("vendor_ref", "Vendor's ref"),
    ("delivery_date", "Wanted by"), ("quotation_ref", "For job"),
    ("project_name", "Project"), ("payment_terms", "Payment terms"),
    ("delivery_terms", "Terms of delivery"), ("dispatch_through", "Dispatch through"),
    ("incoterms", "Incoterms"), ("delivery_to", "Deliver to"), ("notes", "Note"),
    ("tax_type", "Tax type"), ("ref", "Purchase order no."),
    ("grand_total", "Order value"))

OWN_PREFIX = "own:"     # a line of THIS order's own BOQ — ordered against it
LINE_PART_MAX = 60
LINE_UNIT_MAX = 30
LINE_NAME_MAX = 1500


def ordered_by_line(exclude_po_id: str = "") -> dict:
    """
    `{line_id: qty}` ordered on every LIVE purchase order (any status but
    Cancelled), optionally leaving one order out. A line's `line_id` means
    *ordered against that schedule line* (buypick's docstring), so this is the
    PO coverage of a schedule — `pnl.coverage_of()`'s key.
    """
    out: dict = {}
    for pid, po in (STORE.get("purchases") or {}).items():
        if pid == exclude_po_id or (po.get("status") or DEFAULT_STATUS) == "Cancelled":
            continue
        for r in po.get("line_items") or []:
            lid = BQ._line_id(r.get("line_id"))
            if lid and not r.get("is_header"):
                out[lid] = out.get(lid, 0.0) + float(r.get("qty") or 0.0)
    return out


def _edit_sources(po: dict) -> list:
    """
    Every line the edit form can ADD, as `[{value, group, label, name, part_no,
    hsn, unit, rate, make, remaining, lid}]`. The order's own BOQ first (with
    the quantity still to order), then the BOQ items and the library.
    """
    out = []
    ordered = ordered_by_line()
    boq = (STORE.get("boqs") or {}).get(str(po.get("boq_id") or ""))
    if boq:
        lines = boq.get("line_items") or []
        parents = BQ.header_of(lines)
        for i, li in enumerate(lines):
            lid = BQ._line_id(li.get("line_id"))
            if not lid or li.get("is_header"):
                continue
            qty = li.get("total_qty")
            rem = (None if qty is None
                   else round(float(qty) - ordered.get(lid, 0.0), 4))
            name = BYP.boq_line_name(lines, i, parents)
            base = li.get("supply_base_rate")
            out.append({
                "value": f"{OWN_PREFIX}{lid}", "lid": lid,
                "group": f"BOQ {boq.get('ref') or ''} — this order's schedule",
                "label": (f"{BQ._item_no(li.get('item_no'))} · "
                          f"{' '.join(str(li.get('description') or '').split())[:90]}"
                          + (f" — {rem:g} {li.get('unit') or ''} left to order"
                             if rem is not None else "")),
                "name": str(li.get("description") or ""),
                "find": name,
                "part_no": BQ._item_no(li.get("item_no")),
                "hsn": str(li.get("supply_hsn") or ""),
                "unit": str(li.get("unit") or ""),
                "rate": None if base is None else round(float(base), 2),
                "make": BQ.make_from_remark(li.get("remark")),
                "remaining": rem,
            })
    else:
        for e in BYP.boq_entries():
            lid = e["value"].rsplit(":", 1)[-1]
            bid = e["value"][len(BYP.BOQ_PREFIX):].rsplit(":", 1)[0]
            src = next((li for li in ((STORE.get("boqs") or {}).get(bid) or {})
                        .get("line_items") or []
                        if BQ._line_id(li.get("line_id")) == lid), {})
            qty = src.get("total_qty")
            rem = (None if qty is None
                   else round(float(qty) - ordered.get(lid, 0.0), 4))
            out.append({"value": e["value"], "lid": "",
                        "group": "BOQ items",
                        "label": e["label"] + (f" — {rem:g} left to order on {e['boq_ref']}"
                                               if rem is not None else ""),
                        "name": e["name"], "find": e.get("find") or e["name"],
                        "part_no": "", "hsn": str(src.get("supply_hsn") or ""),
                        "unit": e.get("unit") or "", "rate": e["rate"],
                        "make": e["make"], "remaining": rem})
    for e in BYP.spec_entries():
        ident, _err = BYP.resolve(e["value"])
        ident = ident or {}
        out.append({"value": e["value"], "lid": "", "group": BYP.SPEC_GROUP,
                    "label": e["label"], "name": e["name"],
                    "find": e.get("find") or e["name"],
                    "part_no": str(ident.get("part_no") or ""),
                    "hsn": str(ident.get("hsn") or ""),
                    "unit": str(ident.get("unit") or ""), "rate": e["rate"],
                    "make": "", "remaining": None})
    return out


def _edit_row_html(*, k="", pick="", hdr=False, lid="", name="", part="",
                   make="", hsn="", qty="", unit="", rate="", disc="",
                   amount="", pic="") -> str:
    """
    One row of the full editor. Every row posts every list (`line_k`,
    `line_pick`, `line_hdr`, `line_name`, …) so the lists stay aligned by
    position; a specification heading posts its money boxes as hidden blanks.
    """
    hidden = (f'<input type="hidden" name="line_k" value="{P.esc(k)}"/>'
              f'<input type="hidden" name="line_pick" value="{P.esc(pick)}"/>'
              f'<input type="hidden" name="line_hdr" value="{"1" if hdr else ""}"/>')
    acts = ('<span class="ed-acts">'
            '<button type="button" class="btn-remove-line" title="Move up" '
            'onclick="edMove(this,-1)">&#8593;</button>'
            '<button type="button" class="btn-remove-line" title="Move down" '
            'onclick="edMove(this,1)">&#8595;</button>'
            '<button type="button" class="btn-remove-line" title="Remove this line" '
            'onclick="this.closest(\'.line-row\').remove(); recalc();">&#215;</button>'
            '</span>')
    if hdr:
        return f"""
        <div class="line-row ed-hdr" data-lid="{P.esc(lid)}">
          <span class="ed-item">{hidden}
            <input type="text" name="line_name" value="{P.esc(name)}"
                   maxlength="{LINE_NAME_MAX}" placeholder="Specification heading"/>
            <input type="text" name="line_part" value="{P.esc(part)}"
                   maxlength="{LINE_PART_MAX}" placeholder="Item no"/></span>
          <input type="hidden" name="line_make" value=""/>
          <input type="hidden" name="line_hsn" value=""/>
          <input type="hidden" name="line_qty" value=""/>
          <input type="hidden" name="line_unit" value=""/>
          <input type="hidden" name="line_rate" value=""/>
          <input type="hidden" name="line_discount" value=""/>
          <span class="ed-note">heading &middot; no quantity</span>
          {acts}
        </div>"""
    return f"""
        <div class="line-row" data-qty="{P.esc(qty)}">
          <span class="ed-item">{hidden}
            <input type="text" name="line_name" value="{P.esc(name)}" data-lid="{P.esc(lid)}"
                   title="{P.esc(name)}" oninput="this.title=this.value"
                   maxlength="{LINE_NAME_MAX}" placeholder="Description"/>
            <input type="text" name="line_part" value="{P.esc(part)}"
                   maxlength="{LINE_PART_MAX}" placeholder="Part / item no"/>{pic}</span>
          <input type="text" name="line_make" value="{P.esc(make)}"
                 maxlength="{BP.MAKE_MAX}" placeholder="Make"/>
          <input type="text" name="line_hsn" value="{P.esc(hsn)}"
                 maxlength="{HSN_MAX}" placeholder="HSN" inputmode="numeric"/>
          <input type="text" name="line_qty" value="{P.esc(qty)}" inputmode="decimal"
                 placeholder="Qty" oninput="recalc()"/>
          <input type="text" name="line_unit" value="{P.esc(unit)}"
                 maxlength="{LINE_UNIT_MAX}" placeholder="Unit"/>
          <input type="number" name="line_rate" value="{P.esc(rate)}"
                 min="0" step="0.01" placeholder="Rate" oninput="recalc()"/>
          <input type="number" name="line_discount" value="{P.esc(disc)}"
                 min="0" max="100" step="any" placeholder="0" oninput="recalc()"/>
          <span class="ln-amt">{amount or "&#8212;"}</span>
          {acts}
        </div>"""


def _qty_text(v) -> str:
    try:
        return f"{float(v):g}"
    except (TypeError, ValueError):
        return str(v or "")


def _edit_pic(row: dict, k, posted=None) -> str:
    """
    A stored line's picture select on the full editor (23 November 2026,
    §0 **eighty-eighth** block) — `lineimage.select_html()`, the Product
    Inquiry's own control, named by the line's STORED position
    (`line_image_<k>`) so it never shifts the positional lists. `""` — and
    the row byte-for-byte as before — when the item has nothing in the
    library and the line carries no picture. `posted` redraws a refused POST
    at the operator's choice.
    """
    probe = dict(row)
    if posted is not None:
        LI.apply_choice(probe, posted, row)
    return LI.select_html(probe, f"line_image_{k}",
                          style="font-size:.8rem;margin-top:.2rem;")


def _stored_edit_rows(po: dict) -> str:
    out = ""
    for k, row in enumerate(po.get("line_items") or []):
        lid = BQ._line_id(row.get("line_id")) or ""
        if row.get("is_header"):
            out += _edit_row_html(k=str(k), hdr=True, lid=lid,
                                  name=str(row.get("name") or ""),
                                  part=str(row.get("part_no") or ""))
            continue
        out += _edit_row_html(
            k=str(k), lid=lid, name=str(row.get("name") or ""),
            part=str(row.get("part_no") or ""), make=str(row.get("make") or ""),
            hsn=str(row.get("hsn") or ""), qty=_qty_text(row.get("qty")),
            unit=str(row.get("unit") or ""),
            rate=f"{float(row.get('price') or 0.0):.2f}",
            disc=(f"{float(row.get('discount_pct') or 0.0):g}"
                  if row.get("discount_pct") else ""),
            amount=_inr(row.get("total") or 0), pic=_edit_pic(row, k))
    return out


def _posted_edit_rows(form, po: dict = None) -> str:
    g = form.getlist
    stored = list((po or {}).get("line_items") or [])
    k, pick, hdr = g("line_k"), g("line_pick"), g("line_hdr")
    cols = {c: g(c) for c in ("line_name", "line_part", "line_make", "line_hsn",
                              "line_qty", "line_unit", "line_rate", "line_discount")}

    def at(seq, n):
        return seq[n] if n < len(seq) else ""
    out = ""
    for n in range(len(k)):
        pk = at(pick, n)
        lid = pk[len(OWN_PREFIX):] if pk.startswith(OWN_PREFIX) else ""
        out += _edit_row_html(
            k=at(k, n), pick=pk, hdr=bool(at(hdr, n)), lid=lid,
            name=at(cols["line_name"], n), part=at(cols["line_part"], n),
            make=at(cols["line_make"], n), hsn=at(cols["line_hsn"], n),
            qty=at(cols["line_qty"], n), unit=at(cols["line_unit"], n),
            rate=at(cols["line_rate"], n), disc=at(cols["line_discount"], n),
            pic=_posted_pic(form, at(k, n), stored))
    return out


def _posted_pic(form, raw_k, stored: list) -> str:
    raw_k = str(raw_k or "").strip()
    if not (raw_k.isdigit() and int(raw_k) < len(stored)):
        return ""
    row = stored[int(raw_k)]
    if row.get("is_header"):
        return ""
    field = f"line_image_{raw_k}"
    return _edit_pic(row, raw_k, form.get(field) if field in form else None)


def parse_edit_lines(form, po: dict) -> tuple:
    """
    `(line_items, error)` — the full editor's rows as the order's lines.

    * A row with `line_k` naming a stored line starts from THAT line, so the
      keys this form never shows (`line_id`, `src_*`, a picture, `depth`) are
      carried from the record and can never be forged by the browser.
    * A new row with `line_pick` is resolved on the server: `own:<line_id>`
      must be a material line of THIS order's BOQ (and carries `line_id` —
      ordered against it); `spec:` / `boq:` go through `buypick.resolve()` and
      carry `src_*` only. The browser's text is the line's text: every column
      is editable.
    * A schedule line may appear on an order ONCE — a second row for it is
      refused, naming the line, because the quantity is the place to change.
    """
    g = form.getlist
    ks, picks, hdrs = g("line_k"), g("line_pick"), g("line_hdr")
    names, parts, makes = g("line_name"), g("line_part"), g("line_make")
    hsns, qtys, units = g("line_hsn"), g("line_qty"), g("line_unit")
    rates, discs = g("line_rate"), g("line_discount")
    stored = list(po.get("line_items") or [])
    boq = (STORE.get("boqs") or {}).get(str(po.get("boq_id") or "")) or {}
    boq_lines = {BQ._line_id(li.get("line_id")): li
                 for li in boq.get("line_items") or [] if li.get("line_id")}

    def at(seq, n):
        return str(seq[n] if n < len(seq) else "").strip()

    items, seen_lid = [], {}
    for n in range(len(ks)):
        raw_k = at(ks, n)
        base = {}
        if raw_k.isdigit() and int(raw_k) < len(stored):
            base = dict(stored[int(raw_k)])
        else:
            pick = at(picks, n)
            if pick.startswith(OWN_PREFIX):
                lid = BQ._line_id(pick[len(OWN_PREFIX):])
                li = boq_lines.get(lid)
                if not li or li.get("is_header"):
                    return [], (f"Line {n + 1}: that line is not on BOQ "
                                f"{P.esc(po.get('boq_ref') or '')} any more. "
                                f"Remove it and pick again.")
                base = {"line_id": lid}
            elif pick:
                ident, err = BYP.resolve(pick)
                if err:
                    return [], f"Line {n + 1}: {P.esc(err)}"
                for key in ("name", "part_no", "hsn", "unit"):
                    ident.pop(key, None)
                base = dict(ident)
        name = at(names, n)
        if at(hdrs, n) == "1":
            if not name:
                continue
            base.update({"type": "item", "is_header": True, "name": name[:LINE_NAME_MAX],
                         "part_no": at(parts, n)[:LINE_PART_MAX], "hsn": "",
                         "qty": 0.0, "unit": "", "price": 0.0, "total": 0.0,
                         "depth": 0})
            for key in ("make", "discount_pct"):
                base.pop(key, None)
            items.append(base)
            continue
        if not name:
            if not any(at(c, n) for c in (qtys, rates, makes, hsns, parts)):
                continue      # an untouched blank row is not a mistake
            return [], f"Line {n + 1} has figures but no description."
        label = P.esc(name[:60])
        try:
            qty = float(at(qtys, n).replace(",", "") or "x")
        except ValueError:
            return [], (f"Line {n + 1} ({label}): the quantity must be a number "
                        f"greater than zero.")
        if qty <= 0:
            return [], f"Line {n + 1} ({label}): the quantity must be greater than zero."
        try:
            rate = P.parse_money(at(rates, n)) if at(rates, n) else 0.0
            float(at(rates, n).replace(",", "") or "0")
        except ValueError:
            return [], f"Line {n + 1} ({label}): the rate must be a number."
        if rate < 0:
            return [], f"Line {n + 1} ({label}): the rate cannot be negative."
        disc, disc_err = _parse_discount(at(discs, n), name)
        if disc_err:
            return [], disc_err
        hsn = at(hsns, n)
        if len(hsn) > HSN_MAX:
            return [], (f"Line {n + 1} ({label}): an HSN is at most {HSN_MAX} "
                        f"characters.")
        lid = BQ._line_id(base.get("line_id"))
        if lid:
            if lid in seen_lid:
                return [], (f"Line {n + 1} ({label}) is the same BOQ line as line "
                            f"{seen_lid[lid]} — it is already on this order. "
                            f"Change the quantity on line {seen_lid[lid]} instead "
                            f"of adding it twice.")
            seen_lid[lid] = n + 1
        make = at(makes, n)[:BP.MAKE_MAX]
        # `is_header: False` is the from-BOQ shape and absent is the create
        # form's; a line keeps whichever it had, and a new schedule line takes
        # the from-BOQ one.
        if "is_header" in base or lid:
            base["is_header"] = False
        base.update({
            "type": "item",
            "name": name[:LINE_NAME_MAX], "part_no": at(parts, n)[:LINE_PART_MAX],
            "hsn": hsn, "qty": qty, "unit": at(units, n)[:LINE_UNIT_MAX],
            "price": rate, "discount_pct": disc,
            "total": _line_total(rate, qty, disc), "depth": 0,
        })
        if make:
            base["make"] = make
        else:
            base.pop("make", None)
        # The picture select (§0 eighty-eighth block) — only on a STORED line,
        # named by its stored position. `apply_choice()` accepts only an id
        # the library offers this item or the one the line already carries.
        field = f"line_image_{raw_k}"
        if raw_k.isdigit() and field in form:
            LI.apply_choice(base, form.get(field), base)
        items.append(base)
    return items, ""


def _record_reprice_by_k(po: dict, before: dict, form, note: str) -> list:
    """
    `_record_reprice()` keyed on the STORED POSITION a row came from (`line_k`)
    rather than on its place in the list — lines can now be added, removed and
    moved, so "the third row" is no longer the same line before and after.
    A line removed or added is not a reprice; it goes on the edit log.
    """
    moved = []
    saved = list(po.get("line_items") or [])
    origin = po.pop("_k_origin", [])
    for row, k in zip(saved, origin):
        if k is None or row.get("is_header") or k not in before:
            continue
        name, part_no, old_rate, old_disc = before[k]
        new_rate = round(float(row.get("price") or 0.0), 2)
        new_disc = round(float(row.get("discount_pct") or 0.0), 4)
        if (round(old_rate, 2), round(old_disc, 4)) == (new_rate, new_disc):
            continue
        moved.append({"name": name, "part_no": part_no,
                      "rate_from": round(old_rate, 2), "rate_to": new_rate,
                      "disc_from": round(old_disc, 4), "disc_to": new_disc})
    if moved:
        po.setdefault("reprice_log", []).append({
            "at": _now(), "by": _repricer(),
            "status": po.get("status") or DEFAULT_STATUS,
            "note": note, "lines": moved})
    return moved


def _k_origin(form, items: list) -> list:
    """
    For each saved line, the stored index it started from (or None) — the
    posted rows in order with the ones `parse_edit_lines()` dropped (an empty
    heading, an untouched blank row) left out by the same tests.
    """
    g = form.getlist
    ks, names = g("line_k"), g("line_name")

    def at(seq, n):
        return str(seq[n] if n < len(seq) else "").strip()
    out = []
    for n in range(len(ks)):
        if not at(names, n):
            continue
        k = at(ks, n)
        out.append(int(k) if k.isdigit() else None)
    return out[:len(items)]


@purchase_bp.route("/edit/<id>", methods=["GET", "POST"])
def edit_purchase_rates(id: str, imported: dict = None):
    """
    Edit a purchase order — every field and every line (2 November 2026; see
    the FULL EDIT section above). The endpoint keeps its old name because the
    route registry, the document-number grant and every link name it; it is no
    longer only a reprice.

    Gated by `can_edit_rates()` (Cancelled is locked — lock 4) and
    `approval.can_modify()` (an APPROVED order is a decision taken) on both
    verbs. `imported` is Import from Excel's seam (CLAUDE.md, the six create
    routes' rule, extended here): the sheet's rows arrive as the extra-parts
    repeater's posted shape and are appended after the order's own extra
    parts; Flask never passes it and the POST never reads it.
    """
    import auth as _AUTH
    import editlog as EL

    po = STORE["purchases"].get(id)
    if not po:
        return redirect(url_for("purchase.list_purchases",
                                msg="Purchase order not found.", type="error"))

    allowed, why = can_edit_rates(po)
    if not allowed:
        return redirect(url_for("purchase.view_purchase", id=id,
                                msg=why, type="error"))
    may, why_not = approval.can_modify("purchase", po)
    if not may:
        return redirect(url_for("purchase.view_purchase", id=id,
                                msg=why_not, type="error"))

    f = request.form
    error = ""
    status_now = po.get("status") or DEFAULT_STATUS
    # The number on EDIT, forward only, at every status but Cancelled (the
    # 2 November definition — an edit route types a number too). After the
    # order left Draft the change is on the edit log like any other.
    may_number = _may_set_number()
    full = request.method == "POST" and "line_k" in f

    if request.method == "POST" and not full:
        return _legacy_reprice_post(po, id, may_number)

    if full:
        before = {k: v for k, v in po.items() if k != EL.FIELD}
        before_lines = [dict(r) for r in po.get("line_items") or []]
        before_k = {k: (str(r.get("name") or ""), str(r.get("part_no") or ""),
                        float(r.get("price") or 0.0), float(r.get("discount_pct") or 0.0))
                    for k, r in enumerate(po.get("line_items") or [])
                    if not r.get("is_header")}
        ref_was = str(po.get("ref") or "")

        po_date = (f.get("date") or "").strip()
        vendor_fields, vendor_err = _vendor_from(f)
        qid = (f.get("quotation_id") or "").strip()
        tax_type = (f.get("tax_type") or po.get("tax_type") or "exempt").strip()
        cgst = P.parse_money(f.get("cgst_rate"))
        igst = P.parse_money(f.get("igst_rate"))
        items, line_err = parse_edit_lines(f, po)
        charges, charge_err = _parse_charges(f)
        extra_lines, extra_err = _parse_extra_lines(f)
        _np = (f.get("project_id") or "").strip()

        if not po_date:
            error = "Purchase order date is required."
        elif vendor_err:
            error = vendor_err
        elif tax_type not in ("cgst_sgst", "igst", "exempt"):
            error = "Invalid tax type."
        elif qid and qid not in STORE["quotations"]:
            error = "That quotation no longer exists. Leave the job blank for a stock order."
        elif _np and _np not in (STORE.get("projects") or {}) and not po.get("boq_id"):
            error = "That project no longer exists. Pick another, or none."
        elif line_err:
            error = line_err
        elif extra_err:
            error = extra_err
        elif charge_err:
            error = charge_err
        elif not any(not r.get("is_header") for r in items) and not extra_lines:
            error = NO_LINES_ERROR

        fy_now = P.fy_of(po_date) if po_date else (po.get("fy") or "")
        own_seq = DN.ordinal_of(ref_was)
        seq_now = own_seq
        if not error:
            # A date moved into another financial year keeps its number only
            # if the series there allows it — the same forward-only rule.
            same_fy = fy_now == (po.get("fy") or P.fy_of(po.get("date")))
            default_seq = own_seq if same_fy else SER.next_seq("PO", fy_now)
            seq_now, num_err = DN.validate(DN.PO, fy_now, f.get("doc_no_seq"),
                                           default_seq, may_number)
            error = num_err

        if not error:
            origin = _k_origin(f, items)
            po.update({"date": po_date, "fy": fy_now, **vendor_fields})
            q = STORE["quotations"].get(qid) or {}
            po["quotation_id"] = qid
            po["quotation_ref"] = q.get("ref", "")
            if not po.get("boq_id") and "project_id" in f:
                po["project_id"] = _np
                po["project_name"] = _project_name_of(_np)
            for key in ("delivery_date", "payment_terms", "delivery_terms",
                        "dispatch_through", "incoterms", "delivery_to", "notes"):
                if key in f:
                    po[key] = (f.get(key) or "").strip()
            # The Deliver-to picker (18 Nov 2026). Only from a form that has
            # it, and an order written before it gains the key only when an
            # address is actually picked — a plain re-save adds nothing.
            if "delivery_to" in f and DELIVER_TO_ID in f:
                picked = _deliver_to_id_from(f, before.get(DELIVER_TO_ID) or "")
                if picked or DELIVER_TO_ID in po:
                    po[DELIVER_TO_ID] = picked
            po["line_items"] = items
            po["charges"] = charges
            po["extra_lines"] = extra_lines
            po["tax_type"] = tax_type
            round_on = RO.form_choice(f, legacy=RO.is_on(po, True))
            (subtotal, taxable_value, tax_info,
             grand, total_qty) = _totals_of(items, tax_type, cgst, igst,
                                            charges, extra_lines, round_on)
            po["subtotal"] = subtotal
            po["taxable_value"] = taxable_value
            po["tax_info"] = tax_info
            po["grand_total"] = grand
            po["round_off"] = _round_off_of(taxable_value, tax_info, charges, grand)
            if RO.FIELD in po or f.get(RO.MARK) is not None:
                po[RO.FIELD] = round_on
            po["total_qty"] = total_qty
            if seq_now != own_seq or fy_now != (before.get("fy") or ""):
                ref_now = _ref_for(po_date, seq_now)
                if ref_now != ref_was:
                    po["ref"] = ref_now
                    DN.note_used(DN.PO, fy_now, seq_now)
                    DN.record_override(po, ref_was, ref_now, _actor_id())
                    _log(po, f"Purchase order number changed from "
                             f"{P.esc(ref_was)} to {P.esc(ref_now)}.")

            note = (f.get("note") or "").strip()
            po["_k_origin"] = origin
            moved = _record_reprice_by_k(po, before_k, f, note)
            changes = (EL.diff(before, po, PO_EDIT_FIELDS)
                       + EL.line_diff(before_lines, po.get("line_items") or [])
                       + EL.line_diff([dict(r, name=r.get("description"), price=r.get("rate"))
                                       for r in before.get("extra_lines") or []],
                                      [dict(r, name=r.get("description"), price=r.get("rate"))
                                       for r in extra_lines]))
            charge_was = [(c.get("label"), c.get("amount")) for c in before.get("charges") or []]
            if charge_was != [(c.get("label"), c.get("amount")) for c in charges]:
                changes.append(("Charges", "; ".join(f"{a}: {b}" for a, b in charge_was),
                                "; ".join(f"{c.get('label')}: {c.get('amount')}"
                                          for c in charges)))
            if not changes and not moved:
                return redirect(url_for("purchase.view_purchase", id=id,
                                        msg="Nothing changed, so nothing was recorded.",
                                        type="success"))
            # Draft edits are not logged (the 2 Nov definition); once the
            # order has gone out every change is, with the band on screen.
            if status_now != "Draft":
                EL.record(po, changes,
                          str((_AUTH.current_user() or {}).get("id") or ""))
            n = len(changes)
            _log(po, note or (f"Order edited: {n} change{'' if n == 1 else 's'}"
                              f" &middot; value &#8377;{float(before.get('grand_total') or 0):,.0f}"
                              f" &#8594; &#8377;{grand:,.0f}."))
            msg = "Purchase order updated."
            if moved:
                msg += (f" Rates updated on {len(moved)} "
                        f"line{'' if len(moved) == 1 else 's'}.")
            if q:
                P.log_event(q, f"Purchase order {po['ref']} edited.")
            return redirect(url_for("purchase.view_purchase", id=id,
                                    msg=msg, type="success"))

    return _edit_form_page(po, id, error=error, may_number=may_number,
                           imported=imported)


def _edit_form_page(po: dict, id: str, *, error: str = "", may_number: bool,
                    imported: dict = None) -> str:
    """The full edit form: the create form's sections, prefilled from `po`."""
    f = request.form
    is_post = request.method == "POST"
    status_now = po.get("status") or DEFAULT_STATUS

    def _v(name, stored):
        return (f.get(name) or "").strip() if is_post else str(stored or "")

    tax_info = po.get("tax_info") or {}
    v_date = _v("date", po.get("date"))
    v_vendor = _v("vendor_id", po.get("vendor_id"))
    v_qid = _v("quotation_id", po.get("quotation_id"))
    v_tax = _v("tax_type", po.get("tax_type") or "exempt")
    v_cgst = _v("cgst_rate", f"{float(tax_info.get('cgst_rate') or 9):g}")
    v_igst = _v("igst_rate", f"{float(tax_info.get('igst_rate') or 18):g}")

    if is_post:
        rows_html = _posted_edit_rows(f, po)
        charge_section = _charge_section_html(
            charges_of(po), f.getlist("charge_label"), f.getlist("charge_amount"), f)
        extra_section = _extra_section_html(extra_lines_of(po), posted=f)
    else:
        rows_html = _stored_edit_rows(po)
        charge_section = _charge_section_html(charges_of(po))
        if imported:
            # The order's own extra parts, then the sheet's rows after them.
            from werkzeug.datastructures import MultiDict
            md = MultiDict()
            for r in extra_lines_of(po):
                md.add("extra_desc", r.get("description") or "")
                md.add("extra_unit", r.get("unit") or "")
                md.add("extra_qty", _qty_text(r.get("qty")))
                md.add("extra_rate", "" if r.get("rate_is_assumed")
                       else f"{float(r.get('rate') or 0):.2f}")
                md.add("extra_discount", f"{float(r.get('discount_pct') or 0):g}"
                       if r.get("discount_pct") else "")
                md.add("extra_hsn", r.get("hsn") or "")
                md.add("extra_make", r.get("make") or "")
                md.add("extra_image", LI.valid_id(r.get("image")))
            src = imported.get("extra")
            for key in ("extra_desc", "extra_unit", "extra_qty", "extra_rate",
                        "extra_discount", "extra_hsn", "extra_make"):
                for val in src.getlist(key):
                    md.add(key, val)
            for _ in src.getlist("extra_desc"):
                md.add("extra_image", "")
            extra_section = _extra_section_html([], posted=md)
        else:
            extra_section = _extra_section_html(extra_lines_of(po))
    banner_html = (imported or {}).get("banner_html") or ""

    if status_now == "Draft":
        sent_note = (f"This order is a <b>Draft</b> &mdash; it has not been "
                     f"sent to {P.esc(_vendor_of(po))} yet, so every field and "
                     f"every line is still ours to change.")
    else:
        sent_note = (f"This order is <b>{P.esc(status_now)}</b> and "
                     f"{P.esc(_vendor_of(po))} has been sent it. Every field "
                     f"and every line can still be corrected &mdash; but the "
                     f"vendor is holding the figures you are about to change, "
                     f"so tell them.")

    tax_note = "no tax on this order"
    if po.get("tax_type") == "cgst_sgst":
        tax_note = (f"CGST {float(tax_info.get('cgst_rate') or 0):g}% + "
                    f"SGST {float(tax_info.get('sgst_rate') or 0):g}%")
    elif po.get("tax_type") == "igst":
        tax_note = f"IGST {float(tax_info.get('igst_rate') or 0):g}%"

    sources = _edit_sources(po)
    groups: dict = {}
    for e in sources:
        groups.setdefault(e["group"], []).append(e)
    src_opts = '<option value="">&#8212; pick an item to add &#8212;</option>'
    for gname, entries in groups.items():
        src_opts += f'<optgroup label="{P.esc(gname)}">'
        for e in entries:
            src_opts += (f'<option value="{P.esc(e["value"])}" '
                         f'data-s="{P.esc(str(e.get("find") or e["label"]).lower())}" '
                         f'title="{P.esc(e["name"])}">{P.esc(e["label"])}</option>')
        src_opts += "</optgroup>"
    src_map = P.json_for_script({e["value"]: {
        "name": e["name"], "part_no": e["part_no"], "hsn": e["hsn"],
        "unit": e["unit"], "rate": e["rate"], "make": e["make"],
        "remaining": e["remaining"], "lid": e["lid"]} for e in sources})

    q_opts = '<option value="">&#8212; none / stock purchase &#8212;</option>'
    for qid_, q_ in sorted(STORE["quotations"].items(),
                           key=lambda kv: DN.ref_sort_key(kv[1].get("ref")), reverse=True):
        sel = " selected" if qid_ == v_qid else ""
        q_opts += (f'<option value="{P.esc(qid_)}"{sel}>{P.esc(q_.get("ref"))} '
                   f'&middot; {P.esc(q_.get("account_name") or "unnamed")}</option>')

    number_html = DN.number_field(DN.PO, str(po.get("ref") or ""),
                                  may_override=may_number,
                                  typed=(f.get("doc_no_seq") if is_post else ""))
    round_box = RO.checkbox_html(RO.form_choice(f, legacy=RO.is_on(po, True))
                                 if is_post else RO.is_on(po, True))
    import_link = url_for("docimport.upload_purchase", po=id)

    template = f"""<!DOCTYPE html><html lang="en">
    <head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
    <title>{B.page_title("Edit " + str(po.get('ref')))}</title>{B.HEAD_ICON}
    {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{PURCHASE_STYLES}{MAKE_FORM_STYLES}{REPRICE_HSN_STYLES}{EDIT_FORM_STYLES}{DN.NUMBER_STYLES}</head>
    <body>{_nav()}
    <main>
      <div class="page-top">
        <h1>Edit <span>{P.esc(po.get('ref'))}</span></h1>
        <div style="display:flex;gap:.7rem;">
          <a href="{import_link}" class="btn btn-ghost">&#128229; Import parts from Excel</a>
          <a href="{url_for("purchase.view_purchase", id=id)}" class="btn btn-ghost">&#8592; Back to the order</a>
        </div>
      </div>

      {_alert(error, "error")}{banner_html}

      <div class="buy-note">
        {sent_note}
        <div class="bn-sub">The vendor, the dates, the terms, the tax and
          <b>every line</b> &mdash; description, part no, make, the full
          eight-digit <b>HSN</b>, quantity, unit, rate and discount; add a line
          from the BOQ, the Specification library or as free text; remove one;
          move one. <b>Every change is recorded</b>: a rate that moves on a
          line prints in the rate-change table under the order, and once the
          order has left Draft every other change is logged on screen
          (who, when, before &rarr; after). The printed order carries no mark.</div>
      </div>

      <form method="POST" action="{url_for("purchase.edit_purchase_rates", id=id)}">
        <div class="form-section">
          <div class="section-title">Order</div>
          <div class="fg3">
            <div class="form-group">
              <label for="doc_no_seq">Purchase Order No.</label>
              {number_html}
            </div>
            <div class="form-group">
              <label for="date">PO Date *</label>
              <input type="date" id="date" name="date" value="{P.esc(v_date)}" required/>
            </div>
            {_vendor_field(v_vendor)}
            <div class="form-group">
              <label for="quotation_id">For Job <span style="font-weight:500;text-transform:none;">(optional)</span></label>
              <select id="quotation_id" name="quotation_id">{q_opts}</select>
            </div>
            <div class="form-group">
              <label for="vendor_ref">Vendor's Offer / Quote Ref</label>
              <input type="text" id="vendor_ref" name="vendor_ref" value="{P.esc(_v('vendor_ref', po.get('vendor_ref')))}"/>
            </div>
            <div class="form-group">
              <label for="delivery_date">Wanted By</label>
              <input type="date" id="delivery_date" name="delivery_date" value="{P.esc(_v('delivery_date', po.get('delivery_date')))}"/>
            </div>
          </div>
          {_edit_project_field(po)}
        </div>

        <div class="form-section rp-hsn">
          <div class="section-title">What we pay</div>
          <div class="po-ed">
          <div class="line-head">
            <span>Item</span><span>Make</span><span>HSN</span><span>Qty</span><span>Unit</span><span>Rate (&#8377;)</span>
            <span>Disc %</span>
            <span style="text-align:right;">Amount</span><span></span>
          </div>
          <div id="lines">{rows_html}</div>
          </div>
          <div class="ed-add">
            <select id="ed-src" aria-label="Item to add"{IF.ATTR}>{src_opts}</select>
            <button type="button" class="btn btn-ghost" onclick="edAddPick()">+ Add picked item</button>
            <button type="button" class="btn btn-ghost" onclick="edAddBlank()">+ Add free-text line</button>
          </div>
          <div class="po-total-strip">
            <span>Order Value as it stands
              <b>&#8377; {float(po.get('grand_total') or 0.0):,.0f}</b></span>
          </div>
        </div>

        {extra_section}

        {charge_section}

        <div class="form-section">
          <div class="section-title">Tax the vendor will charge us</div>
          <div class="fg3">
            <div class="form-group">
              <label for="tax_type">Tax Type</label>
              <select id="tax_type" name="tax_type">
                <option value="cgst_sgst"{" selected" if v_tax == "cgst_sgst" else ""}>CGST + SGST (intra-state)</option>
                <option value="igst"{" selected" if v_tax == "igst" else ""}>IGST (inter-state)</option>
                <option value="exempt"{" selected" if v_tax == "exempt" else ""}>Exempt / Nil</option>
              </select>
            </div>
            <div class="form-group">
              <label for="cgst_rate">CGST % <span style="font-weight:500;text-transform:none;">(SGST matches)</span></label>
              <input type="number" id="cgst_rate" name="cgst_rate" value="{P.esc(v_cgst)}" min="0" step="any"/>
            </div>
            <div class="form-group">
              <label for="igst_rate">IGST %</label>
              <input type="number" id="igst_rate" name="igst_rate" value="{P.esc(v_igst)}" min="0" step="any"/>
            </div>
          </div>
          <p class="field-hint">As raised: {P.esc(tax_note)}.</p>
          {round_box}
        </div>

        <div class="form-section">
          <div class="section-title">Terms &amp; delivery</div>
          <div class="fg2">
            <div class="form-group">
              <label for="payment_terms">Payment Terms</label>
              {_sel_opts("payment_terms", _PAY_TERMS, po.get("payment_terms") or _PAY_TERMS[0], _v("payment_terms", po.get("payment_terms")))}
            </div>
            <div class="form-group">
              <label for="delivery_terms">Terms of Delivery</label>
              {_sel_opts("delivery_terms", _DEL_TERMS, po.get("delivery_terms") or _DEL_TERMS[0], _v("delivery_terms", po.get("delivery_terms")))}
            </div>
            <div class="form-group">
              <label for="dispatch_through">Dispatch Through</label>
              {_sel_opts("dispatch_through", _DISPATCH, po.get("dispatch_through") or _DISPATCH[0], _v("dispatch_through", po.get("dispatch_through")))}
            </div>
            <div class="form-group">
              <label for="incoterms">Incoterms</label>
              {_sel_opts("incoterms", _INCOTERMS, po.get("incoterms") or _INCOTERMS[0], _v("incoterms", po.get("incoterms")))}
            </div>
            <div class="form-group span2">
              <label for="delivery_to">Deliver To</label>
              {_deliver_to_picker(f.get(DELIVER_TO_ID) if is_post else (po.get(DELIVER_TO_ID) or _deliver_to_match(po.get("delivery_to"))))}
              <textarea id="delivery_to" name="delivery_to" rows="3">{P.esc(_v("delivery_to", po.get("delivery_to")))}</textarea>
            </div>
            <div class="form-group span2">
              <label for="notes">Note on the order</label>
              <input type="text" id="notes" name="notes" value="{P.esc(_v("notes", po.get("notes")))}"/>
            </div>
          </div>
        </div>

        <div class="form-section">
          <div class="section-title">Why</div>
          <div class="form-group">
            <label for="note">Note <span style="font-weight:500;text-transform:none;">(optional)</span></label>
            <input type="text" id="note" name="note"
                   placeholder="e.g. revised after Sanghvi's second quote"/>
            <span class="field-hint">Goes on the order's history. Left blank, the
              history records the old and new order value.</span>
          </div>
        </div>

        <div style="display:flex;gap:.7rem;flex-wrap:wrap;margin-top:1.2rem;">
          <button type="submit" class="btn">Save changes</button>
          <a href="{url_for("purchase.view_purchase", id=id)}" class="btn btn-ghost">Cancel</a>
        </div>
      </form>

      {_po_form_script_html()}
      {IF.assets()}

      <script>
        var EDSRC = {src_map};
        /* The blank row, as a string rather than a <template>: a template's
           inputs would be counted as rows by anything reading the page. */
        var ED_TPL = {P.json_for_script(_edit_row_html(k=""))};

        function edRow(el) {{ return el.closest('.line-row'); }}
        function edMove(btn, dir) {{
          var row = edRow(btn), box = document.getElementById('lines');
          if (dir < 0 && row.previousElementSibling) {{
            box.insertBefore(row, row.previousElementSibling);
          }} else if (dir > 0 && row.nextElementSibling) {{
            box.insertBefore(row.nextElementSibling, row);
          }}
        }}
        function edNewRow() {{
          var box = document.getElementById('lines');
          box.insertAdjacentHTML('beforeend', ED_TPL);
          return box.lastElementChild;
        }}
        function edAddBlank() {{
          var row = edNewRow();
          row.querySelector('input[name="line_name"]').focus();
          recalc();
        }}
        /* A schedule line goes on an order ONCE. Picking one that is already
           here does not add it: it points at the row's quantity instead (the
           server refuses a second row for it as well). */
        function edAddPick() {{
          var sel = document.getElementById('ed-src');
          var v = sel.value, e = EDSRC[v];
          if (!v || !e) return;
          if (e.lid) {{
            var have = document.querySelector('#lines input[name="line_name"][data-lid="' + e.lid + '"]');
            if (have) {{
              var q = edRow(have).querySelector('input[name="line_qty"]');
              alert('That BOQ line is already on this order. Change its quantity on its row instead.');
              if (q) {{ q.focus(); q.select(); }}
              return;
            }}
          }}
          var row = edNewRow();
          row.querySelector('input[name="line_pick"]').value = v;
          var nm = row.querySelector('input[name="line_name"]');
          nm.value = e.name || ''; nm.title = nm.value; nm.setAttribute('data-lid', e.lid || '');
          row.querySelector('input[name="line_part"]').value = e.part_no || '';
          row.querySelector('input[name="line_hsn"]').value = e.hsn || '';
          row.querySelector('input[name="line_unit"]').value = e.unit || '';
          row.querySelector('input[name="line_make"]').value = e.make || '';
          if (e.rate !== null && e.rate !== undefined) {{
            row.querySelector('input[name="line_rate"]').value = Number(e.rate).toFixed(2);
          }}
          if (e.remaining !== null && e.remaining !== undefined && e.remaining > 0) {{
            row.querySelector('input[name="line_qty"]').value = e.remaining;
          }}
          sel.value = '';
          if (window.itemFind) {{ itemFind.sync(sel); }}
          recalc();
        }}
        function recalc() {{
          document.querySelectorAll('#lines .line-row').forEach(function (row) {{
            var qEl = row.querySelector('input[name="line_qty"]');
            var rEl = row.querySelector('input[name="line_rate"]');
            if (!qEl || !rEl || qEl.type === 'hidden') return;
            var q = parseFloat(qEl.value) || 0;
            var r = parseFloat(rEl.value) || 0;
            var dEl = row.querySelector('input[name="line_discount"]');
            showAmt(row.querySelector('.ln-amt'),
                    lineAmt(q, r, dEl ? (parseFloat(dEl.value) || 0) : 0));
          }});
          xlAmounts();
        }}
        recalc();
      </script>

      <footer><p>{B.COMPANY_NAME} &middot; {B.APP_SUBTITLE} &middot; purchase order</p></footer>
    </main></body></html>"""
    return _page(template)


# The full editor's item grid (2 Nov 2026): nine tracks — the item (its
# description over its part no), make, an HSN track wide enough for all EIGHT
# digits (the reprice form's 90px track cut the last two off), qty, unit,
# rate, discount, amount, and the move/remove buttons. Scoped to `.po-ed`,
# which only `/purchase/edit` draws, so every printed page is byte-identical.
#
# ⚠ Retuned 1 Dec 2026: measured in Chrome at 1920px the row is 989px (main's
# 1100px cap, so 1366px gives the same card) and the old tracks asked for
# 1067px, pushing the buttons out of the card; and the HSN header track (11ch
# of the header font, 89px) was narrower than the HSN boxes (min-width:10ch
# of the mono font, 120px rendered), so header and rows did not line up.
# Now ONE track list, `EDIT_GRID_TRACKS`, for `.line-head`, `.line-row` and
# the extra-parts `.xl-head` / `.xl-row`; every track but the item is a px
# width; the boxes take compact side padding and `min-width:0` so no box is
# wider than its track; the three buttons are a fixed 26px each. Minimum row:
# 13rem + 664px of tracks + 8 gaps of .55rem = 942.4px, 46.6px inside 989px.
# HSN: 8 digits x 0.61 x 14.08px + 2 x 7.2px padding + 3px border = 86.1px
# in a 96px track. `tests/test_purchase_edit_grid_fit.py` pins all of it.
EDIT_GRID_TRACKS = "minmax(13rem,1fr) 96px 96px 64px 64px 100px 60px 100px 84px"
EDIT_FORM_STYLES = """
<style>
  .rp-hsn .po-ed .line-row, .rp-hsn .po-ed .line-head {
    grid-template-columns:""" + EDIT_GRID_TRACKS + """;
  }
  .po-ed input[name="line_hsn"], .xl-row input[name="extra_hsn"] {
    font-family:'SFMono-Regular',Consolas,monospace;
  }
  .xl-head, .xl-row {
    grid-template-columns:""" + EDIT_GRID_TRACKS + """;
  }
  .po-ed .line-row > input, .xl-row > input, .xl-row > select {
    min-width:0; padding-left:.45rem; padding-right:.45rem;
  }
  .po-ed .ed-acts .btn-remove-line { width:26px; padding-left:0; padding-right:0;
                                     text-align:center; }
  .po-ed .ed-item { display:flex; flex-direction:column; gap:.25rem; min-width:0; }
  .po-ed .ed-acts { display:flex; gap:.15rem; }
  .po-ed .ed-hdr { background:#f5f7fa; }
  .po-ed .ed-note { font-size:.75rem; color:var(--muted); grid-column:span 7; }
  .ed-add { display:flex; gap:.5rem; flex-wrap:wrap; align-items:center; margin:.6rem 0; }
  .ed-add select { max-width:34rem; }
  @media (max-width:640px){
    .rp-hsn .po-ed .line-row, .rp-hsn .po-ed .line-head { grid-template-columns:1fr 70px 110px; }
    .xl-row { grid-template-columns:1fr 70px 90px; }
  }
</style>
"""


def _legacy_reprice_post(po: dict, id: str, may_number: bool):
    """
    The reprice screen's own POST, kept for a tab opened before 2 November
    2026 (it posts no `line_k`). Exactly the body `edit_purchase_rates()` had:
    rates, discounts, makes, HSNs, extra parts, charges, the tick, the
    project and — while a Draft — the number.
    """
    number_editable = (po.get("status") or DEFAULT_STATUS) == "Draft"
    may_number = number_editable and may_number
    before = float(po.get("grand_total") or 0.0)
    was = [(str(r.get("name") or ""), str(r.get("part_no") or ""),
            float(r.get("price") or 0.0), float(r.get("discount_pct") or 0.0))
           for _i, r in _priced_rows(po)]
    extra_was = extra_lines_of(po)
    make_was = [str(r.get("make") or "") for _i, r in _priced_rows(po)]
    hsn_was = [str(r.get("hsn") or "") for _i, r in _priced_rows(po)]
    ref_was = str(po.get("ref") or "")
    default_seq = DN.ordinal_of(ref_was)
    seq_now, num_err = DN.validate(
        DN.PO, po.get("fy") or P.fy_of(po.get("date")),
        request.form.get("doc_no_seq"), default_seq, may_number)
    _np = (request.form.get("project_id") or "").strip()
    proj_err = ("That project no longer exists. Pick another, or none."
                if _np and _np not in (STORE.get("projects") or {})
                and not po.get("boq_id") else "")
    error = num_err or proj_err or _reprice(po, request.form)
    if not error and "project_id" in request.form and not po.get("boq_id"):
        new_pid = (request.form.get("project_id") or "").strip()
        old_pid = str(po.get("project_id") or "").strip()
        if new_pid != old_pid:
            po["project_id"] = new_pid
            po["project_name"] = _project_name_of(new_pid)
            _log(po, (f"Filed under project {P.esc(po['project_name'])}."
                      if new_pid else "Removed from its project."))
    if not error and seq_now != default_seq:
        ref_now = _ref_for(po.get("date"), seq_now)
        po["ref"] = ref_now
        DN.note_used(DN.PO, po.get("fy") or P.fy_of(po.get("date")), seq_now)
        DN.record_override(po, ref_was, ref_now, _actor_id())
        _log(po, f"Purchase order number changed by hand from "
                 f"{P.esc(ref_was)} to {P.esc(ref_now)}.")
    if error:
        return _edit_form_page(po, id, error=error, may_number=_may_set_number())
    after = float(po.get("grand_total") or 0.0)
    note = (request.form.get("note") or "").strip()
    moved = _record_reprice(po, was, note)
    extra_moved = extra_lines_of(po) != extra_was
    makes_moved = sum(1 for a, (_i, r) in zip(make_was, _priced_rows(po))
                      if a != str(r.get("make") or ""))
    hsns_moved = sum(1 for a, (_i, r) in zip(hsn_was, _priced_rows(po))
                     if a != str(r.get("hsn") or ""))
    if moved:
        n = len(moved)
        _log(po, note or (f"Repriced {n} line{'' if n == 1 else 's'}: "
                          f"order value &#8377;{before:,.0f} "
                          f"&#8594; &#8377;{after:,.0f}."))
        msg = f"Rates updated on {n} line{'' if n == 1 else 's'}."
        if extra_moved:
            msg += " Extra parts updated."
        if makes_moved:
            msg += " Make updated."
    elif makes_moved and not extra_moved:
        k = makes_moved
        _log(po, note or f"Make updated on {k} line{'' if k == 1 else 's'}.")
        msg = f"Make updated on {k} line{'' if k == 1 else 's'}."
    elif extra_moved:
        _log(po, note or (f"Extra parts updated: order value "
                          f"&#8377;{before:,.0f} "
                          f"&#8594; &#8377;{after:,.0f}."))
        msg = "Extra parts updated."
        if makes_moved:
            msg += " Make updated."
    else:
        msg = "Nothing changed, so nothing was recorded."
    if hsns_moved:
        k = hsns_moved
        hsn_msg = f"HSN updated on {k} line{'' if k == 1 else 's'}."
        _log(po, hsn_msg)
        for a, (_i, r) in zip(hsn_was, _priced_rows(po)):
            now = str(r.get("hsn") or "")
            if a != now:
                HF._log(po, HF.entry("", r.get("part_no") or "",
                                     str(r.get("name") or ""),
                                     str(r.get("name") or ""), r),
                        now, _actor_id())
        msg = (hsn_msg if msg.startswith("Nothing changed")
               else f"{msg} {hsn_msg}")
    return redirect(url_for("purchase.view_purchase", id=id,
                            msg=msg, type="success"))


def pictures_allowed(po: dict) -> tuple:
    """
    `(allowed, reason)` for changing the pictures on an order.

    **The reprice route's two refusals, in its order, and nothing else** — a
    picture is part of what goes to the vendor, so it is changed under the
    same rules as the rate beside it: never on a Cancelled order
    (`can_edit_rates()`), never on an APPROVED one while the ladder is on
    (`approval.can_modify()`). One predicate, read by the route and by the
    action bar, so the button and the refusal cannot disagree.
    """
    allowed, why = can_edit_rates(po)
    if not allowed:
        return False, why.replace("cannot be repriced", "cannot have its pictures changed")
    return approval.can_modify("purchase", po)


def _picture_entries(po: dict) -> list:
    """
    Every line of the order that can carry a picture, numbered as the printed
    sheet numbers them: item rows first (a specification header takes no
    number and no picture), then the extra parts, continuing the count.
    """
    out, sno = [], 0
    for n, r in enumerate(po.get("line_items") or []):
        if r.get("is_header"):
            continue
        sno += 1
        out.append(LI.entry(f"li:{n}", sno, r.get("part_no"), r.get("name"), r))
    for n, r in enumerate(extra_lines_of(po)):
        sno += 1
        out.append(LI.entry(f"xl:{n}", sno, "", r.get("description"), r))
    return out


@purchase_bp.route("/pictures/<id>", methods=["GET", "POST"])
def pictures(id: str):
    """
    The picture beside each line of a purchase order (21 October 2026).

    `purchase.create`, the reprice route's permission, and refused on both
    verbs by `pictures_allowed()`. **Only the picture is written** — no rate,
    quantity or line moves here — and each change goes on the order's own
    status history, because it changes what the vendor is sent. One upload
    per request (`lineimage.py` says why).

    An extra part's picture rides through a later reprice on its row's hidden
    `extra_image` box; an item row is repriced in place and keeps its own.
    """
    po = STORE["purchases"].get(id)
    if not po:
        return redirect(url_for("purchase.list_purchases",
                                msg="Purchase order not found.", type="error"))
    allowed, why = pictures_allowed(po)
    if not allowed:
        return redirect(url_for("purchase.view_purchase", id=id,
                                msg=why, type="error"))

    here = url_for("purchase.pictures", id=id)
    if request.method == "POST":
        msg, err = LI.apply_post(request.form, request.files, _picture_entries(po))
        if msg:
            _log(po, msg)
        return redirect(url_for("purchase.pictures", id=id, msg=msg or err,
                                type="error" if err else "success"))

    return _page(f"""<!DOCTYPE html><html lang="en">
    <head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
    <title>{B.page_title(str(po.get('ref')) + " Pictures")}</title>{B.HEAD_ICON}
    {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{PURCHASE_STYLES}{LI.PAGE_CSS}</head>
    <body>{_nav()}
    <main>
      <div class="page-top">
        <h1>Pictures &middot; <span>{P.esc(po.get('ref'))}</span></h1>
        <div style="display:flex;gap:.7rem;">
          <a href="{url_for('purchase.view_purchase', id=id)}" class="btn btn-ghost">&#8592; Back to the order</a>
        </div>
      </div>

      {_alert(request.args.get("msg"), request.args.get("type", "success"))}

      <div class="form-section">
        <div class="section-title">A picture beside each line</div>
        <p class="field-hint" style="margin:0 0 1rem;">
          A picture prints in an <b>Image</b> column beside the description, so
          the vendor sees the part you mean. A line with none prints an empty
          cell; an order with no picture at all prints no Image column. JPEG,
          PNG or WebP up to 5&nbsp;MB, one line at a time &mdash; it is shrunk
          to {LI.MAX_SIDE}&nbsp;px and stored once. No rate, quantity or line
          changes here, and every change is written on the order&rsquo;s history.
        </p>
        {LI.rows_html(_picture_entries(po), here, editable=True)}
      </div>

      <footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE} · purchase order</p></footer>
    </main></body></html>""")


@purchase_bp.route("/view/<id>")
def view_purchase(id: str):
    """
    The printed purchase order.

    Same A4 sheet as the sell-side documents (`VIEW_DOC_STYLES`) so everything
    that leaves this office looks like it came from the same place — but read
    the module docstring first: the **"To" block is the vendor**, and the
    delivery block is where they send material **to us**.
    """
    po = STORE["purchases"].get(id)
    if not po:
        return redirect(url_for("purchase.list_purchases",
                                msg="Purchase order not found.", type="error"))

    # ── Line rows ─────────────────────────────────────────────────────────
    #
    # ⚠ **The Image column (21 October 2026) is drawn only when a line — an
    #   item or an extra part — carries a picture that resolves.** An order
    #   with none renders byte-for-byte what it always rendered, which is what
    #   keeps the pinned golden's `items` block still. `img_td` is the empty
    #   string then, and the newline that would precede it lives inside it.
    pics = LI.sheet_has_images(list(po.get("line_items") or []) + extra_lines_of(po))
    # The summary label spans S.No / Part No / (Image) / Description / Make /
    # HSN. Make (26 October 2026) is inside that run — `DS.BUY_COLUMNS`.
    span = 6 if pics else 5
    sno, total_qty, table_rows = 0, 0.0, ""
    for row in po.get("line_items", []):
        # A specification header, carried down from a BOQ line's parent clause
        # so the supplier can read what they are being asked to supply
        # (DOMAIN.md §2.2). It carries no quantity, no rate and no amount, takes
        # no serial number, and contributes nothing to either total.
        #
        # Orders entered from scratch have no such row — `_parse_lines()` cannot
        # produce one — so this branch is never taken on a PO raised at
        # `/purchase/create`, and that document is byte-for-byte what it was.
        if row.get("is_header"):
            img_td = f"\n          {LI.EMPTY_CELL}" if pics else ""
            table_rows += f"""
        <tr class="row-assembly">
          <td class="c-sno"></td>
          <td class="c-partno">{P.esc(row.get('part_no'))}</td>{img_td}
          <td colspan="8" class="c-desc">{P.esc(row.get('name'))}</td>
        </tr>"""
            continue
        sno += 1
        total_qty += float(row.get("qty") or 0)
        img_td = f"\n          {LI.cell(row)}" if pics else ""
        # A line written before A2 has no `discount_pct` at all, and one saved
        # with the box left blank has 0.0. Both print an em dash rather than
        # "0 %", because a discount of nothing is not a discount and a column of
        # zeroes reads like a negotiation that failed.
        disc_pct = float(row.get("discount_pct") or 0.0)
        disc_cell = f"{disc_pct:g}%" if disc_pct else "&#8212;"
        table_rows += f"""
        <tr class="row-item">
          <td class="c-sno">{sno}</td>
          <td class="c-partno">{P.esc(row.get('part_no'))}</td>{img_td}
          <td class="c-desc">{P.esc(row.get('name'))}</td>
          <td class="c-make">{P.esc(row.get('make'))}</td>
          <td class="c-hsn">{HF.print_cell(row.get('hsn'))}</td>
          <td class="c-qty">{_fmt_qty(float(row.get('qty') or 0))}</td>
          <td class="c-unit">{P.esc(row.get('unit'))}</td>
          <td class="c-price">{_inr(row.get('price') or 0)}</td>
          <td class="c-disc">{disc_cell}</td>
          <td class="c-total">{_inr(row.get('total') or 0)}</td>
        </tr>"""

    # ── Extra free-text lines (29 Aug 2026) ───────────────────────────────
    #
    # Rendered as ordinary `row-item` rows in the SAME table, continuing the
    # same serial numbering and the same quantity total, because that is what
    # they are: goods on this order. They are not a second table, not a block
    # under the totals, and emphatically not charge rows — a charge is what the
    # vendor bills us beyond the goods, and these ARE goods.
    #
    # An order with no extra lines draws nothing here and prints byte-for-byte
    # what it always printed, which is what keeps the pinned golden still.
    #
    # ⚠ One cell differs from an item row and it is an honest blank rather than
    #   invented content: there is **no part number**, because nothing upstream
    #   minted one. The HSN is whatever was typed in the repeater's HSN box
    #   (14 Sep 2026 — absent on every extra line written before it) and goes
    #   through `B.field()` exactly as an item row's does, so a missing one is
    #   flagged in the house style rather than left looking deliberate. Until
    #   that box existed the chip was asking for a figure no form offered.
    for row in extra_lines_of(po):
        sno += 1
        qty = float(row.get("qty") or 0.0)
        total_qty += qty
        disc_pct = float(row.get("discount_pct") or 0.0)
        disc_cell = f"{disc_pct:g}%" if disc_pct else "&#8212;"
        rate = float(row.get("rate") or 0.0)
        if rate:
            # ⚠ **SCREEN ONLY.** `.xl-assumed` is `display:none` at print — see
            #   PURCHASE_STYLES. The vendor receives the order; the vendor does
            #   not receive our note that we invented the price.
            # ⚠ **Only a figure the SERVER filled is marked** (14 September
            #   2026 — the rule above `_parse_extra_lines()`). A rate that was
            #   in the box on submit is the operator's price, the seeded figure
            #   included, and draws no chip. "placeholder · not quoted" is a
            #   claim about the figure and stays true of every line it marks.
            chip = ('<span class="xl-assumed">placeholder &middot; not quoted</span>'
                    if row.get("rate_is_assumed") else "")
            rate_cell = f"{_inr(rate)}{chip}"
        else:
            # A part typed with no rate: kept deliberately, and shown as
            # incomplete in the same amber the blank-HSN guard uses. This one
            # DOES print — a vendor being asked to price a line has to be able
            # to see which line, and that is the client's actual use for it.
            #
            # ⚠ It cannot tell a line nobody has priced from a line genuinely
            #   supplied free of charge, because both store rate 0. A
            #   free-of-cost line is rare enough on a purchase order that
            #   flagging it is the better error; if one ever needs to be
            #   expressed, it needs a field, not a zero.
            rate_cell = B.field("", "rate")
        img_td = f"\n          {LI.cell(row)}" if pics else ""
        table_rows += f"""
        <tr class="row-item">
          <td class="c-sno">{sno}</td>
          <td class="c-partno"></td>{img_td}
          <td class="c-desc">{P.esc(row.get('description'))}</td>
          <td class="c-make">{P.esc(row.get('make'))}</td>
          <td class="c-hsn">{HF.print_cell(row.get('hsn'))}</td>
          <td class="c-qty">{_fmt_qty(qty)}</td>
          <td class="c-unit">{P.esc(row.get('unit'))}</td>
          <td class="c-price">{rate_cell}</td>
          <td class="c-disc">{disc_cell}</td>
          <td class="c-total">{_inr(row.get('total') or 0)}</td>
        </tr>"""

    subtotal = float(po.get("subtotal") or 0.0)
    tax_info = po.get("tax_info") or {"total": 0.0}
    tax_type = po.get("tax_type", "exempt")
    grand    = float(po.get("grand_total") or 0.0)
    has_tax  = tax_type != "exempt" and float(tax_info.get("total") or 0) > 0

    # ── A3's charge lines ─────────────────────────────────────────────────
    #
    # `taxable_value` falls back to `subtotal` for an order raised before
    # 28 August 2026, which is exactly right: with no charges the two are the
    # same figure, and the Taxable Value row below prints what it always did.
    charges = charges_of(po)
    ch_taxable, ch_exempt = charge_totals(charges)
    taxable_value = float(po.get("taxable_value") or subtotal)

    # The rows come from `docsheet`; what goes in them stays here. The tax on
    # this document is **input** tax we pay, the opposite side of the ledger
    # from a tax invoice, and nothing about that arithmetic is shared with the
    # sell chain — only the furniture it prints inside.
    # ⚠ The summary rows carry one more blank cell than the sell chain's,
    # because the buy sheet has one more column. `DS.SUM_BLANKS` /
    # `DS.TOTAL_BLANKS` stay the default everywhere else, so the tax invoice and
    # the proforma are untouched by this — see docsheet.py's note.
    # ⚠ **The order of these rows IS the arithmetic**, so read it as one thing:
    #
    #     Sub Total          the lines            ← only printed when charges
    #                                               exist; otherwise Taxable
    #                                               Value is the lines and one
    #                                               row said so, as before
    #     <taxable charges>  each on its own row  ← INSIDE the base
    #     Taxable Value      lines + those        ← what tax is computed on
    #     CGST / SGST / IGST                      ← follows them up
    #     <exempt charges>   each on its own row  ← AFTER tax, outside the base
    #     Order Value        the lot
    #
    # An order with no charges renders byte-for-byte what it rendered before
    # A3 — no Sub Total row, no charge rows — which is what keeps the printed
    # document still for every order already in the database.
    if charges and has_tax:
        table_rows += DS.sum_row("Sub Total", _inr(subtotal),
                                 blanks=_SUM_BLANKS, span=span)
    for c in charges:
        if not c.get("taxable"):
            continue
        # `P.esc` at the interpolation site — `DS.sum_row()` interpolates its
        # label raw and the label here is free text somebody typed (ABOUT.md §9).
        table_rows += DS.sum_row(P.esc(c.get("label")),
                                 _inr(c.get("amount") or 0),
                                 indent=12, blanks=_SUM_BLANKS, span=span)

    if has_tax:
        table_rows += DS.sum_row("Taxable Value", _inr(taxable_value),
                                 blanks=_SUM_BLANKS, span=span)
        rate_keys = {"CGST": "cgst_rate", "SGST": "sgst_rate",
                     "IGST": "igst_rate", "VAT": "vat_rate"}
        skip = {"total", *rate_keys.values()}
        for tname, tamt in tax_info.items():
            if tname in skip:
                continue
            r = tax_info.get(rate_keys.get(tname, ""), 0)
            lbl = f" @ {r:g}%" if r else ""
            table_rows += DS.sum_row(f"{tname}{lbl}", _inr(tamt), indent=12,
                                     blanks=_SUM_BLANKS, span=span)
    else:
        # An exempt order has no Taxable Value row to hang the charges under, so
        # a taxable charge on one still needs its own row above — printed by the
        # loop above — and the charges simply add into the Order Value. Nothing
        # further to draw here.
        pass

    # Outside the base, so after the tax and never before it. Labelled so the
    # vendor can see it was excluded rather than left out.
    for c in charges:
        if c.get("taxable"):
            continue
        table_rows += DS.sum_row(f"{P.esc(c.get('label'))} (no tax)",
                                 _inr(c.get("amount") or 0),
                                 indent=12, blanks=_SUM_BLANKS, span=span)

    # The rupee round-off (31 Oct 2026). Only on an order that stored one, so
    # every order saved before then prints byte-for-byte as it did.
    if abs(float(po.get("round_off") or 0.0)) >= 0.005:
        table_rows += DS.sum_row("Round off", RO.label(po["round_off"]),
                                 blanks=_SUM_BLANKS, span=span)

    table_rows += DS.total_row("Order Value", _fmt_qty(total_qty), _inr(grand),
                               blanks=_TOTAL_BLANKS, span=span)

    # ── Header meta ───────────────────────────────────────────────────────
    meta_col_1 = (
        _meta("Purchase Order No.",  P.esc(po.get("ref"))) +
        _meta("Your Offer Ref",      P.esc(po.get("vendor_ref"))) +
        _meta("Your GSTIN",          P.esc(po.get("vendor_gstin"))) +
        _meta("Mode/Term of Payment", P.esc(po.get("payment_terms"))) +
        _meta("Terms of Delivery",   P.esc(po.get("delivery_terms")))
    )
    meta_col_2 = (
        _meta("Date",             P.esc(po.get("date"))) +
        _meta("Required By",      P.esc(po.get("delivery_date"))) +
        _meta("Dispatch Through", P.esc(po.get("dispatch_through"))) +
        _meta("Incoterms",        P.esc(po.get("incoterms"))) +
        _meta("Our GSTIN",        P.esc(B.COMPANY_GSTIN))
    )

    # ── The vendor block. This is the "To" on a PO — NOT a customer. ───────
    # `DS.name_block` builds the same shape the tax invoice puts a *customer*
    # into. The shape is shared; the role is not, which is why these two locals
    # are named for the role rather than for the position on the page.
    vendor_block = DS.name_block(po.get("to"))
    delivery_block = DS.secondary_block("Deliver To", po.get("delivery_to"))

    job_line = ""
    if po.get("quotation_ref"):
        job_line = (f'<span class="dp-src"> &middot; for our job '
                    f'{P.esc(po["quotation_ref"])}</span>')

    status_strip = f"""
    <div class="po-status-strip">
      <span><span class="ps-l">Status:</span>
            <span class="ps-v">{P.esc(po.get("status") or DEFAULT_STATUS)}</span></span>
      <span><span class="ps-l">Required By:</span>
            <span class="ps-v">{P.esc(po.get("delivery_date")) or "&#8212;"}</span></span>
      <span><span class="ps-l">This order is placed by us as buyer.</span></span>
    </div>"""

    instr_html = """
  <div class="po-instr">
    <div class="po-instr-title">Instructions to Supplier</div>
    <div class="po-instr-body">
      <ol class="tnc-ol">
        <li><span class="tnc-num">1.</span><span>Quote our purchase order number
          on your invoice, delivery challan, packing list and all correspondence.
          An invoice without it may be returned unpaid.</span></li>
        <li><span class="tnc-num">2.</span><span>Your tax invoice must comply with
          Rule 46 of the CGST Rules — GSTIN, HSN/SAC per line, place of supply and
          the tax split shown separately. We cannot claim input tax credit
          against a deficient invoice, and any credit lost will be recovered
          from your payment.</span></li>
        <li><span class="tnc-num">3.</span><span>Deliver to the address shown
          above within the required-by date. Material delivered elsewhere, or
          without prior intimation, is at your risk.</span></li>
        <li><span class="tnc-num">4.</span><span>Goods are accepted subject to
          inspection. Anything short-supplied, damaged or not to specification
          will be rejected and is to be collected at your cost.</span></li>
        <li><span class="tnc-num">5.</span><span>Prices are firm for the duration
          of this order. No escalation is admissible unless agreed in writing
          before dispatch.</span></li>
        <li><span class="tnc-num">6.</span><span>Any change to price, quantity or
          delivery date must be agreed in writing. We will not accept an
          amendment made on your invoice alone.</span></li>
        <li><span class="tnc-num">7.</span><span>This order may be cancelled
          without liability if material is not delivered by the required-by
          date.</span></li>
      </ol>
    </div>
  </div>"""

    note_html = ""
    if po.get("notes"):
        note_html = (f'<div class="po-note"><span class="pn-lbl">Note:</span> '
                     f'{P.esc(po["notes"])}</div>')

    comp_br   = P.esc(po.get("company_branch")) or B.COMPANY_NAME
    signatory = P.esc(po.get("auth_signatory")) or P.esc(B.COMPANY_SIGNATORY)

    # ── Screen-only panel: lifecycle + audit trail ────────────────────────
    status_sel = "".join(
        f'<option{" selected" if s == (po.get("status") or DEFAULT_STATUS) else ""}>{s}</option>'
        for s in PO_STATUSES
    )
    # ── Where this order came from, when it came from anywhere ────────────
    #
    # ⚠ **Every one of these is conditional and the whole strip collapses to the
    #   empty string when the order has no upstream link.** That is what makes
    #   an order entered from scratch render byte-for-byte what it always did,
    #   which `tests/test_print_golden.py` measures rather than trusts. Note
    #   there is no literal whitespace around `{upstream_html}` at its insertion
    #   point below, for exactly that reason.
    #
    # The refs are read off the RECORD; the id is only used to build the link
    # and to check the target still exists. A BOQ or a project that has been
    # removed leaves the order still naming what it was raised against, in
    # plain text — `proforma.quotation_ref`'s contract.
    up_chips = ""
    if po.get("boq_ref") or po.get("boq_id"):
        label = P.esc(po.get("boq_ref")) or "the schedule"
        if po.get("boq_id") in (STORE.get("boqs") or {}):
            up_chips += (f'<a class="po-chip" href="'
                         f'{url_for("boq.view_boq", id=po["boq_id"])}">'
                         f'{label} &middot; schedule</a>')
        else:
            up_chips += f'<span class="po-chip">{label} &middot; schedule</span>'
    if po.get("draft_ref") or po.get("draft_id"):
        label = P.esc(po.get("draft_ref")) or "product inquiry"
        if po.get("draft_id") in (STORE.get("purchase_orders") or {}):
            up_chips += (f'<a class="po-chip" href="'
                         f'{url_for("po_draft.view_po", id=po["draft_id"])}">'
                         f'{label} &middot; draft</a>')
        else:
            up_chips += f'<span class="po-chip">{label} &middot; draft</span>'
    if po.get("project_id") or po.get("project_name"):
        label = P.esc(po.get("project_name")) or "project"
        if po.get("project_id") in (STORE.get("projects") or {}):
            up_chips += (f'<a class="po-chip" href="'
                         f'{url_for("projectview.view_project", id=po["project_id"])}">'
                         f'{label} &middot; project</a>')
        else:
            up_chips += f'<span class="po-chip">{label} &middot; project</span>'
    upstream_html = (f'<div class="po-strip">{up_chips}</div>' if up_chips else "")

    job_link = ""
    if po.get("quotation_id") in STORE["quotations"]:
        jc = job_cost(po["quotation_id"])
        # Extra-line spend gets named here rather than disappearing into
        # `committed`: it is cost with no schedule line behind it, and a job
        # summary that hides that is the whole trap `job_cost()`'s docstring
        # describes. Rendered ONLY when there is some — an order with no extra
        # lines draws the identical string it always drew, which is what keeps
        # `/purchase/view`'s pinned bytes still. Same contract as
        # `reprice_btn` and `upstream_html` above.
        extra_bit = ""
        if jc["extra_committed"]:
            n = jc["extra_count"]
            extra_bit = (f' &middot; of which extra parts '
                         f'&#8377;&nbsp;{jc["extra_committed"]:,.0f} '
                         f'({n} line{"" if n == 1 else "s"} on no schedule)')
        job_link = (f'<a class="po-chip" href="'
                    f'{url_for("quotation.view_quotation", id=po["quotation_id"])}">'
                    f'{P.esc(po.get("quotation_ref"))} &middot; job costing</a>'
                    f'<span class="jc-sub" style="margin-left:.5rem;">'
                    f'quoted &#8377;&nbsp;{jc["quoted"]:,.0f} &middot; '
                    f'committed &#8377;&nbsp;{jc["committed"]:,.0f}'
                    f'{extra_bit}</span>')

    # Offered only where `can_edit_rates()` would allow it, which from
    # 28 August 2026 means **every order except a Cancelled one**. A button that
    # redirects to a refusal is a worse answer than no button.
    #
    # ⚠ This is one of the two reasons `/purchase/view`'s golden moved in this
    #   pass: the pinned order is **Issued**, and until the narrowing was lifted
    #   an Issued order carried no Reprice button. It carries one now, and that
    #   is the feature rather than a regression.
    reprice_btn = ""
    if can_edit_rates(po)[0]:
        # The newline and indent live INSIDE the string, so a Cancelled order
        # renders the action bar byte-for-byte as it always did.
        reprice_btn = (f'\n    <a href="{url_for("purchase.edit_purchase_rates", id=id)}" '
                       f'class="btn btn-ghost">&#9998;&nbsp;Edit</a>')

    # ── Delete ───────────────────────────────────────────────────────────
    # The same two conditions the route itself applies, read here so the bar
    # never offers a refusal: `approval.can_modify()` (an approved order is not
    # deletable while the ladder is on) and `auth.can_reach()`. ⚠ Presentation,
    # not the gate — `/purchase/delete/<id>` refuses a typed URL on its own.
    # The newline and indent live INSIDE the string, so an order nobody may
    # delete renders the action bar byte-for-byte as it always did.
    import auth as _AUTH
    import editlog as _EL   # the screen-only edit-after-issue band (2 Nov 2026)
    del_po = ""
    if approval.can_modify("purchase", po)[0] and _AUTH.can_reach("purchase.delete_purchase"):
        del_po = (f'\n    <a href="{url_for("purchase.delete_purchase", id=id)}" '
                  f'class="btn btn-ghost" '
                  f'style="color:#b91c1c;border-color:#fecaca;">'
                  f'&#128465;&nbsp;Delete</a>')

    # ── Pictures (21 October 2026) — the same two refusals the route makes,
    # read here so the bar never offers a refusal, and `can_reach()` for the
    # role. Presentation, not the gate: `pictures()` refuses a typed URL.
    pics_btn = ""
    if pictures_allowed(po)[0] and _AUTH.can_reach("purchase.pictures"):
        pics_btn = (f'\n    <a href="{url_for("purchase.pictures", id=id)}" '
                    f'class="btn btn-ghost">&#128247;&nbsp;Pictures</a>')

    # ── Create DC (17 Nov 2026, §0 seventy-eighth block) ─────────────────
    # A link to `challan.py`'s route by `url_for` — this module may not import
    # it. Not on a Cancelled order (the route refuses one too), and only for a
    # role the gate admits. The newline lives inside the string, so an order
    # that offers no challan renders the bar byte-for-byte as before.
    dc_btn = ""
    if not DCPO.is_withdrawn_po(po) and _AUTH.can_reach("challan.create_dc"):
        dc_btn = (f'\n    <a href="{url_for("challan.create_dc", po=id)}" '
                  f'class="btn btn-ghost">&#128666;&nbsp;Create DC</a>')
    dispatched_html = _dispatched_html(po)

    # ── The number, any format (17 Nov 2026, §0 eightieth block) ─────────
    # A number-only save in the screen-only status panel, in every status but
    # Cancelled, for whoever may post the panel. Its history sits beside it.
    number_form = ""
    if (str(po.get("status") or "").strip().lower() != "cancelled"
            and _AUTH.can_reach("purchase.update_purchase")):
        number_form = (
            f'<form method="POST" action="{url_for("purchase.update_purchase", id=id)}" '
            f'style="margin-top:.8rem;"><input type="hidden" name="number_only" value="1"/>'
            f'<div class="po-panel-row">{_free_box(str(po.get("ref") or ""), creating=False)}'
            f'<button type="submit" class="btn btn-ghost">Save number</button></div></form>')
    number_form += TN.history_html(po, "po")

    # ── HSN (29 October 2026, §0 fifty-ninth block, A1) ──────────────────
    # The note only; the box that answers it has been on the reprice form
    # since 1fdc09e, so this points there rather than adding a second page.
    # ⚠ **It sits ABOVE `.doc-outer`, which `PRINT_EDGE_CSS` withholds from
    #   paper** — on screen and never on the vendor's copy. Drawn only when a
    #   line is actually missing a code, so a complete order is byte-for-byte
    #   what it was.
    _hsn_rows = []
    for _n, (_i, _r) in enumerate(_priced_rows(po)):
        _hsn_rows.append(HF.entry(f"li:{_i}", _n + 1, str(_r.get("part_no") or ""),
                                  str(_r.get("name") or ""), _r))
    for _n, _r in enumerate(extra_lines_of(po)):
        _hsn_rows.append(HF.entry(f"xl:{_n}", f"x{_n + 1}", "",
                                  str(_r.get("description") or ""), _r))
    hsn_note = HF.screen_note(
        _hsn_rows,
        (url_for("purchase.edit_purchase_rates", id=id)
         if can_edit_rates(po) and _AUTH.can_reach("purchase.edit_purchase_rates")
         else ""),
        "purchase order")

    # Empty string on an order that has never been repriced, so the panel of an
    # order raised before 28 August 2026 renders byte-for-byte as it did.
    rp = _reprice_html(po)
    reprice_hist = (f'\n  <div class="po-reprice">'
                    f'<div class="po-reprice-t">Rate changes</div>{rp}</div>') if rp else ""

    panel = f"""
<div class="po-panel">
  <h2>Order status</h2>
  <form method="POST" action="{url_for("purchase.update_purchase", id=id)}">
    <div class="po-panel-row">
      <div class="form-group" style="max-width:230px;margin:0;">
        <label for="status">Status</label>
        <select id="status" name="status">{status_sel}</select>
      </div>
      <div class="form-group" style="flex:1;min-width:220px;margin:0;">
        <label for="note">Note <span style="font-weight:500;text-transform:none;">(optional)</span></label>
        <input type="text" id="note" name="note"
               placeholder="e.g. 6 of 10 received, balance next week"/>
      </div>
      <button type="submit" class="btn">Update</button>
    </div>
  </form>
  {number_form}{f'<div class="po-strip">{job_link}</div>' if job_link else ''}{upstream_html}
  <div class="po-hist">{_history_html(po)}</div>{reprice_hist}
</div>"""

    template = f"""<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title(str(po.get('ref')) + " Purchase Order")}</title>
  {B.HEAD_ICON}
  {DS.SHEET_STYLES}{PURCHASE_STYLES}{LI.SHEET_CSS if pics else ""}{HF.NOTE_CSS if hsn_note else ""}
</head>
<body>{approval.print_block("purchase", po)}
<main>

<div class="screen-acts">
  <h1 style="font-size:1.35rem;font-weight:700;letter-spacing:-.3px;">
    Purchase Order <span style="color:var(--brand);">{P.esc(po.get('ref'))}</span>
    {_status_badge(po.get('status'))}
  </h1>
  <div style="display:flex;gap:.7rem;flex-wrap:wrap;">
    <a href="{url_for("purchase.list_purchases")}" class="btn btn-ghost">All Purchase Orders</a>{reprice_btn}{pics_btn}{del_po}{dc_btn}
    <button class="btn" onclick="window.print()">&#128438;&nbsp;Print</button>
  </div>
</div>

{_alert(request.args.get("msg"), request.args.get("type", "success"))}
{_EL.band(po, "purchase order")}{hsn_note}{panel}{dispatched_html}

<div class="doc-outer">
<div class="quotation-doc">

{DS.sheet_open(show_web=False)}

  <div class="doc-box">
    <div class="doc-title">PURCHASE ORDER</div>
    <div class="doc-sub-po">Order placed on supplier{job_line}</div>

{DS.party_block("To (Supplier)", vendor_block, delivery_block, meta_col_1, meta_col_2)}

    {status_strip}

{DS.items_table(LI.with_column(DS.BUY_COLUMNS) if pics else DS.BUY_COLUMNS, table_rows,
                css=DS.MAKE_CSS)}

{DS.amount_words("Order Value (in words)", grand)}
  </div>

  {instr_html}
  {note_html}

{DS.sig_block(comp_br, signatory, computer_generated=True)}

{DS.sheet_close()}

</div>
</div>

<footer style="margin-top:1.75rem;">
  <p>{B.COMPANY_NAME} · {B.APP_SUBTITLE} · purchase order</p>
</footer>
</main>
</body></html>"""
    return _page(template)


def _dispatched_html(po: dict) -> str:
    """
    *Dispatched on DCs* — the challans raised from this order, per line,
    against what was ordered (17 Nov 2026, §0 seventy-eighth block).

    ⚠ **Screen only**: it sits above `.doc-outer`, which `PRINT_EDGE_CSS`
      withholds from paper, so the order's print does not change. Empty when
      no challan has been raised from the order, so such an order's page is
      byte-for-byte what it was. The figures are `dcpo.py`'s — summed on
      every read, never stored.
    """
    dcs = DCPO.challans_of(po.get("id"))
    if not dcs:
        return ""
    lines = DCPO.lines_of(po)
    sent = DCPO.dispatched_by_key(po.get("id"))
    body = ""
    for cid, dc in dcs:
        mine = DCPO.qty_by_key(dc)
        for r in lines:
            if r["key"] not in mine:
                continue
            body += (f'<tr><td><a href="{url_for("challan.view_dc", id=cid)}">'
                     f'{P.esc(dc.get("ref"))}</a></td><td>{P.esc(dc.get("date"))}</td>'
                     f'<td>{P.esc(" ".join(r["description"].split())[:90])}</td>'
                     f'<td style="text-align:right;">{_fmt_qty(mine[r["key"]])}</td>'
                     f'<td style="text-align:right;">{_fmt_qty(r["qty"])}</td></tr>')
    totals = "".join(
        f'<tr style="font-weight:600;"><td colspan="2">Total sent</td>'
        f'<td>{P.esc(" ".join(r["description"].split())[:90])}</td>'
        f'<td style="text-align:right;{"color:#b45309;" if sent.get(r["key"], 0.0) > r["qty"] + 1e-9 else ""}">'
        f'{_fmt_qty(sent.get(r["key"], 0.0))}</td>'
        f'<td style="text-align:right;">{_fmt_qty(r["qty"])}</td></tr>'
        for r in lines if r["key"] in sent)
    return f"""
<div class="po-panel">
  <h2>Dispatched on DCs</h2>
  <div style="overflow-x:auto;">
  <table style="width:100%;border-collapse:collapse;font-size:.84rem;">
    <thead><tr style="text-align:left;font-size:.7rem;text-transform:uppercase;">
      <th>DC No.</th><th>Date</th><th>Line</th>
      <th style="text-align:right;">Qty sent</th><th style="text-align:right;">Ordered</th></tr></thead>
    <tbody>{body}{totals}</tbody>
  </table>
  </div>
</div>"""


@purchase_bp.route("/delete/<id>", methods=["GET", "POST"])
def delete_purchase(id: str):
    """
    Delete a purchase order.

    ⚠ **The draft's back-link is cleaned here and not by `cascade.py`.** When a
    draft PO is converted, `from_draft()` appends the new order's id to
    `draft["converted_po_ids"]` — a **list on the upstream record**, which is
    the documented exception to this app's "a reference is always an id field
    on the downstream record" rule (CLIENT_CHANGES.md §1.3). `cascade.py` walks
    downstream id fields only and cannot see it, so leaving the cleanup to the
    graph would strand the draft pointing at an order that no longer exists —
    the mirror image of the dangling-`draft_id` gap the graph *does* close.

    **The number is not released.** The PO series only ever advances: the order
    has been sent to a vendor, and reissuing its number would put two different
    orders into one supplier's records under one reference.

    ⚠ **An APPROVED order is refused while the ladder is on.** `approval.
    can_modify()` is the same predicate the edit routes use, and deleting is a
    stronger act than editing — so it cannot be the looser of the two. With the
    ladder off (`approval.ladder_on()` is False, ABOUT.md §2j) `can_modify()`
    allows it and this route follows, exactly like every other modify path.

    GET renders the confirmation and destroys nothing; POST destroys. Per
    ABOUT.md §7.9f this route ships its own GET-does-not-mutate test.
    """
    po = STORE["purchases"].get(id)
    if not po:
        return redirect(url_for("purchase.list_purchases",
                                msg="That purchase order no longer exists.",
                                type="error"))

    allowed, why = approval.can_modify("purchase", po)
    if not allowed:
        return redirect(url_for("purchase.view_purchase", id=id,
                                msg=why, type="error"))

    report = cascade.impact_of("purchases", id)

    if request.method == "POST":
        if report["blocked"] is not None:
            return redirect(url_for(
                "purchase.view_purchase", id=id, type="error",
                msg="A tax invoice sits downstream — cancel it instead."))
        ref = str(po.get("ref") or "")
        cascade.delete_cascade("purchases", id)

        # The upstream list this module owns — see the docstring. Every draft is
        # swept rather than only the one named by `po["draft_id"]`, because the
        # back-link is what is being repaired and trusting the forward link to
        # find it would assume the very consistency this is restoring.
        for draft in (STORE.get("purchase_orders") or {}).values():
            ids = draft.get("converted_po_ids")
            if isinstance(ids, list) and id in ids:
                draft["converted_po_ids"] = [x for x in ids if x != id]

        return redirect(url_for(
            "purchase.list_purchases", type="success",
            msg=f"Purchase order {ref} deleted. Its number is not reissued."))

    blocked = report["blocked"] is not None
    n_lines = sum(1 for li in po.get("line_items", []) if not li.get("is_header"))
    acts = f"""
  <form method="POST" action="{url_for('purchase.delete_purchase', id=id)}"
        style="display:flex;gap:.7rem;">
    <button type="submit" class="btn">Delete {P.esc(po.get('ref'))}</button>
    <a href="{url_for('purchase.view_purchase', id=id)}" class="btn btn-ghost">Keep it</a>
  </form>""" if not blocked else f"""
  <div style="display:flex;gap:.7rem;">
    <a href="{url_for('purchase.view_purchase', id=id)}" class="btn btn-ghost">&#8592; Back to the order</a>
  </div>"""

    return _page(f"""<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title("Delete " + str(po.get('ref') or ''))}</title>
  {B.HEAD_ICON}
  {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{PURCHASE_STYLES}{cascade.CASCADE_STYLES}
</head>
<body>
{_nav()}
<main>
  <div class="page-top">
    <h1>Delete <span style="color:var(--brand);">{P.esc(po.get('ref'))}</span></h1>
  </div>

  <div class="cas-box">
    <h2>&#9888; This cannot be undone</h2>
    <div class="cas-line">
      You are about to delete purchase order <b>{P.esc(po.get('ref'))}</b>,
      raised {P.esc(po.get('date'))} on
      <b>{P.esc(po.get('vendor_name')) or 'an unnamed vendor'}</b>
      for <b>{n_lines} line{"" if n_lines == 1 else "s"}</b>.<br/>
      <b>The number is not released</b> &mdash; the order has been sent to a
      vendor, and the next one takes the next reference in the series.
    </div>
  </div>
{cascade.impact_html(report)}
{acts}

  <footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE} · purchase order</p></footer>
</main>
</body></html>""")
