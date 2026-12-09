# Samruddhi Fire QMS

**Before doing anything in this repo, read [ABOUT.md](ABOUT.md) in full.**

It is the project's context anchor — architecture, per-page instructions, data
shapes, known gaps, and which files are stale. Do not infer structure from file
names or from `integration.py` / `product_view_additions.py` (both are dead
docs; ABOUT.md §8 explains why).

Two documents are easy to miss because nothing else used to point at them.
[INTRODUCTION.md §4](INTRODUCTION.md) holds the full document map; these two are
the ones you are most likely to need and least likely to find:

- [CLIENT_CHANGES-2.md](CLIENT_CHANGES-2.md) — **Phase 3 scope** (3A / 3B / 3C)
  from the 19 August 2026 meeting. Read it before touching users, approvals,
  attachments, measurement, the merged RA or labour cost. It is a
  specification, not permission to build: the CLIENT_CHANGES.md §0 gate applies
  to it in full.
- [SOURCE_DOCUMENTS.md](SOURCE_DOCUMENTS.md) — what the client's own 18 source
  documents contain, and what that evidence does to DOMAIN.md. Read it before
  asserting how their paperwork behaves. Every finding is OPEN; none is
  actioned.

Fast facts so you don't get it wrong before reading:

- Flask app, **no `/templates` and no `/static`** — all HTML is f-strings passed
  to `render_template_string()`, all CSS is Python string constants, all images
  are inlined base64 data URIs.
- Because HTML lives in f-strings, **literal `{` and `}` in embedded CSS/JS must
  be doubled** (`{{` / `}}`). This is the most common way to break a page here.
- `store.STORE` is one shared dict mutated in place; `db.py` persists it by
  snapshotting and diffing after every request.
- Seller-side app: we issue the quotation, the customer sends us the PO.
- **User text is escaped at every site where it reaches HTML** (27 Aug 2026).
  Use `P.esc` at the interpolation site — never a response filter, never on a
  money or quantity format, and never on a value a helper already escaped
  (`quotation._meta()` and `docsheet.sig_block()`'s arguments take pre-escaped
  values). JSON going into a `<script>` uses `pipeline.json_for_script()`.
  `render_template_string` is gone from every module; do not reintroduce it.
  ABOUT.md §9 has the rule, §7.7 has the sinks that are easy to miss.
- **The employee rate is a DAY rate, not a monthly salary** (30 Aug 2026), and
  `wage_days_per_month` is deleted. ⚠ **A record carrying `monthly_salary` and
  `rate_model: "pre_day_rate"` is a closed historical set — NEVER convert one
  arithmetically.** A monthly figure reread as a day rate is about twenty-six
  times too large; `employee.day_rate_of()` refuses to answer for a marked
  record and `attendance.cost_of()` produces no figure at all. `site` on both
  those records is an **address-book picker**, and an unmatched legacy string is
  left, marked `unmapped` and reported — never fuzzy-matched. ABOUT.md §3.
- **The product catalogue is HIDDEN from everybody, an Owner included, and
  the quotation picker FOLLOWS that switch** (11–12 Sep 2026). The hide is
  one line — `auth.HIDDEN_BLUEPRINTS = {"product"}` — a toggle, not a
  deletion: permissions, registry rows and every role's grants are untouched,
  and `product.py` was not edited. While hidden, `/quotation/create` is
  written from the SPEC LIBRARY through the leaf `specpick.py` — **Supply
  only, no installation leg**; empty the set and it is the product picker
  **byte-identical to `1d7725a`** (a golden holds that). `quotation.py` is
  unfrozen for exactly three functions (`_product_catalog_json`,
  `_process_selections`, `create_quotation`), which branch on the switch by
  function-body import and nothing else; `tests/test_nav_user_chip.py` holds
  that. ABOUT.md §2g and §5 `/quotation`.
- **The APPROVAL LADDER is SWITCHED OFF in code** (12 Sep 2026) —
  `approval.LADDER_ON = False`, read through `approval.ladder_on()` and
  nothing else, no `/settings` control by design. Every approve/reject route
  is refused for everyone, an Owner included; an undecided document prints
  and downloads; a decision already taken (APPROVED / REJECTED) is never
  overturned; every record created while off is stamped
  `raised_while_approvals_off` at create and is never gated when the ladder
  returns. ⚠ **The measurement cap still binds** — a saved sheet is the
  installation ceiling (`measurement.feeds_ceiling()`), and `ra.py`'s
  grandfather rule was not touched. Built code stays; B6, B7 and C2 stay
  BUILT. The ladder-proving tests run ON through `conftest.ladder_on`;
  `tests/test_approvals_off.py` is the OFF state. ABOUT.md §2i and §2j.
- **DEMO DATA IS OFF BY DEFAULT — `SAMRUDDHI_DEMO_DATA`, and your checkout
  will look EMPTY without it** (25 Sep 2026). It is the one environment
  variable here whose default is the **production** value, because the failure
  that matters is a client box nobody configured. No demo products, no demo
  addresses, no demo BOQ — that is not a broken checkout. `.env.example` ships
  `true`, so `cp .env.example .env` gives you the demo, and
  `tests/conftest.py` forces it on. The **spec library, charge heads and
  measurement grid columns are GENUINE DEFAULTS** and seed whatever it says.
  `product.py` is frozen, so its seeder is disarmed from
  `app.disarm_frozen_demo_seeder()` rather than edited. ABOUT.md §2g and §7
  gap 35.
- **The suite does NOT read your `.env`** (25 Sep 2026) — `conftest`
  neutralises `load_dotenv` before `db` is imported, so `python -m pytest` is
  a usable check on the production box. A test that needs a setting sets it
  itself, with `monkeypatch`. The application still reads `.env` normally.
- **Every statutory number series has a settable starting FLOOR**, and the
  rule and the scan live in the leaf **`series.py`** — not in `settings.py`,
  because **`boq.py` may not import `settings.py`**. `next = max(existing max
  in the scope + 1, floor)`; a blank floor is byte-identical to the old
  behaviour; an FY-reset series' floor is stored **with its financial year**,
  so Rule 46(b)'s April reset to `0001` still happens. `quotation.py` is
  frozen and its series deliberately has **no** floor. ⚠ **No lock was
  added** — the minters are still unguarded scan-max-then-plus-one, which is
  why `--workers 1 --threads 1`. ABOUT.md §7 gap 36.
- **A BOQ is saved AS IT IS** (6 Oct 2026, the §0 forty-fifth block): a blank
  box is stored `None` — quantity, rates, base, escalation, discount — and the
  amount is absent with it; a 0 is 0; nothing blocks on a blank (§7 gap 42
  closed), and only text TYPED into a numeric box is refused. A record saved
  so carries `blank_model: "as_is"`. ⚠ **A record WITHOUT it is a closed
  historical set — never migrated, never "fixed"**: its 0s may have been
  blanks and cannot be told apart, so they print and bill as the 0s they are.
  The shared reader's default is the same rule; `sheetimport.build(…,
  guided=True)` is the old one, kept for the work order. ABOUT.md §3 *As it is*.
- **The project P&L (CC-2 C6) is BUILT and DERIVED** (8 Oct 2026, the §0
  forty-seventh block): all arithmetic in the new module **`pnl.py`**, rendered
  by `projectview._pnl_panel()`, nothing stored. `projectview.py`'s
  "no margin, no net" prohibition is **lifted for that one panel only** — every
  other panel stays under it. ⚠ **`project.pnl` is a PANEL permission** (Owner +
  Director by default, `auth.PANEL_PERMISSIONS`): it gates no endpoint, and a
  reader without it gets `/projects/view` and `/projects/` byte-for-byte as
  before (`tests/test_pnl_access.py` pins that against `3a14375`). The labour
  row also needs `attendance.view`. ABOUT.md §5 `/projects`.
- **DELETING A DOCUMENT IS OWNER-ONLY — EXCEPT FOR FIVE ROUTES** (22 Sep 2026,
  narrowed 21 Oct 2026). `auth.OWNER_ONLY` is a second gate checked *on top of* the
  permission, so granting `ra.delete` at `/roles/edit/<id>` does **not** let a
  Director delete an RA bill. ⚠ **Five endpoints left that set on 21 Oct 2026**
  (CLIENT_CHANGES.md §0 **fifty-second** block) and are gated by their
  permission alone: BOQ, quotation, proforma and PO delete, plus the draft work
  order that mirrors the PO. They are named in `auth.PERMISSION_ONLY_DESTROYS`,
  which **nothing reads at runtime** — the gate still consults `OWNER_ONLY` and
  nothing else. The Tax Invoice's cancel stays Owner-only; so do the other
  twelve. ⚠ **23 Nov 2026 (§0 eighty-sixth block): taking an attendance
  import out left `OWNER_ONLY`** (`payroll.delete` + "only your own import"
  unless Owner, `payimport.may_take_out()`), and a **DRAFT** payslip can be
  deleted under `payroll.delete` (never an issued one); both are in
  `PERMISSION_ONLY_DESTROYS`. A separate `auth.OWNER_ONLY_PAGES` (§0
  eighty-fifth block) gates `/attendance/assign-projects` to the Owner — a
  page, not a destroy. **A new delete route is in neither set and
  `tests/test_owner_only_delete.py` fails until you choose its tier** — and
  that choice needs a §0 block, not a judgement call. ⚠ **`docs/ACCESS_MATRIX.md`
  does not model this gate at all** and overstates every grant it covers
  (ABOUT.md §7 gap 80), so do not answer "can a Director delete X?" from the
  grid alone.
- **The app is closed (Phase 3B, 26 Aug 2026).** Every route is gated by
  `auth.ROUTE_PERMISSIONS`, and **an endpoint missing from that registry is
  refused, not opened** — so a route you add is unreachable until you classify
  it, and `tests/test_access_control.py` fails until you do. On a fresh
  database every URL redirects to `/setup`; `python tools/seed_users.py
  --password "…"` is the same job from a terminal. ABOUT.md §2g is why it is a
  central registry and not a decorator.

- **Six create routes take an `imported=` keyword** (18 Oct 2026) —
  `purchase.create_purchase`, `quotation.create_quotation`,
  `measurement.create_ms`, `challan.create_dc`, `po_draft.create_po`,
  `ra.create_ra` — and the proforma's `create_proforma`, `from_boq`,
  `edit_proforma` and, from 23 Nov 2026 (§0 eighty-ninth block),
  `create_standalone` (`/proforma/new`) — the one seam `docimport.py` (Import from Excel) renders that
  form through on a GET. Flask never passes it and the POST never reads it;
  keep it that way when editing those routes. Nothing imported is saved until
  the document's own Save, and a BOQ line is reached by `line_id` only after
  the operator confirms the sheet's proposal. ABOUT.md §5 `/import`.
  ⚠ **The AI assistant uses the same seams** (9 Dec 2026, §0 ninety-sixth
  block) to open a DRAFTED challan, product inquiry, PO or expense — and
  `charge.new_charge` gained one. The AI never saves; ABOUT.md §2q.

- **A line's picture is a FILE, never base64 on the record** (21 Oct 2026).
  `lineimage.py` (a leaf) re-encodes it and writes it once under
  `attachment.root()/line-images/`, named by its own sha256; a PI, PO or
  draft-PO line — and a spec clause, the library default — carries only
  `image: <id>`, and `lineimage.src_of()` is the one reader. The Image column
  is drawn **only on a document that has a picture**, which is what keeps
  every golden still. Every extra-parts row carries a hidden `extra_image` so
  a reprice keeps each picture on its own part. ABOUT.md §3 *Line pictures*,
  §5 *Pictures*.

- **Every printed letterhead opens with the client's own BANNER, a picture**
  (21 Oct 2026) — `branding.letterhead_top()`, called by all three places
  that draw a letterhead (`docsheet.letterhead()`, the BOQ's, the quotation's).
  Never write the text name back into one of them. It prints **130 mm wide on
  purpose** — at full width it pushed a short quotation onto a second page.
  Rebuild it with `assets/build_banner.py`, never by dropping in a screenshot,
  and change `COMPANY_TAGLINE` with it. ABOUT.md §6 *The letterhead banner*.

- **Every document is raised FROM the BOQ, and the RA set is THREE** (22 Oct
  2026). `/boq/view`'s *Raise from this BOQ* bar carries RA · Supply,
  RA · Installation and **RA · Supply & Installation — which is the MERGED RA**
  (`/merged/create?boq=`), never a mixed-leg bill; all three are always drawn,
  greyed with a printed reason when the step before is missing. The
  **Proforma and Tax Invoice raised from a BOQ** (`/proforma/from-boq`,
  `/invoice/from-boq`) are the ordinary documents in their own series, built by
  `proforma.boq_line_items()` / `boq_figures()` — legs stacked, never one
  combined rate. ⚠ **This reversed CLIENT_CHANGES.md item 7's answer**, and a
  BOQ tax invoice is NOT counted against the RA bills on that schedule (ABOUT.md
  §7 gap 78) — it is named on the form, never blocked. ABOUT.md §5 `/boq`.

- **The PAYSLIP is `payroll.py`, and the muster is still not payroll** (29 Oct
  2026, CLIENT_CHANGES.md §0 fifty-fifth block, CHARGED). A slip SNAPSHOTS its
  month and prints from its own rows; Basic and OT come only from
  `attendance.month_figures()` — `payroll.py` and `payimport.py` may not reach
  the wage arithmetic. Net rounds to the rupee HALF UP (not `round()`, gap 84);
  an advance bigger than the wages pays 0 and carries the rest as next month's
  advance. Loan balances are DERIVED from `pay_entries`, never stored. The
  muster gained two statuses, **half** and **paid_leave**, through the
  `DAY_SHARE` table — never a literal in `cost_of()`. The client's monthly
  sheet imports through `sheetimport.py`, columns found by HEADER, blank ≠ 0,
  names matched exactly, a marked day never overwritten. ABOUT.md §5 `/payroll`.

- **SITE LABOUR REACHES THE PROJECT P&L, as an ESTIMATE and then an ACTUAL**
  (5 Nov 2026, the §0 sixty-sixth block; [docs/LABOUR_PL.md](docs/LABOUR_PL.md)
  is the diagnosis it was built from). All the arithmetic is
  `attendance.labour_split_of()` — the one sum `pnl.py` takes — and it reads
  `STORE["payslips"]` **directly**, because `payroll.py` imports
  `attendance.py` and an import back is a cycle. Until a worker's payslip for a
  month is **ISSUED** that month is the muster's estimate; once issued it is
  the slip's own **wages + OT + travel + other allowance** (other allowance
  from 6 Nov 2026, §0 sixty-seventh block), split across projects by **paid
  days** with the worker's **whole month** as the denominator. ⚠ **Advances,
  loans, loan recovery, the statutory heads and the round-off are NEVER
  project cost.** A Draft or CANCELLED slip leaves
  the month on the estimate, by one condition and not a reversal.
  `labour_cost_of()` is untouched and still prices the muster's own
  presentation. ⚠ **The import reads EVERY TAB — one tab per site** (§0
  sixty-eighth block, 6 Nov 2026): a tab's site is its SITE column, else its
  name; one person across tabs is one worker-month; a day on two tabs is
  imported on neither; the site is asked once per SITE NAME and saved
  (`settings["pay_import_sites"]`); ⚠ at a shared site the PROJECT is
  asked PER WORKER (`wproj_<row>_<site>`, §0 eighty-fourth block, 23 Nov
  2026), defaulting to that worker's project at that address last month,
  else blank and required — the saved mapping no longer answers it; the
  last-month default fills only days with no site. Before that block the
  project was decided per worker at import,
  with a **No project (overhead)** choice; `labour_overhead` is stored **only
  when True** so an absent key still means LEGACY. Unassigned labour has a
  worklist, `/attendance/unassigned`, under the new **`labour.assign`** (Owner
  + Director), and `tools/backfill_labour_projects.py` is the bulk pass — dry
  run by default, and it never guesses. ABOUT.md §3 properties 5a and 5b, §5
  `/attendance` and `/projects`.

- **The printed BOQ and quotation open with a PRICE SUMMARY page** (25 Nov
  2026, CLIENT_CHANGES.md §0 ninetieth block), laid out by the leaf
  **`pricesummary.py`** (store + pipeline only) and fed each chain's OWN
  figures; it computes no money. ⚠ **A document prints its own
  `summary_terms`, never the live `/settings` TERMS LIBRARY** (categories,
  On-by-default ticks; 26 Nov 2026, §0 ninety-first block) — the ticked terms
  copied at create, more added per document from the library or typed,
  `tools/backfill_terms.py` for the existing set (dry run by default; runs at
  deploy). `price_summary_on` absent is ON; `print_orientation` absent is the
  document's own page (BOQ landscape, quotation portrait), and a portrait BOQ
  is a re-layout (`boq._section_table_portrait()`), never a shrink.
  ABOUT.md §2o, §3 *Price summary fields*.

One more document is easy to miss and is the one to reach for before answering
"who can do what": [docs/ACCESS_MATRIX.md](docs/ACCESS_MATRIX.md) — the 7 roles
× 95 permissions grid, generated by `tools/dump_access_matrix.py` and never
hand-edited (its own header line is the figure to trust; this sentence has been
stale before). **Regenerate it in the same commit as any change to a permission,
a role or a route classification**; `tests/test_access_matrix_doc.py` fails until
you do.

When you change architecture, a data shape, or a route — update ABOUT.md in the
same commit.

Any pass that changes the build state of a Phase 3 item must update
[PROGRESS.md](PROGRESS.md) in the same commit, header block included.
PROGRESS.md is regenerated from code, never edited to match a plan.
