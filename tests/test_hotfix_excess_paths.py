"""
12 AGAINST 10 ON EVERY PATH — the 26 November 2026 client call, item 1
(CLIENT_CHANGES.md §0 ninety-second block, prod hotfix).

*"If the BOQ has 10 and we took 12, billing for 12 should happen against the
same BOQ."*

One BOQ line is set to quantity 10 IN THE TEST STORE (never live data) and 12
is pushed through every path a quantity reaches from a schedule. Each path is
asserted twice: without a reason, and with one. The table in
`EXPECTED` is the ruling: every path that BILLS or DELIVERS takes 12 once a
reason is given; a path with no BOQ ceiling at all (the Proforma and the
Product Inquiry, which bill or order nothing against the schedule's quantity)
takes it either way, unchanged.
"""

import json

import pytest

import approval
import boq as BQ
import boqexcess as BX
import demo_data as DD
import measurement as MS
import settings as ST
from store import STORE

REASON = "Site took 12; joint record signed 26 Nov."


@pytest.fixture()
def ten(client):
    """The demo BOQ, nothing in front of it, one priced line at quantity 10."""
    for k in ("ra_bills", "merged_ras", "measurements", "delivery_challans",
              "receipts"):
        STORE.setdefault(k, {}).clear()
    client.get("/boq/")
    client.get("/settings/")
    BQ.ensure_demo_boq()
    bid = DD.BOQ_META["id"]
    boq = STORE["boqs"][bid]
    li = next(l for l in boq["line_items"]
              if not l["is_header"] and float(l.get("supply_rate") or 0) > 0
              and float(l.get("install_rate") or 0) > 0)
    was = li["total_qty"]
    li["total_qty"] = 10.0
    yield {"bid": bid, "li": li}
    li["total_qty"] = was
    for k in ("ra_bills", "merged_ras", "measurements", "delivery_challans",
              "receipts"):
        STORE.setdefault(k, {}).clear()


def _dc_record(bid, li, qty, cid="dc-twelve", **extra):
    STORE["delivery_challans"][cid] = dict({
        "id": cid, "ref": "91", "date": "2026-11-20", "boq_id": bid,
        "boq_ref": STORE["boqs"][bid].get("ref", ""), "boq_rev_no": 0,
        "project_name": "P", "site_location": "", "account_name": "A",
        "consignee_id": "", "consignee_source": "typed",
        "consignee_name": "Samruddhi Fire", "consignee_addr": "",
        "consignee_phone": "", "dispatch_mode": "Transport", "dispatch_to": "",
        "po_no": "", "po_date": "", "notes": "",
        "items": [{"line_id": li["line_id"], "is_header": False,
                   "item_no": li["item_no"], "description": li["description"],
                   "unit": li["unit"], "qty": float(qty)}],
        "company_branch": "", "auth_signatory": ""}, **extra)
    return cid


def _ms_record(bid, li, qty, mid="ms-twelve", **extra):
    STORE["measurements"][mid] = dict({
        "id": mid, "ref": "SF/MS/26-27/0091", "fy": "26-27", "date": "2026-11-20",
        "boq_id": bid, "boq_ref": STORE["boqs"][bid].get("ref", ""),
        "boq_rev_no": 0, "created_by": "somebody-else",
        "items": [{"line_id": li["line_id"], "is_header": False,
                   "item_no": li["item_no"], "description": li["description"],
                   "unit": li["unit"], "qty": float(qty),
                   "boq_qty": float(li["total_qty"])}],
        "grid_model": MS.GRID_MODEL_JOINT,
        "grid_columns": [dict(c) for c in ST.DEFAULT_MEASUREMENT_COLUMNS],
        "grid_rows": [], "approval_status": approval.APPROVED}, **extra)
    return mid


def _ra(client, bid, li, leg, qty, dc=None, ms=None, reason=None):
    rate = li["supply_rate"] if leg == "supply" else li["install_rate"]
    data = {"date": "2026-11-26",
            "ra_json": json.dumps({"lines": [{"line_id": li["line_id"],
                                              "qty": str(qty), "rate": str(rate)}]})}
    if dc:
        data["dc"] = list(dc)
    if ms:
        data["ms"] = ms
    if reason is not None:
        data[BX.REASON_FIELD] = reason
    before = set(STORE["ra_bills"])
    r = client.post(f"/ra/create?boq={bid}&leg={leg}", data=data)
    new = set(STORE["ra_bills"]) - before
    return r, (STORE["ra_bills"][new.pop()] if new else None)


# ── each path: (response, saved record or None) ─────────────────────────────

def path_dc_from_boq(client, t, reason):
    data = {"date": "2026-11-26", "dispatch_mode": "Transport", "dispatch_to": "",
            "consignee_name": "Samruddhi Fire", "consignee_addr": "Site",
            "consignee_phone": "", "po_no": "", "po_date": "", "notes": "",
            "dc_json": json.dumps({"lines": [{"line_id": t["li"]["line_id"],
                                              "qty": "12"}]})}
    if reason is not None:
        data[BX.REASON_FIELD] = reason
    before = set(STORE["delivery_challans"])
    r = client.post(f"/dc/create?boq={t['bid']}", data=data)
    new = set(STORE["delivery_challans"]) - before
    return r, (STORE["delivery_challans"][new.pop()] if new else None)


def path_measurement(client, t, reason):
    data = {"date": "2026-11-26", "location": "Block A", "measured_by": "R. Kadam",
            "witnessed_by": "", "notes": "",
            "ms_json": json.dumps({"lines": [{"line_id": t["li"]["line_id"],
                                              "qty": "12"}]})}
    if reason is not None:
        data[BX.REASON_FIELD] = reason
    before = set(STORE["measurements"])
    r = client.post(f"/measurement/create?boq={t['bid']}", data=data)
    new = set(STORE["measurements"]) - before
    return r, (STORE["measurements"][new.pop()] if new else None)


def path_ra_from_dc(client, t, reason):
    cid = _dc_record(t["bid"], t["li"], 12)
    return _ra(client, t["bid"], t["li"], "supply", 12, dc=[cid], reason=reason)


def path_ra_from_measurement(client, t, reason):
    _dc_record(t["bid"], t["li"], 1, cid="dc-c1")        # C1 for the chain
    mid = _ms_record(t["bid"], t["li"], 12)
    return _ra(client, t["bid"], t["li"], "installation", 12, ms=mid, reason=reason)


def path_ra_direct(client, t, reason):
    _dc_record(t["bid"], t["li"], 1, cid="dc-c1")        # C1: a challan exists
    return _ra(client, t["bid"], t["li"], "supply", 12, reason=reason)


def path_raboth(client, t, reason):
    _dc_record(t["bid"], t["li"], 1, cid="dc-c1")
    _ms_record(t["bid"], t["li"], 12)
    lid = t["li"]["line_id"]
    data = {"boq": t["bid"], "date": "2026-11-26",
            f"supply_qty_{lid}": "12", f"supply_rate_{lid}": str(t["li"]["supply_rate"]),
            f"installation_qty_{lid}": "1",
            f"installation_rate_{lid}": str(t["li"]["install_rate"])}
    if reason is not None:
        data[BX.REASON_FIELD] = reason
    before = set(STORE["ra_bills"])
    r = client.post(f"/raboth/create?boq={t['bid']}", data=data)
    new = [STORE["ra_bills"][i] for i in set(STORE["ra_bills"]) - before]
    sup = next((b for b in new if b["leg"] == "supply"), None)
    return r, sup


def path_ti_from_boq(client, t, reason):
    data = {"date": "2026-11-26", "place_of_supply": "Karnataka",
            "advance_received": "0", "leg": "supply", "tax_type": "cgst_sgst",
            "ti_json": json.dumps({"lines": [{"line_id": t["li"]["line_id"],
                                              "qty": "12"}]})}
    if reason is not None:
        data[BX.REASON_FIELD] = reason
    before = set(STORE["invoices"])
    r = client.post(f"/invoice/from-boq/{t['bid']}", data=data)
    new = set(STORE["invoices"]) - before
    return r, (STORE["invoices"][new.pop()] if new else None)


def path_pi_from_boq(client, t, reason):
    data = {"date": "2026-11-26", "advance_pct": "100", "validity_days": "15",
            "leg": "supply", "tax_type": "cgst_sgst",
            "pi_json": json.dumps({"lines": [{"line_id": t["li"]["line_id"],
                                              "qty": "12"}]})}
    if reason is not None:
        data[BX.REASON_FIELD] = reason
    before = set(STORE["proformas"])
    r = client.post(f"/proforma/from-boq/{t['bid']}", data=data)
    new = set(STORE["proformas"]) - before
    return r, (STORE["proformas"][new.pop()] if new else None)


def path_inquiry_from_boq(client, t, reason):
    import address
    address.ensure_demo_addresses()
    vendor = next((a["id"] for a in STORE["addresses"].values()
                   if "vendor" in str(a.get("type") or a.get("kind") or "").lower()),
                  next(iter(STORE["addresses"])))
    data = {"date": "2026-11-26", "vendor_id": vendor, "notes": "",
            "po_json": json.dumps({"lines": [{"line_id": t["li"]["line_id"],
                                              "qty": "12", "pcs": ""}]})}
    before = set(STORE.setdefault("purchase_orders", {}))
    r = client.post(f"/po/create?boq={t['bid']}", data=data)
    new = set(STORE["purchase_orders"]) - before
    rec = STORE["purchase_orders"][new.pop()] if new else None
    return r, rec


def path_dc_from_po(client, t, reason):
    import address
    from tests.test_boq_to_po import VENDOR_ID
    from werkzeug.datastructures import MultiDict
    address.ensure_demo_addresses()
    STORE["purchases"].clear()
    r = client.post(f"/purchase/from-boq/{t['bid']}", data={
        "date": "2026-11-20", "vendor_id": VENDOR_ID, "status": "Issued",
        "tax_type": "exempt", "cgst_rate": "9", "igst_rate": "18",
        "po_json": json.dumps({"lines": [{"line_id": t["li"]["line_id"],
                                          "qty": "10", "rate": "100"}]})})
    assert r.status_code == 302, r.get_data(as_text=True)[:600]
    po = next(iter(STORE["purchases"].values()))
    md = [("date", "2026-11-26"), ("dispatch_mode", "Transport"), ("dispatch_to", ""),
          ("consignee_name", "Samruddhi Fire"), ("consignee_addr", "Site"),
          ("consignee_phone", ""), ("po_no", ""), ("po_date", ""), ("notes", ""),
          ("pl_present", "1"), ("xi_present", "1")]
    key = f"L:{t['li']['line_id']}"
    md += [("pl_key", key), ("pl_qty", "12"), ("pl_on", key)]
    if reason is not None:
        md.append((BX.REASON_FIELD, reason))
    before = set(STORE["delivery_challans"])
    r = client.post(f"/dc/create?po={po['id']}", data=MultiDict(md))
    new = set(STORE["delivery_challans"]) - before
    STORE["purchases"].clear()
    return r, (STORE["delivery_challans"][new.pop()] if new else None)


PATHS = {
    "DC from BOQ": path_dc_from_boq,
    "DC from PO": path_dc_from_po,
    "Measurement sheet": path_measurement,
    "RA from DC": path_ra_from_dc,
    "RA from measurement": path_ra_from_measurement,
    "RA direct from BOQ": path_ra_direct,
    "RA Supply & Installation (raboth)": path_raboth,
    "TI from BOQ": path_ti_from_boq,
    "PI from BOQ": path_pi_from_boq,
    "Product Inquiry from BOQ": path_inquiry_from_boq,
}


# The diagnosis, run on e1ac14f BEFORE this change (status, saved?) and the
# ruling AFTER it. "refused" = 200 with nothing saved; "saved" = 302.
#
#   path                               before: no reason / reason   after: no reason / reason
#   DC from BOQ                        saved   / saved               refused / saved
#   DC from PO                         saved   / saved               refused / saved
#   Measurement sheet                  refused / refused (HARD)      refused / saved
#   RA from DC                         refused / saved               refused / saved
#   RA from measurement                saved   / saved  (SILENT)     refused / saved
#   RA direct from BOQ                 refused / saved               refused / saved
#   RA Supply & Installation (raboth)  refused / saved               refused / saved
#   TI from BOQ                        refused / saved               refused / saved
#   PI from BOQ                        saved   / saved               saved   / saved  (no BOQ ceiling; unchanged)
#   Product Inquiry from BOQ           saved   / saved               saved   / saved  (buy side; unchanged)
NEEDS_REASON = {"DC from BOQ", "DC from PO", "Measurement sheet", "RA from DC",
                "RA from measurement", "RA direct from BOQ",
                "RA Supply & Installation (raboth)", "TI from BOQ"}


@pytest.mark.parametrize("name", list(PATHS))
def test_twelve_against_ten_without_a_reason(client, ten, name):
    r, rec = PATHS[name](client, ten, None)
    if name in NEEDS_REASON:
        assert r.status_code == 200 and rec is None, f"{name}: saved with no reason"
        assert 'class="boq-excess-warn' in r.get_data(as_text=True), \
            f"{name}: the amber box is not drawn"
    else:
        assert r.status_code == 302 and rec is not None, f"{name}: newly blocked"


@pytest.mark.parametrize("name", list(PATHS))
def test_twelve_against_ten_with_a_reason(client, ten, name):
    r, rec = PATHS[name](client, ten, REASON)
    assert r.status_code == 302 and rec is not None, \
        f"{name}: {r.get_data(as_text=True)[:400]}"
    qtys = [float(x.get("qty") or 0) for x in
            (rec.get("claims") or rec.get("items") or rec.get("line_items") or [])
            if not x.get("is_header") and x.get("line_id") == ten["li"]["line_id"]]
    assert 12.0 in qtys, f"{name}: the 12 did not reach the record ({qtys})"
    if name in NEEDS_REASON:
        [row] = rec[BX.LINES_KEY]
        assert (row["line_id"], row["boq_qty"], row["cumulative_after"], row["excess"]) \
            == (ten["li"]["line_id"], 10.0, 12.0, 2.0)
        assert rec[BX.REASON_KEY] == REASON


def test_a_document_within_the_boq_carries_no_new_key(client, ten):
    ten["li"]["total_qty"] = 20.0
    for name in ("DC from BOQ", "Measurement sheet"):
        r, rec = PATHS[name](client, ten, REASON)
        assert r.status_code == 302
        assert BX.LINES_KEY not in rec and BX.REASON_KEY not in rec, name


def test_the_dc_and_sheet_bands_are_screen_only_and_prints_unchanged(client, ten):
    _r, dc = PATHS["DC from BOQ"](client, ten, REASON)
    view = client.get(f"/dc/view/{dc['id']}").get_data(as_text=True)
    assert "Dispatched above BOQ" in view and REASON in view
    pr = client.get(f"/dc/print/{dc['id']}").get_data(as_text=True)
    lines, why = dc.pop(BX.LINES_KEY), dc.pop(BX.REASON_KEY)
    assert client.get(f"/dc/print/{dc['id']}").get_data(as_text=True) == pr
    dc[BX.LINES_KEY], dc[BX.REASON_KEY] = lines, why
    assert REASON not in pr
    _r, ms = PATHS["Measurement sheet"](client, ten, REASON)
    view = client.get(f"/measurement/view/{ms['id']}").get_data(as_text=True)
    assert "Measured above BOQ" in view and REASON in view
    pr = client.get(f"/measurement/print/{ms['id']}").get_data(as_text=True)
    lines, why = ms.pop(BX.LINES_KEY), ms.pop(BX.REASON_KEY)
    assert client.get(f"/measurement/print/{ms['id']}").get_data(as_text=True) == pr
    assert REASON not in pr


def test_a_line_not_in_the_schedule_is_still_refused_on_a_sheet(client, ten):
    data = {"date": "2026-11-26", "location": "A", "measured_by": "R", "witnessed_by": "",
            "notes": "", BX.REASON_FIELD: REASON,
            "ms_json": json.dumps({"lines": [{"line_id": "ffffffffffff", "qty": "1"}]})}
    r = client.post(f"/measurement/create?boq={ten['bid']}", data=data)
    assert r.status_code == 200 and not STORE["measurements"]


def test_the_installation_claim_is_still_capped_at_the_measured_quantity(client, ten):
    _dc_record(ten["bid"], ten["li"], 1, cid="dc-c1")
    mid = _ms_record(ten["bid"], ten["li"], 12)
    r, bill = _ra(client, ten["bid"], ten["li"], "installation", 13, ms=mid, reason=REASON)
    assert r.status_code == 200 and bill is None, "13 against a sheet of 12 must refuse"


def test_ra_from_an_excess_dc_prefills_the_reason_editable_and_still_required(client, ten):
    cid = _dc_record(ten["bid"], ten["li"], 12, excess_lines=[{"line_id": ten["li"]["line_id"]}],
                     excess_reason="Twelve went to site")
    html = client.get(f"/ra/create?boq={ten['bid']}&leg=supply&dc={cid}").get_data(as_text=True)
    box = html.split(f'name="{BX.REASON_FIELD}"', 1)[1].split("</textarea>", 1)[0]
    assert "Twelve went to site" in box
    # Still required: a POST that blanks it is refused.
    r, bill = _ra(client, ten["bid"], ten["li"], "supply", 12, dc=[cid], reason="")
    assert r.status_code == 200 and bill is None
    r, bill = _ra(client, ten["bid"], ten["li"], "supply", 12, dc=[cid],
                  reason="Twelve went to site")
    assert r.status_code == 302 and bill[BX.REASON_KEY] == "Twelve went to site"


def test_ra_from_an_excess_sheet_prefills_the_reason(client, ten):
    _dc_record(ten["bid"], ten["li"], 1, cid="dc-c1")
    mid = _ms_record(ten["bid"], ten["li"], 12, excess_reason="Measured 12 jointly")
    html = client.get(f"/ra/create?boq={ten['bid']}&leg=installation&ms={mid}").get_data(as_text=True)
    box = html.split(f'name="{BX.REASON_FIELD}"', 1)[1].split("</textarea>", 1)[0]
    assert "Measured 12 jointly" in box


def test_progress_above_one_hundred_percent_reads_honestly(client, ten):
    import dashboard
    _dc_record(ten["bid"], ten["li"], 1, cid="dc-c1")
    r, bill = _ra(client, ten["bid"], ten["li"], "supply", 12, reason=REASON)
    assert r.status_code == 302
    # The claim's own balance is 2 BELOW zero on screen, not clipped to 0.
    view = client.get(f"/ra/view/{bill['id']}").get_data(as_text=True)
    assert ">-2<" in view.replace(" ", "")
    # The dashboard's progress row at 120%: the figure reads 120%, the bar
    # stops at its track and turns amber, and the note says so.
    with client.application.test_request_context("/"):
        import auth
        with client.session_transaction() as sess:
            uid = sess.get(auth.SESSION_KEY)
        from flask import session
        session[auth.SESSION_KEY] = uid
        html = dashboard._progress_html({"proj_progress": [
            {"pid": "", "name": "Over", "pct": 120.0, "claimed": 12.0,
             "approved": 10.0, "last": "", "boq_id": ten["bid"]}]})
    assert "120% claimed (above BOQ)" in html
    assert "width:100.0%;background:#d97706" in html
    assert client.get("/").status_code == 200
