"""
boqpick.py — the BOQ line picker, shared by every document raised from a schedule
================================================================================

**This is the grid, not the document.** A checkbox per BOQ line, an editable
quantity defaulting to the schedule's, select-all / clear-all, and the family
fold that carries a specification clause down with the sizes underneath it.

It was written once in `ra.py` as the claim grid, ported into `po_draft.py` as
the order picker, and the delivery challan wants it a third time. Three copies
is where `docsheet.py`'s four letterheads were when they had already drifted
apart, so it comes out here at the **second** consumer rather than the fourth.

What lives here
---------------
The **build** (`families`, `line_ids`), the **render** (`PICKER_CSS`,
`rows_html`, `grid_html`, `js`) and the **POST parsing** (`picked_lines`).

What deliberately does NOT live here
------------------------------------
Any route, any record shape, any stylesheet element of its own, and any
document-specific wording. Every string a reader sees — the section title, the
intro paragraph, the quantity column's label, the refusal message — is passed
in by the caller, because those are the parts that legitimately differ between
a purchase order and a delivery challan. The flags below (`with_pcs`,
`with_rate`) exist to preserve **observed** differences between the consumers,
not to offer a menu; that is `docsheet.letterhead()`'s `show_web` precedent.

`with_rate` is the third consumer's, added when `purchase.py` grew
`/purchase/from-boq/<id>`. A **real** purchase order is priced, so its grid
needs a rate box per line prefilled from the BOQ's `supply_base_rate` — the
draft PO's grid must never carry one (its whole point is that the supplier
fills the rates in) and the delivery challan carries no money at all. Off, this
module emits the bytes it always emitted; `tests/test_print_golden.py` pins
`/po/create` and is what proves that rather than asserts it.

⚠ **`.pk-rate`'s CSS is deliberately NOT in `PICKER_CSS`.** That constant is
spliced into `po_draft.PO_STYLES` at a fixed character position and `/po/create`
is hashed byte-for-byte, so a rule added here would move a golden for a column
that page does not render. It lives in `purchase.FROM_BOQ_STYLES`, beside the
only page that draws the column.

`with_make` (26 October 2026, CLIENT_CHANGES.md §0 fifty-third block) is the
draft PO's and the real PO's: a free-text **Make** box per line, immediately
right of the description — where both printed orders put the column — and
blank, because no BOQ line carries a make to prefill from. Its styling is on
the element, so `PICKER_CSS` (spliced into the pinned `/po/create`'s head)
does not move; the delivery challan does not ask for it and is unchanged.

⚠ **`ra.py`'s claim grid is deliberately NOT folded in here.** It carries the
cumulative over-claim guard and two money columns, the guard is load-bearing,
and it re-styles on every keystroke. It is a different animal with a wider
blast radius, and it was left alone in this pass — see ABOUT.md §5 (`/ra`,
*The claim grid*) for what folding it in would have to answer first.

Import direction — this module is a LEAF
----------------------------------------
```
boqpick.py ──► boq.py       _line_id / _item_no / _num / _fmt_qty /
                            _json_for_script / MAX_LINES
boqpick.py ──► pipeline.py  esc
```

It imports **nothing** that renders a document and owns no route, so
`po_draft.py` and `challan.py` can both depend on it without depending on each
other. `boq.py` must never import it back.

Byte-for-byte
-------------
Every builder below reproduces the exact bytes `po_draft.py` used to emit,
including indentation, because `tests/test_print_golden.py` hashes
`/po/create` and was committed **before** this module existed. If you change a
builder, that file goes red and names the block.
"""

import json

import boq as BQ
import itemfind as IF  # the matcher the line FILTER uses — the leaf (1 Dec 2026)
import pipeline as P
import dcqty as DQ   # the challan's two quantity columns — the leaf (17 Nov 2026)


# The longest make a line keeps — "SANT", "Kirloskar Brothers". One figure for
# every path that writes one: this grid, the purchase order's own forms and the
# draft PO's, which all import this leaf.
MAKE_MAX = 60

# The Make box's look, on the element: `.pk-in input`'s rule, left-aligned.
# The picture select's look, on the element — `_MAKE_INPUT_STYLE`'s reason:
# `PICKER_CSS` is hashed by `/po/create`'s pinned golden and a rule added to it
# would move that digest for every schedule, with or without a picture.
_IMG_SELECT_STYLE = ("max-width:140px;padding:.24rem .3rem;"
                     "border:1px solid var(--border);border-radius:5px;"
                     "font-size:.78rem;background:#fff;")


def _LI():
    """
    `lineimage`, imported in the function body.

    ⚠ **A LEAF importing a LEAF, and it is named rather than assumed.** Both
      modules sit at the bottom of the graph — `lineimage` imports `photo`,
      `pipeline` and `store`, and this one imports `boq` and `pipeline` — so
      the arrow closes no cycle. It is taken in a function body all the same,
      so that a checkout without Pillow still renders every picker: the
      picture column is the only thing that needs it, and `lineimage` pulls
      Pillow in only inside `save()`.
    """
    import lineimage
    return lineimage


_MAKE_INPUT_STYLE = ("width:100%;padding:.28rem .4rem;border:1px solid var(--border);"
                     "border-radius:6px;font:inherit;")


# =============================================================================
# CSS
# =============================================================================
#
# Raw CSS rather than a finished `<style>` element, exactly as
# `docsheet.BANK_CSS` is and for the same reason: there is one copy of these
# rules and two sheets need to carry it. `po_draft.PO_STYLES` splices it back
# in at the character position it has always occupied, so that page stays
# byte-for-byte what it was, and `challan.CHALLAN_STYLES` wraps it for a sheet
# that does not load `PO_STYLES` — the delivery challan, which may not import
# `po_draft.py`.
#
# It begins flush against the opening quotes (the trailing `\` suppresses the
# newline) so that splicing it in leaves the surrounding blank lines exactly as
# they were.
PICKER_CSS = """\
  /* The line picker. Ported from ra.py's claim grid rather than invented:
     the same `.is-spec` / `.is-child` classes, the same chevron and tag
     furniture, the same collapsed-on-arrival default, the same
     expand-all/collapse-all bar. An operator who has raised an RA bill already
     knows how this form works. */
  .pk-wrap { overflow-x:auto; border:1px solid var(--border);
             border-radius:10px; background:#fff; }
  .pk-table { width:100%; border-collapse:collapse; table-layout:fixed;
              font-size:.84rem; }
  .pk-table th, .pk-table td { padding:.42rem .55rem; border-bottom:1px solid var(--border);
                               vertical-align:middle; }
  .pk-table thead th { position:sticky; top:0; z-index:1; background:var(--surface);
                       font-size:.7rem; text-transform:uppercase; letter-spacing:.06em;
                       color:var(--muted); text-align:left; }
  .pk-tick { width:42px; text-align:center; }
  .pk-no   { width:74px; font-weight:600; }
  .pk-unit { width:70px; }
  .pk-avail{ width:96px; text-align:right; font-variant-numeric:tabular-nums;
             color:var(--muted); }
  .pk-in   { width:110px; }
  .pk-in input, .pk-pcs input {
    width:100%; padding:.28rem .4rem; border:1px solid var(--border);
    border-radius:6px; font:inherit; text-align:right;
  }
  .pk-pcs  { width:88px; }
  .pk-desc { min-width:220px; }
  .pk-clamp { display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical;
              overflow:hidden; }

  .pk-head { background:var(--surface); cursor:pointer; user-select:none; }
  .pk-head td { font-weight:600; }
  .pk-chev { display:inline-block; width:1em; color:var(--muted); }
  .pk-tag  { display:inline-block; font-size:.68rem; font-weight:700;
             text-transform:uppercase; letter-spacing:.05em; color:var(--navy);
             background:#eef2ff; border-radius:99px; padding:1px 7px;
             margin-right:.5rem; }
  .pk-hdesc { color:var(--muted); font-weight:400; }
  .pk-off td { opacity:.45; }

  .pk-tools { display:flex; gap:.6rem; align-items:center; flex-wrap:wrap;
              padding:.6rem .2rem; font-size:.82rem; color:var(--muted); }
  .pk-tools .spacer { flex:1; }
  .pk-count { font-weight:700; color:var(--navy); }

  .pk-none { display:none; margin-top:.8rem; }
"""


# =============================================================================
# BUILD — the family map and the id list, both keyed on `line_id`
# =============================================================================

def families(boq: dict) -> dict:
    """
    `{header line_id: [child line_id, …]}` — boq.py's fold, keyed on ids.

    The child → header match is `boq.header_of()`, THE parent rule (same
    section, nearest above on a repeated number — ABOUT.md §3). It used to be
    a `(section, item_no)` dict here, which was section-scoped but kept the
    LAST header of a repeated number, so every child of the first folded
    under the second (30 September 2026).
    """
    lines = boq.get("line_items") or []
    fams = {}
    for li in lines:
        if li.get("is_header"):
            hlid = BQ._line_id(li.get("line_id"))
            if hlid:
                fams[hlid] = []
    for i, h in BQ.header_of(lines).items():
        if lines[i].get("is_header"):
            continue
        hlid = BQ._line_id(lines[h].get("line_id"))
        lid = BQ._line_id(lines[i].get("line_id"))
        if hlid and lid:
            fams[hlid].append(lid)
    return fams


def line_ids(boq: dict) -> list:
    """Every pickable (non-header) line id, in schedule order."""
    return [BQ._line_id(li.get("line_id")) for li in boq.get("line_items") or []
            if not li.get("is_header") and BQ._line_id(li.get("line_id"))]


# =============================================================================
# RENDER
# =============================================================================

def _qty_heads(qty_label: str, two_qty: bool) -> str:
    """The quantity heading(s): one, or the challan's Mtr and Nos pair."""
    if not two_qty:
        return f'<th class="pk-in">{qty_label}</th>'
    return (f'<th class="pk-in">{DQ.MTR_LABEL}</th>'
            f'\n              <th class="pk-in">{DQ.NOS_LABEL}</th>')


def _qty_cells(lid: str, li: dict, qty_of: dict, avail_txt: str,
               two_qty: bool) -> str:
    """The challan's two boxes for one line (`dcqty.py`)."""
    got = (qty_of or {}).get(lid)
    if isinstance(got, dict):
        mtr, nos = str(got.get("mtr") or ""), str(got.get("nos") or "")
    else:
        q = avail_txt if got is None else str(got)
        mtr, nos = (q, "") if DQ.unit_class(li.get("unit")) == "mtr" else ("", q)
    return (f'<td class="pk-in"><input type="text" inputmode="decimal" id="qm_{lid}"'
            f' value="{P.esc(mtr)}" aria-label="Quantity in metres"/></td>'
            f'\n          <td class="pk-in"><input type="text" inputmode="decimal" id="qn_{lid}"'
            f' value="{P.esc(nos)}" aria-label="Quantity in numbers"/></td>')


def rows_html(boq: dict, chosen: set = None, qty_of: dict = None,
              with_pcs: bool = False, qty_aria: str = "Quantity",
              with_rate: bool = False, rate_of: dict = None,
              rate_aria: str = "Rate", pcs_of: dict = None,
              with_make: bool = False, make_of: dict = None,
              with_image: bool = False, image_of: dict = None,
              two_qty: bool = False) -> str:
    """
    One row per BOQ line, every box ticked unless a rejected POST says otherwise.

    `two_qty` (17 Nov 2026, §0 eighty-second block — the delivery challan
    only) replaces the one quantity box with Qty (Mtr) and Qty (Nos)
    (`dcqty.py`). The schedule's quantity prefills the box matching the
    line's unit and the other opens blank. `qty_of` may then carry
    `{"mtr": …, "nos": …}` per line; a plain value is placed by the unit.

    **Ticked by default**, because most documents raised from a schedule cover
    the whole schedule and a form that opens with 97 empty boxes makes the
    common case the expensive one. The operator unticks down to what they want.

    A folded row is **hidden, never removed** — exactly `ra._claim_rows()`'s
    rule and for exactly its reason: what saves must not depend on what the
    operator happened to have expanded open.

    `with_pcs` adds the draft PO's second count column (pieces of pipe against
    metres of it, DOMAIN.md §5.2). Nothing on a BOQ line holds one, so it is
    typed on the form and blank is normal. It is a flag rather than a shape
    because exactly one of the two consumers has that column.

    `qty_aria` is the quantity input's accessible name, passed in rather than
    derived from the column label: the draft PO's column reads `Order qty` and
    its input announces `Order quantity`, and preserving that is the whole
    point of extracting this without moving a byte.

    `with_rate` adds the real purchase order's rate box, **prefilled from the
    BOQ line's `supply_base_rate`** — what the job was costed at, and therefore
    the right opening figure for what we expect to pay. It is a suggestion and
    never an imposition: the box is editable and `purchase.py` stores what comes
    back, which is `purchase.fillRate()`'s own rule about a catalogue price and
    `/boq/create`'s about an escalated rate.

    ⚠ **A `None` base rate prefills BLANK, not `0.00`.** On a BOQ line `None`
      means the rate was negotiated directly rather than escalated (ABOUT.md §3
      property 6); collapsing it to zero here would open the form stating that
      the material is free.

    ⚠ **The INSTALLATION track is never read.** `install_base_rate` is labour,
      not purchased goods, and a material PO has no business carrying it — see
      `purchase.INCLUDE_INSTALL_TRACK`.

    `pcs_of` (18 October 2026) prefills the Pcs box per line — Import from
    Excel on a draft PO, whose sheet may carry a pieces column. None emits the
    blank box this function always emitted, so `/po/create` is byte-identical
    without it.

    `with_make` (26 October 2026) adds the Make box after the description;
    `make_of` prefills it — a rejected POST, or Import from Excel. No BOQ line
    carries a make, so it otherwise opens blank.
    """
    fams = families(boq)
    child_of = {kid: h for h, kids in fams.items() for kid in kids}
    # The header row's colspan covers every column after Item. Computed rather
    # than written down, so a flag cannot silently leave a row one cell short —
    # `boq.py`'s rule about spans derived from `n_supply_cols` (ABOUT.md §5).
    # ⚠ **The picture column is drawn only where the library can offer
    #   something** (29 Oct 2026, §0 fifty-ninth block, B2) —
    #   `lineimage.sheet_has_images()`'s rule one form along. On a schedule
    #   whose items are in nobody's library this picker is byte-for-byte what
    #   it was, which is what keeps `/po/create`'s pinned golden still.
    with_image = bool(with_image) and _LI().grid_has_offers(
        boq.get("line_items") or [])
    span = str(4 + (1 if with_pcs else 0) + (1 if with_rate else 0)
               + (1 if with_make else 0) + (1 if with_image else 0)
               + (1 if two_qty else 0))
    out = []

    for li in boq.get("line_items") or []:
        lid = BQ._line_id(li.get("line_id"))
        if not lid:
            continue
        item_raw = BQ._item_no(li.get("item_no"))
        item = P.esc(item_raw)
        raw_desc = str(li.get("description") or "")

        if li.get("is_header"):
            kids = fams.get(lid) or []
            tag = (f'<span class="pk-tag">spec &middot; {len(kids)} '
                   f'item{"" if len(kids) == 1 else "s"}</span>') if kids else \
                  '<span class="pk-tag">spec</span>'
            click = (f' id="head_{lid}" data-open="0" '
                     f'onclick="toggleFamily(\'{lid}\')"') if kids else ""
            chev = (f'<span class="pk-chev" id="chev_{lid}">&#9656;</span>'
                    if kids else '<span class="pk-chev"></span>')
            out.append(
                f'<tr class="pk-head is-spec"{click}>'
                f'<td class="pk-tick"></td>'
                f'<td class="pk-no">{chev}{item}</td>'
                f'<td colspan="{span}">{tag}'
                f'<span class="pk-hdesc" title="{P.esc(raw_desc)}">'
                f'{P.esc(raw_desc[:110])}</span></td></tr>')
            continue

        parent = child_of.get(lid)
        hide = ' style="display:none;"' if parent else ""
        cls = " is-child" if parent else ""
        # ⚠ A BLANK BOQ quantity (an as-is BOQ, 6 October 2026, the §0
        #   forty-fifth block, A6) shows blank and PREFILLS blank — on the
        #   challan, the draft PO, the purchase order and the measurement
        #   sheet alike — never "0", a figure the schedule does not state.
        raw_qty = li.get("total_qty")
        avail_txt = "" if raw_qty is None else BQ._fmt_qty(float(raw_qty))
        ticked = " checked" if (chosen is None or lid in chosen) else ""
        qty_val = (qty_of or {}).get(lid)
        qty_val = avail_txt if qty_val is None else P.esc(qty_val)
        pcs_val = P.esc((pcs_of or {}).get(lid) or "")
        pcs_cell = (f"""
          <td class="pk-pcs"><input type="text" inputmode="numeric" id="p_{lid}"
              value="{pcs_val}" aria-label="Pieces"/></td>""") if with_pcs else ""

        rate_cell = ""
        if with_rate:
            rate_val = (rate_of or {}).get(lid)
            if rate_val is None:
                base = li.get("supply_base_rate")
                # `None` is "negotiated directly", not zero — it opens blank.
                rate_val = "" if base is None else f"{float(base):.2f}"
            rate_cell = (f"""
          <td class="pk-rate"><input type="text" inputmode="decimal" id="r_{lid}"
              value="{P.esc(rate_val)}" aria-label="{P.esc(rate_aria)}"/></td>""")

        make_cell = ""
        if with_make:
            # ⚠ **PRESENCE, not truthiness** (29 October 2026, §0 fifty-ninth
            #   block, A3). `make_of` arrives from a rejected POST carrying an
            #   entry for every line the operator touched, **including `""`
            #   for one they deliberately CLEARED** — re-prefilling that from
            #   the schedule would put the box back after somebody emptied it.
            #   A line with no entry at all has not been typed in, and the
            #   schedule's own remark is the prefill.
            if lid in (make_of or {}):
                make_val = P.esc(str((make_of or {}).get(lid) or "")[:MAKE_MAX])
                pre = ""
            else:
                # The importer's own "Make: Jindal", read by `boq.py`'s one
                # pattern and nothing wider — §7 gap 81, closed by
                # instruction. No match is a blank box.
                make_val = P.esc(BQ.make_from_remark(li.get("remark"))[:MAKE_MAX])
                pre = (' data-prefill="1" title="Prefilled from this line&#39;s'
                       ' import remark on the schedule &mdash; edit or clear it"'
                       if make_val else "")
            make_cell = (f"""
          <td class="pk-make"><input type="text" id="m_{lid}" value="{make_val}"
              maxlength="{MAKE_MAX}" aria-label="Make" style="{_MAKE_INPUT_STYLE}"{pre}/></td>""")

        # ── The item's PICTURE, from the library (29 October 2026, §0
        #    fifty-ninth block, B2). A `<select>` and never a file box: see
        #    `lineimage.select_html()` for the measured reason. Drawn only
        #    where the item has something to offer, so a schedule whose items
        #    are not in the library renders byte-for-byte what it did — which
        #    is what keeps `/po/create`'s pinned golden still.
        img_cell = ""
        if with_image:
            picked = (image_of or {}).get(lid)
            probe = {"part_no": item_raw, "description": raw_desc}
            if picked is not None:
                probe = dict(probe)
                probe[_LI().KEY] = _LI().valid_id(picked)
                _LI().name_on(probe, _LI().library_name_of(probe, picked))
            sel = _LI().select_html(probe, f"img_{lid}", "Picture",
                                    style=_IMG_SELECT_STYLE,
                                    el_id=f"img_{lid}")
            img_cell = f'\n          <td class="pk-img">{sel}</td>' if sel else (
                '\n          <td class="pk-img"></td>')

        out.append(f"""
        <tr class="pk-row{cls}" id="row_{lid}"{hide}>
          <td class="pk-tick"><input type="checkbox" id="c_{lid}"{ticked}
              onchange="tick('{lid}')" aria-label="Include this line"/></td>
          <td class="pk-no">{item}</td>
          <td class="pk-desc"><span class="pk-clamp" title="{P.esc(raw_desc)}">
              {P.esc(" ".join(raw_desc.split()))}</span></td>{make_cell}{img_cell}
          <td class="pk-unit">{P.esc(li.get("unit") or "")}</td>
          <td class="pk-avail">{avail_txt}</td>
          {_qty_cells(lid, li, qty_of, avail_txt, two_qty) if two_qty else f'''<td class="pk-in"><input type="text" inputmode="decimal" id="q_{lid}"
              value="{qty_val}" aria-label="{P.esc(qty_aria)}"/></td>'''}{pcs_cell}{rate_cell}
        </tr>""")
    return "".join(out)


# The JavaScript, as a template with three substitution points.
#
# Substitution rather than an f-string because the body is full of literal
# braces — this is browser JavaScript, not CSS inside an f-string — and because
# the three points are the only things that genuinely differ between the two
# consumers: the hidden field the payload lands in, the noun the refusal
# comment uses, and whether a Pcs value is collected.
_JS_TEMPLATE = r"""
<script>
function el(id) { return document.getElementById(id); }

/* ── The fold ────────────────────────────────────────────────────────────
   Ported from ra.py, which ported it from boq.py. Open/closed state lives on
   the HEADER ROW keyed by its line_id, never in a map keyed by row index:
   two rows in one section can share an item number, so an index key desyncs
   the moment anything moves.

   A folded row is HIDDEN, not removed. Every input stays in the document, and
   saveJSON() below reads values and never visibility. */
function isFamilyOpen(h) {
  var head = el('head_' + h);
  return !!(head && head.getAttribute('data-open') === '1');
}
function setFamily(h, open) {
  var head = el('head_' + h);
  if (!head) return;
  head.setAttribute('data-open', open ? '1' : '0');
  var chev = el('chev_' + h);
  if (chev) chev.textContent = open ? '▾' : '▸';
  var kids = FAMILIES[h] || [];
  /* While the filter is on, it decides what shows; the fold state is kept
     and comes back when the filter is cleared. */
  if (PK_ON) return;
  for (var i = 0; i < kids.length; i++) {
    var row = el('row_' + kids[i]);
    if (row) row.style.display = open ? '' : 'none';
  }
}
function toggleFamily(h) { setFamily(h, !isFamilyOpen(h)); }
function setAllFamilies(open) {
  for (var h in FAMILIES) {
    if (Object.prototype.hasOwnProperty.call(FAMILIES, h)) setFamily(h, open);
  }
}
function expandAll()   { setAllFamilies(true); }
function collapseAll() { setAllFamilies(false); }

/* ── The ticks ───────────────────────────────────────────────────────────
   Select-all and clear-all act on EVERY line, folded or not, for the same
   reason folding does not change the payload: what the operator can see must
   not decide what they ordered. ⚠ The one exception is the FILTER (1 Dec
   2026): while it is on, they act on the lines it shows, because "type pipe,
   tick all" is the whole point of it. A filtered-out line keeps its tick. */
function tick(lid) {
  var row = el('row_' + lid), c = el('c_' + lid);
  if (row && c) row.className = row.className.replace(/ pk-off/g, '')
                              + (c.checked ? '' : ' pk-off');
  count();
}
function setAll(on) {
  for (var i = 0; i < LINE_IDS.length; i++) {
    if (PK_ON && !pkShown(LINE_IDS[i])) continue;
    var c = el('c_' + LINE_IDS[i]);
    if (c) { c.checked = on; tick(LINE_IDS[i]); }
  }
}
function selectAll() { setAll(true); }
function clearAll()  { setAll(false); }

function count() {
  var n = 0;
  for (var i = 0; i < LINE_IDS.length; i++) {
    var c = el('c_' + LINE_IDS[i]);
    if (c && c.checked) n++;
  }
  el('pk-count').textContent = n + (n === 1 ? ' line' : ' lines');
  var warn = el('pk-none');
  if (warn) warn.style.display = n ? 'none' : '';
  var shown = el('pk-shown');
  if (shown) {
    if (PK_ON) {
      var rows = pkRows(), v = 0;
      for (var k = 0; k < rows.length; k++) { if (rows[k].pass) v++; }
      shown.textContent = 'Showing ' + v + ' of ' + rows.length + ' lines, '
                        + n + ' ticked in total';
    } else { shown.textContent = ''; }
  }
}

/* ── The filter (1 Dec 2026, CLIENT_CHANGES.md §0 ninety-fourth block) ──
   Same matching as every item dropdown (itemfind.py: every word must match,
   one letter matches a word's START). It HIDES rows and nothing else: a
   hidden line keeps its tick and its boxes, and saveJSON() below reads
   values, never visibility — so what posts does not depend on the filter.
   A child line is found by its own text AND its specification's, so
   "pipe 150" finds a "150 mm dia" row under an MS pipe clause. */
var PK_ON = false, PK_ROWS = null;
function pkRows() {
  if (PK_ROWS) return PK_ROWS;
  var parent = {};
  for (var h in FAMILIES) {
    if (!Object.prototype.hasOwnProperty.call(FAMILIES, h)) continue;
    for (var j = 0; j < FAMILIES[h].length; j++) parent[FAMILIES[h][j]] = h;
  }
  PK_ROWS = [];
  for (var i = 0; i < LINE_IDS.length; i++) {
    var lid = LINE_IDS[i], row = el('row_' + lid);
    if (!row) continue;
    var no = row.querySelector('.pk-no'), d = row.querySelector('.pk-clamp');
    var t = (no ? no.textContent : '') + ' ' + (d ? (d.getAttribute('title') || d.textContent) : '');
    var hd = parent[lid] ? el('head_' + parent[lid]) : null;
    var hdesc = hd ? hd.querySelector('.pk-hdesc') : null;
    if (hdesc) t += ' ' + (hdesc.getAttribute('title') || hdesc.textContent);
    PK_ROWS.push({lid: lid, el: row, parent: parent[lid] || null,
                  hay: window.itemFind ? itemFind.norm(t) : t.toLowerCase(), pass: true});
  }
  return PK_ROWS;
}
function pkShown(lid) {
  var row = el('row_' + lid);
  return !!(row && row.style.display !== 'none');
}
function pkFilter() {
  var box = el('pk-find');
  if (!box || !window.itemFind) return;
  var rows = pkRows(), got = itemFind.filterRows(rows, box.value);
  PK_ON = got.active;
  var sec = box.closest('.form-section');
  var heads = sec ? sec.querySelectorAll('tr.pk-head') : [];
  var live = {}, i;
  for (i = 0; i < rows.length; i++) {
    var r = rows[i];
    if (PK_ON) {
      r.el.style.display = r.pass ? '' : 'none';
      if (r.pass && r.parent) live[r.parent] = 1;
    } else {
      r.el.style.display = (r.parent && !isFamilyOpen(r.parent)) ? 'none' : '';
    }
  }
  for (i = 0; i < heads.length; i++) {
    var hid = heads[i].id ? heads[i].id.replace(/^head_/, '') : '';
    heads[i].style.display = (!PK_ON || (hid && live[hid])) ? '' : 'none';
  }
  count();
}
function pkClear() {
  var box = el('pk-find');
  if (!box) return;
  box.value = '';
  pkFilter();
  box.focus();
}

/* Only ticked lines are posted. The server refuses an empty selection rather
   than writing an empty __DOC_WORD__ — this is a courtesy to the wire, not the rule. */
function saveJSON() {
  var lines = [];
  for (var i = 0; i < LINE_IDS.length; i++) {
    var lid = LINE_IDS[i], c = el('c_' + lid);
    if (!c || !c.checked) continue;
    lines.push({line_id: lid,
                __QTY_FIELD____PCS_FIELD____RATE_FIELD____MAKE_FIELD____IMAGE_FIELD__});
  }
  el('__PAYLOAD_ID__').value = JSON.stringify({lines: lines});
  return true;
}

count();
</script>
"""

_PCS_FIELD = """,
                pcs: (el('p_' + lid) || {}).value || ''"""

_RATE_FIELD = """,
                rate: (el('r_' + lid) || {}).value || ''"""

_MAKE_FIELD = """,
                make: (el('m_' + lid) || {}).value || ''"""

# The item's picture, chosen from the library (29 Oct 2026, §0 fifty-ninth
# block, B2). A `<select>`'s value, so the payload carries an ID and never
# bytes — `lineimage.select_html()` has the measured reason.
_IMAGE_FIELD = """,
                image: (el('img_' + lid) || {}).value || ''"""


_QTY_FIELD = "qty: (el('q_' + lid) || {}).value || ''"

# The challan's two columns (17 Nov 2026, §0 eighty-second block, dcqty.py).
_TWO_QTY_FIELD = ("qty_mtr: (el('qm_' + lid) || {}).value || '',\n"
                  "                qty_nos: (el('qn_' + lid) || {}).value || ''")


def js(payload_id: str, doc_word: str, with_pcs: bool = False,
       with_rate: bool = False, with_make: bool = False,
       with_image: bool = False, two_qty: bool = False) -> str:
    """The fold, the ticks and the payload builder, wired to one form."""
    return (_JS_TEMPLATE
            .replace("__DOC_WORD__", doc_word)
            .replace("__QTY_FIELD__", _TWO_QTY_FIELD if two_qty else _QTY_FIELD)
            .replace("__PCS_FIELD__", _PCS_FIELD if with_pcs else "")
            .replace("__RATE_FIELD__", _RATE_FIELD if with_rate else "")
            .replace("__MAKE_FIELD__", _MAKE_FIELD if with_make else "")
            .replace("__IMAGE_FIELD__", _IMAGE_FIELD if with_image else "")
            .replace("__PAYLOAD_ID__", payload_id))


def grid_html(boq: dict, *, title: str, intro_html: str, qty_label: str,
              qty_aria: str, empty_note: str, payload_id: str, doc_word: str,
              chosen: set = None, qty_of: dict = None,
              with_pcs: bool = False, avail_label: str = "In BOQ",
              with_rate: bool = False, rate_of: dict = None,
              rate_label: str = "Rate", rate_aria: str = "Rate",
              pcs_of: dict = None, with_make: bool = False,
              make_of: dict = None, with_image: bool = False,
              image_of: dict = None, two_qty: bool = False) -> str:
    """
    The whole grid as one form section — tools bar, table, refusal band, and
    the script that drives them.

    Everything a reader sees is passed in. `title`, `intro_html`, `qty_label`
    and `empty_note` are the document's own words; a purchase order and a
    delivery challan say different things about the same grid, and hard-coding
    either one here is how a shared component starts lying about the page it is
    on.
    """
    pcs_head = ('\n              <th class="pk-pcs">Pcs</th>') if with_pcs else ""
    rate_head = (f'\n              <th class="pk-rate">{rate_label}</th>'
                 if with_rate else "")
    make_head = ('\n              <th class="pk-make" style="width:120px;">Make</th>'
                 if with_make else "")
    # The item's picture, from the library (29 Oct 2026, §0 fifty-ninth block,
    # B2). Styled on the element, `pk-make`'s reason: `PICKER_CSS` is hashed
    # by `/po/create`'s pinned golden.
    with_image = bool(with_image) and _LI().grid_has_offers(
        boq.get("line_items") or [])
    img_head = ('\n              <th class="pk-img" style="width:150px;">Picture</th>'
                if with_image else "")
    return f"""
      <div class="form-section">
        <div class="section-title">{title}</div>
{intro_html}
        <div class="pk-tools">
          <button type="button" class="btn btn-ghost" onclick="selectAll()">Select all</button>
          <button type="button" class="btn btn-ghost" onclick="clearAll()">Clear all</button>
          <button type="button" class="btn btn-ghost" onclick="expandAll()">Expand all</button>
          <button type="button" class="btn btn-ghost" onclick="collapseAll()">Collapse all</button>
          <span class="spacer"></span>
          <span><span class="pk-count" id="pk-count">0 lines</span> selected</span>
        </div>
        <div class="pk-find">
          <input type="text" id="pk-find" autocomplete="off" oninput="pkFilter()"
                 onkeydown="if (event.key === 'Enter') event.preventDefault();"
                 placeholder="Filter lines, e.g. pipe 50" aria-label="Filter the lines"/>
          <button type="button" class="pk-find-x" onclick="pkClear()"
                  title="Clear the filter" aria-label="Clear the filter">&#215;</button>
          <span class="pk-shown" id="pk-shown"></span>
        </div>
        <div class="pk-wrap">
          <table class="pk-table">
            <thead><tr>
              <th class="pk-tick"></th>
              <th class="pk-no">Item</th>
              <th class="pk-desc">Description</th>{make_head}{img_head}
              <th class="pk-unit">Unit</th>
              <th class="pk-avail">{avail_label}</th>
              {_qty_heads(qty_label, two_qty)}{pcs_head}{rate_head}
            </tr></thead>
            <tbody>{rows_html(boq, chosen, qty_of, with_pcs, qty_aria,
                              with_rate, rate_of, rate_aria, pcs_of,
                              with_make, make_of, with_image,
                              image_of, two_qty)}</tbody>
          </table>
        </div>
        <div class="alert alert-error pk-none" id="pk-none">
          {empty_note}
        </div>
      </div>
      <script>
        var LINE_IDS = {BQ._json_for_script(line_ids(boq))};
        var FAMILIES = {BQ._json_for_script(families(boq))};
      </script>
      {js(payload_id, doc_word, with_pcs, with_rate, with_make, with_image,
          two_qty)}{IF.assets()}"""


# =============================================================================
# POST PARSING — only the lines that were ticked
# =============================================================================

def picked_lines(raw: str, boq: dict, *, empty_msg: str, cap_msg: str,
                 max_lines: int = None, with_pcs: bool = False,
                 with_rate: bool = False, with_make: bool = False,
                 with_image: bool = False, two_qty: bool = False) -> tuple:
    """
    Returns `(items, error)` — the BOQ lines that were **ticked**, snapshotted.

    Matching is on **`line_id`** and never on `item_no` (CLIENT_CHANGES.md
    §1.4): item numbers restart per section and the client's own section A
    carries item 17 twice. A posted row whose id is not on this BOQ is dropped
    rather than guessed at.

    Specification headers come across with their family, carrying **no
    quantity** — they are the clause the sizes under them are described by, and
    the person reading the document needs it (DOMAIN.md §2.2). They are not
    themselves pickable, so they are never ticked and never counted toward the
    line total.

    ⚠ **The keys read off a BOQ line are `description` and `is_header`.** They
      are not `desc` and not `type`. `po_draft` read the wrong two and
      snapshotted every row with an empty description; two of its three tests
      passed against that, because they asserted `"" in html`.

    `with_rate` carries the rate box back off the form as a float on each
    non-header row. A **blank or unparseable** box falls back to the BOQ's
    `supply_base_rate`, and a missing base rate falls back to `0.0` — exactly
    the quantity's rule one field over, and for its reason: the prefill is what
    the operator saw, so an empty box means "as offered", never "free".

    `with_make` carries the Make box back as `make` on a non-header row,
    trimmed to `MAKE_MAX` — and **absent when blank**, so a line nobody gave a
    make carries no empty key. A specification header never has one.
    """
    if max_lines is None:
        max_lines = BQ.MAX_LINES
    try:
        payload = json.loads(raw or "{}")
        rows = payload.get("lines") or []
    except (ValueError, TypeError):
        return [], "The line selection did not survive the round trip. Nothing was saved."

    if not isinstance(rows, list):
        return [], "The line selection did not survive the round trip. Nothing was saved."

    by_lid = {}
    for li in boq.get("line_items") or []:
        lid = BQ._line_id(li.get("line_id"))
        if lid:
            by_lid[lid] = li

    # Which ids the operator actually ticked.
    picked, qty_of, rate_of, make_of, img_of = [], {}, {}, {}, {}
    pair_of = {}     # two_qty: {lid: (raw_mtr, raw_nos)} when the row posted them
    for row in rows:
        if not isinstance(row, dict):
            continue
        lid = BQ._line_id(row.get("line_id"))
        if not lid or lid not in by_lid:
            continue
        picked.append(lid)
        qty_of[lid] = row.get("qty")
        if two_qty and ("qty_mtr" in row or "qty_nos" in row):
            pair_of[lid] = (row.get("qty_mtr"), row.get("qty_nos"))
        rate_of[lid] = row.get("rate")
        make_of[lid] = row.get("make")
        img_of[lid] = row.get("image")

    if not picked:
        return [], empty_msg
    if len(picked) > max_lines:
        return [], (f"{len(picked)} lines selected; the limit is "
                    f"{max_lines}. {cap_msg}")

    chosen = set(picked)

    # Walk the BOQ in ORDER rather than the posted list, so the document reads
    # in schedule order however the browser happened to serialise it. A header
    # is carried whenever one of its children was ticked.
    #
    # Which header a ticked child carries is `boq.header_of()` — THE parent
    # rule, so a repeated header number carries only the child's own header.
    lines = boq.get("line_items") or []
    heads = BQ.header_of(lines)
    wanted_headers = set()
    for i, li in enumerate(lines):
        if li.get("is_header"):
            continue
        if BQ._line_id(li.get("line_id")) in chosen and i in heads:
            wanted_headers.add(heads[i])

    extra = {"pcs": ""} if with_pcs else {}
    if with_rate:
        # A specification header carries the clause and no money — the same
        # reason it carries no quantity. Present and zero rather than absent, so
        # every row this function returns has one shape.
        extra = {**extra, "rate": 0.0}
    items = []
    for idx, li in enumerate(lines):
        lid = BQ._line_id(li.get("line_id"))
        if li.get("is_header"):
            if idx in wanted_headers:
                items.append({
                    "line_id": lid,
                    "is_header": True,
                    "item_no": BQ._item_no(li.get("item_no")),
                    "description": str(li.get("description") or ""),
                    "unit": "", "qty": 0.0, **extra,
                })
            continue
        if lid not in chosen:
            continue
        # The quantity is editable on the form and defaults to the BOQ's. A
        # blank or unparseable box falls back to the schedule's figure rather
        # than to zero: zero would be a silent instruction to move nothing.
        qty = BQ._num(qty_of.get(lid), None)
        if qty is None or qty < 0:
            qty = float(li.get("total_qty") or 0.0)
        row = {
            "line_id": lid,
            "is_header": False,
            "item_no": BQ._item_no(li.get("item_no")),
            "description": str(li.get("description") or ""),
            "unit": str(li.get("unit") or ""),
            "qty": float(qty),
            **extra,
        }
        if two_qty:
            # The challan's two columns (17 Nov 2026, §0 eighty-second block).
            # A row posted with both boxes is read as typed; a row posted with
            # the one `qty` (Import from Excel, an older client) is placed by
            # the line's unit. `qty` becomes the billing quantity either way.
            if lid in pair_of:
                mtr, nos, err = DQ.parse_pair(
                    *pair_of[lid],
                    what=f"item {row['item_no'] or '(unnumbered)'}")
                if err:
                    return [], err
            else:
                mtr, nos = DQ.split(qty, row["unit"])
            DQ.stamp(row, mtr, nos)
        if with_rate:
            # The prefill is the SUPPLY base rate. The installation track is
            # labour and is never read here — purchase.INCLUDE_INSTALL_TRACK.
            rate = BQ._num(rate_of.get(lid), None)
            if rate is None or rate < 0:
                base = li.get("supply_base_rate")
                rate = 0.0 if base is None else float(base)
            row["rate"] = float(rate)
        if with_make:
            make = str(make_of.get(lid) or "").strip()[:MAKE_MAX]
            if make:
                row["make"] = make
        if with_image:
            # ⚠ **The library decides what is allowed, not the POST**
            #   (29 October 2026, §0 fifty-ninth block, B2). `apply_choice()`
            #   refuses an id that is not the minted shape, has no file on
            #   disk, or is not in THIS item's library — so a crafted payload
            #   cannot attach an arbitrary stored picture to a line. The NAME
            #   is snapshotted with it; nothing is written for a line with no
            #   picture.
            _LI().apply_choice(row, img_of.get(lid), row)
        items.append(row)
    return items, ""
