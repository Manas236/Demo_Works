"""
HTML entities used as empty-value fallbacks must not be escaped.

The bug: `esc(value or '&mdash;')` puts the entity INSIDE the escaper, so its
`&` becomes `&amp;` and the browser prints the literal text "&mdash;" where an
em-dash belongs. It was visible in the spec library's HSN/SAC column. The
correct shape is `esc(value or '') or '&mdash;'` — the fallback substituted
AFTER escaping, so only the value is ever escaped.

`&mdash;` for "nothing here" is house style in ~30 places across the repo, so
this is a mistake any of them can make, and one an author cannot see in the
source: `esc(x or '&mdash;')` and `esc(x or '') or '&mdash;'` read almost the
same. The check has to be on the rendered page.

Hence one assertion over every page the app serves rather than a spec-specific
one. `&amp;mdash;` in a response body is never correct here — no seeded record
and nothing these builders write contains the text "&mdash;", so the only way
those five characters reach a page is an entity that went through `esc()`.

There was no existing all-routes-render-200 test to extend — the suite's 200
assertions are per-module — so the route list is derived from `app.url_map`
and every rule must be either exercised or named in SKIP with a reason. A new
route cannot quietly escape the check by being forgotten here.
"""

import copy

import pytest

import address
import demo_data as DD
import measurement as MS
import pipeline as P
import ra
import merged_ra
import settings as ST
import spec
from store import STORE

# ⚠ The product catalogue is HIDDEN on the shipped configuration
# (`auth.HIDDEN_BLUEPRINTS`, 11 September 2026). This module exercises its
# pages, so it runs with the toggle emptied — it keeps proving `product.py`
# for the day the module is un-hidden. The hidden state itself is covered by
# `tests/test_product_hidden.py`.
# …and the approval ladder ON (`ladder_on`), because the sweep reaches
# the approve/reject pages, which are refused at the gate while the
# ladder is switched off in code (12 September 2026). The OFF state is
# `tests/test_approvals_off.py`'s.
pytestmark = pytest.mark.usefixtures("catalogue_unhidden", "ladder_on")

# The escaped entity. Written as two pieces so this file cannot match its own
# source if somebody greps the repo for the literal instead of rendering.
BROKEN = "&amp;" + "mdash;"


# ── Rules that are deliberately not fetched ────────────────────────────────

SKIP = {
    # The AI draft (9 Dec 2026, §0 ninety-sixth block): the id is an `ai_calls`
    # row holding a model's draft, which no fixture can mint without a model.
    # It renders a document's OWN create form through its `imported=` seam,
    # and those forms are swept here on their own routes.
    # tests/test_ai_assistant.py renders it with a scripted draft.
    "/ask/draft/<id>": "needs a model-made draft; covered by test_ai_assistant.py",
    # ⚠ `/spec/delete`, `/product/delete` and `/address/delete` used to sit here,
    # skipped because a GET to any of them destroyed the record the rest of the
    # sweep was about to render. All three are now GET-confirms with POST
    # destroys, so they render a real page and are swept like everything else —
    # which is exactly the property their removal from this list asserts.
    #
    # Flask registers this automatically. ABOUT.md §1: there is no /static
    # folder — every asset is a base64 data URI — so it can only 404.
    "/static/<path:filename>": "no /static folder exists; assets are data URIs",
    # `/setup` renders only while `users` is empty and redirects once one
    # exists. Every fixture here signs in, so a user always exists and this can
    # only ever be a 302. That self-disabling is the point of the route and is
    # asserted directly in tests/test_auth.py::test_setup_disables_itself.
    # `/login` is NOT skipped — it renders a real form and is swept normally.
    "/setup": "renders only while no user exists; the fixtures all sign in",
    # ── B8's four file routes, 2 September 2026 ──────────────────────────────
    #
    # ⚠ **These render no HTML at all.** They are the only routes in this
    #   application that return file bytes — a JPEG, a PNG or a PDF, straight
    #   off disk through `send_file()`, with a sniffed `Content-Type` and
    #   `X-Content-Type-Options: nosniff`. There is no template, no f-string and
    #   no entity to fall back to, so an HTML-entity sweep has nothing to read.
    #
    # ⚠ **The reason is "renders no HTML", NOT "is inconvenient to fixture".**
    #   If one of these ever grows a page — an error sheet, a preview wrapper —
    #   it must come out of this list, because at that moment it starts having
    #   exactly the sink this sweep exists to find. What they carry today that
    #   *is* user text — the original filename — reaches HTML only through
    #   `attachment._rows()`, which renders inside the charge register and the
    #   receipt form and IS swept there.
    "/attachment/charge/view/<id>":      "returns file bytes, not HTML",
    "/attachment/charge/download/<id>":  "returns file bytes, not HTML",
    "/attachment/receipt/view/<id>":     "returns file bytes, not HTML",
    "/attachment/receipt/download/<id>": "returns file bytes, not HTML",
    # ── GSTIN auto-fill, 29 September 2026 ──────────────────────────────────
    #
    # ⚠ **Same reason as B8's, and only that reason.** These answer the GST
    #   portal's CAPTCHA image as bytes, or a JSON refusal — never HTML (and in
    #   this suite the portal is unreachable by `conftest._no_gst_network`, so
    #   the JSON). What the portal SAYS reaches HTML only through
    #   `address._gst_widget()`, which renders inside the add and edit forms
    #   and IS swept there; `tests/test_gst_lookup.py` plants a hostile
    #   portal answer and asserts it arrives escaped.
    "/address/gst/captcha":           "returns a CAPTCHA image or JSON, not HTML",
    "/address/edit/<id>/gst/captcha": "returns a CAPTCHA image or JSON, not HTML",
}


# ── The two records that actually provoke the bug ──────────────────────────
#
# A fallback entity only renders where a value is MISSING, and all 56 seeded
# clauses carry an HSN, a SAC and a unit. Without these the sweep would pass
# against the unfixed code, because it would never reach the branch.
#
# Two of them, because spec.py writes the unit fallback twice — once in the
# unsized branch and once in the per-variant loop — and one record can only be
# on one side of that `if`.

BLANK_FORM = {
    "category": "Piping", "spec_text": "Regression fixture — deliberately blank.",
    "supply_hsn": "", "install_sac": "",
    "supply_gst_rate": "18", "install_gst_rate": "18",
    "var_dimension": [""], "var_dim_unit": [""],
    "var_supply": [""], "var_install": [""],
}

BLANK_SPECS = {
    # code -> the variant rows that put it in the branch we want
    "REG-BLANK-UNSIZED": {"var_label": [""], "var_unit": [""]},
    "REG-BLANK-SIZED":   {"var_label": ["100mm"], "var_unit": [""]},
}


@pytest.fixture()
def populated(client):
    """
    One store with a record in every collection a page can render.

    Every route below has to return a real page, not an empty state: an empty
    list page renders no rows, and a row is exactly where a fallback entity
    appears. The control test at the foot of this file proves the sweep is
    really looking at populated pages.
    """
    client.get("/boq/")          # seeds the 56 specs and the demo BOQ
    address.ensure_demo_addresses()
    from product import ensure_demo_products
    ensure_demo_products()
    client.get("/settings/")     # seeds the company identity

    blank = {}
    for code, variant_rows in BLANK_SPECS.items():
        r = client.post("/spec/add",
                        data=dict(BLANK_FORM, code=code, title=f"{code} fixture",
                                  **variant_rows))
        assert r.status_code == 302, f"{code} was rejected: {r.get_data(as_text=True)[:500]}"
        blank[code] = spec.spec_by_code(code)["id"]

    qid = _a_quotation()

    r = client.post(f"/proforma/from/{qid}",
                    data={"date": "2026-08-04", "advance_pct": "100"})
    assert r.status_code == 302, "the PI was not created"
    pid = next(iter(STORE["proformas"]))

    r = client.post(f"/invoice/from/{pid}", data={
        "date": "2026-08-04", "place_of_supply": "Maharashtra",
        "advance_received": "0"})
    assert r.status_code == 302, "the tax invoice was not created"
    iid = next(iter(STORE["invoices"]))

    vendor = next(a for a in STORE["addresses"].values()
                  if a.get("type") == "vendor")
    r = client.post("/purchase/create", data={
        "date": "2026-08-04", "vendor_id": vendor["id"], "status": "Draft",
        "tax_type": "exempt", "line_product_id": [next(iter(STORE["products"]))],
        "line_qty": ["2"], "line_rate": ["500"]})
    assert r.status_code == 302, "the purchase order was not created"

    bid = DD.BOQ_META["id"]
    STORE["ra_bills"].clear()
    STORE["receipts"].clear()
    # TWO bills, and the split matters. A bill with money receipted against it
    # cannot be deleted (`ra.can_delete`) — deleting it would orphan the
    # payment — so `/ra/delete/<id>` would redirect rather than render if the
    # only bill were the paid one. RA1 carries the receipt and feeds the
    # /receipt/* rules; RA2 is the latest and unpaid, which is what makes the
    # edit, delete, issue and cancel confirmations render a page for the sweep.
    #
    # RA1 is **issued** and RA2 is a **draft**, and that is not decoration: a
    # receipt may only be recorded against an issued bill (`ra.can_receipt`), so
    # a draft RA1 with money against it would be a fixture asserting a state the
    # app refuses to produce.
    #
    # ⚠ **RENUMBERED 2 September 2026 for C3, and the ORDER is what matters
    #   rather than the numbers.** A merged document needs one **issued supply**
    #   bill and one **issued installation** bill, so a third was added — and it
    #   had to slot in BELOW the draft, because `ra.claim_is_frozen()` refuses to
    #   edit or delete a bill that is not the highest-numbered in its chain. A
    #   new bill numbered above `r2-supply` would have made `/ra/edit` and
    #   `/ra/delete` redirect, and the sweep would have lost two pages without
    #   saying so. The draft therefore stays the LATEST and moves 2 -> 3.
    paid_rid = _an_ra_bill(bid, ra_no=1, rid="r1-supply", ref="SF/RA/26-27/0001",
                           status="issued")
    install_rid = _an_ra_bill(bid, ra_no=2, rid="r3-install",
                              ref="SF/RA/26-27/0003", status="issued",
                              leg="installation")
    # A SECOND issued pair, for a second merged document. See the note below.
    supply2_rid = _an_ra_bill(bid, ra_no=3, rid="r4-supply",
                              ref="SF/RA/26-27/0004", status="issued")
    install2_rid = _an_ra_bill(bid, ra_no=4, rid="r5-install",
                               ref="SF/RA/26-27/0005", status="issued",
                               leg="installation")
    rid = _an_ra_bill(bid, ra_no=5, rid="r2-supply", ref="SF/RA/26-27/0002",
                      approval_status="pending",
                      status="draft")

    # C3. Built through `merged_ra.create()` rather than pasted in, so the
    # fixture exercises the real gate and the real minting — a hand-written
    # record could carry a state the application refuses to produce.
    #
    # ⚠ It is marked APPROVED for `printable()`'s reason: B7 refuses to print a
    #   document that has not finished its ladder, and `/merged/print/<id>` would
    #   walk a redirect carrying no markup for the sweep to read.
    #
    # ⚠ **TWO merged documents, and it is B6 and B7 pulling in opposite
    #   directions once more** — the same split `_an_ra_bill` needed one
    #   collection over, and `ch-1`/`ch-2` needed one collection before that.
    #
    #     B7: `/merged/print/<id>` refuses a document that has not finished its
    #         ladder, so the printed sheet needs an APPROVED one.
    #     B6: `/approval/approve/merged_ra/<id>` refuses one that is ALREADY
    #         approved — there is nothing left to approve — so the approval
    #         pages need a PENDING one.
    #
    #   They cannot be the same document, and they cannot share a leg either:
    #   CC-2's *"a bill may appear in at most one live merged document"* is
    #   enforced in `create()`, so the second merge needs its own pair. That
    #   refusal is not in the way here — it is the invariant working, and it
    #   caught a real store leak between tests when this fixture was written.
    merged_doc, _merge_err = merged_ra.create(
        STORE["ra_bills"][paid_rid], STORE["ra_bills"][install_rid],
        notes="Fixture merge")
    assert merged_doc is not None, f"the fixture merge was refused: {_merge_err}"
    merged_doc["approval_status"] = "approved"
    mgid = merged_doc["id"]

    merged_pending, _merge_err2 = merged_ra.create(
        STORE["ra_bills"][supply2_rid], STORE["ra_bills"][install2_rid],
        notes="Fixture merge, part-way up its ladder")
    assert merged_pending is not None, (
        f"the second fixture merge was refused: {_merge_err2}")
    # One rung climbed, by somebody who is NOT the sweep's Owner — so
    # `ladder_summary()` renders a row carrying `role_name` and `user_name`,
    # both free text on the record and both poisoned by the escaping sweep, and
    # the one-user-one-rung rule does not refuse the Owner.
    merged_pending["approval_status"] = "pending"
    # ⚠ **The creator is cleared, and that is the same leniency `ch-1` above
    #   relies on.** `merged_ra.create()` stamps whoever raised the document,
    #   and the sweep signs in as the Owner — so B6's creator guard would
    #   correctly refuse the Owner their own record and
    #   `/approval/approve/merged_ra/<id>` would bounce, carrying no markup.
    #   A record with no known creator is approvable by anyone
    #   (`approval.creator_is_known()`), which is the grandfather rule, and it
    #   is what lets this page render. The guard itself is exercised for real in
    #   `tests/test_merged_ra.py`, never here.
    merged_pending["created_by"] = ""
    merged_pending["approvals"] = [{
        "role": "operation-head", "role_name": "Operation Head",
        "user_id": "sweep-other-user", "user_name": "Another Person",
        "at": "2026-09-02 10:00",
    }]
    mgid_pending = merged_pending["id"]
    rcid = _a_receipt(paid_rid, bid)
    dpid = _a_draft_po(bid)
    dcid = _a_challan(bid)
    msid = _a_measurement(bid)

    # ── RA raised FROM a challan / FROM the measurement (4 October 2026) ────
    #
    # ⚠ **Each new state is rendered by a record built to reach it**, because a
    #   fixture that cannot reach a branch is how `ms-2` once made a sweep
    #   vacuous. RA2 — the latest draft, whose edit, cancel and view pages the
    #   sweep already walks — is made a bill raised FROM `dc-1`, so:
    #     `/ra/view/<rid>`, `/ra/edit/<rid>`, `/ra/cancel/<rid>`  name the
    #                                         challan (its `ref`, poisoned);
    #     `/dc/view/dc-1` and `/dc/`          say *Billed in* and name RA2's
    #                                         `ref`, poisoned.
    #   `dc-2` is UNBILLED and carries a row no BOQ line matches, so the supply
    #   form ticked with both (`extra` below) renders the picker, the refusal
    #   naming RA2, the prefill and the *Unmatched, not prefilled* list — with
    #   text in every field. `ms-2` is the approved joint sheet, so the
    #   installation form raised from it renders the measurement note.
    STORE["ra_bills"][rid]["source_dc_ids"] = [dcid]
    dc2 = _a_challan(bid, cid="dc-2", ref="55")
    STORE["delivery_challans"][dc2]["dispatch_to"] = "Whitefield site store"
    STORE["delivery_challans"][dc2]["items"].append({
        "line_id": "0123456789ab", "is_header": False, "item_no": "Z.1",
        "description": "A row no line of the schedule carries", "unit": "Nos",
        "qty": 1.0})

    # `/product/delete` renders its confirmation page only for a product that
    # may actually be deleted; one locked into an assembly redirects with the
    # refusal instead, which is the guard working. Pick a deletable one so the
    # sweep is checking the page rather than the redirect.
    import product as product_mod
    deletable_pid = next(pid_ for pid_ in STORE["products"]
                         if product_mod.can_delete_product(pid_)[0])

    bid2 = "boq2-no-bills"
    STORE["boqs"][bid2] = dict(STORE["boqs"][bid])
    STORE["boqs"][bid2]["id"] = bid2

    STORE.setdefault("projects", {})["proj-1"] = {
        "id": "proj-1", "name": "Test Project", "norm_name": "test project",
        "client": "", "site_address": "", "notes": "", "created_at": "2026-08-16T12:00:00Z"
    }
    STORE.setdefault("charges", {})["ch-1"] = {
        "id": "ch-1", "date": "2026-08-16", "person": "Test Person", "head": "Travel",
        "description": "Test", "project_id": "proj-1", "project_name": "Test Project",
        "taxable_amount": 100.0, "gst_rate": 0.0, "gst_amount": 0.0,
        "notes": "", "created_at": "2026-08-16T12:00:00Z", "updated_at": "2026-08-16T12:00:00Z",
        # B6 — one rung already climbed, by somebody who is NOT the sweep's
        # Owner. Three things ride on that:
        #   * `approval.ladder_summary()` renders a row, so `role_name` and
        #     `user_name` — both free text on the record, both poisoned by
        #     `test_escaping._poison` — actually reach HTML and get checked;
        #   * the record stays PENDING, so `/approval/approve/charge/ch-1`
        #     renders its confirmation page instead of bouncing off the guard;
        #   * and the climber is a different user, so the one-user-one-rung
        #     rule does not refuse the Owner the sweep signs in as.
        "approval_status": "pending",
        "approvals": [{
            "role": "director", "role_name": "Director",
            "user_id": "sweep-other-user", "user_name": "Another Person",
            "at": "2026-08-29 10:00",
        }],
    }

    # ⚠ A SECOND charge, and the reason is B6 and B7 pulling in opposite
    #   directions again — the same split `_an_ra_bill` needed one collection
    #   over.
    #
    #   `ch-1` above has a rung already climbed, which is what makes the
    #   approval pages render a ladder with user text in it. But B7's
    #   `can_modify()` refuses to edit or delete a part-climbed record — editing
    #   under a climbed rung would change what that approver approved — so
    #   `/charge/edit` and `/charge/delete` would walk a redirect.
    #
    #   `ch-2` is untouched: no rungs, no creator, so both refusals stay real
    #   and both pages still render for the sweep.
    STORE["charges"]["ch-2"] = {
        "id": "ch-2", "date": "2026-08-16", "person": "Second Person",
        "head": "Consumables", "description": "Test", "project_id": "proj-1",
        "project_name": "Test Project", "taxable_amount": 250.0,
        "gst_rate": 18.0, "gst_amount": 45.0, "notes": "",
        "created_at": "2026-08-16T12:00:00Z", "updated_at": "2026-08-16T12:00:00Z",
    }

    # C4's employee master (29 Aug 2026). Every field on this record is typed
    # by a user and every one reaches HTML, so its three id-taking routes join
    # the sweep rather than the SKIP list.
    STORE.setdefault("employees", {})["emp-1"] = {
        "id": "emp-1", "name": "Test Employee", "code": "SF-001",
        "designation": "Fitter", "site": "Test Site",
        # ⚠ `day_rate` since 30 August 2026. The old line was, verbatim:
        #       "date_joined": "2026-04-01", "monthly_salary": 24000.0,
        # The fixture has to match what the real routes write, or the sweep
        # renders a shape the application no longer produces.
        "date_joined": "2026-04-01", "day_rate": 1200.0,
        "active": True, "notes": "",
        "created_at": "2026-08-29T12:00:00Z", "updated_at": "2026-08-29T12:00:00Z",
    }

    # C5's attendance record (29 Aug 2026, third pass). `site` and `notes` are
    # typed by a user and both reach HTML, so its two id-taking routes join the
    # sweep for C4's reason one collection along. The salary is a SNAPSHOT on
    # the record rather than a lookup, which is why this fixture carries one.
    STORE.setdefault("attendance", {})["att-1"] = {
        "id": "att-1", "date": "2026-08-29",
        "employee_id": "emp-1", "employee_name": "Test Employee",
        # ⚠ The old line was, verbatim:
        #       "employee_code": "SF-001", "monthly_salary": 24000.0,
        "employee_code": "SF-001", "day_rate": 1200.0,
        "site": "Test Site", "status": "present", "ot_hours": 2.0, "notes": "",
        "created_at": "2026-08-29T12:00:00Z", "updated_at": "2026-08-29T12:00:00Z",
    }

    # The payslip, the pay ledger and the attendance import (29 Oct 2026, §0
    # fifty-fifth block). Every free-text field on all three reaches HTML —
    # the entry's note, the slip's snapshotted name / code / designation, the
    # import's file name, sheet names and sites — so their id-taking routes
    # join the sweep rather than the SKIP list.
    import payroll as PAY
    STORE.setdefault("pay_entries", {})["pe-1"] = {
        "id": "pe-1", "employee_id": "emp-1", "employee_name": "Test Employee",
        "date": "2026-08-29", "type": PAY.ADVANCE, "amount": 500.0,
        "note": "Test advance", "source": PAY.SOURCE_MANUAL,
        "created_at": "2026-08-29 12:00", "updated_at": "2026-08-29 12:00"}
    slip, _ = PAY.create_draft("emp-1", "2026-08")
    psid = slip["id"]
    STORE.setdefault("pay_imports", {})["pi-1"] = {
        "id": "pi-1", "status": "staged", "filename": "Test Sheet.xlsx",
        "month": "2026-08", "month_guess": "2026-08", "days": 31,
        "uploaded_at": "2026-08-29 12:00", "uploaded_by": "Test",
        "problems": [], "sites": ["Test Site"],
        "rows": [{"line": 3, "name": "Test Employee", "designation": "Fitter",
                  "site": "Test Site", "problems": [],
                  "days": [{"day": 1, "status": "present", "ot": 1.0,
                            "note": "Test note"}],
                  "money": {"rate": 1200.0, "advance": 100.0, "travel": None,
                            "loan": None, "balance_loan": None,
                            "actual": 1250.0}}]}

    # A second user for the /users/* confirmations to act on. Deliberately not
    # the logged-in Owner: deactivating the only Owner is refused, and the
    # refusal page is not the markup this sweep is checking.
    import auth
    auth.ensure_builtin_roles()
    spare = auth.find_user("sweep-spare") or auth.create_user(
        "sweep-spare", "", "sweep-spare-pw", ["role-hr"], created_by="fixture")
    spare_uid = spare["id"]

    # B6's creator guard, and why these three records change hands here.
    #
    # The invoice, the purchase order and the RA bill above were all raised
    # THROUGH THE APP by the Owner this sweep signs in as, so each carries that
    # Owner as its `created_by` — and `approval.can_approve()` refuses, exactly
    # as CC-2 B6 requires, because a user may not approve a record they created.
    # The refusal is correct and is asserted directly in
    # `tests/test_approval.py`; here it would simply stop three pages from
    # rendering, and a page that does not render is a page this sweep cannot
    # check for an unescaped payload.
    #
    # So they are handed to the spare user. That is a fixture arrangement, not a
    # weakening: the guard still runs on every one of these requests, and it now
    # runs on the branch where it ALLOWS, which is the branch that renders the
    # markup being swept.
    for _rec in (STORE["invoices"].get(iid), STORE["ra_bills"].get(rid),
                 STORE["purchases"].get(next(iter(STORE["purchases"])))):
        if _rec is not None:
            _rec["created_by"] = spare_uid

    # Import BOQ from Excel (29 September 2026). Both token routes render text
    # that came out of somebody's workbook — the file name, every sheet name,
    # the flag sentences and the whole prefilled editor — so they are swept,
    # not SKIPped. Built through the REAL staging path (`SI.from_rows()` is
    # `read()` minus the reader, so it needs no openpyxl) and owned by the
    # user the sweep signs in as, because `boqimport._own()` answers 404 to
    # anybody else. The layout is confirmed first, so `/form` renders the
    # prefilled form on the known-layout path and KEEPS the row — a confirmed
    # import would be deleted by its first render, and the sweep walks each
    # route more than once.
    import boqimport
    import conftest
    import sheetimport as SI
    _wb = SI.from_rows([
        ("Fixture sheet", "visible", [
            ["Sr. No.", "Description", "Qty", "Unit", "Supply Rate", "Supply Amount"],
            ["1", "Imported fixture line", 2, "Nos", 100, 200],
            ["2", "Imported rate-only line", "R.O.", "Nos", 50, None],
            [None, "Grand Total", None, None, None, 200],
        ]),
        ("Hidden fixture sheet", "hidden", [["Sr. No.", "Description"], ["1", "x"]]),
    ])
    _g = _wb["grid"][_wb["selected"]]
    boqimport._upsert_layout(_g, SI.guess_mapping(_g))
    imp_token, _imp_known = boqimport.stage(
        _wb, "fixture-import.xlsx", conftest.ensure_test_user()["id"])
    assert _imp_known, "the fixture import did not take the known-layout path"

    # ── Work orders (5 October 2026) ────────────────────────────────────────
    # A DRAFT, so its edit, issue, cancel and delete confirmations all render
    # a page rather than a refusal; on `proj-1`, so the project page draws its
    # Work Orders panel and the sweep reaches that too. `contractor_gstin` is
    # deliberately blank: that is the meta cell that falls back.
    woid = _a_work_order()
    import workorder
    wo_token = workorder.stage(SI.from_rows([("WO sheet", "visible", [
        ["Sr. No.", "Description", "Unit", "Qty", "Material Rate", "Labour Rate"],
        ["1", "Imported work-order line", "m", 2, 100, 40]])]),
        "fixture-wo.xlsx", conftest.ensure_test_user()["id"])

    # Import from Excel on every other document (18 October 2026). One staged
    # import per kind, through the REAL `docimport.stage()`, owned by the user
    # the sweep signs in as and CONFIRMED, so `/import/<kind>/<token>` renders
    # the preview and `/apply` renders the prefilled form (or a register's
    # review page) — neither consumes the row on a GET, so the sweep can walk
    # each one more than once. Every text cell is a value the pages print.
    import docimport
    _spec_code = next(iter(STORE["specs"].values()))["code"]
    _doc_rows = {
        "purchase":    [["Part", "Qty", "Rate"], ["Fixture gate valve", 2, 150]],
        "quotation":   [["Code", "Qty"], [_spec_code, 1]],
        "measurement": [["Location", "25 NB", "Remarks"], ["H1", 4, "fixture riser"]],
        "challan":     [["Item", "Qty"], ["4.1", 1], ["17", 1]],
        "dpo":         [["Item", "Order qty", "Pcs"], ["4.1", 1, 2], ["17", 1, None]],
        "ra":          [["Item", "This bill qty"], ["4.1", 1], ["17", 1]],
        "address":     [["Label", "Address", "City", "State", "PIN"],
                        ["Fixture vendor", "Plot 1", "Pune", "Maharashtra", 411001],
                        ["Fixture bad", "Plot 2", "Pune", "MH", 411001]],
        "spec":        [["Code", "Title", "Specification", "Size"],
                        ["FIX-IMP", "Fixture clause", "Fixture text", "25 mm"]],
        "employee":    [["Name", "Emp Code", "Day rate"], ["Fixture person", "FX-1", 900],
                        ["Fixture dup", "FX-1", 900]],
        # 31 Oct 2026, §0 sixty-fourth block, Part 5 — extra lines on the PI.
        "proforma":    [["Description", "Make", "Qty", "Unit", "Rate", "GST %"],
                        ["Flange 50 NB", "Fixture make", 4, "Nos", 120, 18]],
    }
    _doc_ctx = {"measurement": {"boq_id": bid}, "challan": {"boq_id": bid},
                "dpo": {"boq_id": bid}, "ra": {"boq_id": bid, "leg": "supply"},
                "proforma": {"pi": pid}}
    doc_tokens = {}
    for _k, _rows in _doc_rows.items():
        _t = docimport.stage(docimport.KINDS[_k],
                             SI.from_rows([("Fixture sheet", "visible", _rows)]),
                             f"fixture-{_k}.xlsx", conftest.ensure_test_user()["id"],
                             _doc_ctx.get(_k, {}))
        STORE["doc_imports"][_t]["confirmed"] = True
        doc_tokens[_k] = _t

    yield {
        "ids": {
            "/address/delete/<id>": next(iter(STORE["addresses"])),
            "/address/edit/<id>":   next(iter(STORE["addresses"])),
            "/address/view/<id>":   next(iter(STORE["addresses"])),
            # 6 November 2026 (§0 seventieth block): the merge page. Its GET
            # renders and mutates nothing, so the sweep reaches it like any page.
            "/address/merge/<id>":  next(iter(STORE["addresses"])),
            # The access-control pages. `spare_uid` is a second, ordinary user
            # so that `/users/deactivate` renders its confirmation rather than
            # the "this is the only Owner" refusal — both are real pages, but
            # only the confirmation exercises the row markup the sweep is
            # looking at. `role-hr` is a builtin role with a small permission
            # set, so the editor renders every checkbox block quickly.
            "/users/edit/<id>":       spare_uid,
            # Staff access (29 Oct 2026): the spare HR login is staff, so its
            # own-list page renders — display name and username reach HTML.
            "/access/<id>":           spare_uid,
            "/users/deactivate/<id>": spare_uid,
            "/users/activate/<id>":   spare_uid,
            "/roles/edit/<id>":       "role-hr",
            "/boq/print/<id>":      bid,
            "/boq/view/<id>":       bid,
            "/boq/import/<token>":      imp_token,
            # Work orders (5 Oct 2026) — every route, on one draft.
            "/wo/view/<id>":            woid,
            "/wo/print/<id>":           woid,
            "/wo/edit/<id>":            woid,
            "/wo/issue/<id>":           woid,
            "/wo/cancel/<id>":          woid,
            "/wo/delete/<id>":          woid,
            "/wo/import/<token>":       wo_token,
            "/boq/import/<token>/form": imp_token,
            # The four destructive confirmations minted 23 September 2026.
            # Exercised rather than SKIPped, and deliberately: every one of
            # them prints record text straight onto the page — the BOQ's
            # project name and site, the proforma's and the invoice's customer
            # name, the order's vendor — which is exactly the sink this sweep
            # exists to check. A confirmation page is still a page.
            #
            # ⚠ `bid` is the TIP of its chain, which `delete_boq()` requires:
            #   pointed at a superseded revision the route redirects, and the
            #   sweep would be checking a redirect rather than a page.
            "/boq/delete/<id>":     bid,
            # ch-2, not ch-1: see the fixture note above. B7 refuses to edit
            # or delete a record that is part-way up its ladder.
            "/charge/delete/<id>":  "ch-2",
            "/charge/edit/<id>":    "ch-2",
            # B6's eight approval routes (29 Aug 2026). Every one renders a
            # confirmation page carrying `role_name`, `user_name` and — on a
            # rejected record — `reject_reason`, all of them free text on the
            # record and all of them poisoned by the sweep. They are exercised
            # rather than SKIPped for exactly that reason.
            "/approval/approve/charge/<id>":   "ch-1",
            "/approval/reject/charge/<id>":    "ch-1",
            # C3, 2 September 2026. All five render real HTML carrying record
            # text — the project name, the account name, the notes and the
            # cancel reason — so they are exercised rather than SKIPped.
            # `/merged/print` needs the approved document, which is why the
            # fixture marks it so.
            "/merged/view/<id>":   mgid,
            "/merged/print/<id>":  mgid,
            "/merged/cancel/<id>": mgid,
            "/approval/approve/merged_ra/<id>": mgid_pending,
            "/approval/reject/merged_ra/<id>":  mgid_pending,
            "/employee/delete/<id>": "emp-1",
            "/employee/edit/<id>":   "emp-1",
            "/employee/view/<id>":   "emp-1",
            "/attendance/delete/<id>": "att-1",
            "/attendance/edit/<id>":   "att-1",
            "/payroll/slip/<id>":          psid,
            "/payroll/slip/<id>/cancel":   psid,
            "/payroll/slip/<id>/delete":   psid,   # §0 86th block, DRAFT only
            "/payroll/slip/print/<id>":    psid,
            "/payroll/entries/edit/<id>":  "pe-1",
            "/payroll/entries/delete/<id>": "pe-1",
            "/payroll/import/preview/<id>": "pi-1",
            "/payroll/import/delete/<id>":  "pi-1",
            "/client/edit-party/<id>": bid2,
            "/approval/approve/invoice/<id>":  iid,
            "/approval/reject/invoice/<id>":   iid,
            "/invoice/from/<pid>":  pid,
            "/invoice/view/<id>":   iid,
            # There is no `/invoice/delete` and there never will be — a GST
            # series stays consecutive. The cancel confirmation is the
            # equivalent page and it prints the customer name.
            "/invoice/cancel/<id>": iid,
            "/product/delete/<id>": deletable_pid,
            "/product/view/<id>":   next(iter(STORE["products"])),
            "/projects/delete/<id>": "proj-1",
            "/projects/edit/<id>":   "proj-1",
            "/projects/view/<id>":   "proj-1",
            "/quotation/delete/<id>": qid,
            "/proforma/from/<qid>": qid,
            "/proforma/view/<id>":  pid,
            "/proforma/delete/<id>": pid,
            "/approval/approve/purchase/<id>": next(iter(STORE["purchases"])),
            "/approval/reject/purchase/<id>":  next(iter(STORE["purchases"])),
            "/purchase/view/<id>":  next(iter(STORE["purchases"])),
            "/purchase/delete/<id>": next(iter(STORE["purchases"])),
            # A1's repricing form. The seeded order above is raised as a
            # **Draft** on purpose, which is the only status `can_edit_rates()`
            # lets through — pointed at an Issued order this route redirects,
            # and the sweep would be checking a redirect rather than a page.
            "/purchase/edit/<id>":  next(iter(STORE["purchases"])),
            # The three Pictures pages (21 Oct 2026). Each prints every line's
            # description and part number, so the escaping sweep reads them
            # with the payload in both. The seeded order is a Draft, which
            # `pictures_allowed()` lets through — an Issued-and-approved one
            # would redirect, and the sweep would be reading a redirect.
            "/proforma/pictures/<id>": pid,
            "/purchase/pictures/<id>": next(iter(STORE["purchases"])),
            "/po/pictures/<id>":       dpid,
            # The four HSN fill pages (29 Oct 2026, §0 fifty-ninth block, A1).
            # Each prints every line's description, item number and part
            # number, so the payload reaches them through all three. The BOQ
            # one is pointed at the TIP (a superseded revision redirects) and
            # the RA one at a bill that is not cancelled, for the same reason
            # the Pictures rows above are pointed at a Draft order.
            "/boq/hsn/<id>":           bid,
            "/proforma/hsn/<id>":      pid,
            # 31 Oct 2026, §0 sixty-fourth block — the PI's edit form.
            "/proforma/edit/<id>":     pid,
            "/invoice/hsn/<id>":       iid,
            "/ra/hsn/<id>":            rid,
            # 31 Oct 2026, §0 sixty-fourth block, Part 2 — edit after issue.
            "/invoice/edit/<id>":      iid,
            "/ra/edit-text/<id>":      paid_rid,   # an ISSUED bill — a draft redirects
            "/merged/edit/<id>":       mgid,
            "/quotation/edit/<id>":    qid,
            # 2 Nov 2026 — the BOQ's in-place edit (the create form prefilled
            # with every line, so the payload reaches it through all of them).
            "/boq/edit/<id>":          bid,
            # The two BOQ-side create forms. Both render a populated page: the
            # first the whole 97-line picker with a rate box per line, the
            # second the draft's own rows — and `_a_draft_po` deliberately
            # leaves `vendor_name` blank, which is exactly the cell that falls
            # back to the house em-dash.
            "/purchase/from-boq/<boq_id>":     bid,
            "/purchase/from-draft/<draft_id>": dpid,
            # The proforma and the tax invoice raised FROM a BOQ (22 Oct 2026).
            # Each prints the whole 97-line picker and the schedule's party
            # block, so the payload reaches them through both.
            "/proforma/from-boq/<boq_id>":     bid,
            "/invoice/from-boq/<boq_id>":      bid,
            "/quotation/view/<id>": qid,
            "/approval/approve/ra/<id>":       rid,
            "/approval/reject/ra/<id>":        rid,
            "/ra/delete/<id>":      rid,
            "/ra/edit/<id>":        rid,
            # RA2 is the draft, so both lifecycle confirmations render a page
            # rather than redirecting with a refusal. `/ra/issue` needs a bill
            # that is not already issued; `/ra/cancel` needs one that is neither
            # cancelled nor carrying receipts — RA1 is the paid one and would
            # bounce on the second count.
            "/ra/issue/<id>":       rid,
            "/ra/cancel/<id>":      rid,
            # r1 is the APPROVED bill — see `_an_ra_bill`. B7 refuses to print
            # r2, which is pending on purpose so the approval pages render.
            "/ra/print/<id>":       paid_rid,
            "/ra/view/<id>":        rid,
            "/po/delete/<id>":      dpid,
            "/po/edit/<id>":        dpid,
            "/po/print/<id>":       dpid,
            "/po/view/<id>":        dpid,
            # C2's six, plus B6's ninth and tenth approval routes. `ms-2` is
            # the approved sheet — the only one `/measurement/print` renders —
            # and `msid` is the pending one, which is the only one the edit,
            # delete and approval pages render. See `_a_measurement()`.
            "/measurement/view/<id>":   msid,
            "/measurement/edit/<id>":   msid,
            "/measurement/delete/<id>": msid,
            "/measurement/print/<id>":  "ms-2",
            "/approval/approve/measurement/<id>": msid,
            "/approval/reject/measurement/<id>":  msid,
            "/dc/delete/<id>":      dcid,
            "/dc/edit/<id>":        dcid,
            "/dc/print/<id>":       dcid,
            "/dc/view/<id>":        dcid,
            "/receipt/delete/<id>": rcid,
            "/receipt/edit/<id>":   rcid,
            "/spec/delete/<id>":    blank["REG-BLANK-UNSIZED"],
            "/spec/edit/<id>":      blank["REG-BLANK-UNSIZED"],
            "/spec/view/<id>":      blank["REG-BLANK-UNSIZED"],
            # Import from Excel (18 October 2026) — the staged imports above.
            **{f"/import/{_k}/<token>": _t for _k, _t in doc_tokens.items()},
            **{f"/import/{_k}/<token>/apply": _t for _k, _t in doc_tokens.items()},
        },
        # The second spec's pages, which the id map above has no room for: one
        # rule, two records, and the sized one is the other half of the `if`.
        "extra": [f"/spec/view/{blank['REG-BLANK-SIZED']}",
                  f"/spec/edit/{blank['REG-BLANK-SIZED']}",
                  # The pending JOINT sheet with a typed sign-off — see
                  # `_a_measurement()`: its edit form is where the seven
                  # sign-off inputs render with text in them.
                  "/measurement/edit/ms-3", "/measurement/view/ms-3",
                  # 4 Oct 2026 — the states `/ra/create` grew, which no
                  # `url_map` rule names because they are query strings. See
                  # the note above `dc-2` for what each one renders.
                  f"/ra/create?boq={bid}&leg=supply&dc={dc2}&dc={dcid}",
                  f"/ra/create?boq={bid}&leg=installation&ms=ms-2",
                  f"/dc/view/{dc2}"],
        "blank": blank,
    }

    STORE["ra_bills"].clear()
    STORE["receipts"].clear()
    STORE.setdefault("purchase_orders", {}).clear()
    STORE.setdefault("delivery_challans", {}).clear()
    STORE.setdefault("measurements", {}).clear()
    STORE.setdefault("projects", {}).clear()
    STORE.setdefault("charges", {}).clear()
    # `conftest._fresh_store()` clears only six collections, so a fixture that
    # writes outside them has to clean up after itself or the record leaks into
    # every later test in the run. `test_hardening.py` asserts that nothing
    # seeds an employee, and a leaked fixture row reads exactly like a seeder.
    STORE.setdefault("employees", {}).clear()
    STORE.setdefault("attendance", {}).clear()
    STORE.setdefault("pay_entries", {}).clear()
    STORE.setdefault("payslips", {}).clear()
    STORE.setdefault("pay_imports", {}).clear()
    STORE.setdefault("boq_imports", {}).clear()
    STORE.setdefault("import_layouts", {}).clear()
    STORE.setdefault("work_orders", {}).clear()
    STORE.setdefault("wo_imports", {}).clear()
    STORE.setdefault("doc_imports", {}).clear()
    STORE.setdefault("doc_import_layouts", {}).clear()


def _a_work_order() -> str:
    """
    One DRAFT work order with two lines, on `proj-1`, from a typed contractor.
    Every free-text field carries text, so the escaping sweep poisons each one
    (tests/test_escaping.py pins the paths).
    """
    wid = "wo-1"
    STORE.setdefault("work_orders", {})[wid] = {
        "id": wid, "ref": "SF/WO/0001", "date": "2026-10-05", "status": "draft",
        "contractor_id": "", "contractor_name": "Ravi Fabricators",
        "contractor_source": "typed", "to": "Ravi Fabricators\nPune",
        "contractor_gstin": "",
        # 5 Oct 2026, fix pass — the typed phone, printed as "Your Phone".
        "contractor_phone": "020 2712 0000",
        "project_id": "proj-1", "project_name": "Sify Bangalore",
        "notes": "Complete within 30 days",
        # 5 Oct 2026, pass 3 (R5, R6, R7) — GST, so the print draws its
        # GST rows; a site and terms, so the sweep poisons both sinks.
        "gst_rate": 18.0, "site": "Kohinoor Techpark, Hinjewadi",
        "terms": "Payment 30 days after measurement" + chr(10) + "Tools by the contractor",
        "lines": [
            # 5 Oct 2026, fix pass — a HEADING line, so the sweep reaches the
            # print's heading row as well as the priced ones.
            # Pass 3 (R4): a SECTION heading, so the print draws its
            # subtotal and summary rows with the poisoned title in them.
            {"line_id": "0a0a0a0a0a00", "is_header": True, "item_no": "A",
             "section": True,
             "description": "Civil works", "unit": "", "qty": None,
             "material_rate": None, "labour_rate": None},
            {"line_id": "0a0a0a0a0a01", "item_no": "1", "unit": "m",
             "description": "Pipe laying", "qty": 10.0,
             "material_rate": 100.0, "labour_rate": 50.0},
            {"line_id": "0a0a0a0a0a02", "item_no": "2", "unit": "sqm",
             "description": "Painting", "qty": 2.5,
             "material_rate": 0.0, "labour_rate": 40.0},
        ],
        "created_at": "2026-10-05 10:00", "created_by": "",
        "updated_at": "2026-10-05 10:00",
    }
    return wid


def _a_measurement(boq_id: str) -> str:
    """
    Two measurement sheets — one PENDING, one APPROVED — and the split matters.

    `approval.can_modify()` locks an approved record, so `/measurement/edit` and
    `/measurement/delete` would redirect rather than render if the only sheet
    were the approved one. `approval.can_print()` refuses an unapproved one, so
    `/measurement/print` would redirect if the only sheet were the pending one.
    The `/approval/*/measurement/<id>` pair needs a sheet that can still take a
    rung, which is the pending one again.

    `location`, `measured_by` and `witnessed_by` are left blank on the pending
    sheet on purpose: those cells are exactly where the register and the
    document fall back to the house em-dash, which is the branch this file
    exists to check. `_a_challan()` leaves `dispatch_to` blank for the same
    reason.
    """
    line = next(li for li in STORE["boqs"][boq_id]["line_items"]
                if not li["is_header"] and li["total_qty"] > 0)
    rows = [{"line_id": line["line_id"], "is_header": False,
             "item_no": line["item_no"], "description": line["description"],
             "unit": line["unit"], "qty": 1.0,
             "boq_qty": float(line["total_qty"])}]
    base = {
        "fy": "26-27", "date": "2026-08-16",
        "boq_id": boq_id, "boq_ref": "SF/BOQ/26-27/0001", "boq_rev_no": 0,
        "project_name": "Sify Bangalore", "site_location": "",
        "account_name": "Prudent Teqtis Pvt Ltd",
        "location": "", "measured_by": "", "witnessed_by": "", "notes": "",
        "items": rows, "company_branch": "", "auth_signatory": "",
        "created_at": "2026-08-16 12:00",
        # NOT the sweep's own user — the creator guard would otherwise refuse
        # the approval routes and they would render a redirect, not a page.
        "created_by": "somebody-else",
    }
    STORE.setdefault("measurements", {})["ms-1"] = dict(
        base, id="ms-1", ref="SF/MS/26-27/0001", approval_status="pending")
    # ⚠ **`ms-2` carries text in all four free-text fields, and that is not
    #   decoration.** `test_escaping.py` poisons every non-empty string in this
    #   collection and then walks these URLs — and `_poison()` **skips an empty
    #   string**, while `_document_html()` renders its notes block only when
    #   there is a note. A blank-everywhere fixture therefore leaves the printed
    #   measurement sheet untested for escaping, which is exactly what happened
    #   the first time this file was extended: the sweep went green with the
    #   sheet's `notes` emitted RAW. `ms-1` keeps the blanks for the em-dash
    #   fallback this file is about; `ms-2` is the one that has to be poisonable.
    #
    # ⚠ **AND `ms-2` IS THE JOINT MODEL, for that same lesson a second time**
    #   (6 September 2026). `/measurement/print/<id>` renders `ms-2` — it is the
    #   only approved sheet — so if `ms-2` stayed the legacy linear shape the
    #   sweep would walk the OLD template and the whole joint sheet would be
    #   untested for escaping: the four header fields, every row label and every
    #   remarks cell. **That was measured, not assumed**: with `ms-2` left
    #   legacy, unescaping all four of those sinks kept `test_escaping.py`
    #   green at 33 passed.
    #
    #   `ms-1` stays legacy on purpose, so the legacy branch keeps a fixture
    #   too and `/measurement/edit` still renders the pre-grid record shape.
    STORE["measurements"]["ms-2"] = dict(
        base, id="ms-2", ref="SF/MS/26-27/0002", approval_status="approved",
        location="Tower B, 3rd floor", measured_by="R. Kadam",
        witnessed_by="Site engineer", notes="Joints re-measured after rework",
        grid_model=MS.GRID_MODEL_JOINT,
        grid_columns=[dict(c) for c in ST.DEFAULT_MEASUREMENT_COLUMNS],
        grid_rows=[
            {"label": "H1", "values": {"d25": 12.5, "msa": 4.0},
             "remarks": "riser at the lift lobby"},
            {"label": "Hosereel", "values": {"d100": 30.0, "pendant": 6.0},
             "remarks": "basement main run"},
        ],
        system="Hydrant & Sprinkler Line", material="MS Pipe",
        dia_meter="25 mm To 150 mm", area="All Area",
        site_label="Bangalore, Karnataka", site_source="project",
        **_a_signoff())
    # ⚠ **`ms-3`: a JOINT sheet that is still PENDING, for the typed sign-off's
    #   FORM sinks** (30 September 2026). The seven sign-off fields print on
    #   `ms-2`'s sheet, but `ms-2` is approved and `approval.can_modify()` locks
    #   an approved sheet, so `/measurement/edit/ms-2` redirects and the seven
    #   `<input value="…">` sinks would go unswept. `ms-1` is the pending one,
    #   but it is LEGACY and blank on purpose (the em-dash branch above). A
    #   third record is the only way to reach the edit form with text in it;
    #   its two URLs ride in `extra`, because the id map has one slot per rule.
    # DEEP-copied: `test_escaping._poison()` edits strings in place, and a
    # nested list or dict shared with `ms-2` would be poisoned twice through
    # one record and leak into the other.
    STORE["measurements"]["ms-3"] = dict(
        copy.deepcopy(STORE["measurements"]["ms-2"]), id="ms-3",
        ref="SF/MS/26-27/0003", approval_status="pending", **_a_signoff())
    return "ms-1"


def _a_signoff() -> dict:
    """
    The typed sign-off (30 September 2026), FRESH on every call — all seven
    fields carry text so the escaping sweep poisons every one, and a module
    constant here would be poisoned in place and leak into later tests.

    ⚠ The dates are NOT ISO on purpose: `test_escaping._poison()` skips
      anything shaped like an id, and `[0-9a-fA-F-]{8,}` matches `2026-09-24`,
      so an ISO date here would leave both date sinks swept with inert data.
      The server stores the date as posted, so this spelling reaches exactly
      the sinks an ISO one does.
    """
    return {
        "signoff_ours": {"name": "R. Kadam", "designation": "Site engineer",
                         "date": "30/09/2026"},
        "signoff_theirs": {"name": "A. Shah", "designation": "Project manager",
                           "date": "01/10/2026"},
        "counterparty_name": "Reliance Industries Ltd (Jamnagar)",
    }


def _a_challan(boq_id: str, cid: str = "dc-1", ref: str = "54") -> str:
    """
    One delivery challan **with rows on it**, so the sweep has a document.

    `dispatch_to` and `po_no` are deliberately left blank: those cells are
    exactly where the register and the document fall back to the house em-dash,
    which is the branch this file exists to check. `_a_draft_po` leaves
    `vendor_name` blank for the same reason.

    `cid` / `ref` are parameters from 4 October 2026, for the second, UNBILLED
    challan the RA-from-challan states need; the defaults are the old values.
    """
    line = next(li for li in STORE["boqs"][boq_id]["line_items"]
                if not li["is_header"] and li["total_qty"] > 0)
    STORE.setdefault("delivery_challans", {})[cid] = {
        "id": cid, "ref": ref, "date": "2026-08-16",
        "boq_id": boq_id, "boq_ref": "SF/BOQ/26-27/0001", "boq_rev_no": 0,
        "project_name": "Sify Bangalore", "site_location": "",
        "account_name": "Prudent Teqtis Pvt Ltd",
        "consignee_id": "", "consignee_source": "typed",
        "consignee_name": "Samruddhi Fire", "consignee_addr": "",
        "consignee_phone": "",
        "dispatch_mode": "Transport", "dispatch_to": "",
        "po_no": "", "po_date": "", "notes": "",
        "items": [{"line_id": line["line_id"], "is_header": False,
                   "item_no": line["item_no"],
                   "description": line["description"],
                   "unit": line["unit"], "qty": float(line["total_qty"])}],
        "company_branch": "", "auth_signatory": "",
    }
    return cid


def _a_draft_po(boq_id: str) -> str:
    """
    One draft PO **with rows on it**, so the sweep has a document to look at.

    ⚠ This fixture used to write `"items": []`. The whole contract of this file
    is that every route renders a *populated* page — "an empty list page renders
    no rows, and a row is exactly where a fallback entity appears" — so an empty
    draft PO let `/po/view` and `/po/print` pass over the branch this sweep
    exists to check. `vendor_name` is deliberately blank on one of the two
    documents' cells for the same reason `_a_receipt` leaves `instrument_ref`
    blank: that cell is where the register falls back to the house em-dash.
    """
    pid = "po-draft-1"
    line = next(li for li in STORE["boqs"][boq_id]["line_items"]
                if not li["is_header"] and li["total_qty"] > 0)
    STORE.setdefault("purchase_orders", {})[pid] = {
        "id": pid, "ref": "SF/DPO/0001",
        "boq_id": boq_id, "boq_ref": "SF/BOQ/26-27/0001", "boq_rev_no": 0,
        "project_name": "Sify Bangalore", "site_location": "",
        "account_name": "Prudent Teqtis Pvt Ltd",
        "date": "2026-08-15",
        "vendor_id": "", "vendor_name": "", "vendor_source": "typed",
        "to": "", "vendor_gstin": "",
        "delivery_to": "", "notes": "",
        "items": [{"line_id": line["line_id"], "is_header": False,
                   "item_no": line["item_no"],
                   "description": line["description"],
                   "unit": line["unit"], "qty": float(line["total_qty"]),
                   "pcs": ""}],
        "company_branch": "", "auth_signatory": "",
    }
    return pid

def _a_quotation() -> str:
    """A minimal but well-formed quotation — enough to raise a PI against."""
    import uuid
    qid = str(uuid.uuid4())
    q = {
        "id": qid, "ref": "QT-9001", "date": "2026-08-04",
        "account_name": "Test Contractor Pvt Ltd", "contact_person": "",
        "to": "Test Contractor Pvt Ltd\nMumbai", "bill_gstin": "",
        "bill_state": "Maharashtra", "ship_same": "on",
        "line_items": [{"type": "item", "name": "MS pipe", "part_no": "P-1",
                        "hsn": "73063090", "qty": 10.0, "unit": "Mtrs",
                        "price": 1000.0, "total": 10000.0, "depth": 0}],
        "subtotal": 10000.0, "tax_type": "exempt", "tax_info": {"total": 0.0},
        "grand_total": 10000.0, "total_qty": 10.0,
    }
    P.ensure_fields(q)
    STORE["quotations"][qid] = q
    return qid


def _an_ra_bill(boq_id: str, ra_no: int = 1, rid: str = "r1-supply",
                ref: str = "SF/RA/26-27/0001", status: str = "draft",
                approval_status: str = "approved", leg: str = "supply") -> str:
    """One claim against the demo BOQ, so /ra/view and /boq/view have a bill."""
    li = next(li for li in STORE["boqs"][boq_id]["line_items"]
              if not li["is_header"] and li["total_qty"] > 0)
    claims = [ra.build_claim(li, 1.0, li["supply_rate"], 0.0, li["supply_rate"])]
    subtotal, drows, dtotal, net = ra.bill_totals(claims, [])
    STORE["ra_bills"][rid] = {
        "id": rid, "ref": ref, "fy": "26-27",
        "date": "2026-08-06", "boq_id": boq_id, "boq_ref": "SF/BOQ/26-27/0001",
        "boq_rev_no": 0, "ra_no": ra_no, "leg": leg, "claims": claims,
        "claim_subtotal": subtotal, "deductions": drows,
        "deduction_total": dtotal, "net_payable": net,
        "status": status, "issued_on": "", "cancelled_on": "",
        "cancel_reason": "", "notes": "",
        # ⚠ CC-2 B6 and B7 pull this fixture in OPPOSITE directions, which is
        #   why the state is a parameter rather than a constant.
        #
        #   B7: `/ra/print/<id>` refuses a bill that has not completed its
        #   ladder, so the printed sheet needs an APPROVED bill or the sweep
        #   walks a redirect, which carries no markup to check.
        #
        #   B6: `/approval/approve/ra/<id>` refuses a bill that is already
        #   approved — there is nothing left to approve — so the approval pages
        #   need a PENDING one.
        #
        #   So the fixture builds two bills and the routes are pointed at the
        #   one each of them is about. Both refusals are correct and both are
        #   asserted directly in tests/test_approval.py and
        #   tests/test_approval_b7.py.
        "approval_status": approval_status,
    }
    return rid


def _a_receipt(ra_id: str, boq_id: str) -> str:
    """
    One payment against that bill, so /receipt/edit and /receipt/delete render.

    `instrument_ref` is deliberately blank: that cell is exactly where the
    receipts table falls back to the house em-dash, so a fixture that filled it
    would let the sweep pass over the branch this file exists to check.
    """
    rcid = "rc1"
    STORE["receipts"][rcid] = {
        "id": rcid, "ref": "SF/RCPT/26-27/0001", "fy": "26-27",
        "date": "2026-08-07", "ra_id": ra_id, "ra_ref": "SF/RA/26-27/0001",
        "ra_no": 1, "leg": "supply", "boq_id": boq_id,
        "boq_ref": "SF/BOQ/26-27/0001", "project_name": "Sify",
        "account_name": "Test Contractor Pvt Ltd", "amount": 1000.0,
        "mode": "neft", "instrument_ref": "", "instrument_date": "",
        "notes": "",
    }
    return rcid


def _urls(populated):
    """Every GET rule in the app, with its parameters filled in."""
    import app as app_module

    ids = populated["ids"]
    urls, uncovered = [], []
    for rule in sorted(app_module.app.url_map.iter_rules(), key=lambda r: r.rule):
        if "GET" not in rule.methods or rule.rule in SKIP:
            continue
        if not rule.arguments:
            # /ra/create and /po/create are parameterless forms that still need a query
            # string; without it there is no schedule to claim/draft against.
            if rule.rule == "/ra/create":
                urls.append(rule.rule + f"?boq={DD.BOQ_META['id']}&leg=supply")
            elif rule.rule in ("/po/create", "/dc/create",
                               "/measurement/create",
                               # 28 Oct 2026 (§0 fifty-eighth block, item 6) —
                               # RA · Supply & Installation, raised from a
                               # schedule exactly as the three above it are.
                               "/raboth/create"):
                urls.append(rule.rule + f"?boq={DD.BOQ_META['id']}")
            else:
                urls.append(rule.rule)
        elif rule.rule in ids:
            placeholder = rule.rule[rule.rule.index("<"):rule.rule.rindex(">") + 1]
            urls.append(rule.rule.replace(placeholder, ids[rule.rule]))
        else:
            uncovered.append(rule.rule)

    assert not uncovered, (
        f"these routes take an id and are neither exercised nor in SKIP: "
        f"{uncovered}. Add an id to the `populated` fixture, or a reason to "
        f"SKIP — a route that renders nowhere here is a route this check "
        f"cannot protect.")
    return urls + populated["extra"]


# ═══ CLASS: an HTML entity escaped by the thing meant to escape user text ══

def test_no_page_prints_an_escaped_entity(populated, client):
    """
    `esc('&mdash;')` is `&amp;mdash;`, which the browser draws as the seven
    characters "&mdash;" instead of an em-dash. Fixed in spec.py at the HSN/SAC
    cell and at both "Measured In" cells; asserted here for every page, because
    the same one-character slip works anywhere the house dash is used.
    """
    for url in _urls(populated):
        r = client.get(url)
        assert r.status_code == 200, f"{url} did not render"
        body = r.get_data(as_text=True)
        assert BROKEN not in body, (
            f"{url} printed a literal '&mdash;': an entity was passed INTO "
            f"esc(). Write it as esc(value or '') or '&mdash;' — fallback "
            f"outside the escaper, as at spec.py:998.")


def test_the_swept_pages_really_do_use_the_fallback(populated, client):
    """
    The control. The assertion above is "something is NOT on the page", which
    passes just as well against a page that renders no rows at all — or against
    a repo where somebody replaced every `&mdash;` with a literal dash and left
    the test green over a convention it no longer guards.

    This proves the entity is genuinely being emitted, unescaped, on exactly
    the pages that carry the three fixed cells: the library list (HSN/SAC) and
    both spec views (Measured In, once per branch of the unsized `if`).
    """
    blank = populated["blank"]
    pages = ["/spec/"] + [f"/spec/view/{sid}" for sid in blank.values()]
    for url in pages:
        body = client.get(url).get_data(as_text=True)
        assert "&mdash;" in body, f"{url} emitted no fallback entity at all"
        assert BROKEN not in body
