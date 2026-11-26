"""
tests/test_hotfix_ti_list.py — every tax invoice visible (prod hotfix,
26 November 2026, CLIENT_CHANGES.md §0 ninety-second block, client call item
3): "Tax invoices made against RA bills are not visible anywhere: not in the
project, not in the RA bill, not on the dashboard."

`tilist.py` lists every tax invoice from every source exactly once; a
cancelled one is struck through and left out of the totals; the project page,
`/ra/view` and the dashboard show them.
"""

import pytest

import ra
from store import STORE
from test_receipts import (  # noqa: F401  (fixtures are used by pytest)
    seeded, big_line, claim_for, make_bill)


def _gross(rid):
    return float(STORE["ra_bills"][rid]["grand_total"])


# ── Fix 3: every tax invoice, once ─────────────────────────────────────────

@pytest.fixture()
def ti_world(client, seeded, monkeypatch):
    import tilist
    monkeypatch.setitem(STORE, "projects", dict(STORE.get("projects") or {}))
    STORE["projects"]["p-ti"] = {"id": "p-ti", "name": "TI Project"}
    monkeypatch.setitem(STORE["boqs"], seeded, dict(STORE["boqs"][seeded], project_id="p-ti"))
    monkeypatch.setitem(STORE, "invoices", {})
    monkeypatch.setitem(STORE, "merged_ras", {})
    li = big_line(seeded)
    rid1 = make_bill(seeded, 1, claims=[claim_for(li, 5.0)], tax_invoice_ref="SF/26-27/101")
    rid2 = make_bill(seeded, 2, claims=[claim_for(li, 1.0)], tax_invoice_ref="SF/26-27/102",
                     status="cancelled")
    leg_s = make_bill(seeded, 3, claims=[claim_for(li, 1.0)], tax_invoice_ref=ra.NO_TAX_INVOICE)
    leg_i = make_bill(seeded, 3, leg="installation", claims=[], tax_invoice_ref=ra.NO_TAX_INVOICE)
    STORE["merged_ras"]["m1"] = {
        "id": "m1", "ref": "SF/MRA/1", "tax_invoice_ref": "SF/MI/26-27/0001",
        "date": "2026-11-20", "supply_ra_id": leg_s, "installation_ra_id": leg_i,
        "supply_ra_no": 3, "installation_ra_no": 3, "boq_id": seeded,
        "account_name": "Contractor", "net_payable": 100.0, "tax_amount": 18.0,
        "grand_total": 118.0, "status": "live"}
    STORE["invoices"]["ti-boq"] = {
        "id": "ti-boq", "ref": "SF/26-27/200", "date": "2026-11-21", "boq_id": seeded,
        "boq_ref": "SF/BOQ/26-27/0001", "account_name": "Contractor",
        "subtotal": 1000.0, "tax_info": {"total": 180.0}, "grand_total": 1180.0}
    STORE["invoices"]["ti-pi"] = {
        "id": "ti-pi", "ref": "SF/26-27/201", "date": "2026-11-22", "proforma_id": "pi1",
        "proforma_ref": "SF/PI/1", "project_id": "p-ti", "account_name": "Contractor",
        "subtotal": 500.0, "tax_info": {"total": 90.0}, "grand_total": 590.0,
        "status": "cancelled"}
    return tilist, rid1, rid2, leg_s


def test_every_source_appears_exactly_once(ti_world):
    tilist, rid1, rid2, leg_s = ti_world
    rows = tilist.rows("p-ti")
    refs = sorted(r["ref"] for r in rows)
    assert refs == sorted(["SF/26-27/101", "SF/26-27/102", "SF/MI/26-27/0001",
                           "SF/26-27/200", "SF/26-27/201"])
    assert not any(r["ref"] == ra.NO_TAX_INVOICE for r in rows)
    t = tilist.totals(rows)
    # Cancelled RA2 and the cancelled PI tax invoice are left out of the totals.
    assert t["count"] == 3
    assert t["grand_total"] == round(_gross(rid1) + 118.0 + 1180.0, 2)


def test_the_project_page_and_the_list_show_them(client, ti_world):
    html = client.get("/projects/view/p-ti").get_data(as_text=True)
    assert "Tax invoices from every source (3 issued" in html
    # Below the old invoice-only panel, outside the P&L panel's span.
    assert html.index("<!-- Tax Invoices Panel -->") < html.index("Tax invoices from every source")
    assert "<s>SF/26-27/102</s>" in html                # struck through
    for ref in ("SF/26-27/101", "SF/MI/26-27/0001", "SF/26-27/200"):
        assert ref in html
    assert "/tax-invoices/?project=p-ti" in html
    page = client.get("/tax-invoices/?project=p-ti")
    assert page.status_code == 200 and "SF/26-27/200" in page.get_data(as_text=True)


def test_the_ra_view_shows_its_tax_invoice_and_its_merged_one(client, ti_world):
    _tilist, rid1, _rid2, leg_s = ti_world
    v1 = client.get(f"/ra/view/{rid1}").get_data(as_text=True)
    assert "SF/26-27/101" in v1 and f"/ra/print/{rid1}" in v1
    v3 = client.get(f"/ra/view/{leg_s}").get_data(as_text=True)
    assert "SF/MI/26-27/0001" in v3 and "/merged/print/m1" in v3


def test_the_dashboard_card(client, ti_world, monkeypatch):
    import tilist
    from datetime import date

    class _D(date):
        @classmethod
        def today(cls):
            return date(2026, 11, 26)
    monkeypatch.setattr(tilist, "_date", _D)
    html = client.get("/").get_data(as_text=True)
    assert "Tax invoices this month" in html
    assert "SF/26-27/200" in html and "/tax-invoices/" in html


def test_a_reader_without_the_permissions_sees_no_panel(client, ti_world, monkeypatch):
    import auth
    import tilist
    monkeypatch.setattr(auth, "has_perm", lambda p: False)
    assert tilist.project_panel({"id": "p-ti"}) == ""
    assert tilist.account_panel({"id": "p-ti"}) == ""
    assert tilist.dashboard_card() == ""
