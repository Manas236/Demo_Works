"""
receipt.py — Payments RECEIVED against an RA bill
=================================================
The third link in the BOQ chain, and the first one that is about money coming
back rather than money being claimed:

    BOQ ──► RA bill 1 ──► RA bill 2 ──► …
                 │
                 └──► receipt, receipt, …          money IN

An **RA bill** is a claim: what we say we are owed. A **receipt** is a payment:
what the main contractor actually paid, when, and how. Until this module
existed, nothing in this app recorded a payment at all — ABOUT.md §3's warning
on the proforma ("Invoiced, not received. Nothing in this app records payment")
was true of the whole system. It is now true only of the quotation chain.

Its OWN collection, never a list on the bill
--------------------------------------------
`STORE["receipts"]`, keyed by uuid, each row pointing at the bill it pays.

It is deliberately **not** embedded on the RA bill and emphatically not on the
BOQ. `boq.MAX_JSON_BYTES` is 300,000 and the client's real data shape reaches it
at ~428 lines, below `MAX_LINES` — so anything appended to a BOQ record eats
that headroom and pushes the failure into the schedule editor, where the
operator loses an afternoon's work on something unrelated to what grew.
`ra_bills` was split out for that reason; this is the same rule, applied once
more (CLIENT_CHANGES.md §1.3).

The one rule this module exists to protect
------------------------------------------
**A receipt entered, corrected or deleted today must never change a bill that
was printed yesterday.**

The previous balance carried onto an RA bill is snapshotted onto that bill by
`ra.create_ra()` at the moment it is raised, and every renderer reads it off the
bill's own record. Nothing in this file writes to an RA bill, and nothing in
`ra.print_ra()` reads this collection. That is not a convention — it is the
whole reason the snapshot exists, and `tests/test_receipts.py` asserts the
printed document is byte-identical across a receipt being added, edited and
removed underneath it.

This is the same defect class that already shipped once here: `print_ra()` was
built as a loop over the live `boq["line_items"]`, so revising a schedule
silently rewrote a document the client had already been sent
(CLIENT_CHANGES.md §1.2).

Import direction
----------------
    receipt.py ──► ra.py         the bill a payment is against, the revision
                                 chain, and the balance arithmetic
    receipt.py ──► quotation.py  QUOTATION_STYLES / _inr — the same widgets, so
                                 this form IS the RA form
    receipt.py ──► dashboard.py  BASE_STYLES / _nav
    receipt.py ──► pipeline.py   esc / parse_money / fy_of / fy_ref
    receipt.py ──► store, branding

`ra.py` must **never** import this module, and neither may `boq.py`. `ra.py`
renders its receipts panel by reading `STORE["receipts"]` directly and linking
out with `url_for("receipt.…")` — the one-way trick this codebase already runs
between quotation/proforma, proforma/invoice, quotation/purchase and boq/ra.
The arithmetic itself lives in `ra.py` precisely so that this direction holds:
`create_ra()` needs the carried balance at save time, so the figure cannot live
downstream of it.

It must not import `invoice.py`, `proforma.py`, `purchase.py`, `product.py` or
`spec.py`. All of this is asserted in `tests/test_import_directions.py`.
"""

import uuid
from datetime import date as _date

from flask import Blueprint, redirect, request, url_for

import attachment
import cascade
import boq as BQ
import branding as B
import pipeline as P
import formdraft as FD  # an unsaved form survives Back — Resume / Discard (31 Oct 2026)
import series as SER   # the document-number FLOOR and the one scan per series (25 Sep 2026)
import docnum as DN    # the typed number, forward only (31 Oct 2026, §0 64th, Part 3)
import ra as RA
from chrome import BASE_STYLES, TABLE_FIT_STYLES, _nav
from store import STORE

# The form widgets, so a receipt form looks like every other form in the app
# rather than like a second design. Same stack `ra._shell()` layers.
from quotation import QUOTATION_STYLES, _inr

receipt_bp = Blueprint("receipt", __name__, url_prefix="/receipt")

# =============================================================================
# BUSINESS RULES — module-level constants, never buried in a branch
# =============================================================================

_REF_SERIES = "RCPT"

# Same FY-scoped series shape as the BOQ, the PO, the tax invoice and the RA
# bill, through the same `pipeline.fy_ref`. No 16-character cap: Rule 46(b)
# governs a tax invoice number and a receipt is not one.
_REF_CAP = 64

# A receipt records money that arrived. Zero is not a payment and negative is a
# refund — a different document with different accounting, and deliberately out
# of scope here rather than smuggled in as a negative receipt. Recorded as an
# open item in CLIENT_CHANGES.md item 8.
_MIN_AMOUNT = 0.005

# Free-text caps. Not a security boundary — `_esc()` is — but a receipt whose
# note is a pasted email thread bloats a collection that `db.sync()` diffs on
# every request.
_MAX_TEXT = 200
_MAX_NOTES = 1000


# =============================================================================
# THE RECORD
# =============================================================================
#
# STORE["receipts"][uuid] = {
#   "id": uuid,
#   "ref": "SF/RCPT/26-27/0001",   # our own series, FY-scoped
#   "fy": "26-27",
#   "date": "2026-08-14",          # the date the money was RECEIVED, which is
#                                  # not the instrument's own date
#
#   # The bill this pays. `ra_id` is the key; every other field here is a
#   # SNAPSHOT taken at save, for the reason every back-reference in this app is
#   # stored rather than looked up — the ledger still reads correctly as a
#   # historical record if the bill is removed, and it names what it paid.
#   "ra_id": uuid, "ra_ref": "SF/RA/26-27/0004", "ra_no": 4, "leg": "supply",
#
#   # The project, snapshotted for the same reason. `boq_id` is what the ledger
#   # groups on, and it is the bill's BOQ — a SPECIFIC revision.
#   "boq_id": uuid, "boq_ref": "SF/BOQ/26-27/0001",
#   "project_name": str, "account_name": str,
#
#   "amount": 250000.0,            # what arrived. Always > 0.
#   "mode": "neft",                # one of ra.RECEIPT_MODES
#   "instrument_ref": "UTR12345",  # cheque number, UTR, transaction id
#   "instrument_date": "2026-08-13",
#   "notes": str,
# }
#
# Four properties this shape exists to guarantee:
#
# 1. **The resulting balance is NOT a field here.** It is computed —
#    `ra.outstanding_of()` for one bill, `ra.previous_balance()` for the chain.
#    Storing it would be a third representation of a number already derivable
#    from two others, and the moment an earlier receipt is corrected the stored
#    one disagrees with both. "Two fields that must agree are two fields that
#    can disagree" is the argument `ra.print_ra()` already makes for deriving
#    the seller's State from the GSTIN instead of storing it beside one.
#
#    The one place a balance IS frozen is on the RA BILL, by `ra.create_ra()`,
#    because that is a figure printed on a document that has left the building.
#    A ledger row is a current-state screen; a bill is a record of what was
#    sent. The two get opposite treatment on purpose.
#
# 2. **It is keyed to a BILL, not to a BOQ.** Money is received against a claim,
#    and which project that rolls up to is the bill's business. `boq_id` is
#    carried for grouping only and is never the match key.
#
# 3. **A receipt survives its BOQ being superseded.** The bill it pays was
#    raised against one specific revision, and `ra.previous_balance()` walks the
#    whole revision chain — so a payment against a bill raised on revision 0
#    still counts once revision 1 is live. Anything that summed against a single
#    BOQ record would silently reset the carried balance to zero on every
#    revision, which is the same trap `ra.claimed_by_line()` exists to avoid.
#
# 4. **Deleting a receipt never rewrites a bill.** See the module docstring.


def new_id() -> str:
    return str(uuid.uuid4())


def next_ref(datestr: str) -> str:
    """
    Next receipt number — 'SF/RCPT/26-27/0001'.

    FY-scoped and max+1 within the year, not len+1: a gap left by a deleted
    receipt must never re-issue a number that has already been quoted on a
    remittance advice. `proforma._next_ref()`'s rule, shared by every series in
    this app.

    ⚠ **The scan moved to `series.py` on 25 September 2026 and the rule gained
      a FLOOR** (ABOUT.md §7 gap 36) — `max(existing max in this FY + 1,
      floor)`, byte-identical with no floor set.
    """
    fy = P.fy_of(datestr)
    return P.fy_ref(B.COMPANY_SHORT, _REF_SERIES, fy,
                    SER.next_seq("RCPT", fy), cap=_REF_CAP)


def _ref_for(fy: str, seq: int) -> str:
    """One receipt number for one ordinal — the spelling `next_ref()` uses."""
    return P.fy_ref(B.COMPANY_SHORT, _REF_SERIES, fy, int(seq), cap=_REF_CAP)


def _may_set_number() -> bool:
    import auth
    return auth.has_perm("docnum.override")


def _actor_id() -> str:
    import auth
    return str((auth.current_user() or {}).get("id") or "")


def _number_html(datestr: str, typed, ref: str = "") -> str:
    """
    The Receipt No. field, prefilled with the series' next number — or, on
    EDIT (2 Nov 2026, Part 4), with the receipt's own: forward only.
    """
    fy = P.fy_of(datestr)
    return (DN.NUMBER_STYLES +
            '<div class="form-group" style="max-width:22rem;"><label for="doc_no_seq">'
            'Receipt No.</label>'
            + DN.number_field(DN.RCPT, ref or _ref_for(fy, SER.next_seq("RCPT", fy)),
                              may_override=_may_set_number(), typed=typed or "")
            + "</div>")


def receipts_of_boq(boq_id: str) -> list:
    """
    Every receipt against every bill in one project's REVISION CHAIN.

    Chain-scoped, not record-scoped, for property 3 above.
    """
    ids = set(RA.revision_chain(boq_id))
    if not ids:
        return []
    rows = [(rid, r) for rid, r in (STORE.get("receipts") or {}).items()
            if str(r.get("boq_id") or "") in ids]
    rows.sort(key=lambda kv: (str(kv[1].get("date") or ""), kv[0]))
    return rows


def _bill_cell(r: dict) -> str:
    """The register's Bill column: the tag, or that it is against the BOQ."""
    return f'RA{_esc(r.get("ra_no"))}' if r.get("ra_id") else "BOQ"


def _deducted(r: dict) -> float:
    """TDS + retention held + other deduction on one receipt (not A5's
    write-off, which keeps its own column)."""
    return round(sum(float(r.get(k) or 0.0)
                     for k in ("tds", "retention_held", "other_deduction")), 2)


def _money_box(data: dict, key: str, label: str) -> str:
    """Parse one optional money box into `data[key]`; "" or an error."""
    v = float(P.parse_money(data.get(key + "_raw") or "") or 0.0)
    if v < 0:
        return f"{label} cannot be negative."
    data[key] = round(v, 2)
    return ""


def _validate(form, bill: dict, boq_id: str = "") -> tuple:
    """
    (data, error) — and **always returns data**, so a rejected form re-renders
    with what the operator typed still in it. `address._validate()`'s contract.

    ⚠ 26 Nov 2026, CLIENT_CHANGES.md §0 ninety-second block: a receipt is
    recorded against the BOQ (`boq_id`, the whole revision chain) and only
    OPTIONALLY tagged to one RA bill (`bill`, None when untagged). It carries
    a type (Against bills / Advance / Retention release) and three deduction
    figures beside A5's write-off: TDS, retention held and an other deduction
    whose note is required when it is above nil.
    """
    today = _date.today().isoformat()
    data = {
        "date": (form.get("date") or today).strip()[:_MAX_TEXT],
        "amount_raw": (form.get("amount") or "").strip()[:_MAX_TEXT],
        "mode": (form.get("mode") or "neft").strip().lower()[:_MAX_TEXT],
        "instrument_ref": (form.get("instrument_ref") or "").strip()[:_MAX_TEXT],
        "instrument_date": (form.get("instrument_date") or "").strip()[:_MAX_TEXT],
        "notes": (form.get("notes") or "").strip()[:_MAX_NOTES],
        "write_off_raw": (form.get("write_off") or "").strip()[:_MAX_TEXT],
        "tds_raw": (form.get("tds") or "").strip()[:_MAX_TEXT],
        "retention_held_raw": (form.get("retention_held") or "").strip()[:_MAX_TEXT],
        "other_deduction_raw": (form.get("other_deduction") or "").strip()[:_MAX_TEXT],
        "other_note": (form.get("other_note") or "").strip()[:_MAX_TEXT],
        "type": (form.get("type") or "against_bills").strip().lower()[:_MAX_TEXT],
        "ra_tag": str((bill or {}).get("id") or ""),
    }

    if data["type"] not in RA.RECEIPT_TYPES:
        return data, "Pick what this payment is: against bills, an advance or a retention release."

    # **A receipt TAGGED to a bill may only be tagged to an ISSUED one**, and
    # this is checked before anything the operator typed, because it is a fact
    # about the bill rather than about the form. The rule and its wording both
    # live in `ra.can_receipt()`: `/ra/view` disables its own control from the
    # same function. `receipt.py ──► ra.py`, never the reverse (ABOUT.md §2c).
    if bill:
        allowed, why = RA.can_receipt(bill)
        if not allowed:
            return data, why
        if data["type"] == "advance":
            return data, ("An advance is money received before it is billed, so "
                          "it is not against a bill. Leave the RA bill blank, or "
                          "pick Against bills.")
    if not bill and not boq_id:
        return data, "Choose the BOQ this payment was received against."

    if data["mode"] not in RA.RECEIPT_MODES:
        return data, "Pick how the money arrived."
    if not data["date"]:
        return data, "A receipt needs the date the money was received."

    amount = float(P.parse_money(data["amount_raw"]) or 0.0)
    if amount < _MIN_AMOUNT:
        return data, ("Enter the amount received. A receipt records money that "
                      "arrived, so it has to be more than zero — a refund is a "
                      "different document and is not recorded here.")
    data["amount"] = round(amount, 2)

    # ── The write-off — CLIENT_CHANGES-2.md A5 ────────────────────────────
    #
    # The main contractor allows a bill short: bills 1,00,000, allows 90,000.
    # The bill still says 1,00,000 and the receipts say 90,000, so 10,000 sits
    # in outstanding forever. This is the field that clears it.
    #
    # ⚠ **A SEPARATE figure from `amount`, and that separation is the whole
    #   point of the field.** Before it existed the only way to clear a short
    #   allowance was a second receipt with `mode="adjustment"` — which does
    #   reduce Outstanding, but `client.received_val()` sums receipt amounts
    #   without inspecting mode, so the register's **Received** column was
    #   inflated by every write-off (PROGRESS.md §6-D). Money received and money
    #   given up are two different facts and are now stored as two figures.
    #
    # ⚠ **It is NOT a GST credit note.** It produces no document, carries no
    #   number series, and appears on nothing that leaves this office. CC-2 A5
    #   says so explicitly; the formal credit note is quoted separately and is
    #   not in Phase 3A.
    write_off = float(P.parse_money(data["write_off_raw"]) or 0.0)
    if write_off < 0:
        return data, ("A write-off cannot be negative. It records an amount "
                      "given up, so more money owed is not what it says.")
    data["write_off"] = round(write_off, 2)

    # ── The deductions (26 Nov 2026) ─────────────────────────────────────
    for key, label in (("tds", "TDS deducted"), ("retention_held", "Retention held"),
                       ("other_deduction", "Other deduction")):
        err = _money_box(data, key, label)
        if err:
            return data, err
    if data["other_deduction"] > 0 and not data["other_note"]:
        return data, "Say what the other deduction is for: the note is required when there is one."
    if data["type"] == RA.RETENTION_RELEASE and (
            data["tds"] or data["retention_held"] or data["other_deduction"] or data["write_off"]):
        return data, ("A retention release records retention being paid back. "
                      "It carries no deductions of its own; record those on the "
                      "payment against the bill.")
    return data, ""


def _overpay_note(bill: dict, amount: float, exclude_id: str = None,
                  write_off: float = 0.0) -> str:
    """
    A WARNING when this receipt takes the bill past what it claimed. Never a
    block.

    The house rule, and the same treatment a claim rate that diverges from the
    approved BOQ gets: surface it, name the arithmetic, and let the operator
    decide (DOMAIN.md §6). A lump sum settling two
    bills at once is a real thing the client's main contractor does, and a hard
    block would make the ledger unable to record what actually happened
    (DOMAIN.md §6).
    """
    if not bill:
        return ""
    rid_ = str(bill.get("id") or "")
    already = round(RA.received_against(rid_) + RA.written_off_against(rid_), 2)
    if exclude_id:
        prior = (STORE.get("receipts") or {}).get(exclude_id) or {}
        already = round(already - float(prior.get("amount") or 0.0)
                                - float(prior.get("write_off") or 0.0), 2)
    gross = float(bill.get("grand_total") or 0.0)
    total = round(already + float(amount or 0.0) + float(write_off or 0.0), 2)
    if total - gross < _MIN_AMOUNT:
        return ""
    return (f"This takes total receipts and write-offs against "
            f"RA{bill.get('ra_no')} to "
            f"{_inr(total)} against a bill of {_inr(gross)} — "
            f"{_inr(total - gross)} more than was claimed. Recorded as entered; "
            f"the excess carries forward as a credit on the next bill.")


# =============================================================================
# PAGE FURNITURE
# =============================================================================
#
# No `render_template_string` anywhere in this module, and none is to be added.
# A fully-interpolated string parsed a second time by Jinja executes any
# `{{ }}` that arrived in user input, and nothing here is passed as Jinja
# context — so the second parse is pure downside (ABOUT.md §7.9d).

def _page(html: str) -> str:
    """A finished page. Deliberately not Jinja-rendered."""
    return html


def _esc(v) -> str:
    return P.esc("" if v is None else str(v))


def _shell(title: str, body: str) -> str:
    return _page(f"""<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title(title)}</title>{B.HEAD_ICON}
  {BASE_STYLES}{QUOTATION_STYLES}{BQ.BOQ_STYLES}{RA.RA_STYLES}{attachment.ATTACHMENT_STYLES}{cascade.CASCADE_STYLES}{TABLE_FIT_STYLES}
</head>
<body>
{_nav()}
<main>
{body}
</main>
</body></html>""")


def _alert(msg: str, kind: str = "error") -> str:
    """A banner. **Escapes its own message** — every caller passes plain text."""
    return f'<div class="alert {_esc(kind)}">{_esc(msg)}</div>' if msg else ""


def _flash() -> str:
    """A redirect's ?msg=&type= banner. Raw — `_alert()` does the escaping."""
    msg = (request.args.get("msg") or "").strip()
    if not msg:
        return ""
    kind = "success" if request.args.get("type") == "success" else "error"
    return _alert(msg, kind)


def _mode_options(selected: str) -> str:
    """
    The mode picker, as a `<select>` over `ra.RECEIPT_MODES`.

    A select over the shared list rather than a free-text box: the ledger groups
    on this value, and a typed "NEFT " with a trailing space is a second mode
    nobody can see. The option list lives in `ra.py` so this form and the bill's
    own receipts panel can never label the same value differently.
    """
    sel = str(selected or "").lower()
    return "".join(
        f'<option value="{_esc(m)}"{" selected" if m == sel else ""}>'
        f'{_esc(RA.RECEIPT_MODE_LABELS.get(m, m))}</option>'
        for m in RA.RECEIPT_MODES)


def _bill_facts(bill: dict, exclude_id: str = None) -> str:
    """The facts above the form — where this money is going. A sixth,
    **Written off**, appears only on a bill that carries one (A5)."""
    rid = str(bill.get("id") or "")
    received = RA.received_against(rid)
    written_off = RA.written_off_against(rid)
    # On an EDIT, the receipt being edited is taken back out of both figures, so
    # the facts read "before this one" rather than double-counting it.
    if exclude_id:
        prior = (STORE.get("receipts") or {}).get(exclude_id) or {}
        received = round(received - float(prior.get("amount") or 0.0), 2)
        written_off = round(written_off - float(prior.get("write_off") or 0.0), 2)
    gross = float(bill.get("grand_total") or 0.0)
    written_off_fact = ""
    if written_off:
        written_off_fact = (f'\n      <div class="ra-fact"><b>Written off</b>'
                            f'<span>{_inr(written_off)}</span></div>')
    return f"""
    <div class="ra-meta">
      <div class="ra-fact"><b>Bill</b><span>RA{_esc(bill.get("ra_no"))} &middot; {_esc(bill.get("leg"))}</span></div>
      <div class="ra-fact"><b>Reference</b><span>{_esc(bill.get("ref"))}</span></div>
      <div class="ra-fact"><b>Project</b><span>{_esc(bill.get("project_name"))}</span></div>
      <div class="ra-fact"><b>Bill total</b><span>{_inr(gross)}</span></div>
      <div class="ra-fact"><b>Received so far</b><span>{_inr(received)}</span></div>{written_off_fact}
    </div>"""


def _account_facts(boq_id: str) -> str:
    """The BOQ running account above the form (26 Nov 2026): billed, credited,
    retention receivable and the balance, named and never a bare minus."""
    if not boq_id:
        return ""
    acct = RA.account_of(boq_id)
    boq = (STORE.get("boqs") or {}).get(boq_id) or {}
    out = acct["outstanding"]
    return f"""
    <div class="ra-meta">
      <div class="ra-fact"><b>BOQ</b><span>{_esc(boq.get("ref"))} &middot; {_esc(boq.get("project_name"))}</span></div>
      <div class="ra-fact"><b>Billed (issued)</b><span>{_inr(acct["billed"])}</span></div>
      <div class="ra-fact"><b>Credited so far</b><span>{_inr(acct["credited"])}</span></div>
      <div class="ra-fact"><b>Retention receivable</b><span>{_inr(acct["retention_receivable"])}</span></div>
      <div class="ra-fact"><b>{_esc(RA.balance_label(out))}</b><span>{_inr(abs(out))}</span></div>
    </div>"""


def _tag_options(boq_id: str, selected: str) -> str:
    """The optional RA tag: every bill on the chain is LISTED; only an issued
    one may be picked (the others are disabled with the reason)."""
    opts = ['<option value="">Not tagged to one bill</option>']
    for rid, b in RA.bills_of(boq_id) if boq_id else []:
        ok, why = RA.can_receipt(b)
        sel = " selected" if rid == selected else ""
        dis = "" if ok else f' disabled title="{_esc(why)}"'
        opts.append(f'<option value="{_esc(rid)}"{sel}{dis}>RA{_esc(b.get("ra_no"))} '
                    f'{_esc(b.get("leg"))} &middot; {_esc(b.get("ref"))}</option>')
    return "".join(opts)


def _type_options(selected: str) -> str:
    sel = str(selected or "against_bills")
    return "".join(f'<option value="{_esc(t)}"{" selected" if t == sel else ""}>'
                   f'{_esc(RA.RECEIPT_TYPE_LABELS[t])}</option>' for t in RA.RECEIPT_TYPES)


def _form(bill: dict, data: dict, error: str, action: str, back_url: str,
          submit_label: str, exclude_id: str = None, extra_note: str = "",
          draft: str = "", number_html: str = "", boq_id: str = "") -> str:
    """The receipt form, shared by add and edit — one form, two entry points.
    `bill` is the tagged bill or None; `boq_id` the chain it is recorded on."""
    boq_id = boq_id or str((bill or {}).get("boq_id") or "")
    heading = (f"Payment against RA{int(bill.get('ra_no') or 0)}" if bill
               else "Payment against the BOQ")
    return _shell(heading, f"""
  <div class="page-top">
    <h1>Record a <span>payment</span></h1>
    <a href="{back_url}" class="btn btn-ghost">&#8592; Back</a>
  </div>
  {_alert(error)}
  {extra_note}
  {_account_facts(boq_id)}
  {_bill_facts(bill, exclude_id) if bill else ""}
  <!-- ⚠ enctype is load-bearing — without it request.files is silently empty.
       See the same note on charge.py's form. -->
  <form method="POST" action="{action}" enctype="multipart/form-data">
    <div class="form-section">
      <div class="section-title">&#128176; What arrived</div>
      {number_html}
      <div class="fg2">
        <div class="form-group"><label for="date">Date received</label>
          <input type="date" id="date" name="date" value="{_esc(data.get("date"))}"/></div>
        <div class="form-group"><label for="amount">Amount received</label>
          <input type="text" id="amount" name="amount" inputmode="decimal"
                 placeholder="0.00" value="{_esc(data.get("amount_raw"))}"/></div>
      </div>
      <div class="fg2">
        <div class="form-group"><label for="type">Type</label>
          <select id="type" name="type">{_type_options(data.get("type"))}</select></div>
        <div class="form-group"><label for="ra_tag">RA bill (optional)</label>
          <select id="ra_tag" name="ra_tag">{_tag_options(boq_id, data.get("ra_tag") or "")}</select></div>
      </div>
      <div class="fg2">
        <div class="form-group"><label for="mode">Mode</label>
          <select id="mode" name="mode">{_mode_options(data.get("mode"))}</select></div>
        <div class="form-group"><label for="instrument_ref">Reference no. (cheque / UTR / txn id)</label>
          <input type="text" id="instrument_ref" name="instrument_ref"
                 value="{_esc(data.get("instrument_ref"))}"/></div>
      </div>
      <div class="fg2">
        <div class="form-group"><label for="instrument_date">Instrument date</label>
          <input type="date" id="instrument_date" name="instrument_date"
                 value="{_esc(data.get("instrument_date"))}"/></div>
        <div class="form-group"><label for="notes">Remarks</label>
          <input type="text" id="notes" name="notes" value="{_esc(data.get("notes"))}"/></div>
      </div>
      <div class="form-hint"><span class="fh-icon">&#8505;</span>
        <span>The balance is worked out from the BOQ's running account and is
        not typed. A payment above what is billed is recorded as entered and
        carries into the next RA bill as <b>Less: excess received earlier</b>.
        What gets <b>printed</b> on a bill is frozen onto it when it is raised;
        entering a payment here never changes a bill that has already gone out.</span></div>
    </div>
    <div class="form-section">
      <div class="section-title">&#9986; Deducted by the client</div>
      <div class="fg2">
        <div class="form-group"><label for="tds">TDS deducted</label>
          <input type="text" id="tds" name="tds" inputmode="decimal"
                 placeholder="0.00" value="{_esc(data.get("tds_raw"))}"/></div>
        <div class="form-group"><label for="retention_held">Retention held</label>
          <input type="text" id="retention_held" name="retention_held" inputmode="decimal"
                 placeholder="0.00" value="{_esc(data.get("retention_held_raw"))}"/></div>
      </div>
      <div class="fg2">
        <div class="form-group"><label for="other_deduction">Other deduction</label>
          <input type="text" id="other_deduction" name="other_deduction" inputmode="decimal"
                 placeholder="0.00" value="{_esc(data.get("other_deduction_raw"))}"/></div>
        <div class="form-group"><label for="other_note">Other deduction: what for</label>
          <input type="text" id="other_note" name="other_note"
                 value="{_esc(data.get("other_note"))}"/></div>
      </div>
      <div class="form-hint"><span class="fh-icon">&#8505;</span>
        <span>Each deduction is credited against the bills with the amount
        received. Retention held is also tracked as <b>retention receivable</b>
        until a <b>Retention release</b> payment pays it back.</span></div>
    </div>
    <div class="form-section">
      <div class="section-title">&#9986; What was given up</div>
      <div class="fg2">
        <div class="form-group"><label for="write_off">Write-off / adjustment</label>
          <input type="text" id="write_off" name="write_off" inputmode="decimal"
                 placeholder="0.00" value="{_esc(data.get("write_off_raw"))}"/></div>
        <div class="form-group"></div>
      </div>
      <div class="form-hint"><span class="fh-icon">&#9888;</span>
        <span>Use this when the contractor <b>allows the bill short</b> &mdash;
        billed {_inr(float((bill or {}).get("grand_total") or 0.0)) if bill else "a figure"}, allowed less, and
        the difference is never coming. It comes off <b>Outstanding</b> and is
        kept out of <b>Received</b>, because it is not money that arrived.
        <br/><b>This is not a credit note.</b> It produces no document, carries
        no number, and appears on nothing that leaves this office &mdash; the
        bill still says what it says. Leave it blank on an ordinary
        payment.</span></div>
    </div>
    <div class="form-section">
      <div class="section-title">&#128206; Proof of payment</div>
      <!-- ⚠ CC-2's VOCABULARY WARNING, and it is the reason this section is
           not called "receipt": *"receipt" already means the payment record.
           What is attached to it is a proof of payment (bank slip / cheque /
           UTR). Do not overload the word.*

           ⚠ OPTIONAL, and NOT to be made compulsory without an override block.
           CC-2 gives the reason in its own words: *"bank transfers often have
           no separate slip, and compulsory would block honest entries."* The
           asymmetry with a charge is the specification, not an oversight. -->
      {attachment.upload_field("receipt", data.get("id") or "")}
    </div>
    <div style="display:flex;gap:.7rem;">
      <button type="submit" class="btn">{_esc(submit_label)}</button>
      <a href="{back_url}" class="btn btn-ghost">Cancel</a>
    </div>
  </form>{draft}""")


# =============================================================================
# ROUTES
# =============================================================================

@receipt_bp.route("/")
def list_receipts():
    """
    The receipts ledger. `?boq=<id>` narrows it to one project's chain.

    A **current-state screen**, so every balance on it is computed live from the
    collection rather than read off a stored field. That is the opposite of what
    `/ra/print` does, and deliberately so: this page answers "where does the
    money stand today", and the document answers "what did we state when we sent
    it".
    """
    boq_id = (request.values.get("boq") or "").strip()
    boqs = STORE.get("boqs") or {}

    if boq_id and boq_id in boqs:
        rows = receipts_of_boq(boq_id)
        scope = f'{boqs[boq_id].get("ref") or ""} &middot; {_esc(boqs[boq_id].get("project_name"))}'
        bills = RA.bills_of(boq_id)
    else:
        rows = sorted((STORE.get("receipts") or {}).items(),
                      key=lambda kv: (str(kv[1].get("date") or ""), kv[0]))
        scope = "All projects"
        bills = []

    body = "".join(
        f'<tr><td class="cl-no">{_esc(r.get("ref"))}</td>'
        f'<td class="cl-desc">{_esc(r.get("date"))}</td>'
        f'<td class="cl-desc">{_esc(r.get("project_name"))}</td>'
        f'<td class="cl-no">{_bill_cell(r)}</td>'
        f'<td class="cl-unit">{_esc(RA.RECEIPT_TYPE_LABELS[RA.receipt_type_of(r)])}</td>'
        f'<td class="cl-unit">{_esc(RA.RECEIPT_MODE_LABELS.get(str(r.get("mode") or ""), r.get("mode") or ""))}</td>'
        f'<td class="cl-desc">{_esc(r.get("instrument_ref")) or "&mdash;"}</td>'
        f'<td class="cl-amt">{_inr(r.get("amount") or 0.0)}</td>'
        # A5, and an em dash where there is none — see ra.py's panel.
        f'<td class="cl-amt">{_inr(r.get("write_off")) if r.get("write_off") else "&mdash;"}</td>'
        # 26 Nov 2026: TDS + retention held + other deduction.
        f'<td class="cl-amt">{_inr(_deducted(r)) if _deducted(r) else "&ndash;"}</td>'
        f'<td><a class="btn btn-ghost" href="{url_for("receipt.edit_receipt", id=rid)}">Edit</a> '
        f'<a class="btn btn-ghost" href="{url_for("receipt.delete_receipt", id=rid)}">Delete</a></td></tr>'
        for rid, r in rows)
    empty = '<tr><td colspan="11" style="color:var(--muted);">No receipts recorded.</td></tr>'
    total = round(sum(float(r.get("amount") or 0.0) for _rid, r in rows), 2)

    # The per-bill position, only when the ledger is scoped to one project —
    # across all projects the column would be summing unrelated schedules.
    pos_html = ""
    if bills:
        billed = round(sum(float(b.get("grand_total") or 0.0) for _rid, b in bills), 2)
        outstanding = round(sum(RA.outstanding_of(b) for _rid, b in bills), 2)
        pos_rows = "".join(
            f'<tr><td class="cl-no">RA{_esc(b.get("ra_no"))}</td>'
            f'<td class="cl-unit">{_esc(b.get("leg"))}</td>'
            f'<td class="cl-desc">{_esc(b.get("date"))}</td>'
            f'<td class="cl-amt">{_inr(b.get("grand_total") or 0.0)}</td>'
            f'<td class="cl-amt">{_inr(RA.received_against(rid))}</td>'
            f'<td class="cl-amt">{_inr(RA.outstanding_of(b))}</td>'
            f'<td><a class="btn btn-ghost" href="{url_for("receipt.new_receipt", ra=rid)}">'
            f'&#43; Payment</a></td></tr>'
            for rid, b in bills)
        pos_html = f"""
  <div class="form-section">
    <div class="section-title">&#128202; Position by bill</div>
    <div class="cl-wrap tbl-fit"><table class="claims">
      <thead><tr><th>Bill</th><th>Leg</th><th>Date</th>
        <th style="text-align:right;">Billed</th>
        <th style="text-align:right;">Received</th>
        <th style="text-align:right;">Outstanding</th><th></th></tr></thead>
      <tbody>{pos_rows}</tbody>
    </table></div>
    <div class="ra-foot">
      <span><b>Billed</b> <span class="ra-tot">{_inr(billed)}</span></span>
      <span><b>Received</b> <span class="ra-tot">{_inr(total)}</span></span>
      <span><b>Outstanding</b> <span class="ra-tot">{_inr(outstanding)}</span></span>
    </div>
    {_account_foot(boq_id)}
    <p style="font-size:.75rem;color:var(--muted);margin-top:.6rem;">
      Live figures, across the whole revision chain. What a bill
      <b>printed</b> as its previous balance is frozen on that bill and is not
      restated here.
    </p>
  </div>"""

    return _shell("Receipts", f"""
  <div class="page-top">
    <h1>Receipts <span>&middot; {scope}</span></h1>
    <a href="{url_for('ra.list_ras')}" class="btn btn-ghost">&#8592; RA bills</a>
  </div>
  {_flash()}
  {pos_html}
  <div class="form-section">
    <div class="section-title">&#128179; Payments received</div>
    <div class="cl-wrap tbl-fit"><table class="claims">
      <thead><tr><th>Receipt</th><th>Date</th><th>Project</th><th>Bill</th>
        <th>Type</th><th>Mode</th><th>Instrument</th>
        <th style="text-align:right;">Amount</th>
        <th style="text-align:right;">Written off</th>
        <th style="text-align:right;">Deducted</th><th></th></tr></thead>
      <tbody>{body or empty}</tbody>
    </table></div>
    <div class="ra-foot">
      <span><b>Total received</b> <span class="ra-tot">{_inr(total)}</span></span>
    </div>
  </div>""")


def _account_foot(boq_id: str) -> str:
    """The BOQ running account under the per-bill position (26 Nov 2026):
    what the NEXT bill carries, named, with the statement one click away."""
    acct = RA.account_of(boq_id)
    out = acct["outstanding"]
    return f"""
    <div class="ra-foot">
      <span><b>Billed (issued)</b> <span class="ra-tot">{_inr(acct["billed"])}</span></span>
      <span><b>Credited</b> <span class="ra-tot">{_inr(acct["credited"])}</span></span>
      <span><b>Retention receivable</b> <span class="ra-tot">{_inr(acct["retention_receivable"])}</span></span>
      <span><b>BOQ account: {_esc(RA.balance_label(out))}</b> <span class="ra-tot">{_inr(abs(out))}</span></span>
    </div>
    <div style="margin-top:.6rem;">
      <a class="btn" href="{url_for("receipt.new_receipt", boq=boq_id)}">&#43; Record payment</a>
      <a class="btn btn-ghost" href="{url_for("receipt.statement", boq=boq_id)}">Statement of account</a>
    </div>"""


def _boq_tips() -> list:
    """One row per BOQ CHAIN, at its latest revision, for the picker."""
    seen, out = set(), []
    for bid, b in sorted((STORE.get("boqs") or {}).items(),
                         key=lambda kv: str(kv[1].get("ref") or "")):
        tip = RA.latest_revision(bid) or bid
        if tip in seen or tip not in (STORE.get("boqs") or {}):
            continue
        seen.add(tip)
        out.append((tip, STORE["boqs"][tip]))
    return out


def _resolve_target(ra_id: str, boq_id: str) -> tuple:
    """`(bill or None, boq_id)` — a tag names its chain; a BOQ names its tip."""
    bill = (STORE.get("ra_bills") or {}).get(ra_id) if ra_id else None
    if bill:
        return bill, str(bill.get("boq_id") or "")
    if boq_id and boq_id in (STORE.get("boqs") or {}):
        return None, boq_id
    return None, ""


def _excess_note(boq_id: str) -> str:
    """After a save: when the chain now holds more than was billed, say so,
    in words. A warning, never a block (DOMAIN.md §6)."""
    out = RA.account_of(boq_id)["outstanding"] if boq_id else 0.0
    if out < -0.005:
        return (f"Payment recorded. Excess received on this BOQ: {_inr(-out)}. "
                f"It is carried into the next RA bill as Less: excess received earlier.")
    return ""


def _record(rid: str, data: dict, bill, boq_id: str, ref: str, fy: str) -> dict:
    """The stored receipt. Every back-reference is a SNAPSHOT; `boq_id` is the
    chain it is on (the bill's own revision when tagged)."""
    boq = (STORE.get("boqs") or {}).get(boq_id) or {}
    src = bill or boq
    return {
        "id": rid, "ref": ref, "fy": fy, "date": data["date"],
        # The optional tag. "" when the payment is against the BOQ as a whole.
        "ra_id": str((bill or {}).get("id") or ""),
        "ra_ref": str((bill or {}).get("ref") or ""),
        "ra_no": int((bill or {}).get("ra_no") or 0),
        "leg": str((bill or {}).get("leg") or ""),
        "boq_id": boq_id,
        "boq_ref": str((bill or {}).get("boq_ref") or boq.get("ref") or ""),
        "project_name": str(src.get("project_name") or ""),
        "account_name": str(src.get("account_name") or ""),
        "type": data["type"],
        "amount": data["amount"],
        # A5. A **second figure**, never folded into `amount` — see
        # `_validate()`. Absent on every receipt written before
        # 27 Aug 2026, and 0.0 is what absent means.
        "write_off": data["write_off"],
        "tds": data["tds"], "retention_held": data["retention_held"],
        "other_deduction": data["other_deduction"], "other_note": data["other_note"],
        "mode": data["mode"],
        "instrument_ref": data["instrument_ref"],
        "instrument_date": data["instrument_date"],
        "notes": data["notes"],
    }


def _picker_page() -> str:
    """No BOQ and no bill named: pick a BOQ (the ordinary case from 26 Nov
    2026) or a bill. Every bill is LISTED, and only the issued ones offer a
    Record link — the refusal rides on the disabled control."""
    def _pick(rid: str, b: dict) -> str:
        allowed, why = RA.can_receipt(b)
        if allowed:
            return (f'<a class="btn btn-ghost" '
                    f'href="{url_for("receipt.new_receipt", ra=rid)}">Record</a>')
        return (f'<span class="btn btn-ghost" style="opacity:.55;'
                f'cursor:not-allowed;" title="{_esc(why)}">Record</span>')

    boq_rows = "".join(
        f'<tr><td class="cl-desc">{_esc(b.get("ref"))}</td>'
        f'<td class="cl-desc">{_esc(b.get("project_name"))}</td>'
        f'<td class="cl-amt">{_inr(abs(RA.account_of(bid)["outstanding"]))} '
        f'{_esc(RA.balance_label(RA.account_of(bid)["outstanding"]).lower())}</td>'
        f'<td><a class="btn btn-ghost" href="{url_for("receipt.new_receipt", boq=bid)}">Record</a></td></tr>'
        for bid, b in _boq_tips())
    rows = "".join(
        f'<tr><td class="cl-no">RA{_esc(b.get("ra_no"))}</td>'
        f'<td class="cl-desc">{_esc(b.get("ref"))}</td>'
        f'<td class="cl-desc">{_esc(b.get("project_name"))}</td>'
        f'<td class="cl-amt">{_inr(b.get("grand_total") or 0.0)}</td>'
        f'<td class="cl-amt">{_inr(RA.outstanding_of(b))}</td>'
        f'<td>{_pick(rid, b)}</td></tr>'
        # 27 Nov 2026, §0 ninety-third block: by BOQ, then RA NUMBER, not by
        # our reference. A number typed into a gap (RA2 after RA4) carries a
        # later reference than RA4 and must still read as RA2.
        for rid, b in sorted((STORE.get("ra_bills") or {}).items(),
                             key=lambda kv: (str(kv[1].get("boq_ref") or ""),
                                             int(kv[1].get("ra_no") or 0),
                                             str(kv[1].get("ref") or ""))))
    empty = '<tr><td colspan="6">No RA bills yet.</td></tr>'
    return _shell("Record a payment", f"""
  <div class="page-top">
    <h1>Record a <span>payment</span></h1>
    <a href="{url_for('receipt.list_receipts')}" class="btn btn-ghost">&#8592; Receipts</a>
  </div>
  {_flash()}
  <div class="form-section">
    <div class="section-title">&#128203; Which BOQ was this paid against?</div>
    <div class="cl-wrap tbl-fit"><table class="claims">
      <thead><tr><th>BOQ</th><th>Project</th>
        <th style="text-align:right;">Balance</th><th></th></tr></thead>
      <tbody>{boq_rows or '<tr><td colspan="4">No BOQs yet.</td></tr>'}</tbody>
    </table></div>
  </div>
  <div class="form-section">
    <div class="section-title">&#128203; Which bill was this paid against?</div>
    <div class="cl-wrap tbl-fit"><table class="claims">
      <thead><tr><th>Bill</th><th>Reference</th><th>Project</th>
        <th style="text-align:right;">Billed</th>
        <th style="text-align:right;">Outstanding</th><th></th></tr></thead>
      <tbody>{rows or empty}</tbody>
    </table></div>
  </div>""")


def _posted_tag(form, fallback: str) -> str:
    """The RA tag: the form's own select when it was drawn, else the URL's."""
    if "ra_tag" in form:
        return (form.get("ra_tag") or "").strip()[:64]
    return fallback


def _bal_cell(v: float) -> str:
    """A running balance, NAMED: never a bare minus (26 Nov 2026)."""
    if v < -0.005:
        return f'{_inr(-v)} <span style="color:#15803d;font-size:.72rem;">excess received</span>'
    if v > 0.005:
        return f'{_inr(v)} <span style="color:var(--muted);font-size:.72rem;">due</span>'
    return f'{_inr(0.0)} <span style="color:var(--muted);font-size:.72rem;">settled</span>'


@receipt_bp.route("/statement")
def statement():
    """
    The BOQ's STATEMENT OF ACCOUNT (26 Nov 2026, CLIENT_CHANGES.md §0
    ninety-second block): every billed document as a debit, every receipt as
    a credit with each deduction shown, the running balance, the retention
    receivable and the current position. A current-state SCREEN, computed
    live from `ra.account_of()`; nothing on it is stored, and no printed bill
    is restated by it. `?boq=<id>`, any revision of the chain.
    """
    boq_id = (request.args.get("boq") or "").strip()
    boq = (STORE.get("boqs") or {}).get(boq_id)
    if not boq:
        pick = "".join(
            f'<tr><td class="cl-desc"><a href="{url_for("receipt.statement", boq=bid)}">'
            f'{_esc(b.get("ref"))}</a></td><td class="cl-desc">{_esc(b.get("project_name"))}</td>'
            f'<td class="cl-amt">{_bal_cell(RA.account_of(bid)["outstanding"])}</td></tr>'
            for bid, b in _boq_tips())
        return _shell("Statement of account", f"""
  <div class="page-top">
    <h1>Statement of <span>account</span></h1>
    <a href="{url_for('receipt.list_receipts')}" class="btn btn-ghost">&#8592; Receipts</a>
  </div>
  {_flash()}
  <div class="form-section">
    <div class="section-title">&#128203; Which BOQ?</div>
    <div class="cl-wrap tbl-fit"><table class="claims">
      <thead><tr><th>BOQ</th><th>Project</th><th style="text-align:right;">Balance</th></tr></thead>
      <tbody>{pick or '<tr><td colspan="3">No BOQs yet.</td></tr>'}</tbody>
    </table></div>
  </div>""")
    acct = RA.account_of(boq_id)
    events = []
    for d in acct["docs"]:
        events.append((d["date"], 0, d["ref"], d))
    for rid, r in acct["receipts"]:
        events.append((str(r.get("date") or ""), 1, str(r.get("ref") or ""), dict(r, _id=rid)))
    events.sort(key=lambda e: (e[0], e[1], e[2]))

    bal, body = 0.0, []
    for date_, kind, _ref, e in events:
        if kind == 0:
            bal = round(bal + e["amount"], 2)
            link = (url_for("ra.view_ra", id=e["id"]) if e["kind"] == "ra"
                    else url_for("invoice.view_invoice", id=e["id"]))
            ti = (f' &middot; TI {_esc(e["ti_ref"])}'
                  if e["kind"] == "ra" and e["ti_ref"] else "")
            body.append(
                f'<tr><td class="cl-desc">{_esc(date_)}</td>'
                f'<td class="cl-desc"><a href="{link}">{_esc(e["ref"])}</a></td>'
                f'<td class="cl-desc">{_esc(e["label"])}{ti}</td>'
                f'<td class="cl-amt">{_inr(e["amount"])}</td>'
                + '<td class="cl-amt"></td>' * 6
                + f'<td class="cl-amt">{_bal_cell(bal)}</td></tr>')
            continue
        typ = RA.receipt_type_of(e)
        credit = RA.receipt_credit(e)
        bal = round(bal - credit, 2)
        amt = float(e.get("amount") or 0.0)
        tag = f' &middot; RA{_esc(e.get("ra_no"))}' if e.get("ra_id") else ""
        other = float(e.get("other_deduction") or 0.0) + float(e.get("write_off") or 0.0)
        note = ""
        if e.get("other_note"):
            note = f' <span style="color:var(--muted);font-size:.72rem;">({_esc(e.get("other_note"))})</span>'

        def _c(v):
            return _inr(v) if v else ""
        body.append(
            f'<tr><td class="cl-desc">{_esc(date_)}</td>'
            f'<td class="cl-desc"><a href="{url_for("receipt.edit_receipt", id=e["_id"])}">'
            f'{_esc(e.get("ref")) or "(no number)"}</a></td>'
            f'<td class="cl-desc">{_esc(RA.RECEIPT_TYPE_LABELS[typ])}{tag}{note}</td>'
            f'<td class="cl-amt"></td>'
            f'<td class="cl-amt">{_c(0.0 if typ == RA.RETENTION_RELEASE else amt)}</td>'
            f'<td class="cl-amt">{_c(float(e.get("tds") or 0.0))}</td>'
            f'<td class="cl-amt">{_c(float(e.get("retention_held") or 0.0))}</td>'
            f'<td class="cl-amt">{_c(other)}</td>'
            f'<td class="cl-amt">{_c(credit)}</td>'
            f'<td class="cl-amt">{_c(amt if typ == RA.RETENTION_RELEASE else 0.0)}</td>'
            f'<td class="cl-amt">{_bal_cell(bal)}</td></tr>')
    empty = ('<tr><td colspan="11" style="color:var(--muted);">Nothing billed or '
             'received on this BOQ yet.</td></tr>')
    out = acct["outstanding"]
    return _shell("Statement of account", f"""
  <div class="page-top">
    <h1>Statement of account <span>&middot; {_esc(boq.get("ref"))} &middot; {_esc(boq.get("project_name"))}</span></h1>
    <div style="display:flex;gap:.7rem;">
      <a href="{url_for('boq.view_boq', id=boq_id)}" class="btn btn-ghost">&#8592; BOQ</a>
      <a href="{url_for('receipt.list_receipts', boq=boq_id)}" class="btn btn-ghost">Receipts</a>
      <a href="{url_for('receipt.new_receipt', boq=boq_id)}" class="btn">&#43; Record payment</a>
    </div>
  </div>
  {_flash()}
  <div class="ra-meta">
    <div class="ra-fact"><b>Billed (issued)</b><span>{_inr(acct["billed"])}</span></div>
    <div class="ra-fact"><b>Received</b><span>{_inr(acct["received"])}</span></div>
    <div class="ra-fact"><b>TDS</b><span>{_inr(acct["tds"])}</span></div>
    <div class="ra-fact"><b>Retention held</b><span>{_inr(acct["retention_held"])}</span></div>
    <div class="ra-fact"><b>Other deductions</b><span>{_inr(acct["other"])}</span></div>
    <div class="ra-fact"><b>Retention receivable</b><span>{_inr(acct["retention_receivable"])}</span></div>
    <div class="ra-fact"><b>Current position: {_esc(RA.balance_label(out))}</b><span>{_inr(abs(out))}</span></div>
  </div>
  <div class="form-section">
    <div class="section-title">&#128210; Bills and receipts, oldest first</div>
    <div class="cl-wrap tbl-fit"><table class="claims">
      <thead><tr><th>Date</th><th>Document</th><th>Particulars</th>
        <th style="text-align:right;">Billed</th>
        <th style="text-align:right;">Received</th>
        <th style="text-align:right;">TDS</th>
        <th style="text-align:right;">Retention held</th>
        <th style="text-align:right;">Other</th>
        <th style="text-align:right;">Total credit</th>
        <th style="text-align:right;">Retention released</th>
        <th style="text-align:right;">Balance</th></tr></thead>
      <tbody>{"".join(body) or empty}</tbody>
    </table></div>
    <p style="font-size:.75rem;color:var(--muted);margin-top:.6rem;">
      Live figures across the whole revision chain. Billed counts ISSUED RA
      bills (a merged set's round-off included) and tax invoices raised from
      this BOQ; a draft or cancelled bill is not in the account. Each bill
      printed the balance it was raised with; that figure is frozen on the
      bill and is not restated here.
    </p>
  </div>""")


@receipt_bp.route("/new", methods=["GET", "POST"])
def new_receipt():
    """
    Record a payment. `?boq=<id>` records it against that BOQ's running
    account (26 Nov 2026); `?ra=<id>` prefills the tag to that bill and
    records it on the bill's BOQ. Neither: the picker.
    """
    url_ra = (request.args.get("ra") or request.form.get("ra") or "").strip()
    url_boq = (request.args.get("boq") or request.form.get("boq") or "").strip()
    bill, boq_id = _resolve_target(url_ra, url_boq)
    if not boq_id:
        return _picker_page()

    today = _date.today().isoformat()
    data = {"date": today, "amount_raw": "", "mode": "neft",
            "instrument_ref": "", "instrument_date": "", "notes": "",
            "write_off_raw": "", "tds_raw": "", "retention_held_raw": "",
            "other_deduction_raw": "", "other_note": "", "type": "against_bills",
            "ra_tag": str((bill or {}).get("id") or "")}
    error = ""

    # A Resume (formdraft.py, §0 sixty-fourth block, Part 4) only REDRAWS:
    # the typed values come back, nothing is checked, nothing is saved.
    resuming = request.method == "POST" and FD.is_resume(request.form)
    if request.method == "POST":
        tag_id = _posted_tag(request.form, str((bill or {}).get("id") or ""))
        tagged = (STORE.get("ra_bills") or {}).get(tag_id) if tag_id else None
        if tagged is not None and str(tagged.get("boq_id") or "") not in (set(RA.revision_chain(boq_id)) or {boq_id}):
            tagged = None
            error = "That RA bill is on another BOQ."
        if tag_id and tagged is None and not error:
            error = "That RA bill no longer exists."
        data, verr = _validate(request.form, tagged, boq_id)
        if tag_id and not data.get("ra_tag"):
            data["ra_tag"] = tag_id
        error = error or ("" if resuming else verr)
        bill = tagged

    if request.method == "POST" and not resuming:
        # ── B8, OPTIONAL on a receipt. See the form section for CC-2's own
        #    reason. Validated before the record is written so a bad file does
        #    not produce a saved receipt plus an error page; an ABSENT file is
        #    not an error at all here, which is the whole of the asymmetry.
        upload = request.files.get("attachment")
        has_file = bool(upload and (upload.filename or "").strip())
        if not error and has_file:
            ok, why, _m, _sz = attachment.validate(upload)
            if not ok:
                error = why
        # The receipt number, typed forward only (31 Oct 2026, §0 sixty-fourth
        # block, Part 3) — in the SAVE path, never on a GET.
        fy = P.fy_of(data["date"])
        default_seq = SER.next_seq("RCPT", fy)
        seq_used = default_seq
        if not error:
            seq_used, num_err = DN.validate(DN.RCPT, fy, request.form.get("doc_no_seq"),
                                            default_seq, _may_set_number())
            error = error or num_err
        if not error:
            rid = new_id()
            on_boq = str((bill or {}).get("boq_id") or "") or boq_id
            STORE["receipts"][rid] = _record(rid, data, bill, on_boq,
                                             _ref_for(fy, seq_used), P.fy_of(data["date"]))
            DN.note_used(DN.RCPT, fy, seq_used)
            DN.record_override(STORE["receipts"][rid], _ref_for(fy, default_seq),
                               STORE["receipts"][rid]["ref"], _actor_id())
            # NOTHING is written to the RA bill here. Not its `prev_balance`,
            # not any later bill's. That is the contract this module exists to
            # keep — see the module docstring.
            if has_file:
                attachment.save(upload, "receipt", rid)

            if bill:
                note = _overpay_note(bill, data["amount"], exclude_id=rid,
                                     write_off=data["write_off"])
                return redirect(url_for("ra.view_ra", id=bill["id"],
                                        msg=note or "Payment recorded.",
                                        type="error" if note else "success"))
            note = _excess_note(on_boq)
            return redirect(url_for("receipt.statement", boq=on_boq,
                                    msg=note or "Payment recorded.",
                                    type="error" if note else "success"))

    back = (url_for("ra.view_ra", id=bill["id"]) if bill
            else url_for("boq.view_boq", id=boq_id))
    action = (url_for("receipt.new_receipt", ra=bill["id"]) if bill and url_ra
              else url_for("receipt.new_receipt", boq=boq_id))
    return _form(bill, data, error,
                 action=action, back_url=back,
                 submit_label="Record payment",
                 draft=FD.script('form[action*="/receipt/new"]', "receipt",
                                 resumed=resuming),
                 number_html=_number_html(data.get("date") or today,
                                          request.form.get("doc_no_seq")
                                          if request.method == "POST" else ""),
                 boq_id=boq_id)


@receipt_bp.route("/edit/<id>", methods=["GET", "POST"])
def edit_receipt(id: str):
    """
    Correct a receipt.

    **Allowed even after a later bill has snapshotted its effect**, and that is
    a decision rather than an oversight. A payment gets mis-keyed — a
    transposed figure, the wrong bill — and a ledger that cannot be corrected is
    a ledger that is wrong forever. What must not happen is the correction
    silently reaching back into a document that has already been sent, and it
    cannot: the carried balance is stored on each bill and nothing here writes
    to one.

    Where the two then disagree, `ra.prev_balance_drift()` says so on the bill's
    own page. Surface it, never correct it (DOMAIN.md §6).
    """
    rec = (STORE.get("receipts") or {}).get(id)
    if not rec:
        return redirect(url_for("receipt.list_receipts",
                                msg="That receipt no longer exists.", type="error"))

    ra_id = str(rec.get("ra_id") or "")
    bill = (STORE.get("ra_bills") or {}).get(ra_id) or {}
    # 26 Nov 2026: an UNTAGGED receipt is on its BOQ's account with no bill.
    boq_id = str(rec.get("boq_id") or bill.get("boq_id") or "")

    def _raw(k):
        return f'{float(rec.get(k) or 0.0):g}' if rec.get(k) else ""
    data = {
        "date": str(rec.get("date") or ""),
        "amount_raw": f'{float(rec.get("amount") or 0.0):g}',
        "mode": str(rec.get("mode") or "neft"),
        "instrument_ref": str(rec.get("instrument_ref") or ""),
        "instrument_date": str(rec.get("instrument_date") or ""),
        "notes": str(rec.get("notes") or ""),
        "write_off_raw": (f'{float(rec.get("write_off") or 0.0):g}'
                          if rec.get("write_off") else ""),
        "tds_raw": _raw("tds"), "retention_held_raw": _raw("retention_held"),
        "other_deduction_raw": _raw("other_deduction"),
        "other_note": str(rec.get("other_note") or ""),
        "type": RA.receipt_type_of(rec), "ra_tag": ra_id,
        # B8 — so the form can list what is already attached and offer to
        # remove it. Display only; nothing here is written back to the record.
        "id": id,
    }
    error = ""

    later = RA.bills_snapshotting_after(str(rec.get("boq_id") or ""),
                                        int(rec.get("ra_no") or 0))
    note = ""
    if later:
        names = ", ".join(f"RA{int(b.get('ra_no') or 0)}" for b in later)
        note = (f'<div class="form-hint"><span class="fh-icon">&#9888;</span>'
                f'<span><b>{_esc(names)}</b> already stated a previous balance '
                f'that was computed while this receipt stood as it is. '
                f'Correcting it here will <b>not</b> change what those bills '
                f'printed &mdash; a document already sent is not restated. The '
                f'difference will be flagged on each of them.</span></div>')

    if request.method == "POST":
        tag_id = _posted_tag(request.form, ra_id)
        tagged = (STORE.get("ra_bills") or {}).get(tag_id) if tag_id else None
        tag_err = ""
        if tagged is not None and boq_id and \
                str(tagged.get("boq_id") or "") not in (set(RA.revision_chain(boq_id)) or {boq_id}):
            tagged, tag_err = None, "That RA bill is on another BOQ."
        if tag_id and tagged is None and not tag_err:
            tag_err = "That RA bill no longer exists."
        data, error = _validate(request.form, tagged, boq_id)
        error = tag_err or error
        data["id"] = id
        bill = tagged or {}

        # B8 — an edit may add another proof of payment. Still optional, for
        # the same reason it is optional at creation.
        upload = request.files.get("attachment")
        has_file = bool(upload and (upload.filename or "").strip())
        if not error and has_file:
            ok, why, _m, _sz = attachment.validate(upload)
            if not ok:
                error = why
        # The number on EDIT, forward only (2 Nov 2026, Part 4): its own always
        # passes; a higher one is spent and never issued again.
        own_n = DN.ordinal_of(rec.get("ref"))
        _rfy = DN.fy_of_ref(rec.get("ref"), rec.get("fy"))
        typed_n = own_n
        if not error:
            typed_n, error = DN.validate(DN.RCPT, _rfy, request.form.get("doc_no_seq"),
                                         own_n, _may_set_number())
        if not error:
            if typed_n != own_n:
                _was = str(rec.get("ref") or "")
                rec["ref"] = _ref_for(_rfy, typed_n)
                DN.note_used(DN.RCPT, _rfy, typed_n)
                DN.record_override(rec, _was, rec["ref"], _actor_id())
            rec["date"] = data["date"]
            rec["fy"] = P.fy_of(data["date"])
            rec["amount"] = data["amount"]
            rec["write_off"] = data["write_off"]
            # 26 Nov 2026: the type, the tag and the deductions.
            for k in ("type", "tds", "retention_held", "other_deduction", "other_note"):
                rec[k] = data[k]
            rec["ra_id"] = str(bill.get("id") or "")
            rec["ra_ref"] = str(bill.get("ref") or "")
            rec["ra_no"] = int(bill.get("ra_no") or 0)
            rec["leg"] = str(bill.get("leg") or "")
            if bill.get("boq_id"):
                rec["boq_id"] = str(bill.get("boq_id"))
                rec["boq_ref"] = str(bill.get("boq_ref") or rec.get("boq_ref") or "")
            rec["mode"] = data["mode"]
            rec["instrument_ref"] = data["instrument_ref"]
            rec["instrument_date"] = data["instrument_date"]
            rec["notes"] = data["notes"]
            # `ref` is NOT reissued on an edit. It may already be on a
            # remittance advice, and a number that moves is a number nobody can
            # quote back. Same reason `ra_no` is never reassigned.
            if has_file:
                attachment.save(upload, "receipt", id)

            if bill:
                over = _overpay_note(bill, data["amount"], exclude_id=id,
                                     write_off=data["write_off"])
                return redirect(url_for("ra.view_ra", id=bill["id"],
                                        msg=over or "Receipt updated.",
                                        type="error" if over else "success"))
            note = _excess_note(rec.get("boq_id"))
            return redirect(url_for("receipt.statement", boq=rec.get("boq_id"),
                                    msg=(note.replace("Payment recorded.", "Receipt updated.")
                                         if note else "Receipt updated."),
                                    type="error" if note else "success"))

    if not bill and (ra_id or not boq_id):
        return redirect(url_for("receipt.list_receipts",
                                msg="The bill this receipt was filed against is gone.",
                                type="error"))

    return _form(bill or None, data, error,
                 action=url_for("receipt.edit_receipt", id=id),
                 back_url=(url_for("ra.view_ra", id=ra_id) if bill
                           else url_for("receipt.statement", boq=boq_id)),
                 boq_id=boq_id,
                 submit_label="Save receipt", exclude_id=id, extra_note=note,
                 # A receipt saved before receipts were numbered carries no
                 # ref; it is not handed one by an edit, so no box is drawn.
                 number_html=(_number_html(rec.get("date") or "",
                                           request.form.get("doc_no_seq")
                                           if request.method == "POST" else "",
                                           ref=str(rec.get("ref") or ""))
                              if rec.get("ref") else ""))


@receipt_bp.route("/delete/<id>", methods=["GET", "POST"])
def delete_receipt(id: str):
    """
    Remove a receipt entered in error.

    **POST-only for the deletion itself.** The GET is a confirmation page, and
    that is not decoration: a link that destroys is a link a crawler, a prefetch
    or a back button will eventually fire, and none of those three ever sees a
    browser `confirm()`. ABOUT.md §7.9f is the standing rule, and it is explicit
    that the `url_map` sweep does **not** prove this — it only checks that a
    delete route accepts POST, which a route that also destroys on GET would
    pass. This route brings its own test:
    `test_get_on_receipt_delete_destroys_nothing`.

    The confirmation names every later bill that already froze a balance while
    this receipt stood, because those bills will **not** move — the operator
    should know that before confirming, not discover it afterwards.
    """
    rec = (STORE.get("receipts") or {}).get(id)
    if not rec:
        return redirect(url_for("receipt.list_receipts",
                                msg="That receipt no longer exists.", type="error"))

    ra_id = str(rec.get("ra_id") or "")

    if request.method == "POST":
        # B8's cascade — the proof-of-payment file and its metadata row go with
        # the receipt. CC-2: *"Deleting the parent record deletes its file. No
        # orphans."* Same ordering as charge.delete_charge().
        attachment.delete_for_parent("receipt", id)
        STORE["receipts"].pop(id, None)
        # Again: no RA bill is touched. A bill that stated a balance including
        # this money goes on stating it.
        back = (url_for("ra.view_ra", id=ra_id) if ra_id in (STORE.get("ra_bills") or {})
                else url_for("receipt.statement", boq=rec.get("boq_id"))
                if rec.get("boq_id") in (STORE.get("boqs") or {})
                else url_for("receipt.list_receipts"))
        sep = "&" if "?" in back else "?"
        return redirect(f"{back}{sep}msg=Receipt+{rec.get('ref')}+deleted.&type=success")

    later = RA.bills_snapshotting_after(str(rec.get("boq_id") or ""),
                                        int(rec.get("ra_no") or 0))
    later_html = ""
    if later:
        names = ", ".join(f"RA{int(b.get('ra_no') or 0)}" for b in later)
        later_html = (
            f'<br/><br/><b>{_esc(names)}</b> already printed a previous balance '
            f'worked out while this receipt stood. Those documents will '
            f'<b>not</b> change &mdash; they have been sent, and this app does '
            f'not restate a document after the fact. Each will show the '
            f'difference on its own page instead.')

    # 26 Nov 2026: an untagged receipt is against its BOQ, not a bill.
    if ra_id:
        target_html = (f"against <b>RA{_esc(rec.get('ra_no'))}</b> "
                       f"({_esc(rec.get('ra_ref'))})")
        goes_back = (f"That amount goes back onto the outstanding balance of "
                     f"RA{_esc(rec.get('ra_no'))}.")
        keep_url = url_for('ra.view_ra', id=ra_id)
    else:
        target_html = f"against BOQ <b>{_esc(rec.get('boq_ref'))}</b>"
        goes_back = "That amount goes back onto the BOQ's running account."
        keep_url = (url_for('receipt.statement', boq=rec.get('boq_id'))
                    if rec.get('boq_id') else url_for('receipt.list_receipts'))

    return _shell("Delete receipt", f"""
  <div class="page-top"><h1>Delete <span>{_esc(rec.get('ref'))}</span></h1></div>
  <div class="del-box">
    <h2>&#9888; This cannot be undone</h2>
    <div class="del-line">
      You are about to delete receipt <b>{_esc(rec.get('ref'))}</b> &mdash;
      <b>{_inr(rec.get('amount') or 0.0)}</b> received on
      {_esc(rec.get('date'))} {target_html}.<br/><br/>
      {goes_back}
      {later_html}
    </div>
  </div>
{cascade.impact_html(cascade.impact_of("receipts", id))}
  <form method="POST" action="{url_for('receipt.delete_receipt', id=id)}"
        style="display:flex;gap:.7rem;">
    <button type="submit" class="btn">Delete receipt</button>
    <a href="{keep_url}" class="btn btn-ghost">Keep it</a>
  </form>""")
