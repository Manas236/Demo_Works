"""
tests/test_hotfix_running_account.py — the BOQ running account (prod
hotfix, 26 November 2026, CLIENT_CHANGES.md §0 ninety-second block). The
tax-invoice list is tests/test_hotfix_ti_list.py.

The client call, items 2 and 3 (accounts staff, Marathi, translated):

  2. "Against an RA we only get the option 'party paid against this RA'. We
     get payments that are extra, less, more. If excess shows in minus that's
     fine, but it must get added into the next bill. It doesn't."
  3. "Tax invoices made against RA bills are not visible anywhere: not in the
     project, not in the RA bill, not on the dashboard."

Every figure below is DERIVED by `ra.account_of()`. The one figure frozen is
a new bill's `prev_balance`, snapshotted at create and marked
`balance_model: "boq_account"`; an issued bill never moves, and a bill
without the mark prints exactly as it did.
"""

import json

import pytest

import ra
from store import STORE
from test_receipts import (  # noqa: F401  (fixtures are used by pytest)
    seeded, big_line, claim_for, make_bill, make_receipt, _revise)


def _gross(rid):
    return float(STORE["ra_bills"][rid]["grand_total"])


def _raise_ra2(client, boq_id, li, qty="5", date="2026-09-01"):
    r = client.post(f"/ra/create?boq={boq_id}&leg=supply", data={
        "date": date,
        "ra_json": json.dumps({"lines": [
            {"line_id": li["line_id"], "qty": qty, "rate": str(li["supply_rate"])}]}),
    })
    assert r.status_code == 302, r.get_data(as_text=True)[:2000]
    return max(STORE["ra_bills"].values(), key=lambda b: int(b["ra_no"]))


def _pay(client, boq_id, amount, ra_tag="", **extra):
    data = {"date": "2026-08-20", "amount": str(amount), "mode": "neft",
            "instrument_ref": "UTR77", "instrument_date": "2026-08-20",
            "notes": "", "type": extra.pop("type", "against_bills"),
            "ra_tag": ra_tag}
    data.update({k: str(v) for k, v in extra.items()})
    return client.post(f"/receipt/new?boq={boq_id}", data=data)


def _print(client, rid):
    r = client.get(f"/ra/print/{rid}")
    assert r.status_code == 200, r.headers.get("Location")
    return r.get_data(as_text=True)


# ── The account ─────────────────────────────────────────────────────────────

def test_exact_pay_settles_the_account_and_the_next_bill_prints_nothing(client, seeded):
    li = big_line(seeded)
    rid1 = make_bill(seeded, 1, claims=[claim_for(li, 5.0)])
    assert _pay(client, seeded, _gross(rid1)).status_code == 302
    acct = ra.account_of(seeded)
    assert acct["outstanding"] == 0.0 and ra.balance_label(0.0) == "Settled"

    bill2 = _raise_ra2(client, seeded, li)
    assert bill2["balance_model"] == "boq_account"
    assert bill2["prev_balance"] == 0.0
    html = _print(client, bill2["id"])
    assert "Net receivable" not in html
    assert "excess received earlier" not in html


def test_short_pay_with_tds_and_retention_is_fully_credited(client, seeded):
    li = big_line(seeded)
    rid1 = make_bill(seeded, 1, claims=[claim_for(li, 5.0)])
    g = _gross(rid1)
    r = _pay(client, seeded, round(g - 500, 2), ra_tag=rid1, tds="300", retention_held="200")
    assert r.status_code == 302
    rec = next(iter(STORE["receipts"].values()))
    assert rec["boq_id"] == seeded and rec["ra_id"] == rid1
    assert rec["tds"] == 300.0 and rec["retention_held"] == 200.0
    acct = ra.account_of(seeded)
    assert acct["credited"] == round(g, 2)
    assert acct["outstanding"] == 0.0
    assert acct["retention_receivable"] == 200.0
    # The tagged bill's own balance takes the deductions off too.
    assert ra.outstanding_of(STORE["ra_bills"][rid1]) == 0.0


def test_overpay_carries_into_the_next_bill_as_excess_received_earlier(client, seeded):
    li = big_line(seeded)
    rid1 = make_bill(seeded, 1, claims=[claim_for(li, 5.0)])
    g1 = _gross(rid1)
    r = _pay(client, seeded, round(g1 + 5000, 2))
    assert r.status_code == 302
    assert "Excess" in r.headers["Location"].replace("+", " ")      # warns, never blocks
    assert ra.account_of(seeded)["outstanding"] == -5000.0
    assert ra.balance_label(-5000.0) == "Excess received"

    bill2 = _raise_ra2(client, seeded, li)
    assert bill2["prev_balance"] == -5000.0
    html = _print(client, bill2["id"])
    assert "Less: excess received earlier" in html
    assert "Net receivable" in html
    net = round(float(bill2["grand_total"]) - 5000.0, 2)
    assert f"{net:,.2f}" in html
    # The tax figures are this bill's alone: the memo never reaches them.
    assert bill2["grand_total"] == ra.compute_tax_totals(bill2["claims"], [])["grand_total"]
    # No em dash in the new printed text.
    memo = ra.account_memo_html(1000.0, -5000.0, "2026-09-01")
    assert "—" not in memo and "&mdash;" not in memo


def test_an_excess_larger_than_the_bill_is_named_as_carried_forward(client, seeded):
    li = big_line(seeded)
    rid1 = make_bill(seeded, 1, claims=[claim_for(li, 5.0)])
    _pay(client, seeded, round(_gross(rid1) + 10_000_000, 2))
    bill2 = _raise_ra2(client, seeded, li, qty="1")
    html = _print(client, bill2["id"])
    assert "Excess received, carried forward" in html


def test_an_advance_before_any_bill_reaches_the_first_bill(client, seeded):
    r = _pay(client, seeded, 10000, type="advance")
    assert r.status_code == 302
    rec = next(iter(STORE["receipts"].values()))
    assert rec["type"] == "advance" and rec["ra_id"] == ""
    assert ra.account_of(seeded)["outstanding"] == -10000.0
    li = big_line(seeded)
    bill1 = _raise_ra2(client, seeded, li)
    assert bill1["ra_no"] == 1 and bill1["prev_balance"] == -10000.0


def test_an_advance_cannot_be_tagged_to_a_bill(client, seeded):
    li = big_line(seeded)
    rid1 = make_bill(seeded, 1, claims=[claim_for(li, 5.0)])
    r = _pay(client, seeded, 1000, ra_tag=rid1, type="advance")
    assert r.status_code == 200 and not STORE["receipts"]


def test_a_retention_release_settles_retention_and_not_the_bills(client, seeded):
    li = big_line(seeded)
    rid1 = make_bill(seeded, 1, claims=[claim_for(li, 5.0)])
    g = _gross(rid1)
    _pay(client, seeded, round(g - 200, 2), retention_held="200")
    before = ra.account_of(seeded)
    assert before["retention_receivable"] == 200.0 and before["outstanding"] == 0.0
    assert _pay(client, seeded, 200, type="retention_release").status_code == 302
    after = ra.account_of(seeded)
    assert after["retention_receivable"] == 0.0
    assert after["outstanding"] == 0.0
    assert after["retention_released"] == 200.0


def test_other_deduction_needs_its_note(client, seeded):
    li = big_line(seeded)
    make_bill(seeded, 1, claims=[claim_for(li, 5.0)])
    r = _pay(client, seeded, 1000, other_deduction="50")
    assert r.status_code == 200 and not STORE["receipts"]
    assert "the note is required" in r.get_data(as_text=True)
    assert _pay(client, seeded, 1000, other_deduction="50",
                other_note="Water charges").status_code == 302


def test_a_cancelled_or_draft_bill_is_not_billed(client, seeded):
    li = big_line(seeded)
    rid1 = make_bill(seeded, 1, claims=[claim_for(li, 5.0)])
    make_bill(seeded, 2, claims=[claim_for(li, 2.0)], status="cancelled")
    make_bill(seeded, 3, claims=[claim_for(li, 2.0)], status="draft")
    assert ra.account_of(seeded)["billed"] == round(_gross(rid1), 2)


def test_the_account_is_the_whole_revision_chain(client, seeded):
    li = big_line(seeded)
    rid1 = make_bill(seeded, 1, claims=[claim_for(li, 5.0)])
    _pay(client, seeded, 1000)                       # on the original
    rev = _revise(seeded)
    assert ra.account_of(rev)["outstanding"] == round(_gross(rid1) - 1000, 2)
    bill2 = _raise_ra2(client, rev, li)
    assert bill2["prev_balance"] == round(_gross(rid1) - 1000, 2)


def test_a_boq_tax_invoice_is_billed_on_the_account(client, seeded):
    STORE.setdefault("invoices", {})["ti-acct"] = {
        "id": "ti-acct", "ref": "SF/26-27/900", "date": "2026-08-01",
        "boq_id": seeded, "grand_total": 1180.0, "status": "issued"}
    try:
        assert ra.account_of(seeded)["billed"] == 1180.0
        STORE["invoices"]["ti-acct"]["status"] = "cancelled"
        assert ra.account_of(seeded)["billed"] == 0.0
    finally:
        STORE["invoices"].pop("ti-acct", None)


# ── Immunity of issued bills; the draft's refresh ──────────────────────────

def test_an_issued_bill_never_moves_and_never_drifts(client, seeded):
    li = big_line(seeded)
    rid1 = make_bill(seeded, 1, claims=[claim_for(li, 5.0)])
    _pay(client, seeded, 1000)
    bill2 = _raise_ra2(client, seeded, li)
    ra.apply_issue(bill2, "2026-09-02")
    before = _print(client, bill2["id"])
    frozen = bill2["prev_balance"]
    _pay(client, seeded, 99999)
    assert bill2["prev_balance"] == frozen
    assert _print(client, bill2["id"]) == before
    assert ra.prev_balance_drift(bill2)[2] is False
    r = client.post(f"/ra/refresh-balance/{bill2['id']}")
    assert r.status_code == 302 and "Only a draft" in r.headers["Location"].replace("+", " ")
    assert bill2["prev_balance"] == frozen


def test_a_draft_refreshes_its_balance_and_the_edit_log_says_so(client, seeded):
    li = big_line(seeded)
    rid1 = make_bill(seeded, 1, claims=[claim_for(li, 5.0)])
    bill2 = _raise_ra2(client, seeded, li)
    assert bill2["prev_balance"] == round(_gross(rid1), 2)
    _pay(client, seeded, 1000)
    stored, live, drifted = ra.prev_balance_drift(bill2)
    assert drifted and live == round(_gross(rid1) - 1000, 2)
    view = client.get(f"/ra/view/{bill2['id']}").get_data(as_text=True)
    assert "Refresh balance" in view
    r = client.post(f"/ra/refresh-balance/{bill2['id']}")
    assert r.status_code == 302
    assert bill2["prev_balance"] == round(_gross(rid1) - 1000, 2)
    log = bill2.get("edit_log") or []
    assert log and log[-1]["field"] == "Previous balance (running account)"
    assert ra.prev_balance_drift(bill2)[2] is False


def test_a_bill_without_the_mark_prints_the_old_memo_exactly(client, seeded):
    """Every bill created before the block carries no `balance_model`, and
    takes the old branch: its wording, never "Net receivable"."""
    li = big_line(seeded)
    rid1 = make_bill(seeded, 1, claims=[claim_for(li, 5.0)])
    rid2 = make_bill(seeded, 2, claims=[claim_for(li, 2.0)],
                     prev_balance=1234.0, prev_balance_refs=["SF/RA/26-27/0001"])
    html = _print(client, rid2)
    assert "Previous Balance Outstanding" in html
    assert "Net receivable" not in html
    _pay(client, seeded, 50)                         # moves the live account
    assert _print(client, rid2) == html


def test_the_statement_of_account_lists_bills_and_receipts(client, seeded):
    li = big_line(seeded)
    rid1 = make_bill(seeded, 1, claims=[claim_for(li, 5.0)])
    _pay(client, seeded, round(_gross(rid1) + 700, 2), tds="10")
    html = client.get(f"/receipt/statement?boq={seeded}").get_data(as_text=True)
    assert STORE["ra_bills"][rid1]["ref"] in html
    assert "excess received" in html
    assert "Retention receivable" in html
    # Linked from the BOQ view and the RA view.
    assert f"/receipt/statement?boq={seeded}" in client.get(f"/boq/view/{seeded}").get_data(as_text=True)
    assert "/receipt/statement?boq=" in client.get(f"/ra/view/{rid1}").get_data(as_text=True)
    assert f"/receipt/new?boq={seeded}" in client.get(f"/boq/view/{seeded}").get_data(as_text=True)


# ── The migration ──────────────────────────────────────────────────────────

def test_the_migration_is_idempotent_and_keeps_every_balance(client, seeded):
    import importlib.util
    import pathlib
    spec = importlib.util.spec_from_file_location(
        "mig", pathlib.Path(__file__).resolve().parent.parent
        / "tools" / "migrate_receipts_boq_account.py")
    mig = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mig)

    li = big_line(seeded)
    rid1 = make_bill(seeded, 1, claims=[claim_for(li, 5.0)])
    rc = make_receipt(rid1, 700.0)
    STORE["receipts"][rc].pop("boq_id")             # an old record, no link
    STORE["receipts"][rc]["write_off"] = 25.0
    before = ra.outstanding_of(STORE["ra_bills"][rid1])

    changed = mig.migrate(STORE)
    assert changed == 1
    r = STORE["receipts"][rc]
    assert r["boq_id"] == seeded and r["type"] == "against_bills"
    assert r["ra_id"] == rid1 and r["amount"] == 700.0 and r["write_off"] == 25.0
    assert r["tds"] == 0.0 and r["retention_held"] == 0.0 and r["other_deduction"] == 0.0
    assert ra.outstanding_of(STORE["ra_bills"][rid1]) == before
    assert ra.account_of(seeded)["outstanding"] == before
    snap = json.dumps(STORE["receipts"], sort_keys=True)
    assert mig.migrate(STORE) == 0
    assert json.dumps(STORE["receipts"], sort_keys=True) == snap
