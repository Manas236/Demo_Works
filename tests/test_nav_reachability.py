"""
tests/test_nav_reachability.py — a page you can reach, you can find
===================================================================

Three jobs, and the first is the one that made this file necessary.

**1. A classified page with no link is a page nobody finds.** The employee
master shipped on 29 August 2026 correct, tested, permissioned — and with no
nav entry and no dashboard card, because `dashboard._nav()` is embedded in
every printed page and one more entry moves every print golden in the
repository. That was a deliberate call to protect the goldens during an
unattended pass, and its cost was that the owner could not find a page he had
paid for. The sweep below is what stops the next one being discovered the same
way.

**2. The nav/golden coupling, measured rather than feared.** Adding an entry
moves five pinned documents. This file asserts *exactly* what moves: bytes
inside `<nav>…</nav>`, and nothing else, on every one of them.

**3. ⚠ THE HALF THAT ACTUALLY MATTERS — the bytes move and the PAPER DOES
NOT.** `_nav()` is `display:none` at print. If a nav change were ever visible
on a printed sheet, the print rule would be wrong and re-baselining the golden
would be the wrong response — it would pin the defect. So the printed
appearance is asserted directly, in two independent ways, rather than inferred
from "the CSS should hide it".

✅ **14 September 2026 — jobs 2 and 3 now measure a coupling that is closed.**
No print route calls `_nav()` any more: the four printed sheets in `PINNED`
render no nav at all, exactly as the challan always did, so the "nav
entry moves only the nav" tests below pass through their no-nav branch —
`before == after`, the stronger claim — and the `/po/create` picker is the
one pinned page on which a nav entry still moves anything. That is the state
ABOUT.md §7's first gap prescribed, and `tests/test_print_golden.py::
test_no_print_route_renders_the_nav` is what keeps it. The tests are kept as
written rather than deleted, because they are what would report a nav
creeping back onto a printed page in the goldens' own vocabulary.
"""

import pathlib
import re

import pytest

import auth
import chrome
from test_print_golden import (  # noqa: F401  (fixtures are used by pytest)
    SHEET_BLOCKS, PICKER_BLOCKS, _blocks,
    GOLD_TI, GOLD_PI, GOLD_PO, GOLD_DC, GOLD_PICK_BOQ,
    golden, golden_ra, golden_dc, golden_dpo, golden_merged, golden_ms,
    golden_picker, pinned_identity, pinned_counts,
)

REPO = pathlib.Path(__file__).resolve().parent.parent

# The registry as it stood before an entry was added to it, used to render the
# same page both ways in one process. Nothing else in the pass that added the
# entry touches a pinned page, so the difference between the two renders IS the
# chrome change.
#
# ⚠ **14 September 2026 — the nav is the RAIL and its entries are
#   `chrome.REGISTERS`.** The two hand-written "before" navs this file used to
#   carry (`NAV_BEFORE_THE_EMPLOYEE_LINK`, `NAV_BEFORE_THE_MEASUREMENT_LINK`) are
#   restated as the registry WITHOUT the same two entries, so each of the two
#   additions ever measured here is still asserted to be confined to the chrome
#   rather than quietly retired by the redesign. The old constants, verbatim:
#
#       NAV_BEFORE_THE_EMPLOYEE_LINK = (
#           ("project.list_projects",  "project",  "Projects"),
#           ("settings.edit_settings", "settings", "Settings"),
#       )
#       NAV_BEFORE_THE_MEASUREMENT_LINK = (
#           ("project.list_projects",   "project",  "Projects"),
#           ("employee.list_employees", "employee", "Employees"),
#           ("settings.edit_settings",  "settings", "Settings"),
#       )
def _registry_without(key):
    return tuple(r for r in chrome.REGISTERS if r.key != key)


REGISTRY_BEFORE_STATES = {
    "before-employees":    "employee",
    "before-measurements": "measurement",
}

# Every page a golden pins, with the markers it is split on.
PINNED = [
    ("tax invoice",      f"/invoice/view/{GOLD_TI}",       SHEET_BLOCKS),
    ("proforma",         f"/proforma/view/{GOLD_PI}",      SHEET_BLOCKS),
    ("purchase order",   f"/purchase/view/{GOLD_PO}",      SHEET_BLOCKS),
    ("RA bill",          "/ra/print/gold-ra",              SHEET_BLOCKS),
    ("delivery challan", f"/dc/print/{GOLD_DC}",           SHEET_BLOCKS),
    ("BOQ line picker",  f"/po/create?boq={GOLD_PICK_BOQ}", PICKER_BLOCKS),
]

# The four sheets that actually go on paper. The picker is a form and the
# challan is here too — it renders no nav at all, which is the point.
PRINTED_SHEETS = [n for n, _u, _m in PINNED if n != "BOQ line picker"]


@pytest.fixture(params=sorted(REGISTRY_BEFORE_STATES), ids=sorted(REGISTRY_BEFORE_STATES))
def both_navs(request, client):
    """
    Render any URL with the registry as it is now and without one entry.

    Parametrised over every recorded "before" state, so each entry ever added is
    still asserted to be confined to the chrome rather than only the most
    recent one.
    """
    after = chrome.REGISTERS
    before_items = _registry_without(REGISTRY_BEFORE_STATES[request.param])

    def render(url):
        out = {}
        for key, items in (("after", after), ("before", before_items)):
            chrome.REGISTERS = items
            r = client.get(url)
            assert r.status_code == 200, f"{url} -> {r.status_code}"
            out[key] = r.get_data(as_text=True)
        chrome.REGISTERS = after
        return out["before"], out["after"]

    yield render
    chrome.REGISTERS = after


# The shell runs from the first byte of `chrome.CHROME_STYLES` — the FIRST
# thing `_nav()` emits, in the body — to the top bar's closing tag. Searching
# for the constant's own text rather than for `<style>` is what keeps the span
# from starting at the `<head>` stylesheet, which would put the whole page
# inside it and make the assertion vacuous.
_SHELL_END = "</header>"


def _nav_span(html):
    """`(before, chrome, after)`, or `None` when the page renders no chrome."""
    if '<nav class="rail"' not in html:
        return None
    a = html.index(chrome.CHROME_STYLES.strip())
    b = html.index(_SHELL_END) + len(_SHELL_END)
    return html[:a], html[a:b], html[b:]


# ══ 1. The coupling, measured ═════════════════════════════════════════════

@pytest.mark.parametrize("name,url,markers", PINNED,
                         ids=[n for n, _u, _m in PINNED])
def test_a_nav_entry_moves_the_nav_and_nothing_else(
        name, url, markers, both_navs, golden, golden_ra, golden_dc,
        golden_picker):
    """
    **The condition the re-baseline was authorised under.**

    Every byte that moved must be inside the shell — the rail and the top bar.
    Everything before it and everything after it — the whole document, the
    whole form — must be character-for-character what it was.

    Measured when this was written: **+248 bytes on five pages, 0 on the
    challan.** Measured again on 29 August 2026 for the measurement register's
    entry: **+342 bytes on the same five, 0 on the challan.**
    """
    before, after = both_navs(url)

    b_span, a_span = _nav_span(before), _nav_span(after)
    if a_span is None:
        # No nav on the page at all — see the challan test below.
        assert before == after, f"{name} has no nav and still moved"
        return

    assert b_span[0] == a_span[0], f"{name}: bytes moved BEFORE the shell"
    assert b_span[2] == a_span[2], f"{name}: bytes moved AFTER the shell"

    delta = len(after) - len(before)
    assert delta == len(a_span[1]) - len(b_span[1]), (
        f"{name}: the page grew by {delta} but the nav grew by "
        f"{len(a_span[1]) - len(b_span[1])} — something outside it moved")


@pytest.mark.parametrize("name,url,markers", PINNED,
                         ids=[n for n, _u, _m in PINNED])
def test_only_the_head_block_of_a_pinned_document_moves(
        name, url, markers, both_navs, golden, golden_ra, golden_dc,
        golden_picker):
    """
    The same fact stated in the goldens' own vocabulary, because that is the
    vocabulary a failure will be reported in.

    `head` runs from `<head>` to the first structural marker and is where the
    nav sits. **`letterhead`, `foot-strip`, `doc-box`, `party`, `items` and
    `signature` must every one of them be identical** — those are the document.
    """
    before, after = both_navs(url)
    b, a = _blocks(before, markers), _blocks(after, markers)

    moved = [k for k in b if b[k] != a[k]]
    assert moved in ([], ["head"]), (
        f"{name}: {moved} moved. Only the head block may move for a nav "
        f"change; anything else means the entry escaped the nav.")


def test_the_delivery_challan_does_not_move_at_all(both_navs, golden_dc):
    """
    ⚠ **The measurement that says the coupling is avoidable, not inherent.**

    `challan.print_dc` renders **no nav**, so a nav change cannot reach it.
    ABOUT.md §7 records that as the shape all six pinned pages should have —
    and this is the one page that already proves it works.
    """
    before, after = both_navs(f"/dc/print/{GOLD_DC}")
    assert before == after, "the challan renders no nav and must not move"
    assert '<nav class="rail"' not in after


# ══ 2. ⚠ The bytes moved; the paper did not ═══════════════════════════════

@pytest.mark.parametrize("name,url,markers", PINNED,
                         ids=[n for n, _u, _m in PINNED])
def test_the_printed_sheet_is_identical_once_the_nav_is_removed(
        name, url, markers, both_navs, golden, golden_ra, golden_dc,
        golden_picker):
    """
    ⚠ **THE ASSERTION THE WHOLE RE-BASELINE RESTS ON.**

    Strip `<nav>…</nav>` — which is exactly what `display:none` does to the
    rendered page — and the two documents are **byte-identical**. Not "close",
    not "the figures match": the same bytes.

    So no figure, no label and no visible character on any printed sheet
    changed, and that is established by construction rather than by reading the
    output and hoping.
    """
    before, after = both_navs(url)
    b, a = _nav_span(before), _nav_span(after)
    if a is None:
        assert before == after
        return
    assert b[0] + b[2] == a[0] + a[2], (
        f"{name}: with the nav removed the pages still differ — something "
        f"that PRINTS changed, and re-baselining would pin the defect")


@pytest.mark.parametrize("name,url,markers", PINNED,
                         ids=[n for n, _u, _m in PINNED])
def test_every_printed_sheet_hides_the_nav_at_print(
        name, url, markers, client, golden, golden_ra, golden_dc,
        golden_picker):
    """
    The other half, and it is independent of the first: removing the nav from
    the *string* proves the document is unchanged, and this proves the
    **browser** removes it from the *page*.

    One rule does it for every sheet — `quotation.VIEW_DOC_STYLES` carries
    `nav,… { display:none !important; }` inside `@media print`. A page that
    grew a nav without that rule would print app chrome on a customer's
    invoice.
    """
    if name == "BOQ line picker":
        pytest.skip("a form, not a printed sheet — it carries `.no-print`")

    html = client.get(url).get_data(as_text=True)
    if '<nav class="rail"' not in html:
        return                              # a print route; nothing to hide

    assert "@media print" in html
    rule = re.search(r"@media print\s*\{.*?\bnav\b[^}]*display\s*:\s*none",
                     html, re.S)
    assert rule, (
        f"{name} renders a nav and no @media print rule hides it — every byte "
        f"of that nav would print on the sheet")


def test_the_print_rule_is_stated_once_and_in_one_place():
    """
    Read against the source, so it cannot be satisfied by a second copy of the
    rule drifting into some other stylesheet. One definition; every sheet loads
    it through `VIEW_DOC_STYLES`.
    """
    src = (REPO / "quotation.py").read_text(encoding="utf8")
    assert "nav,.page-top,.screen-acts,.deal-panel,.alert,footer" in src
    assert "display:none !important;" in src


# ══ 3. The sweep — no classified page without a way in ════════════════════
#
# Endpoints that are deliberately not linked from the nav or the launcher, each
# with the reason. ⚠ **Adding a name here is a decision, not a formality**: it
# says "somebody looked and this one genuinely should not be on a menu".

UNLINKED_ON_PURPOSE = {
    # The AI assistant (9 Dec 2026, §0 ninety-sixth block). Its rail link is
    # drawn ONLY while AI_ENABLED is on, so every page golden is byte-identical
    # with it off — and the suite runs with it off. `open_draft` is reached
    # from an answer on /ask, never a menu; `usage_log` from a link on /ask.
    "ask.ask_page":   "rail link drawn only while AI_ENABLED is on",
    "ask.open_draft": "reached from a drafted answer on /ask, never a menu",
    "ask.usage_log":  "linked from /ask for the Owner",
    # Pre-session and session pages. `/login` and `/setup` are where you arrive
    # with no nav at all (`auth._standalone()`); `/logout` and `/account` hang
    # off the user chip, which is `tests/test_nav_user_chip.py`'s business.
    "auth.login":   "standalone, pre-session — the nav would refuse every entry",
    "auth.setup":   "standalone, and it closes itself once one user exists",
    "auth.logout":  "on the user chip in the nav, not a menu entry",
    "auth.account": "on the user chip in the nav, not a menu entry",
    # The landing page is the nav brand.
    "dashboard.index": "the nav brand IS this link",
    # 26 Nov 2026 (CLIENT_CHANGES.md §0 92nd block). Per-record pages, not
    # registers: a statement is OF one BOQ, and the tax-invoice list is opened
    # from the dashboard card and the project panel it summarises.
    "receipt.statement": "per BOQ: linked from the BOQ, project, RA and receipts pages",
    "tilist.list_all":   "opened from the dashboard's Tax invoices card and the project panel",
    # Administration lives behind the Users & Access card, which is a launcher
    # entry — these are its own sub-pages.
    "auth.list_roles":   "reached from /users, its parent",
    "auth.create_user":  "reached from /users, its parent",
    "auth.create_role":  "reached from /roles, its parent",
    # ⚠ Added a link on 29 August 2026 and kept OFF the launcher deliberately:
    # a diagnostic is not a register (ABOUT.md §7 gap 23). `/users` carries it.
    "auth.access_log":   "a diagnostic, linked from /users rather than the launcher",
    # Staff access (29 October 2026, §0 fifty-sixth block): a sub-page of
    # /users, which carries its button — the /roles precedent above.
    "auth.staff_access": "reached from /users, its parent",
    # Unassigned labour (5 November 2026, CLIENT_CHANGES.md §0's sixty-sixth
    # block, ruling 3). A **worklist**, not a register: it exists to be emptied
    # and it is empty most of the time. `/attendance/` carries the link, with
    # the count on it, and `tests/test_labour_assign.py::
    # test_the_muster_links_the_unassigned_screen_for_a_reader_who_may_assign`
    # asserts it directly — so this entry is not a way of avoiding the
    # requirement. The /roles-from-/users precedent four entries above.
    "attendance.unassigned_labour":
        "reached from /attendance/, its parent — a worklist, not a register",
    # ⚠ §0 eighty-fifth block, 23 November 2026: the Owner-only bulk assign
    #   is reached from /attendance/unassigned, its parent, where the button
    #   is drawn for an Owner only (`auth.can_reach`) —
    #   `tests/test_assign_projects.py` asserts it directly.
    "attendance.assign_projects":
        "reached from /attendance/unassigned, its parent — Owner only",
    # ── C3, 2 September 2026 ────────────────────────────────────────────────
    #
    # ⚠ **Kept OFF the nav and the launcher DELIBERATELY, and CC-2 is the
    #   reason rather than a golden.** C3 says: *"Build the merge action ON THE
    #   RA REGISTER from day one. The draft-PO → PO bridge was initially shipped
    #   without its entry point; do not repeat that."* CC-2 names the RA
    #   register as this document's home, and `ra.list_ras()` carries the link —
    #   `test_the_merge_action_is_on_the_ra_register` asserts it directly, so
    #   this entry is not a way of avoiding that requirement.
    #
    #   A merged document is a **sub-register of the RA register** in exactly
    #   the sense `/roles` is a sub-page of `/users`, which is the precedent
    #   three entries above.
    #
    # ⚠ **It is NOT here to protect the print goldens**, and that is worth
    #   stating because it would be a real motive: `_nav()` is embedded in every
    #   printed page, so a sixth nav entry would move the `head` digest of every
    #   document by roughly 248 bytes (the 29 August 2026 re-baseline measured
    #   exactly that for `Employees`). Nothing on any printed sheet would
    #   change. If the owner asks for a menu entry, add it and re-baseline —
    #   that is a decision about a menu, and this comment must not be read as an
    #   argument against it.
    "merged_ra.list_merged": "a sub-register of the RA register, which CC-2 names "
                          "as the merge action's home; linked from there",
    # ── Attendance search, 27 October 2026 ────────────────────────
    #
    # CLIENT_CHANGES.md §0's fifty-fourth block, item B. A second READING of
    # the muster's own collection — the same records, over a range of days
    # instead of one — so it is a sub-page of `/attendance/` in exactly the
    # sense `/roles` is a sub-page of `/users`, which is the precedent five
    # entries above. `/attendance/` carries the **Search** button, and
    # `test_the_search_page_is_on_the_muster` asserts that directly, so this
    # entry is not a way of avoiding the requirement.
    #
    # ⚠ **It is NOT here to protect a golden.** A rail entry would move the
    #   `head` of every pinned page by roughly the 248 bytes the `Employees`
    #   entry measured on 29 August 2026, and nothing on any printed sheet
    #   would change. If the owner asks for a rail entry, add it and
    #   re-baseline; this comment must not be read as an argument against it.
    "attendance.search_attendance": "a second reading of the muster's own "
                                    "collection; the Search button on "
                                    "/attendance/ is its entry point",
    # ── The payslip, 29 October 2026 (§0 fifty-fifth block) ─────────────────
    #
    # Off the rail and the launcher for the search page's reason: the muster
    # (`/attendance/`) carries a Payslips button, and the payslip register
    # carries the other three. A rail entry would move the head of every
    # pinned page and nothing on any sheet; if the owner asks for one, add it
    # and re-baseline.
    "payroll.payroll_register": "the Payslips button on /attendance/ is its "
                                "entry point",
    "payroll.list_entries":     "the pay ledger, linked from /payroll/",
    "payroll.print_month":      "a print run of the month, linked from /payroll/",
    # 13 Nov 2026 (§0 seventy-third block): reached by the register's
    # selection form (`formaction`), which this sweep does not read as a link.
    "payroll.print_selected":   "the ticked rows' print run, the Print selected "
                                "button on /payroll/'s selection form",
    "payimport.upload":         "the attendance import, linked from /payroll/",
    # ── Import BOQ from Excel, 29 September 2026 ────────────────────────────
    #
    # A way of FILLING IN /boq/create, not a register: it ends on that form and
    # writes nothing a register lists. So it hangs off the form's own
    # "Import from Excel" button — the /users -> /roles precedent above — and
    # `tests/test_boq_import.py::test_the_create_form_links_to_the_import`
    # asserts the button is there. ⚠ The build brief also forbade touching
    # `_nav()` in that pass, so a nav entry was not an option it could take.
    "boqimport.upload": "a way of filling in /boq/create, linked from that form's "
                        "Import from Excel button",
    # ── GSTIN auto-fill, 29 September 2026 ──────────────────────────────────
    #
    # Not a page at all: the GST portal's CAPTCHA image, fetched by the address
    # form's own script when a GSTIN is typed. A menu entry pointing at it would
    # open a bare picture, or a JSON refusal. It is reached from /address/add,
    # and `tests/test_gst_lookup.py` asserts the form carries its URL.
    "address.gst_captcha_add": "not a page: the CAPTCHA image the address form's "
                               "script fetches",
    # ── Work orders, 5 October 2026 ─────────────────────────────────────────
    #
    # ⚠ **The register IS linked — from its own dashboard card — but not from
    #   `chrome.REGISTERS`, which is all this sweep reads.** A registry entry
    #   draws the rail on every screen page and so moves the `chrome` digest of
    #   every page golden; the brief allowed a nav entry only if it moved no
    #   golden. The rail entry is QUEUED (STATE.md) and
    #   `tests/test_work_orders.py::test_the_dashboard_carries_a_work_orders_card_and_the_rail_does_not_yet`
    #   asserts the card. Delete this line the day the rail entry lands.
    "workorder.list_wos": "linked from its own dashboard card, outside "
                          "chrome.REGISTERS; the rail entry is queued (STATE.md)",
    # The BOQ import's precedent above: a way of FILLING IN /wo/create,
    # linked from the register and from that form.
    "workorder.import_wo": "a way of filling in /wo/create, linked from the "
                           "work-order register and form",
    # ── Import from Excel on every other document, 18 October 2026 ─────────
    #
    # `boqimport.upload`'s reason, nine times: each is a way of FILLING IN one
    # document's create form (or of adding many rows to a register), not a
    # register itself, and hangs off that form's own Import button —
    # `tests/test_doc_import.py::test_the_create_form_draws_the_import_button`
    # and its two siblings assert every button is there.
    "docimport.upload_purchase":    "a way of filling in /purchase/create, linked "
                                    "from that form's Import parts button",
    "docimport.upload_quotation":   "a way of filling in /quotation/create, linked "
                                    "from that form's Import button (library mode)",
    "docimport.upload_measurement": "a way of filling in /measurement/create, "
                                    "linked from that form's Import grid button",
    "docimport.upload_challan":     "a way of filling in /dc/create, linked from "
                                    "that form's Import from Excel button",
    "docimport.upload_dpo":         "a way of filling in /po/create, linked from "
                                    "that form's Import from Excel button",
    "docimport.upload_ra":          "a way of filling in /ra/create, linked from "
                                    "that form's Import from Excel button",
    "docimport.upload_address":     "many addresses at once, linked from the Add "
                                    "Address form's Import button",
    "docimport.upload_spec":        "many clauses at once, linked from the Add "
                                    "Spec form's Import button",
    "docimport.upload_employee":    "many employees at once, linked from the New "
                                    "Employee form's Import button",
    # 31 Oct 2026, §0 sixty-fourth block, Part 5.
    "docimport.upload_proforma":    "extra lines on a proforma, linked from the "
                                    "proforma's Edit form and its two create forms' "
                                    "Add lines from Excel button",
}


# The verbs a module uses for "the form my own register offers". `mark` is
# attendance's — you mark a day, you do not create one — and it is here rather
# than in the exception list because it is the same *kind* of page as the other
# three, not a page somebody decided not to link.
FORM_VERBS = ("create", "new", "add", "mark")


def _create_form_endpoints(flask_app):
    """Endpoints whose own register already offers them as a `+ New` button."""
    return {ep for ep in _classified_landing_pages(flask_app)
            if ep.rsplit(".", 1)[1].split("_")[0] in FORM_VERBS}


def _classified_landing_pages(flask_app):
    """Classified GET endpoints taking no path arguments."""
    out = set()
    for rule in flask_app.url_map.iter_rules():
        if "GET" not in (rule.methods or ()) or rule.arguments:
            continue
        if rule.endpoint in auth.ROUTE_PERMISSIONS:
            out.add(rule.endpoint)
    return out


def test_every_classified_page_is_reachable_from_the_nav_or_the_launcher():
    """
    ⚠ **The test the employee master needed and did not have.**

    Every classified page a user can land on must be one of three things: a nav
    entry, a launcher card, a form its own register offers — or a named
    exception with a reason written beside it. A page that is none of those is
    a page somebody built and nobody can find.

    It sweeps `app.url_map`, so a page added in a later pass is covered the day
    it is registered.
    """
    import app as app_module

    # The rail and the launcher render from one table (14 September 2026);
    # Settings rides in the rail's foot outside it.
    drawn = {r.endpoint for r in chrome.REGISTERS}
    drawn.add("settings.edit_settings")

    landing = _classified_landing_pages(app_module.app)
    forms = _create_form_endpoints(app_module.app)

    orphans = sorted(landing - drawn - forms - set(UNLINKED_ON_PURPOSE))
    assert not orphans, (
        "these pages are classified, permissioned and reachable, and nothing "
        "links to them — add a card, add a nav entry, or add a name to "
        f"UNLINKED_ON_PURPOSE with the reason: {orphans}")


def test_the_search_page_is_on_the_muster(client):
    """
    ⚠ **The half `UNLINKED_ON_PURPOSE` owes.** An entry on that list is a
    promise that the page is reachable some other way, and a promise nothing
    checks is how `/access-log` stayed linked from nowhere for a month. This
    is the check — the button is on the muster, and following it works.
    """
    html = client.get("/attendance/").get_data(as_text=True)
    # ⚠ The ANCHOR, not the bare path. A mutation that deleted the button
    #   survived the bare-path version of this assertion, because the module's
    #   shared stylesheet carries a CSS comment naming the same URL — which
    #   is a page that ships the string and does not link to it, the exact
    #   failure this file exists to catch.
    assert '<a href="/attendance/search"' in html, (
        "the muster no longer links to the search page, and nothing else does")
    assert client.get("/attendance/search").status_code == 200


def test_the_exception_list_names_no_endpoint_that_does_not_exist():
    """
    An exception for a route that has been renamed is an exception protecting
    nothing, and it would silently let its replacement through the sweep.
    """
    import app as app_module
    known = {r.endpoint for r in app_module.app.url_map.iter_rules()}
    stale = sorted(set(UNLINKED_ON_PURPOSE) - known)
    assert not stale, f"UNLINKED_ON_PURPOSE names endpoints that are gone: {stale}"


def test_the_refusal_log_finally_has_a_link(client):
    """
    ⚠ `/access-log` was classified, permissioned, rendered — and linked from
    **nowhere in the application**. It was reachable only by typing the URL.

    It is on `/users` rather than on the launcher: it is a diagnostic, not an
    audit trail (ABOUT.md §7 gap 23 — an in-memory `deque(maxlen=500)` that
    dies with the process), and the launcher is for registers people work in.
    """
    html = client.get("/users").get_data(as_text=True)
    assert 'href="/access-log"' in html, \
        "the refusal log must be reachable from its parent page"


def test_the_refusal_log_link_is_drawn_only_for_a_holder(client):
    """
    And it is filtered by `can_reach()` like everything else — an Admin holding
    `admin.users` without `admin.access_log` sees the buttons beside it and not
    this one. **The route still refuses them by URL**; hiding is presentation.
    """
    from store import STORE

    auth.ensure_builtin_roles()
    auth.roles()["role-users-only"] = {
        "id": "role-users-only", "name": "Users only",
        "permissions": ["dashboard.view", "admin.users"], "builtin": False}
    existing = auth.find_user("nav-users-only")
    if existing:
        del STORE["users"][existing["id"]]
    user = auth.create_user("nav-users-only", "Users only",
                            "pw-nav-users-only-12345", ["role-users-only"],
                            created_by="reachability-test")
    with client.session_transaction() as session:
        session[auth.SESSION_KEY] = user["id"]

    html = client.get("/users").get_data(as_text=True)
    assert 'href="/access-log"' not in html, "hidden for a non-holder"
    assert client.get("/access-log").status_code == 403, \
        "and refused by URL — hiding never replaces the gate"
