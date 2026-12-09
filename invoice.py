"""
invoice.py — GST Tax Invoice Module
===================================
Blueprint  : invoice_bp
Mounted at : /invoice  (registered in app.py)

Routes
------
  GET       /invoice/              — register of issued tax invoices
  GET,POST  /invoice/from/<pid>    — raise a tax invoice from a proforma invoice
  GET,POST  /invoice/from-boq/<id> — raise a tax invoice from a BOQ (22 Oct 2026)
  GET       /invoice/view/<id>     — the printed tax invoice (Rule 46 document)

Why this is a separate document again, and not a PI render mode
---------------------------------------------------------------
The quotation is an offer. The proforma is a request for money. A **tax
invoice is a statutory record of a supply** — it creates the seller's GST
liability and it is the only document in this chain against which the customer
can claim input tax credit. Rule 46 of the CGST Rules, 2017 dictates most of
what is on its face, and the PI's own document says in as many words that it is
not this one. So it gets its own record, its own numbering series, and its own
set of mandatory fields.

What Rule 46 needs that a proforma never had to carry
-----------------------------------------------------
Three things, and they are the reason this module is not thin:

1. **HSN/SAC on every line.** Captured on the product now (`product.hsn`) and
   carried down the chain by `quotation._process_selections()`. A line without
   one prints as an amber chip rather than an empty cell — see `_hsn_cell()`.
2. **Place of supply, with its State code.** Not derivable from anything the PI
   stores, so it is asked for on the form and validated against `GST_STATE_CODES`.
   It is also what decides IGST vs CGST+SGST, so `_tax_warning()` checks the
   carried-over tax head against it rather than silently recomputing.
3. **A consecutive number, unique within the financial year, ≤ 16 characters.**
   `_next_ref()` is therefore FY-scoped — unlike `proforma._next_ref()`, which
   is only max+1 — and the FY is taken from the *invoice date*, not from today.

Goods invoices also go out in triplicate (Original for Recipient / Duplicate
for Transporter / Triplicate for Supplier). There is no PDF library here (the
"export" is the browser's own Print → Save as PDF), so the copy caption is a
render parameter: `?copy=original|duplicate|triplicate|all`. **From
30 September 2026 the page renders the whole set by default** and the set,
the parameter and the label all come from `docsheet.py` (`COPIES_TAX_INVOICE`,
`copies()`), shared with the RA bill and the merged RA document, which print
headed TAX INVOICE too.

What is reused, and from where
------------------------------
The printed sheet is still the quotation's sheet — `VIEW_DOC_STYLES` gives the
A4 frame, the repeating letterhead, the items table and every print rule, and
`_inr` / `_fmt_qty` / `_amount_in_words` / `_meta` are the document's own
formatters. `INVOICE_STYLES` layers after it and introduces no new font, type
size or border weight, exactly as `PROFORMA_STYLES` does. That restraint is why
all three documents look like they came out of the same office.

Import direction: invoice -> proforma -> quotation -> dashboard. Nothing
upstream imports this module; `proforma.py` links here with
`url_for("invoice.…")` and reads `STORE["invoices"]` directly, so no cycle
exists. Keep it that way.
"""

import uuid
from datetime import date as _date
from flask import Blueprint, request, redirect, url_for

import approval
import branding as B
import cascade
import pipeline as P
import formdraft as FD  # an unsaved form survives Back — Resume / Discard (31 Oct 2026)
import series as SER   # the document-number FLOOR and the one scan per series (25 Sep 2026)
import docnum as DN    # the MANUAL document number, forward only (27 Oct 2026)
import tinum as TN     # the tax invoice number as Tally gave it — the leaf (17 Nov 2026)
import boqexcess as BX  # billing above the BOQ quantity, with a reason — the leaf (17 Nov 2026)
import docsheet as DS
import hsnfill as HF   # the ONE HSN rule — the leaf (29 Oct 2026)
import roundoff as RO  # the rupee round-off tick and the paisa (31 Oct 2026)
from chrome import BASE_STYLES, TABLE_FIT_STYLES, _nav
from store import STORE

# The document's own formatters — see the module docstring. The A4 sheet
# itself now comes from `docsheet.py`, which every printed document in the app
# renders through; `VIEW_DOC_STYLES` and `QUOTATION_STYLES` arrive inside
# `DS.SHEET_STYLES` rather than being stacked by hand here.
from quotation import (
    QUOTATION_STYLES,     # the register and the convert form; the SHEET's copy
    _amount_in_words,     # arrives inside DS.SHEET_STYLES
    _fmt_qty,
    _inr,
    _meta,
)

# The same vocabularies both other forms offer, and the same widget builders.
# Shared rather than re-listed: a term one document offers and another does not
# is how the three start contradicting each other.
from quotation import _DISPATCH, _PAY_TERMS, _STATES_IN
from proforma import PROFORMA_STYLES, _sel_keep
import proforma as _PF   # the PI's edit divergence band (31 Oct 2026)

# A tax invoice raised FROM a BOQ (22 October 2026) is built by the same
# helpers as a PI raised from one — the leg, the clause headings, the per-slab
# tax — read from `proforma.py` along the arrow this module already had. One
# builder, so the PI and the TI raised off one schedule cannot disagree about
# what a line costs. `boq` itself is reached for the revision rule only.
import boq as BQ
import boqpick as BP
from proforma import (
    FROM_BOQ_FORM_STYLES,
    boq_chain,
    boq_choice_html,
    boq_customer,
    boq_figures,
    boq_grid,
    boq_heading_row,
    boq_leg,
    boq_leg_label,
    boq_line_items,
    boq_project_id,
    boq_replay,
    boq_tax_head,
)

invoice_bp = Blueprint("invoice", __name__, url_prefix="/invoice")


# =============================================================================
# BUSINESS RULES — tune here, not in a branch
# =============================================================================

# The document series. Rule 46 caps the whole invoice number at 16 characters,
# and "SF/TI/26-27/0001" is exactly 16 — so a longer COMPANY_SHORT would push it
# over. `_next_ref()` falls back to a short form rather than issuing an
# over-length number; see the comment there.
_REF_SERIES = "TI"

# Rule 46(b): the serial number must be unique for the *financial year*, which
# in India runs 1 April → 31 March, and is capped at 16 characters. The FY comes
# from the invoice date (not today), so back-dating into March files under the
# right year — see `pipeline.fy_of` / `pipeline.fy_ref`, which `purchase.py`
# shares.

# Whether the supply is taxable under reverse charge. Almost never true for a
# fire-protection contractor selling goods, so it defaults to No — but Rule 46
# requires the declaration to appear either way, so it always prints.
DEFAULT_REVERSE_CHARGE = False

# Goods move under three copies (Rule 48). Services need only two, but this
# company supplies equipment, so three is the default.
#
# ⚠ **The set is `docsheet.COPIES_TAX_INVOICE` from 30 September 2026** — one
#   tuple shared with the RA bill and the merged RA document, which print
#   headed TAX INVOICE too. `COPY_LABELS`, the dict that stood here, was read
#   by this module alone and is gone rather than left as a second copy of it.

# GST State codes — the first two digits of every GSTIN, and half of what
# "place of supply" means on the face of the invoice (Rule 46(n) wants the name
# *and* the code). Keys match `address.INDIAN_STATES` exactly, which is what
# lets the quotation's state dropdown feed straight into this.
# 
# ⚠ This table is duplicated in `pipeline.py`. `tests/test_gst_state_codes.py`
# asserts the two match.
GST_STATE_CODES = {
    "Jammu and Kashmir": "01", "Himachal Pradesh": "02", "Punjab": "03",
    "Chandigarh": "04", "Uttarakhand": "05", "Haryana": "06", "Delhi": "07",
    "Rajasthan": "08", "Uttar Pradesh": "09", "Bihar": "10", "Sikkim": "11",
    "Arunachal Pradesh": "12", "Nagaland": "13", "Manipur": "14",
    "Mizoram": "15", "Tripura": "16", "Meghalaya": "17", "Assam": "18",
    "West Bengal": "19", "Jharkhand": "20", "Odisha": "21",
    "Chhattisgarh": "22", "Madhya Pradesh": "23", "Gujarat": "24",
    "Dadra and Nagar Haveli and Daman and Diu": "26", "Maharashtra": "27",
    "Karnataka": "29", "Goa": "30", "Lakshadweep": "31", "Kerala": "32",
    "Tamil Nadu": "33", "Puducherry": "34",
    "Andaman and Nicobar Islands": "35", "Telangana": "36",
    "Andhra Pradesh": "37", "Ladakh": "38",
}

# Reverse lookup, for reading the supplier's own State out of its GSTIN.
_CODE_TO_STATE = {v: k for k, v in GST_STATE_CODES.items()}

# Place of supply only offers real States — "Other" is in the quotation's list
# for a foreign billing address, and a foreign supply is an export, which is a
# different document (LUT / bond, no IGST) that this app does not issue.
_POS_STATES = [s for s in _STATES_IN if s in GST_STATE_CODES]


# =============================================================================
# HELPERS
# =============================================================================

def _today() -> str:
    return _date.today().strftime("%Y-%m-%d")


# The financial-year helpers live in pipeline.py, not here: `purchase.py`
# numbers its POs the same way and the two pipelines must not import each
# other. See `pipeline.fy_of` for why that module is the safe home.
_fy_of = P.fy_of


def _next_ref(datestr: str) -> str:
    """
    Next tax invoice number — 'SF/TI/26-27/0001'.

    Two things this does that `proforma._next_ref()` does not, both because a
    tax invoice number is a statutory identifier rather than a convenience:

    * **It is scoped to the financial year.** Rule 46(b) requires the serial to
      be unique for the FY, and the series restarts at 0001 each April. Scanning
      only invoices in the same FY is what makes that true.
    * **It is max+1 within that FY**, so deleting a record never re-issues a
      number that has already been on a customer's document and in their GSTR-2B.

    Rule 46(b) also caps the whole thing at 16 characters. The standard form is
    exactly 16 with a two-letter COMPANY_SHORT; if the short name is longer the
    prefix is dropped rather than issuing an over-length number, because an
    invoice number the portal will reject is worse than an unbranded one.

    ⚠ **The scan moved to `series.py` on 25 September 2026 and the rule gained
      a FLOOR** (ABOUT.md §7 gap 36). `SER.next_seq()` is
      `max(existing max in this FY + 1, floor)`, so with no floor set this is
      byte-identical to the `for … max(…)` loop that used to stand here — and
      the print goldens did not move. The loop lives there rather than here
      because `/settings` has to be able to say *"that floor is at or below the
      current max, which is N"*, and two implementations of one scan is how a
      validator starts disagreeing with the document it validates.

    ⚠ **Still unguarded scan-max-then-plus-one.** No lock was added and none is
      implied: `--workers 1 --threads 1` is a correctness requirement, not a
      tuning choice (DEPLOY.md §8.2).
    """
    return _ref_for(datestr, SER.next_seq("TI", _fy_of(datestr)))


def _ref_for(datestr: str, seq: int) -> str:
    """
    The tax invoice number for one ORDINAL — the shape, without the counter.

    Split out of `_next_ref()` on 27 October 2026 (CLIENT_CHANGES.md §0's
    fifty-fourth block) so a number the operator typed is spelled by exactly
    the same code as one the series minted. Two spellings of one serial is how
    a hand-typed `0050` ends up as `SF/TI/26-27/50` on the only document whose
    number the GST portal checks.

    ⚠ The Rule 46(b) 16-character cap rides here, where it always did.
    """
    return P.fy_ref(B.COMPANY_SHORT, _REF_SERIES, _fy_of(datestr), seq, cap=16)


def _may_set_number() -> bool:
    """
    May this user type a document number?

    The function-body `import auth` is the hatch `view_invoice()` three
    screens down already takes for `can_reach()`, and the reason is the same:
    `auth.py` sits at the BOTTOM of the import graph and a module-level import
    from here is not the arrow to add for one boolean.
    """
    import auth as _AUTH
    return _AUTH.has_perm("docnum.override")


def _actor_id() -> str:
    """The id of whoever is saving — never their display name (gap 41)."""
    import auth as _AUTH
    return str((_AUTH.current_user() or {}).get("id") or "")


def _number_control(ti_date: str, typed: str, may: bool) -> tuple:
    """
    `(default_seq, control_html)` for the tax invoice's number field.

    ⚠ **The TI is the one document that carries the skip note** —
    CLIENT_CHANGES.md §0's fifty-fourth block, item A point 6. A gap in a tax
    invoice series shows in the *documents issued* table of a GSTR-1 return,
    which is a thing the filer has to be able to explain; a gap in a challan
    or a purchase order is nobody's business but ours.
    """
    seq = SER.next_seq("TI", _fy_of(ti_date))
    return seq, DN.number_field(DN.TI, _ref_for(ti_date, seq),
                                may_override=may, typed=typed,
                                skip_note=True)


def _tally_may() -> bool:
    import auth as _AUTH
    return _AUTH.may_type_ti_number()


def _tally_box(value: str = "", creating: bool = False) -> str:
    """The Tally Prime tax invoice number box (17 Nov 2026, §0 79th block)."""
    return TN.field_html(
        value, may=_tally_may(),
        label="or the number Tally gave" if creating else "Invoice No.",
        hint=("Optional. When typed, it is this invoice's number exactly as "
              "Tally Prime gave it, and the box above is not used." if creating
              else ""))


def _money(raw: str, default: float = 0.0) -> float:
    """Parse a rupee figure. Returns -1.0 to signal 'unparseable' to the caller."""
    txt = str(raw or "").strip().replace(",", "").replace("₹", "")
    if not txt:
        return default
    try:
        return float(txt)
    except ValueError:
        return -1.0


def _supplier_state() -> str:
    """
    The State we supply from, read out of the company GSTIN's first two digits.

    Derived rather than stored as a settings field: the GSTIN already carries it
    by construction, and two fields that must agree are two fields that can
    disagree. Returns '' when the GSTIN is blank or is the specimen template,
    in which case `_tax_warning()` simply stays quiet.
    """
    gstin = (B.COMPANY_GSTIN or "").strip()
    return _CODE_TO_STATE.get(gstin[:2], "") if len(gstin) >= 2 else ""


def _tax_warning(place_of_supply: str, tax_type: str) -> str:
    """
    Does the tax head carried over from the quotation match the place of supply?

    Intra-state supply attracts CGST+SGST; inter-state attracts IGST. The head
    was chosen by hand on the quotation, long before anyone stated a place of
    supply, so the two can genuinely disagree.

    This **warns and does not correct**. Silently switching the head would move
    the customer's total after they have already agreed a figure and, if the
    rates differ, change what they owe — that is a commercial decision, not a
    rounding fix. Returns '' when everything agrees or when there is nothing to
    compare against.
    """
    ours = _supplier_state()
    if not ours or not place_of_supply or tax_type not in ("cgst_sgst", "igst"):
        return ""

    intra = (place_of_supply == ours)
    if intra and tax_type == "igst":
        return (f"Place of supply is {place_of_supply}, the same State we supply "
                f"from, but the quotation charged IGST. An intra-State supply "
                f"attracts CGST + SGST.")
    if not intra and tax_type == "cgst_sgst":
        return (f"Place of supply is {place_of_supply} and we supply from "
                f"{ours}, so this is an inter-State supply — but the quotation "
                f"charged CGST + SGST. An inter-State supply attracts IGST.")
    return ""


def _customer_of(rec: dict) -> str:
    """First meaningful line of the customer identity, for list views."""
    name = (rec.get("account_name") or "").strip()
    if name:
        return name
    first = (rec.get("to") or "").strip().splitlines()
    return first[0].strip() if first else "—"


def _invoices_for(proforma_id: str) -> list:
    """Every tax invoice raised against one proforma, oldest number first."""
    out = [(iid, ti) for iid, ti in STORE["invoices"].items()
           if ti.get("proforma_id") == proforma_id]
    out.sort(key=lambda kv: kv[1].get("ref", ""))
    return out


def _missing_hsn(line_items: list) -> list:
    """
    Names of the lines that have no HSN/SAC, de-duplicated, order preserved.

    Rule 46(g) makes HSN mandatory, and a line without one costs the customer
    the input tax credit on it. This is deliberately **not** a blocking
    validation: there is no product edit route (ABOUT.md §7.2), so a user
    holding a legacy catalogue row could not clear the block even if they
    wanted to. The gap is surfaced instead — on the form as a warning naming
    the exact products, and on the printed sheet as an amber chip in the cell,
    which is this app's existing contract for a missing statutory detail.
    """
    seen, out = set(), []
    for r in line_items or []:
        # A clause heading or leg band (a document raised from a BOQ) is not a
        # supply and carries no code by design.
        if r.get("is_header"):
            continue
        if not str(r.get("hsn") or "").strip():
            nm = str(r.get("name") or "").strip() or "(unnamed line)"
            if nm not in seen:
                seen.add(nm)
                out.append(nm)
    return out


def _hsn_cell(code: str) -> str:
    """
    An HSN cell on the printed sheet — **an em-dash when blank**.

    ⚠ **It was `B.field(code, "HSN")`, the amber *add HSN* chip, until
      29 October 2026** (CLIENT_CHANGES.md §0 **fifty-ninth** block, A1), and
      the change is an INTENDED print change that moved this document's
      golden. The chip is for a statutory detail only an Owner at `/settings`
      can answer; a line's missing HSN is fillable on the invoice itself from
      the same pass (`/invoice/hsn/<id>`), so the chip was pointing a customer
      at a box they cannot reach. The note that says a code is missing is on
      the screen above the sheet and is never printed (`HF.screen_note()`).
      The line it replaced, verbatim:
          return B.field(str(code or "").strip(), "HSN")
    """
    return HF.print_cell(code)


def _build_ti_terms(ti: dict) -> list:
    """
    Terms and declarations that print on the tax invoice.

    Deliberately neither `quotation._build_tnc()` (written for an offer) nor
    `proforma._build_pi_terms()` (written for a payment request). What a tax
    invoice has to carry is different again: the statutory declarations, what
    the goods were supplied against, and the recourse if the customer disputes
    it. The reverse-charge declaration is not in this list — Rule 46(m) wants
    it on the face of the invoice, so it prints in the header grid.

    ⚠ Generic trade terms, **not checked against Samruddhi Fire's actual
    commercial policy** — the same caveat as the other two documents.
    """
    terms = []

    src = P.esc(ti.get("proforma_ref")).strip()
    boq_src = P.esc(ti.get("boq_ref")).strip()
    if src and not boq_src:
        terms.append(
            f"Supplied against our Proforma Invoice {src}"
            + (f" dated {P.esc(ti['proforma_date'])}" if ti.get("proforma_date") else "")
            + (f", raised on Quotation {P.esc(ti['quotation_ref'])}"
               if ti.get("quotation_ref") else "")
            + ". The technical scope, exclusions and terms of that quotation "
              "continue to govern this supply in full."
        )
    elif boq_src:
        # Raised from a schedule, directly or through a PI raised from one
        # (22 October 2026). Only such an invoice says this.
        terms.append(
            "Supplied against our "
            + (f"Proforma Invoice {src}"
               + (f" dated {P.esc(ti['proforma_date'])}" if ti.get("proforma_date") else "")
               + ", raised on our " if src else "")
            + f"Bill of Quantities {boq_src}. The specifications, quantities and "
              "terms of that schedule continue to govern this work in full."
        )

    po = P.esc(ti.get("po_number")).strip()
    if po:
        terms.append(
            f"Supplied against your Purchase Order {po}"
            + (f" dated {P.esc(ti['po_date'])}." if ti.get("po_date") else ".")
        )

    adv = float(ti.get("advance_received") or 0.0)
    if adv > 0:
        terms.append(
            "The advance shown above has already been received and is adjusted "
            "against this invoice. Only the net amount payable is now due."
        )

    terms += [
        "Goods once despatched will not be taken back or exchanged except "
        "against a written short-supply or damage claim raised within 7 days "
        "of receipt, supported by the transporter's remarks on the LR.",
        "Goods remain the property of the seller until payment has been "
        "realised in full, notwithstanding delivery or transfer of risk.",
        "Interest at 18% per annum is chargeable on any amount outstanding "
        "beyond the agreed credit period.",
        "A debit note of Rs 900.00 + GST will be raised each time a payment "
        "cheque is returned unpaid on presentation.",
        "Any statutory change in taxes, duties or levies applicable to this "
        "supply will be to the customer's account.",
        "Warranty, where applicable, runs from the date of this invoice and is "
        "limited to repair or replacement of the defective part. It does not "
        "cover consumables, wear parts, or damage from misuse or incorrect "
        "installation.",
        "Standard Force Majeure clause is applicable.",
        "Subject to Mumbai jurisdiction.",
    ]
    return terms


def _alert(msg: str, msg_type: str) -> str:
    if not msg:
        return ""
    icon = "&#10003;" if msg_type == "success" else "&#10007;"
    return f'<div class="alert alert-{P.esc(msg_type)}">{icon} {P.esc(msg)}</div>'


# =============================================================================
# CSS — tax-invoice-only additions
# =============================================================================
# Plain string, not an f-string, so the CSS braces are written once. Layered
# AFTER VIEW_DOC_STYLES and PROFORMA_STYLES and scoped inside .quotation-doc, so
# it inherits the document's type scale (--fs-*) and rule weights (--rule-*).
# Nothing here introduces a new font, size or border weight.

INVOICE_STYLES = """
<style>
  /* ── Copy caption ─────────────────────────────────────────────────────
     Goods move under three copies (Rule 48) and the recipient's copy has to be
     distinguishable from the transporter's at a glance, without reading it. It
     sits in the top-right of the frame, at the smallest step, because it
     labels the sheet rather than saying anything about the supply. */
  .quotation-doc .copy-mark {
    text-align:right; font-size:var(--fs-xs); font-weight:700;
    letter-spacing:.06em; padding:2px 6px; border-bottom:var(--rule-hair);
  }

  /* Each copy is a complete sheet of its own, so a fresh page starts at each
     one. `page-break-before` (not `break-before`) — Chrome's print path still
     honours the legacy property most reliably. */
  .quotation-doc + .quotation-doc { page-break-before:always; }

  /* ── The statutory declaration strip ──────────────────────────────────
     Rule 46(m) wants the reverse-charge status on the face of the invoice, and
     46(n) the place of supply with its State code. Both are read by the
     customer's accounts team before anything else on the page, so they get
     their own band under the header grid rather than being mixed into it. */
  .quotation-doc .gst-strip {
    display:flex; flex-wrap:wrap; gap:0 8mm;
    padding:2px 6px; border-bottom:var(--rule);
  }
  .quotation-doc .gst-strip .gs-l { color:var(--doc-soft); }
  .quotation-doc .gst-strip .gs-v { font-weight:700; }

  /* ── Payment settlement box ───────────────────────────────────────────
     Only rendered when an advance has actually been adjusted. When nothing was
     received the closing row of the items table is already the amount due, and
     printing the same figure twice invites the reader to hunt for a difference
     — the same reasoning as the PI's .pay-box. */
  .quotation-doc .set-box { border-top:var(--rule-box); }
  .quotation-doc .set-row {
    display:flex; justify-content:space-between; gap:6mm;
    padding:2px 6px; border-bottom:var(--rule-hair);
  }
  .quotation-doc .set-row:last-child { border-bottom:none; }
  .quotation-doc .set-amt { font-variant-numeric:tabular-nums; white-space:nowrap; }
  .quotation-doc .set-net {
    font-weight:700; font-size:var(--fs-md);
    border-top:var(--rule); border-bottom:var(--rule);
  }
  .quotation-doc .set-words {
    padding:2px 6px; font-weight:700; border-top:var(--rule-hair);
  }

  /* ── Despatch details ─────────────────────────────────────────────────
     Vehicle number and e-way bill belong to the movement of the goods, not to
     the money, so they sit apart from the header meta columns. */
  .quotation-doc .desp-box { border:var(--rule-box); margin-top:5mm; }
  .quotation-doc .desp-title {
    font-weight:700; font-size:var(--fs-md); padding:2px 6px;
    border-bottom:var(--rule);
  }
  .quotation-doc .desp-kv {
    display:grid; grid-template-columns:auto 1fr auto 1fr;
    gap:2px 6px; padding:4px 6px;
  }
  .quotation-doc .desp-kv .dk-l { color:var(--doc-soft); }
  .quotation-doc .desp-kv .dk-v { font-weight:700; overflow-wrap:anywhere; }

  /* The certification Rule 46 expects above the signature. */
  .quotation-doc .certify { padding:2px 6px; margin-top:4mm; }

  .quotation-doc .ti-note { margin-top:4mm; }
  .quotation-doc .ti-note .tn-lbl { font-weight:700; }

  @media screen and (max-width:760px){
    .quotation-doc .desp-kv { grid-template-columns:auto 1fr; }
  }

  /* ── Screen-only: the convert form, the register, the copy switcher ─── */

  /* Sub-label under a form input, for a field whose consequence is not obvious
     from its name. Restated here rather than imported because PRODUCT_STYLES,
     where the catalogue's copy of this rule lives, is not loaded on these
     pages — and neither sheet is the app's shared stylesheet (that is
     dashboard.BASE_STYLES, which every page already carries too much of). */
  .field-hint {
    display:block; margin-top:.35rem; font-size:.76rem;
    color:var(--muted); line-height:1.45; font-weight:400;
    text-transform:none; letter-spacing:0;
  }

  /* Segmented control for choosing which copy to print. Three sheets is a
     print-time concern, so it is a screen affordance and never prints. */
  .copy-switch { display:flex; gap:.4rem; flex-wrap:wrap; align-items:center; }
  .copy-switch .cs-lbl {
    font-size:.76rem; color:var(--muted); text-transform:uppercase;
    letter-spacing:.05em; font-weight:600;
  }
  .copy-switch a {
    font-size:.76rem; font-weight:600; text-decoration:none;
    padding:.28rem .6rem; border-radius:7px;
    border:1px solid var(--border); color:var(--muted); background:var(--bg);
  }
  .copy-switch a.on { border-color:var(--brand); color:var(--brand); }
  @media print { .copy-switch { display:none; } }

  /* Warning panel — a compliance gap the user can see but this app cannot fix
     for them (a missing HSN, a tax head that disagrees with the place of
     supply). Amber, never red: nothing here is broken, but it must not go out
     unread. */
  .gst-warn {
    background:#FFF9EC; border:1px solid #F0DCA8; border-left:3px solid #C98A00;
    border-radius:var(--radius); padding:.9rem 1.2rem; margin-bottom:1.4rem;
    font-size:.86rem; line-height:1.55;
  }
  .gst-warn b { color:#8A5A00; }
  .gst-warn ul { margin:.45rem 0 0 1.1rem; }
  .gst-warn li { margin:.15rem 0; }

  .ti-badge {
    display:inline-block; font-size:.68rem; font-weight:700;
    text-transform:uppercase; letter-spacing:.05em;
    border-radius:10px; padding:.14rem .5rem;
    background:var(--navy-lt); color:var(--navy);
  }
  .ti-badge.paid { background:#E4F3E7; color:#1E6B2E; }
  .ti-badge.due  { background:#FFF4D6; color:#8A5A00; }

  /* .ti-strip / .ti-chip are defined in PROFORMA_STYLES — both this module and
     the proforma's view page render them, and every page here already loads
     that sheet. Same reasoning that puts .pi-chip in QUOTATION_STYLES one step
     upstream: the chip belongs to the sheet of the document it hangs off. */

  /* ── The cancellation overprint ───────────────────────────────────────
     Deliberately a COPY of the `.lc-*` rules in RA_STYLES rather than an
     import of them: `invoice.py` does not load `ra.py`'s stylesheet and must
     not start — that sheet is tuned for the claim grid and carries a great
     deal this document has no use for. The two are the same six declarations
     and are meant to look identical, which is why the reason they are separate
     is written here rather than left to be guessed at.

     Neither rule sits behind a `@media screen`: a cancelled tax invoice must
     be unmistakable on paper, which is the only copy that reaches a customer.
     The band forces its background through with print-color-adjust, and the
     watermark is a bordered, coloured word rather than a filled block so it
     still reads when a browser prints with backgrounds off. */
  .quotation-doc .lc-mark {
    position:absolute; top:45%; left:50%;
    transform:translate(-50%,-50%) rotate(-24deg);
    font-size:5.5rem; font-weight:800; letter-spacing:.35rem;
    border:6px solid currentColor; border-radius:12px;
    padding:.35rem 2rem; opacity:.18; pointer-events:none;
    white-space:nowrap; z-index:2;
  }
  .quotation-doc .lc-band {
    margin:0 0 3mm; padding:2mm 3mm;
    font-size:var(--fs-sm); font-weight:700; text-align:center;
    border:1px solid currentColor;
    print-color-adjust:exact; -webkit-print-color-adjust:exact;
  }
  .quotation-doc .lc-cancelled { color:#b91c1c; }
  .quotation-doc .lc-band.lc-cancelled { background:#fef2f2; }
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
# not braces, so an invoice whose `notes` reads `{{ config }}` prints the Flask
# config — including SECRET_KEY — onto a statutory document, and one reading
# `{% for x in y %}` raises a TemplateSyntaxError that 500s the page. Both are
# stored on the record, and a tax invoice has no edit route (ABOUT.md §7.3), so
# neither can be typed away afterwards.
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

@invoice_bp.route("/")
def list_invoices():
    """Register of every tax invoice issued, newest number first."""
    invoices = STORE["invoices"]
    rows = sorted(invoices.items(), key=lambda kv: DN.ref_sort_key(kv[1].get("ref")), reverse=True)

    dash_url = url_for("dashboard.index")
    pi_url   = url_for("proforma.list_proformas")

    total_value = sum(float(ti.get("grand_total") or 0.0) for ti in invoices.values())
    total_tax   = sum(float((ti.get("tax_info") or {}).get("total") or 0.0)
                      for ti in invoices.values())
    total_net   = sum(float(ti.get("net_payable") or 0.0) for ti in invoices.values())

    tiles_html = ""
    if invoices:
        tiles_html = f"""
        <div class="pipe-tiles">
          <div class="pipe-tile t-open">
            <div class="pt-lbl">Invoiced Value</div>
            <div class="pt-val">&#8377;&nbsp;{total_value:,.0f}</div>
            <div class="pt-sub">{len(invoices)} tax invoice{"s" if len(invoices) != 1 else ""}</div>
          </div>
          <div class="pipe-tile">
            <div class="pt-lbl">Tax Charged</div>
            <div class="pt-val">&#8377;&nbsp;{total_tax:,.0f}</div>
            <div class="pt-sub">output GST on these invoices</div>
          </div>
          <div class="pipe-tile">
            <div class="pt-lbl">Outstanding</div>
            <div class="pt-val">&#8377;&nbsp;{total_net:,.0f}</div>
            <div class="pt-sub">net of advances adjusted</div>
          </div>
        </div>"""

    if rows:
        rows_html = ""
        for iid, ti in rows:
            view_url = url_for("invoice.view_invoice", id=iid)
            net      = float(ti.get("net_payable") or 0.0)
            badge    = ('<span class="ti-badge paid">settled</span>' if net <= 0
                        else f'<span class="ti-badge due">&#8377;&nbsp;{net:,.0f} due</span>')
            src_url  = url_for("proforma.view_proforma", id=ti.get("proforma_id", ""))
            src_txt  = P.esc(ti.get('proforma_ref'))
            # Raised straight from a schedule (22 October 2026): the cell names
            # the BOQ and links to it. Every other row renders as before.
            if ti.get("boq_id") and not ti.get("proforma_id"):
                src_url = url_for("boq.view_boq", id=ti.get("boq_id"))
                src_txt = f"BOQ {P.esc(ti.get('boq_ref'))}"
            rows_html += f"""
            <tr>
              <td class="td-ref">{P.esc(ti.get('ref'))}</td>
              <td class="td-muted">{P.esc(ti.get('date'))}</td>
              <td class="td-cust">{P.esc(_customer_of(ti))}</td>
              <td class="col-h"><a href="{src_url}" class="btn-view">{src_txt}</a></td>
              <td class="col-h">{P.esc(ti.get('place_of_supply'))}
                  <span class="td-muted">({P.esc(ti.get('pos_code'))})</span></td>
              <td class="td-muted">&#8377;&nbsp;{float(ti.get('grand_total') or 0):,.0f}</td>
              <td class="td-total">{badge}</td>
              <!-- B6 - the approval state and ladder actions. SCREEN ONLY, and
                   deliberately on the LIST rather than on /invoice/view/<id>:
                   that route renders the Rule 46 A4 sheet itself and is pinned
                   byte-for-byte by tests/test_print_golden.py. -->
              <td class="shrink">{approval.cell("invoice", ti)}</td>
              <td class="acts"><a href="{view_url}" class="btn-view">&#128269; View</a></td>
            </tr>"""
        table_html = f"""
        <div class="table-wrap tbl-fit"><table>
          <thead><tr>
            <th>Invoice No.</th><th class="nowrap">Date</th><th>Customer</th>
            <th class="col-h">From PI</th><th class="col-h">Place of Supply</th>
            <th class="num">Invoice Value</th><th class="shrink">Status</th><th class="shrink">Approval</th><th class="acts"></th>
          </tr></thead>
          <tbody>{rows_html}</tbody>
        </table></div>"""
    else:
        table_html = f"""
        <div class="empty-state">
          <div style="font-size:2rem;">&#129534;</div><br>
          <strong>No tax invoices yet</strong>
          <p style="margin-top:.4rem;font-size:.88rem;">
            A tax invoice is raised from a proforma invoice at the time the goods
            are despatched &mdash; open the PI the customer has paid against and
            use <b>Raise Tax Invoice</b> &mdash; or from a bill of quantities,
            with <b>+ Tax Invoice</b> on the BOQ.</p>
          <a href="{pi_url}" class="btn" style="display:inline-block;margin-top:1.1rem;">
            Go to Proforma Register</a>
        </div>"""

    template = f"""<!DOCTYPE html><html lang="en">
    <head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
    <title>{B.page_title("Tax Invoices")}</title>{B.HEAD_ICON}
    {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{PROFORMA_STYLES}{INVOICE_STYLES}{TABLE_FIT_STYLES}</head>
    <body>{_nav()}
    <main>
      {_alert(request.args.get("msg"), request.args.get("type", "success"))}
      <div class="page-top">
        <h1>Tax <span>Invoices</span>
          <span style="font-size:.73rem;font-weight:500;color:var(--muted);margin-left:.5rem;">
            {len(invoices)} issued
          </span>
        </h1>
        <div style="display:flex;gap:.7rem;">
          <a href="{dash_url}" class="btn btn-ghost">&#8592; Dashboard</a>
          <a href="{pi_url}"   class="btn btn-ghost">Proformas</a>
        </div>
      </div>
      {tiles_html}
      {table_html}
      <footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE} · tax invoice register</p></footer>
    </main></body></html>"""
    return _page(template)


@invoice_bp.route("/from/<pid>", methods=["GET", "POST"])
def create_invoice(pid: str):
    """
    Raise a GST tax invoice from a proforma invoice.

    Line items, prices and taxes are copied verbatim and are not editable here —
    the tax invoice states what was supplied against what was quoted, and a
    number that moves between the PI and the invoice is a number the customer's
    accounts department has to reconcile by hand.

    What is collected is what only the *supply* knows: when it happened, where
    it was supplied to (place of supply — the field that decides IGST vs
    CGST+SGST), how the goods moved, and how much of the value has already been
    received against the proforma.
    """
    pi = STORE["proformas"].get(pid)
    if not pi:
        return redirect(url_for("proforma.list_proformas",
                                msg="Proforma invoice not found.", type="error"))

    f     = request.form
    error = ""
    # To the whole rupee, HALF UP (31 Oct 2026, §0 sixty-second block). A PI
    # raised since then is already whole; an older one is rounded here, and
    # the difference is stored on the tax invoice as `round_off`.
    # ⚠ From later the same day: the TI's own "Round off to nearest rupee"
    #   tick, which OPENS at the proforma's choice (`round_off_on`; a PI
    #   without one rounded, so legacy is True) and may be changed on this
    #   form. A TI has no draft — it is issued when saved — so once saved the
    #   choice is frozen with the rest of it.
    #   And to the PAISA (Part B): the copy's lines, subtotal and tax heads
    #   are two-decimal figures and the round-off is taken from them.
    round_on = RO.form_choice(f, legacy=RO.is_on(pi, True))
    ti_lines = [dict(r) for r in pi.get("line_items", [])]
    for r in ti_lines:
        if isinstance(r.get("total"), (int, float)) and not isinstance(r.get("total"), bool):
            r["total"] = RO.paise(r["total"])
    if pi.get("line_items"):
        ti_sub = RO.paise(sum(float(r.get("total") or 0.0) for r in ti_lines))
    else:
        ti_sub = RO.paise(pi.get("subtotal") or pi.get("grand_total") or 0.0)
    ti_tax = RO.paise_tax(dict(pi.get("tax_info") or {"total": 0.0}))
    grand, ti_ro = RO.apply(ti_sub + float(ti_tax.get("total") or 0.0), round_on)
    may_number = _may_set_number()
    # The ordinal actually saved. Set on the POST branch and read at the write;
    # on a GET it is the series' own next number and nothing has been typed.
    seq_used = 0

    # A Resume (formdraft.py, §0 sixty-fourth block, Part 4) only REDRAWS:
    # nothing is checked, nothing is saved, no statutory number is spent.
    if request.method == "POST" and not FD.is_resume(f):
        ti_date = (f.get("date") or "").strip()
        pos     = (f.get("place_of_supply") or "").strip()
        adv     = _money(f.get("advance_received"), 0.0)

        if not ti_date:
            error = "Invoice date is required."
        elif not pos:
            error = "Place of supply is required — it decides whether this supply attracts IGST or CGST + SGST."
        elif pos not in GST_STATE_CODES:
            error = f"'{pos}' is not a GST State. Pick one from the list."
        elif adv < 0:
            error = "Advance received must be a number, e.g. 125000."
        elif adv > grand:
            error = (f"Advance received (₹{adv:,.2f}) is more than the invoice "
                     f"value (₹{grand:,.2f}).")

        # ⚠ **The check and the advance are in the SAVE path, never on a GET**
        #   — §0's fifty-fourth block, item A point 9. A GET that moved a
        #   counter would burn a statutory serial every time somebody opened
        #   the form and changed their mind.
        if not error:
            default_seq = SER.next_seq("TI", _fy_of(ti_date))
            # The number as Tally Prime gave it (17 Nov 2026, §0 seventy-ninth
            # block): when typed it IS the number, the series box is not
            # consulted and no series number is spent.
            tally, num_err = TN.validate(f.get(TN.FIELD), coll="invoices",
                                         required=False, may=_tally_may())
            if not tally and not num_err:
                seq_used, num_err = DN.validate(DN.TI, _fy_of(ti_date),
                                                f.get("doc_no_seq"), default_seq,
                                                may_number)
            error = error or num_err

        if not error:
            iid = str(uuid.uuid4())
            ti = {
                "id":  iid,
                "ref": tally or _ref_for(ti_date, seq_used),
                "fy":  _fy_of(ti_date),
                "date": ti_date,

                # ── Back-links. Both refs are stored, not looked up, so the
                #    invoice still prints correctly as a historical document if
                #    the PI or the quotation is ever removed.
                "proforma_id":    pid,
                "proforma_ref":   pi.get("ref", ""),
                "proforma_date":  pi.get("date", ""),
                "quotation_id":   pi.get("quotation_id", ""),
                "quotation_ref":  pi.get("quotation_ref", ""),

                # ── Customer identity, copied from the PI ─────────────────
                "account_name":   pi.get("account_name", ""),
                "contact_person": pi.get("contact_person", ""),
                "to":             pi.get("to", ""),
                "bill_gstin":     pi.get("bill_gstin", ""),
                "ship_same":      pi.get("ship_same", ""),
                "ship_acct_name": pi.get("ship_acct_name", ""),
                "ship_addr":      pi.get("ship_addr", ""),
                "ship_city":      pi.get("ship_city", ""),
                "ship_state":     pi.get("ship_state", ""),
                "ship_pin":       pi.get("ship_pin", ""),
                "ship_phone":     pi.get("ship_phone", ""),
                "ship_gstin":     pi.get("ship_gstin", ""),

                # ── Frozen commercial content ────────────────────────────
                # dict(row) per line, same as the PI: a shallow copy is enough
                # because every value in a line_item is a scalar, and it means a
                # later edit upstream cannot reach an issued tax invoice.
                "line_items":  ti_lines,
                "subtotal":    ti_sub,
                "tax_type":    pi.get("tax_type", "exempt"),
                "tax_info":    ti_tax,
                "grand_total": grand,
                "round_off":   ti_ro,
                RO.FIELD:      round_on,
                "total_qty":   pi.get("total_qty", 0),

                # ── Statutory fields this document is the first to carry ──
                "place_of_supply": pos,
                "pos_code":        GST_STATE_CODES[pos],
                "reverse_charge":  f.get("reverse_charge") == "1",

                # ── Settlement ────────────────────────────────────────────
                "advance_received": adv,
                "net_payable":      round(grand - adv, 2),

                # ── Movement of the goods ─────────────────────────────────
                "po_number":        (f.get("po_number") or "").strip(),
                "po_date":          (f.get("po_date") or "").strip(),
                "dispatch_through": (f.get("dispatch_through") or "").strip(),
                "dispatch_doc_no":  (f.get("dispatch_doc_no") or "").strip(),
                "vehicle_no":       (f.get("vehicle_no") or "").strip().upper(),
                "eway_bill_no":     (f.get("eway_bill_no") or "").strip(),
                "payment_terms":    (f.get("payment_terms") or "").strip(),
                "notes":            (f.get("notes") or "").strip(),

                "company_branch": pi.get("company_branch", ""),
                "auth_signatory": pi.get("auth_signatory", ""),
            }
            # A PI raised from a BOQ (22 October 2026) passes its schedule on,
            # so the invoice names it and the BOQ lists it. Copied only when
            # present: an invoice off a quotation's PI gains no key at all.
            if pi.get("boq_id"):
                for k in ("boq_id", "boq_ref", "boq_rev_no", "boq_leg", "project_id"):
                    ti[k] = pi.get(k, "")
            STORE["invoices"][iid] = ti
            # B6 — the creator, captured at the write site. See approval.py.
            approval.stamp_creator(ti)

            # Invoicing the supply is the last real event in the deal's life, so
            # it belongs on the quotation's audit trail alongside the PI. Like
            # log_event elsewhere, it does not change the sales stage.
            q = STORE["quotations"].get(ti["quotation_id"])
            if q:
                P.log_event(q, f"Tax invoice {ti['ref']} raised for "
                               f"&#8377;{grand:,.0f} against {ti['proforma_ref']}.")

            # The series moves to entered + 1 by the ledger being raised to
            # `seq_used`: `_next_ref()` is max+1 over it and over the records.
            DN.note_used(DN.TI, ti["fy"], seq_used)
            DN.record_override(ti, _ref_for(ti_date, default_seq), ti["ref"],
                               _actor_id())

            return redirect(url_for("invoice.view_invoice", id=iid,
                                    msg=f"Tax invoice {ti['ref']} created.",
                                    type="success"))

    # ── Field values: the user's own input on a failed POST, else the PI's,
    #    else the module default. Same contract as proforma._v(). ────────────
    def _v(name: str, fallback: str = "") -> str:
        if request.method == "POST":
            return (f.get(name) or "").strip()
        return str(fallback or "").strip()

    # Place of supply defaults to where the goods are actually going: the ship-to
    # State when it differs from billing, otherwise the source quotation's
    # billing State. The PI does not carry bill_state (it only keeps the
    # pre-joined `to` block), so the quotation is consulted for the fallback —
    # a convenience on the *form* only. Once posted, the answer is stored on the
    # invoice, so the document never depends on the quotation still existing.
    q_src = STORE["quotations"].get(pi.get("quotation_id", "")) or {}
    pos_default = ""
    if not pi.get("ship_same") and pi.get("ship_state"):
        pos_default = pi.get("ship_state", "")
    if pos_default not in GST_STATE_CODES:
        pos_default = q_src.get("bill_state", "")
    if pos_default not in GST_STATE_CODES and pi.get("boq_id"):
        # A PI raised from a BOQ has no quotation; its schedule has the State.
        pos_default = ((STORE.get("boqs") or {}).get(pi["boq_id"]) or {}).get("bill_state", "")
    if pos_default not in GST_STATE_CODES:
        pos_default = ""

    v_date     = _v("date", _today())
    v_pos      = _v("place_of_supply", pos_default)
    v_po_no    = _v("po_number", pi.get("po_number", ""))
    v_po_date  = _v("po_date", pi.get("po_date", ""))
    v_adv      = _v("advance_received", f"{float(pi.get('amount_due') or 0.0):.2f}")
    v_dispatch = _v("dispatch_through", pi.get("dispatch_through", ""))
    v_doc_no   = _v("dispatch_doc_no")
    v_vehicle  = _v("vehicle_no")
    v_eway     = _v("eway_bill_no")
    v_pay      = _v("payment_terms", pi.get("payment_terms", ""))
    v_notes    = _v("notes")

    rc_checked = ("checked" if (f.get("reverse_charge") == "1"
                                if request.method == "POST"
                                else DEFAULT_REVERSE_CHARGE) else "")

    # ── Compliance warnings: things the user must see but this app will not
    #    silently "fix" on their behalf. ─────────────────────────────────────
    warn_bits = []

    gaps = _missing_hsn(pi.get("line_items", []))
    if gaps:
        items = "".join(f"<li>{P.esc(n)}</li>" for n in gaps)
        warn_bits.append(
            "<b>Missing HSN/SAC.</b> Rule 46 makes it mandatory on a tax invoice, "
            "and the customer cannot claim input tax credit on a line without it. "
            f"These lines have none:<ul>{items}</ul>"
            "Add the code on the specification-library clause for the next "
            "document, and fill it on this invoice from its own page once it "
            "is raised &mdash; a blank prints as a dash."
        )

    tax_msg = _tax_warning(v_pos, pi.get("tax_type", "exempt"))
    if tax_msg:
        warn_bits.append(
            f"<b>Tax head may not match the place of supply.</b> {P.esc(tax_msg)} "
            "This is not corrected automatically, because changing the head "
            "changes what the customer owes after they have already agreed a "
            "figure. Raise a fresh quotation if the head is wrong."
        )

    warn_html = ""
    if warn_bits:
        warn_html = ('<div class="gst-warn">'
                     + "".join(f"<p>{b}</p>" for b in warn_bits)
                     + "</div>")

    # ── Frozen line-item preview ───────────────────────────────────────────
    rows_html = ""
    for r in pi.get("line_items", []):
        if r.get("is_header"):
            # A clause or leg band off a BOQ-raised PI: words, no figures.
            rows_html += f"""
        <tr class="fz-comp"><td colspan="6"><b>{P.esc(r.get('name'))}</b></td></tr>"""
            continue
        comp = " fz-comp" if r.get("depth", 0) == 1 else ""
        rows_html += f"""
        <tr class="{comp.strip()}">
          <td>{P.esc(r.get('name'))}</td>
          <td class="td-muted">{P.esc(r.get('part_no'))}</td>
          <td class="td-muted">{_hsn_cell(r.get('hsn'))}</td>
          <td class="fz-num">{_fmt_qty(float(r.get('qty') or 0))} {P.esc(r.get('unit'))}</td>
          <td class="fz-num">{_inr(r.get('price') or 0)}</td>
          <td class="fz-num">{_inr(r.get('total') or 0)}</td>
        </tr>"""

    tax_total = float((pi.get("tax_info") or {}).get("total") or 0.0)
    frozen_html = f"""
    <div class="frozen-wrap"><table>
      <thead><tr>
        <th>Description</th><th>Part No</th><th>HSN/SAC</th>
        <th class="fz-num">Qty</th><th class="fz-num">Rate</th><th class="fz-num">Amount</th>
      </tr></thead>
      <tbody>{rows_html}</tbody>
      <tfoot>
        <tr><td colspan="5" class="fz-num">Taxable Value</td>
            <td class="fz-num">{_inr(pi.get('subtotal') or grand)}</td></tr>
        <tr><td colspan="5" class="fz-num">Tax</td>
            <td class="fz-num">{_inr(tax_total)}</td></tr>
        <tr><td colspan="5" class="fz-num">Invoice Value</td>
            <td class="fz-num">{_inr(grand)}</td></tr>
      </tfoot>
    </table></div>
    <p class="frozen-hint">
      These lines are copied onto the tax invoice exactly as they were invoiced
      on the proforma, and are frozen at issue. To invoice different quantities
      or prices, raise a fresh quotation and proforma first.
    </p>"""

    existing = _invoices_for(pid)
    existing_html = ""
    if existing:
        chips = "".join(
            f'<a class="ti-chip" href="{url_for("invoice.view_invoice", id=i_id)}">'
            f'{P.esc(t.get("ref"))} &middot; &#8377;&nbsp;{float(t.get("grand_total") or 0):,.0f}</a>'
            for i_id, t in existing
        )
        existing_html = (f'<div class="ti-strip">{chips}</div>'
                         f'<div class="sn-sub">Already raised against this proforma — '
                         f'a second tax invoice for the same supply is a duplicate. '
                         f'Check before issuing another.</div>')

    pi_view = url_for("proforma.view_proforma", id=pid)

    _default_seq, ti_number_html = _number_control(
        v_date, f.get("doc_no_seq") if request.method == "POST" else "",
        may_number)

    template = f"""<!DOCTYPE html><html lang="en">
    <head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
    <title>{B.page_title("Raise Tax Invoice")}</title>{B.HEAD_ICON}
    {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{PROFORMA_STYLES}{INVOICE_STYLES}{DN.NUMBER_STYLES}</head>
    <body>{_nav()}
    <main>
      <div class="page-top">
        <h1>Raise <span>Tax Invoice</span></h1>
        <div style="display:flex;gap:.7rem;">
          <a href="{pi_view}" class="btn btn-ghost">&#8592; Back to Proforma</a>
          <a href="{url_for("invoice.list_invoices")}" class="btn btn-ghost">All Tax Invoices</a>
        </div>
      </div>

      {_alert(error, "error")}

      <div class="src-note">
        From proforma <b>{P.esc(pi.get('ref'))}</b> dated {P.esc(pi.get('date'))}
        &middot; {P.esc(_customer_of(pi))}
        &middot; invoice value <b>&#8377;&nbsp;{grand:,.0f}</b>
        <div class="sn-sub">Consecutive within FY {P.esc(_fy_of(v_date))}, as
          Rule 46 requires.</div>
        {existing_html}
      </div>

      {warn_html}

      <form method="POST" action="{url_for("invoice.create_invoice", pid=pid)}">

        <div class="form-section">
          <div class="section-title">Invoice</div>
          <div class="fg3">
            <div class="form-group">
              <label for="doc_no_seq">Invoice No.</label>
              {ti_number_html}
              {_tally_box(request.form.get(TN.FIELD) or "", creating=True)}
            </div>
            <div class="form-group">
              <label for="date">Invoice Date *</label>
              <input type="date" id="date" name="date" value="{P.esc(v_date)}" required/>
            </div>
            <div class="form-group">
              <label for="po_number">Customer PO No.</label>
              <input type="text" id="po_number" name="po_number" value="{P.esc(v_po_no)}"
                     placeholder="their PO number"/>
            </div>
            <div class="form-group">
              <label for="po_date">Customer PO Date</label>
              <input type="date" id="po_date" name="po_date" value="{P.esc(v_po_date)}"/>
            </div>
          </div>
        </div>

        <div class="form-section">
          <div class="section-title">GST particulars</div>
          <div class="fg2">
            <div class="form-group">
              <label for="place_of_supply">Place of Supply *</label>
              {_sel_keep("place_of_supply", _POS_STATES, v_pos)}
              <small class="field-hint">The State where the goods are delivered.
                It decides IGST (inter-State) against CGST + SGST (intra-State),
                and prints with its GST State code.</small>
            </div>
            <div class="form-group">
              <label for="reverse_charge">Reverse Charge</label>
              <label style="display:flex;align-items:center;gap:.5rem;font-weight:500;
                            text-transform:none;letter-spacing:0;">
                <input type="checkbox" id="reverse_charge" name="reverse_charge"
                       value="1" {rc_checked} style="width:auto;"/>
                Tax is payable on reverse charge basis
              </label>
              <small class="field-hint">Rarely true on a sale of goods. The
                declaration prints either way — Rule 46 requires the status to
                appear on the face of the invoice.</small>
            </div>
          </div>
        </div>

        <div class="form-section">
          <div class="section-title">Settlement</div>
          <div class="adv-row">
            <div class="form-group" style="max-width:220px;">
              <label for="advance_received">Advance Already Received (&#8377;)</label>
              <input type="number" id="advance_received" name="advance_received"
                     value="{P.esc(v_adv)}" min="0" max="{grand:.2f}" step="0.01"/>
            </div>
            <div class="adv-out">
              Pre-filled with what {P.esc(pi.get('ref'))} asked for. Set it to 0 if
              nothing has actually been received — the invoice then shows the
              whole value as due.<br>
              Invoice value <b>&#8377;&nbsp;{grand:,.0f}</b>
            </div>
          </div>
          {RO.checkbox_html(round_on, "Opens at " + P.esc(pi.get("ref")) + "&rsquo;s own choice. Once the tax invoice is saved it is issued, and the choice is frozen with it.")}
        </div>

        <div class="form-section">
          <div class="section-title">Despatch</div>
          <div class="fg2">
            <div class="form-group">
              <label for="dispatch_through">Dispatch Through</label>
              {_sel_keep("dispatch_through", _DISPATCH, v_dispatch)}
            </div>
            <div class="form-group">
              <label for="dispatch_doc_no">LR / Docket No.</label>
              <input type="text" id="dispatch_doc_no" name="dispatch_doc_no"
                     value="{P.esc(v_doc_no)}" placeholder="transporter's consignment note"/>
            </div>
            <div class="form-group">
              <label for="vehicle_no">Vehicle No.</label>
              <input type="text" id="vehicle_no" name="vehicle_no"
                     value="{P.esc(v_vehicle)}" placeholder="e.g. MH 04 AB 1234"/>
            </div>
            <div class="form-group">
              <label for="eway_bill_no">E-Way Bill No.</label>
              <input type="text" id="eway_bill_no" name="eway_bill_no"
                     value="{P.esc(v_eway)}" placeholder="12 digits, where applicable"/>
            </div>
            <div class="form-group">
              <label for="payment_terms">Payment Terms</label>
              {_sel_keep("payment_terms", _PAY_TERMS, v_pay)}
            </div>
            <div class="form-group">
              <label for="notes">Note on the invoice <span style="font-weight:500;text-transform:none;">(optional)</span></label>
              <input type="text" id="notes" name="notes" value="{P.esc(v_notes)}"
                     placeholder="e.g. Part supply, first lot of two"/>
            </div>
          </div>
        </div>

        <div class="form-section">
          <div class="section-title">Items being invoiced &mdash; frozen at issue</div>
          {frozen_html}
        </div>

        <div class="form-actions">
          <button type="submit" class="btn">Raise Tax Invoice</button>
          <a href="{pi_view}" class="btn btn-ghost">Cancel</a>
        </div>
      </form>
      {FD.script('form[action$="/invoice/from/' + pid + '"]', "tax invoice", resumed=request.method == "POST" and FD.is_resume(request.form))}

      <footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE} · tax invoice</p></footer>
    </main></body></html>"""
    return _page(template)


@invoice_bp.route("/from-boq/<boq_id>", methods=["GET", "POST"])
def from_boq(boq_id: str):
    """
    Raise a GST tax invoice FROM a bill of quantities (22 October 2026).

    ⚠ **This reverses CLIENT_CHANGES.md item 7's answer, by Manas's decision**
      (§0, fifty-first block): *"proforma as well … even TI"*. Item 7 had
      answered "Tax Invoice directly from the BOQ" with the RA bill, which is
      headed TAX INVOICE, and warned that a second route to one supply makes
      two records that can disagree about it. That risk is real and it is
      **surfaced, not blocked**: the form names every live RA bill and every
      tax invoice already on this schedule's chain, and says what a second
      document for the same work would be. Nothing counts this invoice
      against the RA over-claim block — ABOUT.md §7 gap 78.

    The ordinary tax invoice: the `SF/TI/yy-yy/nnnn` series, Rule 46's fields,
    the approval stamp, the same printed sheet and the same cancel route. The
    lines are `proforma.boq_line_items()`'s — the leg chosen, the schedule's
    selling rate, the supply HSN or installation SAC, the clause headings —
    and the tax is per slab (`proforma.boq_figures()`).

    The tax head is CHOSEN, and `_tax_warning()` says so when it disagrees
    with the place of supply — the same warning a PI-raised invoice gets, for
    the same reason: the head is a commercial decision, never a silent fix.
    """
    boq = (STORE.get("boqs") or {}).get(boq_id)
    if not boq:
        return redirect(url_for("boq.list_boqs",
                                msg="Choose a bill of quantities to invoice against.",
                                type="error"))
    if boq_id in BQ.superseded_ids():
        return redirect(url_for("boq.view_boq", id=boq_id,
                                msg="That schedule has been superseded. Raise the "
                                    "tax invoice against the current revision.",
                                type="error"))

    f = request.form
    is_post = request.method == "POST"
    leg = boq_leg(f.get("leg") if is_post else request.args.get("leg"))
    head = boq_tax_head(f.get("tax_type") if is_post else "")
    error = ""
    chosen = qty_of = None
    may_number = _may_set_number()
    seq_used = 0
    # A Resume (formdraft.py, §0 sixty-fourth block, Part 4) only REDRAWS.
    resuming = is_post and FD.is_resume(f)
    excess, excess_reason = [], (BX.read_reason(f) if is_post else "")

    if is_post and not resuming:
        ti_date = (f.get("date") or "").strip()
        pos     = (f.get("place_of_supply") or "").strip()
        adv     = _money(f.get("advance_received"), 0.0)

        if not ti_date:
            error = "Invoice date is required."
        elif not pos:
            error = "Place of supply is required — it decides whether this supply attracts IGST or CGST + SGST."
        elif pos not in GST_STATE_CODES:
            error = f"'{pos}' is not a GST State. Pick one from the list."
        elif adv < 0:
            error = "Advance received must be a number, e.g. 125000."

        picked, line_err = ([], "") if error else BP.picked_lines(
            f.get("ti_json") or "", boq, max_lines=BQ.MAX_LINES,
            empty_msg=("No lines are ticked. A tax invoice with nothing on it "
                       "is not a document — tick at least one line, or cancel."),
            cap_msg="Raise more than one tax invoice.")
        error = error or line_err
        items, item_err = ([], "") if error else boq_line_items(picked, boq, leg)
        error = error or item_err

        if not error:
            round_on = RO.form_choice(f, legacy=True)
            subtotal, tax_info, grand, total_qty = boq_figures(items, head,
                                                               round_on)
            if adv > grand:
                error = (f"Advance received (₹{adv:,.2f}) is more than the invoice "
                         f"value (₹{grand:,.2f}).")

        # Above the BOQ quantity (17 Nov 2026, §0 81st block): allowed, never
        # silent. Cumulative over this chain's live BOQ tax invoices, derived
        # by summing on `line_id`; one reason for the invoice, or refused.
        if not error and not resuming:
            excess = BX.ti_excess(boq, boq_chain(boq_id), items)
            if excess and not excess_reason:
                error = BX.refusal(excess)

        # ⚠ Same series, same ledger, same scan as the PI-raised invoice
        #   above — a TI raised from a BOQ is an ORDINARY tax invoice in its
        #   own series (§0's fifty-first block), so there is nothing to
        #   special-case here and deliberately no second code path.
        if not error:
            default_seq = SER.next_seq("TI", _fy_of(ti_date))
            # The number as Tally Prime gave it (17 Nov 2026, §0 seventy-ninth
            # block): when typed it IS the number, the series box is not
            # consulted and no series number is spent.
            tally, num_err = TN.validate(f.get(TN.FIELD), coll="invoices",
                                         required=False, may=_tally_may())
            if not tally and not num_err:
                seq_used, num_err = DN.validate(DN.TI, _fy_of(ti_date),
                                                f.get("doc_no_seq"), default_seq,
                                                may_number)
            error = error or num_err

        if not error:
            iid = str(uuid.uuid4())
            ti = {
                "id":  iid,
                "ref": tally or _ref_for(ti_date, seq_used),
                "fy":  _fy_of(ti_date),
                "date": ti_date,

                # ── No proforma and no quotation behind it. The keys are
                #    present and empty, so every reader finds its shape.
                "proforma_id":    "",
                "proforma_ref":   "",
                "proforma_date":  "",
                "quotation_id":   "",
                "quotation_ref":  "",

                # ── The schedule, stored rather than looked up.
                "boq_id":     boq_id,
                "boq_ref":    boq.get("ref", ""),
                "boq_rev_no": int(boq.get("rev_no") or 0),
                "boq_leg":    leg,
                "project_id": boq_project_id(boq),

                **boq_customer(boq),

                "line_items":  items,
                "subtotal":    subtotal,
                "tax_type":    head,
                "tax_info":    tax_info,
                "grand_total": grand,
                "round_off":   round(grand - subtotal - float(tax_info.get("total") or 0.0), 2),
                RO.FIELD:      round_on,
                "total_qty":   total_qty,

                "place_of_supply": pos,
                "pos_code":        GST_STATE_CODES[pos],
                "reverse_charge":  f.get("reverse_charge") == "1",

                "advance_received": adv,
                "net_payable":      round(grand - adv, 2),

                "po_number":        (f.get("po_number") or "").strip(),
                "po_date":          (f.get("po_date") or "").strip(),
                "dispatch_through": (f.get("dispatch_through") or "").strip(),
                "dispatch_doc_no":  (f.get("dispatch_doc_no") or "").strip(),
                "vehicle_no":       (f.get("vehicle_no") or "").strip().upper(),
                "eway_bill_no":     (f.get("eway_bill_no") or "").strip(),
                "payment_terms":    (f.get("payment_terms") or "").strip(),
                "notes":            (f.get("notes") or "").strip(),

                "company_branch": boq.get("company_branch", ""),
                "auth_signatory": boq.get("auth_signatory", ""),
            }
            BX.stamp(ti, excess, excess_reason)
            STORE["invoices"][iid] = ti
            # B6 — the creator, captured at the write site. See approval.py.
            approval.stamp_creator(ti)
            DN.note_used(DN.TI, ti["fy"], seq_used)
            DN.record_override(ti, _ref_for(ti_date, default_seq), ti["ref"],
                               _actor_id())
            return redirect(url_for("invoice.view_invoice", id=iid,
                                    msg=f"Tax invoice {ti['ref']} created against "
                                        f"{boq.get('ref') or 'the schedule'}.",
                                    type="success"))

        chosen, qty_of = boq_replay(f.get("ti_json") or "")
    if resuming:
        chosen, qty_of = boq_replay(f.get("ti_json") or "")

    def _v(name: str, fallback: str = "") -> str:
        if is_post:
            return (f.get(name) or "").strip()
        return str(fallback or "").strip()

    # Place of supply defaults to where the work is: the site when it differs
    # from billing, else the billing State — on the form only, as always.
    pos_default = ""
    if not boq.get("ship_same") and boq.get("ship_state"):
        pos_default = boq.get("ship_state", "")
    if pos_default not in GST_STATE_CODES:
        pos_default = boq.get("bill_state", "")
    if pos_default not in GST_STATE_CODES:
        pos_default = ""

    v_date     = _v("date", _today())
    v_pos      = _v("place_of_supply", pos_default)
    v_po_no    = _v("po_number")
    v_po_date  = _v("po_date")
    v_adv      = _v("advance_received", "0.00")
    v_dispatch = _v("dispatch_through")
    v_doc_no   = _v("dispatch_doc_no")
    v_vehicle  = _v("vehicle_no")
    v_eway     = _v("eway_bill_no")
    v_pay      = _v("payment_terms", boq.get("payment_terms", ""))
    v_notes    = _v("notes")
    rc_checked = ("checked" if (f.get("reverse_charge") == "1" if is_post
                                else DEFAULT_REVERSE_CHARGE) else "")

    # ── What else already bills this schedule — surfaced, never blocked ───
    # Read off STORE directly with the status matched literally: this module
    # may not import `ra.py` (§2b), and the RA strip on `/boq/view` reads the
    # same collection the same way.
    chain = boq_chain(boq_id)
    ras = sorted((r for r in (STORE.get("ra_bills") or {}).values()
                  if str(r.get("boq_id") or "") in chain
                  and str(r.get("status") or "").strip().lower() != "cancelled"),
                 key=lambda r: int(r.get("ra_no") or 0))
    tis = sorted(((i, t) for i, t in STORE["invoices"].items()
                  if str(t.get("boq_id") or "") in chain
                  and str(t.get("status") or "") != "cancelled"),
                 key=lambda kv: kv[1].get("ref", ""))
    dup_bits = []
    if ras:
        dup_bits.append(
            f"<b>{len(ras)} RA bill{'s' if len(ras) != 1 else ''} already "
            f"claim{'' if len(ras) != 1 else 's'} on this schedule</b> ("
            + ", ".join(f"RA{int(r.get('ra_no') or 0)} {P.esc(r.get('leg'))}"
                        for r in ras)
            + "). An RA bill is itself a tax invoice: invoicing the same work "
              "here as well bills it twice, and nothing on this form counts the "
              "two against each other.")
    if tis:
        dup_bits.append(
            "<b>Tax invoices already raised from this schedule:</b> "
            + ", ".join(
                f'<a href="{url_for("invoice.view_invoice", id=i)}">{P.esc(t.get("ref"))}</a>'
                f' ({boq_leg_label(t.get("boq_leg"))})' for i, t in tis)
            + ". A second invoice for the same supply is a duplicate.")
    dup_html = ""
    if dup_bits:
        dup_html = ('<div class="boq-dup">'
                    + "".join(f"<p>{b}</p>" for b in dup_bits) + "</div>")

    tax_msg = _tax_warning(v_pos, head)
    warn_html = ""
    if tax_msg:
        warn_html = ('<div class="gst-warn"><p><b>Tax head may not match the '
                     f'place of supply.</b> {P.esc(tax_msg)} Choose the head that '
                     'fits before raising it — it is not corrected for you.</p></div>')

    back = url_for("boq.view_boq", id=boq_id)

    _default_seq, ti_number_html = _number_control(
        v_date, f.get("doc_no_seq") if is_post else "", may_number)

    template = f"""<!DOCTYPE html><html lang="en">
    <head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
    <title>{B.page_title("Tax Invoice from BOQ")}</title>{B.HEAD_ICON}
    {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{PROFORMA_STYLES}{INVOICE_STYLES}{FROM_BOQ_FORM_STYLES}{DN.NUMBER_STYLES}</head>
    <body>{_nav()}
    <main>
      <div class="page-top">
        <h1>Tax Invoice <span>from BOQ</span></h1>
        <div style="display:flex;gap:.7rem;">
          <a href="{back}" class="btn btn-ghost">&#8592; {P.esc(boq.get('ref'))}</a>
          <a href="{url_for("invoice.list_invoices")}" class="btn btn-ghost">All Tax Invoices</a>
        </div>
      </div>

      {_alert(error, "error")}

      <div class="src-note">
        From bill of quantities <b>{P.esc(boq.get('ref'))}</b>
        &middot; {P.esc(boq.get('project_name'))} &middot; {P.esc(_customer_of(boq))}
        <div class="sn-sub">Consecutive within FY {P.esc(_fy_of(v_date))}, as
          Rule 46 requires.</div>
      </div>

      {dup_html}
      {warn_html}

      <form method="POST" action="{url_for("invoice.from_boq", boq_id=boq_id)}"
            onsubmit="return saveJSON();">
        <input type="hidden" name="ti_json" id="ti_json" value=""/>

        <div class="form-section">
          <div class="section-title">Invoice</div>
          <div class="fg3">
            <div class="form-group">
              <label for="doc_no_seq">Invoice No.</label>
              {ti_number_html}
              {_tally_box(request.form.get(TN.FIELD) or "", creating=True)}
            </div>
            <div class="form-group">
              <label for="date">Invoice Date *</label>
              <input type="date" id="date" name="date" value="{P.esc(v_date)}" required/>
            </div>
            <div class="form-group">
              <label for="po_number">Customer PO / Work Order No.</label>
              <input type="text" id="po_number" name="po_number" value="{P.esc(v_po_no)}"
                     placeholder="their order number"/>
            </div>
            <div class="form-group">
              <label for="po_date">Customer PO Date</label>
              <input type="date" id="po_date" name="po_date" value="{P.esc(v_po_date)}"/>
            </div>
          </div>
          <div class="fg2" style="margin-top:.9rem;">{boq_choice_html(leg, head)}
          </div>
        </div>

        <div class="form-section">
          <div class="section-title">GST particulars</div>
          <div class="fg2">
            <div class="form-group">
              <label for="place_of_supply">Place of Supply *</label>
              {_sel_keep("place_of_supply", _POS_STATES, v_pos)}
              <small class="field-hint">The State where the work is delivered.
                It decides IGST (inter-State) against CGST + SGST (intra-State),
                and prints with its GST State code.</small>
            </div>
            <div class="form-group">
              <label for="reverse_charge">Reverse Charge</label>
              <label style="display:flex;align-items:center;gap:.5rem;font-weight:500;
                            text-transform:none;letter-spacing:0;">
                <input type="checkbox" id="reverse_charge" name="reverse_charge"
                       value="1" {rc_checked} style="width:auto;"/>
                Tax is payable on reverse charge basis
              </label>
              <small class="field-hint">The declaration prints either way — Rule
                46 requires the status on the face of the invoice.</small>
            </div>
          </div>
        </div>

        <div class="form-section">
          <div class="section-title">Settlement</div>
          <div class="adv-row">
            <div class="form-group" style="max-width:220px;">
              <label for="advance_received">Advance Already Received (&#8377;)</label>
              <input type="number" id="advance_received" name="advance_received"
                     value="{P.esc(v_adv)}" min="0" step="0.01"/>
            </div>
            <div class="adv-out">
              Anything already received against this work &mdash; it is shown as
              an adjustment, and the invoice is still raised for the full value
              of what was supplied.
            </div>
          </div>
          {RO.checkbox_html(RO.form_choice(f, legacy=True) if is_post else True)}
        </div>

        <div class="form-section">
          <div class="section-title">Despatch</div>
          <div class="fg2">
            <div class="form-group">
              <label for="dispatch_through">Dispatch Through</label>
              {_sel_keep("dispatch_through", _DISPATCH, v_dispatch)}
            </div>
            <div class="form-group">
              <label for="dispatch_doc_no">LR / Docket No.</label>
              <input type="text" id="dispatch_doc_no" name="dispatch_doc_no"
                     value="{P.esc(v_doc_no)}" placeholder="transporter's consignment note"/>
            </div>
            <div class="form-group">
              <label for="vehicle_no">Vehicle No.</label>
              <input type="text" id="vehicle_no" name="vehicle_no"
                     value="{P.esc(v_vehicle)}" placeholder="e.g. MH 04 AB 1234"/>
            </div>
            <div class="form-group">
              <label for="eway_bill_no">E-Way Bill No.</label>
              <input type="text" id="eway_bill_no" name="eway_bill_no"
                     value="{P.esc(v_eway)}" placeholder="12 digits, where applicable"/>
            </div>
            <div class="form-group">
              <label for="payment_terms">Payment Terms</label>
              {_sel_keep("payment_terms", _PAY_TERMS, v_pay)}
            </div>
            <div class="form-group">
              <label for="notes">Note on the invoice <span style="font-weight:500;text-transform:none;">(optional)</span></label>
              <input type="text" id="notes" name="notes" value="{P.esc(v_notes)}"
                     placeholder="e.g. Supply for Basement 1, first lot"/>
            </div>
          </div>
        </div>
{boq_grid(boq, chosen, qty_of, "ti_json", "tax invoice")}
        {BX.warning_html(excess, excess_reason)}<div class="form-actions">
          <button type="submit" class="btn">Raise Tax Invoice</button>
          <a href="{back}" class="btn btn-ghost">Cancel</a>
        </div>
      </form>
      {FD.script('form[action*="/invoice/from-boq/"]', "tax invoice", resumed=resuming)}

      <footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE} · tax invoice</p></footer>
    </main></body></html>"""
    return _page(template)


# =============================================================================
# EDIT AFTER ISSUE — a standalone tax invoice (31 Oct 2026, §0 sixty-fourth)
# =============================================================================
#
# Manas's ruling, 31 October 2026: an ISSUED tax invoice raised from a proforma
# or from a BOQ is editable — **every field except the number**. The number is
# a GST serial and is locked: the field is drawn as text and nothing on the
# POST is read for it. Because the serial carries its financial year, the
# date may move only WITHIN that year (a date in another year would print a
# number from the wrong series).
#
# ⚠ Every change is logged on the record (`editlog.record()`: who, when,
#   field, before → after) and the amber band *Edited after issue on <date> by
#   <user>* is drawn on `/invoice/view` above `.doc-outer` — screen only, the
#   print carries no band.
# ⚠ **A cancelled invoice is locked** — its lines are the record of what was
#   cancelled. An APPROVED one is locked by `approval.can_modify()` as every
#   other approvable document is.
# ⚠ A tax invoice generated from an RA bill or a merged RA set is not here:
#   it lives on the bill / the set and is edited (text fields only) there.

TI_EDIT_FIELDS = (
    ("date", "Invoice date"), ("place_of_supply", "Place of supply"),
    ("reverse_charge", "Reverse charge"), ("po_number", "Customer PO No."),
    ("po_date", "Customer PO date"), ("dispatch_through", "Dispatch through"),
    ("dispatch_doc_no", "Dispatch document no."), ("vehicle_no", "Vehicle no."),
    ("eway_bill_no", "E-way bill no."), ("payment_terms", "Payment terms"),
    ("notes", "Note"), ("advance_received", "Advance received"),
    ("tax_type", "Tax head"), ("round_off_on", "Round off to nearest rupee"),
    ("subtotal", "Subtotal"), ("grand_total", "Invoice value"),
) + _PF.PARTY_FIELDS


def can_edit(ti: dict) -> tuple:
    """`(allowed, why)` — the one answer the button and the route both ask."""
    if str(ti.get("status") or "") == "cancelled":
        return False, ("A cancelled tax invoice cannot be edited — it is the "
                       "record of what was cancelled.")
    return approval.can_modify("invoice", ti)


def _ti_parent_sources(ti: dict, default_gst: float) -> list:
    """
    The lines a TI's create path copies from — its proforma's, or its BOQ's —
    offered on the EDIT form (2 Nov 2026, the full-edit pass).
    """
    pi = (STORE.get("proformas") or {}).get(str(ti.get("proforma_id") or ""))
    if pi:
        return _PF.LE.parent_sources(pi.get("line_items") or [],
                                     f"Proforma {pi.get('ref') or ''}", default_gst)
    return _PF._parent_sources({"boq_id": ti.get("boq_id")}, default_gst)


@invoice_bp.route("/edit/<id>", methods=["GET", "POST"])
def edit_invoice(id: str):
    """Correct an issued standalone tax invoice. See EDIT AFTER ISSUE above."""
    ti = STORE["invoices"].get(id)
    if not ti:
        return redirect(url_for("invoice.list_invoices",
                                msg="Tax invoice not found.", type="error"))
    allowed, why = can_edit(ti)
    if not allowed:
        return redirect(url_for("invoice.view_invoice", id=id, msg=why, type="error"))
    f = request.form
    is_post = request.method == "POST"
    error = ""
    default_gst = _PF.LE.uniform_gst(ti.get("tax_type", "exempt"), ti.get("tax_info") or {})
    stored = list(ti.get("line_items") or [])
    # Above the BOQ quantity (17 Nov 2026, §0 81st block) — a tax invoice
    # raised from a BOQ keeps the rule when its lines are edited, or creating
    # it and then editing it would walk round the warning.
    excess = list(ti.get(BX.LINES_KEY) or [])
    excess_reason = (BX.read_reason(f) if request.method == "POST"
                     else str(ti.get(BX.REASON_KEY) or ""))
    head_keys = ("date", "place_of_supply", "po_number", "po_date", "dispatch_through",
                 "dispatch_doc_no", "vehicle_no", "eway_bill_no", "payment_terms", "notes")
    if is_post:
        v = {k: (f.get(k) or "").strip() for k in head_keys}
        v["vehicle_no"] = v["vehicle_no"].upper()
        tax_type = (f.get("tax_type") or "").strip()
        if tax_type not in dict(_PF.TAX_HEADS):
            tax_type = "exempt"
        adv = _money(f.get("advance_received"), 0.0)
        # The Tally number on an ISSUED invoice (17 Nov 2026, §0 79th block).
        ti_was = str(ti.get("ref") or "")
        ti_now, error = (TN.validate(f.get(TN.FIELD), current=ti_was, coll="invoices",
                                     rec_id=id, may=_tally_may())
                         if TN.FIELD in f else (ti_was, ""))
        if error:
            pass
        elif not v["date"]:
            error = "Invoice date is required."
        elif ti.get("fy") and _fy_of(v["date"]) != ti.get("fy"):
            error = (f"The invoice number {P.esc(ti.get('ref'))} belongs to financial "
                     f"year {P.esc(ti.get('fy'))}, and the number cannot change — so "
                     f"the date has to stay inside that year.")
        elif v["place_of_supply"] not in GST_STATE_CODES:
            error = "Place of supply is required — pick a GST State from the list."
        elif adv < 0:
            error = "Advance received must be a number, e.g. 125000."
        lines = []
        if not error:
            lines, error = _PF.LE.parse(f.get(_PF.LE.FIELD), stored, default_gst=default_gst)
        if not error:
            round_on = RO.form_choice(f, legacy=RO.is_on(ti, True))
            subtotal, tax_info, grand, ro, total_qty = _PF.LE.tax_figures(lines, tax_type, round_on)
            if adv > grand:
                error = (f"Advance received (₹{adv:,.2f}) is more than the invoice "
                         f"value (₹{grand:,.2f}).")
        if not error and ti.get("boq_id") and not ti.get("proforma_id"):
            boq_src = (STORE.get("boqs") or {}).get(str(ti.get("boq_id")))
            excess = (BX.ti_excess(boq_src, BQ.chain_ids(str(ti.get("boq_id"))),
                                   lines, exclude_id=id) if boq_src else [])
            if excess and not excess_reason:
                error = BX.refusal(excess)
        if not error:
            before, before_lines = dict(ti), [dict(r) for r in stored]
            ti.update(v)
            ti.update(_PF.party_from_form(f))
            ti.update({
                "pos_code": GST_STATE_CODES[v["place_of_supply"]],
                "reverse_charge": f.get("reverse_charge") == "1",
                "line_items": lines, "subtotal": subtotal, "tax_type": tax_type,
                "tax_info": tax_info, "grand_total": grand, "round_off": ro,
                RO.FIELD: round_on, "total_qty": total_qty,
                "advance_received": adv, "net_payable": round(grand - adv, 2),
            })
            if ti.get("boq_id") and not ti.get("proforma_id"):
                BX.stamp(ti, excess, excess_reason)
            changes = (_PF.EL.diff(before, ti, TI_EDIT_FIELDS)
                       + _PF.EL.line_diff(before_lines, lines, default_gst))
            _PF.EL.record(ti, changes, _actor_id())
            n = len(changes)
            if TN.record_change(ti, ti_was, ti_now, _actor_id()):
                TN.keep_counter("TI", str(ti.get("fy") or ""),
                                lambda: ti.__setitem__("ref", ti_now))
                n += 1
            return redirect(url_for("invoice.view_invoice", id=id,
                                    msg=(f"Tax invoice {ti['ref']} updated — {n} change"
                                         f"{'' if n == 1 else 's'} logged." if n else
                                         "Nothing changed."), type="success"))
        rows = _PF.LE.posted_rows(f.get(_PF.LE.FIELD))
        vals = dict(v, tax_type=tax_type, advance_received=(f.get("advance_received") or ""),
                    reverse_charge=f.get("reverse_charge") == "1", **_PF.party_from_form(f))
        round_shown = RO.form_choice(f, legacy=RO.is_on(ti, True))
    else:
        rows = _PF.LE.rows_for_form(stored, default_gst)
        vals = {k: str(ti.get(k) or "") for k in head_keys}
        vals.update({k: ti.get(k, "") for k, _l in _PF.PARTY_FIELDS})
        vals["tax_type"] = ti.get("tax_type", "exempt")
        vals["advance_received"] = f"{float(ti.get('advance_received') or 0.0):.2f}"
        vals["reverse_charge"] = bool(ti.get("reverse_charge"))
        round_shown = RO.is_on(ti, True)

    def box(name, label, kind="text", extra=""):
        return (f'<div class="form-group"><label for="{name}">{label}</label>'
                f'<input type="{kind}" id="{name}" name="{name}" value="{P.esc(vals.get(name))}"{extra}/></div>')
    tax_opts = "".join(f'<option value="{k}"{" selected" if k == vals.get("tax_type") else ""}>{lbl}</option>'
                       for k, lbl in _PF.TAX_HEADS)
    view_url = url_for("invoice.view_invoice", id=id)
    action = url_for("invoice.edit_invoice", id=id)
    rc = " checked" if vals.get("reverse_charge") else ""
    template = f"""<!DOCTYPE html><html lang="en">
    <head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
    <title>{B.page_title("Edit " + str(ti.get("ref")))}</title>{B.HEAD_ICON}
    {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{PROFORMA_STYLES}</head>
    <body>{_nav()}
    <main>
      <div class="page-top">
        <h1>Edit <span>{P.esc(ti.get("ref"))}</span></h1>
        <a href="{view_url}" class="btn btn-ghost">&#8592; Back to the tax invoice</a>
      </div>
      {_alert(error, "error")}
      <div class="form-hint" style="margin:0 0 1rem;"><span class="fh-icon">&#9888;</span>
        <span>This invoice has been issued. Every change you save is <b>logged</b> on it
        (who, when, before &rarr; after) and shown on screen; the printed copy carries
        no mark. The number may be set to the one Tally Prime gave.</span></div>
      <form method="POST" action="{action}">
        <div class="form-section">
          <div class="section-title">Invoice</div>
          <div class="fg3">
            {_tally_box((f.get(TN.FIELD) if is_post else None) or str(ti.get("ref") or ""))}
            {box("date", "Invoice Date *", "date", " required")}
            <div class="form-group"><label for="place_of_supply">Place of Supply *</label>
              {_sel_keep("place_of_supply", _POS_STATES, vals.get("place_of_supply", ""))}</div>
            {box("po_number", "Customer PO No.")}
            {box("po_date", "Customer PO Date", "date")}
            {box("advance_received", "Advance received (&#8377;)", "text", ' inputmode="decimal"')}
          </div>
          <label style="display:flex;gap:.4rem;align-items:center;margin:.6rem 0;">
            <input type="checkbox" name="reverse_charge" value="1"{rc}/> Tax payable on reverse charge
          </label>
        </div>
        {_PF.party_form_html(vals)}
        <div class="form-section">
          <div class="section-title">Movement and terms</div>
          <div class="fg3">
            <div class="form-group"><label for="dispatch_through">Dispatch Through</label>
              {_sel_keep("dispatch_through", _DISPATCH, vals.get("dispatch_through", ""))}</div>
            {box("dispatch_doc_no", "Dispatch Doc No.")}
            {box("vehicle_no", "Vehicle No.")}
            {box("eway_bill_no", "E-way Bill No.")}
            <div class="form-group"><label for="payment_terms">Payment Terms</label>
              {_sel_keep("payment_terms", _PAY_TERMS, vals.get("payment_terms", ""))}</div>
            {box("notes", "Note on the invoice")}
          </div>
        </div>
        <div class="form-section">
          <div class="section-title">Lines</div>
          <div class="form-group" style="max-width:280px;"><label for="tax_type">Tax head</label>
            <select id="tax_type" name="tax_type">{tax_opts}</select></div>
          {_PF.LE.editor_html(rows, form_selector='form[action$="' + action + '"]',
                              sources=_ti_parent_sources(ti, default_gst))}
          {RO.checkbox_html(round_shown)}
        </div>
        {BX.warning_html(excess, excess_reason)}<div class="form-actions">
          <button type="submit" class="btn">Save changes</button>
          <a href="{view_url}" class="btn btn-ghost">Cancel</a>
        </div>
      </form>
    </main></body></html>"""
    return _page(template)


@invoice_bp.route("/view/<id>")
def view_invoice(id: str):
    """
    The printed GST tax invoice.

    Same A4 sheet as the quotation and the proforma (VIEW_DOC_STYLES) — same
    letterhead band, same items table, same print rules. What differs is what
    Rule 46 requires and the other two never carried: the copy caption, the
    place of supply with its State code, the reverse-charge declaration, the
    per-line HSN, the despatch details and the certification above the
    signature.

    ``?copy=`` selects which copies to render — ``original``, ``duplicate`` or
    ``triplicate`` for one copy on its own (reprinting a lost one), and
    ``all`` — **the default from 30 September 2026, and what any other value
    means** — for one print run that produces the full set on three pages.
    Until then the default was ``original`` alone. This page is the tax
    invoice's print route (there is no other), which is why a `/view` URL
    carries copies here and on no other document.
    """
    ti = STORE["invoices"].get(id)
    if not ti:
        return redirect(url_for("invoice.list_invoices",
                                msg="Tax invoice not found.", type="error"))

    copy_arg = DS.copy_choice(request.args.get("copy"), DS.COPIES_TAX_INVOICE)

    # ── Line-item rows — same treatment as the other two documents, plus the
    #    HSN cell, which is the one column a tax invoice cannot leave blank.
    sno, total_qty, table_rows = 0, 0.0, ""
    for row in ti.get("line_items", []):
        # A clause or leg band on an invoice raised from a BOQ (22 October
        # 2026): words only, not numbered, no HSN chip. No other TI has one.
        if row.get("is_header"):
            table_rows += boq_heading_row(row)
            continue
        sno += 1
        depth   = row.get("depth", 0)
        row_cls = "row-assembly" if row.get("type") == "assembly" else "row-item"
        indent  = "indent-1" if depth == 1 else ("indent-2" if depth >= 2 else "")
        if depth == 0:
            total_qty += float(row.get("qty") or 0)

        table_rows += f"""
        <tr class="{row_cls}">
          <td class="c-sno">{sno}</td>
          <td class="c-partno">{P.esc(row.get('part_no'))}</td>
          <td class="c-desc {indent}">{P.esc(row.get('name'))}{_PF.LE.print_note(row)}</td>
          <td class="c-hsn">{_hsn_cell(row.get('hsn'))}</td>
          <td class="c-qty">{_fmt_qty(float(row.get('qty') or 0))}</td>
          <td class="c-unit">{P.esc(row.get('unit'))}</td>
          <td class="c-price">{_inr(row.get('price') or 0)}</td>
          <td class="c-total">{_inr(row.get('total') or 0)}</td>
        </tr>"""

    subtotal = float(ti.get("subtotal") or ti.get("grand_total") or 0.0)
    tax_info = ti.get("tax_info") or {"total": 0.0}
    tax_type = ti.get("tax_type", "exempt")
    grand    = float(ti.get("grand_total") or 0.0)
    has_tax  = tax_type != "exempt" and float(tax_info.get("total") or 0) > 0

    # The totals ROWS are `docsheet`'s; what goes in them is this chain's.
    # This block reads a **document-level** `tax_info` dict, which is what the
    # sell chain computes and is not what the RA chain does — that one taxes
    # per rate slab off each claim row's own stored rate. Sharing the rows and
    # not the block is the line ABOUT.md §2b draws, and it is why `ra.py` still
    # may not import this module.
    #
    # "Taxable Value", not "Subtotal": on a tax invoice this figure is the base
    # the tax was computed on, and that is the term the customer's accounts
    # team and the GST return both use for it.
    if has_tax:
        table_rows += DS.sum_row("Taxable Value", _inr(subtotal))

        rate_keys = {"CGST": "cgst_rate", "SGST": "sgst_rate",
                     "IGST": "igst_rate", "VAT":  "vat_rate"}
        skip_keys = {"total", *rate_keys.values()}
        for tname, tamt in tax_info.items():
            if tname in skip_keys:
                continue
            r = tax_info.get(rate_keys.get(tname, ""), 0)
            rate_label = f" @ {r:g}%" if r else ""
            table_rows += DS.sum_row(f"{tname}{rate_label}", _inr(tamt), indent=12)

    # The rupee round-off (31 Oct 2026) — only on an invoice that stored one,
    # so every tax invoice issued before then prints byte-for-byte as it did.
    if abs(float(ti.get("round_off") or 0.0)) >= 0.005:
        import roundoff as RO
        table_rows += DS.sum_row("Round off", RO.label(ti["round_off"]))

    table_rows += DS.total_row("Invoice Value" if has_tax else "Total",
                               _fmt_qty(total_qty), _inr(grand))

    # ── Header meta ───────────────────────────────────────────────────────
    # An invoice off a BOQ (22 October 2026) — directly, or through a PI
    # raised from one — names its schedule, and drops the labels of documents
    # it never had. Every other invoice's head is exactly as it was.
    boq_ref = ti.get("boq_ref")
    no_pi = bool(boq_ref) and not ti.get("proforma_ref")
    no_q = bool(boq_ref) and not ti.get("quotation_ref")
    meta_col_1 = (
        _meta("Tax Invoice No.",      P.esc(ti.get("ref"))) +
        ("" if no_pi else
         _meta("Against Proforma",    P.esc(ti.get("proforma_ref")))) +
        # The BOQ's ROOT number (29 Oct 2026, §0 fifty-ninth block, B4).
        (_meta("Against BOQ",         P.esc(P.root_ref(boq_ref))) if boq_ref else "") +
        _meta("Buyer's PO No.",       P.esc(ti.get("po_number"))) +
        _meta("Buyer's GSTIN",        P.esc(ti.get("bill_gstin"))) +
        _meta("Mode/Term of Payment", P.esc(ti.get("payment_terms")))
    )
    meta_col_2 = (
        _meta("Date",             P.esc(ti.get("date"))) +
        ("" if no_pi else
         _meta("Proforma Date",   P.esc(ti.get("proforma_date")))) +
        _meta("Buyer's PO Date",  P.esc(ti.get("po_date"))) +
        ("" if no_q else
         _meta("Against Quotation", P.esc(ti.get("quotation_ref")))) +
        _meta("Dispatch Through", P.esc(ti.get("dispatch_through")))
    )

    # ── To / Ship To ──────────────────────────────────────────────────────
    to_display = DS.name_block(ti.get("to"))

    ship_parts = []
    if not ti.get("ship_same"):
        sname = ti.get("ship_acct_name") or ti.get("account_name") or ""
        if sname:                 ship_parts.append(sname)
        if ti.get("ship_addr"):   ship_parts.append(ti["ship_addr"])
        scity = ", ".join(filter(None, [ti.get("ship_city", ""), ti.get("ship_state", "")]))
        if scity or ti.get("ship_pin"):
            ship_parts.append(f"{scity} – {ti.get('ship_pin', '')}".strip(" –"))
        if ti.get("ship_phone"):  ship_parts.append(f"Ph: {ti['ship_phone']}")
        if ti.get("ship_gstin"):  ship_parts.append(f"GSTIN: {ti['ship_gstin']}")

    ship_html = DS.secondary_block("Ship To", chr(10).join(ship_parts))

    # ── The statutory strip: Rule 46(m) and 46(n), on the face of the sheet ──
    pos      = P.esc(ti.get("place_of_supply"))
    pos_code = P.esc(ti.get("pos_code"))
    rc_txt   = "Yes" if ti.get("reverse_charge") else "No"
    gst_strip = f"""
    <div class="gst-strip">
      <span><span class="gs-l">Place of Supply:</span>
            <span class="gs-v">{pos or "&#8212;"}</span></span>
      <span><span class="gs-l">State Code:</span>
            <span class="gs-v">{pos_code or "&#8212;"}</span></span>
      <span><span class="gs-l">Tax payable on reverse charge basis:</span>
            <span class="gs-v">{rc_txt}</span></span>
    </div>"""

    # ── Settlement box ────────────────────────────────────────────────────
    # Only earns its space when an advance was actually adjusted. With nothing
    # received the closing row of the table already is the amount due.
    adv = float(ti.get("advance_received") or 0.0)
    net = float(ti.get("net_payable") or grand)

    if adv > 0:
        set_box = f"""
      <div class="set-box">
        <div class="set-row"><span>Total Invoice Value</span>
             <span class="set-amt">{_inr(grand)}</span></div>
        <div class="set-row"><span>Less: advance received against
             {P.esc(ti.get('proforma_ref')) or P.esc(ti.get('boq_ref')) or "proforma invoice"}</span>
             <span class="set-amt">{_inr(adv)}</span></div>
        <div class="set-row set-net"><span>Net Amount Payable</span>
             <span class="set-amt">{_inr(net)}</span></div>
        <div class="set-words">Net Amount Payable (in words) : {_amount_in_words(net)}</div>
      </div>"""
    else:
        set_box = ""

    # ── Despatch block ────────────────────────────────────────────────────
    # Rendered only when at least one detail was captured — an empty grid of
    # labels reads as an unfinished document, the same reason _meta() leaves a
    # blank value blank rather than printing an em-dash.
    desp_fields = [
        ("Dispatch Through", ti.get("dispatch_through")),
        ("LR / Docket No.",  ti.get("dispatch_doc_no")),
        ("Vehicle No.",      ti.get("vehicle_no")),
        ("E-Way Bill No.",   ti.get("eway_bill_no")),
    ]
    desp_html = ""
    if any(str(v or "").strip() for _l, v in desp_fields):
        kv = "".join(
            f'<span class="dk-l">{lbl}</span><span class="dk-v">{P.esc(val) or "&#8212;"}</span>'
            for lbl, val in desp_fields
        )
        desp_html = f"""
      <div class="desp-box">
        <div class="desp-title">Despatch Details</div>
        <div class="desp-kv">{kv}</div>
      </div>"""

    note_html = ""
    if ti.get("notes"):
        note_html = (f'<div class="ti-note"><span class="tn-lbl">Note:</span> '
                     f'{P.esc(ti["notes"])}</div>')

    tnc_html = "".join(
        f'<li><span class="tnc-num">{i + 1}.</span><span>{t}</span></li>'
        for i, t in enumerate(_build_ti_terms(ti))
    )

    comp_br   = P.esc(ti.get("company_branch")) or B.COMPANY_NAME
    signatory = P.esc(ti.get("auth_signatory")) or P.esc(B.COMPANY_SIGNATORY)

    # ── One complete sheet per copy ───────────────────────────────────────
    # ── The cancellation overprint ───────────────────────────────────────
    #
    # A cancelled tax invoice **still prints**, and that is the point: the
    # number stays spent, so the document is the only thing that explains why
    # the series appears to skip it. It prints marked, in the same shape
    # `ra.print_ra()` marks a withdrawn claim — a diagonal watermark plus a
    # band under the title, neither behind a `@media screen`, because the whole
    # risk is a withdrawn invoice reaching a customer's desk looking live.
    # ⚠ The leading newline lives INSIDE the string, so an invoice that is NOT
    # cancelled renders the sheet byte-for-byte as it always did — the print
    # golden holds that.
    void_html = ""
    if str(ti.get("status") or "") == "cancelled":
        void_html = f"""\n
    <div class="lc-mark lc-cancelled">CANCELLED</div>
    <div class="lc-band lc-cancelled">This tax invoice was cancelled{
        ' on ' + P.esc(ti.get('cancelled_on')) if ti.get('cancelled_on') else ''}{
        ' &mdash; ' + P.esc(ti.get('cancel_reason')) if ti.get('cancel_reason') else ''}.
      It is not a demand for payment and no input tax credit arises on it.
      The number {P.esc(ti.get('ref'))} is <b>not reissued</b> &mdash; it stays
      spent so the statutory series remains consecutive.</div>"""

    def _sheet(copy_label: str) -> str:
        """
        The whole A4 document, labelled for one copy. The cancellation
        overprint is inside it, so every copy carries one.
        """
        return f"""
<div class="quotation-doc">

{DS.sheet_open()}

  <div class="doc-box">
    {DS.doc_title("TAX INVOICE", copy_label)}{void_html}

{DS.party_block("To", to_display, ship_html, meta_col_1, meta_col_2)}

    {gst_strip}

{DS.items_table(DS.SELL_COLUMNS, table_rows)}

{DS.amount_words("Invoice Value (in words)", grand)}
    {set_box}
  </div>

  {desp_html}
  {note_html}

  <div class="tnc-section">
    <div class="tnc-title">Terms and Conditions</div>
    <ol class="tnc-ol">{tnc_html}</ol>
  </div>

  <div class="certify">Certified that the particulars given above are true and
    correct, and that the amount indicated represents the price actually charged
    and that there is no flow of additional consideration directly or indirectly
    from the buyer.</div>

{DS.sig_block(comp_br, signatory)}

{DS.sheet_close()}

</div>"""

    sheets_html = DS.copies(_sheet, DS.COPIES_TAX_INVOICE, copy_arg)

    # ── Screen chrome ─────────────────────────────────────────────────────
    copy_switch = DS.copy_toolbar(
        lambda k: url_for("invoice.view_invoice", id=id, copy=k),
        DS.COPIES_TAX_INVOICE, copy_arg)

    pi_view = (url_for("proforma.view_proforma", id=ti["proforma_id"])
               if ti.get("proforma_id") in STORE["proformas"] else "")
    back_pi = (f'<a href="{pi_view}" class="btn btn-ghost">&#8592; Proforma '
               f'{P.esc(ti.get("proforma_ref"))}</a>' if pi_view else "")
    if not back_pi and ti.get("boq_id") in (STORE.get("boqs") or {}):
        back_pi = (f'<a href="{url_for("boq.view_boq", id=ti["boq_id"])}" '
                   f'class="btn btn-ghost">&#8592; BOQ {P.esc(ti.get("boq_ref"))}</a>')

    # ── Cancel ───────────────────────────────────────────────────────────
    # ⚠ **There is no Delete control here and there must never be one.** A GST
    # invoice number has to stay consecutive; withdrawing one is cancelling it.
    # Gone once already cancelled — there is no un-cancel — and drawn only for
    # somebody `auth.can_reach()` says the gate would admit. Presentation, not
    # the gate: `/invoice/cancel/<id>` refuses a typed URL on its own. The
    # newline and indent live INSIDE the string, so an invoice already
    # cancelled renders the action bar byte-for-byte as it always did.
    import auth as _AUTH
    cancel_btn = ""
    if str(ti.get("status") or "") != "cancelled" and _AUTH.can_reach("invoice.cancel_invoice"):
        cancel_btn = (f'\n    <a href="{url_for("invoice.cancel_invoice", id=id)}" '
                      f'class="btn btn-ghost" '
                      f'style="color:#b91c1c;border-color:#fecaca;">'
                      f'Cancel Invoice</a>')

    # ── HSN (29 October 2026, §0 fifty-ninth block, A1) ──────────────────
    # ⚠ **The note sits ABOVE `.doc-outer`, which `PRINT_EDGE_CSS` withholds
    #   from paper** — it is on screen and never on the customer's copy. Drawn
    #   only when a line is actually missing a code, so a complete invoice is
    #   byte-for-byte what it was. Gone on a cancelled invoice, whose lines
    #   are the record of what was cancelled.
    live = str(ti.get("status") or "") != "cancelled"
    hsn_entries = _hsn_entries(ti)
    hsn_btn, hsn_note = "", ""
    if live and _AUTH.can_reach("invoice.fill_hsn"):
        hsn_btn = (f'\n    <a href="{url_for("invoice.fill_hsn", id=id)}" '
                   f'class="btn btn-ghost">HSN / SAC</a>')
        hsn_note = HF.screen_note(hsn_entries,
                                  url_for("invoice.fill_hsn", id=id),
                                  "tax invoice")
    elif live:
        hsn_note = HF.screen_note(hsn_entries, "", "tax invoice")

    # ── The proforma edited after this invoice was raised (31 Oct 2026,
    # §0 sixty-fourth block) — `proforma.ti_divergence()`, which answers
    # nothing for a proforma never edited, so every page that existed before
    # is byte-for-byte what it was. Above `.doc-outer`: screen only.
    pi_src = STORE["proformas"].get(str(ti.get("proforma_id") or "")) or {}
    edit_bands = (_PF.divergence_band(_PF.ti_divergence(pi_src, ti), "proforma",
                                      "tax invoice", ti.get("ref"))
                  if pi_src else "")
    edit_bands = (_PF.EL.band(ti, "tax invoice") + TN.history_html(ti)
                  + BX.band_html(ti) + edit_bands)
    # The Edit button — for whoever the gate admits, on an invoice that may
    # still be edited. The newline lives inside the string.
    edit_btn = ""
    if can_edit(ti)[0] and _AUTH.can_reach("invoice.edit_invoice"):
        edit_btn = (f'\n    <a href="{url_for("invoice.edit_invoice", id=id)}" '
                    f'class="btn btn-ghost">&#9998;&nbsp;Edit</a>')

    template = f"""<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title(str(ti.get('ref')) + " Tax Invoice")}</title>
  {B.HEAD_ICON}
  {DS.SHEET_STYLES}{PROFORMA_STYLES}{INVOICE_STYLES}{DS.COPY_STYLES}{HF.NOTE_CSS if hsn_note else ""}
</head>
<body>{approval.print_block("invoice", ti)}
<main>

<div class="screen-acts">
  <h1 style="font-size:1.35rem;font-weight:700;letter-spacing:-.3px;">
    Tax Invoice <span style="color:var(--brand);">{P.esc(ti.get('ref'))}</span>
  </h1>
  <div style="display:flex;gap:.7rem;flex-wrap:wrap;align-items:center;">
    {copy_switch}
    {back_pi}
    <a href="{url_for("invoice.list_invoices")}" class="btn btn-ghost">All Tax Invoices</a>{edit_btn}{hsn_btn}{cancel_btn}
    <button class="btn" onclick="window.print()">&#128438;&nbsp;Print</button>
  </div>
</div>

{_alert(request.args.get("msg"), request.args.get("type", "success"))}
{hsn_note}{edit_bands}
<div class="doc-outer">
{sheets_html}
</div>

<footer style="margin-top:1.75rem;">
  <p>{B.COMPANY_NAME} · {B.APP_SUBTITLE} · tax invoice</p>
</footer>
</main>
</body></html>"""
    return _page(template)


def _hsn_entries(ti: dict) -> list:
    """Every line that can carry an HSN, numbered as the sheet numbers them."""
    out, sno = [], 0
    for n, r in enumerate(ti.get("line_items") or []):
        if r.get("is_header"):
            continue
        sno += 1
        out.append(HF.entry(f"li:{n}", sno, str(r.get("part_no") or ""),
                            str(r.get("name") or ""), r))
    return out


@invoice_bp.route("/hsn/<id>", methods=["GET", "POST"])
def fill_hsn(id: str):
    """
    Fill a blank HSN on an ISSUED tax invoice (29 October 2026, §0
    **fifty-ninth** block, A1) — the ordinary one and the one raised from a
    BOQ, which is the same record in the same collection.

    ⚠ **A tax invoice has no draft state and never will**, so the rule is
      **fill blanks only** with no branch at all: `HF.editable(False, …)`. A
      code already on a statutory record has reached the customer's GSTR-2B
      and is not ours to move; a **blank** one is a line the customer cannot
      claim input tax credit on, which is Rule 46(g) and the whole reason this
      page exists. Every fill goes on the invoice's own `hsn_trail` — who,
      when, which line, what value.

    ⚠ **A CANCELLED invoice is refused.** Its number is spent and its record
      is the evidence of why; filling a code on it would edit history.

    `invoice.create` — the Pictures page's precedent one document along.
    **No permission was minted.**
    """
    ti = STORE["invoices"].get(id)
    if not ti:
        return redirect(url_for("invoice.list_invoices",
                                msg="Tax invoice not found.", type="error"))
    if str(ti.get("status") or "") == "cancelled":
        return redirect(url_for("invoice.view_invoice", id=id, type="error",
                                msg="That tax invoice is cancelled. Its lines "
                                    "are the record of what was cancelled and "
                                    "are not editable."))
    here = url_for("invoice.fill_hsn", id=id)
    entries = _hsn_entries(ti)

    if request.method == "POST":
        import auth as _AUTH
        who = str((_AUTH.current_user() or {}).get("username") or "")
        msg, err = HF.apply_post(request.form, entries, False, ti, who,
                                 "tax invoice")
        return redirect(url_for("invoice.fill_hsn", id=id, msg=msg or err,
                                type="error" if err else "success"))

    return _page(f"""<!DOCTYPE html><html lang="en">
    <head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
    <title>{B.page_title(str(ti.get('ref')) + " HSN")}</title>{B.HEAD_ICON}
    {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{PROFORMA_STYLES}{INVOICE_STYLES}{HF.NOTE_CSS}</head>
    <body>{_nav()}
    <main>
      <div class="page-top">
        <h1>HSN / SAC &middot; <span>{P.esc(ti.get('ref'))}</span></h1>
        <div style="display:flex;gap:.7rem;">
          <a href="{url_for('invoice.view_invoice', id=id)}" class="btn btn-ghost">&#8592; Back to the invoice</a>
        </div>
      </div>

      {_alert(request.args.get("msg"), request.args.get("type", "success"))}

      <form method="POST" action="{here}">
      <div class="form-section">
        <div class="section-title">Fill a blank code</div>
        <p class="frozen-hint" style="margin:0 0 1rem;">
          Rule 46(g) makes HSN/SAC mandatory, and a line without one costs the
          customer the input tax credit on it. Only a <b>blank</b> code can be
          filled: one already printed on this invoice has reached the customer
          and stays as it is. A blank prints as a dash. Nothing else on the
          invoice &mdash; no figure, no quantity, no total &mdash; is reachable
          from here, and every fill is recorded below.
        </p>
        {HF.rows_html(entries, here, is_draft=False)}
        <div class="set-actions" style="display:flex;gap:.75rem;margin-top:1.2rem;">
          <button type="submit" class="btn">Save codes</button>
          <a href="{url_for('invoice.view_invoice', id=id)}" class="btn btn-ghost">Cancel</a>
        </div>
      </div>
      </form>
      {HF.trail_html(ti)}

      <footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE} · tax invoice</p></footer>
    </main></body></html>""")


@invoice_bp.route("/cancel/<id>", methods=["GET", "POST"])
def cancel_invoice(id: str):
    """
    Withdraw a tax invoice. **There is no delete route here, and there must
    never be one.**

    A GST invoice number has to run consecutively. Deleting one leaves an
    unaccounted gap in a statutory series, and the gap is not explainable after
    the fact — which is why `cascade.py` treats reaching `invoices` as a hard
    stop and refuses to cascade past one, and why this route exists at all.

    Cancelling keeps everything: the record stays, its figures stay exactly as
    raised, `ref` stays spent, and the document still prints — over a CANCELLED
    overprint, because a withdrawn invoice is the only thing that explains why
    the series appears to skip that number. **There is no un-cancel**, the same
    contract `ra.cancel_ra()` has.

    ⚠ **A reason is required**, for the reason `ra.cancel_ra()` states: six
    months later the only remaining question is why the number is missing from
    the run, and the reason is the only thing that will answer it.

    GET renders the confirmation and changes nothing; POST cancels.
    """
    ti = STORE["invoices"].get(id)
    if not ti:
        return redirect(url_for("invoice.list_invoices",
                                msg="That tax invoice no longer exists.",
                                type="error"))

    if str(ti.get("status") or "") == "cancelled":
        return redirect(url_for("invoice.view_invoice", id=id, type="error",
                                msg="That tax invoice is already cancelled. "
                                    "There is no un-cancel."))

    error = ""
    if request.method == "POST":
        reason = (request.form.get("cancel_reason") or "").strip()
        if not reason:
            error = ("Say why this invoice is being cancelled. The number "
                     "stays spent forever, so the reason is the only thing "
                     "that will explain the gap in the series later.")
        else:
            ti["status"] = "cancelled"
            ti["cancelled_on"] = ((request.form.get("cancelled_on") or "").strip()
                                  or _date.today().isoformat())
            ti["cancel_reason"] = reason
            return redirect(url_for(
                "invoice.view_invoice", id=id, type="success",
                msg=f"Tax invoice {ti.get('ref')} cancelled. Its number is not reissued."))

    today = _date.today().isoformat()
    n_lines = sum(1 for li in ti.get("line_items", []) if not li.get("is_header"))
    return _page(f"""<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title("Cancel " + str(ti.get('ref') or ''))}</title>
  {B.HEAD_ICON}
  {BASE_STYLES}{QUOTATION_STYLES}{P.PIPELINE_STYLES}{PROFORMA_STYLES}{INVOICE_STYLES}{cascade.CASCADE_STYLES}
</head>
<body>
{_nav()}
<main>
  <div class="page-top">
    <h1>Cancel <span style="color:var(--brand);">{P.esc(ti.get('ref'))}</span></h1>
  </div>
  {_alert(error, "error") if error else ""}

  <div class="cas-box">
    <h2>&#9888; This cannot be undone</h2>
    <div class="cas-line">
      You are about to cancel tax invoice <b>{P.esc(ti.get('ref'))}</b>,
      raised {P.esc(ti.get('date'))} on
      <b>{P.esc(_customer_of(ti)) or 'an unnamed customer'}</b>, covering
      <b>{n_lines} line{"" if n_lines == 1 else "s"}</b> and totalling
      <b>{_inr(ti.get('grand_total') or 0.0)}</b>.<br/><br/>
      The invoice is <b>not deleted</b>, and it cannot be. It keeps its
      figures, it still prints as a record with a CANCELLED overprint, and it
      <b>keeps the number {P.esc(ti.get('ref'))}</b> &mdash; a GST series has
      to stay consecutive, so the next invoice takes the next number exactly
      as if this one still stood.<br/><br/>
      <b>There is no un-cancel.</b>
    </div>
  </div>

  <form method="POST" action="{url_for('invoice.cancel_invoice', id=id)}">
    <div class="form-section">
      <div class="fg2">
        <div class="form-group">
          <label for="cancel_reason">Why is it being cancelled?</label>
          <input type="text" id="cancel_reason" name="cancel_reason"
                 value="{P.esc(request.form.get('cancel_reason') or '')}"
                 placeholder="e.g. raised against the wrong customer, superseded"/>
        </div>
        <div class="form-group">
          <label for="cancelled_on">Cancelled on</label>
          <input type="date" id="cancelled_on" name="cancelled_on"
                 value="{P.esc(request.form.get('cancelled_on') or today)}"/>
        </div>
      </div>
    </div>
    <div style="display:flex;gap:.7rem;">
      <button type="submit" class="btn">Cancel {P.esc(ti.get('ref'))}</button>
      <a href="{url_for('invoice.view_invoice', id=id)}" class="btn btn-ghost">Keep it</a>
    </div>
  </form>

  <footer><p>{B.COMPANY_NAME} · {B.APP_SUBTITLE} · tax invoice</p></footer>
</main>
</body></html>""")
