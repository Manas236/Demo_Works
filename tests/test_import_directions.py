"""
The import graph, enforced.

ABOUT.md §2 documents which module may import which, and every one of those
arrows is load-bearing: reversing one is a circular import that fails at boot,
and the app's whole no-templates architecture depends on `dashboard.py` sitting
at the bottom of the graph where every other module can pull `BASE_STYLES` out
of it.

ABOUT.md claimed "there is a test guarding every one of those six import
directions". There was not — this file is that guard, written when the BOQ
chain was added and covering the original six as well as the new ones.

The check is on the module's own source, not on `sys.modules`: importing
`quotation` pulls `proforma` into the process by way of nothing at all, but a
transitive import through another module would still make a naive
`sys.modules` check pass. Reading the AST asks the only question that matters —
does THIS file contain an import of that module.
"""

import ast
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent


def imports_of(module: str, top_level_only: bool = False) -> set:
    """
    Every module name imported by `module`, from its source.

    `top_level_only` restricts the answer to imports that run at import time.
    That distinction is the whole point for `dashboard.py`: it may not import
    `product` or `address` at module level, because both import *it* — but
    `index()` pulls the seeders in **inside the function body**, which breaks
    the cycle and is deliberate (ABOUT.md §2). A check that could not tell the
    two apart would report the documented design as a violation.
    """
    tree = ast.parse((REPO / f"{module}.py").read_text(encoding="utf8"))
    nodes = tree.body if top_level_only else ast.walk(tree)
    found = set()
    for node in nodes:
        if isinstance(node, ast.Import):
            for a in node.names:
                found.add(a.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                found.add(node.module.split(".")[0])
    return found


# ── The directions ABOUT.md §2 already documented ───────────────────────────
# `scope` is "any" when the module may not import the other at all, and
# "module" when a deliberate in-function import is the documented escape hatch.
FORBIDDEN = [
    # (module, must-not-import, scope, why)
    ("pipeline",  "quotation", "any", "pipeline.py imports nothing from the app — it is the "
                                      "only place a helper can live without coupling the two pipelines"),
    ("dashboard", "quotation", "any", "dashboard.py is imported BY every module; importing one back is a cycle"),
    ("dashboard", "product",   "module", "index() imports the seeders inside the function body — "
                                         "at module level it would be a cycle"),
    ("dashboard", "address",   "module", "same reason"),
    ("quotation", "proforma",  "any", "the chain imports strictly downstream; quotation links out with url_for"),

    # ⚠ **`quotation` -> `purchase` is scope "module", not "any", from
    #   29 August 2026.** The deal panel calls `purchase.job_cost()` rather than
    #   re-deriving a second `committed` beside it, and it takes the import
    #   INSIDE `view_quotation()` — the documented escape hatch `_shell()` uses.
    #   At module level it is a cycle: `purchase.py` imports this module for the
    #   document formatters. The pair is listed here so the in-function import
    #   is a pinned decision rather than an omission from this table.
    ("quotation", "purchase",  "module", "purchase.py imports quotation.py for the document "
                                         "formatters, so a module-level import back is a "
                                         "cycle. view_quotation() imports it in the function "
                                         "body to call job_cost(), which is the one "
                                         "definition of `committed`"),
    ("proforma",  "invoice",   "any", "same rule, one link further down"),
    ("purchase",  "proforma",  "any", "the buy side must never touch a sell-side money document"),
    ("purchase",  "invoice",   "any", "a PO records input tax; an invoice records output tax"),
    ("proforma",  "purchase",  "any", "and the sell side must never reach across either"),
    ("invoice",   "purchase",  "any", "same"),

    # ── The buy side reaches UP the BOQ chain, and no further (Pass C) ──────
    #
    # `/purchase/from-boq/<id>` and `/purchase/from-draft/<id>` gave the real
    # purchase order an upstream, which is what finally puts procurement cost on
    # a project. What it must NOT give it is a dependency on any other document
    # module: `purchase.py` may read a schedule and render its picker, and that
    # is the whole of it.
    #
    # `po_draft` is the load-bearing one and it runs both ways. The conversion
    # route lives in `purchase.py` because it writes a `purchases` record;
    # `po_draft.py` links to it with `url_for` and reads `converted_po_ids` off
    # its own record. If either imported the other, two sibling document modules
    # would be coupled for the sake of one dict lookup — which is exactly what
    # the one-way trick between quotation/proforma, proforma/invoice,
    # quotation/purchase, boq/ra, ra/receipt and boq/challan exists to avoid.
    ("purchase", "po_draft", "any", "the conversion route lives in purchase.py because it "
                                    "writes a purchases record; po_draft.py links to it by "
                                    "URL and reads STORE['purchase_orders'] is read the "
                                    "other way — neither imports the other"),
    ("purchase", "ra",       "any", "an RA bill claims money IN against a schedule; a PO "
                                    "commits money OUT. They share a BOQ and nothing else"),
    ("purchase", "challan",  "any", "a goods-movement note is not a purchase order"),
    ("purchase", "receipt",  "any", "a receipt is money RECEIVED — the other side of the "
                                    "ledger entirely"),
    ("purchase", "charge",   "any", "an employee expense is not a purchase order"),
    ("purchase", "client",   "any", "client segregation is a sell-side ledger"),
    ("purchase", "spec",     "any", "the BOQ already copied the clause it needs"),

    # ── The BOQ chain (handover §3.4) ───────────────────────────────────────
    ("boq", "ra",       "any", "the BOQ view page links out with url_for and reads STORE['ra_bills'] "
                               "directly — importing ra.py back would be a cycle"),
    ("boq", "proforma", "any", "a BOQ has no proforma; it bills through RA"),
    ("boq", "invoice",  "any", "the RA bill carries the tax block per DOMAIN.md §4, not the BOQ — boq does not import invoice"),
    ("boq", "purchase", "any", "a BOQ does not link to a purchase order"),
    ("boq", "settings", "any", "settings imports quotation; nothing downstream of it may import back"),
    ("boq", "product",  "any", "the BOQ picker reads the SPEC library. product.py serves the "
                               "quotation chain and its base_price is not a BOQ supply rate"),
    ("boq", "po_draft", "any", "the BOQ view page links out with url_for and reads STORE['purchase_orders'] "
                               "directly — importing po_draft.py back would be a cycle"),

    # ── Draft POs from BOQ (Phase 4 / Item 4) ───────────────────────────────
    ("po_draft", "purchase", "any", "the buy-side PO computes GST and numbers through an "
                                    "FY-scoped series; a draft PO does neither. Separate "
                                    "behaviour — the shared APPEARANCE comes from docsheet.py"),
    ("po_draft", "ra",       "any", "Draft POs do not need to know about Running Account bills"),
    ("po_draft", "invoice",  "any", "Draft POs have no tax block and no relation to tax invoices"),
    ("po_draft", "proforma", "any", "Draft POs have no relation to proformas"),
    ("po_draft", "receipt",  "any", "nor to money received"),
    ("po_draft", "client",   "any", "nor to the client ledger"),
    ("po_draft", "product",  "any", "a draft PO is written from the BOQ, not the catalogue — "
                                    "and it must not read a buy rate from anywhere"),
    ("settings", "po_draft", "any", "settings.py owns the SERIES and knows nothing about the "
                                    "document; po_draft.py reads it, never the reverse"),

    # ── The BOQ line picker is a LEAF (CLIENT_CHANGES.md item 5) ────────────
    #
    # `boqpick.py` holds the grid two documents render and a third will: the
    # checkbox rows, the family fold, the tools bar and the payload parser. It
    # is the same shape of extraction as `docsheet.py` and it is a leaf for the
    # same reason — if it could import either consumer, `po_draft.py` and
    # `challan.py` would be coupled through the basement while appearing not to
    # be. It renders no document and owns no route.
    ("boqpick", "po_draft",  "any", "the picker is a leaf: po_draft.py renders THROUGH it"),
    ("boqpick", "challan",   "any", "same — challan.py renders through it"),
    ("boqpick", "ra",        "any", "the claim grid is ra.py's own and stays there; "
                                    "it carries the over-claim guard and money columns"),
    ("boqpick", "docsheet",  "any", "a form is not a printed sheet"),
    ("boqpick", "invoice",   "any", "the picker has nothing to do with any document"),
    ("boqpick", "proforma",  "any", "same"),
    ("boqpick", "purchase",  "any", "same"),
    ("boqpick", "receipt",   "any", "same"),
    ("boqpick", "client",    "any", "same"),
    ("boqpick", "product",   "any", "the picker reads a BOQ, never the catalogue"),
    ("boqpick", "spec",      "any", "the BOQ already copied the clause it needs"),
    ("boqpick", "settings",  "any", "settings.py imports quotation; nothing downstream "
                                    "may import back"),
    ("boqpick", "flask",     "any", "it builds HTML strings and owns no route"),
    ("boq",     "boqpick",   "any", "boqpick.py imports boq.py for _line_id and the "
                                    "rest; importing back is a cycle"),

    # ── Delivery challans (CLIENT_CHANGES.md item 5) ────────────────────────
    #
    # The load-bearing one is `challan -> ra`. A DC records goods leaving the
    # yard; an RA bill records money claimed. They diverge in both directions
    # on a real site — material dispatched and not yet billed, material billed
    # and not yet dispatched — and coupling them would force one to answer the
    # other's questions. Nothing reconciles them, and that is ABOUT.md §7 gap
    # 19 rather than a thing this module should close on its own.
    ("challan", "ra",        "any", "a challan records goods moved, an RA bill records "
                                    "money claimed; they diverge and neither answers "
                                    "the other's questions"),
    ("challan", "invoice",   "any", "a challan has no tax block and no relation to a "
                                    "tax invoice"),
    ("challan", "proforma",  "any", "the PI belongs to the quotation chain"),
    ("challan", "purchase",  "any", "the buy side is a separate pipeline"),
    ("challan", "po_draft",  "any", "two BOQ-chain documents that share a PICKER, not "
                                    "each other — both import boqpick.py"),
    ("challan", "quotation", "any", "the form furniture is read through docsheet.py, "
                                    "which is the leaf both this module and the sell "
                                    "chain depend on"),
    ("challan", "product",   "any", "a challan is written from the BOQ, not the catalogue"),
    ("challan", "receipt",   "any", "a goods movement is not a payment"),
    ("challan", "client",    "any", "nor a client ledger"),
    ("challan", "spec",      "any", "the BOQ already copied the clause"),
    ("boq",     "challan",   "any", "the BOQ view page links out with url_for and reads "
                                    "STORE['delivery_challans'] directly — importing "
                                    "challan.py back would be a cycle"),
    ("settings", "challan",  "any", "settings.py owns the SERIES and knows nothing about "
                                    "the document; challan.py reads it, never the reverse"),
    ("docsheet", "challan",  "any", "the sheet is a leaf: challan.py renders through it"),
    ("docsheet", "boqpick",  "any", "the printed sheet knows nothing about a form"),

    # ── RA billing (Phase 4) ────────────────────────────────────────────────
    ("ra", "proforma", "any", "an RA bill is a claim against a BOQ; the PI belongs to "
                              "the quotation chain and has nothing to say about it"),
    ("ra", "invoice",  "any", "an RA bill computes its own per-line tax block per DOMAIN.md §4; "
                              "invoice.py is the sell chain's document-level tax and must not be imported"),
    ("ra", "purchase", "any", "the buy side is a separate pipeline"),
    ("ra", "product",  "any", "a BOQ line is a clause of work, not a catalogue item; "
                              "base_price is not a claim rate"),
    ("ra", "spec",     "any", "the spec library is what a BOQ is WRITTEN from; a claim "
                              "is measured against the BOQ, which already copied it"),

    # ── The measurement sheet (CC-2 C2 / C1, 29 August 2026) ────────────────
    #
    # ⚠ **`measurement -> ra` is the load-bearing one.** `ra.py` imports THIS
    #   module for `approved_qty_by_line()`, which is CC-2's own sentence in
    #   code — *"approved measurements become the source of installation
    #   quantity on RA-Installation."* The arrow runs one way; importing back is
    #   a cycle at boot. `measurement.py` links out with `url_for` and reads
    #   nothing of `ra.py`'s, exactly as `boq.py` does.
    ("measurement", "ra",        "any", "ra.py imports THIS module for the "
                                        "approved measured quantity; importing "
                                        "back is a cycle"),
    # ⚠ **`ra -> challan` is refused in BOTH directions, and C1 did not change
    #   that.** The supply leg's C1 guard needs one question — does a challan
    #   exist on this chain — and `ra.challan_exists()` answers it by reading
    #   `STORE["delivery_challans"]` directly, the one-way trick used between
    #   boq/ra, boq/challan and ra/receipt. The stated reason for the existing
    #   `challan -> ra` prohibition ("they diverge and neither answers the
    #   other's questions") cuts both ways, and an existence check is not a
    #   reason to couple two document modules.
    ("ra",          "challan",   "any", "the supply leg's C1 guard reads "
                                        "STORE['delivery_challans'] directly; "
                                        "coupling the two modules is what the "
                                        "challan -> ra prohibition already "
                                        "refuses from the other side"),
    ("measurement", "challan",   "any", "the two legs of C1 are separate: a "
                                        "challan proves goods moved, a "
                                        "measurement proves work was done, and "
                                        "neither answers the other"),
    ("measurement", "receipt",   "any", "a measurement is not a payment"),
    ("measurement", "invoice",   "any", "a measurement has no tax block and no "
                                        "relation to a tax invoice"),
    ("measurement", "proforma",  "any", "the PI belongs to the quotation chain"),
    ("measurement", "purchase",  "any", "the buy side is a separate pipeline"),
    ("measurement", "po_draft",  "any", "two BOQ-chain documents that share a "
                                        "PICKER, not each other"),
    ("measurement", "quotation", "any", "the form furniture is read through "
                                        "docsheet.py, which is the leaf both "
                                        "this module and the sell chain depend "
                                        "on"),
    ("measurement", "product",   "any", "a measurement is written from the BOQ, "
                                        "not the catalogue"),
    ("measurement", "client",    "any", "a measurement is not a client ledger"),
    ("measurement", "spec",      "any", "the BOQ already copied the clause"),
    # ⚠ **THIS ROW WAS REMOVED ON 6 SEPTEMBER 2026, and the arrow it banned is
    #   now ALLOWED.** The old row is kept verbatim below rather than deleted,
    #   because a ban that is lifted silently is a ban nobody can audit:
    #
    #     ("measurement", "settings",  "any", "settings.py imports quotation; nothing "
    #                                         "downstream of it may import back. The "
    #                                         "measurement series is FY-scoped "
    #                                         "through pipeline.fy_ref and owns no "
    #                                         "/settings counter"),
    #
    #   **Its stated premise stopped being true.** The reason given was that
    #   measurement "owns no /settings counter" — and as of the joint
    #   measurement sheet it owns a /settings **record**: the twelve numeric
    #   column definitions, held there so a new site with a different pipe
    #   schedule does not need a code change (CLIENT_CHANGES.md §0, twenty-third
    #   block).
    #
    #   **The cycle half of the reason does not survive checking either.**
    #   `settings.py` imports `quotation.py`, and nothing reachable from
    #   `settings.py` imports `measurement.py` — asserted below rather than
    #   argued, so the day that stops being true this test says so.
    #
    #   **And the arrow is precedented twice over.** `challan.py` and
    #   `po_draft.py` are both BOQ-chain documents that own a /settings series
    #   and import `settings` to read it. This is that pattern, a third time.
    ("measurement", "employee",  "any", "who measured is a name on the sheet, "
                                        "not a link to the employee master"),
    ("measurement", "attendance", "any", "and emphatically not to the muster — "
                                         "C6 is BLOCKED"),
    ("measurement", "project",   "any", "measurement.py reads STORE['boqs'] and "
                                        "links out with url_for"),
    # ⚠ **THIS ROW WAS NARROWED FROM "any" TO "module" ON 4 OCTOBER 2026** (the
    #   CLIENT_CHANGES.md §0 fortieth block — RA raised from the measurement
    #   sheet). The old row is kept verbatim, because a ban that is loosened
    #   silently is a ban nobody can audit:
    #
    #     ("measurement", "auth",      "any", "the gate is central "
    #                                         "(auth.ROUTE_PERMISSIONS) and no page "
    #                                         "module asks it directly"),
    #
    #   **Why it had to move.** Ruling B puts *Raise RA (Installation)* on
    #   `/measurement/view`, and the brief requires it be drawn only for a user
    #   holding what `/ra/create` requires. Sales Manager and Accountant hold
    #   `measurement.view` but not `ra.create` (docs/ACCESS_MATRIX.md), so an
    #   undrawn-for-them button needs `auth.can_reach()` — the dict the gate
    #   answers from — and "hide what a role cannot do" (22 September 2026) is
    #   the owner's own rule. The premise "no page module asks it directly" had
    #   already stopped being true elsewhere: `boq.py`, `invoice.py`,
    #   `proforma.py` and `address.py` all ask `can_reach()` through a
    #   function-body import for exactly this purpose.
    #
    #   **What still holds.** A MODULE-LEVEL import of `auth` is still refused,
    #   and `test_measurement_reaches_auth_only_inside_its_raise_ra_button`
    #   below pins the one function-body import to `_raise_ra_btn()` — so the
    #   hatch cannot quietly widen to a second caller.
    ("measurement", "auth",      "module", "the gate is central "
                                           "(auth.ROUTE_PERMISSIONS); the one "
                                           "function-body import is the Raise RA "
                                           "button's can_reach() check"),
    ("boq",         "measurement", "any", "the BOQ view page links out with "
                                          "url_for and reads STORE['measurements'] "
                                          "directly — importing measurement.py "
                                          "back would be a cycle"),
    ("boqpick",     "measurement", "any", "the picker is a leaf: measurement.py "
                                          "renders THROUGH it, at its FOURTH "
                                          "consumer"),
    ("docsheet",    "measurement", "any", "the sheet is a leaf: measurement.py "
                                          "renders through it"),
    ("challan",     "measurement", "any", "and the same edge from the other "
                                          "side"),

    # ── Receipts (CLIENT_CHANGES.md item 8) ─────────────────────────────────
    # The load-bearing one is `ra -> receipt`. `receipt.py` imports `ra.py` for
    # the bill and the balance arithmetic, so importing back is a cycle — and
    # the arithmetic lives in ra.py precisely because `create_ra()` needs the
    # carried balance at save time. ra.py's receipts panel reads
    # STORE["receipts"] directly and links out with url_for instead.
    ("ra", "receipt",  "any", "receipt.py imports ra.py; ra.py reads STORE['receipts'] "
                              "directly and links out with url_for, which is what keeps "
                              "the arrow one-way"),
    ("boq", "receipt", "any", "a BOQ knows nothing about payments — they are keyed to "
                              "an RA bill, and boq.py may not import ra.py either"),
    ("spec", "receipt", "any", "a specification clause knows nothing about money received"),
    ("receipt", "invoice",  "any", "a receipt settles an RA bill in the BOQ chain; "
                                   "invoice.py is the sell chain's tax document"),
    ("receipt", "proforma", "any", "the PI belongs to the quotation chain"),
    ("receipt", "purchase", "any", "the buy side is a separate pipeline — that is money OUT"),
    ("receipt", "product",  "any", "a payment has nothing to do with the catalogue"),
    ("receipt", "spec",     "any", "nor with the specification library"),

    # ── Client Segregation (CLIENT_CHANGES.md item 2) ───────────────────────
    ("boq", "client", "any", "the BOQ knows nothing about client segregation"),
    ("client", "invoice", "any", "client segregation uses RA claims, not invoices"),
    ("client", "proforma", "any", "the PI belongs to the quotation chain"),
    ("client", "purchase", "any", "the buy side is a separate pipeline"),
    ("client", "product", "any", "a client page has nothing to do with the catalogue"),
    ("client", "spec", "any", "a client page has nothing to do with the specification library"),

    # ── Employee & miscellaneous charges (CLIENT_CHANGES.md item 9) ──────
    ("charge", "boq",       "any", "a charge is not part of the BOQ chain"),
    ("charge", "ra",        "any", "a charge is not an RA bill"),
    ("charge", "receipt",   "any", "a charge is not a payment received"),
    ("charge", "invoice",   "any", "a charge is not a tax invoice"),
    ("charge", "proforma",  "any", "a charge is not a proforma"),
    ("charge", "purchase",  "any", "a charge is not a purchase order"),
    ("charge", "po_draft",  "any", "a charge is not a draft PO"),
    ("charge", "challan",   "any", "a charge is not a delivery challan"),
    ("charge", "product",   "any", "a charge is not a catalogue item"),
    ("charge", "spec",      "any", "a charge is not a specification"),
    ("charge", "docsheet",  "any", "a charge is not a printed document"),
    ("charge", "boqpick",   "any", "a charge does not pick BOQ lines"),
    ("charge", "client",    "any", "a charge is not client segregation"),
    ("charge", "settings",  "any", "settings.py imports quotation; nothing downstream may import back"),
    ("charge", "project",   "any", "a charge reads STORE['projects'] directly"),

    # ── The employee master is a LEAF (CC-2 C4, 29 August 2026) ─────────────
    #
    # `employee.py` holds people and what they are paid. It renders no document
    # and belongs to no chain, so it may reach for the chrome and nothing else —
    # exactly `charge.py`'s position, one collection along.
    #
    # ⚠ **`employee` <-> `charge` is forbidden in BOTH directions, and that is
    #   the load-bearing pair.** Linking the wages ledger to the employee master
    #   is CC-2 **C5** (attendance and site-wise labour cost), which is GATED and
    #   was not authorised by the 29 August override block. `charge.person` stays
    #   free text. The edge would be the whole of C5's first step, so it is
    #   refused at AST level rather than left to a comment.
    ("employee", "charge",    "any", "linking the wages ledger to the employee "
                                     "master is C5, which is gated"),
    ("charge",   "employee",  "any", "and the same edge from the other side"),
    ("employee", "boq",       "any", "an employee is not part of the BOQ chain"),
    ("employee", "ra",        "any", "an employee is not an RA bill"),
    ("employee", "receipt",   "any", "an employee is not a payment received"),
    ("employee", "invoice",   "any", "an employee is not a tax invoice"),
    ("employee", "proforma",  "any", "an employee is not a proforma"),
    ("employee", "purchase",  "any", "an employee is not a purchase order"),
    ("employee", "po_draft",  "any", "an employee is not a draft PO"),
    ("employee", "challan",   "any", "an employee is not a delivery challan"),
    ("employee", "product",   "any", "an employee is not a catalogue item"),
    ("employee", "spec",      "any", "an employee is not a specification"),
    ("employee", "docsheet",  "any", "an employee record never prints — there is "
                                     "no document here and no sheet to render on"),
    ("employee", "boqpick",   "any", "an employee does not pick BOQ lines"),
    ("employee", "client",    "any", "an employee is not a client"),
    ("employee", "project",   "any", "linking a person to a project is C5/C6, "
                                     "both gated"),

    # ⚠ **A MARKING CARRIES A `project_id` AND THIS ARROW IS STILL REFUSED**
    #   (30 August 2026, sixth override block). That is not a contradiction; it
    #   is `charge.py`'s arrangement four lines up, copied rather than
    #   re-invented. A charge has stored `project_id` beside a snapshotted
    #   `project_name` since it was written and reaches `STORE["projects"]`
    #   directly — the one-way trick — and the muster does the same.
    #
    #   The import would buy one name lookup and would pull `address.py`, and
    #   through it `product.py`'s stylesheet, into the import graph of a page
    #   that renders neither. `project.py` does not import back either: it is a
    #   leaf that five modules already depend on.
    ("attendance", "project", "any", "a marking reads STORE['projects'] "
                                     "directly, exactly as a charge does — the "
                                     "link is an id, a name and a url_for, and "
                                     "the collection carries all three"),
    ("employee", "settings",  "any", "settings.py imports quotation; nothing "
                                     "downstream may import back"),
    ("employee", "auth",      "any", "the gate is central (auth.ROUTE_PERMISSIONS) "
                                     "and no page module asks it directly"),

    # ── The spec library ────────────────────────────────────────────────────
    ("spec", "boq",      "any", "boq.py imports THIS module for the picker; importing back is a cycle"),
    ("spec", "product",  "any", "spec.py replaces nothing in product.py and must not depend on it"),
    ("spec", "quotation", "any", "the library is not part of the quotation chain"),
    ("spec", "ra",       "any", "a spec knows nothing about billing"),

    # ── The shared document sheet is a LEAF ─────────────────────────────────
    #
    # `docsheet.py` holds the printed chrome — letterhead, party block, table
    # shell, totals rows, bank block, signature — that six documents used to
    # each write their own copy of. It may import the A4 stylesheet and the
    # money formatters; it may not import any module that renders a document
    # through it.
    #
    # This is the half that preserves the standing rule. `ra.py` may never
    # import `invoice.py` (the RA tax block is per line with HSN/SAC, the sell
    # chain's is document-level) — and after the extraction neither imports the
    # other. **Both import the leaf.** If `docsheet` were allowed to import
    # either one, that prohibition would be satisfied on paper and defeated in
    # practice, because the coupling would simply run through the basement.
    ("docsheet", "invoice",   "any", "the sheet is a leaf: invoice.py renders THROUGH it"),
    ("docsheet", "proforma",  "any", "same — proforma.py renders through it"),
    ("docsheet", "purchase",  "any", "same — purchase.py renders through it"),
    ("docsheet", "ra",        "any", "same — ra.py renders through it, and this is the "
                                     "arrow that keeps ra.py and invoice.py apart"),
    ("docsheet", "boq",       "any", "same"),
    ("docsheet", "po_draft",  "any", "same"),
    ("docsheet", "receipt",   "any", "a payment is not a printed document"),
    ("docsheet", "client",    "any", "nor is a client ledger"),
    ("docsheet", "product",   "any", "the sheet has nothing to do with the catalogue"),
    ("docsheet", "spec",      "any", "nor with the specification library"),
    ("docsheet", "settings",  "any", "settings.py imports quotation; nothing downstream may import back"),
    ("docsheet", "flask",     "any", "it builds HTML strings and owns no route"),
    # 30 September 2026: the statutory COPIES live in the leaf and three of the
    # four documents that print them are already refused above. The fourth,
    # the merged RA, is added so the copy set cannot reach back into a module
    # that renders through it — `copies()` takes a render function, it never
    # imports one.
    ("docsheet", "merged_ra", "any", "same — merged_ra.py prints its copies THROUGH it"),

    # ── demo_data is data only and sits at the bottom of the graph ──────────
    ("demo_data", "store",     "any", "demo_data.py imports NOTHING from the app — that is what "
                                      "lets spec.py and boq.py both read it without a cycle"),
    ("demo_data", "spec",      "any", "same"),
    ("demo_data", "boq",       "any", "same"),
    ("demo_data", "branding",  "any", "same"),
    ("demo_data", "pipeline",  "any", "same"),
    ("demo_data", "dashboard", "any", "same"),
    ("demo_data", "flask",     "any", "it is a data module, not a Flask one"),

    # ── The project entity is a LEAF (Pass A) ────────────────────────────
    #
    # project.py holds the commercial engagement BOQs are grouped under.
    # It is a leaf: it may import dashboard, pipeline, store and branding,
    # and nothing else from the app.  boq.py reads STORE["projects"]
    # directly and links out with url_for — the same one-way trick used
    # between boq→ra, boq→challan, boq→po_draft, and ra→receipt.
    #
    # Nothing imports project.py at module level.  That is what keeps the
    # graph acyclic: project sits beside client, both above dashboard and
    # below the document chain.
    ("project", "boq",       "any", "project.py is a leaf; boq.py reads STORE['projects'] "
                                    "directly and links out with url_for"),
    ("project", "challan",   "any", "a project does not know about challans"),
    ("project", "purchase",  "any", "the buy side is a separate pipeline"),
    ("project", "po_draft",  "any", "a project does not know about draft POs"),
    ("project", "invoice",   "any", "a project does not know about tax invoices"),
    ("project", "ra",        "any", "a project does not know about RA bills"),
    ("project", "receipt",   "any", "a project does not know about payments"),
    ("project", "quotation", "any", "a project does not know about quotations"),
    ("project", "product",   "any", "a project is not part of the catalogue"),
    ("project", "docsheet",  "any", "a project is not a printed document"),
    ("project", "boqpick",   "any", "a project does not pick BOQ lines"),
    ("project", "spec",      "any", "a project is not a specification"),
    ("project", "client",    "any", "client segregation is a separate concern"),
    ("project", "settings",  "any", "settings.py imports quotation; nothing downstream "
                                    "may import back"),

    # ⚠ The two reverses of the arrows added on 30 August 2026 (fourth pass).
    #   `project.py -> address.py` and `projectview.py -> project.py` both
    #   exist and are in REQUIRED below; these are what stop either becoming a
    #   cycle at boot.
    ("address", "project",   "any", "project.py imports address.py for the SITE "
                                    "picker and SITE_TYPES. address.py reads "
                                    "STORE['projects'] DIRECTLY for "
                                    "references_of() — the one-way trick, and it "
                                    "has to be: five other modules import "
                                    "address.py, so an import back from it "
                                    "would put project.py under all of them"),
    ("project", "projectview", "any", "projectview.py imports project.py for "
                                      "site_drift(); the reverse is a cycle"),

    # ── auth.py sits at the BOTTOM of the graph (Phase 3B) ───────────────
    #
    # It has to, because it is imported by `dashboard.py` — which every other
    # module imports for `BASE_STYLES` and `_nav()`. Anything auth.py pulled in
    # at module level would therefore be pulled in by the whole application.
    #
    # `dashboard` is "module" rather than "any" for exactly the reason
    # `dashboard -> product` is: `auth._shell()` imports the chrome inside the
    # function body, which breaks the cycle and is deliberate. At module level
    # it would be a boot failure.
    ("auth", "dashboard", "module", "dashboard.py imports auth.py for the Access card, "
                                    "so a module-level import back is a cycle. "
                                    "auth._shell() imports the chrome in the function "
                                    "body — the precedent dashboard.index() sets"),
    ("auth", "quotation", "module", "same cycle, one further out: quotation.py imports "
                                    "dashboard.py. QUOTATION_STYLES is pulled in "
                                    "beside BASE_STYLES inside _shell()"),
    ("auth", "docsheet",  "any",    "auth.py renders no document. Nothing that prints "
                                    "may be reachable from the bottom of the graph"),
    ("auth", "boq",       "any",    "identity knows nothing about a schedule"),
    ("auth", "ra",        "any",    "identity knows nothing about a claim"),
    ("auth", "invoice",   "any",    "identity knows nothing about a tax invoice"),
    ("auth", "purchase",  "any",    "identity knows nothing about the buy side"),
    ("auth", "settings",  "any",    "settings.py imports quotation, which imports "
                                    "dashboard, which imports auth"),
    ("auth", "product",   "any",    "and product.py is one of the two frozen files"),
    ("auth", "db",        "any",    "auth.py mutates STORE like every other module; "
                                    "db.py mirrors it. It must not reach for the "
                                    "database itself"),

    # ── specpick.py — the spec-library picker for a quotation (12 Sep 2026) ──
    #
    # A leaf `quotation.py` reaches INSIDE its three unfrozen functions only:
    # the freeze on that file (INTRODUCTION.md §7) permits no edit anywhere
    # else, a module-level import included, and `tests/test_nav_user_chip.py`
    # would refuse one. The leaf never imports `quotation.py` back — the one
    # thing it needs from the sell chain, the quantity formatter for the GST
    # message, is passed in as an argument — and it knows nothing of the
    # chain's other documents or of the catalogue it is the alternative to.
    ("quotation", "specpick", "module", "quotation.py is frozen outside three named "
                                        "functions; the leaf is reached inside them"),
    ("specpick", "quotation", "any", "the leaf is reached BY quotation.py; importing "
                                     "back would be a cycle at call time and would "
                                     "couple the picker to the frozen file"),
    ("specpick", "product",   "any", "the library is the alternative to the "
                                     "catalogue, not a reader of it — and "
                                     "product.py is one of the two frozen files"),
    ("specpick", "proforma",  "any", "a pick becomes a quotation line; the PI copies it"),
    ("specpick", "invoice",   "any", "same, one link further down"),
    ("specpick", "purchase",  "any", "the buy side has its own picker"),
    ("specpick", "boq",       "any", "the BOQ writes from the same library through "
                                     "its own picker; the two do not share code"),
    ("specpick", "auth",      "any", "the SWITCH is read by quotation.py, not here — "
                                     "the leaf answers what a library pick is, never "
                                     "whether the library is in use"),
    ("specpick", "dashboard", "any", "the leaf renders pieces of a page, not a page"),
    ("specpick", "spec",      "module", "spec.py is imported inside ensure_seeded() "
                                        "only — the arrangement create_quotation() "
                                        "always had for its seeder, so the graph in "
                                        "ABOUT.md §2 gains no edge for one call"),
    ("specpick", "buypick",   "any", "the quotation's picker and the purchase "
                                     "order's are two leaves; neither reads the other"),

    # ── buypick.py — the purchase order's item picker (31 Oct 2026) ─────────
    #
    # The Specification library and the BOQ items on `/purchase/create`'s rows
    # (CLIENT_CHANGES.md §0 sixtieth block, ABOUT.md §7 gap 38). `purchase.py`
    # may not import `spec.py` at all; this leaf is how the buy side reads the
    # library without that edge, and it reaches `spec` and `boq` inside
    # function bodies only. It never reads the catalogue switch — purchase.py
    # does, and tells it which group to draw.
    ("buypick", "purchase",  "any", "the leaf is reached BY purchase.py; importing "
                                    "back would be a cycle"),
    ("buypick", "quotation", "any", "the sell chain's picker is specpick.py's"),
    ("buypick", "specpick",  "any", "same — two leaves, no shared code"),
    ("buypick", "product",   "any", "the library is the alternative to the catalogue"),
    ("buypick", "auth",      "any", "the SWITCH is read by purchase.py, not here"),
    ("buypick", "flask",     "any", "it builds HTML strings and owns no route"),
    ("buypick", "docsheet",  "any", "a form is not a printed sheet"),
    ("buypick", "proforma",  "any", "the buy side never touches a sell-side document"),
    ("buypick", "invoice",   "any", "same"),
    ("buypick", "po_draft",  "any", "the draft PO has its own picker, boqpick.py"),
    ("buypick", "spec",      "module", "spec.py is imported inside ensure_seeded() only"),
    ("buypick", "boq",       "module", "boq.py is imported inside function bodies only, "
                                       "so the leaf's module graph stays store + pipeline"),
    ("boq",     "buypick",   "any", "a BOQ does not link to a purchase order"),
    ("spec",    "buypick",   "any", "the library knows nothing about who reads it"),

    # ── chrome.py — the app shell is a LEAF (14 September 2026) ─────────────
    #
    # `BASE_STYLES`, `ICONS`, the user chip, the persistence strip and `_nav()`
    # moved out of `dashboard.py` verbatim, so that a page reaches its
    # navigation without importing the module that computes the landing page's
    # metrics. It is held to `docsheet.py`'s standard: it may import the three
    # bottom modules and `db`, and nothing that prints, nothing that renders a
    # page, and nothing that imports it back.
    #
    # `auth` is "module" rather than "any" for the reason `dashboard -> product`
    # is: `_nav_links()` and `_user_chip()` reach `auth` inside the function
    # body, because `auth.py` now imports THIS module at module level for
    # `_shell()` — the arrow that used to be a function-body import there.
    ("chrome", "auth",        "module", "auth.py imports chrome.py at module level "
                                        "for _shell(); the nav asks can_reach() "
                                        "inside the function body, as it always did"),
    ("chrome", "dashboard",   "any", "dashboard.py imports chrome.py and re-exports "
                                     "BASE_STYLES and _nav for the two frozen files"),
    ("chrome", "docsheet",    "any", "the shell may not depend on the printed sheet"),
    ("chrome", "quotation",   "any", "the leaf knows nothing about a document"),
    ("chrome", "proforma",    "any", "same"),
    ("chrome", "invoice",     "any", "same"),
    ("chrome", "purchase",    "any", "same"),
    ("chrome", "ra",          "any", "same"),
    ("chrome", "boq",         "any", "same"),
    ("chrome", "po_draft",    "any", "same"),
    ("chrome", "challan",     "any", "same"),
    ("chrome", "measurement", "any", "same"),
    ("chrome", "merged_ra",   "any", "same"),
    ("chrome", "receipt",     "any", "nor about a payment"),
    ("chrome", "client",      "any", "nor a client ledger"),
    ("chrome", "product",     "any", "nor the catalogue — product.py imports it BACK, "
                                     "through dashboard.py, and is frozen"),
    ("chrome", "spec",        "any", "nor the specification library"),
    ("chrome", "settings",    "any", "settings.py imports quotation; nothing "
                                     "downstream may import back"),
    ("chrome", "address",     "any", "address.py imports the chrome; importing back "
                                     "is a cycle"),
    ("chrome", "project",     "any", "same"),
    ("chrome", "projectview", "any", "same"),
    ("chrome", "employee",    "any", "same"),
    ("chrome", "attendance",  "any", "same"),
    ("chrome", "charge",      "any", "same"),
    ("chrome", "approval",    "any", "approval.py imports the chrome for its "
                                     "decision page; importing back is a cycle"),
    ("chrome", "boqpick",     "any", "the shell knows nothing about a form"),
    ("chrome", "specpick",    "any", "same"),
    # ── series.py — the document-number FLOOR is a LEAF (25 September 2026) ─
    #
    # ABOUT.md §7 gap 36. It holds one floor per numbered series and the one
    # scan that finds each series' highest issued number. It is a leaf for
    # `docsheet.py`'s reason and one sharper one:
    #
    # ⚠ **`boq.py` MAY NOT IMPORT `settings.py`** — the row is eleven screens
    #   up, with the reason *"settings imports quotation; nothing downstream of
    #   it may import back"* — and nor may `charge.py`, `docsheet.py`,
    #   `boqpick.py`, `employee.py`, `project.py` or `chrome.py`. So the floors
    #   could not live behind `settings.py`'s accessors the way the draft-PO
    #   and challan series do: a floor reachable from some minters and not
    #   others is not a floor. The leaf imports `store` and reads
    #   `STORE["settings"]` directly — the one-way trick used between
    #   quotation/proforma, boq/ra, ra/receipt and boq/challan.
    #
    # ⚠ **`series -> invoice` is the LOAD-BEARING one.** `ra.py` may never
    #   import `invoice.py` (its own header says so at length), and the RA tax
    #   invoice counter now reads its max through this leaf. If the leaf could
    #   import either module, that prohibition would be satisfied on paper and
    #   defeated in practice, because the coupling would run through the
    #   basement — `docsheet.py`'s argument exactly. The three tax-invoice
    #   series were measured on 25 September 2026 and **cannot collide**, so
    #   they were deliberately NOT unified and each keeps its own counter,
    #   its own floor and its own module.
    ("series", "invoice",     "any", "ra.py may never import invoice.py; a leaf "
                                     "that imported either would defeat that "
                                     "prohibition through the basement"),
    ("series", "ra",          "any", "same, from the other side"),
    ("series", "merged_ra",   "any", "and the third tax-invoice counter"),
    ("series", "boq",         "any", "the leaf reads STORE['boqs'] directly"),
    ("series", "proforma",    "any", "same"),
    ("series", "purchase",    "any", "same"),
    ("series", "receipt",     "any", "same"),
    ("series", "measurement", "any", "same"),
    ("series", "quotation",   "any", "quotation.py is FROZEN and its series "
                                     "deliberately has no floor — the leaf must "
                                     "not acquire a reason to reach it"),
    ("series", "product",     "any", "the other frozen file"),
    ("series", "challan",     "any", "the challan keeps a stored high-water "
                                     "counter, not a max+1 scan; it is not in "
                                     "this registry"),
    ("series", "po_draft",    "any", "same"),
    ("series", "settings",    "any", "settings.py imports THIS module for the "
                                     "form; importing back is a cycle, and it is "
                                     "the arrow that forced the leaf to exist"),
    ("series", "branding",    "any", "the leaf answers an ORDINAL; the company "
                                     "prefix and the Rule 46(b) cap are "
                                     "pipeline.fy_ref()'s and stay with the "
                                     "minter"),
    # ⚠ **Still refused on 29 October 2026, and the cost is recorded**
    #   (§0 fifty-ninth block, B4). `Series.segments` expresses the same fact
    #   `pipeline.root_ref()` expresses — that a BOQ revision's last segment
    #   is a suffix and not an ordinal — as a SEGMENT COUNT rather than by
    #   borrowing the pattern, because this arrow stays forbidden. Two
    #   statements of one fact, which is the price of the leaf, and
    #   `tests/test_boq_revision_numbers.py` holds them in step.
    ("series", "pipeline",    "any", "same — the leaf does no formatting at all"),
    ("series", "dashboard",   "any", "it renders nothing"),
    ("series", "chrome",      "any", "same"),
    ("series", "docsheet",    "any", "same"),
    ("series", "auth",        "any", "a starting number is not an access "
                                     "question"),
    ("series", "db",          "any", "it mutates STORE like every other module; "
                                     "db.py mirrors it"),
    ("series", "flask",       "any", "it owns no route and builds no HTML"),

    # ── pricesummary.py — the PRICE SUMMARY cover is a LEAF (25 Nov 2026) ───
    # CLIENT_CHANGES.md §0 ninetieth block. The printed BOQ and the printed
    # quotation share its layout, its /settings record and its form widgets;
    # each chain keeps its own arithmetic and hands the leaf finished figures.
    # It imports `store` and `pipeline` only, so `boq.py` (which may not
    # import `settings.py`) and `quotation.py` (inside its unfrozen
    # functions) both reach it, and it reaches neither.
    ("pricesummary", "boq",       "any", "the leaf is reached BY boq.py; it is fed "
                                         "figures, it never computes them"),
    ("pricesummary", "quotation", "any", "same, for the quotation chain"),
    ("pricesummary", "settings",  "any", "settings.py owns the PAGE; the leaf owns "
                                         "the record, series.py's arrangement"),
    ("pricesummary", "docsheet",  "any", "docsheet imports quotation; the leaf must "
                                         "stay reachable from inside quotation.py"),
    ("pricesummary", "roundoff",  "any", "a round off is the chain's figure, "
                                         "handed in already formatted"),
    ("pricesummary", "flask",     "any", "it owns no route"),
    ("quotation",    "pricesummary", "module", "frozen: reached only inside the "
                                               "unfrozen functions"),

    # ── docnum.py — the MANUAL document number is a LEAF (27 October 2026) ─
    #
    # CLIENT_CHANGES.md §0's fifty-fourth block, item A. It holds the rule
    # ("strictly greater than the highest EVER used, counting cancelled and
    # deleted"), the high-water ledger that outlives a deleted document, and
    # the one number control all four create forms render.
    #
    # ⚠ **`docnum -> invoice` and `docnum -> ra` are the LOAD-BEARING pair,
    #   and they are the reason this module exists at all.** Item A point 5
    #   requires the tax invoice's uniqueness check to scan EVERY place a TI
    #   number can be — `invoices.ref` (the ordinary TI and the one raised
    #   from a BOQ, the same collection), `ra_bills.tax_invoice_ref` and
    #   `merged_ras.tax_invoice_ref`. **`ra.py` may never import
    #   `invoice.py`** (its own header says so at length, and the row is
    #   eleven screens up). A check written inside either module would satisfy
    #   that prohibition on paper and defeat it in practice, because the
    #   coupling would run through the basement — `docsheet.py`'s argument,
    #   and `series.py`'s, used a third time. So the leaf reads the three
    #   collections out of `STORE` directly and neither document module gains
    #   an edge.
    #
    # ⚠ **`docnum -> auth` is refused**, although the rule has a permission
    #   in it. `auth.py` sits at the BOTTOM of the graph and is imported by
    #   everything through `dashboard.py`; a leaf that reached it would be
    #   reachable from the bottom in both directions. The four document
    #   modules each answer the permission question themselves, with the
    #   function-body `import auth` they already take for `can_reach()`, and
    #   pass the boolean in. `tests/test_docnum.py` holds the same line.
    #
    # ⚠ **`docnum -> pipeline` is ALLOWED and `series -> pipeline` is not.**
    #   The difference is real rather than an inconsistency: `series.py`
    #   answers an ORDINAL and does no formatting at all, while this module
    #   renders the field and must escape what it interpolates (ABOUT.md §9).
    #   `pipeline.py` imports nothing from the app, so the edge couples it to
    #   nothing. It is listed in REQUIRED below.
    ("docnum", "invoice",     "any", "ra.py may never import invoice.py; a "
                                     "leaf that imported either would defeat "
                                     "that prohibition through the basement, "
                                     "and the TI scan is the whole reason "
                                     "this leaf exists"),
    ("docnum", "ra",          "any", "same, from the other side"),
    ("docnum", "merged_ra",   "any", "and the third tax-invoice source"),
    ("docnum", "proforma",    "any", "the leaf reads STORE['proformas'] "
                                     "directly"),
    ("docnum", "purchase",    "any", "same"),
    ("docnum", "challan",     "any", "same — and it reads the challan's "
                                     "stored counter out of STORE['settings'] "
                                     "rather than through settings.py"),
    ("docnum", "settings",    "any", "settings.py imports quotation; nothing "
                                     "downstream may import back. The challan "
                                     "series record is read from "
                                     "STORE['settings'] directly, which is "
                                     "series.py's arrangement"),
    ("docnum", "quotation",   "any", "quotation.py is FROZEN and its series "
                                     "takes no manual number either"),
    ("docnum", "po_draft",    "any", "the draft PO is deliberately outside "
                                     "item A — §0's fifty-fourth block"),
    ("docnum", "product",     "any", "the other frozen file"),
    ("docnum", "boq",         "any", "a schedule is not a numbered statutory "
                                     "document"),
    ("docnum", "auth",        "any", "the gate is central and auth.py is at "
                                     "the bottom of the graph; the four "
                                     "document modules pass the boolean in"),
    ("docnum", "series",      "any", "the FLOOR and the MANUAL number are two "
                                     "rules over one store, and neither is "
                                     "the other's input: next_seq() is what "
                                     "prefills the form, and the minters "
                                     "already call it"),
    ("docnum", "branding",    "any", "the leaf answers an ORDINAL and renders "
                                     "one field; the company prefix and the "
                                     "Rule 46(b) cap stay with the minter"),
    ("docnum", "dashboard",   "any", "it renders a field, not a page"),
    ("docnum", "chrome",      "any", "same"),
    ("docnum", "docsheet",    "any", "the field is on a FORM, never on a "
                                     "printed sheet — the override trail is "
                                     "stored and never printed"),
    ("docnum", "boqpick",     "any", "it picks no lines"),
    ("docnum", "db",          "any", "it mutates STORE like every other "
                                     "module; db.py mirrors it"),
    ("docnum", "flask",       "any", "it owns no route and reads no request: "
                                     "the typed value is passed in"),

    # The other direction: the printed sheet may not depend on the shell.
    # `docsheet.py` reads `BASE_STYLES` through `dashboard.py`'s re-export,
    # deliberately, and says so at the import.
    ("docsheet", "chrome",    "any", "a printed document must not depend on the "
                                     "app shell; the sheet reads BASE_STYLES "
                                     "through dashboard.py's re-export on purpose"),

    # ── Import BOQ from Excel, 29 September 2026 ────────────────────────────
    # boqimport.py imports boq.py to render /boq/create prefilled; the Import
    # button on that form reaches back with url_for("boqimport.upload"), a
    # string. The reverse import would be a cycle at boot.
    ("boq", "boqimport",       "any", "boqimport.py imports boq.py; the form's Import "
                                      "button is a url_for string"),
    ("boq", "sheetimport",     "any", "the BOQ never reads a workbook; boqimport.py "
                                      "hands it an editor model"),

    # ── Import from Excel on every other document, 18 October 2026 ─────────
    # docimport.py imports each document it lands on, to render that
    # document's create form through its one `imported` seam (or to reach a
    # register's own validator and write). Every Import button reaches back
    # with url_for("docimport.upload_<kind>"), a string — the reverse import
    # would be a cycle at boot, and a document that knew its importer would be
    # one that could start saving from it.
    *[(mod, "docimport", "any", "docimport.py imports this module; its Import "
                                "button is a url_for string")
      for mod in ("purchase", "quotation", "measurement", "challan", "po_draft",
                  "ra", "address", "spec", "employee", "boq", "boqimport",
                  "boqpick", "specpick", "sheetimport")],
    # …and no document reads a workbook itself: the sheet reaches it as the
    # posted shape its own form would have sent.
    *[(mod, "sheetimport", "any", "only the importers read a workbook; a "
                                  "document is handed its own form's shape")
      for mod in ("purchase", "quotation", "measurement", "challan", "po_draft",
                  "ra", "address", "spec", "employee")],
    # The BOQ importer is the furniture the generic one reuses, never the
    # other way round.
    ("boqimport", "docimport", "any", "docimport.py reuses boqimport's upload "
                                      "reader, stylesheet and legend"),

    # ── GSTIN auto-fill, 29 September 2026 ──────────────────────────────────
    # gst_lookup.py is a leaf: address.py imports it for the check, the
    # lookup and the pattern the form shares. The reverse would be a cycle at
    # boot, and a leaf that drew a page or asked the gate would stop being one.
    ("gst_lookup", "address", "any", "address.py imports gst_lookup; the lookup "
                                     "knows no form"),
    ("gst_lookup", "flask",   "any", "it owns no route and builds no HTML"),
    ("gst_lookup", "auth",    "any", "the routes in address.py are gated; the "
                                     "lookup is handed a user id"),
    ("gst_lookup", "db",      "any", "the cache is a STORE collection; db.py "
                                     "mirrors it like any other"),

    # ── dcbill.py — the ONE "is this challan billed?" predicate (4 Oct 2026) ─
    # CLIENT_CHANGES.md §0, fortieth block, ruling C. `ra.py` (the picker and
    # the POST refusal) and `challan.py` (the *Billed in* mark) both need the
    # answer and may not import each other — `challan -> ra` and `ra ->
    # challan` are both refused above. Reading STORE directly from each side
    # would have been two copies of one predicate, ABOUT.md §7 gap 16b's
    # failure; so it is a leaf both import. If the leaf could import either
    # document module, the prohibition would be kept on paper and defeated in
    # the basement — `docsheet.py`'s argument, a fourth time.
    ("dcbill", "ra",          "any", "ra.py imports this leaf; importing back is "
                                     "a cycle, and it would couple challan.py to "
                                     "ra.py through the basement"),
    ("dcbill", "challan",     "any", "challan.py imports this leaf, for the same "
                                     "reason from the other side"),
    ("dcbill", "measurement", "any", "a measurement is not a challan; the leaf "
                                     "answers one question"),
    ("dcbill", "merged_ra",   "any", "a merged document holds no source of its "
                                     "own — the leg bills carry it"),
    ("dcbill", "boq",         "any", "the leaf reads STORE['ra_bills'] directly "
                                     "and needs no schedule"),
    ("dcbill", "flask",       "any", "it owns no route and builds no HTML"),
    ("dcbill", "auth",        "any", "being billed is not an access question"),

    # ── workorder.py — work orders for petty contractors (5 Oct 2026) ───────
    # CLIENT_CHANGES.md §0, forty-first block, rulings A and D. A work order is
    # its own document with its own collection; it reaches the printed sheet
    # through `docsheet.py`, the reader through `sheetimport.py`, and the RA
    # bill's overprint through `docsheet.LIFECYCLE_CSS` (moved there for it).
    # It may import none of the five document modules the brief named, nor the
    # two that would reach `boq.py` on its behalf.
    ("workorder", "boq",       "any", "a work order is not raised from a schedule; "
                                      "the import reads sheetimport.py, the leaf"),
    ("workorder", "ra",        "any", "the overprint came through the leaf "
                                      "(docsheet.LIFECYCLE_CSS), not from ra.py"),
    ("workorder", "invoice",   "any", "a work order carries no tax and records no sale"),
    ("workorder", "purchase",  "any", "a WO is not a PO — separate collections, "
                                      "separate module (ruling A)"),
    ("workorder", "po_draft",  "any", "the draft PO's contractor-picker shape is "
                                      "restated, not imported (ruling A)"),
    ("workorder", "boqimport", "any", "boqimport imports boq; the WO reuses the "
                                      "reader leaf directly"),
    ("workorder", "boqpick",   "any", "boqpick imports boq, and a WO picks no BOQ line"),
    ("docsheet",  "workorder", "any", "the printed sheet is a leaf; the WO imports it"),
    ("sheetimport", "workorder", "any", "the reader imports nothing from the app"),
    ("dashboard", "workorder", "any", "the dashboard card reads STORE['work_orders'] "
                                      "and links with url_for; workorder.py imports "
                                      "the chrome this module re-exports"),
    ("purchase",  "workorder", "any", "the PO and the WO are two documents; neither "
                                      "imports the other"),
    ("po_draft",  "workorder", "any", "the draft PO and the WO are two documents"),

    # ── importstage.py — the staged Excel upload, ONE mechanism (5 Oct 2026) ─
    # CLIENT_CHANGES.md §0 forty-second block, fix 1: moved out of boqimport.py
    # so the work-order importer stages the BOQ importer's way. Both importers
    # import the leaf; the leaf knows neither, or the two would be coupled
    # through the basement — `dcbill.py`'s argument again.
    ("importstage", "boqimport",   "any", "boqimport.py imports this leaf"),
    ("importstage", "workorder",   "any", "workorder.py imports this leaf"),
    ("importstage", "boq",         "any", "staging holds a grid, not a schedule"),
    ("importstage", "sheetimport", "any", "the reader reads; staging only holds what it read"),
    ("importstage", "flask",       "any", "it owns no route and builds no HTML"),
    ("importstage", "auth",        "any", "the caller passes the user id"),
    ("importstage", "db",          "any", "the rows are a STORE collection; db.py "
                                          "mirrors them like any other"),

    # ── pnl.py — C6, the project profit and loss (8 October 2026) ─────────
    # CLIENT_CHANGES.md §0 forty-seventh block. The arithmetic lives here and
    # nowhere else; `projectview.py` renders it and `project.py` reaches it
    # inside one function. Every document it reads that is not in REQUIRED
    # below is read out of STORE directly — the one-way trick again.
    ("pnl", "projectview", "any", "projectview.py imports pnl.py for the panel; "
                                  "the reverse is a cycle"),
    ("pnl", "project",     "any", "pnl.py reads STORE['projects'] directly; "
                                  "project.py imports pnl.py inside "
                                  "_untagged_line(), so the reverse is a cycle"),
    ("pnl", "auth",        "any", "who may see a figure is decided per view by the "
                                  "page that renders it, never by the arithmetic "
                                  "(ABOUT.md §7 gap 24)"),
    ("pnl", "flask",       "any", "no route, no request — figures in, a dict out"),
    ("pnl", "settings",    "any", "the OT multiplier is read INSIDE "
                                  "attendance.labour_cost_of(); a caller that "
                                  "passes its own can pass a literal one"),
    ("pnl", "employee",    "any", "a wage is attendance.py's arithmetic, and the "
                                  "employee master is the HR wall's"),
    ("pnl", "charge",      "any", "charges are read from STORE['charges'] directly; "
                                  "charge.py is a page module"),
    ("pnl", "invoice",     "any", "a tax invoice is read from STORE['invoices'] "
                                  "through its proforma's project_id"),
    ("pnl", "proforma",    "any", "the proforma is read from STORE['proformas'] "
                                  "for its project_id and nothing else"),
    ("pnl", "receipt",     "any", "the receipts arithmetic lives upstream in ra.py"),
    ("pnl", "po_draft",    "any", "a draft PO is an intent: counted out of "
                                  "STORE['purchase_orders'] for the note, never priced"),
    ("pnl", "dashboard",   "any", "the P&L renders nothing but the register's "
                                  "one sentence"),
    ("attendance", "pnl", "any", "pnl.py imports attendance.py for "
                                 "labour_cost_of(); the reverse is a cycle"),
    ("ra",         "pnl", "any", "pnl.py imports ra.py"),
    ("boq",        "pnl", "any", "pnl.py imports boq.py"),
    ("purchase",   "pnl", "any", "pnl.py imports purchase.py"),
    ("workorder",  "pnl", "any", "pnl.py imports workorder.py"),
    ("merged_ra",  "pnl", "any", "pnl.py imports merged_ra.py"),
    # ⚠ **NARROWED 29 October 2026 from `"any"` to `"module"` —
    #   CLIENT_CHANGES.md §0's fifty-eighth block, item 5, which authorises a
    #   margin on the dashboard BY NAME.** The row was written when the
    #   forty-seventh block confined every P&L figure to the project page's own
    #   panel, and its reason — *"the dashboard carries counts, never a
    #   margin"* — was true of the product, not of the import graph. The client
    #   asked for one compact row per project with its margin on it, so that
    #   reason no longer holds and the row says what still does.
    #
    #   What is still refused is a **module-level** arrow, and that is a real
    #   constraint rather than a formality: `pnl.py` imports `boq`, `ra`,
    #   `purchase`, `workorder`, `merged_ra` and `attendance`, and **every one
    #   of those imports `dashboard.py`** for `BASE_STYLES`. A module-level
    #   `dashboard -> pnl` is therefore a cycle at boot. `_progress_html()`
    #   reaches it inside the function body, which is exactly how
    #   `project.py -> pnl.py` has been pinned since 8 October and how
    #   `dashboard.py` already reaches `product` and `address`.
    #
    #   The old row, verbatim:
    #       ("dashboard",  "pnl", "any", "the dashboard carries counts, never a margin"),
    ("dashboard",  "pnl", "module", "pnl.py imports boq, ra, purchase, "
                                    "workorder, merged_ra and attendance, and "
                                    "every one of those imports dashboard.py — "
                                    "a module-level arrow is a cycle at boot. "
                                    "_progress_html() reaches it in its "
                                    "function body (§0 fifty-eighth block)"),
    # ⚠ project.py MAY reach pnl.py — inside `_untagged_line()` only. pnl.py
    #   imports boq, ra and purchase, and project.py is held to a leaf (every
    #   `("project", …)` row above): a module-level arrow would hang the whole
    #   document chain under the project entity.
    ("project", "pnl",  "module", "pnl.py is reached inside _untagged_line() only, "
                                  "so the leaf stays a leaf"),
    ("project", "auth", "module", "has_perm() is asked inside _untagged_line() "
                                  "only — the register's line is a per-view check"),
    # ── lineimage.py — pictures beside a document line (21 Oct 2026) ────────
    # CLIENT_CHANGES.md §0, forty-ninth block. Four modules import it — the
    # proforma, the purchase order, the draft PO and the spec library — so it
    # may import none of them back, and none of the sell chain's or the
    # sheet's modules either: if it reached `purchase.py` the PI would be
    # coupled to the buy side through the basement, which ABOUT.md §1 says
    # must never happen. `attachment` is reached inside `root()` only: it
    # imports `approval` and through it the auth layer.
    *[("lineimage", mod, "any", "it is imported BY this document module; the "
                                "pictures are written onto the lines it is "
                                "handed, and nothing about one document is "
                                "this leaf's to know")
      for mod in ("proforma", "purchase", "po_draft", "spec")],
    ("lineimage", "quotation",  "any", "the PI's lines arrive as dicts; the leaf "
                                       "never reads the quotation"),
    ("lineimage", "invoice",    "any", "the tax invoice prints no picture"),
    ("lineimage", "docsheet",   "any", "the sheet is the documents' — the leaf "
                                       "hands them one cell and one column"),
    ("lineimage", "auth",       "any", "who may change a picture is each "
                                       "document's route permission and gate"),
    ("lineimage", "flask",      "any", "it owns no route; each document owns "
                                       "its Pictures page"),
    ("lineimage", "attachment", "module", "attachment imports approval, and "
                                          "through it the auth layer; root() "
                                          "reaches it in its function body"),
    # ⚠ **`boqpick` reaches `lineimage` INSIDE A FUNCTION BODY** from
    #   29 October 2026 (§0 fifty-ninth block, B2) — the item's picture
    #   select on the two BOQ pickers. A LEAF importing a LEAF: both sit at
    #   the bottom of the graph, so the arrow closes no cycle. It is taken in
    #   the body all the same, so a checkout without Pillow still renders
    #   every picker (`lineimage` pulls Pillow in only inside `save()`), and
    #   it is listed here so the arrow is a decision rather than an omission.
    ("boqpick", "lineimage", "module", "the item's picture select; a leaf "
                                       "importing a leaf, in the function "
                                       "body so a box without Pillow still "
                                       "renders the picker"),
    ("lineimage", "boqpick",   "any", "the leaf is reached BY the picker; "
                                      "importing it back is a cycle"),

    # ── hsnfill.py — the ONE HSN rule (29 October 2026) ─────────────────────
    # CLIENT_CHANGES.md §0, fifty-ninth block, A1. EIGHT modules import it —
    # the BOQ, the spec library, the proforma, the tax invoice, the RA bill,
    # the merged RA, the purchase order and the draft PO — so it may import
    # none of them back. It is `lineimage.py`'s position in the graph and for
    # the same reason: a leaf handed a record knows nothing about the document
    # it belongs to, so the rule cannot acquire a per-document exception by
    # accident.
    #
    # ⚠ **`branding` is the load-bearing one.** The whole point of
    #   `print_cell()` is that a blank code does NOT draw `branding.field()`'s
    #   amber chip; an arrow to the module that owns the chip is how that
    #   comes back, and `tests/test_hsn_fill.py` asserts the same absence from
    #   the other side.
    *[("hsnfill", mod, "any", "it is imported BY this document module; the "
                              "codes are written onto the lines it is handed, "
                              "and nothing about one document is this leaf's "
                              "to know")
      for mod in ("boq", "spec", "proforma", "invoice", "ra", "merged_ra",
                  "purchase", "po_draft")],
    ("hsnfill", "branding",  "any", "the amber `add HSN` chip lives there and "
                                    "print_cell() exists precisely so a blank "
                                    "code does NOT draw it"),
    ("hsnfill", "settings",  "any", "boq.py may not import settings.py, so a "
                                    "leaf boq.py imports may not either — "
                                    "series.py's constraint, used again"),
    ("hsnfill", "docsheet",  "any", "the sheet is the documents' — the leaf "
                                    "hands them one cell"),
    ("hsnfill", "auth",      "any", "who may fill a code is each document's "
                                    "route permission and gate; the leaf is "
                                    "handed the name of whoever did"),
    ("hsnfill", "chrome",    "any", "it renders pieces of a page, never a page"),
    ("hsnfill", "flask",     "any", "it owns no route; each document owns its "
                                    "own fill page"),
    ("hsnfill", "store",     "any", "⚠ it reads NO collection. Every record it "
                                    "touches is handed to it by the route that "
                                    "owns it, which is what stops the rule "
                                    "learning which document it is on"),

    # ── units.py — the unit list and its GST UQC is a LEAF (29 Oct 2026) ────
    # CLIENT_CHANGES.md §0, fifty-ninth block, B3. `series.py`'s constraint
    # exactly, one list along: **`boq.py` may not import `settings.py`** and
    # the BOQ's own line editor is the most important form the dropdown has to
    # reach. So the RULE lives here, reading `STORE["settings"]` directly,
    # and `settings.py` owns only the page that edits the record.
    ("units", "settings",  "any", "the arrow that forced the leaf to exist — "
                                  "boq.py may not import settings.py, so a "
                                  "leaf boq.py imports may not either"),
    ("units", "boq",       "any", "the leaf answers what a unit IS; it knows "
                                  "nothing about a schedule"),
    ("units", "branding",  "any", "the nav's amber dot means a document will "
                                  "print a chip; a unit list is not a "
                                  "statutory identity field"),
    ("units", "chrome",    "any", "it renders one control, never a page"),
    ("units", "flask",     "any", "it owns no route"),
    *[("units", mod, "any", "it is imported BY this form module; the leaf "
                            "answers what a unit is and nothing about the "
                            "document the unit is on")
      for mod in ("spec", "purchase", "po_draft", "workorder", "quotation",
                  "product", "measurement", "challan")],

    # ── pnl_chart.py — the P&L's two pictures (28 October 2026) ─────────────
    # CLIENT_CHANGES.md §0, fifty-eighth block, item 5. A LEAF: it imports
    # `branding` (the validated palette), `pipeline` (esc) and `quotation`
    # (`_inr`, the one Indian money format) and nothing else. It is handed the
    # dicts `pnl.py` returns and turns numbers into coordinates, so there is
    # still exactly one place in this application where money is worked out.
    *[("pnl_chart", mod, "any", "it is handed FINISHED figures and draws them; "
                                "no arithmetic and nothing about a project is "
                                "this leaf's to know")
      for mod in ("pnl", "projectview", "project", "dashboard", "boq", "ra",
                  "purchase", "attendance", "workorder", "merged_ra",
                  "measurement", "auth", "store", "flask")],
    # …and only the two pages that draw them import it.
    *[(mod, "pnl_chart", "any", "only /projects/view and the dashboard draw "
                                "these; a document module that knew about them "
                                "would be one that could print a margin")
      for mod in ("pnl", "boq", "ra", "purchase", "proforma", "invoice",
                  "docsheet", "chrome", "project")],

    # ── projtag.py — filing a LOOSE document by hand (28 October 2026) ──────
    # CLIENT_CHANGES.md §0, fifty-eighth block, item 3. `projectview.py`
    # imports it; it imports `pnl.py` (the ONE reader of "which project is
    # this document on"), `pipeline` and `store`, and **no page module at
    # all**. That is the point of it existing: the write, the trail, the
    # candidate rule and every refusal are one definition instead of four, and
    # `purchase.py` and `proforma.py` — both being edited on an unpushed
    # office-PC line — are not touched. The records arrive as the dicts they
    # are, which is `lineimage.py`'s arrangement one register along.
    *[("projtag", mod, "any", "the leaf is handed a RECORD and writes the "
                              "optional project_id that document already "
                              "carries; it knows nothing about the document")
      for mod in ("purchase", "proforma", "workorder", "charge", "invoice",
                  "boq", "ra", "merged_ra", "quotation", "po_draft",
                  "challan", "measurement", "attendance", "payroll",
                  "project", "projectview", "docsheet", "auth", "flask")],
    # …and nothing imports it back. `pnl.py` above all: it is imported BY this
    # leaf, and a reverse arrow would make the P&L depend on the thing that
    # tags documents for it.
    *[(mod, "projtag", "any", "projectview.py is the only importer; a document "
                              "module that knew about hand-tagging would be "
                              "one that could start writing project trails")
      for mod in ("pnl", "purchase", "proforma", "workorder", "charge",
                  "project", "boq", "ra", "dashboard", "chrome")],
    # ── tilist.py, every tax invoice in one list (26 Nov 2026, §0 92nd) ────
    # A top-level READ module: only `app.py` imports it, and the project page
    # and dashboard reach it through their EXTRA_PANELS / EXTRA_CARDS hooks.
    *[(mod, "tilist", "any", "tilist.py is the read module nothing imports; "
                             "a page reaches it only through its panel hook")
      for mod in ("ra", "invoice", "merged_ra", "raboth", "receipt", "boq",
                  "projectview", "project", "dashboard", "chrome", "auth",
                  "pnl", "proforma")],
    # …and it imports no document module that WRITES a tax invoice: it reads
    # the three collections raw (`ra.py` only for its sentinel and the
    # running account).
    *[("tilist", mod, "any", "tilist.py reads STORE raw; it does not reach "
                             "the modules that mint or change a tax invoice")
      for mod in ("invoice", "merged_ra", "raboth", "proforma", "receipt")],
    # ── The BOQ running account (26 Nov 2026, §0 92nd block) ───────────────
    # The arithmetic is in ra.py; receipt.py imports ra.py, never the reverse,
    # and ra.py reads STORE["invoices"] raw (it may not import invoice.py).
    ("ra", "receipt", "any", "the running account reads receipts raw"),
    ("boq", "receipt", "any", "the BOQ links to the receipt pages by url_for"),
]


@pytest.mark.parametrize("module,forbidden,scope,why", FORBIDDEN)
def test_module_does_not_import(module, forbidden, scope, why):
    if not (REPO / f"{module}.py").exists():
        pytest.skip(f"{module}.py does not exist yet")
    found = imports_of(module, top_level_only=(scope == "module"))
    where = " at module level" if scope == "module" else ""
    assert forbidden not in found, (
        f"{module}.py must not import {forbidden}.py{where} — {why}"
    )


# ── The directions that must EXIST ──────────────────────────────────────────
REQUIRED = [
    # ── series.py, the document-number floor (25 September 2026) ───────────
    # Every minter that scans max+1 reads its ordinal through the leaf, which
    # is what makes `/settings`' refusal ("that is at or below the current
    # max, which is N") and the minted number two readings of ONE scan rather
    # than two implementations that can drift apart.
    ("invoice",     "series", "the tax invoice ordinal and its floor"),
    ("ra",          "series", "the RA document number AND the RA tax invoice "
                              "serial — two series, two floors, one leaf"),
    ("merged_ra",   "series", "the merged tax invoice serial"),
    ("proforma",    "series", "the proforma ordinal — the one series with no "
                              "financial year"),
    ("boq",         "series", "the BOQ ordinal. boq.py may not import "
                              "settings.py, which is why this leaf exists"),
    ("measurement", "series", "the measurement sheet ordinal"),
    ("receipt",     "series", "the receipt ordinal"),
    ("purchase",    "series", "the buy-side PO ordinal"),
    ("settings",    "series", "the FORM — the boxes, the current max beside "
                              "each one, and the validator. settings.py owns "
                              "the page; the leaf owns the rule"),
    ("series",      "store",  "STORE['settings'] for the floors, and each "
                              "collection for its own max — read DIRECTLY, "
                              "which is the whole reason it can be a leaf"),

    # ── docnum.py, the manual document number (27 October 2026) ────────
    # The four modules that let a number be typed reach the ONE rule, so the
    # read-only half of the field and the validated half cannot drift apart.
    ("invoice",  "docnum", "the tax invoice's typed number — and the scan "
                           "that sees an RA bill's statutory serial without "
                           "invoice.py importing ra.py"),
    ("proforma", "docnum", "the proforma's typed number"),
    ("purchase", "docnum", "the buy-side PO's typed number, on all three "
                           "create paths and on a DRAFT order's reprice form"),
    ("challan",  "docnum", "the challan's typed number, over its stored "
                           "high-water counter"),
    ("docnum",   "store",  "the three tax-invoice collections, the proformas, "
                           "the purchases, the challans and "
                           "STORE['settings'] — all read DIRECTLY, which is "
                           "the whole reason it can be a leaf"),
    ("docnum",   "pipeline", "esc and json_for_script. ⚠ series.py is refused "
                             "this arrow because it does no formatting at "
                             "all; this leaf RENDERS the field and must "
                             "escape what it interpolates (ABOUT.md §9). "
                             "pipeline.py imports nothing from the app, so "
                             "the edge couples it to nothing"),

    ("boq", "quotation", "the document toolkit — _inr, _fmt_qty, _amount_in_words, "
                         "_meta, VIEW_DOC_STYLES, QUOTATION_STYLES"),
    ("boq", "chrome", "BASE_STYLES and _nav"),
    ("boq", "pipeline",  "esc / parse_money / fy_of / fy_ref"),
    ("boq", "address",   "the customer picker"),
    ("boq", "spec",      "the specification library — what the line picker is built from"),
    ("boq", "demo_data", "the seed table behind ensure_demo_boq()"),
    ("boq", "store",     "the shared STORE dict"),
    ("boq", "branding",  "every company string, colour and image"),

    ("chrome", "db", "_nav() renders the persistence-failure strip, and _nav() is "
                     "the only thing in this app that is on every screen page. "
                     "It moved here from dashboard.py with the strip on "
                     "14 September 2026"),
    ("chrome", "store", "the registry's live counts — `REGISTERS[i].count()` "
                        "reads each collection directly so the rail can draw a "
                        "figure on every page without importing the module that "
                        "owns the register (14 September 2026, the sidebar). "
                        "It was refused until the registry existed"),
    ("dashboard", "chrome", "BASE_STYLES, ICONS and _nav — drawn on the landing "
                            "page, and BASE_STYLES and _nav re-exported for the "
                            "two frozen files and the printed sheet"),
    ("auth", "chrome", "BASE_STYLES and _nav for _shell(), at module level — the "
                       "function-body hatch went with the extraction "
                       "(14 September 2026)"),
    ("approval", "chrome", "BASE_STYLES and _nav for _decision_page(), at module "
                           "level, for the same reason"),

    # 28 Oct 2026 (§0 fifty-eighth block, item 5) — the progress spider's
    # *installation measured* axis. `approved_qty_by_line()` is the SAME
    # answer `ra.overclaims()` caps the installation claim with, so the spoke
    # and the guard cannot disagree about what counts as measured. Acyclic:
    # `measurement.py` does not reach `pnl.py` at import time.
    ("pnl", "measurement", "the approved measured quantity — the same figure "
                           "ra.overclaims() uses as the installation ceiling"),
    ("ra", "boq",      "the schedule a claim is measured against, plus "
                       "_line_id / _item_no / _num — and _line_id is the key a "
                       "claim is matched on"),
    ("ra", "pipeline", "esc / parse_money / fy_of / fy_ref"),
    ("ra", "store",    "the shared STORE dict"),
    ("ra", "branding", "COMPANY_SHORT for the document series"),
    ("ra", "chrome", "BASE_STYLES and _nav — the entry form is a page in the "
                     "app, so it carries the same chrome and the same "
                     "persistence-failure strip as every other page"),
    ("ra", "quotation", "QUOTATION_STYLES and _inr — the form widgets, so the "
                        "RA form IS the BOQ form. Emphatically NOT _tax_lines: "
                        "an RA bill is a claim document, and "
                        "test_ra_record.py asserts that absence at AST level"),

    ("receipt", "ra",        "the bill a payment is against, the revision chain, and "
                             "the balance arithmetic — received_against / outstanding_of "
                             "/ previous_balance, which live in ra.py so that "
                             "create_ra() can snapshot without importing downstream"),
    ("receipt", "boq",       "BOQ_STYLES, so the receipt form is the same form"),
    ("receipt", "quotation", "QUOTATION_STYLES and _inr — the form widgets"),
    ("receipt", "chrome", "BASE_STYLES and _nav"),
    ("receipt", "pipeline",  "esc / parse_money / fy_of / fy_ref"),
    ("receipt", "store",     "the shared STORE dict"),
    ("receipt", "branding",  "COMPANY_SHORT for the document series"),

    ("spec", "chrome", "BASE_STYLES and _nav"),
    ("spec", "pipeline",  "esc"),
    ("spec", "store",     "the shared STORE dict"),
    ("spec", "branding",  "every company string, colour and image"),
    ("spec", "demo_data", "the 56 seeded clauses"),

    ("client", "boq",       "boq_identity, BOQ_STYLES"),
    ("client", "ra",        "bills_of, is_issued, is_cancelled"),
    ("client", "receipt",   "receipts_of_boq"),
    ("client", "quotation", "QUOTATION_STYLES and _inr"),
    ("client", "chrome", "BASE_STYLES and _nav"),
    ("client", "pipeline",  "esc / norm_name"),
    ("client", "store",     "the shared STORE dict"),
    ("client", "branding",  "every company string, colour and image"),

    ("charge", "chrome", "BASE_STYLES and _nav"),
    ("charge", "pipeline",  "esc"),
    ("charge", "store",     "the shared STORE dict"),
    ("charge", "branding",  "every company string, colour and image"),
    ("charge", "quotation", "QUOTATION_STYLES"),

    ("employee", "chrome",    "BASE_STYLES and _nav"),
    ("employee", "dashboard", "rupees — the screen money format lives beside "
                              "the dashboard's own helpers, not in the chrome"),
    ("employee", "pipeline",  "esc and parse_money"),
    ("employee", "store",     "the shared STORE dict"),
    ("employee", "branding",  "every company string, colour and image"),
    ("employee", "quotation", "QUOTATION_STYLES"),
    ("employee", "address",   "the SITE picker over the shared address book "
                              "(30 August 2026). `site` was free text on this "
                              "record and on an attendance marking, which is "
                              "why the live data spells one place more than "
                              "one way. `po_draft.py` and `challan.py` already "
                              "reach the same book the same way, and "
                              "`attendance.py` reads the picker THROUGH this "
                              "module rather than importing the book twice — "
                              "one arrow, one definition, so the two forms "
                              "cannot describe one field differently"),

    # ── The shared document sheet, and everything that renders through it ────
    ("docsheet", "quotation", "VIEW_DOC_STYLES and the document's own money "
                              "formatters. quotation.py is frozen against EDITS "
                              "(INTRODUCTION.md §7), not against being depended "
                              "on — boq, ra and purchase all import it already"),
    ("docsheet", "dashboard", "BASE_STYLES, the first sheet in the stack — read "
                              "through dashboard.py's re-export and NOT from "
                              "chrome.py, because the printed sheet may not "
                              "depend on the shell (FORBIDDEN above)"),
    ("docsheet", "pipeline",  "esc, and PIPELINE_STYLES for the stack"),
    ("docsheet", "branding",  "the company identity the letterhead is built from"),

    ("invoice",  "docsheet", "the letterhead, party block, table shell, totals "
                             "rows and signature — one copy, not four"),
    ("proforma", "docsheet", "the same sheet, plus the bank block it used to own"),
    ("purchase", "docsheet", "the same sheet. The buy side shares the CHROME "
                             "with the sell side and nothing else — no tax "
                             "arithmetic and no business logic cross this arrow"),
    ("ra",       "docsheet", "the same sheet again, and THIS is the arrow that "
                             "lets the RA bill carry the tax invoice's "
                             "letterhead without ra.py importing invoice.py"),

    ("po_draft", "docsheet", "the same sheet as the buy-side PO — separate "
                             "behaviour, shared appearance"),
    ("po_draft", "boq",      "superseded_ids, _line_id, _item_no, _num, _fmt_qty "
                             "— and _line_id is the key a picked line is matched on"),
    ("po_draft", "settings", "the ONE running number series, editable at /settings. "
                             "settings.py owns it and imports nothing back"),
    ("po_draft", "address",  "the vendor picker over the shared address book"),
    ("po_draft", "chrome", "BASE_STYLES and _nav"),
    ("po_draft", "pipeline",  "esc"),
    ("po_draft", "store",     "the shared STORE dict"),
    ("po_draft", "branding",  "every company string, colour and image"),

    ("boqpick", "boq",      "_line_id / _item_no / _num / _fmt_qty / "
                            "_json_for_script / MAX_LINES — and _line_id is the "
                            "key a picked line is matched on"),
    ("boqpick", "pipeline", "esc"),

    ("po_draft", "boqpick", "the line picker, extracted at the SECOND consumer "
                            "rather than the fourth. `/po/create` is pinned "
                            "byte-for-byte across that move in "
                            "tests/test_print_golden.py"),

    # ── The buy side's own arrows up the BOQ chain (Pass C) ─────────────────
    ("purchase", "boq",     "superseded_ids — a superseded schedule is refused at "
                            "the route, not merely unlinked — plus _line_id, "
                            "_item_no, _num, _fmt_qty and MAX_LINES"),
    ("purchase", "boqpick", "the line picker, at its THIRD consumer. It was "
                            "extracted so this grid would not be written a third "
                            "time, and importing it is what makes that true"),

    ("challan", "boqpick",  "the same grid — the challan is the second consumer "
                            "the extraction was made for"),
    ("challan", "docsheet", "the same A4 sheet as every other document that "
                            "prints, and THIS is the arrow that lets the challan "
                            "carry the tax invoice's letterhead without importing "
                            "invoice.py — or quotation.py, which is on its own "
                            "prohibited list"),
    ("challan", "boq",      "superseded_ids, _line_id, _item_no, _fmt_qty and "
                            "_ancestor_ids — the revision chain the cumulative "
                            "dispatched quantity is summed across"),
    ("challan", "settings", "the ONE running number series, editable at /settings. "
                            "settings.py owns it and imports nothing back"),
    ("challan", "address",  "the consignee prefill over the shared address book"),
    ("challan", "chrome", "BASE_STYLES and _nav"),
    ("challan", "pipeline",  "esc and gstin_state_label — the seller's State is "
                             "DERIVED from the GSTIN, never stored beside it"),
    ("challan", "store",     "the shared STORE dict"),
    ("challan", "branding",  "every company string, colour and image"),

    # ── The measurement sheet (CC-2 C2, 29 August 2026) ──────────────────
    #
    # ⚠ **`ra -> measurement` is the arrow CC-2 states in its own words** —
    #   "approved measurements become the source of installation quantity on
    #   RA-Installation". It is the ONLY arrow into this module from a document
    #   module, and `measurement.py` imports none of them back.
    ("ra", "measurement", "approved_qty_by_line() and has_approved_measurement() "
                          "— the installation ceiling and C1's ordering guard. "
                          "This is CC-2 C2's own sentence in code and the reason "
                          "measurement.py may never import ra.py"),
    ("measurement", "boq",      "superseded_ids, _line_id, _item_no, _fmt_qty and "
                                "_ancestor_ids — the revision chain the "
                                "cumulative measured quantity is summed across"),
    ("measurement", "boqpick",  "the same grid, at its FOURTH consumer. It was "
                                "extracted so this would not be written a fourth "
                                "time, and importing it is what makes that true"),
    ("measurement", "docsheet", "the same A4 sheet as every other document that "
                                "prints — NOTHING new was drawn for this "
                                "document, which is what CC-2's silence on its "
                                "appearance required"),
    ("measurement", "approval", "the ladder (B6). measurement.py is the fifth "
                                "entry in approval.DOCUMENTS and calls "
                                "can_print / can_modify / panel like the other "
                                "four"),
    ("measurement", "chrome", "BASE_STYLES and _nav"),
    ("measurement", "pipeline",  "esc, fy_of, fy_ref and gstin_state_label — the "
                                 "seller's State is DERIVED from the GSTIN, "
                                 "never stored beside it"),
    ("measurement", "store",     "the shared STORE dict"),
    ("measurement", "branding",  "every company string, colour and image"),

    # ── project.py is a LEAF (Pass A) ────────────────────────────────────
    ("project", "chrome", "BASE_STYLES and _nav"),
    ("project", "pipeline",  "esc / norm_name"),
    ("project", "store",     "the shared STORE dict"),
    ("project", "branding",  "every company string, colour and image"),
    ("project", "address",   "the SITE picker over the shared address book "
                             "(30 August 2026, fourth pass). `site_address` was "
                             "free text on this record, which is why the live "
                             "data spells one place two ways — and a project's "
                             "site is a JOIN KEY, which free text cannot be. "
                             "⚠ `SITE_TYPES` is read from address.py and never "
                             "redefined here: two pickers that can disagree "
                             "about what counts as a site is the defect, and "
                             "employee.py reads the same tuple from the same "
                             "place. address.py does NOT import back — it reads "
                             "STORE['projects'] directly, the one-way trick"),

    ("projectview", "project", "site_drift() — where the label snapshot and the "
                               "live address have come apart. The drift belongs "
                               "to the module that WRITES both copies, for the "
                               "reason party_drift() lives in ra.py; a second "
                               "copy of the resolve-a-label rule here is the "
                               "SITE_TYPES defect one level up"),

    # ── ⚠ THE ONE ARROW INTO attendance.py, and it did not exist until the
    #    FIFTH override block of 30 August 2026 ────────────────────────────
    ("projectview", "attendance", "marking_cells() and markings_at_site(), for "
                                  "the Site Labour section. ⚠ NOTHING imported "
                                  "attendance.py until 30 August 2026 and this "
                                  "is still the ONLY module that may — "
                                  "test_attendance.py holds it as an ALLOWLIST "
                                  "OF ONE rather than a blacklist. The arrow "
                                  "belongs to projectview.py rather than "
                                  "project.py because the module that RENDERS "
                                  "the section owns it, exactly as the arrow to "
                                  "ra.py for revision_chain() does; putting it "
                                  "on project.py would pull employee.py and "
                                  "settings.py into the import graph of every "
                                  "future reader of the project entity, for a "
                                  "section project.py does not draw. ⚠ What "
                                  "crosses is RENDERED CELLS, never the "
                                  "arithmetic: C6 is BLOCKED on CC-2's Open "
                                  "question 4, and a second module able to "
                                  "compute a wage is a second place the OT "
                                  "multiplier could be hardcoded"),
    ("projectview", "settings", "ot_multiplier(), passed straight through to "
                                "attendance.marking_cells(). ⚠ Read here rather "
                                "than inside attendance.py because CC-2 requires "
                                "the multiplier to be a SETTING and ot_amount() "
                                "takes it as an argument for that reason — this "
                                "page fetches it the same way /attendance/ does "
                                "and performs no arithmetic of its own"),

    # ── auth.py — the whole of what it may reach for (Phase 3B) ──────────
    ("auth", "store",    "the shared STORE dict — users and roles are two "
                         "collections in it, like every other record"),
    ("auth", "pipeline", "esc. pipeline.py imports nothing from the app, which "
                         "is what makes it safe from the bottom of the graph"),
    ("auth", "branding", "the logo and company name on the login page"),

    ("specpick", "store",    "STORE['specs'] — the library a pick is re-read from at POST"),
    ("specpick", "pipeline", "esc and json_for_script — the embed goes through the "
                             "shared helper, never a bare json.dumps (ABOUT.md §7.9e)"),

    ("purchase", "buypick",  "the item rows' Specification library and BOQ items "
                             "(31 Oct 2026) — the library without a purchase → spec edge"),
    ("buypick",  "store",    "STORE['specs'] and STORE['boqs'] — a pick is re-read "
                             "from them at POST"),
    ("buypick",  "pipeline", "esc — every option's text is escaped at the site"),

    ("boqimport", "sheetimport", "the reader — bytes in, plain dicts out"),
    ("boqimport", "boq",         "create_boq(imported=…), MAX_LINES and MAX_JSON_BYTES: "
                                 "the prefilled form IS the ordinary one"),

    # Import from Excel on every other document (18 Oct 2026). The reader and
    # the schema functions, the BOQ importer's upload reader / stylesheet /
    # legend, and each document's own create seam — the prefilled page IS the
    # document's create view, so nothing in docimport.py writes a document.
    ("docimport", "sheetimport", "the reader and the schema functions"),
    ("docimport", "boqimport",   "_read_upload(), IMPORT_STYLES, legend_html(), "
                                 "num_text(): one upload path and one legend"),
    *[("docimport", mod, "the create seam the prefilled form is rendered through")
      for mod in ("purchase", "quotation", "measurement", "challan", "po_draft", "ra")],
    *[("docimport", mod, "the register's own _validate() and create_record()")
      for mod in ("address", "spec", "employee")],

    ("address", "gst_lookup", "the GSTIN check, the portal lookup and the one "
                              "pattern the form, the save and the lookup share"),

    # 4 Oct 2026 — the two readers of the one billed predicate.
    ("ra",      "dcbill", "billed_by() / billing_index(): a billed challan is "
                          "left out of the /ra/create picker and refused on the "
                          "POST, and SOURCE_KEY is the key create_ra() writes"),
    ("challan", "dcbill", "billed_by() / billing_index(): the Billed in mark on "
                          "/dc/view and the register, without importing ra.py"),

    # 5 Oct 2026 — work orders.
    ("workorder",   "sheetimport", "the Excel reader the BOQ importer uses (ruling D)"),
    ("workorder",   "docsheet",    "the purchase order's printed sheet (ruling B) and "
                                   "the RA bill's LIFECYCLE_CSS overprint (ruling E)"),
    ("workorder",   "settings",    "the work-order series — its own settings record "
                                   "(ruling F)"),
    ("projectview", "workorder",   "project_panel_html(): the Work Orders panel, "
                                   "rendered cells and no arithmetic (ruling H)"),
    # 5 Oct 2026, fix pass — the two users of the one staging mechanism.
    ("boqimport", "importstage", "purge / own / cap_per_user: the BOQ importer's own "
                                 "staging, moved into the leaf and called from here"),
    # 6 Oct 2026 — the forty-fourth block.
    ("boqimport", "address",     "is_active(): the account name the sheet gives is "
                                 "matched to an ACTIVE address-book entry (R4) by the "
                                 "book's own predicate, not a second copy of it"),
    ("projectview", "boq",       "lines_without_cost(): the BOQ panel says \"cost not "
                                 "recorded on N lines\" by the one rule (R3) — no "
                                 "arithmetic across panels"),
    ("workorder", "importstage", "the work-order import stages through the SAME "
                                 "mechanism, in its own wo_imports collection"),
    # 8 Oct 2026 — C6, the project profit and loss (the §0 forty-seventh block).
    ("pnl", "boq",        "net_rate(), amount_of(), round_half_up(), typed_num() "
                          "and the three line counts — the plan is priced by "
                          "the BOQ's own helpers, never a second copy"),
    ("pnl", "ra",         "latest_revision() for the TIP, status_of() for what "
                          "is billed, and the receipts arithmetic for the cash"),
    ("pnl", "merged_ra",  "live_merge_of(): the merged RA is a NOTE, never money"),
    ("pnl", "purchase",   "PO_STATUSES / DEFAULT_STATUS — which orders are "
                          "committed — and charges_of() / charge_totals()"),
    ("pnl", "workorder",  "status_of() and totals_of(): a work order is its OWN "
                          "cost row (ABOUT.md §7 gap 55)"),
    ("pnl", "attendance", "labour_cost_of(), markings_for_project(), "
                          "markings_on_no_project() — the wage is attendance.py's "
                          "own arithmetic, the second permitted importer"),
    ("pnl", "quotation",  "_inr, for the register's one sentence"),
    ("projectview", "pnl", "project_pnl(): the Profit & Loss panel renders the "
                           "dict and computes nothing"),
    ("project", "pnl",    "untagged_cost() and register_line_html(), inside "
                          "_untagged_line() only"),
    # 21 Oct 2026 — the four users of the one picture store.
    *[(mod, "lineimage", "the Image column, the Pictures page and the one "
                         "content-addressed store every document shares")
      for mod in ("proforma", "purchase", "po_draft", "spec")],

    # 29 Oct 2026 — the eight users of the ONE HSN rule (§0 fifty-ninth block,
    # A1). Listed so a ninth document that grows an HSN box has to reach the
    # same predicate rather than writing a second one, which is the whole
    # point of the leaf. `purchase.py` is on the list because `1fdc09e`'s
    # `hsn_editable()` now delegates to it.
    # 29 Oct 2026 — the five form modules that offer the shared unit list
    # (§0 fifty-ninth block, B3). ⚠ `boq.py` is on the list and is the reason
    # the leaf exists: it may not import `settings.py`.
    *[(mod, "units", "the shared unit dropdown — one list, so two forms "
                     "cannot offer different units for the same line")
      for mod in ("boq", "spec", "purchase", "po_draft", "workorder",
                  "settings")],
    ("units", "store", "STORE['settings'] for the custom list — read DIRECTLY, "
                       "which is the whole reason it can be a leaf"),
    ("units", "pipeline", "esc and norm_name: the label match is "
                          "casefold-and-collapse and nothing wider"),

    *[(mod, "hsnfill", "the fill-blanks-only predicate, the printed dash and "
                       "the screen-only missing-code note — one rule, read by "
                       "the form and by the refusal")
      for mod in ("boq", "proforma", "invoice", "ra", "merged_ra", "purchase")],

    # 22 Oct 2026 — the proforma and the tax invoice raised FROM a BOQ
    # (CLIENT_CHANGES.md §0, fifty-first block). purchase.py's arrows up the
    # chain (§2f), for its reason: a module owns the shape it writes, so the
    # PI and the TI stay in their own series. The REVERSE arrows stay
    # forbidden above — `boq ↛ proforma`, `boq ↛ invoice`, `boqpick ↛ either`.
    ("proforma", "boq",     "superseded_ids — a superseded schedule is refused "
                            "at the route — plus header_of, _line_id, _item_no "
                            "and MAX_LINES: the PI is raised from the schedule"),
    ("proforma", "boqpick", "the line picker, at its FOURTH consumer; the tax "
                            "invoice reaches it through proforma.boq_grid()"),
    ("invoice",  "boq",     "superseded_ids, for the same route-level refusal"),
    ("invoice",  "boqpick", "picked_lines(): the ticked rows off the POST"),
]


def test_db_imports_nothing_from_the_app():
    """
    What makes `chrome.py -> db.py` safe (and `dashboard.py -> db.py` before it).

    chrome.py sits at the bottom of the graph and is imported BY every other
    module, so anything it imports must import nothing of ours. db.py qualifies
    — pymysql, dotenv and the standard library — and it has to keep qualifying,
    because the persistence strip in `_nav()` is on every screen page in the app.
    """
    ours = {m.stem for m in REPO.glob("*.py")} - {"db"}
    assert imports_of("db") & ours == set()


def test_dcbill_imports_only_the_store():
    """
    The billed predicate's leaf, held as a WHITELIST (4 October 2026).

    `series.py`'s standard: `store` and nothing else of ours. A blacklist has
    to be remembered when a module is added; this catches the import nobody
    thought of — and the moment the leaf reaches `ra.py` or `challan.py`, the
    two modules it exists to keep apart are coupled through it.
    """
    ours = {m.stem for m in REPO.glob("*.py")} - {"dcbill"}
    assert imports_of("dcbill") & ours == {"store"}
    assert "flask" not in imports_of("dcbill")


def test_importstage_imports_only_the_store():
    """
    The staging leaf (5 October 2026, fix 1) — a WHITELIST, `dcbill.py`'s
    test: of this application's own modules it may import `store` and nothing
    else, so neither importer can reach the other through it.
    """
    ours = {m.stem for m in REPO.glob("*.py")} - {"importstage"}
    assert imports_of("importstage") & ours == {"store"}
    assert "flask" not in imports_of("importstage")


def test_measurement_reaches_auth_only_inside_its_raise_ra_button():
    """
    The narrowed `measurement -> auth` row's other half (4 October 2026).

    The FORBIDDEN row now refuses a module-level import only, so this pins the
    function-body hatch to the ONE function that needs it — `_raise_ra_btn()`,
    which asks `auth.can_reach("ra.create_ra")` before drawing *Raise RA
    (Installation)*. A second function importing `auth` here is a widening
    nobody decided, and this goes red naming it.
    """
    tree = ast.parse((REPO / "measurement.py").read_text(encoding="utf8"))
    hosts = set()
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                     else [node.module or ""])
            assert not any(n.split(".")[0] == "auth" for n in names), (
                "measurement.py imports auth at MODULE level")
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for sub in ast.walk(node):
                if isinstance(sub, ast.Import) and any(
                        a.name.split(".")[0] == "auth" for a in sub.names):
                    hosts.add(node.name)
                if (isinstance(sub, ast.ImportFrom) and sub.module
                        and sub.module.split(".")[0] == "auth"):
                    hosts.add(node.name)
    # ⚠ **EXTENDED 31 October 2026** (CLIENT_CHANGES.md §0 sixty-fourth block,
    #   Part 3 — the measurement sheet's number typed by hand, forward only):
    #   two more NAMED hosts, `_may_set_number()` (asks `docnum.override`, the
    #   question every other numbered module asks the same way) and
    #   `_actor_id()` (the id on the override trail). Still an EXACT set; a
    #   fourth host still fails. The assertion it replaces, verbatim:
    #
    #       assert hosts == {"_raise_ra_btn"}, (
    #           f"measurement.py reaches auth from {sorted(hosts)}; the one permitted "
    #           f"host is _raise_ra_btn()")
    assert hosts == {"_raise_ra_btn", "_may_set_number", "_actor_id"}, (
        f"measurement.py reaches auth from {sorted(hosts)}; the permitted "
        f"hosts are _raise_ra_btn(), _may_set_number() and _actor_id()")


def test_demo_data_imports_nothing_at_all():
    """
    The strongest form of the rule, and the reason the seed data was pulled out
    of `spec.py` and `boq.py`: a module that imports nothing can be imported by
    anything, so it sits at the bottom of the graph beside `pipeline.py` and
    `branding.py` and can never be the cause of a cycle.
    """
    assert imports_of("demo_data") == set()


def test_po_parts_imports_nothing_at_all():
    """
    `po_parts.py` is the second module held to `demo_data.py`'s standard, and
    for the same reason: it is a **data table**, not a component.

    It holds the seeded prefill list for extra purchase-order lines — every
    figure in it an assumed placeholder — and `purchase.py` reads it. Keeping it
    at the very bottom of the graph is what makes that arrow free: a table that
    imports nothing can never be half of a cycle, whoever picks it up next.

    ⚠ It is deliberately NOT a collection in `STORE` and NOT persisted by
      `db.py`, so it must not reach for either. The 29 August 2026 override
      block records that decision: this is a typeahead prefill, not a parts
      master, and a module that imported `store` would be the first step
      towards becoming one.
    """
    assert imports_of("po_parts") == set()


def test_itemfind_imports_nothing_at_all():
    """
    `itemfind.py` (1 December 2026, CLIENT_CHANGES.md §0 ninety-fourth block)
    is the type-to-search every item dropdown is enhanced by: its stylesheet
    and script as plain strings, spliced into the create / edit forms by
    eight modules — `boq`, `boqpick`, `docimport`, `extraitems`, `lineedit`,
    `po_draft`, `purchase` and `specpick`. A module that many import
    must sit at the very bottom of the graph, so it is held to `demo_data.py`'s
    standard (`formdraft.py`'s arrangement): it imports NOTHING, not even the
    standard library, and can never be half of a cycle.
    """
    assert imports_of("itemfind") == set()
    # ...and it is a FORM component: nothing that prints reaches for it.
    for mod in ("docsheet", "pricesummary", "branding", "chrome"):
        assert "itemfind" not in imports_of(mod), f"{mod}.py imports the form component"


def test_buypick_is_a_leaf():
    """
    The purchase order's item picker (31 October 2026), held as a WHITELIST:
    `store` and `pipeline` at module level and nothing else of ours; `spec`
    (the seeder) and `boq` (the parent rule, the revision set, the net rate,
    the make in a remark) inside function bodies only.
    """
    ours = {m.stem for m in REPO.glob("*.py")} - {"buypick"}
    assert imports_of("buypick", top_level_only=True) & ours == {"pipeline", "store"}
    assert imports_of("buypick") & ours == {"pipeline", "store", "spec", "boq"}


def test_lineimage_is_a_leaf():
    """
    Pictures beside a document line (21 October 2026), held as a WHITELIST.

    At module level it reaches `photo` (the shared validation), `pipeline`
    (`esc`) and `store` (the library default reads `STORE["specs"]`) and
    nothing else of ours; `attachment` only inside `root()`, and Pillow only
    inside `save()`, so a server without Pillow still boots and says so.
    """
    ours = {m.stem for m in REPO.glob("*.py")} - {"lineimage"}
    assert imports_of("lineimage", top_level_only=True) & ours == {"photo", "pipeline", "store"}
    assert imports_of("lineimage") & ours == {"photo", "pipeline", "store", "attachment"}
    # ⚠ Unchanged by B2 (29 October 2026): the named-picture library reads
    #   `STORE["line_image_library"]` and `STORE["specs"]` DIRECTLY, which is
    #   the one-way trick this leaf has always used — it did not grow an
    #   import of `spec.py` to find a clause's code.
    assert "spec" not in imports_of("lineimage")
    assert "PIL" not in imports_of("lineimage", top_level_only=True)
    assert "flask" not in imports_of("lineimage")


def test_units_is_a_leaf():
    """
    The unit list and its GST UQC (29 October 2026), held as a WHITELIST.

    It reaches `pipeline` (`esc`, `norm_name`) and `store` and **nothing else
    of ours**, at any level. ⚠ **`settings` is the forbidden arrow and the
    reason the leaf exists**: `boq.py` may not import `settings.py`, and the
    BOQ's line editor is the most important form the dropdown has to reach.
    `series.py`'s constraint, one list along.
    """
    ours = {m.stem for m in REPO.glob("*.py")} - {"units"}
    assert imports_of("units", top_level_only=True) & ours == {"pipeline", "store"}
    assert imports_of("units") & ours == {"pipeline", "store"}
    assert "flask" not in imports_of("units")
    assert "settings" not in imports_of("units")
    assert "branding" not in imports_of("units")


def test_hsnfill_is_a_leaf():
    """
    The ONE HSN rule (29 October 2026), held as a WHITELIST.

    It reaches `pipeline` (`esc`) and **nothing else of ours**, at any level —
    no in-function escape hatch either, which `lineimage.py` needs for
    `attachment` and this does not.

    ⚠ **It does not import `store`**, and that is the sharper half: it reads
      no collection at all. Every record it writes to is handed to it by the
      route that owns it. A leaf that could reach `STORE` could learn which
      document it was on, and the rule would start acquiring per-document
      exceptions.
    """
    ours = {m.stem for m in REPO.glob("*.py")} - {"hsnfill"}
    assert imports_of("hsnfill", top_level_only=True) & ours == {"pipeline"}
    assert imports_of("hsnfill") & ours == {"pipeline"}
    assert "flask" not in imports_of("hsnfill")
    assert "branding" not in imports_of("hsnfill")


def test_the_hsn_rule_is_written_down_exactly_once():
    """
    ⚠ The one thing A1 must NOT have done is leave a second copy of the rule
    behind. Swept over the source of every module that has an HSN box: the
    status literal that decides "is this a draft" may appear, but the
    *predicate* — blank-or-draft — may live only in the leaf.
    """
    import ast
    leaf = (REPO / "hsnfill.py").read_text(encoding="utf8")
    assert leaf.count("def editable(") == 1
    for mod in ("boq", "proforma", "invoice", "ra", "merged_ra", "purchase",
                "po_draft", "spec"):
        src = (REPO / f"{mod}.py").read_text(encoding="utf8")
        # Strip docstrings and comments before looking, so a quoted copy of the
        # old body in a "what this replaced" note does not read as live code.
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                                 ast.ClassDef, ast.Module)):
                doc = ast.get_docstring(node, clean=False)
                if doc:
                    src = src.replace(doc, "")
        code = "\n".join(l.split("#", 1)[0] for l in src.split("\n"))
        assert "def editable(" not in code, f"{mod}.py carries a second predicate"


def test_photo_imports_nothing_from_the_app():
    """
    `photo.py` (26 September 2026) encodes and validates profile photos. Both
    `auth.py` and `chrome.py` import it at module level, so it must sit at the
    bottom of the graph: standard library and Pillow only. Pillow is imported
    inside `encode()`, so a server without it still boots and says so.
    """
    stdlib = {"base64", "datetime", "io", "os", "re", "warnings", "PIL"}
    assert imports_of("photo") <= stdlib, imports_of("photo") - stdlib
    assert "PIL" not in imports_of("photo", top_level_only=True)


def test_sheetimport_imports_nothing_from_the_app():
    """
    `sheetimport.py` (Import BOQ from Excel, 29 September 2026) is a LEAF: it
    is handed bytes and returns plain dicts, and it must not reach for a
    record, a route or a page. The standard library at module level, and the
    two readers inside functions only — `photo.py`'s arrangement for Pillow,
    so a server without them still boots.
    """
    ours = {m.stem for m in REPO.glob("*.py")} - {"sheetimport"}
    assert imports_of("sheetimport") & ours == set(), imports_of("sheetimport") & ours
    stdlib = {"datetime", "hashlib", "io", "json", "math", "re", "zipfile"}
    assert imports_of("sheetimport", top_level_only=True) <= stdlib, (
        imports_of("sheetimport", top_level_only=True) - stdlib)
    assert {"openpyxl", "xlrd"} <= imports_of("sheetimport")


def test_gst_lookup_reaches_only_the_store_and_pipeline():
    """
    `gst_lookup.py` (GSTIN auto-fill, 29 September 2026) is a LEAF: `store`
    for the cache, `pipeline` for the State table — and otherwise the standard
    library. Its network access is `urllib`, so it adds no dependency, and
    `tests/test_gst_lookup.py` holds that no other module opens a connection.
    """
    ours = {m.stem for m in REPO.glob("*.py")} - {"gst_lookup"}
    assert imports_of("gst_lookup") & ours == {"store", "pipeline"}
    # `imports_of()` reports the top-level package: `http` is http.cookiejar,
    # `urllib` is urllib.request / .error / .parse.
    stdlib = {"http", "json", "os", "random", "re", "secrets", "threading",
              "time", "urllib", "datetime", "pipeline", "store"}
    assert imports_of("gst_lookup") <= stdlib, imports_of("gst_lookup") - stdlib


def test_only_sheetimport_reads_a_workbook():
    """
    The runtime half of `tests/test_fixtures.py`'s old contract. Until
    29 September 2026 NO module of the app imported openpyxl; from then on
    exactly one does, and it is the leaf above. A second module reaching for a
    workbook reader would be a second parser to keep in step.
    """
    readers = {"openpyxl", "xlrd", "defusedxml"}
    offenders = sorted(m.stem for m in REPO.glob("*.py")
                       if m.stem != "sheetimport" and imports_of(m.stem) & readers)
    assert offenders == [], offenders


def test_the_seeded_part_list_is_a_prefill_and_not_a_collection():
    """
    The shape of `po_parts.py`, asserted rather than trusted to a comment.

    `purchase.py` may read the table; nothing may write it, and it must never
    acquire the machinery of a record — no `STORE` key, no blueprint, no route.
    The client asked for free-text lines and the owner chose free text; a parts
    master is the thing this was explicitly decided against, and it would arrive
    one import at a time.
    """
    src = (REPO / "po_parts.py").read_text(encoding="utf8")
    tree = ast.parse(src)

    # No route surface. Checked on the parsed source rather than on the text,
    # so that the docstring saying "this is not a page" cannot fail the test
    # that proves it.
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    names |= {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert "Blueprint" not in names, "a prefill table must not become a page"
    assert "route" not in names, "a prefill table must not grow a route"

    # No collection. `STORE` may be *named* in the prose — it says the table is
    # deliberately not one — but it must never be reached for in code.
    assert "STORE" not in names, "a prefill table must not become a collection"

    assert "po_parts" in imports_of("purchase"), \
        "purchase.py reads the seeded prefill list"


def test_auth_imports_nothing_that_prints():
    """
    The direction that lets **every** module import `auth.py`.

    Access control is needed at the bottom of the graph — `dashboard.py` asks it
    whether to draw the Access card, and `dashboard.py` is imported by
    everything. So `auth.py` has to be safe to import from anywhere, and that is
    only true while its own module-level imports stay inside the set that is
    already safe from there: the three bottom modules plus the standard library
    and Werkzeug.

    Stated as a whitelist rather than a blacklist on purpose. A new prohibition
    has to be remembered; a whitelist catches the import nobody thought of.
    """
    # `chrome` joined the three on 14 September 2026: the app shell is a leaf
    # that reaches `auth` only inside a function body, so importing it here is
    # safe from the bottom of the graph — and it replaced the function-body
    # import of `dashboard` that `_shell()` carried for the same chrome.
    #
    # `photo` joined on 26 September 2026: it imports nothing from the app at
    # all (test_photo_imports_nothing_from_the_app), so it is as safe from the
    # bottom of the graph as the standard library.
    allowed = {"branding", "pipeline", "store", "chrome", "photo"}
    ours = {m.stem for m in REPO.glob("*.py")} - {"auth"}
    reached = imports_of("auth", top_level_only=True) & ours
    assert reached <= allowed, (
        f"auth.py imports {sorted(reached - allowed)} at module level. Every "
        f"module in this app may import auth.py, so anything it reaches for is "
        f"reached by all of them — and anything that prints would be a cycle "
        f"through dashboard.py. Use a function-body import, as _nav_links() does.")


def test_dashboard_asks_auth_before_drawing_the_access_card():
    """
    The other half: `dashboard.py` really does import `auth.py`.

    The Users & Access card is the only way to reach user administration without
    typing a URL, and it is drawn only for a holder of `admin.users`. If this
    arrow ever went away the card would either vanish or, worse, show for
    everybody — CLIENT_CHANGES-2.md is explicit that shipping a feature without
    its entry point is a mistake this repo has already made once.
    """
    assert "auth" in imports_of("dashboard"), (
        "dashboard.py no longer imports auth.py, so the module strip cannot ask "
        "who is signed in")


@pytest.mark.parametrize("module,required,why", REQUIRED)
def test_module_imports(module, required, why):
    assert required in imports_of(module), (
        f"{module}.py is expected to import {required}.py for {why}"
    )


def test_boq_reads_ra_bills_without_importing_ra():
    """
    The one-way trick, verified on both halves.

    `quotation.py` links to proformas with `url_for` and reads
    `STORE["proformas"]` directly, which is what keeps that arrow one-way.
    `boq.py` does the same for RA bills, and the test checks both that the
    read is there and that the import is not.
    """
    src = (REPO / "boq.py").read_text(encoding="utf8")
    assert "ra_bills" in src, "boq.py should read STORE['ra_bills'] directly"
    assert 'url_for("ra.' in src, "boq.py should link to RA bills with url_for"
    assert "ra" not in imports_of("boq")


def test_ra_reads_receipts_without_importing_receipt():
    """
    The one-way trick, one link further down again — now five times over.

    `ra.view_ra()` renders a receipts panel and offers "Record a payment", so it
    needs both the data and the link. It takes the data straight out of
    `STORE["receipts"]` and builds the link with `url_for`, which is what lets
    `receipt.py` import `ra.py` rather than the reverse.

    That direction is not a preference. `create_ra()` has to freeze the carried
    balance at the moment a bill is saved, so the arithmetic has to sit upstream
    of the module that records the payments.
    """
    src = (REPO / "ra.py").read_text(encoding="utf8")
    assert "receipts" in src, "ra.py should read STORE['receipts'] directly"
    assert 'url_for("receipt.' in src, "ra.py should link to receipts with url_for"
    assert "receipt" not in imports_of("ra")


def test_boq_reads_challans_without_importing_challan():
    """
    The one-way trick, used a sixth time.

    `/boq/view`'s action bar offers **+ Delivery Challan** on the tip of a
    revision chain, built with `url_for` exactly as the RA links and the draft
    PO link beside it are. `boq.py` may never import a module that imports it.
    """
    src = (REPO / "boq.py").read_text(encoding="utf8")
    assert 'url_for("challan.' in src, "boq.py should link to challans with url_for"
    assert "challan" not in imports_of("boq")


def test_the_two_consumers_of_the_picker_do_not_know_about_each_other():
    """
    What the extraction is *for*, asserted directly.

    `po_draft.py` and `challan.py` render the same grid. The point of lifting
    it into a leaf is that neither has to know the other exists — if either
    imported the other, the shared component would be a shared component in
    name and a dependency in fact.
    """
    assert "challan" not in imports_of("po_draft")
    assert "po_draft" not in imports_of("challan")
    for mod in ("po_draft", "challan"):
        assert "boqpick" in imports_of(mod), f"{mod}.py no longer uses the leaf"


def test_the_picker_owns_the_grid_the_two_documents_share():
    """
    Where the functions live is what makes the import direction possible, so it
    is asserted rather than left to convention — `test_the_balance_arithmetic_
    lives_upstream_in_ra`'s argument, one module over. Moving any of these back
    into a consumer forces the other to import it.
    """
    import boqpick

    for name in ("families", "line_ids", "rows_html", "grid_html", "js",
                 "picked_lines", "PICKER_CSS"):
        assert hasattr(boqpick, name), (
            f"boqpick.{name} moved — both consumers depend on it being here")


def test_the_draft_and_the_real_po_link_without_importing_each_other():
    """
    The one-way trick, used a seventh time — and this one runs in **both**
    directions at once, which is what makes it worth its own test.

    `/purchase/from-draft/<id>` reads a draft PO out of `STORE["purchase_orders"]`
    and writes `converted_po_ids` back onto it. `/po/view` and `/po/` read that
    list and link to `/purchase/view/<id>`. Neither module imports the other, and
    neither may: they are sibling document modules with different record shapes,
    different number series and — the client constraint that created the split in
    the first place — different rules about GST.

    The route lives in `purchase.py` rather than `po_draft.py` because it writes
    a `purchases` record, and a module owns the shape it writes.
    """
    assert "po_draft" not in imports_of("purchase")
    assert "purchase" not in imports_of("po_draft")

    pur = (REPO / "purchase.py").read_text(encoding="utf8")
    assert "purchase_orders" in pur, (
        "purchase.py should read STORE['purchase_orders'] directly")
    assert 'url_for("po_draft.' in pur, (
        "purchase.py should link back to the draft with url_for")

    draft = (REPO / "po_draft.py").read_text(encoding="utf8")
    assert "converted_po_ids" in draft, (
        "po_draft.py should read the converted_po_ids purchase.py writes")
    assert 'url_for("purchase.' in draft, (
        "po_draft.py should link to the real PO with url_for")


def test_the_project_is_reached_through_the_store_and_url_for():
    """
    `project.py` is a **permitted** import for `purchase.py` and is deliberately
    not taken: the project link is one id, one name and one `url_for`, and
    nothing in `project.py`'s API is needed to carry them.

    The direction that is not optional is the reverse — `project.py` is a leaf
    and may never import `purchase.py`, which the FORBIDDEN table above already
    asserts. This is the half that says why the arrow is absent rather than
    leaving a reader to guess it was forgotten.
    """
    pur = (REPO / "purchase.py").read_text(encoding="utf8")
    assert '"projects"' in pur, "purchase.py should read STORE['projects'] directly"
    assert 'url_for("projectview.' in pur, (
        "purchase.py should link to the project's page with url_for")
    assert "purchase" not in imports_of("project")


def test_the_picker_is_shared_by_three_documents_now():
    """
    `boqpick.py` was extracted at its second consumer rather than its fourth,
    on the reasoning that three copies is where `docsheet.py` found four
    letterheads that had already drifted apart. The third consumer has arrived
    and did not write a fourth copy — which is the extraction paying for itself.
    """
    for mod in ("po_draft", "challan", "purchase"):
        assert "boqpick" in imports_of(mod), f"{mod}.py no longer uses the leaf"
    # And the leaf still knows about none of them.
    for mod in ("po_draft", "challan", "purchase"):
        assert mod not in imports_of("boqpick")


def test_the_balance_arithmetic_lives_upstream_in_ra():
    """
    Where the functions live is the thing that makes the import direction
    possible, so it is asserted rather than left to convention. Moving any of
    these into receipt.py forces `ra -> receipt` and the cycle with it.
    """
    import ra

    for name in ("receipts_for", "received_against", "outstanding_of",
                 "previous_balance", "prev_balance_drift"):
        assert hasattr(ra, name), f"ra.{name}() moved — the import direction depends on it"


def test_measurement_may_import_settings_because_it_now_OWNS_a_settings_record():
    """
    ⚠ The row banning `measurement -> settings` was removed on 6 September 2026.
    This is the check that replaces it, and it is deliberately three separate
    assertions rather than a comment, because each half of the old reason has to
    stay false for the arrow to stay safe.

    1. **No cycle.** Nothing reachable from `settings.py` imports
       `measurement.py`. The moment that changes, this fails and the arrow has
       to go back.
    2. **The premise really has changed.** The ban's stated reason was that
       measurement "owns no /settings counter". It now owns the joint sheet's
       column definitions there.
    3. **It is the established pattern.** Two sibling BOQ-chain documents
       already take the same arrow for the same kind of record.
    """
    # 1 — the cycle, walked rather than asserted from memory.
    #
    # ⚠ **REWRITTEN 29 October 2026 (§0 fifty-eighth block, item 1), and the
    #   old walk is kept verbatim below rather than deleted.** It walked EVERY
    #   import, function-body ones included, and a function-body import cannot
    #   be a cycle at boot — which is the only thing this assertion is about,
    #   in its own words: *"a real cycle and the ban must be restored"*. This
    #   file's own `imports_of(top_level_only=True)` exists for exactly that
    #   distinction and its docstring says so.
    #
    #   What tripped it: `boq.create_boq()` gained a function-body
    #   `import project` (item 1 — the project makes itself from the schedule),
    #   which completed the path
    #       settings -> quotation -> dashboard -> boq -> project -> pnl -> ra
    #       -> measurement
    #   in which `project -> pnl` is ALREADY a function-body import that
    #   `FORBIDDEN` pins at `"module"` scope, and `boq -> project` is the new
    #   one. Neither runs at import time, nothing about the boot order moved,
    #   and `import app` succeeds — which assertion 1b below now proves
    #   instead of inferring.
    #
    #   The old assertion, verbatim:
    #       seen, stack = set(), ["settings"]
    #       while stack:
    #           mod = stack.pop()
    #           if mod in seen:
    #               continue
    #           seen.add(mod)
    #           for dep in imports_of(mod):
    #               if (REPO / f"{dep}.py").exists():
    #                   stack.append(dep)
    #       assert "measurement" not in seen, (
    #           "settings.py now reaches measurement.py, so measurement -> settings is "
    #           "a real cycle and the ban must be restored")
    seen, stack = set(), ["settings"]
    while stack:
        mod = stack.pop()
        if mod in seen:
            continue
        seen.add(mod)
        for dep in imports_of(mod, top_level_only=True):
            if (REPO / f"{dep}.py").exists():
                stack.append(dep)
    assert "measurement" not in seen, (
        "settings.py now reaches measurement.py AT IMPORT TIME, so "
        "measurement -> settings is a real cycle and the ban must be restored")

    # 1b — and the boot itself, which is what assertion 1 is a proxy for. A
    # walk over module-level imports is a model of the boot; this is the boot.
    # If any arrow anywhere ever becomes a real cycle, this line raises
    # ImportError and names it, whatever the model says.
    import importlib
    importlib.import_module("app")

    # 2 — measurement owns a /settings record, which is why it reads one.
    import settings as ST
    assert hasattr(ST, "measurement_columns")
    assert hasattr(ST, "MEASUREMENT_COLUMNS_RECORD")
    assert len(ST.DEFAULT_MEASUREMENT_COLUMNS) == 12

    # 3 — the precedent this follows.
    assert "settings" in imports_of("challan")
    assert "settings" in imports_of("po_draft")
