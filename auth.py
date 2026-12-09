"""
auth.py — Identity, roles and access control
============================================
Phase 3B (CLIENT_CHANGES-2.md §B). Users, sessions, named permissions, roles as
editable data, and the default-deny hook that gates every route in the app.

Read CLIENT_CHANGES-2.md §B before changing anything here. Three of its rules
are load-bearing and are held by code in this file rather than by convention:

* **B2 — permissions are named strings, minted in code.** The client may bundle
  existing permissions into roles; the client may not invent a permission
  string. A typo'd permission either silently grants nothing or makes a route
  unreachable, so `/roles/edit` renders checkboxes over `PERMISSIONS` and
  discards anything posted that is not a key of it.

* **B3 — the Owner / Admin split.** An **Owner** defines what a role *means*;
  an **Admin** creates users, deactivates them, and assigns roles that already
  exist. There is no `tier` field: Owner is exactly "holds `admin.roles`",
  which keeps one mechanism instead of two that can disagree. `_may_grant()`
  is what stops an Admin promoting themselves by assigning the Owner role, and
  `_would_strand_install()` is what stops the last Owner being locked out.

* **B5 — default deny.** `_gate()` refuses any endpoint **absent** from
  `ROUTE_PERMISSIONS`. A route added later without a registry entry fails
  closed. That is the whole reason this is a central registry rather than a
  decorator: a decorator scheme fails *open* on the one mistake that matters.

Import direction
----------------
**This module imports nothing that prints.** Every other module may import it.
`dashboard.py` does, to decide whether to draw the Access card — which is why
the chrome import here is inside the function body, the precedent
`dashboard.index()` already sets for `product` and `address` (ABOUT.md §2).
"""

import datetime
import os
import pathlib
import re
import secrets
import sys
import uuid
from collections import deque

from flask import Blueprint, redirect, request, session, url_for
from flask.sessions import SecureCookieSessionInterface
from werkzeug.security import check_password_hash, generate_password_hash

import branding as B
import photo
import pipeline as P
from store import STORE

# The app chrome, from the leaf that owns it (14 September 2026). Until then
# `_shell()` reached `BASE_STYLES` and `_nav` INSIDE the function body, because
# they lived in `dashboard.py` and that module imports this one — a
# module-level import back was a cycle. `chrome.py` imports nothing of ours
# that imports us at module level (it reaches `auth` inside `_nav_links()` and
# `_user_chip()` only), so the hatch is no longer needed here. The whitelist
# in `tests/test_import_directions.py::test_auth_imports_nothing_that_prints`
# names `chrome` as the fourth module this file may reach for.
from chrome import BASE_STYLES, TABLE_FIT_STYLES, _nav

auth_bp = Blueprint("auth", __name__)

# How long a session survives. CLIENT_CHANGES-2.md names no figure; 12 hours
# covers a working day without leaving a browser logged in overnight.
SESSION_HOURS = 12

# "Keep me signed in" (8 December 2026, CLIENT_CHANGES.md §0
# ninety-fifth block). The director asked to stay signed in on his phone after Chrome is
# closed. OPT-IN, unticked by default, because the office PCs are shared: a
# ticked box on a shared PC is the next person signed in as you. A ticked
# session slides like the 12-hour one does, on a 30-day window instead.
REMEMBER_DAYS = 30


# =============================================================================
# SESSION COOKIE FLAGS  (deployment-varying, 9 September 2026)
# =============================================================================
#
# These three were Flask's defaults and were never set, which meant the one
# that matters was wrong for a real server: `SESSION_COOKIE_SECURE` defaults to
# **False**, so the cookie that carries `SESSION_KEY` is sent over plain HTTP.
# On a TLS deployment that is a session token travelling in clear on any request
# that is not https, and `enforce()` is only as strong as the cookie it trusts.
#
# They live here rather than in `app.py` because `install()` already owns the
# session — it sets `permanent_session_lifetime` eight lines from where these
# are applied, and splitting one subject across two files is how half of it
# gets changed.
#
# ⚠ **The defaults are the LOCAL-DEV values, not the production ones.** Secure
#   defaults to False because local dev is `http://127.0.0.1:5000` and a Secure
#   cookie is never sent over that — a browser simply drops it, the operator
#   cannot sign in, and nothing says why. A default that breaks `python app.py`
#   is a default that gets deleted. Production sets it; `docs/ENVIRONMENT.md`
#   marks it mandatory and `wsgi.py` warns when it is off.
SESSION_COOKIE_DEFAULTS = {
    "SESSION_COOKIE_HTTPONLY": True,    # JavaScript may never read the cookie
    "SESSION_COOKIE_SECURE":   False,   # ⚠ MUST be true in production — see above
    "SESSION_COOKIE_SAMESITE": "Lax",   # Flask leaves this unset; Lax is safe here
}

# `Strict` is rejected rather than silently accepted as a typo for `Lax`, and
# `None` is spelled as the string because a SameSite=None cookie is only legal
# alongside Secure — the browser drops it otherwise.
_SAMESITE_ALLOWED = ("Lax", "Strict", "None")


def _env_bool(name: str, default: bool):
    """
    A tri-state read: `True`, `False`, or `None` for "that is not a boolean".

    `None` rather than a raise, because the caller turns it into a message that
    names the variable and the value. `db._flag()` does the same job and
    deliberately silently defaults instead — that is right for `DB_ENABLED`,
    where a typo costing persistence is loud in its own banner, and wrong for
    `SESSION_COOKIE_SECURE`, where a typo costs the cookie its protection and
    shows no symptom at all.
    """
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    txt = raw.strip().lower()
    if txt in ("1", "true", "yes", "on"):
        return True
    if txt in ("0", "false", "no", "off"):
        return False
    return None


def session_cookie_config() -> tuple:
    """
    `(config, problems)` — the three flags as read from the environment.

    **Always returns a usable config**, which is `address._validate()`'s
    contract and every form in this app holds to it. A value that does not parse
    is reported in `problems` and the *default* is used for it, so a typo in a
    deployment's environment cannot stop the app booting — it is named instead.
    The one thing it must never do is quietly treat an unparseable
    `SESSION_COOKIE_SECURE` as true: `problems` is what `install()` prints.
    """
    config, problems = dict(SESSION_COOKIE_DEFAULTS), []

    for name in ("SESSION_COOKIE_HTTPONLY", "SESSION_COOKIE_SECURE"):
        got = _env_bool(name, SESSION_COOKIE_DEFAULTS[name])
        if got is None:
            problems.append(f"{name}={os.getenv(name)!r} is not a boolean — "
                            f"using {SESSION_COOKIE_DEFAULTS[name]!r}. "
                            f"Use true or false.")
        else:
            config[name] = got

    raw = (os.getenv("SESSION_COOKIE_SAMESITE") or "").strip()
    if raw:
        match = [v for v in _SAMESITE_ALLOWED if v.lower() == raw.lower()]
        if match:
            config["SESSION_COOKIE_SAMESITE"] = match[0]
        else:
            problems.append(
                f"SESSION_COOKIE_SAMESITE={raw!r} is not one of "
                f"{', '.join(_SAMESITE_ALLOWED)} — using "
                f"{SESSION_COOKIE_DEFAULTS['SESSION_COOKIE_SAMESITE']!r}.")

    return config, problems


# =============================================================================
# DEMO DATA — `SAMRUDDHI_DEMO_DATA`, and the default is OFF (25 September 2026)
# =============================================================================
#
# ABOUT.md §7 gap 35: a brand new install fills itself with 84 records nobody
# typed — twelve demo products, six demo addresses carrying **real company
# names with invented GSTINs**, a 97-line ₹91.9 lakh BOQ headed with a third
# party's name, and a specimen company identity whose GSTIN and bank account
# are template patterns. On a demo box that is the point. On the client's
# server it is a catalogue, an address book and somebody else's priced schedule
# that an operator will reasonably believe is theirs.
#
# ⚠ **THE DEFAULT IS OFF, AND THAT IS THE WHOLE DESIGN DECISION.** Every other
#   flag in this file defaults to the local-dev value, because a default that
#   breaks `python app.py` is a default that gets deleted. This one is the
#   other way round and deliberately so: the failure that matters is a client
#   box where nobody remembered to set it, and the safe side of that failure is
#   the side that grows no data. A developer who wants the demo sets
#   `SAMRUDDHI_DEMO_DATA=true`, which `.env.example` ships and
#   `tests/conftest.py` forces.
#
# ⚠ **It gates the four DEMO seeders and nothing else.** The spec library, the
#   charge heads and the measurement grid columns are **genuine defaults** — a
#   page needs them to render, and the quotation picker is written from the
#   library — so they are seeded whatever this says. ABOUT.md §7 gap 35 has the
#   classification.
#
# ⚠ **It stops seeding. It deletes nothing.** A database that has already
#   booted once with the demo on still holds those records; turning the flag
#   off simply stops them coming back after the operator removes them, which is
#   the half of gap 35 that made the deletion pointless.
DEMO_DATA_DEFAULT = False


def demo_data_config() -> tuple:
    """
    `(on, problems)` — the demo-data switch as read from the environment.

    `session_cookie_config()`'s contract, one flag along, and it is read on
    every call rather than bound at import for `attachment.root()`'s reason:
    the tests set it with `monkeypatch` and a value cached in a module constant
    would make the first read the only one.

    **Always returns a usable answer**, and an unparseable value is REPORTED
    and falls back to the default — never resolved by truthiness. That matters
    more here than anywhere else in this file: `SAMRUDDHI_DEMO_DATA=ture`
    treated as truthy would seed another company's BOQ onto a client's server
    and say nothing about it.
    """
    got = _env_bool("SAMRUDDHI_DEMO_DATA", DEMO_DATA_DEFAULT)
    if got is None:
        return DEMO_DATA_DEFAULT, [
            f"SAMRUDDHI_DEMO_DATA={os.getenv('SAMRUDDHI_DEMO_DATA')!r} is not a "
            f"boolean — using {DEMO_DATA_DEFAULT!r}. Use true or false."]
    return got, []


# Set once the warning has been printed, so a seeder called on every page visit
# cannot turn one typo into a line of stderr per request. `demo_data_config()`
# is the side-effect-free form and is what the tests read.
_demo_warned = False


def demo_data_on() -> bool:
    """
    Is demo seeding switched on? The one reader every seeder uses.

    `blueprint_hidden()`'s shape, and consumers reach it with a function-body
    `import auth` exactly as `purchase._catalogue_hidden()` does, so the arrow
    does not join the module graph for one boolean.
    """
    global _demo_warned
    on, problems = demo_data_config()
    if problems and not _demo_warned:
        _demo_warned = True
        for line in problems:
            print(f"  * WARNING: {line}", file=sys.stderr)
    return on


# The session holds the user id and nothing else. Permissions are resolved from
# the store on every request, so an Owner editing a role takes effect on that
# user's next click rather than on their next login — which is the entire point
# of roles being data (B2).
SESSION_KEY = "uid"


# =============================================================================
# SECRET_KEY  (B1 — "not a separate task")
# =============================================================================

SECRET_FILE = pathlib.Path(__file__).resolve().parent / "secret_key.txt"


def resolve_secret_key() -> str:
    """
    A real signing key, in three steps, with **no demo fallback**.

    `app.secret_key` used to default to the literal `"qms-demo-secret-2024"`
    (ABOUT.md §7 gap 8). With no sessions that was untidy; with sessions live it
    is session forgery — a value published in a git history signs any cookie an
    attacker cares to mint, so every role check below becomes theatre. The
    hardcoded value is deleted rather than demoted, because a fallback that only
    fires "in development" is a fallback that ships.

    1. `SAMRUDDHI_SECRET_KEY` — the deployment-supplied value.
    2. `SECRET_KEY` — honoured because `tests/conftest.py` has set it since long
       before this module existed, and a live install may already carry it. It
       is read, never written.
    3. `secret_key.txt` beside this file — read if present, minted if not. It is
       gitignored alongside `backups/`.
    """
    return resolve_secret_key_with_source()[0]


def resolve_secret_key_with_source() -> tuple:
    """
    `(key, source)` — the same three steps, saying which one answered.

    Split out so `install()` can say **where the key came from** without
    re-deriving it. `source` is one of the two environment variable names,
    `"file"` for an existing `secret_key.txt`, or `"minted"` for one written on
    this boot. `resolve_secret_key()` is the unchanged one-value form and every
    existing caller and test still uses it.
    """
    for var in ("SAMRUDDHI_SECRET_KEY", "SECRET_KEY"):
        env = (os.getenv(var) or "").strip()
        if env:
            return env, var

    try:
        existing = SECRET_FILE.read_text(encoding="utf8").strip()
        if existing:
            return existing, "file"
    except OSError:
        pass

    minted = secrets.token_hex(32)
    try:
        SECRET_FILE.write_text(minted, encoding="utf8")
    except OSError:
        # A read-only checkout still gets a working key; it just will not
        # survive a restart, which logs everybody out rather than failing open.
        pass
    return minted, "minted"


# The two sources that mean "nobody configured a key for this deployment".
FALLBACK_SOURCES = ("file", "minted")


def secret_key_warning(source: str) -> str:
    """
    The startup banner for a key nobody supplied, or `""` when one was.

    ⚠ **IT WARNS, IT DOES NOT REFUSE TO START** (CC-2, "Security items promoted
      by this phase"). Failing hard on a missing variable would break the dev
      flow and take the test suite with it, and a developer who cannot start
      the app does not read the reason — they set the variable to anything at
      all, which is worse than the fallback. The fallback key is a real random
      256-bit value either way; what is missing is a *deployment* deciding it,
      and the thing worth saying is that sessions will not survive losing that
      file and are not shared with any other instance.

    Returned rather than printed so it can be asserted without capturing
    stdout — `tests/test_auth.py` checks the text, and `install()` prints it.
    """
    if source not in FALLBACK_SOURCES:
        return ""
    minted = source == "minted"
    return "\n".join((
        "",
        "  " + "=" * 72,
        "  ⚠  SECRET_KEY IS NOT SET — this app is signing sessions with a",
        "     LOCAL key it " + ("just generated." if minted else "keeps in secret_key.txt."),
        "",
        "     Set SAMRUDDHI_SECRET_KEY (or SECRET_KEY) for anything that is not",
        "     one developer's own machine. Until then:",
        "",
        "       * every session cookie is invalidated if secret_key.txt is lost,",
        "         which signs every user out;",
        "       * a second instance of this app cannot read the first's sessions;",
        "       * the key is on disk beside the code rather than in the",
        "         deployment's own configuration.",
        "",
        f"     key source: {'newly minted ' if minted else ''}{SECRET_FILE}",
        "  " + "=" * 72,
        "",
    ))


# =============================================================================
# THE PERMISSION CATALOGUE  (B2)
# =============================================================================
# Derived from `app.url_map`, not invented: every id below gates at least one
# real endpoint in `ROUTE_PERMISSIONS`, and `tests/test_access_control.py`
# asserts in both directions that the two stay in step. ⚠ **One exception,
# declared rather than tolerated** (8 October 2026): `project.pnl` gates a
# PANEL on a real endpoint's page, not an endpoint — `PANEL_PERMISSIONS`.
#
# Naming is `<module>.<action>`. `group` is display only — it is what the role
# editor renders its checkbox blocks from.

PERMISSIONS = {
    # id                     (human label,                                group)
    "dashboard.view":        ("View the dashboard",                       "General"),
    "extractor.view":        ("View market news",                         "General"),

    "boq.view":              ("View bills of quantities",                 "BOQ chain"),
    "boq.create":            ("Create and revise a BOQ",                  "BOQ chain"),
    "boq.delete":            ("Delete a BOQ and everything under it",     "BOQ chain"),
    "boq.print":             ("Print a BOQ",                              "BOQ chain"),

    "ra.view":               ("View RA bills",                            "RA billing"),
    "ra.create":             ("Raise an RA bill",                         "RA billing"),
    "ra.edit":               ("Edit a draft RA bill",                     "RA billing"),
    "ra.delete":             ("Delete a draft RA bill",                   "RA billing"),
    "ra.issue":              ("Issue an RA bill",                         "RA billing"),
    "ra.cancel":             ("Cancel an issued RA bill",                 "RA billing"),
    "ra.print":              ("Print an RA bill",                         "RA billing"),
    "ra.approve":            ("Approve or reject an RA bill",             "RA billing"),

    "receipt.view":          ("View receipts",                            "Money in"),
    "receipt.create":        ("Record a receipt",                         "Money in"),
    "receipt.edit":          ("Edit a receipt",                           "Money in"),
    "receipt.delete":        ("Delete a receipt",                         "Money in"),
    "client.view":           ("View the client register",                 "Money in"),
    "client.edit":           ("Edit a client's party details",            "Money in"),

    "quotation.view":        ("View quotations",                          "Quotation chain"),
    "quotation.create":      ("Create a quotation",                       "Quotation chain"),
    "quotation.edit":        ("Update a quotation's deal fields",         "Quotation chain"),
    "quotation.delete":      ("Delete a quotation",                       "Quotation chain"),
    "proforma.view":         ("View proforma invoices",                   "Quotation chain"),
    "proforma.create":       ("Raise a proforma invoice",                 "Quotation chain"),
    "proforma.delete":       ("Delete a proforma invoice",                "Quotation chain"),
    "invoice.view":          ("View tax invoices",                        "Quotation chain"),
    "invoice.create":        ("Raise a tax invoice",                      "Quotation chain"),
    # ⚠ There is deliberately NO `invoice.delete`. A GST invoice number has to
    #   stay consecutive, so a tax invoice is withdrawn by CANCELLING it — the
    #   number stays spent and the document prints marked CANCELLED. See
    #   `cascade.py`'s hard stop, which refuses to cascade past one.
    "invoice.cancel":        ("Cancel a tax invoice",                     "Quotation chain"),
    "invoice.approve":       ("Approve or reject a tax invoice",          "Quotation chain"),
    # 2 November 2026 (CLIENT_CHANGES.md §0 block of that date, Part 3 —
    # Manas's ruling): correcting a tax invoice AFTER it has been issued — the
    # standalone one (`/invoice/edit`), an RA bill's (`/ra/edit-text`) and a
    # merged set's (`/merged/edit`). Owner + Director by default; nobody else
    # until an Owner ticks it at /roles/edit/<id>. A tax invoice has no draft,
    # so every edit of one is an edit after issue; an RA bill's DRAFT stays
    # under `ra.edit`.
    "invoice.edit_issued":   ("Edit issued invoice",                      "Quotation chain"),

    "purchase.view":         ("View purchase orders",                     "Buy side"),
    "purchase.create":       ("Raise a purchase order",                   "Buy side"),
    "purchase.edit":         ("Update a purchase order's status",         "Buy side"),
    "purchase.delete":       ("Delete a purchase order",                  "Buy side"),
    "purchase.approve":      ("Approve or reject a purchase order",       "Buy side"),
    # ⚠ The five DESCRIPTIONS are the client's word from 29 October 2026
    #   (§0 fifty-ninth block, B1). **The five permission IDS are
    #   untouched** — `po.*`, exactly as they were — so no role's grant
    #   list moves, no live role needs reconciling and the only thing that
    #   changes is the text on `/roles` and in `docs/ACCESS_MATRIX.md`.
    "po.view":               ("View product inquiries",                   "Buy side"),
    "po.create":             ("Raise a product inquiry",                  "Buy side"),
    "po.edit":               ("Edit a product inquiry",                   "Buy side"),
    "po.delete":             ("Delete a product inquiry",                 "Buy side"),
    "po.print":              ("Print a product inquiry",                  "Buy side"),

    # C2 — the measurement sheet (29 August 2026, fifth override block). It
    # sits in the BOQ chain group beside the schedule it is raised from and the
    # claim it feeds, not in Dispatch: a challan proves goods moved, a
    # measurement proves work was done, and CC-2's C1 keeps the two legs apart.
    #
    # ⚠ **Purchase Manager is REFUSED all six, and that is OUR derivation, not
    #   CC-2's.** They carry `dc.*` because dispatch is theirs; a measurement
    #   feeds an installation claim and belongs to operations and billing. B4
    #   says nothing either way, so this is a **reversible default** — an Owner
    #   grants any of the six at /roles/edit/<id> with a checkbox, no code
    #   change and no re-login.
    #
    #   It is deliberately NOT marked `–` in docs/ACCESS_MATRIX.md, and the
    #   reason is consistency rather than modesty: Purchase Manager already
    #   holds no `ra.*` at all and that absence carries no mark either. Marking
    #   one and not the other would say the two withholdings were reached
    #   differently when they were reached the same way.
    "measurement.view":      ("View measurement sheets",                  "BOQ chain"),
    "measurement.create":    ("Raise a measurement sheet",                "BOQ chain"),
    "measurement.edit":      ("Edit a measurement sheet",                 "BOQ chain"),
    "measurement.delete":    ("Delete a measurement sheet",               "BOQ chain"),
    "measurement.print":     ("Print a measurement sheet",                "BOQ chain"),
    # B6's ladder, on a document B6 does not name. Read approval.py's DOCUMENTS
    # entry for why the RA ladder was chosen and that the choice is ours.
    "measurement.approve":   ("Approve or reject a measurement sheet",    "BOQ chain"),

    "dc.view":               ("View delivery challans",                   "Dispatch"),
    "dc.create":             ("Raise a delivery challan",                 "Dispatch"),
    "dc.edit":               ("Edit a delivery challan",                  "Dispatch"),
    "dc.delete":             ("Delete a delivery challan",                "Dispatch"),
    "dc.print":              ("Print a delivery challan",                 "Dispatch"),

    # CLIENT_CHANGES-2.md B4: "HR information is restricted from Sales,
    # Purchase and Accounts." Until 29 August 2026 `charge.py` — the wages and
    # site-expense ledger — was the only surface that restriction could attach
    # to. The employee master below is now the other, and is the plainer of the
    # two: it carries **salary**.
    "charge.view":           ("View employee and misc charges",           "Employee costs"),
    "charge.create":         ("Record a charge",                          "Employee costs"),
    "charge.edit":           ("Edit a charge",                            "Employee costs"),
    "charge.delete":         ("Delete a charge",                          "Employee costs"),
    # B6 — the approval ladder (29 August 2026). This permission answers
    # "may you reach the approve route at all"; WHICH RUNG your approval
    # satisfies is a question about your ROLE and is answered in
    # approval.py, because B6 states the ladder in role names. Keeping
    # the two apart is what lets an Owner suspend somebody's approval
    # rights with a checkbox without dismantling the ladder.
    "charge.approve":        ("Approve or reject a charge",               "Employee costs"),

    # C4 — the employee master (29 August 2026). ⚠ **Owner, Director and HR
    # only.** That is not a derivation: B4 states exactly one per-role
    # restriction — HR information is kept from Sales, Purchase and Accounts —
    # and a register carrying every employee's salary IS that information.
    # Marked `§` (spec-traced) in docs/ACCESS_MATRIX.md, not `·`.
    "employee.view":         ("View the employee master",                 "Employee costs"),
    "employee.create":       ("Add an employee",                          "Employee costs"),
    "employee.edit":         ("Edit an employee's details and salary",    "Employee costs"),
    "employee.delete":       ("Remove an employee from the register",     "Employee costs"),

    # C5 — attendance and site-wise labour cost. Granted to exactly the roles
    # that hold `employee.*`, for consistency: a muster names the same people
    # and a labour-cost figure is derived from the same salaries, so a role
    # that may not see the master has no business seeing what it costs.
    #
    # ⚠ **Operation Head is REFUSED, and that is OUR derivation, not CC-2's.**
    #   It carries the `–` mark in docs/ACCESS_MATRIX.md — "withheld by our
    #   derivation" — and NOT `§`. B4's one sentence about employee data
    #   ("HR information is restricted from Sales, Purchase and Accounts") does
    #   not name Operations Head in either direction, so a `§` would claim a
    #   backing that does not exist. It is a **reversible default**: an Owner
    #   grants any of these four at /roles/edit/<id> with a checkbox, no code
    #   change and no re-login. PROGRESS.md §4b carries the same ruling for
    #   `employee.*` and this follows it rather than deciding again.
    "attendance.view":       ("View attendance and site-wise labour cost", "Employee costs"),
    "attendance.create":     ("Mark attendance for a day",                "Employee costs"),
    "attendance.edit":       ("Correct an attendance record",             "Employee costs"),
    "attendance.delete":     ("Remove an attendance record",              "Employee costs"),
    # ── The payslip and the attendance import (29 October 2026,
    # CLIENT_CHANGES.md §0 fifty-fifth block — CHARGED new scope). Granted
    # exactly where `attendance.*` is — Owner, Director, HR — because a payslip
    # is that information in its plainest form (B4). `payroll.delete` removes a
    # ledger entry or takes an import out, and both are in `OWNER_ONLY`.
    "payroll.view":          ("View payslips and the pay ledger",         "Employee costs"),
    "payroll.edit":          ("Draft payslips and keep the pay ledger",   "Employee costs"),
    "payroll.issue":         ("Issue or cancel a payslip",                "Employee costs"),
    "payroll.import":        ("Import the monthly attendance workbook",   "Employee costs"),
    "payroll.delete":        ("Delete a pay entry or take an import out", "Employee costs"),
    # ── Labour onto a project (5 November 2026, CLIENT_CHANGES.md §0's
    # **sixty-sixth** block, ruling 3 — CHARGED new scope). ⚠ **Owner and
    # Director by default and NOT HR**, which is the one place this diverges
    # from `attendance.*` / `payroll.*`. The ruling says so, and the reason
    # holds: assigning a worker-month moves money between two projects'
    # margins, which is a commercial act. It is in the same **Employee costs**
    # group because the figures it shows are wages, and an Owner grants it to
    # HR at /roles/edit/<id> with a tick, no code change and no re-login.
    "labour.assign":         ("Assign unassigned labour to a project",     "Employee costs"),

    "project.view":          ("View projects",                            "Projects"),
    "project.create":        ("Create a project",                         "Projects"),
    "project.edit":          ("Edit a project",                           "Projects"),
    "project.delete":        ("Delete a project",                         "Projects"),
    # C6 — the project profit and loss (8 October 2026, CLIENT_CHANGES.md §0
    # forty-seventh block). ⚠ **A PANEL permission, the only one in this
    # catalogue**: it opens no page of its own. It decides whether the Profit &
    # Loss panel renders on `/projects/view/<id>` and whether the "Cost not
    # tagged to any project" line renders under `/projects/` — both pages stay
    # on `project.view`, which Sales Manager, Purchase Manager and Accountant
    # hold, and margin is commercially sensitive. See `PANEL_PERMISSIONS` below
    # for why a permission that gates no endpoint is not a dead checkbox here.
    "project.pnl":           ("View a project's profit and loss",         "Projects"),

    "spec.view":             ("View the specification library",           "Library"),
    "spec.create":           ("Add a specification",                      "Library"),
    "spec.edit":             ("Edit a specification",                     "Library"),
    "spec.delete":           ("Delete a specification",                   "Library"),
    "product.view":          ("View the product catalogue",               "Library"),
    "product.create":        ("Add a product",                            "Library"),
    "product.delete":        ("Delete a product",                         "Library"),
    "address.view":          ("View the address book",                    "Library"),
    "address.create":        ("Add an address",                           "Library"),
    "address.edit":          ("Edit an address",                          "Library"),
    "address.delete":        ("Delete an address",                        "Library"),

    "settings.edit":         ("Edit company identity and bank details",   "Administration"),
    # Item A of the 27 October 2026 call (CLIENT_CHANGES.md §0's fifty-fourth
    # block). ⚠ **A PANEL permission — the second in this catalogue, and it
    # opens no page of its own.** It decides whether the document-number field
    # on four create forms is typeable, and the server half refuses a CHANGED
    # number on the POST: a read-only input is a hint, not a rule. Without it
    # the forms render and save exactly as they did before, on the automatic
    # number. See `PANEL_PERMISSIONS`.
    #
    # ⚠ It is **Administration**, not one permission per document chain. The
    #   right it grants is "overrule a statutory counter", which is the same
    #   right on all four and is an administrator's; four ids would invite
    #   somebody to hold it on the challan and not the tax invoice, which is
    #   the combination that makes no sense.
    "docnum.override":       ("Set a document number by hand",            "Administration"),
    "admin.users":           ("Create, edit and deactivate users",        "Administration"),
    "admin.roles":           ("Define what a role means",                 "Administration"),
    "admin.access_log":      ("Read the refused-access log",              "Administration"),

    # Ask (9 December 2026, CLIENT_CHANGES.md §0 ninety-sixth block) — the AI
    # assistant, ai/. `ai.ask` asks questions and has documents DRAFTED (never
    # saved: the drafted form's own Save, under that document's own permission,
    # is the only write). `ai.log` is the call log WITH ITS ESTIMATED COST —
    # the vendor's own figure on a client deployment, so the Owner's alone.
    "ai.ask":                ("Ask the AI assistant, and have it draft documents", "Assistant"),
    "ai.log":                ("Read the AI assistant's call log and cost", "Assistant"),
}

# Display order for the checkbox blocks in the role editor. A group added to
# PERMISSIONS and forgotten here still renders — `_permission_groups()` appends
# the stragglers rather than dropping them.
GROUP_ORDER = ["General", "BOQ chain", "RA billing", "Money in", "Quotation chain",
               "Buy side", "Dispatch", "Employee costs", "Projects", "Library",
               "Assistant", "Administration"]

# The Owner tier (B3) is exactly "holds `admin.roles`" — the right to change
# what a role *means*, which is the right to grant oneself anything.
OWNER_PERM = "admin.roles"
ADMIN_PERM = "admin.users"


def _permission_groups() -> list:
    """[(group, [(id, label), ...]), ...] in GROUP_ORDER, stragglers last."""
    buckets = {}
    for pid, (label, group) in PERMISSIONS.items():
        buckets.setdefault(group, []).append((pid, label))
    ordered = [g for g in GROUP_ORDER if g in buckets]
    ordered += [g for g in sorted(buckets) if g not in GROUP_ORDER]
    return [(g, buckets[g]) for g in ordered]


# =============================================================================
# THE ROUTE REGISTRY  (B5 — default deny)
# =============================================================================
# Endpoint name -> permission id, or one of the two sentinels.
#
# **An endpoint absent from this map is REFUSED.** That is the design: absence
# is the safe answer, so a route added in a later pass is unreachable until
# somebody classifies it, rather than being world-readable until somebody
# notices. `test_access_control.py::test_every_endpoint_is_classified` fails on
# any unclassified endpoint and is what keeps this map honest — it is
# load-bearing, and weakening it silently re-opens the application.

PUBLIC = "__public__"                # reachable with no session at all
AUTHENTICATED = "__authenticated__"  # any logged-in user, no permission needed

# ── Panel permissions — a permission that gates PART of a page ──────────────
#
# Permission id -> the classified endpoints whose page renders something ONLY
# for a holder of it. The registry below is endpoint-level (ABOUT.md §7 gap
# 24), so it cannot say "this panel on that page needs a second permission";
# a panel permission is checked per view with `has_perm()`, the shape the
# Site Labour panel's `attendance.view` check already uses.
#
# ⚠ **Exactly one, and a second needs its own §0 block.** `project.pnl` (C6,
#   8 October 2026) is the only permission in the catalogue that gates no
#   endpoint, and `tests/test_access_control.py::test_every_catalogue_
#   permission_gates_something` admits it ONLY because it is declared here,
#   because every endpoint named here is classified and non-public, and
#   because the module serving each one consults it by name. A checkbox that
#   grants nothing is still refused; this one grants a panel and a line.
PANEL_PERMISSIONS = {
    # ⚠ `dashboard.index` added 28 October 2026 (§0 fifty-eighth block, item
    #   4): the P&L is one click from the dashboard, which draws a per-project
    #   link and a margin figure under this same permission. Asked through
    #   `can_see_pnl()` below, never by naming the id in `dashboard.py`.
    "project.pnl": ("projectview.view_project", "project.list_projects",
                    "dashboard.index"),
    # 27 October 2026 — the eight create routes whose number field it unlocks.
    # ⚠ `purchase.edit_purchase_rates` is on the list because the PURCHASE
    #   ORDER is the one of the four with a genuine unissued state (`Draft`),
    #   so its number stays typeable there until the order is Issued. The
    #   other three types have no draft, so their number is settable at create
    #   and never again — see docnum.py and ABOUT.md §5.
    "docnum.override": ("invoice.create_invoice", "invoice.from_boq",
                        "proforma.create_proforma", "proforma.from_boq",
                        "proforma.create_standalone",   # 17 Nov 2026
                        "proforma.edit_proforma",
                        # 31 Oct 2026, §0 sixty-fourth block, Part 3.
                        "ra.create_ra", "receipt.new_receipt",
                        "measurement.create_ms", "workorder.create_wo",
                        "po_draft.create_po",
                        "purchase.create_purchase", "purchase.from_boq",
                        "purchase.from_draft", "purchase.edit_purchase_rates",
                        "challan.create_dc",
                        # 17 Nov 2026 (§0 seventy-seventh block): the other
                        # forms that already render the field and ask for this
                        # permission by name — listed so the list is the whole
                        # set `DOC_NUMBER_CREATE_PERMS` below implies it on.
                        "quotation.create_quotation", "quotation.edit_quotation",
                        "boq.create_boq", "boq.edit_boq",
                        "merged_ra.create_merged",
                        "po_draft.edit_po", "challan.edit_dc", "ra.edit_ra",
                        "receipt.edit_receipt", "workorder.edit_wo",
                        "measurement.edit_ms"),
}


# ── The typed document number follows the CREATE permission ─────────────────
#    (17 November 2026, CLIENT_CHANGES.md §0 seventy-seventh block)
#
# The owner's ruling: a document's number may be typed by hand — forward only —
# by **anyone who can create that document**, Tax Invoice included. Until this
# block `docnum.override` was Owner + Director by default (§0 fifty-fourth
# block), and because `ensure_builtin_roles()` never rewrites a live role, a
# Sales Manager raising a tax invoice saw the box read-only on every document.
#
# ⚠ **IMPLIED, not granted.** On an endpoint named here, `has_perm(
#   "docnum.override")` answers True for a login holding that document's
#   create permission. No stored role, no grant and no route classification
#   moves, so nothing is written to the database; every module keeps asking
#   for `docnum.override` by name and none of them was edited (`quotation.py`
#   stays frozen). Outside these endpoints the permission means what it meant.
#
# ⚠ **A login whose own BLOCK list names `docnum.override` stays blocked** —
#   block wins, the fifty-sixth block's rule.
#
# ⚠ The forward-only rule is unchanged and server-side (`docnum.validate()`),
#   and the counter still moves past a typed number. An issued tax invoice's
#   number stays locked on its edit form; a purchase order's stays typeable
#   only while it is a `Draft`.
DOC_NUMBER_CREATE_PERMS = {
    "invoice.create_invoice": "invoice.create",
    "invoice.from_boq": "invoice.create",
    "proforma.create_proforma": "proforma.create",
    "proforma.from_boq": "proforma.create",
    "proforma.create_standalone": "proforma.create",
    "proforma.edit_proforma": "proforma.create",
    "quotation.create_quotation": "quotation.create",
    "quotation.edit_quotation": "quotation.create",
    "purchase.create_purchase": "purchase.create",
    "purchase.from_boq": "purchase.create",
    "purchase.from_draft": "purchase.create",
    "purchase.edit_purchase_rates": "purchase.create",
    "po_draft.create_po": "po.create",
    "po_draft.edit_po": "po.create",
    "challan.create_dc": "dc.create",
    "challan.edit_dc": "dc.create",
    "ra.create_ra": "ra.create",
    "ra.edit_ra": "ra.create",
    "merged_ra.create_merged": "ra.create",
    "receipt.new_receipt": "receipt.create",
    "receipt.edit_receipt": "receipt.create",
    "measurement.create_ms": "measurement.create",
    "measurement.edit_ms": "measurement.create",
    "workorder.create_wo": "purchase.create",
    "workorder.edit_wo": "purchase.create",
    "boq.create_boq": "boq.create",
    "boq.edit_boq": "boq.create",
    # Import from Excel renders the create form through the `imported=` seam
    # on its apply step, under the document's own create permission.
    "docimport.apply_proforma": "proforma.create",
    "docimport.apply_purchase": "purchase.create",
    "docimport.apply_quotation": "quotation.create",
    "docimport.apply_measurement": "measurement.create",
    "docimport.apply_challan": "dc.create",
    "docimport.apply_dpo": "po.create",
    "docimport.apply_ra": "ra.create",
}


def may_type_ti_number() -> bool:
    """
    May the signed-in reader set a TAX INVOICE NUMBER by hand, the way Tally
    Prime issued it (17 Nov 2026, §0 seventy-ninth block)? Whoever reached the
    create or edit page may — the route's own permission is the gate — unless
    their own BLOCK list names `docnum.override` (an Owner's lists are ignored,
    the fifty-sixth block's rule).
    """
    user = current_user() or {}
    if OWNER_PERM in role_permissions_of(user):
        return True
    return "docnum.override" not in (user.get(PERM_DENY_FIELD) or [])


def _doc_number_implied(user, held: set) -> bool:
    """Is `docnum.override` implied here by the document's create permission?"""
    from flask import has_request_context
    if not has_request_context():
        return False
    need = DOC_NUMBER_CREATE_PERMS.get(request.endpoint or "")
    if not need or need not in held:
        return False
    return "docnum.override" not in ((user or {}).get(PERM_DENY_FIELD) or [])

# ⚠ **A PANEL PERMISSION IS ASKED THROUGH ITS OWN PREDICATE, and that is not
#   cosmetic.** `tests/test_nav_visibility.py::test_the_dashboard_names_no_
#   permission_id_anywhere_in_its_code` refuses a permission id written as a
#   literal anywhere in `dashboard.py`, because a card that names one is a
#   second list beside this registry and the two can disagree with nothing
#   failing. Every nav entry and card therefore asks `can_reach(<endpoint>)`.
#
#   A **panel** cannot: it is not an endpoint, so `can_reach()` has no answer
#   for it (that is the whole reason `PANEL_PERMISSIONS` above exists). So the
#   id stays in THIS file, inside a named predicate, and the dashboard asks the
#   predicate. One list, still — and the next panel on the dashboard gets a
#   predicate here rather than a literal there.
#
#   28 October 2026, §0 fifty-eighth block, item 4: the P&L is one click from
#   the dashboard, so `dashboard.index` joined `project.pnl`'s endpoint tuple
#   above and this is how the row that draws the link asks about it.

def can_see_pnl() -> bool:
    """May the signed-in reader see a project's Profit & Loss (CC-2 **C6**)?

    The one question `dashboard.py` and anything else outside `projectview.py`
    asks about that panel. Owner and Director by default — see
    `PANEL_PERMISSIONS` and `BUILTIN_ROLES`.
    """
    return has_perm("project.pnl")


def can_see_wages() -> bool:
    """May the signed-in reader see wage figures (CC-2 **B4**)?

    `attendance.view` — Owner, Director and HR by default. Spec-traced to B4:
    *"HR information is restricted from Sales, Purchase and Accounts."* ⚠ It
    is asked through a predicate here for `can_see_pnl()`'s reason: this is
    the one list, and `dashboard.py` may name no permission id in its own code
    (`tests/test_nav_visibility.py`). The dashboard's per-project margin asks
    it so a reader who may not see wages gets a figure that excludes site
    labour **and is told so** — `projectview._pnl_panel()`'s own arrangement.
    """
    return has_perm("attendance.view")


# ── Hidden blueprints — a module switched OFF for everybody ──────────────────
#
# A blueprint named here is refused by `_gate()` for **everyone, an Owner
# included**, and `can_reach()` answers False for it so every card and link
# vanishes. Its permissions and its registry rows are NOT touched: they stay in
# `PERMISSIONS`, they stay in `BUILTIN_ROLES`, and every stored role keeps
# exactly the grants it had. That is the whole point of a toggle rather than a
# deletion — **un-hiding is one line here**, weeks from now, with no revert
# spread across the registry, the access matrix and a pile of tests, and every
# role's grants come back precisely as they were.
#
# ⚠ **It is a hide, not a permission.** While a module is hidden its permissions
#   gate nothing: `/roles` renders their checkboxes disabled and labelled
#   *module hidden*, and a POST can neither add nor remove one — the stored
#   value is carried through untouched (`_merge_hidden_grants()`), so the day
#   the module comes back nobody has to remember who held what.
#
# The product catalogue was hidden on 11 September 2026 by the client-facing
# owner, on the ground that the twelve seeded items may have nothing to do with
# the client and he is not sure — CLIENT_CHANGES.md §0, the twenty-seventh
# block. `dashboard._metrics()` and `purchase._product_options()` read the same
# toggle, so nothing draws a catalogue item or a catalogue count while it is
# hidden. Existing quotations, proformas, tax invoices and purchase orders keep
# their catalogue lines — those are snapshots.
HIDDEN_BLUEPRINTS = {"product"}


def blueprint_hidden(name: str) -> bool:
    """Is this blueprint switched off? The one reader every surface uses."""
    return name in HIDDEN_BLUEPRINTS


def is_hidden_endpoint(endpoint) -> bool:
    """`product.list_products` → is the `product` blueprint hidden?"""
    if not endpoint:
        return False
    return blueprint_hidden(endpoint.split(".", 1)[0])


# ── The approval ladder, switched OFF in code (12 September 2026) ────────────
#
# `approval.LADDER_ON` is the switch and `approval.ladder_on()` its one
# accessor (CLIENT_CHANGES.md §0, twenty-eighth block). While it is off the
# `approval` blueprint — the eight approve/reject routes — is treated here
# exactly as a hidden blueprint is, with its own reason: refused at the gate
# for everyone, an Owner included, BEFORE any permission is consulted; a
# stranger gets the ordinary login bounce; `can_reach()` says no; the five
# `*.approve` permissions render disabled on `/roles`, labelled *switched off*,
# and a save can neither add nor remove one (`_merge_hidden_grants()`); and
# `docs/ACCESS_MATRIX.md` marks them. The permissions and the registry rows are
# untouched, so the day the ladder returns every role reads as it did.
#
# ⚠ `approval.py` imports THIS module at module level, so the switch is read
#   through a function-body import — the `_shell()` hatch — and never at
#   module level: `test_auth_imports_nothing_that_prints` holds this module's
#   module-level imports to three, and approval.py is not one of them.
APPROVAL_BLUEPRINT = "approval"


def _ladder_on() -> bool:
    import approval
    return approval.ladder_on()


def approvals_switched_off() -> bool:
    """Is the approval ladder switched off in code? Read, never cached."""
    return not _ladder_on()


# The two reasons a blueprint can be off for everybody. Logged verbatim on a
# refusal, and what `/roles` and the access matrix label a frozen grant with.
OFF_HIDDEN = "blueprint hidden"
OFF_APPROVALS = "approvals switched off"


def blueprint_off_reason(name: str) -> str:
    """
    Why this blueprint is off for everybody — `""` when it is not.

    `OFF_HIDDEN` for a name in `HIDDEN_BLUEPRINTS`; `OFF_APPROVALS` for the
    approval blueprint while the ladder is off. The gate, `can_reach()`, the
    roles editor and the matrix all read THIS, so the two toggles cannot be
    honoured in one place and forgotten in another.
    """
    if name in HIDDEN_BLUEPRINTS:
        return OFF_HIDDEN
    if name == APPROVAL_BLUEPRINT and approvals_switched_off():
        return OFF_APPROVALS
    return ""


def endpoint_off_reason(endpoint) -> str:
    """`approval.approve_ra` → why its blueprint is off, or `""`."""
    if not endpoint:
        return ""
    return blueprint_off_reason(endpoint.split(".", 1)[0])


def _permissions_gating_only(off_reason: str) -> set:
    """
    Permission ids whose EVERY classified endpoint sits in a blueprint that is
    off for `off_reason`. Derived from the registry rather than listed, so a
    permission whose routes are split across an off and a live blueprint
    stays live: freezing it would take a reachable page with it.
    """
    gated: dict = {}
    for endpoint, perm in ROUTE_PERMISSIONS.items():
        if perm in (PUBLIC, AUTHENTICATED):
            continue
        gated.setdefault(perm, []).append(endpoint)
    return {perm for perm, endpoints in gated.items()
            if all(endpoint_off_reason(e) == off_reason for e in endpoints)}


def hidden_permissions() -> set:
    """
    Permission ids that gate **nothing reachable** while the toggle stands —
    every endpoint they classify sits in a hidden blueprint.

    Derived from the registry rather than listed, so a permission whose routes
    are split across a hidden and a visible blueprint stays live: hiding it
    would take a reachable page with it.
    """
    return _permissions_gating_only(OFF_HIDDEN)


def switched_off_permissions() -> set:
    """
    The `*.approve` permissions while the ladder is off — every endpoint each
    of them classifies is an approval route. Empty while the ladder is on.
    """
    return _permissions_gating_only(OFF_APPROVALS)


def frozen_permissions() -> set:
    """
    Every permission `/roles` draws disabled and a save carries through
    untouched: the hidden module's and, while the ladder is off, the
    approval ones. One set, so the editor, the POST filter and the merge
    cannot freeze different things.
    """
    return hidden_permissions() | switched_off_permissions()


def frozen_reason(perm: str) -> str:
    """Why a frozen permission is frozen — for the label beside its box."""
    if perm in hidden_permissions():
        return OFF_HIDDEN
    if perm in switched_off_permissions():
        return OFF_APPROVALS
    return ""


ROUTE_PERMISSIONS = {
    # ── Public ───────────────────────────────────────────────────────────────
    # `/setup` is public *conditionally*: it renders only while `users` is
    # empty and redirects the moment one exists, so the public window closes by
    # itself rather than needing to be closed. See `setup()`.
    "auth.login":                 PUBLIC,
    "auth.setup":                 PUBLIC,
    # Flask registers this whether or not a /static folder exists. This app has
    # none — every asset is a base64 data URI (ABOUT.md §1) — so the rule
    # resolves to a 404, and gating it would only turn that 404 into a redirect.
    "static":                     PUBLIC,

    # ── Any logged-in user ───────────────────────────────────────────────────
    "auth.logout":                AUTHENTICATED,
    "auth.account":               AUTHENTICATED,

    # ── Administration ───────────────────────────────────────────────────────
    "auth.list_users":            "admin.users",
    "auth.create_user":           "admin.users",
    "auth.edit_user":             "admin.users",
    "auth.deactivate_user":       "admin.users",
    "auth.activate_user":         "admin.users",
    "auth.list_roles":            "admin.roles",
    "auth.create_role":           "admin.roles",
    "auth.edit_role":             "admin.roles",
    "auth.access_log":            "admin.access_log",
    "settings.edit_settings":     "settings.edit",
    # Ask (9 December 2026). The POST on /ask writes only the assistant's own
    # `ai_calls` row, never a business record, so `ai.ask` covers both verbs.
    # /ask/draft/<id> is a GET that renders a document's create form through
    # its `imported=` seam; the view ALSO requires that document's create
    # permission, and the form's Save goes to the document's own route.
    "ask.ask_page":               "ai.ask",
    "ask.open_draft":             "ai.ask",
    "ask.usage_log":              "ai.log",

    # ── General ──────────────────────────────────────────────────────────────
    "dashboard.index":            "dashboard.view",
    "extractor.index":            "extractor.view",

    # ── BOQ chain ────────────────────────────────────────────────────────────
    "boq.list_boqs":              "boq.view",
    "boq.view_boq":               "boq.view",
    "boq.create_boq":             "boq.create",
    # The in-place edit (2 Nov 2026, §0 block of that date, Part 2) — the
    # create form saved onto the record, under the create permission (the
    # pattern every other edit route here follows).
    "boq.edit_boq":               "boq.create",
    # The largest blast radius in the app — a BOQ is the root of the whole
    # execution chain. Classified once, as `boq.delete`: the GET renders a
    # confirmation naming every dependent record and destroys nothing, the
    # POST destroys the lot through `cascade.delete_cascade()`.
    "boq.delete_boq":             "boq.delete",
    # Fill a blank HSN/SAC on a saved schedule (29 Oct 2026, §0 fifty-ninth
    # block, A1). `boq.create` — the permission that already means "write a
    # BOQ's lines". It writes a tax code and nothing else; no permission minted.
    "boq.fill_hsn":               "boq.create",
    "boq.print_boq":              "boq.print",
    # The Portrait / Landscape switch on the print (25 Nov 2026, §0 ninetieth
    # block). A print preference stored on the BOQ: whoever may print it may
    # choose how it prints. No permission minted.
    "boq.set_print_orientation":  "boq.print",
    # Import BOQ from Excel (29 Sep 2026) — the SAME permission as
    # `boq.create_boq`, on all three, and no new permission minted: every one
    # of them ends at the Create BOQ form, and whoever may fill that form in by
    # hand may fill it from their own workbook. The POSTs write only the
    # staging row, never a BOQ; the BOQ is still written by `boq.create_boq`.
    # `tests/test_boq_import.py` asserts the three stay equal to it.
    "boqimport.upload":           "boq.create",
    "boqimport.preview":          "boq.create",
    "boqimport.form":             "boq.create",

    # ── RA billing ───────────────────────────────────────────────────────────
    "ra.list_ras":                "ra.view",
    "ra.view_ra":                 "ra.view",
    "ra.create_ra":               "ra.create",
    "ra.edit_ra":                 "ra.edit",
    "ra.delete_ra":               "ra.delete",
    # Fill an HSN/SAC on an RA bill — any code while draft, a blank one once
    # issued (29 Oct 2026, §0 fifty-ninth block, A1). `ra.edit` already means
    # "change what a bill says"; no permission minted.
    "ra.fill_hsn":                "ra.edit",
    # 31 Oct 2026, §0 sixty-fourth block, Part 2 — an issued bill's tax
    # invoice, text fields only; every change logged.
    "ra.edit_text":               "invoice.edit_issued",   # was ra.edit until 2 Nov 2026 (Part 3)
    "ra.issue_ra":                "ra.issue",
    # 26 Nov 2026 (§0 ninety-second block): re-take a DRAFT's carried balance
    # from the BOQ running account. A write, on the draft's own edit grant.
    "ra.refresh_balance":         "ra.edit",
    "ra.cancel_ra":               "ra.cancel",
    "ra.print_ra":                "ra.print",

    # ── C3, the merged RA document (2 September 2026) ───────────────────
    #
    # ⚠ **NO NEW PERMISSION IS MINTED, deliberately.** A merged document is an
    #   RA document — it is built from two RA bills, it lives beside them in the
    #   register, and whoever may see the legs may see their sum. A
    #   `merged_ra.*` family would be four more ids for the same roles to be
    #   granted, and one that reaches no role is the failure §2g records
    #   shipping three times.
    #
    # ⚠ **`create` carries `ra.create` and `cancel` carries `ra.cancel`**, not
    #   `ra.view`. Both write; a read verb on a writing route is §7 gap 24b.
    #   `/merged/create` answers GET and POST under one permission, which is the
    #   ordinary case this registry's caveat covers: the GET renders the picker
    #   and writes nothing, so the stricter of the two is right for both.
    "merged_ra.list_merged":         "ra.view",
    "merged_ra.view_merged":         "ra.view",
    "merged_ra.create_merged":       "ra.create",
    "merged_ra.print_merged":        "ra.print",
    "merged_ra.cancel_merged":       "ra.cancel",
    # 31 Oct 2026, §0 sixty-fourth block, Part 2 — the merged tax invoice's
    # text after issue, under the bill's own edit permission.
    "merged_ra.edit_text":           "invoice.edit_issued",   # was ra.edit until 2 Nov 2026 (Part 3)

    # ── Money in ─────────────────────────────────────────────────────────────
    "receipt.list_receipts":      "receipt.view",
    "receipt.statement":          "receipt.view",
    "tilist.list_all":            "invoice.view",   # 26 Nov 2026, every tax invoice (rows gated per kind)   # 26 Nov 2026, the BOQ statement of account
    "receipt.new_receipt":        "receipt.create",
    "receipt.edit_receipt":       "receipt.edit",
    "receipt.delete_receipt":     "receipt.delete",
    "client.list_clients":        "client.view",
    "client.edit_party":          "client.edit",

    # ── Quotation chain ──────────────────────────────────────────────────────
    "quotation.list_quotations":  "quotation.view",
    "quotation.view_quotation":   "quotation.view",
    "quotation.create_quotation": "quotation.create",
    "quotation.update_quotation": "quotation.edit",
    "quotation.delete_quotation": "quotation.delete",
    # 31 Oct 2026, §0 sixty-fourth block — edit the quotation's CONTENT. Under
    # `quotation.create` (the tier that writes one), not `quotation.edit`,
    # which is the deal-fields update and was never a document edit.
    "quotation.edit_quotation":   "quotation.create",
    # The Portrait / Landscape switch on the printed quotation (25 Nov 2026,
    # §0 ninetieth block). `quotation.edit`, the tier that already writes a
    # quotation's non-content fields; no permission minted.
    "quotation.set_print_orientation": "quotation.edit",
    "proforma.list_proformas":    "proforma.view",
    "proforma.view_proforma":     "proforma.view",
    "proforma.create_proforma":   "proforma.create",
    "proforma.delete_proforma":   "proforma.delete",
    # Pictures beside a line (21 Oct 2026, lineimage.py). Choosing what the
    # invoice shows is part of raising it; no permission was minted.
    "proforma.pictures":          "proforma.create",
    # Fill a blank HSN on a proforma (29 Oct 2026, §0 fifty-ninth block, A1) —
    # the Pictures page's precedent and its permission. No permission minted.
    "proforma.fill_hsn":          "proforma.create",
    # Raised FROM a BOQ (22 Oct 2026, CLIENT_CHANGES.md §0 fifty-first
    # block). The same document in the same series, so the same permission
    # as raising it from a quotation / a proforma — none was minted.
    "proforma.from_boq":          "proforma.create",
    # 17 Nov 2026, §0 seventy-fifth block — a PI with no BOQ and no quotation.
    "proforma.create_standalone": "proforma.create",
    # 31 Oct 2026, §0 sixty-fourth block — correct an issued proforma.
    "proforma.edit_proforma":     "proforma.create",
    "invoice.list_invoices":      "invoice.view",
    "invoice.view_invoice":       "invoice.view",
    "invoice.create_invoice":     "invoice.create",
    "invoice.from_boq":           "invoice.create",
    # ⚠ CANCEL, not delete. There is no delete route for a tax invoice
    #   anywhere in this app, by design — see the catalogue note on
    #   `invoice.cancel` and `cascade.py`'s hard stop.
    "invoice.cancel_invoice":     "invoice.cancel",
    # Fill a blank HSN on an ISSUED tax invoice (29 Oct 2026, §0 fifty-ninth
    # block, A1). `invoice.create` — a cancelled invoice is refused in the
    # view, not by a second permission. No permission minted.
    "invoice.fill_hsn":           "invoice.create",
    # 31 Oct 2026, §0 sixty-fourth block, Part 2 — correct an issued
    # standalone tax invoice; number locked, every change logged.
    "invoice.edit_invoice":       "invoice.edit_issued",   # was invoice.create until 2 Nov 2026 (Part 3)

    # ── Buy side ─────────────────────────────────────────────────────────────
    "purchase.list_purchases":    "purchase.view",
    "purchase.view_purchase":     "purchase.view",
    "purchase.create_purchase":   "purchase.create",
    "purchase.from_boq":          "purchase.create",
    "purchase.from_draft":        "purchase.create",
    "purchase.update_purchase":   "purchase.edit",
    "purchase.delete_purchase":   "purchase.delete",
    # ⚠ **`purchase.create`, deliberately, and not `purchase.edit`.**
    # `purchase.edit` is labelled "Update a purchase order's status" and
    # that is what it means — moving an order along its lifecycle.
    # `/purchase/edit/<id>` changes what this company has agreed to PAY a
    # vendor, which is the same authority `/purchase/create` confers and a
    # strictly larger one than marking a delivery received. Every role that
    # holds `purchase.edit` today also holds `purchase.create`, so this
    # classification moves no cell of the access matrix; it is chosen for
    # the day a storekeeper is given status rights and must not be able to
    # reprice an order. No new permission was minted: inventing one would
    # force a per-role decision that CLIENT_CHANGES-2.md B4 does not
    # authorise us to take on the client's behalf.
    "purchase.edit_purchase_rates": "purchase.create",
    # Pictures beside a line (21 Oct 2026, lineimage.py) — what goes to the
    # vendor, so the reprice route's permission and its two refusals.
    "purchase.pictures":          "purchase.create",
    "po_draft.list_pos":          "po.view",
    "po_draft.view_po":           "po.view",
    "po_draft.create_po":         "po.create",
    "po_draft.edit_po":           "po.edit",
    "po_draft.delete_po":         "po.delete",
    "po_draft.print_po":          "po.print",
    # ── Work orders (5 October 2026, CLIENT_CHANGES.md §0 forty-first block,
    #    ruling I). ⚠ **No permission minted — every route carries the
    #    PURCHASE ORDER's own id for the same action**, so whoever may create,
    #    edit, issue, cancel, print or delete a buy-side PO may do exactly the
    #    same to a work order, and nobody else. Reusing the ids is what makes
    #    that parity hold on a LIVE database whose stored roles an Owner has
    #    edited: a freshly minted `wo.*` would reach no stored role at all
    #    (ABOUT.md §2g, "a permission the registry knows and no role holds"),
    #    and every later `/roles` edit would have to be made twice. The
    #    `merged_ra.py` / `attachment.py` / `boqimport.py` precedent.
    #    Per action, mirrored from the rows above:
    #      view / print            -> purchase.view   (view_purchase IS the PO's print)
    #      create / import / edit  -> purchase.create (edit changes what we agreed to
    #                                  PAY — `edit_purchase_rates`' reasoning)
    #      issue / cancel          -> purchase.edit   (a lifecycle move — a PO is
    #                                  issued and cancelled by `update_purchase`)
    #      delete                  -> purchase.delete, and NOT Owner-only
    #                                  since 21 October 2026 — it follows the
    #                                  PO out of OWNER_ONLY by ruling I
    "workorder.list_wos":         "purchase.view",
    "workorder.view_wo":          "purchase.view",
    "workorder.print_wo":         "purchase.view",
    "workorder.create_wo":        "purchase.create",
    "workorder.import_wo":        "purchase.create",
    "workorder.import_preview":   "purchase.create",
    "workorder.edit_wo":          "purchase.create",
    "workorder.issue_wo":         "purchase.edit",
    "workorder.cancel_wo":        "purchase.edit",
    "workorder.delete_wo":        "purchase.delete",
    "po_draft.pictures":          "po.edit",     # pictures beside a line, 21 Oct 2026

    # ── Dispatch ─────────────────────────────────────────────────────────────
    "challan.list_dcs":           "dc.view",
    "challan.view_dc":            "dc.view",
    "challan.create_dc":          "dc.create",
    "challan.edit_dc":            "dc.edit",
    "challan.delete_dc":          "dc.delete",
    "challan.print_dc":           "dc.print",

    # ── The measurement sheet (CC-2 C2) ──────────────────────────────────────
    # `/measurement/edit/<id>` and `/measurement/delete/<id>` each answer both
    # GET and POST at one endpoint — the confirm page and the write — exactly as
    # `/dc/delete/<id>` does, so each carries one row.
    "measurement.list_ms":        "measurement.view",
    "measurement.view_ms":        "measurement.view",
    "measurement.create_ms":      "measurement.create",
    "measurement.edit_ms":        "measurement.edit",
    "measurement.delete_ms":      "measurement.delete",
    "measurement.print_ms":       "measurement.print",

    # ── Employee costs ───────────────────────────────────────────────────────
    "charge.list_charges":        "charge.view",
    "charge.new_charge":          "charge.create",
    "charge.edit_charge":         "charge.edit",
    "charge.delete_charge":       "charge.delete",

    # ── B8, file attachments (CC-2, 2 September 2026) ────────────────────────
    #
    # ⚠ **NO NEW PERMISSION IS MINTED FOR AN ATTACHMENT, deliberately.** Whoever
    #   may view a charge may view the document that charge is evidenced by;
    #   whoever may delete a charge may remove its supporting file. A separate
    #   `attachment.*` family would be four more ids to grant, and a role that
    #   held `charge.view` without it would see a list of files it could not
    #   open — a permission that reaches no role is exactly the failure ABOUT.md
    #   §2g records shipping three times.
    #
    # ⚠ **Three endpoints PER PARENT rather than three in total**, because this
    #   registry maps one endpoint to one permission and an attachment's
    #   permission depends on which record it hangs off. `attachment.py` mints
    #   them from `PARENTS` for exactly that reason; the alternative was one
    #   endpoint classified `AUTHENTICATED` with the real check hidden in the
    #   view, which is the weakening B5 exists to prevent.
    #
    # ⚠ **`delete_*` carries the parent's DELETE permission, not its view one.**
    #   It answers POST only and it destroys a file. A read verb on a writing
    #   POST is §7 gap 24b, and this is the registry caveat that catches it.
    "attachment.view_charge":      "charge.view",
    "attachment.download_charge":  "charge.view",
    "attachment.delete_charge":    "charge.delete",
    "attachment.view_receipt":     "receipt.view",
    "attachment.download_receipt": "receipt.view",
    "attachment.delete_receipt":   "receipt.delete",
    # C4, the employee master. `/employee/delete/<id>` answers both verbs and is
    # classified once, as `employee.delete`: its GET renders a confirmation and
    # destroys nothing, so the stricter of the two permissions is the right one
    # for both. That is the ordinary case this registry's fourth caveat
    # describes, not the `/projects/view/<id>` exception.
    "employee.list_employees":    "employee.view",
    "employee.view_employee":     "employee.view",
    "employee.new_employee":      "employee.create",
    "employee.edit_employee":     "employee.edit",
    "employee.delete_employee":   "employee.delete",

    # ── Attendance and site-wise labour cost (C5) ────────────────────────────
    # `/attendance/delete/<id>` answers both verbs and is classified once, as
    # `attendance.delete`: its GET renders a confirmation and destroys nothing,
    # so the stricter of the two is right for both. The ordinary case this
    # registry's fourth caveat describes, not the `/projects/view/<id>`
    # exception.
    "attendance.list_attendance":  "attendance.view",
    # Item B, 27 October 2026 (CLIENT_CHANGES.md §0's fifty-fourth block). A
    # range of days, filtered and totalled per worker. ⚠ **No new permission,
    # by the brief**: a role that may read one day's labour cost may read a
    # fortnight's, and the page writes nothing.
    "attendance.search_attendance": "attendance.view",
    # Unassigned labour (5 November 2026, §0 sixty-sixth block, ruling 3).
    # ⚠ **Both routes under `labour.assign`, the READ included.** The screen
    # exists only to be acted on — it is a worklist, not a register — and a
    # role that may read it and not empty it would be shown a page of
    # questions it cannot answer. The wages on it are no more than
    # `/attendance/` already shows, and both default holders of
    # `labour.assign` hold `attendance.view` too.
    "attendance.unassigned_labour": "labour.assign",
    "attendance.assign_labour":    "labour.assign",
    # 23 November 2026 (§0 eighty-fifth block): the bulk assign. Carries
    # `labour.assign`; the VIEW refuses anyone who is not an Owner. Not in
    # OWNER_ONLY, which is the destroy-a-document tier.
    "attendance.assign_projects":   "labour.assign",
    "attendance.mark_attendance":  "attendance.create",
    "attendance.edit_attendance":  "attendance.edit",
    "attendance.delete_attendance": "attendance.delete",

    # ── Payslips, the pay ledger and the attendance import (29 October 2026,
    # §0 fifty-fifth block). The two delete routes answer both verbs; their GET
    # confirms and destroys nothing, so the stricter permission is right for
    # both — the attendance delete's reasoning, one register along.
    # Staff access (29 October 2026, §0 fifty-sixth block): a login's own
    # ALLOW / BLOCK lists, under the Users page's own permission.
    "auth.staff_access":           "admin.users",
    "auth.edit_staff_access":      "admin.users",
    "payroll.payroll_register":    "payroll.view",
    "payroll.generate":            "payroll.edit",
    "payroll.view_slip":           "payroll.view",
    "payroll.save_extras":         "payroll.edit",
    "payroll.refresh_slip":        "payroll.edit",
    "payroll.issue_slip":          "payroll.issue",
    "payroll.cancel_slip":         "payroll.issue",
    "payroll.print_slip":          "payroll.view",
    "payroll.print_month":         "payroll.view",
    # Choosing which slips (13 November 2026, §0 seventy-third block). No new
    # permission: printing is reading, issuing is issuing, a draft is an edit.
    "payroll.print_selected":      "payroll.view",
    "payroll.issue_selected":      "payroll.issue",
    "payroll.create_selected":     "payroll.edit",
    "payroll.list_entries":        "payroll.view",
    "payroll.add_entry":           "payroll.edit",
    "payroll.edit_entry":          "payroll.edit",
    "payroll.delete_entry":        "payroll.delete",
    "payroll.delete_slip":         "payroll.delete",   # DRAFT only, §0 86th
    "payimport.upload":            "payroll.import",
    "payimport.preview":           "payroll.import",
    "payimport.commit_import":     "payroll.import",
    "payimport.delete_import":     "payroll.delete",

    # ── Approvals (B6) ───────────────────────────────────────────────────────
    # ⚠ **Eight endpoints, not one.** A single `/approval/approve/<doc_key>/<id>`
    # would need four different permissions on one endpoint, which this registry
    # cannot express — it would have to be classified `AUTHENTICATED` with the
    # real check hidden in the view, which is the weakening B5 exists to
    # prevent. `approval.py` registers the eight from one table, so the bodies
    # are still written once.
    #
    # Reject carries the same permission as approve: rejecting is an approval
    # decision, not a lesser one, and the guard that governs both is the same
    # `approval.can_approve()`.
    "approval.approve_charge":    "charge.approve",
    "approval.reject_charge":     "charge.approve",
    "approval.approve_ra":        "ra.approve",
    "approval.reject_ra":         "ra.approve",
    # C3's merged document climbs the same ladder under the same permission —
    # see the note in approval.DOCUMENTS for why it is `ra.approve` and not
    # `invoice.approve`, and for the check that the two reach the same roles.
    "approval.approve_merged_ra": "ra.approve",
    "approval.reject_merged_ra":  "ra.approve",
    "approval.approve_invoice":   "invoice.approve",
    "approval.reject_invoice":    "invoice.approve",
    "approval.approve_purchase":  "purchase.approve",
    "approval.reject_purchase":   "purchase.approve",
    # C2 — minted by the same `approval._register_routes()` loop off the fifth
    # entry in `approval.DOCUMENTS`. A document added to that table with no rows
    # here is unreachable, and `test_access_control.py` fails until they exist.
    "approval.approve_measurement": "measurement.approve",
    "approval.reject_measurement":  "measurement.approve",

    # ── Projects ─────────────────────────────────────────────────────────────
    # ⚠ **Both legs AND the merged tax invoice, in one POST** (28 October
    #   2026, §0 fifty-eighth block, item 6). It needs `ra.create` — it raises
    #   two RA bills — and nothing more: `merged_ra.create_merged` is
    #   classified `ra.create` too, so this route grants no access its two
    #   halves do not already grant on their own.
    "raboth.create_both":         "ra.create",
    "project.list_projects":      "project.view",
    "projectview.view_project":   "project.view",
    "project.create_project":     "project.create",
    "project.edit_project":       "project.edit",
    "project.delete_project":     "project.delete",

    # ── Library ──────────────────────────────────────────────────────────────
    "spec.list_specs":            "spec.view",
    "spec.view_spec":             "spec.view",
    "spec.add_spec":              "spec.create",
    "spec.edit_spec":             "spec.edit",
    "spec.delete_spec":           "spec.delete",
    "spec.picture":               "spec.edit",   # the clause's picture, 21 Oct 2026
    "product.list_products":      "product.view",
    "product.view_product":       "product.view",
    "product.add_product":        "product.create",
    "product.delete_product":     "product.delete",
    "address.list_addresses":     "address.view",
    "address.view_address":       "address.view",
    "address.add_address":        "address.create",
    "address.edit_address":       "address.edit",
    "address.delete_address":     "address.delete",
    # ⚠ Archive and un-archive are `address.delete`, NOT `address.edit`, and no
    #   permission was minted for them. Archiving is what a refused delete
    #   becomes, so the role stopped by the guard has to be the role that can
    #   take the alternative; and pulling an address out of every picker in the
    #   application is a wider act than correcting one field on it. Owner and
    #   Director hold `address.delete`. Sales Manager, Purchase Manager and
    #   Operation Head hold `address.edit` and deliberately do not get this.
    "address.archive_address":    "address.delete",
    "address.unarchive_address":  "address.delete",
    # 6 November 2026 (CLIENT_CHANGES.md §0 seventieth block): merge-then-
    # delete. `address.delete` like the archive, so Owner and Directors; it is
    # in PERMISSION_ONLY_DESTROYS below, NOT OWNER_ONLY, which is the point.
    "address.merge_address":      "address.delete",
    # GSTIN auto-fill (29 September 2026). ⚠ **FOUR endpoints, a pair PER
    #   FORM, and no permission minted.** The CAPTCHA and the lookup serve both
    #   the add form and the edit form, and the brief gates them on "the same
    #   permission as address create/edit" — which is two permissions, while
    #   this registry maps one endpoint to one. A single pair would have to
    #   carry one of them (and refuse a custom role holding only the other) or
    #   be classified `AUTHENTICATED` with the real check hidden in the view,
    #   which is the weakening B5 exists to prevent. `attachment.py`'s
    #   per-parent endpoints are the precedent. The lookup is POST-only and it
    #   writes the GSTIN cache, so it carries the WRITE permission of its form.
    "address.gst_captcha_add":    "address.create",
    "address.gst_lookup_add":     "address.create",
    "address.gst_captcha_edit":   "address.edit",
    "address.gst_lookup_edit":    "address.edit",

    # ── Import from Excel, on every other document (18 October 2026) ─────────
    #
    # ⚠ **NO PERMISSION IS MINTED, and each kind carries its DOCUMENT'S create
    #   permission on all three of its endpoints** — Import BOQ from Excel's
    #   rule (above), nine times: every one of them ends at that document's own
    #   create form (or, for a register, at that register's own validator and
    #   write), and whoever may fill the form in by hand may fill it from their
    #   own sheet. The upload and preview POSTs write only the staging row.
    #   **Three endpoints PER KIND**, minted by `docimport._register_routes()`
    #   — `approval.py`'s arrangement — because this registry maps one
    #   endpoint to one permission. `tests/test_doc_import.py` asserts every
    #   row here equals the permission of the create endpoint its kind names.
    # 31 Oct 2026, §0 sixty-fourth block, Part 5 — extra lines on a proforma.
    "docimport.upload_proforma":     "proforma.create",
    "docimport.preview_proforma":    "proforma.create",
    "docimport.apply_proforma":      "proforma.create",
    "docimport.upload_purchase":     "purchase.create",
    "docimport.preview_purchase":    "purchase.create",
    "docimport.apply_purchase":      "purchase.create",
    "docimport.upload_quotation":    "quotation.create",
    "docimport.preview_quotation":   "quotation.create",
    "docimport.apply_quotation":     "quotation.create",
    "docimport.upload_measurement":  "measurement.create",
    "docimport.preview_measurement": "measurement.create",
    "docimport.apply_measurement":   "measurement.create",
    "docimport.upload_challan":      "dc.create",
    "docimport.preview_challan":     "dc.create",
    "docimport.apply_challan":       "dc.create",
    "docimport.upload_dpo":          "po.create",
    "docimport.preview_dpo":         "po.create",
    "docimport.apply_dpo":           "po.create",
    "docimport.upload_ra":           "ra.create",
    "docimport.preview_ra":          "ra.create",
    "docimport.apply_ra":            "ra.create",
    "docimport.upload_address":      "address.create",
    "docimport.preview_address":     "address.create",
    "docimport.apply_address":       "address.create",
    "docimport.upload_spec":         "spec.create",
    "docimport.preview_spec":        "spec.create",
    "docimport.apply_spec":          "spec.create",
    "docimport.upload_employee":     "employee.create",
    "docimport.preview_employee":    "employee.create",
    "docimport.apply_employee":      "employee.create",
}


# =============================================================================
# OWNER-ONLY ROUTES — a harder rule than the permission registry above
# =============================================================================
# A route in this set requires the Owner tier — deliberately **on top of**,
# not instead of, the permission it is classified with above. This is not the
# same thing as "the underlying `*.delete` permission happens to be granted to
# Owner only" — that would be a `/roles` checkbox setting, reversible with no
# code change, the same as every other permission in this app. This is
# harder: an Owner cannot loosen it by editing a role and granting `ra.delete`
# to somebody else, the same shape as `_may_administer()` guarding
# `/users/deactivate` beyond what `admin.users` alone would allow.
#
# ⚠ **It is no longer EVERY route that destroys a document** (21 October 2026,
# CLIENT_CHANGES.md §0 **fifty-second** block). The 23 September block made
# the tier universal and said why — "destroying a document is not a checkbox".
# Five routes were taken back out of it on 21 October, and they are named in
# `PERMISSION_ONLY_DESTROYS` below rather than simply absent from here, so the
# carve-out is a decision somebody can find and account for instead of five
# gaps. **Nothing else moved**: the rule is unchanged for every endpoint still
# in this set, the Tax Invoice's cancel/void route among them.
#
# ⚠ **Archiving an address and removing one attachment are deliberately NOT
# here.** Both are real actions on a document but neither destroys one: an
# archived address is still a record (the delete-refusal's own escape hatch),
# and `attachment.delete_charge` / `attachment.delete_receipt` remove one
# uploaded file, not the charge or receipt it evidences. Owner-only is a rule
# about destroying documents, not every state-changing route that happens to
# share a `*.delete` permission with one.
#
# Read from one place — `_gate()` and `can_reach()` and nothing else, the same
# shape as `HIDDEN_BLUEPRINTS`. `tests/test_owner_only_delete.py` pins both
# sets and walks `app.url_map` for every endpoint whose path contains
# "delete", failing on one that is in neither set (nor in the test's own
# `NOT_A_DESTROY`). A new delete route is therefore unclassified — and loudly
# so — until somebody chooses its tier on purpose.
OWNER_ONLY: set = {
    # ⚠ The four transaction documents and the draft work order are NOT here
    # any more; see `PERMISSION_ONLY_DESTROYS` below.
    #
    # Cancelling a tax invoice is not deleting one — the number stays spent and
    # the record stays readable. It sits here anyway because it is the ONLY way
    # to withdraw an invoice, and withdrawing one is the same order of act as
    # destroying any other document. ⚠ It stays Owner-only through the
    # fifty-second block: a GST series is not a Director's to break.
    "invoice.cancel_invoice",
    "ra.delete_ra",
    "receipt.delete_receipt",
    "po_draft.delete_po",
    "challan.delete_dc",
    "measurement.delete_ms",
    "charge.delete_charge",
    "employee.delete_employee",
    "attendance.delete_attendance",
    # 29 October 2026 (§0 fifty-fifth block): a pay entry and an imported
    # month sit behind the HR wall with the marking and the charge.
    # ⚠ `payimport.delete_import` LEFT this set on 23 November 2026 (§0
    #   eighty-sixth block): HR got this page's 403 taking her own wrong
    #   import out. See `PERMISSION_ONLY_DESTROYS`.
    "payroll.delete_entry",
    "project.delete_project",
    "spec.delete_spec",
    "product.delete_product",
    "address.delete_address",
}


# =============================================================================
# OWNER-ONLY PAGES — not a destroy, still the Owner's (23 November 2026)
# =============================================================================
# ⚠ **The same second gate as `OWNER_ONLY`, for a page that destroys
#   nothing** — CLIENT_CHANGES.md §0 **eighty-fifth** block: the bulk assign
#   of existing attendance to projects moves labour between projects' margins
#   for up to a thousand markings in one POST, and the brief makes it the
#   Owner's. Kept OUT of `OWNER_ONLY` because that set is the destroy-a-
#   document tier — pinned by `tests/test_owner_only_delete.py`, and its
#   refusal page says "Deleting a document…". Checked in `_gate()` and
#   `can_reach()` in the same place, so a link to it is drawn for an Owner
#   only. ⚠ Like `OWNER_ONLY`, `docs/ACCESS_MATRIX.md` does not model it.
OWNER_ONLY_PAGES: set = {
    "attendance.assign_projects",
}


# =============================================================================
# THE DESTROY ROUTES THAT ARE *NOT* OWNER-ONLY — the fifty-second block
# =============================================================================
# ⚠ **Nothing reads this set.** `_gate()` and `can_reach()` consult
# `OWNER_ONLY` and nothing else, exactly as before, so adding an endpoint here
# does not grant anything and removing one does not refuse anything. It is a
# **declaration**: these five routes really do destroy a document and really
# are gated by their `*.delete` permission alone. Written down because the
# alternative is five names missing from the set above, which reads as an
# oversight and invites a well-meaning "fix" that quietly re-tightens a
# decision somebody took.
#
# **Why these five** (CLIENT_CHANGES.md §0, fifty-second block, 21 October
# 2026, by Manas Gawde). The 23 September block granted a Director
# `boq.delete`, `quotation.delete`, `proforma.delete` and `purchase.delete` in
# `BUILTIN_ROLES` while the Owner gate made every one of them inert — the
# catalogue said the admin tier owned the verb and the gate said otherwise, and
# the first person to tick those boxes at `/roles/edit/<id>` found a saved
# grant that changed nothing. From this block the grant is what it appears to
# be. The transaction documents are the ones a Director is answerable for; the
# records that outlive a deal are not here, and `cascade.py` still prints the
# transitive closure before the button on every one of them.
#
# **`workorder.delete_wo` is not an independent decision.** The forty-first
# block, ruling I, fixes a draft work order's access as "exactly the purchase
# order's, per action", and `purchase.delete_purchase` has just moved. It
# follows the PO or the ruling is broken;
# `tests/test_work_orders.py::test_every_work_order_route_is_classified_and_mirrored_from_the_po`
# asserts the two sit on the same side and is what would catch it.
#
# ⚠ **What did NOT move.** `invoice.cancel_invoice` (a statutory series),
# `ra.delete_ra`, `receipt.delete_receipt`, `po_draft.delete_po`,
# `challan.delete_dc`, `measurement.delete_ms`, the employee/attendance/charge
# records behind the HR wall, and the master data every document points at —
# Project, Spec, Product, Address. The measurement cap
# (`measurement.feeds_ceiling()`) and the approval ladder are untouched by this
# block, and `approval.can_modify()` is still what gates deleting an approvable
# document.
PERMISSION_ONLY_DESTROYS: set = {
    "boq.delete_boq",
    "quotation.delete_quotation",
    "proforma.delete_proforma",
    "purchase.delete_purchase",
    "workorder.delete_wo",
    # 6 November 2026 (§0 seventieth block): merge-then-delete of a LINKED
    # address. It destroys the old address record, so it is a destroy route,
    # and the client's instruction is Owner + Directors on `address.delete`.
    # ⚠ The PLAIN `address.delete_address` stays in OWNER_ONLY, untouched, and
    #   `address.merge_into()` refuses an address with nothing linked, so this
    #   is not a second door to the plain delete.
    "address.merge_address",
    # 23 November 2026 (§0 eighty-sixth block, ruled 23 Nov): HR may delete
    # her own attendance imports and DRAFT payslips. On 13 November HR got
    # "Only an Owner can do this" taking a wrong import out — the
    # /payroll/import/ "Take out" link is drawn on `payroll.delete`, which HR
    # holds, while this endpoint was in OWNER_ONLY.
    # ⚠ Gated by `payroll.delete` (Owner, Director, HR by default) PLUS a
    #   rule in the view: a non-Owner may take out only an import THEY
    #   uploaded (`payimport.may_take_out()`).
    "payimport.delete_import",
    # ⚠ A DRAFT payslip only — the route refuses an issued or cancelled slip
    #   for everybody, an Owner included; an issued slip is withdrawn by
    #   cancelling it, which is unchanged (`payroll.cancel_slip`).
    "payroll.delete_slip",
}


# =============================================================================
# BUILTIN ROLES  (B3 Owner + B4's six)
# =============================================================================
# ⚠ **CLIENT_CHANGES-2.md carries no per-role permission grid.** B4 names the
# roles and states exactly one restriction — "HR information is restricted from
# Sales, Purchase and Accounts" — plus the rule that a user may hold several.
# Everything else below is a derived starting position, not a client
# instruction, and it is deliberately editable: an Owner changes any of it with
# checkboxes on `/roles/edit`, which is the whole reason B2 puts roles in data.
#
# The one stated restriction is applied literally: `charge.*` is the wages and
# site-expense ledger, so Sales Manager, Purchase Manager and Accountant do not
# carry it. If the client wants his accountant booking wages, that is a
# checkbox and not a deploy.
#
# ⚠ The five role lines the client stated at the 19 August meeting but which
# carry **no 3A/3B/3C tag and appear nowhere in MG/SF/2026-02** — the two
# "visual dashboard" lines, HR editing salary, and the Accountant's employee
# overview and employee management — are **not** built here and no permission
# below stands in for them. See CLIENT_CHANGES-2.md, "Stated by the client, NOT
# in MG/SF/2026-02".

_ALL_PERMS = tuple(PERMISSIONS)

_OPERATIONS = [
    "dashboard.view", "boq.view", "boq.create", "boq.print",
    "ra.view", "ra.create", "ra.edit", "ra.delete", "ra.issue", "ra.cancel", "ra.print",
    # C2. Operations raise and correct the sheet the installation claim is
    # built from; `measurement.approve` is NOT here, because approving is a
    # ladder rung and is granted per role below.
    "measurement.view", "measurement.create", "measurement.edit",
    "measurement.delete", "measurement.print",
    "dc.view", "dc.create", "dc.edit", "dc.delete", "dc.print",
    "po.view", "po.create", "po.edit", "po.delete", "po.print",
    "purchase.view", "purchase.create", "purchase.edit",
    "project.view", "project.create", "project.edit",
    "spec.view", "spec.create", "spec.edit",
    "product.view", "address.view", "address.create", "address.edit",
    "client.view", "receipt.view",
]

BUILTIN_ROLES = {
    # slug: (display name, permissions)
    "owner": (
        "Owner",
        list(_ALL_PERMS),
    ),
    "director": (
        "Director",
        # Admin tier: everything operational, plus user administration and the
        # refusal log — but NOT `admin.roles`. B3 is explicit that a Director
        # "cannot alter role definitions".
        sorted(set(_OPERATIONS + [
            "extractor.view", "quotation.view", "quotation.create", "quotation.edit",
            "proforma.view", "proforma.create", "invoice.view", "invoice.create",
            "receipt.create", "receipt.edit", "receipt.delete", "client.edit",
            "charge.view", "charge.create", "charge.edit", "charge.delete",
            # B6 — the Director rung appears on all four ladders: the first of
            # the charges ladder and one half of the pair on RA / Tax Invoice /
            # PO. CC-2: "Any one Director's approval is sufficient."
            "charge.approve", "ra.approve", "invoice.approve",
            "purchase.approve",
            # C2 — the measurement ladder is the RA ladder (approval.py), so
            # the Director rung appears on it too.
            "measurement.approve",
            # C4. A Director is the Admin tier and sits inside the HR wall —
            # B4 keeps employee information from Sales, Purchase and Accounts,
            # and names none of those three here.
            "employee.view", "employee.create", "employee.edit",
            "employee.delete",
            # C5, on `employee.*`'s terms — see the catalogue note.
            "attendance.view", "attendance.create", "attendance.edit",
            "attendance.delete",
            # The payslip (29 October 2026, §0 fifty-fifth block), on
            # `attendance.*`'s terms.
            "payroll.view", "payroll.edit", "payroll.issue", "payroll.import",
            "payroll.delete",
            # Labour onto a project (5 November 2026, §0 sixty-sixth block,
            # ruling 3): Owner and Director only by default. Deliberately NOT
            # in `_OPERATIONS`, which would hand it to Operation Head — the
            # same reasoning as `project.pnl` below, and the same remedy: an
            # Owner grants it anywhere at /roles.
            "labour.assign",
            "project.delete", "spec.delete", "product.create", "product.delete",
            "address.delete", "settings.edit",
            # C6 (8 October 2026, the §0 forty-seventh block). Owner and
            # Director only by default — margin is commercially sensitive,
            # and it is deliberately NOT in `_OPERATIONS`, which would hand it
            # to Operation Head too. An Owner grants it anywhere at /roles.
            "project.pnl",
            # The five destructive verbs minted 23 September 2026. They sit on
            # the admin tier for the same reason `project.delete` does — the
            # records they destroy are roots, not leaves.
            #
            # ⚠ **Four of the five are now operative** (21 October 2026, §0
            # fifty-second block): `boq.delete`, `quotation.delete`,
            # `proforma.delete` and `purchase.delete` gate their routes on
            # their own, because those endpoints left `OWNER_ONLY`. Between
            # 23 September and 21 October this grant was deliberately inert —
            # the catalogue named the tier and the Owner gate overrode it — and
            # that gap is what the fifty-second block closes.
            #
            # ⚠ **`invoice.cancel` is still inert for a Director**, and on
            # purpose: `invoice.cancel_invoice` stays in `OWNER_ONLY` because a
            # GST series has to stay consecutive. It is granted here for the
            # reason the other four were — the catalogue states which tier the
            # verb belongs to — and the Owner check is still the harder rule
            # above it. See `PERMISSION_ONLY_DESTROYS`.
            "boq.delete", "quotation.delete", "proforma.delete",
            "purchase.delete", "invoice.cancel",
            # Item A, 27 October 2026 (§0's fifty-fourth block). Owner and
            # Director by default, as the brief sets it, and deliberately NOT
            # in `_OPERATIONS` — a statutory serial typed by hand is an
            # administrator's act, and `project.pnl` three entries up sets the
            # precedent for a panel permission on this tier. An Owner grants
            # it anywhere else at /roles/edit/<id> with a checkbox, no code
            # change and no re-login.
            "docnum.override",
            # 2 November 2026 (Part 3, Manas's ruling): an issued tax invoice
            # is corrected by Owner + Director by default and nobody else
            # until ticked — admin tier, `docnum.override`'s precedent.
            "invoice.edit_issued",
            "admin.users", "admin.access_log",
            # Ask (9 December 2026): the Directors are who the assistant is for
            # (Manas, 9 Dec 2026: Directors only). `ai.log` is NOT granted — the
            # cost log is the Owner's alone.
            "ai.ask",
        ])),
    ),
    "operation-head": (
        "Operation Head",
        # B6 — the Operation Head rung is on all four ladders too: the middle of
        # the charges ladder and the other half of the pair on RA / Tax Invoice
        # / PO. ⚠ The role is spelled "Operation Head" here; CC-2 writes
        # "Operations Head". The application's spelling is the one a lookup has
        # to match, and `approval.role_slugs_of()` reads the slug, not the name.
        sorted(set(_OPERATIONS + ["charge.view", "charge.create", "charge.edit",
                                  "charge.approve", "ra.approve",
                                  "invoice.approve", "purchase.approve",
                                  # C2 — the other half of the RA ladder.
                                  "measurement.approve"])),
    ),
    "hr": (
        "HR",
        # ⚠ **HR's real surface arrived on 29 August 2026: the employee master
        #   (C4).** Until then the only employee data in this app was the wages
        #   ledger, and this role was a stand-in for a job rather than the job.
        #
        # `employee.edit` is held deliberately, and the reasoning is worth
        # keeping: a register somebody can read but nobody can maintain is not
        # a master. ⚠ **Nobody may read that as CC-2's untagged "HR — salary
        # editing, inside employee details" having been delivered.** That line
        # carries no 3A/3B/3C tag, appears nowhere in MG/SF/2026-02, and is
        # recorded as an open item. C4 is an employee master carrying salary;
        # it is not a decision about who may change a figure on it.
        # B6 — HR holds `charge.approve` and NOTHING ELSE from the approval
        # set. It is the third and last rung of the charges ladder, and CC-2
        # puts HR on no other ladder: RA / Tax Invoice / PO are Operation Head +
        # Director. Granting the other three "for symmetry" would put HR on
        # documents the client never placed it on.
        ["dashboard.view", "charge.view", "charge.create", "charge.edit",
         "charge.delete", "charge.approve", "address.view",
         "employee.view", "employee.create", "employee.edit",
         "employee.delete",
         # C5. HR keeps the muster for the same reason it keeps the master: a
         # register somebody can read but nobody can maintain is not a
         # register, and attendance is recorded daily by whoever holds the
         # people data.
         "attendance.view", "attendance.create", "attendance.edit",
         "attendance.delete",
         # The payslip (29 October 2026, §0 fifty-fifth block): HR prepares it
         # — the client's slip is signed "Prepared By" — on `attendance.*`'s
         # terms.
         "payroll.view", "payroll.edit", "payroll.issue", "payroll.import",
         "payroll.delete"],
    ),
    "sales-manager": (
        "Sales Manager",
        ["dashboard.view", "quotation.view", "quotation.create", "quotation.edit",
         "proforma.view", "proforma.create", "invoice.view", "invoice.create",
         "client.view", "client.edit", "boq.view", "boq.create", "boq.print",
         "ra.view", "ra.print", "product.view", "spec.view",
         # C2, on `ra.view` / `ra.print`'s terms: a role that may read a claim
         # may read the measurement the claim was built from. It may not raise
         # or approve one.
         "measurement.view", "measurement.print",
         "address.view", "address.create", "address.edit", "project.view"],
    ),
    "purchase-manager": (
        "Purchase Manager",
        ["dashboard.view", "purchase.view", "purchase.create", "purchase.edit",
         "po.view", "po.create", "po.edit", "po.delete", "po.print",
         "dc.view", "dc.create", "dc.edit", "dc.print",
         "boq.view", "product.view", "spec.view",
         "address.view", "address.create", "address.edit", "project.view"],
    ),
    "accountant": (
        "Accountant",
        ["dashboard.view", "receipt.view", "receipt.create", "receipt.edit",
         "receipt.delete", "client.view", "invoice.view", "proforma.view",
         "ra.view", "ra.print", "purchase.view", "boq.view", "project.view",
         # C2, on `ra.view` / `ra.print`'s terms — see the Sales Manager note.
         "measurement.view", "measurement.print"],
    ),
}


# =============================================================================
# RECORDS
# =============================================================================

def users() -> dict:
    return STORE.setdefault("users", {})


def roles() -> dict:
    return STORE.setdefault("roles", {})


def _now() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def _esc(v) -> str:
    return P.esc(str(v or ""))


def ensure_builtin_roles() -> int:
    """
    Seed the builtin roles. Idempotent — an existing row is left alone.

    Builtin ids are the fixed slugs `role-owner`, `role-director`, … rather than
    `uuid4().hex[:12]`, for the reason `db.py` gives about the other seeders: a
    fixed id makes re-running a no-op, so a manually emptied table refills
    itself instead of accumulating a second Director. Roles created through the
    UI are minted with uuid4 in the ordinary way.

    An existing builtin's `permissions` list is **not** rewritten. Once an Owner
    has edited what Director means, a later restart must not undo it.
    """
    made = 0
    for slug, (name, perms) in BUILTIN_ROLES.items():
        rid = f"role-{slug}"
        if rid in roles():
            continue
        roles()[rid] = {
            "id":          rid,
            "name":        name,
            "permissions": sorted(set(perms)),
            "builtin":     True,
        }
        made += 1
    return made


# ── Reconciliation: the permission a later pass minted and nobody holds ──────
#
# `ensure_builtin_roles()` above is deliberately non-destructive, and that
# correctness has a standing cost: **a permission minted in a later pass never
# reaches a database that already has its roles.** The permission exists in
# code, it exists on a fresh database, and on the owner's live one no role holds
# it — so the feature it guards is unreachable by everybody, the Owner included,
# because `_gate()` has no Owner bypass.
#
# This has now shipped three times: the four `*.approve` permissions (B6),
# `employee.*` / `attendance.*` (C4 / C5) and `measurement.*` (C2). Twice it was
# repaired by a one-off `_role_grants()` copied into a migration script; the
# third time nobody noticed for a day. The three functions below are that repair
# written **once**, as a general reconciliation any later pass can run, and
# `tools/reconcile_role_permissions.py` is its command line.
#
# ⚠ **They report; they do not write.** `apply_drift()` writes and nothing calls
#   it implicitly — no import, no request hook, no `ensure_builtin_roles()`
#   side effect. Granting a permission is a decision about who may do what, and
#   the 30 August 2026 override block forbids taking it silently.


def role_permission_drift(roles_map=None) -> dict:
    """
    `{role_id: [permission, ...]}` — for every **builtin** role, the permissions
    `BUILTIN_ROLES` gives it *in code* that the stored record does not hold.

    Drift in the other direction is deliberately **not** reported. A permission
    a stored role holds and the code does not give it is an Owner's edit at
    `/roles/edit/<id>`, which `ensure_builtin_roles()` exists to preserve;
    reporting it would invite a "reconciliation" that undoes somebody's decision.

    A role in `BUILTIN_ROLES` with no stored record is skipped rather than
    reported — that is `ensure_builtin_roles()`'s job, and it is idempotent.
    """
    store = roles() if roles_map is None else roles_map
    out = {}
    for slug, (_name, perms) in BUILTIN_ROLES.items():
        rid = f"role-{slug}"
        role = store.get(rid)
        if not role:
            continue
        missing = sorted(set(perms) - set(role.get("permissions") or []))
        if missing:
            out[rid] = missing
    return out


def orphan_permissions(roles_map=None) -> list:
    """
    Every id in `PERMISSIONS` that **no stored role holds at all** — sorted.

    This is the symptom the drift above produces, stated in the form that
    matters operationally: a permission here gates a page nobody in the company
    can open. It is computed over *stored* roles rather than `BUILTIN_ROLES`,
    and that distinction is the whole point — over `BUILTIN_ROLES` the answer is
    always empty, because the Owner role is `list(_ALL_PERMS)` and therefore
    holds every permission by construction. Only a real database can drift.

    Custom roles an Owner has created count as holders, exactly like builtins:
    the question is whether *anybody* can reach the page, not whether a builtin
    can.
    """
    store = roles() if roles_map is None else roles_map
    held = set()
    for role in store.values():
        held |= set(role.get("permissions") or [])
    return sorted(set(PERMISSIONS) - held)


def apply_drift(drift, roles_map=None) -> int:
    """
    Grant `{role_id: [permission, ...]}`. Returns the number of (role,
    permission) pairs actually added.

    Additive only — it never removes a permission a role holds, so an Owner's
    own edits survive it for the same reason they survive `ensure_builtin_roles()`.
    Unknown role ids and permissions absent from `PERMISSIONS` are skipped
    rather than invented.
    """
    store = roles() if roles_map is None else roles_map
    granted = 0
    for rid, perms in drift.items():
        role = store.get(rid)
        if not role:
            continue
        have = set(role.get("permissions") or [])
        add = {p for p in perms if p in PERMISSIONS} - have
        if not add:
            continue
        role["permissions"] = sorted(have | add)
        granted += len(add)
    return granted


def find_user(username: str):
    """The user record for `username`, compared case-insensitively, or None."""
    wanted = (username or "").strip().lower()
    if not wanted:
        return None
    for u in users().values():
        if (u.get("username") or "").strip().lower() == wanted:
            return u
    return None


def create_user(username: str, display_name: str, password: str,
                role_ids: list, created_by: str = "", active: bool = True) -> dict:
    """
    Mint a user. Raises ValueError on a blank or duplicate username.

    The username is stored **as entered** and compared **case-insensitively**:
    `Yogesh` and `yogesh` are the same login, and the register shows whichever
    spelling the person actually uses.
    """
    username = (username or "").strip()
    if not username:
        raise ValueError("A username is required.")
    if not (password or ""):
        raise ValueError("A password is required.")
    if find_user(username) is not None:
        raise ValueError(f"The username {username!r} is already taken.")
    # The history reservation binds a NEW account as hard as it binds a rename
    # (see "RENAMING A LOGIN" below). Leaving it off here would make the whole
    # rule bypassable in one click: refuse to rename Priya to `sales@`, then
    # create `sales@` from scratch and re-attribute the same records.
    #
    # The company-address FORMAT rule deliberately does NOT bind here. It binds
    # what a name may be renamed *to*; `/setup`, `tools/seed_users.py` and the
    # grandfathered logins all mint names that are not addresses, and none of
    # them re-attributes anything.
    holder = username_history_holder(username)
    if holder is not None:
        raise ValueError(
            f"The username {username!r} was previously used by "
            f"{holder.get('display_name') or holder.get('username')} and "
            f"cannot be given to a new account.")

    uid = uuid.uuid4().hex[:12]
    rec = {
        "id":            uid,
        "username":      username,
        "display_name":  (display_name or "").strip() or username,
        "password_hash": generate_password_hash(password),
        "role_ids":      [r for r in (role_ids or []) if r in roles()],
        "active":        bool(active),
        "created_at":    _now(),
        "created_by":    created_by or "",
    }
    users()[uid] = rec
    return rec


# =============================================================================
# RENAMING A LOGIN  (27 September 2026, client request after go-live)
# =============================================================================
#
# On 26 September 2026 every production login was renamed from a personal name
# to a role address - `accounts@`, `hr@`, `sales@`, `purchase@` - with a one-off
# script on the server, because the application could not do it. This is that
# job put in the UI, **Owner only**, on `/users/edit/<id>`. It is not a new
# endpoint and not a new permission: it is a field on a form that already
# exists, gated exactly the way the profile photo one beside it is.
#
# WHY A RENAME IS SAFE HERE AT ALL
# --------------------------------
# **The session holds a user id and never a username** (`SESSION_KEY`), and
# every persisted reference to who did something is a uid as well: `created_by`,
# `approval.stamp_creator()`, `approval.rejected_by`, `attachment.uploaded_by`,
# `photo_updated_by`, and `address.py`'s edit log. So a rename cannot sign the
# wrong person in, cannot strand a live session - an Owner renaming **themselves**
# stays signed in, and somebody else signed in under the old name carries on
# normally - and cannot orphan a record.
#
# The only places a username STRING is stored are historical snapshots, which
# are supposed to name who acted at the time and are deliberately **not**
# rewritten: `purchase.reprice_log[].by`, `approval.approvals[].user_name` and
# `rejected_by_name`, and the in-memory `REFUSAL_LOG`. Every *lookup* -
# `find_user()` from `/login`, from `create_user()`'s duplicate check, and from
# `tools/seed_users.py` and `tools/set_password.py` - scans the live collection
# at the moment it is called, so all four resolve under the new name and stop
# resolving under the old one, which is the whole point.
#
# ⚠ **A NAME IN ANYBODY ELSE'S HISTORY CANNOT BE TAKEN.** Those snapshots
#   are strings. Hand a freed name to a different person and every one of them
#   silently re-attributes: `sales@` on a purchase order repriced last March
#   starts reading as the new holder of `sales@`. A user may take back their
#   OWN old name, because that re-attributes nothing.
#
# ⚠ **There is no general activity log in this application to write this
#   into, and one was NOT invented for it.** `REFUSAL_LOG` is refusals only, in
#   memory, and says so on its own page; ABOUT.md section 7 gap 23 records that
#   a real audit trail with retention is a different feature. So the trail lives
#   **on the record**, which is where `address.py` keeps its edit log and
#   `purchase.py` keeps its reprice log, and it is read back on the page that
#   writes it.

COMPANY_DOMAIN = "@samruddhifirepvtltd.in"

# Every address a rename may end in (8 December 2026, CLIENT_CHANGES.md §0
# ninety-fifth block). The director asked for the short form - his own login
# as yogesh@samruddhifire.in rather than yogeshbankar@samruddhifirepvtltd.in -
# and Manas ruled both are allowed. COMPANY_DOMAIN stays the first and is the
# one the messages use as the example.
#
# ⚠ These are LOGIN NAMES, not mailboxes. Nothing in this application sends
#   mail to a username (there is no password-reset e-mail, by agreement), so
#   allowing a domain here asserts nothing about who owns it.
COMPANY_DOMAINS = (COMPANY_DOMAIN, "@samruddhifire.in")

# The local part, checked AFTER the value has been lowercased. Deliberately
# narrower than RFC 5321: these are addresses office staff type into a phone,
# and every character this leaves out is one that produces a login somebody
# cannot reliably retype.
_LOCAL_PART_RE = re.compile(r"^[a-z0-9._-]+$")

# The append-only trail on the user record. One entry per rename that actually
# moved the name:
#
#     {"from": "manas", "to": "accounts@samruddhifirepvtltd.in",
#      "at": "2026-09-27 13:40",     # `_now()`, the server clock - IST in
#                                    # production, and the same stamp
#                                    # `created_at` on this record carries
#      "by": "<actor uid>",          # resolved to a name at RENDER time
#      "by_username": "owner@..."}   # and the floor under it when it will not
USERNAME_HISTORY = "username_history"


def normalise_username(raw) -> str:
    """The stored form of a NEW username: whitespace-stripped and lowercased."""
    return str(raw or "").strip().lower()


def username_format_error(name: str) -> str:
    """
    "" when `name` is a valid **new** username, else the refusal in words.

    ⚠ **Existing non-email usernames are grandfathered and this is never
      asked about them.** `manas` and `recovery` go on working and go on
      signing in exactly as they are. The rule binds what a name may be renamed
      *to*, which is the only moment this is called.
    """
    if not name:
        return "A username is required."
    domain = next((d for d in COMPANY_DOMAINS if name.endswith(d)), "")
    if not domain:
        return (f"A username must be a company address ending in "
                f"{' or '.join(COMPANY_DOMAINS)} - for example "
                f"accounts{COMPANY_DOMAIN}.")
    local = name[:-len(domain)]
    if not local:
        return f"There is nothing in front of the {domain}."
    if not _LOCAL_PART_RE.match(local):
        return ("The part in front of the @ may use letters, digits, a dot, a "
                "hyphen or an underscore, and nothing else.")
    return ""


def username_taken_by(name: str, user_id: str = ""):
    """
    The **other** user holding `name`, compared case-insensitively, or None.

    ⚠ **Deactivated accounts count.** Users are never deleted (section 3,
    *User*), every record they created still names them, and they can be
    reactivated - so their login is still theirs, and handing it on would give
    somebody else their history the moment they came back.
    """
    wanted = normalise_username(name)
    if not wanted:
        return None
    for u in users().values():
        if u.get("id") == user_id:
            continue
        if normalise_username(u.get("username")) == wanted:
            return u
    return None


def username_history_holder(name: str, user_id: str = ""):
    """
    The **other** user who has held `name` before now, or None.

    Both ends of every entry are checked. A `to` that is not somebody's current
    username is always some later entry's `from`, so checking `from` alone
    would be enough today - but that is an accident of how the trail happens to
    be written, and a reservation resting on one is a reservation a later edit
    can lose without anything going red.
    """
    wanted = normalise_username(name)
    if not wanted:
        return None
    for u in users().values():
        if u.get("id") == user_id:
            continue
        for entry in u.get(USERNAME_HISTORY) or []:
            if wanted in (normalise_username(entry.get("from")),
                          normalise_username(entry.get("to"))):
                return u
    return None


def rename_refusal(user, new_username: str) -> str:
    """
    "" when `user` may be renamed to `new_username`, else the refusal in words.

    Submitting the value the account already carries is **not** a rename and is
    never refused - see `rename_user()`, which is what makes it a silent no-op.

    Each refusal names the account it is refusing for. An Owner told only
    "already taken" goes hunting through a register in which the account in
    question is deactivated and therefore sorted to the bottom of it.
    """
    wanted = normalise_username(new_username)
    if wanted == normalise_username((user or {}).get("username")):
        return ""
    err = username_format_error(wanted)
    if err:
        return err
    uid = (user or {}).get("id") or ""
    other = username_taken_by(wanted, uid)
    if other is not None:
        state = "" if other.get("active") else ", a deactivated account"
        return (f"{wanted} is already the login of "
                f"{other.get('display_name') or other.get('username')}{state}.")
    holder = username_history_holder(wanted, uid)
    if holder is not None:
        return (f"{wanted} was previously used by "
                f"{holder.get('display_name') or holder.get('username')} and "
                f"cannot be given to anybody else. Purchase orders, approvals "
                f"and logs still carry that name as text, and handing it on "
                f"would quietly re-attribute them.")
    return ""


def rename_user(user, new_username: str, actor) -> str:
    """
    Apply the rename and append one history entry. Returns the refusal, or "".

    **Nothing but the username moves.** The id, the password hash, the roles,
    the photo, `active`, `created_at` and `created_by` are not touched, and
    `find_user()` stays case-insensitive, so the person signs in with the new
    name and the same password.

    **Submitting the unchanged value is a silent no-op and writes no history
    entry** - `address._log_edit()`'s rule one module over: a submit that moved
    nothing is not an edit, and a trail full of "renamed to the same thing" is
    a trail nobody reads.
    """
    err = rename_refusal(user, new_username)
    if err:
        return err
    wanted = normalise_username(new_username)
    if wanted == normalise_username(user.get("username")):
        return ""
    # ⚠ Appended BEFORE the write, so an Owner renaming themselves is
    #   recorded under the name they were still using when they did it.
    user.setdefault(USERNAME_HISTORY, []).append({
        "from":        user.get("username") or "",
        "to":          wanted,
        "at":          _now(),
        "by":          (actor or {}).get("id") or "",
        "by_username": (actor or {}).get("username") or "",
    })
    user["username"] = wanted
    return ""


def permissions_of(user) -> set:
    """
    The **union** of every role the user holds (B2, B4) — then the login's own
    ALLOW list added and its BLOCK list taken away (29 October 2026,
    CLIENT_CHANGES.md §0 fifty-sixth block). Block wins over allow.

    Resolved from the store on each call rather than cached on the session, so
    a role edit — or a person's list — lands on the user's next request.

    ⚠ **An `admin.*` permission is never added or removed by a person's
    list**, whatever is stored: the person page cannot mint an administrator
    or strip one. ⚠ **An Owner's lists are ignored entirely** — the Owner tier
    is B3's and is decided by roles alone; `/access/` never offers an Owner,
    and this keeps a hand-written record from changing that.
    """
    if not user:
        return set()
    out = set()
    for rid in user.get("role_ids") or []:
        role = roles().get(rid)
        if role:
            out.update(role.get("permissions") or [])
    out &= set(PERMISSIONS)
    if OWNER_PERM in out:
        return out
    allow = {p for p in (user.get(PERM_ALLOW_FIELD) or []) if _overridable(p)}
    deny = {p for p in (user.get(PERM_DENY_FIELD) or []) if _overridable(p)}
    return (out | allow) - deny


# ── A login's own lists (29 October 2026, §0 fifty-sixth block) ────────────
PERM_ALLOW_FIELD = "perm_allow"
PERM_DENY_FIELD = "perm_deny"
ACCESS_HISTORY_FIELD = "access_history"
# The roles whose holders `/access/` never lists. "Owners are not listed" is
# the client's; Directors too is the fifty-sixth block's reading of "his own
# employees" — two Directors could otherwise block each other. One line.
ACCESS_EXCLUDED_ROLES = ("role-owner", "role-director")


def _overridable(perm: str) -> bool:
    """A real permission that is not an administrator's."""
    return perm in PERMISSIONS and not perm.startswith("admin.")


def role_permissions_of(user) -> set:
    """The roles' union alone — what a login holds before its own lists."""
    out = set()
    for rid in (user or {}).get("role_ids") or []:
        role = roles().get(rid)
        if role:
            out.update(role.get("permissions") or [])
    return out & set(PERMISSIONS)


def is_owner(user) -> bool:
    """B3's Owner tier: the right to define what a role means."""
    return OWNER_PERM in permissions_of(user)


def active_owners() -> list:
    return [u for u in users().values() if u.get("active") and is_owner(u)]


def _role_names(user) -> str:
    names = [roles()[r]["name"] for r in (user.get("role_ids") or []) if r in roles()]
    return ", ".join(sorted(names)) or "—"


# =============================================================================
# SESSION
# =============================================================================

def current_user():
    """
    The logged-in user, or None.

    An account deactivated mid-session resolves to None on the very next
    request — which is what makes "urgent access removal when someone is
    dismissed" (B3) actually immediate rather than effective at next login.
    """
    uid = session.get(SESSION_KEY)
    if not uid:
        return None
    user = users().get(uid)
    if not user or not user.get("active"):
        return None
    # ⚠ The stamp and the idle window (8 December 2026) — see SESSION STAMP
    #   below. Both answer "is THIS cookie still good?", which `active` cannot.
    if str(session.get(SESSION_STAMP_KEY) or "") != stamp_of(user):
        return None
    if _idle_expired():
        return None
    return user


def has_perm(perm: str) -> bool:
    user = current_user()
    held = permissions_of(user)
    if perm in held:
        return True
    # 17 Nov 2026 (§0 seventy-seventh block): the typed document number
    # follows the create permission — `DOC_NUMBER_CREATE_PERMS`.
    return perm == "docnum.override" and _doc_number_implied(user, held)


def login_user(user, remember: bool = False) -> None:
    session.clear()
    session[SESSION_KEY] = user["id"]
    session[SESSION_STAMP_KEY] = stamp_of(user)
    session[SESSION_SEEN_KEY] = _epoch()
    if remember:
        session[REMEMBER_KEY] = True
    session.permanent = True


def logout_user() -> None:
    session.clear()


# =============================================================================
# SESSION STAMP — a password change signs out every other device
# (CLIENT_CHANGES.md §0 ninety-fifth block)
# =============================================================================
#
# **Why this exists.** The session is a SIGNED COOKIE carrying a user id, and
# nothing else. `active` is re-read on every request, so DEACTIVATING an account
# is immediate (§3 *User*). A PASSWORD RESET was not: the old cookie still named
# the same id, the id still resolved, and a phone that signed in before the
# reset stayed signed in until its 12 hours ran out. The client's three office
# staff left on 7 December 2026 and their role logins (sales@, purchase@,
# accounts@, hr@) are being reset for whoever replaces them, not deactivated -
# which is exactly the case the old design did not cover.
#
# **The mechanism.** Each user record may carry `session_stamp`, a random token.
# `login_user()` copies it into the cookie; `current_user()` refuses a cookie
# whose copy differs. Changing the record's stamp therefore invalidates every
# cookie minted before it, everywhere, at once - the cookie cannot be recalled,
# so the record moves instead.
#
# ⚠ **ABSENT IS A VALID STAMP, and that is what makes the deploy silent.** A
#   record with no `session_stamp` reads as "", and so does a cookie minted
#   before this block. Nobody is signed out by deploying it; the first reset
#   on an account is the first moment that account's old cookies die.
#
# **What bumps it:** a password set by its owner at /account (the person doing
#   it is re-stamped in place and stays signed in), a password set by an
#   administrator at /users/edit, tools/set_password.py, and the explicit
#   "Sign out everywhere" button on /users/edit.
# **What deliberately does NOT:** a USERNAME rename. The rename contract (§3
#   *User*, `rename_user()`) promises a colleague signed in under the old name
#   carries on, and nothing about a new login name says the old cookie leaked.
#   Nor a role edit: permissions are already resolved per request, so a role
#   change lands on the next click without killing anybody's session.
SESSION_STAMP_FIELD = "session_stamp"
SESSION_STAMP_KEY = "sv"       # on the cookie
SESSION_SEEN_KEY = "t"         # on the cookie: last request, epoch seconds
REMEMBER_KEY = "keep"          # on the cookie: True only when ticked at login


def stamp_of(user) -> str:
    return str((user or {}).get(SESSION_STAMP_FIELD) or "")


def bump_session_stamp(user) -> None:
    """Invalidate every session this user holds, on every device."""
    user[SESSION_STAMP_FIELD] = secrets.token_hex(8)


def restamp_own_session(user) -> None:
    """After bumping YOUR OWN stamp: keep THIS session, lose the others."""
    if session.get(SESSION_KEY) == user.get("id"):
        session[SESSION_STAMP_KEY] = stamp_of(user)


def _epoch() -> int:
    return int(datetime.datetime.now(datetime.timezone.utc).timestamp())


def _window_seconds() -> int:
    if session.get(REMEMBER_KEY):
        return REMEMBER_DAYS * 86400
    return SESSION_HOURS * 3600


def _idle_expired() -> bool:
    """
    True when this cookie has been idle longer than its own window.

    ⚠ Enforced HERE, server-side, not only by the cookie's Expires. The app's
      `permanent_session_lifetime` is now 30 days because Flask uses that one
      figure as the SIGNATURE max-age for every cookie - so without this check
      an unticked cookie copied out of a browser would verify for 30 days.
      A cookie with no `t` (minted before this block) is accepted once and
      then carries one.
    """
    seen = session.get(SESSION_SEEN_KEY)
    if seen is None:
        return False
    try:
        return _epoch() - int(seen) > _window_seconds()
    except (TypeError, ValueError):
        return True


def _touch_session() -> None:
    """Slide the idle window. Called once per gated request by `_gate()`."""
    session[SESSION_SEEN_KEY] = _epoch()


class _SessionInterface(SecureCookieSessionInterface):
    """
    The stock signed-cookie session, with a per-cookie EXPIRES.

    Flask gives every permanent session the one app-wide lifetime. An unticked
    session still gets SESSION_HOURS in the browser, so it is gone from a
    closed-and-reopened Chrome the next morning exactly as before; a ticked one
    gets REMEMBER_DAYS. The server-side check is `_idle_expired()`.
    """

    def get_expiration_time(self, app, session):
        if session.permanent and not session.get(REMEMBER_KEY):
            return (datetime.datetime.now(datetime.timezone.utc)
                    + datetime.timedelta(hours=SESSION_HOURS))
        return super().get_expiration_time(app, session)


# =============================================================================
# THE REFUSAL LOG
# =============================================================================
# Every refusal is recorded with who, what and which permission was wanted.
#
# This is the surviving half of CLIENT_CHANGES-2.md B5's audit mode. B5 asks for
# a two-stage rollout — log without blocking, then flip to enforce — and this
# pass enforces from the start instead (recorded as a deviation in the 26 August
# 2026 override block in CLIENT_CHANGES.md §0). The enumeration test replaces
# stage one's main job: it proves no endpoint is unclassified *before* the hook
# goes live. What it cannot see is a route classified **wrongly** — a permission
# scoped too tight, so a real user is blocked doing their job — and that is
# exactly what this log is for. Block and log.
#
# In memory and bounded: this is a diagnostic, not a record. It is deliberately
# NOT a persisted collection — an audit trail with retention and immutability is
# a different feature, and pretending a ring buffer is one would be worse than
# not having it (ABOUT.md §7 gap 23). Refusals also go to `app.logger` so they
# survive a restart in the ordinary server log.

REFUSAL_LOG = deque(maxlen=500)


def _log_refusal(user, endpoint: str, permission, reason: str) -> None:
    entry = {
        "at":         _now(),
        "user":       (user or {}).get("username") or "(anonymous)",
        "user_id":    (user or {}).get("id") or "",
        "endpoint":   endpoint or "(unmatched)",
        "path":       request.path,
        "method":     request.method,
        "permission": permission if isinstance(permission, str) else "(none)",
        "reason":     reason,
    }
    REFUSAL_LOG.appendleft(entry)
    try:
        from flask import current_app
        current_app.logger.warning(
            "access refused: user=%s endpoint=%s permission=%s reason=%s path=%s",
            entry["user"], entry["endpoint"], entry["permission"],
            entry["reason"], entry["path"])
    except Exception:
        pass


# =============================================================================
# THE GATE  (B5)
# =============================================================================

def _safe_next(raw: str) -> str:
    """
    A `next=` target that cannot leave this site.

    Anything not starting with a single `/` is discarded — `//evil.test` and
    `https://evil.test` both fail — so the login form cannot be turned into an
    open redirect by a crafted link.
    """
    raw = (raw or "").strip()
    if raw.startswith("/") and not raw.startswith("//"):
        return raw
    return ""


def _gate():
    """
    Default deny, in one place, on every request.

    Runs as a `before_request` hook. Returning None lets the request through;
    returning a response refuses it.

    Order matters. An **unregistered** endpoint is refused before the session is
    even consulted, because that is a configuration fault rather than an
    authentication one and the honest answer is 403 for everybody — including an
    Owner, who would otherwise be the one person who never notices.
    """
    endpoint = request.endpoint
    if endpoint is None:
        # No rule matched. Leave it to the 404 handler, which redirects to the
        # dashboard — itself gated, so an anonymous stranger still lands on the
        # login page rather than anywhere useful.
        return None

    required = ROUTE_PERMISSIONS.get(endpoint)

    if required is None:
        _log_refusal(current_user(), endpoint, None, "endpoint not in the registry")
        return _refusal_page(
            "This page has no permission declared",
            "Access control in this application is default-deny: a route that has "
            "not been classified is refused rather than opened. Nobody can reach "
            "this page, including an Owner. It needs an entry in "
            "<code>auth.ROUTE_PERMISSIONS</code>."), 403

    # A hidden blueprint beats PUBLIC: a switched-off module is off for a
    # stranger as much as for an Owner. The stranger still gets the ordinary
    # login bounce below rather than this page, because a refusal page that
    # names a module tells somebody with no session what is installed. The
    # approval blueprint is off the same way while the ladder is off.
    off = endpoint_off_reason(endpoint)

    if required == PUBLIC and not off:
        return None

    user = current_user()
    if user is None:
        # Bootstrap: with no users at all, the login form has nothing to check
        # against, so the first run goes to /setup instead of a dead end.
        if not users():
            return redirect(url_for("auth.setup"))
        _log_refusal(None, endpoint, required, "no session")
        return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))

    # The idle window slides on every request a signed-in user actually makes
    # (8 December 2026) - the same sliding 12 hours Flask's refresh-each-request
    # gave before, now checked server-side by `current_user()`.
    _touch_session()

    if off == OFF_APPROVALS:
        # The ladder is switched off in code. Refused BEFORE the permission is
        # consulted, so an Owner holding `ra.approve` is refused exactly as
        # everybody else is, and nothing is written. See approval.LADDER_ON.
        _log_refusal(user, endpoint, required, OFF_APPROVALS)
        return _refusal_page(
            "Approvals are switched off",
            "Nothing can be approved or rejected while the ladder is off; "
            "documents stand as raised and print as they are. The ladder is "
            "off in code (<code>approval.LADDER_ON</code>) for a trial period, "
            "and nobody can reach this page, an Owner included, until it is "
            "switched back on. Your roles and their permissions are "
            "unchanged."), 403

    if off:
        # Refused BEFORE the permission is consulted, so an Owner holding every
        # permission is refused exactly as everybody else is. Nothing about
        # the user's grants is changed by this; see HIDDEN_BLUEPRINTS.
        _log_refusal(user, endpoint, required, OFF_HIDDEN)
        return _refusal_page(
            "This module is switched off",
            "It has been hidden by configuration "
            "(<code>auth.HIDDEN_BLUEPRINTS</code>) and nobody can reach it, "
            "an Owner included, until it is switched back on. Your roles and "
            "their permissions are unchanged."), 403

    if required == AUTHENTICATED:
        return None

    if required not in permissions_of(user):
        _log_refusal(user, endpoint, required, "permission not held")
        label = PERMISSIONS.get(required, (required, ""))[0]
        return _refusal_page(
            "You do not have access to this page",
            f"It needs the <b>{_esc(label)}</b> permission "
            f"(<code>{_esc(required)}</code>), which none of your roles carries. "
            f"Ask an administrator to add it to one of them."), 403

    if endpoint in OWNER_ONLY and not is_owner(user):
        # Refused even though the permission check above just passed — this is
        # the harder rule OWNER_ONLY's docstring describes, checked in
        # addition to the registry rather than instead of it.
        _log_refusal(user, endpoint, required, "Owner tier required")
        return _refusal_page(
            "Only an Owner can do this",
            "Deleting a document is restricted to the Owner tier, regardless "
            "of who a role's checkboxes grant the underlying permission to. "
            "Ask an Owner to do this instead."), 403

    if endpoint in OWNER_ONLY_PAGES and not is_owner(user):
        _log_refusal(user, endpoint, required, "Owner tier required")
        return _refusal_page(
            "Only an Owner can use this page",
            "This page is restricted to the Owner tier, regardless of who a "
            "role's checkboxes grant the underlying permission to. Ask an "
            "Owner to do this instead."), 403

    return None


def can_reach(endpoint: str, user=None) -> bool:
    """
    Would `_gate()` let this user through to `endpoint`?

    **Navigation asks this; it never decides anything.** Every menu entry and
    every dashboard card is drawn only when this returns True, so a user is not
    shown a door that will slam — but the door is still locked by `_gate()`,
    which runs on the request regardless of what was drawn. Hiding is
    presentation. If a check anywhere starts looking redundant because a link is
    gone, that is the bug: the link is one `curl` away from being back.

    **It reads `ROUTE_PERMISSIONS`, the same dict the gate reads**, and it is
    written to mirror `_gate()`'s branches in the same order. That is the whole
    point — a second hand-maintained list of "what to show" drifts from the list
    of "what to allow", and every drift is either a dead link or a hidden route
    that is quietly open.
    `tests/test_nav_visibility.py::test_can_reach_agrees_with_the_gate_on_every_endpoint_for_every_role`
    sweeps all 7 builtin roles against every classified endpoint and fails on
    any disagreement, so the mirroring is asserted rather than maintained by
    memory.

    Absence is False, exactly as absence is a refusal in the gate: an
    unclassified endpoint is unreachable, so a launcher must not offer it.
    """
    required = ROUTE_PERMISSIONS.get(endpoint)
    if required is None:
        return False
    off = endpoint_off_reason(endpoint)
    if required == PUBLIC and not off:
        return True

    user = current_user() if user is None else user
    if user is None:
        return False
    if off:
        return False
    if required == AUTHENTICATED:
        return True
    if required not in permissions_of(user):
        return False
    if endpoint in OWNER_ONLY and not is_owner(user):
        return False
    if endpoint in OWNER_ONLY_PAGES and not is_owner(user):
        return False
    return True


def install(app) -> None:
    """
    The identity layer: real signing key, session lifetime, builtin roles.

    Called from `app.py` after the blueprints are registered. On its own this
    changes nothing about who can reach what — it makes login *possible*.
    `enforce()` is what makes it *required*, and the two are separate functions
    so that the commit which turns access control on is one line and one revert.
    """
    key, source = resolve_secret_key_with_source()
    app.secret_key = key
    # ⚠ Loud, and only when nobody supplied a key. It goes to **stderr** so a
    #   deployment that pipes stdout to a log still puts it in front of whoever
    #   started the process, and it never raises — see `secret_key_warning()`.
    warning = secret_key_warning(source)
    if warning:
        print(warning, file=sys.stderr, flush=True)
    # ⚠ 30 days, not 12 hours (8 December 2026). Flask uses this ONE figure as
    #   the signature max-age of every cookie, so it must cover the longest
    #   window ("Keep me signed in"). An unticked cookie still EXPIRES after
    #   SESSION_HOURS (`_SessionInterface`) and is refused after SESSION_HOURS
    #   idle server-side (`_idle_expired()`), so nothing about it got longer.
    app.permanent_session_lifetime = datetime.timedelta(days=REMEMBER_DAYS)
    app.session_interface = _SessionInterface()

    # The three session cookie flags, from the environment. Applied here because
    # this function already owns the session, and before `enforce()` closes the
    # app — the gate is only as strong as the cookie it trusts.
    cookie_config, cookie_problems = session_cookie_config()
    app.config.update(cookie_config)
    # stderr for the same reason as the key banner above: a deployment that
    # pipes stdout to a log still puts this in front of whoever started it.
    for problem in cookie_problems:
        print(f"  * WARNING: {problem}", file=sys.stderr, flush=True)

    ensure_builtin_roles()


def enforce(app) -> None:
    """
    Turn default deny on.

    Everything before this line is inert plumbing; this is the line that closes
    the application. Kept separate from `install()` so reverting the commit that
    added it restores open access without losing users, roles or the pages that
    manage them.
    """
    app.before_request(_gate)


# =============================================================================
# STYLES
# =============================================================================
# Plain string constants, not f-strings — so the CSS braces here need no
# doubling. That only applies to the f-string page bodies further down, which
# is why none of them contains a literal brace.

# `/login` and `/setup` are reached while logged out, so they carry no nav: the
# nav links to Projects and Settings, both of which would refuse. They are the
# only two pages in the app that do not layer `dashboard.BASE_STYLES`, and both
# are named with that reason in `tests/test_page_chrome.py::NO_CHROME`.
AUTH_STANDALONE_STYLES = """
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; min-height: 100vh; display: flex; align-items: center;
    justify-content: center; background: #f4f5f7;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    color: #1f2430; padding: 1.5rem;
  }
  .auth-card {
    width: 100%; max-width: 380px; background: #fff; border-radius: 10px;
    border: 1px solid #e2e5ea; box-shadow: 0 6px 24px rgba(20,25,40,.08);
    padding: 2rem 1.75rem;
  }
  .auth-brand { text-align: center; margin-bottom: 1.5rem; }
  .auth-brand img { height: 63px; }
  .auth-brand h1 { font-size: 1.15rem; margin: .75rem 0 .25rem; }
  .auth-brand p { margin: 0; font-size: .8rem; color: #6b7280; }
  .auth-card label {
    display: block; font-size: .78rem; font-weight: 600; color: #414957;
    margin-bottom: .3rem; text-transform: uppercase; letter-spacing: .03em;
  }
  .auth-card input[type=text], .auth-card input[type=password] {
    width: 100%; padding: .6rem .7rem; margin-bottom: 1rem; font-size: .95rem;
    border: 1px solid #d3d8e0; border-radius: 6px; background: #fdfdfe;
  }
  .auth-card input:focus { outline: 2px solid #c62828; outline-offset: 1px; }
  .auth-btn {
    width: 100%; padding: .65rem; font-size: .95rem; font-weight: 600;
    color: #fff; background: #c62828; border: 0; border-radius: 6px;
    cursor: pointer;
  }
  .auth-btn:hover { background: #a81f1f; }
  .auth-err, .auth-note {
    padding: .6rem .75rem; border-radius: 6px; font-size: .85rem;
    margin-bottom: 1rem;
  }
  .auth-err  { background: #fdecec; border: 1px solid #f5c2c2; color: #8c1c1c; }
  .auth-note { background: #eef4fd; border: 1px solid #c9dcf6; color: #1c4e8c; }
  .auth-brand .auth-tagline {
    margin-top: .5rem; padding-top: .5rem; border-top: 1px solid #eef0f3;
    font-size: .72rem; color: #9aa1ac;
  }
  .auth-foot { margin-top: 1.25rem; font-size: .75rem; color: #8b93a1; text-align: center; }
  .auth-foot a { color: #c62828; text-decoration: none; font-weight: 600; }
  .auth-foot a:hover { text-decoration: underline; }
  .auth-foot .auth-contact { display: inline-block; margin-top: .35rem; }
</style>
"""

AUTH_ADMIN_STYLES = """
<style>
  .auth-table { width: 100%; border-collapse: collapse; margin-top: 1rem; }
  .auth-table th {
    text-align: left; padding: .55rem .5rem; font-size: .78rem;
    text-transform: uppercase; letter-spacing: .03em;
    border-bottom: 2px solid var(--border);
  }
  .auth-table td {
    padding: .55rem .5rem; font-size: .88rem;
    border-bottom: 1px solid var(--border); vertical-align: top;
  }
  .auth-table tr:nth-child(even) { background: var(--surface); }
  .au-off { opacity: .55; }
  .au-tag {
    display: inline-block; padding: .1rem .45rem; border-radius: 10px;
    font-size: .72rem; font-weight: 600; background: #eef1f5; color: #48505e;
    margin: 0 .25rem .25rem 0;
  }
  .au-tag.owner { background: #fdecec; color: #8c1c1c; }
  .au-tag.on    { background: #e8f5e9; color: #1b5e20; }
  .au-tag.off   { background: #f2f3f5; color: #6b7280; }
  .perm-group { margin: 0 0 1.1rem; border: 1px solid var(--border); border-radius: 8px; }
  .perm-group > h4 {
    margin: 0; padding: .5rem .75rem; font-size: .8rem; background: var(--surface);
    border-bottom: 1px solid var(--border); text-transform: uppercase;
    letter-spacing: .03em;
  }
  .perm-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
    gap: .35rem .9rem; padding: .75rem;
  }
  /* A permission's name is a sentence, not a field caption: QUOTATION_STYLES'
     bare `label` rule (uppercase, .72rem, muted, spaced) is undone here. */
  .perm-grid label { font-size: .85rem; display: flex; gap: .45rem; align-items: baseline;
                     text-transform: none; letter-spacing: 0; font-weight: 500;
                     color: var(--text); }
  .perm-grid code { font-size: .74rem; color: #8b93a1; }
  .perm-grid label.perm-hidden { opacity: .55; cursor: not-allowed; }
  .perm-grid label.perm-hidden em { color: #8b93a1; font-size: .78rem; }
  .auth-form label.fld {
    display: block; font-size: .78rem; font-weight: 600; margin: .9rem 0 .3rem;
    text-transform: uppercase; letter-spacing: .03em;
  }
  .auth-form input[type=text], .auth-form input[type=password] {
    width: 100%; max-width: 420px; padding: .55rem .65rem; font-size: .92rem;
    border: 1px solid var(--border); border-radius: 6px;
  }
  .role-pick { display: flex; flex-wrap: wrap; gap: .4rem .9rem; }
  .role-pick label { font-size: .88rem; display: flex; gap: .4rem; align-items: baseline; }
  .role-pick label.role-held { opacity: .55; cursor: not-allowed; }
  .role-pick label.role-held em { color: #8b93a1; font-size: .78rem; font-style: normal; }
  .role-none { font-size: .85rem; color: #8b93a1; margin: .2rem 0 0; }
  .au-noact { color: #9ca3af; }
  .log-tbl td { font-size: .82rem; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
</style>
"""


# =============================================================================
# PAGE SHELLS
# =============================================================================

def _standalone(title: str, body: str, foot: str | None = None) -> str:
    """
    A logged-out page: brand, card, no nav.

    `foot` overrides the default footer caption (which otherwise just echoes
    `title` back — harmless on "First-run setup" but a visible duplicate on
    "Sign in", printed right under a button that already says that). Pass
    pre-composed, pre-escaped HTML; pass `""` to omit the footer entirely.
    """
    tagline = (f'<p class="auth-tagline">{_esc(B.COMPANY_TAGLINE)}</p>'
               if B.COMPANY_TAGLINE else "")
    if foot is None:
        foot_html = f'<div class="auth-foot">{_esc(title)}</div>'
    elif foot:
        foot_html = f'<div class="auth-foot">{foot}</div>'
    else:
        foot_html = ""
    return f"""<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title(title)}</title>{B.HEAD_ICON}
  {AUTH_STANDALONE_STYLES}
</head>
<body>
  <div class="auth-card">
    <div class="auth-brand">
      {B.logo_img(63)}
      <h1>{_esc(B.COMPANY_NAME)}</h1>
      <p>{_esc(B.APP_SUBTITLE)}</p>
      {tagline}
    </div>
    {body}
    {foot_html}
  </div>
</body></html>"""


def _shell(title: str, body: str) -> str:
    """
    An administration page, with the app's ordinary chrome.

    `BASE_STYLES` and `_nav` come from `chrome.py` at module level since
    14 September 2026; they were a function-body import of `dashboard` before
    that, because `dashboard.py` imports this module and a top-level import
    back was a cycle. `quotation` is still imported **inside the function
    body**: `quotation.py` imports `dashboard.py`, which reaches this module,
    so that one stays on the escape hatch `dashboard.index()` uses for the
    seeders (ABOUT.md §2).
    """
    from quotation import QUOTATION_STYLES
    return f"""<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title(title)}</title>{B.HEAD_ICON}
  {BASE_STYLES}{QUOTATION_STYLES}{AUTH_ADMIN_STYLES}{TABLE_FIT_STYLES}
</head>
<body>
{_nav()}
<main>
{body}
</main>
</body></html>"""


def _refusal_page(heading: str, detail: str) -> str:
    """
    Why this was refused, in words, on the page.

    INTRODUCTION.md §2: "a rule this system enforces has to state its reason on
    the page, in words, at the moment it fires — an error that says only
    'invalid' costs somebody an afternoon." A bare 403 is exactly that error.
    """
    body = f"""
    <div class="card" style="max-width:640px;margin:2rem auto;">
      <h2 style="margin-top:0;">{_esc(heading)}</h2>
      <p>{detail}</p>
      <p style="margin-bottom:0;">
        <a class="btn" href="{url_for('dashboard.index')}">Back to the dashboard</a>
      </p>
    </div>"""
    try:
        return _shell("Access refused", body)
    except Exception:
        # The chrome import can only fail during a partially-initialised app.
        # A refusal must still refuse, so fall back to the standalone sheet.
        return _standalone("Access refused", body)


def _alert() -> str:
    msg = (request.args.get("msg") or "").strip()
    if not msg:
        return ""
    kind = "alert-success" if request.args.get("type") == "success" else "alert-error"
    return f'<div class="alert {kind}">{_esc(msg)}</div>'


# =============================================================================
# ROUTES — session
# =============================================================================

# A hash of a value nobody holds, minted once at import. `login()` verifies the
# submitted password against this when the username does not exist, so that the
# not-found path costs the same scrypt work as the found path and the response
# time stops saying whether an account is real. It can never match: the input is
# 32 random bytes that are discarded immediately.
#
# Generated rather than hardcoded on purpose — a literal hash in this file would
# be a published value, and `tests/test_auth.py` reads every module's AST to
# keep exactly that kind of constant out of the codebase.
_DUMMY_HASH = generate_password_hash(secrets.token_hex(32))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """The one public page that grants a session."""
    if not users():
        return redirect(url_for("auth.setup"))

    nxt = _safe_next(request.values.get("next", ""))
    error = ""

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        user = find_user(username)

        # One message for every failure. Distinguishing "no such user" from
        # "wrong password" tells an attacker which half to keep working on.
        #
        # ⚠ **The message was never the leak. The clock was.**
        # `check_password_hash` is scrypt and costs ~70 ms; it only ran when
        # `find_user()` returned a record, so an unknown username was answered
        # in ~0.3 ms and a real one in ~70 ms — **239x**, measured. That is not
        # a side channel needing statistics to see: it is visible in a
        # browser's network tab, over the internet, on the first attempt, and
        # it enumerates every valid username in this install however carefully
        # the page is worded. Paired with §7 gap 22 (no rate limit, no
        # lockout) it turns password guessing from "guess a name and a
        # password" into "guess a password for a name you know is real".
        #
        # So the not-found path pays the same cost: hash the supplied password
        # against a fixed dummy and throw the answer away. `_DUMMY_HASH` is
        # minted once at import from a random value nobody holds, so it can
        # never match anything.
        if user is None:
            check_password_hash(_DUMMY_HASH, password)

        if (user is None
                or not check_password_hash(user.get("password_hash") or "", password)):
            error = "That username and password do not match."
        elif not user.get("active"):
            # Said plainly on purpose: a dismissed employee's own account is not
            # a secret from them, and "wrong password" would send an honest user
            # off resetting a password that is not the problem.
            error = "That account has been deactivated. Ask an administrator."
        else:
            login_user(user, remember=request.form.get("remember") == "1")
            return redirect(nxt or url_for("dashboard.index"))

    err_html = f'<div class="auth-err">{_esc(error)}</div>' if error else ""
    nxt_html = f'<input type="hidden" name="next" value="{_esc(nxt)}"/>' if nxt else ""
    body = f"""
    {err_html}
    <form method="post">
      {nxt_html}
      <label for="username">Username</label>
      <input id="username" name="username" type="text" autocomplete="username"
             autofocus required
             value="{_esc(request.form.get('username', '') if request.method == 'POST' else '')}"/>
      <label for="password">Password</label>
      <input id="password" name="password" type="password"
             autocomplete="current-password" required/>
      <label class="auth-keep" for="remember"
             style="display:flex;gap:.5rem;align-items:flex-start;margin:.9rem 0 1.1rem;font-weight:400;font-size:.85rem;line-height:1.35;text-transform:none;letter-spacing:normal;color:#374151;">
        <input id="remember" name="remember" type="checkbox" value="1"
               style="width:auto;margin:.15rem 0 0;"{' checked' if request.method == 'POST' and request.form.get('remember') == '1' else ''}/>
        <span>Keep me signed in on this device for {REMEMBER_DAYS} days.
          <span style="color:#6b7280;">Leave unticked on a shared office computer.</span></span>
      </label>
      <button class="auth-btn" type="submit">Sign in</button>
    </form>"""

    contact = ""
    if B.has(B.COMPANY_PHONE, B.COMPANY_EMAIL):
        contact = (f'<br/><span class="auth-contact">'
                   f'<a href="tel:{_esc(B.COMPANY_PHONE)}">{_esc(B.COMPANY_PHONE)}</a>'
                   f' &middot; '
                   f'<a href="mailto:{_esc(B.COMPANY_EMAIL)}">{_esc(B.COMPANY_EMAIL)}</a>'
                   f'</span>')
    foot = f"Forgot your password? Ask an administrator.{contact}"
    return _standalone("Sign in", body, foot=foot)


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    """
    GET confirms, POST destroys.

    The same shape as every delete route in this app, set in commit `9d060ee`
    and swept by `tests/test_delete_methods.py`. A GET that ends a session is
    triggered by a link prefetcher, a crawler or a mail scanner unfurling the
    URL — all of which would quietly log the user out mid-form.
    """
    if request.method == "POST":
        logout_user()
        return redirect(url_for("auth.login", msg="You have been signed out.",
                                type="success"))

    user = current_user()
    if user is None:
        # Reachable when the gate is not installed, and after a session expires
        # between the page loading and the form posting. These two views are the
        # only ones that read `current_user()` without a permission behind them,
        # so they are the only two that have to say so themselves.
        return redirect(url_for("auth.login"))
    body = f"""
    <div class="card" style="max-width:520px;margin:2rem auto;">
      <h2 style="margin-top:0;">Sign out</h2>
      <p>You are signed in as <b>{_esc(user.get('display_name'))}</b>
         ({_esc(user.get('username'))}).</p>
      <form method="post" style="display:flex;gap:.6rem;align-items:center;">
        <button class="btn" type="submit">Sign out</button>
        <a href="{url_for('dashboard.index')}">Stay signed in</a>
      </form>
    </div>"""
    return _shell("Sign out", body)


@auth_bp.route("/account", methods=["GET", "POST"])
def account():
    """Own details, and the only place a user changes their own password."""
    user = current_user()
    if user is None:
        return redirect(url_for("auth.login", next=url_for("auth.account")))
    msg = kind = ""

    action = (request.form.get("action") or "") if request.method == "POST" else ""
    if action in ("photo_upload", "photo_remove"):
        msg, kind = _apply_photo_action(user, action, user.get("id"))
    elif request.method == "POST":
        current = request.form.get("current_password") or ""
        new = request.form.get("new_password") or ""
        confirm = request.form.get("confirm_password") or ""
        if not check_password_hash(user.get("password_hash") or "", current):
            msg, kind = "Your current password is not correct.", "alert-error"
        elif len(new) < 8:
            msg, kind = "The new password must be at least 8 characters.", "alert-error"
        elif new != confirm:
            msg, kind = "The two new passwords do not match.", "alert-error"
        else:
            user["password_hash"] = generate_password_hash(new)
            # Every other device is signed out; this one is re-stamped and
            # carries on (8 Dec 2026, SESSION STAMP).
            bump_session_stamp(user)
            restamp_own_session(user)
            msg, kind = ("Your password has been changed. Any other device "
                         "signed in as you has been signed out.", "alert-success")

    perms = sorted(permissions_of(user))
    perm_rows = "".join(
        f'<span class="au-tag">{_esc(PERMISSIONS[p][0])}</span>' for p in perms)
    note = f'<div class="alert {kind}">{_esc(msg)}</div>' if msg else ""
    owner_tag = '<span class="au-tag owner">Owner</span>' if is_owner(user) else ""

    body = f"""
    {note}
    <div class="card" style="max-width:720px;">
      <h2 style="margin-top:0;">My account</h2>
      <p><b>{_esc(user.get('display_name'))}</b> &middot;
         {_esc(user.get('username'))} {owner_tag}</p>
      <p>Roles: {_esc(_role_names(user))}</p>
      {_photo_section(user, url_for("auth.account"), "Your photo")}
      <details style="margin:.75rem 0;">
        <summary>What I can do &mdash; {len(perms)} permissions</summary>
        <div style="margin-top:.6rem;">{perm_rows}</div>
      </details>
      <hr/>
      <h3>Change my password</h3>
      <p style="font-size:.85rem;color:#6b7280;">
        There is no e-mail password reset &mdash; it is out of scope by
        agreement. If you are locked out, an Owner sets a new password for you.
      </p>
      <form method="post" class="auth-form">
        <label class="fld" for="cur">Current password</label>
        <input id="cur" name="current_password" type="password"
               autocomplete="current-password" required/>
        <label class="fld" for="new">New password</label>
        <input id="new" name="new_password" type="password"
               autocomplete="new-password" required/>
        <label class="fld" for="cnf">Confirm new password</label>
        <input id="cnf" name="confirm_password" type="password"
               autocomplete="new-password" required/>
        <p style="margin-top:1.2rem;"><button class="btn" type="submit">Change password</button></p>
      </form>
    </div>"""
    return _shell("My account", body)


# =============================================================================
# PROFILE PHOTO — 26 September 2026
# =============================================================================
#
# Two doors and only two: a user's own photo on /account, and an Owner setting
# or clearing ANYONE's from /users/edit/<id>. A Director holds admin.users and
# can open /users/edit, but the photo form is neither drawn nor honoured for
# them. Both doors post back to the page they sit on with an `action` field, so
# no endpoint was added and the route registry and ACCESS_MATRIX are unchanged.
# The encoding rules live in photo.py.

# The file box, sized so that the Upload button sits BESIDE it (27 September
# 2026). Measured in Chrome before this existed: the input's box is 253 px wide
# while "Choose File / No file chosen" draws only 176 px of it, so the button
# began 85 px past anything visible and read as belonging to something else.
# The reserved 77 px is Chrome's room for a filename and cannot be removed, so
# the box is capped instead and given the same border, radius and padding the
# password fields on these two pages already have - the slack then reads as an
# empty field rather than as a gap, and a long filename clips inside it the way
# a long value clips inside a text input.
#
# `flex: 1 1 9rem` with `max-width: 13rem` is what makes it behave at BOTH
# widths, and the two halves do different jobs. The **cap** is what keeps the
# button beside it on a wide card: the box grows into the free space and then
# stops at 208 px, instead of running to the end of the row and taking the
# button with it. The **grow** is what keeps them on one row on a phone: the
# 144 px basis plus the .5rem gap plus the 93 px button is 245 px, inside the
# ~300 px of card a 390 px phone leaves, so the line is never broken and the
# box simply ends up 199 px instead of 208. A flex line wraps on the basis and
# only shrinks afterwards, so a box that started at 13rem would have wrapped
# there - measured, and the reason this is not `flex: 0 1 13rem`.
#
# 13 rem rather than 12: at 12 rem Chrome middle-ellipsised its own empty-state
# caption to "No fil...hosen", which looks like a bug in the page. The caption
# draws 176 px and the border and padding take 15, so 191 px is the floor and
# both 199 and 208 clear it.
FILE_INPUT_STYLE = ("flex:1 1 9rem;min-width:0;max-width:13rem;"
                    "border:1px solid var(--border);border-radius:6px;"
                    "padding:.42rem .5rem;background:#fff;")


def _apply_photo_action(target, action: str, by: str) -> tuple:
    """(message, alert class) after uploading or removing `target`'s photo."""
    if action == "photo_remove":
        if not photo.src_of(target):
            return "There is no photo to remove.", "alert-error"
        photo.clear_photo(target, by)
        return "The photo has been removed.", "alert-success"
    data_uri, error = photo.encode(request.files.get("photo"))
    if error:
        return error, "alert-error"
    photo.set_photo(target, data_uri, by)
    return "The photo has been updated.", "alert-success"


def _photo_section(target, action_url: str, heading: str) -> str:
    """The photo preview with upload and remove controls. Pre-escaped output."""
    src = photo.src_of(target)
    name = (target.get("display_name") or target.get("username") or "").strip()
    initials = "".join(w[0] for w in name.split()[:2]).upper() or "?"
    if src:
        face = (f'<img src="{_esc(src)}" alt="" style="width:72px;height:72px;'
                f'border-radius:50%;object-fit:cover;flex-shrink:0;"/>')
        remove = f"""
        <form method="post" action="{_esc(action_url)}" style="margin:0;">
          <input type="hidden" name="action" value="photo_remove"/>
          <button class="btn btn-ghost" type="submit">Remove photo</button>
        </form>"""
    else:
        face = (f'<span style="width:72px;height:72px;border-radius:50%;'
                f'background:var(--navy-lt);color:var(--navy);display:inline-flex;'
                f'align-items:center;justify-content:center;font-weight:700;'
                f'font-size:1.4rem;flex-shrink:0;">{_esc(initials)}</span>')
        remove = ""
    return f"""
      <div class="photo-box" style="display:flex;gap:1rem;align-items:center;
           flex-wrap:wrap;margin:.9rem 0;">
        {face}
        <div style="flex:1;min-width:220px;">
          <div style="font-weight:600;margin-bottom:.35rem;">{_esc(heading)}</div>
          <form method="post" action="{_esc(action_url)}" enctype="multipart/form-data"
                style="display:flex;gap:.5rem;flex-wrap:wrap;align-items:center;margin:0 0 .4rem;">
            <input type="hidden" name="action" value="photo_upload"/>
            <input type="file" name="photo" accept="image/jpeg,image/png,image/webp" required
                   style="{FILE_INPUT_STYLE}"/>
            <button class="btn" type="submit" style="flex:0 0 auto;">Upload</button>
          </form>
          {remove}
          <div style="font-size:.78rem;color:#6b7280;margin-top:.3rem;">
            {_esc(photo.ALLOWED_LABEL)}, up to {photo.MAX_BYTES // 1048576} MB.
            It is cropped to a square and location data is removed.
          </div>
        </div>
      </div>"""


# =============================================================================
# ROUTES — first-run setup
# =============================================================================

@auth_bp.route("/setup", methods=["GET", "POST"])
def setup():
    """
    The first Owner, created in a browser.

    Public **only while `users` is empty**. The moment one exists this redirects,
    so the window closes by itself rather than depending on somebody remembering
    to close it. `tools/seed_users.py` is the same job non-interactively.
    """
    if users():
        return redirect(url_for("auth.login"))

    ensure_builtin_roles()
    error = ""

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        display = (request.form.get("display_name") or "").strip()
        pw = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""
        if not username:
            error = "A username is required."
        elif len(pw) < 8:
            error = "The password must be at least 8 characters."
        elif pw != confirm:
            error = "The two passwords do not match."
        else:
            user = create_user(username, display, pw,
                               ["role-owner", "role-director"], created_by="setup")
            login_user(user)
            return redirect(url_for("dashboard.index"))

    err_html = f'<div class="auth-err">{_esc(error)}</div>' if error else ""
    body = f"""
    {err_html}
    <div class="auth-note">
      No users exist yet. This creates the first <b>Owner</b> &mdash; the account
      that defines what every other role means. This page stops working as soon
      as it succeeds.
    </div>
    <form method="post">
      <label for="username">Username</label>
      <input id="username" name="username" type="text" autofocus required
             autocomplete="username"/>
      <label for="display_name">Full name</label>
      <input id="display_name" name="display_name" type="text"/>
      <label for="password">Password</label>
      <input id="password" name="password" type="password" required
             autocomplete="new-password"/>
      <label for="confirm_password">Confirm password</label>
      <input id="confirm_password" name="confirm_password" type="password" required
             autocomplete="new-password"/>
      <button class="auth-btn" type="submit">Create the Owner account</button>
    </form>"""
    return _standalone("First-run setup", body)


# =============================================================================
# GUARDS — B3's two lockout invariants
# =============================================================================

def _may_grant(actor, role_ids) -> str:
    """
    "" when `actor` may assign exactly this set of roles, else the refusal.

    B3: *only an Owner can create an Owner.* Without this an Admin could pick
    the Owner role off the same checkbox list that assigns Sales Manager, and
    the tier split would be decoration — the Admin who "cannot alter role
    definitions" would simply grant themselves the role that can.

    ⚠ **The rule is wider than the Owner role, and used to be written narrower
    than it.** Until 27 August 2026 this checked one permission — `admin.roles`
    — so it happened to be correct only because the Director role is the one
    the client has, and `admin.roles` is the only permission a Director lacks.
    The moment an Owner uses B2 as intended and bundles a *limited* admin role
    — `admin.users` plus a handful of operational permissions, which is the
    whole point of roles being data — that holder could hand somebody else the
    HR role and confer `charge.delete`, a permission they do not hold and
    cannot exercise. **Nobody confers what they do not hold**, so the test is
    now the whole permission set of each role against the actor's own union.
    """
    if is_owner(actor):
        return ""
    held = permissions_of(actor)
    for rid in role_ids or []:
        role = roles().get(rid)
        if not role:
            continue
        carried = set(role.get("permissions") or []) & set(PERMISSIONS)
        if OWNER_PERM in carried:
            return (f"Only an Owner can grant the {role['name']!r} role, because "
                    f"it carries the right to change what every other role means.")
        missing = sorted(carried - held)
        if missing:
            return (f"You cannot grant the {role['name']!r} role: it carries "
                    f"{_perm_phrase(missing)}, which you do not hold yourself. A "
                    f"permission you do not have cannot be given to somebody else.")
    return ""


def _perm_phrase(perm_ids) -> str:
    """Up to three permission labels in words, then a count. Display only."""
    shown = [PERMISSIONS[p][0] for p in perm_ids[:3] if p in PERMISSIONS]
    tail = f" and {len(perm_ids) - 3} more" if len(perm_ids) > 3 else ""
    return ", ".join(shown) + tail


def _may_administer(actor, target) -> str:
    """
    "" when `actor` may change this account, else the refusal.

    The mirror of `_may_grant()`, and the half that was missing.

    `_may_grant()` guards the **roles** field on `/users/create` and
    `/users/edit`. Nothing guarded the **password** field beside it, and
    `/users/edit` sets a password for any account it can load — so a Director,
    who holds `admin.users` and may not create an Owner, could instead set the
    existing Owner's password and sign in as them. That reaches the same place
    by a shorter route: it needs no role change at all, and the account it
    lands in is the one B3 calls undeletable. Measured on 27 August 2026 — the
    forged sign-in reached `/roles` with a 200.

    So the rule is symmetric. Conferring a permission you do not hold is
    refused; **taking over an account that holds one is the same act** and is
    refused too. An Owner short-circuits, exactly as in `_may_grant()`: the
    Owner tier can already grant itself anything by editing a role, so testing
    them against a subset would only produce a puzzling refusal if somebody
    ever unticks a permission on the Owner role.

    Acting on your own account is always allowed — you gain nothing you did not
    already have, and `/account` is the ordinary way to change your own
    password anyway. `_would_strand_install()` still guards the one thing you
    can do to yourself that matters.
    """
    if is_owner(actor):
        return ""
    if not target or (actor or {}).get("id") == target.get("id"):
        return ""

    extra = sorted(permissions_of(target) - permissions_of(actor))
    if not extra:
        return ""
    if OWNER_PERM in extra:
        return ("This is an Owner account, and you are not an Owner. Setting its "
                "password would let you sign in as it, and taking its roles away "
                "would decide who administers this install — both are the Owner "
                "tier, which none of your roles carries.")
    return (f"This account holds {_perm_phrase(extra)}, which you do not hold "
            f"yourself. Setting its password would let you sign in as it, so only "
            f"somebody who already holds everything it does may change it.")


def _administer_refusal(target):
    """
    The 403 for `_may_administer()`, or None when the change is allowed.

    Returned as a refusal page rather than a form error because that is what it
    is: the same shape `_gate()` returns, logged to the same place, so it shows
    up on `/access-log` beside every other refusal instead of being invisible
    outside the browser it happened in.
    """
    actor = current_user()
    detail = _may_administer(actor, target)
    if not detail:
        return None
    _log_refusal(actor, request.endpoint, None,
                 "the target account holds permissions the actor does not")
    return _refusal_page("You cannot administer this account", _esc(detail)), 403


def _would_strand_install(user_id: str, new_role_ids=None, deactivating=False) -> str:
    """
    "" when the change is safe, else the refusal.

    B3: *the last remaining Owner cannot be deleted or deactivated.* Extended
    here to cover the equivalent through the side door — an Owner editing their
    own roles down to something that no longer carries `admin.roles`. Both end
    with an install nobody can administer, and the second is the easier one to
    do by accident.
    """
    owners = active_owners()
    if len(owners) > 1 or not any(o["id"] == user_id for o in owners):
        return ""

    if deactivating:
        return ("This is the only active Owner. Deactivating it would leave nobody "
                "able to define roles. Give another user an Owner role first.")

    if new_role_ids is not None:
        keeps_owner = any(OWNER_PERM in (roles().get(r, {}).get("permissions") or [])
                          for r in new_role_ids)
        if not keeps_owner:
            return ("This is the only active Owner. Removing that role would leave "
                    "nobody able to define roles. Give another user an Owner role "
                    "first.")
    return ""


def _role_edit_refusal(role: dict, perms: list) -> str:
    """
    "" when a role may be saved with `perms`, else the refusal.

    Two floors, both about not bricking the install with one checkbox:

    * the **Owner** role keeps `admin.roles` — it is the only role that can put
      the permission back once it is gone;
    * the **Director** role keeps `admin.users`, because B3 gives the client's
      own Directors the user administration, and a Director who cannot add a
      user has to phone us to hire somebody.
    """
    if role.get("id") == "role-owner" and OWNER_PERM not in perms:
        return ("The Owner role must keep 'Define what a role means'. It is the "
                "only role that can grant that permission back, so removing it "
                "would leave no way to edit any role again.")
    if role.get("id") == "role-director" and ADMIN_PERM not in perms:
        return ("The Director role must keep 'Create, edit and deactivate users'. "
                "Directors administer users in this install by agreement, and a "
                "Director who cannot add one has no way to restore access.")
    return ""


# =============================================================================
# ROUTES — users
# =============================================================================

@auth_bp.route("/users")
def list_users():
    # Every one of the three links below is refused by `_may_administer()` on
    # an account holding more than the person reading this page — a Director
    # looking at an Owner. Offering the link and then serving the 403 taught
    # nobody anything, so the cell is drawn empty instead; §2g's rule, applied
    # to a row rather than to a nav entry. The guard on the routes is what
    # enforces it, and `tests/test_privilege_escalation.py` still posts to all
    # three by URL.
    actor = current_user()
    rows = []
    for u in sorted(users().values(), key=lambda r: (not r.get("active"),
                                                     (r.get("username") or "").lower())):
        state = ('<span class="au-tag on">active</span>' if u.get("active")
                 else '<span class="au-tag off">deactivated</span>')
        owner = '<span class="au-tag owner">Owner</span>' if is_owner(u) else ""
        if _may_administer(actor, u):
            act = '<span class="au-noact">&mdash;</span>'
        elif u.get("active"):
            act = (f'<a href="{url_for("auth.edit_user", id=u["id"])}">Edit</a> &middot; '
                   f'<a href="{url_for("auth.deactivate_user", id=u["id"])}">Deactivate</a>')
        else:
            act = (f'<a href="{url_for("auth.edit_user", id=u["id"])}">Edit</a> &middot; '
                   f'<a href="{url_for("auth.activate_user", id=u["id"])}">Reactivate</a>')
        rows.append(f"""
        <tr class="{'' if u.get('active') else 'au-off'}">
          <td><b>{_esc(u.get('display_name'))}</b><br/>
              <span style="font-size:.8rem;color:#6b7280;">{_esc(u.get('username'))}</span></td>
          <td>{_esc(_role_names(u))} {owner}</td>
          <td>{state}</td>
          <td style="font-size:.8rem;color:#6b7280;">{_esc(u.get('created_at'))}</td>
          <td>{act}</td>
        </tr>""")

    empty = ('<tr><td colspan="5" style="padding:1.5rem;text-align:center;color:#6b7280;">'
             'No users yet.</td></tr>')
    body = f"""
    {_alert()}
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;
                  flex-wrap:wrap;gap:.75rem;">
        <h2 style="margin:0;">Users</h2>
        <div style="display:flex;gap:.5rem;">
          <a class="btn" href="{url_for('auth.create_user')}">+ New user</a>
          {_roles_link()}
          <a class="btn" href="{url_for('auth.staff_access')}">Staff access</a>
          {_access_log_link()}
        </div>
      </div>
      <p style="font-size:.85rem;color:#6b7280;margin:.6rem 0 0;">
        Users are never deleted, only deactivated &mdash; every record they
        created still names them.
      </p>
      <div class="tbl-fit">
      <table class="auth-table">
        <thead><tr><th>User</th><th>Roles</th><th class="shrink">State</th><th class="nowrap">Created</th><th class="acts"></th></tr></thead>
        <tbody>{''.join(rows) or empty}</tbody>
      </table>
      </div>
    </div>"""
    return _shell("Users", body)


def _role_checkboxes(selected, actor, held=()) -> str:
    """
    The roles `actor` may actually confer — and nothing else.

    ⚠ **Presentation, not the guard.** `_may_grant()` is still what decides on
    POST, and `tests/test_privilege_escalation.py` posts role ids this function
    never drew. Drawing and deciding are the same predicate here — this asks
    `_may_grant()` one role at a time rather than restating the rule — so the
    box that disappears and the POST that is refused can never disagree.

    Until 22 September 2026 every role was drawn to everybody, so a Director
    was **offered** the Owner box on `/users/create` and refused for ticking
    it. An option nobody can take is worse than no option: it reads as a fault
    in the software rather than as the boundary B3 draws, and it invites the
    click that produces the refusal. Same rule as the nav — `can_reach()`
    draws no link the gate would refuse (§2g).

    `held` is the roles the account being edited already carries. One the
    actor cannot grant is drawn **disabled, with a hidden input carrying it
    through the save**: the shape `/roles` uses for a frozen permission, and
    the reason is the same — omitting it would make the next save silently
    strip a role rather than keep it. `_may_administer()` already refuses
    `/users/edit` on an account holding anything its editor does not, so this
    is a floor under that guard and not a path anybody walks today. On
    `/users/create` there is no such account and `held` is empty.
    """
    picked = set(selected or [])
    kept = set(held or [])
    out = []
    for r in sorted(roles().values(), key=lambda x: x["name"]):
        refusal = _may_grant(actor, [r["id"]])
        if refusal and r["id"] not in kept:
            continue
        owner = " (Owner)" if OWNER_PERM in (r.get("permissions") or []) else ""
        if refusal:
            out.append(f'<input type="hidden" name="role_ids" '
                       f'value="{_esc(r["id"])}"/>'
                       f'<label class="role-held" title="{_esc(refusal)}">'
                       f'<input type="checkbox" checked disabled/>'
                       f'{_esc(r["name"] + owner)} <em>&mdash; held, and not '
                       f'yours to change</em></label>')
            continue
        mark = " checked" if r["id"] in picked else ""
        out.append(f'<label><input type="checkbox" name="role_ids" '
                   f'value="{_esc(r["id"])}"{mark}/>{_esc(r["name"] + owner)}</label>')
    if not out:
        return ('<p class="role-none">There is no role you can assign. A role can '
                'only be handed on by somebody who already holds everything it '
                'carries &mdash; ask an Owner.</p>')
    return f'<div class="role-pick">{"".join(out)}</div>'


# The endpoint is pinned to `auth.create_user` rather than being derived from
# the function name: `create_user` is already the record helper above, so the
# view is `create_user_route` while `ROUTE_PERMISSIONS`, the tests and every
# `url_for` here go on saying `auth.create_user`.
@auth_bp.route("/users/create", methods=["GET", "POST"], endpoint="create_user")
def create_user_route():
    error = ""
    form = {"username": "", "display_name": "", "role_ids": []}

    if request.method == "POST":
        form["username"] = (request.form.get("username") or "").strip()
        form["display_name"] = (request.form.get("display_name") or "").strip()
        form["role_ids"] = request.form.getlist("role_ids")
        pw = request.form.get("password") or ""

        error = _may_grant(current_user(), form["role_ids"])
        if not error and len(pw) < 8:
            error = "The password must be at least 8 characters."
        if not error:
            try:
                create_user(form["username"], form["display_name"], pw,
                            form["role_ids"],
                            created_by=(current_user() or {}).get("id", ""))
                return redirect(url_for("auth.list_users",
                                        msg=f"User {form['username']} created.",
                                        type="success"))
            except ValueError as exc:
                error = str(exc)

    err = f'<div class="alert alert-error">{_esc(error)}</div>' if error else ""
    body = f"""
    {err}
    <div class="card" style="max-width:720px;">
      <h2 style="margin-top:0;">New user</h2>
      <form method="post" class="auth-form">
        <label class="fld" for="u">Username</label>
        <input id="u" name="username" type="text" required
               value="{_esc(form['username'])}"/>
        <label class="fld" for="d">Full name</label>
        <input id="d" name="display_name" type="text"
               value="{_esc(form['display_name'])}"/>
        <label class="fld" for="p">Password</label>
        <input id="p" name="password" type="password" required
               autocomplete="new-password"/>
        <label class="fld">Roles &mdash; permissions are the union of all of them</label>
        {_role_checkboxes(form['role_ids'], current_user())}
        <p style="margin-top:1.2rem;">
          <button class="btn" type="submit">Create user</button>
          <a href="{url_for('auth.list_users')}" style="margin-left:.6rem;">Cancel</a>
        </p>
      </form>
    </div>"""
    return _shell("New user", body)


@auth_bp.route("/users/edit/<id>", methods=["GET", "POST"])
def edit_user(id):
    user = users().get(id)
    if not user:
        return redirect(url_for("auth.list_users", msg="No such user.", type="error"))

    # Before the form is read, and before it is even drawn: this page sets a
    # password, and a password on a more-privileged account is that account.
    refused = _administer_refusal(user)
    if refused:
        return refused

    error = ""
    note = ""
    actor = current_user()
    action = (request.form.get("action") or "") if request.method == "POST" else ""
    if action in ("photo_upload", "photo_remove"):
        # Owner only, checked here and not merely by hiding the form: a
        # Director reaches this route through admin.users and could post it.
        if not is_owner(actor):
            error = "Only an Owner can change another person's photo."
        else:
            msg, kind = _apply_photo_action(user, action, actor.get("id"))
            if kind == "alert-error":
                error = msg
            else:
                note = f'<div class="alert alert-success">{_esc(msg)}</div>'
    elif action == "signout_all":
        # 8 Dec 2026 (SESSION STAMP). Reachable by whoever may set this
        # person's password - `_administer_refusal()` above already ran -
        # because a reset does the same thing and more.
        bump_session_stamp(user)
        restamp_own_session(user)
        return redirect(url_for(
            "auth.list_users", type="success",
            msg=f"{user['username']} has been signed out on every device."))
    elif request.method == "POST":
        display = (request.form.get("display_name") or "").strip()
        role_ids = [r for r in request.form.getlist("role_ids") if r in roles()]
        pw = request.form.get("password") or ""
        # `None` when the field was not on the form at all, which is what a
        # non-Owner is served. A Director's ordinary save carries no `username`
        # key and must go through untouched; a Director's save that CARRIES one
        # is a forged post and is refused, the same way the photo action above
        # is refused rather than merely not drawn.
        posted_username = request.form.get("username")

        if posted_username is not None and not is_owner(actor):
            error = "Only an Owner can change a username."
        if not error:
            error = _may_grant(current_user(), set(role_ids) - set(user.get("role_ids") or []))
        if not error:
            error = _would_strand_install(id, new_role_ids=role_ids)
        if not error and pw and len(pw) < 8:
            error = "The password must be at least 8 characters."
        # Validated WITH the other guards and applied WITH the other writes. A
        # rename that landed while the role save was refused would be half a
        # save, and the half that changed what somebody signs in with.
        if not error and posted_username is not None:
            error = rename_refusal(user, posted_username)
        if not error:
            if posted_username is not None:
                rename_user(user, posted_username, actor)
            user["display_name"] = display or user["username"]
            user["role_ids"] = role_ids
            done = f"User {user['username']} updated."
            if pw:
                user["password_hash"] = generate_password_hash(pw)
                # 8 Dec 2026: a reset password signs out every device that
                # signed in with the old one (SESSION STAMP). Resetting your
                # OWN here keeps this session, as /account does.
                bump_session_stamp(user)
                restamp_own_session(user)
                done += " Every device signed in with the old password has been signed out."
            return redirect(url_for("auth.list_users", msg=done, type="success"))

    err = f'<div class="alert alert-error">{_esc(error)}</div>' if error else ""
    # Both of these are Owner-only and both are drawn from the SAME predicate
    # the POST branch enforces. A control that can only produce a refusal is
    # not drawn (section 2g), and the guard never moves into the markup.
    photo_block = (_photo_section(user, url_for("auth.edit_user", id=id), "Photo")
                   if is_owner(actor) else "")
    username_field = _username_field(user) if is_owner(actor) else ""
    history_block = _username_history(user) if is_owner(actor) else ""
    body = f"""
    {err}{note}
    <div class="card" style="max-width:720px;">
      <h2 style="margin-top:0;">Edit {_esc(user.get('username'))}</h2>
      {photo_block}
      <form method="post" class="auth-form">
        {username_field}
        <label class="fld" for="d">Full name</label>
        <input id="d" name="display_name" type="text"
               value="{_esc(user.get('display_name'))}"/>
        <label class="fld" for="p">Set a new password &mdash; leave blank to keep the current one</label>
        <input id="p" name="password" type="password" autocomplete="new-password"/>
        <label class="fld">Roles</label>
        {_role_checkboxes(user.get('role_ids'), current_user(),
                          held=user.get('role_ids'))}
        <p style="margin-top:1.2rem;">
          <button class="btn" type="submit">Save</button>
          <a href="{url_for('auth.list_users')}" style="margin-left:.6rem;">Cancel</a>
        </p>
      </form>
      <form method="post" style="margin:1.2rem 0 0;padding-top:1rem;border-top:1px solid var(--border);">
        <input type="hidden" name="action" value="signout_all"/>
        <p style="font-size:.85rem;margin:0 0 .5rem;">Signed in somewhere you
          did not expect &mdash; an old phone, a colleague who has left? This
          ends every session this login holds, on every device. The password
          is not changed.</p>
        <button class="btn btn-ghost" type="submit">Sign out everywhere</button>
      </form>
      {history_block}
    </div>"""
    return _shell("Edit user", body)


def _username_field(user) -> str:
    """The login box, Owner-only. Pre-escaped output."""
    return f"""
        <label class="fld" for="un">Username &mdash; what this person signs in with</label>
        <input id="un" name="username" type="text" required
               value="{_esc(user.get('username'))}"
               autocapitalize="off" autocorrect="off" spellcheck="false"
               autocomplete="off"/>
        <p style="font-size:.78rem;color:#6b7280;margin:.3rem 0 0;">
          A company address ending in {_esc(" or ".join(COMPANY_DOMAINS))}, stored in lower
          case. It takes effect immediately and changes nothing else &mdash;
          the password, the roles and every record naming this person are
          untouched. A login somebody else has used before cannot be taken.
        </p>"""


def _username_history(user) -> str:
    """
    The rename trail, read-only and newest first. Pre-escaped output.

    ⚠ **Who did it is resolved from the stored id at RENDER time**, which is
      the rule `address.editor_label()` states one module over: a name resolved
      at write time restates itself the next time *that* person is renamed. The
      username frozen into the entry is the floor under it, for an actor whose
      account no longer resolves at all.
    """
    entries = user.get(USERNAME_HISTORY) or []
    if not entries:
        return ""
    rows = []
    for e in reversed(entries):
        by = users().get(str(e.get("by") or "")) or {}
        who = (by.get("display_name") or by.get("username")
               or e.get("by_username") or "somebody no longer on file")
        rows.append(f"""
          <tr><td>{_esc(e.get('from'))}</td><td>{_esc(e.get('to'))}</td>
              <td>{_esc(e.get('at'))}</td><td>{_esc(who)}</td></tr>""")
    return f"""
      <details style="margin:1.2rem 0 0;">
        <summary style="cursor:pointer;font-size:.85rem;">Previous logins
          &mdash; {len(entries)}</summary>
        <div class="tbl-fit">
        <table class="auth-table">
          <thead><tr><th>Was</th><th>Became</th><th class="nowrap">When</th><th>Changed by</th></tr></thead>
          <tbody>{''.join(rows)}</tbody>
        </table>
        </div>
      </details>"""


def _state_change_page(user, verb: str, detail: str, action_url: str) -> str:
    body = f"""
    <div class="card" style="max-width:560px;margin:1.5rem auto;">
      <h2 style="margin-top:0;">{_esc(verb)} {_esc(user.get('username'))}?</h2>
      <p>{detail}</p>
      <form method="post" style="display:flex;gap:.6rem;align-items:center;">
        <button class="btn" type="submit">{_esc(verb)}</button>
        <a href="{url_for('auth.list_users')}">Cancel</a>
      </form>
    </div>"""
    return _shell(verb, body)


@auth_bp.route("/users/deactivate/<id>", methods=["GET", "POST"])
def deactivate_user(id):
    """
    GET confirms, POST deactivates. **There is no delete route, deliberately.**

    `db.py` has no foreign keys, and `created_by` on a user record — and on
    every record the approvals work (B6) will stamp — would dangle the moment a
    row disappeared. A deactivated user cannot log in, which is the whole of
    what removing access means; the name on last year's bill stays readable.
    """
    user = users().get(id)
    if not user:
        return redirect(url_for("auth.list_users", msg="No such user.", type="error"))

    # An Admin who could switch Owners off one at a time would end at an
    # install with exactly one Owner left — and `/users/edit` would then hand
    # them its password. Same guard, same reason.
    refused = _administer_refusal(user)
    if refused:
        return refused

    refusal = _would_strand_install(id, deactivating=True)
    if request.method == "POST":
        if refusal:
            return redirect(url_for("auth.list_users", msg=refusal, type="error"))
        user["active"] = False
        return redirect(url_for("auth.list_users",
                                msg=f"{user['username']} can no longer sign in.",
                                type="success"))

    if refusal:
        return _shell("Cannot deactivate", f"""
        <div class="card" style="max-width:560px;margin:1.5rem auto;">
          <h2 style="margin-top:0;">Cannot deactivate {_esc(user.get('username'))}</h2>
          <p>{_esc(refusal)}</p>
          <p style="margin-bottom:0;">
            <a class="btn" href="{url_for('auth.list_users')}">Back to users</a></p>
        </div>""")

    return _state_change_page(
        user, "Deactivate",
        "They will not be able to sign in. Nothing they created is removed, and "
        "every record still shows their name. This can be undone.",
        url_for("auth.deactivate_user", id=id))


@auth_bp.route("/users/activate/<id>", methods=["GET", "POST"])
def activate_user(id):
    user = users().get(id)
    if not user:
        return redirect(url_for("auth.list_users", msg="No such user.", type="error"))

    # Reactivation is the other half of deactivation and needs the same guard:
    # a dormant Owner account is a live Owner account with one POST, and
    # whoever it belonged to may still know its password.
    refused = _administer_refusal(user)
    if refused:
        return refused

    if request.method == "POST":
        user["active"] = True
        return redirect(url_for("auth.list_users",
                                msg=f"{user['username']} can sign in again.",
                                type="success"))
    return _state_change_page(
        user, "Reactivate", "They will be able to sign in again with their "
        "existing password and roles.", url_for("auth.activate_user", id=id))


# =============================================================================
# ROUTES — roles  (Owner only: these are what a role MEANS)
# =============================================================================

# =============================================================================
# STAFF ACCESS — a login's own ALLOW and BLOCK lists (29 October 2026)
# =============================================================================
# CLIENT_CHANGES.md §0 fifty-sixth block, Manas's choice B. The client asked
# for "a separate permissions page for the Director where the Owners are not
# listed, so the Director handles permissions for his own employees". B3
# stands: no ROLE changes here — the lists sit on the user.

def _staff(actor) -> list:
    """Every login `/access/` may show: not an Owner, not a Director, not you."""
    me = (actor or {}).get("id")
    return sorted((u for u in users().values()
                   if u.get("id") != me
                   and not set(u.get("role_ids") or []) & set(ACCESS_EXCLUDED_ROLES)
                   and OWNER_PERM not in role_permissions_of(u)),
                  key=lambda u: (not u.get("active"),
                                 (u.get("username") or "").lower()))


def _staff_refusal(actor, target) -> str:
    if not target:
        return "That login does not exist."
    if target not in _staff(actor):
        return ("That login is not on the staff access page — an Owner, a "
                "Director, or yourself.")
    return _may_administer(actor, target)


@auth_bp.route("/access/")
def staff_access():
    actor = current_user()
    names = {rid: r.get("name") for rid, r in roles().items()}
    rows = []
    for u in _staff(actor):
        allow = len(u.get(PERM_ALLOW_FIELD) or [])
        deny = len(u.get(PERM_DENY_FIELD) or [])
        state = ('<span class="au-tag on">active</span>' if u.get("active")
                 else '<span class="au-tag off">deactivated</span>')
        rows.append(
            f'<tr><td><b>{_esc(u.get("display_name") or u.get("username"))}</b>'
            f'<br/><code>{_esc(u.get("username"))}</code></td>'
            f'<td>{_esc(", ".join(names.get(r, r) for r in u.get("role_ids") or []))}</td>'
            f'<td>{allow} allowed &middot; {deny} blocked</td><td>{state}</td>'
            f'<td><a href="{url_for("auth.edit_staff_access", id=u["id"])}">'
            f'Edit access</a></td></tr>')
    body = f"""
    {_alert()}
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <h2 style="margin:0;">Staff access</h2>
        <a class="btn" href="{url_for('auth.list_users')}">&#8592; Users</a>
      </div>
      <p style="font-size:.85rem;color:#6b7280;margin:.6rem 0 0;">
        Each login has its roles, and on top of them its own list: permissions
        <b>allowed</b> to this person only, and permissions <b>blocked</b> for
        this person only. Owners and Directors are not listed. Blocking a login
        altogether is <b>Deactivate</b> on the Users page.
      </p>
      <div class="tbl-fit">
      <table class="auth-table">
        <thead><tr><th>Login</th><th>Roles</th><th>Own list</th><th class="shrink">State</th><th class="acts"></th></tr></thead>
        <tbody>{''.join(rows) or '<tr><td colspan="5">No staff logins.</td></tr>'}</tbody>
      </table>
      </div>
    </div>"""
    return _shell("Staff access", body)


@auth_bp.route("/access/<id>", methods=["GET", "POST"])
def edit_staff_access(id):
    actor = current_user()
    target = users().get(id)
    why = _staff_refusal(actor, target)
    if why:
        return redirect(url_for("auth.staff_access", msg=why, type="error"))
    held = permissions_of(actor)
    frozen = frozen_permissions()
    from_roles = role_permissions_of(target)
    allow = set(target.get(PERM_ALLOW_FIELD) or [])
    deny = set(target.get(PERM_DENY_FIELD) or [])
    error = ""

    if request.method == "POST":
        new_allow, new_deny = set(), set()
        for pid in PERMISSIONS:
            if not _overridable(pid):
                continue
            if pid in frozen:
                # Drawn disabled; the stored choice is carried through, as a
                # role's hidden-module grant is by `_merge_hidden_grants()`.
                if pid in allow:
                    new_allow.add(pid)
                if pid in deny:
                    new_deny.add(pid)
                continue
            choice = request.form.get(f"p:{pid}", "role")
            if choice == "allow":
                if pid not in held:
                    error = (f"You cannot allow {PERMISSIONS[pid][0]!r}: you do "
                             f"not hold it yourself.")
                    break
                new_allow.add(pid)
            elif choice == "block":
                new_deny.add(pid)
        if not error:
            target[PERM_ALLOW_FIELD] = sorted(new_allow)
            target[PERM_DENY_FIELD] = sorted(new_deny)
            target.setdefault(ACCESS_HISTORY_FIELD, []).append({
                "at": _now(), "by": (actor or {}).get("username", ""),
                "allow": sorted(new_allow), "block": sorted(new_deny)})
            return redirect(url_for("auth.edit_staff_access", id=id,
                                    msg="Access saved.", type="success"))

    blocks = []
    for group, perms in _permission_groups():
        rows = []
        for pid, label in perms:
            if not _overridable(pid):
                continue
            current = "allow" if pid in allow else "block" if pid in deny else "role"
            off = pid in frozen
            dis = " disabled" if off else ""
            role_mark = "&#10003; by role" if pid in from_roles else "&mdash; not by role"
            allow_dis = " disabled" if off or pid not in held else ""

            def radio(value, text, extra=""):
                chk = " checked" if current == value else ""
                return (f'<label style="margin-right:.8rem;"><input type="radio" '
                        f'name="p:{_esc(pid)}" value="{value}"{chk}{extra}/> '
                        f'{text}</label>')
            rows.append(
                f'<tr><td>{_esc(label)}<br/><code>{_esc(pid)}</code>'
                f'{" <em>&mdash; switched off</em>" if off else ""}</td>'
                f'<td style="white-space:nowrap;">{role_mark}</td>'
                f'<td>{radio("role", "Role decides", dis)}'
                f'{radio("allow", "Allow", allow_dis)}'
                f'{radio("block", "Block", dis)}</td></tr>')
        if rows:
            blocks.append(f'<div class="perm-group"><h4>{_esc(group)}</h4>'
                          f'<table class="auth-table" style="table-layout:fixed;width:100%;">'
                          f'<colgroup><col style="width:44%"/><col style="width:16%"/>'
                          f'<col style="width:40%"/></colgroup>{"".join(rows)}</table></div>')

    effective = sorted(permissions_of(target))
    history = "".join(
        f'<li>{_esc(h.get("at"))} &middot; {_esc(h.get("by"))} &middot; '
        f'{len(h.get("allow") or [])} allowed, {len(h.get("block") or [])} blocked</li>'
        for h in list(reversed(target.get(ACCESS_HISTORY_FIELD) or []))[:10])
    err = f'<div class="alert alert-error">{_esc(error)}</div>' if error else ""
    body = f"""
    {err}{_alert()}
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <h2 style="margin:0;">Access &mdash; {_esc(target.get("display_name") or target.get("username"))}</h2>
        <a class="btn" href="{url_for('auth.staff_access')}">&#8592; Staff access</a>
      </div>
      <p style="font-size:.85rem;color:#6b7280;margin:.6rem 0 0;">
        <b>Role decides</b> leaves it to the login's roles. <b>Allow</b> gives
        this person a permission their roles do not; you can only allow what
        you hold yourself. <b>Block</b> takes one away from this person only.
        Allowing a delete does not get past the Owner-only rule on deletes.
      </p>
      <form method="post">
        {''.join(blocks)}
        <p style="margin-top:1rem;"><button class="btn" type="submit">Save</button></p>
      </form>
      <h3>What this login can do now</h3>
      <p style="font-size:.85rem;">{_esc(", ".join(PERMISSIONS[p][0] for p in effective)) or "Nothing."}</p>
      <h3>Changes</h3>
      <ul style="font-size:.85rem;">{history or "<li>None yet.</li>"}</ul>
    </div>"""
    return _shell("Staff access", body)


@auth_bp.route("/roles")
def list_roles():
    rows = []
    for r in sorted(roles().values(), key=lambda x: x["name"]):
        holders = sum(1 for u in users().values()
                      if r["id"] in (u.get("role_ids") or []) and u.get("active"))
        tag = '<span class="au-tag owner">Owner tier</span>' if OWNER_PERM in (
            r.get("permissions") or []) else ""
        builtin = '<span class="au-tag">builtin</span>' if r.get("builtin") else ""
        rows.append(f"""
        <tr>
          <td><b>{_esc(r['name'])}</b> {tag} {builtin}</td>
          <td>{len(r.get('permissions') or [])}</td>
          <td>{holders}</td>
          <td><a href="{url_for('auth.edit_role', id=r['id'])}">Edit permissions</a></td>
        </tr>""")

    body = f"""
    {_alert()}
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;
                  flex-wrap:wrap;gap:.75rem;">
        <h2 style="margin:0;">Roles</h2>
        <div style="display:flex;gap:.5rem;">
          <a class="btn" href="{url_for('auth.create_role')}">+ New role</a>
          <a class="btn" href="{url_for('auth.list_users')}">Users</a>
        </div>
      </div>
      <p style="font-size:.85rem;color:#6b7280;margin:.6rem 0 0;">
        A role is a bundle of permissions. A user may hold several; what they
        can do is the union. Editing a role takes effect on the next click, not
        the next sign-in.
      </p>
      <div class="tbl-fit">
      <table class="auth-table">
        <thead><tr><th>Role</th><th class="wrapcell">Permissions</th><th class="shrink">Active holders</th><th class="acts"></th></tr></thead>
        <tbody>{''.join(rows)}</tbody>
      </table>
      </div>
    </div>"""
    return _shell("Roles", body)


# What the roles editor says beside a frozen box, per reason.
_FROZEN_LABELS = {
    OFF_HIDDEN:    ("module hidden",
                    "This module is switched off; the grant is kept as it is"),
    OFF_APPROVALS: ("switched off",
                    "The approval ladder is switched off in code; the grant is "
                    "kept as it is and returns with the ladder"),
}


def _permission_checkboxes(selected) -> str:
    picked = set(selected or [])
    frozen = frozen_permissions()
    blocks = []
    for group, perms in _permission_groups():
        boxes = []
        for pid, label in perms:
            mark = " checked" if pid in picked else ""
            if pid in frozen:
                # The module is switched off (HIDDEN_BLUEPRINTS), or the
                # ladder is (approval.LADDER_ON). The box is drawn in its
                # stored state and DISABLED, so the page does not offer a
                # grant nobody can use. A disabled box posts nothing — which
                # is exactly why the stored value is carried through by
                # `_merge_hidden_grants()` on save rather than read off the
                # form; otherwise every save of a role would silently drop it.
                word, title = _FROZEN_LABELS[frozen_reason(pid)]
                boxes.append(f'<label class="perm-hidden" title="{_esc(title)}">'
                             f'<input type="checkbox" disabled{mark}/>'
                             f'<span>{_esc(label)} <em>&mdash; {_esc(word)}</em>'
                             f'<br/><code>{_esc(pid)}</code></span></label>')
                continue
            boxes.append(f'<label><input type="checkbox" name="permissions" '
                         f'value="{_esc(pid)}"{mark}/>'
                         f'<span>{_esc(label)}<br/><code>{_esc(pid)}</code></span></label>')
        blocks.append(f'<div class="perm-group"><h4>{_esc(group)}</h4>'
                      f'<div class="perm-grid">{"".join(boxes)}</div></div>')
    return "".join(blocks)


def _posted_permissions() -> list:
    """
    Only ids that are real permissions (B2).

    The client bundles permissions; the client does not mint them. Anything
    posted that is not a key of `PERMISSIONS` is dropped rather than stored —
    a stored typo grants nothing and is invisible on the page that stored it.

    ⚠ A permission of a HIDDEN module is dropped here too, whatever was posted,
    and so is an approval permission while the ladder is off: the editor draws
    them disabled, and a hand-made POST must not be able to confer a grant the
    page refuses to offer. `_merge_hidden_grants()` is the other half — the
    stored value survives the save untouched.
    """
    frozen = frozen_permissions()
    return sorted(p for p in request.form.getlist("permissions")
                  if p in PERMISSIONS and p not in frozen)


def _merge_hidden_grants(posted: list, stored) -> list:
    """
    The permissions a role should hold after a save: what was posted, plus
    whatever it ALREADY held for a hidden module.

    While a module is hidden its grants can be neither added nor removed
    through the editor — they are frozen exactly as they stood, so that
    un-hiding it (one line in HIDDEN_BLUEPRINTS) brings every role back
    precisely as it was. A new role starts with none, because it never held
    any. The `*.approve` grants are frozen the same way while the ladder is
    off (one line, `approval.LADDER_ON`), for the same reason.
    """
    frozen = frozen_permissions()
    kept = {p for p in (stored or []) if p in frozen}
    # `_posted_permissions()` already drops a frozen id; dropping it again
    # here keeps the rule whole in one function rather than split across two.
    return sorted((set(posted) - frozen) | kept)


@auth_bp.route("/roles/create", methods=["GET", "POST"])
def create_role():
    error = ""
    name = ""
    perms = []
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        perms = _posted_permissions()
        if not name:
            error = "A role name is required."
        elif any((r.get("name") or "").lower() == name.lower() for r in roles().values()):
            error = f"A role called {name!r} already exists."
        else:
            rid = uuid.uuid4().hex[:12]
            roles()[rid] = {"id": rid, "name": name,
                            "permissions": perms, "builtin": False}
            return redirect(url_for("auth.list_roles",
                                    msg=f"Role {name} created.", type="success"))

    err = f'<div class="alert alert-error">{_esc(error)}</div>' if error else ""
    body = f"""
    {err}
    <div class="card">
      <h2 style="margin-top:0;">New role</h2>
      <form method="post" class="auth-form">
        <label class="fld" for="n">Role name</label>
        <input id="n" name="name" type="text" required value="{_esc(name)}"/>
        <p style="margin:1.2rem 0 .6rem;font-weight:600;">Permissions</p>
        {_permission_checkboxes(perms)}
        <p style="margin-top:1.2rem;"><button class="btn" type="submit">Create role</button>
           <a href="{url_for('auth.list_roles')}" style="margin-left:.6rem;">Cancel</a></p>
      </form>
    </div>"""
    return _shell("New role", body)


@auth_bp.route("/roles/edit/<id>", methods=["GET", "POST"])
def edit_role(id):
    role = roles().get(id)
    if not role:
        return redirect(url_for("auth.list_roles", msg="No such role.", type="error"))

    error = ""
    perms = role.get("permissions") or []
    if request.method == "POST":
        # Hidden-module grants ride through from the stored record: the form
        # cannot post them (disabled boxes post nothing) and must not be able
        # to drop them.
        perms = _merge_hidden_grants(_posted_permissions(), role.get("permissions"))
        error = _role_edit_refusal(role, perms)
        if not error:
            role["permissions"] = perms
            if not role.get("builtin"):
                role["name"] = (request.form.get("name") or role["name"]).strip()
            return redirect(url_for("auth.list_roles",
                                    msg=f"{role['name']} updated.", type="success"))

    err = f'<div class="alert alert-error">{_esc(error)}</div>' if error else ""
    name_field = (f'<p><b>{_esc(role["name"])}</b> &mdash; a builtin role; its name is fixed.</p>'
                  if role.get("builtin") else
                  f'<label class="fld" for="n">Role name</label>'
                  f'<input id="n" name="name" type="text" value="{_esc(role["name"])}"/>')
    body = f"""
    {err}
    <div class="card">
      <h2 style="margin-top:0;">Edit {_esc(role['name'])}</h2>
      <form method="post" class="auth-form">
        {name_field}
        <p style="margin:1.2rem 0 .6rem;font-weight:600;">Permissions</p>
        {_permission_checkboxes(perms)}
        <p style="margin-top:1.2rem;"><button class="btn" type="submit">Save</button>
           <a href="{url_for('auth.list_roles')}" style="margin-left:.6rem;">Cancel</a></p>
      </form>
    </div>"""
    return _shell("Edit role", body)


def _roles_link() -> str:
    """
    `/roles` is Owner-only, and this button used to be drawn for everybody.

    A Director holds `admin.users` and reads this page every time they add
    somebody; `admin.roles` is the one permission they do not hold, so the
    button beside "+ New user" was a 403 with a label on it. Drawn through
    `can_reach()` for the reason `_access_log_link()` gives below — the
    permission is named once, in `ROUTE_PERMISSIONS`, and the button follows
    whatever an Owner does to the role definitions afterwards.
    """
    if not can_reach("auth.list_roles"):
        return ""
    return f'<a class="btn" href="{url_for("auth.list_roles")}">Roles</a>'


def _access_log_link() -> str:
    """
    The refusal log's only link in the whole application.

    ⚠ It had **none** until 29 August 2026: `/access-log` was classified,
    permissioned and rendered, and nothing anywhere pointed at it — reachable
    only by typing the URL. It is here rather than on the dashboard's module
    strip deliberately. That strip is a launcher for registers somebody works
    in; this is a **diagnostic**, not an audit trail (ABOUT.md §7 gap 23: an
    in-memory `deque(maxlen=500)` that dies with the process), and putting it
    on the landing page would advertise it as more than it is. `/users` is its
    parent — you come here when somebody says they were refused something.

    Drawn only for a holder of `admin.access_log`, through `can_reach()` rather
    than by naming the permission a second time. An Admin holding `admin.users`
    without it sees the two buttons beside it and not this one, and the route
    still refuses them by URL.
    """
    if not can_reach("auth.access_log"):
        return ""
    return (f'<a class="btn btn-ghost" href="{url_for("auth.access_log")}">'
            f'Refused access</a>')


# =============================================================================
# ROUTES — the refusal log
# =============================================================================

@auth_bp.route("/access-log")
def access_log():
    """
    What the gate refused, and why.

    This is the half of B5's audit mode that survives enforcement: the
    enumeration test proves no endpoint is *unclassified*, but only this shows a
    permission scoped too tight — a real user blocked doing their job. If
    somebody says "it says I cannot", this page names the permission to add.
    """
    rows = "".join(f"""
        <tr>
          <td>{_esc(e['at'])}</td>
          <td>{_esc(e['user'])}</td>
          <td>{_esc(e['method'])} {_esc(e['path'])}<br/>
              <span style="color:#8b93a1;">{_esc(e['endpoint'])}</span></td>
          <td>{_esc(e['permission'])}</td>
          <td>{_esc(e['reason'])}</td>
        </tr>""" for e in REFUSAL_LOG)
    empty = ('<tr><td colspan="5" style="padding:1.5rem;text-align:center;color:#6b7280;">'
             'Nothing has been refused since the last restart.</td></tr>')

    body = f"""
    <div class="card">
      <h2 style="margin-top:0;">Refused access</h2>
      <p style="font-size:.85rem;color:#6b7280;">
        The last {REFUSAL_LOG.maxlen} refusals, newest first. Held in memory and
        cleared by a restart &mdash; this is a diagnostic, not an audit trail.
        The same lines are written to the server log, which does survive.
      </p>
      <div class="tbl-fit">
      <table class="auth-table log-tbl">
        <thead><tr><th class="nowrap">When</th><th>User</th><th class="wrapcell">Request</th>
                   <th>Permission wanted</th><th>Why</th></tr></thead>
        <tbody>{rows or empty}</tbody>
      </table>
      </div>
    </div>"""
    return _shell("Refused access", body)
