"""
ai/drafts.py — "make me a challan for this": the AI fills a DRAFT FORM, a
person checks it and presses Save (9 December 2026, CLIENT_CHANGES.md §0
ninety-sixth block).

SF's three office staff left on 7 December 2026 and the Director now raises
documents himself, mostly by speaking Marathi. This module turns one request —
typed, or spoken through the browser's microphone — into the document's own
create form, prefilled.

    request ─► router.draft_kind()   which document (keywords, Marathi too)
            ─► docs/<kind>.md         that document's ONE page: how SF makes it
            ─► lookups               find the BOQ, its lines, the party, the
                                     project, the spec — read-only, by name
            ─► submit_<kind>         the model hands back ONE JSON draft
            ─► validate()            every id must exist, every qty a number;
                                     one retry on the strong model with the
                                     problems listed
            ─► the log row            the draft is kept on its `ai_calls` row
            ─► GET /ask/draft/<id>    renders the document's create form through
                                     its `imported=` seam (docimport's seam)

⚠ **The AI never saves a document.** It never calls a POST, never mints a
  number and never writes a business record. The form it fills is the form a
  person fills, and Save is still pressed by a person — every rule of that
  form (permissions, numbering, quantity caps, round-off) runs on that Save
  exactly as on a typed one.
⚠ **The model never invents an id.** Lines, parties, projects and spec items
  are chosen from what the lookups returned; `validate()` drops nothing
  silently — an unknown id is a problem sent back to the model, and a second
  failure is shown to the user.
⚠ **Read-only lookups.** Nothing in this module writes STORE except the
  caller's own `ai_calls` row (agent.py).
"""

import json
import os
import re

from werkzeug.datastructures import MultiDict

from store import STORE

DOCS_DIR = os.path.join(os.path.dirname(__file__), "docs")
MAX_STEPS = 7
MAX_LOOKUP_ROWS = 25

DRAFT_RULES = """You fill in a DRAFT document inside the business app of Samruddhi Fire,
a fire-protection project contractor in Navi Mumbai, India. The user is the Director.
He often speaks Marathi or Hinglish; the request may be in Devanagari, and English trade
words may be written in Devanagari (for example "बॉल व्हॉल्व्ह" is "ball valve",
"डीसी" is "DC", "बीओक्यू" is "BOQ"). Read it that way.

Rules:
1. Use the lookup tools to find every BOQ, line, party, project and item you put in the
   draft. Only use ids the tools returned. Never invent an id, a rate or a quantity.
2. Quantities and amounts come only from the user's words. If the user did not say a
   quantity, leave it out; the person will fill it in on the form.
3. When a lookup returns several close matches and the words do not decide, pick none and
   say so in the "questions" field of the draft. Do not guess between two real things.
4. Finish by calling the submit tool exactly once with the whole draft. The draft opens as
   a form the Director checks and saves himself; you do not save anything.
5. Keep "questions" short, in the user's language.
"""


# =============================================================================
# SMALL HELPERS (shared with ai_tools' matching rules)
# =============================================================================

def _words(s) -> list:
    return [w for w in "".join(c.lower() if c.isalnum() else " " for c in str(s or "")).split() if w]


def _score(text: str, query: str) -> int:
    hay = set(_words(text))
    return sum(1 for w in _words(query) if w in hay or any(h.startswith(w) for h in hay))


def _best(rows: list, text_of, query: str, cap: int = MAX_LOOKUP_ROWS) -> list:
    if not query.strip():
        return rows[:cap]
    scored = [(_score(text_of(r), query), i, r) for i, r in enumerate(rows)]
    scored = [x for x in scored if x[0] > 0]
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [r for _s, _i, r in scored[:cap]]


def _num(v):
    try:
        f = float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return None
    return f if f == f else None


def _num_text(f) -> str:
    return "" if f is None else (str(int(f)) if f == int(f) else f"{f:g}")


# =============================================================================
# LOOKUPS — read-only, by name
# =============================================================================

def _tips() -> dict:
    import boq as BQ
    gone = BQ.superseded_ids()
    return {bid: b for bid, b in (STORE.get("boqs") or {}).items() if bid not in gone}


def find_boq(query: str = "", **_):
    rows = [{"boq_id": bid, "boq": b.get("ref"), "revision": b.get("rev_no"),
             "project": b.get("project_name"), "client": b.get("account_name"),
             "site": b.get("site_location")}
            for bid, b in sorted(_tips().items(), key=lambda kv: str(kv[1].get("ref") or ""))]
    hits = _best(rows, lambda r: f"{r['boq']} {r['project']} {r['client']} {r['site']}", query)
    return {"rows": hits, "total_rows": len(rows),
            "note": "Current revisions only. Use boq_id in the draft."}


def boq_lines(boq_id: str = "", query: str = "", **_):
    b = _tips().get(str(boq_id or ""))
    if not b:
        return {"error": "No current BOQ has that boq_id. Call find_boq first."}
    import boq as BQ
    rows = []
    for li in b.get("line_items") or []:
        if not isinstance(li, dict) or li.get("is_header"):
            continue
        lid = BQ._line_id(li.get("line_id"))
        if not lid:
            continue
        rows.append({"line_id": lid, "item": li.get("item_no"),
                     "description": " ".join(str(li.get("description") or "").split())[:160],
                     "unit": li.get("unit"), "boq_qty": li.get("total_qty")})
    hits = _best(rows, lambda r: f"{r['item']} {r['description']}", query)
    return {"boq": b.get("ref"), "rows": hits, "total_lines": len(rows),
            "note": "Use line_id. Several lines can share an item number."}


def find_party(query: str = "", kind: str = "", **_):
    import address as AD
    want = str(kind or "").strip().lower()
    rows = []
    for aid, a in (STORE.get("addresses") or {}).items():
        if want and str(a.get("type") or "") != want:
            continue
        rows.append({"party_id": aid, "name": a.get("company") or a.get("label"),
                     "label": a.get("label"),
                     "type": AD.ADDRESS_TYPES.get(a.get("type"), a.get("type")),
                     "gstin": a.get("gstin"), "city": a.get("city")})
    hits = _best(rows, lambda r: f"{r['name']} {r['label']} {r['city']} {r['gstin']}", query)
    return {"rows": hits, "total_rows": len(rows),
            "note": "Address book. Use party_id in the draft."}


def find_project(query: str = "", **_):
    rows = [{"project_id": pid, "project": p.get("name"), "client": p.get("client")}
            for pid, p in (STORE.get("projects") or {}).items()]
    return {"rows": _best(rows, lambda r: f"{r['project']} {r['client']}", query),
            "total_rows": len(rows)}


def find_item(query: str = "", **_):
    import buypick as BYP
    BYP.ensure_seeded()
    rows = [{"pick": e["value"], "name": e["name"], "unit": e.get("unit") or ""}
            for e in BYP.spec_entries()]
    return {"rows": _best(rows, lambda r: r["name"], query, cap=15),
            "note": "Specification library. Use pick for an extra item, or type the description."}


def charge_heads(**_):
    import charge as CH
    return {"heads": list(CH._heads())}


LOOKUPS = {
    "find_boq": (find_boq, "Find a current BOQ by its number, project, client or site.",
                 {"query": "Words from the BOQ number, project, client or site."}),
    "boq_lines": (boq_lines, "List the lines of ONE BOQ that match some words.",
                  {"boq_id": "boq_id from find_boq.",
                   "query": "Words from the item's description or its item number."}),
    "find_party": (find_party, "Find a party (client, site, vendor, contractor) in the address book.",
                   {"query": "Part of the name, city or GSTIN.",
                    "kind": "office, site, billing, shipping, vendor or contractor. Blank for any."}),
    "find_project": (find_project, "Find a project by name or client.",
                     {"query": "Part of the project's name or client."}),
    "find_item": (find_item, "Find an item in the specification library.",
                  {"query": "Words from the item, e.g. 'ball valve 25'."}),
    "charge_heads": (charge_heads, "The expense heads this company uses.", {}),
}


def _p(props: dict) -> dict:
    return {"type": "object",
            "properties": {k: {"type": "string", "description": v} for k, v in props.items()}}


def lookup_schema(names) -> list:
    return [{"name": n, "description": LOOKUPS[n][1], "parameters": _p(LOOKUPS[n][2])}
            for n in names]


def run_lookup(name: str, args: dict) -> dict:
    if name not in LOOKUPS:
        return {"error": f"No tool called {name!r}."}
    fn, _d, props = LOOKUPS[name]
    clean = {k: str(v)[:120] for k, v in (args or {}).items() if k in props and v is not None}
    return fn(**clean)


# =============================================================================
# THE KINDS — one submit schema, one validator and one prefill each
# =============================================================================

_LINE = {"type": "object", "properties": {
    "line_id": {"type": "string"}, "qty": {"type": "string", "description": "As the user said it."}},
    "required": ["line_id"]}
_EXTRA = {"type": "object", "properties": {
    "description": {"type": "string"}, "qty": {"type": "string"}, "unit": {"type": "string"},
    "pick": {"type": "string", "description": "find_item's pick, if one matched."}},
    "required": ["description"]}


def _obj(props: dict, required=()) -> dict:
    return {"type": "object", "properties": props, "required": list(required)}


_S = {"type": "string"}
_Q = {"type": "string", "description": "Anything the Director must decide, in his language."}

KINDS = {
    "dc": {
        "label": "Delivery challan", "perm": "dc.create",
        "lookups": ("find_boq", "boq_lines", "find_party", "find_project", "find_item"),
        "schema": _obj({
            "boq_id": {"type": "string", "description": "Blank for a challan with no BOQ."},
            "lines": {"type": "array", "items": _LINE},
            "extras": {"type": "array", "items": _obj({
                **_EXTRA["properties"],
                "under_line_id": {"type": "string",
                                  "description": "The BOQ line_id this extra prints under, if the user said so."}},
                ["description"])},
            "consignee_party_id": _S, "dispatch_to": _S, "dispatch_mode": _S,
            "po_no": _S, "project_id": {"type": "string", "description": "No-BOQ challan only."},
            "notes": _S, "questions": _Q}),
    },
    "inquiry": {
        "label": "Product inquiry", "perm": "po.create",
        "lookups": ("find_boq", "boq_lines", "find_party", "find_project", "find_item"),
        "schema": _obj({
            "boq_id": {"type": "string", "description": "Blank for an inquiry with no BOQ."},
            "lines": {"type": "array", "items": _obj({**_LINE["properties"], "make": _S}, ["line_id"])},
            "extras": {"type": "array", "items": _obj({**_EXTRA["properties"], "make": _S},
                                                      ["description"])},
            "vendor_party_id": _S, "project_id": _S, "notes": _S, "questions": _Q}),
    },
    "po": {
        "label": "Purchase order", "perm": "purchase.create",
        "lookups": ("find_party", "find_project", "find_item"),
        "schema": _obj({
            "vendor_party_id": _S, "project_id": _S, "delivery_to": _S, "notes": _S,
            "items": {"type": "array", "items": _obj({
                "description": _S, "qty": _S, "unit": _S, "rate": _S, "make": _S},
                ["description"])},
            "questions": _Q}),
    },
    "expense": {
        "label": "Expense", "perm": "charge.create",
        "lookups": ("find_project", "charge_heads"),
        "schema": _obj({
            "date": {"type": "string", "description": "YYYY-MM-DD; blank for today."},
            "project_id": _S, "person": _S,
            "head": {"type": "string", "description": "One of charge_heads exactly."},
            "description": _S,
            "amount": {"type": "string", "description": "The amount the user said, before GST."},
            "gst_rate": _S, "notes": _S, "questions": _Q},
            ["description"]),
    },
}


def doc_brief(kind: str) -> str:
    with open(os.path.join(DOCS_DIR, f"{kind}.md"), encoding="utf8") as fh:
        return fh.read()


def submit_schema(kind: str) -> dict:
    k = KINDS[kind]
    return {"name": f"submit_{kind}",
            "description": f"Hand back the finished {k['label']} draft. Call once, at the end.",
            "parameters": k["schema"]}


# ── validation: every id must be one the app holds ─────────────────────────

def _party(pid: str):
    return (STORE.get("addresses") or {}).get(str(pid or ""))


def validate(kind: str, d: dict) -> list:
    """The problems with a draft, in words a model can fix. [] = good."""
    d = d if isinstance(d, dict) else {}
    out = []
    bid = str(d.get("boq_id") or "").strip()
    if kind in ("dc", "inquiry"):
        boq = _tips().get(bid) if bid else None
        if bid and not boq:
            out.append(f"boq_id {bid!r} is not a current BOQ.")
        lids = set()
        if boq:
            import boq as BQ
            lids = {BQ._line_id(li.get("line_id")) for li in boq.get("line_items") or []
                    if isinstance(li, dict) and not li.get("is_header")}
        for ln in d.get("lines") or []:
            lid = str((ln or {}).get("line_id") or "")
            if not boq:
                out.append("lines were given but there is no BOQ; put them in extras instead.")
                break
            if lid not in lids:
                out.append(f"line_id {lid!r} is not a priced line of that BOQ.")
            q = (ln or {}).get("qty")
            if q not in (None, "") and (_num(q) is None or _num(q) <= 0):
                out.append(f"qty {q!r} on line {lid!r} is not a number above 0.")
        for x in d.get("extras") or []:
            if not str((x or {}).get("description") or "").strip():
                out.append("an extra item has no description.")
            q = (x or {}).get("qty")
            if q not in (None, "") and (_num(q) is None or _num(q) <= 0):
                out.append(f"extra qty {q!r} is not a number above 0.")
            u = str((x or {}).get("under_line_id") or "")
            if u and u not in lids:
                out.append(f"under_line_id {u!r} is not a line of that BOQ.")
        if not (d.get("lines") or d.get("extras")):
            out.append("the draft has no lines and no extra items.")
        for key in ("consignee_party_id", "vendor_party_id"):
            if d.get(key) and not _party(d[key]):
                out.append(f"{key} {d[key]!r} is not in the address book.")
    if kind == "po":
        if d.get("vendor_party_id") and not _party(d["vendor_party_id"]):
            out.append("vendor_party_id is not in the address book.")
        elif d.get("vendor_party_id") and (_party(d["vendor_party_id"]) or {}).get("type") != "vendor":
            out.append("vendor_party_id is not a vendor in the address book.")
        if not d.get("items"):
            out.append("a purchase order needs at least one item.")
        for it in d.get("items") or []:
            for f in ("qty", "rate"):
                v = (it or {}).get(f)
                if v not in (None, "") and (_num(v) is None or _num(v) < 0):
                    out.append(f"{f} {v!r} is not a number.")
    if kind == "expense":
        import charge as CH
        if d.get("head") and d["head"] not in CH._heads():
            out.append(f"head {d['head']!r} is not one of charge_heads.")
        a = d.get("amount")
        if a not in (None, "") and (_num(a) is None or _num(a) < 0):
            out.append(f"amount {a!r} is not a number.")
    pid = str(d.get("project_id") or "")
    if pid and pid not in (STORE.get("projects") or {}):
        out.append(f"project_id {pid!r} is not a project.")
    return out


# ── prefill: the draft as each form's `imported` seam ──────────────────────

def _party_fields(prefix: str, a: dict) -> dict:
    addr = ", ".join(x for x in (a.get("line1"), a.get("line2"), a.get("city"),
                                 a.get("state"), a.get("pincode")) if x)
    return {f"{prefix}_name": a.get("company") or a.get("label") or "",
            f"{prefix}_addr": addr}


def imported_of(kind: str, d: dict, banner_html: str) -> dict:
    """The JSON-safe `imported` dict for one kind; `extras` as [[key, value]]."""
    imp = {"kind": kind, "banner_html": banner_html, "data": {}}
    if kind in ("dc", "inquiry"):
        bid = str(d.get("boq_id") or "").strip()
        if bid:
            imp["boq_id"] = bid
            imp["chosen"] = [str(ln["line_id"]) for ln in d.get("lines") or []]
            imp["qty"] = {str(ln["line_id"]): _num_text(_num(ln.get("qty")))
                          for ln in d.get("lines") or []}
            if kind == "inquiry":
                imp["make"] = {str(ln["line_id"]): str(ln.get("make") or "")[:60]
                               for ln in d.get("lines") or [] if ln.get("make")}
        else:
            imp["noboq"] = True
            if d.get("project_id"):
                imp["data"]["project_id"] = str(d["project_id"])
        pairs = []
        for x in d.get("extras") or []:
            q = _num(x.get("qty"))
            unit = str(x.get("unit") or "")[:30]
            pairs += [["xi_desc", str(x.get("description") or "")[:500]],
                      ["xi_unit", unit], ["line_product_id", str(x.get("pick") or "")]]
            if kind == "dc":
                import dcqty as DQ
                mtr, nos = DQ.split(q or 0, unit) if q else (None, None)
                pairs += [["xi_qty_mtr", _num_text(mtr)], ["xi_qty_nos", _num_text(nos)],
                          ["xi_after", str(x.get("under_line_id") or "")]]
            else:
                pairs += [["xi_qty", _num_text(q)], ["xi_make", str(x.get("make") or "")[:60]],
                          ["xi_pcs", ""], ["xi_image", ""]]
        if pairs:
            imp["extras"] = pairs
        if kind == "dc":
            a = _party(d.get("consignee_party_id"))
            if a:
                imp["data"].update(_party_fields("consignee", a))
                imp["data"]["consignee_id"] = str(d["consignee_party_id"])
                imp["data"]["consignee_phone"] = a.get("phone") or ""
            for k in ("dispatch_to", "dispatch_mode", "po_no", "notes"):
                if d.get(k):
                    imp["data"][k] = str(d[k])
        else:
            a = _party(d.get("vendor_party_id"))
            if a:
                imp["data"].update(_party_fields("vendor", a))
                imp["data"]["vendor_id"] = str(d["vendor_party_id"])
                imp["data"]["vendor_gstin"] = a.get("gstin") or ""
            if d.get("notes"):
                imp["data"]["notes"] = str(d["notes"])
    elif kind == "po":
        pairs = []
        for it in d.get("items") or []:
            pairs += [["extra_desc", str(it.get("description") or "")[:200]],
                      ["extra_unit", str(it.get("unit") or "")[:30]],
                      ["extra_qty", _num_text(_num(it.get("qty")))],
                      ["extra_rate", _num_text(_num(it.get("rate")))],
                      ["extra_discount", ""], ["extra_hsn", ""],
                      ["extra_make", str(it.get("make") or "")[:60]]]
        imp["extra"] = pairs
        for k_src, k_dst in (("vendor_party_id", "vendor_id"), ("project_id", "project_id"),
                             ("delivery_to", "delivery_to"), ("notes", "notes")):
            if d.get(k_src):
                imp["data"][k_dst] = str(d[k_src])
    elif kind == "expense":
        for k_src, k_dst in (("date", "date"), ("project_id", "project_id"), ("person", "person"),
                             ("head", "head"), ("description", "description"),
                             ("amount", "taxable_amount"), ("gst_rate", "gst_rate"),
                             ("notes", "notes")):
            if d.get(k_src) not in (None, ""):
                imp["data"][k_dst] = str(d[k_src])
    return imp


def open_form(imp: dict):
    """Render the document's own create form with the stored prefill (a GET)."""
    kind = imp.get("kind")
    live = dict(imp)
    for key in ("extras", "extra"):
        if key in live:
            live[key] = MultiDict([tuple(p) for p in live[key]])
    if "chosen" in live:
        live["chosen"] = set(live["chosen"])
    if kind == "dc":
        import challan as DC
        return DC.create_dc(imported=live)
    if kind == "inquiry":
        import po_draft as DPO
        return DPO.create_po(imported=live)
    if kind == "po":
        import purchase as PU
        return PU.create_purchase(imported=live)
    if kind == "expense":
        import charge as CH
        return CH.new_charge(imported=live)
    return None


def banner(kind: str, request_text: str, questions: str) -> str:
    import pipeline as P
    q = (f'<div style="margin-top:.35rem;"><b>Please decide:</b> {P.esc(questions)}</div>'
         if str(questions or "").strip() else "")
    return ('<div class="alert" style="background:#eef6ff;border:1px solid #bfdbfe;'
            'color:#1e3a8a;border-radius:8px;padding:.7rem .9rem;margin-bottom:1rem;">'
            f'<div><b>Drafted by AI</b> from: &ldquo;{P.esc(request_text)}&rdquo;. '
            'Nothing is saved yet. Check every line and figure, then save it yourself.'
            f'{q}</div></div>')


def parse_args(raw) -> dict:
    if isinstance(raw, dict):
        return raw
    try:
        v = json.loads(raw or "{}")
    except ValueError:
        return {}
    return v if isinstance(v, dict) else {}
