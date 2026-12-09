"""
store.py — Shared In-Memory Store
===================================
Single source of truth for all runtime data across blueprints.

Each blueprint imports STORE directly from this module.
Because Python caches module imports, every import of `store.py` gets
the *same* dictionary object — changes made in product.py are immediately
visible in quotation.py, extractor.py, etc.

Structure (grows as modules are added):
  STORE = {
      "products": { "<uuid>": { ...product fields... } },
      # future keys: "assemblies", "quotations", ...
  }

Persistence
-----------
STORE is still a plain dict and every blueprint still mutates it directly —
that contract has not changed. db.py mirrors it to MySQL: app.py loads the
tables into these dicts at startup and syncs changed records back after each
request. Nothing here needs to know about that.

If MySQL is unreachable (or DB_ENABLED=false in .env) the app falls back to
this dict alone and prints a warning at startup — behaviour identical to how
it worked before, data lost on restart.
"""

STORE: dict = {
    "products":     {},   # keyed by UUID string → product dict
    "quotations":   {},   # keyed by UUID string → quotation dict
    "proformas":    {},   # keyed by UUID string → proforma invoice dict (derived from a quotation)
    "invoices":     {},   # keyed by UUID string → GST tax invoice dict (derived from a proforma)
    "purchases":    {},   # keyed by UUID string → purchase order dict (BUY side — we are the buyer)
    "purchase_orders":{}, # keyed by UUID string → Draft PO from BOQ
    "work_orders":  {},   # keyed by UUID string → WORK ORDER: work assigned to a petty contractor (workorder.py, 5 Oct 2026). Its OWN collection, never inside purchases or purchase_orders — a PO buys material from a supplier, a WO assigns work to a subcontractor. Each line carries a material rate AND a labour rate; every amount and total is DERIVED, never stored
    "specs":        {},   # keyed by UUID string → specification library entry (clause + sized variants)
    "boqs":         {},   # keyed by UUID string → bill of quantities (head of the BOQ → RA chain)
    "ra_bills":     {},   # keyed by UUID string → Running Account bill (progressive claim against a BOQ revision, carries tax block per DOMAIN.md §4)
    "receipts":     {},   # keyed by UUID string → payment RECEIVED against one RA bill. Its OWN collection, never a list on the bill or the BOQ — CLIENT_CHANGES.md §1.3
    "merged_ras":   {},   # keyed by UUID string → merged RA document (CC-2 C3): ONE issued supply bill + ONE issued installation bill from the same revision chain, stacked onto one sheet under ONE minted tax invoice number. Its OWN collection — a separate document type, the same relationship as Draft PO → PO. ⚠ It holds NO claims of its own: copying claim rows in would make ra.claimed_by_line() count the same quantity twice, and every over-claim guard downstream would then be wrong in the direction that lets money through
    "measurements": {},   # keyed by UUID string → measurement sheet raised against a BOQ revision (CC-2 C2). Its OWN collection for §1.3's reason — one BOQ accumulates many sheets over a project's life, and an approved sheet's quantity is the ceiling for RA-Installation
    "delivery_challans": {},  # keyed by UUID string → goods-movement note against a BOQ. Its OWN collection for §1.3's reason — one BOQ accumulates many challans over a project's life
    "projects":     {},   # keyed by UUID string → project record (the commercial engagement BOQs are grouped under)
    "charges":      {},   # keyed by UUID string → employee/misc expense record (travel, wages, consumables — not in any BOQ)
    "employees":    {},   # keyed by UUID string → employee master record: details and salary (CC-2 C4). Its OWN collection — a person is not a charge, and the charges ledger has never had an employee record behind it
    "attendance":   {},   # keyed by UUID string → one employee, one site, one day (CC-2 C5). Its OWN collection, never a list on the employee — one person accumulates a record per working day for as long as they are employed, which is CLIENT_CHANGES.md §1.3's rule exactly
    "pay_entries":  {},   # keyed by UUID string → ONE advance, travel, loan-given, loan-deduction or opening-loan line for one employee (payroll.py, 29 Oct 2026, §0 fifty-fifth block). Its OWN collection for §1.3's reason. ⚠ No balance is stored anywhere — a loan balance is DERIVED by summing these
    "payslips":     {},   # keyed by UUID string → ONE employee's payslip for ONE calendar month, Draft / Issued / Cancelled (payroll.py). It SNAPSHOTS every figure at create and prints from its own rows only (CLIENT_CHANGES.md §1.2); an issued slip never moves
    "pay_imports":  {},   # keyed by UUID string → ONE uploaded monthly attendance workbook, parsed into rows (payimport.py). ⚠ The FILE is not here — only what was read from it. Its id is the batch id every marking and ledger line it wrote carries, so a wrong import comes back out whole
    "attachments":  {},   # keyed by UUID string → attachment METADATA (CC-2 B8). ⚠ The BYTES ARE NOT HERE and must never be — db._blob() writes them through json.dumps(default=str), which reloads a repr STRING with no exception raised. The file is on disk under attachment.root(); this row holds its relative path, size, sniffed mime type and the record it belongs to. Its OWN collection per CLIENT_CHANGES.md §1.3 — one charge accumulates several files
    "boq_imports":  {},   # keyed by an unguessable token → ONE uploaded Excel BOQ, parsed into a grid and STAGED between the preview and the prefilled /boq/create form (boqimport.py, 29 Sep 2026). ⚠ The FILE is not here — only cell values. Owned by one user, purged after 24 h, deleted once the confirmed form renders. Its OWN collection, never on a BOQ: nothing is a BOQ until Create BOQ is pressed
    "wo_imports":   {},   # keyed by an unguessable token → ONE uploaded Excel sheet of WORK-ORDER lines, staged between the upload and the mapping (workorder.py, 5 Oct 2026). The BOQ importer's own mechanism through the leaf importstage.py — persisted, owned, 24 h, consumed when the prefilled form renders — in its OWN collection so a WO upload never evicts a BOQ one
    "import_layouts": {}, # keyed by a sha256 LAYOUT SIGNATURE of a sheet's header → the column mapping last confirmed for that layout, so the same template skips the preview next time (boqimport.py). Its OWN collection for §1.3's reason — one layout is reused by many imports
    "doc_imports":  {},   # keyed by an unguessable token → ONE uploaded sheet for Import from Excel on any OTHER document — a purchase order, a quotation, a measurement grid, a challan, a draft PO, an RA bill, or the address / spec / employee registers (docimport.py, 18 Oct 2026). `boq_imports`' rules: cell values, never the file; owned by one user; purged after 24 h. Its OWN collection: nothing is a document until that document's own Save is pressed
    "doc_import_layouts": {},  # keyed by a sha256 signature of ONE kind's sheet heading → the column mapping last confirmed for it (docimport.py). Offered on the next preview, never instead of it
    "line_image_library": {},  # keyed by UUID hex → ONE named picture offered for ONE item (lineimage.py, 29 Oct 2026, §0 fifty-ninth block, B2). `{id, image, item_key, name, at, by}` — the BYTES are NOT here and never were: `image` is the sha256 of a JPEG under attachment.root()/line-images/, which is what this module has stored since 21 Oct 2026. `item_key` is `spec:<id>` on an exact clause-code match, else `desc:<normalised description>`. ⚠ It is what a FORM OFFERS and never what a SHEET READS — a printed document prints the `image` and `image_name` ITS OWN LINE snapshotted (CLIENT_CHANGES.md §1.2), so renaming a row here moves no document already raised. Its OWN collection per §1.3: one item accumulates several pictures over a project's life
    "ai_calls":     {},   # keyed by UUID string → ONE request to the Ask assistant (ai/agent.py, 9 Dec 2026): who, the words, the answer or the DRAFT (the prefill a create form opens with — never a saved document), the tools called, tokens and ESTIMATED cost. Its OWN collection; the assistant writes nothing else
    "addresses":    {},   # keyed by UUID string → address dict (address book)
    "gst_cache":    {},   # keyed by GSTIN → the NORMALISED registration details the GST portal (or the gstinapi.in fallback) returned, and when (gst_lookup.py, 29 Sep 2026). A hit under 30 days fills the address form with no CAPTCHA. ⚠ Never a cookie, a token, a CAPTCHA or a raw response — the portal's cookie jars live in gst_lookup._SESSIONS, in RAM, and must never reach this dict or MySQL
    "users":        {},   # keyed by UUID string → user account (auth.py). Its OWN collection — never a list on a role, per CLIENT_CHANGES.md §1.3
    "roles":        {},   # keyed by UUID string → role: a named bundle of permission strings. Separate from users for the same §1.3 reason: one role is held by many users
    "settings":     {},   # single record under the key "company" → branding overrides
    "_seeded":      False,  # flipped to True after ensure_demo_products() runs once
    "_addr_seeded": False,  # flipped to True after ensure_demo_addresses() runs once
    "_spec_seeded": False,  # flipped to True after ensure_demo_specs() runs once
    "_boq_seeded":  False,  # flipped to True after ensure_demo_boq() runs once
    "_settings_seeded": False,  # flipped to True after ensure_demo_settings() runs once
}