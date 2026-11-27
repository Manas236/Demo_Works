"""
RA numbers into a GAP, renumbering, and "earlier" meaning a LOWER RA number
(27 Nov 2026, CLIENT_CHANGES.md §0 ninety-third block).

The case it exists for: a schedule carries RA1, RA3 and RA4 and no RA2. The
client must be able to raise RA2, or renumber an existing bill to RA2.

Proved here, on fixtures only (never the live schedule):

  * a gap number is accepted on create; a number any bill carries, a
    CANCELLED bill included, is refused on create and on edit, with the one
    message;
  * renumbering RA3 to RA2 writes the change history and leaves every bill's
    stored figures byte-for-byte as they were;
  * a gap bill's "already claimed" is the bills numbered BELOW it;
  * the cumulative above-BOQ check still counts the bills numbered ABOVE it;
  * the amber drift bands appear on the bills the gap bill sits under;
  * the register reads in RA-number order;
  * the cap box's new copy, and the amber missing-reason instruction.
"""

import json

import pytest

import docnum as DN
import ra
from store import STORE
from test_receipts import (  # noqa: F401  (fixtures are used by pytest)
    seeded, big_line, claim_for, make_bill)

TAKEN = "already exists on this schedule. Pick a number that is not used yet."


@pytest.fixture(autouse=True)
def _no_ledger():
    """The RA-number ledger lives in `settings`, which outlives a test."""
    def clear():
        rec = (STORE.get("settings") or {}).get(DN.HIGHWATER_RECORD)
        if isinstance(rec, dict):
            rec.pop(DN.RA_NO, None)
    clear()
    yield
    clear()


def _payload(li, qty):
    return json.dumps({"lines": [{"line_id": li["line_id"], "qty": str(qty),
                                  "rate": str(li["supply_rate"])}]})


def _create(client, boq_id, li, qty, ra_no=None, reason=None):
    data = {"date": "2026-11-27", "ra_json": _payload(li, qty)}
    if ra_no is not None:
        data["ra_no_typed"] = str(ra_no)
    if reason is not None:
        data["excess_reason"] = reason
    return client.post(f"/ra/create?boq={boq_id}&leg=supply", data=data)


def _by_no(n):
    return next(b for b in STORE["ra_bills"].values() if int(b["ra_no"]) == n)


def _one_three_four(boq_id, li, qtys=(2.0, 3.0, 4.0)):
    """RA1, RA3, RA4 on one line, issued, each frozen with its honest prev_qty."""
    a, b, c = qtys
    make_bill(boq_id, 1, claims=[claim_for(li, a, prev=0.0)])
    make_bill(boq_id, 3, claims=[claim_for(li, b, prev=a)])
    make_bill(boq_id, 4, claims=[claim_for(li, c, prev=a + b)])


# ── FIX 1: create ───────────────────────────────────────────────────────────

def test_a_gap_number_is_accepted_on_create(client, seeded):
    li = big_line(seeded)
    _one_three_four(seeded, li)
    r = _create(client, seeded, li, 1, ra_no=2)
    assert r.status_code == 302, r.get_data(as_text=True)[:1500]
    assert sorted(int(b["ra_no"]) for b in STORE["ra_bills"].values()) == [1, 2, 3, 4]


def test_the_default_is_still_max_plus_one(client, seeded):
    li = big_line(seeded)
    _one_three_four(seeded, li)
    html = client.get(f"/ra/create?boq={seeded}&leg=supply").get_data(as_text=True)
    assert 'name="ra_no_typed"' in html and 'value="5"' in html
    assert "A number only ever goes forward" not in html


@pytest.mark.parametrize("n", [1, 3, 4])
def test_a_used_number_is_refused_on_create(client, seeded, n):
    li = big_line(seeded)
    _one_three_four(seeded, li)
    r = _create(client, seeded, li, 1, ra_no=n)
    assert r.status_code == 200
    assert f"RA{n} {TAKEN}" in r.get_data(as_text=True)
    assert len(STORE["ra_bills"]) == 3


def test_a_cancelled_bills_number_is_refused_on_create(client, seeded):
    li = big_line(seeded)
    make_bill(seeded, 1, claims=[claim_for(li, 1.0)])
    make_bill(seeded, 2, claims=[claim_for(li, 1.0, prev=1.0)], status="cancelled",
              cancelled_on="2026-11-01", cancel_reason="raised in error")
    r = _create(client, seeded, li, 1, ra_no=2)
    assert r.status_code == 200 and f"RA2 {TAKEN}" in r.get_data(as_text=True)
    assert len(STORE["ra_bills"]) == 2


def test_zero_and_junk_are_refused_by_shape(client, seeded):
    li = big_line(seeded)
    for typed in ("0", "-2", "2a"):
        r = _create(client, seeded, li, 1, ra_no=typed)
        assert r.status_code == 200 and "whole number above 0" in r.get_data(as_text=True)
    assert not STORE["ra_bills"]


def test_a_race_for_the_same_number_is_refused_the_same_way(client, seeded, monkeypatch):
    """A bill that took the number between the check and the write."""
    li = big_line(seeded)
    _one_three_four(seeded, li)
    real = ra.ra_nos_in_use
    calls = {"n": 0}

    def racing(boq_id, exclude_ra_id=None):
        calls["n"] += 1
        used = real(boq_id, exclude_ra_id)
        return used | {2} if calls["n"] > 1 else used   # RA2 appears mid-request
    monkeypatch.setattr(ra, "ra_nos_in_use", racing)
    r = _create(client, seeded, li, 1, ra_no=2)
    assert r.status_code == 200 and f"RA2 {TAKEN}" in r.get_data(as_text=True)
    assert len(STORE["ra_bills"]) == 3


def test_other_series_stay_forward_only():
    """Only the RA number changed: `docnum.validate()` is untouched."""
    import inspect
    assert "A number only ever goes forward" in inspect.getsource(DN.validate)


# ── FIX 1b: edit / renumber ─────────────────────────────────────────────────

def test_renumbering_RA3_to_RA2_writes_history_and_moves_no_figure(client, seeded):
    li = big_line(seeded)
    _one_three_four(seeded, li)
    before = {rid: json.dumps(b, sort_keys=True) for rid, b in STORE["ra_bills"].items()}

    page = client.get("/ra/edit/r3-supply")
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    assert 'name="ra_no_typed"' in html and 'name="ra_json"' not in html

    r = client.post("/ra/edit/r3-supply", data={"ra_no_typed": "2"})
    assert r.status_code == 302 and "/ra/view/r3-supply" in r.headers["Location"]

    bill = STORE["ra_bills"]["r3-supply"]
    assert bill["ra_no"] == 2
    hist = bill["ra_no_history"]
    assert len(hist) == 1
    assert hist[0]["old"] == "RA3" and hist[0]["new"] == "RA2"
    assert hist[0]["at"] and "by" in hist[0]

    # Every bill's stored snapshot, byte for byte, but for the number and its log.
    for rid, was in before.items():
        now = dict(STORE["ra_bills"][rid])
        if rid == "r3-supply":
            now.pop("ra_no_history")
            now["ra_no"] = 3
        assert json.dumps(now, sort_keys=True) == was, rid

    view = client.get("/ra/view/r3-supply").get_data(as_text=True)
    assert "RA number changes" in view and "RA3" in view


def test_renumbering_to_a_used_number_is_refused(client, seeded):
    li = big_line(seeded)
    _one_three_four(seeded, li)
    for n in (1, 4):
        r = client.post("/ra/edit/r3-supply", data={"ra_no_typed": str(n)})
        assert r.status_code == 200 and f"RA{n} {TAKEN}" in r.get_data(as_text=True)
    assert STORE["ra_bills"]["r3-supply"]["ra_no"] == 3
    assert "ra_no_history" not in STORE["ra_bills"]["r3-supply"]


def test_renumbering_onto_a_cancelled_bills_number_is_refused(client, seeded):
    li = big_line(seeded)
    make_bill(seeded, 2, claims=[claim_for(li, 1.0)], status="cancelled",
              cancelled_on="2026-11-01", cancel_reason="raised in error")
    make_bill(seeded, 3, claims=[claim_for(li, 1.0)])
    r = client.post("/ra/edit/r3-supply", data={"ra_no_typed": "2"})
    assert r.status_code == 200 and f"RA2 {TAKEN}" in r.get_data(as_text=True)


def test_a_cancelled_bill_cannot_be_renumbered(client, seeded):
    li = big_line(seeded)
    make_bill(seeded, 3, claims=[claim_for(li, 1.0)], status="cancelled",
              cancelled_on="2026-11-01", cancel_reason="raised in error")
    r = client.post("/ra/edit/r3-supply", data={"ra_no_typed": "2"})
    assert r.status_code == 302 and "/ra/view/" in r.headers["Location"]
    assert STORE["ra_bills"]["r3-supply"]["ra_no"] == 3


def test_a_draft_is_renumbered_on_its_full_edit_with_the_same_rule(client, seeded):
    li = big_line(seeded)
    make_bill(seeded, 1, claims=[claim_for(li, 1.0)])
    assert _create(client, seeded, li, 1, ra_no=4).status_code == 302
    rid = _by_no(4)["id"]
    r = client.post(f"/ra/edit/{rid}", data={"date": "2026-11-27",
                                             "ra_json": _payload(li, 1), "ra_no_typed": "1"})
    assert r.status_code == 200 and f"RA1 {TAKEN}" in r.get_data(as_text=True)
    r = client.post(f"/ra/edit/{rid}", data={"date": "2026-11-27",
                                             "ra_json": _payload(li, 1), "ra_no_typed": "2"})
    assert r.status_code == 302
    bill = STORE["ra_bills"][rid]
    assert bill["ra_no"] == 2 and bill["ra_no_history"][-1]["new"] == "RA2"


def test_renumbering_needs_the_edit_permission(client, seeded, monkeypatch):
    import auth
    li = big_line(seeded)
    make_bill(seeded, 3, claims=[claim_for(li, 1.0)])
    real = auth.has_perm
    monkeypatch.setattr(auth, "has_perm", lambda p: False if p == "ra.edit" else real(p))
    assert ra._ra_may_renumber() is False


# ── FIX 2: "earlier" is a LOWER number ──────────────────────────────────────

def test_a_gap_bills_already_claimed_is_the_lower_numbered_bills(client, seeded):
    li = big_line(seeded)
    _one_three_four(seeded, li, (2.0, 3.0, 4.0))
    assert _create(client, seeded, li, 1, ra_no=2).status_code == 302
    row = _by_no(2)["claims"][0]
    assert row["prev_qty"] == 2.0, "RA1 only, not RA1 + RA3 + RA4"
    assert row["balance_qty"] == pytest.approx(float(li["total_qty"]) - 2.0 - 1.0)
    # The form prefill for a gap number reads the same set.
    assert ra.claimed_by_line(seeded, before_ra_no=2)[(li["line_id"], "supply")] == 2.0
    assert ra.claimed_by_line(seeded)[(li["line_id"], "supply")] == 10.0


def test_the_cumulative_excess_check_counts_higher_numbered_bills(client, seeded):
    li = big_line(seeded)
    q = float(li["total_qty"])
    make_bill(seeded, 1, claims=[claim_for(li, 1.0)])
    make_bill(seeded, 4, claims=[claim_for(li, q - 1.0, prev=1.0)])   # schedule now full

    over = ra.overclaims(seeded, "supply", [{"line_id": li["line_id"], "qty": 1.0}])
    assert over and over[0]["reason"] == "overclaim"
    assert over[0]["previously"] == pytest.approx(q), "RA4 is counted though it is higher"

    r = _create(client, seeded, li, 1, ra_no=2)
    assert r.status_code == 200, "RA2 takes the line past its BOQ quantity"
    assert len(STORE["ra_bills"]) == 2
    assert _create(client, seeded, li, 1, ra_no=2,
                   reason="Site measurement exceeds the schedule").status_code == 302
    bill = _by_no(2)
    assert bill["claims"][0]["prev_qty"] == 1.0
    assert bill["excess_lines"][0]["previously"] == pytest.approx(q)


def test_the_claimed_drift_band_names_both_figures(client, seeded):
    li = big_line(seeded)
    _one_three_four(seeded, li, (2.0, 3.0, 4.0))
    html = client.get("/ra/view/r3-supply").get_data(as_text=True)
    assert "ra-claimed-drift" not in html, "nothing has moved yet"

    assert _create(client, seeded, li, 1, ra_no=2).status_code == 302
    frozen = json.dumps(STORE["ra_bills"]["r3-supply"], sort_keys=True)
    html = client.get("/ra/view/r3-supply").get_data(as_text=True)
    assert "ra-claimed-drift" in html
    assert "deliberately <b>not</b>" in html and "restated" in html
    assert "<b>2</b>" in html and "<b>3</b>" in html      # stored 2, below RA3 now 3
    assert json.dumps(STORE["ra_bills"]["r3-supply"], sort_keys=True) == frozen
    assert ra.claimed_drift(STORE["ra_bills"]["r1-supply"]) == []


def test_the_balance_drift_band_on_an_issued_running_account_bill(client, seeded):
    li = big_line(seeded)
    assert _create(client, seeded, li, 1).status_code == 302          # RA1
    ra.apply_issue(_by_no(1), "2026-11-27")
    assert _create(client, seeded, li, 1, ra_no=3).status_code == 302  # RA3
    ra3 = _by_no(3)
    ra.apply_issue(ra3, "2026-11-27")
    carried = ra3["prev_balance"]
    assert carried == pytest.approx(float(_by_no(1)["grand_total"]))
    assert ra.prev_balance_drift(ra3)[2] is False

    assert _create(client, seeded, li, 1, ra_no=2).status_code == 302  # the gap
    ra2 = _by_no(2)
    assert ra2["prev_balance"] == pytest.approx(float(_by_no(1)["grand_total"])), \
        "RA2 carries in RA1 only"
    ra.apply_issue(ra2, "2026-11-27")

    stored, live, drifted = ra.prev_balance_drift(ra3)
    assert drifted and stored == carried
    assert live == pytest.approx(carried + float(ra2["grand_total"]))
    assert ra3["prev_balance"] == carried, "the snapshot is never rewritten"
    html = client.get(f"/ra/view/{ra3['id']}").get_data(as_text=True)
    assert "the bills numbered below RA3 now give" in html
    assert "deliberately <b>not</b>" in html


def test_a_receipt_after_issue_still_does_not_drift_an_issued_account_bill(client, seeded):
    """The 26 Nov rule survives: money arriving later is the account moving on."""
    li = big_line(seeded)
    assert _create(client, seeded, li, 1).status_code == 302
    ra.apply_issue(_by_no(1), "2026-11-27")
    assert _create(client, seeded, li, 1).status_code == 302
    ra2 = _by_no(2)
    ra.apply_issue(ra2, "2026-11-27")
    STORE["receipts"]["rc-late"] = {"id": "rc-late", "ref": "SF/RCPT/26-27/0099",
                                    "date": "2026-12-15", "boq_id": seeded, "ra_id": "",
                                    "amount": 999.0, "type": "against_bills"}
    assert ra.prev_balance_drift(ra2)[2] is False


def test_the_default_number_carries_exactly_the_old_balance(client, seeded):
    li = big_line(seeded)
    assert _create(client, seeded, li, 1).status_code == 302
    ra.apply_issue(_by_no(1), "2026-11-27")
    assert ra.snapshot_balance(seeded, "x", before_ra_no=ra.next_ra_no(seeded)) \
        == ra.snapshot_balance(seeded, "x")


def test_the_register_reads_in_ra_number_order(client, seeded):
    li = big_line(seeded)
    # Our references run the other way: the gap bill was raised last.
    make_bill(seeded, 4, claims=[claim_for(li, 1.0)], ref="SF/RA/26-27/0001")
    make_bill(seeded, 3, claims=[claim_for(li, 1.0)], ref="SF/RA/26-27/0002")
    make_bill(seeded, 2, claims=[claim_for(li, 1.0)], ref="SF/RA/26-27/0003")
    html = client.get("/ra/").get_data(as_text=True)
    pos = [html.index(f">RA{n}</a>") for n in (2, 3, 4)]
    assert pos == sorted(pos)
    assert [int(b["ra_no"]) for _r, b in ra.bills_of(seeded)] == [2, 3, 4]


# ── FIX 3: the copy ─────────────────────────────────────────────────────────

def test_the_cap_box_says_billing_above_boq_is_allowed(client, seeded):
    for leg in ("supply", "installation"):
        html = client.get(f"/ra/create?boq={seeded}&leg={leg}").get_data(as_text=True)
        assert "Billing above BOQ quantity is allowed." in html
        assert "capped at the BOQ quantity" not in html
        assert "asks for one reason for the bill" in html
    box = ra.cap_note_html(seeded, "supply") + ra.cap_note_html(seeded, "installation")
    assert "—" not in box and "&mdash;" not in box
    assert "dispatched" in ra.cap_note_html(seeded, "supply")


def test_a_missing_reason_is_an_amber_instruction_that_focuses_the_box(client, seeded):
    li = big_line(seeded)
    q = float(li["total_qty"])
    r = _create(client, seeded, li, q + 1)
    assert r.status_code == 200
    html = r.get_data(as_text=True)
    assert "ra-reason-needed" in html
    assert 'class="alert error">One step left' not in html
    assert "One step left" in html
    assert "scrollIntoView" in html and ".focus()" in html
    assert 'id="excess_reason"' in html
    assert not STORE["ra_bills"]


def test_a_real_error_stays_red(client, seeded):
    li = big_line(seeded)
    make_bill(seeded, 2, claims=[claim_for(li, 1.0)])
    r = _create(client, seeded, li, 1, ra_no=2)
    html = r.get_data(as_text=True)
    assert f'class="alert error">RA2 {TAKEN}' in html
    assert "ra-reason-needed" not in html
