# PROGRESS.md — Phase 3 build status

Regenerated from code, not from documentation. Every status below was
established by reading `.py` files and `tests/`; no status was taken from
ABOUT.md, STATE.md, DOMAIN.md or PHASE4_RA_DESIGN.md. Where a document and the
code disagree, the code won and the disagreement is recorded in §6.

Audience is the developer. Nothing here is client-facing and nothing here is
softened.

---

## 1. Header

| | |
|---|---|
| **Date** | 13 November 2026 — **CHOOSE WHICH PAYSLIPS TO PRINT, ISSUE OR DRAFT** *(CLIENT_CHANGES.md §0 **seventy-third** block, Manas Gawde after a client call with HR, **no charge**, post-go-live: a tick column, select-all, Clear and a count on `/payroll/`; server-side `q` / `site` / `status` filters; `GET /payroll/print-selected`, `POST /payroll/issue-selected` (confirm, then issue through `issue()`), `POST /payroll/create-selected`. **No Phase 3 item's state changed**; the bars are unchanged.)* <br><br>*Previously:* 27 October 2026 — **A DOCUMENT NUMBER TYPED BY HAND, AND A SEARCH ON THE MUSTER** *(CLIENT_CHANGES.md §0 **fifty-fourth** block, Manas Gawde's authorisation after the 27 October call with Yogesh Bankar, no charge, post-go-live. **Item A** — the Proforma, the Tax Invoice (including one raised from a BOQ), the buy-side Purchase Order and the Delivery Challan take a number typed by hand, forward only: strictly greater than the highest ordinal EVER used in that series, counting cancelled and deleted documents, the prefill always allowed, the counter advancing to entered + 1. New leaf `docnum.py` and the new settings record `document_number_highwater`; `number_override` on the four records, stored and never printed. The tax invoice's scan sees `invoices`, `ra_bills.tax_invoice_ref` AND `merged_ras.tax_invoice_ref`, which is why it is a leaf — `ra.py` may never import `invoice.py`. One permission minted, **`docnum.override`** (Owner + Director, the second `auth.PANEL_PERMISSIONS` entry); `docs/ACCESS_MATRIX.md` regenerated, 85 → 86 permissions. ⚠ **The DRAFT PO is deliberately out** — `po_draft.py` is what an unpushed office-PC pass edits. **Item B** — `/attendance/search`, a range of days filtered by worker, site and project with three presets and a totals row, priced through the EXISTING `cost_of()`; one new endpoint under the muster's own `attendance.view`, 182 → 183 classified. Items C and D were AUDITS ONLY, no code. **No print golden moved**; ONE page golden moved — `/attendance/`, `head` and `main` only, +506 bytes measured additive. **No Phase 3 item changed state and no bar moved:** the board reads 20 of 20, before and after. Not deployed.)* <br><br>*Previously:* 24 October 2026 — **THE PRODUCTION LINE MERGED IN, ON THE PRODUCTION BOX** *(no §0 block of its own — a merge decides nothing; it carries the live production work into the line that already carried the office and laptop blocks. The 21 October delete-narrowing block, live on prod since 21 October and committed on the box as `c89c173`, called itself the forty-seventh and collided with C6: **origin's numbers stood and it is renumbered the fifty-second**, and its §7 gap 67 is **gap 80** (origin's gaps ended at 79); each carries a note saying so. It minted no §2 letter, no G-item and no other id, so nothing else moved. **No bar moved:** C6 is BUILT on the office line, so the board reads 20 of 20, before and after. **Merged AND deployed on the production box** — the first pass in this table to deploy what it merged.)* <br><br>*Previously:* 23 October 2026 — **THE OFFICE AND LAPTOP LINES MERGED** *(no §0 block of its own — a merge decides nothing; it carries two lines' blocks into one history. The office line's blocks forty-one to forty-seven keep their numbers; the laptop's forty-one to forty-four are now **forty-eight to fifty-one** (Import from Excel on every typed document, a picture beside the line, the client's banner, every document raised from the BOQ), its §7 gaps 53–58 are **73–78** and its §2b G7–G9 are **G8–G10**. **No bar moved:** the office line's C6 is BUILT, so the board reads 20 of 20; the laptop line, which never had C6, read 19 of 20. Not deployed.)* <br><br>*Previously, the office line:* 8 October 2026 — **C6, THE PROJECT PROFIT & LOSS — THE BOARD READS 20 OF 20 BUILT** *(CLIENT_CHANGES.md §0 **forty-seventh** block, Manas Gawde's ruling, no charge. CC-2 **C6** is BUILT: `pnl.py` derives a project's profit and loss and stores nothing — PLANNED from each tip revision (revenue at the net rate, cost at the base rate, blanks skipped and counted, the base-rate coverage stated beside the margin), TO DATE (issued RA bills at their stored taxable value, tax invoices through a proforma, a TI sharing an issued bill's number counted once; committed POs, issued work orders, charges and site labour each on its own row; margin to date labelled as timing; estimate against actual), both tax-exclusive, and CASH, GST-inclusive. The panel on `/projects/view/<id>` and a *Cost not tagged to any project* line under `/projects/` render only for the new **`project.pnl`** (Owner + Director; an `auth.PANEL_PERMISSIONS` entry); everyone else gets both pages byte-for-byte as at `3a14375`. `projectview.py`'s prohibition is lifted by name for that one panel. Open question 4 answered by Manas (labour is separate). No route, no collection, no print golden moved; two page goldens moved for the Owner only, `main` only, measured additive. **C6 BLOCKED → BUILT; ALL 19 → 20 of 20, 3C 5 → 6 of 6.** Not deployed.)* *Previously:* 7 October 2026 — **THE BOQ IMPORT LEAVES OUT A ROW WITH QUANTITY 0 AND NO RATE** *(CLIENT_CHANGES.md §0 **forty-sixth** block, Manas Gawde's ruling, no charge. A line whose quantity cell is the number 0 and whose ticked rates and amounts carry no non-zero number is left out of a BOQ import, and so is a heading whose every child went and a section left with no lines; quantity 0 with a rate is kept untouched, with only an amount kept and listed, a blank quantity never touched. The row test is ONE function shared with the work order's R3, `sheetimport.qty0_unpriced()` — the work order's rows did not move — and the BOQ's heading rules are `boqimport.drop_qty0()`'s. The preview lists every row left out, per tab; the form carries the count; screen only; the typed form and saved BOQs untouched. NARROWS the forty-fifth block's "0 stays 0" for the import's line rows only. No route, no permission, no collection; no print or page golden moved. **No Phase 3 item changed state and no bar moved.**)* *Previously:* 6 October 2026, later — **THE BOQ OPENS AS IT IS: BLANK STAYS BLANK, 0 STAYS 0, NOTHING BLOCKS ON A BLANK** *(CLIENT_CHANGES.md §0 **forty-fifth** block, rulings A1–A8, no charge — Manas Gawde's ruling after the client asked for their sheet to open as it is. The shared reader's default reads every mapped cell as the sheet has it — text kept in the remark, a mismatch kept as a note — and only `workorder.py` keeps the guided rules (`guided=True`); `boq._clean_lines()` stores a blank as `None` and the amount absent with it (**ABOUT.md §7 gap 42 CLOSED**), refusing only text typed into a numeric box; the editor's red block, needs bar, jump, stopped save and "Not priced" removed; `blank_model: "as_is"` on a new record, which prints a blank as blank and a 0 as 0; an RA bill cannot claim a line with no rate, and a blank quantity takes the rate-only rule; the net rate rounds half up. No route, no permission; one NEW print golden, the discounted golden re-baselined for A8 (+2 bytes, declared), every other golden byte-identical. **No Phase 3 item changed state and no bar moved.**)* *Previously:* 6 October 2026 — **THE BOQ IMPORT: THE USER CHOOSES THE COLUMNS, THE APP ADVISES — ESCALATION OPTIONAL, A DISCOUNT ON THE LINE, NAMES FROM THE SHEET, SEVERAL TABS AS SECTIONS** *(CLIENT_CHANGES.md §0 **forty-fourth** block, rulings R1–R6, no charge — Manas Gawde's ruling after the client said there is no standard BOQ format. New in the shared reader: `advise()` / `advise_mapping()` and `detect_names()`; a column picker on `/boq/import` and `/wo/import`, an unticked column ignored completely; `supply_disc_pct` / `install_disc_pct` on a BOQ line and `boq.net_rate()` the one price of a line, an RA bill at net; a blank escalation with no base stored absent; several tabs into one BOQ. No route, no permission; one NEW print golden, no existing golden moved. **No Phase 3 item changed state and no bar moved.**)* *Previously:* 5 October 2026, evening — **WORK ORDERS PASS 3: THE CLIENT'S REAL SHEET — ONE RATE TRACK OR BOTH, THE SHARED HEADER BAND, QUANTITY-0 ROWS, SEVERAL TABS AND SECTIONS, GST, SITE, TERMS** *(CLIENT_CHANGES.md §0 **forty-third** block, rulings R1–R7, no charge — Manas Gawde's follow-up after the client's own Nxtra sheet arrived. New on a work order: `tracks`, `gst_rate`, `site`, `terms`, a `section` flag on a heading line; `default_terms` in the work order's own settings record; the shared `sheetimport.py` header band (R2). **R5 reverses ruling B's "no GST".** No route, no permission; two NEW print goldens, no existing print golden moved, the `/settings/` page golden moved additively. **No Phase 3 item changed state and no bar moved.**)* *Previously:* 5 October 2026, later — **WORK ORDERS: THREE FIXES — THE IMPORT STAGED BY THE BOQ IMPORTER'S OWN MECHANISM, HEADING LINES, THE CONTRACTOR'S PHONE** *(CLIENT_CHANGES.md §0 **forty-second** block, no charge — Manas Gawde's follow-up to the forty-first. New leaf `importstage.py`; new persisted collection `wo_imports`; `is_header` on a work-order line; `contractor_phone`. **No route, no permission, no golden. No Phase 3 item changed state and no bar moved.**)* *Previously:* 5 October 2026 — **WORK ORDERS FOR PETTY CONTRACTORS: A NEW BUY-SIDE DOCUMENT, MATERIAL AND LABOUR RATES PER LINE** *(CLIENT_CHANGES.md §0 **forty-first** block, G7 — Manas Gawde's rulings A to J from the 5 October call, post-go-live, **no charge by his ruling**. New `workorder.py` and `work_orders` collection; the PO's printed sheet, no GST; DRAFT / ISSUED / CANCELLED with the RA bill's overprint; one global series; a Contractor address type; Excel import through `sheetimport.py`. **No permission minted; ten routes under the PO's own `purchase.*` ids. No Phase 3 item changed state and no bar moved.**)* *Previously:* 4 October 2026 — **AN RA BILL CAN BE RAISED FROM DELIVERY CHALLANS OR FROM THE MEASUREMENT SHEET, AND A BILLED CHALLAN IS MARKED AND BLOCKED** *(CLIENT_CHANGES.md §0 **fortieth** block, G6 — Manas Gawde's rulings A / B / C, post-go-live, **no charge by his ruling**. Prefill from the ticked challans, capped on the POST; the unbilled remainder from the measurement, under the measurement cap; billed derived from `source_dc_ids` by one predicate in the new leaf `dcbill.py`. **No route, no permission, no golden. No Phase 3 item changed state and no bar moved** — C1 and C2 are BUILT before and after.)* *Previously:* 1 October 2026 — **THE BOQ IMPORT READS A SHEET PRICED AT OUR OWN COST, "RO" AS A RATE-ONLY LINE, GROUP LABELS INSIDE AN ITEM, AND STOPS AT THE GRAND TOTAL** *(CLIENT_CHANGES.md §0 **thirty-ninth** block, G5, extending G4 — Manas Gawde's brief from the Iron Mountain sheet; commercial status his to set. **No Phase 3 item changed state and no bar moved.**)* *Previously:* 30 September 2026, later still — **EVERY CHILD LINE ON CREATE BOQ SAYS WHAT IT IS PART OF, "NOT PRICED" IS AN ANSWER, BLANK UNITS ARE A SOFT NOTE** *(CLIENT_CHANGES.md §0 **thirty-eighth** block, extending G4 — Manas Gawde's brief; commercial status his to set. One parent rule — same section, nearest above — now read by every resolver of `parent_item_no`; no golden moved. **No Phase 3 item changed state and no bar moved.**)* *Previously:* 30 September 2026, later — **THE BOQ IMPORT READS THE SHEET'S OWN STRUCTURE AND TOTALS, AND CREATE BOQ LEADS TO EACH FIELD THAT NEEDS SOMEBODY** *(CLIENT_CHANGES.md §0 **thirty-seventh** block, G4 — Manas Gawde's brief; commercial status his to set. **No Phase 3 item changed state and no bar moved.**)* *Previously:* 30 September 2026 — **A REPAIR PASS: COPY LABELS, THE JOINT SHEET'S PRINT LAYOUT, AND A TYPABLE SIGN-OFF** *(CLIENT_CHANGES.md §0 **thirty-sixth** block. A: the DC, TI, RA and merged RA print every statutory copy by default, labelled inside the title band — a regression repair on Manas's report, though the history search found the labels had only ever been on the TI and were never removed. B: the joint measurement sheet fits its page — a defect repair. C: its sign-off names are typed and saved — small new scope, Manas's decision, **commercial status his to set**. **No Phase 3 item changed state and no bar moved; C2 is BUILT before and after.**)* *Previously:* 29 September 2026, later — **GSTIN AUTO-FILL ON THE ADDRESS BOOK** *(authorised by Manas Gawde the same day, CLIENT_CHANGES.md §0 **thirty-fifth** block; its commercial status was not stated and is recorded there as his to set. Type a GSTIN at the top of the add or edit address form; the GST portal's CAPTCHA appears inside the form and the human types it; the form fills and nothing is saved until Save. **No Phase 3 item changed state and no bar moved.**)* *Earlier the same day:* **IMPORT BOQ FROM EXCEL v1** *(new CHARGEABLE scope outside MG/SF/2026-06, authorised by Manas Gawde the same day, CLIENT_CHANGES.md §0 **thirty-fourth** block. The operator uploads their own BOQ workbook, confirms a column mapping on a preview, and `/boq/create` opens prefilled — **nothing saved until Create BOQ**. ⚠ **Not a CC-2 item, and NO BAR MOVES** — the board is **19 of 20 BUILT · 1 BLOCKED**, as it was. ⚠ **`quotation.py` and `product.py` are NOT unfrozen and were not edited.** ⚠ **Nothing in this pass writes to the database** outside the app's own request path; the two new collections are created empty by `db.init()`.)* <br><br>*Previously: 27 September 2026, **the POST-GO-LIVE pass** *(the owner's own decision, CLIENT_CHANGES.md §0 **thirty-third** block, dated today. Three items, none of them scope. **1** — an **Owner renames a login** from `/users/edit/<id>`, with an append-only `username_history` on the record and a read-only *Previous logins* list beside it. On 26 September every production login was renamed from a personal name to a role address (`accounts@`, `hr@`, `sales@`, `purchase@`) with a one-off **server script**, because the UI could not do it; this is that job put in the UI. **No endpoint and no permission were minted** — it is a field on a form that already exists, gated by `is_owner()` the way the profile photo beside it is, and `docs/ACCESS_MATRIX.md` regenerated byte-identical. **2** — two tests that could only pass on the box they were written on: the lock-path test took the **real default single-worker lock**, which live gunicorn holds on the production box, and one parametrised photo case could not run on Windows at all. **3** — the photo file box and its Upload button on one row. ⚠ **Not a CC-2 item, and NO BAR MOVES** — the board is **19 of 20 BUILT · 1 BLOCKED**, as it was. ⚠ **`quotation.py` and `product.py` are NOT unfrozen and were not edited**; no carve-out was opened. ⚠ **Nothing in this pass writes to the database** outside the app's own request path — the rename goes through `/users/edit`'s POST and is persisted by `db.sync()` like any other edit, and no direct write, migration or backfill exists. ⚠ **Commercial status of items 1 and 3: TO BE DECIDED BY MANAS**, recorded in the §0 block and called neither chargeable nor free.)* <br><br>*Previously: 25 September 2026, **the PRE-HANDOVER pass** *(the owner's own decision, CLIENT_CHANGES.md §0 **thirty-first** block, dated today. The client's production box will be deployed from whatever this pass pushes, and these are the three things that are wrong on a client's server and right on a demo one. **A** — demo data is OFF by default: `SAMRUDDHI_DEMO_DATA` gates the four DEMO seeders, the spec library / charge heads / measurement grid columns are GENUINE DEFAULTS and are not gated, and a delete now outlives a restart (§7 gap 35 closed). **B** — a settable starting-number FLOOR per series: `next = max(existing max in the scope + 1, floor)`, an FY-reset series' floor stored WITH its financial year so Rule 46(b)'s April reset survives, in a new leaf `series.py` (§7 gap 36 closed). **C** — the suite no longer reads the checkout's `.env`, so running it on the production box is a usable post-deploy check. ⚠ **Not a CC-2 item, no charge, and NO BAR MOVES** — the board is **19 of 20 BUILT · 1 BLOCKED**, as it was. ⚠ `quotation.py` and `product.py` are **NOT unfrozen** and were **not edited**: no fifth carve-out was opened, the quotation series deliberately takes no floor, and the demo product seeder is disarmed from outside by `app.disarm_frozen_demo_seeder()` — the trick the 11 September catalogue hide used. ⚠ **Gap 32's collision fix was authorised in advance and turned out NOT to be needed**: TI / RI / MI were measured against each other and produce **zero collisions** across 205 ordinals, both branches of `pipeline.fy_ref()`'s cap and every cross-year pair, so the three series were **not** unified and `ra.py` still does not import `invoice.py`. Gap 32 stays **OPEN** and the live record it reports was **not touched**.)* <br><br>*Previously: 23 September 2026, **the universal delete pass** *(the owner's own decision, CLIENT_CHANGES.md §0 **thirtieth** block, dated today: every document type becomes deletable, deletion becomes **Owner-only** through `auth.OWNER_ONLY`, every confirmation page **names the transitive closure before the button** through `cascade.impact_of()`, and a **Tax Invoice is never deleted** — only cancelled, because a GST series has to stay consecutive. Five endpoints minted: `/boq/delete`, `/quotation/delete`, `/proforma/delete`, `/purchase/delete`, `/invoice/cancel`. ⚠ Carries a **THIRD narrow unfreeze of `quotation.py`** for exactly one function, `delete_quotation()`; `product.py` was **not** edited. Not a CC-2 item, no charge, **no bar moves** — the board is **19 of 20 BUILT · 1 BLOCKED**, as it was.)* <br><br>*Previously: 12 September 2026, **the four-change pass** *(the owner's own decisions, CLIENT_CHANGES.md §0 twenty-eighth block, dated today and first: **1** the quotation source FOLLOWS the catalogue switch — the product picker restored from `1d7725a` byte for byte, the spec picker moved into the leaf `specpick.py`; **2** SUPPLY ONLY — no installation leg on a quotation, §7 gap 37 closed; **3** §7 gap 38 closed — a from-scratch PO of extra lines alone is an order, always, and the item rows follow the switch; **4** the APPROVAL LADDER SWITCHED OFF in code — `approval.LADDER_ON = False`, read through `ladder_on()`, every reader following it, the measurement cap still binding, every record raised while off stamped at create. Changes 1–3 are not CC-2 items, no charge, and move no bar. Change 4: 3B.05–3B.07 are deferred under MG/SF/2026-06 as sequencing, the ladder returns after a trial period, measurement approval goes off with it by the owner's decision; **built code stays, B6, B7 and C2 stay BUILT, no bar moves.** The board is **19 of 20 BUILT · 1 BLOCKED**, as it was.)* <br><br>*Previously, the production line:* 21 October 2026 — **FOUR DOCUMENT DELETES LEAVE THE OWNER TIER, AND THE OWNER ROLE'S PERMISSION DRIFT IS REPAIRED** *(CLIENT_CHANGES.md §0 **fifty-second** block, Manas Gawde's ruling, no charge. Found from a live symptom: an Owner ticked `boq.delete`, `quotation.delete`, `proforma.delete` and `purchase.delete` on **Director** at 11:27 on 21 October, the page said "Director updated.", the grant persisted — and the Director saw no change, because `auth.OWNER_ONLY` refuses those routes outside the Owner tier AFTER the permission check passes and `can_reach()` then hides the button, so there was not even a refusal to read. The thirtieth block built that deliberately while the same pass granted those four to Director in `BUILTIN_ROLES`, so the app stated the grant in three places and honoured it in none. **PARTLY REVERSES THE THIRTIETH BLOCK, by name and by five endpoints only**: `boq.delete_boq`, `quotation.delete_quotation`, `proforma.delete_proforma`, `purchase.delete_purchase` leave `OWNER_ONLY`, and `workorder.delete_wo` follows the PO **by the forty-first block's ruling I, not as a decision of its own**. The new `auth.PERMISSION_ONLY_DESTROYS` names them and **nothing reads it at runtime** — the gate still consults `OWNER_ONLY` alone. ⚠ **`invoice.cancel_invoice` does NOT move** (a GST series is not a Director's to break) and nor do the other twelve; the HR wall, the measurement cap, the approval ladder and `cascade.py` are untouched, `approval.can_modify()` still refuses deleting an approved PO with the ladder on, and a role holding no `*.delete` is refused exactly as before. **Separately, the drift repair:** `tools/reconcile_role_permissions.py --write` granted **5** permissions across **2** roles — `role-owner` was missing `invoice.cancel`, `proforma.delete`, `purchase.delete`, `quotation.delete`, and `role-director` was missing `invoice.cancel`; ⚠ **`invoice.cancel` reached NO role at all**, so withdrawing a tax invoice was unreachable by everybody, an Owner included. Additive only. **Found and recorded, NOT fixed: ABOUT.md §7 gap 80** — `docs/ACCESS_MATRIX.md` has never modelled `OWNER_ONLY`, so it overstates the thirteen delete grants that are still Owner-only, and has since 22 September 2026. No permission minted, no role definition changed, no route added or removed; the access matrix regenerated **byte-identical**; no print or page golden moved; `quotation.py` and `product.py` NOT edited. **No Phase 3 item changed state and no bar moved.**)* |
| **Machine** | **13 November 2026: a cloud session** — Linux, CPython 3.13.18, system interpreter with `requirements.txt` installed (openpyxl 3.1.5 PRESENT) plus pytest 9.2.0; **no MySQL** (`DB_ENABLED=false`), no `.env`, both client workbooks ABSENT; Python Playwright absent, Node Playwright + Chromium present. <br><br>*Previously:* **5 November 2026: a cloud session** — Linux, CPython 3.13.18, a `.venv` built from `requirements.txt` (openpyxl 3.1.5, xlrd 2.0.2, defusedxml 0.7.1, Pillow 12.3.0, Werkzeug 3.1.7 all PRESENT) plus `pytest==9.1.1`; **no MySQL** (`DB_ENABLED=false`), **no `.env`**, both client workbooks and every gitignored client sheet ABSENT, no `client_docs/`. A second `.venv` with openpyxl, xlrd and defusedxml uninstalled was built to measure ABOUT.md §1 row 3. <br><br>*Previously:* **27 October 2026: a cloud session** — Linux, CPython 3.13.17, a `.venv` built from `requirements.txt` (openpyxl 3.1.5, xlrd 2.0.2, defusedxml 0.7.1, Pillow 12.3.0 all PRESENT) plus pytest 9.1.1. ⚠ **No MySQL on this box and no client workbook in the checkout** — `fixtures/` holds only its README, and no database backup was taken because there is no database to back up. <br><br>*Previously:* ⚠ **24 October 2026: the PRODUCTION BOX** &mdash; `/opt/samruddhi` on `samruddhi-prod`, Linux, the live checkout the `samruddhi.service` gunicorn serves. The merge was built in a separate worktree (`/home/ubuntu/merge-final-20261024`) against its own throwaway venv, and only the deploy touched the live tree. <br><br>*Previously:* **23 October 2026: a cloud session** (Linux, CPython 3.13.17), not either PC. <br><br>*Previously:* **5 October 2026: the OFFICE PC** &mdash; `c:\Users\Admin\Desktop\Demo_Works`. *Previously:* home laptop &mdash; `c:\Users\manas\OneDrive\Desktop\Demo_Works` <br><br>*Previously, the production line:* ⚠ **21 October 2026: the PRODUCTION BOX** &mdash; `/opt/samruddhi` on `samruddhi-prod`, Linux, the live checkout the `samruddhi.service` gunicorn serves. **The first pass in this table to run there**, which is why its two test figures are comparable only to each other: this box's `.venv` reports **123 skips** against row 1's 4, and it is **not** one of ABOUT.md §1's three recorded configurations. Backup pair taken before any write. |
| **Branch** | **13 November 2026:** `antigravity-dev` itself, fetched and clean at `36a7e95` (= `origin/antigravity-dev`, = production). <br><br>*Previously:* `antigravity-dev` itself, as the prompt required — fetched, clean, fast-forwarded, and committed straight to it. <br><br>*Previously:* `cloud/yogesh-27oct`, branched from `antigravity-dev` at `c6a385a`. ⚠ **Nothing was pushed to `antigravity-dev`** — production deploys from it and an unpushed office-PC pass will merge into it later. <br><br>*Previously:* `antigravity-dev` |
| **HEAD** | **13 November 2026:** `36a7e95` at the start; three commits — `2c88c55` (the §0 block alone), `0c397c5` (the feature, ABOUT.md, the access matrix, this file's B5 endpoint count) and this docs commit. <br><br>*Previously:* `75720f4` at the start; six commits added — `9df7283` (the diagnosis, no code), `9b3ef4c`, `8dad301`, `89e02d8`, `73fd623` and the docs commit (§0 **sixty-sixth** block, rulings 1–5). <br><br>*Previously:* `8904422` and the two commits after it on `cloud/yogesh-27oct` (the §0 block, item A, item B). <br><br>*Previously:* the merge commit of 24 October 2026 — parents `4db95ca` (`origin/antigravity-dev`: the office and laptop lines, already merged) and `6cadf67` (`prod/delete-narrowing-21oct`, the live production work). The pre-deploy live HEAD is kept as the tag `backup/live-before-final-20261024`. <br><br>*Previously:* the merge commit of 23 October 2026 — parents `7e22d55` (office `antigravity-dev`, 8 Oct) and `fa42e27` (`laptop/boq-raise-all`, 22 Oct); fork point `383135b`. <br><br>*Previously:* `c00931a` — *tests: C6, the project profit & loss*, the third of the four commits of the 8 October pass: `5e9d82e` the §0 block alone, `2df435e` the code with ABOUT.md and the access matrix (CLAUDE.md's same-commit rule), `c00931a` the tests, then the docs commit that carries this row. The pass **started at** `3a14375`, 0 ahead of and 0 behind `origin/antigravity-dev`. <br><br>*Previously:* `d7cea82` — *tests: the BOQ import's quantity-0 rule (the forty-sixth block)*, the third of the four commits of the 7 October pass: `6fa14be` the §0 block alone, `1d6a171` the code with ABOUT.md, `d7cea82` the tests, then the docs commit that carries this row. The pass **started at** `6c1cb90`, 0 ahead of and 0 behind `origin/antigravity-dev`. ⚠ **This row was stale through the forty-fourth and forty-fifth passes**, which left it naming the forty-third's. <br><br>*Previously:* `aac6dfa` — *Work orders pass 3: no text from the client's sheet in a tracked file*, the fifth of the six commits of pass 3: `fe03df7` the §0 block alone, `dfc7d96` the code with ABOUT.md, `e4daa5d` the drop rule as measured on the client's sheet (code with ABOUT.md), `5e08f4c` the tests, `aac6dfa` a code comment and a test fixture cleared of the sheet's own text, then the docs commit that carries this row. <br><br>*Previously:* `dc8fa53` — *tests: work orders, three fixes - staging across a restart, heading lines, the contractor; sweeps extended*, the third of the four commits of the fix pass: `c3feb03` the §0 block alone, `d052ff9` the code with ABOUT.md, `dc8fa53` the tests, then the docs commit that carries this row. <br><br>*Previously:* `a71f6cb` — *“tests/test_work_orders.py: work orders - lifecycle, numbering, derived totals, both tracks, import, snapshot, access parity, a new golden; sweeps extended”*, the third of the four commits of the 5 October pass: `0ac8b8d` the §0 block alone, `54e15a3` the code with ABOUT.md and the access matrix (CLAUDE.md's same-commit rule), `a71f6cb` the tests, then the docs commit that carries this row. Before them, `26784a5` — *“gitignore: local Claude Code settings”* — committed alone on Manas's ruling to clear the Step 0 gate. <br><br>*Previously:* `9d9d078` — *“RA from a delivery challan or a measurement sheet; a billed challan is marked and blocked”*, the second of the three commits of the 4 October pass: `2eb5168` the §0 block alone, `9d9d078` the code with ABOUT.md and the tests, then the docs commit that carries this row. The pass **started at** `b967796`, 0 ahead of and 0 behind `origin/antigravity-dev`. <br><br>*Previously:* `62b88a0` — *“tests/test_boq_import_cost.py: item numbers, rate-only lines, group labels, below the grand total, Make, cost sheets - 101 tests”*, the third of the four commits of the 1 October pass: `e9e1505` the §0 block alone, `ad82505` the code with ABOUT.md §3 and §5 (and the seven amended tests), `62b88a0` the new tests, then the docs commit that carries this row. The pass **started at** `e7fb470`, 0 ahead of and 0 behind `origin/antigravity-dev` once the thirty-eighth block's four commits were pushed. ⚠ **This row was stale through the thirty-seventh and thirty-eighth passes**, which left it naming `07694d6`. <br><br>*Previously:* `07694d6` — *“Joint measurement sheet: the sign-off is typed on the form and saved”*, the fourth of the five commits of the 30 September pass: `f91fcfd` the §0 block alone, `95f8d18` copy labels, `f59bb38` the joint sheet's layout, `07694d6` the sign-off (with ABOUT.md §3), then the docs commit that carries this row. The pass **started at** `1de5b42`, four commits ahead of `origin/antigravity-dev` and none behind. <br><br>*Previously:* `a480eee` — *“tests/test_gst_lookup.py: GSTIN auto-fill, 103 tests, portal mocked”*, the third of the four commits of the GSTIN pass: `b53f2ac` the leaf `gst_lookup.py` and the `gst_cache` collection, `0afcc3e` the routes, the form, the registry and ABOUT.md, `a480eee` the tests, then the docs commit that carries this row. *Previously:* `666ea0b` — *“tests/test_boq_import.py: Import BOQ from Excel, 78 tests + 1 skip”*, the fourth of the five commits of this pass: `82247f9` the runtime pins, `e059d7b` the leaf `sheetimport.py`, `41a5ac9` the routes, the `boq.py` hook, the two collections, the access matrix and ABOUT.md (CLAUDE.md's same-commit rule), `666ea0b` the tests, and this edition fifth with the figures. The pass **started at** `93811d8` and the Step 0 gate found it **0 ahead / 0 behind** after `git fetch` — `git pull --ff-only` reported *Already up to date*. <br><br>*Previously:* `cf0a45d` — *“The file box and the Upload button sit next to each other”*, the third of the four commits of that pass, **one per item and in the order the brief required**: `7ca83e5` item 1 (the rename, with its trail), `401c9c6` item 2 (the two box-specific tests), `cf0a45d` item 3 (the upload row), and this edition fourth. Suite green in **both** configurations before each. The pass **started at** `788864a` and the Step 0 gate moved it to `4819bf9`. ⚠ **The Step 0 gate matched its expectation only after the pull**: HEAD was `788864a`, measured **0 ahead / 2 behind** `origin/antigravity-dev` with `git rev-list --left-right --count` — the *behind and not ahead* branch of the gate — so `git pull --ff-only` was run and HEAD became exactly the `4819bf9` the brief named. Previously `9d826f8`. |
| **vs `origin/antigravity-dev`** | **13 November 2026: AHEAD by three commits, pushed at the end of the pass.** `origin/antigravity-dev` was exactly `36a7e95` and had not moved. <br><br>*Previously:* **5 November 2026: AHEAD by six commits, pushed at the end of the pass.** `origin/antigravity-dev` was at `75720f4` and had not moved. <br><br>*Previously:* **27 October 2026: AHEAD by three commits, on its own branch.** `origin/antigravity-dev` was at `c6a385a` at the start of this pass and had not moved; this work is pushed to `cloud/yogesh-27oct` and to nothing else. <br><br>*Previously:* **24 October 2026: AHEAD, and not pushed.** This box's deploy key is read-only, so the merge left here as the bundle `/home/ubuntu/ops/sf-final-20261024.bundle` and `origin/antigravity-dev` is still `4db95ca`. The merge is a fast-forward from it. **Local `antigravity-dev` is ahead of GitHub until that bundle is pushed.** <br><br>*Previously:* **23 October 2026:** the merge was made on a scratch branch from `origin/antigravity-dev` at `7e22d55` and pushed as its fast-forward; the pre-merge tip is kept as the branch `backup/pre-merge-2026-10-23` (a tag push was refused by the session's git proxy). **Not deployed** — prod is unchanged by the merge. <br><br>*Previously:* **8 October 2026: 0 ahead, 0 behind at the start** — `git fetch origin`, then `git rev-list --left-right --count`; HEAD and origin both `3a14375`, which the brief required origin to contain, so nothing was pulled. Pushed after the docs commit; **not deployed**. <br><br>*Previously:* **7 October 2026: 0 ahead, 0 behind at the start** — `git fetch origin`; HEAD and origin both `6c1cb90`, the brief's expected tip, so nothing was pulled. Pushed after the docs commit only if green; **not deployed**. ⚠ **This row was stale through the forty-fourth and forty-fifth passes**, which left it naming the forty-third's. <br><br>*Previously:* **5 October 2026, evening: 0 ahead, 0 behind at the start** — HEAD and origin both `686d083`; fetched again before the push: origin still `686d083`, the branch 5 ahead (this pass's own commits) and 0 behind. Pushed after the docs commit only if green; **not deployed**. <br><br>*Previously:* **5 October 2026, later: 0 ahead, 0 behind at the start** — `git fetch origin`; HEAD and origin both `90320ec`, the brief's expected tip. Pushed after the docs commit only if green; **not deployed**. <br><br>*Previously:* **5 October 2026: 3 behind, 0 ahead at the start** — `git fetch origin`; the gate then STOPPED on an untracked `.claude/`. On Manas's ruling: `git pull --ff-only` to `383135b`, then `.claude/settings.json` and `.claude/settings.local.json` added to `.gitignore` in a commit of their own (`26784a5`), and the gate re-run — **1 ahead (that authorised commit), 0 behind**, origin's tip exactly `383135b`. Pushed after the docs commit only if green; **not deployed**. <br><br>*Previously:* **4 October 2026: 0 ahead, 0 behind at the start** — `git fetch origin` then `git rev-list --left-right --count`. The brief expected this laptop to be behind and it was not, so nothing was pulled. Pushed after the docs commit only if the tree is clean, both configurations are green and the goldens are byte-identical (the brief's condition); **not deployed**. <br><br>*Previously:* **1 October 2026: 4 ahead, 0 behind at the start** — the thirty-eighth block's four commits, unpushed. The gate stopped there; the owner said those four were the base and to push them (`256a620..e7fb470`), and `git ls-remote` then confirmed the remote at `e7fb470`: **0 ahead, 0 behind**. This pass's own commits are **not pushed**, by instruction. <br><br>*Previously:* **30 September 2026: measured at the start with `git fetch` then `git rev-list --left-right --count` — 4 ahead, 0 behind** (the two unpushed passes of 29 September). Not diverged, so the gate continued. The brief: push when every gate is green, do not deploy. <br><br>*Previously:* **29 September 2026, GSTIN pass: NOT pushed, by instruction** (the brief: commit locally, do not push, do not deploy). Not fetched either; the local `origin/antigravity-dev` ref is `66f4f6b`, the start of this pass, and the branch is four commits ahead of it. *Previously:* **29 September 2026: in sync at the start of this pass** — `git fetch origin` then `git pull --ff-only` reported *Already up to date* at `93811d8`, and `93811d8` was confirmed an ancestor of HEAD. Pushed at the end of the pass. <br><br>*Previously:* **measured at the start of that pass with `git fetch` then `git rev-list --left-right --count`: 0 ahead, 2 behind.** The brief expected 0/0 at `4819bf9`; the checkout was two commits behind at `788864a` (`911ff9c` profile photos, `4819bf9` the submit-button spacing). Behind-and-not-ahead is the branch of the gate that says pull, so `git pull --ff-only` was run and the new HEAD reported before anything else was done. **Pushed at the end of this pass**, on the brief's own instruction, both configurations green. |
| **Dirty files** | **13 November 2026: 0** — `git status --porcelain` empty at `36a7e95` before any edit, and empty after each commit. <br><br>*Previously:* **5 November 2026: 0** — `git status --porcelain` empty at `75720f4` before any edit, and empty again after each commit. <br><br>*Previously:* **27 October 2026: 0** — `git status --porcelain` empty at `c6a385a` before any edit, and empty again after each of the three commits. <br><br>*Previously:* **24 October 2026: 0** — `git status --porcelain` empty on the live tree at `6cadf67` before the deploy, and the merge was built in a separate worktree. A database backup and a copy of the served landing page were taken before the deploy (`pre-final-deploy-20261024`). <br><br>*Previously:* **23 October 2026: 0** — a fresh clone. ⚠ **No database backup was taken:** the merge ran against no database (`DB_ENABLED` is never set by the suite) and writes no stored record. The deploy that takes this to prod must take its own. <br><br>*Previously:* **8 October 2026: 0** — `git status --porcelain` empty at `3a14375`. One backup **PAIR** before any write: `backups/samruddhi_qms-20261008-132724-pre-c6-pnl.sql` (**212,344 bytes**) and `…-attachments.zip` (**22 bytes, 0 files**). Every suite run with `DB_ENABLED=false`. Scratch — the measurement script, the JUnit files, the reader shim, the mutation driver and a `git worktree` of `3a14375` used to capture the byte-identity digests — lived in `.c6scratch/` inside the repository, excluded through `.git/info/exclude` and dot-prefixed so pytest never collects it; nothing committed references it, and the worktree was removed. For the two workbook-absent measurements the five gitignored client workbooks were moved into it and put back by a `finally` block, sizes checked. ⚠ **The local MySQL was written once, on purpose**: `tools/reconcile_role_permissions.py --only project.pnl --write` granted `project.pnl` to `role-owner` and `role-director`, after a dry run; the 23 OLDER unheld permissions it also reported were left alone. <br><br>*Previously:* **7 October 2026: 0** — `git status --porcelain` empty at `6c1cb90`. One backup **PAIR** before any write: `backups/samruddhi_qms-20261007-124527-pre-boq-import-qty0.sql` (**212,344 bytes**) and `…-attachments.zip` (**22 bytes, 0 files**). Every check ran with `DB_ENABLED=false` (the suite neutralises `.env`); nothing touched the local MySQL but the backup. Scratch — the JUnit files, the reader shim, the mutation driver and the doc-edit scripts — lives in the gitignored `backups/_scratch-qty0/` inside the repository, and nothing committed references it. For the two workbook-absent measurements the five gitignored client workbooks were moved into it and put back by a shell trap, their sizes checked afterwards. ⚠ **This row was stale through the forty-fourth and forty-fifth passes**, which left it naming the forty-third's. <br><br>*Previously:* **5 October 2026, evening: 0** — `git status` clean at `686d083`. One backup **PAIR** before any write: `backups/samruddhi_qms-20261005-172256-pre-wo-pass3.sql` (**212,344 bytes**) and `…-attachments.zip` (**22 bytes, 0 files**). The client's sheet sits at `fixtures/work_order_nxtra.xlsx`, renamed from the file as delivered on Manas's choice, **gitignored** (`fixtures/*.xlsx`) and never committed. Every check ran with `DB_ENABLED=false`. Renders, probes and the mutation harness lived in the session's scratch directory; one throwaway file was created in the repository and deleted within the same command, and nothing committed references any of it. <br><br>*Previously:* **5 October 2026, later: 0** — `git status` clean at `90320ec` (`.claude/settings.json` gitignored since `26784a5`). One backup **PAIR** before any write: `backups/samruddhi_qms-20261005-160801-pre-wo-fixes.sql` (**211,613 bytes**) and `…-attachments.zip` (**22 bytes, 0 files**). Every check in the pass ran with `DB_ENABLED=false`; nothing touched the local MySQL but the backup. <br><br>*Previously:* **5 October 2026: 1 untracked at the start — `.claude/settings.json`**, a local Claude Code permissions file; the gate stopped on it and it was gitignored on Manas's ruling, never touched, moved or deleted. One backup **PAIR** before any write: `backups/samruddhi_qms-20261005-150811-pre-work-orders.sql` (**210,875 bytes**) and `…-attachments.zip` (**22 bytes, 0 files**). ⚠ One `import app` during the pass ran against the office PC's local MySQL (the `.env` has `DB_ENABLED=true`): `db.init()` created the empty `work_orders` table; no request ran, so nothing was synced. Every other check ran with `DB_ENABLED=false` or under the suite. <br><br>*Previously:* **4 October 2026: 0** — `git status --porcelain` empty at the start, HEAD `b967796`. One backup **PAIR** before any write: `backups/samruddhi_qms-20261004-143605-pre-ra-from-dc.sql` (**698,342 bytes**) and `…-attachments.zip` (**22 bytes, 0 files**). The before/after renders and the mutation harness lived in the session's scratch directory, outside the repository; nothing committed references them. <br><br>*Previously:* **1 October 2026: 0** — `git status --porcelain` empty at the start, HEAD `e7fb470`. One backup **PAIR** before any write: `backups/samruddhi_qms-20261001-174503-pre-ironmountain.sql` (**698,342 bytes**) and `…-attachments.zip` (**22 bytes, 0 files**). The client's workbooks were read from Downloads and never copied in. <br><br>*Previously:* **30 September 2026: 0** — `git status --porcelain` empty at the start, HEAD `1de5b42`. One backup **PAIR** before any write: `backups/samruddhi_qms-20260930-103753-pre-copies-ms-layout-signoff.sql` (**698,342 bytes**) and `…-attachments.zip` (**22 bytes, 0 files**). Scratch and render proofs live under `backups/` (gitignored) and nothing committed references them. <br><br>*Previously:* **29 September 2026, GSTIN pass: 0** — `git status --porcelain` empty at the start, HEAD `66f4f6b`. One backup **PAIR** before any write: `backups/samruddhi_qms-20260929-163228-pre-gst-autofill.sql` (**694,242 bytes**) and `…-attachments.zip` (**22 bytes, 0 files**). *Previously:* **29 September 2026: 0** — `git status --porcelain` empty at the start, on `antigravity-dev`. One backup **PAIR** before any write: `backups/samruddhi_qms-20260929-140316-pre-boq-excel-import.sql` (**694,242 bytes**) and `…-attachments.zip` (**22 bytes, 0 files**). `xlrd 2.0.2` and `defusedxml 0.7.1` were installed into the **`.venv`** (openpyxl 3.1.5 was already there); the global `C:\Program Files\Python310` was **not** touched and is the openpyxl-absent row. <br><br>*Previously:* **0. `git status --porcelain` was empty at the start of that pass and listed no untracked file**, before and after the fast-forward pull; the branch was verified as `antigravity-dev` on the home laptop (`C:\Users\manas\OneDrive\Desktop\Demo_Works`) before anything was written. One backup **PAIR** was taken before any write — `backups/samruddhi_qms-20260927-134043-pre-username-rename.sql` (**694,242 bytes**) and `…-attachments.zip` (**22 bytes, 0 files**); the local MySQL was reachable. ⚠ **`requirements.txt` was installed into BOTH interpreters** as the brief required, which **upgraded the global `C:\Program Files\Python310`** — Pillow 9.5.0 → 12.3.0, Flask 3.1.2 → 3.1.3, MarkupSafe 2.1.5 → 3.0.3, Werkzeug 3.1.3 → 3.1.7, click 8.2.1 → 8.3.1 — and pip reported pre-existing conflicts with three UNRELATED packages in that interpreter (`gradio`, `streamlit`, `blendmodes`). Nothing in this repository imports them; the `.venv` is untouched by that and is the supported way to run this repo (INTRODUCTION.md §5.7). |
| **Test figure** | *(**13 November 2026 — payslip selection.**)* **5,898 passed, 31 skipped, 0 failed** on the Machine row's configuration. Start of pass measured at `36a7e95`: **5,863 / 31**. `2c88c55` is docs only (the 4,837 tests that read CLIENT_CHANGES.md re-run: green); `0c397c5` **5,898 / 31** = +34 `tests/test_payroll_select.py` (new) +1 `tests/test_escaping.py::test_the_payslip_selection_pages_escape_every_sink`. No test deleted; one amended with its old line kept (`tests/test_attendance.py`'s reader allowlist). <br><br>*Previously:* *(**5 November 2026 — labour into the project P&L.**)* **5,750 passed, 26 skipped, 0 failed** — measured on this cloud box's `.venv` (the Machine row above). Start of pass re-measured at `75720f4` rather than quoted: **5,640 / 26**. Per commit: `9df7283` 5,640 / 26 (docs only); `9b3ef4c` **5,665 / 26** (+25 `tests/test_labour_split.py`, new); `8dad301` **5,712 / 26** (+47 `tests/test_labour_assign.py`, new); `89e02d8` **5,729 / 26** (+17 `tests/test_labour_pl_display.py`, new); `73fd623` **5,750 / 26** (+21 `tests/test_backfill_labour_projects.py`, new). 25 + 47 + 17 + 21 = **110**. Three existing tests amended, each with its old assertion quoted verbatim and every old figure kept; none deleted, none skipped. **ABOUT.md §1 row 3's configuration was also measured** (openpyxl, xlrd and defusedxml uninstalled): **5,564 / 35**. <br><br>*Previously:* *(**27 October 2026 — the Yogesh Bankar pass.**)* **4,607 passed, 19 skipped, 0 failed** — measured on this cloud box's `.venv` (CPython 3.13.17, pytest 9.1.1, every optional reader present, **both client workbooks and every gitignored client sheet ABSENT**, no `client_docs/`, no `.env`). ⚠ **A FIFTH configuration, not one of ABOUT.md §1's three** — it is comparable only to itself, and the start of this pass was measured in the same one. Start at `c6a385a`: **4,492 / 19**, 0 failed; end: **4,607 / 19** — **+115 passed, +0 skipped**, reconciling exactly per file against a `--collect-only` of both trees: `tests/test_docnum.py` (**55**, new), `tests/test_attendance_search.py` (**33**, new), `tests/test_import_directions.py` (**+26** — its 26 new `FORBIDDEN` rows, which are parametrised; the 6 new `REQUIRED` arrows are assertions inside one existing test and add no case) and `tests/test_nav_reachability.py` (**+1**). 55 + 33 + 26 + 1 = **115**, and no other file moved by a single case. **Four existing tests AMENDED in place** — `test_access_control.py::test_every_catalogue_permission_gates_something`, `test_permission_reachability.py::test_every_permission_gates_at_least_one_route`, `test_boq_raise_all.py::test_the_proforma_form_renders_the_schedule` and `test_page_golden.py`'s `attendance` row — each with its old assertion kept verbatim in a comment, and none of them changes a count. <br><br>*Previously:* *(**24 October 2026 — the merge of the production line.**)* **4,268 passed, 125 skipped, 0 failed** — measured at the merge commit on the PRODUCTION BOX, in the worktree `/home/ubuntu/merge-final-20261024` against its own throwaway venv (CPython 3.12, `requirements.txt` + pytest). ⚠ **A FOURTH configuration, not one of ABOUT.md §1's three**, so it is comparable only to itself: 108 of the skips are Node (the JS reader) absent from this box, 12 a client workbook absent, 3 permanent by design and 2 the worktree having no `.env`. The goldens were run first and separately: **91 passed, 2 skipped, nothing re-baselined.** <br><br>*Previously:* *(**23 October 2026 — the merge.** The two rows below were **NOT re-measured at the merge commit**; each figure is the laptop line's last, at `fa42e27`, before the merge, and ABOUT.md §1 rows 2 and 3 say the same.)* The global no-openpyxl interpreter, as measured at the end of the pass: **5,564 passed, 35 skipped** (measured 5 November 2026 with openpyxl, xlrd and defusedxml UNINSTALLED from a `.venv` rather than on a global interpreter — CPython 3.13.18 on Linux, Werkzeug 3.1.7, both client workbooks absent; see ABOUT.md §1 row 3 for what that does and does not reproduce, and for the four tests that fail without the `Werkzeug==3.1.7` pin. The **sixty-sixth**-block pass, labour into the project P&L; previously **3,738 / 9**, 22 October 2026) — the laptop's 22 October pass. The laptop's `.venv` reports **5,750 passed, 26 skipped** against this commit (measured 5 November 2026 in this pass's own `.venv` — CPython 3.13.18 on Linux, openpyxl 3.1.5 present, Werkzeug 3.1.7, both client workbooks absent — by the **sixty-sixth**-block pass, labour into the project P&L: **+110** over a re-measured start of **5,640 / 26** at `75720f4`, which was itself 1,783 above the figure recorded here, so this replaces it rather than adjusting it; previously **3,857 / 7**)'s laptop parent `fa42e27`. **The merge commit itself was measured once, in the cloud:** CPython 3.13.17 on Linux, openpyxl + xlrd + defusedxml installed from `requirements.txt`, no client workbook (they are gitignored), Node 22 on PATH — **4,363 passed, 17 skipped, 0 failed** (4,361 at the merge commit, +2 for the net-rate fix that followed it). In that same environment `7e22d55` alone measured 4,115 / 17 and `fa42e27` alone 3,854 / 10. Re-measure rows 1–3 on the PCs before quoting any of them as the merge's. *(The office line's last figure for this row, 4 October 2026, was 3,493 / 8.)* <br><br>*Previously, the production line:* *(**21 October 2026 — four document deletes leave the Owner tier (the §0 fifty-second block): measured on the PRODUCTION BOX's `.venv`, a configuration no row of this table describes.** **3,918 / 123 → 3,931 / 123**, **+13 passed and +0 skipped**, both ends measured in this pass — the baseline by stashing the change and re-running the whole suite, not by subtraction. All **+13** are `tests/test_owner_only_delete.py` (**5 → 18**): `OWNER_ONLY` and `PERMISSION_ONLY_DESTROYS` each pinned, the two proved disjoint, a `url_map` sweep that fails on a delete route in neither set (the sweep that file's docstring had promised since 22 September and never contained), and the carve-out proved from both sides — a Director through all five (parametrised, 5) and a role holding no `*.delete` refused on all five, GET and POST (parametrised, 5). 3 + 5 + 5 = **13**. **One test REWRITTEN, not deleted**: `test_work_orders.py::test_delete_is_owner_only_exactly_as_the_pos` → `…_is_exactly_the_pos_and_is_now_the_permission_alone` — the same property (ruling I: the work order's delete is exactly the PO's), the moved answer, and the holder's case narrowed to GET because a POST would destroy the draft rather than measure the gate; that file stays at **114**. `tests/test_delete_rollout.py`'s module docstring corrected where it claimed every route it exercises is Owner-only. ⚠ **Rows 1, 2 and 3 were NOT re-measured** — no CPython 3.10.11 and no client workbooks on this box. ⚠ **No mutation run.** No print or page golden moved; `docs/ACCESS_MATRIX.md` regenerated and **byte-identical** — no permission, role or route changed, and the generator has never read `OWNER_ONLY` (ABOUT.md §7 gap 80, recorded in this pass).)* *(**7 October 2026 — the BOQ import's quantity-0 rule (the §0 forty-sixth block): this row's configuration was again NOT re-measured** — there is no CPython 3.10.11 on the office PC. Its `.venv` (ABOUT.md §1 row 1, every client sheet in place): **3,980 / 4** at the start (`6c1cb90`), matching the recorded figure, and **4,037 / 4** at the end — **+57**: `tests/test_boq_import_qty0.py` (**54**, new), `tests/test_boq_import_qty0_client_sheets.py` (**2**, new — the Iron Mountain and Jamnagar sheets, gitignored, SKIPPED where absent) and `tests/test_escaping.py` (**+1**). 54 + 2 + 1 = **57**. Two existing tests AMENDED (`tests/test_boq_as_is.py`), each with its old assertions kept as a comment. No new test needs openpyxl or Node, so this row's configuration should read **+55 passed and +2 skipped** — expected, not measured. Three further configurations were measured at both ends (ABOUT.md §1 row 1): the system CPython 3.14.3 **3,980 / 4 → 4,037 / 4**, the `.venv` with the client workbooks moved aside **3,971 / 13 → 4,026 / 15**, and with the workbook readers blocked too **3,847 / 20 → 3,902 / 22**. Mutations: **23, all caught**. No print or page golden moved; `docs/ACCESS_MATRIX.md` did not move.)* *(**6 October 2026, later — the BOQ opens as it is (the §0 forty-fifth block): this row's configuration was again NOT re-measured.** The office PC's `.venv` (ABOUT.md §1 row 1, with both client sheets in `fixtures/`): **3,897 / 4** at the start (`4e36106`), matching the recorded figure, and **3,980 / 4** at the end — **+83**: `tests/test_boq_as_is.py` (**76**, new), `tests/test_boq_as_is_client_sheets.py` (**2**, new — the client's own Iron Mountain and Jamnagar sheets, gitignored, SKIPPED where absent), `tests/test_escaping.py` (**+3**) and `tests/test_print_golden.py` (**+2**). 76 + 2 + 3 + 2 = **83**. 69 existing tests AMENDED and one Node parity test EXTENDED, each declared with the old test kept as a comment. Where the two client sheets are absent this row's configuration should read **+81 passed and +2 skipped**; four of the new tests run the editor's script under Node and three build a workbook with openpyxl, each skipping inside the function without it — expected, not measured. Mutations: **17, 16 caught, 1 equivalent** (the prefill filter behind the greyed no-rate row). One new print golden; the discounted golden re-baselined for A8; `docs/ACCESS_MATRIX.md` did not move.)* *(**6 October 2026 — the BOQ import's column picker (the §0 forty-fourth block): this row's configuration was again NOT re-measured.** The office PC's `.venv` (ABOUT.md §1 row 1): **3,777 / 4** at the start (`426f50c`), matching the recorded figure, and **3,897 / 4** at the end — **+120**: `tests/test_boq_import_picker.py` (**113**, new), `tests/test_escaping.py` (**+3**), `tests/test_print_golden.py` (**+2**) and `tests/test_import_directions.py` (**+2**). One of the new tests reads `sify_boq.xlsx` and skips where it is absent, none needs openpyxl (the sheets are built with `sheetimport.from_rows()`), and five run the editor's script under Node and skip without it — so this row's configuration should read **+119 passed and +1 skipped** where Node is installed — expected, not measured. Mutations: **29 on the new guards, all caught — 26 on the first run, three after their tests were tightened**. One new print golden; no existing print or page golden moved.)* *(**5 October 2026, evening — Work Orders pass 3: this row's configuration was again NOT re-measured.** The office PC's `.venv` (ABOUT.md §1 row 1, now also with the gitignored `fixtures/work_order_nxtra.xlsx`): **3,724 / 4** at the start (`686d083`), matching the recorded figure, and **3,777 / 4** at the end — **+53**: `tests/test_work_orders.py` (**+31**, 83 → 114) and `tests/test_wo_nxtra.py` (**22**, new). Its two Nxtra acceptance tests read the client's file and skip where it is absent, and both openpyxl, so this row's configuration should read **+51 passed and +2 skipped** — expected, not measured. Mutations: 29 on R1's refusal, R3's drop rule, the section subtotals, the GST arithmetic and the new escaping sinks — all caught, two only after their tests were tightened. Two new print goldens; no existing print golden moved; `/settings/` page golden `main` only, +483 bytes / 6 lines added / 0 removed, measured additive; `docs/ACCESS_MATRIX.md` did not move.)* *(**5 October 2026, later — the work-order fix pass: this row's configuration was again NOT re-measured.** The office PC's `.venv` (ABOUT.md §1 row 1): **3,699 / 4** at the start (`90320ec`), matching the recorded figure, and **3,724 / 4** at the end — **+25**: `tests/test_work_orders.py` (**+15**) and `tests/test_import_directions.py` (**+10**). In this row's configuration it should read +24 passed and +1 skipped — expected, not measured. Mutations: 19 on the three fixes, all caught. No golden moved; `docs/ACCESS_MATRIX.md` did not move.)* *(**5 October 2026 — Work Orders: this row's configuration was NOT re-measured.** The pass ran on the OFFICE PC, whose only configuration run was its `.venv` — CPython 3.14.3, openpyxl 3.1.5 + xlrd + defusedxml present, both client workbooks present, no `client_docs/` (ABOUT.md §1 row 1): **3,614 / 4** at the start (`383135b`) and **3,699 / 4** at the end — **+85**: `tests/test_work_orders.py` (**68**, new), `tests/test_import_directions.py` (**+16**), `tests/test_page_chrome.py` (**+1**). In this row's configuration it should read +84 passed and +1 skipped — **expected, not measured**. Mutations: 16 on the derived totals and the cancel/edit guards, all caught (one only after a test was tightened); 13 on the work order's escaping sinks, all caught. No print golden moved; `/` and `/settings/` page goldens re-baselined, `main` only, measured additive; `docs/ACCESS_MATRIX.md` 139 → 149 endpoints, grid unchanged. The 4 October figure follows.)* **measured at the end of that pass: 3,493 passed, 8 skipped.** *(**4 October 2026 — RA from a challan / a measurement sheet**, CLIENT_CHANGES.md §0 **fortieth** block: **no bar moved and no CC-2 item changed state** — **+48 passed and +0 skipped**: `tests/test_ra_from_source.py` (**37**, new) and `tests/test_import_directions.py` (**+11**). **Measured on the laptop's global `C:\Program Files\Python310` by full path** — the terminal's `python` is the `.venv`. The start-of-pass figure, measured the same way at `b967796`, was **3,445 / 8** and matched. One existing import-direction row was narrowed (`measurement -> auth`, any → module, the old row kept verbatim) and is declared in the code commit. **30 mutations, all caught.** No print or page golden moved; `docs/ACCESS_MATRIX.md` did not move.)* *Previously:* **3,445 passed, 8 skipped.** *(**1 October 2026 — the Iron Mountain sheet** (cost sheets, rate-only lines, group labels, below the grand total, rounded item numbers, a number in Make), CLIENT_CHANGES.md §0 **thirty-ninth** block: **no bar moved and no CC-2 item changed state** — **+100 passed and +1 skipped** in this configuration: `tests/test_boq_import_cost.py` (**101**, new) runs here, built on `sheetimport.from_rows()`, but for its one real-workbook test, which skips inside the function without openpyxl. **Measured on the laptop's global `C:\Program Files\Python310`**, openpyxl, xlrd and defusedxml genuinely absent; the start-of-pass figure, measured the same way at `e7fb470`, was **3,345 / 7** and matched. No print or page golden moved; `docs/ACCESS_MATRIX.md` did not move.)* *Previously:* **3,345 passed, 7 skipped.** *(**30 September 2026, later still — the G4 follow-up** (what a child line belongs to, "not priced", units, placeholders), CLIENT_CHANGES.md §0 **thirty-eighth** block: **no bar moved and no CC-2 item changed state** — **+38 passed and +1 skipped** in this configuration: `tests/test_boq_child_context.py` (**39**, new) runs here but for its one preview test, which skips inside the function without openpyxl. **Measured on the laptop's global `C:\Program Files\Python310`**, where openpyxl, xlrd and defusedxml are genuinely absent; the start-of-pass figure, measured the same way at `256a620`, was **3,307 / 6** and matched. No print or page golden moved; `docs/ACCESS_MATRIX.md` did not move.)* *Previously:* **3,307 passed, 6 skipped.** *(**30 September 2026, later — the BOQ import's structure, totals and guided fix**, CLIENT_CHANGES.md §0 **thirty-seventh** block: **no bar moved and no CC-2 item changed state** — **+0 passed and +1 skipped** in this configuration: `tests/test_boq_import_guided.py` (**40** tests, new) is one module-level `importorskip("openpyxl")` skip here. ⚠ **Measured on the OFFICE PC, not the laptop**: CPython 3.14.3 system interpreter with openpyxl, xlrd and defusedxml BLOCKED from importing by a `PYTHONPATH` shim of three packages that raise `ImportError`, and both workbooks moved aside for the run. The start-of-pass figure was measured the same way at `c341b0a` — **3,307 / 5**, matching the recorded figure exactly, which is the evidence the shim reproduces the configuration. 3,307 / 5 → 3,307 / 6. No golden moved; `docs/ACCESS_MATRIX.md` did not move.)* *Previously:* **3,307 passed, 5 skipped.** *(30 September 2026 — **copy labels, the joint sheet's print layout and its typed sign-off**, CLIENT_CHANGES.md §0's **thirty-sixth** block. **+110 passed and 0 skipped** over a start of **3,197 / 5** (re-measured, matching; the `.venv` read **3,276 / 7** and ends at **3,386 / 7**, the same +110): **+73** `tests/test_copies.py`, **+19** `tests/test_measurement_layout.py`, **+16** `tests/test_measurement_signoff.py` (all new), **+1** `tests/test_print_golden.py` (the joint sheet pinned for the first time) and **+1** `tests/test_import_directions.py` (`docsheet ↛ merged_ra`). 3,197 + 110 = 3,307. ⚠ **Four print goldens re-baselined, DECLARED** — TI, RA, merged RA, DC — and every other print and page golden byte-identical. `docs/ACCESS_MATRIX.md` unchanged. **No Phase 3 item changed state; C2 stays BUILT.** 49 mutations across the three items, every one caught by a real test failure.)* *(29 September 2026, later — **GSTIN auto-fill**, CLIENT_CHANGES.md §0's **thirty-fifth** block. **+109 passed and 0 skipped** over a start of **3,088 / 5** (re-measured in a clean worktree of `66f4f6b`: 3,086 / 7, the difference exactly `tests/test_env_isolation.py`'s two skips in a checkout with no `.env`): **+103** `tests/test_gst_lookup.py` (new) and **+6** `tests/test_import_directions.py`. 3,088 + 109 = 3,197. ⚠ **No golden moved.** `docs/ACCESS_MATRIX.md` 135 → 139 endpoints, no permission minted.)* *(29 September 2026 — **Import BOQ from Excel v1**, new chargeable scope outside MG/SF/2026-06, CLIENT_CHANGES.md §0's **thirty-fourth** block. **+6 passed and +1 skipped** over the **3,082 / 4** re-measured at the start of this pass (matching): **+6** `tests/test_import_directions.py` (the new leaf `sheetimport.py`, the one-reader rule, two `FORBIDDEN` and two `REQUIRED` rows for `boqimport.py`), **+1** skip — `tests/test_boq_import.py` sits behind a module-level `importorskip("openpyxl")`, one skip for its 78 tests. The `.venv` figure moved **+84 / +1** for the same file. ⚠ **No golden moved, of any kind.** ⚠ **`docs/ACCESS_MATRIX.md` MOVED — 132 → 135 classified endpoints** (`boqimport.upload`, `.preview`, `.form`, all under the EXISTING `boq.create`) and **no permission was minted**; the B5 row's count moved with it. ⚠ **`product.py` and `quotation.py` were NOT edited.** ⚠ **No bar moves and no CC-2 item changes state** — the board is **19 of 20 BUILT · 1 BLOCKED**, as it was. ⚠ **Not added to §4c's register**, following the two post-go-live passes before it, which recorded themselves in their §0 blocks only.)* <br><br>*Previously: **3,082 passed, 4 skipped.** *(27 September 2026 — the post-go-live pass, the owner's own decision under CLIENT_CHANGES.md §0's **thirty-third** block: **1** an Owner renames a login from `/users/edit/<id>`, with an append-only `username_history` on the record; **2** two tests that could only pass on the box they were written on; **3** the photo file box and its Upload button on one row. **+63** over the **3,019** MEASURED at the start of this pass — which is itself **30 above the 2,989 recorded below**, because the 26 September profile-photo commits `911ff9c` and `4819bf9` added `tests/test_profile_photo.py` (**30**) plus **+1** `tests/test_import_directions.py` row for the leaf `photo.py` and updated **no test figure in any of the four documents**. The +63: **+55** `tests/test_username_rename.py` (new), **+7** `tests/test_profile_photo.py` (30 → 36 — 6 for the upload row and **1 case that had never been able to run on Windows at all**), **+1** `tests/test_wsgi_single_worker.py`. ⚠ **THE 2 ERRORS ARE GONE AND THEY WERE NEVER RECORDED ANYWHERE.** Every Windows run since 26 September reported `3,019 passed, 4 skipped, 2 errors`; the 2 are one parametrised case whose 65,560-character id overflows `PYTEST_CURRENT_TEST`, capped at 32,767 by Windows. The value is unchanged and the case is given a short id. ⚠ **NO GOLDEN MOVED, OF ANY KIND** — all sixteen print digests and every page digest pass unchanged; `/account` and `/users/edit` are pinned by none. ⚠ **`docs/ACCESS_MATRIX.md` did NOT move** — regenerated with `tools/dump_access_matrix.py` and byte-identical (**7 roles · 84 permissions · 132 classified endpoints**, unchanged): the rename is a field on a form that already exists, gated by `is_owner()` the way the profile photo beside it is, and **no endpoint and no permission were minted**. ⚠ **`product.py` and `quotation.py` were NOT edited and are NOT unfrozen.** ⚠ **Mutations run on the four rename guards — Owner gate, uniqueness, company domain, history reservation — and all four CAUGHT**; plus one on `wsgi.lock_path()`, moving the default lock inside the checkout, also caught. ⚠ **No bar moves and no CC-2 item changes state** — the board is **19 of 20 BUILT · 1 BLOCKED**, as it was; this is post-go-live client work, not scope.)* <br><br>*Previously: **2,989 passed, 4 skipped.** *(25 September 2026 — the PRE-HANDOVER pass, the owner's own decision under CLIENT_CHANGES.md §0's **thirty-first** block: **A** demo data OFF by default (§7 gap 35 closed), **B** a settable starting-number FLOOR per statutory series (§7 gap 36 closed), **C** the test suite cut loose from the checkout's `.env`. **+142** over the 2,847 recorded below: **+28** in `tests/test_demo_data_flag.py` (new), **+19** in `tests/test_print_golden.py` (the blank-identity sweep over all nine print routes, 2 of them skipped by design — a challan and a measurement sheet carry no statutory identity block), **+59** in `tests/test_series_floors.py` (new), **+31** rows in `tests/test_import_directions.py` for the new leaf `series.py`, **+7** in `tests/test_env_isolation.py` (new). ⚠ **ONE GOLDEN MOVED and NO PRINT GOLDEN DID.** `tests/test_page_golden.py`'s `settings` row was re-baselined in item B's own commit — **`main` alone**, +5,560 bytes, **27 lines added and 0 removed**, measured by rendering the page twice with and without the new section before the baseline was touched. `head`, `shell` and `chrome` are byte-identical, every existing section of the form is byte-identical, and all nine printed documents are unchanged — which is what moving the nine minters' scans into `series.py` had to prove. A gap that can only be closed by putting a control on a page cannot be closed without moving that page's digest. ⚠ **`docs/ACCESS_MATRIX.md` did NOT move** — no permission, role or route classification changed: the floors sit under `/settings`' existing permission and **no permission was minted**. ⚠ **`product.py` and `quotation.py` were NOT edited and are NOT unfrozen** — no fifth carve-out; the demo product seeder is disarmed from `app.disarm_frozen_demo_seeder()` and the quotation series deliberately takes no floor. ⚠ **No bar moves and no CC-2 item changes state** — the board is **19 of 20 BUILT · 1 BLOCKED**, as it was; this is go-live hardening, not scope.)* <br><br>*Previously: **2,847 passed, 2 skipped.** *(23 September 2026 — the universal delete rollout. **+42** over the 2,805 recorded below: **+28** in `tests/test_delete_rollout.py` (new — the five per-route GET-does-not-mutate tests the standing rule requires, the BOQ cascade, the Tax Invoice hard stop from two hops up, the cancel flow, the two dangling-reference repairs and the two master-data guards), **+9** in `tests/test_cascade.py` and **+5** in `tests/test_owner_only_delete.py` (both written 22 September and uncommitted until now). ⚠ **Four existing tests were rewritten and every one got STRICTER, not looser** — the frozen-module check now runs **per line** with decorator-aware spans; `test_the_tax_invoice_has_no_edit_route_to_gate` now also asserts the no-delete prohibition outright; the attendance one-writer rule now checks its exempted readers for **writes**; and the C4 scope check exempts one named function and then proves it read-only. ⚠ **`docs/ACCESS_MATRIX.md` MOVED and was regenerated** — **7 roles · 84 permissions · 132 classified endpoints**, five permissions minted (`boq.delete`, `quotation.delete`, `proforma.delete`, `purchase.delete`, `invoice.cancel`). ⚠ **Four goldens moved and every one moved `head` ALONE**, with `main` / `doc-box` byte-identical: the tax invoice document and register (+1,698 / +1,575 bytes of `.lc-*` overprint rules), the receipts register and the `/po/create` picker (+462 bytes of `cascade.CASCADE_STYLES`). No printed document a customer receives changed; only what those pages are capable of drawing did.)* <br><br>*Previously: **2,805 passed, 2 skipped.** *(22 September 2026 — the identity pages stop offering what they then refuse: signed in as a Director, `/users/create` drew the **Owner** role on the same checkbox list as Sales Manager and then refused the save, ABOUT.md §2g and §5 `/users`; **+15** in `tests/test_identity_offers.py` (new). Four controls now follow the two guards that were already there — `_may_grant()` per role box, `_may_administer()` per register row, `can_reach()` on the Roles button — and **no guard was changed or weakened**; the forged-POST case that proves it predates this pass. A UX defect fix on built Phase 3B work: **no bar moved and no CC-2 item changed state**; the `.venv` configuration reads **2,806 / 4**. It read **2,790 / 2** and **2,791 / 4** at the start of the pass, re-measured and matching. ⚠ **`docs/ACCESS_MATRIX.md` did NOT move** — no permission, role or route classification changed, and `tests/test_access_matrix_doc.py` passes against the committed grid unchanged. **One page golden moved**: `/users` in `tests/test_page_golden.py`, **`head` alone** (+262 bytes of `AUTH_ADMIN_STYLES`), with `main` byte-identical — that page is hashed as an **Owner**, who may administer every account, so nothing an Owner sees changed at all.)* *(20 September 2026 — the BOQ sheet fits a portrait page: a phone's print service picks the paper, and Chrome for Android scaled the landscape page box onto it, ABOUT.md §5 `/boq`; **+4** in `tests/test_boq.py` (*The sheet on a portrait page*). A defect fix on an existing document: **no bar moved and no CC-2 item changed state**; the `.venv` configuration reads **2,791 / 4**. It read **2,786 / 2** and **2,787 / 4** at the start of the pass, re-measured — ⚠ **94 above the 2,692 / 2,693 recorded here**, because the seven commits `0c493e1` … `5f4ddc0` of 14–15 September (the print-route pins, the page goldens, the chrome extraction, the sidebar, the measurement-grid fix and the deployment runbook) added 94 across 17 test files and moved no figure in any document.)* *(14 September 2026, third change — the placeholder mark narrowed to the server fill — *"if I have entered price it is not a placeholder"*, ABOUT.md §5 `/purchase`; **+5** in `tests/test_po_extra_lines.py` §6 (52 → 57), four rewritten. The owner's own ruling, recorded in CLIENT_CHANGES.md §0's twenty-ninth block: **no bar moved and no CC-2 item changed state**; the `.venv` configuration reads **2,693 / 4**. It read **2,687 / 2** and **2,688 / 4** before, re-measured and matching.)* *(14 September 2026, second change — the two PO repeaters on the upstream forms and the reprice form's Amount column, ABOUT.md §5 `/purchase`; **+27** in `tests/test_po_upstream_repeaters.py` (new — 20 for the repeaters and the Amount column, 7 for the extra-part HSN box, which also moved the PO print golden by +66 stylesheet bytes). The owner's own decision, CLIENT_CHANGES.md §0 twenty-ninth block: **no bar moved and no CC-2 item changed state**; the `.venv` configuration reads **2,688 / 4**. It read **2,660 / 2** and **2,661 / 4** before, re-measured and matching.)* *(14 September 2026 — the BOQ editor quantifies a new line at 1, ABOUT.md §5 `/boq`; **+6** in `tests/test_editor_nav.py` (27 → 33). UX only: **no bar moved and no CC-2 item changed state**; the `.venv` configuration reads **2,661 / 4**. It read **2,654 / 2** and **2,655 / 4** before, re-measured and matching.)* *(13 September 2026 — the BOQ line panel rearranged into four bands and a fold, ABOUT.md §5 `/boq`. **UX only: +4 in `tests/test_editor_nav.py` (23 → 27), no Phase 3 item moved**, so the rest of this header still describes the 12 September pass, whose end figures were **2,650 / 2** and **2,651 / 4**.)* Configuration: **openpyxl absent**, both client workbooks **absent** — on the machine this pass ran on that is the `.venv` itself; see the note below. The `.venv` configuration (**openpyxl 3.1.5 present**, workbooks absent) reports **3,611 passed, 7 skipped** against that commit (**measured on the laptop's own `.venv`, 4 October 2026** — the fortieth block's **+37** in `tests/test_ra_from_source.py` and **+11** in `tests/test_import_directions.py`, over a start of **3,563 / 7** at `b967796`, measured and matching; previously **3,563 passed, 7 skipped**, **measured on the laptop's own `.venv`, 1 October 2026** — the thirty-ninth block's **+101** in `tests/test_boq_import_cost.py` and **−3** in `tests/test_boq_import.py`, over a start of **3,465 / 7** at `e7fb470`, measured and matching; previously **3,465 passed, 7 skipped**, **measured on the laptop's own `.venv`, 30 September 2026, later still** — the thirty-eighth-block pass: **+39**, all `tests/test_boq_child_context.py`, from a start-of-pass **3,426 / 7** at `256a620`, itself measured and exactly the thirty-seventh block's predicted 3,386 + 40. Previously **3,386 / 7**, ⚠ **not re-measured by the 30 September thirty-seventh-block pass** — it ran on the office PC, which has no `.venv`; its row-2 variables there read 3,385 / 8 → **3,425 / 8**, the one-skip difference being the absent `client_docs/`. **3,167 / 7** before the GSTIN pass, measured at its start; **3,083 / 6** until 29 September 2026). ⚠ **Both figures were re-measured in this pass on a DIFFERENT MACHINE from the one row 2 names** — `C:\Users\infra\dev\Demo_Works`, **CPython 3.14.6**, and there is no global CPython 3.10.11 on it. The two rows are therefore *openpyxl absent* and *openpyxl present* **in one interpreter** rather than two interpreters. The +42 delta reconciles in both, and the absent/present relationship is unchanged from every previous pass: without openpyxl `tests/test_fixtures.py` skips at **module** level (one skip, three tests uncollected); with it the three collect and skip individually on the missing workbooks. That is the whole of the 1-passed / 2-skipped difference, and it is why the `.venv` figure is the larger one. **Both were measured in this pass, neither was quoted**, and both were measured after every one of the four change commits. The baselines were **re-measured at the start of this pass — 2,432 / 2 and 2,433 / 4 — and matched the documents exactly.** <br><br>**+218 passed and +0 skipped in both configurations, reconciling exactly, per change and per file**: change 1 `tests/test_quotation_switch.py` (**18**, new — the OFF-state golden captured from a `git worktree` of `1d7725a`, its control, both modes, the flip refusals, quotations from either mode raising a PI and a TI under either switch state, the eight seams, the leaf), `tests/test_escaping.py` (**+2**, the script-embed test parametrised over both embeds — product in OFF, library in ON) and `tests/test_import_directions.py` (**+12** rows for `specpick.py`); change 2 `tests/test_quotation_spec_picker.py` (**+7**, 48 → 55 — the install-leg tests retargeted, not deleted, each keeping its old name in its docstring); change 3 `tests/test_po_gap38.py` (**28**, new, most parametrised over both switch states); change 4 `tests/test_approvals_off.py` (**148**, new) and `tests/test_approval_grandfather.py` (**+3**). 18+2+12+7+28+148+3 = **218**. The row-2/row-3 relationship holds unchanged: 2,650 + 1 passed and + 2 skipped = 2,651 / 4. <br><br>⚠ **NO PRINT GOLDEN MOVED.** All sixteen digests in `tests/test_print_golden.py` pass unchanged after every commit. **The OFF-state quotation golden MATCHES**: `/quotation/create` with the switch emptied renders `b467ca97ab34d077` / 87,068 bytes, captured from `1d7725a`'s own code with the date, the catalogue, the address book and the counter fixed — ten blocks, all identical. <br><br>⚠ **`docs/ACCESS_MATRIX.md` MOVED and was regenerated in change 4's commit** — no permission was minted and no route was added (**7 roles · 79 permissions · 132 classified endpoints**, unchanged), but the five `*.approve` rows carry a new **`⊗` switched-off** mark, distinct from `⊘`, and the appendix names the twelve approval endpoints and the constant. <br><br>⚠ **Existing ladder tests were NOT rewritten into OFF checks.** Nine modules run with the ladder ON through the new `conftest.ladder_on` fixture (`test_approval`, `test_approval_b7`, `test_attachments`, `test_measurement`, `test_c1_order_of_working`, `test_merged_ra`, `test_dashboard_boq_ra`, `test_escaping`, `test_entity_fallbacks`) plus one B2 test in `test_auth.py`; every one keeps proving the ladder for the day it returns. <br><br>⚠ **Mutation proofs RUN: the cap, the `{}` path and the stamp** — `accepted()` replaced by the literal approved test lets a claim above the saved sheet through; `feeds_ceiling()` replaced the same way makes the ceiling read `{}` and `ra.py` fall back to the BOQ; the stamp removed makes a record raised now gated the day the ladder returns. All three caught. <br><br>**Records per document type by approval state, counted from the Step 0 dump (the file, not the live database):** charges 5 — all pending, grandfathered; RA bills 7 — all pending, grandfathered, one with one rung already climbed; merged RA 0; tax invoices 1 — pending, grandfathered; purchase orders 3 — 2 pending grandfathered, **1 pending with one rung climbed and NOT grandfathered** (`SF/PO/26-27/0003`, Draft); measurement sheets 2 — both pending, neither grandfathered (`SF/MS/26-27/0001`, `0002`). **Nothing is approved or rejected anywhere.** The **three** records that were PENDING before the switch went off carry no mark and **return to pending when it comes back on**: `SF/PO/26-27/0003`, `SF/MS/26-27/0001`, `SF/MS/26-27/0002`. |

**Item source.** `CLIENT_CHANGES-2.md` only. Count found: **3A ×6 (A1–A6),
3B ×8 (B1–B8), 3C ×6 (C1–C6) = 20.** Matches expectation.

---

## 2. Bars

Only BUILT fills the bar. PARTIAL contributes nothing; BLOCKED contributes
nothing.

```
ALL  ████████████████████  20 of 20 BUILT · 0 PARTIAL · 0 BLOCKED ·  0 NOT STARTED
3A   ████████████████████   6 of 6 BUILT · 0 PARTIAL · 0 BLOCKED ·  0 NOT STARTED
3B   ████████████████████   8 of 8 BUILT · 0 PARTIAL · 0 BLOCKED ·  0 NOT STARTED
3C   ████████████████████   6 of 6 BUILT · 0 PARTIAL · 0 BLOCKED ·  0 NOT STARTED
```

✅ **8 October 2026 — C6 IS BUILT, AND THE BOARD READS 20 OF 20.** The bars
read 19 of 20 · 1 BLOCKED (3C 5 of 6) until this pass. C6 was blocked on one
named decision — CC-2's **Open question 4**, *which is authoritative for labour
cost* — and it was answered, not worked around: Manas, 7 October 2026, *the
installation base rate does not include labour; labour is separate*
(CLIENT_CHANGES.md §0 **forty-seventh** block, which authorises the build, no
charge). ⚠ **Most of what was built is beyond C6's text**, exactly as C2 was:
C6 is two sentences — *planned margin from the BOQ against actual cost from
POs and charges, with the difference shown* — and the billed revenue to date,
the work-order and site-labour rows, the cash section, the register's untagged
line and the `project.pnl` permission are the block's, named there and listed
in §4c rows 36–42. ⚠ **20 of 20 BUILT is a statement about code and tests, not
about delivery**: nothing in this pass is deployed, the Browser? column is
ticked by nobody, and the phase-wide gate below is unchanged. ⚠ **What C6 does
not reconcile is recorded, not hidden** — ABOUT.md §7 gaps 67–71.

⚠ **The extra purchase-order lines are NOT on these bars, and must never be put
on them.** They are not one of CC-2's twenty items — no 3A/3B/3C tag, priced in
neither quotation, requested *after* the 19 August 2026 meeting that produced
the list. §4a carries them, outside the count, and **the defect fix this pass
made to them is outside it too**: cutting 156 invented aliases out of
`po_parts.py` repairs untagged work and does not become tagged by being
repaired. **The denominator is still 20.**

⚠ **THIS SECTION'S PROSE WAS TWO PASSES STALE AND IS REWRITTEN, NOT PATCHED.**
The fourth 29 August pass moved the bars 13 → 15 and the header with them, and
left every paragraph below saying what it said before — the same defect
`tests/test_doc_figures.py` was written to close for the **test figure**, one
field over, on a field that test does not cover. The stale sentence was *"The
board moved 12 → 13, and 3C moved 1/6 → 2/6"*, and it is recorded here rather
than deleted, because a board narrative nobody rewrites is a board narrative
nobody reads.

⚠ **THE BARS DID NOT MOVE THIS PASS, AND THAT IS THE POINT OF IT.** The eighth
pass of 30 August 2026 **corrected two delivered items rather than delivering a
new one**: C4's rate is a day rate and not a monthly salary, and C4/C5's `site`
comes from the address book and not from free text. Both were **our** misreading
of CC-2 rather than a change of mind by the client — CC-2's own note calls
`salary ÷ 8 × hours` *"1× ordinary rate"*, which settles the unit — and both
**mutated live records**. ⚠ **A correction is not a bar.** C4 and C5 were BUILT
and stay BUILT; the board stays at **17 of 20**, 3C stays at **4/6**, and the
denominator stays **20**. Anybody reading a moved bar out of this pass has read
it wrong. The same pass restyled the two register screens the owner has actually
opened, which is a §0 reachability item and on no bar at all.

⚠ **The NINTH pass of 30 August 2026 built NO CC-2 ITEM AT ALL, and this is the
easiest bar to move by accident.** It linked a project to the address book and
gave the address book integrity guards. **Neither is in CC-2**: there is no item
for a project→address join and none for the address book. The join sits
*adjacent to* **C6**, which is **BLOCKED** on Open question 4 and is **not
unblocked by it** — see §5. Both went into **§4c** as work beyond CC-2's text,
rows 16–18. **The board stays at 17 of 20, 3C stays at 4/6, and the denominator
stays 20.**

⚠ **NOR DID THE ELEVENTH PASS, AND IT IS THE HARDEST ONE YET TO READ CORRECTLY.**
It put a **`project_id` on an attendance marking** and split the Site Labour
section into *booked* and *unattributed* groups. That is a **project key on C5's
records and a project-level reading of them**, which looks more like C6 than
anything in this register — and it is not C6. **C6 is *"planned margin from the
BOQ against actual cost from purchase orders and recorded charges, with the
difference shown"*, blocked on whether attendance wages or the installation base
rate is authoritative.** This pass shows **no difference, no margin, no project
total, no net, and no authority**; it records which project a day was worked
for, which is a fact somebody on site knows, and it leaves Open question 4
exactly as open as it found it. §4c rows 22–24. **The board stays at 17 of 20,
3C stays at 4/6, and the denominator stays 20.** ⚠ **Four passes running have
now added to §4c without moving a bar**, and that is the register working rather
than the board being stuck.

⚠ **Every BUILT item was named by an override block, one at a time.** The
26 August 2026 OVERRIDE block in `CLIENT_CHANGES.md` §0 names the five 3B
items; the **27 August 2026** block names A1, A2 and A5 and explicitly refuses
A3; the **28 August 2026** block names A1's widening, A3 and A6; the first
**29 August 2026** block names **C4** and the untagged extra-lines work; the
**third 29 August 2026** block names **C5**, the navigation re-baseline and the
`po_parts.py` alias cutback; the **fourth** names **B6 and B7**; the **fifth**
names **C2 and C1**, the B7 narrowing, and two things carried forward from the
fourth; the **second 30 August 2026** block **AUTHORISES B8 and did not build
it**, and the **third** corrects C4 and C5 and authorises the two register
screens. Everything remaining — **B8**, authorised and unbuilt, and the two
BLOCKED items **C3** and **C6** — is NOT STARTED *and still gated*. A filled bar is not permission to
fill the next one.

✅ **3A IS CLOSED.** The three items that were not BUILT on 27 August each
turned out to be held by a **question**, not by code: A1 by a commercial one
(does A1-as-sold cover an issued order?), A3 by a tax one (is a charge inside
the taxable value?), A6 by a commercial one (should mid-chain editing be
allowed?). All three were put and answered on 28 August. Nobody wrote a line to
unblock them; somebody answered three questions, which is exactly what the
27 August edition predicted would be needed.

⚠ **A6 is BUILT WITH A STATED LIMITATION, which is not the same as BUILT.** The
latest-bill-only restriction was ruled **correct and kept**. A6 is BUILT because
the item as sold is delivered and the limitation is recorded in language the
client can be read; it is **not** a claim that arbitrary-bill editing works.
That is new scope and is priced nowhere. §6-A carries the wording.

📌 **Everything in this section that is ours rather than CC-2's is now listed in
one place: [§4c](#4c-built-beyond-cc-2--the-register).** The individual notes
below are kept exactly as their passes wrote them — this is a pointer, not a
replacement. §4c exists because a fact scattered across five override blocks is
a fact nobody can total, and the question *"what did we build that nobody
specified?"* deserves a single answer.

⚠ **B7 is BUILT, and a subsystem sitting beside it is OURS, unspecced and
unpriced.** CC-2's B7 governs **printing and downloading only**. It says nothing
whatever about editing. `approval.can_modify()` — an approved document is
locked, a part-climbed ladder is locked, a rejected one goes back to its creator
alone, an unstarted one is its creator's — was invented by the fourth 29 August
pass to fill that silence. Building it was right; an approval a later edit can
walk underneath is not an approval. **It is not B7, it is not delivered CC-2
scope, and nobody may cite it as either.** The fifth override block records it.

⚠ **B7's print gate was NARROWED the same day, by two named exceptions.** A
**draft** RA bill prints, carrying its DRAFT overprint, and a **cancelled** one
prints. The overprint is itself the safeguard B7 wants, and a cancelled bill is
the audit record of a withdrawn claim rather than a claim. What B7 reduces to on
an RA bill is now exactly *"an **issued** bill prints only once it is
approved"*. No other unapproved state moved, and the exemption is data on one
document rather than a rule in `can_print()` — a status test in the function
would have leaked to every unapproved draft purchase order.

✅ **3C IS OPEN, and C2 and C1 are the third and fourth items on it to move.**
The previous edition said C2 was *"NOT nearer than it was"* because it needed
an approval concept B6 had not yet supplied. B6 landed, which made C2
**possible**; what made it **authorised** was an override block naming it. The
distinction is the whole of why that note was written and it held.

⚠ **C2 IS BUILT AND MOST OF IT IS OURS.** CC-2's C2 is three lines — *"Raised
from the BOQ. Approved measurements become the source of installation quantity
on RA-Installation."* Two facts, and no more. The ceiling on a measured
quantity, that the ceiling is cumulative across sheets, **which ladder** a
measurement climbs, and that the sheet **prints at all** are every one of them
**ours, unspecced and unpriced**. They are named individually in the fifth
29 August override block. A measurement document without them is a form that
records a number nobody checks — and that does not make them delivered C2.

⚠ **C1 IS BUILT, and the supply leg did not exist before it.** Nothing outside
`challan.py` read `STORE["delivery_challans"]` — not `ra.py`, not the BOQ page.
`BoQ → Delivery Challan → RA-Supply` was two unconnected documents. **Refusing
by URL rather than by hiding a button is ours**: C1 states a domain model and no
mechanism, and B5's rule supplied the mechanism. The two legs are deliberately
asymmetrical — installation gets an ordering guard **and** a quantity ceiling,
supply gets the ordering guard alone, because CC-2 puts no quantity on the
challan arrow and `challan.BLOCK_OVER_DISPATCH` is False on purpose.

⚠ **ONE live RA bill was grandfathered, and the set is closed.** Seven RA bills
exist, one is on the installation leg, and it carries a typed quantity with no
measurement behind it: `SF/RA/26-27/0006`, RA1 on project *Work2*. It keeps its
figures, renders a "Typed quantity" marker **on screen only**, and
`tests/test_measurement_pin.py` fails if an installation bill created after the
pinned moment joins it. **That test is the point of the rule**, and a second
test plants exactly such a bill to prove the sweep can see one.

⚠ **C5 is BUILT and is NOT wired into C6**, and C2 did not change that. It
consumes the employee master and produces a site-wise labour cost displayed
inside its own module and nowhere else, held by an AST test asserting no module
imports it. **C6 stays BLOCKED** on CC-2's Open question 4: attendance-based
wages and the BOQ's installation base rate both represent labour, and
subtracting both counts it twice.

⚠ **The OT multiplier is a SETTING and no literal multiplier is in the
calculation code**, which is CC-2's own requirement. The client's figure is 1×
ordinary rate; statutory overtime is generally twice; hardcoding the first would
make this software compute an **underpayment**. Held by a behavioural test and
by an **AST walk** that fails on a numeric constant in a multiplication or a
division inside `daily_wage()`, `ot_amount()` or `cost_of()`.

**The board moved 15 → 17**, and 3C moved 2/6 → 4/6. Two items moved, and they
are the two the fifth 29 August override block names. ~~**After this, B8 is the
only buildable item left**~~ — C3 is blocked on BQ1 and BQ2, C6 on Open question 4
— and that is emphatically not an authorisation to build it.

⚠ **The struck clause was falsified on 30 August 2026, and by the pass sent to
act on it.** B8 was **authorised** that day (second 30 August override block)
and then **could not be built**: `db.py` persists by snapshot-and-diff and
cannot carry a binary side table, measured three ways in ABOUT.md §4. So B8 was
not "the only buildable item left" — it was the only *authorisable* one, and
buildability is a separate question that nobody had asked of it. **The board
stands at 17 of 20 and no item is buildable today**: C3 and C6 wait on the
owner and the client, and B8 waits on a storage decision the owner has to
take.

---

## 3. What the bars do not say

**The item count does not measure the work.** These twenty items are not
comparable units and the ratio 17/20 is close to meaningless as a measure of
effort remaining. A2 is a column on one form. B5 was a decision applied to every
route in the application, and B8 — the one item left — breaks the storage model
this whole application rests on. **That last clause was written as a prediction
and has now been measured true**: the 30 August pass sent to build B8 stopped on
it without writing a line of attachment code.

**B5 is now built, and it cost less than this section predicted.** The 25 August
edition called it "a decorator on every route function in every module" and the
largest single item in Phase 3. It was built instead as **one central
registry and one `before_request` hook** — `auth.py` is a new file and `app.py`
gained one line; no route function in any other module was touched. The
prediction was wrong about the shape, and the reason is worth keeping: a
decorator scheme fails **open** when somebody forgets one, and default-deny only
works by *absence*, which a decorator cannot express. What the registry costs
instead is a second thing to keep in step with the routes, and
`test_every_endpoint_is_classified` is what pays for it.

~~**3A is now the smallest thing left, and none of it is engineering.**~~
**3A is closed, and the prediction it carried was right.** The 27 August edition
said of the three items still open that *"nobody has to write code to unblock
any of the three; somebody has to answer three questions."* The three questions
were put on 28 August and answered — A1's Draft-only narrowing (commercial), A3's
tax base (statutory), A6's latest-bill-only restriction (commercial) — and all
three items closed in one pass. Two of the answers were *build it*; the third,
A6's, was *the restriction is correct, keep it*, which is why A6 closes as
**built with a stated limitation** rather than by having code written for it.

**Worth keeping about how that went.** The item that cost the previous pass a
day was the one where the code could not tell you the answer: A3 was stopped
because a charge line on a buy-side PO is inside or outside the GST base
depending on **who performs the work**, and there was no existing code path to
read that off. Stopping was right. What unblocked it was noticing that the
document itself settles it — a purchase order is issued **to a named vendor**, so
a line on it is that vendor's consideration by construction, and the third-party
reading describes a cost that would appear on a different document altogether.

Two items now dominate what is left of Phase 3:

- **B8 — file attachments.** The first thing that breaks the storage model.
  There is no `/static`, images are base64 data URIs, and `boq.MAX_JSON_BYTES`
  is 300,000 ([boq.py:192](boq.py#L192)) against a photographed supplier bill
  of 2–5 MB. This is new infrastructure — a real file store, a path on the
  record, a size and type gate, and cascade delete — not a field.
  ⚠ **AUTHORISED 30 August 2026 and still NOT STARTED**, which is a state no
  other item has been in. The blocker is no longer commercial: it is that
  `db.py` cannot carry the payload (ABOUT.md §4), and the fix is a persistence
  decision the owner has to take, not one an agent may take for him.
- **C3 — merged RA.** Blocked before it starts (§5), and the design pass that
  unblocks it has to settle a statutory numbering question the repo currently
  answers both ways.

~~B1/B2/B3/B4 are individually smaller but strictly sequential and strictly
prior: none of 3C can be built until a user exists.~~ **Done — a user now
exists, and 3C is no longer blocked on identity.** It is still gated: the
26 August override covers B1–B5 and nothing else.

**What B6 needs that this pass did not give it.** The gate is **endpoint-level**
(ABOUT.md §7 gap 24). B6's load-bearing rule — *a user cannot approve a record
they created, checked against the record's creator* — is not expressible in
`ROUTE_PERMISSIONS` and must be a per-view guard against `created_by`. Nothing
in this pass makes that check easier; it only makes it possible, by giving
records somebody to have been created by.

---

## 4. Items

### 3A — document and register changes

| Tag | Requirement (short) | Status | Evidence | What is left | Browser? |
|---|---|---|---|---|---|
| **A1** | PO base rate editable | **BUILT** | **Both halves now exist.** At creation: `RATE_PREFILL_FIELD = "supply_base_rate"` [purchase.py:182](purchase.py#L182), rate box on `GET,POST /purchase/from-boq/<boq_id>` and `GET,POST /purchase/from-draft/<draft_id>`, test `test_rates_prefill_from_the_supply_base_rate_and_an_edit_is_what_is_stored` [tests/test_boq_to_po.py:240](tests/test_boq_to_po.py#L240). **On an existing order (new, 27 Aug 2026):** `GET,POST /purchase/edit/<id>` → `purchase.edit_purchase_rates()`, gated by `can_edit_rates()`, arithmetic in `_reprice()`; [tests/test_po_rate_edit.py](tests/test_po_rate_edit.py). Classified `purchase.create` in `auth.ROUTE_PERMISSIONS`. **The Draft-only narrowing was LIFTED on 28 Aug 2026** — `can_edit_rates()` now refuses **only** `Cancelled`, and every reprice that moves a figure writes a `reprice_log` entry (who, when, old rate → new rate, per line that moved) rendered under the order by `_reprice_html()`. **32 tests in that file** (21 before this pass), of which 4 were the narrowing's own and are rewritten with their old assertions kept verbatim in comments. | Nothing for A1. **§6-I is CLOSED.** The narrowing that held this row at PARTIAL is gone and the objection it protected is answered by the record rather than by the refusal — see §6-I. Still deliberately not editable there: quantities, lines, the vendor and the tax **type**, which is a fact about where the vendor is rather than a price. A **Cancelled** order is refused, which is a rule about a void document and not a lifecycle narrowing. | ☐ |
| **A2** | Discount column on final PO | **BUILT** | Per-line discount **percentage**, inside the tax base. `MAX_DISCOUNT_PCT`, `_parse_discount()` and `_line_total()` in [purchase.py](purchase.py); `DS.BUY_COLUMNS` and the `blanks` parameter on `DS.sum_row()` / `DS.total_row()` in [docsheet.py](docsheet.py); `.c-disc` in `PURCHASE_STYLES`; rendered by `view_purchase()`. 22 tests in [tests/test_po_discount.py](tests/test_po_discount.py), of which `test_the_discount_reduces_the_tax_because_it_is_inside_the_tax_base` is the load-bearing one. Golden re-baselined **+942 bytes**, justified field by field. | Nothing for A2. The discount is settable at `/purchase/create` and, for a BOQ-derived order, at `/purchase/edit/<id>` — `_po_lines_from_picked()` writes no `discount_pct`, by design. | ☐ |
| **A3** | Additional charge lines on final PO | **BUILT** | **One repeater, `PO_CHARGE_SLOTS = 4` free-text slots**, on `/purchase/create` and `/purchase/edit/<id>`. `_parse_charges()`, `charges_of()`, `charge_totals()` and the `charges` parameter on `_totals_of()` in [purchase.py](purchase.py); `.chg-*` in `PURCHASE_STYLES`; printed as `DS.sum_row()` rows by `view_purchase()`. Stored as `{"label", "amount", "taxable"}` beside a new `taxable_value` on the record. 25 tests in [tests/test_po_charges.py](tests/test_po_charges.py), of which `test_the_worked_example_from_the_report` is the load-bearing one. Golden re-baselined **+937 bytes**, all of it stylesheet. | **§6-H is CLOSED — the tax question was answered, not worked around.** The charge is **inside** the taxable value: a line on a PO we issue to a named vendor is consideration for that vendor's supply, s.15(2)(c). The exception is expressible anyway — every line carries `taxable`, defaulting to true, and an untaxed line is added **after** tax. ⚠ **One part of CC-2's A3 note is NOT built and is a recorded deviation:** the heads are not seeded in `/settings` and not editable there. Reading them would add a `purchase.py → settings.py` import edge for labels that are already free text. Named in the 28 Aug override block for the client-facing owner to confirm. ~~Also deliberate: no repeater on `/purchase/from-boq` or `/purchase/from-draft`.~~ **Reversed 14 September 2026 by the owner** — the repeater is on both upstream forms, through the same `_charge_section_html()` / `_parse_charges()`; §4a item 1. | ☐ |
| **A4** | Total outstanding on client register | **BUILT** | Computed in `client._client_groups()` from `issued_val` less `received_val` **less `written_off_val`** (new, 27 Aug); rendered on `GET /client/`. Original tests `test_outstanding_counts_issued_bills_only` and `test_receipts_reduce_outstanding_and_an_overpayment_shows_as_credit` [tests/test_client_segregation.py](tests/test_client_segregation.py) untouched; +10 verification tests in [tests/test_client_outstanding.py](tests/test_client_outstanding.py). | Nothing for A4 itself, and **§6-D is now closed on its presentational half**: `OUTSTANDING_CAVEAT` states under the figures that Outstanding is internal and that no credit note stands behind a write-off, which is what CC-2's A4 note asks for in as many words. The **arithmetic** half of §6-D is still open — see A5's row and §6-D. | ☐ |
| **A5** | Write-off / adjustment on a payment | **BUILT** | A `write_off` amount on the receipt record, written by `receipt.new_receipt()` and `receipt.edit_receipt()`, validated in `receipt._validate()`, summed by `ra.written_off_against()` and subtracted in `ra.outstanding_of()`. Visible on the receipts ledger, the bill's receipts panel, the form's facts block and the client register. 21 tests in [tests/test_receipt_write_off.py](tests/test_receipt_write_off.py). | Nothing for A5 as CC-2 specifies it. **Two things worth knowing rather than left silent:** it is a field *on a payment*, so a standalone write-off against a bill with no payment at all is not expressible — CC-2 words A5 that way and this follows it. And it is **not** a credit note: no document, no number series, stated on the form itself. | ☐ |
| **A6** | RA edit and delete — draft only | **BUILT** *(with a stated limitation)* | **Not one line of `ra.py`'s lifecycle logic was touched on 27 or 28 August.** All three routes exist and are gated: `GET,POST /ra/cancel/<id>` by `can_cancel()`, `GET,POST /ra/edit/<id>` by `can_edit()`, `GET,POST /ra/delete/<id>` by `can_delete()`. **Verified end to end on 28 Aug 2026**, driven through `/ra/create` → `/ra/edit` → `/ra/print` and `/ra/delete` rather than against the gate functions: 11 tests in [tests/test_ra_edit_delete.py](tests/test_ra_edit_delete.py), covering the edit reaching the printed bill, the delete freeing the quantity it claimed, and the number being reused where a cancelled one stays spent. What **did** change is `frozen_reason()` and `can_delete()`'s frozen branch, which now explain why and name cancelling forward. | ⚠ **The latest-bill-only restriction STAYS, and that is the stated limitation — see §6-A.** It was put up as a candidate for lifting and was ruled **correct behaviour, not a shortfall**: RA bills are cumulative, so editing bill 3 while bill 5 exists corrupts every claim downstream of it. **Arbitrary-bill editing is NEW SCOPE** and is priced nowhere. Nobody may record the limitation as a defect owed to the client. | ☐ |

### 3B — users, access and approvals

⚠ **Nothing in this section changed build state on 27 August 2026** — across
three passes that day. The first escaped user text everywhere it reaches HTML
and **attacked** the layer B1–B5 shipped; the second added break-glass password
recovery and a second Owner; the third attacked `/users/*` as a Director and
**found a privilege escalation**. None of them built a Phase 3 item and none
started anything gated. B1–B5 stay BUILT, B6–B8 stay NOT STARTED and gated.
*(Superseded twice since: B6 and B7 were built on 29 August 2026, and B8 was
authorised — though not built — on 30 August 2026. Kept as it stood.)*
What changed is how much of B1–B5 is *verified* rather than asserted, and that
is recorded in the B1, B3, B5 and B6 rows below.

⚠ **A BUILT item can still be wrong.** B3 was marked BUILT on 26 August with
`_may_grant()` cited as the thing that holds it, and it did hold the door it was
written for. The escalation found on 27 August walked through a **different**
door on the same page — the password field — which no cell in this table had
ever claimed anything about. **Read a BUILT row as "this exists and these tests
hold it", never as "this was attacked".** [STATE.md §1.12](STATE.md) is the plain-English account;
[docs/ACCESS_MATRIX.md](docs/ACCESS_MATRIX.md) is the generated 7×79 grid, with
every cell marked specification-or-derivation.

**B1–B5 built 26 August 2026** in [auth.py](auth.py) (1,670 lines), under the
dated **26 August 2026 OVERRIDE** in `CLIENT_CHANGES.md` §0. The application is
now closed: `auth.enforce(app)` [app.py:158](app.py#L158) installs a single
`before_request` gate that refuses **any** of the **132** endpoints not classified in
`auth.ROUTE_PERMISSIONS` [auth.py:236](auth.py#L236).

The `SECRET_KEY` demo fallback recorded here on 25 August is **gone**:
`auth.resolve_secret_key()` [auth.py:70](auth.py#L70) reads
`SAMRUDDHI_SECRET_KEY`, then `SECRET_KEY`, then a gitignored `secret_key.txt`,
with no hardcoded fallback. ABOUT.md §7 gap 8 is closed.

~~**B6, B7 and B8 remain NOT STARTED and remain gated.**~~ **B6 and B7 were BUILT on 29 August 2026 (fourth pass) under the fourth override block of that date; B8 alone remains NOT STARTED and gated.** The struck sentence is kept rather than deleted because it stood through a pass that made it false — the same staleness §2 above records of itself.

⚠ **And the replacement sentence has itself gone half-stale, on 30 August 2026.** B8 is **no longer gated** — the second override block of that date authorises it. It is **still NOT STARTED**, for a reason that is now technical rather than commercial: see its row below and ABOUT.md §4. Recorded here rather than by editing the sentence above, for the reason that sentence itself gives.

⚠ **Two deliberate deviations from CLIENT_CHANGES-2.md**, both decided by the
client-facing owner before code was written and both recorded in the override
block: B5's two-stage audit-mode rollout was collapsed into immediate
enforcement (with the logging half kept as a condition), and B3's **Owner** tier
ships as a seventh role beside B4's six. Do not read either as spec drift.

| Tag | Requirement (short) | Status | Evidence | What is left | Browser? |
|---|---|---|---|---|---|
| **B1** | user accounts and login | **BUILT** | `users` collection [store.py:44](store.py#L44), persisted via [db.py:75](db.py#L75). `GET,POST /login` `auth.login()` [auth.py:944](auth.py#L944); `GET,POST /logout` [auth.py:990](auth.py#L990) (GET confirms, POST destroys); `GET,POST /setup` [auth.py:1090](auth.py#L1090); `GET,POST /account` [auth.py:1025](auth.py#L1025). Hashing is `werkzeug.security` — `create_user()` [auth.py:508](auth.py#L508). `SECRET_KEY` moved: `resolve_secret_key()` [auth.py:70](auth.py#L70). Bootstrap also non-interactive: [tools/seed_users.py](tools/seed_users.py). Tests: `test_a_correct_password_signs_in`, `test_a_wrong_password_does_not`, `test_a_deactivated_user_cannot_sign_in`, `test_logout_needs_a_post`, `test_the_demo_secret_key_is_gone_from_the_codebase` [tests/test_auth.py](tests/test_auth.py). | Nothing for B1. ✅ **§7 gap 21 is closed (27 Aug 2026)** — it needed a decision, the decision was *both*, and the install had already walked into the failure it described: the seeded Owner's password was recorded nowhere. [tools/set_password.py](tools/set_password.py) is the break-glass CLI and a **second active Owner** is the operational half. **§7 gap 22 is still open** — no rate limiting on `/login`, still not a code fix until a decision is taken. <br><br>✅ **27 Aug 2026:** `/login`'s username-enumeration **timing** oracle is closed (§7 gap 25) — a real username took 70 ms to reject and an unknown one 0.3 ms, **239x**, because only the real one hashed. The not-found path now hashes against `_DUMMY_HASH`; measured 1.00x. Gap 22 is **narrowed, not closed**. | ☑ |
| **B2** | permissions are named strings, minted in code | **BUILT** | **79** permissions in `auth.PERMISSIONS` (61 when this row was written; the figure is measured off the catalogue each pass and this one had gone two passes stale) [auth.py:120](auth.py#L120), each with a label and display group, derived from `app.url_map`. Roles are editable data: `GET,POST /roles/edit/<id>` [auth.py:1562](auth.py#L1562) renders checkboxes over the catalogue. The client cannot mint a string — `_posted_permissions()` [auth.py:1514](auth.py#L1514) drops anything not a catalogue key. Effective permissions are the **union** of roles: `permissions_of()` [auth.py:540](auth.py#L540). Tests: `test_a_role_cannot_be_given_a_permission_that_does_not_exist`, `test_editing_a_role_takes_effect_without_signing_in_again`, `test_every_catalogue_permission_gates_something` [tests/test_access_control.py](tests/test_access_control.py). | Nothing for B2. **Deviation from CC-2's wording:** the assignment surface is `/roles`, not `/settings`. `/settings` is the company-identity form and mixing an access matrix into it would put a lockout one mis-click from a bank-details save. | ☑ |
| **B3** | Owner / Admin split | **BUILT** | Modelled as *"Owner is exactly whoever holds `admin.roles`"* — `is_owner()` [auth.py:557](auth.py#L557) — so there is no tier field to disagree with the permissions beside it. Only an Owner may grant an Owner role: `_may_grant()` [auth.py:1150](auth.py#L1150). The last active Owner cannot be deactivated **or edited out of the tier**: `_would_strand_install()` [auth.py:1169](auth.py#L1169). Role floors: `_role_edit_refusal()` [auth.py:1197](auth.py#L1197). Tests: `test_the_last_owner_cannot_be_deactivated`, `test_the_last_owner_cannot_edit_their_own_owner_role_away`, `test_an_admin_cannot_grant_themselves_the_owner_role`, `test_an_admin_can_still_create_an_ordinary_user`, `test_the_owner_role_cannot_lose_the_permission_that_defines_it`. | ✅ **27 Aug 2026:** the recovery hole is closed. *"More than one Owner is permitted and untested in anger; a single-Owner install has no recovery path if that password is lost"* — that was written the day before this install proved it, and it is no longer true of this install: **two active accounts hold `admin.roles`**, either can reset the other at `/users/edit/<id>`, and [tools/set_password.py](tools/set_password.py) is the path back in when neither can sign in. Both were driven through the real `/login` against live MySQL — 33 of 33 checks. ⚠ **Still open:** password reset is **undocumented for the client** — `/account` says only *"an Owner sets a new password for you"*. That is the half of §7 gap 21 this pass did not close, and it is a client-facing writing job, not code. <br><br>🔴 **27 Aug 2026, the day's third pass: the tier split had a hole in it, and it was the password field this row had just finished celebrating.** `/users/edit/<id>` sets a password for any account `admin.users` can load. A **Director-only** account set the **Owner's** password, changed no role, signed in as the Owner and reached `/roles` with a 200 — the one page B3 says they may never reach. Four more of the same shape got through: the Owner role taken **off** a spare Owner, an Owner deactivated, a dormant Owner reactivated, and a limited `admin.users` role conferring `charge.*` it does not hold. ✅ **Closed in the same pass.** `_may_grant()` [auth.py:1181](auth.py#L1181) now tests the **whole** permission set of every role assigned, not just `admin.roles`; `_may_administer()` [auth.py:1227](auth.py#L1227) is its mirror and refuses any change to an account holding a permission the actor lacks; `_administer_refusal()` [auth.py:1272](auth.py#L1272) renders and **logs** it. Guards `/users/edit`, `/users/deactivate`, `/users/activate`, GET and POST. 17 tests in [tests/test_privilege_escalation.py](tests/test_privilege_escalation.py), **7 failing against the pre-fix code**. §7 gap 26; [STATE.md §1.14](STATE.md). 📌 **Tightened past the letter of B3**: a Director can no longer administer an Owner account at all, which B3 does not ask for — the reasoning is in gap 26. | ☑ |
| **B4** | roles as discussed | **BUILT** | Seven builtin roles seeded idempotently by `ensure_builtin_roles()` [auth.py:469](auth.py#L469) from `BUILTIN_ROLES` [auth.py:392](auth.py#L392) — B4's six plus B3's Owner. Multi-role assignment is a checkbox list on `/users/create` and `/users/edit`; effective permissions are the union. HR restriction applied literally to `charge.*`, the wages ledger being the only employee data the app holds. Tests: `test_the_six_client_roles_and_the_owner_are_seeded`, `test_hr_information_is_kept_from_sales_purchase_and_accounts`, `test_permissions_are_the_union_of_several_roles`, `test_re_seeding_does_not_undo_an_owners_edit`. | ⚠ **The per-role permission sets are a derived starting position, not a client instruction.** CC-2 carries **no per-role grid** — B4 names the roles and states one restriction. Walk the seven roles through with the client. HR's real surface arrives with C4 (employee master); until then HR holds only the charge ledger. | ☑ |
| **B5** | default deny, rolled out in audit mode | **BUILT — with a recorded deviation** | Central registry `ROUTE_PERMISSIONS` [auth.py:236](auth.py#L236) classifying all **233** endpoints (72 when this row was written; **227 until 26 November 2026, when the BOQ running account and the tax-invoice list added three** — `/ra/refresh-balance/<id>` under the EXISTING `ra.edit`, `/receipt/statement` under the EXISTING `receipt.view` and `/tax-invoices/` under the EXISTING `invoice.view`; no permission minted and **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 ninety-second block, prod hotfix); **225 until 25 November 2026, when the price summary page added two** — `/boq/print/<id>/orientation` under the EXISTING `boq.print` and `/quotation/print/<id>/orientation` under the EXISTING `quotation.edit`, the Portrait / Landscape switch on each print; no permission minted and **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 ninetieth block); **224 until later on 23 November 2026, when deleting a DRAFT payslip added one** — `/payroll/slip/<id>/delete`, under the EXISTING `payroll.delete`, Draft only for everybody; the same block moved `payimport.delete_import` out of `OWNER_ONLY` (HR may take out her own import); no permission minted and **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 eighty-sixth block, no charge); **223 until 23 November 2026, when the bulk assign of existing attendance added one** — `/attendance/assign-projects`, under the EXISTING `labour.assign` and Owner-only through the new `auth.OWNER_ONLY_PAGES` (checked in `_gate()` and `can_reach()`); no permission minted and **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 eighty-fifth block, no charge); **219 until 13 November 2026, when payslip selection added three** — `/payroll/print-selected`, `/payroll/issue-selected` and `/payroll/create-selected`, under the EXISTING `payroll.view`, `payroll.issue` and `payroll.edit`; no permission minted and **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 seventy-third block, no charge); **218 until 6 November 2026, when the address merge added one** — `/address/merge/<id>`, under the existing `address.delete`, no permission minted, in `auth.PERMISSION_ONLY_DESTROYS` (CLIENT_CHANGES.md §0 seventieth block); **no Phase 3 item's state changed**; **216 until 5 November 2026, when labour into the project P&L added two** — `/attendance/unassigned` and `/attendance/assign`, under **one permission minted for them**, `labour.assign` (Owner + Director), which gates nothing else; **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 sixty-sixth block, charged new scope); **215 until 2 November 2026, when the BOQ's in-place edit added one** — `/boq/edit/<id>`, under the EXISTING `boq.create`; the same pass minted ONE permission, `invoice.edit_issued` (Owner + Director), which re-gates three EXISTING endpoints rather than adding any; **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0, 2 November 2026 block, Parts 2 and 3); **212 until later on 31 October 2026, when extra lines from Excel on the proforma added three** — `/import/proforma`, `/import/proforma/<token>` and `/import/proforma/<token>/apply`, under the EXISTING `proforma.create`; no permission minted and **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 sixty-fourth block, Part 5); **211 until later on 31 October 2026, when the quotation edit added one** — `/quotation/edit/<id>`, under the EXISTING `quotation.create`; no permission minted and **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 sixty-fourth block, Part 2 — `quotation.py`'s fifth narrow unfreeze); **208 until later on 31 October 2026, when edit after issue added three** — `/invoice/edit/<id>` (under the EXISTING `invoice.create`), `/ra/edit-text/<id>` and `/merged/edit/<id>` (under the EXISTING `ra.edit`); no permission minted and **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 sixty-fourth block, Part 2); **207 until 31 October 2026, when the proforma edit added one** — `/proforma/edit/<id>`, under the EXISTING `proforma.create` (the tier its Pictures and HSN pages already use); no permission minted and **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 sixty-fourth block, Part 1); **203 until later on 29 October 2026, when the HSN fill added four** — `/boq/hsn/<id>`, `/proforma/hsn/<id>`, `/invoice/hsn/<id>` and `/ra/hsn/<id>`, each under the EXISTING create or edit permission of the document it belongs to (`boq.create`, `proforma.create`, `invoice.create`, `ra.edit`), so none grants access a reader did not already have; no permission minted and **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 fifty-ninth block, A1); **202 until 29 October 2026, when RA · Supply & Installation added one** — `/raboth/create`, under the EXISTING `ra.create`, the same permission its two halves already need, so the route grants no access either of them does not; no permission minted and **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 fifty-eighth block, item 6); **200 until later on 29 October 2026, when staff access added two** — `/access/` and `/access/<id>`, under the EXISTING `admin.users`; no permission minted (CLIENT_CHANGES.md §0 fifty-sixth block); **183 until 29 October 2026, when the payslip added seventeen** — thirteen `/payroll/` routes and four `/payroll/import/` routes, under **five permissions minted for them** (`payroll.view`, `payroll.edit`, `payroll.issue`, `payroll.import`, `payroll.delete`; Owner, Director and HR), two of the routes Owner-only; **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 fifty-fifth block, charged new scope); **182 until 27 October 2026, when the attendance search added one** — `/attendance/search`, under the muster's EXISTING `attendance.view`; no permission minted and **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 fifty-fourth block, item B); **149 until the merge of 23 October 2026, which brought in the laptop line's thirty-three** — twenty-seven from Import from Excel on every other document (18 October 2026, `/import/<kind>`, `/import/<kind>/<token>` and `/import/<kind>/<token>/apply` for nine kinds, each under its document's EXISTING create permission, CLIENT_CHANGES.md §0 forty-eighth block), four from pictures beside a line (21 October 2026, under the EXISTING `proforma.create`, `purchase.create`, `po.edit` and `spec.edit`, the forty-ninth block) and two from the proforma and the tax invoice raised FROM a BOQ (22 October 2026, under the EXISTING `proforma.create` / `invoice.create`, the fifty-first block); no permission minted and **no Phase 3 item's state changed**; **139 until 5 October 2026, when work orders added ten** — the `/wo/` register, create, import (two), view, print, edit, issue, cancel and delete, every one under the buy-side purchase order's EXISTING `purchase.*` permission for the same action, `workorder.delete_wo` Owner-only beside `purchase.delete_purchase`; no permission minted and **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 forty-first block); **135 until later on 29 September 2026, when GSTIN auto-fill added four** — `/address/gst/captcha` and `/address/gst/lookup` under the EXISTING `address.create`, and `/address/edit/<id>/gst/captcha` and `/address/edit/<id>/gst/lookup` under the EXISTING `address.edit`, a pair per form because this registry maps one endpoint to one permission; no permission minted and **no Phase 3 item's state changed** (CLIENT_CHANGES.md §0 thirty-fifth block); **132 until 29 September 2026, when Import BOQ from Excel added three** — `/boq/import`, `/boq/import/<token>` and `/boq/import/<token>/form`, all under the EXISTING `boq.create`, no permission minted and **no Phase 3 item's state changed** (new chargeable scope outside MG/SF/2026-06, CLIENT_CHANGES.md §0 thirty-fourth block); **127 until 23 September 2026, when the universal delete rollout added five** — `/boq/delete`, `/quotation/delete`, `/proforma/delete`, `/purchase/delete` and `/invoice/cancel` — each under a permission **minted for it**, unlike the thirteen below; 111 until the fourth pass of 30 August 2026 added the address book's view page and its two archive routes; **114 until 2 September 2026, when B8 added six and C3 added seven** — B8's three per attachment parent type under `charge.*` / `receipt.*`, and C3's five merged-document pages plus its two approval endpoints under `ra.*`; **all thirteen under permissions that already existed and NEITHER item minted one**); single hook `_gate()` [auth.py:669](auth.py#L669) installed by `enforce()` [auth.py:740](auth.py#L740) at [app.py:158](app.py#L158). **Absence refuses** — proved, not claimed, by `test_an_unregistered_endpoint_is_refused`. The sweep CC-2 asks for is `test_every_endpoint_is_classified`, over `app.url_map`; `test_no_non_public_endpoint_is_reachable_without_a_session` sweeps every endpoint anonymously. 13 tests in [tests/test_access_control.py](tests/test_access_control.py). | ⚠ **Audit mode was not run.** CC-2 asks for log-only then flip; this enforces from the start, by decision recorded in the override block. **The logging half was kept as the condition of that decision** — every refusal records user, endpoint, permission and reason to `REFUSAL_LOG` [auth.py:626](auth.py#L626) and `app.logger`, readable at `GET /access-log` [auth.py:1604](auth.py#L1604). Also: the registry is **endpoint-level only** — §7 gap 24, which B6 inherits. <br><br>✅ **27 Aug 2026, verified by attack rather than by its own tests.** Eleven adversarial probes in [tests/test_access_control_adversarial.py](tests/test_access_control_adversarial.py); **nine clean, two holes**. Forged/unsigned cookies refused, deactivation and role edits landing on the next request, all 7 roles correct on every admin URL by direct hit, every lockout guard refusing a direct POST, `/setup` refusing a POST, no error page rendering before the gate, a route added to the live `url_map` refused even to an Owner, and the refusal log carrying no credentials. The holes were the timing oracle (B1's cell) and **§7 gap 24b** — `POST /projects/view/<id>` wrote under the read permission `project.view`, because one endpoint carries one permission across both methods. Fixed with a per-view guard; a sweep now fails on any future rule that accepts POST under a `*.view` permission. <br><br>✅ **27 Aug 2026, third pass: the registry now also decides what is *shown*.** `can_reach(endpoint)` [auth.py:726](auth.py#L726) answers the gate's question from the same `ROUTE_PERMISSIONS` dict, and every nav entry and dashboard card is drawn only when it says yes — so a user is no longer offered fifteen doors, eleven of which refuse. **Derived, not listed:** `dashboard.py` names no permission id in code at all (asserted from its AST), and `test_can_reach_agrees_with_the_gate_on_every_endpoint_for_every_role` sweeps 7 roles × every classified GET endpoint comparing prediction with what the gate actually did. **Hiding did not replace anything:** every hidden card is hit by URL for every role and must still refuse, with a control requiring the visible ones to open. 49 tests in [tests/test_nav_visibility.py](tests/test_nav_visibility.py), 31 failing against the pre-pass code. [STATE.md §1.16](STATE.md); the figures on `/` are **not** filtered and that is [ABOUT.md §7 gap 27](ABOUT.md), open. | ☑ |
| **B6** | approvals | **BUILT** | New bottom-of-graph module [approval.py](approval.py), imported by the four approvable document modules and importing none of them. Both ladders read off CC-2 and **the difference between them kept**: charges are `("director", "operation-head", "hr")` with `sequential=True` — CC-2 writes *"in sequence"* — and RA / Tax Invoice / PO are `("operation-head", "director")` with `sequential=False`, because CC-2 writes *"Operations Head + Director"* with no ordering word. Any one Director's approval satisfies the Director rung. Eight endpoints (`approve_<key>` / `reject_<key>`) minted from `approval.DOCUMENTS` and classified individually in `auth.ROUTE_PERMISSIONS`; four permissions minted; `docs/ACCESS_MATRIX.md` regenerated and moved **only** in those four rows. **34 tests** across [tests/test_approval.py](tests/test_approval.py) (24) and [tests/test_approval_grandfather.py](tests/test_approval_grandfather.py) (10). <br><br>⚠ **THE CREATOR GUARD IS WHY THE MODULE EXISTS.** This document's previous edition recorded that `ROUTE_PERMISSIONS` cannot carry a per-record condition, and B6's load-bearing rule is exactly one. So it is a per-view check, written **once** in `can_approve()`, and an AST test asserts every approval view reaches it. It is checked against the **record's creator**, never the approver's role — CC-2's own reason being that union permissions defeat the ladder, and a role test cannot see a union. CC-2's worked example (*"a user holding both Sales Manager and HR"*) is built and asserted. <br><br>⚠ **`created_by` MUTATED LIVE RECORDS.** `tools/backfill_created_by.py` ran against the live database and marked **15 records** — **5 charges, 7 RA bills, 1 tax invoice, 2 purchase orders** — as predating the approval system, pinned at `2026-08-29 19:55` in `STORE["settings"]["approval_migration"]`. Grandfathered records **are** approvable, because the creator guard cannot apply where there is no creator, and they say so on screen and never on paper. **The pin is the deliverable, not the backfill**: `test_approval_grandfather.py` fails if any record created after that moment lacks a creator or carries the mark. <br><br>⚠ **THE LADDER IS SWITCHED OFF IN CODE from 12 September 2026** — `approval.LADDER_ON = False`, read through `approval.ladder_on()`, for a trial period; 3B.05–3B.07 deferred under MG/SF/2026-06 as sequencing (CLIENT_CHANGES.md §0, twenty-eighth block). **Built code stays and this row does not move.** Every approve/reject route is refused for everyone, an Owner included, nothing can reach `approved` or `rejected`, the `*.approve` grants are frozen on `/roles` and marked `⊗` in the matrix, and every record raised while off is stamped `raised_while_approvals_off` at create so it is never gated or queued when the ladder returns. Records pending before the switch went off return to pending. ABOUT.md §2i; `tests/test_approvals_off.py`; this file's own tests run with the ladder ON through `conftest.ladder_on`. | Nothing of B6 as CC-2 words it. **Three things to know rather than discover, all OURS and all flagged:** ⚠ **One user may not climb two rungs of the same ladder.** CC-2 does not say it; B4 lets one user hold several roles, so without it a Director-and-HR user climbs two thirds of the charges ladder alone — CC-2's own "union permissions defeat the ladder" failure by another route. ⚠ **The Owner satisfies any rung** (B3: "Everything") and stays bound by the creator guard and the one-rung rule, which is what keeps "Everything" from meaning "alone". ⚠ **The RA / Tax Invoice / PO pair is UNORDERED**, read off CC-2's omission of "in sequence". If the client wants it ordered it is a one-word change. | ☐ |
| **B7** | unapproved documents are view-only | **BUILT** | `approval.can_print()` gates `GET /ra/print/<id>` [ra.py](ra.py) and refuses **by URL** with the reason, not by hiding the Print button. `approval.print_block()` supplies B7's second bullet — a `@media print` stylesheet that blanks the page — and an **approved** document emits nothing at all, which is why **not one digest in [tests/test_print_golden.py](tests/test_print_golden.py) moved**: all 11 golden tests pass against baselines that were re-measured, not re-baselined. A grandfathered document prints, for the reason the whole grandfather rule exists. **30 tests** in [tests/test_approval_b7.py](tests/test_approval_b7.py) (24 before this pass). <br><br>⚠ **NARROWED 29 August 2026 (fifth pass) by TWO NAMED EXCEPTIONS, and by no others.** `approval.DOCUMENTS["ra"]["print_exempt_states"] = ("draft", "cancelled")` — a **draft** RA bill prints carrying its DRAFT overprint, and a **cancelled** one prints. What B7 reduces to on this document is now exactly *"an **issued** bill prints only once it is approved"*, which is the document B7 is about. Pending, part-climbed and rejected all still refuse by URL on an issued bill, and every unapproved document of the other four types still refuses whatever its own status field says. The exemption is **data on one document, not a rule in `can_print()`**: `purchase.PO_STATUSES` also carries "Draft" and "Cancelled", so a status test in the function would have silently exempted every unapproved draft purchase order. <br><br>⚠ **`/invoice/view/<id>` and `/purchase/view/<id>` HAVE NO SEPARATE PRINT ROUTE** — they render the A4 sheet itself. B7's first bullet assumes view and print are different URLs, which is true of the RA bill and false of these two; gating them would refuse the viewing B7 explicitly permits. **So B7's second bullet is the whole gate there** and the route stays open. That is a finding about this application's shape, not a choice. <br><br>⚠ **THE LADDER IS SWITCHED OFF IN CODE from 12 September 2026** — an undecided document prints and downloads (B8 reads the same gate); the DRAFT overprint and a CANCELLED bill print as before B7; a record already APPROVED or REJECTED behaves exactly as today. `approval.can_print()` consults the switch AFTER the decided branches. **This row does not move.** ABOUT.md §2i. | ⚠ **B7 SAYS NOTHING ABOUT EDITING. `approval.can_modify()` IS OURS, UNSPECCED AND UNPRICED, AND IT IS NOT PART OF DELIVERED B7.** CC-2's B7 governs **printing and downloading only** — *"an unapproved document may be viewed, but not printed or downloaded"*, the print and download routes gated, and a print stylesheet so `Ctrl+P` does not walk round the gate. That is the whole of the item. **Nobody may cite `can_modify()` as a delivered CC-2 requirement or as work MG/SF/2026-02 covers.** The fifth 29 August override block records it by name, on the fifth pass's own disclosure. Building it was right — an approval a later edit can walk underneath is not an approval — and that does not make it specified. <br><br>⚠ **The rules themselves.** Who may edit before submission, whether an approved document may be changed, whether a rejected one returns to editable — CC-2 settles none of the three. Our rules, each the restrictive reading bar one: **approved is locked**; **part-climbed is locked**; **rejected returns to its creator only** — ⚠ the one place the restrictive option was *not* taken, because "no" strands the record: an issued RA bill that is rejected also cannot be deleted (`can_delete()` refuses an issued bill) and cannot be printed. <br><br>✅ ~~**TWO COLLISIONS WITH EXISTING DELIBERATE DESIGN, both carried as open questions.**~~ **BOTH ANSWERED on 29 August 2026 by the fifth override block, the same day they were raised** — and the history is kept rather than deleted, because the way it went is the point. The strict reading gated the printed **DRAFT working copy** and the **CANCELLED** record that morning; both were readmitted that evening. The reasoning: the DRAFT overprint *is* the safeguard B7 wants, so gating the print removed the safeguard's purpose along with it; and a cancelled bill is not a claim but the audit record of a withdrawn one, and a record that cannot be produced is not a record. A test asserts the overprint renders on **every** draft print — plain, pending **and rejected** — because a draft that printed clean would be worse than either reading. ⚠ **A rejected DRAFT prints, and that ordering is OURS**: lifecycle state and approval state are orthogonal, the exemption is checked before the rejected clause, and the block's wording admits both readings. <br><br>⚠ **`/purchase/<id>/update` is deliberately NOT gated** — it changes no figure, and locking a goods receipt behind an approval ladder would stop a storekeeper recording a delivery that has physically happened. | ☐ |
| **B8** | file attachments | **BUILT** | [attachment.py](attachment.py) (817 lines), 2 September 2026, under the **first override block of that date** — which is also the block that took the storage decision the row below had been waiting on since 30 August. **Files on disk, path on the record**, which is CC-2's own wording: the pass did not depart from the specification, it **returned** to it, and the 30 August BLOB choice was the departure. Store at `attachment.root()` — `<repo>/attachments/`, gitignored, overridable with `ATTACHMENT_DIR`, **served by no static route** because this app has none. `STORE["attachments"]` is an ordinary JSON collection in `db.COLLECTIONS` holding `filename`, a **relative** `stored_path`, `size_bytes`, the **sniffed** `mime_type`, `parent_type` + `parent_id`, `uploaded_by`, `uploaded_at` and a `sha256`. **Type by magic bytes** (`SIGNATURES`) — never the extension, never the browser's `Content-Type`. **5 MB cap** checked before anything reaches the store. **Compulsory on a charge at two doors** — `new_charge()` refuses without a file, and `_do_delete()` refuses to remove the last one. **Optional on a receipt.** **Cascade** from both parents deletes the **file and the row**. **38 tests** in [tests/test_attachments.py](tests/test_attachments.py). ABOUT.md §3 (Attachment) and §4. | ⚠ **Not enforced on an EDIT — the grandfather rule.** Every charge raised before 2 September 2026 has no attachment, and requiring one to fix a typo would mean finding a two-month-old paper bill first. Same reasoning as `approval.is_grandfathered()`. The requirement is not weakened for new charges. <br><br>⚠ **B7 applied to the download is OURS, not CC-2's** — recorded in §4c. An unapproved charge's attachment **views inline** and refuses only the raw download, through `approval.can_print()` rather than a second copy of the rule. <br><br>⚠ **"Reject before anything touches disk" is true of the STORE, not of the machine.** Werkzeug spools a large upload to its own temporary file while parsing the request, before any application code runs; that is upstream of every view here and cannot be intercepted without replacing the request stream factory app-wide. What is guaranteed is that an over-cap file never enters the attachment store and never gets a row. <br><br>⚠ **A `mysqldump` is no longer a complete backup.** The metadata rows are in the dump and the **files are not** — `backups/` and `attachments/` are two directories now, and a restore from the dump alone gives rows pointing at files that do not exist. First time this has been true of this application. ✅ **CLOSED 3 September 2026 (thirteenth pass), under the first §0 block of that date.** `tools/backup_db.py` now writes a **pair** under one stamp and one label — `<stem>.sql` and `<stem>-attachments.zip` — reading the store through `attachment.root()` so a relocated `ATTACHMENT_DIR` is followed rather than missed, storing paths **relative** to that root, and writing the zip **even when the store is empty** because an absent file cannot be told apart from a snapshot that failed. `--restore-attachments` is the other half: **additive**, and it re-validates every member against the root. **Proved by restore, not by a green test** — a nested file was planted, the pair taken, the whole directory destroyed, and the file came back at the same relative path with the same sha256. **13 tests** in [tests/test_backup_attachments.py](tests/test_backup_attachments.py), three of them mutation-checked against the source — and **one of those tests was VACUOUS as first written**, passing against exactly the absolute-path archive it forbade, which the mutation is the only reason anybody knows. <br><br>⚠ **The single-leg `tax_invoice_ref` gap is untouched** and is not B8's. | ☑ |

### 3C — measurement, labour cost and project result

| Tag | Requirement (short) | Status | Evidence | What is left | Browser? |
|---|---|---|---|---|---|
| **C1** | order of working | **BUILT** | Both legs, refused **by URL**. `ra._c1_refusal()` gates `GET,POST /ra/create`: the installation leg needs an **approved** measurement on the BOQ's revision chain (`measurement.has_approved_measurement()`), the supply leg needs a delivery challan on it (`ra.challan_exists()`, reading `STORE["delivery_challans"]` directly). `/boq/view` draws each RA chip only when its step exists — **presentation, not the gate**. **21 tests** in [tests/test_c1_order_of_working.py](tests/test_c1_order_of_working.py), every one of them requesting the address directly and **including the POST**, because a GET refusal with an open POST is not a gate. Both guards were proved to fail when the guard was removed. <br><br>⚠ **THE SUPPLY LEG DID NOT EXIST BEFORE THIS PASS.** Nothing outside `challan.py` read `STORE["delivery_challans"]` — not `ra.py`, not the BOQ page — and `challan → ra` was refused at AST level. The previous edition's *"two unconnected documents rather than a chain"* was exactly right, and this is the whole of the link. `ra → challan` is now refused too: the existence check is a dict lookup, not a module. | Nothing for C1 as CC-2 words it. **Three things to know rather than discover:** ⚠ **Refusing by URL is OURS.** C1 states a domain model and no mechanism; B5's rule supplied it. ⚠ **The two legs are deliberately asymmetrical** — installation gets an ordering guard **and** a quantity ceiling, supply gets the ordering guard **alone**, because CC-2 puts no quantity on the challan arrow and `challan.BLOCK_OVER_DISPATCH` is False on purpose, so dispatch figures are a warning and not tight enough to cap somebody's money. ⚠ **The guard is on raising a NEW claim.** An existing bill keeps its typed quantity and renders; widening it would strand live records. §6-L. | ☐ |
| **C2** | measurement document | **BUILT** *(and most of it is OURS — read the next column)* | New module [measurement.py](measurement.py) and a `measurements` collection in [store.py](store.py) and [db.py](db.py). Six routes — `GET /measurement/`, `GET,POST /measurement/create?boq=`, `GET /measurement/view/<id>`, `GET /measurement/print/<id>`, `GET,POST /measurement/edit/<id>`, `GET,POST /measurement/delete/<id>` — the last two confirming on GET and writing only in the POST branch. Six permissions minted in `auth.PERMISSIONS`, eight endpoints classified in `auth.ROUTE_PERMISSIONS` (six routes plus B6's approve/reject pair). Fifth entry in `approval.DOCUMENTS`. **30 tests** in [tests/test_measurement.py](tests/test_measurement.py) and **19** in [tests/test_measurement_pin.py](tests/test_measurement_pin.py), among them the **hand-written GET-destroys-nothing test** ABOUT.md §7.9f requires of every new delete route — `tests/test_delete_methods.py` says in terms that its URL-map sweep cannot catch a both-verbs route that destroys on GET. <br><br>**Guard 1** — a measured quantity may not push its line past the BOQ quantity — `measurement.overmeasures()`, a **hard block** (unlike `challan.over_dispatched()`, which warns). **Guard 2** — cumulative claims may not exceed the approved measured quantity — inside `ra.overclaims()`, which already owns the cumulative arithmetic. **Nothing was reimplemented**: `ra.claimed_by_line()` stays the single place anything asks how much has been claimed, and only the number it is compared against moved. Six guards, each proved to fail with the guard removed. <br><br>⚠ **THE LADDER IS SWITCHED OFF IN CODE from 12 September 2026** — measurement approval goes off with the ladder, **by the owner's own decision**. The cap STILL BINDS: `measurement.feeds_ceiling()` counts every saved sheet that is not rejected while the ladder is off, `ra.overclaims()` refuses a claim above it, C1 is satisfied by a saved sheet and still refuses with none, and `ra.py`'s `{}` path never fires for a project with sheets — `ra.py` changed at two call sites only. On the live database the two pending sheets became the installation ceiling on their chains. **This row does not move.** ABOUT.md §2j. | ⚠ **FOUR THINGS HERE ARE OURS, NOT CC-2's, AND NONE IS DELIVERED C2.** CC-2's C2 is three lines — *"Raised from the BOQ. Approved measurements become the source of installation quantity on RA-Installation."* Ours: **(1)** that a measured quantity may not exceed the BOQ quantity; **(2)** that the ceiling is **cumulative across sheets** — stated per line, two sheets could each measure the whole of a line; **(3)** **which ladder** it climbs — B6 names charges and RA / Tax Invoice / PO and names measurement on neither, and the RA ladder was chosen because a measurement exists to feed an RA bill while the charges ladder ends at HR, who has nothing to say about what was measured on a site; **(4)** that it **prints at all** — CC-2 is silent, so the route exists but **no golden is pinned** and no letterhead was invented: the sheet is `docsheet.py`'s existing furniture plus two column widths and one signature label. All four are named individually in the fifth 29 August override block and are **unpriced**. ⚠ **The series is FY-scoped and deliberately NOT a `/settings` counter** — the challan has one because the client runs a paper challan book; nothing we hold says a measurement sheet is numbered from a book they keep. ⚠ **Purchase Manager holds none of the six**, as our reversible default, on the same terms as its existing absence of `ra.*`. | ☐ |
| **C3** | merged RA | **BUILT** | [merged_ra.py](merged_ra.py) (1,022 lines), 2 September 2026, under the **first override block of that date** — which is also the block that unblocked it, by answering **BQ2** and then **BQ1** ahead of any code. Own `merged_ras` collection; a separate document type, the Draft PO → PO relationship. One **issued** RA-Supply bill + one **issued** RA-Installation bill from the same revision chain, both rows sets **stacked** (never combined), totals **summed from what the two bills stored**. Mints `SF/MI/26-27/0001` from its own counter at **cap 16** (Rule 46(b)), derived from neither leg. Five pages plus two approval endpoints, the RA ladder, and the merge action on the RA register as CC-2 requires. **33 tests** in [tests/test_merged_ra.py](tests/test_merged_ra.py). ABOUT.md §3 (Merged RA). | ⚠ **The single-leg `tax_invoice_ref` gap is NOT closed** and was explicitly out of scope. An ordinary RA bill's field is still typed with no counter behind it, and `print_ra()` still falls back to `ref` and then to a string built from `ra_no` when it is blank — so DOMAIN.md §4.2's STATUS paragraph stands, annotated rather than replaced. A test pins it so C3 is not read as having closed it. <br><br>⚠ **`invoice.approve` was checked, not assumed.** The merged document carries `ra.approve`; both permissions reach the same three roles today, so the choice confers nothing, and a test fails the day that stops being true. <br><br>⚠ **`/merged/` is not on the nav or the launcher**, deliberately: CC-2 names the RA register as the merge action's home. Named in `UNLINKED_ON_PURPOSE` with that reason. **No print golden moved.** | ☑ |
| **C4** | employee master | **BUILT** | New leaf module [employee.py](employee.py) and an `employees` collection in [store.py](store.py) and [db.py](db.py). Fields: name, employee code, designation, **site** (an address-book link plus the label snapshotted), **day rate**, date joined, active flag. ⚠ **It was a MONTHLY salary and a free-text site until 30 August 2026; both were our errors and both are corrected under the third override block of that date** — see §4c row 11 and the two `⚠ CORRECTED` notes at the end of this row. Five routes — `GET /employee/`, `GET,POST /employee/new`, `GET /employee/view/<id>`, `GET,POST /employee/edit/<id>`, `GET,POST /employee/delete/<id>` — the last of which **confirms on GET and destroys only in the POST branch** (`9d060ee`'s shape), with its own hand-written GET test because `test_delete_methods.py` says in terms that its URL-map sweep cannot catch a both-verbs route that destroys on GET. Four permissions minted in `auth.PERMISSIONS` and five endpoints classified in `auth.ROUTE_PERMISSIONS`. **35** tests in [tests/test_employee.py](tests/test_employee.py), plus **22** in [tests/test_day_rate_pin.py](tests/test_day_rate_pin.py) and **27** in [tests/test_site_picker.py](tests/test_site_picker.py), both shared with C5. | Nothing for C4 as CC-2 words it — *"Employee details and salary"* is one sentence and this is the whole of it. **Three things to know rather than discover:** ✅ **The nav link and the dashboard card ARRIVED on 29 August 2026 (third pass).** The caveat that stood here — *"There is NO nav link and NO dashboard card, deliberately … the link is queued work, for a pass that expects to re-baseline the goldens"* — described the cost of protecting the goldens in an unattended pass, and that cost was that **the owner could not find a page he had paid for**. The pass it named arrived: five goldens moved +248 bytes each, in the `head` block alone, and nothing on any printed sheet changed. ⚠ **Owner, Director and HR only.** The *restriction* is spec-traced to B4 and marked `§` in the matrix; who *holds* it is still a derivation and marked `·`. Operation Head holds the wages ledger but not this — ours, and a checkbox if the client disagrees. ⚠ **The untagged item alongside it is NOT delivered** — HR's right to *edit* salary is outside C4 and outside MG/SF/2026-02. See §4a. <br><br>⚠ **CORRECTED 30 August 2026, and C4 STAYS BUILT.** Two facts about the client's own business were wrong on this record and neither was CC-2's fault. **(1) The rate is a DAY rate.** Samruddhi pays daily or weekly; the field is `day_rate` and `MAX_MONTHLY_SALARY` (₹10,00,000) became `MAX_DAY_RATE` (₹1,00,000), because a ceiling sized for a month catches almost nothing on a day — **that number is ours and CC-2 gives none**. **(2) The site is an address-book link**, not free text. ⚠ **NO STORED FIGURE WAS CONVERTED**: a monthly figure reread as a day rate is about twenty-six times too large, so every record that existed is **marked** (`rate_model: pre_day_rate`), the page says the rate needs re-entering, and `day_rate_of()` refuses to answer rather than answering wrongly. The set is **closed and counted** — 1 employee on this database — and `tests/test_day_rate_pin.py` fails if a record created after the migration carries the mark, which is `measurement.py`'s pre-measurement pin one register along. **A correction is not a bar: C4 was BUILT and stays BUILT.** | ☐ |
| **C5** | attendance and site-wise labour cost | **BUILT** | New leaf module [attendance.py](attendance.py) and an `attendance` collection in [store.py](store.py) and [db.py](db.py). Four routes — `GET /attendance/` (the day's muster + the site-wise cost, `?date=` moves the day), `GET,POST /attendance/mark`, `GET,POST /attendance/edit/<id>`, `GET,POST /attendance/delete/<id>` — the last of which **confirms on GET and destroys only in the POST branch** (`9d060ee`'s shape), with its own hand-written GET test because `test_delete_methods.py` says in terms its URL-map sweep cannot catch a both-verbs route that destroys on GET. Four permissions minted in `auth.PERMISSIONS` and four endpoints classified in `auth.ROUTE_PERMISSIONS`. **34 tests** in [tests/test_attendance.py](tests/test_attendance.py), plus the 22 and 27 shared with C4 and **18** in [tests/test_registers.py](tests/test_registers.py). <br><br>⚠ **THE OT MULTIPLIER IS A SETTING AND NO LITERAL MULTIPLIER IS IN THE CALCULATION CODE.** `settings.ot_multiplier()`, defaulting to the client's own 1×, with `/settings` saying on its face that the Factories Act and most state Shops & Establishments Acts put overtime at generally **twice** — CC-2's point being that hardcoding 1× makes this software compute a **statutory underpayment**. Held two ways: a behavioural test (change the setting, ₹1,250 becomes ₹1,500, and nothing stored is rewritten) and an **AST walk** over `daily_wage()`, `ot_amount()` and `cost_of()` that fails on any numeric constant in a multiplication or a division. `STANDARD_HOURS_PER_DAY` is a **name**, not a literal — CC-2's own `÷ 8`. <br><br>⚠ **One employee = one site = one day, enforced at WRITE time** in `conflicting_record()`, called by both write routes before anything is stored — not in the form. Keyed `(employee, date)` and **deliberately not** `(employee, site, date)`: the second reading bills one day's wage three times for one person marked on three sites. The edit route passes its own id as `except_id`, which is how this constraint is usually got wrong. | Nothing for C5 as CC-2 words it — five bullets, all five built. **Four things to know rather than discover:** ⚠ ~~**`wage_days_per_month` is a SECOND setting and it is OURS, not CC-2's.**~~ ✅ **RETIRED 30 August 2026 — there was never anything to divide.** The divisor existed to turn a monthly salary into a daily wage, on the reading that CC-2's `salary` was monthly. It is not: CC-2's own note calls `salary ÷ 8 × hours` **"1× ordinary rate"**, which is true only if `salary ÷ 8` is an HOURLY rate — so `salary` is a **day's** wage and 8 is the hours in a day. Read as a month, *"salary as 0 or 1 based on attendance"* pays a whole month for one day present, which is exactly the figure the owner was shown. ⚠ **The stale stored value on the live database was `1`**, which made a day's wage the entire monthly salary and is why the footnote on his screen read *"1 working days a month"*. The setting, the accessor, the field, the argument and the stored key are all gone; §4c row 11's neighbour was **removed** rather than re-argued. ⚠ **Site comes from the ADDRESS BOOK and is deliberately not a project** — a BOQ carries `project_name` *and* `site_location` as separate fields, `employee.site` is already free text by C4's choice, and a `project_id` here is the first half of C6. ⚠ **Overtime on an absent day is recorded, shown and NOT paid.** CC-2 does not rule on it; the hours stay visible so the contradiction is not swallowed. ⚠ **Owner, Director and HR only. Operation Head is REFUSED and marked `–`, not `§`** — ours, reversible at `/roles/edit/<id>`. See §4b. <br><br>⚠ **A MARKING CARRIES A `project_id` FROM 30 AUGUST 2026 (ELEVENTH pass), AND IT IS NOT C5 AS CC-2 WORDS IT.** C5's five bullets name no project; this is **§4c row 22**, priced nowhere, and nobody may cite it as delivered CC-2 scope. It exists because the ninth pass's address fold left `'Bangalore, Karnataka'` carrying **four** projects, so the site stopped being a strong enough key to attribute labour. `charge.py`'s two keys — an id somebody picked and a snapshotted name — with the picker **filtered to the projects at the marking's own site**: one preselects, **several require a choice**, none saves blank, and a project at another site is dropped and never stored. ⚠ **Absent means LEGACY, not "no project"**, and `tools/backfill_marking_projects.py` is the bulk mapping — it linked **8** markings on the live database and would have refused to guess for any at a multi-project site. **C5 was BUILT and stays BUILT; a field is not a bar.** | ☐ |
| **C6** | project profit and loss | **BUILT** *(8 October 2026 — was BLOCKED)* | **Unblocked by an answer, not a workaround:** CC-2's Open question 4 answered by Manas on 7 October 2026 — the installation base rate does NOT include labour; labour is separate — and built under CLIENT_CHANGES.md §0's **forty-seventh** block, no charge. **All arithmetic in [pnl.py](pnl.py)**, nothing stored: `project_pnl()` → **planned** from each TIP revision (`ra.latest_revision()`; revenue at `boq.net_rate()`, cost at the base rate, blank quantity / rate skipped and counted, `boq.lines_without_cost()` as the coverage note — *"N of M priced lines has no base rate"*), **to date** (issued RA bills at stored `claim_subtotal`; tax invoices through a proforma at `subtotal`, a TI carrying an issued bill's `tax_invoice_ref` counted once; committed POs at `taxable_value` + non-taxable charges on their own row; issued work orders before GST; charges at `taxable_amount`; site labour by `attendance.labour_cost_of()`), margin to date and estimate-vs-actual, and **cash** GST-inclusive (RA bills: billed, received, written off, outstanding). Rendered by `projectview._pnl_panel()` on `GET,POST /projects/view/<id>`, which computes nothing; the register's *"Cost not tagged to any project"* line is `pnl.untagged_cost()` under `GET /projects/`. **`projectview.py`'s prohibition is lifted BY NAME for that one panel** (its docstring, §6-F). **Access:** `project.pnl` (Owner + Director), an `auth.PANEL_PERMISSIONS` entry; the labour row also needs `attendance.view`. **Tests:** [tests/test_pnl.py](tests/test_pnl.py) — one synthetic project, every row asserted to the paisa against hand-worked constants, every exclusion proved by a control that flips it back in; [tests/test_pnl_access.py](tests/test_pnl_access.py) — four roles without `project.pnl` pinned **byte-for-byte against `3a14375`**, Owner and Director see it, the checkbox works; the escaping sweep extended to every new sink. *(Until 8 October 2026 this row read BLOCKED: "No project P&L exists, and the project page refuses to be one by design … Blocked on the labour-cost authority decision; see §5.")* | Nothing for C6 as CC-2 words it. **Five things it does not reconcile, recorded rather than smoothed:** an RA bill and a quotation-chain invoice for the same supply under different numbers (ABOUT.md §7 gap 67); a rupee sitting in two cost rows — a wages charge and a marking, a work order's legs and a PO or the gang's markings (gap 68); the approval verdict, not consulted (gap 69); a bill's deductions, in the cash section only (gap 70); payments against a tax invoice, recorded nowhere (gap 71). **Not deployed.** | ☐ |

---

## 4a. Built, and in NO phase — extra purchase-order lines

⚠ **THIS IS NOT ONE OF CC-2's TWENTY ITEMS, AND NOTHING BELOW TOUCHES THE BARS
IN §2.** It has its own section for exactly that reason: a row in §4 would put
it on the board, and it does not belong there. **The denominator is still 20.**

| | |
|---|---|
| **What** | Extra **free-text** lines on a purchase order — parts the client needs from a vendor that appear nowhere on the BOQ. |
| **Tag** | **None.** No 3A, no 3B, no 3C. |
| **Priced** | **NOWHERE.** Not in MG/SF/2026-01 (it did not exist), not in MG/SF/2026-02 (untagged — and that quotation **lapsed on 28 August 2026**). |
| **Authorised by** | The **29 August 2026** OVERRIDE block in `CLIENT_CHANGES.md` §0, which records it as new unpriced scope and forbids counting it toward the board. |
| **Status** | **BUILT** — but "built" here means *delivered*, not *paid for* and not *inside a phase*. |

**Why it is untagged.** The client asked for it **after** the 19 August 2026
meeting that produced CC-2's twenty items. It therefore belongs with the five
lines in CC-2's *"Stated by the client, NOT in MG/SF/2026-02"* section — said in
a meeting, absent from both the tagging and the quotation — except that those
five are **not built** and this one now is. That is the whole reason this
section exists rather than a footnote.

⚠ **The commercial decision has NOT been taken.** Whether this is charged,
absorbed, or folded into a replacement for the lapsed MG/SF/2026-02 is the
client-facing owner's call and has not been made. **No agent may invent a price
for it, record it as delivered under either quotation, or record it as a §0
no-charge exemption** — that exemption covers defect and reachability fixes
against scope already sold under MG/SF/2026-01, and this is new capability.

**What was built.** `extra_lines` on the purchase order record, beside
`line_items` and `charges`. `_parse_extra_lines()`, `extra_lines_of()`,
`extra_lines_total()` and an `extra_lines` parameter on `_totals_of()` in
[purchase.py](purchase.py); `.xl-*` in `PURCHASE_STYLES`; the repeater on
`/purchase/create` and `/purchase/edit/<id>`; rendered as ordinary item rows by
`view_purchase()`. A new bottom-of-graph module [po_parts.py](po_parts.py)
holds the seeded **prefill** list. **52** tests in
[tests/test_po_extra_lines.py](tests/test_po_extra_lines.py) (33 when it was
built, +19 in the second pass of 29 August 2026), of which
`test_the_worked_example` is the load-bearing one.

⚠ **THE PREFILL IS PERFORMED BY THE SERVER, and it was not on the day this was
built.** *(Second pass, 29 August 2026 — a finding the building pass recorded
against its own work.)* The seeded rate reached the form only through
`xlFill()`, so the feature **did not exist with JavaScript disabled, broken, or
never executed** — and never executed is what the repo actually does: there is
no JS harness here and adding one was not authorised, so `xlFill()`, `addExtra()`
and `recalc()` were asserted only as **strings present in the response.**

Worse, the page carried **`xlNorm()`, a JavaScript reimplementation of
`po_parts._norm()`, with nothing checking that the two agreed.** The day they
diverged, the box would prefill a rate the server then declined to mark as a
placeholder, and **an invented price would reach a vendor with no chip on it**
— the exact failure the chip exists to prevent.

The halves are now inverted. `_parse_extra_lines()` fills a blank rate and unit
from `po_parts.py` **on POST**, so the whole feature is reachable by the ordinary
pytest suite; the browser gets `PP.prefill_map()`, which is `po_parts.INDEX`
flattened, and does **one dictionary lookup** on it. There is no second
implementation of "matches" to drift, `xlNorm()` is gone, and a lookup the
browser misses the server still fills. **A blank box only** — an explicit `0` is
a figure somebody chose and survives untouched.

⚠ **The map handed to the browser was also built from `PARTS` alone, so it
carried canonical names ONLY** — not one of the client's own spellings ever
prefilled, on either form. Fixed by the same change.

**Three concepts now live on the PO record and the code says so in as many
words**, because conflating them is the defect this shape exists to prevent:

| | what it is | where it enters |
|---|---|---|
| `line_items` | BOQ/catalogue lines; carry a `line_id` | `subtotal` |
| `extra_lines` | **new** — free-text parts; carry **no** `line_id` | `subtotal` |
| `charges` | A3's 4-slot labelled repeater | after `subtotal`, into `taxable_value` |

An extra line is a **line**, not a charge: it is goods we are buying from this
vendor. Routing it through `charge_totals()` would produce the right grand total
by the wrong route — and print 2,100 rupees of parts under the totals as though
the vendor were billing us a fee. The worked-example test asserts that
counterfactual rather than describing it.

⚠ **Every seeded rate is an ASSUMED PLACEHOLDER and none of it is a quoted or
verified price.** The client sent his list with **no prices and no units**;
`po_parts.py` exists so an order can go out before the vendor has priced it, and
every figure is expected to be overwritten. A line still carrying one is flagged
on screen with an amber chip reading **"placeholder · not quoted"** that is
**`display:none` at print** — the vendor receives the order, not our note that
we invented the price. **Nobody may present one of these figures as a real
price**, in code, in the UI, or to the client.

⚠ **`rate_is_assumed` means *the server put this figure here* — narrowed on
14 September 2026 by the owner: *"if I have entered price it is not a
placeholder."*** It is true when, and only when, the rate box was posted blank
and the server filled it from `po_parts.py`; a figure in the box on submit is
the operator's price, the seeded figure included. Until that day the rule was
the wider one — any rate *equal* to the seed was marked however it got there,
as the safe direction — and the owner's own order that morning (`150mm flange`
at ₹1,350, `16 sq mm wire` at ₹175, both entered) was chipped for it. So the
form now **offers** the seed as ghost text and `data-seed` and never writes it
into the box, and a stored placeholder line reopens on the reprice form with a
blank box, so a resave keeps it a placeholder. Still derived on the server,
still no hidden field; the mark is set at the fill site and `_extra_assumed()`
is deleted. **+5** in `tests/test_po_extra_lines.py` §6, four rewritten; no
bar moves and no stored record is rewritten.

⚠ **OPEN QUESTIONS FOR THE CLIENT — now two, and both pinned by tests.** *Is
"PO red paint" red-oxide primer?* It is most likely `P.O. Red` or `R.O. Red` on
his sheet, seeded **verbatim** and deliberately **not renamed** — guessing would
put a word in the client's mouth on a document that goes to a vendor, and on a
purchase-order screen "PO" also reads as "purchase order". The second question —
*are `200mm elbow` and `8" elbow` the same part?* — arrived with the alias
cutback below, which removed the ambiguity rather than answering it.

**Recorded deviations**, both deliberate:

1. ~~**No repeater on `/purchase/from-boq/<boq_id>` or
   `/purchase/from-draft/<draft_id>`.** Those are picker flows over a schedule;
   a free-text surface on a picker is a second design. A part on no schedule is
   added afterwards on the edit form, exactly as a charge is. **The same call A3
   made, made again.**~~ ✅ **REVERSED 14 September 2026, by the owner's
   decision** — both repeaters, A3's charges included, are on both upstream
   forms now, drawn by the same two section helpers and parsed by the same two
   parsers, the lists entering through `_totals_of()` as everywhere else. The
   owner raised an order from a draft and found both sections missing from the
   form that goes to the vendor while the reprice form beside it carried both.
   The schedule-line rule did not move. Both routes still write
   `extra_lines: []` when none is typed. ABOUT.md §5 `/purchase`;
   `tests/test_po_upstream_repeaters.py` (20). **The same pass closed a
   defect on the reprice form**: its `recalc()` was an empty stub, so the
   Amount column there never filled — the JavaScript is one helper now,
   `_po_form_script_html()`, on all four forms. **And a second defect**: the
   printed order flagged every extra part `[add HSN]` — to the vendor — while
   no form offered an HSN box for one. The repeater carries `extra_hsn` now,
   stored as `hsn`, printed where typed and chipped where blank; `po_parts.py`
   seeds none. The PO golden moved **+66 bytes, `head` only, all stylesheet**.
2. ~~**`quotation.py`'s deal panel folds extra-line value into `Committed` with
   no breakout row.**~~ ✅ **CLOSED, 29 August 2026, second pass.**

   > **The finding as first recorded, unchanged:** *"`purchase.job_cost()`
   > reports `extra_committed` and `extra_count` on a row of their own and
   > `/purchase/view` renders it, but the deal panel **re-derives its own
   > `committed`** rather than calling `job_cost()`, and `quotation.py` is
   > frozen against feature work ([INTRODUCTION.md §7](INTRODUCTION.md)).
   > Recorded rather than changed."*

   ⚠ **The missing row was the symptom. The defect was two functions computing
   the same commercial word**, and that is what was fixed: the panel now calls
   `job_cost()` and computes nothing of its own. The breakout follows for free,
   as a fourth `.jc-cell` reading **"Of which, extra parts"**, drawn only when
   there is extra-line value — the same rule `/purchase/view` uses for the same
   clause. `.jobcost-grid` is already `repeat(auto-fit, minmax(120px,1fr))`, so
   it needed **no new CSS**.

   `quotation.py` was **unfrozen NARROWLY** for it, by the client-facing owner,
   under the second 29 August 2026 override block. The freeze is otherwise
   intact and `product.py` is untouched.

   ⚠ **MEASURED BEFORE THE CHANGE, on the §6-D precedent, with a stop
   condition.** A Committed figure that moves is one somebody may already have
   quoted to a client, so the rule was: **if any figure moves, stop and report,
   do not ship.**

   - **Live database: 3 quotations, 2 purchase orders, and ZERO POs carrying a
     `quotation_id`.** So 0 figures move — **out of a population of 0.** The
     job-costing block does not render for any record in that database, and the
     honest reading is that **the live data cannot evidence this either way.**
     Recorded as such rather than as a clean bill, because "0 differ" and "0
     were comparable" are not the same sentence.
   - **Supplemented, because 0-of-0 earns nothing.** Three POs swept across all
     eleven statuses — the six real ones plus missing, blank, lower-case,
     upper-case and unknown — is **1,331 combinations**, and nine shapes of
     `grand_total` (absent, `None`, `""`, `0`, int, float, numeric string,
     negative, whitespace). The two derivations disagreed on **0** of them and
     raise the **identical** exception on the one malformed input.

   Held by five tests in `tests/test_po_extra_lines.py` §11, and by
   `tests/test_nav_user_chip.py`, which now asserts every edited line in
   `quotation.py` falls inside `view_quotation()`.

### The alias cutback — a DEFECT FIX against this section's own work

⚠ **CLOSED 29 August 2026, third pass, and it is still outside the bars.**
Repairing untagged work does not make it tagged, and the fix is a §0
**no-charge** item: a defect against something delivered the same day, not new
capability. **It does not retro-price the extra-lines work either** — that
remains priced nowhere.

**The finding, measured rather than described.** `po_parts.py` shipped with 73
canonical parts and **172 aliases, of which 156 nobody had written**. They were
plausible-looking permutations generated to widen the prefill — word order
reversed, a space added, `mm` swapped for `inch`. Three classes were actively
wrong, and the first is a live wrong number:

| class | example | what it did |
|---|---|---|
| **a live wrong number** | `200 mm elbow` → ₹3,400 · `200 mm elbow 8 inch` → ₹3,200 | one physical part, two placeholder rates, **and which one landed on a purchase order depended on how somebody typed it** |
| **an inch↔mm equivalence** | `25mm flange` → `1 inch flange` | a **pricing decision dressed as a spelling**, taken inside a lookup table where nobody would read it |
| **a bare name choosing a size** | `grinding wheel` → the 4-inch one | a rate for a part the operator did not specify |

`_norm()`'s own docstring already said why: *a match it gets wrong puts a
figure on a purchase order that nobody chose.* The aliases were that same
mistake one level up from the normaliser the sentence was written about.

⚠ **One deleted alias rested on a MISREADING of the client's sheet**, and it is
named in the module, in ABOUT.md §2h and in a test so it is not put back: his
sheet carries a **dummy** flange — `6 inch dummy flange 16mm (240 PCD)` — and,
separately, `150mm flange`. `6 inch flange → 150mm flange` folded a dummy
flange into a plain one.

**Measured before and after:**

| | before | after |
|---|---|---|
| alias entries | 172 | **16** |
| `INDEX` keys | 241 | **89** |
| keys that were neither a canonical name nor a client line | **153** | **0** |
| hit-rate against the client's own lines | 77 / 78 | **78 / 78** |

⚠ **The hit-rate went UP, and that row is not a typo.** The cutback removes the
surface for strings **nobody wrote** and adds one the client did: his verbatim
`M.S ANGEL 50 X 50 X 5 MM - 03 pcs` had never been indexed, only the form with
the quantity stripped. Against arbitrary typing the prefill now misses far more
often — `grinding wheel` fills nothing, the line is accepted exactly as typed
with a blank rate and no assumed flag — **and every string it stopped answering
for is a string nobody wrote.**

**The rule, made permanent, and the test is the deliverable.** An alias may
exist only if the client wrote that exact string. `CLIENT_LINES` holds his 78
strings and is the source of truth; `CLIENT_LINE_QUANTITIES` is the one
permitted derivation, **a table of two rows with the stripped form written out**
rather than a regex that would decide for itself what a quantity is; and
`MISSPELLINGS` records why a canonical departs from his spelling and **licenses
no alias on its own** — reading it as "any string containing `soket` may be an
alias" is how 156 of them arrived. `permitted_alias_keys()` is the rule as code
and [tests/test_po_parts_aliases.py](tests/test_po_parts_aliases.py) **calls it
rather than carrying a copy**, which is the `xlNorm()` lesson one file along.

⚠ **NO CANONICAL PART WAS MERGED OR SPLIT.** `200mm elbow` and `8" elbow` stay
two entries with **no alias between them**, so typing one can never fetch the
other's rate. The module does **not** assert they are the same part and does
**not** assert they are different.

⚠ **THE CLIENT'S SHEET IS NOT IN THIS REPOSITORY, and that is the weakest part
of this work.** Not `client_docs/`, not `fixtures/`, not the history — it
arrived as a message and was transcribed straight into `PARTS`, so `PARTS` is
now the only record of it anywhere. `CLIENT_LINES` is therefore a
**reconstruction from the module's own evidence**, and every line carries its
grade in the source: `(v)` verbatim from the original docstring or commit
message, `(m)` a canonical with a documented misspelling reversed, `(—)` taken
as the canonical because nothing records anything else. A test fails if a line
is added without a grade. **The tests hold `PARTS` to `CLIENT_LINES`; nothing
can hold `CLIENT_LINES` to the sheet.**

⚠ **The count is 78 distinct strings — 80 raw lines**, two of them exact
repeats. **A figure of 81 has been quoted elsewhere and cannot be reproduced
from anything in this repository.** The missing line, if there is one, left no
trace in the transcription.

⚠ **No existing test was rewritten, weakened or deleted for this**, and the
reason is worth keeping: the twelve aliases pinned by
`test_an_alias_prefills_the_same_rate_as_its_canonical_name` **all survive the
cut**. That is independent corroboration — the surviving set is the set the
pass that built the file already treated as the client's own.

**Open questions carried forward to the client, both pinned by tests:**

1. **Is "PO red paint" red-oxide primer?** Seeded verbatim, deliberately not
   renamed. Unchanged from the previous edition.
2. **Are `200mm elbow` and `8" elbow` the same part?** 200 mm is 8 inches, so
   they may be one item written twice at two placeholder rates — or two items
   he buys separately. **This pass removed the ambiguity rather than answering
   it**, which is the only arrangement that cannot put the wrong figure on an
   order.

## 4b. Untagged and NOT built — the open item beside C4

⚠ **HR's right to EDIT salary is outside C4 and outside MG/SF/2026-02.** CC-2
records it in *"Stated by the client, NOT in MG/SF/2026-02"* as item 3: *"HR —
salary editing, inside employee details. Not tagged. HR editing salary appears
nowhere in MG/SF/2026-02. C4 covers an employee master carrying salary; it does
not cover HR's right to edit it."*

**It is not built and this row is not a work order.** What C4 shipped is an
employee master carrying salary, and HR holds `employee.edit` on it — for the
engineering reason that a register somebody can read but nobody can maintain is
not a master. ⚠ **That is not the untagged item being delivered.** The untagged
item is a *commercial* question about who may change a person's pay and what it
costs to answer; the permission grid is editable on `/roles/edit` and settles
nothing about the price. If the client raises it, it needs pricing, not code.

The other four untagged lines CC-2 carries — the two "visual dashboard" requests
and the Accountant's employee overview and employee management — are **also not
built**, and items 4 and 5 are the ones to watch now that an employee master
exists: they will look one checkbox away and they are not.

### Operation Head and `employee.*` — REFUSED as a reversible default

**Ruled on 29 August 2026 by the client-facing owner, second pass, and recorded
in the second override block of that date in `CLIENT_CHANGES.md` §0.**

**Operation Head does not hold `employee.view`, `employee.create`,
`employee.edit` or `employee.delete`.** The seeded role does not grant them and
did not gain them; `auth.py` was **not edited** to reach this position — it is
where the role already stood, now stated rather than left implicit.

✅ **It is a REVERSIBLE DEFAULT, not a policy.** An Owner grants any of the four
at **`/roles/edit/<id>`** with a checkbox — **no code change, no deployment, no
developer and no re-login.** A question the client has not been asked is
correctly held as a default that is free to change, and refusing *for now* costs
nothing to undo. **Nobody may record this as the client having decided
anything.**

⚠ **CC-2 does not settle it — and "CC-2 is silent on this role" would be the
wrong reason.** It is worth stating precisely, because the imprecise version is
the one that gets repeated:

- **B4 names the role.** *"Director (×2), Operations Head, HR, Sales Manager,
  Purchase Manager, Accountant."* Operations Head is one of the six.
- **B4's one sentence about employee data does not name it.** *"HR information
  is restricted from Sales, Purchase and Accounts."* Operations Head is not in
  that sentence **in either direction** — neither granted employee access nor
  denied it.
- **CC-2 mentions the role elsewhere**, and none of it touches employee data:
  B6's approval ladder (*Director → Operations Head → HR* on charges;
  *Operations Head + Director* on RA / Tax Invoice / PO), and the untagged
  *"Operation Head — visual dashboard"* line among the five items with no home.

So the refusal is **ours**, and `docs/ACCESS_MATRIX.md` marks it as such: those
four cells carry the new **`–` (withheld by our derivation)** mark rather than
`§`, because a `§` would claim a backing that does not exist. **The three roles
B4 does name keep their `§`** — for Sales, Purchase and Accounts that sentence
is real, and their twenty-four withheld cells are a specification being applied.

⚠ **No grant moved.** `auth.py` is byte-identical, Operation Head holds the same
39 permissions it held before, and the only change to the matrix is those four
cells' **marking** plus the legend row that gives the new mark meaning.

#### ⚠ The same ruling now covers `attendance.*` — 29 August 2026, third pass

**Operation Head does not hold `attendance.view`, `attendance.create`,
`attendance.edit` or `attendance.delete`**, and those four cells carry the same
`–` mark for the same narrow reason: B4 names the role, B4's one sentence about
employee data does not name it in either direction, and a `§` would claim a
backing that does not exist. It stays **39 permissions**.

It is **a reversible default and the code proves it rather than claiming it**:
`test_operation_head_can_be_granted_it_without_a_code_change` ticks
`attendance.view` onto `role-operation-head` in memory and requires
`/attendance/` to open — no deployment, no developer, no re-login.

⚠ **Note where the line actually falls, because it is not obvious.** Operation
Head **does** hold the whole of `charge.*`, the wages and site-expense ledger.
So the refusal is a line drawn at **pay-derived** data — the master, and now a
muster that carries a salary snapshot and produces a wage — rather than at site
cost. **That line is ours.** Sales, Purchase and Accounts keep their `§` on the
new rows too, because for them B4's sentence is real and a muster producing a
wage is HR information on the same terms the master is.

---

## 4c. Built beyond CC-2 — the register

**⚠ This is a REGISTER, not a revision.** Nothing here is removed, re-argued,
downgraded or defended. Every entry was disclosed by the pass that built it and
is recorded in a `CLIENT_CHANGES.md` §0 override block; this section pulls them
into one list so the question *"what did we build that nobody specified?"* has a
single answer instead of five blocks to read.

**Why it exists.** These items were scattered across §0 override blocks, one
pass each, and a fact that lives in five places is a fact nobody can total. The
risk is specific and commercial: somebody presents a subsystem to the client as
delivered CC-2 scope, or prices a phase against a quotation that never covered
it. **Nobody may cite anything below as a delivered CC-2 requirement, or as work
MG/SF/2026-02 covers.** Building each was the right call — that is argued in the
blocks and is not re-argued here — and it does not make any of it specified.

**Chargeability, stated once for the whole table.** Every item below is priced
**nowhere at all**. It is not §0's MG/SF/2026-01 exemption, which covers defect
and reachability fixes against scope already sold; and it is not MG/SF/2026-02,
which prices the CC-2 items these things sit beside but not the things
themselves. **MG/SF/2026-02 is in any case expired and unsigned.**

Passes are lettered as the override blocks order them: **A** extra PO lines and
C4, **B** the prefill and the narrow `quotation.py` unfreeze, **C** C5, the
navigation re-baseline and the alias cutback, **D** B6 and B7, **E** C2 and C1 —
all five dated 29 August 2026 — **F** the cleanup pass, **G** the day rate, the
site picker and the two register screens, **H** the project→site link and the
address-book guards, **I** the Site Labour section, the live data cleanup
and the demo scenario tool, and **J** the marking→project link, the two-group
Site Labour panel and the backfill that maps the unambiguous ones — all five
30 August 2026 — **K** the attachments work of 2 September 2026, **L** the
single-leg statutory serial of 3 September 2026, and **M** the dashboard's
BOQ/RA visual cues of **5 September 2026**.

| # | What was built | Sits beside | Pass | Why it is ours |
|---|---|---|---|---|
| 1 | **`approval.can_modify()` and every edit rule in it** — approved is locked, a part-climbed ladder is locked, a rejected document returns to its creator alone, an unstarted one is its creator's | B7 | **D** | B7 governs **printing and downloading only** — *"an unapproved document may be viewed, but not printed or downloaded"*. It says nothing whatever about editing. The whole subsystem fills that silence. |
| 2 | **B7's print gate narrowed by two named exceptions** — a **draft** RA bill prints carrying its DRAFT overprint, and a **cancelled** one prints | B7 | **D→E** | Read strictly, B7 took away two things the client does today. The overprint *is* the safeguard B7 wants, and a cancelled bill is the audit record of a withdrawn claim rather than a claim. Raised by D, answered by E's override block. |
| 3 | **A rejected DRAFT prints** — the exemption is checked before the rejected clause | B7 | **E** | Lifecycle state and approval state are orthogonal, and the block's wording admits both orderings. The ordering is a choice we made. |
| 4 | **A measured quantity may not exceed the BOQ quantity for its line** (`measurement.overmeasures()`, a hard block) | C2 | **E** | C2 is three lines and states no ceiling of any kind. Without it the sheet is a form that records a number nobody checks. |
| 5 | **The measured ceiling is cumulative across sheets** | C2 | **E** | Stated per line, two sheets could each measure the whole of a line. C2 says nothing about accumulation. |
| 6 | **Which approval ladder a measurement climbs** — the RA ladder | C2 | **E** | B6 names ladders for charges and for RA / Tax Invoice / PO, and names measurement on **neither**. The RA ladder was chosen because a measurement exists to feed an RA bill, while the charges ladder ends at HR. |
| 7 | **That a measurement sheet prints at all, and what it looks like** | C2 | **E** | C2 is silent on printing. The route exists; **no golden is pinned** and no letterhead was invented, deliberately, so the client's first sight of it is not a re-baselining exercise. |
| 8 | **The measurement series is FY-scoped and not a `/settings` counter** | C2 | **E** | The challan has a counter because the client runs a paper challan book. Nothing we hold says a measurement sheet is numbered from a book they keep. |
| 9 | **C1 is enforced BY URL rather than by hiding a control** | C1 | **E** | C1 states a domain model and no mechanism. B5's established rule supplied one. |
| 10 | **The two C1 legs are asymmetrical** — installation gets an ordering guard **and** a quantity ceiling, supply gets the ordering guard alone | C1 | **E** | CC-2 puts no quantity on the challan arrow, and `challan.BLOCK_OVER_DISPATCH` is False on purpose, so dispatch figures are a warning and not tight enough to cap somebody's money. |
| 11 | **Where a `site` comes from, and that it is deliberately not a project** — free text under pass C, an **address-book picker** under pass G | C4 / C5 | **C → G** | CC-2 never says where a site comes from. Free text was our answer and it was the wrong one: the live data spelled one place more than one way, and a labour cost split across two spellings is wrong while both halves look right. The picker is our answer now, ⚠ **and so is every rule around it** — that only `site` and `office` addresses are offered (a vendor is somebody we buy from), that an existing string is matched only on an EXACT label and otherwise left, marked and reported, and that near misses are printed and never applied. ⚠ A `project_id` here is still the first half of **C6**, which is BLOCKED — **and an address does not join to a project either**, which is recorded in ABOUT.md rather than solved. |
| 12 | **Overtime on an absent day is recorded and shown, and not paid** | C5 | **C** | CC-2 does not rule on it. The hours stay visible so the contradiction is not swallowed silently. |
| 13 | **Operation Head is refused `employee.*` and `attendance.*`** — marked `–` in the access matrix, not `§` | C4 / C5 | **A / C** | B4 states exactly one restriction — HR information is kept from Sales, Purchase and Accounts — and names Operations Head in **neither** direction. A reversible default, changed with a checkbox at `/roles/edit/<id>`. §4b carries the ruling. |
| 14 | **Purchase Manager is refused all six `measurement.*`** | C2 | **E** | B4 says nothing either way. They carry `dc.*` because dispatch is theirs; a measurement feeds an installation claim. A reversible default on the same terms as row 13. |
| 15 | **`measurement.can_delete()`** — a sheet an installation claim rests on cannot be deleted | C2 | **F** | C2 says nothing about deleting a sheet. Deleting one lowers the ceiling under a claim already raised; the issued figures do not move but the project's remaining balance does. |
| 16 | **A project's site is an ADDRESS-BOOK LINK** — `site_address_id` is the join, `site_address` is demoted to the label snapshot, the form is a picker with no free-text fallback, and a legacy string is left, marked and required to be picked before it saves | C6 (adjacent) | **H** | ⚠ **CC-2 contains no item for this at all.** C6 — *"project profit and loss"* — is the item that would eventually want the join, and **C6 is BLOCKED** on Open question 4. Building the join is **not** building C6 and nobody may present it as such. `site_address` was free text, which is why the live data spelled one place two ways on three of the four projects; a project's site is a **join key** and free text cannot join. ⚠ **And so is every rule around it:** that only `site` and `office` addresses may be a site, that an existing string is matched only on an **exact** label and otherwise gets an address created **verbatim, misspelling included**, that near misses and duplicate pairs are printed and never applied, and that the snapshot and the live label are never silently reconciled — the amber band reports it. |
| 17 | **The address book's integrity guards** — delete refused while referenced with the records named as chips, an archive beside it, an edit log keyed on **user id**, and `type` locked while referenced | *(nothing)* | **H** | ⚠ **CC-2 contains no item for the address book at all**, and neither does MG/SF/2026-01. The book has been a master six collections point into since long before this pass and had **no delete guard whatever**; deleting a row dangled every reference silently. ⚠ **Whether that is a DEFECT the client is owed for free is a commercial question, it is the client-facing owner's, and it has NOT been taken** — it is recorded in the §0 block instead. The archive exists because *a delete-refusal with no archive is a trap rather than a guard*, which is `measurement.can_delete()`'s own finding (row 15) applied one register over. |
| 18 | **The site→project ambiguity is COUNTED and not guarded** | C6 (adjacent) | **H** | The client has said *one project = one site*; he has **not** said one site = one project, and the live data already has two projects on one string. `tools/backfill_project_sites.py` prints the count per address. ⚠ **No guard is built on it, deliberately** — it is evidence for the pass that answers Open question 4, and a constraint invented here would be one CC-2 never stated. |
| 19 | **A SITE LABOUR section on `/projects/view/<id>`** — every attendance marking whose `site_address_id` equals the project's, with date, employee, status, OT hours, day rate, overtime and total, a per-panel sum, and two distinct empty states | C6 (adjacent) | **I** | ⚠ **CC-2 has no item for a labour section on the project page.** C6 — *"project profit and loss"* — is the item that would eventually want a labour figure there, and **C6 is BLOCKED on Open question 4**. This section answers that question in **no direction**: it presents markings, does no subtraction, and states no margin, project total or net. It reuses `attendance.marking_cells()` rather than rendering a second row, and takes **rendered cells and never the arithmetic** — a second module able to compute a wage is a second place the OT multiplier could be hardcoded. ⚠ It lifted two standing prohibitions, both named in the override block rather than discovered by a test failure: ABOUT.md §5's *"none on `/projects/view/<id>`"* clause, and `attendance.py` being imported by nothing. |
| 20 | **`tools/clean_site_data.py`** — folds ONE named duplicate address, maps the unmapped `Banglore` strings, purges five named test records, and **refuses any purge that would orphan a document** | nothing | **I** | ⚠ **There is no CC-2 item and no MG/SF/2026-01 item for cleaning up a development database.** It exists because pass H created two address records for one place, **verbatim and deliberately**, and printed the pair as a duplicate it would not fold — recording that the resolution was *"a HUMAN's to resolve"*. This is that human resolving it, in writing, before it ran. ⚠ **It is not a merge engine**: every label is a module constant, there is no threshold, no similarity function and **no `--force`**. ⚠ **It refused one of its own five purge targets on the live database** — deleting project *"Banglore"* would have stranded delivery challan 3, measurement sheet `SF/MS/26-27/0001` (the only one that exists) and draft PO `SF/DPO/0003`. The project is still there and **whether those documents are disposable is a decision nobody has taken.** |
| 21 | **`tools/seed_demo_scenario.py`** — two sites, one project on each, three employees on confirmed day rates and eight markings across three days including one absentee | nothing | **I** | ⚠ **No CC-2 item, and it bends a standing rule that is NOT relaxed.** `tests/test_hardening.py` classifies `employees` and `attendance` as **transactional** — a seeded employee is a person who does not exist carrying a salary they are not paid, and a seeded marking invents a day's labour cost — and every word of that still stands. What makes this defensible is that it is **not part of the application**: nothing imports it, the writing is behind an explicit flag, a fresh install is still empty of both, and a test walks every module in the repository root and fails if one so much as names it. ⚠ **It does NOT create a third project sharing a site.** The site→project ambiguity (row 18) is real on this database and a fixture that manufactured another would make a live data problem look like an artefact. |

⚠ **ROWS 22, 23 AND 24 ARE PASS J's — 30 August 2026, ELEVENTH pass — AND ROW
22 IS THE ONE TO READ TWICE.** It puts a **project key on C5's records**, which
is the entry somebody could most plausibly mistake for C6 having started, and
row 20's own note is the reason it had to: pass I's fold left one address
carrying **four** projects, so a marking booked there answered for all four.
**Attributing a day is not costing a project.** Open question 4 asks *which
labour figure is authoritative* — attendance wages or the BOQ installation base
rate — and knowing which project a day was worked for answers none of it. **The
board does not move for any of the three, and C6 is BLOCKED exactly as it was.**

| # | What was built | Sits beside | Pass | Why it is not CC-2, and what it does not do |
|---|---|---|---|---|
| 22 | **`project_id` + `project_name` on an attendance marking**, with the form picker **filtered to the projects at the marking's own site** — one preselects, several **require** a choice, none saves blank, and a project at another site is dropped and never stored | C5 (extends) / C6 (adjacent) | **J** | ⚠ **CC-2's C5 is five bullets and not one of them names a project**: presentee/absentee, salary as 0 or 1, *one employee = one site = one day*, `OT = (salary ÷ 8) × hours`, and a presentation table of *Employee — Site — OT time*. The field exists because **the site is not a strong enough key to attribute labour** — row 20's fold concentrated four projects on one address. It is **`charge.py`'s shape and not a second one**, and `STORE["projects"]` is read directly with `attendance → project` refused at AST level, exactly as `charge → project` is. ⚠ **Absent means LEGACY, not "no project"**, no third state marker is invented, and nothing on a render path backfills one. ⚠ **It answers Open question 4 in no direction** and no margin, project total or net is built. |
| 23 | **The Site Labour section reads it** — two labelled groups on `/projects/view/<id>`, *Booked to this project* and *At this site, unattributed*, **summed separately and never added together**, with the ambiguity note now **conditional** on the unattributed group being non-empty | C6 (adjacent) | **J** | ⚠ **Row 19's section, corrected rather than extended.** Row 19 said every row was booked at the site and tagged to no project; half of that stopped being true when row 22 shipped, so the panel splits and each group says which it is. **Two sums inside one panel is still one panel** — `projectview.py`'s first sentence, which five panels already exercise — and its prohibition on a figure **combining two panels** is untouched. ⚠ **The note now has to earn its place:** where every marking is attributed it is dropped, because a page that goes on warning about a resolved ambiguity teaches its reader to ignore the warning. The two groups come from `attendance.py`'s own readers, so *"attributed"* has one definition. |
| 24 | **`tools/backfill_marking_projects.py`** — links a marking where its site carries **exactly one** project, and **prints every other one with its candidates named** | nothing | **J** | ⚠ **No CC-2 item, and its refusal is the deliverable.** Zero or several projects at the site and the marking is left alone; it **never takes the oldest and never takes the newest**, because a wrong automatic match puts a day's labour cost against a project nobody chose and **looks exactly like a right one** — `po_parts.py`'s 156 invented aliases in a third register. Two tests name the tie-breaks somebody will be tempted to add. Dry-run default, `--write`, idempotent, before/after inventory, and the ambiguous report deliberately **does not go quiet on the second run**. ⚠ **On the live database it linked 8 and left 0 ambiguous** — not because the ambiguity is gone but because no marking is booked at the four-project address. Its hard case is proved by its tests, not by this data. |
| 25 | **B7's gate applied to an attachment's DOWNLOAD** — an unapproved charge's supporting file **views inline** and refuses only the raw download, through `approval.can_print()` | **B8**, and B7 | **K** | ⚠ **CC-2 SAYS NOTHING ABOUT A DOCUMENT'S SUPPORTING FILE.** B7 gates an unapproved *document* against being printed or downloaded; the attachment is not the document. Leaving the supplier bill downloadable while the charge built from it is not would be a hole big enough to drive the whole document through — photograph the attachment and you have every figure on the charge. So the consistent reading was taken, and it is recorded as **ours** in the same style as B7's own four judgement calls in `can_modify()`. ⚠ **It CONSUMES B7's function rather than restating it.** A second copy of the rule would have to be kept in step with the two named print exemptions, the grandfather clause and the rejected case, and would not be — `test_the_download_gate_calls_b7_rather_than_restating_it` walks the AST to hold that. ⚠ **The permitting half is asserted as hard as the refusing half.** An unapproved attachment must still VIEW, or the gate would be over-applying B7 rather than applying it — CC-2's B7 is explicit that an unapproved document *may be viewed*. ⚠ **A receipt's attachment is not gated at all**, and that is a fact about `approval.DOCUMENTS` having no `receipt` entry rather than an exemption written into `attachment.py`: if a receipt ever joins the ladder, the gate starts applying with no change to that module. |
| 26 | **`sha256` on every attachment record**, and `attachment.orphan_files()` | **B8** | **K** | ⚠ **Neither is in CC-2's B8**, which asks for filename, path, size, type and the parent record. The digest is what makes a silently swapped or truncated file detectable later; without it a corrupted supporting document is indistinguishable from a good one, which is the same class of failure as the BLOB corruption B8 was redesigned to avoid. `orphan_files()` exists because `delete_one()` **deliberately tolerates** a file it cannot unlink — a file locked by a virus scanner or an open viewer must not leave a ledger row pointing at a document the operator has been told is deleted — and a tolerated failure mode that is not findable is a leak. Nothing in the application calls it; it is reached from a shell and from one test. |

⚠ **ROW 27 IS PASS L's — 3 September 2026, THIRTEENTH pass — and it is the only
one that pass adds.** Its other two items are **defect fixes against work
delivered on 2 September 2026** and are therefore **not** §4c entries at all:
this section's standing sentence is explicit that its contents are *not* §0's
MG/SF/2026-01 exemption, and that exemption is exactly what covers them. The
attachments half of the backup and `claimed_by_line()`'s merged walk are both
repairs to something already built, and putting a repair in a register of
unspecified scope would inflate the register and understate the exemption at the
same time.

| # | What was built | Sits beside | Pass | Why it is ours |
|---|---|---|---|---|
| 27 | **A minted statutory serial on a SINGLE-LEG RA bill** — `ra.next_tax_invoice_ref()`, series **`RI`**, `SF/RI/26-27/0001`, its own counter at `_TAXREF_CAP = 16` under Rule 46(b), FY-scoped, max+1, minted in `create_ra()` when the field is left blank and never at print | **C3** (adjacent), and DOMAIN.md §4.2 | **L** | ⚠ **CC-2 CONTAINS NO ITEM FOR THIS.** C3 is *the merged RA*, and the 2 September block that authorised it said in terms that the single-leg gap was **out of its scope** and would need a block of its own. The requirement is **DOMAIN.md §4.2's** — *the two number series are not the same counter* — which this application has carried since Phase 2 and satisfied only **in part**: the prohibition held wherever an operator typed the field and failed silently wherever they did not, because `print_ra()` fell back `tax_invoice_ref` → `ref` → a string built from `ra_no`. ⚠ **The series letter is ours.** CC-2 names none; `RI` was chosen so that three counters — `TI` (`invoice.py`), `MI` (`merged_ra.py`) and this — cannot put one statutory serial on two documents, which is the failure Rule 46(b) exists to prevent. ⚠ **So is the decision that a TYPED VALUE STILL WINS**, on the reading that an operator may be transcribing a serial out of a book the client keeps; nothing we hold says they are or are not. ⚠ **And so is leaving the historical set alone.** 6 of the 7 live bills carry a blank field and **3 of those are ISSUED**; they go on printing a `ref`-derived number, which is still what §4.2 forbids. Replacing an issued document's number silently — or printing a dash where one used to be — is the act the max+1 discipline prevents, so the set is **counted and closed** exactly as `pre_measurement` and `created_by` were, and **whether any is backfilled is the owner's decision**, reserved in the §0 block, which authorises no backfill tool. |

| 28 | **The dashboard's BOQ/RA visual cues** — an open-BOQ tile, an RAs-pending-approval tile, a claimed-to-date tile carrying its own denominator, a permission-filtered BOQ/RA activity feed, and per-project claimed-against-approved bars, all on the existing `/` | CC-2's **untagged lines 1 and 2** ("visual dashboard"), and ABOUT.md §7 gaps 24, 27 and 31 | **M** | ⚠ **CC-2 CONTAINS NO TAGGED ITEM FOR THIS, AND THE UNTAGGED ONE IS A QUESTION RATHER THAN A SPECIFICATION.** *"Director — visual dashboard"* and *"Operation Head — visual dashboard"* are lines 1 and 2 of CC-2's *"Stated by the client, NOT in MG/SF/2026-02"* section, which says of them that they *"need a client ruling before they can be priced at all"*, that whether the phrase meant the existing dashboard restricted by role or a new analytics view is *"not answerable from any document we hold"*, and — in terms — *"do not take the cheaper reading because it is cheaper."* ⚠ **This pass does not answer that question and must not be recorded as having answered it.** It adds five surfaces to the dashboard that already existed; it takes no view on what the client meant, restricts nothing by role that was not already restricted, and builds no analytics view. The lines stay untagged, unpriced and open. ⚠ **The brief for this pass cited a *"Visual Dashboard is free, not chargeable"* ruling of 19/24 August 2026. No such ruling exists** — it was searched for in all five documents before the §0 block was written — and recording one would have asserted a client decision nobody has taken. The §0 block of 5 September 2026 records that instead. ⚠ **Half of it is a defect fix and only half.** Every amount on the band is tax-exclusive, which is the second of the two options §7 **gap 31** sets out — the bug that made `SF/BOQ/26-27/0006` read ~18% over-claimed when it was claimed to exactly 100%. **`/boq/view` is untouched and gap 31 stays open there**, so this demonstrates the fix rather than being it. ⚠ **It NARROWS gap 27 without closing it, and the line drawn is ours.** The activity feed names a document, its project and its amount, so it is filtered per record; the aggregate tiles beside it are not, and that inconsistency is intended — naming a document to somebody who cannot open it is a bigger disclosure than counting how many exist. ⚠ **And it is LIMITED BY gap 24**: the filter is endpoint-level because this application has no object-level check to reuse, so `auth.can_reach()` *is* the gate rather than an approximation of one. |
| 29 | **`tools/e2e_chain.py`** — a standalone end-to-end HTTP chain driver: an empty project through to a fully claimed BOQ, over the wire, with twelve tally assertions and a reverse-dependency-order teardown | nothing | **N** | ⚠ **NO CC-2 ITEM AND NO MG/SF/2026-01 ITEM.** It exists because the suite runs with `DB_ENABLED=false`, a cleared `STORE` and a tmpdir, so **2,081 green tests say nothing about real MySQL, real sessions, real permission checks or real form posts** — and three defects in this project's history were invisible to the suite and visible only in a browser (`/measurement/` unreachable on live roles, the attendance render defect, the `/boq/view` unit mismatch). ⚠ **Stdlib only, deliberately**: `requests` is on the global interpreter and **absent from the `.venv`**, so a driver built on it would run in one of the two configurations this project is tested in. ⚠ **Forms are GOT, parsed whole and posted back**, never hand-assembled — that survives a CSRF token without knowing one exists, and a field the form gained since travels through instead of being dropped to its default. ⚠ **THREE accounts, not the two the brief specified**, and this was measured: the creator guard stops A approving what A raised, and rule 5 (*one user, one rung*) stops one approver climbing both rungs of the two-rung RA ladder. ⚠⚠ **IT HAS NOT BEEN RUN AGAINST THE LIVE DATABASE.** Its 63 offline helper tests pass and all seven mutations are caught; the app was started, the login refusal path and the closed-app redirect were exercised. **Every one of the twelve tally assertions in §2.7 is therefore UNEXERCISED**, and the pass report says so in its first line rather than at the end. |
| 30 | **The JOINT MEASUREMENT SHEET** — C2's printed document redrawn as a location × diameter matrix on the client's own workbook layout: landscape, the shared letterhead, five header rows, twelve unit-bearing numeric columns under spanning `SUPPORTS` and `SPRINKLER` heads, seventeen seeded locations, a TOTAL row, and a **two-party countersignature** | **C2** (its printed half only — the item does not move) | **N** | ⚠⚠ **THE BRIEF INSTRUCTED THAT MEASUREMENT STOP CAPPING THE RA CLAIM, AND THAT INSTRUCTION WAS WITHDRAWN.** It said not to *add* a cap or a per-line `line_id` link. **Both already existed and shipped**: `ra.overclaims()` replaces the BOQ ceiling with `MS.approved_qty_by_line()` for the installation leg, and that reads `items[].line_id`. The grid carries no `line_id`, so building it *instead of* `items` would have deleted two live guards — **silently, through the `{}`-means-grandfather path that `ra.py` reads as "this project predates measurement"** — and contradicted **the only sentence CC-2 actually specifies about measurement**. Manas ruled on 6 September 2026 that the cap stays; a joint sheet carries **both** halves and `ra.py` is not modified. ⚠ **CC-2 SAYS NOTHING ABOUT WHETHER A MEASUREMENT PRINTS OR WHAT IT LOOKS LIKE** — the fifth 29 August 2026 block already recorded that as ours, and this pass **replaces one unspecced layout with another**. A transcribed layout is evidence of what they use, not an instruction we were given. ⚠ **Deliberate departures from their paper, recorded so nobody reverts them**: every numeric column is totalled over every row (**their `25 NB` and `SUPPORTS (MSA kgs)` have no total at all, and an unlabelled column sums rows 9–35 where every other sums 9–25**), the unlabelled column is dropped, and the ten blank ruled filler rows are **not printed** — a blank row under a countersignature invites post-signature insertion, which is the delivery challan's argument and is **stronger here because the customer signs too**. ⚠ **That filler-row call still needs Yogesh's confirmation**, exactly as the DC one does. ⚠ **Columns are DATA** — twelve definitions in `/settings` on the charge-heads pattern, **snapshotted onto each sheet at create** so a settings edit cannot restate a sheet somebody has signed; that invariant has already shipped as a defect once in this repo. ⚠ **SITE is inherited and has no input at all**: three spellings of one city are already live because site was free text in three places, and a fourth box would repeat the 30 August cleanup. ⚠ **Both live sheets take the LEGACY branch** — neither carries a location or a diameter as structured data, so migrating would mean **inventing** it. |

| 31 | **Gap 31 closed** — `/boq/view`'s RA chips render `claim_subtotal`, so the chip strip and the *Total Basic Value* tile are the same kind of number and can legitimately be added up | nothing — **ABOUT.md §7, not a CC-2 item** | **N** | ⚠ **A DISPLAY DEFECT, NOT A BILLING ONE. No RA, BOQ or claim record was touched and none needed to be.** The panel put a tax-EXCLUSIVE tile labelled *“taxes extra”* inches above tax-INCLUSIVE `grand_total` chips labelled nothing, and the layout invites exactly one comparison: add the strip up, read it against the tile. On any BOQ claimed to completion that comparison is wrong by the GST. ⚠ **It had already cost a real investigation**: `SF/BOQ/26-27/0006` (*Work2*) was reported over-claimed on 3 September 2026 at 885 + 10,425 = **11,310** against a **9,585** schedule; the `claim_subtotal`s are 750 + 8,835 = **9,585**, the schedule exactly, and the **1,725 “overage” was the GST**. ⚠ **The two screens openly contradicted each other** — `dashboard._boq_ra()` has summed `claim_subtotal` since 5 September and always showed Work2 at 100%. The chip now uses **the same field by the same expression**, and the strip carries the unit on its face: *“claimed basic value · taxes extra”*. ⚠ **`net_payable` is NOT the alternative** and the mutation proves the tests know the difference: it is also tax-exclusive, it nets off retention, and money withheld from a claim was still claimed against the schedule. Four assertions on the live Work2 shape assert the **equality between the two screens** rather than pinning either to a literal. Verified on live data through the running app, and independently by the driver's assertion 7. |
| 32 | **`SECRET_KEY`'s fallback warns loudly at startup** — `resolve_secret_key_with_source()` reports which of the four sources answered, and `install()` prints a stderr banner when nobody supplied a key | CC-2 **“Security items promoted by this phase”**, inside **3B** | **N** | ⚠⚠ **THE BRIEF'S PREMISE FOR THIS ITEM WAS WRONG AND IS CORRECTED HERE RATHER THAN PROPAGATED.** It said `SECRET_KEY` “still defaults to a demo value” and asked for an env var with a fallback kept. **It has not defaulted to anything since 26 August 2026**: the literal `qms-demo-secret-2024` was **deleted, not demoted**, two environment variables were already read, and `test_the_demo_secret_key_is_gone_from_the_codebase` reads every root module's AST to keep it deleted. **Building the brief as written would have re-opened gap 8** — a fallback that only fires “in development” is a fallback that ships. What was genuinely missing was any signal that the third path had been taken, and that is what shipped. ⚠ **It warns; it does not refuse to start**, deliberately and on the record: failing hard on a missing variable breaks the dev flow and takes the suite with it, and a developer who cannot start the app sets the variable to anything at all — which is worse than a real random 256-bit key. ⚠ **stderr, never a page** — telling an anonymous visitor how the sessions they would like to forge are signed is the opposite of the point, and that is asserted. The suite never sees the banner because `conftest.py` sets `SECRET_KEY`; this machine's `.env` supplies one too, so the fallback was exercised by clearing the variable after `db.py`'s `load_dotenv()`. |
| 33 | **`tools/backfill_measurement_grid.py` RUN, and `tools/e2e_chain.py` RUN** — the two things the fifteenth pass shipped and recorded as unrun | **C2** (the backfill) and **C1** (the driver, exercising **C2** and the **B6**/**B7** ladder) | **N** | ⚠ **NEITHER ITEM MOVES. C1 and C2 were BUILT before this pass and are BUILT after it** — running a driver over them is not building them, in exactly the way the fifteenth pass says redrawing a sheet did not move C2. **The backfill:** 2 sheets marked `legacy-linear`, one `settings` migration record written, **idempotence proved from the actual second run's output** (`to mark: 0`, and it returns before the write branch even with `--write` given) rather than by reading the code; quantities unchanged at 10.00 and 5,865.00, verified by re-reading MySQL in a fresh process. **The driver:** six runs, three throwaway accounts, all torn down; **25 PASS, 0 FAIL, 1 KNOWN-BAD, 0 SKIP**. ⚠ **The first run found six defects in the driver and one in the application**, none of which its 63 offline tests could see — which is the argument for the driver, made by the driver. The application defect is **new §7 gap 33**: `/boq/create` cannot attach a BOQ to a project, so a schedule raised through the screen files its claims under *Unassigned*. Recorded as KNOWN-BAD with a live tripwire, **not fixed**: a project picker changes what a screen shows and is new scope. ⚠ **The driver's teardown was reporting deletions it had not made** — `/boq/delete/<id>` does not exist and the closed-app gate answers an unrouted address with a redirect, so “no error flash” read as success. Deletes are now confirmed by re-reading the record. ⚠ **A chain that issues bills and approves measurements cannot fully tear itself down over HTTP**, by design and correctly: an issued RA bill and an approved measurement sheet both refuse deletion. Those four records per run were removed deliberately at store level and the closing dump diff proves it. |
| 34 | **Gap 33 closed** — `/boq/create` renders a `project_id` selector, and `/projects/view/<id>` gains a **detach** action beside the attach that was already there | nothing — **ABOUT.md §7, and a DEFECT against MG/SF/2026-02 §3 **F.04**, not a CC-2 item** | **N** | ⚠⚠ **THE SIXTEENTH PASS CLASSIFIED THIS AS NEW SCOPE AND THAT CLASSIFICATION IS OVERRULED, not quietly reversed.** §7 gap 33 closed with *“a change to what a screen shows and is new scope”*. MG/SF/2026-02 §3 lists **F.04 — “Project grouping — BOQs grouped under a project”** among the five items *“all stated to the client as built, included in the handover, and not charged for”*. A defect is the system not doing what the quotation says it does, so this is a **§0 no-charge exemption**, not chargeable work. The §0 block of 9 September 2026 records the reclassification in terms. ⚠ **The defect was two halves of one link that never met**: the route read `?project_id=` into its prefill and read `form.get("project_id")` on POST, and the form rendered **no control of that name**, so every BOQ raised through the screen stored `project_id: ""`. The linkage on this database came entirely from `tools/backfill_projects.py`; **on a client box, which starts empty, that tool never runs**, so the sold behaviour was unreachable. ⚠ **The detach half was NOT in the gap's own “what it would take” and is the part that matters operationally**: there is **no `/boq/edit` route in this application** and the attach control offers only BOQs carrying no project, so a schedule filed against the wrong one was filed there permanently. Detach walks `ra.revision_chain()` exactly as attach does and clears only members currently on that project. ⚠ **No permission was minted and no route was added** — detach is a new *action* on the existing `projectview.view_project` endpoint, already behind the per-view `project.edit` guard, so `docs/ACCESS_MATRIX.md` did not move. ⚠ **Revision inheritance already worked** and was verified rather than rewritten. ⚠ **The import direction was declared rather than assumed**: `STORE["projects"]` is read directly, the pattern six other modules use and the one `test_import_directions.py` names in terms; `boq.py`'s module-level `import project` is **dead** (commit 119f9d8, used by nothing) and was deliberately not reached through. 17 tests, 8 mutations all caught, and the driver's assertion 8 flipped from KNOWN-BAD to a real **PASS at 100% claimed** on live data. |
| 35 | **A float-comparison audit on the over-claim and measurement ceilings** — 31 tests recording a **negative result**, §7 gap 34 | nothing — **ABOUT.md §7, not a CC-2 item** | **N** | ⚠ **THIS ROW BUILT NO FEATURE AND CHANGED NO APPLICATION CODE.** It is registered because the *tests* are new surface and because a negative result nobody wrote down gets re-investigated. **The concern was sound in shape**: quantities are floats, cumulative claimed quantity is derived by summing every prior claim and never stored, and `OVERCLAIM_TOLERANCE` is **0.0** — so a final, legitimate, exactly-to-the-BOQ claim could in principle be refused on a completed job in front of the main contractor. **It does not reproduce.** Both comparison sites already normalise — `round(cumulative - allowed, 6) > _QTY_EPSILON`, with `_QTY_EPSILON = 1e-6` — and the **worst residual measured on realistic metre, kilogram and Nos splits is `7.105427357601002e-15`**, about **1.4 × 10⁸ times** below the epsilon. ⚠ **`OVERCLAIM_TOLERANCE` was NOT raised**; the §0 block bars it in terms, because that constant encodes a business rule the client agreed to. ⚠ **The finding worth keeping is that the rounding is LOAD-BEARING**: a naive `cumulative > allowed` **would** wrongly refuse three of the eight shapes tested, so the negative result depends on an expression somebody could “simplify” away in good faith. The tests exist to stop that, and five mutations prove they bite. ⚠ **The money side was checked too and compares nothing for equality**: every tax figure is `round(..., 2)` per slab, the grand total rounds to a whole rupee, and the only float equalities on money are two `bal == 0` in `proforma.py` on an already-rounded `balance_due`, both choosing wording rather than gating anything. **No stored figure moved and no golden moved.** ⚠ **Two loose ends left open and named**: `challan.py` hardcodes the literal `1e-6` instead of a shared constant (lowest stakes — over-dispatch warns, never refuses), and `measurement.py`'s comment claims they share a figure when nothing holds them together. |

⚠ **ROWS 36 TO 42 ARE C6's — 8 October 2026, CLIENT_CHANGES.md §0
forty-seventh block — and they are the first rows here that sit beside an item
the same pass BUILT.** C6 is two sentences: *planned margin from the BOQ
against actual cost from purchase orders and recorded charges, with the
difference shown.* Everything below goes beyond that text, was specified by
Manas in the brief the block records, and is named there one by one. The
block's commercial status — **no charge, by Manas's word** — covers them with
C6; nobody may cite any of them as CC-2 scope.

| # | What was built | Sits beside | Pass | Why it is not C6's text |
|---|---|---|---|---|
| 36 | **Billed revenue to date and a margin to date** — issued RA bills at their stored `claim_subtotal`, tax invoices through a proforma at `subtotal`, a TI sharing an issued bill's number counted once; *billed less spent*, labelled as timing | C6 | **C6** | C6 sets a PLANNED margin against actual cost. A billed-to-date figure, and the rule for when an RA bill and a tax invoice are one billing, are the block's. |
| 37 | **Work orders as a cost row of their own** — issued only, before GST | C6 | **C6** | C6 names purchase orders and charges. ABOUT.md §7 gap 55 asked for the row. |
| 38 | **Site labour as a cost row** — markings carrying the project, priced by `attendance.labour_cost_of()` | C6 / C5 | **C6** | C6's trap said decide the authority *before* wiring C5 in. Manas decided (labour separate); the wiring — and the second importer of `attendance.py` — is the block's. |
| 39 | **A CASH section** — billed incl. GST, received, written off, outstanding, kept apart from the tax-exclusive sections | C6 / A4 / A5 | **C6** | Not in C6. Gap 31's separation is the reason it is a section of its own. |
| 40 | **The register's *"Cost not tagged to any project"* line**, dangling ids included | C6 / ABOUT.md §7 gap B5 | **C6** | The 16 August 2026 ruling: untagged cost must not vanish. Not in C6. |
| 41 | **`project.pnl`** — Owner + Director by default — and **`auth.PANEL_PERMISSIONS`**, the rule that admits a permission gating a panel rather than a page | C6 / B2 | **C6** | CC-2 states no permission for C6. Owner + Director is the block's default, `·` in the access matrix — a derivation, reversible with a checkbox. |
| 42 | **The labour row withheld without `attendance.view`** | C6 / B4 | **C6** | Our reading of B4: a project's wage total is HR information. Owner and Director hold both, so no default reader sees the withheld form. |

⚠ **THIS PASS REMOVED A ROW AND ADDED NONE — 30 August 2026, eighth pass.**
The retired entry was:

> | 11 | **`settings.wage_days_per_month`** — the divisor turning a monthly
> salary into a daily wage, defaulted to **26** | C5 | **C** | CC-2 never gives
> a divisor. 26 is the usual convention and 30 is defensible, and **they give
> different money**. Stated as ours on the page itself. ⚠ Still an open
> question. |

It is kept here verbatim rather than deleted, because **how it went is the
point**. The entry was honest about being ours and honest that the choice was
open — and the correct answer to *"we invented this"* turned out to be **taking
it out**, not defending it or re-tuning it. CC-2's `salary` was a **day rate**
all along: its own note calls `salary ÷ 8 × hours` *"1× ordinary rate"*, which
is true only if `salary ÷ 8` is an hourly rate. There was never anything to
divide. The setting, the accessor, the form field, the calculation argument and
the stale stored value are all gone, and `tests/test_day_rate_pin.py` fails if
any of them comes back.

📌 **A register of things we built beyond the specification is most useful when
entries can LEAVE it.** One that only ever grows records that we kept adding;
this one now records that we took something away. The fifteen that were here
before pass H are unchanged and none was re-argued.

⚠ **Row 15 (was 16) closed a hole rather than opening scope.** Pass E shipped
the delete route with the gap recorded in the route's own docstring and carried
it into its report as an open question. It is in this register because CC-2 is
silent on it, exactly like the fourteen above, not because the cleanup pass
built a feature.

⚠ **ROWS 16, 17 AND 18 ARE PASS H's, AND THEY WERE THE LARGEST SINGLE ADDITION
THIS REGISTER HAD TAKEN.** That is the point of writing them here rather than
letting them read as C6 groundwork. Row 16 sits *adjacent to* C6 and **does not
deliver any part of it**; row 17 sits beside **nothing at all** — there is no
CC-2 item for the address book, and no MG/SF/2026-01 item either; row 18 is a
number, recorded so the pass that answers Open question 4 does not have to
re-derive it. **The board does not move for any of the three.**

⚠ **ROWS 19, 20 AND 21 ARE PASS I's, AND ROW 19 IS THE ONE TO READ TWICE.**
Rows 20 and 21 are tools that touch no client-facing capability at all — they
repair and populate a **development** database. **Row 19 puts a reading of C5's
data onto a page it has never appeared on**, and that is the entry somebody
could most plausibly mistake for C6 having started.

**It has not.** C6 is *"planned margin from the BOQ against actual cost from
purchase orders and recorded charges, with the difference shown"*, blocked on
whether attendance wages or the installation base rate is authoritative. Row 19
shows **neither a difference nor an authority**: it lists markings, adds its own
one column up the way five panels on that page already did, and says on its face
that the rows are booked at a **site** and not tagged to the project. ⚠ **Three
passes running have now added to this register without moving a bar**, and that
is the register working rather than the board being stuck.

### What is NOT in this register, and why

- **The extra purchase-order lines (§4a) and the alias cutback that repaired
  them.** They are not *beyond CC-2*; they are **outside CC-2 entirely** — no
  3A/3B/3C tag, requested after the 19 August meeting that produced the list,
  and priced in neither quotation. §4a is their register and it is deliberately
  a separate one, outside the bars and outside the denominator.
- **Tests, tools and guards.** `tools/reconcile_role_permissions.py`, the
  reachability walk, the vacuity floors and the doc-figure pins are engineering
  on work already sold, not capability delivered to the client. They are
  unpriced in the same way a `.gitignore` is.
- **Anything on the bars.** Every one of the seventeen BUILT items is CC-2's
  own, and this section changes none of their statuses. **The board does not
  move for anything written here.**

---

## 5. BLOCKED

### ~~C3 — merged RA · blocked on BQ1, which is blocked on BQ2~~ — **UNBLOCKED AND BUILT, 2 September 2026**

> ⚠ **RESOLVED. Kept rather than deleted, because the way it was resolved is
> the point and because this section is what a later reader will find first.**
>
> Both questions were answered by the client-facing owner in the **first
> `CLIENT_CHANGES.md` §0 block of 2 September 2026**, **BQ2 first and BQ1
> second**, which is the order this section itself insisted on — and **ahead of
> any code**, which is the other thing it insisted on. Neither was resolved
> inside a build step, and the merged document does **not** reuse a leg's number.
>
> **BQ2's answer splits the question rather than picking a side:** `ref` is our
> document number and keeps its 64 characters; `tax_invoice_ref` is the statutory
> serial, is a **different field**, and does inherit Rule 46(b)'s 16. The two
> sections of `PHASE4_RA_DESIGN.md` were never arguing about the same field.
>
> **BQ1 then dissolves:** the two legs never spent a statutory serial, so there
> is no third one to reconcile. The merged document mints its own, from its own
> counter, in a series (`MI`) chosen so it cannot collide with `invoice.py`'s
> `TI`.
>
> ⚠ **What is NOT resolved, and is not claimed to be:** a **single-leg** RA
> bill's `tax_invoice_ref` is still a typed field with no counter, still falling
> back to `ref` and then to `ra_no`. The conflation this section names below is
> therefore **still live on every unmerged bill**. It was out of C3's scope and
> needs a block of its own.
>
> The record below is left exactly as it stood.

**Confirmed still unresolved as at 25 August 2026.** Not resolved by this pass,
deliberately.

**The decision:** which of three tax-invoice numbers is the statutory serial
when a merged document is raised over two source bills that each already carry
one — and, prior to that, whether `ref` is a statutory serial subject to Rule
46(b)'s 16-character cap at all.

**Owner:** the client-facing owner (Manas), in the C3 design pass. Explicitly
**not** the client — CC-2 records that MG/SF/2026-02 3C.02 already sold the
merged document as carrying one tax invoice number, so putting it to him now
would be asking permission for something already committed. Not an agent's to
take either.

**The contradiction, by file and line:**

| Where | What it says |
|---|---|
| [DOMAIN.md:347](DOMAIN.md#L347) §4 | The RA bill **is** a tax invoice. |
| [DOMAIN.md:418](DOMAIN.md#L418) §4.2 | The tax invoice number is a **separate series** and must not be derived from `ra_no`. |
| [DOMAIN.md:405](DOMAIN.md#L405) | Marks this **part** built — both numbers print, but the Tax Invoice No. is a typed field, not a series. |
| [PHASE4_RA_DESIGN.md:166-168](PHASE4_RA_DESIGN.md#L166-L168) §2 | *"**If** the RA bill is the tax invoice … `ref` inherits Rule 46(b): unique within the FY and **≤ 16 characters**"* — and calls the condition unresolved. |
| [PHASE4_RA_DESIGN.md:328](PHASE4_RA_DESIGN.md#L328) §5 | *"`ref` is our document number, not a tax-invoice serial; **no 16-character cap**"* — the same file answering the other way. |
| [PHASE4_RA_DESIGN.md](PHASE4_RA_DESIGN.md) §5/§7, `[AMENDED 8 Aug 2026]` | Rules that the RA bill **is** a tax invoice — satisfying §2's antecedent while §5's conclusion, written earlier, still denies the consequent. |
| [STATE.md:326](STATE.md#L326) §2.1 | Dead-Premise Cleanup Checklist **REOPENED 23 August 2026**, `PHASE4_RA_DESIGN.md` left un-ticked pending exactly this. |

**The code sides with §5 and enforces nothing at 16** — verified this pass:
`_REF_CAP = 64` [ra.py:219](ra.py#L219), passed as `cap=_REF_CAP`
[ra.py:856](ra.py#L856), against `cap=16` [invoice.py:190](invoice.py#L190)
through the same `P.fy_ref()` whose docstring names Rule 46(b) as the reason the
parameter exists [pipeline.py:196-201](pipeline.py#L196-L201). The dead premise
is still stated in code at [ra.py:216-218](ra.py#L216-L218) — *"this document is
not one"* — and whoever answers BQ2 must correct it.

A 16-character budget cannot be retrofitted: `SF/RA/26-27/0004` is at exactly 16
with no room for a merge marker, so a capped merged serial cannot be a decorated
variant of either leg's number. **Answer BQ2 before BQ1.**

### ~~C6 — project P&L · blocked on the labour-cost authority decision~~ — **UNBLOCKED AND BUILT, 8 October 2026**

✅ **The decision below was taken, by the owner the section names — and it was
answered, not routed around.** Manas, 7 October 2026: *the installation base
rate does NOT include labour; labour is separate.* So attendance wages are a
cost of their own and subtracting them does not count labour twice. Recorded as
his answer in CLIENT_CHANGES.md §0's **forty-seventh** block, which builds C6 —
[pnl.py](pnl.py), the Profit & Loss panel on `/projects/view/<id>` and the
register's untagged-cost line, behind `project.pnl`. Everything below is kept
as the record of what C6 was blocked on and why the earlier passes refused to
answer it themselves.

**The decision:** which is authoritative for labour cost — attendance-based
wages (C5) or the installation base rate on the BOQ. Subtracting both counts
labour twice.

**Owner:** the client. This is `CLIENT_CHANGES-2.md` **Open question 4**, still
open, and it is a question about how their own costing works rather than a
design consequence of anything we sold. It is not one of the BQ questions and
must not be settled internally.

C5 can be built without the answer. **Wiring C5 into C6 cannot.**

⚠ **C5 is now BUILT, and C6 is exactly as blocked as it was.** Nothing changed
about this decision on 29 August 2026 — what changed is that the module whose
figures would feed it exists, which makes the wiring look one function call
away. It is not: **the question is which of two labour bases is authoritative,
and it is the client's.**

⚠ **AND A PASS DID ADD A LABOUR SECTION TO THE PROJECT PAGE — 30 August 2026,
TENTH pass — SO THE SENTENCE THAT USED TO END THIS PARAGRAPH NEEDS ANSWERING
RATHER THAN DELETING.** It read, verbatim:

> A pass that "just adds a labour line to the project page" has answered Open
> question 4 on the client's behalf.

**That is still true of the thing it describes, and it is not what was built.**
The distinction is the whole of why C6 stays BLOCKED, and it is worth stating
precisely because the warning was aimed at exactly this shape of work:

| what the warning forbids | what row 19 does |
|---|---|
| a **labour cost** for the project | a **list of markings** booked at the project's **site**, which is not the same set and the page says so |
| a figure that could be **subtracted** from anything | a per-panel sum of one column, beside five panels that already had one. No margin, no project total, no net |
| an implicit answer to *which labour base is authoritative* | **no** base is asserted. The section carries no BOQ installation figure at all, so there is nothing for it to have chosen between |
| attribution of a site's labour to a project | the opposite, **on the face of the page**: it names the other projects on the same site, says the money appears on their pages too, and says which project a day's labour belongs to **cannot be determined from this data** |

⚠ **The two prohibitions that were lifted are named, not quietly dropped:**
ABOUT.md §5's *"none on `/projects/view/<id>`"* clause, and `attendance.py`
being imported by nothing. Both are recorded in the fifth `CLIENT_CHANGES.md` §0
block of 30 August 2026, the import guard is now an **allowlist of exactly one**
rather than deleted, and `projectview.py`'s own margin / total / net prohibition
is **untouched**. The dashboard card still carries counts and no money, and
`charge.py` is still forbidden in both directions.

⚠ **Open question 4 is not one line of work away from being answered — it is
still a question for the client**, and the section that now exists makes that
*more* visible rather than less: a reader who opens *Sify Bangalore* sees three
other projects on the same address and is told the data cannot say which of them
a day's labour belongs to.

⚠ **A PROJECT NOW JOINS TO AN ADDRESS, AND C6 IS STILL EXACTLY AS BLOCKED —
30 August 2026, ninth pass.** This is the entry most likely to be misread, so it
is stated in terms. C6 had **two** obstacles, not one:

1. **an address did not join to a project at all** — recorded in ABOUT.md §4 and
   pinned by a test. ✅ **Closed.** `projects.site_address_id` is the link.
2. **which labour base is authoritative** — Open question 4. 🔴 **Untouched, and
   it is the one that blocks.**

Closing (1) makes C6 *possible to build once (2) is answered*. It does not
answer (2), it is not part of C6, and **PROGRESS.md §4c row 16 is where it is
registered — as work beyond CC-2, sitting adjacent to C6 and delivering none of
it.** ⚠ **The muster's half of the roll-up is still missing on purpose:** an
attendance marking names a *site*, a project now names a *site*, and joining
those two would attribute one site's whole labour cost to every project standing
on it. ⚠ **The live data now has FOUR projects on one address**, not two: the tenth
pass folded the duplicate spelling, which **concentrated** the ambiguity rather
than removing it. That count is printed by `tools/backfill_project_sites.py` and
by `tools/clean_site_data.py`, and rendered on `/projects/view/<id>` — **three
places report it and not one of them resolves it.** A constraint invented here
would be one CC-2 never stated.

### Phase-wide gate — not an item status

Distinct from the two above, and deliberately kept out of the per-item column:
**MG/SF/2026-02 is sent and unsigned**, and the `CLIENT_CHANGES.md` §0 gate
applies to `CLIENT_CHANGES-2.md` in full. Every one of the twenty items is
gated from being *started* regardless of the status recorded against it. The
tables above report what the code does, not what may be worked on.

---

## 6. CODE vs DOCS

Recorded, not fixed. Nothing in this section was corrected in this pass.

**A. A6's latest-bill-only restriction is real, was RULED CORRECT on 28 August
2026, and is now A6's stated limitation.** *(Updated. The finding below stands
exactly as recorded; what is added is the ruling and the client-facing wording.)*

✅ **The ruling, taken under the 28 August 2026 override block.** The restriction
**stays**. RA bills are cumulative — `claimed_by_line()` sums the whole chain —
so editing bill 3 while bill 5 exists corrupts every claim downstream of it,
including figures already sent out. The client asked for "edit and delete in RA"
without qualification because the chain arithmetic is not his to know.
`claim_is_frozen()` → `is_latest_bill()` is **correct behaviour, not a
shortfall**, and A6 therefore closes **BUILT with a stated limitation** rather
than being lifted or left PARTIAL.

**The limitation, in language that can be read to the client as it stands:**

> *You can edit or delete the most recent RA bill on a project while it is still
> a draft. You cannot edit or delete an earlier one once a later bill exists,
> because every later claim was worked out from the earlier one — changing it
> would silently change every bill after it, including ones already sent to the
> main contractor. To correct an earlier bill, cancel the bills after it and
> then it, newest first, and reissue; cancelling keeps each number and records
> why. If the correction can wait, put it on the next claim, where the
> contractor can see it.*

**Arbitrary-bill editing is NEW SCOPE.** It is priced nowhere and nobody may
record this limitation as a defect owed to the client.

**What changed in code, and it is only this:** `frozen_reason()` and
`can_delete()`'s frozen branch now explain *why* and name cancelling forward as
the supported route. The wording deliberately keeps the phrase
`tests/test_ra_routes.py` already pins, so no existing test was retargeted.
[tests/test_ra_edit_delete.py](tests/test_ra_edit_delete.py) drives edit and
delete end to end through the routes and pins the limitation **as** a limitation.

**The original finding, unchanged:**

`CLIENT_CHANGES-2.md` A6 narrows the client's unqualified "edit and delete in
RA" to **draft only** and says nothing further. The code adds a second
narrowing that CC-2's requirement line does not carry: `can_edit()` refuses via
`claim_is_frozen()` [ra.py:1495](ra.py#L1495), and `can_delete()` refuses with
*"Only the latest bill can be deleted"* [ra.py:1553](ra.py#L1553), both
resolving to `is_latest_bill()` [ra.py:1407](ra.py#L1407), which compares
`ra_no` against the highest on the BOQ. So a **draft that is not the highest
`ra_no` is refused both operations.** CC-2's own note already flagged this as
the obvious candidate for work A6-as-sold may still cover; this pass confirms it
is true of the code. Covered by
`test_a_bill_with_a_later_bill_after_it_cannot_have_its_claim_edited`
[tests/test_ra_routes.py:392](tests/test_ra_routes.py#L392) and
`test_a_mid_chain_bill_cannot_be_deleted`
[tests/test_ra_routes.py:786](tests/test_ra_routes.py#L786) — the restriction is
deliberate and tested, not an oversight.

Consequence worth knowing before the commercial call is made: nothing prevents
RA2 being raised while RA1 is still a draft, and cancelled bills remain in
`bills_of()`, so a **cancelled** later bill also freezes an earlier draft. The
restriction is reachable in ordinary use, not theoretical.

**B. Tag numbering diverges between CC-2 and the quotation, and the repo has
already tripped on it.** CC-2 lists 3C as C1–C6. The quotation tag `3C.02` is
used throughout the repo to mean the **merged RA**, which is CC-2's **C3** —
[CLIENT_CHANGES-2.md:401](CLIENT_CHANGES-2.md#L401),
[CLIENT_CHANGES-2.md:427](CLIENT_CHANGES-2.md#L427),
[DOMAIN.md:425](DOMAIN.md#L425), [DOMAIN.md:438](DOMAIN.md#L438).
[DOMAIN.md:354](DOMAIN.md#L354) writes it as *"3C / **3C.02**"*, conflating the
two schemes inside one citation. MG/SF/2026-02's 3C list evidently omits C1 —
which is a statement of the domain model rather than a deliverable — putting the
two schemes one apart for every 3C item from C2 onward. 3A does not diverge:
`3A.06` and CC-2's A6 are the same item. **This file tags by CC-2's own letters
throughout**, per the rule that CC-2 is the only source for what the items are.
Anyone carrying a `3C.0n` tag over from the quotation must add one to reach the
CC-2 letter.

**C. `CLIENT_CHANGES-2.md`'s header says "not started. Nothing in this file is
built."** *(Corrected in part on 26 August 2026; **more wrong than ever after
27 August**, when A1, A2 and A5 were built and A4 re-verified.)* That is [CLIENT_CHANGES-2.md:5](CLIENT_CHANGES-2.md#L5). It is wrong
by this audit: A4 is built and tested, and A1, A5 and A6 each stand partly on
shipped code. CC-2's own A6 section already contradicts its header by
documenting three built routes. The header was not amended when that section was
added on 23 August 2026.

**D. The client register presented Outstanding with no caveat — HALF CLOSED on
27 August 2026, and the half that remains is the one that matters.**

~~CC-2's A4 note says the figure is only as correct as the A5 write-off field
makes it, and *"do not quietly present the figure as authoritative"*. A5 does
not exist, and `client.py` renders the figure with no qualification beyond an
*"in credit"* note when it is negative.~~

✅ **The presentational half is closed.** A5 now exists, `outstanding_of()` and
the register both net it off, and `client.OUTSTANDING_CAVEAT` states under the
figures that Outstanding is an internal figure and that no credit note stands
behind a write-off. Pinned by
`test_the_page_no_longer_presents_outstanding_without_a_caveat`
[tests/test_client_outstanding.py](tests/test_client_outstanding.py).

✅ **The arithmetic half is CLOSED, 28 August 2026 — and the count came before
the decision.** The previous edition listed three possible answers and said each
of them *"restates figures somebody may already have quoted to a client"*. That
was the right worry and it turned out to have nothing behind it.

**The live database was queried before anything was changed: ZERO
adjustment-mode receipts.** One receipt in the whole database, mode `neft`. So
**no historical figure moved by a rupee**, and the question that had been held
open as a data question had no data behind it.

**What was done.** `received_val` in `client._client_groups()` now excludes
adjustment-mode receipts via `ra.is_adjustment()`, so **Received** is bank
movements only.

⚠ **An adjustment is excluded from Received and is NOT dropped.** It is
subtracted from Outstanding under its own **Adjusted** heading, shown on the
same terms as A5's write-off row — where there is one, absent where there is
not. **This is a deliberate deviation from the instruction that authorised the
pass**, which specified `outstanding = billed − received − written_off` with
`received` payment-only; that arithmetic would have put every adjustment back
into Outstanding. Two facts in this repo say it should not:
`ra.py`'s note on `RECEIPT_MODES` states that an adjustment is settled against
the bill and *"the money genuinely stops being outstanding"*, and the tripwire
itself asserted in as many words that `total_outstanding == 0.0` was **right**
and only Received was wrong. Dropping the adjustment would have fixed Received by
breaking the figure the tripwire called correct. Three sums, three facts — the
same call A5 took when it made `write_off` a separate field.

**Outstanding is invariant by construction, not by luck:** `received_val` lost
exactly the receipts `adjusted_val` gained.

**`ra.outstanding_of()` and `ra.received_against()` were deliberately NOT
changed.** They are the *bill's* figures, not the register's columns, and
`test_an_adjustment_still_reduces_what_is_outstanding_on_the_bill` pins that the
two sides of the fact still agree. `ra.is_adjustment()` is one function rather
than six string comparisons for that reason.

**The tripwire did its job and is retargeted**, not deleted:
`test_an_adjustment_mode_receipt_still_inflates_received` is now
`..._no_longer_inflates_received`, with all three of its old assertions kept
verbatim in a comment above it. Only one of the three changed, 100000.0 →
90000.0.

**E. ~~`charge.py` is named for a module it is not~~ — CORRECTED and CLOSED,
29 August 2026.** *(The finding below stands exactly as recorded. What is added
is what was done about it, and why the fix is as narrow as it is.)*

> **The original finding, unchanged:** *"`charge.py` is named for a module it is
> not. Its title is "Employee & Miscellaneous Charges Ledger"
> [charge.py:2](charge.py#L2) and the dashboard card reads "Employee & Misc
> Charges" [dashboard.py:1614](dashboard.py#L1614). There is no employee record
> behind either. Anyone auditing C4 by name will find these and conclude an
> employee master exists. It does not."*

✅ **It does now, which is what forced this.** C4 shipped a real employee master
in the same pass, and a title that was merely loose became **actively
misleading**: two things in the application would have answered to "employee",
one of which knows nothing about employees. `charge.py`'s `person` is **free
text somebody types**, not a person the system holds.

**What changed, and only this:** the module docstring, and the dashboard card
label — now **"Expenses & Charges"**. The docstring records the old title, why
it was wrong, and that `person` stays free text.

⚠ **THE MODULE WAS NOT RENAMED, and that is a decision rather than an
oversight.** `charge.py`, `charge_bp`, `/charge`, `STORE["charges"]`, the
`charges` table and `charge.*` in `auth.PERMISSIONS` are all unchanged. A rename
would reach the route registry, the access matrix, the dashboard,
`projectview.py` and every test naming an endpoint — a wide change, for a word,
in a pass authorised for two specific things. **What was wrong was the
description, so the description is what changed.**

✅ **The third site is now closed too — 29 August 2026, second pass.**

> **What the first pass recorded, unchanged:** *"One further site was found and
> deliberately LEFT: [projectview.py:434](projectview.py#L434) still renders
> `<h2>Employee & Misc Charges</h2>` over the charges block on a project page.
> It is outside the two sites the pass instruction named, and `projectview.py`
> was not otherwise touched here. Recorded rather than silently fixed or
> silently ignored — it is a one-line change for whoever next opens that
> file."*

It now reads **"Expenses & Charges"**, matching the label already chosen for
the dashboard card and `charge.py`'s title, with a comment beside it saying why.
**The label only.** `projectview.py` is **not** renamed and nothing else in that
file was touched — the same call §6-E made about `charge.py` itself, made again
one file along. The page's "Person" column still shows free text somebody typed,
which is the fact the wording was hiding.

With all three sites corrected, **nothing in the application labels this ledger
"employee" any more**, and an auditor checking C4 by name can no longer land on
the wages ledger and conclude the employee master was built twice.

⚠ **Note what is still true after the correction:** `charge.py` remains where
wages actually get recorded, and it is **not** linked to the employee master.
That link is **C5** and it is gated; `employee.py ↔ charge.py` is forbidden in
both directions at AST level to keep it that way.

**F. `projectview.py` carries a standing prohibition that C6 requires be
reversed.** [projectview.py:21-26](projectview.py#L21-L26) forbids the page from
showing any figure that exists only by combining two panels — *"no revenue
total, no cost total, no margin, no profit, no net, no balance"* — because *"the
moment it does, the project page becomes a P&L that nobody signed off on."* C6
is that P&L. Not a contradiction today, but the guard is deliberate and must be
amended in the same pass that builds C6, not silently overridden.

⚠ **The line numbers moved on 30 August 2026 (11&ndash;15 → 21&ndash;26) and the
WORDING DID NOT.** The tenth pass added a Site Labour section to that page and
left this docstring exactly as it stands, which is the distinction the whole
entry turns on: the prohibition's **first** sentence — *"Each panel shows the
documents' OWN values and adds that one column up"* — is what the new panel's
sum exercises, alongside the five that already did. The prohibition is the
**second** sentence, on a figure that exists only by combining two panels, and
nothing on the page combines two. **This entry is not closed and C6 still
requires it be reversed.**

✅ **CLOSED 8 October 2026 — amended in the pass that builds C6, by name, not
silently overridden.** The docstring's prohibition is kept word for word; a
paragraph under it lifts it **for the Profit & Loss panel and for no other**,
citing CLIENT_CHANGES.md §0's forty-seventh block as the sign-off it asked for.
The page still performs no arithmetic — `pnl.py` does — and the three tests
that pinned the prohibition were handled each on its own terms:
`tests/test_project.py::test_no_profit_margin_or_net_on_project_view` was
**rewritten**, its old body kept verbatim in the docstring, to hold the old
assertions over the whole page for a reader without `project.pnl` and over the
page minus the one panel for the Owner; `tests/test_project_site.py`'s phrase
check and `tests/test_attendance.py`'s AST check **still pass unchanged**,
because the six phrases are still in the docstring and `projectview.py` still
assigns no margin, net or total of its own.

**G. `ra.py` still states the dead premise in code.**
[ra.py:216-218](ra.py#L216-L218): *"No 16-character cap. That is Rule 46(b)'s
limit on a TAX INVOICE number, and **this document is not one**."*
[DOMAIN.md:347](DOMAIN.md#L347) §4 and PHASE4_RA_DESIGN.md's
`[AMENDED 8 Aug 2026]` note both rule that it **is** one. Already tracked as
row 3 of [STATE.md:494](STATE.md#L494); restated here because BQ2 cannot be
closed without correcting it, and C3 cannot start without BQ2.

**H. ~~A3 is stopped on a tax question~~ — ANSWERED and CLOSED, 28 August 2026.**
*(The finding below stands exactly as recorded on 27 August. Stopping was the
right call and the record of why is kept.)*

✅ **The ruling: the charge is INSIDE the taxable value.** The document is a
purchase order **we issue to a named vendor**. A line on it is part of what we
are agreeing to pay *that vendor*, which is consideration for that vendor's
supply — s.15(2)(c) CGST Act, incidental expenses. **The third-party reading
below describes a cost that would not appear on this vendor's PO at all**; it
would be a separate transaction with a separate party on a separate document,
and `charge.py`'s expenses ledger — whose "Transport / Freight" head the finding
cites — is exactly where it lives. The ambiguity is real in the world and is not
real on this document.

✅ **The exception is expressible anyway**, which is what stops this ruling
having to be reopened. Every charge line carries `taxable`, defaulting to
**true**; an untaxed line is added after the tax and never before it. The
finding's own objection — *"the same head is one thing on one order and the
other thing on the next"* — is answered by putting the flag on the **line**
rather than on the head in `/settings`, which is where the finding correctly
says it does not belong.

**The arithmetic, in one place** — `_totals_of()`:

    subtotal      = sum(line totals)              lines only, meaning unchanged
    taxable_value = subtotal + taxable charges    A3 enters HERE
    tax           = _tax_lines(taxable_value)
    grand_total   = taxable_value + tax + exempt charges

`create_purchase()` had a verbatim copy of those three lines and now calls
`_totals_of()` instead, because A3 has to enter the arithmetic in one place or
the create form and the reprice form compute a different base from one order.

⚠ **One part of CC-2's A3 note was NOT built:** the heads are not seeded in
`/settings` and not editable there. Recorded as a deviation in the 28 August
override block. **The original finding follows, unchanged:**

CC-2's A3 specifies **one repeater, "label + amount"**, with the heads seeded in
`/settings`. A label and an amount carry **no taxability**, and on a **buy-side**
purchase order a loading, unloading or transportation line is one of two
completely different things:

- **Part of the vendor's own consideration** — s.15(2)(c) CGST Act, incidental
  expenses charged by the supplier in respect of the supply. It is **inside** the
  taxable value and attracts tax at the line rate.
- **A third-party cost we carry ourselves** — our own tempo, our own labour at
  site. It is not part of this vendor's supply at all, it is **outside** the
  taxable value, and it may be a GTA reverse-charge liability this document has
  no way to express.

**The same head is one thing on one order and the other thing on the next**,
depending on who performs the work — so a per-head flag in `/settings` does not
settle it either, it only moves the question.

**There is nothing in this repo to read the answer off.** `grep` finds no
`freight`, `packing`, `round_off` or `other_charge` on any document in the
application; **no document this app prints carries a charge line today.**
`charge.py`'s heads serve the expenses ledger, which computes no tax at all —
and its "Transport / Freight" head is itself evidence for the *second* reading,
because a cost booked in an expenses ledger is by construction not the vendor's.

**Why this was stopped rather than decided.** An inflated taxable value on a
purchase order overstates the input tax credit we tell a vendor to bill us for,
and their invoice then does not reconcile against ours. That is not a defect
testing finds. Contrast **A2**, which was built: a discount is *before tax under
both readings of CC-2's wording*, so the tax base is invariant across the
ambiguity, and that invariance is what made it safe.

**Owner: the client-facing owner, with the client.** The question is one
sentence — *"on a purchase order, is a transportation or loading charge
something the vendor is being asked to bill us for, or something we pay
somebody else?"* — and Yogesh can answer it. It is not one of the BQ questions
and must not be settled internally.

**I. ~~A1 ships Draft-only~~ — the narrowing was LIFTED on 28 August 2026, and
this entry is CLOSED.** *(The finding below stands exactly as recorded.)*

✅ **The commercial question the finding said "has not been asked" was asked and
answered.** `can_edit_rates()` now refuses **only** `Cancelled`. The reasoning
that overturns the narrowing: the reason anybody wants an editable base rate is
that a wrong rate has **already gone out**, so restricting the unlock to Drafts
leaves exactly that case unsolved and removes the feature's purpose — a Draft
rate was never locked, it is a form nobody has submitted.

✅ **The objection the narrowing protected is answered, not discarded.**
`update_purchase()`'s *"a vendor has already been told a price and a quantity,
and changing them behind the document is how a dispute starts"* is still true —
and the dispute starts when the change is **invisible**, not when it is made. So
every reprice that moves a figure writes a `reprice_log` entry: who, when, and
old rate → new rate on each line that actually moved, rendered under the order.
Only moved lines are listed; a submit that changes nothing writes nothing and
says so. The trail sits inside `.po-panel`, which is `display:none` at print —
what the vendor holds is the order, not our record of having changed it.

⚠ **`Cancelled` is still refused, and that is not a lifecycle narrowing.** A
withdrawn order is not a live order; repricing it would restate a document we
have said is void — the same rule `ra.cancelled_reason()` states for a cancelled
bill.

**Four tests asserted the narrowing and were rewritten**, each keeping its old
assertion verbatim in a comment. **The original finding follows, unchanged:**

`purchase.can_edit_rates()` allows `status == "Draft"` and refuses the other
five. The reason is sound and is the code's own: `update_purchase()` refuses
commercial edits because *"a vendor has already been told a price and a
quantity, and changing them behind the document is how a dispute starts"*, and
`PO_STATUSES[0]` is **`Draft` — "written, not yet sent to the vendor"**, which
is precisely the case that reasoning does not cover.

**But the reason being sound is not the same as the narrowing being sold.**
CC-2 A1 reads "PO base rate editable" and its note reads "straightforward field
unlock" — no lifecycle qualification anywhere. This is the same shape as A6's
narrowing, and CC-2 says of that one that it *"must be explained to him rather
than silently applied"*. The same applies here and has not been done.

A1 is therefore recorded **PARTIAL** rather than BUILT, on the same principle
that holds A6 there: the code does less than the requirement line says, however
good the reason. Marking it BUILT would quietly assert a commercial answer.

**J. `/purchase/edit/<id>` is gated by `purchase.create`, not `purchase.edit`.**
*New, 27 August 2026. A deliberate classification, recorded because it reads
oddly until the reason is known.*

`purchase.edit` is labelled *"Update a purchase order's status"* and that is what
it means. Repricing changes what this company has agreed to **pay a vendor**,
which is the authority `purchase.create` already confers — somebody who can
raise a PO already chooses every rate on it — and a strictly larger authority
than marking a delivery received.

Every role holding `purchase.edit` today also holds `purchase.create`, so **the
grid does not move** (it was 7×61 when this was written and is 7×79 now); the classification is for the day a storekeeper is
given status rights and must not be able to reprice an order. **No permission
was minted**: inventing one would force a per-role decision CC-2's B4 does not
authorise an agent to take on the client's behalf, and B4 states exactly one
restriction (HR information away from Sales, Purchase and Accounts) and no grid.

**K. A classified page with no link is a page nobody finds — FOUND by sweep,
CLOSED 29 August 2026, third pass.** *New.*

The employee master shipped on 29 August 2026 correct, tested and permissioned,
with **no nav entry and no dashboard card**, to protect the print goldens during
an unattended pass. `test_there_is_no_nav_link_and_no_dashboard_card` existed to
stop that being "fixed" by accident and told the pass that adds the link to
delete it. **Its cost was that the owner could not find a page he had paid
for**, which is a delivery defect and not a presentation one.

**Enumerated before anything was changed**, which is how two more were found.
41 classified GET endpoints take no path argument; excluding forms their own
register offers and the pre-session and chip-hung session pages, **three** pages
were reachable and unlinked:

| endpoint | inbound `url_for` | verdict |
|---|---|---|
| `employee.list_employees` | 8, **every one inside `employee.py`** — an island | linked: nav **and** card |
| `auth.access_log` | **ZERO, anywhere in the application** | linked from `/users` — see below |
| `receipt.list_receipts` | 7, from `client.py` and `ra.py` | linked: card. The only top-level register with none |

⚠ **`/access-log` is deliberately NOT on the launcher.** That strip is for
registers somebody works in; the refusal log is a **diagnostic, not an audit
trail** — ABOUT.md §7 gap 23, an in-memory `deque(maxlen=500)` that dies with
the process — and putting it on the landing page would advertise it as more
than it is. Its parent is `/users`, which is where you go when somebody says
they were refused something.

**What replaces the deleted test** is a sweep over `app.url_map`:
`test_every_classified_page_is_reachable_from_the_nav_or_the_launcher` requires
every classified landing page to be a nav entry, a card, a form its own register
offers, or a **named exception with its reason written beside it**. Verified
non-vacuous: remove any one of the three links and it names it. A page added in
a later pass is covered the day it is registered.

⚠ **The nav/golden coupling is NOT closed by this and must not be read as
closed.** It is ABOUT.md §7's first gap, it cost five documents +248 bytes each
here, and it will cost the same five again on the next nav change. The fix is
the delivery challan's shape — a document route with no nav at all, which is why
the challan alone did not move — and re-baselining is not the fix.

⚠ **It cost the same five again on 29 August 2026, fifth pass** — **+342 bytes
each**, for the measurement register's nav entry — exactly as predicted, one
pass later. Two nav entries, ten re-baselines, two passes. The prediction was
right and the fix is still unbuilt.

**L. The pre-measurement RA bills — a SECOND grandfathered set, and it is
pinned. 29 August 2026, fifth pass.** *New.*

`created_by` was the first. This is the second and its shape is identical: a
rule arrived after the records it governs, and neither obvious answer is
acceptable — refusing every existing installation bill strands live records,
allowing them silently pretends the rule held when it did not.

**Measured on the live database: ONE bill.** Seven RA bills exist, one is on the
installation leg, and it claims a quantity with no measurement behind it —
`SF/RA/26-27/0006`, RA1 on project *Work2*, quantity 1.
`tools/backfill_measurement_pin.py --write` marked it `pre_measurement = True`
and wrote `{"at": …, "count": 1, "ids": [...]}` to
`STORE["settings"]["measurement_migration"]`.

- The bill **keeps its typed quantity** — nothing recomputed, no figure moved.
- It renders a **"Typed quantity"** marker **on screen only**. Never on paper: a
  note on an issued claim saying its figures were typed is exactly the sentence
  nobody wants read by a main contractor, and a test renders the printed sheet
  and asserts every spelling of it is absent.
- Its project keeps the **BOQ ceiling** in `ra.overclaims()`, so the chain is
  not stranded — and a test asserts the ceiling **moves** the moment an approved
  sheet lands, so the exception does not become a permanent exemption.
- The mark is **never inferred** from a missing measurement. Inferring it is how
  the set would grow.

⚠ **`tests/test_measurement_pin.py` is the point of the whole rule**, and it
carries its own vacuity check: the sweep passes on a fresh database because it
finds nothing, so a **second** test plants exactly the record that must be
caught and asserts the same walk catches it. That is the defect pass D found in
two of its own tests, closed here by construction rather than by intention.

✅ ~~**M. `/measurement/` is UNREACHABLE on the live database until an Owner
acts, and that is a deliberate hand-off rather than an omission. 29 August
2026.**~~ **RESOLVED 30 August 2026 (pass F) — and it was worse than this entry
knew.** *Kept in full below, because the reasoning is right and only the
disposition changed.*

The hand-off was never taken up. On 30 August the live database was measured and
held **fourteen** permissions that reached **no role at all** — not six. The
other eight are `employee.*` (**C4**) and `attendance.*` (**C5**), minted on
29 August and unreachable ever since, so **C4 and C5 stood on the board as BUILT
while nobody, the Owner included, could open either page.**

All fourteen are now granted — **46 grants across 6 roles** — authorised in
advance by the **30 August 2026 override block**, which was written and
committed **before** the mutation rather than acknowledging it afterwards. That
is the discipline the fifth block asked for, and it is the whole reason this
entry could be closed rather than repeated.

⚠ **The class is closed, not the instance.** The repair is now general —
`auth.role_permission_drift()`, `auth.orphan_permissions()` and
`auth.apply_drift()`, driven by `tools/reconcile_role_permissions.py`, a dry run
by default that prints the entire proposal before it writes — instead of a
fourth copy of the same twenty lines pasted into a migration written for
something else. `tests/test_permission_reachability.py` is the guard, and its
docstring records that **the obvious form of that test cannot fail**, because
the Owner role is `list(_ALL_PERMS)` and holds every permission by
construction. See ABOUT.md §2g.

The original entry, unchanged:


`auth.ensure_builtin_roles()` never rewrites an existing role's permission list
— once an Owner has edited what Director means, a restart must not undo it — so
the six new `measurement.*` permissions exist in `auth.BUILTIN_ROLES` and on a
fresh database, and **not** on the role records the live database already holds.
Nobody there holds `measurement.view`, so `auth._gate()` refuses the whole
module, **including for an Owner**: there is no Owner bypass in the gate.

The previous migration solved the identical problem by silently rewriting four
live role records. That was disclosed by pass D and is acknowledged
retrospectively in the fifth override block, **which says the next migration
touching identity data must be authorised on its own terms.** So this one does
not take that decision: `--grant-roles` exists, prints exactly what it would
write, is **off by default**, and **was not run**.

**One command closes it**, and it is the client-facing owner's to type:

```
python tools/backup_db.py --label pre-measurement-grants
python tools/backfill_measurement_pin.py --write --grant-roles
```

or, with no code at all, four to six ticks per role at `/roles/edit/<id>` —
Owner, Director and Operation Head take all six; Sales Manager and Accountant
take `measurement.view` and `measurement.print`. Purchase Manager and HR take
none, by our reversible default and by B4's wall respectively.

---

## 7. Legend

- **BUILT** — code exists **and** tests cover it. Nothing was upgraded to BUILT on the basis of having been opened in a browser.
- **PARTIAL** — some of it exists; the "What is left" column names precisely what does not.
- **NOT STARTED** — no code. Written in preference to guessing wherever evidence was absent.
- **BLOCKED** — cannot be built until a named decision is taken by a named owner. §5 carries both.

The **Browser?** column is ticked by hand after someone has actually opened the
page. It is never filled in by a generated pass.
