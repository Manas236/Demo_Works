"""
tilist.py — EVERY TAX INVOICE, from every source, in one read-only list
========================================================================

26 November 2026, CLIENT_CHANGES.md §0 **ninety-second** block, client call
item 3: *"Tax invoices made against RA bills are not visible anywhere: not in
the project, not in the RA bill, not on the dashboard. The create option shows,
but after creating I can't see how many tax invoices a project has."*

A tax invoice in this app can be one of three records, and until this module
no page listed all three:

  * a record in `STORE["invoices"]` (`invoice.py`): raised from a proforma,
    from a BOQ, or standalone;
  * an RA bill carrying its own `tax_invoice_ref` (`ra.py`). A leg of a
    Supply & Installation set carries `ra.NO_TAX_INVOICE` instead and is not
    a tax invoice; its set's merged document is;
  * a merged RA tax invoice (`merged_ra.py`, `STORE["merged_ras"]`).

`rows()` reads all three RAW from STORE and returns one row per tax invoice,
each exactly once. Each row has: TI no, date, source, party, taxable, tax,
grand total, status, and a link to its print. Cancelled rows are listed
struck through and left out of every total; so are drafts, which have not
gone out.

⚠ **A top-level READ module that nothing imports** (`app.py` registers its
  blueprint and imports it for the two hooks). It imports `ra.py` only for
  the `NO_TAX_INVOICE` sentinel and reads every collection raw.
  `tests/test_import_directions.py` holds that nothing imports it. The
  project page and the dashboard get their panels through registries
  (`projectview.EXTRA_PANELS`, `dashboard.EXTRA_CARDS`) that this module
  appends to at import, so neither of those modules imports this one.
  Nothing here writes.

⚠ **The gate is per row.** An `invoice.py` row is shown to a holder of
  `invoice.view`; an RA or merged row to a holder of `ra.view`. A reader
  holding neither gets "" from both panels, so their project page and
  dashboard are byte-for-byte what they were.
"""

from datetime import date as _date

from flask import Blueprint, request, url_for

import auth
import branding as B
import pipeline as P
import ra as RA
from quotation import _inr as _qinr
from store import STORE

tilist_bp = Blueprint("tilist", __name__, url_prefix="/tax-invoices")

_esc = P.esc


def _f(v) -> float:
    try:
        return float(v or 0.0)
    except (TypeError, ValueError):
        return 0.0


def _inr(v) -> str:
    """The app's own figure: Indian grouping (24,50,946.00), as every other
    money screen prints it (`quotation._inr`)."""
    return _qinr(_f(v))


def _project_of_boq(boq_id: str) -> str:
    return str(((STORE.get("boqs") or {}).get(str(boq_id or "")) or {}).get("project_id") or "")


def _live_word(status: str) -> str:
    s = str(status or "").strip().lower()
    if s == "cancelled":
        return "cancelled"
    if s == "draft":
        return "draft"
    return "issued"


def rows(project_id: str = None) -> list:
    """
    One dict per tax invoice, newest first. Keys: kind (invoice / ra /
    merged), id, ref, date, source, party, taxable, tax, grand_total, status
    (issued / draft / cancelled), counted (bool), project_id, boq_id, link
    endpoint + id. `project_id` narrows to one project.
    """
    out = []
    for iid, t in (STORE.get("invoices") or {}).items():
        if t.get("proforma_id"):
            src = f'PI {t.get("proforma_ref") or ""}'.strip()
        elif t.get("boq_id"):
            src = f'BOQ {t.get("boq_ref") or ""}'.strip()
        else:
            src = "Direct"
        pid = str(t.get("project_id") or "") or _project_of_boq(t.get("boq_id"))
        tax = _f((t.get("tax_info") or {}).get("total"))
        out.append({"kind": "invoice", "id": iid, "ref": str(t.get("ref") or ""),
                    "date": str(t.get("date") or ""), "source": src,
                    "party": str(t.get("account_name") or ""),
                    "taxable": _f(t.get("subtotal")), "tax": tax,
                    "grand_total": _f(t.get("grand_total")),
                    "status": _live_word(t.get("status")),
                    "project_id": pid, "boq_id": str(t.get("boq_id") or ""),
                    "endpoint": "invoice.view_invoice", "perm": "invoice.view"})
    for rid, b in (STORE.get("ra_bills") or {}).items():
        ref = str(b.get("tax_invoice_ref") or "").strip()
        if not ref or ref == RA.NO_TAX_INVOICE:
            continue
        out.append({"kind": "ra", "id": rid, "ref": ref,
                    "date": str(b.get("issued_on") or b.get("date") or ""),
                    "source": f'RA{int(b.get("ra_no") or 0)} {b.get("leg") or ""}'.strip(),
                    "party": str(b.get("account_name") or ""),
                    "taxable": _f(b.get("net_payable")), "tax": _f(b.get("tax_amount")),
                    "grand_total": _f(b.get("grand_total")),
                    "status": _live_word(b.get("status")),
                    "project_id": _project_of_boq(b.get("boq_id")),
                    "boq_id": str(b.get("boq_id") or ""),
                    "endpoint": "ra.print_ra", "perm": "ra.view"})
    for mid, m in (STORE.get("merged_ras") or {}).items():
        out.append({"kind": "merged", "id": mid,
                    "ref": str(m.get("tax_invoice_ref") or m.get("ref") or ""),
                    "date": str(m.get("date") or ""),
                    "source": (f'RA{int(m.get("supply_ra_no") or 0)} supply + '
                               f'RA{int(m.get("installation_ra_no") or 0)} installation'),
                    "party": str(m.get("account_name") or ""),
                    "taxable": _f(m.get("net_payable")), "tax": _f(m.get("tax_amount")),
                    "grand_total": _f(m.get("grand_total")),
                    "status": _live_word(m.get("status")),
                    "project_id": _project_of_boq(m.get("boq_id")),
                    "boq_id": str(m.get("boq_id") or ""),
                    "endpoint": "merged_ra.print_merged", "perm": "ra.view"})
    for r in out:
        r["counted"] = r["status"] == "issued"
    if project_id is not None:
        out = [r for r in out if r["project_id"] == project_id]
    out.sort(key=lambda r: (r["date"], r["ref"]), reverse=True)
    return out


def visible(rs: list) -> list:
    """The rows this login may see: `invoice.view` / `ra.view` per row."""
    return [r for r in rs if auth.has_perm(r["perm"])]


def totals(rs: list) -> dict:
    live = [r for r in rs if r["counted"]]
    return {"count": len(live),
            "taxable": round(sum(r["taxable"] for r in live), 2),
            "tax": round(sum(r["tax"] for r in live), 2),
            "grand_total": round(sum(r["grand_total"] for r in live), 2)}


_STYLES = """
<style>
  .panel { background:#fff; border:1px solid var(--border); border-radius:8px; padding:1.25rem; margin-bottom:2rem; }
  table.data { width:100%; border-collapse:collapse; font-size:0.9rem; }
  table.data th, table.data td { text-align:left; padding:0.6rem 0.5rem; border-bottom:1px solid var(--border); }
  table.data th { font-size:0.75rem; text-transform:uppercase; color:var(--muted); font-weight:700; }
  table.data .num { text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }
  table.data tr.total-row td { font-weight:700; border-top:2px solid var(--border); }
</style>
"""


def _link(r: dict) -> str:
    # Literal endpoints, one per kind, so the reachability sweep sees each.
    if r["kind"] == "invoice":
        return url_for("invoice.view_invoice", id=r["id"])
    if r["kind"] == "ra":
        return url_for("ra.print_ra", id=r["id"])
    return url_for("merged_ra.print_merged", id=r["id"])


def _table(rs: list, with_project: bool = False) -> str:
    def _cell(r, txt):
        return f"<s>{txt}</s>" if r["status"] == "cancelled" else txt
    projects = STORE.get("projects") or {}
    body = ""
    for r in rs:
        proj = ""
        if with_project:
            proj = f'<td>{_esc((projects.get(r["project_id"]) or {}).get("name")) or "&ndash;"}</td>'
        status = {"issued": "Issued", "draft": "Draft (not counted)",
                  "cancelled": "Cancelled (not counted)"}[r["status"]]
        body += (f'<tr><td><a href="{_link(r)}">{_cell(r, _esc(r["ref"]) or "&ndash;")}</a></td>'
                 f'<td>{_esc(r["date"])}</td><td>{_esc(r["source"])}</td>{proj}'
                 f'<td>{_esc(r["party"])}</td>'
                 f'<td class="num">{_cell(r, _inr(r["taxable"]))}</td>'
                 f'<td class="num">{_cell(r, _inr(r["tax"]))}</td>'
                 f'<td class="num">{_cell(r, _inr(r["grand_total"]))}</td>'
                 f'<td>{status}</td></tr>')
    head_proj = "<th>Project</th>" if with_project else ""
    cols = 9 if with_project else 8
    t = totals(rs)
    empty = f'<tr><td colspan="{cols}">No tax invoices yet.</td></tr>'
    return f"""
      <table class="data">
        <thead><tr><th>TI no.</th><th>Date</th><th>Source</th>{head_proj}<th>Party</th>
          <th class="num">Taxable</th><th class="num">Tax</th><th class="num">Grand total</th>
          <th>Status</th></tr></thead>
        <tbody>{body or empty}
          <tr class="total-row"><td colspan="{cols - 4}">{t["count"]} issued</td>
            <td class="num">{_inr(t["taxable"])}</td><td class="num">{_inr(t["tax"])}</td>
            <td class="num">{_inr(t["grand_total"])}</td><td></td></tr>
        </tbody>
      </table>"""


# ── The project page ────────────────────────────────────────────────────────

def project_panel(proj: dict) -> str:
    """The Tax invoices panel on `/projects/view`; "" when the reader may see
    no tax invoice at all (so their page is unchanged)."""
    if not (auth.has_perm("invoice.view") or auth.has_perm("ra.view")):
        return ""
    rs = visible(rows(str(proj.get("id") or "")))
    t = totals(rs)
    return f"""

    <!-- Tax invoices panel (26 Nov 2026) -->
    <div class="panel">
      <div class="panel-head">
        <h2>Tax invoices from every source ({t["count"]} issued &middot; {_inr(t["grand_total"])})</h2>
        <a href="{url_for('tilist.list_all', project=proj.get('id'))}">All tax invoices</a>
      </div>{_table(rs)}
    </div>"""


def account_panel(proj: dict) -> str:
    """The BOQ running accounts of this project's chains, with Record payment
    and Statement of account (26 Nov 2026). "" without `receipt.view`."""
    if not auth.has_perm("receipt.view"):
        return ""
    boqs = STORE.get("boqs") or {}
    tips, seen = [], set()
    for bid, b in sorted(boqs.items(), key=lambda kv: str(kv[1].get("ref") or "")):
        if b.get("project_id") != proj.get("id"):
            continue
        tip = RA.latest_revision(bid) or bid
        if tip in seen or tip not in boqs:
            continue
        seen.add(tip)
        tips.append(tip)
    if not tips:
        return ""
    body = ""
    may_record = auth.can_reach("receipt.new_receipt")
    for tip in tips:
        a = RA.account_of(tip)
        rec = (f'<a href="{url_for("receipt.new_receipt", boq=tip)}">Record payment</a> &middot; '
               if may_record else "")
        body += (f'<tr><td>{_esc(boqs[tip].get("ref"))}</td>'
                 f'<td class="num">{_inr(a["billed"])}</td>'
                 f'<td class="num">{_inr(a["credited"])}</td>'
                 f'<td class="num">{_inr(a["retention_receivable"])}</td>'
                 f'<td class="num">{_inr(abs(a["outstanding"]))} '
                 f'{_esc(RA.balance_label(a["outstanding"]).lower())}</td>'
                 f'<td>{rec}<a href="{url_for("receipt.statement", boq=tip)}">Statement of account</a></td></tr>')
    return f"""

    <!-- BOQ running accounts (26 Nov 2026) -->
    <div class="panel">
      <div class="panel-head"><h2>Payments: BOQ accounts</h2></div>
      <table class="data">
        <thead><tr><th>BOQ</th><th class="num">Billed (issued)</th><th class="num">Credited</th>
          <th class="num">Retention receivable</th><th class="num">Balance</th><th></th></tr></thead>
        <tbody>{body}</tbody>
      </table>
    </div>"""


# ── The dashboard card ──────────────────────────────────────────────────────

def dashboard_card() -> str:
    """Count and total this month, and the five most recent, behind
    `invoice.view` (the tax-invoice view permission). "" without it."""
    if not auth.has_perm("invoice.view"):
        return ""
    rs = visible(rows())
    month = _date.today().isoformat()[:7]
    t = totals([r for r in rs if r["date"][:7] == month])
    recent = "".join(
        f'<li><a href="{_link(r)}">{"<s>" if r["status"] == "cancelled" else ""}'
        f'{_esc(r["ref"])}{"</s>" if r["status"] == "cancelled" else ""}</a> '
        f'&middot; {_esc(r["date"])} &middot; {_esc(r["source"])} &middot; {_inr(r["grand_total"])}</li>'
        for r in rs[:5])
    return f"""
        <section class="panel">
          <div class="panel-hd">
            <h2>Tax invoices this month</h2>
            <a href="{url_for('tilist.list_all')}">All tax invoices</a>
          </div>
          <div class="panel-bd">
            <p><b>{t["count"]}</b> issued &middot; <b>{_inr(t["grand_total"])}</b></p>
            <ul style="margin:.4rem 0 0 1.1rem;font-size:.85rem;">{recent or "<li>None yet.</li>"}</ul>
          </div>
        </section>"""


# ── The list page ───────────────────────────────────────────────────────────

@tilist_bp.route("/")
def list_all():
    """Every tax invoice this login may see; `?project=<id>` narrows."""
    import dashboard as D
    from chrome import BASE_STYLES, _nav
    pid = (request.args.get("project") or "").strip() or None
    rs = visible(rows(pid))
    scope = "All projects"
    if pid:
        scope = _esc(((STORE.get("projects") or {}).get(pid) or {}).get("name")) or "Project"
    body = f"""
  <div class="page-top"><h1>Tax invoices <span>&middot; {scope}</span></h1></div>
  <div class="panel">{_table(rs, with_project=not pid)}
    <p style="font-size:.75rem;color:var(--muted);margin-top:.6rem;">
      Every tax invoice from every source: raised from a proforma, from a BOQ
      or standalone; an RA bill's own tax invoice; a merged RA tax invoice.
      A cancelled or draft one is listed and left out of the totals.</p>
  </div>"""
    return D._page(f"""<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title("Tax invoices")}</title>{B.HEAD_ICON}
  {BASE_STYLES}{_STYLES}
</head>
<body>
{_nav()}
<main>
{body}
</main>
</body></html>""")


def register(app) -> None:
    """Called by `app.py`: the blueprint and the two panel hooks."""
    import dashboard
    import projectview
    app.register_blueprint(tilist_bp)
    if project_panel not in projectview.EXTRA_PANELS:
        projectview.EXTRA_PANELS.extend([account_panel, project_panel])
    if dashboard_card not in dashboard.EXTRA_CARDS:
        dashboard.EXTRA_CARDS.append(dashboard_card)
