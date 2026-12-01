"""
The printed documents — and one form — pinned byte-for-byte.

This file exists for one job: to prove that extracting a shared layer changed
**nothing visible** on the pages that already existed and must not move. It has
done that twice now, and each time the baseline was written and committed
BEFORE the extraction it measures, so it is a real observation rather than a
description of the result:

* `docsheet.py` — the printed A4 sheet, lifted out of four documents. The tax
  invoice, the proforma and the purchase order are pinned against it.
* `boqpick.py` — the BOQ line picker, lifted out of `po_draft.py` at its second
  consumer. `/po/create` is pinned against that one.

### What it asserts

Each document is rendered from a **fixed** record — fixed ids, fixed dates,
fixed figures — and the exact response bytes are hashed. A sha256 over the
whole page is a byte comparison: nothing about the page can move without the
digest moving. `db.py` makes the same argument for the same reason (§4,
`_digests`): a hash answers "did this change?" exactly as well as a second copy
of the thing, and a collision is not a risk worth a faster algorithm.

A whole-page digest alone would report *that* the page changed and nothing
else, which is useless when the change is meant to be nil. So each A4 document
is also split on its structural markers and each block hashed separately. A
failure then names **which block moved** — the letterhead, the party block, the
items table, the signature — which is exactly what the extraction needed to be
able to report.

### Re-deriving these numbers

They are deliberately literals, not computed. Regenerating them from the code
under test would make the file assert that the code equals itself.

When a change *is* intended — Step 3 rewrites `/ra/print` on purpose — run the
suite, read the actual digest out of the failure message, and paste it in **in
the same commit as the change**, saying in the commit body what visibly moved.
Never update one of these to make a red suite green without knowing why it
moved.
"""

import base64
import hashlib
import re
from datetime import date as _real_date
from pathlib import Path

import pytest

import branding as B
import settings as settings_mod
from store import STORE


# ── The fixed records ──────────────────────────────────────────────────────
#
# Built as dicts rather than posted through the create forms, and that is the
# point: a golden driven through `/invoice/from/<pid>` would move whenever the
# form moved, and would carry a `uuid4()` into every `url_for` on the page. A
# document whose own id is random cannot be hashed.

GOLD_Q = "gold-quotation-0001"
GOLD_PI = "gold-proforma-0001"
GOLD_TI = "gold-invoice-0001"
GOLD_PO = "gold-purchase-0001"


def _line_items():
    return [
        {"type": "assembly", "name": "Fire pump set, 2280 LPM", "part_no": "FPS-2280",
         "hsn": "84131990", "qty": 2.0, "unit": "Nos", "price": 185000.0,
         "total": 370000.0, "depth": 0},
        {"type": "item", "name": "Pressure switch", "part_no": "PS-10",
         "hsn": "85365090", "qty": 2.0, "unit": "Nos", "price": 0.0,
         "total": 0.0, "depth": 1},
        {"type": "item", "name": "MS heavy duty 'C' class pipe, 150 mm dia",
         "part_no": "PIPE-150", "hsn": "", "qty": 120.0, "unit": "Mtrs",
         "price": 2024.0, "total": 242880.0, "depth": 0},
    ]


TAX_INFO = {"CGST": 55159.20, "SGST": 55159.20, "total": 110318.40,
            "cgst_rate": 9.0, "sgst_rate": 9.0}


@pytest.fixture()
def pinned_identity():
    """
    The specimen company identity, forced on and put back afterwards.

    The letterhead, the foot strip, the signature block and the bank block are
    all read from `branding` at render time, and `branding` is a module global
    that `/settings` rewrites. `ensure_demo_settings()` is **not** enough on its
    own: it is guarded by an unpersisted seed flag and only ever fills a gap, so
    once any earlier test has posted a company field the seeder is a no-op and
    the golden hashes somebody else's letterhead.

    That is not hypothetical — it is what these three assertions did on the
    first full-suite run: green alone, red in the suite, with exactly the four
    identity-bearing blocks moved and the document body untouched.
    """
    saved = STORE["settings"].get(settings_mod.RECORD_ID)
    STORE["settings"][settings_mod.RECORD_ID] = dict(settings_mod.DEMO_COMPANY)
    B.apply_settings(settings_mod.load_saved())
    yield
    if saved is None:
        STORE["settings"].pop(settings_mod.RECORD_ID, None)
    else:
        STORE["settings"][settings_mod.RECORD_ID] = saved
    B.apply_settings(settings_mod.load_saved())


@pytest.fixture()
def golden(client, pinned_identity):
    """One store holding exactly the three documents this file hashes."""
    STORE["quotations"][GOLD_Q] = {
        "id": GOLD_Q, "ref": "QT-0001", "date": "2026-04-10",
        "account_name": "Prudent Teqtis Pvt Ltd", "contact_person": "Mr R Nair",
        "to": "Prudent Teqtis Pvt Ltd\nMr R Nair\nSurvey 21, Whitefield\nBangalore, Karnataka - 560066",
        "bill_gstin": "29AABCP1234C1ZX", "bill_state": "Karnataka",
        "ship_same": "on", "line_items": _line_items(),
        "subtotal": 612880.0, "tax_type": "cgst_sgst", "tax_info": TAX_INFO,
        "grand_total": 723198.40, "total_qty": 122.0,
    }

    STORE["proformas"][GOLD_PI] = {
        "id": GOLD_PI, "ref": "PI-0001", "date": "2026-04-12",
        "quotation_id": GOLD_Q, "quotation_ref": "QT-0001",
        "quotation_date": "2026-04-10",
        "account_name": "Prudent Teqtis Pvt Ltd", "contact_person": "Mr R Nair",
        "to": STORE["quotations"][GOLD_Q]["to"],
        "bill_gstin": "29AABCP1234C1ZX", "ship_same": "on",
        "line_items": [dict(r) for r in _line_items()],
        "subtotal": 612880.0, "tax_type": "cgst_sgst", "tax_info": TAX_INFO,
        "grand_total": 723198.40, "total_qty": 122.0,
        "po_number": "PT/PO/2026/117", "po_date": "2026-04-11",
        "advance_pct": 100.0, "amount_due": 723198.40, "balance_due": 0.0,
        "prior_invoiced": 0.0, "prior_refs": [],
        "payment_terms": "30 days from invoice", "delivery_terms": "Ex-works",
        "delivery_date": "2026-05-15", "dispatch_through": "By Road Transport",
        "incoterms": "", "validity_days": "15", "notes": "",
        "company_branch": "", "auth_signatory": "",
    }

    STORE["invoices"][GOLD_TI] = {
        "id": GOLD_TI, "ref": "SF/TI/26-27/0001", "fy": "26-27",
        "date": "2026-05-20",
        "proforma_id": GOLD_PI, "proforma_ref": "PI-0001",
        "proforma_date": "2026-04-12",
        "quotation_id": GOLD_Q, "quotation_ref": "QT-0001",
        "account_name": "Prudent Teqtis Pvt Ltd", "contact_person": "Mr R Nair",
        "to": STORE["quotations"][GOLD_Q]["to"],
        "bill_gstin": "29AABCP1234C1ZX", "ship_same": "",
        "ship_acct_name": "Prudent Teqtis — Site Store",
        "ship_addr": "Gate 3, Whitefield Campus", "ship_city": "Bangalore",
        "ship_state": "Karnataka", "ship_pin": "560066",
        "ship_phone": "", "ship_gstin": "",
        "line_items": [dict(r) for r in _line_items()],
        "subtotal": 612880.0, "tax_type": "cgst_sgst", "tax_info": TAX_INFO,
        "grand_total": 723198.40, "total_qty": 122.0,
        "place_of_supply": "Karnataka", "pos_code": "29",
        "reverse_charge": False,
        "advance_received": 200000.0, "net_payable": 523198.40,
        "po_number": "PT/PO/2026/117", "po_date": "2026-04-11",
        "dispatch_through": "By Road Transport", "dispatch_doc_no": "BLR/4471",
        "vehicle_no": "KA05 AB 1234", "eway_bill_no": "391004471123",
        "payment_terms": "30 days from invoice",
        "notes": "Balance payable within 30 days.",
        "company_branch": "", "auth_signatory": "",
        # APPROVED — CC-2 B7. See the note on the RA golden below: an
        # approved document emits no print-blanking block, so this sheet
        # is byte-identical to what it was before B6 and B7 existed.
        "approval_status": "approved",
    }

    STORE["purchases"][GOLD_PO] = {
        "id": GOLD_PO, "ref": "SF/PO/26-27/0001", "fy": "26-27",
        "date": "2026-04-18",
        "vendor_id": "", "vendor_name": "Vishwakarma Pumps & Motors Pvt. Ltd.",
        "vendor_gstin": "33AACCV5678D1Z2",
        "to": ("Vishwakarma Pumps & Motors Pvt. Ltd.\nKind Attn: Mr S Ramanathan\n"
               "Plot 44, SIDCO Industrial Estate\nCoimbatore, Tamil Nadu - 641021"),
        "vendor_ref": "VPM/Q/2026/88",
        "quotation_id": GOLD_Q, "quotation_ref": "QT-0001",
        "line_items": [
            {"type": "item", "name": "Fire pump set, 2280 LPM", "part_no": "FPS-2280",
             "hsn": "84131990", "qty": 2.0, "unit": "Nos", "price": 128000.0,
             "total": 256000.0, "depth": 0},
            {"type": "item", "name": "Pressure switch", "part_no": "PS-10",
             "hsn": "", "qty": 4.0, "unit": "Nos", "price": 1150.0,
             "total": 4600.0, "depth": 0},
        ],
        "subtotal": 260600.0, "tax_type": "cgst_sgst",
        "tax_info": {"CGST": 23454.0, "SGST": 23454.0, "total": 46908.0,
                     "cgst_rate": 9.0, "sgst_rate": 9.0},
        "grand_total": 307508.0, "total_qty": 6.0,
        "delivery_date": "2026-05-02",
        "delivery_to": "Samruddhi Fire Services — Whitefield site store",
        "payment_terms": "30 days from invoice", "delivery_terms": "Ex-works",
        "dispatch_through": "By Road Transport", "incoterms": "",
        "status": "Issued",
        "status_history": [{"at": "2026-04-18 09:00", "status": "Issued",
                            "note": "Raised against QT-0001."}],
        "notes": "Please confirm despatch date by return.",
        "company_branch": "", "auth_signatory": "",
        # APPROVED — CC-2 B7. See the note on the RA golden below: an
        # approved document emits no print-blanking block, so this sheet
        # is byte-identical to what it was before B6 and B7 existed.
        "approval_status": "approved",
    }

    yield

    STORE["quotations"].pop(GOLD_Q, None)
    STORE["proformas"].pop(GOLD_PI, None)
    STORE["invoices"].pop(GOLD_TI, None)
    STORE["purchases"].pop(GOLD_PO, None)


@pytest.fixture()
def golden_ra(client, pinned_identity):
    """
    One issued RA bill, fixed end to end.

    Built directly rather than through `/ra/create` for the same reason as the
    three above, plus one of its own: the entry form assigns `ra_no` and mints
    an id server-side, and neither is a thing a golden can hold still.
    """
    import ra

    STORE["boqs"].clear()
    STORE["ra_bills"].clear()

    spec_line = {
        "line_id": "aaaaaaaaaaaa", "item_no": "24", "parent_item_no": "",
        "section": "B", "is_header": True,
        "description": ("Providing and fixing MS heavy duty 'C' class pipe "
                        "conforming to IS 1239 / IS 3589, including all "
                        "fittings, supports and testing."),
        "remark": "", "unit": "", "area_qty": {}, "total_qty": 0.0,
        "supply_base_rate": None, "supply_escalation_pct": 0.0,
        "supply_rate": 0.0, "supply_amount": 0.0,
        "supply_hsn": "", "supply_gst_rate": 18.0,
        "install_base_rate": None, "install_escalation_pct": 0.0,
        "install_rate": 0.0, "install_amount": 0.0,
        "install_sac": "", "install_gst_rate": 18.0,
    }
    child = dict(spec_line, line_id="bbbbbbbbbbbb", item_no="24.b",
                 parent_item_no="24", is_header=False,
                 description="150 mm dia", unit="Mtrs",
                 area_qty={"T1": 700.0}, total_qty=700.0,
                 supply_base_rate=1760.0, supply_escalation_pct=15.0,
                 supply_rate=2024.0, supply_amount=1416800.0,
                 supply_hsn="73063090", supply_gst_rate=18.0)

    STORE["boqs"]["gold-boq"] = {
        "id": "gold-boq", "ref": "SF/BOQ/26-27/0001", "fy": "26-27",
        "date": "2026-04-01", "rev_no": 0, "supersedes": "",
        "project_name": "Sify Bangalore — Fire Protection",
        "site_location": "Whitefield, Bangalore",
        "account_name": "Prudent Teqtis Pvt Ltd", "contact_person": "Mr R Nair",
        "to": "Prudent Teqtis Pvt Ltd\nSurvey 21, Whitefield\nBangalore, Karnataka - 560066",
        "bill_gstin": "29AABCP1234C1ZX", "ship_same": "on",
        "rate_basis_label": "Mohali Rates",
        "sections": [{"code": "B", "title": "Hydrant system", "areas": ["T1"]}],
        "line_items": [spec_line, child],
        "supply_subtotal": 1416800.0, "install_subtotal": 0.0,
        "subtotal": 1416800.0,
        "payment_terms": "", "delivery_terms": "", "notes": "",
        "company_branch": "", "auth_signatory": "",
    }

    c = ra.build_claim(child, 80.0, 2024.0, 120.0, 2024.0)
    subtotal, drows, dtotal, net = ra.bill_totals([c], [])
    tax = ra.compute_tax_totals([c], [], "cgst_sgst", 9.0, 9.0, 18.0)

    bill = {
        "id": "gold-ra", "ref": "SF/RA/26-27/0002", "fy": "26-27",
        "date": "2026-06-05",
        "tax_invoice_ref": "SF-3", "tax_invoice_date": "2026-06-05",
        "po_ref": "PT/WO/2026/44", "po_date": "2026-03-28",
        "boq_id": "gold-boq", "boq_ref": "SF/BOQ/26-27/0001", "boq_rev_no": 0,
        "ra_no": 2, "leg": "supply",
        "project_name": "Sify Bangalore — Fire Protection",
        "site_location": "Whitefield, Bangalore",
        "account_name": "Prudent Teqtis Pvt Ltd", "contact_person": "Mr R Nair",
        "to": STORE["boqs"]["gold-boq"]["to"],
        "bill_gstin": "29AABCP1234C1ZX",
        "claims": [c], "claim_subtotal": subtotal,
        "deductions": drows, "deduction_total": dtotal, "net_payable": net,
        "prev_balance": 250000.0, "prev_balance_refs": ["SF/RA/26-27/0001"],
        "status": "issued", "issued_on": "2026-06-05",
        "cancelled_on": "", "cancel_reason": "",
        "notes": "", "company_branch": "", "auth_signatory": "",
        # ⚠ **APPROVED — CC-2 B7, 29 August 2026, and this is what keeps the
        #   goldens byte-identical.** B7 refuses to print a document that has
        #   not completed its approval ladder, and `/invoice/view` and
        #   `/purchase/view` carry a print-blanking stylesheet when it has not.
        #   An APPROVED document emits neither — `approval.print_block()`
        #   returns the empty string — so the sheet below is exactly the page it
        #   was before B6 and B7 existed, and every digest in this file was
        #   re-measured unchanged rather than re-baselined.
        #
        #   That is also the honest thing for these fixtures to say. After B7 a
        #   printable document IS an approved one, so a golden pinning "the
        #   printed sheet" is pinning an approved document's sheet. The refusal
        #   path has its own tests in `tests/test_approval_b7.py`.
        "approval_status": "approved",
    }
    bill.update(tax)
    STORE["ra_bills"]["gold-ra"] = bill

    yield

    STORE["boqs"].clear()
    STORE["ra_bills"].clear()


# ── Hashing ────────────────────────────────────────────────────────────────

# Ordered structural markers of the shared A4 sheet. Each block runs from its
# own marker to the next one, so a change confined to one block moves exactly
# one digest and the failure message names it.
SHEET_BLOCKS = [
    ("head",       "<head>"),
    ("letterhead", "<thead><tr><td>"),
    ("foot-strip", "<tfoot><tr><td>"),
    ("doc-box",    '<div class="doc-box">'),
    # The class attribute is matched WITHOUT its closing quote, because the
    # delivery challan's party block carries a second class
    # (`doc-header dc-2col`) and would otherwise carry no marker at all. The
    # four sheets that carry the bare class find the identical offset either
    # way, so their digests are untouched — which the four assertions below
    # are what proves.
    ("party",      '<div class="doc-header'),
    ("items",      '<div class="items-wrap">'),
    ("signature",  '<div class="sig-block">'),
]


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _blocks(html: str, markers) -> dict:
    """Split on ordered markers; each block is marker[i] .. marker[i+1]."""
    cuts, missing = [], []
    for name, marker in markers:
        at = html.find(marker)
        if at < 0:
            missing.append(f"{name} ({marker!r})")
        cuts.append((name, at))
    assert not missing, (
        f"the document no longer carries these structural markers: {missing}. "
        f"That is a layout change, not a digest drift — read what moved before "
        f"touching the expected values below.")

    out = {}
    for i, (name, at) in enumerate(cuts):
        end = cuts[i + 1][1] if i + 1 < len(cuts) else len(html)
        out[name] = _sha(html[at:end])
    return out


def _check(html: str, expect_whole: str, expect_len: int, expect_blocks=None,
           markers=SHEET_BLOCKS, what: str = "document"):
    got_len, got_whole = len(html), _sha(html)
    if expect_blocks is not None and got_whole != expect_whole:
        got_blocks = _blocks(html, markers)
        moved = [n for n in expect_blocks if got_blocks[n] != expect_blocks[n]]
        assert not moved, (
            f"{what}: these blocks changed — {moved}. "
            f"Expected {expect_blocks}, got {got_blocks}. "
            f"Whole page {expect_whole} -> {got_whole}, "
            f"{expect_len} -> {got_len} bytes.")
    assert (got_whole, got_len) == (expect_whole, expect_len), (
        f"{what}: the rendered page changed. "
        f"sha {expect_whole} -> {got_whole}, bytes {expect_len} -> {got_len}. "
        f"Every structural block hashed the same, so the difference is outside "
        f"them — the screen chrome, or text between two blocks.")


# ═══ The three documents ═══════════════════════════════════════════════════

# ── Re-baselined 27 August 2026 — the unescaped-output pass ────────────────
#
# **What moved, and why re-baselining is the correct answer here.** All five
# documents moved by exactly **+8 bytes**, in exactly **two blocks** —
# `letterhead` and `foot-strip` — with `head`, `doc-box`, `party`, `items` and
# `signature` hashing identically on every one of them. Nothing about any
# document's layout, figures or wording changed.
#
# The whole of the difference is one character in one field:
#
#     branding.COMPANY_TAGLINE == "Fire Protection Systems & Services"
#
#   before  <div class="lh-tag">&#8212; Fire Protection Systems & Services &#8212;</div>
#   after   <div class="lh-tag">&#8212; Fire Protection Systems &amp; Services &#8212;</div>
#
#   before  <div class="lh-foot">SAMRUDDHI FIRE &middot; Fire Protection Systems & Services</div>
#   after   <div class="lh-foot">SAMRUDDHI FIRE &middot; Fire Protection Systems &amp; Services</div>
#
# `&` -> `&amp;` is +4 bytes, the tagline prints twice per sheet, so +8 bytes
# per document — which is the arithmetic every one of the five reported.
#
# **A browser draws both spellings as the same `&`.** The rendered documents
# are visually identical; only the bytes moved. They moved because
# `COMPANY_TAGLINE` is a `/settings` field that was previously emitted RAW —
# which is the defect this pass closed, demonstrating itself on the one default
# value that happens to contain an escapable character. `B.field()`,
# `docsheet._contact_bit()`, `letterhead()` and `foot_strip()` now escape.
#
# Every other statutory default (`27AAAAA0000A1Z5`, `AAAAA0000A`,
# `SPECIMEN BANK LTD.`, the invented address) is alphanumeric, so no other
# field moved a byte — which is why only these two blocks did.
#
# The old digests are kept in the comment above each set rather than deleted.


# Captured 15 August 2026, against the code as it stood BEFORE `docsheet.py`
# existed. These three numbers are the baseline the extraction is measured by.
# ⚠ **RE-BASELINED 29 August 2026 (third pass) for the NAVIGATION link, and
#   the movement is the intended outcome of an authorised change rather than a
#   surprise.** The employee master shipped on 29 August with no nav entry
#   precisely so that this file would not move; the owner then could not find
#   the page. `dashboard.NAV_ITEMS` gained `Employees`, and because `_nav()` is
#   embedded in every printed page **the bytes moved while the paper did not**.
#
#   Measured, per document: **+248 bytes, and the `head` block ALONE.**
#   `letterhead`, `foot-strip`, `doc-box`, `party`, `items` and `signature` are
#   byte-identical on every one of them. The 248 bytes are one `<a
#   class="nav-link">` inside `<nav>…</nav>`, which
#   `quotation.VIEW_DOC_STYLES` hides with `display:none !important` under
#   `@media print` — so **not one figure, label or visible character on any
#   printed sheet changed.** `tests/test_nav_reachability.py` asserts both
#   halves directly rather than leaving them to this comment.
#
#   ⚠ **The delivery challan did NOT move**: `challan.print_dc` renders no nav
#   at all, which ABOUT.md §7 already recorded as the shape all six should
#   have. Its digest below is untouched, and that is the measurement that says
#   the coupling is avoidable rather than inherent.
#
#   ⚠ **RE-BASELINED AGAIN 29 August 2026 (fifth pass) for the MEASUREMENT
#     register's nav entry** — CC-2 C2. `dashboard.NAV_ITEMS` gained a fourth
#     entry and it is the FIRST DOCUMENT REGISTER in that nav; `dashboard.py`
#     carries the note about what that does to the "the nav is not the launcher"
#     rule.
#
#     Measured, per document: **+342 bytes, and the `head` block ALONE**, on the
#     tax invoice, the proforma, the purchase order, the RA bill and the BOQ
#     line picker. `letterhead`, `foot-strip`, `doc-box`, `party`, `items` and
#     `signature` are byte-identical on every one of them.
#
#     **The 342 bytes are the whole of the delta and they are one anchor.**
#     `NAV_LINK_SEP` plus `<a href="/measurement/" class="nav-link">` plus the
#     `boq` icon SVG plus `Measurements</a>` measures 342 characters exactly,
#     and every page grew by exactly 342 — so the delta is the link and nothing
#     else. It sits inside `<nav>…</nav>`, which `quotation.VIEW_DOC_STYLES`
#     hides with `display:none !important` under `@media print`, so **not one
#     figure, label or visible character on any printed sheet changed.**
#     `tests/test_nav_reachability.py` asserts both halves directly and is now
#     parametrised over BOTH recorded "before" states, so the employee link's
#     confinement is still asserted rather than quietly retired.
#
#     ⚠ **The delivery challan did NOT move again**, for the same reason: it
#     renders no nav at all. Its digest below is untouched a second time.
# ⚠ **RE-BASELINED 14 September 2026 — THE NAV IS GONE FROM EVERY PRINT ROUTE,
#   and this is the LAST time a navigation change can move a printed document.**
#   ABOUT.md §7's first gap ("Global Nav vs Print Goldens") is closed by this
#   commit: `/invoice/view`, `/proforma/view`, `/purchase/view`, `/ra/print` and
#   `/merged/print` no longer call `_nav()`, which gives them the shape
#   `/dc/print`, `/boq/print` and `/po/print` always had. The re-baseline goes
#   the other way from the two before it — to a SMALLER output — and it is the
#   re-baseline that ends re-baselines: from here on, `_nav()` is not on any
#   page this file hashes except the `/po/create` picker, which is a form.
#
#   Measured, per document: **−9,297 bytes, and the `head` block ALONE.**
#
#     | document           | before  | after   | delta  | blocks moved |
#     | tax invoice        | 110,806 | 101,509 | −9,297 | head         |
#     | proforma           | 104,371 |  95,074 | −9,297 | head         |
#     | purchase order     | 107,215 |  97,918 | −9,297 | head         |
#     | RA bill            |  98,254 |  88,957 | −9,297 | head         |
#     | merged tax invoice |  96,624 |  87,327 | −9,297 | head         |
#     | delivery challan   |  83,657 |  83,657 |      0 | none         |
#     | BOQ                | 100,879 | 100,879 |      0 | none         |
#     | draft PO           |  83,807 |  83,807 |      0 | none         |
#     | /po/create picker  |  55,088 |  55,088 |      0 | none         |
#
#   The 9,297 bytes are `<nav>…</nav>` — the brand mark with its base64 logo,
#   the four filtered entries, the subtitle pill — plus the empty persistence
#   strip and the line the call sat on. `letterhead`, `foot-strip`, `doc-box`,
#   `party`, `items` and `signature` are byte-identical on every one of the
#   five, so not one figure, label or visible character on any printed sheet
#   changed; `test_no_print_route_renders_the_nav` below is what keeps it out.
#
#   ⚠ The stylesheet the sheets load (`DS.SHEET_STYLES`) still begins with
#     `BASE_STYLES`, which carries the `nav {}` rules. They are dead on these
#     pages now and are left where they are: `BASE_STYLES` is shared by every
#     page in the application and is not this commit's to edit.
#
# ⚠ **RE-BASELINED 26 October 2026 — THE PAGE EDGE, `head` ALONE, on every
#   printed document** (CLIENT_CHANGES.md §0 fifty-third block, change 3: no
#   browser header or footer on paper). ONE declared re-baseline. Every sheet
#   now loads `docsheet.PRINT_EDGE_STYLES` — `@page { margin:0 }` and the 10 mm
#   margin put back inside the page — at the end of its stylesheet stack, and
#   the joint measurement sheet's `LANDSCAPE_CSS` asks for margin 0 itself.
#
#     | document           | before  | after   | delta  | blocks moved |
#     | tax invoice        | 198,879 | 199,832 |   +953 | head         |
#     | proforma           |  96,225 |  97,178 |   +953 | head         |
#     | purchase order     |  99,240 | 100,193 |   +953 | head         |
#     | RA bill            | 180,106 | 181,059 |   +953 | head         |
#     | delivery challan   | 168,272 | 169,225 |   +953 | head         |
#     | joint measurement  |  96,055 |  97,112 | +1,057 | head         |
#     | BOQ                | 104,850 | 105,803 |   +953 | head         |
#     | draft PO           |  85,129 |  86,082 |   +953 | head         |
#     | merged tax invoice | 176,811 | 177,764 |   +953 | head         |
#     | discounted BOQ     | 105,723 | 106,676 |   +953 | head         |
#     | as-is BOQ          | 108,755 | 109,708 |   +953 | head         |
#     | /po/create picker  |  82,756 |  82,756 |      0 | none         |
#
#   953 bytes is exactly `PRINT_EDGE_STYLES`; the joint sheet's further 104
#   are `LANDSCAPE_CSS`'s margin and its two-line comment. MEASURED, not
#   assumed: with that stylesheet removed and the landscape margin put back,
#   every page above is byte-identical to its capture from before the change
#   (the work order's three goldens in tests/test_work_orders.py too). No
#   letterhead, party, items, totals or signature block moved — and no page
#   golden: the registers do not load the sheet.
GOLD_TI = "gold-ti"
# was ab555e45cd245fa5 / 110208 before the 27 Aug 2026 escaping pass
# was f91031b44e1e7dc7 / 110216 before the 29 Aug 2026 nav re-baseline
# was 92903e2e6134597b / 110464 before the 29 Aug 2026 MEASUREMENT nav entry
# was 9141446abd5ec906 / 110806 before the 14 Sep 2026 nav removal
# was ad1aa6915247c18c / 101509 before the 23 Sep 2026 cancellation overprint.
#     ⚠ **`head` ALONE moved, and every other block is byte-identical** — the
#     +1,698 bytes are the `.lc-mark` / `.lc-band` rules added to
#     INVOICE_STYLES so a cancelled tax invoice prints marked (ABOUT.md §5
#     `/invoice`). `doc-box` is unchanged because `{void_html}` carries its own
#     leading newline and renders as the empty string on an invoice that has
#     not been cancelled, which is what GOLD_TI is. The sheet a customer
#     receives did not move; only what the page is capable of drawing did.
# was 5ddd3ce9c8f7b634 / 103207 before the 30 Sep 2026 COPY LABELS pass.
#
# ── RE-BASELINED 30 September 2026 — every statutory copy, by default ──────
#
# CLIENT_CHANGES.md §0, thirty-sixth block, item A. DECLARED for exactly four
# documents: the tax invoice, the RA bill, the merged RA and the delivery
# challan. Every other golden in this file is byte-identical, and so is every
# `/view` page of those four that is not itself the print route.
#
# The page now prints the WHOLE set (`docsheet.COPIES_TAX_INVOICE` here) — one
# sheet per copy, each a new printed page — where it used to print ORIGINAL
# alone unless `?copy=all` was asked for. Measured, per block, on the four:
#
#   * with `?copy=original`, i.e. ONE copy against the old one-copy page:
#       head       the new `DS.COPY_STYLES` sheet, the toolbar (the TI's own
#                  switch, now `docsheet.copy_toolbar()`), and the opening
#                  `<div class="copy-sheet">` wrapper — plus, on the challan
#                  and the merged RA, whose title band is a `<caption>` that
#                  sits BEFORE the letterhead marker, the band with its label;
#       doc-box    (TI and RA only) the title band: `TAX INVOICE` with its
#                  label right-aligned inside it. On the TI this REPLACES the
#                  old separate `.copy-mark` row above the title;
#       signature  the wrapper's closing `</div>`, one line — this block runs
#                  to the end of the page;
#     and `letterhead`, `foot-strip`, `party` and `items` byte-identical.
#   * on the default page, `signature` also carries copies 2 and 3, which are
#     copy 1 byte-for-byte apart from the label (asserted in
#     `tests/test_copies.py`, not left to this comment).
#
# ── RE-BASELINED 21 October 2026 — THE CLIENT'S OWN BANNER ON EVERY LETTERHEAD ─
#
# CLIENT_CHANGES.md §0, the fiftieth block. DECLARED for all nine documents
# in this file: the text letterhead — the name painted two-tone, the tagline
# between em dashes, the 256 px roundel — is replaced by one picture,
# `assets/letterhead-banner.png`, drawn by `branding.letterhead_top()`; and the
# tagline default becomes the client's own wording, "Fire Protection and Safety
# Engineers", where "Fire Protection Systems & Services" was a guess. MEASURED
# as two halves, each against the suite as the half before it left it:
#
#   banner    `letterhead` ALONE, +1,062 bytes per letterhead (+1,048 on the
#             BOQ, which indents its own copy differently): the banner's
#             base64 is 1,272 characters longer than the 256 px roundel's it
#             replaces, less the name and tagline markup that went with it.
#             On the four documents that print a copy SET (TI, RA, merged, DC)
#             `signature` moved too — copies 2 and 3 run to the end of the page
#             inside that block, each with its own letterhead: +3,186 =
#             3 × 1,062 on the whole page.
#   tagline   `foot-strip` ALONE, −2 bytes per strip: `Fire Protection Systems
#             &amp; Services` is two characters longer than its replacement.
#             The BOQ did not move — its strip prints the schedule's reference
#             instead — and neither did any `letterhead`: the tagline is in
#             the picture now, not in the band's text, which is what the two
#             halves agreeing on every `letterhead` digest shows.
#
#   head, doc-box, party, items, sections, grand and grid are byte-identical on
#   all nine, and so is every figure. The SAME-letterhead assertions below hold
#   as they did: TI, RA, merged, DC and the joint sheet share 339c37010c483651
#   (04efecf6b5fbb2ff from the 29 Oct 2026 SF-mark re-baseline, below);
#   the proforma (branches) and the two purchase orders (no web) still differ.
#   The `/po/create` picker carries no letterhead and did not move.
#
#   ⚠ **The banner was first drawn across the full 190 mm band, and that was
#     measured and withdrawn in the same pass.** It stood 26 mm tall, and the
#     golden QUOTATION — one page before — printed a second carrying one line
#     and a repeated letterhead (headless Chrome, A4). Cropped to its own ink
#     and drawn 130 mm wide it is 18.5 mm tall, and all eleven printed
#     documents print on the pages they did before, desktop and phone-sized
#     paper alike. The digests here are the 130 mm ones.
#
# ⚠ **RE-BASELINED 29 October 2026 — THE SF MARK 1.5×, the banner PICTURE
#   alone** (CLIENT_CHANGES.md §0 fifty-sixth block). The client found the
#   roundel too small; it was redrawn 1.5× inside the same banner, whose size
#   did not change. Every printed document's `letterhead` block moved, and the
#   `signature` block of the four copy-set documents (TI, RA, merged, DC),
#   which carries the second and third copies' letterheads. Every delta is an
#   exact multiple of **+2,228 bytes** — the PNG's growth in base64 — and
#   MEASURED, not assumed: with the old PNG put back, all fifteen goldens
#   passed unchanged. No other block moved, and the banner's 130 mm width and
#   height are untouched, so no document gained a page.
#
# ⚠ **RE-BASELINED 8 November 2026 — THE SF MARK TOP-ALIGNED, the banner
#   PICTURE alone** (Yogesh's call of 8 November 2026, CLIENT_CHANGES.md §0).
#   The client said the mark sat too low beside the name. It was CENTRED on the
#   banner's height while the name's caps begin at the top of the ink, so it
#   printed 17 px — 1.15 mm on paper, 4.5 CSS px — below the cap line. It was
#   translated up 17 px inside the same artwork; `assets/build_banner.py`'s
#   `ROUNDEL_AT` y goes 36 -> 19 and nothing else moved.
#
#   Exactly the shape of the 29 October pass above: every printed document's
#   `letterhead` block moved, and the `signature` block of the four copy-set
#   documents (TI, RA, merged, DC), which carries the second and third copies'
#   letterheads. Every delta is an exact multiple of **+604 bytes** — the PNG
#   grew 29,039 -> 29,491 bytes, which is +604 in base64 — so a one-copy
#   document is +604 and a three-copy document is +1,812.
#
#   MEASURED, not assumed. All nineteen print routes were rendered to HTML
#   before and after: with every inlined PNG masked, each page is TEXT-IDENTICAL
#   to its own before-state, so the copy labels, the signature and stamp block,
#   the Make column, the round-off line, the HSN behaviour, the bank block and
#   the amount in words cannot have moved. Rendered in headless Chromium at A4
#   (landscape for the BOQ and the joint sheet), every element rect — banner,
#   legal, rule, address, contact, doc-box, party, items, signature, foot strip
#   — and every page's scroll height is identical before and after, so no
#   document gained a page. The banner's 130 mm width and 1928 x 274 artwork
#   are untouched.
#
#   The SAME-letterhead assertions still hold, at the new values: TI, RA,
#   merged, DC and the joint sheet share **688623f90590b397**; the two purchase
#   orders and the work order (no web) share **f61c8a23ec9126f2**; the proforma
#   (branches) is **67f72932afda2f2c** and the three BOQs **26c0a97c6cee7e1b**.
#
# ⚠ RE-BASELINED 14 November 2026 — the SF mark 15 mm LEFT and 3 mm HIGHER
#   (Yogesh, option A, CLIENT_CHANGES.md §0 seventy-fourth block, no charge).
#   The banner is now 2150 x 318 (the mark moved 222 / 44 px inside a canvas
#   grown by that much; the name/tagline pixels are byte-identical) and
#   `letterhead_top()`'s img style carries the matching width / left / top.
#   Same blocks as 8 November and no others: `letterhead` everywhere, plus
#   `signature` on the four copy-set documents. Every delta is exactly +1,350
#   bytes per banner (PNG growth in base64 plus the new style string). With
#   every inlined PNG masked each page is text-identical to its before state;
#   in headless Chromium at A4 every element rect outside the banner and every
#   scroll height and page count is identical. Letterheads now: TI, RA,
#   merged, DC and joint sheet **ae58345488ab25e4**; the purchase orders and
#   the work order **fc80725bcba97686**; the proforma **9e3193265fedaf12**;
#   the BOQs **cbc725305de55baf**.
#
# was a571453b8b187735 / 195699 before the 21 Oct 2026 LETTERHEAD BANNER pass
# was 4a7c232bd358c5ef / 198879 before the 26 Oct 2026 PAGE EDGE — see above
TI_WHOLE = "1d43574fc05f834e"   # was dc46e1924ea4b08c (fallback phone 8898606303, 23 Nov 2026), was e7c36cef5f5f03b7 (logo option A, 14 Nov 2026), was 0d37060deb1c65ed (logo top-aligned, 8 Nov 2026), was d7d2dad0a825bea8 (a blank HSN prints a dash +
                                #   the screen note and the HSN button, §0 59th A1,
                                #   29 Oct 2026), was 1fbb4b006cfd12de (SF mark 1.5x)
TI_LEN = 214714   # was 210664 (logo option A, 14 Nov 2026), was 208852 (logo top-aligned, 8 Nov 2026), was 206516 (§0 59th A1, 29 Oct 2026), was 199832 (SF mark 1.5x)
TI_BLOCKS = {"head":       "7175047fae9ddfae",   # was 6715688604fc56b4 (§0 59th A1),   # was cc95826af94b9984 (page edge),
                                                  # was b5312294e91a796f,
                                                  # was 59522cc02d192043,
                                                  # was 13840b8797d6e721,
                                                  # was f76089afb5505200,
                                                  # was 49524db46e29dcc5
             "letterhead": "ae58345488ab25e4",   # was d053b75f9692357e (fallback phone 8898606303, 23 Nov 2026), was 688623f90590b397 (logo option A, 14 Nov 2026), was 04efecf6b5fbb2ff (logo top-aligned, 8 Nov 2026), was 339c37010c483651 (SF mark 1.5x, 29 Oct 2026), was 3c080a57f60c89e9
             "foot-strip": "3e5d06b5f8519396",   # was 1efaaf73d3a0a076
             "doc-box":    "1628f0996b607772",   # was 5e4d6a24b0a5b726
             "party":      "a7c0e4ecf0b1491f",
             # ⚠ CORRECTED 8 November 2026, and NOT by this pass's change:
             #   this literal read ace24562781a2e31 and had been stale for
             #   some time. `_check()` only compares the block dict once the
             #   WHOLE-page digest has moved, so a stale block value sits
             #   unread until the next re-baseline surfaces it. MEASURED: the
             #   `items` block hashes df6d3d2a345cc813 both BEFORE and AFTER
             #   the logo move, so the tax invoice's items table did not move
             #   here either. ABOUT.md §7 gap 118.
             "items":      "df6d3d2a345cc813",
             # ⚠ The LAST block runs to the end of the response, so on this
             #   document it holds the Duplicate and Triplicate copies too —
             #   and therefore their items tables. It moves with `items` for
             #   that reason and for no other (§0 59th A1, 29 Oct 2026).
             "signature": "26b12e5b576a7d39"}   # was edc1577f0aebe9d6 (fallback phone 8898606303, 23 Nov 2026), was 0219ffe06e37ceb1 (logo option A, 14 Nov 2026), was 517cf54f5f4b2adb (logo top-aligned, 8 Nov 2026), was 0745d80e3fbad056 (§0 59th A1,
                                                #   29 Oct 2026), was dff4da7d88d26587 (SF mark 1.5x), was 26d63afbc5714259,
                                                  # was f5511fad8e1212cc

# was 4f7794a81d90071c / 101851 before the 27 Aug 2026 escaping pass
# Was e21237eb007ee61b / 101,859 before the 27 Aug 2026 Phase 3A pass added the
# discount column (CLIENT_CHANGES-2.md A2). **+942 bytes, in two blocks, and
# every one of them is accounted for:**
#
#   head  +721 = the `.c-disc` print rule and its comment (+634), the two
#                `grid-template-columns` rows of the form's line editor widening
#                by one 80px cell (+10), and the mobile rule that hides the new
#                box with the amount (+77). All three live in `PURCHASE_STYLES`
#                and not in `QUOTATION_STYLES`, which is why the quotation, the
#                proforma and the tax invoice below did NOT move.
#   items +221 = one `<th class="c-disc">Disc %</th>` (+41), one `c-disc` cell
#                on each of the two line rows (+84), and one empty `c-disc` cell
#                on each of the three tax summary rows and the Order Value row
#                (+96), which `DS.SUM_BLANKS` / `DS.TOTAL_BLANKS` supply.
#
# letterhead, foot-strip, doc-box, party and signature are byte-identical, and
# so is every figure on the sheet: the golden PO carries no `discount_pct`, so
# its Disc % column prints an em dash and its Order Value is unchanged at
# 307,508.00. A2 moved the shape of this document, not its arithmetic.
# Was 809c8921d502d98b / 102,801 before the 28 August 2026 pass lifted A1's
# Draft-only narrowing. **+1,021 bytes, in ONE block, and every byte of it is
# accounted for:**
#
#   head  +1021 = the `.po-reprice` / `.rp-*` rules and their comment, added to
#                 `PURCHASE_STYLES` for A1's rate-change trail (+939), and the
#                 `<a ... >Reprice</a>` anchor in the action bar (+82, of which
#                 36 are the golden order's own id in the href).
#
# **Why the anchor lands in `head`:** the `head` block runs from `<head>` to
# `<thead><tr><td>`, so it carries the stylesheet, the nav AND the screen action
# bar — everything above the letterhead. It is not only the `<head>` element.
#
# **The anchor is there because the golden order is `Issued`.** Until this pass
# `can_edit_rates()` refused every status but `Draft`, so no Reprice button was
# offered on it. The narrowing was lifted under the 28 August 2026 override
# block, which is the feature, not a regression — `test_po_rate_edit.py`'s
# `test_the_reprice_button_is_offered_on_every_live_order_...` is the assertion
# that names it.
#
# letterhead, foot-strip, doc-box, party and signature are **byte-identical**,
# and so is every figure on the sheet: the golden PO has never been repriced, so
# `_reprice_html()` returns "" and no `Rate changes` panel renders. Nothing on
# the printed document moved — `.po-panel` is `display:none` at print, and the
# only two things that did move are a stylesheet rule and a screen button.
# Moved a second time in the same 28 August 2026 pass, by A3's charge lines.
# **+937 bytes, in the SAME one block, and it is one thing:**
#
#   head  +937 = the `.chg-head` / `.chg-row` / `.chg-tax` rules and their
#                comment, added to `PURCHASE_STYLES` for the charge repeater on
#                `/purchase/create` and `/purchase/edit/<id>`.
#
# ⚠ **`items` did NOT move, and that is the property A3 was built to hold.**
#   The golden order carries no `charges`, so `charges_of()` returns `[]`, no
#   Sub Total row and no charge rows are drawn, and the Taxable Value row prints
#   `taxable_value` — which falls back to `subtotal` and is the identical
#   260,600.00 it always printed. Order Value is unchanged at 307,508.00. **Not
#   one figure on the printed sheet moved**; a stylesheet did.
#
# Moved a THIRD time on 29 August 2026, by the extra free-text purchase-order
# lines. **+1,800 characters, in the SAME one block, and it is one thing:**
#
#   head  +1,800 = the `.xl-head` / `.xl-row` / `.xl-assumed` rules and their
#                  comments, added to `PURCHASE_STYLES` for the extra-line
#                  repeater on `/purchase/create` and `/purchase/edit/<id>`.
#
# That figure was **measured, not derived**: the stylesheet block added to
# `PURCHASE_STYLES` is 1,800 characters long and the page grew by 1,800, so the
# delta is the stylesheet and nothing else — not one other character of this
# document moved.
#
# ⚠ **`items` did NOT move again, for the same reason and a second one.** The
#   golden order carries no `extra_lines`, so `extra_lines_of()` returns `[]`
#   and the loop that draws them runs zero times: no extra row, no serial
#   number consumed, nothing added to `total_qty`, and `subtotal` unchanged at
#   260,600.00 because `extra_lines_total([])` is 0.0. Order Value is still
#   307,508.00. The `job costing` chip is also unchanged — its extra-parts
#   clause renders only when there is extra-line value, exactly as
#   `reprice_btn` renders only on a live order.
#
# ⚠ **The assumed-rate chip cannot reach this document even when an order does
#   carry one.** `.xl-assumed` is `display:none` at print. That is asserted
#   directly in `tests/test_po_extra_lines.py` rather than inferred from here.
# Moved a FOURTH time on 14 September 2026, by the HSN box on the extra-parts
# repeater. **+66 bytes, in the SAME one block, and it is one thing:**
#
#   head  +66 = the `.xl-head, .xl-row` grid gaining one `100px` column, the
#               mobile rule hiding `extra_hsn` with the other narrow cells, and
#               the comment above them saying so — all in `PURCHASE_STYLES`.
#
# That figure was **measured, not derived**: `PURCHASE_STYLES` grew by 66
# characters against `HEAD` and the page grew by 66, so the delta is the
# stylesheet and nothing else.
#
# ⚠ **`items` did NOT move, for the reason it never has.** The golden order
#   carries no `extra_lines`, so no extra row is drawn and no HSN cell — full
#   or chipped — reaches this sheet. On an order that DOES carry one, the HSN
#   cell now prints what was typed, and the `add HSN` chip only where nothing
#   was; until this pass that chip was asking for a figure no form had a box
#   for, which is the defect the box closes.
# was 0b7ed84b19fa2646 / 106559 before the 29 Aug 2026 nav re-baseline
# was a7b30226a545aa62 / 106807 before the 29 Aug 2026 MEASUREMENT nav entry
# was ac40e815028168a7 / 107149 before the 14 Sep 2026 extra-parts HSN box
# was 787bf73b6440206f / 107215 before the 14 Sep 2026 nav removal
# was 32a83f94e0620545 / 97918 before the 21 Oct 2026 LETTERHEAD BANNER pass —
#     see the note above TI_WHOLE
# was 766ed2f54d4455f1 / 98978 before 26 Oct 2026 — the MAKE COLUMN
#     (CLIENT_CHANGES.md §0 fifty-third block, change 2), declared.
#     ⚠ **`items` ALONE moved, +262 bytes.** MEASURED, not assumed: remove the
#     one `<style>` carrying `docsheet.MAKE_CSS`, the one `<th class="c-make">`
#     and the golden's two empty `<td class="c-make"></td>` cells, and put the
#     summary labels' colspan back from 5 to 4, and the page hashes to
#     766ed2f54d4455f1 / 98978 again, whole. `head` did not move: the column's
#     width rides inside the items block, not in `PURCHASE_STYLES`.
# was bb87f899701ea744 / 99240 before the 26 Oct 2026 PAGE EDGE — see above GOLD_TI
# was 249b2e228c4df02c / 104761 before 2 Nov 2026 — the FULL-EDIT pass
#     (CLIENT_CHANGES.md §0, 2 Nov 2026 block, Part 1), declared. ⚠ **`head`
#     ALONE moved, +10 bytes, and it is SCREEN ONLY:** the action bar's
#     "Reprice" button now reads "&#9998;&nbsp;Edit", because `/purchase/edit`
#     is the full edit form. MEASURED by rendering this golden on 5a060e7 and
#     on the change and diffing: that one line is the whole difference. The
#     edit-after-issue band is "" for an order never edited after issue, so it
#     adds nothing here. `items` below was re-measured at the same time: the
#     base itself renders efbfbd2531459c06 (the stored d6563a7e3202057d was
#     already stale, unseen because blocks are read only when the whole moves).
# ⚠ RE-BASELINED 17 November 2026 — `head` ONLY, +98 bytes (§0 seventy-eighth
#   block): the screen-only "Create DC" button in the action bar. Measured in
#   this fixture before the baseline was touched: the page with that one
#   anchor removed hashes to the OLD 7dd11fced885267f / 106725 exactly. Every
#   printed block (letterhead, foot-strip, doc-box, party, items, signature)
#   is byte-identical — the order's PRINT did not move. Old head f2506d2ff61a54c6.
# ⚠ AND AGAIN 17 November 2026 — `head` ONLY, +679 bytes (§0 eightieth
#   block): the screen-only NUMBER-ONLY form in the order's status panel
#   (`number_only`, the free-format box and its Save button). Measured in this
#   fixture: with that one <form> removed the page hashes to the OLD
#   8596ca1c1c23d4d1 / 106823 exactly. Every printed block is unchanged.
#   Old head 4ebf4dfaf95ccbb6.
PO_WHOLE, PO_LEN = "1249c5eefc755e59", 107502   # was 7a0f2d37cf942b3a (fallback phone 8898606303, 23 Nov 2026), was 8596ca1c1c23d4d1 / 106823 (§0 80th, number form), was 7dd11fced885267f / 106725 (§0 78th, Create DC), was a192f10746beb57c / 105375 (logo option A, 14 Nov 2026), was ef8ad4babd4ecbde / 104771 (logo top-aligned, 8 Nov 2026), was 249b2e228c4df02c / 104761, was 576cc3e7a9ddba40 / 102421
                                #   (§0 59th A1, 29 Oct 2026), was ae90e14f6bb98530 /
                                #   100193 (SF mark 1.5x)
PO_BLOCKS = {"head":       "6c492891d7111fa5",   # was 4ebf4dfaf95ccbb6 (§0 80th, number form), was f2506d2ff61a54c6 (§0 78th, Create DC), was 6a1a651b90ded6e8 (Edit button, 2 Nov 2026), was d5dcf006e5a8f876 (§0 59th A1),   # was bf2fc2b883a29ca6 (page edge),
                                                 # was b0183c538998f277,
                                                 # was e6bade8d45a63f6a,
                                                 # was 09c8c69b2580ee92,
                                                 # was 823a24d818d5f0c3,
                                                 # was aa05dcac55729c51,
                                                 # was c4b27c10e58c1b4f,
                                                 # was 5354379fd4182ed2,
                                                 # was d0df61b20bb3a42e
             "letterhead": "fc80725bcba97686",   # was 778efd663d37a234 (fallback phone 8898606303, 23 Nov 2026), was f61c8a23ec9126f2 (logo option A, 14 Nov 2026), was c4a45f66ecc72034 (logo top-aligned, 8 Nov 2026), was cb317962a23773f0 (SF mark 1.5x, 29 Oct 2026), was 2800166c693cc2f1
             "foot-strip": "3e5d06b5f8519396",   # was 1efaaf73d3a0a076
             "doc-box":    "ffe286e7afd8c90b",
             "party":      "307d35714073c084",
             "items":      "efbfbd2531459c06",   # measured on 5a060e7 (2 Nov 2026), was d6563a7e3202057d (stale), was 5e17a6d93410823c (Make),
                                                 # was fd759d99cf4b162a
             "signature":  "5717ca48143d8b6e"}

GOLD_PI = "gold-pi"
# was 4969d5e4f6a6508b / 103773 before the 27 Aug 2026 escaping pass
# was d4fe110738e8d20f / 103781 before the 29 Aug 2026 nav re-baseline
# was 9a509c8c1f87ce5c / 104029 before the 29 Aug 2026 MEASUREMENT nav entry
# was 8cf87b4361ccc740 / 104371 before the 14 Sep 2026 nav removal
# was cdf95f1856eff934 / 95074 before the 21 Oct 2026 PICTURES pass. **+91
#     bytes, in ONE block, and it is one thing:** the
#     `\n    <a href="/proforma/pictures/gold-pi" ...>Pictures</a>` anchor in
#     the screen action bar, drawn because the golden client can reach
#     `proforma.pictures`. MEASURED, not derived: removing that one 91-byte
#     string from the new page gives back cdf95f1856eff934 exactly. `items` did
#     NOT move — the golden PI's lines carry no picture, so no Image column and
#     no `.c-img` stylesheet are drawn; every figure is unchanged. The golden
#     PO did not move at all: it is APPROVED, so `purchase.pictures_allowed()`
#     refuses it and no button is drawn (the same lock that withholds Delete).
# was dded298848fde613 / 95165 before the 21 Oct 2026 LETTERHEAD BANNER pass —
#     see the note above TI_WHOLE
# was a7cbb6c59b153765 / 96225 before the 26 Oct 2026 PAGE EDGE — see above GOLD_TI
PI_WHOLE = "530da9548138757d"   # was e1c7ce557b7fea75 (fallback phone 8898606303, 23 Nov 2026), was dad14b5981dcee25 (logo option A, 14 Nov 2026), was 37de47a535e3f354 (logo top-aligned, 8 Nov 2026), was bd2c396381b313b2 (§0 64th, 31 Oct 2026: the
                                #   SCREEN action bar gained "Edit" — +81 bytes,
                                #   one <a>; nothing on paper moved), was f6642309ef59b171 (§0 59th A1, 29 Oct 2026),
                                #   was bf009adade1b81ca (SF mark 1.5x)
PI_LEN = 103884   # was 102534 (logo option A, 14 Nov 2026), was 101930 (logo top-aligned, 8 Nov 2026), was 101849 (§0 64th, the Edit button), was 99406 (§0 59th A1, 29 Oct 2026), was 97178 (SF mark 1.5x)
PI_BLOCKS = {"head":       "3a9bb162da8740a8",   # was 0721e2b8c58c88bb (§0 64th, Edit button), was aa1c5df88915a319 (§0 59th A1),   # was f947cd7d3d6700f5 (page edge),
                                                  # was 8d0355644f96b13c,
                                                  # was fb2abee257b52d86,
                                                  # was 0250890a6d6e2f6b,
                                                  # was a3b342e73adf07fc
             "letterhead": "9e3193265fedaf12",   # was 0b9a46e34f5c2d44 (fallback phone 8898606303, 23 Nov 2026), was 67f72932afda2f2c (logo option A, 14 Nov 2026), was 43c445575e04fad1 (logo top-aligned, 8 Nov 2026), was bfb41f646e64b978 (SF mark 1.5x, 29 Oct 2026), was 1c368b0c8259abe0
             "foot-strip": "3e5d06b5f8519396",   # was 1efaaf73d3a0a076
             "doc-box":    "77fa68a83f706064",
             "party":      "9427bbb3e9495dd8",
             # was ee2126dae594bc30 — §0 64th: a diff of the render before
             #   and after shows exactly ONE added line, the screen-only Edit
             #   <a>; this cut's digest moved with it. Nothing printed moved.
             "items":      "d92b6e3c4181442c",
             "signature":  "964248284443ca1b"}

# Recaptured after `/ra/print` was rebuilt on the shared A4 sheet. The previous
# baseline was `88a55e81022ec48a` / 53,382 bytes — a `.doc-paper` card in Inter
# over a slate palette, with no letterhead, no page frame and money in Western
# digit grouping. See the test below for what moved.
GOLD_RA = "gold-ra"
# was 2e12fa898f1b39fe / 97656 before the 27 Aug 2026 escaping pass
# was 1c5f5c7e6720628f / 97664 before the 29 Aug 2026 nav re-baseline
# was 7f964e7dceb2699f / 97912 before the 29 Aug 2026 MEASUREMENT nav entry
# was 74982d79ad492c09 / 98254 before the 14 Sep 2026 nav removal
# was 1a6acf617d3c07f8 / 88957 before the 30 Sep 2026 COPY LABELS pass — the
#     RA bill is headed TAX INVOICE and prints Rule 48's set now; see the note
#     above TI_WHOLE for what moved in which block. The RA bill had no copy
#     labels before, in any commit on any branch.
# was 6620a2d2d80ac71f / 176926 before the 21 Oct 2026 LETTERHEAD BANNER pass —
#     see the note above TI_WHOLE
# was a89e24d6c07f36c8 / 180106 before the 26 Oct 2026 PAGE EDGE — see above GOLD_TI
RA_WHOLE = "ef3cc1e08e08702e"   # was 2d33465e3af5ae89 (fallback phone 8898606303, 23 Nov 2026), was 6db010aca0b6d9ce (logo option A, 14 Nov 2026), was cc3ab2d29c626296 (logo top-aligned, 8 Nov 2026), was 6bc631a0e697752e (SF mark 1.5x, 29 Oct 2026)
RA_LEN = 193605   # was 189555 (logo option A, 14 Nov 2026), was 187743 (logo top-aligned, 8 Nov 2026), was 181059 (SF mark 1.5x, 29 Oct 2026)
RA_BLOCKS = {"head":       "c42fcf29d70a3d97",   # was 04352cf9a114cef6 (page edge),
                                                  # was 184a84d3609eaf57,
                                                  # was 837ea9b648848976,
                                                  # was 924f39af975d8d7b,
                                                  # was ea1ccbaa59c99616
             "letterhead": "ae58345488ab25e4",   # was d053b75f9692357e (fallback phone 8898606303, 23 Nov 2026), was 688623f90590b397 (logo option A, 14 Nov 2026), was 04efecf6b5fbb2ff (logo top-aligned, 8 Nov 2026), was 339c37010c483651 (SF mark 1.5x, 29 Oct 2026), was 3c080a57f60c89e9
             "foot-strip": "3e5d06b5f8519396",   # was 1efaaf73d3a0a076
             "doc-box":    "6825f4877677a096",   # was 44c7368b5a1b2380
             "party":      "0a1ad2e74686542a",
             "items":      "92f5cc2dd233b05b",
             "signature": "0b0aa2b2d7c91e36"}   # was c318f29acd4ffd69 (fallback phone 8898606303, 23 Nov 2026), was b7baf21330efe359 (logo option A, 14 Nov 2026), was 36ce5f426be93164 (logo top-aligned, 8 Nov 2026), was e597061d224c485a (SF mark 1.5x, 29 Oct 2026), was 2b6837686196c8a3,
                                                  # was 4ebebebbdf2383c8


def test_the_tax_invoice_document_is_unchanged(client, golden):
    """`/invoice/view/<id>` — the Rule 46 sheet. Must not move."""
    r = client.get(f"/invoice/view/{GOLD_TI}")
    assert r.status_code == 200
    _check(r.get_data(as_text=True), TI_WHOLE, TI_LEN, TI_BLOCKS,
           what="tax invoice")


def test_the_proforma_document_is_unchanged(client, golden):
    """
    `/proforma/view/<id>` — the payment-request sheet.

    Pinned for one specific reason: the **bank block** on this page is the one
    the RA bill needed, and moving it into `docsheet.py` is the only way both
    documents can carry the same one without `ra.py` importing `proforma.py`.
    A relocation that changes the page it came from is not a relocation.
    """
    r = client.get(f"/proforma/view/{GOLD_PI}")
    assert r.status_code == 200
    _check(r.get_data(as_text=True), PI_WHOLE, PI_LEN, PI_BLOCKS,
           what="proforma invoice")


def test_the_purchase_order_document_is_unchanged(client, golden):
    """`/purchase/view/<id>` — the buy-side sheet. Must not move."""
    r = client.get(f"/purchase/view/{GOLD_PO}")
    assert r.status_code == 200
    _check(r.get_data(as_text=True), PO_WHOLE, PO_LEN, PO_BLOCKS,
           what="purchase order")


def test_the_ra_bill_document_matches_its_recorded_baseline(client, golden_ra):
    """
    `/ra/print/<id>` — the RA bill tax invoice, now on the shared A4 sheet.

    This one was **expected to change** and did. What moved, against the
    53,382-byte baseline captured before the rework:

    - it gained the repeating **letterhead** and the `.page-frame` that carries
      it onto every printed page, the **foot strip**, the amber `todo-chip`
      treatment for a blank HSN/SAC, and a proper **signature block** with the
      company GSTIN and PAN;
    - the four `.box-card` panels became the sheet's three-cell **party block**,
      so the buyer sits where the buyer sits on every other document and the
      two number series read as two rows of meta rather than as prose;
    - the items table became the sheet's eight-column `.q-table`, with **Qty
      before Unit** as the other documents have it, and the totals became
      `docsheet` rows;
    - money moved from `&#8377;&nbsp;{v:,.2f}` to `_inr()` — **Indian digit
      grouping, no symbol**, which is what ABOUT.md §9 has always specified for
      a printed document and what the other four already did;
    - the bank block is the proforma's, not a second one.

    What did **not** move: every figure, every item number, every HSN/SAC and
    the whole snapshot contract. `tests/test_ra_print_immutability.py` is what
    holds that, and it still does.
    """
    r = client.get("/ra/print/gold-ra")
    assert r.status_code == 200
    _check(r.get_data(as_text=True), RA_WHOLE, RA_LEN, RA_BLOCKS,
           what="RA bill")


def test_the_ra_bill_and_the_tax_invoice_carry_the_SAME_letterhead(
        client, golden, golden_ra):
    """
    The point of the whole exercise, asserted directly.

    Four documents used to write their own letterhead and their own foot strip.
    The client's complaint was not that any one of them was wrong — it was that
    they did not look like each other. So the assertion is not "both have a
    letterhead" but **the same bytes**, and it fails the day somebody adds a
    line to one document instead of to `docsheet.letterhead()`.

    **The RA bill and the tax invoice must match exactly**, because they are
    the same instrument: both are headed TAX INVOICE, both create a GST
    liability, and Rule 46 wants the supplier's GSTIN on the face of each.

    Two documents differ, both on purpose and both pinned here so that a change
    to either is a decision rather than a drift:

    - the **proforma** prints the branch list where these two print the GSTIN.
      A proforma is not a statutory record and says so on its own face;
    - the **purchase order** omits the web address. That one is *not*
      defensible, is not defended, and is ABOUT.md §7 gap 18.

    Every one of the four carries the same foot strip, with no exceptions.
    """
    ti = _blocks(client.get(f"/invoice/view/{GOLD_TI}").get_data(as_text=True),
                 SHEET_BLOCKS)
    pi = _blocks(client.get(f"/proforma/view/{GOLD_PI}").get_data(as_text=True),
                 SHEET_BLOCKS)
    po = _blocks(client.get(f"/purchase/view/{GOLD_PO}").get_data(as_text=True),
                 SHEET_BLOCKS)
    ra = _blocks(client.get("/ra/print/gold-ra").get_data(as_text=True),
                 SHEET_BLOCKS)

    assert ra["letterhead"] == ti["letterhead"], (
        "the RA bill and the tax invoice print different letterheads. They are "
        "the same instrument and they render through docsheet.letterhead() "
        "precisely so they cannot diverge.")

    assert pi["letterhead"] != ti["letterhead"], (
        "the proforma's letterhead now matches the tax invoice's. If the "
        "GSTIN-for-branches swap was dropped deliberately, drop "
        "docsheet.letterhead()'s `show_branches` flag with it rather than "
        "leaving a parameter nothing uses.")
    assert po["letterhead"] != ti["letterhead"], (
        "the PO's letterhead now matches the others — if that was deliberate, "
        "drop `show_web` and close ABOUT.md §7 gap 18.")

    foots = {ti["foot-strip"], pi["foot-strip"], po["foot-strip"],
             ra["foot-strip"]}
    assert len(foots) == 1, (
        f"four documents, {len(foots)} different foot strips: {foots}")


# ═══ The BOQ line picker, pinned BEFORE it is extracted ════════════════════
#
# `/po/create` is not an A4 sheet, so it gets its own marker list. The blocks
# are chosen to isolate the four things the extraction could plausibly move:
# the stylesheet stack (which carries the `.pk-*` rules), the tools bar, the
# rendered rows, and the JavaScript.

GOLD_PICK_BOQ = "gold-pick-boq"

PICKER_BLOCKS = [
    ("head",    "<head>"),
    ("intro",   '<div class="set-intro"'),
    ("vendor",  '<div class="section-title">Supplier</div>'),
    ("details", '<div class="section-title">Order details</div>'),
    ("lines",   '<div class="section-title">Lines to order</div>'),
    ("tools",   '<div class="pk-tools">'),
    ("rows",    "<tbody>"),
    ("payload", "var LINE_IDS"),
    ("js",      "function el(id)"),
]


class _FixedToday:
    """`datetime.date` with today nailed down. Only `today()` is ever called."""

    @staticmethod
    def today():
        return _real_date(2026, 8, 16)


# The collections the RAIL counts on every screen page (14 September 2026)
# that `conftest.client` does not clear between tests AND no golden fixture in
# this file owns. A form's golden reads every one of them now — `Projects 3`,
# `Employees 2` — so a fixture that pinned only the picker's own records
# rendered a different `head` block depending on which tests had run first.
# `tests/test_page_golden.py::world` holds all of them still; this is the same
# rule for the one pinned form. `ra_bills`, `boqs`, `delivery_challans`,
# `measurements`, `purchase_orders` and the sell-side four are NOT here: each
# is set by a golden fixture, and `golden_picker` depends on every one of those
# so that the form renders in the same world whichever test asks for it.
RAIL_COUNTED = ("projects", "employees", "attendance", "charges", "receipts")


@pytest.fixture()
def pinned_counts(client):
    """
    Every counted collection no golden owns, emptied — and the user table cut
    down to the signed-in test Owner alone, so `Users & Access` reads 1 — then
    put back afterwards. Used by the pinned FORM (`/po/create`); the printed
    documents render no rail and need none of this.
    """
    import auth

    saved = {k: dict(STORE.get(k) or {}) for k in RAIL_COUNTED + ("users",)}
    for k in RAIL_COUNTED:
        STORE.setdefault(k, {}).clear()
    with client.session_transaction() as session:
        me = session.get(auth.SESSION_KEY)
    # In place, never rebound: `STORE` is one shared dict and the collection
    # object may be held by reference elsewhere.
    keep = {uid: u for uid, u in saved["users"].items() if uid == me}
    STORE["users"].clear()
    STORE["users"].update(keep)
    yield
    for k, v in saved.items():
        STORE[k].clear()
        STORE[k].update(v)


@pytest.fixture()
def golden_picker(client, pinned_identity, pinned_counts, golden, golden_ra,
                  golden_dc, golden_dpo, golden_merged, golden_ms, monkeypatch):
    """
    `/po/create?boq=<id>` — the BOQ line picker, held still.

    ⚠ **It depends on EVERY other golden fixture in this file from 14 September
      2026, and the order of the parameters is the order they run.** The rail
      on this form counts every register, so its `head` block reads the RA
      bills, the challans, the sheets and the sell-side documents — and one
      digest can only hold in every test that renders it if every test renders
      it in the same world. Alone it used to see whatever the previous test
      left; beside `golden_ra` it saw one bill more. Now it always sees the
      golden world, and `pinned_counts` holds still what no golden owns.

    Captured **before** the grid was lifted out of `po_draft.py` into
    `boqpick.py`, for exactly the reason the four sheets above were captured
    before `docsheet.py` existed: a digest taken afterwards asserts only that
    the code equals itself.

    Four things on this page move on their own, and each is pinned rather than
    hashed around — a normalisation applied to the page before hashing would be
    a second thing that can be wrong:

    * the **company identity**, via `pinned_identity`;
    * **today's date**, which fills the form's date box. `po_draft._date` is
      replaced with a fixed stand-in;
    * the **draft-PO series**, which prints in the intro band as the number
      this order will take — the record is removed so the defaults stand;
    * the **address book**, which fills the vendor picker. It is one of the two
      collections `conftest.client` does not clear between tests, so it is
      snapshotted, emptied, re-seeded and put back.

    The BOQ itself is a fixed three-line schedule rather than the seeded Sify
    one: it carries a specification header with two sizes under it and one
    standalone line, which is every row shape the grid renders — folded child,
    fold point with a `spec · N items` tag, and an unparented row.
    """
    import address
    import po_draft
    import settings as SET

    monkeypatch.setattr(po_draft, "_date", _FixedToday)

    saved_addresses = dict(STORE["addresses"])
    saved_seed = STORE.get("_addr_seeded")
    saved_series = STORE["settings"].get(SET.PO_SERIES_RECORD)
    STORE["addresses"].clear()
    STORE["_addr_seeded"] = False
    address.ensure_demo_addresses()
    STORE["settings"].pop(SET.PO_SERIES_RECORD, None)
    STORE.setdefault("purchase_orders", {}).clear()

    head = {
        "line_id": "cccccccccccc", "item_no": "24", "parent_item_no": "",
        "section": "B", "is_header": True,
        "description": ("Providing and fixing MS heavy duty 'C' class pipe "
                        "conforming to IS 1239 / IS 3589, including all "
                        "fittings, supports and testing."),
        "remark": "", "unit": "", "area_qty": {}, "total_qty": 0.0,
        "supply_base_rate": None, "supply_escalation_pct": 0.0,
        "supply_rate": 0.0, "supply_amount": 0.0,
        "supply_hsn": "", "supply_gst_rate": 18.0,
        "install_base_rate": None, "install_escalation_pct": 0.0,
        "install_rate": 0.0, "install_amount": 0.0,
        "install_sac": "", "install_gst_rate": 18.0,
    }
    kid_a = dict(head, line_id="dddddddddddd", item_no="24.a",
                 parent_item_no="24", is_header=False,
                 description="80 mm dia", unit="Mtrs",
                 area_qty={"T1": 120.0}, total_qty=120.0,
                 supply_base_rate=980.0, supply_rate=1127.0,
                 supply_amount=135240.0, supply_hsn="73063090")
    kid_b = dict(kid_a, line_id="eeeeeeeeeeee", item_no="24.b",
                 description="150 mm dia", area_qty={"T1": 700.0},
                 total_qty=700.0, supply_base_rate=1760.0,
                 supply_rate=2024.0, supply_amount=1416800.0)
    loose = dict(head, line_id="ffffffffffff", item_no="31",
                 parent_item_no="", is_header=False,
                 description="Butterfly valve 80 mm, wafer type, cast iron body",
                 unit="Nos", area_qty={"T1": 4.0}, total_qty=4.0,
                 supply_base_rate=6200.0, supply_rate=7130.0,
                 supply_amount=28520.0, supply_hsn="84818030")

    STORE["boqs"][GOLD_PICK_BOQ] = {
        "id": GOLD_PICK_BOQ, "ref": "SF/BOQ/26-27/0007", "fy": "26-27",
        "date": "2026-04-01", "rev_no": 0, "supersedes": "",
        "project_name": "Sify Bangalore — Fire Protection",
        "site_location": "Whitefield, Bangalore",
        "account_name": "Prudent Teqtis Pvt Ltd", "contact_person": "Mr R Nair",
        "to": "Prudent Teqtis Pvt Ltd\nSurvey 21, Whitefield\nBangalore, Karnataka - 560066",
        "bill_gstin": "29AABCP1234C1ZX", "ship_same": "on",
        "rate_basis_label": "Mohali Rates",
        "sections": [{"code": "B", "title": "Hydrant system", "areas": ["T1"]}],
        "line_items": [head, kid_a, kid_b, loose],
        "supply_subtotal": 1580560.0, "install_subtotal": 0.0,
        "subtotal": 1580560.0,
        "payment_terms": "", "delivery_terms": "", "notes": "",
        "company_branch": "", "auth_signatory": "",
    }

    yield

    STORE["boqs"].pop(GOLD_PICK_BOQ, None)
    STORE["purchase_orders"].clear()
    STORE["addresses"].clear()
    STORE["addresses"].update(saved_addresses)
    STORE["_addr_seeded"] = saved_seed
    if saved_series is None:
        STORE["settings"].pop(SET.PO_SERIES_RECORD, None)
    else:
        STORE["settings"][SET.PO_SERIES_RECORD] = saved_series


# Captured 16 August 2026, against the code as it stood BEFORE `boqpick.py`
# existed. These are the baseline the extraction is measured by.
GOLD_PICK_BOQ = "gold-pick"
# was 2cbe1a602a7943f6 / 54498 before the 29 Aug 2026 nav re-baseline. ⚠ This
# one is a FORM, not a printed sheet — it moved for the same +248 bytes and
# nothing about the picker itself changed: `intro`, `vendor`, `details`,
# `lines`, `tools`, `rows`, `payload` and `js` are all byte-identical.
# was c5f1a8da473a7c42 / 54746 before the 29 Aug 2026 MEASUREMENT nav entry —
# **+342 bytes, the same one anchor**, and the same eight blocks are again
# byte-identical. A form is not paper, so nothing here is a print claim; it is
# pinned because `boqpick.py` is shared and this is where a drift would show.
# was fa67dd4e4be6ee70 / 55088 before the 14 Sep 2026 SIDEBAR. ⚠ **This is the
# ONE page in this file that moved for the sidebar, and it moved because it is
# a FORM and not a printed document**: it renders the app shell, and the shell
# was redrawn. **+26,282 bytes, in the `head` block ALONE** — the shell's
# stylesheet and script, the rail, the top bar, and the user chip this page
# had been denied while its chrome was hashed beside the printed sheets.
# `intro`, `vendor`, `details`, `lines`, `tools`, `rows`, `payload` and `js` —
# the picker itself, which is what this golden exists for — are byte-identical.
# **Not one of the nine printed documents in this file moved**, because none of
# them renders the shell (commit 1); `test_no_print_route_renders_the_nav`
# below is what holds that.
# was 060391842bc9e4fc / 81370 before the 23 Sep 2026 delete rollout.
#     ⚠ **`head` ALONE moved, and every other block is byte-identical** — the
#     +462 bytes are `cascade.CASCADE_STYLES`, loaded by `/po/delete/<id>`'s
#     confirmation page so it can draw the "this also destroys N records"
#     block. It is loaded in po_draft.py's shared head, which this form
#     shares; the picker itself did not change.
# was ad38de27596e55cc / 81832 before Import from Excel (18 Oct 2026).
#     ⚠ **`head` ALONE moved, +96 characters, and they are exactly one link** —
#     `\n      <a href="/import/dpo?boq=gold-pick" class="btn btn-ghost">&#128229;
#     Import from Excel</a>` in the page-top beside *All Draft POs*, which falls
#     before the `set-intro` marker. MEASURED, not assumed: the page with that
#     one string removed hashes to ad38de27596e55cc / 81832 again, whole and
#     block for block. The picker, its rows and its script did not move.
# was 88b7f41c4c06dce6 / 81928 before 26 Oct 2026 — the draft PO's create
#     form gained the MAKE column (CLIENT_CHANGES.md §0 fifty-third block,
#     change 2: "Make … on the create and edit forms"), declared.
#     ⚠ **`tools`, `rows` and `js` moved, +828 characters, and they are
#     exactly the column**: the `<th class="pk-make">` in the grid's head row
#     (which falls in `tools`), one `<td class="pk-make">` box per line, the
#     `make:` field in `saveJSON()`, and every specification header's colspan
#     one wider. MEASURED: with those removed, the three blocks hash to
#     76ba5972ff18f235 / a57b4602a006fa6f / f1bae1908e487e97 again. `head`
#     did not move — the box is styled on the element, so `PICKER_CSS` (spliced
#     into `PO_STYLES`) is untouched.
# was 4c531e683060cc1f / 82756, head 2fc16fd060a023cf, before 29 Oct 2026 —
#     the SF mark 1.5x ON SCREEN (CLIENT_CHANGES.md §0 fifty-seventh block).
#     ⚠ **`head` ALONE moved, +0 bytes, and it is the app shell, not paper**:
#     this form renders the rail and the top bar, whose marks went 28 -> 42 px
#     and 26 -> 39 px (two `logo_img()` calls and the two CSS rules that size
#     them). MEASURED: the new page with only those four strings put back
#     hashes to 4c531e683060cc1f / 82756 and to every old block digest again.
#     The picker's eight blocks are byte-identical, and **not one printed
#     document in this file moved** (they render no shell).
# ⚠ **RE-BASELINED 29 October 2026 — "Product Inquiry" on the create form**
#   (CLIENT_CHANGES.md §0 **fifty-ninth** block, B1). **+0 BYTES**, which is
#   the tell: `head` carries the page's `<title>` ("Draft PO" -> "Product
#   Inquiry", +7) and `js` carries the submit button ("Raise draft PO" ->
#   "Raise product inquiry", +7) and the footer ("draft purchase order" ->
#   "product inquiry", −14). The picker's own blocks — `intro`, `vendor`,
#   `details`, `lines`, `tools`, `rows`, `payload` — are byte-identical, so
#   the grid this golden exists to pin did not move at all.
# ⚠ **RE-BASELINED 31 October 2026 — Resume after Back** (§0 sixty-fourth
#   block, Part 4): the create form gained `formdraft.script()` after its
#   `</form>`. A diff of the render before and after is 81 ADDED lines — that
#   script — and nothing removed or changed; `head`'s digest moved with the
#   block cut. The picker's own seven blocks are byte-identical.
# ⚠ **AND AGAIN, same pass — the number field** (§0 sixty-fourth block,
#   Part 3): the product inquiry's create form gained its "No." field (the
#   docnum control and its stylesheet) at the top of the form. `intro` ONLY,
#   +1,100 bytes; the picker's own blocks are byte-identical.
# ⚠ **RE-BASELINED 17 November 2026 — EXTRA ITEMS on the create form**
#   (CLIENT_CHANGES.md §0 **seventy-sixth** block). `head` and `js` moved;
#   the picker's own seven blocks — `intro`, `vendor`, `details`, `lines`,
#   `tools`, `rows`, `payload` — are byte-identical. MEASURED before the
#   baseline was touched, in this fixture: with `po_draft._extras_html`
#   stubbed to "" (and the spec library emptied again) the page hashes to the
#   OLD 180ea2bc312f66a8 / 87589 exactly. The two moves are (1) `js`: the
#   extras section, 80 lines inserted after the picker, nothing removed; and
#   (2) `head`: ONE rail line, *Spec Library* 0 -> 56 — this fixture starts
#   with an empty library and the section seeds the GENUINE DEFAULT library
#   (`buypick.ensure_seeded()`), exactly as `/dc/create`'s extras section
#   already does. Old values: whole 180ea2bc312f66a8 / 87589, head
#   7c5d2bf9720e4cd8, js a22d28750cbdb86b.
# ⚠ **RE-BASELINED 1 December 2026 — TYPE-TO-SEARCH and the LINE FILTER**
#   (CLIENT_CHANGES.md §0 **ninety-fourth** block; this FORM only, by the
#   operator's instruction, in a commit of its own). `tools` and `js` moved,
#   +23,016 bytes (147,316 -> 170,332); `head`, `intro`, `vendor`, `details`,
#   `lines`, `rows` and `payload` are byte-identical. **Not one printed
#   document's digest in this file moved.** The moves are exactly:
#     (1) `tools`: the filter box above the table (`<div class="pk-find">`);
#     (2) `js`: `boqpick._JS_TEMPLATE`'s filter additions, `itemfind.assets()`
#         (loaded once, by the grid), and in the extras section the old
#         search input + `buypick.FIND_JS` removed and `data-find="item"` added
#         to each library dropdown (row and template).
#   MEASURED before the baseline was touched, in this fixture: the new page
#   with those strings reverted — assets() removed, the pk-find div removed,
#   the new `boqpick.js()` output swapped for `68fb389`'s, the two extras
#   selects given their old search input back and the attribute off, and the
#   old FIND_JS put back before the extras script — hashes to the OLD
#   78c4ef469b0ad63c / 147316 exactly, and to every old block digest.
#   Old blocks: tools bbf296057d6fb154, js ec9514ca7232aa25.
#   New blocks: tools 9426c4b5bec41ad2, js fce96a149bb09084.
PICK_WHOLE = "55b0f7ba376f390e"   # was 78c4ef469b0ad63c (§0 94th, type-to-search + filter), was 180ea2bc312f66a8 (§0 76th, extras), was 62c80012381412e0 (§0 64th, number field), was 848964109c809bae (§0 64th, Resume), was cc3d3280b73f3e0e (§0 59th B1)
PICK_LEN = 170332                 # was 147316 (§0 94th), was 87589 (§0 76th, extras), was 86489 (§0 64th, number field), was 82756 (§0 64th, Resume)
PICK_BLOCKS = {"head":    "3eb34b3cea2440e0",   # was 7c5d2bf9720e4cd8 (§0 76th, rail Spec Library count), was 68af1da58d9e51a7 (§0 64th), was 2fc16fd060a023cf,
                                                # was b07f3fb758299248,
                                                # was af77ecc07bfca6ff,
                                                # was 8bf28275fa127606,
                                                # was 2bf1b714db890d61,
                                                # was 04f4809335b2c9e8
               "intro":   "5e93d57690baa4ae",   # was 5558f09cc783266e (§0 64th, number field)
               "vendor":  "715e7c6cd4634448",
               "details": "53b096aa21f5264c",
               "lines":   "10ed04f5fad93d1e",
               "tools":   "9426c4b5bec41ad2",   # was bbf296057d6fb154 (§0 94th, filter box), was 76ba5972ff18f235 (Make)
               "rows":    "9987f464a6ef64cd",   # was a57b4602a006fa6f (Make)
               "payload": "0b433e5e3f3e5705",
               "js":      "fce96a149bb09084"}   # was ec9514ca7232aa25 (§0 94th, itemfind + filter + extras), was a22d28750cbdb86b (§0 76th, extras section)   # was f86b9c1063249df0 (§0 64th, Resume), was 8bbde42b5e5f5415 (§0 59th B1)   # was f1bae1908e487e97 (Make)


def test_the_boq_line_picker_is_unchanged(client, golden_picker):
    """
    `/po/create?boq=<id>` — the grid `boqpick.py` was lifted out of.

    The grid is checkbox-per-line with an editable quantity, select-all /
    clear-all, and the family fold that carries a specification clause with its
    sizes. It exists in `po_draft.py`, it is wanted verbatim by the delivery
    challan, and copying it a third time is how four documents stopped looking
    like each other. So it moves into a leaf module — and this pins what
    "unchanged" means while it does.
    """
    r = client.get(f"/po/create?boq={GOLD_PICK_BOQ}")
    assert r.status_code == 200
    _check(r.get_data(as_text=True), PICK_WHOLE, PICK_LEN, PICK_BLOCKS,
           markers=PICKER_BLOCKS, what="BOQ line picker")


def test_the_picker_golden_is_hashing_a_real_form(client, golden_picker):
    """
    The control, for the same reason the four sheets have one.

    A digest assertion passes just as well against a redirect that rendered
    nothing, or against a BOQ whose lines silently failed to reach the grid.
    """
    html = client.get(f"/po/create?boq={GOLD_PICK_BOQ}").get_data(as_text=True)
    assert 'id="c_dddddddddddd"' in html, "the picker rendered no checkbox rows"
    assert 'id="q_eeeeeeeeeeee"' in html, "the quantity boxes are missing"
    assert "150 mm dia" in html, "the line descriptions did not render"
    assert "spec &middot; 2 items" in html, "the family fold did not render"
    assert "SF/DPO/0001" in html, "the series is not the pinned default"
    assert 'value="2026-08-16"' in html, "today's date was not pinned"


# ═══ The delivery challan ══════════════════════════════════════════════════

GOLD_DC = "gold-challan"


@pytest.fixture()
def golden_dc(client, pinned_identity):
    """
    One delivery challan, fixed end to end, built to their DC54.

    Built directly rather than through `/dc/create` for the reason the four
    sheets above are: the route mints a uuid and spends a number from the
    series, and neither is a thing a golden can hold still.
    """
    STORE.setdefault("delivery_challans", {}).clear()
    STORE["delivery_challans"][GOLD_DC] = {
        "id": GOLD_DC, "ref": "54", "date": "2026-07-28",
        "boq_id": "gold-boq", "boq_ref": "SF/BOQ/26-27/0001", "boq_rev_no": 0,
        "project_name": "Sify Bangalore — Fire Protection",
        "site_location": "Whitefield, Bangalore",
        "account_name": "Prudent Teqtis Pvt Ltd",
        "consignee_id": "", "consignee_source": "typed",
        "consignee_name": "Samruddhi Fire",
        "consignee_addr": "Sify Infinit\nBangalore",
        "consignee_phone": "95765 76713",
        "dispatch_mode": "Transport", "dispatch_to": "Bangalore",
        "po_no": "", "po_date": "", "notes": "",
        "items": [
            {"line_id": "aaaaaaaaaaaa", "is_header": False, "item_no": "1",
             "description": "80mm Butterfly valve- SANT", "unit": "Nos",
             "qty": 2.0},
            {"line_id": "bbbbbbbbbbbb", "is_header": False, "item_no": "2",
             "description": "150mm Foot valve- SANT", "unit": "Nos",
             "qty": 1.0},
            {"line_id": "cccccccccccc", "is_header": False, "item_no": "3",
             "description": "32mm Ball valve- SANT", "unit": "Nos",
             "qty": 1.0},
        ],
        "company_branch": "", "auth_signatory": "",
    }

    yield

    STORE["delivery_challans"].clear()


# Captured 16 August 2026, when `/dc/print` was built. There is no earlier
# baseline to compare against and there should not be: this is a new document,
# so the number records what shipped rather than proving nothing moved.
#
# The `letterhead` and `foot-strip` digests are deliberately the tax invoice's
# own — `850cbd…` and `cc51ac…` appear against TI_BLOCKS above. That is the
# point of the sheet, and the assertion below states it directly rather than
# leaving it to two literals happening to match.
# was d22fee5aa301c740 / 83649 before the 27 Aug 2026 escaping pass
# was 9face4745b37d291 / 83657 before the 30 Sep 2026 COPY LABELS pass —
#     Rule 55's three copies (`docsheet.COPIES_DC`), see the note above
#     TI_WHOLE. `doc-box` did NOT move here: the challan's title band is the
#     `<caption>` above the letterhead, so the band and its label are in
#     `head`. The challan had no copy labels before, in any commit.
# was 58555aff975adc5e / 165092 before the 21 Oct 2026 LETTERHEAD BANNER pass —
#     see the note above TI_WHOLE
# was a01edfe5b74a1c94 / 168272 before the 26 Oct 2026 PAGE EDGE — see above GOLD_TI
# ⚠ RE-BASELINED ONCE, 17 Nov 2026 (§0 eighty-second block, DC TWO QTY): the
#   items table is now Sr.No | Description | Qty (Mtr) | Qty (Nos) | Unit,
#   their paper DC 63. Proof, in this file's own `golden_dc` fixture: the old
#   commit renders 224faaf4353a2f58 / 182465, and the new page with its THREE
#   items tables (one per copy) put back to the old bytes is 224faaf4353a2f58
#   exactly. `signature` moved only because it is the last marker and runs to
#   the end of the page, through copies 2 and 3's items tables.
# ⚠ MERGED 21 Nov 2026 (prod hotfixes + origin print fixes): DC two qty (prod,
#   6583ac3) and the title band clear of the banner (origin, 3e88a08) both move
#   this page; the whole-page figure is the merged render, `head` is origin's
#   (DC two qty never touched it). 183100 = 182465 + 453 (prod) + 182 (origin)
#   exactly, and every block hashes as one side or the other recorded.
DC_WHOLE, DC_LEN = "2816b7777d0cae5e", 183100   # was d0b340ad1e018079 (fallback phone 8898606303, 23 Nov 2026), was 24cefc7b6a33e6be / 182918 (DC two qty, prod), was 45a2eb5d13cbf471 / 182647 (title band clear of the banner, origin), was 224faaf4353a2f58 / 182465 (17 Nov 2026), was f8f4c2bf04f2df82 / 181771 (DC title-band hotfix, 16 Nov 2026), was c78d668eba9bd13f / 177721 (logo option A, 14 Nov 2026), was 95b91fa72436dece / 175909 (logo top-aligned, 8 Nov 2026), was 220de3e9f51f5773 / 169225 (SF mark 1.5x, 29 Oct 2026)
DC_BLOCKS = {"head":       "eda568c7ae5a1aba",   # was 30701f66db4e3e82 (title band clear of the banner, 17 Nov 2026), was 094e1c25e5ac35b1 (DC title-band hotfix, 16 Nov 2026), was 70716c3255fe6d74 (page edge),
                                                 # was f3f5e6b5c49c9e9f
             "letterhead": "ae58345488ab25e4",   # was d053b75f9692357e (fallback phone 8898606303, 23 Nov 2026), was 688623f90590b397 (logo option A, 14 Nov 2026), was 04efecf6b5fbb2ff (logo top-aligned, 8 Nov 2026), was 339c37010c483651 (SF mark 1.5x, 29 Oct 2026), was 3c080a57f60c89e9
             "foot-strip": "3e5d06b5f8519396",   # was 1efaaf73d3a0a076
             "doc-box":    "57c1a660915be1d9",
             "party":      "c846fa6cf1bd2326",   # was 429e9f10652d220b (fallback phone 8898606303, 23 Nov 2026)
             "items":      "b04528c0d8455fbb",   # was 6ad4a95ae07c0108 (DC two qty, 17 Nov 2026)
             "signature": "344870980a961ca4"}   # was b54af67ffb0fdd18 (fallback phone 8898606303, 23 Nov 2026), was a492501d72432dbf (DC two qty, 17 Nov 2026 — copies 2 and 3's items tables), was 4cfa9323133f0e98 (logo option A, 14 Nov 2026), was d6d711050f48f1e3 (logo top-aligned, 8 Nov 2026), was 4c67e2914eee5b40 (SF mark 1.5x, 29 Oct 2026), was 1c33e871a464441d,
                                                  # was 53c1b52f4aa0c8ba


def test_the_delivery_challan_document_matches_its_recorded_baseline(
        client, golden_dc):
    """
    `/dc/print/<id>` — the goods-movement note, on the shared A4 sheet.

    Pinned on the same markers as the four documents above, which is itself
    part of the assertion: the challan carries the same `<head>` stylesheet
    stack, the same repeating letterhead, the same foot strip, the same framed
    `.doc-box`, the same `.doc-header` party grid, the same `.items-wrap` table
    shell and the same `.sig-block`. What differs inside those blocks is what
    DC54 differs by, and nothing else.
    """
    r = client.get(f"/dc/print/{GOLD_DC}")
    assert r.status_code == 200
    _check(r.get_data(as_text=True), DC_WHOLE, DC_LEN, DC_BLOCKS,
           what="delivery challan")


def test_the_challan_and_the_tax_invoice_carry_the_SAME_letterhead(
        client, golden, golden_dc):
    """
    The RA bill's assertion, applied to the fifth document that prints.

    A delivery challan is not a tax invoice and shares almost nothing else with
    one — no GST block, no bank block, no totals, a four-column table and a
    title band above the letterhead that no other document has. **The
    letterhead is still the same bytes**, because it is the same office, and
    the client's complaint was never that one document was wrong: it was that
    they did not look like they came from the same place.

    This is also what pins `docsheet.sheet_open(title_band=…)` to the design it
    was given. The band is a `<caption>`, which sits **before** the `<thead>`
    marker this block starts at — so the letterhead is untouched by it. Move
    the band into a second `<thead>` row and this test goes red, which is
    exactly the mistake it exists to catch.
    """
    ti = _blocks(client.get(f"/invoice/view/{GOLD_TI}").get_data(as_text=True),
                 SHEET_BLOCKS)
    dc = _blocks(client.get(f"/dc/print/{GOLD_DC}").get_data(as_text=True),
                 SHEET_BLOCKS)

    assert dc["letterhead"] == ti["letterhead"], (
        "the delivery challan and the tax invoice print different letterheads. "
        "Both render through docsheet.letterhead() precisely so they cannot "
        "diverge — and if the title band is what moved it, it belongs in the "
        "<caption>, not in the <thead>.")
    assert dc["foot-strip"] == ti["foot-strip"], (
        "the challan's foot strip differs from every other document's")


def test_the_challan_golden_is_hashing_a_real_document(client, golden_dc):
    """The control. A digest passes just as well against an error page."""
    html = client.get(f"/dc/print/{GOLD_DC}").get_data(as_text=True)
    assert "DELIVERY CHALLAN" in html and "DESCRIPTION OF GOODS" in html
    assert "150mm Foot valve- SANT" in html, "the goods table rendered nothing"
    assert "Sify Infinit" in html, "the consignee block rendered nothing"
    assert "Name &amp; Signature of Receiver" in html


def test_the_goldens_are_hashing_a_real_document(client, golden, golden_ra):
    """
    The control.

    Three digest assertions pass just as well against three error pages, or
    against a fixture that silently stopped seeding. This proves each page is
    the document it claims to be before any digest is believed.
    """
    ti = client.get(f"/invoice/view/{GOLD_TI}").get_data(as_text=True)
    assert "TAX INVOICE" in ti and "SF/TI/26-27/0001" in ti
    assert "84131990" in ti, "the HSN column rendered nothing"

    po = client.get(f"/purchase/view/{GOLD_PO}").get_data(as_text=True)
    assert "PURCHASE ORDER" in po and "SF/PO/26-27/0001" in po
    assert "Vishwakarma" in po, "the vendor block rendered nothing"

    bill = client.get("/ra/print/gold-ra").get_data(as_text=True)
    assert "TAX INVOICE" in bill and "73063090" in bill
    assert "150 mm dia" in bill, "the claim row rendered nothing"


# ═══════════════════════════════════════════════════════════════════════════
# THE JOINT MEASUREMENT SHEET — NEW COVERAGE, NOT A RE-BASELINE
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠ **NOTHING ABOVE THIS LINE MOVED, AND THAT IS THE POINT.** The measurement
#   sheet has never had a golden — `measurement._legacy_document_html()`'s own
#   docstring records the deliberate decision not to pin one, on the reasoning
#   that CC-2 is silent on whether a measurement prints at all and freezing an
#   unspecified design would make the client's first sight of it a re-baselining
#   exercise.
#
#   That reasoning still holds for the LEGACY sheet, which is why no golden is
#   added for it here. It does not hold for the joint sheet, because the joint
#   sheet is **transcribed from the client's own workbook** — its layout is no
#   longer a design nobody specified, it is a document they already use, and the
#   thing worth pinning is that we go on drawing theirs.
#
#   Authorised by the twenty-third §0 block of CLIENT_CHANGES.md,
#   6 September 2026. Every ruling behind the layout is recorded there as OURS.

GOLD_MS = "gold-joint-ms"


@pytest.fixture()
def golden_ms(client, pinned_identity):
    """
    One joint measurement sheet, fixed end to end.

    Built directly rather than through `/measurement/create` for the reason
    every other golden fixture is: the route mints a uuid and spends a number
    from the FY series, and neither is a thing a golden can hold still.

    ⚠ It carries **both halves** — `items` and the grid. A fixture with only
      the grid would be pinning a sheet the application cannot produce, because
      the `items` rows are what feed the installation ceiling and every real
      sheet has them.
    """
    import measurement as MS
    import settings as ST

    STORE.setdefault("measurements", {}).clear()
    STORE["measurements"][GOLD_MS] = {
        "id": GOLD_MS, "ref": "SF/MS/26-27/0007", "fy": "26-27",
        "date": "2026-09-06",
        "boq_id": "gold-boq", "boq_ref": "SF/BOQ/26-27/0001", "boq_rev_no": 0,
        "project_name": "Sify Bangalore — Fire Protection",
        "site_location": "Whitefield, Bangalore",
        "account_name": "Prudent Teqtis Pvt Ltd",
        "location": "", "measured_by": "R. Kadam",
        "witnessed_by": "Site engineer", "notes": "",
        "company_branch": "", "auth_signatory": "",
        "approval_status": "approved",
        "grid_model": MS.GRID_MODEL_JOINT,
        "grid_columns": [dict(c) for c in ST.DEFAULT_MEASUREMENT_COLUMNS],
        "grid_rows": [
            {"label": "H1", "values": {"d25": 12.5, "d100": 30.0, "msa": 4.0},
             "remarks": "riser at the lift lobby"},
            {"label": "SH 1", "values": {"d32": 8.0, "pendant": 6.0},
             "remarks": ""},
            {"label": "B1", "values": {"d150": 22.0, "upright": 2.0},
             "remarks": "basement main"},
        ],
        "system": "Hydrant & Sprinkler Line", "material": "MS Pipe",
        "dia_meter": "25 mm To 150 mm", "area": "All Area",
        "site_label": "Whitefield, Bangalore", "site_source": "project",
        "items": [
            {"line_id": "aaaaaaaaaaaa", "is_header": False, "item_no": "1",
             "description": "80mm Butterfly valve- SANT", "unit": "Nos",
             "qty": 2.0, "boq_qty": 4.0},
        ],
    }

    yield

    STORE["measurements"].clear()


# The joint sheet carries no `.items-wrap` and no `.sig-block` — its grid head
# is two rows deep with spanning group cells, which `docsheet.items_table()`
# cannot express, and its foot is two parties side by side rather than one
# signatory. So it is pinned on the blocks it DOES share, which is the whole of
# what it can share.
MS_SHEET_BLOCKS = [
    ("head",       "<head>"),
    ("letterhead", "<thead><tr><td>"),
    ("foot-strip", "<tfoot><tr><td>"),
    ("doc-box",    '<div class="doc-box">'),
    ("party",      '<div class="doc-header'),
    # 30 September 2026: the sheet's own two blocks, so a change to the grid or
    # to the sign-off names itself. The first five are unchanged, and the
    # SAME-letterhead assertion below reads only `letterhead` / `foot-strip`.
    ("grid",       '<table class="jm-grid">'),
    ("signoff",    '<div class="jm-sign">'),
]

# ── PINNED 30 September 2026 — after the layout repair, and after the proof ──
#
# CLIENT_CHANGES.md §0, thirty-sixth block, item B. This document had no digest
# pin: the decision recorded above was that pinning an unspecified design would
# make the client's first sight of it a re-baselining exercise. The client has
# now seen it — on production, running off its own page — and a layout nobody
# pinned is how that shipped. So it is pinned now, AFTER the repair was printed
# to PDF in landscape and portrait and measured in a browser (no element past
# the frame at 1400px, 1024px or phone width). ABOUT.md §7 records the proof.
#
# What the repair moved, per block, against the same fixture before it:
#   head      the landscape frame (`docsheet.LANDSCAPE_STYLES` + script,
#             `sheet-landscape` on the outer) and the grid's new rules
#   grid      the `<colgroup>` of percentage widths, the head labels in
#             `.jm-hl`, no per-cell width, cells printed to 10 figures
#   letterhead, foot-strip, doc-box, party, signoff — byte-identical.
# Before the repair: whole d5c6b083b3784353 / 88802, head 66e13ccf7dbdaaa3,
# grid 5c2e52f3cc69a105 (the other five as below).
# was e230983bc8ec05ef / 94995 before the 21 Oct 2026 LETTERHEAD BANNER pass —
#     see the note above TI_WHOLE
# was 5a316b5a51d1a0a1 / 96055 before the 26 Oct 2026 PAGE EDGE — see above
#     GOLD_TI; +1,057 here, the extra 104 being LANDSCAPE_CSS's margin 0
MS_WHOLE, MS_LEN = "1a279d1afcd570d1", 101856   # was fb64b0337c68eb64 (fallback phone 8898606303, 23 Nov 2026), was 85eb11a74dbc185a / 101294 (title band clear of the banner, 17 Nov 2026), was 53999c11347321f7 / 99944 (logo option A, 14 Nov 2026), was dc3d7d73d859ec72 / 99340 (logo top-aligned, 8 Nov 2026), was 2e0d4e5be75d70fe / 97112 (SF mark 1.5x, 29 Oct 2026)
MS_BLOCKS = {"head":       "da5c3d32cf76fd5e",   # was 6eca6ee86d24faf3 (title band clear of the banner, 17 Nov 2026), was db302526da349396 (page edge),
                                                 # was 66e13ccf7dbdaaa3
             "letterhead": "ae58345488ab25e4",   # was d053b75f9692357e (fallback phone 8898606303, 23 Nov 2026), was 688623f90590b397 (logo option A, 14 Nov 2026), was 04efecf6b5fbb2ff (logo top-aligned, 8 Nov 2026), was 339c37010c483651 (SF mark 1.5x, 29 Oct 2026), was 3c080a57f60c89e9
             "foot-strip": "3e5d06b5f8519396",   # was 1efaaf73d3a0a076
             "doc-box":    "57c1a660915be1d9",
             "party":      "1550ac634c9f7ca0",
             "grid":       "3e4e50c608dd40e9",   # was 5c2e52f3cc69a105
             "signoff":    "24d612d898ea2e1f"}


def test_the_joint_measurement_sheet_matches_its_recorded_baseline(
        client, golden_ms):
    """`/measurement/print/<id>` — the joint sheet, pinned after its repair."""
    r = client.get(f"/measurement/print/{GOLD_MS}")
    assert r.status_code == 200
    _check(r.get_data(as_text=True), MS_WHOLE, MS_LEN, MS_BLOCKS,
           markers=MS_SHEET_BLOCKS, what="joint measurement sheet")


def test_the_joint_measurement_sheet_carries_the_SAME_letterhead(
        client, golden, golden_ms):
    """
    ⚠ **THE ASSERTION THIS DOCUMENT WAS ADDED TO THE FILE FOR.**

    The standing architectural rule is that a new document derived from an
    existing chain reuses the printed layout that already exists — separate
    behaviour, shared appearance. The delivery challan's letterhead hashes
    identically to the tax invoice's and the test above is what says so; the
    joint measurement sheet now joins that set.

    A measurement is not a tax invoice and shares almost nothing else with one:
    no GST block, no bank block, no money at all, a thirteen-column grid, a
    landscape page and a two-party countersignature. **The letterhead is still
    the same bytes**, because it is the same office — and the client's
    complaint was never that one document was wrong, it was that they did not
    look like they came from the same place.
    """
    ti = _blocks(client.get(f"/invoice/view/{GOLD_TI}").get_data(as_text=True),
                 SHEET_BLOCKS)
    ms = _blocks(client.get(f"/measurement/print/{GOLD_MS}").get_data(as_text=True),
                 MS_SHEET_BLOCKS)

    assert ms["letterhead"] == ti["letterhead"], (
        "the joint measurement sheet and the tax invoice print different "
        "letterheads. Both render through docsheet.letterhead() precisely so "
        "they cannot diverge — and if the title band is what moved it, it "
        "belongs in the <caption>, not in the <thead>.")
    assert ms["foot-strip"] == ti["foot-strip"], (
        "the measurement sheet's foot strip differs from every other document's")


def test_the_joint_sheet_takes_the_address_from_settings_not_a_constant(
        client, golden_ms, pinned_identity):
    """
    ⚠ **Take the address from `/settings`, never from a constant.** A second
    letterhead drawn inside `measurement.py` is exactly what `docsheet.py` was
    extracted to stop, and it had already found four that had drifted apart.
    """
    import branding as B
    html = client.get(f"/measurement/print/{GOLD_MS}").get_data(as_text=True)
    assert B.COMPANY_ADDR in html
    assert '<div class="lh-addr">' in html


def test_the_joint_sheet_golden_is_hashing_a_real_document(client, golden_ms):
    """
    The control. A digest passes just as well against an error page, and every
    other golden in this file carries one of these for that reason.
    """
    html = client.get(f"/measurement/print/{GOLD_MS}").get_data(as_text=True)

    assert "JOINT MEASUREMENT SHEET" in html
    # The five header rows.
    for label in ("SITE", "SYSTEM", "MATERIAL", "DIA METER", "AREA"):
        assert f">{label}<" in html, f"the header block is missing {label}"
    assert "Hydrant &amp; Sprinkler Line" in html
    # The grid: a spanning group head, a dia column, a unit, and a location.
    assert ">SUPPORTS<" in html and ">SPRINKLER<" in html
    assert ">PENDANT<" in html and ">UPRIGHT<" in html
    assert "200 NB" in html and "(kgs)" in html
    assert "riser at the lift lobby" in html, "the remarks column rendered nothing"
    # The TOTAL row, and figures only a real total can produce.
    assert "TOTAL" in html
    assert "12.5" in html and "22" in html
    # Both parties.
    assert html.count('class="jm-party"') == 2
    assert "Prudent Teqtis Pvt Ltd" in html


def test_the_joint_sheet_is_LANDSCAPE_and_no_other_document_became_one(
        client, golden, golden_ms):
    """
    The `@page` override is layered after the shared sheet and must reach this
    document and no other — `boq.BOQ_STYLES`'s rule, and the reason it is an
    override rather than an edit to `VIEW_DOC_STYLES`.
    """
    ms = client.get(f"/measurement/print/{GOLD_MS}").get_data(as_text=True)
    assert "A4 landscape" in ms

    for url in (f"/invoice/view/{GOLD_TI}", f"/proforma/view/{GOLD_PI}",
                f"/purchase/view/{GOLD_PO}"):
        assert "A4 landscape" not in client.get(url).get_data(as_text=True), (
            f"{url} became landscape — the measurement sheet's @page override "
            f"has leaked into the shared stylesheet")


def test_no_blank_filler_row_reaches_the_printed_sheet(client, golden_ms):
    """
    ⚠ The client's paper carries about ten ruled blanks before the TOTAL row.
    We print none. A blank ruled row underneath a countersignature is an
    invitation to write on the document after both parties have signed it — the
    delivery challan pass's argument, and stronger here because this document
    is signed by the customer too.

    ⚠ **Still needs Yogesh's confirmation**, exactly as the DC one does.
    """
    html = client.get(f"/measurement/print/{GOLD_MS}").get_data(as_text=True)
    # ⚠ Split on the GRID's own table, not on the first `<tbody>` on the page —
    #   that one belongs to `.page-frame`, the outer table the letterhead
    #   repeats through, and counting its rows measures the page furniture
    #   instead of the measurement. The first draft of this test did exactly
    #   that and reported 3 rows for a 4-row grid.
    grid = html.split('<table class="jm-grid">')[1].split("</table>")[0]
    body = grid.split("<tbody>")[1].split("</tbody>")[0]
    # Three seeded locations plus the TOTAL row, and nothing else.
    assert body.count("<tr") == 4, (
        f"the grid printed {body.count('<tr')} rows against 3 locations "
        f"plus TOTAL — a filler row has appeared")
    for label in ("H1", "SH 1", "B1", "TOTAL"):
        assert f">{label}<" in body


# ═══════════════════════════════════════════════════════════════════════════
# THE THREE PRINT ROUTES THAT HAD NO GOLDEN — pinned BEFORE the nav is stripped
# ═══════════════════════════════════════════════════════════════════════════
#
# 14 September 2026. The sidebar pass strips `_nav()` out of every print route
# so that a navigation change can never again re-baseline a printed document
# (ABOUT.md §7, "Global Nav vs Print Goldens"). That change is measured by
# this file — and three print routes were not in it:
#
#   * `/boq/print/<id>`     — the issued BOQ. Renders no nav today.
#   * `/po/print/<id>`      — the draft purchase order. Renders no nav today.
#   * `/merged/print/<id>`  — the merged tax invoice. **Renders a nav today**,
#                             and is the one of the three the strip will move.
#
# Each is pinned here, on the same markers as the documents above, in a commit
# that touches no source file beyond `dashboard.PINNED_PAGES` — the order
# `docsheet.py` and `boqpick.py` set: the baseline goes in before the change it
# measures, so the digest is an observation and not a description of the
# result.
#
# Two print routes are deliberately still NOT pinned, each with its reason:
#
#   * `/measurement/print/<id>` on a LEGACY sheet — `measurement.py`'s own
#     decision, recorded in ABOUT.md §5: CC-2 is silent on whether a
#     measurement prints, and pinning a design nobody specified would make the
#     client's first sight of it a re-baselining exercise. The JOINT sheet is
#     pinned above on the blocks it shares.
#   * `/quotation/view/<id>` — `quotation.py` is frozen (INTRODUCTION.md §7),
#     so its `_nav()` call cannot be removed and its page will follow every
#     nav change. Pinning it here would make a print golden move on every
#     chrome change by construction, which is the opposite of what a golden in
#     this file is for.

GOLD_DPO = "gold-draft-po"
GOLD_MERGED = "gold-merged"
GOLD_RA_INSTALL = "gold-ra-install"


@pytest.fixture()
def golden_dpo(client, pinned_identity):
    """
    One draft purchase order, fixed end to end — built directly, for the
    reason every other fixture here is: `/po/create` mints a uuid and spends a
    number from the `/settings` series, and neither is a thing a golden can
    hold still.
    """
    STORE.setdefault("purchase_orders", {}).clear()
    STORE["purchase_orders"][GOLD_DPO] = {
        "id": GOLD_DPO, "ref": "SF/DPO/0007", "date": "2026-07-14",
        "boq_id": "gold-boq", "boq_ref": "SF/BOQ/26-27/0001", "boq_rev_no": 0,
        "project_name": "Sify Bangalore — Fire Protection",
        "site_location": "Whitefield, Bangalore",
        "account_name": "Prudent Teqtis Pvt Ltd",
        "vendor_id": "", "vendor_source": "typed",
        "vendor_name": "Vishwakarma Pumps & Motors Pvt. Ltd.",
        "vendor_gstin": "33AACCV5678D1Z2",
        "to": ("Vishwakarma Pumps & Motors Pvt. Ltd.\nKind Attn: Mr S Ramanathan\n"
               "Plot 44, SIDCO Industrial Estate\nCoimbatore, Tamil Nadu - 641021"),
        "delivery_to": "Samruddhi Fire Services — Whitefield site store",
        "notes": "Please quote delivered rates.",
        "items": [
            {"line_id": "cccccccccccc", "is_header": True, "item_no": "24",
             "description": ("Providing and fixing MS heavy duty 'C' class pipe "
                             "conforming to IS 1239 / IS 3589, including all "
                             "fittings, supports and testing."),
             "unit": "", "qty": 0.0, "pcs": ""},
            {"line_id": "dddddddddddd", "is_header": False, "item_no": "24.a",
             "description": "80 mm dia", "unit": "Mtrs", "qty": 120.0, "pcs": "20"},
            {"line_id": "eeeeeeeeeeee", "is_header": False, "item_no": "24.b",
             "description": "150 mm dia", "unit": "Mtrs", "qty": 700.0, "pcs": ""},
        ],
        "converted_po_ids": [],
        "company_branch": "", "auth_signatory": "",
    }

    yield

    STORE["purchase_orders"].clear()


@pytest.fixture()
def golden_merged(client, golden_ra):
    """
    One merged tax invoice over the golden supply bill and a second,
    installation-leg bill on the same schedule.

    Built directly rather than through `/merged/create` because the route
    mints the `MI` serial and the record id, and `merged_ra.create()` reads
    today's date. The record shape is ABOUT.md §3's, field for field; the
    totals are the two bills' stored totals added, which is what
    `merged_ra._sum_totals()` does and what the document prints.
    """
    import ra

    child = STORE["boqs"]["gold-boq"]["line_items"][1]
    c = ra.build_claim(child, 50.0, 1200.0, 0.0, 1200.0, leg="installation",
                       hsn_sac="995462", gst_rate=18.0)
    subtotal, drows, dtotal, net = ra.bill_totals([c], [])
    tax = ra.compute_tax_totals([c], [], "cgst_sgst", 9.0, 9.0, 18.0)
    inst = {
        "id": GOLD_RA_INSTALL, "ref": "SF/RA/26-27/0003", "fy": "26-27",
        "date": "2026-06-12",
        "tax_invoice_ref": "SF/RI/26-27/0002", "tax_invoice_date": "2026-06-12",
        "po_ref": "PT/WO/2026/44", "po_date": "2026-03-28",
        "boq_id": "gold-boq", "boq_ref": "SF/BOQ/26-27/0001", "boq_rev_no": 0,
        "ra_no": 3, "leg": "installation",
        "project_name": "Sify Bangalore — Fire Protection",
        "site_location": "Whitefield, Bangalore",
        "account_name": "Prudent Teqtis Pvt Ltd", "contact_person": "Mr R Nair",
        "to": STORE["boqs"]["gold-boq"]["to"],
        "bill_gstin": "29AABCP1234C1ZX",
        "claims": [c], "claim_subtotal": subtotal,
        "deductions": drows, "deduction_total": dtotal, "net_payable": net,
        "prev_balance": 0.0, "prev_balance_refs": [],
        "status": "issued", "issued_on": "2026-06-12",
        "cancelled_on": "", "cancel_reason": "",
        "notes": "", "company_branch": "", "auth_signatory": "",
        "approval_status": "approved",
    }
    inst.update(tax)
    STORE["ra_bills"][GOLD_RA_INSTALL] = inst

    sup = STORE["ra_bills"]["gold-ra"]
    summed = {k: round(float(sup.get(k) or 0.0) + float(inst.get(k) or 0.0), 2)
              for k in ("claim_subtotal", "deduction_total", "net_payable",
                        "tax_amount", "rounding_off", "grand_total")}
    STORE.setdefault("merged_ras", {}).clear()
    STORE["merged_ras"][GOLD_MERGED] = {
        "id": GOLD_MERGED,
        "tax_invoice_ref": "SF/MI/26-27/0001", "fy": "26-27", "date": "2026-06-20",
        "supply_ra_id": "gold-ra", "installation_ra_id": GOLD_RA_INSTALL,
        "supply_ref": sup["ref"], "installation_ref": inst["ref"],
        "supply_ra_no": 2, "installation_ra_no": 3,
        "boq_id": "gold-boq", "boq_ref": "SF/BOQ/26-27/0001",
        "project_name": "Sify Bangalore — Fire Protection",
        "site_location": "Whitefield, Bangalore",
        "account_name": "Prudent Teqtis Pvt Ltd", "contact_person": "Mr R Nair",
        "to": STORE["boqs"]["gold-boq"]["to"], "bill_gstin": "29AABCP1234C1ZX",
        **summed,
        "status": "live", "cancelled_on": "", "cancel_reason": "", "notes": "",
        # APPROVED — B7. An approved document emits no print-blanking block,
        # exactly as the RA golden above records.
        "approval_status": "approved",
    }

    yield

    STORE["merged_ras"].clear()


# The BOQ writes its own letterhead inside `boq._document_html()` and carries
# no `.items-wrap` — its body is one `.boq-table` per section and a separate
# `.boq-grand` for the totals — so it is split on the blocks it does carry.
BOQ_SHEET_BLOCKS = [
    ("head",       "<head>"),
    ("letterhead", "<thead><tr><td>"),
    ("foot-strip", "<tfoot><tr><td>"),
    ("doc-box",    '<div class="doc-box">'),
    ("party",      '<div class="doc-header'),
    ("sections",   '<table class="boq-table">'),
    ("grand",      '<div class="boq-grand">'),
    ("signature",  '<div class="sig-block">'),
]

# Captured 14 September 2026, against the code as it stood BEFORE the nav was
# stripped out of the print routes. The BOQ and the draft PO render no nav, so
# neither is expected to move; the merged tax invoice renders one and is
# expected to move in the `head` block ALONE.
#
# Re-baselined 20 September 2026 — the sheet learns to fit a portrait page
# (`boq.BOQ_DOC_STYLES` / `BOQ_DOC_SCRIPT`, ABOUT.md §5 `/boq`). The owner's
# phone printed the landscape page box scaled onto portrait paper: every page
# 55% full, everything at 73%. Two blocks moved, +3,006 bytes in all:
#   * `head` — `BOQ_DOC_STYLES` and `BOQ_DOC_SCRIPT` are loaded after
#     `BOQ_STYLES`, and the action bar's button reads `Print` rather than
#     `Print (landscape)` — the paper is no longer always landscape.
#   * `sections` — every `<col style="width:12mm"/>` became
#     `<col class="cw-sno"/>`: the same widths, restated as classes so a
#     media query can reach them. On a desktop browser the landscape sheet is
#     drawn at exactly the widths it always was.
# `letterhead`, `foot-strip`, `doc-box`, `party`, `grand` and `signature` are
# untouched, and so is every other document in this file — `BOQ_STYLES`
# itself is byte-identical, which is why the four register pages that load
# it (`tests/test_page_golden.py`) did not move either.
# Was 6083201b22f6d952 / 100879 with head 738417a9ea306621 and sections
# 1d50afce5c49c30c.
# was 8c59fc3c47f82c7d / 103885 before the 21 Oct 2026 LETTERHEAD BANNER pass —
#     `letterhead` alone; the strip prints the BOQ's reference, not the
#     tagline. See the note above TI_WHOLE.
# was 50e84de64a63594e / 104933 before 22 Oct 2026 — "For SAMRUDDHI FIRE"
#     printed TWICE at the foot of the BOQ, once in the left cell and once
#     over the signatory; the client asked for the left one to go (CLIENT_
#     CHANGES.md §0 fifty-first block). `signature` alone, −83 bytes: the left
#     cell is now an empty `<div></div>`, kept so the signature stays right.
#     No other block and no other document moved.
# was c6c0a018c2549970 / 104850 before the 26 Oct 2026 PAGE EDGE — see above GOLD_TI
# ⚠ RE-BASELINED 25 November 2026 (CLIENT_CHANGES.md §0 ninetieth block): the
#   PRICE SUMMARY cover, an intended print change and declared. `head` (the
#   Make / portrait / cover stylesheets and the Portrait / Landscape switch in
#   the action bar) and `foot-strip` (the cover itself, first in the frame's
#   body) moved; MEASURED: with `pricesummary.is_on` forced False only `head`
#   differs, and `letterhead`, `doc-box`, `party`, `sections`, `grand` and
#   `signature` are byte-identical on all three BOQ goldens. +3,795 bytes here.
BOQ_WHOLE, BOQ_LEN = "d8e5e75a303d54d2", 113780   # was 75d43fdb776f21ee / 109985 (price summary cover, 25 Nov 2026, §0 90th block), was 5dae9565d6dc4b1a (fallback phone 8898606303, 23 Nov 2026), was 8f70178284b11c9f / 108635 (logo option A, 14 Nov 2026), was 3e0a982a430c5f42 / 108031 (logo top-aligned, 8 Nov 2026), was a90eaad2a053214d / 105803 (SF mark 1.5x, 29 Oct 2026)
BOQ_BLOCKS = {"head":       "c3c145dda61967f8",   # was 9769db14ee792650 (price summary cover, 25 Nov 2026, §0 90th block), was c945d7ee01ba87eb (page edge)
              "letterhead": "cbc725305de55baf",   # was f25310b3030e63a4 (fallback phone 8898606303, 23 Nov 2026), was 26c0a97c6cee7e1b (logo option A, 14 Nov 2026), was 083715b1a45ee586 (logo top-aligned, 8 Nov 2026), was 4fcc7501ec466c23 (SF mark 1.5x, 29 Oct 2026), was 1c197f96af8ad872
              "foot-strip": "74e16c3331d89caa",   # was 0f66996df1483847 (price summary cover, 25 Nov 2026, §0 90th block)
              "doc-box":    "64fcaef781b20ed2",
              "party":      "9b34f96c4ac7cd01",
              "sections":   "2e4d91620fb69579",
              "grand":      "2599e3fd773e385a",
              "signature":  "59983b7201b3d042"}   # was 7812a7b5e2ddb967

# was 05e26ae227bb678e / 83807 before the 21 Oct 2026 LETTERHEAD BANNER pass —
#     see the note above TI_WHOLE
# was 6d1c275ab3b648fd / 84867 before 26 Oct 2026 — the MAKE COLUMN
#     (CLIENT_CHANGES.md §0 fifty-third block, change 2), declared.
#     ⚠ **`items` ALONE moved, +262 bytes.** MEASURED: remove the one `<style>`
#     carrying `docsheet.MAKE_CSS`, the `<th class="c-make">`, the two
#     `<td class="c-make"></td>` cells, and put the specification header's
#     colspan back from 7 to 6, and the page hashes to 6d1c275ab3b648fd / 84867
#     again, whole.
# was 2e548fe24d08ee18 / 85129 before the 26 Oct 2026 PAGE EDGE — see above GOLD_TI
# ⚠ **RE-BASELINED 29 October 2026 — the document is titled PRODUCT INQUIRY**
#   (CLIENT_CHANGES.md §0 **fifty-ninth** block, B1). An INTENDED print change
#   and the only printed document this block moves. Three blocks, and each one
#   is a word:
#     `doc-box`  "DRAFT PURCHASE ORDER"  ->  "PRODUCT INQUIRY"
#     `party`    the meta label "Draft PO No."  ->  "Inquiry No."
#                ⚠ the VALUE is untouched — still `SF/DPO/0007`
#     `items`    the request band's "quote our draft PO number on your
#                quotation"  ->  "quote our inquiry number"
#   −7 bytes in total. `head`, `letterhead`, `foot-strip` and `signature` are
#   byte-identical, so the sheet's layout did not move at all.
#   **Proved by rendering this document at the commit before this one and
#   diffing it line by line: all three differing lines are the renamed words.**
DPO_WHOLE, DPO_LEN = "0d23456dd8d7936a", 90257   # was 8729e4a19b5d442b (fallback phone 8898606303, 23 Nov 2026), was d752e806dee00f6c / 88907 (logo option A, 14 Nov 2026), was 7db94ce29815380c / 88303 (logo top-aligned, 8 Nov 2026), was 53356b3b9344c477 / 88310
                                 #   (§0 59th B1), was 2de6d544c3fa7fa1 /
                                 #   86082 (SF mark 1.5x, 29 Oct 2026)
DPO_BLOCKS = {"head":       "551ebbc23caf028e",   # was 9c5d3f7bb956b98a (page edge)
              "letterhead": "fc80725bcba97686",   # was 778efd663d37a234 (fallback phone 8898606303, 23 Nov 2026), was f61c8a23ec9126f2 (logo option A, 14 Nov 2026), was c4a45f66ecc72034 (logo top-aligned, 8 Nov 2026), was cb317962a23773f0 (SF mark 1.5x, 29 Oct 2026), was 2800166c693cc2f1
              "foot-strip": "3e5d06b5f8519396",   # was 1efaaf73d3a0a076
              # ⚠ The three blocks §0 59th B1 moved, each one a word:
              "doc-box":    "eeefd89c87b05cda",   # was 9370df26fb1e5084
                                                  #   (§0 59th B1: the title)
              "party":      "2c37eaefbddf2766",   # was 9d89e73813bb61f7
                                                  #   (§0 59th B1: "Inquiry No.")
              "items":      "d2ae25878ccfea78",   # was c4bb425068b2815e
                                                  #   (§0 59th B1: "our inquiry
                                                  #   number"), was
                                                  #   bb3a316d1cd1b2cc (Make)
              "signature":  "66c13b84cc80040d"}

# The merged sheet writes its party block straight into the page frame with no
# `.doc-box` around it — `merged_ra.print_merged()` opens the sheet and goes
# directly to `DS.party_block()` — so it is split on the six markers it does
# carry. Its letterhead and foot strip are the tax invoice's own bytes, which
# the SAME-letterhead assertion below states directly.
MERGED_SHEET_BLOCKS = [m for m in SHEET_BLOCKS if m[0] != "doc-box"]

# ⚠ Captured with the page's endpoint already in `dashboard.PINNED_PAGES`, so
#   the user chip is suppressed on it as on every other pinned page. Rendered
#   with the chip drawn it measured 952ab4f8fdd3952f / 97,994 bytes — the
#   1,370-byte difference is `USER_CHIP_STYLES` plus the chip's markup, and it
#   sat inside `<nav>…</nav>`; every other block was identical either way.
# was 97a995ac5d639c13 / 96624 before the 14 Sep 2026 nav removal — the one of
# the three newly pinned documents that rendered a nav, and it moved by the
# same −9,297 bytes in the `head` block alone as the four above.
#
# Re-baselined 15 September 2026 — `merged_ra.print_merged()` was appending
# `sum_row()`/`total_row()` (bare `<tr>` fragments) to `sheet` AFTER
# `DS.items_table()` had already closed its `<table>`, instead of folding them
# into the `rows_html` `items_table()` is built from, as `invoice.py` and
# `ra.py` both do. A `<tr>` outside any `<table>` is invalid HTML, and the
# browser's foster-parenting recovery hoisted `amount_words`/`bank_block`/
# `sig_block` — the content that followed the stray `<tr>`s — to BEFORE the
# whole `<table class="page-frame">`, which is what a user saw as the bank and
# signature panel printing above the letterhead. Fixed by moving the totals
# rows into `items_table()`'s argument; the missing `DS.BAND_CSS` (for the
# title band's caption styling) and the missing `.quotation-doc` wrapper (for
# every `.quotation-doc`-scoped rule, `.bank-box` included) were fixed
# alongside it since they were dead for the same reason no other document hits
# — this was the only print route where the totals rows left the table. Was
# 2f7780400388d366 / 87327 before the fix; `letterhead`, `foot-strip` and
# `party` are untouched by it.
#
# Re-baselined 30 September 2026 — COPY LABELS (§0 thirty-sixth block). Headed
# MERGED TAX INVOICE, so Rule 48's set; the label sits in the `<caption>` band,
# which is in `head`. See the note above TI_WHOLE. Was 50e27290a88a97ef /
# 87957; `letterhead`, `foot-strip`, `party` and `items` untouched.
# was a84dce3a8c55d8c2 / 173631 before the 21 Oct 2026 LETTERHEAD BANNER pass —
#     see the note above TI_WHOLE
# was 1646b229cb85a727 / 176811 before the 26 Oct 2026 PAGE EDGE — see above GOLD_TI
MERGED_WHOLE, MERGED_LEN = "71285aba7b7152a8", 191173   # was e843e4ec05ed7e21 (fallback phone 8898606303, 23 Nov 2026), was 9514463b564545f8 / 190857 (leg heading kept with its first line, 17 Nov 2026), was 0abcabb67b666b39 / 190872 (seven-cell summary rows, 17 Nov 2026), was a7e08fa2196f6872 / 190310 (title band clear of the banner, 17 Nov 2026), was c6f7d82f29d09a18 / 186260 (logo option A, 14 Nov 2026), was ad08a1f9d8af016d / 184448 (logo top-aligned, 8 Nov 2026), was 5b06ac443cb31921 / 177764 (SF mark 1.5x, 29 Oct 2026)
MERGED_BLOCKS = {"head":       "659a765961fea913",   # was ead2def0bea230f4 (leg heading kept with its first line, 17 Nov 2026), was ba3818da0d5fffd1 (title band clear of the banner, 17 Nov 2026), was 482cb74cab6f5f0e (page edge),
                                                     # was 1e9bbe98af7f4e8d,
                                                     # was e38255e4e2ed0d90
                 "letterhead": "ae58345488ab25e4",   # was d053b75f9692357e (fallback phone 8898606303, 23 Nov 2026), was 688623f90590b397 (logo option A, 14 Nov 2026), was 04efecf6b5fbb2ff (logo top-aligned, 8 Nov 2026), was 339c37010c483651 (SF mark 1.5x, 29 Oct 2026), was 3c080a57f60c89e9
                 "foot-strip": "a3f2d37e04a583e1",   # was 11c5bd67c2fabaa9
                 "party":      "aa58dd01cfddecc3",
                 "items":      "117110748ece40eb",   # was e0f2b72ef4632192 (seven-cell summary rows, 17 Nov 2026), was 30ecad09926182e7
                 "signature": "ec239ce1b119fd35"}   # was 50bfd525eae58d1b (fallback phone 8898606303, 23 Nov 2026), was 930dd5dfc837f66a (seven-cell summary rows, 17 Nov 2026), was 459206ffec7ac130 (logo option A, 14 Nov 2026), was 18f50170a6673407 (logo top-aligned, 8 Nov 2026), was 90a0f2169769a8aa (SF mark 1.5x, 29 Oct 2026), was a6452d6103bae384,
                                                     # was 0598f5bb4f174a53,
                                                     # was d5b89b346e0b46ff


def test_the_boq_document_matches_its_recorded_baseline(client, golden_ra):
    """`/boq/print/<id>` — the issued schedule, no rate breakup. Must not move."""
    r = client.get("/boq/print/gold-boq")
    assert r.status_code == 200
    _check(r.get_data(as_text=True), BOQ_WHOLE, BOQ_LEN, BOQ_BLOCKS,
           markers=BOQ_SHEET_BLOCKS, what="BOQ")


def test_the_draft_po_document_matches_its_recorded_baseline(client, golden_dpo):
    """`/po/print/<id>` — the rate-less draft order, on the shared sheet."""
    r = client.get(f"/po/print/{GOLD_DPO}")
    assert r.status_code == 200
    _check(r.get_data(as_text=True), DPO_WHOLE, DPO_LEN, DPO_BLOCKS,
           what="draft purchase order")


def test_the_merged_tax_invoice_matches_its_recorded_baseline(client, golden_merged):
    """`/merged/print/<id>` — both legs stacked under one `MI` serial."""
    r = client.get(f"/merged/print/{GOLD_MERGED}")
    assert r.status_code == 200
    _check(r.get_data(as_text=True), MERGED_WHOLE, MERGED_LEN, MERGED_BLOCKS,
           markers=MERGED_SHEET_BLOCKS, what="merged tax invoice")


def test_the_three_newly_pinned_goldens_are_hashing_real_documents(
        client, golden_ra, golden_dpo, golden_merged):
    """The control, as every golden here carries one."""
    boq = client.get("/boq/print/gold-boq").get_data(as_text=True)
    assert "BILL OF QUANTITIES" in boq and "SF/BOQ/26-27/0001" in boq
    assert "150 mm dia" in boq, "the BOQ section table rendered nothing"
    assert "Mohali Rates" not in boq, "the print must not carry the rate basis"

    dpo = client.get(f"/po/print/{GOLD_DPO}").get_data(as_text=True)
    # ⚠ The title is the client's word from 29 October 2026 (§0 fifty-ninth
    #   block, B1). The NUMBER is deliberately still `SF/DPO/0007`: the
    #   rename is DISPLAY ONLY and the series did not move.
    assert "PRODUCT INQUIRY" in dpo and "SF/DPO/0007" in dpo
    assert "Vishwakarma" in dpo, "the supplier block rendered nothing"
    assert "80 mm dia" in dpo, "the picked lines rendered nothing"

    merged = client.get(f"/merged/print/{GOLD_MERGED}").get_data(as_text=True)
    assert "MERGED TAX INVOICE" in merged and "SF/MI/26-27/0001" in merged
    assert "SUPPLY" in merged and "INSTALLATION" in merged, "a leg is missing"
    assert "995462" in merged, "the installation SAC rendered nothing"


def test_the_merged_tax_invoice_and_the_tax_invoice_carry_the_SAME_letterhead(
        client, golden, golden_merged):
    """
    The assertion every document that prints through `docsheet.py` carries. A
    merged tax invoice IS a tax invoice — Rule 46 wants the same GSTIN on its
    face — so its letterhead must hash to the tax invoice's own bytes.
    """
    ti = _blocks(client.get(f"/invoice/view/{GOLD_TI}").get_data(as_text=True),
                 SHEET_BLOCKS)
    mi = _blocks(client.get(f"/merged/print/{GOLD_MERGED}").get_data(as_text=True),
                 MERGED_SHEET_BLOCKS)
    assert mi["letterhead"] == ti["letterhead"], (
        "the merged tax invoice and the tax invoice print different letterheads")
    # The foot strip is NOT compared: on this sheet the block after
    # `<tfoot><tr><td>` runs to the party block rather than to a `.doc-box`,
    # so the two spans are not the same bytes even when the strip itself is.


# ═══════════════════════════════════════════════════════════════════════════
# NO PRINT ROUTE RENDERS THE NAV — 14 September 2026
# ═══════════════════════════════════════════════════════════════════════════
#
# The pieces of app chrome that `_nav()` emits. Asserted on the MARKUP and not
# on the CSS: `DS.SHEET_STYLES` still opens with `BASE_STYLES`, which carries
# the `.nav-brand` rule, so a stylesheet match would fail every sheet for a
# rule that draws nothing. What must be absent is the element.
NAV_MARKUP = ("<nav>", "<nav ", 'class="nav-brand"', 'class="nav-link"',
              'class="nav-user"', 'class="db-down"')


@pytest.mark.parametrize("name,url", [
    ("tax invoice",        f"/invoice/view/{GOLD_TI}"),
    ("proforma",           f"/proforma/view/{GOLD_PI}"),
    ("purchase order",     f"/purchase/view/{GOLD_PO}"),
    ("RA bill",            "/ra/print/gold-ra"),
    ("merged tax invoice", f"/merged/print/{GOLD_MERGED}"),
    ("delivery challan",   f"/dc/print/{GOLD_DC}"),
    ("BOQ",                "/boq/print/gold-boq"),
    ("draft PO",           f"/po/print/{GOLD_DPO}"),
    ("measurement sheet",  f"/measurement/print/{GOLD_MS}"),
])
def test_no_print_route_renders_the_nav(
        name, url, client, golden, golden_ra, golden_dc, golden_dpo,
        golden_merged, golden_ms):
    """
    ⚠ **The assertion that ends the nav/golden coupling, stated directly.**

    Until 14 September 2026 five of these documents embedded `_nav()` and hid
    it with CSS at print, so **every** navigation change moved their recorded
    digests — for a cosmetic reason, on documents that go to a client. Two
    re-baselines in one week (`Employees`, then `Measurements`) cost ten digest
    updates between them. The fix ABOUT.md §7 prescribed all along was the
    challan's shape: the document alone behind a `.no-print` action bar, with
    no nav at all. Every print route has that shape now, and this is what
    stops the nav coming back — a `{_nav()}` re-added to any of these pages
    fails here by name rather than by a golden moving for no visible reason.

    ⚠ `/quotation/view/<id>` is NOT in the list, and that is a known gap
    rather than an oversight: `quotation.py` is frozen (INTRODUCTION.md §7),
    so its `_nav()` call stays until that file is next unfrozen. It is not
    pinned by a golden either, so no printed document's digest is coupled to
    the nav through it.
    """
    html = client.get(url).get_data(as_text=True)
    assert "<html" in html, f"{name}: {url} did not render a page"
    for token in NAV_MARKUP:
        assert token not in html, (
            f"{name}: {url} renders app chrome ({token!r}). A print route is the "
            f"document alone behind a `.no-print` action bar — /dc/print's shape "
            f"— and never calls _nav(). Re-adding it re-couples every printed "
            f"document's golden to the navigation, which is the gap this closed.")


# ═══════════════════════════════════════════════════════════════════════════
# A BLANK COMPANY IDENTITY — every print route, 25 September 2026
# ═══════════════════════════════════════════════════════════════════════════
#
# ABOUT.md §7 gap 35 / CLIENT_CHANGES.md §0, the thirty-first block. With
# `SAMRUDDHI_DEMO_DATA` off, `settings.ensure_demo_settings()` seeds no
# specimen identity — so on a client's first boot every statutory field is
# genuinely empty, which had never been rendered before this pass.
#
# ⚠ **This is the exact inverse of `pinned_identity` above**, and it belongs in
#   this file for that reason: the nine documents, the fixtures and the route
#   table are already here, and a second copy of them somewhere else would be a
#   second thing to keep in step.
#
# ⚠ **DEPLOY.md §6.3 asserted the opposite of what this measures**, and said so
#   in terms: *"Do not leave a field blank hoping it disappears. A blank field
#   falls back to the DEFAULTS snapshot (branding.py:104-111) — which is the
#   specimen value, not nothing."* It is not. `branding.DEFAULTS` is
#   snapshotted from that module's own import-time values and those are `""`
#   for every statutory field; the specimen values only ever lived in
#   `settings.DEMO_COMPANY` and in the stored record. The correction is in
#   DEPLOY.md; this is the measurement behind it.

# Every string that exists only in `settings.DEMO_COMPANY`. If one of these
# reaches a rendered document while nothing is seeded, something is falling
# back to specimen data — which on a client's server means a customer paying
# into an account that does not exist.
SPECIMEN_STRINGS = (
    "27AAAAA0000A1Z5",          # the all-A/all-zero template GSTIN
    "AAAAA0000A",               # the template PAN
    "SPECIMEN BANK LTD",
    "50200000000000",           # the trailing-zeros account number
    "SPEC0000000",              # the template IFSC
    "Ganesh Industrial Estate",  # the invented address
    "Koparkhairne",             # the invented bank branch
)


@pytest.fixture()
def blank_identity():
    """
    NO company identity at all, and put back afterwards.

    `pinned_identity`'s inverse, built the same way: the record is removed and
    `branding` is re-applied from the empty result, because every one of these
    fields is read off the module at render time.

    ⚠ **It must be the LAST fixture in a test's signature.** Every `golden*`
      fixture depends on `pinned_identity`, which writes the specimen row — so
      a test listing this one first has it undone before the request is ever
      made, and passes for exactly the wrong reason. That is not hypothetical:
      it is what all nine of these did on their first run.
    """
    saved = STORE["settings"].get(settings_mod.RECORD_ID)
    STORE["settings"].pop(settings_mod.RECORD_ID, None)
    B.apply_settings(settings_mod.load_saved())
    yield
    if saved is None:
        STORE["settings"].pop(settings_mod.RECORD_ID, None)
    else:
        STORE["settings"][settings_mod.RECORD_ID] = saved
    B.apply_settings(settings_mod.load_saved())


PRINT_ROUTES = [
    ("tax invoice",        f"/invoice/view/{GOLD_TI}"),
    ("proforma",           f"/proforma/view/{GOLD_PI}"),
    ("purchase order",     f"/purchase/view/{GOLD_PO}"),
    ("RA bill",            "/ra/print/gold-ra"),
    ("merged tax invoice", f"/merged/print/{GOLD_MERGED}"),
    ("delivery challan",   f"/dc/print/{GOLD_DC}"),
    ("BOQ",                "/boq/print/gold-boq"),
    ("draft PO",           f"/po/print/{GOLD_DPO}"),
    ("measurement sheet",  f"/measurement/print/{GOLD_MS}"),
]


@pytest.mark.parametrize("name,url", PRINT_ROUTES)
def test_every_print_route_renders_with_a_blank_company_identity(
        name, url, client, golden, golden_ra, golden_dc, golden_dpo,
        golden_merged, golden_ms, blank_identity):
    """
    ⚠ **The headline of gap 35's second half.** A client's first boot has no
    identity at all now, and a print route that 500s on that is a system the
    operator cannot use before they have finished configuring it — which is
    precisely when they will try to print one to check.

    Three things, and the third is the one that matters commercially:
    the page renders at all, it renders as a page, and **no specimen string
    survives anywhere on it**.
    """
    r = client.get(url)
    assert r.status_code == 200, (
        f"{name}: {url} returned {r.status_code} with a blank company "
        f"identity. A fresh client install has exactly this configuration.")
    html = r.get_data(as_text=True)
    assert "<html" in html, f"{name}: {url} did not render a page"

    leaked = [s for s in SPECIMEN_STRINGS if s in html]
    assert not leaked, (
        f"{name}: {url} printed specimen data {leaked} while NOTHING is "
        f"seeded. Something falls back to settings.DEMO_COMPANY rather than "
        f"to branding.DEFAULTS, and a customer would pay into an account that "
        f"does not exist.")


@pytest.mark.parametrize("name,url", PRINT_ROUTES)
def test_a_blank_identity_prints_the_amber_todo_chip_rather_than_nothing(
        name, url, client, golden, golden_ra, golden_dc, golden_dpo,
        golden_merged, golden_ms, blank_identity):
    """
    Blank must be **visible**. `branding.field()` draws an amber `add …` chip
    for an empty statutory field precisely so an incomplete document cannot go
    out looking finished — gap 35 requires the existing marker, not silence.

    ⚠ The delivery challan and the joint measurement sheet are excluded: a
    challan carries no GSTIN or bank block by design (Rule 55 is not Rule 46),
    and the measurement sheet is a site record rather than a money document.
    Both are still swept by the test above for a specimen leak.
    """
    if name in ("delivery challan", "measurement sheet"):
        pytest.skip(f"{name} carries no statutory identity block by design")
    html = client.get(url).get_data(as_text=True)
    assert "todo-chip" in html, (
        f"{name}: {url} rendered a blank identity with no amber marker at all. "
        f"An incomplete document must not look finished.")


def test_the_blank_identity_sweep_is_not_vacuous(
        client, pinned_identity, golden):
    """
    ⚠ **The mutation guard for the two sweeps above.** They would both pass
    against a page that rendered nothing at all, and the leak check would pass
    trivially if `SPECIMEN_STRINGS` no longer matched anything anywhere.

    So: with the identity PINNED to the specimen values, the same page must
    carry those strings. If this goes red the sweeps above prove nothing.
    """
    html = client.get(f"/invoice/view/{GOLD_TI}").get_data(as_text=True)
    found = [s for s in SPECIMEN_STRINGS if s in html]
    assert found, (
        "the specimen identity is pinned and NONE of SPECIMEN_STRINGS appears "
        "on the tax invoice — the blank-identity sweeps are hashing nothing")
    assert "27AAAAA0000A1Z5" in html, "the specimen GSTIN must print here"


# ═══ A DISCOUNTED BOQ — pinned 6 October 2026 ══════════════════════════════
#
# CLIENT_CHANGES.md §0, forty-fourth block, R3: a line may carry a discount per
# track, and the printed BOQ then draws **Disc %** and **Net Rate** for THAT
# track only. A BOQ with no discount prints byte-identical — that is the
# existing BOQ golden above, which did not move. This one pins the other half:
# a supply track discounted on one of its two lines (an exact half among
# them — 2.50 less 15% nets to 2.12, Python's round), the installation track
# undiscounted, so its columns are the old ones. Base rate and escalation stay
# off the print as always.

GOLD_DISC_BOQ = "gold-disc-boq"


@pytest.fixture()
def golden_disc_boq(client, pinned_identity):
    """One discounted schedule, written directly like every golden here."""
    def line(**kw):
        li = {"line_id": "", "item_no": "", "parent_item_no": "", "section": "A",
              "is_header": False, "description": "", "remark": "", "unit": "Nos",
              "area_qty": {}, "total_qty": 0.0,
              "supply_base_rate": None, "supply_escalation_pct": None, "supply_rate": 0.0,
              "supply_amount": 0.0, "supply_hsn": "", "supply_gst_rate": 18.0,
              "install_base_rate": None, "install_escalation_pct": None, "install_rate": 0.0,
              "install_amount": 0.0, "install_sac": "", "install_gst_rate": 18.0}
        li.update(kw)
        return li

    import boq as BQ
    lines = [
        line(line_id="d00000000001", item_no="1", is_header=True, unit="",
             description="Supply and fixing of sprinkler heads, complete."),
        line(line_id="d00000000002", item_no="1.a", parent_item_no="1",
             description="Pendant, 68 °C", total_qty=40.0, supply_base_rate=300.0,
             supply_escalation_pct=10.0, supply_rate=330.0, supply_disc_pct=10.0,
             install_rate=75.0),
        line(line_id="d00000000003", item_no="1.b", parent_item_no="1",
             description="Upright, 68 °C", total_qty=20.0, supply_rate=2.5,
             supply_disc_pct=15.0, install_rate=80.0),
        line(line_id="d00000000004", item_no="2", description="Flow switch",
             total_qty=2.0, supply_rate=4500.0, install_rate=600.0),
    ]
    for li in lines:
        if not li["is_header"]:
            li["supply_amount"] = BQ.net_rate(li, "supply") * li["total_qty"]
            li["install_amount"] = BQ.net_rate(li, "install") * li["total_qty"]
    rec = {
        "id": GOLD_DISC_BOQ, "ref": "SF/BOQ/26-27/0044", "fy": "26-27",
        "date": "2026-10-06", "rev_no": 0, "supersedes": "", "project_id": "",
        "project_name": "Kohinoor Techpark — Sprinklers",
        "site_location": "Pune", "account_name": "Prudent Teqtis Pvt Ltd",
        "contact_person": "", "to": "Prudent Teqtis Pvt Ltd\nPune, Maharashtra - 411001",
        "bill_gstin": "", "ship_same": "on", "rate_basis_label": "Mohali Rates",
        "sections": [{"code": "A", "title": "Sprinklers", "areas": []}],
        "line_items": lines,
        "payment_terms": "", "delivery_terms": "", "notes": "",
        "company_branch": "", "auth_signatory": "",
    }
    sup, ins, tot = BQ.boq_totals(rec)
    rec.update(supply_subtotal=sup, install_subtotal=ins, subtotal=tot)
    STORE["boqs"][GOLD_DISC_BOQ] = rec
    yield rec
    STORE["boqs"].pop(GOLD_DISC_BOQ, None)


# Measured 6 October 2026 on the office PC's .venv. `letterhead`, `doc-box` and
# `signature` hash to the undiscounted BOQ golden's own bytes — the same sheet;
# what differs is the record (`head` carries its ref), its party block, its one
# section table (Disc % and Net Rate on the supply track) and its totals.
#
# ⚠ RE-BASELINED 6 October 2026, later — CLIENT_CHANGES.md §0, forty-fifth
#   block, A8: the net rate rounds HALF UP, as Excel's ROUND does. This golden
#   was built to pin the exact half, and the exact half is what A8 changes BY
#   NAME — so it is the one existing print golden that moves, and it moves in
#   exactly the two blocks the arithmetic reaches, +2 bytes, measured by
#   rendering the page under the old and the new rounding and diffing:
#
#       line 1.b  Net Rate   2.12       -> 2.13       (2.50 less 15% = 2.125)
#                 Amount     42.40      -> 42.60      (× 20)
#       BASIC VALUE SUBTOTAL (A), supply   20,922.40 -> 20,922.60
#       TOTAL, supply                      20,922.40 -> 20,922.60
#       TOTAL BASIC VALUE                  26,722.40 -> 26,722.60
#       in words  "… Twenty Two Only"   ->  "… Twenty Three Only"     (+2 bytes)
#
#   `head`, `letterhead`, `foot-strip`, `doc-box`, `party` and `signature` hash
#   exactly as before; the undiscounted BOQ golden above did not move at all.
#   It read:
#       DISC_BOQ_WHOLE, DISC_BOQ_LEN = "b62588d35cc6d559", 104756
#       "sections":   "7624bd7cebb39cf7",
#       "grand":      "d99b44e707fb7e25",
#
# ⚠ RE-BASELINED 23 October 2026, at the merge of the office and laptop lines —
#   `letterhead` and `signature` ONLY, and by exactly the laptop line's own
#   declared moves on the undiscounted BOQ golden above: the client's banner
#   (§0 fiftieth block) 1c197f96af8ad872 -> 4fcc7501ec466c23, and one "For" at
#   the foot (fifty-first block) 7812a7b5e2ddb967 -> 59983b7201b3d042. Every
#   other block hashes as before. Whole page was:
#       DISC_BOQ_WHOLE, DISC_BOQ_LEN = "cd291621b7bdfa2b", 104758
# was 9f059fe6700c2969 / 105723 before the 26 Oct 2026 PAGE EDGE — see above GOLD_TI
DISC_BOQ_WHOLE, DISC_BOQ_LEN = "4c10ceb863b6df84", 114651   # was 03c28a9bdbba93cf / 110858 (price summary cover, 25 Nov 2026, §0 90th block), was 335fa0f926e8199d (fallback phone 8898606303, 23 Nov 2026), was 9e366d5a77533404 / 109508 (logo option A, 14 Nov 2026), was 994dcb5c26ef2c89 / 108904 (logo top-aligned, 8 Nov 2026), was 20a051eb01a77aa0 / 106676 (SF mark 1.5x, 29 Oct 2026)
DISC_BOQ_BLOCKS = {"head":       "4f13ed5c6bd3b656",   # was b9c71d2d51b5f084 (price summary cover, 25 Nov 2026, §0 90th block), was ad173a89e8583085 (page edge)
                   "letterhead": "cbc725305de55baf",   # was f25310b3030e63a4 (fallback phone 8898606303, 23 Nov 2026), was 26c0a97c6cee7e1b (logo option A, 14 Nov 2026), was 083715b1a45ee586 (logo top-aligned, 8 Nov 2026), was 4fcc7501ec466c23 (SF mark 1.5x, 29 Oct 2026), was 1c197f96af8ad872 (banner, merge 23 Oct)
                   "foot-strip": "b3b989509a9eb496",   # was 31227c23efe62134 (price summary cover, 25 Nov 2026, §0 90th block)
                   "doc-box":    "64fcaef781b20ed2",
                   "party":      "4e2d2f79e29f69fb",
                   "sections":   "87cec2766c2ce91e",
                   "grand":      "b9c87b57fab1f5c2",
                   "signature":  "59983b7201b3d042"}   # was 7812a7b5e2ddb967 (one "For", merge 23 Oct)


def test_the_discounted_boq_document_matches_its_recorded_baseline(client, golden_disc_boq):
    """`/boq/print/<id>` for a discounted schedule — the one NEW print golden of
    the forty-fourth block. The undiscounted BOQ golden above did not move."""
    r = client.get(f"/boq/print/{GOLD_DISC_BOQ}")
    assert r.status_code == 200
    _check(r.get_data(as_text=True), DISC_BOQ_WHOLE, DISC_BOQ_LEN, DISC_BOQ_BLOCKS,
           markers=BOQ_SHEET_BLOCKS, what="discounted BOQ")


# ⚠ AMENDED 6 October 2026 — CLIENT_CHANGES.md §0, forty-fifth block. A8: the
#   exact half nets to 2.13, half up (it pinned 2.12, half to even), so the
#   line's amount is 42.60 and the supply subtotal 0.20 higher.
#   The test as it stood:
#   def test_the_discounted_golden_is_hashing_a_real_document(client, golden_disc_boq):
#       """The control: the figures the golden pins are the net ones."""
#       html = client.get(f"/boq/print/{GOLD_DISC_BOQ}").get_data(as_text=True)
#       table = html[html.index('<table class="boq-table">'):html.index('<div class="boq-grand">')]
#       assert table.count(">Disc %<") == 1 and table.count(">Net Rate<") == 1, "supply only"
#       assert ">10%<" in table and ">15%<" in table
#       assert "297.00" in table and "11,880.00" in table, "330 less 10% = 297, x 40"
#       assert ">2.12<" in table and ">42.40<" in table, "2.50 less 15% = 2.125 -> 2.12, x 20"
#       assert "300.00" not in table and "Mohali" not in html, "the breakup stays off the print"
#       assert golden_disc_boq["supply_subtotal"] == pytest.approx(11880.0 + 42.4 + 9000.0)

def test_the_discounted_golden_is_hashing_a_real_document(client, golden_disc_boq):
    """The control: the figures the golden pins are the net ones."""
    html = client.get(f"/boq/print/{GOLD_DISC_BOQ}").get_data(as_text=True)
    table = html[html.index('<table class="boq-table">'):html.index('<div class="boq-grand">')]
    assert table.count(">Disc %<") == 1 and table.count(">Net Rate<") == 1, "supply only"
    assert ">10%<" in table and ">15%<" in table
    assert "297.00" in table and "11,880.00" in table, "330 less 10% = 297, x 40"
    assert ">2.13<" in table and ">42.60<" in table, "2.50 less 15% = 2.125 -> 2.13 (half up), x 20"
    assert "300.00" not in table and "Mohali" not in html, "the breakup stays off the print"
    assert golden_disc_boq["supply_subtotal"] == pytest.approx(11880.0 + 42.6 + 9000.0)


# ═══ A BOQ AS IT IS — blanks and zeros side by side, pinned 6 October 2026 ═══
#
# CLIENT_CHANGES.md §0, forty-fifth block, A5: on a BOQ saved under the as-is
# rules (`blank_model: "as_is"`) a BLANK prints a blank cell — never "0",
# "0.00", "-", "None" or "nan" — and a 0 prints as 0 in the house format. This
# is the ONE new print golden of the pass; every existing golden but the
# discounted one (A8, above) is byte-identical. The schedule carries, side by
# side: a line with no quantity, a line with no rate, a line at 0 × 0, a line
# with a 0 rate on one track and a blank on the other, a line with a 0 area
# figure beside a blank one, and an ordinary priced line — so each cell of
# each kind is on the sheet once.

GOLD_ASIS_BOQ = "gold-asis-boq"


@pytest.fixture()
def golden_asis_boq(client, pinned_identity):
    """One as-is schedule, written directly like every golden here."""
    import boq as BQ

    def line(**kw):
        li = {"line_id": "", "item_no": "", "parent_item_no": "", "section": "A",
              "is_header": False, "description": "", "remark": "", "unit": "Nos",
              "area_qty": {}, "total_qty": None,
              "supply_base_rate": None, "supply_escalation_pct": None, "supply_rate": None,
              "supply_amount": None, "supply_hsn": "", "supply_gst_rate": 18.0,
              "install_base_rate": None, "install_escalation_pct": None, "install_rate": None,
              "install_amount": None, "install_sac": "", "install_gst_rate": 18.0}
        li.update(kw)
        return li

    lines = [
        line(line_id="a50000000001", item_no="1", is_header=True, unit="",
             description="Sprinkler pipework, ERW to IS 1239, complete.",
             total_qty=0.0, supply_rate=0.0, supply_amount=0.0,
             install_rate=0.0, install_amount=0.0),
        line(line_id="a50000000002", item_no="1.a", parent_item_no="1",
             description="Blank quantity", supply_rate=250.0, install_rate=60.0),
        line(line_id="a50000000003", item_no="1.b", parent_item_no="1",
             description="Blank rates", total_qty=12.0),
        line(line_id="a50000000004", item_no="1.c", parent_item_no="1",
             description="Zero quantity, zero rates", total_qty=0.0,
             supply_rate=0.0, install_rate=0.0),
        line(line_id="a50000000005", item_no="2", description="Zero supply, blank installation",
             total_qty=3.0, supply_rate=0.0),
        line(line_id="a50000000006", item_no="3", description="Priced both tracks",
             total_qty=2.0, supply_rate=1500.0, install_rate=400.0),
        line(line_id="a50000000007", item_no="", description="No item number, blank unit",
             unit="", total_qty=5.0, supply_rate=10.0),
        line(line_id="a50000000008", item_no="B1", section="B",
             description="A 0 on one floor, nothing on the other",
             area_qty={"L0": 0.0}, total_qty=0.0, supply_rate=80.0),
        line(line_id="a50000000009", item_no="B2", section="B",
             description="Both floors", area_qty={"L0": 4.0, "L1": 6.0}, total_qty=10.0,
             supply_rate=80.0, install_rate=0.0),
    ]
    for li in lines:
        if not li["is_header"]:
            li["supply_amount"] = BQ.amount_of(li["total_qty"], BQ.net_rate(li, "supply"))
            li["install_amount"] = BQ.amount_of(li["total_qty"], BQ.net_rate(li, "install"))
    rec = {
        "id": GOLD_ASIS_BOQ, "ref": "SF/BOQ/26-27/0045", "fy": "26-27",
        "date": "2026-10-06", "rev_no": 0, "supersedes": "", "project_id": "",
        "project_name": "Andheri Data Centre — Sprinklers",
        "site_location": "Mumbai", "account_name": "",
        "contact_person": "", "to": "", "bill_gstin": "", "ship_same": "on",
        "rate_basis_label": "Base Rate",
        "sections": [{"code": "A", "title": "Sprinklers", "areas": []},
                     {"code": "B", "title": "Hydrant", "areas": ["L0", "L1"]}],
        "line_items": lines,
        "payment_terms": "", "delivery_terms": "", "notes": "",
        "company_branch": "", "auth_signatory": "",
        BQ.BLANK_MODEL_KEY: BQ.BLANK_MODEL,
    }
    sup, ins, tot = BQ.boq_totals(rec)
    rec.update(supply_subtotal=sup, install_subtotal=ins, subtotal=tot)
    STORE["boqs"][GOLD_ASIS_BOQ] = rec
    yield rec
    STORE["boqs"].pop(GOLD_ASIS_BOQ, None)


# Measured 6 October 2026 on the office PC's .venv. `letterhead`, `doc-box` and
# `signature` hash to the undiscounted BOQ golden's own bytes — the same sheet.
# ⚠ RE-BASELINED 23 October 2026, at the merge of the office and laptop lines —
#   `letterhead` and `signature` ONLY, and by exactly the laptop line's own
#   declared moves on the undiscounted BOQ golden above: the client's banner
#   (§0 fiftieth block) 1c197f96af8ad872 -> 4fcc7501ec466c23, and one "For" at
#   the foot (fifty-first block) 7812a7b5e2ddb967 -> 59983b7201b3d042. Every
#   other block hashes as before. Whole page was:
#       ASIS_BOQ_WHOLE, ASIS_BOQ_LEN = "5e0d8c5000e0fd5c", 107790
# was 405e364eec391eaa / 108755 before the 26 Oct 2026 PAGE EDGE — see above GOLD_TI
ASIS_BOQ_WHOLE, ASIS_BOQ_LEN = "5f2ba9a461730d6f", 117762   # was f417ab2b58ef6b51 / 113890 (price summary cover, 25 Nov 2026, §0 90th block), was be2a36d8d3570941 (fallback phone 8898606303, 23 Nov 2026), was 09d67f86f0710dc8 / 112540 (logo option A, 14 Nov 2026), was f3d88938f2b6bb49 / 111936 (logo top-aligned, 8 Nov 2026), was 5dd540b043b2458b / 109708 (SF mark 1.5x, 29 Oct 2026)
ASIS_BOQ_BLOCKS = {"head":       "a1da25ec7e5f6984",   # was 5e92e0100f640d1f (price summary cover, 25 Nov 2026, §0 90th block), was 777d7e8e392148fb (page edge)
                   "letterhead": "cbc725305de55baf",   # was f25310b3030e63a4 (fallback phone 8898606303, 23 Nov 2026), was 26c0a97c6cee7e1b (logo option A, 14 Nov 2026), was 083715b1a45ee586 (logo top-aligned, 8 Nov 2026), was 4fcc7501ec466c23 (SF mark 1.5x, 29 Oct 2026), was 1c197f96af8ad872 (banner, merge 23 Oct)
                   "foot-strip": "360f39a3458ce7dc",   # was 2a8f2f65687ae299 (price summary cover, 25 Nov 2026, §0 90th block)
                   "doc-box":    "64fcaef781b20ed2",
                   "party":      "9b5c06dd87a13664",
                   "sections":   "6b697d970b1fd5d9",
                   "grand":      "03c33dae6d5e90e3",
                   "signature":  "59983b7201b3d042"}   # was 7812a7b5e2ddb967 (one "For", merge 23 Oct)


def test_the_as_is_boq_document_matches_its_recorded_baseline(client, golden_asis_boq):
    """`/boq/print/<id>` for a BOQ carrying blanks and zeros side by side — the
    one NEW print golden of the forty-fifth block."""
    r = client.get(f"/boq/print/{GOLD_ASIS_BOQ}")
    assert r.status_code == 200
    _check(r.get_data(as_text=True), ASIS_BOQ_WHOLE, ASIS_BOQ_LEN, ASIS_BOQ_BLOCKS,
           markers=BOQ_SHEET_BLOCKS, what="as-is BOQ")


def _row_cells(table: str, text: str) -> list:
    for tr in re.findall(r'<tr class="row-line">(.*?)</tr>', table, re.S):
        if text in tr:
            return [re.sub(r"<[^>]+>", "", td).strip()
                    for td in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
    raise AssertionError(text)


def test_the_as_is_golden_is_hashing_blanks_and_zeros(client, golden_asis_boq):
    """The control: what the golden pins IS blank-as-blank and 0-as-0."""
    html = client.get(f"/boq/print/{GOLD_ASIS_BOQ}").get_data(as_text=True)
    t = html[html.index('<table class="boq-table">'):html.index('<div class="boq-grand">')]
    # Sr | Description | [areas] | Qty | Unit | S rate | S amt | I rate | I amt
    assert _row_cells(t, "Blank quantity") == ["1.a", "Blank quantity", "", "Nos",
                                               "250.00", "", "60.00", ""]
    assert _row_cells(t, "Blank rates") == ["1.b", "Blank rates", "12", "Nos", "", "", "", ""]
    assert _row_cells(t, "Zero quantity") == ["1.c", "Zero quantity, zero rates", "0", "Nos",
                                              "0.00", "0.00", "0.00", "0.00"]
    assert _row_cells(t, "Zero supply") == ["2", "Zero supply, blank installation", "3", "Nos",
                                            "0.00", "0.00", "", ""]
    assert _row_cells(t, "No item number") == ["", "No item number, blank unit", "5", "",
                                               "10.00", "50.00", "", ""]
    assert _row_cells(t, "A 0 on one floor") == ["B1", "A 0 on one floor, nothing on the other",
                                                 "0", "", "0", "Nos", "80.00", "0.00", "", ""]
    for bad in (">None<", ">nan<", ">-<", "excludes", "no quantity"):
        assert bad not in html, bad


# ═══════════════════════════════════════════════════════════════════════════
# THE CLIENT'S OWN BANNER ON EVERY LETTERHEAD — 21 October 2026
# ═══════════════════════════════════════════════════════════════════════════
#
# CLIENT_CHANGES.md §0, the fiftieth block. The digests above say THAT every
# pinned letterhead moved; these say WHAT a letterhead is now, on every
# document that prints — including the two no digest pins: the quotation, whose
# band lives in the frozen `quotation.py` (`view_quotation()` was opened for
# that one line), and the legacy one-table measurement sheet.

GOLD_MS_LEGACY = "gold-legacy-ms"


@pytest.fixture()
def golden_ms_legacy(golden_ms):
    """
    The joint golden sheet with its grid taken off — `measurement.is_joint()`
    is False on it, so `/measurement/print` draws the older one-table sheet.
    `golden_ms` clears the collection afterwards.
    """
    sheet = dict(STORE["measurements"][GOLD_MS], id=GOLD_MS_LEGACY)
    for key in ("grid_model", "grid_columns", "grid_rows"):
        sheet.pop(key, None)
    STORE["measurements"][GOLD_MS_LEGACY] = sheet
    yield


LETTERHEAD_ROUTES = PRINT_ROUTES + [
    ("measurement sheet (legacy)", f"/measurement/print/{GOLD_MS_LEGACY}"),
    ("quotation",                  f"/quotation/view/{GOLD_Q}"),
]


def _letterhead(html: str) -> str:
    """The first letterhead band on the page: the page frame's `<thead>`."""
    start = html.find("<thead><tr><td>")
    assert start >= 0, "no page-frame letterhead on this page"
    return html[start:html.find("</thead>", start)]


@pytest.mark.parametrize("name,url", LETTERHEAD_ROUTES)
def test_every_letterhead_opens_with_the_clients_banner(
        name, url, client, golden, golden_ra, golden_dc, golden_dpo,
        golden_merged, golden_ms, golden_ms_legacy):
    """
    Three places draw a letterhead — `docsheet.letterhead()`, the BOQ's own
    copy and the quotation's — and all three must open with the one picture
    `branding.letterhead_top()` draws. A copy of the old band written back into
    any one of them fails here by name.

    The text letterhead is gone from every one of them, because the banner
    already carries the name, the tagline and the roundel. What stays is text:
    the legal name, the address and the contact line, each a `/settings`
    field — and the GSTIN in that line is Rule 46's.
    """
    band = _letterhead(client.get(url).get_data(as_text=True))
    assert f'<div class="lh-banner"><img src="{B.LETTERHEAD_URI}"' in band, (
        f"{name}: {url} does not open its letterhead with the client's banner "
        f"— every letterhead is drawn by branding.letterhead_top()")
    for gone in ('class="lh-name"', 'class="lh-tag"', 'class="lh-mark"'):
        assert gone not in band, (
            f"{name}: {url} still draws the TEXT letterhead ({gone}) beside a "
            f"banner that already carries the name, tagline and roundel")
    assert f'<div class="lh-legal">{settings_mod.DEMO_COMPANY["COMPANY_LEGAL"]}</div>' in band, (
        f"{name}: {url} lost the legal name from under the banner")
    for kept in ('class="lh-addr"', 'class="lh-contact"'):
        assert kept in band, f"{name}: {url} lost {kept} from its letterhead"


def test_the_banner_is_the_committed_artwork_and_stays_light():
    """
    The data URI is the PNG on disk, byte for byte, so what prints is what
    `assets/build_banner.py` made. And it stays small: it is inlined once per
    letterhead and a tax invoice prints three copies, so a phone photo dropped
    in its place would add megabytes to every document. The ceiling is the
    weight of the 26 KB roundel it replaced, with room to spare.
    """
    blob = (Path(B.__file__).resolve().parent / "assets"
            / "letterhead-banner.png").read_bytes()
    assert blob[:8] == b"\x89PNG\r\n\x1a\n", "the banner is not a PNG"
    assert B.LETTERHEAD_URI == (
        "data:image/png;base64," + base64.b64encode(blob).decode("ascii"))
    assert len(blob) <= 40_000, (
        f"the banner is {len(blob):,} bytes. It is inlined into every "
        f"letterhead of every copy of every document; rebuild it with "
        f"assets/build_banner.py rather than dropping a heavier file in")


def _banner_ink():
    """(mark box, name/tagline box) of the committed banner, in its own px.
    Ink is build_banner.py's: more than 20 away from white."""
    Image = pytest.importorskip("PIL.Image")
    im = Image.open(Path(B.__file__).resolve().parent / "assets"
                    / "letterhead-banner.png")
    lum = im.convert("L")
    w, h = im.size
    cols = [any(lum.getpixel((x, y)) < 235 for y in range(h)) for x in range(w)]
    split = cols.index(False, cols.index(True))      # first blank column after the mark
    while not cols[split]:
        split += 1                                   # first column of the name
    mark = lum.crop((0, 0, split, h)).point(lambda p: 255 if p < 235 else 0).getbbox()
    text = lum.crop((split, 0, w, h)).point(lambda p: 255 if p < 235 else 0).getbbox()
    return im.size, mark, (text[0] + split, text[1], text[2] + split, text[3])


def test_the_banner_carries_option_A_mark_position():
    """
    14 November 2026 (CLIENT_CHANGES.md §0 seventy-fourth block): the SF mark
    sits 222 px LEFT and 44 px HIGHER relative to the name than the 8 November
    artwork had it (15 mm / 3 mm at 1928 px = 130 mm), at the SAME size.
    Before: canvas 1928 x 274, mark ink (12, 13)-(270, 226), name from (307, 12).
    """
    size, mark, text = _banner_ink()
    assert size == (2150, 318), f"the banner is {size}, not 2150 x 318"
    assert mark == (12, 13, 271, 227), f"the mark's ink box moved or resized: {mark}"
    assert (text[0], text[1]) == (307 + 222, 12 + 44), (
        f"the name's ink begins at {text[:2]}; it must be 222 px right of and "
        f"44 px below where the mark's offset puts it")


def test_the_banner_style_keeps_the_name_where_it_printed():
    """
    The img style is in the OLD artwork's terms — 1928 px = 130 mm — and its
    three figures go with the PNG's size: width x 2150 / 1928, left less 222 px,
    top less 44 px (-718/64 CSS px, Chromium's floored rows; see
    letterhead_top()). Rebuild the PNG at another size without changing these
    and every printed name moves.
    """
    band = B.letterhead_top()
    (w, h), _, _ = _banner_ink()
    assert f"width:calc(130mm * {w} / 1928)" in band
    assert f"130mm * {w - 1928} / 1928" in band, "left offset != added columns"
    assert f"calc(-100% * {h - 274} / {w})" in band, "shrunk top margin != added rows"
    added_css_px = (130 / 25.4 * 96) * (h - 274) / 1928
    assert abs(11.21875 - added_css_px) < 1 / 64, "-11.21875px no longer matches the added rows"
    assert "-11.21875px" in band and "max-width:100%" in band


def test_the_banner_says_what_the_foot_strip_says():
    """
    The tagline is baked into the picture AND printed as text in the foot strip
    of the same page, so the two must not disagree — which is what the old
    default did. If the banner is ever rebuilt with other words, change
    `COMPANY_TAGLINE` and `LETTERHEAD_ALT` with it.
    """
    assert B.COMPANY_NAME in B.LETTERHEAD_ALT
    assert B.DEFAULTS["COMPANY_TAGLINE"].upper() in B.LETTERHEAD_ALT, (
        f"the banner reads {B.LETTERHEAD_ALT!r} and the foot strip's default "
        f"tagline is {B.DEFAULTS['COMPANY_TAGLINE']!r}")


def test_a_missing_banner_falls_back_to_the_text_letterhead(
        client, golden, monkeypatch):
    """
    `branding._data_uri()` answers "" for a missing file, and a document with
    no name on it is worse than one that looks as it used to. So the band falls
    back to the text letterhead the banner replaced — asserted on a real
    document, not only on the helper.
    """
    monkeypatch.setattr(B, "LETTERHEAD_URI", "")
    band = _letterhead(
        client.get(f"/invoice/view/{GOLD_TI}").get_data(as_text=True))
    assert 'class="lh-banner"' not in band
    assert 'class="lh-name"' in band and 'class="lh-mark"' in band
    assert f"&#8212; {B.COMPANY_TAGLINE} &#8212;" in band
    assert 'class="lh-legal"' in band, "the fallback dropped the legal name"
