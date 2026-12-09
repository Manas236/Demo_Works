"""
The DC asks of the 7 December 2026 meeting (CLIENT_CHANGES.md §0 ninety-fifth
block).

1. **The register order.** The client: "serial 10 went down and 9 went up".
   Every register sorted the document number as TEXT, so once numbers became
   free-format (17 Nov 2026) a bare-integer challan series ordered "9" above
   "10". `docnum.ref_sort_key()` orders the tail as a number.
2. **An extra item printed UNDER a BOQ line** (a ball valve under its air
   release valve), anchored by `line_id`, never by item number.
3. **A BOQ line inserted directly under another** on the BOQ form
   (`insertBelow()` in `_BOQ_JS`), driven in node like the editor's other
   arithmetic.
"""

import json
import shutil
import subprocess

import pytest
from werkzeug.datastructures import MultiDict

import boq
import challan
import docnum as DN
import ra
from store import STORE

from tests.test_challan import BID, _payload, boq_tip  # noqa: F401 — the fixture
from tests.test_dc_standalone import _dcs, _form

NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node not installed")


# ── 1. The register order ───────────────────────────────────────────────────

def test_the_tail_is_ordered_as_a_number():
    refs = ["9", "10", "54", "8"]
    assert sorted(refs, key=DN.ref_sort_key, reverse=True) == ["54", "10", "9", "8"]
    assert sorted(["SF/DC/9", "SF/DC/0010"], key=DN.ref_sort_key) == ["SF/DC/9", "SF/DC/0010"]


def test_padded_series_order_is_unchanged():
    """Every minted number is zero-padded: the new key orders them exactly as
    the old string sort did, which is why no register golden moved."""
    refs = [f"SF/TI/26-27/{n:04d}" for n in (1, 7, 12, 3, 120)] + ["SF/TI/25-26/0099"]
    assert sorted(refs, key=DN.ref_sort_key) == sorted(refs)


def test_a_number_with_no_digit_tail_never_raises():
    assert DN.ref_sort_key("") == ("", -1, "")
    assert DN.ref_sort_key("DRAFT") == ("DRAFT", -1, "DRAFT")
    sorted(["DRAFT", "9", "", "SF/DC/0001"], key=DN.ref_sort_key)


def _put_dc(cid, ref, date="2026-12-07"):
    _dcs()[cid] = {"id": cid, "ref": ref, "date": date, "boq_id": None,
                   "items": [{"line_id": None, "extra": True, "is_header": False,
                              "item_no": "", "description": f"item of {ref}",
                              "unit": "Nos", "qty": 1.0}]}


def test_challan_10_stands_above_challan_9_in_the_register(client, boq_tip):
    for cid, ref in (("dc9", "9"), ("dc10", "10"), ("dc8", "8")):
        _put_dc(cid, ref)
    html = client.get("/dc/").get_data(as_text=True)
    assert (html.index("item of 10") < html.index("item of 9") < html.index("item of 8")
            if "item of 10" in html else
            html.index("/dc/view/dc10") < html.index("/dc/view/dc9") < html.index("/dc/view/dc8"))


def test_editing_a_challan_does_not_move_it(client, boq_tip):
    for cid, ref in (("dc9", "9"), ("dc10", "10")):
        _put_dc(cid, ref)
    before = client.get("/dc/").get_data(as_text=True)
    order = lambda h: h.index("/dc/view/dc10") < h.index("/dc/view/dc9")  # noqa: E731
    assert order(before)
    _dcs()["dc9"]["notes"] = "edited"
    _dcs()["dc9"]["updated_at"] = "2026-12-08T10:00:00"
    assert order(client.get("/dc/").get_data(as_text=True))


# ── 2. An extra item under a BOQ line ───────────────────────────────────────

def _post(client, url, base, rows):
    """`rows` = (desc, qty, unit, after) — one `xi_after` per row, as drawn."""
    md = list(base.items())
    for desc, qty, unit, after in rows:
        md += [("xi_desc", desc), ("xi_qty", qty), ("xi_unit", unit),
               ("line_product_id", ""), ("xi_after", after)]
    return client.post(url, data=MultiDict(md))


def _descs(dc):
    return [r["description"] for r in dc["items"] if not r.get("is_header")]


def test_the_form_offers_print_under_on_a_boq_challan(client, boq_tip):
    page = client.get(f"/dc/create?boq={BID}").get_data(as_text=True)
    assert 'name="xi_after"' in page and "Print at the end" in page
    assert 'value="bbbbbbbbbbbb"' in page and 'value="dddddddddddd"' in page
    # The header row is not a place to hang a part.
    tail = page[page.index('name="xi_after"'):]
    assert 'value="aaaaaaaaaaaa"' not in tail.split("</select>")[0]


def test_a_no_boq_challan_has_no_print_under(client, boq_tip):
    page = client.get("/dc/create?noboq=1").get_data(as_text=True)
    assert 'name="xi_after"' not in page


def test_an_anchored_extra_prints_directly_under_its_line(client, boq_tip):
    r = _post(client, f"/dc/create?boq={BID}",
              _form(dc_json=_payload(("bbbbbbbbbbbb", 2), ("cccccccccccc", 4),
                                     ("dddddddddddd", 1))),
              [("Ball valve 25mm", "2", "Nos", "cccccccccccc"),
               ("Loose fittings", "1", "Lot", "")])
    assert r.status_code == 302, r.get_data(as_text=True)[:400]
    dc = next(iter(_dcs().values()))
    assert _descs(dc) == ["80mm Butterfly valve- SANT", "Flexible sprinkler drop, 1000mm",
                          "Ball valve 25mm", "150mm Butterfly valve- SANT",
                          "Loose fittings"]
    ball = next(x for x in dc["items"] if x["description"] == "Ball valve 25mm")
    assert ball["extra"] is True and ball["line_id"] is None
    assert ball["after_line_id"] == "cccccccccccc"
    html = client.get(f"/dc/print/{dc['id']}").get_data(as_text=True)
    assert (html.index("Flexible sprinkler drop") < html.index("Ball valve 25mm")
            < html.index("150mm Butterfly valve"))
    # Still an extra: dispatched against nothing, billed on nothing.
    assert challan.dispatched_by_line(BID) == {"bbbbbbbbbbbb": 2.0, "cccccccccccc": 4.0,
                                               "dddddddddddd": 1.0}
    assert all(not challan.is_extra(r) or r["line_id"] is None for r in dc["items"])


def test_an_anchor_on_an_unticked_line_prints_at_the_end_and_is_kept(client, boq_tip):
    _post(client, f"/dc/create?boq={BID}",
          _form(dc_json=_payload(("bbbbbbbbbbbb", 2))),
          [("Ball valve 25mm", "2", "Nos", "cccccccccccc")])
    dc = next(iter(_dcs().values()))
    assert _descs(dc) == ["80mm Butterfly valve- SANT", "Ball valve 25mm"]
    assert dc["items"][-1]["after_line_id"] == "cccccccccccc"


def test_a_crafted_anchor_is_dropped(client, boq_tip):
    _post(client, f"/dc/create?boq={BID}",
          _form(dc_json=_payload(("bbbbbbbbbbbb", 2))),
          [("Ball valve 25mm", "2", "Nos", "not-a-line-of-this-boq"),
           ("Gasket", "1", "Nos", "aaaaaaaaaaaa")])     # the header row
    dc = next(iter(_dcs().values()))
    assert all("after_line_id" not in r for r in dc["items"] if r.get("extra"))


def test_an_edit_keeps_the_anchor_and_the_order(client, boq_tip):
    _post(client, f"/dc/create?boq={BID}",
          _form(dc_json=_payload(("bbbbbbbbbbbb", 2), ("cccccccccccc", 4))),
          [("Ball valve 25mm", "2", "Nos", "bbbbbbbbbbbb")])
    cid, dc = next(iter(_dcs().items()))
    page = client.get(f"/dc/edit/{cid}").get_data(as_text=True)
    sel = page[page.index('name="xi_after"'):].split("</select>")[0]
    assert 'value="bbbbbbbbbbbb" selected' in sel
    # Re-saving the extras as drawn keeps the ball valve under the 80mm valve.
    r = _post(client, f"/dc/edit/{cid}",
              _form(dc_json=_payload(("bbbbbbbbbbbb", 2), ("cccccccccccc", 4))),
              [("Ball valve 25mm", "3", "Nos", "bbbbbbbbbbbb")])
    assert r.status_code == 302, r.get_data(as_text=True)[:400]
    assert _descs(dc) == ["80mm Butterfly valve- SANT", "Ball valve 25mm",
                          "Flexible sprinkler drop, 1000mm"]
    # A POST without the section leaves every row - and its place - alone.
    base = {k: v for k, v in _form().items() if k != "xi_present"}
    assert client.post(f"/dc/edit/{cid}", data=base).status_code == 302
    assert _descs(dc)[1] == "Ball valve 25mm"


def test_ra_from_dc_never_claims_an_anchored_extra(client, boq_tip):
    _post(client, f"/dc/create?boq={BID}",
          _form(dc_json=_payload(("bbbbbbbbbbbb", 2))),
          [("Ball valve 25mm", "2", "Nos", "bbbbbbbbbbbb")])
    cid, dc = next(iter(_dcs().items()))
    assert cid in dict(ra.challans_on_chain(BID))
    assert challan.has_boq_lines(dc)
    lids = [r.get("line_id") for r in dc["items"] if not challan.is_extra(r)
            and not r.get("is_header")]
    assert lids == ["bbbbbbbbbbbb"]


def test_a_challan_saved_before_this_block_prints_as_it_did():
    rows = [{"line_id": "x1", "is_header": False, "description": "A"},
            {"line_id": None, "extra": True, "is_header": False, "description": "E"}]
    assert challan.place_extras(rows[:1], rows[1:]) == rows


# ── 3. A BOQ line inserted under another ────────────────────────────────────

def _run_insert(lines, at):
    from test_boq_import_guided import _DOM
    from tests.test_boq_import_picker import _UNIT_JSON, one_section
    boot = one_section(*lines)
    js = boq._BOQ_JS.replace("<script>", "").replace("</script>", "")
    js = (js.replace("BOQ_BOOT", json.dumps(boot)).replace("BOQ_SPECS", "{}")
          .replace("BOQ_ADDR", "{}").replace("BOQ_UNITS", _UNIT_JSON))
    script = ("var S = {}; document.getElementById = function (id) "
              "{ return STUB[id] || S[id] || (S[id] = new Elem(id)); };"
              "MODEL.sections[0]._open = true; renderLines();"
              + "".join(f"insertBelow({i});" for i in at) +
              "console.log(JSON.stringify(MODEL.lines.map(function (L) "
              "{ return [L.item_no, L.parent_item_no, L.line_id]; })));")
    out = subprocess.run([NODE], input=_DOM + js + "\n" + script, capture_output=True,
                         text=True, timeout=30, encoding="utf8")
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


def _l(**kw):
    from tests.test_boq_import_picker import a_line
    return a_line(**kw)


@needs_node
def test_insert_below_a_top_level_line_makes_its_first_child():
    got = _run_insert([_l(item_no="10", description="Air release valve", line_id="L10"),
                       _l(item_no="11", description="Gate valve", line_id="L11")], [0])
    assert got == [["10", "", "L10"], ["10.a", "10", ""], ["11", "", "L11"]]


@needs_node
def test_a_second_insert_lands_below_the_first():
    got = _run_insert([_l(item_no="10", line_id="L10"), _l(item_no="11", line_id="L11")],
                      [0, 0])
    assert [g[0] for g in got] == ["10", "10.a", "10.b", "11"]


@needs_node
def test_insert_below_a_child_makes_its_next_sibling_and_renumbers_nothing():
    got = _run_insert([_l(item_no="24", line_id="L24", is_header=True),
                       _l(item_no="24.a", parent_item_no="24", line_id="La"),
                       _l(item_no="24.b", parent_item_no="24", line_id="Lb")], [1])
    assert got == [["24", "", "L24"], ["24.a", "24", "La"], ["24.c", "24", ""],
                   ["24.b", "24", "Lb"]]


@needs_node
def test_insert_below_a_line_with_no_item_number_is_a_plain_line():
    got = _run_insert([_l(item_no="", line_id="L1"), _l(item_no="", line_id="L2")], [0])
    assert got == [["", "", "L1"], ["", "", ""], ["", "", "L2"]]


def test_the_button_is_on_every_line_card():
    assert "insertBelow(' + i + ')" in boq._BOQ_JS
    assert "function insertBelow(i)" in boq._BOQ_JS
