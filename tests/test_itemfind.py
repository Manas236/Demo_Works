"""
Type-to-search on every material / item picker — `itemfind.py`
(1 December 2026, CLIENT_CHANGES.md §0 ninety-fourth block).

What this file holds:

  * every create / edit form that picks a material, a spec, a size or a BOQ
    line carries `data-find="item"` on each such select and loads the
    component EXACTLY ONCE;
  * no print route carries any of it (the printed documents are pinned by
    `test_print_golden.py`; this is the direct statement);
  * the component adds no POSTED field anywhere: a page's form defaults are
    the same with the new markup stripped out, and a create POST through a
    PO, a DC extra item, a BOQ row and a quotation pick saves what the
    unchanged server-side path says it saves;
  * the boqpick tick tables carry the filter, and the payload builder never
    reads it — an unfiltered POST is today's POST.

No JavaScript engine exists on the production box (no node, no browser), so
the matcher itself is held by reading its source here, not by running it.
"""

import re

import pytest
from werkzeug.datastructures import MultiDict

import boqpick as BP
import buypick as BYP
import itemfind as IF
import pipeline as P
from store import STORE
from tests.test_entity_fallbacks import populated  # noqa: F401 — the fixture
from tests.test_formdraft_everywhere import _defaults
from test_print_golden import (  # noqa: F401 — the fixtures are used by pytest
    pinned_identity, golden, golden_ra, golden_dc, golden_dpo, golden_merged,
    golden_ms, pinned_counts, GOLD_TI, GOLD_PI, GOLD_PO, GOLD_DC, GOLD_DPO,
    GOLD_MERGED, GOLD_MS,
)

ONCE = IF.SCRIPT_MARK

# (label, populated id key or None, url template, the item selects it must
#  carry: a regex for each select's opening tag)
LINE_PID = r'<select name="line_product_id"[^>]*>'
FORMS = [
    ("PO manual create",   None, "/purchase/create", [LINE_PID]),
    ("PO edit add-lines",  "/purchase/edit/<id>", "/purchase/edit/{id}", [r'<select id="ed-src"[^>]*>']),
    ("PO from BOQ",        "/purchase/from-boq/<boq_id>", "/purchase/from-boq/{id}", []),
    ("DC from BOQ",        "/boq/view/<id>", "/dc/create?boq={id}", [LINE_PID]),
    ("DC no BOQ",          None, "/dc/create?noboq=1", [LINE_PID]),
    ("Inquiry from BOQ", "/boq/view/<id>", "/po/create?boq={id}", [LINE_PID]),
    ("Inquiry edit",       "/po/edit/<id>", "/po/edit/{id}", [LINE_PID, r'<select id="ed-boq"[^>]*>']),
    ("BOQ create",         None, "/boq/create", [r'<select id="bulk-spec"[^>]*>']),
    ("BOQ edit",           "/boq/edit/<id>", "/boq/edit/{id}", [r'<select id="bulk-spec"[^>]*>']),
    ("quotation create",   None, "/quotation/create",
     [r'<select id="picker-spec"[^>]*>', r'<select id="picker-variant"[^>]*>']),
    ("PI standalone",      None, "/proforma/new", [r'<select id="le-src"[^>]*>']),
    ("PI edit",            "/proforma/edit/<id>", "/proforma/edit/{id}", [r'<select id="le-src"[^>]*>']),
    ("TI edit",            "/invoice/edit/<id>", "/invoice/edit/{id}", [r'<select id="le-src"[^>]*>']),
    ("quotation edit",     "/quotation/edit/<id>", "/quotation/edit/{id}", [r'<select id="le-src"[^>]*>']),
    ("PI from BOQ",        "/proforma/from-boq/<boq_id>", "/proforma/from-boq/{id}", []),
    ("TI from BOQ",        "/invoice/from-boq/<boq_id>", "/invoice/from-boq/{id}", []),
    ("measurement",        "/boq/view/<id>", "/measurement/create?boq={id}", []),
]
# The pages that draw a boqpick tick table, and so the filter.
GRID = {"PO from BOQ", "DC from BOQ", "Inquiry from BOQ", "PI from BOQ",
        "TI from BOQ", "measurement"}


def _url(populated, key, tmpl):
    return tmpl if key is None else tmpl.format(id=populated["ids"][key])


def _get(client, url):
    r = client.get(url)
    assert r.status_code == 200, (url, r.status_code, r.headers.get("Location"))
    return r.get_data(as_text=True)


def _strip(html):
    """The page with this pass's markup taken out again."""
    html = html.replace(IF.assets(), "").replace(IF.ATTR, "").replace(IF.MARKER, "")
    return re.sub(r'\n        <div class="pk-find">.*?</div>', "", html, flags=re.S)


@pytest.mark.parametrize("label,key,tmpl,selects", FORMS, ids=[f[0] for f in FORMS])
def test_every_item_select_is_marked_and_the_component_loads_once(
        client, populated, label, key, tmpl, selects):
    html = _get(client, _url(populated, key, tmpl))
    assert html.count(ONCE) == 1, f"{label}: the component must load exactly once"
    for pat in selects:
        tags = re.findall(pat, html)
        assert tags, f"{label}: no {pat}"
        for t in tags:
            assert IF.MARKER in t, f"{label}: {t} is not marked"
    if label in GRID:
        assert 'id="pk-find"' in html and 'id="pk-shown"' in html, label
    # the old separate search boxes are gone, everywhere
    for old in ('class="pick-find"', "findItem(", 'id="ed-find"', 'id="le-find"',
                "edFind("):
        assert old not in html, f"{label}: {old} is still on the page"


def test_the_boq_editor_marks_its_row_selects(client):
    html = _get(client, "/boq/create")
    assert ('\'<select onchange="fillFromSpec(\' + i + \',this.value)" data-find="item">\''
            in html)
    assert ('\'<select onchange="fillFromVariant(\' + i + \',this.value)" data-find="item">\''
            in html)
    assert "'<select disabled data-find=\"item\"><option>'" in html
    # a programmatic reset of the bulk picker tells the box
    assert "itemFind.sync(el('bulk-spec'))" in html


@pytest.mark.parametrize("label,key,tmpl,selects", FORMS, ids=[f[0] for f in FORMS])
def test_the_new_markup_posts_nothing(client, populated, label, key, tmpl, selects):
    """What `new FormData(form)` carries is the same with the markup removed."""
    html = _get(client, _url(populated, key, tmpl))
    assert _defaults(html) == _defaults(_strip(html)), label


def test_the_filter_box_and_the_drawn_box_have_no_name():
    tag = re.search(r'<input type="text" id="pk-find"[^>]*>', _grid_sample(), re.S)
    assert tag and "name=" not in tag.group(0)
    assert "setAttribute('name'" not in IF.JS and ".name =" not in IF.JS


def _grid_sample():
    boq = {"line_items": [{"line_id": "aaaaaaaaaa01", "item_no": "1",
                           "description": "MS pipe 50 NB", "unit": "Mtr",
                           "total_qty": 3}]}
    return BP.grid_html(boq, title="T", intro_html="", qty_label="Q",
                        qty_aria="Q", empty_note="E", payload_id="pj",
                        doc_word="PO")


def test_the_payload_never_reads_the_filter():
    """saveJSON() reads every tick and every box, visible or not."""
    js = BP.js("pj", "PO")
    body = js[js.index("function saveJSON()"):js.index("count();\n</script>")]
    assert "PK_ON" not in body and "display" not in body and "pkShown" not in body
    # and with no filter typed, select-all / clear-all are today's
    assert "if (PK_ON && !pkShown(LINE_IDS[i])) continue;" in js
    assert "var PK_ON = false" in js


def test_the_import_review_loads_the_component_only_with_a_match_select(client):
    """Import from Excel's review: a row that needs a clause or a BOQ line
    picked is a `match_<row>` select, marked; the page loads the component
    only when one is on it."""
    import docimport as DI
    import inspect
    src = inspect.getsource(DI)
    assert src.count("""<select name="match_{int(r["row"])}"{IF.ATTR}>""") == 2
    with client.application.test_request_context("/import/purchase"):
        with_sel = DI._page("t", '<select name="match_3" data-find="item"></select>')
        bare = DI._page("t", "<p>nothing to pick</p>")
    assert with_sel.count(ONCE) == 1
    assert ONCE not in bare


# ── No print route carries any of it ────────────────────────────────────────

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
def test_no_printed_document_carries_the_component(
        name, url, client, golden, golden_ra, golden_dc, golden_dpo,
        golden_merged, golden_ms):
    html = _get(client, url)
    for token in (IF.MARKER, IF.SCRIPT_ID, "itemfind-css", "if-panel", 'id="pk-find"'):
        assert token not in html, f"{name}: {url} carries {token!r}"


def test_no_print_route_in_the_populated_world_carries_it(client, populated):
    printed = [k for k in populated["ids"] if "/print" in k] + ["/quotation/view/<id>"]
    assert len(printed) >= 6, printed
    for rule in printed:
        url = re.sub(r"<[^>]+>", str(populated["ids"][rule]), rule)
        html = _get(client, url)
        for token in (IF.MARKER, IF.SCRIPT_ID, 'id="pk-find"'):
            assert token not in html, f"{url} carries {token!r}"


# ── The same records as before ──────────────────────────────────────────────

def test_a_po_created_from_a_library_pick_saves_what_resolve_says(client, populated):
    vendor = next(a for a in STORE["addresses"].values() if a.get("type") == "vendor")
    pick = BYP.spec_entries()[0]["value"]
    ident, err = BYP.resolve(pick)
    assert not err
    before = set(STORE["purchases"])
    r = client.post("/purchase/create", data={
        "date": "2026-12-01", "vendor_id": vendor["id"], "status": "Draft",
        "tax_type": "exempt", "line_product_id": [pick], "line_qty": ["3"],
        "line_rate": ["250"]})
    assert r.status_code == 302, r.get_data(as_text=True)[:400]
    (new,) = set(STORE["purchases"]) - before
    li = STORE["purchases"][new]["line_items"][0]
    assert li["name"] == ident["name"] and li.get("src_spec_id") == ident["src_spec_id"]
    assert float(li["qty"]) == 3 and float(li["price"]) == 250


def test_a_dc_extra_item_picked_from_the_library_is_stored_as_before(client, populated):
    from tests.test_dc_standalone import _form, _extras
    pick = BYP.spec_entries()[0]["value"]
    ident, _ = BYP.resolve(pick)
    before = set(STORE["delivery_challans"])
    r = client.post("/dc/create?noboq=1",
                    data=MultiDict(list(_form().items())
                                   + _extras(("Picked pipe", "4", "Nos", pick))))
    assert r.status_code == 302, r.get_data(as_text=True)[:600]
    (new,) = set(STORE["delivery_challans"]) - before
    xi = [i for i in STORE["delivery_challans"][new]["items"] if i.get("extra")][0]
    assert xi["description"] == "Picked pipe"
    assert xi.get("src_spec_id") == ident["src_spec_id"]
    # ...and its EDIT form (an unbilled challan: the populated one is billed,
    # so its lines are locked and it draws no picker at all) redraws the pick
    # marked, with the component once.
    html = _get(client, f"/dc/edit/{new}")
    assert html.count(ONCE) == 1
    sel = re.search(LINE_PID + r'(.*?)</select>', html, re.S)
    assert sel and IF.MARKER in sel.group(0)
    assert f'value="{P.esc(pick)}" selected' in sel.group(0)


def test_a_boq_row_saves_as_before(client):
    from tests.test_boq_as_is import a_line, one_section, save_model
    rec = save_model(client, one_section(a_line(description="GI pipe 50 NB")))
    assert isinstance(rec, dict), rec[:400]
    li = rec["line_items"][0]
    assert li["description"] == "GI pipe 50 NB" and float(li["total_qty"]) == 10


def test_a_quotation_pick_saves_as_before(client):
    from tests.test_quotation_spec_picker import _post, _pick, _newest_quotation
    client.get("/boq/")                       # seeds the library
    sid = next(iter(STORE["specs"]))
    n = len(STORE["quotations"])
    r = _post(client, [_pick(sid, price=100)])
    assert r.status_code == 302, r.get_data(as_text=True)[:400]
    assert len(STORE["quotations"]) == n + 1
    q = _newest_quotation()
    assert STORE["specs"][sid]["title"][:20] in q["line_items"][0]["name"]


# ── The component itself ────────────────────────────────────────────────────

def test_the_component_is_plain_text_and_imports_nothing():
    """Spliced into pages as a VALUE: ASCII only, no f-string or % hazards."""
    js_css = IF.JS + IF.CSS
    assert all(ord(c) < 128 for c in js_css)
    assert "</script" not in IF.JS.lower()
    assert IF.assets().count("<script") == 1 and IF.assets().count("<style") == 1


def test_the_matcher_rules_are_the_ones_the_client_asked_for():
    """The rules, read from the source (no JS engine on the box to run it)."""
    js = IF.JS
    # punctuation and runs of spaces normalised on both sides
    assert r"var SEP = /[.\-\/,()\u00b7\u2014\u2013]/g;" in js
    assert ".replace(/\\s+/g, ' ')" in js
    # data-s first, else the text
    assert "o.getAttribute('data-s') || o.textContent" in js
    # one letter: only a word that STARTS with it
    assert "if (w.length === 1) {" in js
    assert "hay.charAt(0) === w || hay.indexOf(' ' + w) !== -1" in js
    # every word must match
    assert "for (var i = 0; i < ws.length; i++)" in js
    # ranking: starts with > a word starts with > anywhere; ties keep order
    assert "if (hay.indexOf(nq) === 0) { return 0; }" in js
    assert "if (hay.indexOf(' ' + nq) !== -1) { return 1; }" in js
    assert "return (a.r - b.r) || (a.i - b.i);" in js
    # Enter never submits; 60 results then "N more"
    assert "e.preventDefault();               /* never submits the form */" in js
    assert "var LIMIT = 60;" in js and "more, keep typing" in js
    assert "No items match" in js
    # picking dispatches bubbling input + change
    assert "['input', 'change']" in js and "{bubbles: true}" in js


def test_the_option_text_reaches_the_panel_escaped():
    assert "function esc(s)" in IF.JS and "esc(s.charAt(m))" in IF.JS
    assert "esc(groups[g].label)" in IF.JS and "esc(op.title)" in IF.JS
