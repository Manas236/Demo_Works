# CLIENT_CHANGES — what the client asked for

> **This file owns:** the client-facing status of every change the client has
> asked for, and the open questions we are waiting on them to answer.
>
> **This file does not own:** engineering gaps we found ourselves (→
> [ABOUT.md §7](ABOUT.md)), the ordered work queue (→ [STATE.md](STATE.md)),
> the business reasoning (→ [DOMAIN.md](DOMAIN.md)), or anything architectural
> (→ [ABOUT.md](ABOUT.md)).
>
> Where an item appears here **and** in ABOUT.md §7, this file owns the
> client-facing status and links to §7 for the technical detail. It does not
> restate it. §7 is the list of defects *we* found; this is the list of things
> *they* asked for. An item can be on both, and the two entries answer
> different questions.

---

## 0. Standing rule — read this before you act on anything below

**This file is a status record. It is NOT a work queue.**

**Gated: new scope priced into Phase 2.** Nothing here that is Pending may be
started until quotation **MG/SF/2026-02** is signed by the client. That is a
commercial gate, not an engineering one, and it is not yours to reach a view on.

> ### ⚠ OVERRIDDEN — 14 August 2026, by Manas Gawde
>
> **The gate above was overridden, not lifted and not met.** Quotation
> **MG/SF/2026-02 was still unsigned** on 14 August 2026 when Phase 2 work
> began. Manas took the decision to proceed anyway and instructed that the
> override be recorded rather than the rule deleted.
>
> **The rule above still stands and is still the default.** It is written in
> the present tense because it is still the policy; this block is the record
> that it was consciously set aside on one occasion, by the person entitled to
> set it aside. It is not evidence that the gate never existed, and it is not a
> precedent that clears the next item.
>
> **What proceeded under the override:** item 8, the receipts ledger, built on
> 14 August 2026. Anything else Pending is **still gated** and still needs
> either the signature or its own recorded override.
>
> **This does not convert Pending work into no-charge work.** §0's exemption
> covers defect and reachability fixes against scope already sold under
> MG/SF/2026-01; it does not cover item 8, which is new scope priced into
> MG/SF/2026-02 and remains chargeable there. Starting it early changed **when**
> it was built, not **what it costs** or **who agreed to it**.
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, this work was done against an unsigned
> quotation.
>
> ---
>
> ### ⚠ EXTENDED — 15 August 2026, by Manas Gawde
>
> **A second and third item proceeded under this same override, and MG/SF/2026-02 was
> still unsigned on 15 August 2026.** This block is extended rather than
> rewritten: the 14 August decision above stands exactly as recorded, and this
> is a second occasion, not a restatement of the first.
>
> **What proceeded:** **item 3** — removing the certified amount / certified
> quantity section from RA bills, and building the draft / issued / cancelled
> lifecycle that replaces the edit lock certification was providing as a side
> effect.
> And **item 2** — Client-wise segregation, giving a top-level ledger and near-duplicate
> client detection.
>
> **Items 2 and 3 remain CHARGEABLE under MG/SF/2026-02.** Section 7 of that quotation
> prices item 3 at **Rs 4,000**, and item 2 is also chargeable. They are **not** a §0 no-charge exemption: §0 exempts defect
> and reachability fixes against scope already sold under MG/SF/2026-01, and
> these are neither. Building it early changed
> **when** it was built, not **what it costs** or **who agreed to it**.
>
> **The gate is not lifted.** Every still-Pending item — 4 and 5 — continues
> to need either the signature on MG/SF/2026-02 or its own recorded override,
> decided by the client-facing owner. Overrides are not a precedent and do
> not make a subsequent one automatic; an override remains a decision that is taken and
> recorded, never one an agent may take, infer, or extend.
>
> **The commercial risk is unchanged and is restated deliberately:** if
> MG/SF/2026-02 is never signed, items 8, 3, and 2 were built against an
> unsigned quotation.

> ### ⚠ OVERRIDE — 16 August 2026, by Manas Gawde
>
> **A new block, not an amendment.** The 14 August and 15 August blocks above
> stand exactly as written and nothing in them has been edited, reformatted or
> re-scoped. This is a third occasion, decided on its own date.
>
> **MG/SF/2026-02 was still unsigned on 16 August 2026**, and Manas took the
> decision to proceed anyway.
>
> **What proceeds under this override:** **item 5** — the Delivery Challan
> raised from a BOQ, built 16 August 2026.
>
> **It also, and deliberately, authorises item 4 — the draft PO, built on 15
> August 2026 with no recorded override of its own.** The EXTENDED block above
> names only items 3 and 2; item 4 shipped alongside them and was left standing
> outside any authorisation, and the note further down §0 recorded that rather
> than resolving it, because resolving it was the client-facing owner's
> decision and not an agent's. **That decision is taken here.** The date gap is
> named rather than papered over: item 4 was built on **15 August 2026** and
> authorised on **16 August 2026**, one day later. This is a fresh dated
> authorisation covering earlier work, not a retrospective edit to the 15
> August block — amending an override to cover work it does not mention is
> precisely the act §0's own rule forbids.
>
> **Neither item becomes no-charge work.** §0's exemption covers defect and
> reachability fixes against scope already sold under MG/SF/2026-01. **Items 4
> and 5 are new scope priced into MG/SF/2026-02 and remain chargeable there.**
> Building them early changed **when** they were built, not **what they cost**
> or **who agreed to them**.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent
> may take, infer, or extend.
>
> **The commercial risk is the client's to carry and ours to have flagged, and
> it is restated deliberately:** if MG/SF/2026-02 is never signed, items 8, 3,
> 2, 4 and 5 were all built against an unsigned quotation.

> ### ⚠ AUTHORISATION — 16 August 2026, by Manas Gawde — BOQ → real purchase order
>
> **A new block, not an amendment.** Every block above stands exactly as
> written; none has been edited, reformatted or re-scoped. This is a fourth
> occasion, and it is a **different kind** of one from the three above it,
> which is why it is worded from scratch rather than extended onto the last.
>
> **What proceeds:** raising a **real purchase order from a BOQ**
> (`/purchase/from-boq/<id>`) and **converting a priced draft PO into one**
> (`/purchase/from-draft/<id>`), together with the `boq_id`, `project_id` and
> per-line `line_id` that `purchase.py` needed to carry them. Built 16 August
> 2026.
>
> #### ⚠ This work is NOT on the client's change list at all
>
> **It is not item 4, it is not item 5, and it is not any other numbered item
> in this file.** The client has not asked for it. Read §2's item 4 and item 5
> and you will find the draft PO and the delivery challan; you will not find
> this, because nobody outside this office has ever requested it. It was
> identified here — the operator wanted work raised from a schedule to land in
> the ordinary purchase order register, and ABOUT.md §7 had already recorded
> that real procurement cost has no path to a project — and it was built on
> that basis.
>
> That distinction is the whole reason this block exists rather than a line
> added to the one above. The three overrides above set aside a **commercial
> gate on scope the client had asked for and we had priced**. This one
> authorises scope that **has never been asked for and has never been priced**,
> which is a different decision with a different risk attached, and folding it
> into a block about items 4 and 5 would have quietly reclassified it as
> something the client is expecting.
>
> **MG/SF/2026-02 was still unsigned on 16 August 2026.** Manas took the
> decision to proceed anyway and instructed that it be recorded rather than the
> rule deleted, exactly as on 14, 15 and 16 August.
>
> #### ⚠ No charge has been agreed for this, and none may be assumed
>
> **It is not covered by MG/SF/2026-02**, because it is not in it — that
> quotation prices the numbered items in §2 and this is not one of them. **It
> is not a §0 no-charge exemption either**, because that exemption covers
> defect and reachability fixes against scope already sold under
> MG/SF/2026-01, and a purchase order raised from a bill of quantities is new
> capability rather than making sold capability work.
>
> So it sits in neither bucket: **built, unrequested, unpriced, and with no
> charge agreed by anybody.** Whether it is billed, folded into a later
> quotation, or given away is a commercial decision for the client-facing
> owner to take with the client, and it has not been taken. **No agent may
> record it as chargeable, as delivered-no-charge, or as covered by any
> existing quotation**, and no agent may raise it with the client — the
> conversation is Manas's to have.
>
> **The gate is not lifted and this is not a precedent.** It is still the
> default and it still stands. That work outside the change list was authorised
> once does not make the next piece of unrequested work authorised, and an
> override remains a decision that is taken and recorded, never one an agent
> may take, infer, or extend. If anything, this block is the stronger warning
> of the four: the three above it are about *timing*, and this one is about
> *scope*.
>
> **The commercial risk is the client's to carry and ours to have flagged:**
> if MG/SF/2026-02 is never signed, items 8, 3, 2, 4 and 5 were all built
> against an unsigned quotation — and this work was built against no quotation
> at all.
>
> **Where the technical record lives:** [ABOUT.md §2](ABOUT.md) for the routes
> and the `purchase.py → boqpick.py` edge, [ABOUT.md §7](ABOUT.md) for the
> project-cost gap it narrows and the part of it that stays open, and
> [tests/test_boq_to_po.py](tests/test_boq_to_po.py) for what is actually
> guaranteed.

> ### ⚠ SUPERSEDED IN PART — 23 August 2026, by Manas Gawde — the draft PO half only
>
> **A new block, not an amendment.** The 16 August AUTHORISATION block above
> stands exactly as written; nothing in it has been edited, reformatted or
> re-scoped. This block supersedes **one half** of it and leaves the other half
> standing, and the two halves must not be collapsed into each other.
>
> **What changed on the outside.** Quotation **MG/SF/2026-02** was **sent on
> 21 August 2026 and has been read by the client.** Its **section 3**, titled
> *"Built since MG/SF/2026-01 — at no charge"*, lists F.01 to F.05 as built,
> included in the handover, and not charged for. **F.05 is the draft PO
> conversion** — *"a draft purchase order becomes a purchase order without
> re-entering a single line"*, which is `/purchase/from-draft/<id>`.
>
> #### The draft PO → PO route: the 16 August prohibition is SPENT
>
> The 16 August block forbade any agent recording that work as
> delivered-no-charge or as covered by any quotation, and forbade any agent
> raising it with the client. **It was written to protect an option to charge,
> and that option has now been spent by the client-facing owner in the ordinary
> way** — by telling the client, in writing, that the work is built, is in the
> handover, and is not charged for.
>
> So for **`/purchase/from-draft/<id>` only**, the 16 August prohibition no
> longer binds. That route may now be recorded as **delivered at no charge**,
> because that is exactly what the client has been told. Recording anything else
> would put this file in conflict with a commercial document the client is
> holding — and the document he is holding wins.
>
> [CLIENT_CHANGES-2.md](CLIENT_CHANGES-2.md)'s *"Already built, not in Phase 3"*
> section states it that way, and is **correct**. It carries a pointer back to
> this block.
>
> #### The BOQ → PO route: the 16 August prohibition STANDS, in full
>
> **`/purchase/from-boq/<id>` appears nowhere in MG/SF/2026-02.** It is not in
> section 3, it is not in 3A, 3B or 3C, and there is no reference anywhere in
> that quotation to a purchase order raised directly from a BOQ. **The client has
> been told nothing about it.**
>
> It therefore remains exactly what the 16 August block says it is: **built,
> unrequested, unpriced, and with no charge agreed by anybody.** Every sentence
> of that block continues to bind for this route — no agent may record it as
> chargeable, as delivered-no-charge, or as covered by any existing quotation,
> and no agent may raise it with the client. That conversation is still Manas's
> to have, and it has not been had.
>
> **The two routes were authorised in one block and are resolved separately on
> purpose.** They shipped together, in one piece of work, on the same `boq_id` /
> `project_id` / per-line `line_id` foundation — which is precisely what makes
> them easy to collapse into one another, and precisely why collapsing them would
> give away the only one of the two that is still worth anything.
>
> #### The scope of this supersession, stated so it cannot be stretched
>
> **This block supersedes the 16 August prohibition for one route and for no
> other work.** It is not a general finding that a sent quotation spends every
> prohibition in this file, and it is not a finding about section 3 as a whole.
> **No agent may extend it** — not to the BOQ → PO route, not to items 8, 3, 2,
> 4 and 5 (which are **chargeable** under MG/SF/2026-02 and are untouched by
> this), and not to anything built later. A supersession is a decision the
> client-facing owner takes and records, exactly as an override is; it is never
> one an agent may take, infer, or extend.
>
> **The gate is not lifted and this is not a precedent.** MG/SF/2026-02 is
> **valid until 28 August 2026** and was still **unsigned** when it was sent.
> Section 3 disclosing work as already delivered at no charge does not sign the
> rest of that quotation and does not authorise a single Phase 3 item;
> [CLIENT_CHANGES-2.md](CLIENT_CHANGES-2.md) stays gated in full.

> ### ⚠ OVERRIDE — 26 August 2026, by Manas Gawde — Phase 3B, access control only
>
> **A new block, not an amendment.** Every block above stands exactly as
> written; none has been edited, reformatted or re-scoped. This is the sixth
> occasion and the **first that reaches into Phase 3**, which is why it is
> worded from scratch rather than extended onto the block above it.
>
> **MG/SF/2026-02 was still unsigned on 26 August 2026**, and is **valid until
> 28 August 2026** — two days after this decision. Manas took the decision to
> proceed anyway and instructed that it be recorded rather than the rule
> deleted, exactly as on 14, 15, 16 and 23 August.
>
> #### What proceeds
>
> **Phase 3B items B1, B2, B3, B4 and B5 only** — user accounts and login,
> permissions as named strings minted in code, the Owner / Admin split, the six
> client roles, and default-deny access control across all 72 endpoints. Built
> 26 August 2026 in `auth.py`.
>
> **B6 (approvals), B7 (unapproved documents are view-only) and B8 (file
> attachments) are NOT authorised by this block and were not built.** They are
> the rest of 3B and they remain gated in full. So does every item of 3A and 3C.
>
> #### Two deviations from CLIENT_CHANGES-2.md, taken deliberately
>
> Both were put to the client-facing owner as decisions before any code was
> written, and neither is an agent's reading of the spec.
>
> 1. **B5's two-stage rollout was collapsed into one.** B5 asks for audit mode —
>    log what would be refused, run it, then flip to enforce. This enforces from
>    the start. 3C's approvals cannot be built on an unenforced layer: "an
>    unapproved document may be viewed but not printed" is not a guarantee an
>    audit-mode hook makes, so building B6 and B7 on one means re-verifying all
>    of it afterwards — and a second audit-mode pass needs a second override
>    cycle this calendar does not have. **The logging half of audit mode was
>    kept as a condition of the decision**: every refusal records the user, the
>    endpoint and the permission wanted, because the enumeration test proves no
>    endpoint is *unclassified* but cannot see one classified *too tight*.
>
> 2. **B3's Owner tier was built, and it is not in the six roles B4 names.**
>    B4 lists Director, Operations Head, HR, Sales Manager, Purchase Manager and
>    Accountant; B3 separately requires an Owner who defines what a role *means*
>    and an Admin who cannot. Seven roles ship, not six. Without the seventh the
>    client's own Directors could rewrite any role definition, which is the one
>    thing B3 says they may not do.
>
> #### It remains chargeable, and the price is unchanged
>
> **Phase 3B is priced in MG/SF/2026-02 and stays priced there.** This is not a
> §0 no-charge exemption: that exemption covers defect and reachability fixes
> against scope already sold under MG/SF/2026-01, and an access-control layer is
> new capability. Building it early changed **when** it was built, not **what it
> costs** or **who agreed to it**. No agent may record any part of 3B as
> delivered-no-charge or as covered by MG/SF/2026-01.
>
> **One thing inside this work is genuinely exempt and is recorded as such:**
> the `SECRET_KEY` demo default ([ABOUT.md §7](ABOUT.md) gap 8). That is a
> security defect in code already sold under MG/SF/2026-01, it is named in
> CLIENT_CHANGES-2.md's own "Security items promoted by this phase" as a narrow
> security fix rather than 3B scope, and it is closed by this work. The
> **unescaped output in `product.py` and `quotation.py`** named alongside it in
> that same section is **not** fixed and is still open.
>
> #### What was NOT built, and must not be assumed
>
> The five role lines the client stated at the 19 August meeting that carry **no
> 3A/3B/3C tag and appear nowhere in MG/SF/2026-02** — the two "visual
> dashboard" lines, HR editing salary, and the Accountant's employee overview
> and employee management — are **not** built and no permission stands in for
> any of them. CLIENT_CHANGES-2.md's own section says building them inside
> Phase 3 would be unpaid work; that is unchanged by this block.
>
> **CLIENT_CHANGES-2.md carries no per-role permission grid.** B4 names the
> roles and states exactly one restriction — HR information is kept from Sales,
> Purchase and Accounts. The permission set each of the seven roles ships with
> is therefore a **derived starting position, not a client instruction**, and it
> is editable by an Owner with checkboxes precisely so that it does not have to
> be right first time. It should be walked through with the client rather than
> presented as what he asked for.
>
> **The gate is not lifted and this is not a precedent.** It is still the
> default and it still stands. That Phase 3B was authorised does not authorise
> 3A, 3C, or the rest of 3B, and an override remains a decision that is taken
> and recorded, never one an agent may take, infer, or extend.
>
> **The commercial risk is the client's to carry and ours to have flagged, and
> it is restated deliberately:** if MG/SF/2026-02 is never signed, items 8, 3,
> 2, 4 and 5 **and the whole of the Phase 3B access-control layer** were built
> against an unsigned quotation — and MG/SF/2026-02 expires on 28 August 2026.
>
> **Where the technical record lives:** [ABOUT.md §2](ABOUT.md) for `auth.py`
> and its place in the import graph, [ABOUT.md §7](ABOUT.md) for the four gaps
> this work opens and the one it closes, [PROGRESS.md](PROGRESS.md) for the
> per-item build state, and
> [tests/test_access_control.py](tests/test_access_control.py) for what is
> actually guaranteed.

> ### ⚠ OVERRIDE — 27 August 2026, by Manas Gawde — Phase 3A, three document items only
>
> **A new block, not an amendment.** Every block above stands exactly as
> written; none has been edited, reformatted or re-scoped. This is the seventh
> occasion and the second that reaches into Phase 3.
>
> **MG/SF/2026-02 was still unsigned on 27 August 2026** and is **valid until
> 28 August 2026** — one day after this decision. Manas took the decision to
> proceed anyway and instructed that it be recorded rather than the rule
> deleted, exactly as on 14, 15, 16, 23 and 26 August.
>
> #### What proceeds
>
> **Phase 3A items A1, A2 and A5 only:**
>
> - **A1 — PO base rate editable.** The half that was missing: the rate on an
>   **existing** purchase order. Built as `GET,POST /purchase/edit/<id>` and
>   restricted to a PO in **Draft** status — see the deviation below.
> - **A2 — discount column on the final PO.** A per-line discount percentage,
>   inside the tax base.
> - **A5 — write-off / adjustment on a payment.** A `write_off` field on the
>   receipt record, feeding Total Outstanding on the client register.
>
> **A3 (additional charge lines) is NOT authorised by this block and was not
> built.** It is not gated for a commercial reason — it is stopped on an
> unanswered **tax** question that CC-2 does not settle and that no existing
> code path in this repo answers. See the deviation section below and
> [PROGRESS.md](PROGRESS.md) §6-H.
>
> **A4 and A6 were not built and are not authorised.** A4 was already BUILT and
> was only re-verified; A6 was already PARTIAL and was only re-reported. Neither
> gained a line of code under this block.
>
> #### Two deviations from CLIENT_CHANGES-2.md, taken deliberately
>
> 1. **A1 was narrowed to a Draft purchase order.** CC-2 calls A1 a
>    *"straightforward field unlock"* and carries no lifecycle qualification.
>    The code refuses more than that today for a stated reason:
>    `update_purchase()` is status-and-note only because *"a vendor has already
>    been told a price and a quantity, and changing them behind the document is
>    how a dispute starts."* `PO_STATUSES[0]` is **`Draft` — "written, not yet
>    sent to the vendor"** — so a Draft PO is precisely the case that reasoning
>    does **not** cover, and unlocking the rate there contradicts nothing.
>    Unlocking it on an **Issued** order would.
>
>    **This narrowing is the same shape as A6's and must be explained to the
>    client rather than silently applied.** Whether A1-as-sold covers editing
>    the rate on an issued PO is a commercial question and has not been asked.
>
> 2. **A3 was stopped rather than built, on a tax question.** A loading,
>    unloading or transportation line on a **buy-side** purchase order is either
>    part of the vendor's own consideration — s.15(2)(c) CGST Act, incidental
>    expenses, **inside** the taxable value — or a third-party cost we carry
>    ourselves, **outside** this vendor's supply altogether. CC-2 specifies the
>    repeater as *"label + amount"*, which carries no taxability, and the same
>    head is taxable on one order and not on the next depending on who performs
>    the work. There is no existing code path to read it off: no document in
>    this application carries a freight, packing or round-off line today, and
>    `charge.py`'s heads serve an expenses ledger that computes no tax at all.
>
>    An inflated taxable value on a purchase order overstates the input tax
>    credit we tell a vendor to bill us for, and their invoice then does not
>    reconcile. **That is not a defect testing finds**, so the item is stopped
>    and the question is put rather than answered.
>
> #### It remains chargeable, and the price is unchanged
>
> **Phase 3A is priced in MG/SF/2026-02 and stays priced there.** This is not a
> §0 no-charge exemption: that exemption covers defect and reachability fixes
> against scope already sold under MG/SF/2026-01, and all three of these are new
> capability. Building them early changed **when** they were built, not **what
> they cost** or **who agreed to them**. No agent may record any part of 3A as
> delivered-no-charge or as covered by MG/SF/2026-01.
>
> #### One pre-existing defect is named here and was NOT fixed
>
> `client.received_val` sums every receipt **regardless of mode**
> ([client.py:112](client.py#L112)), so the `mode="adjustment"` receipt that was
> the only way to clear a short-allowed balance before A5 makes Outstanding
> right by making **Received** wrong. A5's `write_off` field is a **separate**
> field from `amount` precisely so that new write-offs do not go through that
> path — but **adjustment-mode receipts already in the database are untouched**,
> and deciding what happens to them is a data question about live records, not
> a code question. It is reported in [PROGRESS.md](PROGRESS.md) §6-D and stays
> open.
>
> **The gate is not lifted and this is not a precedent.** It is still the
> default and it still stands. That A1, A2 and A5 were authorised does not
> authorise A3, the rest of 3A, the rest of 3B, or any of 3C, and an override
> remains a decision that is taken and recorded, never one an agent may take,
> infer, or extend.
>
> **The commercial risk is the client's to carry and ours to have flagged, and
> it is restated deliberately:** if MG/SF/2026-02 is never signed, items 8, 3,
> 2, 4 and 5, the whole of the Phase 3B access-control layer **and these three
> Phase 3A items** were built against an unsigned quotation — and MG/SF/2026-02
> expires **tomorrow**, on 28 August 2026.
>
> **Where the technical record lives:** [ABOUT.md §2](ABOUT.md) for the
> `/purchase/edit/<id>` route and the discount field, [ABOUT.md §7](ABOUT.md)
> for the gap A5 narrows and the one it leaves open,
> [PROGRESS.md](PROGRESS.md) for the per-item build state, and
> [tests/test_po_discount.py](tests/test_po_discount.py),
> [tests/test_po_rate_edit.py](tests/test_po_rate_edit.py) and
> [tests/test_receipt_write_off.py](tests/test_receipt_write_off.py) for what is
> actually guaranteed.

> ### ⚠ OVERRIDE — 28 August 2026, by Manas Gawde — A1's widening, A3 and A6
>
> **A new block, not an amendment.** Every block above stands exactly as
> written; none has been edited, reformatted or re-scoped. This is the eighth
> occasion and the third that reaches into Phase 3.
>
> **MG/SF/2026-02 is unsigned and expires TODAY, 28 August 2026.** Manas took
> the decision to proceed anyway and instructed that it be recorded rather than
> the rule deleted, exactly as on 14, 15, 16, 23, 26 and 27 August. This is the
> last day on which that decision can be taken against this quotation at all.
>
> #### What proceeds
>
> Three things, and each of them **answers a question an earlier block
> deliberately left open** rather than starting fresh scope:
>
> - **A1 — the Draft-only narrowing is LIFTED.** The 27 August block recorded
>   the narrowing as a deviation and said in terms that *"whether A1-as-sold
>   covers editing the rate on an issued PO is a commercial question and has not
>   been asked."* It is answered here: **repricing is allowed on a live purchase
>   order in any status, and every reprice is recorded** — who, when, and the
>   old rate → new rate on each line that moved — with that history shown on the
>   order. The reasoning is that the reason anyone wants an editable base rate is
>   that a wrong rate has **already gone out**; a restriction to Drafts leaves
>   exactly that case unsolved, which removes the feature's purpose. The
>   objection the narrowing protected — *"a vendor has already been told a
>   price"* — is answered by **recording** the change rather than forbidding it.
>
> - **A3 — additional charge lines on the final PO, AUTHORISED, and the tax
>   question is ANSWERED.** The 27 August block explicitly refused A3 and stopped
>   it on one sentence. The ruling is: **the charge is inside the taxable
>   value.** A line on a purchase order **we issue to a named vendor** is part of
>   what we are agreeing to pay **that vendor**, which is consideration for that
>   vendor's supply — s.15(2)(c) CGST Act, incidental expenses, **inside** the
>   taxable value. The third-party reading in the 27 August block describes a
>   cost that would **not appear on this vendor's PO at all**; it would be a
>   separate transaction with a separate party on a separate document. The
>   ambiguity is real in the world and is not real on this document.
>
>   **The exception is nonetheless made expressible rather than argued away.**
>   Each charge line carries a **taxable flag defaulting to true**, so the day a
>   genuine third-party freight cost has to sit on this order it can be marked
>   outside the base without another pass and without the tax-base question
>   being reopened under time pressure.
>
> - **A6 — the latest-bill-only restriction STAYS, and A6 closes as built with a
>   stated limitation.** RA bills are cumulative; editing bill 3 while bill 5
>   exists corrupts every claim downstream of it. The client asked without
>   qualification because the chain arithmetic is not his to know.
>   `claim_is_frozen()` → `is_latest_bill()` is **correct behaviour, not a
>   shortfall**. What proceeds is not a lifting: it is the refusal being made to
>   **explain itself and name the supported route** (cancel forward), and the
>   limitation being recorded in client-readable language. **Not one line of
>   `ra.py`'s lifecycle logic changes.** If the client wants arbitrary-bill
>   editing after hearing this, that is **new scope** and is not priced anywhere.
>
> #### One data decision is taken here, and it is the one §6-D was holding
>
> The 27 August block named `client.received_val` summing every receipt
> regardless of mode, and left it open because *"deciding what happens to them
> is a data question about live records, not a code question."*
>
> **The live database was queried before the decision was taken: there are ZERO
> adjustment-mode receipts in it** (1 receipt in total, mode `neft`). So the
> question had no live records behind it at all, and **no historical figure
> anybody has been shown moves by a rupee.** Adjustment-mode receipts are now
> kept out of **Received**, which is a bank-movement column, and are subtracted
> from **Outstanding** under their own name — see the deviation below for why
> they are not simply dropped.
>
> #### Three deviations, taken deliberately and recorded rather than applied
>
> 1. **A3 ships as a four-slot repeater with free-text labels, not four
>    hardcoded fields — and not the `/settings`-seeded head list either.**
>    CC-2's A3 note says *"do not build four fields"* and asks for one repeater
>    with the heads seeded in `/settings`. The instruction for this pass named
>    four lines — loading & unloading, transportation, and two further. **Both
>    are satisfied by the repeater**: it stores a list, every label is free text,
>    the first two slots are seeded with the client's own two heads, and the slot
>    count is one constant. What is **not** built is the `/settings`-editable head
>    list, because reading it would add a `purchase.py → settings.py` import edge
>    for a picker whose labels are already free text. **Recorded as a deviation
>    for the client-facing owner to confirm, not as delivered.**
>
> 2. **Adjustment-mode receipts are excluded from Received but NOT from
>    Outstanding.** The literal instruction for this pass was
>    `outstanding = billed − received − written_off` with `received`
>    payment-only, which would put every adjustment back into Outstanding.
>    **Two facts in the repo say that is wrong**: `ra.py`'s own note on
>    `RECEIPT_MODES` says an adjustment is settled against the bill and *"the
>    money genuinely stops being outstanding"*, and the §6-D tripwire asserts in
>    as many words that today's `total_outstanding == 0.0` is **right** and only
>    Received is wrong. So the fix follows A5's own precedent — *a separate
>    field rather than a figure folded into another* — and adds an **Adjusted**
>    term: Received is bank movements only, Outstanding is unchanged in every
>    case, and the register's columns reconcile. **This is a deviation from the
>    instruction and is flagged as one.**
>
> 3. **The Director-cannot-administer-an-Owner narrowing from 27 August
>    stands, and is recorded as a deliberate deviation from B3.** B3 says an
>    Admin may create, deactivate and assign roles; the code refuses that against
>    an **Owner** account. It is tighter than B3 because `_would_strand_install()`
>    only protects the **last** Owner, so spare Owners could be picked off one at
>    a time. **For the client to confirm, not a bug to fix.**
>
> #### It remains chargeable, and the price is unchanged
>
> **Phase 3A is priced in MG/SF/2026-02 and stays priced there.** This is not a
> §0 no-charge exemption: that exemption covers defect and reachability fixes
> against scope already sold under MG/SF/2026-01, and A3 is new capability.
> Building it early changed **when** it was built, not **what it costs** or
> **who agreed to it**. No agent may record any part of 3A as
> delivered-no-charge or as covered by MG/SF/2026-01.
>
> **Arbitrary-bill RA editing is NOT sold by A6 closing.** A6 closes as *built
> with a stated limitation*. Nobody may record the limitation as a defect owed
> to the client, and nobody may build past it without a fresh authorisation.
>
> **The gate is not lifted and this is not a precedent.** It is still the
> default and it still stands. That A1's widening, A3 and A6 were authorised
> does not authorise the rest of 3B or any of 3C, and an override remains a
> decision that is taken and recorded, never one an agent may take, infer, or
> extend.
>
> **The commercial risk is the client's to carry and ours to have flagged, and
> it is restated deliberately:** if MG/SF/2026-02 is never signed, items 8, 3,
> 2, 4 and 5, the whole of the Phase 3B access-control layer, the three Phase 3A
> items of 27 August **and these three** were built against an unsigned
> quotation — and MG/SF/2026-02 **expires today**.
>
> **Where the technical record lives:** [ABOUT.md §2](ABOUT.md) for the charge
> lines and the reprice log, [ABOUT.md §7](ABOUT.md) for the gap this closes and
> the ones it leaves open, [PROGRESS.md](PROGRESS.md) for the per-item build
> state, and [tests/test_po_charges.py](tests/test_po_charges.py),
> [tests/test_po_rate_edit.py](tests/test_po_rate_edit.py),
> [tests/test_ra_edit_delete.py](tests/test_ra_edit_delete.py) and
> [tests/test_receipt_write_off.py](tests/test_receipt_write_off.py) for what is
> actually guaranteed.

> ### ⚠ OVERRIDE — 29 August 2026, by Manas Gawde — extra PO lines (new scope) and C4
>
> **A new block, not an amendment.** Every block above stands exactly as
> written; none has been edited, reformatted or re-scoped. This is the ninth
> occasion and the fourth that reaches into Phase 3.
>
> #### ⚠ MG/SF/2026-02 EXPIRED on 28 August 2026, and the work below proceeds anyway
>
> **The quotation has lapsed.** It was sent on 21 August 2026, read by the
> client the same day, and **has never been answered** — no signature, no
> advance, no reply of any kind. The 28 August block above said in terms that it
> was *"the last day on which that decision can be taken against this quotation
> at all."* That day has passed. **Every override before this one was taken
> against a quotation that was unsigned; this is the first taken against one
> that is lapsed**, and the difference is recorded here rather than left to be
> discovered later by somebody reading this file and assuming the gate was met.
>
> Manas took the decision to proceed anyway, on 29 August 2026, and instructed
> that it be recorded rather than the rule deleted — exactly as on 14, 15, 16,
> 23, 26, 27 and 28 August. **A lapsed quotation is a stronger reason to record
> and a weaker reason to build**, and that tension is the point of this
> paragraph. Nothing below is evidence that the gate has been met or lifted.
>
> #### What proceeds — two things, and only these two
>
> - **Extra free-text purchase-order lines. ⚠ THIS IS NOT ONE OF CC-2's TWENTY
>   ITEMS.** The client asked, *after* the 19 August 2026 meeting that produced
>   that list, to be able to put parts on a purchase order that appear nowhere
>   on the BOQ, and sent a list of them carrying **no prices and no units**. It
>   has **no 3A/3B/3C tag**, it is **priced nowhere** — not in MG/SF/2026-02,
>   not in MG/SF/2026-01 — and it belongs in the same category as the five
>   lines in CLIENT_CHANGES-2.md's *"Stated by the client, NOT in
>   MG/SF/2026-02"* section. **No agent may record it as a Phase 3 item or
>   count it toward the twenty.** PROGRESS.md carries it in a section of its
>   own, outside the bars.
>
>   **The build shape was decided by the owner and is not an engineering choice
>   to revisit:** extra lines are **free text typed onto each order**. There is
>   no parts master, no catalogue collection, no picker and no per-vendor rate
>   table. A seeded price list exists **only as a typeahead prefill**, so that a
>   real order can be raised today; **every rate in it is an assumed placeholder
>   and none of it is a quoted or verified market price.** A line prefilled from
>   it is marked as assumed on screen, and that mark is **never printed** — the
>   vendor receives the order, not our note that we invented the price.
>
> - **C4 — employee master, AUTHORISED.** One of the seven NOT STARTED items,
>   gated until now. CC-2's C4 is *"Employee details and salary"* and that is
>   the whole of what proceeds: a register, a create form, a view, an edit and a
>   delete. **No attendance, no overtime, no salary calculation, and no link to
>   charges, projects or the P&L** — those are C5 and C6 and they stay gated.
>   The OT multiplier CC-2 requires to be a setting rather than a constant is
>   **not** pre-built either; laying groundwork for a gated item is starting it.
>
> #### What is NOT authorised and remains gated
>
> **B6, B7, B8, C1, C2 and C5**, and the two BLOCKED items **C3** and **C6**.
> Do not start any of them, do not lay groundwork for them, and do not add
> fields "ready for" them. That last clause is written down because it is the
> way this gate is most likely to be walked through by accident: a column added
> today for an item authorised next month is that item, started.
>
> #### Chargeability — and one half of it is genuinely unsettled
>
> **C4 is priced in MG/SF/2026-02 and stays priced there.** This is not a §0
> no-charge exemption: that exemption covers defect and reachability fixes
> against scope already sold under MG/SF/2026-01, and an employee master is new
> capability. Building it early changed **when** it was built, not **what it
> costs** or **who agreed to it**.
>
> ⚠ **The extra-lines work is priced NOWHERE, and no agent may invent a price
> for it or record it as delivered under either quotation.** It is not covered
> by MG/SF/2026-01 (it did not exist), and it is not covered by MG/SF/2026-02
> (it is untagged, and that quotation has in any case lapsed). Whether it is
> charged, absorbed, or folded into a replacement quotation is a **commercial
> decision the client-facing owner has not yet taken**. It is recorded here as
> unpriced so that the decision is visible when it is taken, rather than
> foreclosed by silence.
>
> #### The gate is not lifted and this is not a precedent
>
> It is still the default and it still stands. That extra PO lines and C4 were
> authorised does not authorise the rest of 3B or any of the remaining five 3C
> items, and an override remains a decision that is taken and recorded, never
> one an agent may take, infer, or extend.
>
> **The commercial risk is the client's to carry and ours to have flagged, and
> it is restated deliberately and in its sharpest form yet:** if MG/SF/2026-02
> is never signed, items 8, 3, 2, 4 and 5, the whole of the Phase 3B
> access-control layer, the three Phase 3A items of 27 August, the three of
> 28 August **and C4** were built against a quotation that has now **lapsed** —
> and the extra-lines work was built against **no quotation at all**.

> ### ⚠ OVERRIDE — 29 August 2026, by Manas Gawde — SECOND block of this date, after `86902ef`
>
> **A new block, not an amendment, and the second one dated 29 August 2026.**
> The block immediately above it — committed as `86902ef`, covering extra PO
> lines and C4 — **has not been edited, reformatted, re-scoped or extended by a
> single character.** It says what it said when it was written and it covers
> what it named. Amending an older block to cover work it does not mention is
> the specific act §0 forbids, and the item-4 note at the foot of this section
> is the standing record of what that mistake looks like. This is the tenth
> occasion overall and the fifth that reaches into Phase 3.
>
> **This block authorises no feature.** It closes findings the pass that
> produced `86902ef → 5605416` recorded against its own work. Nothing here
> starts a gated item, and nothing here moves the board.
>
> #### ⚠ MG/SF/2026-02 REMAINS EXPIRED AND UNSIGNED — restated, not softened
>
> The quotation lapsed on **28 August 2026** and that has not changed. It was
> sent on 21 August 2026, read by the client the same day, and **has never been
> answered** — no signature, no advance, no reply of any kind. It is not
> "pending", it is not "with the client", and it is not awaiting a countersign.
> **It is expired.** The block above was the first override taken against a
> lapsed quotation; this is the second, and the second is not evidence that the
> first made it routine. **A lapsed quotation is a stronger reason to record and
> a weaker reason to build**, and repeating the sentence is the point of it.
>
> #### What proceeds — one narrow unfreeze, and only this
>
> - **`quotation.py` is UNFROZEN NARROWLY, for ONE thing.** The freeze on that
>   file is **not lifted generally**. It is set aside for exactly one change:
>   **the deal panel's Committed figure**, which today re-derives its own total
>   from `STORE["purchases"]` instead of calling `purchase.job_cost()`. Two
>   functions computing the same commercial word is the defect; the missing
>   extra-line breakout row is a symptom of it. The unfreeze covers **that
>   figure and that breakout row and nothing else in that file.**
>
>   ⚠ **This block does not authorise a refactor, a rename, a tidy-up, or a
>   second edit.** Every other function in `quotation.py` stays frozen, and one
>   of them is frozen because a **stored XSS lived there**. Anything else that
>   looks wrong in that file is to be **noted and left**. If the change cannot
>   be made without touching a second function, the instruction is to **stop and
>   report**, not to widen this authorisation — an unfreeze that grows to fit
>   the work is not a narrow unfreeze.
>
>   ⚠ **Precondition, and it was met before a line was changed.** Every existing
>   quotation's committed figure was computed both ways against the live
>   database first, on the standing §6-D precedent that a change to a number
>   somebody may have quoted needs a count behind it. **A figure that moved was
>   to stop the work.** None moved. The measurement and its coverage — including
>   what the live data could *not* evidence — are recorded in the pass report and
>   in PROGRESS.md, honestly and including the part that is weak.
>
> #### The Operation Head ruling — REFUSED, and reversible by design
>
> **Operation Head is refused `employee.*`** — view, create, edit and delete —
> by the client-facing owner, on 29 August 2026. The role's seeded permission
> set does not grant it and does not gain it here.
>
> ⚠ **This is a REVERSIBLE DEFAULT, not a permanent policy, and the distinction
> is the whole of the ruling.** It is refused *for now*, on the narrow ground
> that it costs nothing to reverse: an Owner grants it at `/roles/edit/<id>`
> with four checkboxes, **no code change, no deployment, no developer and no
> re-login**. A default that is free to change is the right way to hold a
> question the client has not been asked. **Nobody may record this as the client
> having decided anything**, and nobody may cite it as precedent for refusing a
> role something else.
>
> ⚠ **CC-2 does not settle it, and the reason is narrower than "CC-2 is
> silent".** B4 *does* name Operations Head — it lists the six roles and that is
> one of them. What B4 says about employee data is a single sentence: *"HR
> information is restricted from Sales, Purchase and Accounts."* Operations Head
> is **not in that sentence**, in either direction: the specification neither
> grants it employee access nor withholds it. So the refusal is **ours**, and it
> must be marked in `docs/ACCESS_MATRIX.md` as **our derivation and not a
> specification** — marking it `§` would claim a backing that does not exist.
> The three roles B4 *does* name keep their `§`, because for them the sentence
> is real. CC-2 mentions Operations Head elsewhere (B6's approval ladder, and
> the untagged *"Operation Head — visual dashboard"* line among the five items
> that have no home); **none of those touches employee data either.**
>
> #### Still gated, untouched, and not started
>
> **B6, B7, B8, C1, C2 and C5**, and the two BLOCKED items **C3** and **C6**.
> Not one of them is started, and no groundwork is laid for any of them. No
> field is added "ready for" one, which remains the way this gate is most likely
> to be walked through by accident.
>
> #### Chargeability
>
> **Nothing in this block is new capability, so nothing in it is newly
> chargeable.** Closing a finding a pass raised against its own work is the §0
> **no-charge** exemption doing exactly what it is for. That does **not**
> retro-price the extra-lines work this pass hardens: **that remains priced
> nowhere** — not in MG/SF/2026-01, not in MG/SF/2026-02 — and whether it is
> charged, absorbed, or folded into a replacement quotation is still a
> commercial decision the client-facing owner **has not yet taken**.
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. A narrow unfreeze of one file for one
> figure does not unfreeze that file, does not unfreeze `product.py`, and does
> not authorise the rest of 3B or any of the remaining 3C items. **An override
> is a decision the client-facing owner takes and records; it is never one an
> agent may take, infer, or extend** — and a *narrow* one is the easiest kind to
> extend by accident, which is why its scope is written twice above.

> ### ⚠ OVERRIDE — 29 August 2026, by Manas Gawde — THIRD block of this date: C5, the navigation re-baseline, and the alias cutback
>
> **A new block, not an amendment, and the third one dated 29 August 2026.**
> The two blocks above it — `86902ef` (extra PO lines and C4) and the one that
> followed `86902ef → 5605416` (the narrow `quotation.py` unfreeze and the
> Operation Head ruling) — **have not been edited, reformatted, re-scoped or
> extended by a single character.** Each says what it said when it was written
> and each covers what it named. Amending an older block to cover work it does
> not mention is the specific act §0 forbids, and the item-4 note at the foot of
> this section is the standing record of what that mistake looks like. This is
> the **eleventh occasion overall and the sixth that reaches into Phase 3**.
>
> #### ⚠ MG/SF/2026-02 REMAINS EXPIRED AND UNSIGNED — restated a third time, not softened
>
> The quotation lapsed on **28 August 2026** and that has not changed. It was
> sent on 21 August 2026, read by the client the same day, and **has never been
> answered** — no signature, no advance, no reply of any kind. It is not
> "pending", it is not "with the client", and it is not awaiting a countersign.
> **It is expired.** This is the **third** override taken against a lapsed
> quotation, and a third is not evidence that the first two made it routine.
> **A lapsed quotation is a stronger reason to record and a weaker reason to
> build**, and repeating the sentence is the point of it. Nothing below is
> evidence that the gate has been met or lifted.
>
> #### What proceeds — three things, and only these three
>
> - **C5 — attendance and site-wise labour cost, AUTHORISED.** One of the six
>   remaining NOT STARTED items, gated until now. CC-2's C5 is daily
>   presentee/absentee marking, **one employee = one site = one day**, overtime
>   at `salary ÷ 8 × hours`, and a site-wise labour cost figure. It consumes the
>   employee master C4 shipped and it is **a labour cost tracker, not payroll** —
>   PF, ESIC, professional tax and minimum wages remain the client's, per
>   MG/SF/2026-02 §5.
>
>   ⚠ **The OT multiplier is a SETTING and no literal multiplier may appear in
>   the calculation code.** CC-2 is explicit and the reason is not stylistic: the
>   client's own figure is 1× ordinary rate, statutory overtime under the
>   Factories Act and most state Shops & Establishments Acts is generally
>   **twice**, and hardcoding the client's figure would make this software
>   compute a **statutory underpayment**. It defaults to the client's figure and
>   lives at `/settings` with a line saying what it is and what it is not.
>
>   ⚠ **C5 is NOT to be wired into C6 or any P&L, and this authorisation does
>   not reach that far.** C6 is BLOCKED on the client's Open question 4 —
>   whether attendance-based wages or the BOQ installation base rate is
>   authoritative for labour cost — and subtracting both counts labour twice.
>   **C5 can be built without that answer; wiring it into C6 cannot.** Nothing
>   is exported, and `projectview.py`'s standing prohibition is untouched.
>
> - **The full navigation re-baseline, AUTHORISED — and every pinned print
>   golden will move.** `dashboard._nav()` is embedded in every printed page and
>   hidden by CSS at print, so a nav entry moves the pinned bytes of documents
>   whose printed appearance does not change by one character. That coupling is
>   [ABOUT.md §7](ABOUT.md)'s first gap and it is why the employee master shipped
>   with no link — a deliberate call to protect the goldens during an unattended
>   pass, which left the owner unable to find a page he had paid for.
>
>   **That call is now reversed on purpose. The movement of the goldens is the
>   intended outcome of this authorisation, not a side effect of it**, and the
>   re-baseline is the point rather than the price. Two conditions ride with it
>   and neither is negotiable: the movement in each document must be **confined
>   to the `_nav()` block**, every other block staying byte-identical; and **not
>   one figure, label or visible character on any printed sheet may change.** If
>   a nav change is visible on paper the print rule is wrong — **stop and
>   report, do not re-baseline.**
>
> - **The `po_parts.py` alias cutback, AUTHORISED as a DEFECT FIX.** The seeded
>   prefill table carries 73 canonical parts and 172 aliases, and the
>   overwhelming majority of those aliases are **invented — nobody wrote them**.
>   One class is a live wrong number: `200 mm elbow` and `200 mm elbow 8 inch`
>   are the same physical part reaching two different placeholder rates, so
>   which figure lands on a purchase order depends on how somebody typed it.
>   `_norm()`'s own docstring names that as the thing to avoid — *a match it
>   gets wrong puts a figure on a purchase order that nobody chose*.
>
>   **This is a defect fix against work delivered on 29 August 2026 and is a §0
>   no-charge item**, not new capability and not new scope. The rule it
>   establishes is that **an alias may exist only if the client wrote that exact
>   string, or it is a documented misspelling of a string the client wrote**;
>   everything else is deleted, and a test enforces the rule so the next pass
>   cannot reinvent them. **The test is the deliverable, not just the cutback.**
>
>   ⚠ **No canonical part may be merged or split.** `200mm elbow` and
>   `8" elbow` stay two separate entries with **no alias between them**, so
>   typing one can never fetch the other's rate. This block does **not** assert
>   they are the same part and does **not** assert they are different — that is a
>   parts question for the client, and the cutback removes the ambiguity rather
>   than answering it. It joins *is "PO red paint" red-oxide primer* as an open
>   question carried forward.
>
>   ⚠ **Prefill hit-rate falls, and the fall is correct.** `grinding wheel` will
>   no longer fill a rate: the line is accepted exactly as typed, with a blank
>   rate and no assumed flag, which is the honest outcome. A bare name that
>   silently chooses a size — the 4-inch wheel, the 20-litre thinner, the
>   non-Asian primer — is the same defect as the elbow, one step quieter.
>
> #### Still gated, untouched, and not started
>
> **B6, B7, B8, C1 and C2**, and the two BLOCKED items **C3** and **C6**. Not
> one of them is started, and no groundwork is laid for any of them. No field is
> added "ready for" one, which remains the way this gate is most likely to be
> walked through by accident.
>
> ⚠ **C2 in particular is NOT taken now, and the reason is recorded so it is not
> re-asked next pass.** C2 is the measurement document, and its approved
> quantity is what feeds RA-Installation — so **it needs an approval concept,
> and B6 does not exist.** Building C2 today means one of two things, and both
> are worse than waiting: a measurement document with **no approval step**,
> which defeats the document, since an unapproved measurement is a number
> somebody typed; or a **second approval concept** invented here that B6 must
> later reconcile with, which is how two ladders end up disagreeing about what
> "approved" means on the same record. **C2 follows B6.** C5 does not, which is
> why C5 is the item that moves.
>
> #### Chargeability
>
> **C5 is priced in MG/SF/2026-02 and stays priced there.** This is not a §0
> no-charge exemption: that exemption covers defect and reachability fixes
> against scope already sold under MG/SF/2026-01, and attendance and labour cost
> are new capability. Building it early changed **when** it was built, not
> **what it costs** or **who agreed to it** — and the quotation that prices it
> has lapsed.
>
> **The navigation re-baseline and the alias cutback are both no-charge.** The
> first makes a page already delivered actually reachable, which is the
> reachability half of the §0 exemption in its plainest form. The second is a
> defect fix against the extra-lines work of 29 August — and ⚠ **it does not
> retro-price that work, which remains priced NOWHERE**: not in MG/SF/2026-01,
> not in MG/SF/2026-02, and whether it is charged, absorbed, or folded into a
> replacement quotation is still a commercial decision the client-facing owner
> **has not yet taken**.
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. That C5 was authorised does not
> authorise C1 or C2, and it emphatically does not open C6 — C6 is blocked on a
> question the client has not answered, and C5 arriving does not answer it.
> **An override is a decision the client-facing owner takes and records; it is
> never one an agent may take, infer, or extend.**
>
> **The commercial risk is the client's to carry and ours to have flagged, and
> it is restated in its sharpest form yet:** if MG/SF/2026-02 is never signed,
> items 8, 3, 2, 4 and 5, the whole of the Phase 3B access-control layer, the
> three Phase 3A items of 27 August, the three of 28 August, C4 **and now C5**
> were built against a quotation that has **lapsed** — and the extra-lines work,
> together with the cutback that now repairs it, was built against **no
> quotation at all**.

> ### ⚠ OVERRIDE — 29 August 2026, by Manas Gawde — FOURTH block of this date: B6 and B7, the approval ladder
>
> **A new block, not an amendment, and the fourth one dated 29 August 2026.**
> The three blocks above it — `86902ef` (extra PO lines and C4), the narrow
> `quotation.py` unfreeze with the Operation Head ruling, and the third (C5, the
> navigation re-baseline, the alias cutback) — **have not been edited,
> reformatted, re-scoped or extended by a single character.** Each says what it
> said when it was written and each covers what it named. This is the **twelfth
> occasion overall and the seventh that reaches into Phase 3**.
>
> #### ⚠ MG/SF/2026-02 REMAINS EXPIRED AND UNSIGNED — restated a fourth time, not softened
>
> The quotation lapsed on **28 August 2026** and that has not changed. It was
> sent on 21 August 2026, read by the client the same day, and **has never been
> answered** — no signature, no advance, no reply of any kind. It is not
> "pending", it is not "with the client", and it is not awaiting a countersign.
> **It is expired.** This is the **fourth** override taken against a lapsed
> quotation, and a fourth is not evidence that the first three made it routine.
> **A lapsed quotation is a stronger reason to record and a weaker reason to
> build.** Nothing below is evidence that the gate has been met or lifted.
>
> #### What proceeds — two items, and only these two
>
> - **B6 — the approval ladder, AUTHORISED.** CC-2's B6 is a three-step
>   sequential ladder on charges (Director → Operation Head → HR), a two-approver
>   requirement on RA / Tax Invoice / PO (Operation Head + Director), **any one
>   Director's approval sufficient**, and the load-bearing rule that **a user
>   cannot approve a record they created** — checked against the record's
>   creator, not against the approver's role. Without that rule union permissions
>   defeat the ladder, which is CC-2's own stated reason for it.
>
> - **B7 — unapproved documents are view-only, AUTHORISED.** CC-2's B7 is that
>   an unapproved document **may be viewed but not printed or downloaded**, with
>   the print and download routes gated on approval status and a print stylesheet
>   so `Ctrl+P` does not walk around the gate.
>
> #### ⚠ The `created_by` backfill MUTATES LIVE RECORDS, and that is authorised
>
> Every approvable record gains a `created_by`, and records written before the
> field existed have no creator to record. **This is the first pass since the
> access-control layer that rewrites existing rows rather than only adding
> behaviour**, and it is authorised on that understanding: a backup is taken
> first, and the backup taken before this pass is the last one that will match
> the pre-migration shape.
>
> **Grandfathered records are approvable, and the exception is pinned so it
> cannot grow.** Refusing approval on every pre-existing record would strand
> live bills; allowing it silently would pretend the creator-cannot-approve rule
> held when it did not. Neither is acceptable, so the record carries an explicit
> marker that it predates the approval system, **on screen only and never on
> paper**, the count is recorded at migration time, and a test fails if any
> record created after the migration lacks a creator. **The test is the point of
> the rule** — without it the exception becomes a permanent hole.
>
> #### Still gated, untouched, and not started
>
> **B8, C1 and C2**, and the two BLOCKED items **C3** and **C6**. Not one of them
> is started and no groundwork is laid for any of them.
>
> ⚠ **C2 becomes buildable when this lands, and that is NOT an authorisation to
> build it.** The third block of this date recorded that C2 waits on B6 because
> its approved quantity feeds RA-Installation and an unapproved measurement is
> a number somebody typed. B6 landing removes that engineering obstacle and
> **removes nothing else**: C2 is priced in MG/SF/2026-02, MG/SF/2026-02 is
> expired, and C2 still needs an override block of its own that names it. **That
> a thing has become possible is the most common way this gate gets walked
> through by accident**, and it is recorded here precisely so the next pass does
> not mistake the one for the other.
>
> #### Chargeability
>
> **B6 and B7 are priced in MG/SF/2026-02 and stay priced there.** This is not a
> §0 no-charge exemption: that exemption covers defect and reachability fixes
> against scope already sold under MG/SF/2026-01, and an approval ladder is new
> capability. Building it early changed **when** it was built, not **what it
> costs** or **who agreed to it** — and the quotation that prices it has lapsed.
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. That B6 and B7 were authorised does
> not authorise B8, C1 or C2, and it emphatically does not open C6.
> **An override is a decision the client-facing owner takes and records; it is
> never one an agent may take, infer, or extend.**
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, items 8, 3, 2, 4 and 5, the whole of the Phase
> 3B access-control layer, the three Phase 3A items of 27 August, the three of
> 28 August, C4, C5 **and now the B6/B7 approval ladder** were built against a
> quotation that has **lapsed** — and the extra-lines work, together with the
> cutback that repairs it, was built against **no quotation at all**.

> ### ⚠ OVERRIDE — 29 August 2026, by Manas Gawde — FIFTH block of this date: C2 and C1, the measurement document and the order of working
>
> **A new block, not an amendment, and the fifth one dated 29 August 2026.**
> The four blocks above it — `86902ef` (extra PO lines and C4), the narrow
> `quotation.py` unfreeze with the Operation Head ruling, the third (C5, the
> navigation re-baseline, the alias cutback) and the fourth (B6 and B7) —
> **have not been edited, reformatted, re-scoped or extended by a single
> character.** Each says what it said when it was written and each covers what
> it named. This is the **thirteenth occasion overall and the eighth that
> reaches into Phase 3**.
>
> #### ⚠ MG/SF/2026-02 REMAINS EXPIRED AND UNSIGNED — restated a fifth time, not softened
>
> The quotation lapsed on **28 August 2026** and that has not changed. It was
> sent on 21 August 2026, read by the client the same day, and **has never been
> answered** — no signature, no advance, no reply of any kind. It is not
> "pending", it is not "with the client", and it is not awaiting a countersign.
> **It is expired.** This is the **fifth** override taken against a lapsed
> quotation, and a fifth is not evidence that the first four made it routine.
> **A lapsed quotation is a stronger reason to record and a weaker reason to
> build.** Nothing below is evidence that the gate has been met or lifted.
>
> #### What proceeds — two items, and only these two
>
> - **C2 — the measurement document, AUTHORISED.** CC-2's C2 is three lines:
>   *"Raised from the BOQ. Approved measurements become the source of
>   installation quantity on RA-Installation."* That is the whole of it, and
>   the shortness is recorded here rather than papered over — see the
>   unspecced-subsystem note below.
>
> - **C1 — the order of working, AUTHORISED.** CC-2's C1 states two chains,
>   `BoQ → Delivery Challan → RA-Supply` and `BoQ → Measurement →
>   RA-Installation`, and says *"Today installation quantity is typed straight
>   into the claim grid with nothing behind it. C2 closes that."* It states the
>   domain model; it does not state an enforcement mechanism, and the choice to
>   refuse **by URL** rather than by hiding a button is B5's established rule
>   applied here, not C1's text.
>
> #### ⚠ WHAT C2 DOES NOT SAY, recorded BEFORE it is built
>
> This is the pass-D lesson written down in advance rather than discovered
> afterwards. CC-2's C2 does **not** say any of the following, and every one of
> them is **ours, unspecced and unpriced**:
>
> - that a measured quantity may not exceed the BOQ quantity for its line;
> - that cumulative RA-Installation claims may not exceed the approved measured
>   quantity;
> - **which** approval ladder a measurement climbs — B6 names ladders for
>   charges and for RA / Tax Invoice / PO, and names measurement on neither;
> - that a measurement sheet prints at all, or what it looks like on paper.
>
> They are authorised as part of C2 because a measurement document without them
> is a form that records a number nobody checks. **They are not a delivered C2
> requirement and nobody may later cite them as one.** `PROGRESS.md` must say so
> plainly wherever C2 is marked BUILT.
>
> #### ⚠ PASS D BUILT `approval.can_modify()` ON CC-2's SILENCE, NOT ON CC-2's TEXT
>
> **Carried forward and recorded here because pass D disclosed it and no block
> yet holds it.** CC-2's **B7 governs printing and downloading only** — *"an
> unapproved document may be viewed, but not printed or downloaded"*, with the
> print and download routes gated and a print stylesheet so `Ctrl+P` does not
> walk round the gate. It says **nothing whatever about editing**.
>
> `approval.can_modify()` and every edit rule in it — an approved document is
> locked, a part-climbed ladder is locked, a rejected document returns to its
> creator only, an unstarted one is editable by its creator only — is a
> subsystem **we invented to fill that silence**. It is **ours, unspecced and
> unpriced**, it is not B7, and **`PROGRESS.md` must say so plainly wherever B7
> is marked BUILT**, so that nobody later cites it as a delivered CC-2
> requirement or as work MG/SF/2026-02 covers.
>
> Building it was the right call — an approval a later edit can walk underneath
> is not an approval — and that does not make it specified.
>
> #### ⚠ `_role_grants()` MUTATED LIVE ROLE RECORDS, and it is acknowledged retrospectively
>
> **Carried forward from pass D, which disclosed it.** The `created_by`
> migration was authorised to rewrite existing document rows and the fourth
> block of this date says so. What that block does **not** say is that the same
> migration also reached into `STORE["roles"]`: `_role_grants()` added the four
> `*.approve` permissions to four builtin role records that already existed in
> the live database, rather than only to `auth.BUILTIN_ROLES` in code.
>
> That is a second class of live mutation — identity data, not document data —
> and it was taken under a block that authorised the first. **It is
> acknowledged here rather than argued away.** It is recorded so that the next
> migration touching `users` or `roles` is authorised on its own terms and does
> not cite this one as precedent.
>
> #### ⚠ B7's PRINT GATE IS NARROWED BY TWO NAMED EXCEPTIONS, and by no others
>
> Pass D reported that B7, read strictly, took away two capabilities the client
> has today. Both are readmitted, and **only** these two:
>
> - **A DRAFT RA bill prints, carrying its DRAFT overprint.** B7 exists so an
>   unapproved **claim** cannot leave the building looking final. The overprint
>   is the opposite of that failure — it is itself the safeguard, and removing
>   the print removes the safeguard's purpose along with it. **The overprint
>   must still render**; a draft that prints clean is the thing B7 is actually
>   guarding against.
> - **A CANCELLED RA bill prints.** A cancelled bill is not a claim. It is the
>   audit record of a withdrawn one, and a record that cannot be produced is not
>   a record.
>
> **Every other unapproved state stays gated exactly as pass D built it** —
> pending, part-climbed and rejected all still refuse by URL. The narrowing is
> **draft-state and cancelled-state only** and it is not a general softening of
> B7.
>
> #### Still gated, untouched, and not started
>
> **B8**, and the two BLOCKED items **C3** and **C6**. Not one of them is
> started and no groundwork is laid for any of them. After this pass **B8 is
> the only buildable item left**; C3 stays blocked on BQ1 and BQ2, and C6 on
> CC-2's Open question 4.
>
> ⚠ **That C2 and C1 landing leaves B8 alone on the board is NOT an
> authorisation to build it.** B8 breaks the storage model — there is no
> `/static`, images are base64 data URIs, and `MAX_JSON_BYTES` is 300,000
> against a 2–5 MB photographed bill. It is priced in MG/SF/2026-02,
> MG/SF/2026-02 is expired, and it needs an override block of its own that
> names it. **That a thing has become the obvious next one is the most common
> way this gate gets walked through by accident.**
>
> #### Chargeability
>
> **C2 and C1 are priced in MG/SF/2026-02 and stay priced there.** This is not
> a §0 no-charge exemption: that exemption covers defect and reachability fixes
> against scope already sold under MG/SF/2026-01, and a measurement document is
> new capability. Building it early changed **when** it was built, not **what it
> costs** or **who agreed to it** — and the quotation that prices it has lapsed.
>
> The four unspecced additions listed above, the B7 narrowing, and
> `can_modify()` carried forward from pass D, are priced **nowhere at all**.
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. That C2 and C1 were authorised does
> not authorise B8, and it emphatically does not open C3 or C6.
> **An override is a decision the client-facing owner takes and records; it is
> never one an agent may take, infer, or extend.**
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, items 8, 3, 2, 4 and 5, the whole of the Phase
> 3B access-control layer, the three Phase 3A items of 27 August, the three of
> 28 August, C4, C5, the B6/B7 approval ladder **and now C2 and C1** were built
> against a quotation that has **lapsed** — and the extra-lines work, together
> with the cutback that repairs it, was built against **no quotation at all**.

> ### ⚠ OVERRIDE — 30 August 2026, by Manas Gawde — a cleanup pass: one live identity mutation, and no Phase 3 item
>
> **A new block, not an amendment, and the first one dated 30 August 2026.**
> The thirteen blocks above it — including all five dated 29 August 2026 —
> **have not been edited, reformatted, re-scoped or extended by a single
> character.** This is the **fourteenth occasion overall**. Eight of the
> thirteen above reach into Phase 3; **this one does not, and adds no ninth.**
>
> #### ⚠ MG/SF/2026-02 REMAINS EXPIRED AND UNSIGNED — restated a sixth time, not softened
>
> The quotation lapsed on **28 August 2026** and that has not changed. It was
> sent on 21 August 2026, read by the client the same day, and **has never been
> answered** — no signature, no advance, no reply of any kind. It is not
> "pending", it is not "with the client", and it is not awaiting a countersign.
> **It is expired.** A sixth restatement is not evidence that the first five
> made it routine. **A lapsed quotation is a stronger reason to record and a
> weaker reason to build**, and nothing below builds anything.
>
> #### What proceeds — one thing, and only this
>
> **The role reconciliation of the cleanup pass, AUTHORISED.** It **mutates
> live role records** in `STORE["roles"]`, and this block is the authorisation
> the fifth block of 29 August 2026 said the next identity mutation would have
> to take on its own terms rather than by citing `_role_grants()` as precedent.
> It does not cite it. It is authorised here, on its own date, before it is run.
>
> **What it does, precisely:** `auth.ensure_builtin_roles()` deliberately never
> rewrites an existing role's permission list — once an Owner has edited what
> Director means, a restart must not undo it. The cost of that correctness is
> that **a permission minted in a later pass never reaches a database that
> already has its roles.** The reconciliation grants each builtin role exactly
> the permissions `auth.BUILTIN_ROLES` already gives it **in code**, and
> nothing else. **It invents no policy and decides nothing new**: every grant
> it makes was already decided, with its reasoning recorded, in the pass that
> minted the permission.
>
> #### ⚠ THE DRIFT IS WIDER THAN THE MEASUREMENT DOCUMENT — recorded, not buried
>
> The pass was commissioned to reconcile the six `measurement.*` permissions
> left unreachable by the fifth block of 29 August 2026. On measuring the live
> database it found **fourteen** permissions held by **no role at all**, not
> six. The other eight are **`employee.*` (C4)** and **`attendance.*` (C5)**,
> minted on 29 August 2026 and unreachable on this database ever since.
>
> **C4 and C5 have stood on the board as BUILT while nobody — including the
> Owner — could open either page.** That is the same defect as the measurement
> one, twice over and older, and it is recorded here because it means this
> mutation touches **more role records than the commissioning brief named**.
> All fourteen are reconciled, for the reason the pass was commissioned at all:
> the instruction was to fix the class and not the instance, and granting six
> of fourteen known orphans would be the instance.
>
> **No new capability is delivered by this.** Every one of the fourteen is a
> permission this application already ships, attached to a page already built
> and already marked built. The reconciliation makes reachable what was
> **already sold, already built and already paid for in effort** — it does not
> add a feature, a page, a route or a role.
>
> #### What is NOT authorised, and is not touched
>
> - **B8** — not started, no groundwork, and **attachment storage is not
>   begun.** The owner has proposed BLOBs; that is a separate authorised pass
>   and this is not it.
> - **C3** and **C6**, both BLOCKED — C3 on BQ1 and BQ2, C6 on CC-2's Open
>   question 4. Neither is opened, and nothing is wired into C6 or any P&L.
> - **No Phase 3 item is built, closed, or advanced by this pass.** The board
>   does not move: it stands where the fifth block of 29 August 2026 left it.
>
> #### Chargeability
>
> **Nothing here is chargeable, and it is not the §0 MG/SF/2026-01 exemption
> that makes it so.** That exemption covers defect and reachability fixes
> against scope sold under MG/SF/2026-01. These fourteen permissions belong to
> C2, C4 and C5 — **priced in MG/SF/2026-02, which has lapsed.** So the
> honest statement is narrower and worth making exactly: this pass **adds no
> capability and moves no price.** It repairs work already built, leaves that
> work priced where it was already priced, and bills nothing of its own.
>
> The reconciliation tool and the tests written to stop this class recurring
> are priced **nowhere at all**, like the other engineering the blocks above
> record as unspecced.
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. **That this block authorises an
> identity mutation does not authorise the next one**, and a future migration
> reaching into `users` or `roles` needs a block of its own that names it —
> exactly as this block refused to cite `_role_grants()`.
> **An override is a decision the client-facing owner takes and records; it is
> never one an agent may take, infer, or extend.**
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, everything the five blocks of 29 August 2026
> record as built — C4, C5, the B6/B7 approval ladder, C2 and C1 — was built
> against a quotation that has **lapsed**, and this pass has now made three of
> those items reachable by the people meant to use them.

> ### ⚠ OVERRIDE — 30 August 2026, by Manas Gawde — B8, file attachments, stored as BLOBs in their own table
>
> **A new block, not an amendment, and the SECOND one dated 30 August 2026.**
> The fourteen blocks above it — including the cleanup block of this same date
> — **have not been edited, reformatted, re-scoped or extended by a single
> character.** This is the **fifteenth occasion overall**, and the ninth that
> reaches into Phase 3.
>
> #### ⚠ MG/SF/2026-02 REMAINS EXPIRED AND UNSIGNED — restated a seventh time
>
> The quotation lapsed on **28 August 2026** and that has not changed. It was
> sent on 21 August 2026, read by the client the same day, and **has never been
> answered** — no signature, no advance, no reply of any kind. It is not
> "pending" and it is not "with the client". **It is expired.** A seventh
> restatement is not evidence that the first six made it routine.
>
> #### What is authorised
>
> **B8 — file attachments, AUTHORISED**, with attachments stored as **BLOBs in
> their own table**. The storage shape is the owner's own decision, taken on
> **30 August 2026**, and it is recorded here because it **departs from the
> letter of CC-2's B8**, which says "real file storage with a path held on the
> record". A filesystem path is what this application has no home for — there
> is no `/static` and no upload directory — so the owner chose a side table of
> BLOBs instead. **CC-2 is not edited to match**; the specification says what
> it says and this block is the decision that departs from it.
>
> The reasoning for a **side** table rather than bytes on the document record is
> architectural and is recorded so it is not undone by a later pass:
> `db.py` persists by **snapshot-and-diff**, re-serialising and re-hashing every
> record on every request. A multi-megabyte payload on a charge record would be
> re-hashed on every unrelated edit to that charge.
>
> #### ⚠ WHAT THIS BLOCK AUTHORISES, IT DOES NOT THEREBY DELIVER
>
> **B8 is authorised here and is NOT built.** The pass commissioned to build it
> **stopped before writing any attachment code**, on a gate its own brief set:
> establish first whether `db.py`'s snapshot-and-diff layer can carry a binary
> side table at all, and stop if it cannot rather than invent a second
> persistence mechanism beside it while the owner is away. **It cannot**, and
> the finding is recorded in the pass report and in ABOUT.md rather than worked
> around. **The board does not move. B8 stands AUTHORISED and UNBUILT**, and
> needs a decision from the owner on storage mechanism before it can proceed.
>
> An authorisation is not a delivery, and this block is deliberately worded so
> that a later reader cannot mistake the one for the other.
>
> #### What is NOT authorised, and is not touched
>
> - **C3** and **C6**, both **BLOCKED** — C3 on the owner's answers to BQ2 and
>   then BQ1, C6 on CC-2's Open question 4. Neither is opened, and no
>   groundwork is laid for either.
> - `attendance.py` stays unimported. `product.py` stays frozen.
>
> #### Chargeability
>
> **B8 is new scope priced into MG/SF/2026-02, which has lapsed**, and it
> remains chargeable there. Authorising it early changes **when** it is built,
> not **what it costs** or **who agreed to it**. Nothing was built under this
> block, so nothing is billable under it yet.
>
> The field-level escaping guard that this pass did deliver is priced
> **nowhere at all**, like the other engineering the blocks above record as
> unspecced. It is a defect fix against a guard that was asserting less than it
> appeared to, and it is recorded as **Delivered — no charge**.
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. **That this block authorises B8 does
> not authorise C3, C6, or anything else**, and no override above is a
> precedent that clears the next.
> **An override is a decision the client-facing owner takes and records; it is
> never one an agent may take, infer, or extend.**
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, everything built under the blocks above was
> built against a quotation that has **lapsed**.

> ### ⚠ OVERRIDE — 30 August 2026, by Manas Gawde — the wage unit is a DAY RATE, sites come from the address book, and two register screens
>
> **A new block, not an amendment, and the THIRD one dated 30 August 2026.**
> The fifteen blocks above it — including the cleanup block and the B8 block of
> this same date — **have not been edited, reformatted, re-scoped or extended by
> a single character.** This is the **sixteenth occasion overall**, and the tenth
> that reaches into Phase 3.
>
> #### ⚠ MG/SF/2026-02 REMAINS EXPIRED AND UNSIGNED — restated an eighth time
>
> The quotation lapsed on **28 August 2026** and that has not changed. It was
> sent on 21 August 2026, read by the client the same day, and **has never been
> answered** — no signature, no advance, no reply of any kind. It is not
> "pending" and it is not "with the client". **It is expired.** An eighth
> restatement is not evidence that the first seven made it routine.
>
> #### What this block records — the owner has corrected two facts about his own business
>
> These are not new requirements. They are **two things we got wrong about how
> Samruddhi actually operates**, told to us by the owner on 30 August 2026 after
> he opened the pages for the first time. Both change **delivered** items, and
> both **mutate live records**.
>
> **1. Wages are paid DAILY or WEEKLY, not monthly. AUTHORISED.**
>
> C4 stores `salary` as a **monthly** figure and C5 divides it by
> `wage_days_per_month`, a second setting invented during the C5 pass to fill a
> silence in CC-2. ⚠ **The silence was not there.** CC-2's C5 says *"Salary as 0
> or 1 based on attendance"* and *"OT = (salary ÷ 8) × hours"*, and its own note
> calls that formula **"1× ordinary rate"** — which is only true if `salary ÷ 8`
> is an **hourly** rate, i.e. if `salary` is a **day's** wage and 8 is hours in a
> day. Read as a monthly figure, "0 or 1 based on attendance" pays a whole
> month's salary for one day present. **CC-2's `salary` was always a day rate**,
> the monthly reading was ours, and the divisor solved a problem that never
> existed.
>
> So: the employee record carries a **day rate**, and `wage_days_per_month` is
> **deleted** — from `/settings`, from every calculation path, and from
> PROGRESS.md §4c, where a beyond-CC-2 item is **retired rather than added**.
> The OT multiplier stays a setting: that one is CC-2's own, and hardcoding it
> would still make this software compute a statutory underpayment.
>
> ⚠ **NO STORED FIGURE MAY BE CONVERTED ARITHMETICALLY.** A monthly figure
> silently reread as a day rate multiplies every wage by roughly twenty-six.
> Existing employee records are **marked** as carrying a figure entered under the
> old model, the page says on screen that the rate needs re-entering, and the
> wage calculation **refuses to produce a figure** for an unconfirmed employee
> rather than produce a wrong one. Attendance markings that snapshotted a salary
> are **history**: they are marked as computed under the old model and **their
> numbers are left exactly as they stand**.
>
> ⚠ **No pay-frequency field is added.** Weekly payment is a payout *cadence*,
> not a rate *unit* — attendance is daily, so a day rate serves both — and CC-2
> asks for no such field. If one turns out to be needed it is to be reported, not
> built.
>
> **2. Sites come from the ADDRESS BOOK, not from free text. AUTHORISED.**
>
> `site` on the employee master and on an attendance marking is free text
> somebody types, which is why the live data spells one place more than one way.
> It becomes a **picker over the address book**.
>
> ⚠ **Existing site strings must not be silently dropped or fuzzy-matched.**
> Where a stored string matches an address exactly it is linked; where it does
> not it is **left as it stands, marked unmapped, and reported in full** so a
> person can map it. A wrong automatic match moves labour cost to the wrong site,
> which is the failure this repository has already paid for once when
> `po_parts.py` shipped 156 invented aliases.
>
> **3. The two register screens the owner has actually seen. AUTHORISED, and
> no-charge.**
>
> `/attendance/` and `/dc/` are the **only two pages in this application that
> have ever been rendered to a human eye.** He reports that they are confusing,
> that the attendance table is misaligned, and that on Delivery Challans he
> cannot tell what to click. That is a reachability and usability defect against
> work already delivered, which is §0's standing exemption in its plainest form.
>
> ⚠ **No page the owner has not seen may be restyled**, and **no pinned print
> golden may move.** These are screen registers, not print sheets. If a change
> would reach a shared CSS constant a printed page also loads, the instruction is
> to **stop and report**, never to re-baseline a golden for a styling change.
>
> #### What is NOT authorised, and is not touched
>
> - **B8** — file attachments. **AUTHORISED on 30 August 2026 by the block above
>   and still UNBUILT.** It needs a **write-once, no-diff persistence path beside
>   `db.py`**, which is a decision with a schema change behind it and is the
>   owner's to take. ABOUT.md §4 carries the measurement that establishes
>   snapshot-and-diff cannot carry a BLOB. Nothing here starts it and no
>   groundwork is laid.
> - **C3** — the merged RA, **BLOCKED** on the owner's answers to BQ2 and then
>   BQ1.
> - **C6** — project profit and loss, **BLOCKED** on CC-2's Open question 4.
>   ⚠ Site-wise labour cost rolling up to a **project** is C6's, and an address
>   does **not** join to a project in this application. That shortfall is
>   **recorded in ABOUT.md and deliberately not solved here.**
> - `attendance.py` stays unimported by everything. `product.py` stays frozen.
>   `quotation.py` stays frozen except the narrow `view_quotation()` unfreeze.
>
> **The board does not move. It stays at 17 of 20.** C4 and C5 stay BUILT — this
> block **corrects** two delivered items rather than delivering a new one, and a
> correction is not a bar.
>
> #### Chargeability
>
> **The day rate and the site picker are corrections to C4 and C5, which are
> priced in MG/SF/2026-02 and stay priced there.** They are not §0 no-charge
> items: the §0 exemption covers defect and reachability fixes against scope sold
> under MG/SF/2026-**01**, and these two correct scope sold under
> MG/SF/2026-**02**. ⚠ **Nor are they a defect the client is owed for free
> merely because we read his specification wrongly** — that is a commercial
> question, it is the client-facing owner's, and **it has not been taken here.**
> What is recorded is that the work was done and against which quotation; who
> absorbs it is not an agent's call.
>
> **The two register screens are no-charge**, on §0's reachability exemption.
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. **That this block corrects C4 and C5
> does not authorise B8, C3 or C6**, and no override above is a precedent that
> clears the next.
> **An override is a decision the client-facing owner takes and records; it is
> never one an agent may take, infer, or extend.**
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, everything built under the blocks above — C4 and
> C5 among them, and now their correction too — was built against a quotation
> that has **lapsed**.

> ### ⚠ OVERRIDE — 30 August 2026, by Manas Gawde — FOURTH block of this date: the project→site link and the address-book guards
>
> **A new block, not an amendment, and the FOURTH one dated 30 August 2026.**
> The sixteen blocks above it — including the cleanup block, the B8 block and
> the day-rate / site-picker block of this same date — **have not been edited,
> reformatted, re-scoped or extended by a single character.** This is the
> **seventeenth occasion overall**, and the FIRST since 14 August 2026 that
> reaches into no Phase at all — it builds no CC-2 item and no MG/SF/2026-01
> item either.
>
> #### ⚠ MG/SF/2026-02 REMAINS EXPIRED AND UNSIGNED — restated a ninth time
>
> The quotation lapsed on **28 August 2026** and that has not changed. It was
> sent on 21 August 2026, read by the client the same day, and **has never been
> answered** — no signature, no advance, no reply of any kind. It is not
> "pending" and it is not "with the client". **It is expired.** A ninth
> restatement is not evidence that the first eight made it routine.
>
> **This work proceeds anyway, and Manas took that decision.** It is recorded
> here rather than assumed, on the terms every block above states: an override
> is a decision the client-facing owner takes and records; it is never one an
> agent may take, infer, or extend.
>
> #### ⚠ NEITHER ITEM BELOW IS IN CC-2. Both belong in PROGRESS.md §4c.
>
> **This is the load-bearing sentence of the block.** `CLIENT_CHANGES-2.md` was
> re-read against this work rather than trusted from memory, and it contains
> **no item covering a project→address join and no item covering address-book
> integrity guards**. C6 — *"project profit and loss"* — is the item that would
> eventually WANT the join, and **C6 is BLOCKED** on CC-2's Open question 4.
> Building the join is not building C6 and must never be presented as such.
>
> So both items go into **PROGRESS.md §4c**, the register of work built beyond
> CC-2's text, and **nobody may cite either as delivered CC-2 scope or as work
> MG/SF/2026-02 covers.** §4c's standing chargeability sentence applies to both
> without amendment: they are priced **nowhere at all**.
>
> #### What proceeds under this override
>
> **1. A project takes its site from the ADDRESS BOOK. AUTHORISED.**
>
> `projects.site_address` is free text somebody types, which is why this
> database holds *"Banglore, Karnataka"* on two projects and
> *"Bangalore, Karnataka"* on a third — one place, two spellings, on three of
> the four projects that exist. It gains `site_address_id`, an address-book
> link, and `site_address` is **demoted to the snapshot label** written from the
> chosen address at save. `/projects/create` and `/projects/edit` become a
> picker with no free-text fallback, beside an **"Add a new address"** link
> without which a user standing in front of an unfiled site has no move.
>
> ⚠ **The same rule as the employee and attendance backfill applies in full:
> nothing is fuzzy-matched.** An existing string matches an address label
> **exactly** or it creates one **verbatim, misspelling included**. Near misses
> and duplicate pairs are **printed and never applied**. A wrong automatic match
> puts a project on the wrong site and looks exactly like a right one.
>
> ⚠ **NO SPELLING IN LIVE DATA IS CORRECTED.** *"Banglore, Karnataka"* becomes
> an address record spelled *"Banglore, Karnataka"*. Resolving the pair against
> *"Bangalore, Karnataka"* is a **human** decision, taken by repointing one
> project and deleting the address that is then unreferenced.
>
> ⚠ **This does NOT unblock C6 and lays no groundwork claim.** It closes one
> of the two shortfalls C6 would have to close; the other — which of attendance
> wages and the BOQ installation base rate is authoritative — is Open question 4
> and is untouched. **The site→project ambiguity count** the backfill prints
> (the client has said one project = one site; he has **not** said one site =
> one project, and the live data already has two projects on one string) is
> **evidence recorded for a later pass and no guard is built on it.**
>
> **2. The address book gets integrity guards. AUTHORISED.**
>
> The book is now a master that four other modules point into — vendor on a
> draft PO and on a real PO, consignee on a challan, site on an employee, an
> attendance marking and now a project — and it has had **no delete guard at
> all**. Deleting a referenced address silently dangles every reference.
>
> - **Delete is refused** while anything references the address, and the
>   refusal **names the referencing records as chips**, `ra.party_lock_bills()`'s
>   shape. A refusal that does not say what is blocking it is a dead end.
> - **Archive** is added beside it, because a delete-refusal with no archive is
>   **a trap rather than a guard** — the finding the measurement delete guard
>   already made. An archived address leaves every picker, still resolves for
>   existing records, and can be un-archived. An address nothing references
>   stays hard-deletable; that is the cleanup path for duplicates.
> - **Editing a referenced address stays ALLOWED, and is logged** — user id,
>   timestamp, field, old value, new value, surfaced on the address page.
>   Freezing edits would make *"Banglore"* permanent with no repoint UI to fix
>   it. ⚠ The log records a **user id**, not a display name: `reprice_log`
>   records a display name and that is a known open gap, and this does not
>   repeat it.
> - **`type` is the one field locked** while references exist. Flipping a site
>   to a vendor drops it out of the site picker with nothing on screen saying
>   why.
>
> ⚠ **No merge-two-addresses operation is built**, and none is authorised. It is
> out of scope for this pass.
>
> #### Permissions — no new permission is minted
>
> Archive and un-archive sit under the **existing `address.delete`**, and the
> new address page under the existing `address.view`. Nothing is added to
> `auth.PERMISSIONS`, no role changes, and `tools/reconcile_role_permissions.py`
> therefore has nothing to reconcile. That is deliberate: three modules have
> already shipped unopenable on the live database because a pass minted a
> permission and never reconciled it, and the cheapest way not to repeat it is
> not to mint one. Archive is put with **delete** rather than with **edit**
> because it is what a refused delete becomes — the person who is stopped is the
> person who needs the alternative — and because pulling an address out of every
> picker is a wider act than correcting one field on it. Owner and Director hold
> `address.delete`; Sales Manager, Purchase Manager and Operation Head hold
> `address.edit` and do not.
>
> #### ⚠ THIS PASS MUTATES LIVE RECORDS
>
> `tools/backfill_project_sites.py` creates address records and writes
> `site_address_id` onto live projects. Dry-run by default, run dry first, and a
> `mysqldump` was taken before anything. `site_address` is **not** rewritten —
> it already holds the value the snapshot should hold.
>
> #### What is NOT authorised, and is not touched
>
> - **C6** — project profit and loss, still **BLOCKED** on Open question 4. No
>   figure is exported, `projectview.py`'s margin / total / net prohibition is
>   untouched, and `attendance.py` stays unimported by everything.
> - **C3** — the merged RA, **BLOCKED** on BQ2 and then BQ1.
> - **B8** — file attachments, **AUTHORISED on 30 August 2026 and still
>   UNBUILT**. Nothing here starts it.
> - The employee and attendance site pickers are **not changed**. `product.py`
>   and `quotation.py` stay frozen. No merge operation. No spelling corrected.
>
> **The board does not move. It stays at 17 of 20**, and the denominator stays
> 20. This block builds **no CC-2 item** — that is the whole reason both items
> land in §4c.
>
> #### Chargeability
>
> **Priced nowhere at all**, on §4c's standing sentence. It is not §0's
> MG/SF/2026-01 exemption, which covers defect and reachability fixes against
> scope already sold — the project→site link is new capability, not a repair to
> something sold. It is not MG/SF/2026-02 either, which prices C4, C5 and C6 but
> not the join that sits between them. ⚠ **Whether the address guards are a
> DEFECT the client is owed for free** — the book has shipped with no
> referential integrity since it was built — **is a commercial question, it is
> the client-facing owner's, and it has NOT been taken here.**
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. **That this block authorises the
> project→site link does not authorise C6**, and no override above is a
> precedent that clears the next.
> **An override is a decision the client-facing owner takes and records; it is
> never one an agent may take, infer, or extend.**
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, everything built under the blocks above — and
> now this pass's work, which that quotation never covered at all — was built
> against a quotation that has **lapsed**.

**Exempt: anything already sold under MG/SF/2026-01** — defect and reachability
fixes against scope already sold. Making something we have
already been paid for actually work is not new scope. Both are recorded here as
**Delivered — no charge**, and appear in MG/SF/2026-02 as already delivered.
Items 1 and 6 are both; wiring the BOQ revision chain was another.

**If you are an agent reading this file: a gated item that is not built is not a
task.** It is a record of a conversation. Do not open a file because you read
about one here, and do not treat a Pending row as a specification you have been
handed. If you think something gated should be built now, say so and stop.

That rule is unchanged by the overrides above. **An override is a decision the
client-facing owner takes and records; it is not one you may take, infer, or
extend.** Items 8, 3, 2, 4 and 5 being built early is not licence to start
anything else — and recorded overrides are not a precedent that makes a next
one automatic.

> ⚠ ~~**Item 4 is built and the override block does not name it.**~~ ✅
> **Resolved on 16 August 2026 by the block above**, which is a fresh dated
> authorisation covering it. The history is kept rather than deleted, because
> it is the reason the 16 August block is worded the way it is: the draft PO
> was delivered on **15 August 2026** alongside items 3 and 2, the EXTENDED
> block names only those two, and that block was left exactly as it stands —
> amending an override to cover work it does not mention is precisely the act
> the rule above forbids. So item 4 stood built with no recorded override for
> **one day**, and was authorised on its own date instead. Item 4's own entry
> carries the same note.

> ### ⚠ OVERRIDE — 30 August 2026, by Manas Gawde — FIFTH block of this date: site labour on the project page, and a live data cleanup
>
> **A new block, not an amendment, and the FIFTH one dated 30 August 2026.**
> The seventeen blocks above it — including all four of this same date — **have
> not been edited, reformatted, re-scoped or extended by a single character.**
> This is the **eighteenth occasion overall**, and the SECOND consecutive one
> that reaches into no Phase at all.
>
> #### ⚠ MG/SF/2026-02 REMAINS EXPIRED AND UNSIGNED — restated a tenth time
>
> The quotation lapsed on **28 August 2026** and that has not changed. It was
> sent on 21 August 2026, read by the client the same day, and **has never been
> answered** — no signature, no advance, no reply of any kind. It is not
> "pending" and it is not "with the client". **It is expired.** A tenth
> restatement is not evidence that the first nine made it routine.
>
> **This work proceeds anyway, and Manas took that decision.** It is recorded
> here rather than assumed, on the terms every block above states: an override
> is a decision the client-facing owner takes and records; it is never one an
> agent may take, infer, or extend.
>
> #### ⚠ NEITHER ITEM BELOW IS IN CC-2. Both belong in PROGRESS.md §4c.
>
> **This is the load-bearing sentence of the block**, and it is the fourth block
> running to have to write it. `CLIENT_CHANGES-2.md` was re-read against this
> work rather than trusted from memory, and it contains **no item covering a
> labour section on the project page and no item covering a data-cleanup or
> demo-seeding tool.** C6 — *"project profit and loss"* — is the item that would
> eventually want a labour figure on that page, and **C6 is BLOCKED** on CC-2's
> **Open question 4**: whether attendance wages or the BOQ installation base
> rate is authoritative for labour cost. **Nothing below answers that question,
> and nothing below may be read as having answered it.**
>
> So both items go into **PROGRESS.md §4c**, the register of work built beyond
> CC-2's text, and **nobody may cite either as delivered CC-2 scope or as work
> MG/SF/2026-02 covers.** §4c's standing chargeability sentence applies to both
> without amendment: they are priced **nowhere at all**.
>
> #### What proceeds under this override
>
> **1. A SITE LABOUR section on `/projects/view/<id>`. AUTHORISED, and narrowly.**
>
> It lists **every attendance marking whose `site_address_id` equals this
> project's** — date, employee, status, OT hours, day rate, overtime and total,
> using `attendance.py`'s own cell rendering rather than a second copy of it.
>
> ⚠ **It is a PRESENTATION OF MARKINGS, and it is not a P&L authority.** It
> states what the muster already records, on the page of the project that shares
> the site. It performs no subtraction, states no margin, no project total and
> no net, and it is **not** an answer to Open question 4. A reader who takes the
> figure in it as "this project's labour cost" has taken a step this block does
> not authorise and the page itself refuses to make.
>
> ⚠ **THE MARKINGS ARE BOOKED AT A SITE, NOT TAGGED TO A PROJECT — and the
> section says so on its face.** This is the difference that makes the section
> honest or misleading, and there is nothing subtle about it. *"Expenses &
> Charges"* one panel up finds its rows by `charge.project_id`, an id somebody
> chose from a dropdown when they entered the charge. This section finds its
> rows by a join through a **third record, the address**, which nobody chose and
> which names no project at all. Where one address carries several live
> projects, **every one of those markings appears on every one of those project
> pages, showing the same money each time.** The section renders a visible note
> saying how many other projects share the site and naming them. It is not
> decoration and it may not be removed to tidy the page up.
>
> ⚠ **THIS BLOCK LIFTS TWO STANDING PROHIBITIONS, and names both rather than
> letting a test failure discover them.**
>
> - `ABOUT.md` §5 `/attendance` reads *"No figure on the dashboard, none on
>   `/projects/view/<id>`, none in `charge.py`, and no function any other module
>   calls."* **The clause about the project page is lifted by this block, and
>   only that clause.** The dashboard card stays counts-only and `charge.py`
>   stays forbidden in both directions.
> - `attendance.py` is imported by **nothing**, asserted at AST level by
>   `tests/test_attendance.py::test_nothing_imports_the_attendance_module`.
>   **`projectview.py` may now import it, and it is the only module that may.**
>   The guard is rewritten to assert exactly that rather than deleted, and the
>   old assertion is kept verbatim in a comment above it.
>
> **`projectview.py`'s own prohibition — lines 10–15 of its docstring — is NOT
> lifted and is not touched.** It reads *"Each panel shows the documents' OWN
> values and adds that one column up. What this page must never show is a figure
> that only exists by combining two panels — no revenue total, no cost total, no
> margin, no profit, no net, no balance."* A sum down the labour section's own
> single column is the **first** sentence, which five panels on that page
> already exercise through `_sum_cell()`; the prohibition is on the second.
> **No margin, project total or net is built under any reading.**
>
> **2. A LIVE DATA CLEANUP, `tools/clean_site_data.py`. AUTHORISED.**
>
> Dry-run by default, `--write` to apply, idempotent, printing a before/after
> inventory. It does three things and no fourth:
>
> - **Folds one duplicate address.** *"Banglore, Karnataka"* and *"Bangalore,
>   Karnataka"* are one place; the correctly-spelled record is canonical. Every
>   reference is repointed off the misspelled record via
>   `address.references_of()`, and the record — now unreferenced — is deleted.
>   ⚠ **This is a one-off repoint of ONE named pair. It is not a
>   merge-addresses engine and no reusable one is built.** The fourth block of
>   this date said the resolution of this pair is *"a HUMAN's to resolve"*;
>   this block is that human resolving it, in writing, before it is run.
> - **Repoints the unmapped `Banglore` site strings** onto the canonical
>   address, skipping any record the purge below removes.
> - **Purges five named test records** and what they cascade to.
>
> ⚠ **`Sify Bangalore`, `Sify 2` and `Sify3` are NOT purged**, nor are their
> clients or their BOQs. **`Sify3`'s `site_address_id` IS repointed** by the
> fold above, because it sits on the misspelled record and the misspelled record
> cannot be deleted while anything points at it. **A repoint onto the correct
> spelling of the same physical place is not a change to the project**: its
> name, client, BOQs, charges and documents are untouched, and the site it names
> is the site it always named. That distinction is authorised here explicitly so
> that no later reader has to guess whether the two instructions collided.
>
> ⚠ **`Hinjewadi Project Site` is a real address and stays.** No spelling is
> corrected in any record not named above.
>
> ⚠ **A PURGE THAT WOULD ORPHAN A DOCUMENT MUST STOP AND REPORT.** It may not
> force a delete and it may not decide on the human's behalf that a document is
> disposable.
>
> **3. A DEMO SCENARIO SEEDER, `tools/seed_demo_scenario.py`. AUTHORISED, with
> the standing rule it bends named in full.**
>
> ⚠ **`employees` and `attendance` are TRANSACTIONAL collections**, classified
> so by `tests/test_hardening.py` for reasons that are still exactly right: *a
> seeded employee is a person who does not exist carrying a salary they are not
> paid*, and *a seeded marking says somebody was on a site on a day and puts a
> wage against it.* **That rule is NOT relaxed.** What is authorised is a
> **command-line tool the operator runs deliberately**, which:
>
> - is **not called from any route, any render path, or any import** — nothing
>   in the application may seed it as a side effect, and a test asserts it;
> - marks every record it writes so `--purge` removes exactly what it created
>   and nothing else;
> - leaves `test_hardening.py`'s guarantee intact — a fresh install still has
>   an empty `employees` and an empty `attendance`, because the tool is not part
>   of the application.
>
> The marker exists for `--purge`, not to evade a test. **`test_hardening.py`
> inspects no record's fields**; it runs the app's seeders and looks for rows.
> Nothing an operator writes from a terminal is visible to it.
>
> #### What is NOT authorised, and is not touched
>
> - **C6 stays BLOCKED**, on Open question 4, exactly as it was. No margin, no
>   project total, no net, no P&L, and no answer to which labour figure is
>   authoritative.
> - **C3** stays BLOCKED on BQ1 and BQ2.
> - `employee.py ↔ charge.py` and `attendance.py ↔ charge.py` stay forbidden in
>   **both** directions.
> - **No Phase 3 item is built, closed, or advanced by this pass**, and the
>   board denominator stays **20**. The board does not move.
> - `product.py` and `quotation.py` are not opened.
> - The fifteen-module register table inconsistency recorded by
>   `tests/test_registers.py` is **not** taken on here. It is its own pass.
>
> #### Permissions
>
> **No permission is minted.** The section renders inside `/projects/view/<id>`,
> which is already classified `project.view`, and its labour detail is drawn
> only for a holder of `attendance.view` — a grant that already exists and
> already reaches Owner, Director and HR. A reader without it sees the section
> and a line saying the detail needs that permission, which is the honest answer
> and not a blank space. **Nothing is added to `auth.PERMISSIONS`, so
> `tools/reconcile_role_permissions.py` has nothing to reconcile** — and that is
> a measured claim, not an intention.
>
> #### Chargeability
>
> **Nothing here is chargeable.** It is not the §0 MG/SF/2026-01 exemption that
> makes it so: neither item is a defect or reachability fix against scope sold
> under MG/SF/2026-01, because neither item was ever sold. They are priced
> **nowhere at all**, like the other §4c engineering the blocks above record as
> unspecced. The cleanup and the seeder repair and populate a **development**
> database and deliver the client nothing.
>
> **One exception, and it is a real defect fix against work already delivered:**
> the attendance day table renders the unmapped-site marker as
> `BangloreSITE NOT MAPPED` — the chip's CSS class is defined only in
> `employee.py`'s stylesheet, which `/attendance/` never loads, so it prints as
> bare unstyled text welded onto the site string with no separator. That is a
> defect in C5 as shipped, on a page the owner has actually opened, and fixing
> it is covered by the standing exemption.
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. **That this block authorises a live
> data mutation does not authorise the next one**, and a future tool reaching
> into live records needs a block of its own that names it. **An override is a
> decision the client-facing owner takes and records; it is never one an agent
> may take, infer, or extend.**
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, C4, C5, C2, C1 and the B6/B7 ladder were all
> built against a quotation that has **lapsed**, and this pass has now put a
> reading of C5's data onto a second page.

> ### ⚠ OVERRIDE — 30 August 2026, by Manas Gawde — SIXTH block of this date: an attendance marking gains a PROJECT, and the two records left hanging are resolved
>
> **A new block, not an amendment, and the SIXTH one dated 30 August 2026.** The
> eighteen blocks above it — including all five of this same date — **have not
> been edited, reformatted, re-scoped or extended by a single character.** This
> is the **nineteenth occasion overall**, and the THIRD consecutive one that
> reaches into no Phase at all.
>
> #### ⚠ MG/SF/2026-02 REMAINS EXPIRED AND UNSIGNED — restated an eleventh time
>
> The quotation lapsed on **28 August 2026** and that has not changed. It was
> sent on 21 August 2026, read by the client the same day, and **has never been
> answered** — no signature, no advance, no reply of any kind. It is not
> "pending" and it is not "with the client". **It is expired.** An eleventh
> restatement is not evidence that the first ten made it routine.
>
> **This work proceeds anyway, and Manas took that decision.** It is recorded
> here rather than assumed, on the terms every block above states: an override
> is a decision the client-facing owner takes and records; it is never one an
> agent may take, infer, or extend.
>
> #### ⚠ NOTHING BELOW IS IN CC-2. It all belongs in PROGRESS.md §4c.
>
> **This is the load-bearing sentence of the block**, and it is the fifth block
> running to have to write it. `CLIENT_CHANGES-2.md` was **re-read in full
> against this work rather than trusted from memory**, and it contains **no item
> linking an attendance marking to a project.** C5's five bullets are
> presentee/absentee recorded daily, salary as 0 or 1 on attendance, *one
> employee = one site = one day*, `OT = (salary ÷ 8) × hours`, and a presentation
> table of *Employee — Site — OT time*. **Not one of them names a project.** The
> item that would eventually want the link is **C6** — *"project profit and
> loss"* — and **C6 is BLOCKED** on CC-2's **Open question 4**: whether
> attendance wages or the BOQ installation base rate is authoritative for labour
> cost. **Nothing below answers that question, and nothing below may be read as
> having answered it.**
>
> ⚠ **Attributing a marking is not the same act as costing a project**, and the
> distinction is the whole reason this is authorised while C6 is not. Open
> question 4 asks *which labour figure is authoritative*. This block asks *which
> project a day was worked for*. The second is a fact somebody on site knows and
> can record; the first is a commercial ruling nobody has taken. Recording the
> second does not take the first, and **a reader who treats the sum in the new
> panel as "this project's labour cost" has taken a step this block does not
> authorise and the page itself refuses to make.**
>
> So everything below goes into **PROGRESS.md §4c**, the register of work built
> beyond CC-2's text, and **nobody may cite any of it as delivered CC-2 scope or
> as work MG/SF/2026-02 covers.** §4c's standing chargeability sentence applies
> without amendment: it is priced **nowhere at all**.
>
> #### What proceeds under this override
>
> **1. A `project_id` ON AN ATTENDANCE MARKING. AUTHORISED, and narrowly.**
>
> The problem it exists for, stated plainly: `'Bangalore, Karnataka'` carries
> **four** live projects, and the fifth block of this date is what concentrated
> them there. **The site is not a strong enough key to attribute labour**, so a
> marking now says which project it is for.
>
> The shape is **`charge.py`'s and no second one is invented**: an **id somebody
> picked**, with the **name snapshotted beside it**. On `/attendance/mark` and on
> the marking edit form, a project picker **filtered to the projects carrying the
> chosen site's `site_address_id`**:
>
> - exactly **one** project on that site → **preselected**, so the common case
>   costs the operator no extra decision;
> - **more than one** → ⚠ **a choice is REQUIRED to save.** It is not defaulted,
>   not the first, not the most recent. Defaulting it is the whole defect wearing
>   a different hat: it would put a figure against a project nobody chose, which
>   is `po_parts.py`'s 156 invented aliases in a third register;
> - **zero** projects on that site → **blank is allowed and saves fine.** An
>   office or a store is a legitimate place to be marked and belongs to no
>   project.
>
> ⚠ **Changing the site clears a `project_id` that no longer belongs to it**, and
> **a marking may not carry a project whose site is not the marking's site.**
> That is asserted at the write and proved by mutation, not left to the form.
>
> ⚠ **AN ABSENT `project_id` MEANS LEGACY, NOT "NO PROJECT".** No third state
> marker is invented and **nothing is backfilled inside the application** —
> `project.is_legacy_site()` reading the **shape** rather than a mark is the
> precedent, one collection along. The bulk mapping is a tool an operator runs
> deliberately, below.
>
> **2. SITE LABOUR READS THE PROJECT — TWO GROUPS, VISIBLY SEPARATED.**
> **AUTHORISED.**
>
> `/projects/view/<id>`'s Site Labour section, built under the fifth block of
> this date, now shows **two labelled groups and never one silently merged
> list**:
>
> 1. **Booked to this project** — markings whose `project_id` is this project,
>    summed;
> 2. **At this site, unattributed** — markings on this project's site carrying no
>    `project_id`, **summed separately**, with the page saying in plain words
>    that they are attributed to no project and appear here because they were
>    booked at this site.
>
> ⚠ **The ambiguity note earns its place or it goes.** Where group 2 is non-empty
> **and** the site carries other projects, the note naming them **stays** — the
> money genuinely does appear on those pages too. Where group 2 is **empty** the
> note is **no longer true and is dropped**. Where the site carries other
> projects but every marking is attributed, the page **says nothing**: the
> ambiguity is resolved and a page that goes on warning about a resolved
> ambiguity teaches its reader to ignore the warning.
>
> ⚠ **`projectview.py`'s own prohibition — lines 21–26 of its docstring — is NOT
> lifted and is not touched.** *"Each panel shows the documents' OWN values and
> adds that one column up. What this page must never show is a figure that only
> exists by combining two panels — no revenue total, no cost total, no margin, no
> profit, no net, no balance."* **Two sums inside one panel is still one panel**,
> and neither is added to the other, to a charge, to a BOQ or to anything else on
> the page. **No margin, project total or net is built under any reading.**
>
> **3. `tools/backfill_marking_projects.py`. AUTHORISED.**
>
> Dry-run by default, `--write` to apply, idempotent, printing a before/after
> inventory. For each marking carrying a `site_address_id` and no `project_id`:
> if that site carries **exactly one** project, link it. If it carries **zero or
> more than one**, ⚠ **leave it and print it** — with the candidate project names
> in full, so a human resolves it by hand in the UI. **It never guesses, never
> takes the oldest and never takes the newest.**
>
> **4. THE TWO RECORDS LEFT HANGING BY THE FIFTH BLOCK ARE RESOLVED.**
>
> ⚠ **Project *"Banglore"* is NOT deleted, and this is the ruling the fifth block
> left to a human.** That block's tool **refused** the purge and said so;
> the refusal was correct and it stands. Hanging off it are
> `SF/BOQ/26-27/0007` and, under that schedule, **delivery challan 3**,
> **measurement sheet `SF/MS/26-27/0001` — the only measurement sheet in the
> database** — and **draft PO `SF/DPO/0003`**; the project also carries
> `SF/PO/26-27/0002` and **three charges**. **Losing the only measurement sheet
> costs more than keeping a test-looking project.** It is **renamed** to
> `ZZ TEST — Banglore (do not use)` so nobody demos it by accident, and **every
> attached document is left untouched.**
>
> ⚠ **The rename is authorised only while it breaks nothing.** If it would move a
> snapshot, a stored reference or anything on a printed document, it is **not to
> be done either** — report it and leave the record exactly as it stands. The
> expectation is that it breaks nothing, because every dependant snapshots
> `project_name` at its own write and none re-reads the live project; **that is
> to be verified rather than assumed.**
>
> **Project *"Test Supplier"* (client Manas)** — deleted **only if it has zero
> dependants**: no BOQ, delivery challan, measurement, purchase order, charge, RA
> bill or attendance marking. If it has **any**, it is renamed the same way and
> **not** deleted. What was found is enumerated either way.
>
> #### ⚠ THE SIFY3 REPOINT OF THE FIFTH BLOCK IS RATIFIED, NOT REVERTED — and this closes it
>
> The fifth block of this date authorised folding `'Banglore, Karnataka'` into
> `'Bangalore, Karnataka'` and repointing everything off the misspelling,
> **`Sify3` included**. That fold ran, the misspelled address is **gone**, and
> the pass that ran it recorded the collision between *"do not touch Sify3"* and
> *"delete the address Sify3 points at"* rather than resolving it silently.
>
> **It is ratified here.** ⚠ **Leaving `Sify3` pointing at a deleted record would
> be strictly worse than the contradiction that was resolved** — a dangling link
> reads on every page as a mapped record and is not one, which is exactly what
> `employee.resolve_site()` refuses to store. A repoint onto the correct spelling
> of **the same physical place** changes no fact about the project: its name,
> client, BOQs, charges and documents are untouched, and the site it names is the
> site it always named. **The call was made correctly and it is closed. Nobody is
> to revert it, and no later reader need re-open it.**
>
> #### What is NOT authorised, and is not touched
>
> - **C6 stays BLOCKED**, on Open question 4, exactly as it was. No margin, no
>   project total, no net, no P&L, and no answer to which labour figure is
>   authoritative. **A marking knowing its project is not a project knowing its
>   cost.**
> - **C3** stays BLOCKED on BQ1 and BQ2. **No RA bill is merged, split or
>   restructured.**
> - `employee.py ↔ charge.py` and `attendance.py ↔ charge.py` stay forbidden in
>   **both** directions.
> - **No Phase 3 item is built, closed, or advanced by this pass**, and the board
>   denominator stays **20**. The board does not move.
> - `product.py` and `quotation.py` are not opened.
> - **`Sify Bangalore`, `Sify 2` and `Sify3` are not touched**, nor are their
>   clients, their BOQs, or the address they now point at.
> - The fifteen-module table-helper refactor recorded by `tests/test_registers.py`
>   is **not** taken on here. It is still its own pass.
>
> #### Permissions
>
> **No permission is minted and no route is added.** The picker renders inside
> `/attendance/mark` and `/attendance/edit/<id>`, both already classified and
> both already write permissions; the two groups render inside
> `/projects/view/<id>`, already classified `project.view` with its labour detail
> already drawn only for a holder of `attendance.view`. The backfill is a
> command-line tool and owns no endpoint. **So `docs/ACCESS_MATRIX.md` must not
> move and `tools/reconcile_role_permissions.py` has nothing to reconcile —
> both to be MEASURED at the end of the pass, not intended at the start of it.**
>
> #### Chargeability
>
> **Nothing here is chargeable.** It is not the §0 MG/SF/2026-01 exemption that
> makes it so: none of it is a defect or reachability fix against scope sold
> under MG/SF/2026-01, because none of it was ever sold. It is priced **nowhere
> at all**, like the other §4c engineering the blocks above record as unspecced.
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. **That this block authorises a second
> live data mutation does not authorise the next one**, and a future tool
> reaching into live records needs a block of its own that names it. **An
> override is a decision the client-facing owner takes and records; it is never
> one an agent may take, infer, or extend.**
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, C4, C5, C2, C1 and the B6/B7 ladder were all
> built against a quotation that has **lapsed**, and this pass has now put a
> project key onto C5's records and a second reading of them onto the project
> page.

> ### ⚠ OVERRIDE — 2 September 2026, by Manas Gawde — B8's storage mechanism is DECIDED, and C3 is unblocked by answering BQ2 then BQ1
>
> **A new block, not an amendment, and the FIRST one dated 2 September 2026.**
> The nineteen blocks above it — including all six dated 30 August 2026, and
> **including the B8 block of that date whose storage choice this one replaces**
> — **have not been edited, reformatted, re-scoped or extended by a single
> character.** This is the **twentieth occasion overall**. ⚠ **A block that
> supersedes an earlier decision does so by standing beside it and saying so,
> never by editing it.** The second 30 August 2026 block still reads exactly as
> it did, BLOBs and all, and a reader who finds it first must be able to reach
> this one — so it is named here in full rather than quietly outranked.
>
> #### ⚠ MG/SF/2026-02 REMAINS EXPIRED AND UNSIGNED — restated a twelfth time
>
> The quotation lapsed on **28 August 2026** and that has not changed. It was
> sent on 21 August 2026, read by the client the same day, and **has never been
> answered** — no signature, no advance, no reply of any kind. It is not
> "pending" and it is not "with the client". **It is expired.** A twelfth
> restatement is not evidence that the first eleven made it routine, and this
> block authorises the **last unbuilt item of 3B** and the **first of the two
> BLOCKED items of 3C** against a quotation that nobody has signed.
>
> **This work proceeds anyway, and Manas took that decision.** It is recorded
> here rather than assumed, on the terms every block above states: an override
> is a decision the client-facing owner takes and records; it is never one an
> agent may take, infer, or extend.
>
> ---
>
> #### 1. B8 — the storage mechanism, DECIDED: real files on disk, path on the record
>
> **B8 was authorised on 30 August 2026 and has stood AUTHORISED and UNBUILT
> since**, because the storage shape that block chose — **BLOBs in their own
> table** — was put to the test its own brief demanded and **failed it**. That
> finding is not disputed here; it is ratified. `db.py` persists by
> snapshot-and-diff, `_blob()` writes bytes through `json.dumps(default=str)`
> and reloads them as a **corrupted string with no exception raised**, every
> collection is one `data JSON NOT NULL` column, and `_sync_collection()`
> re-serialises every record of every collection on every request. ABOUT.md §4
> carries the measurements.
>
> ⚠ **The pass that stopped was RIGHT to stop**, and this block says so plainly
> because the alternative — inventing a second persistence mechanism beside
> `db.py` while the owner was away — is the failure mode the gate exists to
> prevent. Stopping on a gate is the system working.
>
> **THE DECISION: attachments are real files on disk, with a relative path held
> on a metadata record.** This is CC-2's own B8 text — *"real file storage with
> a path held on the record"* — so this block does not depart from the
> specification; **it returns to it**, and it is the 30 August storage choice
> that was the departure. CC-2 is not edited, in either direction: it said this
> all along.
>
> The terms of the decision, each of which is the owner's and is revisable:
>
> - **Files live outside any served directory.** There is no `/static` in this
>   application and none is created. The store sits beside `backups/` — a
>   gitignored runtime directory at the repository root, which is the
>   convention `tools/backup_db.py` already established for data that is
>   confidential, large, and not part of the source tree.
> - **The path stored on the record is RELATIVE**, never absolute. An absolute
>   path publishes the disk layout of the machine the app runs on into a
>   database that gets dumped, and the dumps are handled.
> - **Only JPEG, PNG and PDF**, and the check is on the **file's actual leading
>   bytes**, not on its extension and not on the `Content-Type` the browser
>   claims. A renamed executable labelled `image/png` is refused.
> - **5 MB per file**, refused **before anything is written to disk**.
> - **Compulsory on a charge** — the 19 August list says *"Compulsory document
>   ATTACHMENT in the charge section"* and it is read literally.
> - **Optional on a receipt**, and this is not an inconsistency to be tidied
>   away later: CC-2 gives the reason in its own words — *"bank transfers often
>   have no separate slip, and compulsory would block honest entries."* ⚠ **A
>   later pass must not make it compulsory** without a block of its own.
> - **Deleting the parent deletes the file and the metadata row.** No orphans,
>   in either direction.
>
> ⚠ **CC-2's vocabulary warning is carried, not paraphrased.** *"Receipt"*
> already means the payment record in this application. What is attached to one
> is a **proof of payment** — a bank slip, a cheque image, a UTR advice — and
> the word "receipt" is not to be overloaded to mean the attachment.
>
> #### 2. C3 — UNBLOCKED, by answering BQ2 and then BQ1, in that order
>
> **C3 has been BLOCKED since 30 August 2026** on the owner's answers to **BQ2**
> and then **BQ1** — CC-2's own open build questions, explicitly *"not to be put
> to the client"* and explicitly to be settled **before** C3 is built, never
> inside a build step. They are settled here, in a block of their own, ahead of
> any code.
>
> ⚠ **BOTH ANSWERS ARE THE OWNER'S AND NEITHER IS THE CLIENT'S.** They are
> recorded in this style precisely so that a chartered accountant who disagrees
> can find them, name them, and have them changed. Neither is a finding; both
> are rulings.
>
> ##### BQ2 — answered FIRST, because BQ1 is not stable without it
>
> The repo says both. `PHASE4_RA_DESIGN.md` §2 says `ref` inherits Rule 46(b)'s
> 16-character cap **if** the RA bill is a tax invoice; §5 of the same file says
> it does not; the `[AMENDED 8 Aug 2026]` note satisfies §2's antecedent while
> §5's conclusion still denies the consequent; and the code sides with §5 at
> `_REF_CAP = 64`.
>
> **THE RULING, and it splits the question rather than picking a side:**
>
> - **An RA bill's `ref` is OUR document number and keeps its 64-character
>   budget.** `_REF_CAP` is **not** changed and no existing reference moves. §5
>   is right about `ref`.
> - **The statutory serial is `tax_invoice_ref`, it is a different field, and
>   it IS subject to Rule 46(b)'s 16-character cap.** §2 is right about the tax
>   invoice number. The two documents were never arguing about the same field.
>
> ⚠ **This makes `ra.py`'s comment above `_REF_CAP` a DEAD PREMISE and it is to
> be corrected in the same pass**, not left standing: *"No 16-character cap.
> That is Rule 46(b)'s limit on a TAX INVOICE number, and **this document is not
> one**"*. The conclusion survives — `ref` genuinely has no cap — but the reason
> given for it is the ruling the 8 August amendment reversed. A right answer
> resting on a dead reason is how the next reader gets it wrong.
>
> ##### BQ1 — answered SECOND: an independent series, and the collision dissolves
>
> BQ1 asks which of **three** serials is the statutory invoice when a merged
> document mints one over two source bills that *"each already carry one"*.
>
> **THE RULING: the two source bills never spent a statutory serial, so there is
> no third.** BQ2's answer is what dissolves it. A leg's `ref` is our document
> number; the statutory number is `tax_invoice_ref`; and the merged document
> mints **its own**, from **its own dedicated counter**, **derived from neither
> leg's reference**.
>
> Derivation was refused for a measured reason rather than a stylistic one:
> `SF/RA/26-27/0004` is **exactly 16 characters**, so there is **no room inside
> Rule 46(b)'s budget to decorate a leg's number into a unique merged variant**.
> A scheme that must truncate to fit is a scheme that will collide.
>
> ⚠ **The new series must NOT collide with `invoice.py`'s.** `invoice.py`
> already mints `SF/TI/26-27/0001` at `cap=16` for the sell-side tax invoice.
> Two counters both emitting a `TI` number would put **the same statutory serial
> on two different documents**, which is the precise failure Rule 46(b) exists
> to prevent and would be strictly worse than the ambiguity being resolved. The
> merged document therefore takes a **distinct series string of its own**, and
> `ra.py`'s standing prohibition on importing `invoice.py` is **not** to be
> relaxed to share a counter.
>
> **Multiple invoice series are permitted** provided each is consecutive and
> unique within the financial year, which is what a separate counter under a
> distinct series delivers by construction.
>
> ⚠ **WHAT THIS RULING DOES NOT DO, stated so it is not read as more than it
> is:** it mints a series for the **merged** document **only**. A single-leg RA
> bill's `tax_invoice_ref` stays exactly what DOMAIN.md §4.2 already records — a
> **typed field with no counter behind it**, falling back to `ref` when left
> blank. **That gap is NOT closed here**, it is not in C3's scope, and a later
> pass that closes it needs a block of its own. §4.2's STATUS paragraph stands.
>
> ##### What is authorised, and on what terms
>
> **C3 — merged RA, AUTHORISED**, built to **CC-2's own invariants**, which are
> the specification and are not restated loosely here: the merged record holds
> **no claims of its own**; totals are the **sum of the two bills' stored
> totals** and are never recomputed from the live BOQ; a bill appears in **at
> most one live merged document**; a source bill inside a live merged document
> **cannot be cancelled**; **receipts stay attached to the source bills**; and
> the merge action is built **on the RA register from day one**.
>
> The merged document **follows the existing RA / TI / PO approval ladder** —
> Operation Head + Director, any one Director sufficient — because it is the
> document that raises the tax invoice and nothing in CC-2 or `approval.py`
> exempts it.
>
> #### What is NOT authorised, and is not touched
>
> - **C6** stays **BLOCKED** on CC-2's Open question 4. Nothing here answers it
>   and no groundwork is laid for it.
> - `quotation.py` and `product.py` stay frozen beyond their existing narrow
>   unfreeze.
> - **The single-leg `tax_invoice_ref` gap above is not closed.**
> - No attachment is made compulsory anywhere CC-2 does not say it is.
>
> #### Chargeability
>
> **B8 and C3 are both scope priced into MG/SF/2026-02, which has lapsed**, and
> both remain chargeable there. Authorising them changes **when** they are
> built, not **what they cost** or **who agreed to them**.
>
> Anything this pass builds that CC-2 does not name — and the approval-gating of
> an attachment behind its parent document's ladder is such a thing — is priced
> **nowhere at all** and goes to **PROGRESS.md §4c** under that section's
> standing sentence.
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. **That this block authorises B8 and C3
> does not authorise C6, or anything else**, and no override above is a
> precedent that clears the next. **An override is a decision the client-facing
> owner takes and records; it is never one an agent may take, infer, or extend.**
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, everything built under the blocks above — now
> including the whole of 3B and five of 3C's six items — was built against a
> quotation that has **lapsed**.

> ### ⚠ OVERRIDE — 3 September 2026, by Manas Gawde — the single-leg `tax_invoice_ref` gap, the backup's missing half, and one guard made non-vacuous
>
> **A new block, not an amendment, and the FIRST one dated 3 September 2026.**
> The twenty blocks above it — including the 2 September 2026 block whose own
> closing words asked for this one — **have not been edited, reformatted,
> re-scoped or extended by a single character.** This is the **twenty-first
> occasion overall**.
>
> ⚠ **This block is the one the 2 September block named in advance.** That block
> wrote, of the single-leg `tax_invoice_ref`: *"That gap is NOT closed here, it
> is not in C3's scope, and a later pass that closes it needs a block of its
> own."* This is that block. It is a fresh dated authorisation, not a
> retrospective widening of the one that asked for it — amending an override to
> cover work it does not mention is precisely the act §0 forbids.
>
> #### ⚠ MG/SF/2026-02 REMAINS EXPIRED AND UNSIGNED — restated a thirteenth time
>
> The quotation lapsed on **28 August 2026** and that has not changed. It was
> sent on 21 August 2026, read by the client the same day, and **has never been
> answered** — no signature, no advance, no reply of any kind. It is not
> "pending" and it is not "with the client". **It is expired.** A thirteenth
> restatement is not evidence that the first twelve made it routine.
>
> **This work proceeds anyway, and Manas took that decision.** It is recorded
> here rather than assumed, on the terms every block above states: an override
> is a decision the client-facing owner takes and records; it is never one an
> agent may take, infer, or extend.
>
> ---
>
> #### 0. FIRST, AND IT AUTHORISES NOTHING: the reported RA over-claim was not one
>
> This pass was opened on an observation from the browser — that BOQ
> `SF/BOQ/26-27/0006` (*Work2*) showed a Total Basic Value of **₹9,585** while
> the two RA bills attributed to it, `SF/RA/26-27/0006` and `SF/RA/26-27/0007`,
> showed **₹885** and **₹10,425**, summing to **₹11,310** — **₹1,725 over**, with
> RA2 alone apparently exceeding the whole schedule.
>
> **It was investigated before anything was authorised, and there is no
> over-claim.** The two figures are not the same kind of figure:
>
> - **₹9,585 is tax-EXCLUSIVE** — the BOQ's basic value, and the tile that
>   carries it says *"taxes extra"* on its own face.
> - **₹885 and ₹10,425 are tax-INCLUSIVE** — each chip on the *"Running Account
>   bills raised"* strip renders that bill's `grand_total`.
> - The two bills' **`claim_subtotal`s** are **₹750 + ₹8,835 = ₹9,585**, which
>   reconciles against the schedule **exactly**.
> - **₹1,725 is the GST**: ₹135 + ₹1,590.30, less ₹0.30 of rounding.
>
> Each leg is claimed **once, at exactly its approved quantity** — one line,
> `line_id` `59e2b4b8afd2`, quantity 1 approved and 1 claimed on each of supply
> and installation. `ra.claimed_by_line()` and `ra.approved_by_line()` were run
> against the live records and agree to the unit; `ra.overclaims()` returns
> empty for both bills, and returns a breach for both the moment either claim is
> mutated to 2. **The guard did not fail to fire. There was nothing to fire on.**
>
> ⚠ **NO RA, BOQ OR CLAIM RECORD IS TOUCHED BY THIS PASS**, and none may be.
> The records are live financial data, they are not test fixture data — the
> strings *Work2*, `SF/RA/26-27/0006` and `SF/RA/26-27/0007` appear nowhere in
> `tests/`, `tools/` or `demo_data.py`, and the suite writes to an in-memory
> `STORE` under `DB_ENABLED=false` and never to MySQL at all.
>
> **What IS worth knowing** is that the `/boq/view` panel puts a tax-exclusive
> total beside tax-inclusive chips with nothing on the chips saying so. That is
> a presentation defect, it is **reported and NOT fixed here**, and it is not
> authorised by this block.
>
> ---
>
> #### 1. The single-leg `tax_invoice_ref` — AUTHORISED, and the gap closes forward only
>
> **DOMAIN.md §4.2 forbids deriving the tax invoice number from `ra_no`**, and
> `print_ra()` does exactly that whenever the field is left blank: it falls back
> `tax_invoice_ref` → `ref` → a string built from `ra_no`. The prohibition holds
> on every bill where the field is filled and fails silently on every bill where
> it is not.
>
> **THE DECISION: a single-leg RA bill mints its own statutory serial, from its
> own counter, on the same pattern C3 already established for the merged
> document** — and *the same pattern* is meant literally, not loosely. A second
> scheme invented beside the first is two things to keep in step.
>
> - **Its own series string**, distinct from every other series in the
>   application. It must not be `TI` (`invoice.py`'s sell-side serial) and it
>   must not be `MI` (the merged document's). One statutory serial on two
>   different documents is the precise failure Rule 46(b) exists to prevent.
> - **Capped at 16 characters** under Rule 46(b), through the same
>   `pipeline.fy_ref()` cap the other two use.
> - **FY-scoped and max+1 within the year, never len+1** — a gap must never
>   re-issue a number already quoted in somebody else's ledger.
> - **Minted at creation**, where C3 mints its own, and **never at print** — a
>   print route that writes is a print route that changes a document by being
>   looked at.
> - **A typed value still wins.** The field stays typeable; minting fills it
>   when the operator leaves it blank, which is the case §4.2 names.
> - ⚠ **`ra.py`'s prohibition on importing `invoice.py` is NOT relaxed** to
>   share a counter, and neither is any other import direction.
>
> ##### ⚠ Existing bills are a CLOSED HISTORICAL SET and NOT ONE IS REWRITTEN
>
> **No already-issued document's number is corrected by this pass**, and this is
> the term of the decision most easily lost. A tax invoice number that has been
> printed has been quoted in somebody else's books; silently replacing it is the
> act the max+1 rule exists to prevent, one register along.
>
> So the fallback in `print_ra()` **survives for records that predate this
> block, and for them alone**, exactly as `pre_measurement` and `created_by`
> preserve their own grandfathered sets. It is unreachable for every bill
> created afterwards, because every such bill carries a minted number.
>
> **The set is counted rather than estimated**, and the count belongs in the
> pass report, not here. **Whether any of it is backfilled is the owner's
> decision and is NOT taken in this block.** No agent may take it.
>
> ⚠ **`tests/test_merged_ra.py::test_a_single_leg_bills_tax_invoice_ref_is_UNCHANGED`
> pins the old behaviour and will fail.** It is to be **rewritten, never
> deleted and never weakened**, keeping its old assertion verbatim in a comment
> above the new one — it was right on the day it was written and it is the
> record of what changed.
>
> #### 2. The attachments directory joins the backup — AUTHORISED, no charge
>
> B8 shipped on 2 September 2026 with a hole its own documentation named:
> *"A `mysqldump` is no longer a complete backup of this application. The
> metadata rows are in the dump; the files are not."* A restore from a dump
> alone produces rows pointing at files that do not exist.
>
> `tools/backup_db.py` is extended to snapshot `attachment.root()` alongside the
> dump, under the **same stamp, the same label and the same directory** — the
> convention that file already established. **Proof is a restore**, not a green
> test: take a backup, delete a file, restore, and confirm the *file* comes
> back.
>
> **This is a defect fix against work delivered on 2 September 2026** and is
> **no charge**, on §0's standing exemption in its plainest form.
>
> #### 3. `claimed_by_line()` learns about merged documents — AUTHORISED, no charge
>
> CC-2 warns that copying claim rows onto a merged record *"would make the
> over-claim guard count the same quantity twice"*. The guard built for that
> warning does not currently look: `ra.claimed_by_line()` walks
> `STORE["ra_bills"]` and a merged document lives in `STORE["merged_ras"]`.
> `tests/test_merged_ra.py::test_merging_does_not_move_the_overclaim_guard`
> **says so in its own docstring** and records that the mutation was caught by a
> neighbouring shape test rather than by itself.
>
> A test that cannot fail for its own reason is not a guard. `claimed_by_line()`
> is extended to walk both collections, and the mutation must be caught **by
> that function**, proved by mutation rather than asserted.
>
> **This is a defect fix against work delivered on 2 September 2026** and is
> **no charge**.
>
> #### What is NOT authorised, and is not touched
>
> - **C6** stays **BLOCKED** on CC-2's Open question 4. Nothing here answers it.
> - `quotation.py` and `product.py` stay frozen beyond their existing narrow
>   unfreeze.
> - **No RA, BOQ, claim, receipt or merged record is created, edited or
>   deleted** on the live database.
> - **No already-printed `tax_invoice_ref` is rewritten**, and no backfill tool
>   for them is authorised.
> - The `/boq/view` tax-inclusive-versus-exclusive presentation defect is
>   **reported and not fixed**.
> - No attachment is made compulsory anywhere CC-2 does not say it is.
>
> #### Chargeability
>
> **Items 2 and 3 are defect fixes against scope already delivered and are no
> charge**, on §0's standing exemption.
>
> **Item 1 is priced NOWHERE.** It is not in MG/SF/2026-01, and MG/SF/2026-02
> tags it nowhere — DOMAIN.md §4.2 is a requirement this application has carried
> since Phase 2 and has satisfied *in part* ever since. It goes to
> **PROGRESS.md §4c** under that section's standing sentence. **No agent may
> invent a price for it or record it as delivered under either quotation.**
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. **That this block authorises these
> three items does not authorise C6, or anything else**, and no override above
> is a precedent that clears the next. **An override is a decision the
> client-facing owner takes and records; it is never one an agent may take,
> infer, or extend.**
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, everything built under the blocks above — now
> including the whole of 3B and five of 3C's six items — was built against a
> quotation that has **lapsed**.

> ### ⚠ OVERRIDE — 5 September 2026, by Manas Gawde — the dashboard's BOQ/RA visual cues, and a ruling that does NOT exist
>
> **A new block, not an amendment**, and the twenty-second occasion overall.
> **MG/SF/2026-02 is still unsigned and has in any case lapsed.** Manas
> instructed this work and instructed that it be recorded rather than the rule
> deleted, exactly as on every occasion above.
>
> #### What proceeded
>
> Four visual cues on the **existing** dashboard (`dashboard.py`, ABOUT.md §5,
> `/`): an open-BOQ count and an RAs-pending-approval count, a claimed-to-date
> total shown against open BOQ value, a recent BOQ/RA activity feed, and
> per-project claimed-against-approved bars. No new route, no new page, no new
> permission, no new nav entry; `docs/ACCESS_MATRIX.md` regenerates
> byte-identical.
>
> #### ⚠ THE BRIEF CITED A RULING THAT IS NOT IN THIS RECORD, AND IT IS NOT INVENTED HERE
>
> The instruction for this pass said to record the work as continuing an
> existing ***"Visual Dashboard is free, not chargeable"*** ruling of
> **19 August / 24 August 2026**. **No such ruling exists.** It was searched for
> in this file, in CLIENT_CHANGES-2.md, in ABOUT.md, in PROGRESS.md and in
> INTRODUCTION.md before this block was written, and what the record actually
> contains is close to its opposite:
>
> **CLIENT_CHANGES-2.md's *"Stated by the client, NOT in MG/SF/2026-02"* section
> carries "visual dashboard" as untagged lines 1 (Director) and 2 (Operation
> Head)**, and says of them, in terms:
>
> > *"Items 1 and 2 need a client ruling before they can be priced at all. A
> > dashboard already exists in this software (`dashboard.py`). Whether 'visual
> > dashboard' meant that dashboard, restricted by role, or a new analytics view
> > is **not answerable from any document we hold**, and the two differ by an
> > order of magnitude in cost. Ask him. **Do not take the cheaper reading
> > because it is cheaper**, and do not take the dearer one because it is
> > safer."*
>
> **So the question is open, and this pass does not answer it.** Recording this
> work as "free, not chargeable under an existing ruling" would have done three
> things the record forbids: asserted a client decision nobody has taken,
> silently adopted the cheaper of two readings that differ by an order of
> magnitude, and closed a question CC-2 exists to keep open. The nearest true
> statement is the one made here instead.
>
> #### Chargeability — unsettled, and left unsettled
>
> ⚠ **This work is priced NOWHERE.** It is not in MG/SF/2026-01 (the dashboard
> it extends predates that quotation, but these four cues did not exist), and
> MG/SF/2026-02 tags it nowhere — "visual dashboard" is untagged in CC-2 by that
> file's own finding. **No agent may invent a price for it, record it as
> delivered under either quotation, or record it as delivered no-charge.**
>
> **It is NOT a §0 no-charge exemption.** That exemption covers defect and
> reachability fixes against scope already sold under MG/SF/2026-01. Four new
> surfaces on a page are new capability, however modest, and calling them a
> defect fix would be the same silent inclusion this block refuses.
>
> ⚠ **One half of it genuinely is a defect fix, and only that half.** Every
> amount on the new band is tax-exclusive, which is the second of the two
> options ABOUT.md §7 **gap 31** sets out — the display bug that made
> `SF/BOQ/26-27/0006` read ~18% over-claimed on 3 September 2026 when it was
> claimed to exactly 100%. **`/boq/view` itself is untouched and gap 31 stays
> open there**, so this is a demonstration of the fix and not the fix; nothing
> here may be recorded as closing that gap.
>
> **Whether this is charged, absorbed, folded into a replacement quotation, or
> taken as part-answer to CC-2's untagged lines 1 and 2 is a commercial decision
> the client-facing owner has not yet taken.** It is recorded as unpriced so the
> decision stays visible when it is taken, rather than foreclosed by silence —
> the same treatment the extra purchase-order lines have carried since
> 29 August 2026.
>
> #### Not a Phase 3 item, and the denominator is still 20
>
> ⚠ **This is not one of CC-2's twenty items and must never be counted toward
> them.** It carries no 3A/3B/3C tag. The board stays at **19 of 20 BUILT ·
> 1 BLOCKED** — C6, still blocked on Open question 4, untouched by this pass.
> PROGRESS.md §4a carries this work outside the bars, beside the extra
> purchase-order lines, for the identical reason.
>
> *(⚠ The brief for this pass also stated the board "stays at 18/20". It was
> **19 of 20 BUILT** before this pass and is 19 of 20 after it. The figure is
> not moved by this work; the citation was simply stale, and is corrected here
> rather than propagated.)*
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. **That this block authorises four
> dashboard cues does not authorise C6, does not answer CC-2's untagged lines 1
> and 2, and does not authorise anything else.** An override is a decision the
> client-facing owner takes and records; it is never one an agent may take,
> infer, or extend — and neither is a *ruling*, which is what the citation this
> block declines to repeat would have been.
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, everything built under the blocks above was
> built against a quotation that has **lapsed**.

> ### ⚠ OVERRIDE — 6 September 2026, by Manas Gawde — the end-to-end chain driver, and the JOINT MEASUREMENT SHEET
>
> **A new block, not an amendment**, and the twenty-third occasion overall. The
> twenty-two blocks above it have not been edited, reformatted, re-scoped or
> extended by a single character. **MG/SF/2026-02 is still unsigned and has in
> any case lapsed** — it lapsed on 28 August 2026 and has never been answered.
> Manas instructed this work and instructed that it be recorded rather than the
> rule deleted, exactly as on every occasion above.
>
> #### What proceeds — two items, and only these two
>
> - **`tools/e2e_chain.py`, an end-to-end HTTP chain driver.** A standalone
>   script, in `tools/` beside `backup_db.py`, imported by no application
>   module and referenced by no committed application code. It drives a running
>   dev app over HTTP from an empty project to a fully claimed BOQ and asserts
>   the money tallies at every hop. **It is not a Phase 3 item, carries no
>   3A/3B/3C tag, and must never be counted toward CC-2's twenty.**
>
> - **The JOINT MEASUREMENT SHEET** — a redesign of the printed measurement
>   document (`measurement.py`) onto the client's own workbook layout: a
>   location × diameter matrix, countersigned by both parties.
>
> #### ⚠ THE BRIEF FOR THIS PASS CARRIED FOUR WRONG PREMISES, AND THEY ARE CORRECTED HERE RATHER THAN PROPAGATED
>
> Every one was found by reading the source, which is the only thing that has
> ever caught one. They are recorded because the first of them would have
> destroyed a shipped guard.
>
> **1. ⚠ "Measurement does not control the RA claim" — IT ALREADY DOES, and the
> instruction to decouple was WITHDRAWN.** The brief's §4.1 instructed that the
> installation claim must not be capped to the measured quantity, that the claim
> must not be prefilled from it, and that no per-line link from a measurement row
> to a BOQ `line_id` be added — describing the C1 gate as the only existing
> coupling. **All of that coupling already exists and ships today.**
> `ra.overclaims()` replaces the BOQ ceiling with `MS.approved_qty_by_line()`
> for the installation leg, and measurement rows are keyed by `line_id` through
> the shared picker. §4.1 was therefore not an instruction to leave things
> alone; **it was an instruction to delete two live guards**, and the new
> (location, dia) grid — which carries no `line_id` — would have deleted them as
> a side effect whether or not anybody intended it.
>
> Worse, it would have deleted them **silently and through a path that means
> something else**: `approved_qty_by_line()` returning `{}` is read by `ra.py` as
> *"this project predates measurement, keep the BOQ ceiling"*, the grandfather
> path `tests/test_measurement_pin.py` exists to pin. Every new sheet would have
> taken that path while showing as approved.
>
> And it contradicts **CC-2's C2**, which is two sentences long and one of them
> is *"Approved measurements become the source of installation quantity on
> RA-Installation."* That is the **only** thing about measurement CC-2 actually
> specifies; everything else in the module is ours.
>
> **The decision taken, by Manas on 6 September 2026, is that the cap STAYS.**
> The record keeps its `items` rows (`line_id` + quantity), which go on feeding
> `approved_qty_by_line()` untouched, **and** gains the joint grid, which is what
> prints. `ra.py` is not modified by this pass. No existing test is rewritten or
> weakened. **§4.1 as written is withdrawn and is not to be re-applied from the
> brief.**
>
> **2. "There is exactly one live measurement record" — there are TWO.**
> `SF/MS/26-27/0001` (BOQ `SF/BOQ/26-27/0007`, project *Banglore*, 2 priced
> rows) and `SF/MS/26-27/0002` (BOQ `SF/BOQ/26-27/0008`, project *Sify
> Bangalore*, 87 priced rows and 10 headers, 5,865 measured). Neither is
> approved. The second is the larger record and the brief did not know it
> existed.
>
> **3. "Two accounts, not one" — the RA ladder needs THREE.** The brief's §2.3
> is right that the creator guard checks the record's creator and not the
> approver's role (`approval.can_approve()`, rule 4 — verified by reading, as
> that paragraph asked). But the RA ladder is **two rungs** (`operation-head`,
> `director`, unordered) and rule 5 — *one user, one rung* — stops a single
> approver climbing both. A creator plus **two** distinct approvers is the
> minimum, and the driver takes three accounts accordingly.
>
> **4. "Escalated rate == base × (1 + esc%)" is NOT an invariant of this repo.**
> The brief's §2.7 assertion 2 called it *"the definition the whole P&L rests
> on"*. `boq._derived_rate()` is explicit that it is **only ever a suggestion**
> and that the stored rate is whatever was entered, because the client's own
> sheets carry a dozen lines where the two disagree for a documented reason.
> The driver therefore pins the derivation only where it controls the input, and
> pins `amount == rate × qty` — which *is* enforced unconditionally — everywhere.
>
> #### The rulings behind the sheet — OURS, not the client's, and revisitable
>
> Every one of these is Manas's or ours. **None is a delivered CC-2
> requirement and nobody may later cite one as one.** They are listed so Yogesh
> can disagree with any of them individually.
>
> - **SITE is inherited, never typed.** It comes from the BOQ's project's
>   `site_address_id` with the label snapshotted at save, and falls back to what
>   the BOQ carries behind the existing amber drift band. Three spellings of one
>   city are already live in this database because site was free text in three
>   places; a fourth free-text site field would repeat the 30 August cleanup.
>   `SYSTEM`, `MATERIAL` and `AREA` are free text per sheet. `DIA METER` is free
>   text **and is not auto-filled** — the client's own sample reads *"25 mm To
>   150 mm"* while their grid carries a 200 NB column, so it is a stated scope
>   for the system and not a summary of the grid. A derived hint beside the
>   input lists which columns actually carry values.
>
> - **Columns and rows are DATA, not code.** The 12 numeric columns and 17
>   location rows are seeded exactly as the client's paper has them, but the
>   column definitions live in `/settings` in the same shape the charge heads
>   use, and rows may be added, renamed and removed per sheet. Their paper omits
>   15 NB and 20 NB while their BOQs have carried other diameters; a new site
>   with a different pipe schedule must not need a code change.
>
> - **⚠ The column set is SNAPSHOTTED onto the record at create.** A later
>   settings change must not restate an already-issued sheet. This is the same
>   invariant as the RA bill's own claim rows, and it has already shipped as a
>   defect once in this repo.
>
> - **Every column carries a unit** — metres for the dia columns, kg for MSA,
>   Nos for pendant and upright — and the unit prints in the head. A TOTAL row
>   that adds metres to kilograms is a lie the client's sheet currently tells
>   quietly.
>
> - **⚠ DELIBERATE DEPARTURE FROM THE CLIENT'S OWN ARITHMETIC.** Their workbook's
>   TOTAL row is wrong in three ways: `25 NB` has no total at all; an unlabelled
>   column immediately left of it *does*, and it sums rows 9–35 where every other
>   column sums 9–25; and `SUPPORTS (MSA kgs)` has no total either. **We total
>   every numeric column over every row and drop the unlabelled column.** This is
>   recorded so nobody later "fixes" it back to match their paper.
>
> - **No blank filler rows print.** Their paper form carries about ten ruled
>   blanks before the TOTAL row. The delivery challan pass already took this
>   decision on the argument that blank ruled rows underneath a signature invite
>   post-signature insertion, and **this document is countersigned by the
>   customer**, so the argument is stronger here than it was there.
>   ⚠ **Still needs Yogesh's confirmation**, exactly as the DC one still does.
>
> - **The right-hand sign-off party** comes from the BOQ's bill-to snapshot, and
>   the four label rows stay blank for a wet signature. Where the BOQ carries no
>   bill-to party the band prints **empty** rather than carrying an invented
>   placeholder.
>
> - **Both live records take the LEGACY BRANCH.** Neither carries per-row
>   location or diameter as structured data — `location` is a single free-text
>   field on the record, not a property of a row — so neither maps onto the grid
>   and migrating them would mean inventing data. They are marked old-model and
>   rendered through a legacy branch, the same treatment the day-rate migration
>   gave the one old employee record. **Nothing is deleted, nothing is reshaped,
>   and both stay in the register.**
>
> #### What this pass does NOT do
>
> **Gap 31 is not fixed.** `/boq/view` still compares a tax-exclusive subtotal
> against tax-inclusive RA `grand_total`s. The driver **asserts the disagreement
> is exactly the GST delta** and labels that line `KNOWN-BAD (gap 31)`, so the
> line flips to FAIL and tells us when somebody does fix it. Nothing here may be
> recorded as closing it.
>
> Also untouched: the `_nav()`-in-print-routes coupling, the shared table-helper
> refactor across 15 modules, and the linear "Measurement Sheet" shape from
> sheets 2 and 3 of the client's workbook — **the joint matrix is the document**,
> and both were not built.
>
> #### ⚠ THE DRIVER WRITES TO THE LIVE DEV DATABASE
>
> That is the whole reason it is worth having — 2,081 green tests run with
> `DB_ENABLED=false`, a cleared `STORE` and a tmpdir, and therefore say nothing
> about real MySQL, real sessions, real permission checks or real form posts.
> Three defects in this project's history were invisible to the suite and
> visible only in a browser. The containment is a dated backup pair taken before
> any write, a tagged run, a reverse-dependency-order teardown, and a dump diff
> against that backup.
>
> #### ⚠ THE DRIVER WAS NEVER RUN AGAINST THE LIVE DATABASE, and an authorisation was taken and NOT exercised
>
> **Added later on 6 September 2026, within the same pass and by the same
> person.** It is written into this block rather than into a new one because it
> records what this block's own work did and did not do; nothing above it has
> been edited.
>
> **Manas authorised the creation of three throwaway user accounts** — an Owner
> to create, an Operation Head and a Director to take one ladder rung each —
> so that `tools/e2e_chain.py` could be driven end to end against the running
> dev app. That is a **live identity mutation**, the class the fifth 29 August
> 2026 block says must be authorised on its own terms and may never cite a
> previous migration as precedent. It was authorised on its own terms, here.
>
> ⚠ **It was not exercised. No account was created, and no live record was
> written by this pass at all.** The orchestration was refused by the
> environment the agent runs in before it executed, and rather than work around
> that refusal the work stopped and was reported. So:
>
> - the authorisation **stands unused** and does not carry forward — a later
>   pass wanting those accounts needs its own;
> - **`STORE["users"]` and `STORE["roles"]` are untouched**, and so is every
>   document collection;
> - **`tools/backfill_measurement_grid.py` ships in this pass and has NOT been
>   run.** The two live measurement sheets carry no `grid_model` mark and
>   render legacy through its *absence*, which is correct behaviour but is not
>   the same fact as having been migrated, and the two must not be confused;
> - and **every one of the twelve tally assertions in the driver is
>   UNEXERCISED.** Its 63 offline helper tests pass and its seven mutations are
>   caught, which covers the arithmetic, the form parser and the teardown
>   ordering. **It covers none of the money.**
>
> **A driver reported as working on the strength of having been written is
> exactly what this block refuses to record.**
>
> #### Chargeability — unsettled, and left unsettled
>
> ⚠ **Both items are priced NOWHERE, and for different reasons.**
>
> **The driver** is test tooling for scope already sold; it is the closest thing
> in this pass to a §0 no-charge exemption, and it is still not recorded as one,
> because §0 exempts *defect and reachability fixes* and a new harness is
> neither.
>
> **The measurement sheet redesign** is not covered either. CC-2's C2 says
> nothing whatever about whether a measurement prints or what it looks like —
> the fifth block of 29 August 2026 already recorded that as ours, unspecced and
> unpriced, and this pass **replaces that unspecced layout with a different
> unspecced layout**. It does not become specified by being redrawn from the
> client's own workbook: a transcribed layout is evidence of what they use, not
> an instruction we were given or a thing they agreed to pay for.
>
> **No agent may invent a price for either, record either as delivered under
> either quotation, or record either as delivered no-charge.** Whether this is
> charged, absorbed or folded into a replacement quotation is a commercial
> decision the client-facing owner has not yet taken.
>
> #### Not a Phase 3 item, and the denominator is still 20
>
> ⚠ **Neither item is one of CC-2's twenty and neither may be counted toward
> them.** The board stays at **19 of 20 BUILT · 1 BLOCKED** — C6, still blocked
> on Open question 4, untouched by this pass. C2 was already BUILT before this
> pass and is still BUILT after it; **redrawing its printed sheet does not move
> it**, and the guards that make C2's own sentence true are deliberately
> unchanged.
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. **That this block authorises a test
> harness and a redrawn sheet does not authorise C6, does not answer CC-2's
> untagged lines 1 and 2, and does not authorise anything else.** An override is
> a decision the client-facing owner takes and records; it is never one an agent
> may take, infer, or extend.
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, everything built under the blocks above was
> built against a quotation that has **lapsed**.

> ### ⚠ OVERRIDE — 8 September 2026, by Manas Gawde — a VERIFICATION pass: two unrun things run, and two things that make working software look broken
>
> **This block authorises a pass that builds almost nothing.** Its purpose is to
> convert two claims of the form "it was written" into claims of the form "it was
> run", and to fix two defects whose only symptom is that correct software
> presents itself as wrong. MG/SF/2026-02 was **still unsigned** on 8 September
> 2026. The twenty-third block, of 6 September 2026, stands exactly as recorded
> and is **not edited** by this one; where this block reports on that block's
> work it is reporting an outcome, not revising the record.
>
> #### What proceeded, and under which tag
>
> **1. `tools/backfill_measurement_grid.py` was RUN with `--write`** — CC-2 **C2**.
> The twenty-third block records it as shipped and unrun, and is explicit that
> rendering legacy through the *absence* of a mark is correct behaviour but is
> **not the same fact** as having been migrated. This pass ran it against the
> live dev database and made the two facts one. It is a **defect-class data
> migration against scope already sold**, not new scope.
>
> **2. `tools/e2e_chain.py` was RUN against the running dev app** — CC-2 **C1**,
> exercising **C2** and the **B6**/**B7** ladder. The twenty-third block took an
> authorisation for three throwaway user accounts and recorded, in terms, that
> **it was not exercised** and does not carry forward. **This block takes that
> authorisation again, on its own terms, and it is not a citation of the
> previous one.** A live identity mutation is the class the fifth block of
> 29 August 2026 says must be authorised on its own terms and may never cite a
> previous migration as precedent; that rule is honoured here by re-taking the
> authorisation rather than by pointing at the unused one.
>
> ⚠ **Three throwaway accounts are authorised**, because approval rule 5 gives
> one user one rung and the creator-guard bars the creator from either rung.
> They are authorised **to be created and to be torn down within this pass**.
> Any account still standing at the end of it is a defect, not a leftover
> permission.
>
> **3. Gap 31 was FIXED** — ABOUT.md §7, **not** a CC-2 item and **not** one of
> CC-2's twenty. `/boq/view` compared a **tax-exclusive** Total Basic Value
> against **tax-inclusive** RA `grand_total`s and showed a false ~18% over-claim
> on any BOQ claimed to completion. It is a **display/unit mismatch, not a
> billing error** — no RA, BOQ or claim record is touched, and none was. This is
> a defect fix against scope already sold under MG/SF/2026-01 and is therefore
> a **§0 no-charge exemption**, not chargeable work.
>
> ⚠ **The twenty-third block's `KNOWN-BAD (gap 31)` assertion inverts as a
> direct consequence.** That driver line asserts the disagreement **equals** the
> GST delta, and it was written precisely so that it would fail when somebody
> fixed this. Somebody has. The line is re-pointed to assert **agreement**, and
> the old assertion is kept verbatim in a comment above it. That is the
> assertion doing its job, not a test being weakened to fit.
>
> **4. `SECRET_KEY` now reads from the environment** — CC-2, **"Security items
> promoted by this phase"**, inside **3B**. CC-2 names the demo default a
> **blocker** and session-forgery risk, calls it a **narrow security fix**, and
> says explicitly that it carries **no separate quotation line**. It is
> therefore neither gated nor chargeable. The fallback is kept and the app
> **warns loudly rather than failing hard**, because failing hard would break
> the dev flow and the test suite — a deliberate choice recorded here so that
> nobody later "hardens" it into an outage.
>
> #### What this pass does NOT do
>
> It builds **no Phase 3 item**, closes none, and moves none. **The board stays
> at 19 of 20 BUILT · 1 BLOCKED** — C6 still blocked on Open question 4 and
> untouched. C1 and C2 were BUILT before this pass and are BUILT after it;
> **running a driver over them does not move them**, in exactly the way the
> twenty-third block says redrawing a sheet did not move C2. Gap 31 and the
> `SECRET_KEY` default are not among CC-2's twenty and **the denominator is
> still 20**.
>
> Also untouched, and still open: the `_nav()`-in-print-routes coupling, the
> shared table-helper refactor across 15 modules, and the linear "Measurement
> Sheet" shape from sheets 2 and 3 of the client's workbook.
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. **That this block authorises a
> migration run, a live-database test run, three throwaway accounts and two
> narrow fixes does not authorise C6, does not answer CC-2's untagged lines 1
> and 2, and does not authorise anything else.** The identity authorisation in
> particular is spent when the accounts are torn down. An override is a decision
> the client-facing owner takes and records; it is never one an agent may take,
> infer, or extend.
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, everything built under the blocks above was
> built against a quotation that has **lapsed**.
>
> ---
>
> ### ⚠ OVERRIDE — 9 September 2026, by Manas Gawde — gap 33 RECLASSIFIED as a defect and built, and a float-comparison audit that changed no code
>
> **This block does two things, and only the first of them writes code.** It
> overrules a classification made by the twenty-fourth block, and it authorises
> an audit whose most likely outcome — the one it in fact had — is a negative
> result and no change at all. MG/SF/2026-02 was **still unsigned** on
> 9 September 2026. The twenty-fourth block, of 8 September 2026, stands
> exactly as recorded and is **not edited** by this one.
>
> #### 1. Gap 33 is a DEFECT, not new scope — the twenty-fourth block's classification is OVERRULED
>
> ABOUT.md §7 gap 33 records that `/boq/create` cannot attach a BOQ to a
> project, and closes with *"That is a change to what a screen shows and is new
> scope, which is why the pass that found it did not take it."* **That
> classification is wrong and is set aside here.**
>
> The reason is in MG/SF/2026-02 §3 itself. That section lists **five** items,
> F.01 to F.05, *"all stated to the client as built, included in the handover,
> and not charged for"*, and **F.04 is "Project grouping — BOQs grouped under a
> project"**. A defect is the system not doing what the quotation says it does.
> The quotation says BOQs are grouped under a project; on a client box, which
> starts from an empty database and on which `tools/backfill_projects.py` will
> never run, **no BOQ raised through the screen can ever be grouped under one**.
> The only linkage in this repo's own database was written by that backfill
> tool, and `SF/BOQ/26-27/0004`, `0005` and `0008` — the ones raised through the
> form — carry no project at all.
>
> So this is a **defect fix against scope already sold**, under
> MG/SF/2026-01 and restated as delivered in MG/SF/2026-02 §3. It is a **§0
> no-charge exemption** and is **not chargeable**. It is **not** CC-2 scope, it
> is **not** one of CC-2's twenty, and **the denominator stays 20**.
>
> ⚠ **What is authorised is the linkage, and nothing beyond it.** A project
> control on the BOQ create form, a detach path to correct a wrong one, and the
> revision-inheritance rule proved rather than assumed. **No P&L, no margin, no
> cost roll-up** — C6 stays BLOCKED on Open question 4 and is untouched. CC-2's
> own note that *"the project entity is built; the project P&L view (C6) is
> not"* is the boundary this block works inside.
>
> #### 2. A float-comparison audit on the over-claim and measurement guards
>
> Authorised as an **audit first**: measure whether accumulated binary-float
> error can make a final, legitimate, exactly-to-the-BOQ claim land above a
> zero-tolerance ceiling and be refused in front of a main contractor.
>
> ⚠ **`OVERCLAIM_TOLERANCE` may not be raised above 0.0 under this block.**
> That constant encodes a business rule the client agreed to, and changing it is
> a commercial conversation, not an engineering one. Any fix was authorised only
> at the **comparison site**.
>
> **The audit's result was negative and no code was changed**, which is the
> outcome this block was written to permit. It is recorded as an ABOUT.md §7 gap
> carrying the measured residuals rather than as a fix, and a **negative result
> stated with figures is the deliverable**, not a failure to find one.
>
> #### 3. Live dev database, the running dev app, and throwaway accounts
>
> ⚠ **This authorisation is taken on its own terms and is NOT a citation of the
> twenty-fourth block's.** The fifth block of 29 August 2026 rules that a live
> identity mutation must be authorised on its own terms and may never cite a
> previous one as precedent. That rule is honoured here by re-taking it.
>
> Authorised, on the **local dev MySQL on Manas's own machine, backed up before
> any write**: starting the dev app, making HTTP requests to it, reading and
> writing that database, and creating throwaway user accounts **to be torn down
> within this pass**. Any account still standing at the end of it is a defect,
> not a leftover permission. Nothing here reaches a client.
>
> #### What this pass does NOT do
>
> It builds **no Phase 3 item**, closes none, and moves none. **The board stays
> at 19 of 20 BUILT · 1 BLOCKED.** Gap 33 is not among CC-2's twenty. Also
> untouched, and still open: the `_nav()`-in-print-routes coupling, the shared
> table-helper refactor across 15 modules, the linear "Measurement Sheet" shape
> from sheets 2 and 3 of the client's workbook, and gap 32's typed
> `tax_invoice_ref`.
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. **That this block reclassifies one gap
> as a defect does not authorise reclassifying another**, does not authorise C6,
> does not answer CC-2's untagged lines 1 and 2, and does not authorise anything
> else. The identity authorisation is spent when the accounts are torn down. An
> override is a decision the client-facing owner takes and records; it is never
> one an agent may take, infer, or extend.
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, everything built under the blocks above was
> built against a quotation that has **lapsed**.

> ### ⚠ OVERRIDE — 9 September 2026, by Manas Gawde — SECOND block of this date: the first COLD START, deployment configuration, and a single-worker guard
>
> **A new block, not an amendment.** The twenty-fifth block, earlier on this
> date, stands exactly as recorded and is **not edited** by this one.
> MG/SF/2026-02 was **still unsigned** on 9 September 2026.
>
> **The reason this block exists is one sentence: this application has never
> once been run against an empty database.** Every test, every driver and every
> figure in ABOUT.md was produced against a dev database carrying 85+ seeded
> records. The client's server starts empty. What proceeds here is the work of
> finding out what that breaks *here*, rather than on go-live day.
>
> #### 1. A cold start against a BRAND NEW, SEPARATE, EMPTY schema
>
> Authorised: creating a new MySQL schema on the **local dev MySQL on Manas's
> own machine**, pointing a fresh app process at it, and walking every
> classified endpoint as every builtin role against it. ⚠ **The existing dev
> database is not touched, migrated or reused beyond one gate backup**, and the
> scratch schema is dropped within this pass.
>
> Authorised on the same terms as the twenty-fifth block's §3 and **not by
> citing it** — the fifth block of 29 August 2026 rules that a live identity
> mutation is authorised on its own terms and may never cite a previous one as
> precedent, and that rule is honoured here by re-taking the decision:
> creating throwaway user accounts, **in the scratch schema only**, to be torn
> down within this pass. Any account still standing at the end of it is a
> defect, not a leftover permission.
>
> #### 2. Deployment configuration moved to the environment
>
> Authorised: moving the remaining deployment-varying values to environment
> variables with safe local-dev fallbacks, and documenting **every** variable
> the application reads in one place.
>
> ⚠ **Most of this was already done, and the audit is the deliverable rather
> than the code.** The database host, port, name, user and password are
> env-driven in `db.py` and have been since it was written; `ATTACHMENT_DIR` is
> env-driven in `attachment.py` and is deliberately re-read on every call;
> `SECRET_KEY` / `SAMRUDDHI_SECRET_KEY` are env-driven in `auth.py`. **Verified,
> not rebuilt.** What is genuinely absent is the **bind host and port** (hard
> coded in `app.py`) and the **session cookie flags** (Flask's defaults, never
> set) — those are what this block authorises building.
>
> **No secret, password or connection string may be written into any tracked
> file, test, document or rendered page**, and nothing here relaxes that.
>
> #### 3. A production entry point, and a multi-process deployment that fails LOUDLY
>
> `store.STORE` is one dict in **one process's RAM**, and `db.sync()`
> re-serialises it per request. Two workers means two divergent copies of the
> whole application state overwriting each other **with no error of any kind** —
> the deadliest deployment mistake this architecture makes available, and it
> produces wrong data rather than a crash.
>
> Authorised: a production WSGI entry point, and a guard that makes a
> multi-process deployment **refuse to run** rather than run wrong. It must be
> loud, must not break the suite, and must not break the local dev flow.
>
> #### 4. A backup proven BY RESTORE, not by the file existing
>
> Authorised: one non-interactive scheduler-ready command covering the database
> **and** the attachments directory together, a stated retention rule, and a
> restore **into a scratch schema** with figures. ⚠ The restore target is a
> scratch schema and **never the live one**; a backup proven only by a file
> existing is not proven.
>
> #### 5. Three loose ends the previous pass declared, and one documentation item
>
> Authorised, as defect fixes: the dead `import project` in `boq.py`; the
> `1e-6` literal in `challan.py` that agrees with `ra._QTY_EPSILON` **by
> coincidence** while a comment in `measurement.py` asserts they are the same
> figure; and `project_id` posted to `/boq/create` and stored unvalidated, to be
> defended **at render time on `purchase.py`'s existing precedent and no wider**.
> Also authorised: a cold-start document recording only what was actually run.
>
> #### Classification — and it is NOT a no-charge exemption
>
> ⚠ **Do not record any of this as chargeable, as delivered under either
> quotation, or as covered by a §0 no-charge exemption.** That exemption covers
> **defect and reachability fixes against scope already sold under
> MG/SF/2026-01**, and deployment configuration, a WSGI entry point, a worker
> guard and a restore drill are **none of those things** — they are not a
> feature the client asked for and not a defect in one. They are the cost of
> putting software that works on a machine that is not a developer's laptop.
> **The three items in §5 above ARE defect fixes and ARE the §0 exemption**, and
> they are the only part of this pass that is.
>
> **It builds no Phase 3 item, closes none, and moves none. The board stays at
> 19 of 20 BUILT · 1 BLOCKED**, and the denominator stays 20.
>
> #### What this pass does NOT do
>
> ⚠ **It does not build a settable starting number for the eight document series
> that lack one.** The cold start found that 8 of this application's 10 number
> series cannot be seeded to continue the client's existing paper numbers, and
> **that is recorded as an ABOUT.md §7 gap, not fixed.** Three reasons, and the
> third is the one that settles it: `quotation.py` is frozen against feature
> work; a seeded start interacts with Rule 46(b)'s financial-year reset in a way
> that is a question for the client and not an engineering choice; and
> **SOURCE_DOCUMENTS.md §7.5 records that the client's own 18 documents contain
> no RA bill, no tax invoice, no proforma and no purchase order at all**, so
> there is no evidence any of those eight series is running on paper. The one
> series the evidence *does* show running — the challan book — is already
> settable, and this pass proved it takes the number.
>
> Also untouched and still open: the `_nav()`-in-print-routes coupling, the
> shared table-helper refactor across 15 modules, C6's project P&L, and the
> demo-data seeders, whose behaviour on an empty database this pass measures and
> reports rather than changes.
>
> #### The gate is not lifted and this is not a precedent
>
> It stands, and it is still the default. Authorising a deployment pass
> authorises **no CC-2 item**, does not answer CC-2's untagged lines 1 and 2,
> does not authorise C6, and does not authorise the numbering control above. The
> identity authorisation is spent when the scratch schema is dropped. An
> override is a decision the client-facing owner takes and records; it is never
> one an agent may take, infer, or extend.
>
> **The commercial risk is the client's to carry and ours to have flagged:** if
> MG/SF/2026-02 is never signed, everything built under the blocks above was
> built against a quotation that has **lapsed**.

> ### ⚠ OVERRIDE — 11 September 2026, by Manas Gawde — the product catalogue is HIDDEN behind a toggle, and the quotation picks from the SPEC LIBRARY
>
> **A new block, not an amendment.** The twenty-sixth block, dated 9 September
> 2026, and every block before it stand exactly as recorded and are **not
> edited** by this one. This is the twenty-seventh occasion.
>
> **This is my own decision, taken by me as the client-facing owner. It is
> not a client request, it is not a CC-2 item, it is not chargeable under
> either quotation, and it moves no bar.** The board stays at 19 of 20 BUILT ·
> 1 BLOCKED, and the denominator stays 20. Nothing in this block says anything
> about the commercial status of any quotation, and nothing in it may be read
> as doing so.
>
> #### 1. The product catalogue is HIDDEN — behind a toggle, not deleted
>
> I am not sure the twelve seeded catalogue items have anything to do with the
> client, so the catalogue is **hidden from everybody, an Owner included**,
> until I am. Because I am not sure, the hide has to be **reversible in one
> line weeks from now** — not a revert spread across `auth.py`, the access
> matrix and a pile of tests — and every role's grants have to come back
> exactly as they were.
>
> Authorised, and only this shape:
>
> - `auth.HIDDEN_BLUEPRINTS = {"product"}`. `_gate()` refuses every endpoint
>   in a hidden blueprint **for everyone**, with a page saying the module is
>   switched off; `can_reach()` mirrors it so the card and every link vanish.
> - `product.view` / `product.create` / `product.delete` and the four registry
>   rows **stay exactly as they are**. On `/roles` the three checkboxes render
>   disabled and labelled *module hidden*; `docs/ACCESS_MATRIX.md` marks them
>   hidden rather than showing grants nobody can use.
> - Everything else that draws catalogue items or counts reads the **same
>   toggle**: the dashboard's product metrics, and the catalogue rows in the
>   `/purchase/create` item picker.
> - **`product.py` is not edited** — it stays fully frozen. The existing
>   product-page tests run against it with the toggle emptied by a fixture,
>   so they keep proving the module works for the day it is unhidden.
> - The demo-product seeder is **left alone** — ABOUT.md §7 gap 35 owns that
>   question and this block does not answer it.
> - Every existing quotation, proforma, tax invoice and purchase order keeps
>   its catalogue lines. They are snapshots and are **not touched**.
>
> #### 2. `quotation.py` is UNFROZEN NARROWLY, for exactly THREE functions
>
> The freeze on `quotation.py` (INTRODUCTION.md §7) is **not lifted
> generally**. It is set aside for exactly three functions, so that a new
> quotation is written from the **specification library** (`/spec`) instead of
> the product catalogue:
>
> - `_product_catalog_json()` — the embed becomes the spec library;
> - `_process_selections()` — a pick becomes a quotation line;
> - `create_quotation()` — the picker, its JavaScript, and the POST validation.
>
> `view_quotation()` keeps **only** its 29 August 2026 unfreeze and gains
> nothing here. **Every other function in `quotation.py` stays frozen**, and
> **`product.py` is not unfrozen by a single line.** If the work cannot be done
> without a fourth function in `quotation.py` or any edit to `product.py`, the
> instruction is to **stop and report**, not to widen this authorisation — an
> unfreeze that grows to fit the work is not a narrow unfreeze.
> `tests/test_nav_user_chip.py`'s freeze test is to be rewritten to hold
> exactly this set, with its previous assertion kept verbatim in a comment.
>
> What a pick maps onto, and it is the whole of the mapping:
>
> | quotation line | from the spec library |
> |---|---|
> | picker | Spec (grouped by category) → Size / variant (hidden for an unsized spec) → Leg → Qty |
> | `name` | *Supply of <title> — <variant>* or *Installation of <title> — <variant>* |
> | `part_no` | the spec `code` |
> | `hsn` | `supply_hsn` on a supply line, `install_sac` on an installation line — never both on one row |
> | `unit` | the variant's unit |
> | `price` | the variant's default supply or installation rate, **suggested and editable** |
>
> The leg defaults to **Supply + Installation** — one row per leg. A leg with
> no library rate opens with an **empty** price box, never a zero, and the
> POST refuses an empty price on a shown line; a deliberately typed `0` is
> allowed. *Use Demo Data* picks from the library.
>
> ⚠ **GST — one tax per quotation, and nothing is auto-applied.** The library
> stores a rate per leg; a quotation carries one document-level tax. The
> distinct `supply_gst_rate` / `install_gst_rate` values across the library are
> to be **counted and reported first**. The POST is **refused, naming the lines
> and the rates**, when the picked lines' library rates differ from each other
> or from the effective rate in the Tax section (CGST + SGST summed, or IGST;
> skipped for exempt and VAT). **Per-line tax on the sell chain is not in this
> pass.**
>
> ⚠ **The printed document is not touched.** An installation line prints a
> SAC under the quotation's HSN column. If the column head does not already
> read HSN/SAC, that is recorded as an ABOUT.md §7 gap, not fixed here.
>
> #### What halts the work
>
> A print golden moving; the test count dropping below its baseline in either
> configuration; a fourth `quotation.py` function or any `product.py` edit; an
> import-direction rule that would have to change; anything that would rewrite
> stored data; or the Step 0 gate failing. Anything else is a judgement call to
> be **declared**, every one of them, in the pass report.
>
> #### What this block does NOT do
>
> It does not build a product edit route (ABOUT.md §7.2), does not answer
> gap 35, does not add per-line tax to the sell chain, does not change the
> `/purchase/create` item editor beyond reading the toggle, and does not
> authorise any CC-2 item. **The gate is not lifted and this is not a
> precedent.** An override is a decision the client-facing owner takes and
> records; it is never one an agent may take, infer, or extend.

> ### ⚠ OVERRIDE — 12 September 2026, by Manas Gawde — the quotation source FOLLOWS the catalogue switch, Supply only, gap 38 closed, and the APPROVAL LADDER switched off in code
>
> **A new block, not an amendment.** The twenty-seventh block, dated
> 11 September 2026, and every block before it stand exactly as recorded and
> are **not edited** by this one. This is the twenty-eighth occasion. It
> covers four changes and only those four; anything a pass builds beyond them
> is outside this authorisation.
>
> #### 1, 2 and 3 are my own decisions
>
> **Changes 1 to 3 below are mine, taken by me as the client-facing owner.
> They are not a client request, not a CC-2 item, not chargeable under either
> quotation, and they move no bar.** The board stays at 19 of 20 BUILT ·
> 1 BLOCKED, and the denominator stays 20.
>
> **1. The quotation source follows the switch.** The spec-library picker the
> twenty-seventh block put on `/quotation/create` is **temporary**. While
> `"product"` is in `auth.HIDDEN_BLUEPRINTS` a quotation is written from the
> specification library; the moment the switch is emptied the page is the
> **product picker exactly as it stood at `1d7725a`** — the same bytes, proved
> by a golden captured from that commit's code with the date and the store
> fixed. The product path is restored in the three unfrozen functions
> (`_product_catalog_json()`, `_process_selections()`, `create_quotation()`)
> and the spec-picker code — the embed, the POST rebuild and the GST guard —
> moves into a **new leaf module**; `quotation.py` only branches on the switch,
> inside those three functions, and reads the switch through **one accessor**.
> Needing a fourth function in `quotation.py` is a stop. If an import-direction
> rule blocks the accessor, the switch moves into a new leaf with no app
> imports that `auth.py` and everything else read; new rows for a new module
> are fine, changing an existing rule is a stop. A quotation created in either
> mode views, prints and raises a PI and a TI with the switch in either state,
> and a form opened in one mode and submitted after a flip is **refused with a
> message, never saved half-and-half**.
>
> **2. Supply only.** A quotation carries **no installation leg at all** — no
> selector, no installation lines. Name, code, HSN, unit and rate come from the
> supply side only, and the GST guard compares `supply_gst_rate` only. The
> reason: this chain is quotation → proforma → tax invoice for **goods going
> out**; installation is billed through BOQ → RA. A variant with no supply rate
> opens with an empty box, as now. Every spec is offered, none filtered; the
> pass reports how many carry a blank `supply_hsn` and how many have no supply
> rate on any variant. The install-leg tests are **retargeted, not deleted**:
> Installation is not offered, and a forged install-leg POST is refused.
> ABOUT.md §7 gap 37 closes, struck through with its number kept — no new
> quotation can carry an installation line.
>
> **3. Gap 38 closes — the PO form follows the switch too.** A from-scratch
> purchase order carrying only extra lines passes `purchase._parse_lines()`,
> **always** — not only while the catalogue is hidden — because a validity rule
> that depends on a display switch makes the same PO valid or invalid depending
> on the day you look at it. A PO with no lines of either kind is still
> refused. Then `_product_options()` and the `catalog_rates` embed read the
> switch: hidden → no catalogue rows. Every caller of `_parse_lines()` and every
> reader of a PO's lines is checked to cope with zero catalogue lines. **No
> figure on an existing PO moves.** ABOUT.md §7 gap 38 closes the same way.
>
> #### 4. The approval ladder is switched OFF — in code, for a trial period
>
> **3B.05 to 3B.07 are deferred under MG/SF/2026-06 as sequencing, and the
> ladder returns after a trial period.** Measurement approval goes off with it
> **by my own decision**. **Built code stays, and no bar moves**: B6, B7 and
> C2 stay BUILT in PROGRESS.md, with one line saying the ladder is switched
> off in code.
>
> **Why a switch and not a removal.** The ladder comes back. **Code only — no
> `/settings` control**: a toggle the client can reach would let them switch
> on deferred scope. One constant beside `approval.DOCUMENTS`, shipped OFF,
> read through one accessor; the same import-direction fallback as change 1.
>
> **Scope:** every document in `approval.DOCUMENTS` — charges, RA bills, the
> merged RA, tax invoices, purchase orders, measurement sheets — and
> **everything that reads approval state**: the approve/reject routes, the B7
> print and download gates, the B8 attachment gate, `can_modify()`, the pending
> queues, the dashboard tiles, the nav, every chip and band, notifications, the
> measurement cap, and `tools/e2e_chain.py`.
>
> **While OFF:**
>
> - every approve/reject route is refused for everyone, an Owner included — a
>   signed-in user gets a page saying approvals are switched off, a stranger
>   gets the ordinary login bounce, and **nothing is written**;
> - every `*.approve` permission and registry row is **kept**; on `/roles` the
>   boxes render disabled and labelled *switched off*, the grants frozen both
>   ways (the `_merge_hidden_grants` pattern), and `docs/ACCESS_MATRIX.md`
>   marks them;
> - no approval queue, tile, nav link, chip, band or notification renders;
> - a PENDING record, a grandfathered one and anything raised while OFF is
>   **not gated** — print, download and attachments open; edit and delete
>   follow the document's own status rules as they stood before B6/B7, and
>   3A.06's draft-only RA edit still holds;
> - the DRAFT overprint and a CANCELLED bill print again, as before B7;
> - **a decision already taken is never overturned**: a record already
>   APPROVED or REJECTED behaves exactly as today, and nothing can reach either
>   state while OFF;
> - **stored approval data is never rewritten** — no migration, no backfill,
>   no state change on any existing record;
> - `tools/e2e_chain.py` skips the ladder steps and says so instead of failing
>   halfway. It is not run in this pass.
>
> **The measurement cap — the trap in this change.** `ra.overclaims()` caps
> the installation leg at `MS.approved_qty_by_line()`. While OFF that figure
> counts **every saved sheet** that is not cancelled, deleted or already
> rejected, and **the cap must still bind**. `ra.py`'s `{}`-means-grandfather
> path must never fire just because nothing is approved: a project with saved
> sheets must never read as *predates measurement*. The branch goes on
> measurement's side; if `ra.py` has to change, only the call site changes,
> never the grandfather rule itself. `_c1_refusal()` is satisfied by a saved
> sheet wherever it now needs an approved one, and with no sheet it still
> refuses. Every other reader of approved measurement quantity follows the
> same rule.
>
> **When the switch goes back ON.** Every document created while OFF carries a
> field **written at create** saying so — written, never inferred from absence
> (the `pre_approval_system` / `grid_model` rule) — set wherever the initial
> approval state is set today. With the switch ON such a record is never
> gated or queued and shows a read-only *raised while approvals were off*
> mark; a record raised while ON gets the normal ladder. Records already
> PENDING before the switch went off carry **no** mark, so they return to
> pending when it comes back on — they are not stamped, because that would
> rewrite stored data, and the pass lists them. The pre-approval grandfather
> pin keeps its assertion; raised-while-off is its own named set, with a test
> proving it only grows while OFF.
>
> **Tests.** The existing approval, B7-gate, B8-gate and measurement-cap tests
> run with the ladder ON through a fixture, **not rewritten into OFF checks** —
> they keep proving the ladder for the day it returns. New OFF tests: every
> approve/reject route refused for all seven roles on both verbs with nothing
> written; no queue, tile or chip; pending and raised-while-off records print
> and download; approved and rejected unchanged; draft and cancelled RA bills
> print with their overprints; `/roles` `*.approve` disabled and frozen; an
> installation claim above the saved sheet's quantity refused; C1 still
> refusing with no sheet. New ON tests: a raised-while-off record is not gated
> and shows its mark; a record raised while ON is gated. The cap, the `{}` path
> and the stamp are mutation-proved. If change 4 hits a stop, changes 1 to 3
> stay committed, only change 4's uncommitted work is discarded, and the pass
> reports.
>
> #### What halts the work
>
> A print golden moving; the OFF-state quotation golden not matching; the test
> count dropping below its Step 0 baseline in either configuration; a fourth
> `quotation.py` function or any `product.py` edit; an existing
> import-direction rule that would have to change; anything that would rewrite
> stored data; a figure on an existing PO moving; `ra.py`'s grandfather rule
> having to change; or the Step 0 gate failing. Anything else is a judgement
> call to be **declared**, every one of them, in the pass report.
>
> #### What this block does NOT do
>
> It does not un-hide the catalogue, does not build a product edit route
> (ABOUT.md §7.2), does not answer gap 35, does not add per-line tax to the
> sell chain, does not add a `/settings` control for either switch, does not
> delete a line of the ladder, and does not authorise any CC-2 item. **The gate
> is not lifted and this is not a precedent.** An override is a decision the
> client-facing owner takes and records; it is never one an agent may take,
> infer, or extend.

> ### ⚠ OVERRIDE — 14 September 2026, by Manas Gawde — the two PO repeaters go on the upstream forms, and a recorded deviation is withdrawn
>
> **A new block, not an amendment.** The twenty-eighth block, dated
> 12 September 2026, and every block before it stand exactly as recorded and
> are **not edited** by this one. This is the twenty-ninth occasion. It covers
> two decisions and two defects, and nothing else — the second decision was
> taken later the same day, against the first order raised through the form
> this block put the repeater on, and is recorded in the block it belongs to
> rather than as a thirtieth.
>
> #### The first decision is mine, and it withdraws a deviation taken twice
>
> The 28 August block authorised A3 and the 29 August block authorised the
> extra free-text PO lines; the passes that built them kept **both** repeaters
> off `/purchase/from-boq/<boq_id>` and `/purchase/from-draft/<draft_id>`,
> recorded as a deliberate deviation in ABOUT.md §5 `/purchase` and
> PROGRESS.md §4a: *picker flows over a schedule; a free-text surface on a
> picker is a second design; a part on no schedule, or a charge, is added
> afterwards on `/purchase/edit/<id>`.*
>
> **I reject that reasoning.** Raising a real order from a draft on
> 14 September 2026, the form that goes to the vendor offered neither the
> extra parts nor the additional charges, while the reprice form beside it
> offered both. An order is written once; sending it to a vendor and then
> reopening it to add the loading charge is exactly the re-entry the route
> exists to avoid. **Both repeaters go on both upstream forms**, through the
> same section helpers and the same parsers `/purchase/create` uses, the lists
> entering the arithmetic through `_totals_of()` and nowhere else. The
> schedule-line rule does not move: `/from-boq` still refuses nothing ticked,
> `/from-draft` still refuses a draft with no lines, and an order of extra
> parts alone belongs on `/purchase/create` (gap 38).
>
> **Two defects.** `/purchase/edit/<id>`'s Amount column never filled — its
> `recalc()` was an empty stub, a second copy of the create form's script
> with the arithmetic left out. The JavaScript the repeater needs becomes one
> helper drawn by every form, and the reprice form's item rows go live with
> it. And the printed order flagged every extra part **`[add HSN]`, printed
> to the vendor**, while no form offered an HSN box for an extra part — the
> chip was asking for a figure nobody could supply. The repeater gains an
> optional HSN box; `po_parts.py` seeds none, because an HSN is statutory
> data and an invented one is worse than a chip. Both are defect fixes
> against delivered work, under §0's own exemption. **The PO print golden
> moves for the box — +66 bytes, `head` only, all stylesheet, measured** —
> which this block authorises; no figure on the sheet moves.
>
> #### The second decision is mine, and it narrows a rule taken as the safe direction
>
> The 29 August block's third pass recorded that `rate_is_assumed` — the
> amber *"placeholder · not quoted"* chip on an extra part — marks any rate
> **equal** to the seeded placeholder, however it got into the box, on the
> reasoning that a figure typed from memory is invented just as surely as one
> the server filled, and that over-warning on screen is the safe direction.
> The first order I raised on 14 September 2026 carried `150mm flange` at
> ₹1,350 and `16 sq mm wire` at ₹175 — figures I entered — and both were
> chipped as placeholders nobody had quoted.
>
> **I reject that rule. If I have entered a price, it is not a placeholder.**
> The mark is narrowed to the one thing that is a fact rather than a
> coincidence: the rate box was left blank and the server filled it. A figure
> in the box on submit is the operator's price, the seeded figure included.
> It is still derived on the server from the posted box and still trusts no
> hidden field. Two consequences follow, and both are built with it rather
> than left for later: the form **offers** the seed as ghost text and never
> writes it into the box, or the mark could never be set with JavaScript
> running; and a stored placeholder line reopens on the reprice form with a
> blank box, or saving the order again would quietly turn every placeholder
> on it into a price. **Records already carrying the flag are not rewritten**;
> reopening one and typing the figure clears it.
>
> #### What this is not
>
> Not a CC-2 item, not chargeable under either quotation, no bar moves, no
> permission or route is added, no stored record is rewritten, and no print
> golden moves other than the one named above — the second decision moves
> none: the chip is screen-only and its markup did not change. It does not put the repeaters on the **draft** PO
> (`/po/create`), which is a rate-less request for quotation with its own
> record shape — that is a separate question, not taken here. **The gate is
> not lifted and this is not a precedent.** An override is a decision the
> client-facing owner takes and records; it is never one an agent may take,
> infer, or extend.

> ### ⚠ OVERRIDE — 23 September 2026, by Manas Gawde — universal delete, Owner-only, with a THIRD narrow unfreeze of `quotation.py`
>
> **A new block, not an amendment.** The twenty-ninth block, dated
> 14 September 2026, and every block before it stand exactly as recorded and
> are **not edited** by this one. This is the thirtieth occasion. It covers
> the decisions below and nothing else; anything a pass builds beyond them is
> outside this authorisation.
>
> #### This is my own decision
>
> **It is not a client request, not a CC-2 item, and not chargeable under
> either quotation.** It moves no Phase 3 bar: the board and its denominator
> are unchanged, and no CC-2 item changes state. It is a capability the
> application was missing — twelve of nineteen document types could be
> deleted and seven could not, with no consistent account of what a deletion
> destroyed downstream.
>
> **1. Every document type becomes deletable, and deletion becomes
> Owner-only.** `auth.OWNER_ONLY` is a second gate checked **on top of** the
> per-route permission, not instead of it, so an Owner cannot loosen it by
> granting a `*.delete` permission to another role at `/roles/edit/<id>`. That
> is deliberate and it is the point: destroying a document is not a checkbox.
>
> **2. A deletion states what it destroys before it does it.** `cascade.py`
> holds one registry of which collection references which, and every
> confirmation page prints the transitive closure — counted, by type — before
> the button. A route that destroys something the page did not name is a
> defect.
>
> **3. A Tax Invoice is NEVER deleted, and that is a hard stop, not a
> default.** A GST invoice number has to run consecutively; deleting one
> leaves an unaccounted gap in a statutory series and no later document can
> explain it. So there is no `/invoice/delete` and there is to be no
> `invoice.delete` permission. An invoice is withdrawn by **cancelling** it —
> the number stays spent, the record stays readable, and the sheet prints over
> a CANCELLED overprint. `cascade.py` enforces the same rule from the other
> side: reaching an invoice anywhere in a closure refuses the **whole**
> operation rather than cascading partially past it.
>
> #### ⚠ A THIRD NARROW UNFREEZE OF `quotation.py`, and what it does not license
>
> **`quotation.py` is unfrozen for exactly ONE new function —
> `delete_quotation()` — and no other.** INTRODUCTION.md §7 freezes that file
> against refactor and feature work and **that freeze still stands**; this is a
> fourth named carve-out on the terms the first three were taken on
> (`9d060ee`, 29 August 2026, and 11–12 September 2026), not the freeze being
> lifted.
>
> **What it permits:** adding `delete_quotation()`, and adding the one line
> inside `view_quotation()` that draws its button — `view_quotation()` is
> already unfrozen under the 29 August block, and this block does not widen
> that span.
>
> **What it does not permit:** touching any other function in that file,
> tidying anything, renaming anything, or porting a pattern across from
> elsewhere. `tests/test_nav_user_chip.py` holds the diff since `eff0034` to
> the named functions, and `UNFROZEN_QUOTATION_FUNCTIONS` gains **one** name.
> A sixth name needs a sixth block naming it.
>
> **`product.py` is NOT unfrozen and has never been.** The product catalogue
> is hidden from everybody (`auth.HIDDEN_BLUEPRINTS`), and `/product/delete`
> already existed before this pass; it gains the Owner-only gate through
> `auth.py` and `product.py` is **not edited**, the same way the hide was
> built.
>
> #### What this does not change
>
> **Master/reference data is out of scope for the cascade.** Address,
> Employee, Project, Spec and Product are pointed *at* by documents rather
> than produced from them. Their existing block-if-referenced guards stay
> exactly where they are; deleting a Project must never cascade into deleting
> every BOQ raised under it.
>
> **The measurement cap and the approval ladder are untouched.** The ladder is
> still off in code (12 September block); `approval.can_modify()` is still
> what gates deleting an approvable document, and is still read through
> `approval.ladder_on()` and nothing else.
>
> **The rule above is not weakened by this block.** An override is a decision
> the client-facing owner takes and records; it is never one an agent may
> take, infer, or extend. This block records a decision I took on
> 23 September 2026 and authorises nothing beyond what it names.


> ### ⚠ OVERRIDE — 25 September 2026, by Manas Gawde — GO-LIVE HARDENING: demo data off by default, settable starting numbers, and the suite cut loose from `.env`
>
> **A new block, not an amendment.** The thirtieth block, dated
> 23 September 2026, and every block before it stand exactly as recorded and
> are **not edited** by this one. This is the thirty-first occasion. It covers
> the three items below and nothing else; anything a pass builds beyond them is
> outside this authorisation.
>
> #### This is my own decision, and it is the pre-handover pass
>
> **It is not a client request, not a CC-2 item, and not chargeable under
> either quotation.** It moves no Phase 3 bar: the board and its denominator
> are unchanged, and no CC-2 item changes state. The client's production box
> will be deployed from whatever this pass pushes, and these are the three
> things that are wrong on a client's server and right on a demo one.
>
> **A. Demo data is OFF by default** — ABOUT.md §7 gap 35. A brand new install
> fills itself with 84 records nobody typed, including another company's
> ₹91.9 lakh BOQ and an address book of real company names carrying invented
> GSTINs, and deleting them does not outlive a restart. A new environment
> variable `SAMRUDDHI_DEMO_DATA` gates the four **demo** seeders.
> **The default is OFF**, because the failure that matters is a client box
> nobody remembered to configure, so the safe side is the side that grows no
> data. The **genuine defaults** — the spec library the quotation picker reads,
> the charge heads, the measurement grid columns — are not gated and are seeded
> exactly as today. `tests/conftest.py` forces the flag ON, so the goldens and
> the existing suite do not move.
>
> **B. Every statutory series gets a settable starting FLOOR** — ABOUT.md §7
> gap 36. Eight of the ten series restart at `0001` on a go-live, beside
> whatever the client's paper book is already running. The floors live in
> **their own settings record**, following the draft-PO and delivery-challan
> pattern, so the nav's amber dot never counts a blank floor as a missing
> statutory detail. The rule is
> **next = max(existing max in the current scope + 1, floor)** — a floor only
> ever moves a series forward, and the POST refuses one at or below the current
> max and names that max. **An FY-reset series stores its floor WITH the
> financial year it applies to**: a floor set for 26-27 is ignored in 27-28, the
> April reset to `0001` under Rule 46(b) still happens, and a floor can
> therefore never repeat a number across years. **A blank floor is today's
> behaviour, byte-identical.**
>
> #### ⚠ `quotation.py` IS NOT UNFROZEN, AND THE QUOTATION SERIES GETS NO CONTROL
>
> **There is no fifth carve-out here.** INTRODUCTION.md §7's freeze stands
> whole, and the four named carve-outs (`9d060ee`, 11–12 September, and
> `delete_quotation()` on 23 September) are not widened by a character.
> `quotation._next_ref()` keeps its `len()+1` and gets no floor. A quotation
> number is **not a statutory serial** — Rule 46(b) governs a tax invoice, and
> a quotation is an offer — so nothing about the client's paper book depends on
> it. `product.py` is **NOT unfrozen** either and is **not edited**: the demo
> product seeder is disarmed from outside, the same way the catalogue was
> hidden on 11 September.
>
> #### ⚠ THE GAP 32 COLLISION FIX IS **NOT** NEEDED, AND IT WAS MEASURED RATHER THAN ASSUMED
>
> **I authorised a defect fix in advance if item B's measurement showed one was
> needed. It did not, so none was made, and recording that is the point.**
> Three counters mint a tax-invoice number in this application and they were
> measured against each other on an empty store: `invoice.py` mints
> `SF/TI/26-27/0001`, `ra.py` mints `SF/RI/…` and `merged_ra.py` mints
> `SF/MI/…`. The series segment is present in **every** minted string —
> `pipeline.fy_ref()` drops the company prefix when Rule 46(b)'s 16 characters
> would be exceeded and **never** the series — so no two of the three can ever
> produce the same number. Measured across 205 ordinals, both branches of the
> cap, and every cross-year pair: **zero collisions.**
>
> **So the three series are NOT unified, `ra.py` still may not import
> `invoice.py`, and no import-direction row is added.** Unifying them would
> have been a large change to statutory numbering justified by an assumption
> that turned out to be false.
>
> ⚠ **Gap 32 stays OPEN and is not closed by this block.** What it actually
> reports is a **typed** `SF/TI/26-27/0007` on one live RA bill, which is
> outside every minter by design — the field stays typeable so an operator can
> transcribe a serial from the client's own book. The record is **not touched**;
> correcting live commercial data is my decision and I have not taken it. The
> floor built under item B is the clean tool for it the day I do: a `TI` floor
> of `8` makes `invoice.py` incapable of ever minting `0007`, without
> validating anybody's typing or guessing at their numbering. Gap 15's rule
> still stands — do not encode a guess about somebody's statutory numbering.
>
> **C. The test suite is cut loose from the checkout's `.env`.** Running the
> suite on the production box picks up the repo-root `.env` through `db.py`'s
> `load_dotenv()` and fails, which makes the one check an operator would run
> after a deploy useless exactly where it is most wanted. Measured before the
> fix, against a production-shaped `.env`: **two failures**, and they have two
> different causes — one in-process, one in a subprocess that reads `.env` for
> itself. Both are fixed in the test harness. **No application behaviour
> changes**, and `.env` must still reach the running app exactly as it does
> today.
>
> #### What this does not change
>
> **Nothing already in a live database is deleted, converted or rewritten.**
> The flag stops the seeders **seeding**; it removes nothing. A box that has
> already booted once with demo data on still holds those records, and getting
> rid of them is the go-live step in DEPLOY.md §6 — which now, for the first
> time, stays done across a restart. The specimen identity already saved into
> `STORE["settings"]["company"]` on this machine is **not** cleared by turning
> the flag off.
>
> **The minters stay unguarded scan-max-then-plus-one.** `--threads 1` and
> `--workers 1` remain load-bearing (DEPLOY.md §8.2), the floor does not add a
> lock, and it does not pretend to. It is said next to the new code.
>
> **The approval ladder and the measurement cap are untouched.** The ladder is
> still off in code (12 September block); the measurement cap still binds on a
> saved sheet; `ra.py`'s grandfather rule is not touched.
>
> **The rule above is not weakened by this block.** An override is a decision
> the client-facing owner takes and records; it is never one an agent may take,
> infer, or extend. This block records a decision I took on 25 September 2026
> and authorises nothing beyond what it names.

> ### ⚠ OVERRIDE — 26 September 2026, by Manas Gawde — PROFILE PHOTOS
>
> **A new block, not an amendment.** The thirty-first block and every block
> before it stand exactly as recorded. This is the thirty-second occasion. It
> covers the one item below and nothing else.
>
> **A client request made after go-live, and chargeable.** On 26 September
> 2026 Samruddhi asked for users to be able to set their own profile picture.
> It is not in MG/SF/2026-06 or CC-2; it is new scope, built on my decision
> the same day and to be priced separately. It moves no Phase 3 bar.
>
> **What was built:** a user uploads or removes their own photo at `/account`;
> an **Owner** (and only an Owner) sets or clears anybody's from
> `/users/edit/<id>`. The photo is re-encoded by Pillow to a 192 px JPEG with
> no metadata and stored on the user record as a data URI — ABOUT.md §3,
> *User*. No endpoint, permission or role changed, so `docs/ACCESS_MATRIX.md`
> is unchanged. **Pillow becomes a runtime dependency** (`requirements.txt`).
>
> **Also in this push, not app code:** `deploy/landing/index.html`, the public
> page nginx serves at `/` to signed-out visitors (DEPLOY.md). It replaces a
> page that described internal document procedures; it carries public company
> information only, and no client-supplied figures until the client confirms
> them. The landing page is also new, chargeable scope.


> ### ⚠ OVERRIDE — 27 September 2026, by Manas Gawde — THE USERNAME RENAME, AND THE PHOTO UPLOAD ROW
>
> **A new block, not an amendment.** The thirty-second block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **thirty-third** occasion. It covers the two items
> below and nothing else.
>
> **Two client requests made after go-live.** Both came out of the first week of
> the client actually using the system, and both are built on my decision, the
> same day.
>
> **⚠ Commercial status: TO BE DECIDED BY MANAS.** Neither item is called
> chargeable and neither is called free here, and that is deliberate rather than
> an omission. §0's no-charge exemption covers defect and reachability fixes
> against scope already sold under MG/SF/2026-01; item 1 is plainly not one, and
> item 3 arguably is. The decision is the client-facing owner's, it has not been
> taken yet, and an agent may not take it, infer it or extend a previous block's
> answer onto it. Until it is taken, this line is the record that it is open.
>
> #### Item 1 — an Owner renames a login, from the UI
>
> **What prompted it.** On **26 September 2026** every production login was
> renamed from a personal name to a role address at the company domain —
> `accounts@`, `hr@`, `sales@`, `purchase@` — with a **one-off script run on
> the server**, because the application could not do it. A job that needs a
> developer with shell access every time somebody changes desk is a job that
> will be done wrong or not at all.
>
> **What was built.** A **Username** field on `/users/edit/<id>`, **Owner only**:
> not drawn for a Director, and refused for a Director who posts one anyway. An
> Owner may rename anybody, **including themselves**, and stays signed in. A new
> username must be a company address ending `@samruddhifirepvtltd.in`, is stored
> in lower case, and is unique case-insensitively across **all** users —
> deactivated ones included, because users here are never deleted. Existing
> non-email logins are **grandfathered** and keep working as they are. Every
> rename appends to `username_history` on the record, and an Owner reads it back
> as *Previous logins* on the same page.
>
> **⚠ A login somebody else has used before cannot be given to anybody else,
> ever.** Old usernames sit as plain text on purchase orders, approval rungs and
> logs. Hand a freed name to a different person and every one of those quietly
> starts naming the wrong person. A user may take back their own.
>
> **What did NOT change**, and it is the reason this is a small item rather than
> a large one: **no endpoint, no permission, no role and no route
> classification.** `docs/ACCESS_MATRIX.md` was regenerated and is
> byte-identical. The session has always held a user **id** and never a
> username, and every stored reference to who did something is an id as well, so
> nothing had to be migrated, repointed or rewritten. ABOUT.md §3 (*User*) and
> §5 (`/users`).
>
> #### Item 3 — the photo file box and its Upload button, on one row
>
> Reported after the 26 September profile-photo release: the two controls looked
> unrelated. Measured in Chrome, the file box is 253 px wide while its own
> caption draws 176 px of it, so the button began 85 px past anything visible.
> **Layout only** — no route, no validation, no stored value and no behaviour
> moved, and no golden of any kind moved.
>
> **Item 2 of that day's work is not a client item and is not listed here.** Two
> tests could only pass on the machine they were written on — one took the real
> single-worker lock that live gunicorn holds on the production box — which made
> `python -m pytest` useless as a post-deploy check on the server. That is
> engineering hygiene against our own tooling, it is on nobody's change list,
> and it is recorded in PROGRESS.md and in its own commit rather than here.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ OVERRIDE — 29 September 2026, by Manas Gawde — IMPORT BOQ FROM EXCEL v1
>
> **A new block, not an amendment.** The thirty-third block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **thirty-fourth** occasion. It covers the one item
> below and nothing else.
>
> **Manas Gawde authorised this build on 29 September 2026 as NEW CHARGEABLE
> SCOPE, outside MG/SF/2026-06.** It is not in MG/SF/2026-06, not in CC-2 and
> not in any signed quotation; it is to be priced separately. It moves no
> Phase 3 bar and changes no CC-2 item's state.
>
> **What was asked for.** The operator uploads their own Excel BOQ, in whatever
> layout it is in, confirms which column is which on a preview screen, and the
> Create BOQ form opens with every line filled in.
>
> **Decisions taken — mine, in the brief, not the agent's:**
>
> 1. **The client's own files.** Any layout, .xlsx or .xls; no template of ours
>    is imposed on them.
> 2. **A single rate is the SELLING rate, with the base rate left blank.** Where
>    a sheet gives one rate per track it is the unit rate the client is billed
>    at, and the base rate — their cost — is left for them to fill in later.
>    Copying the selling rate into it would make planned margin read as zero.
>    Where a sheet carries base rate + escalation % columns, both import as they
>    stand.
> 3. **Prefill, not auto-save.** Nothing is saved until the operator presses
>    Create BOQ on the ordinary form, with the ordinary checks.
> 4. **Total quantity only.** Floor / area split columns and take-off tabs are
>    not read in v1.
>
> **What was built:** `/boq/import` — upload, preview, prefilled form. What the
> reader could not take as a number ("R.O.", "NA", `9.3+1.5+6`, an Excel
> error, a formula with no saved value) is **flagged and left blank, never
> guessed and never turned into 0**; a rate column that does not say whether it
> is Supply or Installation is left for the operator to choose. The judgement
> calls the build made beyond these four decisions are listed in ABOUT.md §5
> `/boq/import` and in the report of the pass, and are the agent's, not mine.
>
> **Also recorded here because it is a limit the client will meet:** a blank
> quantity is still saved as 0 by the unchanged save path (ABOUT.md §7 **gap
> 42**, OPEN). The form refuses to submit while an imported quantity is blank;
> the server does not. Closing it is a decision about what a blank means on
> every BOQ, not only an imported one.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ OVERRIDE — 29 September 2026, by Manas Gawde — GSTIN AUTO-FILL ON THE ADDRESS BOOK
>
> **A new block, not an amendment.** The thirty-fourth block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **thirty-fifth** occasion. It covers the one item
> below and nothing else.
>
> **Manas Gawde authorised this build on 29 September 2026**, in a written
> brief. ⚠ **Its commercial status was NOT stated** — whether it is chargeable,
> and whether it sits inside or outside MG/SF/2026-06 — **and it is not decided
> here**; that is his to record. It moves no Phase 3 bar and changes no CC-2
> item's state.
>
> **What was asked for.** Address book → Add (and Edit) → the user types a
> GSTIN → the details fill themselves, and the user never leaves this site: the
> GST portal's CAPTCHA is shown inside our form and typed by the human.
>
> **Decisions taken — his, in the brief, not the agent's:**
>
> 1. **A human types every CAPTCHA.** Nothing in the application or the build
>    reads, OCRs or solves one; no solving service, no "human-like" patterns.
> 2. **Fill, never save.** The user reviews and presses Save; a referenced
>    address still goes through the edit log as before.
> 3. **A project site gets its name and State only** — never its address lines.
> 4. **A GSTIN that is not Active** shows a red banner, and Save needs "I
>    understand this GSTIN is <status>" ticked.
> 5. **One attempt, five seconds, no retries** on every outbound call; ten
>    lookups a minute per user; a 30-day cache that fills with no CAPTCHA.
> 6. **A fallback to gstinapi.in only if `GST_API_KEY` is set**; otherwise
>    "Auto-fill unavailable, enter manually." Manual entry always works.
> 7. **A blank GSTIN stays allowed**; the check character is enforced on save.
>
> **What was built:** four routes on `/address` (a CAPTCHA and a lookup for
> each form), the leaf `gst_lookup.py`, a `gst_cache` collection and two keys on
> the address record. The live flow was proved from Manas's laptop the same day
> with two CAPTCHAs he typed (`docs/GST_PORTAL.md`). The judgement calls the
> build made beyond these seven decisions are listed in ABOUT.md §5 `/address`
> and in `GST_AUTOFILL_REPORT.md`, and are the agent's, not his — the largest
> being that the check character binds a NEW or CHANGED GSTIN only, because
> five of the nine live addresses carry one that fails it.
>
> **Recorded here because it is a limit the client may meet:** whether the
> production server can reach the GST portal at all is UNPROVEN (ABOUT.md §7
> **gap 43**, OPEN). Until the one-line check in `docs/GST_PORTAL.md` §6 has run
> on that server, the feature may do nothing there but say "enter manually".
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ REPAIR PASS — 30 September 2026, by Manas Gawde — COPY LABELS, THE JOINT SHEET'S PRINT LAYOUT, AND A TYPABLE SIGN-OFF
>
> **A new block, not an amendment.** The thirty-fifth block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **thirty-sixth** occasion. It covers the three items
> below and nothing else. They are classified separately because they are not
> the same kind of work, and the classification of one says nothing about the
> other two.
>
> #### Item A — copy labels on the Delivery Challan, the Tax Invoice and every RA tax invoice
>
> **What was asked for.** Each printed copy of these documents carries its
> statutory copy label — *ORIGINAL FOR CONSIGNEE / DUPLICATE FOR TRANSPORTER /
> TRIPLICATE FOR CONSIGNER* on a delivery challan (GST Rule 55), *ORIGINAL FOR
> RECIPIENT / DUPLICATE FOR TRANSPORTER / TRIPLICATE FOR SUPPLIER* on a tax
> invoice (Rule 48), and the tax-invoice set on every sheet headed TAX INVOICE
> that `ra.py` and the merged-RA module print. One Ctrl+P prints the full set.
>
> **Classified as a REGRESSION REPAIR, on Manas's report** that copy labels
> existed on these documents before and were lost in an earlier pass. That is
> the classification this block records, and it is his. **The history search
> this pass runs is what confirms or corrects the report**; its finding goes in
> the pass report and ABOUT.md, and it does not re-open this block — if the
> labels turn out never to have existed, that is recorded there, not by editing
> this.
>
> **Presentation only.** A copy label is never stored on any record, and every
> copy renders from the same stored rows; the snapshot rule is untouched.
>
> #### Item B — the joint measurement sheet's printed layout overflows its page
>
> **What was reported.** On production (sheet `SF/MS/26-27/0001`, RIL
> Jamnagar) the letterhead, the header block, the grid and the right-hand
> sign-off party all run past the right edge of the page frame, the logo is
> clipped, and a column head such as *100 NB (M)* wraps to three lines.
>
> **Classified as a DEFECT REPAIR.** The joint sheet was built and shipped on
> 6 September 2026 (the twenty-third block); a sheet that does not fit its own
> page is that work not yet finished, not new scope. No layout decision in the
> twenty-third block is revisited: the columns, the header rows, the TOTAL row
> and the two-party sign-off stay what they are, and only the page geometry
> moves.
>
> #### Item C — the joint sheet's sign-off block becomes typable, and is saved
>
> **Decided by Manas Gawde on 30 September 2026.** The two parties' Name,
> Designation and Date, and the counterparty's company name, are typed on the
> form, stored on the sheet and printed on every reprint. The signature stays a
> blank ruled cell for wet ink. A sheet saved before this change prints exactly
> as it does today.
>
> **Small new scope.** ⚠ **Its commercial status is NOT recorded here** — it is
> neither called chargeable nor called free, and that is deliberate. It is
> Manas's call, it has not been taken in this block, and an agent may not take
> it, infer it, or extend another item's classification onto it.
>
> **None of the three moves a Phase 3 bar or changes a CC-2 item's state.** C2
> was BUILT before this pass and is BUILT after it. The installation ceiling
> (`ra.overclaims()` reading the measured quantity by `items[].line_id`) is not
> touched by any of the three.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 30 September 2026, by Manas Gawde — BOQ IMPORT: THE SHEET'S OWN STRUCTURE, ITS TOTALS, AND A GUIDED FIX
>
> **A new block, not an amendment.** The thirty-sixth block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **thirty-seventh** occasion. It covers the one item
> below and nothing else. It extends G1 (the thirty-fourth block) and does not
> re-open that block.
>
> **What was asked for, in a written brief.** The importer flagged 79 cells on
> a real client sheet (the Jamnagar hydrant BOQ), most of which the sheet's own
> structure answers; it also missed real problems and let amounts go without a
> word. Fix the parsing, then make the prefilled Create BOQ form lead the user
> to each field that genuinely needs input.
>
> **Decisions taken — his, in the brief and in his answers the same day, not
> the agent's:**
>
> 1. **Item numbers from the structure**: a row the sheet did not number under
>    a numbered one is spec text (unpriced) or a sub-item `<parent>.a` (priced);
>    a sub-heading needs no number; the sheet's own `a)` labels are kept.
> 2. **An amount alone** is a subtotal, section total, grand total or combined
>    total by arithmetic (a check, never a line), else a **lump sum** — 1 LS,
>    flagged for review. **A zero amount is no amount**; a ₹0 lump sum is never
>    imported.
> 3. **Blocking flags**: no quantity; an amount or a quantity with no rate;
>    quantity × rate more than ₹1 off the sheet's amount.
> 4. **The heading**: the first heading row wins; a repeated heading is skipped.
> 5. **An Amount column** with no track of its own takes the track of the rate
>    column to its left, shown in the preview and changeable there.
> 6. **Block in the browser only.** What the server accepts is unchanged, and
>    ABOUT.md §7 **gap 42 stays open** for its own decision.
> 7. **The suggested child item number** on Create BOQ follows `.a / .b`.
>
> **What was built:** the structure, the totals and the flags in
> `sheetimport.py`; a grouped preview summary; on `/boq/create`, ringed fields,
> an "auto" and an "LS · review" chip, a sticky *N fields need you* bar with
> Prev / Next, and marks computed on the server so a refused save keeps them —
> for every BOQ, not only an imported one. On the client's sheet: **79 flags
> before, 11 after**, each a line with a quantity and no rate. The judgement
> calls beyond these seven decisions are listed in ABOUT.md §5 `/boq/import`
> and in the report of the pass, and are the agent's, not his.
>
> ⚠ **Its commercial status is NOT recorded here.** Part of it repairs v1
> behaviour (a repeated heading dropped section A of the Sify sheet; amounts
> went unreported) and part of it is new; how any of it is charged is Manas's
> call, and an agent may not take it, infer it, or extend G1's classification
> onto it. It moves no Phase 3 bar and changes no CC-2 item's state.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 30 September 2026, later, by Manas Gawde — BOQ IMPORT: WHAT A CHILD LINE BELONGS TO, "NOT PRICED", UNITS, PLACEHOLDERS
>
> **A new block, not an amendment.** The thirty-seventh block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **thirty-eighth** occasion. It covers the four items
> below and nothing else. It extends G4 (the thirty-seventh block) and does not
> re-open that block, which covers its own item and nothing else.
>
> **What was asked for, in a written brief** — four problems found by testing
> the G4 import on a real client sheet (the Jamnagar BOQ):
>
> 1. **A child line shows only its own text** ("2Kg", "Under item 3") and item
>    numbers restart per section, so the user cannot tell what is being priced.
>    Decided: the parent of a line is the line in the **same section** whose
>    item number is its *Under item*, the **nearest above** on a repeated
>    number, and a missing one is a **soft** amber strip; every child card
>    carries its parent (a strip above Description with the Make, the
>    collapsed header, the sticky bar, the flag banner), live. **Every reader
>    of the relation is audited and made to follow the same rule**; the print
>    goldens must not move.
> 2. **The sheet leaves lines unpriced on purpose** and its totals add up
>    without them. Decided: **any typed number, 0 included, answers a rate
>    flag**; a **Not priced (₹0)** button; a grey *not priced* chip; *All
>    answered · N not priced*; a soft amber note on `/boq/view`. What a 0-rate
>    line prints as is **not** changed.
> 3. **The sheet has no Unit column.** Decided: a soft amber outline on a blank
>    imported unit, **outside** the *needs you* count, a separate note in the
>    bar, a *Unit for all N sizes* box that fills blanks only, and one line on
>    the preview. No normalising and no inferring.
> 4. **Grey example placeholders read as filled values.** Decided: neutral
>    words on an imported line; *type rate* on a flagged box; the typed form
>    unchanged.
>
> **Server-side validation stays the authority and was not loosened** — the
> save always accepted a 0 rate; the importer's flag detection is unchanged;
> ABOUT.md §7 **gap 42 stays open** for its own decision.
>
> ⚠ **Its commercial status is NOT recorded here.** Part of it repairs G4 as
> built (a flagged BOQ that could not be saved as the client quoted it; a
> resolver audit) and part of it is new; how any of it is charged is Manas's
> call, and an agent may not take it, infer it, or extend G1's or G4's
> classification onto it. It moves no Phase 3 bar and changes no CC-2 item's
> state.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 1 October 2026, by Manas Gawde — BOQ IMPORT: COST SHEETS, RATE-ONLY LINES, GROUP LABELS, BELOW THE GRAND TOTAL
>
> **A new block, not an amendment.** The thirty-eighth block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **thirty-ninth** occasion. It covers the items below
> and nothing else. It extends G4 (the thirty-seventh and thirty-eighth
> blocks) and does not re-open either.
>
> **What was asked for, in a written brief** — a client sheet (Iron Mountain,
> for Sterling & Wilson) that breaks the importer in ways the Jamnagar sheet
> did not. Each fix is a general rule, not a special case for one file:
>
> 1. **Item numbers are float artefacts** (`5.199999999999999`). Decided: round
>    to the decimals of a fixed number format, otherwise to at most 2, then
>    strip trailing zeros; a text item stays as it is.
> 2. **"RO" (rate only) in the quantity.** Decided: "RO", "R.O.", "R/O" or
>    "RATE ONLY" is quantity 0 with the rates kept, a grey *rate only* chip and
>    a remark; not a blocking flag by itself. With no rate on either track it
>    gets the existing blocking rate flag, worded *rate-only line with no rate*,
>    so *Not priced* answers it. The preview counts them.
> 3. **Pressure-class labels inside an item** ("PN-25", "PN-16"). Decided: two
>    or more unnumbered, unpriced rows under one parent, each immediately
>    followed by a child, are group labels, put in front of the children's
>    descriptions ("PN-25 · DN 250") and never appended to the parent's text;
>    one such row, or rows not each followed by a child, stay spec text.
> 4. **Rows below the grand total** (a 20% add-on, a running total, a
>    declarations block). Decided: once the grand total is recognised by its
>    label and its sums, no later row becomes a line; each is listed with its
>    row number under *other notes from the reader*. Rows above are unchanged.
> 5. **A number in the Make column** is ignored and listed under other notes.
> 6. **The sheet's rates are Samruddhi's OWN COST, not selling rates.**
>    Decided: the preview asks *Rates on this sheet are: Selling rates / Our
>    cost* — selling by default, *our cost* pre-selected when the heading says
>    "cost", "own cost", "buy" or "purchase", with the words shown, changeable
>    either way. *Our cost* needs a Markup % (≥ 0; a warning at 0): each sheet
>    rate goes into the BASE rate on its own track, the markup becomes the
>    ESCALATION %, and the unit rate comes from the form's existing base +
>    escalation computation. Every arithmetic check runs on the sheet's own
>    figures, before the markup. The create form says *Imported from a cost
>    sheet …*. Selling mode is unchanged. **The printed BOQ never shows the
>    base rate or the escalation** — the 10 August 2026 decision (§2 item 1),
>    which a cost import inherits.
> 7. **Report, don't build**: the column mapping the preview proposes for the
>    sheet's three-row stacked heading, and how hidden rows and columns are
>    read. Stacked-heading reading is NOT built.
>
> **Server-side validation was not loosened** — what `/boq/create` accepts is
> unchanged; ABOUT.md §7 **gap 42 stays open**. `product.py` and
> `quotation.py` were not edited.
>
> ⚠ **Its commercial status is NOT recorded here.** Part of it repairs the
> importer on a real client sheet and part of it (cost sheets) is new; how any
> of it is charged is Manas's call, and an agent may not take it, infer it, or
> extend G1's or G4's classification onto it. It moves no Phase 3 bar and
> changes no CC-2 item's state.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 4 October 2026, by Manas Gawde — RA FROM A DELIVERY CHALLAN / A MEASUREMENT SHEET · NO CHARGE · POST-GO-LIVE · RULINGS A / B / C
>
> **A new block, not an amendment.** The thirty-ninth block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **fortieth** occasion. It covers the items below and
> nothing else.
>
> **What was asked for, in a written brief.** Today an RA bill cannot be raised
> FROM a delivery challan or a measurement sheet: both are prerequisites only
> (`ra._c1_refusal()`), and the sheet is the installation cap
> (`ra.overclaims()`). Build the direct path. Manas's rulings, final:
>
> - **A — RA Supply from challans, the "tick DCs" model.** `/dc/view` gets
>   *Raise RA (Supply)*; the supply create form gets a picker of every
>   UNBILLED challan on the BOQ's revision chain (the one it came from arrives
>   ticked). Prefill per `line_id` = the sum across the ticked challans; a
>   line nothing dispatched is not prefilled. A quantity may be edited DOWN,
>   never above the ticked challans' sum for the line — **refused on the POST,
>   server-side**; the BOQ cumulative over-claim guard still applies on top,
>   untouched. A line billed below its dispatched quantity gets a plain
>   warning before save: the challan still counts as billed, and the shortfall
>   can only go on a manual RA.
> - **B — RA Installation from the measurement sheet, the "unbilled remainder"
>   model.** `/measurement/view` gets *Raise RA (Installation)*. Prefill per
>   `line_id` = what `measurement.approved_qty_by_line()` returns for the BOQ
>   (the approval ladder off, as it is) MINUS installation already claimed on
>   non-cancelled RA bills, clamped at 0; a line at 0 is not prefilled. Edited
>   down freely; the existing measurement cap keeps guarding the POST and is
>   neither weakened nor duplicated.
> - **C — a billed challan is MARKED and BLOCKED.** Billed = listed in
>   `source_dc_ids` by any NON-CANCELLED RA bill, **derived, never stored on
>   the challan**; cancelling the RA frees it with no write to the challan.
>   `/dc/view` and the challan register say *Billed in &lt;RA ref&gt;* with a
>   link; a billed challan is absent from the picker and a POST naming one is
>   refused, naming the RA. **One predicate** answers it.
>
> **The record:** an RA bill gains `source_dc_ids` (supply) or
> `source_ms_ids` (installation), written ONCE at create. **Absent means
> manual / pre-feature — a written meaning, not an inference — and nothing is
> backfilled.** The bill's own claim rows stay the source of truth for print;
> no document re-reads a challan or a sheet to render.
>
> **Constraints given with the rulings:** no new route and no new permission
> (`/ra/create` is extended with query parameters and hidden POST fields);
> matching on `line_id` ONLY, and anything without a resolvable `line_id` on
> the tip revision is listed as *Unmatched, not prefilled* and never billed
> through this path; no printed document changes and no golden moves; the
> manual `/ra/create` path keeps working exactly as today, **without** the
> challan lock — its double-billing exposure is to be reported, not closed;
> `product.py` and `quotation.py` are not opened.
>
> **Commercial status: NO CHARGE, by Manas's ruling, recorded here as his.**
> It is post-go-live work on the BOQ → challan / measurement → RA chain CC-2
> **C1** and **C2** already describe; it does not change either item's state,
> it moves no Phase 3 bar, and the classification is his — an agent may not
> extend it to anything this block does not name.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 5 October 2026, by Manas Gawde — WORK ORDERS FOR PETTY CONTRACTORS · NO CHARGE · POST-GO-LIVE · RULINGS A TO J
>
> **A new block, not an amendment.** The fortieth block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **forty-first** occasion. It covers the items below
> and nothing else.
>
> **What the client asked for — the call with Samruddhi, 5 October 2026.**
> **Work Orders for petty contractors** (subcontractors): a document type
> **distinct from a Purchase Order**. A PO buys material from a supplier; a
> WO assigns work to a subcontractor. Issued under **Samruddhi's own name and
> letterhead, exactly like their PO**. Lines can be **uploaded from Excel** and
> **added / deleted on the form**, working exactly like the BOQ module does
> today. Each line carries a **separate MATERIAL RATE and LABOUR RATE**. ⚠ The
> client's sample WO sheet **has not arrived**; no sample was invented and
> none was looked for.
>
> **Manas's rulings, final — built to, not re-decided:**
>
> - **A — its own module and collection.** `workorder.py`, collection
>   `work_orders`; not inside `purchase.py`, not inside `po_draft.py`;
>   separate collections, never embedded.
> - **B — the print reuses `docsheet.py`**: the buy-side PO's letterhead, page
>   frame, party block, table shell, amount in words, signature and bank
>   conventions. Differences only where the WO needs them: the title **WORK
>   ORDER**, the contractor in the vendor's place, and the line columns in C.
>   **No GST block** — an open question to the client, recorded as a gap, and
>   no tax field is added.
> - **C — lines.** `line_id` = `uuid4().hex[:12]`, server-minted (the BOQ
>   rule). Fields: `item_no` (a display label only), `description`, `unit`,
>   `qty`, `material_rate`, `labour_rate`. Material amount, labour amount,
>   line total and document totals are **DERIVED, never stored**. Printed
>   table: Sr | Description | Unit | Qty | Material Rate | Material Amount |
>   Labour Rate | Labour Amount, then a material total, a labour total and a
>   grand total, with the amount in words on the grand total. Indian grouping
>   through the existing money formatter, no symbol.
> - **D — Excel import reuses `sheetimport.py`**, the detection the BOQ
>   importer uses (group labels, rate-only lines, rows below the grand total,
>   item-number rounding, prefill-then-review with blocking fields glowing and
>   jump-to). The WO gets its **own** column mapping; the two rate tracks map to
>   `material_rate` / `labour_rate`. **A sheet with only one rate column fills
>   that track and leaves the other blank and flagged, never guessed.** Code
>   moved out of `boq.py` only if needed, so `workorder.py` never imports it;
>   every BOQ import test passes untouched.
> - **E — lifecycle DRAFT / ISSUED / CANCELLED**, the RA bill's semantics.
>   Edit and line add/delete only while DRAFT; an issued WO is cancelled and
>   reissued, never edited; cancelling requires a reason; a cancelled WO prints
>   with the RA bill's CANCELLED overprint; a DRAFT may be deleted (GET
>   confirms, POST destroys), an issued or cancelled one may not.
> - **F — numbering**: its own prefix and next number at `/settings`, in its
>   **own settings record** (the draft-PO precedent, so the nav's amber dot does
>   not count it). One **global** counter. A deleted draft never hands its
>   number back.
> - **G — the contractor**: an address-book picker with a new address type
>   **Contractor**, plus the free-text fallback, exactly as the draft PO's
>   vendor works. GSTIN auto-fill works for the Contractor type like every
>   other type. Party fields are snapshotted at create; the print reads the
>   WO's own snapshot.
> - **H — an optional project link**: `project_id` with `project_name`
>   snapshotted (the charges module's precedent). WOs are **listed** on
>   `/projects/view/<id>` in their own panel, with **no P&L arithmetic**.
>   Project P&L is **not** built in this pass.
> - **I — access**: whoever can create, edit, issue, cancel and print
>   `purchase.py` POs today gets exactly the same on WOs, mirrored per action.
>   `docs/ACCESS_MATRIX.md` and its test updated. Nobody widened or narrowed.
> - **J — snapshot immutability**: `/wo/print` and `/wo/view` are driven only
>   by the WO's own stored rows — nothing re-read from a live BOQ, address or
>   project.
>
> **Constraints given with the rulings:** no `/templates`, no `/static`;
> `product.py` and `quotation.py` not edited; no foreign keys in `db.py`;
> every existing print golden byte-identical, the copy labels on the DC, the
> tax invoice and the RA tax invoice surviving; a new golden for the WO print;
> a nav entry **only if it moves no golden**, otherwise a dashboard card and the
> nav link recorded as queued.
>
> **Commercial status: NO CHARGE, by Manas's ruling, recorded here as his.** It
> is new post-go-live scope on the buy side; it changes no CC-2 item's state,
> it moves no Phase 3 bar, and the classification is his — an agent may not
> extend it to anything this block does not name.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 5 October 2026, later, by Manas Gawde — WORK ORDERS: THREE FIXES · NO CHARGE · FOLLOW-UP TO THE FORTY-FIRST BLOCK
>
> **A new block, not an amendment.** The forty-first block and every block
> before it stand exactly as recorded. This is the **forty-second** occasion.
> It covers the three fixes below and nothing else.
>
> - **Fix 1 — the work-order import's staging must survive across
>   processes.** Find exactly how the BOQ importer stages a sheet between
>   upload and mapping, and make the WO importer use the SAME mechanism —
>   shared through a leaf, BOQ behaviour proven byte-identical by the BOQ
>   import tests passing untouched. If the BOQ's staging is persisted, the WO
>   uses it and ABOUT.md §7 gap 58 closes; if it too is in memory, nothing is
>   redesigned and the process model is reported instead.
> - **Fix 2 — heading rows on an imported sheet are HEADER lines, not priced
>   lines.** The BOQ importer's rule: a heading row becomes an `is_header`
>   line with no quantity, unit or rates, exempt from the blank-rate refusal,
>   excluded from every total, rendered on the view, the form and the print
>   the way the BOQ print renders a parent specification line, and addable and
>   deletable on the form by hand. Specification text still folds into its
>   parent's description. The blank-rate refusal stays exactly as it is for
>   real lines.
> - **Fix 3 — ruling G, verified and completed.** (a) the contractor can be
>   entered as free text with no address-book entry at all — name, address,
>   GSTIN, phone — the draft PO's vendor fallback, snapshotted like a picked
>   address; (b) GSTIN auto-fill works on the address form for the Contractor
>   type as for every other; (c) a vendor posted as the contractor is still
>   refused, and the refusal tells the user to use the free-text boxes or to
>   add the address as a Contractor.
>
> **Constraints given with the fixes:** every check run with
> `DB_ENABLED=false`; no print golden moves (the WO print golden only if a
> fixture carries a header, declared); a test somebody else wrote is never
> weakened; `product.py` and `quotation.py` not opened; the process worker
> count not changed.
>
> **Commercial status: NO CHARGE, by Manas's ruling, recorded here as his** — a
> follow-up to the forty-first block's work, which is itself no charge. It
> changes no CC-2 item's state and moves no Phase 3 bar.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 5 October 2026, later still, by Manas Gawde — WORK ORDERS, PASS 3: THE CLIENT'S REAL SHEET · NO CHARGE · RULINGS R1 TO R7
>
> **A new block, not an amendment.** The forty-second block and every block
> before it stand exactly as recorded. This is the **forty-third** occasion.
> It covers the items below and nothing else.
>
> **The diagnosis.** The client's sample work order (`fixtures/
> work_order_nxtra.xlsx`, gitignored, never committed) did not import: on the
> code at `686d083` the Sprinkler tab came up with **126** red fields and the
> Wet Spray System tab with **47**. Five causes, reproduced before anything was
> changed: (1) it is a **labour-only** job, so asking for a material rate on
> every line (44 on Wet Spray) was wrong; (2) Sprinkler's header is **two
> rows** — "Installation" over "Unit Rate (INR)", floor labels beside it — and
> the reader took one, so the rate column was never mapped (63 lines × 2
> rates); (3) Wet Spray's "INR | INR" units row under its header was read as a
> priced line; (4) about 70 of the 107 priced rows have **quantity 0** — BOQ
> rows this contractor is not doing; (5) their work order spans **two tabs**,
> sums them on a cover sheet and adds **Tax 18 %**: 3,07,080 + 45,720 =
> 3,52,800, GST 63,504, total 4,16,304, Site: Lucknow. The arithmetic was
> already right; those five were not.
>
> **Manas's rulings, final:**
>
> - **R1 — rate tracks are a property of the WORK ORDER**: `tracks` is
>   "labour", "material" or "both". ⚠ **This NARROWS ruling D** (forty-first
>   block): a work order that declares one track never asks for the other,
>   on any line. Absent on a stored work order means "both". A new hand-made
>   work order defaults to "both"; an import defaults to the one track mapped,
>   else "both"; it is shown at the top of the form and changeable there. In a
>   one-track work order the other track is not shown, not required and stored
>   ABSENT, never 0; a figure typed in it is REFUSED, naming the lines. Print:
>   Sr | Description | Unit | Qty | Rate | Amount, captioned "Labour only" /
>   "Material only". A blank rate in a declared track is still refused.
> - **R2 — the header band, fixed in the SHARED reader** (`sheetimport.py`, so
>   the BOQ import gains it): a lower header row with a rate or amount label
>   under a heading joins the band, the heading naming the track
>   ("Installation" over "Unit Rate" is the installation rate), floor labels
>   beside it kept as they are; a units-only row ("INR", "Rs", "₹", "Nos",
>   "%") directly under the band is part of it. Every existing test passes
>   untouched.
> - **R3 — quantity-0 lines, on a WORK-ORDER import only**: a priced line
>   with quantity 0 and no non-zero rate on a declared track is left out; with
>   a rate it is kept as a rate-only line; a heading left with nothing under it
>   goes too. The preview and the form say how many rows were left out and
>   which.
> - **R4 — several tabs into one work order**: every staged tab offered with a
>   tickbox, a column mapping per tab, built in workbook order into one form.
>   A heading line gains a `section` flag; each sheet section title (or the
>   tab's name) becomes a section heading; the print closes each section with
>   "Subtotal - <section>" and adds a SUMMARY above the totals, as their cover
>   sheet does. A hand-made work order may tick "Section (subtotal)" too.
> - **R5 — GST per work order**: `gst_rate` %, 0 to 100, prefilled 18 on a new
>   work order; ABSENT means none. Tax derived, never stored —
>   round(pre-tax × rate / 100, 2). Printed as the pre-tax Total, "GST @ n %"
>   and "Total (incl. GST)", the amount in words on the last. ⚠ **This REVERSES
>   ruling B's "no GST block"** (forty-first block): the client's own sample
>   answers the question that ruling left open — 18 % on the work order. One
>   rate, no CGST / SGST / IGST split (a recorded gap).
> - **R6 — `site`**, free text, printed "Site:" in the header block when set.
> - **R7 — `terms`**, free text, one per line, printed as a numbered "Terms &
>   Conditions" list after the totals; a default list (empty by default) in
>   the work order's own settings record, editable at `/settings`, prefills a
>   new work order. Nothing is scraped from the sheet — its terms are the
>   contractor's quote's.
>
> **Constraints given with the rulings:** every check with
> `DB_ENABLED=false`; the existing WO print golden stays byte-identical, new
> goldens for a labour-only work order with sections, GST, site and terms and
> for a both-track one with GST, no other print golden moves; a test somebody
> else wrote is never weakened; `product.py` and `quotation.py` untouched.
>
> **Commercial status: NO CHARGE, by Manas's ruling, recorded here as his** —
> the work order made to read the client's own sheet. It changes no CC-2
> item's state and moves no Phase 3 bar.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 6 October 2026, by Manas Gawde — BOQ IMPORT: THE USER CHOOSES THE COLUMNS, ESCALATION OPTIONAL, DISCOUNT, NAMES, TABS AS SECTIONS · NO CHARGE · POST-GO-LIVE · RULINGS R1 TO R6
>
> **A new block, not an amendment.** The forty-third block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **forty-fourth** occasion. It covers the items below
> and nothing else. It extends G1, G4 and G5 (the thirty-fourth, thirty-seventh,
> thirty-eighth and thirty-ninth blocks) and re-opens none of them.
>
> **What the client said, via Manas, 6 October 2026.** There is **no standard
> BOQ format**. A new client sheet breaks the import: too many red fields, and
> rates and totals wrong. The Create BOQ form treats the escalation % as
> compulsory, but many sheets carry no escalation at all and some carry a
> discount. More auto-detection rules will never finish. The fix is to let the
> user **CHOOSE** what to import from the sheet, with the app **ADVISING** what
> to take. ⚠ *"The form treats escalation as compulsory"* is the client's
> report as relayed; the escalation audit this pass runs is what confirms or
> corrects it, and its finding goes in the pass report and ABOUT.md — it does
> not re-open this block.
>
> **Manas's rulings, final — built to, not re-decided:**
>
> - **R1 — the preview becomes a column picker**, in the shared reader, for the
>   BOQ and the work order alike. Every non-empty column of each ticked tab is
>   listed with its header, three sample values, an **Import** tick, a target
>   and one line of plain-English **advice** from a pure function
>   (`sheetimport.advise()`); the tick and the target are pre-set to the
>   advice. **An unticked column is ignored completely.** Targets: item no.,
>   description, unit, quantity (total only, the v1 rule), make, remark, and per
>   track rate, base, escalation, discount and amount; or ignore. The confirmed
>   picks are remembered per layout as today; a cost layout still always stops
>   at the preview. The work order gets the same picker with its own targets.
> - **R2 — only the minimum is required; escalation and base are never
>   compulsory.** Per line: a description, a quantity (or the rate-only marker,
>   the existing rule), and on the mapped tracks a rate or an amount. A line
>   with a unit rate and no base keeps base and escalation **blank — absent,
>   never 0** — and the unit rate stands; with a base and no escalation, the
>   unit rate typed or imported stands. Rings, the *N fields need you* bar and
>   the flags follow **only the ticked targets**. Cost mode is unchanged (its
>   markup stays required). ABOUT.md §7 **gap 42 stays open**.
> - **R3 — discount is a real field on a BOQ line**: `supply_disc_pct` /
>   `install_disc_pct`, absent = no discount, never written as 0 unless typed.
>   Net rate = unit rate less the discount, rounded to the paisa; the line
>   amount and every BOQ total are at net; **one helper**, `boq.net_rate()`,
>   prices a line for every reader, audited and recorded in ABOUT.md §3. An RA
>   bill snapshots the **net** rate; existing RA bills do not move. The draft PO
>   and the purchase order from a BOQ keep the supply **base** rate. Disc % and
>   Net Rate print only for a track where a line carries a discount, so a BOQ
>   with none prints **byte-identical**. A discount **amount** column is not
>   supported in this pass — the advice sends it to Remark, and the gap is
>   recorded.
> - **R4 — names from the sheet come through** as suggestions the user
>   confirms on the preview, never auto-saved: the title rows above the heading
>   for the project, a labelled client row for the account (pre-selecting an
>   address-book entry whose name matches), the tab name as a fallback; each
>   shown with its tab and row. Item descriptions come through **word for
>   word**.
> - **R5 — several tabs can be one BOQ, one tab per section** — the work
>   order's pass-3 mechanism: tabs ticked on the preview, one mapping per tab,
>   built in workbook order, a section per tab titled by the sheet or the tab,
>   totals checked per tab and combined, the whole held to the existing size
>   limits — refused, never truncated.
> - **R6 — nothing else moves**: `product.py` and `quotation.py` stay closed;
>   no new route unless unavoidable; no print golden moves but the one new
>   discounted-BOQ golden.
>
> ⚠ **This NARROWS the 29 September 2026 ruling** (thirty-fourth block,
> decision 2) **that a single sheet rate fills the selling rate**, by making
> every target user-chosen. **The default advice still maps a lone rate column
> to the selling rate**, and a single selling rate still leaves the base rate
> blank.
>
> **Commercial status: NO CHARGE, by Manas's ruling, recorded here as his** —
> a post-go-live fix to the import the client is already using. It changes no
> CC-2 item's state and moves no Phase 3 bar, and the classification is his —
> an agent may not extend it to anything this block does not name.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 6 October 2026, later, by Manas Gawde — THE BOQ OPENS AS IT IS: BLANK STAYS BLANK, 0 STAYS 0, NOTHING BLOCKS ON A BLANK · NO CHARGE · POST-GO-LIVE · RULINGS A1 TO A8
>
> **A new block, not an amendment.** The forty-fourth block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **forty-fifth** occasion. It covers the items below
> and nothing else.
>
> **What the client said, via Manas, 6 October 2026.** Their Excel sheet must
> open as a BOQ **as it is**. If a cell is blank it comes in blank; if it is 0
> it comes in as 0. The errors and red fields caused by blank values must go —
> they said these can be removed. They were angry about it, and they are
> right: the app has been refusing or rewriting their own data.
>
> **Manas's rulings, final — built to, not re-decided:**
>
> - **A1 — every mapped cell comes through as the sheet has it.** Blank →
>   absent, never 0 and never "". 0 → 0. A number → that number (the existing
>   item-number rounding stays). Text in a numeric column ("Included",
>   "By client", "NA", "Nil") → the number is absent and the text goes into
>   the line's remark as `<Field>: <text>`; a bare "-" is just blank. A formula
>   cell is its cached value, and a cached "" is blank. An Excel error → blank,
>   remark `<Field>: #VALUE! in sheet`. A cell whose value is 0 but shows "-"
>   (an accounting format) is 0 — the value wins. A row with every mapped cell
>   blank is no line.
> - **A2 — never change a value the sheet wrote.** The rule that blanks the
>   rate when quantity × rate does not match the sheet's amount is removed; the
>   mismatch is a non-blocking amber note on screen giving both figures, and
>   the BOQ's amount stays quantity × net rate, because an RA bill bills
>   quantity × rate. No other import rule may alter, round (beyond the
>   item-number rule) or fill in a value; each found is listed in the pass
>   report.
> - **A3 — blank is a valid saved state, and nothing blocks on a blank** — on
>   the import, the typed form and a revision alike. Item number, description,
>   unit, quantity, rate, base, escalation, discount, Make and remark may each
>   be blank on a line; a blank quantity saves absent (ABOUT.md §7 **gap 42
>   CLOSES**), and so does a blank rate. The rings and badges, the "N fields
>   need you" bar, the jump to the first field, the stopped save, the
>   server-side refusal and the "Not priced (₹0)" button go; what is left is a
>   quiet screen-only "N lines have no rate, M lines have no quantity" on the
>   form and on the BOQ's own page, never printed. What may still refuse a
>   save: non-numeric text **typed** into a numeric box (naming the line),
>   the size cap, the existing duplicate-BOQ detection, and the header's
>   project name and date. Negative numbers keep the rule they have.
> - **A4 — arithmetic with blanks.** Amount = quantity × net rate only when
>   both are present; either blank → no amount (not 0); a 0 in either → 0.
>   Section and BOQ totals sum the amounts present, and on screen a total that
>   skipped lines says "excludes N lines with no amount" — not on print. The
>   totals check against the sheet uses the same rule.
> - **A5 — view and print show it as it is.** A blank prints a blank cell —
>   never "0", "0.00", "-", "None" or "nan"; a 0 prints as 0 in the house
>   format. A BOQ with no blank values prints byte-identical; one new print
>   golden pins blanks and zeros side by side.
> - **A6 — downstream.** An RA bill cannot claim a line with no (net) rate:
>   the claim grid greys it with "No rate on the BOQ. Add it in a revision.",
>   a POST naming it is refused naming the line, and a prefill from challans
>   or the measurement skips it and lists it. A blank quantity takes the
>   **same** over-claim rule as a rate-only line. The purchase order from a
>   BOQ, the draft PO, the challan and the measurement sheet prefill a blank
>   quantity or base rate blank, never 0. The project page says "N lines not
>   priced". Revisions carry blanks, and a rate filled in a revision makes the
>   line claimable. Saved RA bills and every other snapshot are untouched.
>   **Existing BOQs are not migrated**: a 0 that was once a blank cannot be
>   told apart, and nothing guesses.
> - **A7 — the column picker, the advice, the names, the tabs and the
>   discount** (the forty-fourth block) all stay; the advice never suggests
>   filling or changing a value.
> - **A8 — the net rate rounds HALF UP, as Excel's ROUND does**, in
>   `boq.net_rate()` and the editor alike (2.50 less 15% is 2.13, not 2.12).
>   Only the net-rate rounding changes; any other rounding that differs from
>   Excel is recorded as a gap, not changed.
>
> ⚠ **This REVERSES, by name:** the 30 September and 1 October 2026 rules
> (the thirty-seventh, thirty-eighth and thirty-ninth blocks) that a blank
> blocks the save, that a quantity × rate mismatch blanks the rate, and that
> the editor stops on unanswered fields — "Not priced" with them; and the
> forty-fourth block's half-to-even rounding of the net rate. It **CLOSES**
> ABOUT.md §7 gap 42.
>
> **Commercial status: NO CHARGE, by Manas's ruling, recorded here as his** —
> a post-go-live fix to the import and the BOQ form the client is already
> using. It changes no CC-2 item's state and moves no Phase 3 bar, and the
> classification is his — an agent may not extend it to anything this block
> does not name.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 7 October 2026, by Manas Gawde — BOQ IMPORT: A ROW WITH QUANTITY 0 AND NO RATE IS LEFT OUT · NO CHARGE · POST-GO-LIVE · ONE RULING
>
> **A new block, not an amendment.** The forty-fifth block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **forty-sixth** occasion. It covers the item below and
> nothing else.
>
> **Manas's ruling, 7 October 2026, final — built to, not re-decided.** On a
> BOQ **import**, a would-be priced line is **LEFT OUT** when all three hold:
>
> - **(a)** its quantity cell is the **number 0** — a numeric 0, or a cell
>   that reads as 0, an accounting-format 0 included. A **BLANK** quantity is
>   not 0 and is not left out: the forty-fifth block's *blank stays blank*
>   stands;
> - **(b)** no **ticked** rate column on the row carries a non-zero number —
>   supply rate, installation rate, base rate, net rate, whatever the user
>   mapped. Blank or 0 both count as no rate;
> - **(c)** no **ticked** amount column carries a non-zero number. A row with
>   quantity 0, no rate and a non-zero amount is **not** left out: it is kept
>   exactly as the reader keeps it today and listed on the preview as a note.
>
> **A row with quantity 0 and a non-zero rate is KEPT**, untouched: it is a
> rate-only line (the thirty-ninth block's rule — the Iron Mountain sheet's
> "RO" items). Headings, sub-headings, specification text, section titles and
> total rows are not lines and are never left out by this rule directly.
> **Orphans:** a specification header or parent whose every child was left out
> by this rule goes too, and so does a section left with no lines — the work
> order's R3 (the forty-third block) mirrored, because an orphan parent prints
> as a specification paragraph with nothing priced under it, the clutter the
> client asked to remove. A parent that keeps at least one child, and a parent
> that is itself priced, stays.
>
> **The preview says how many rows were left out and which**, by sheet row
> number and description, grouped per tab, in the work order's own words; the
> prefilled Create BOQ form carries the same one-line count. **Screen only,
> never printed.** The rule applies in *Selling rates* and *Our cost* mode
> alike and on every ticked tab. **It applies to the IMPORT only**: a quantity
> of 0 typed on the Create BOQ form keeps exactly today's behaviour, and BOQs
> already saved are **not touched** — no backfill, no migration; a record
> saved before prints byte-identically.
>
> ⚠ **This NARROWS the forty-fifth block's "0 stays 0" (A1) for the import's
> LINE rows only**: a line whose quantity is 0 and which carries no rate and
> no amount no longer comes in. **"Blank stays blank" is untouched**, and a 0
> anywhere else — in a rate, in an amount, or on a line that carries a rate
> or an amount — still comes in as 0.
>
> **Commercial status: NO CHARGE, by Manas's ruling, recorded here as his** —
> a post-go-live fix to the import the client is already using. It changes no
> CC-2 item's state and moves no Phase 3 bar, and the classification is his —
> an agent may not extend it to anything this block does not name.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 8 October 2026, by Manas Gawde — C6, THE PROJECT PROFIT & LOSS · NO CHARGE · OPEN QUESTION 4 ANSWERED · THE PROJECT PAGE'S PROHIBITION LIFTED FOR ONE PANEL · ONE PERMISSION MINTED
>
> **A new block, not an amendment.** The forty-sixth block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **forty-seventh** occasion. It covers the items below
> and nothing else.
>
> **What is authorised: CLIENT_CHANGES-2.md C6, the last unbuilt Phase 3
> item.** CC-2's C6 is two sentences and a trap, quoted whole: *"Planned margin
> from the BOQ against actual cost from purchase orders and recorded charges,
> with the difference shown. **Double-count trap:** attendance-based wages and
> the installation base rate both represent labour. Subtracting both counts
> labour twice. Decide which is authoritative before wiring C5 into C6."*
>
> **Open question 4 — ANSWERED, by Manas, 7 October 2026, recorded here as
> his:** *the installation base rate does NOT include labour; labour is
> separate.* So the base rate is the cost of the item and the site labour is a
> cost of its own, and subtracting both does **not** count labour twice. CC-2
> called this a question for the client; Manas is the client-facing owner and
> this is his answer, given for the client. CC-2's Open question 4 **closes**
> on it, and C6 is **unblocked by it** — the only obstacle PROGRESS.md §5 ever
> recorded against C6.
>
> **Manas's domain facts, binding — built to, not re-decided:**
>
> - **The BASE rate is what an item COSTS Samruddhi.** The escalated / unit rate
>   is what they SELL at; `boq.net_rate()` is the selling price after any
>   discount.
> - **Planned margin is always derived from the TIP revision** of each BOQ on
>   the project, never snapshotted, and the panel names the revision and its
>   date.
> - **An estimate and an actual are never blended into one number.** They are
>   separate rows; their difference is shown as a difference, labelled.
>
> **What is built, and where it goes beyond C6's two sentences — each part
> named here so none of it is inferred later:**
>
> 1. **Planned** (C6's own first half): planned revenue and estimated cost from
>    each tip revision, the planned margin and its percentage, and the coverage
>    of the estimate — how many priced lines carry no base rate, and how many
>    lines carry no rate or no quantity, skipped and counted, never read as 0.
> 2. **To date** (C6's *"actual cost from purchase orders and recorded
>    charges"*, widened by this block): billed revenue from issued RA bills and
>    from tax invoices that reach the project through a proforma; actual cost
>    from **committed** purchase orders, **issued work orders** (ABOUT.md §7
>    gap 55 — its own row), charges and **site labour** priced by the
>    attendance module's own wage arithmetic. Each source is its own row. The
>    margin to date and the estimate-versus-actual difference are shown and
>    labelled. ⚠ **Billed revenue, work orders and site labour are not in C6's
>    text**; they are authorised here.
> 3. **Cash** — billed including GST, received, written off (A5) and
>    outstanding — **GST-inclusive and labelled so**, kept apart from the two
>    tax-exclusive sections above (ABOUT.md §7 gap 31's mix-up must not recur).
>    ⚠ **Not in C6's text**; authorised here.
> 4. **Cost tagged to no project** — one line under the `/projects` register
>    (the 16 August 2026 ruling and ABOUT.md §7 gap B5: untagged cost must not
>    vanish). ⚠ **Not in C6's text**; authorised here.
>
> Screen only — nothing prints. **Every figure is derived when the page opens
> and nothing new is stored** on any record. No new route and no new
> collection.
>
> ⚠ **THE PROJECT PAGE'S PROHIBITION IS LIFTED BY NAME, FOR ONE PANEL ONLY.**
> `projectview.py`'s docstring forbids *"a figure that only exists by combining
> two panels — no revenue total, no cost total, no margin, no profit, no net,
> no balance"*, because *"the moment it does, the project page becomes a P&L
> that nobody signed off on."* **This block is that sign-off, for the Profit &
> Loss panel and for nothing else.** Every other panel on the page stays under
> the prohibition exactly as written, and the page itself still performs no
> arithmetic: the figures are computed in a new module, `pnl.py`, and the page
> only renders them. PROGRESS.md §6-F, which said the guard *"must be amended
> in the same pass that builds C6, not silently overridden"*, is answered here.
>
> **ONE PERMISSION IS MINTED: `project.pnl`**, granted by default to **Owner
> and Director only**. Margin is commercially sensitive, and Sales Manager,
> Purchase Manager and Accountant all hold `project.view`. Everybody without
> it sees the project page and the register **byte-for-byte as before**. An
> Owner grants it to any other role at `/roles`, with a checkbox. ⚠ **It is a
> PANEL permission**: it gates a panel and a line, not a page of its own, and
> the access suite's rule that every permission must gate an endpoint is
> narrowed to admit **exactly this one**, declared, consulted by name on the
> two pages it names — no route was invented to satisfy the rule. ⚠ **The
> labour row additionally needs `attendance.view`** (CC-2 B4's HR wall): a
> holder of `project.pnl` without it is told the row is withheld, and the
> totals beside it say they exclude it.
>
> **Commercial status: NO CHARGE, by Manas's word of 2 October 2026, recorded
> here as his.** ⚠ This repository held no earlier record of that word; this
> block is the record. MG/SF/2026-02 tags C6 as Phase 3C scope; delivering it
> at no charge is his decision, and the classification is his — an agent may
> not extend it to anything this block does not name.
>
> **The board moves: C6 BLOCKED → BUILT, 19 of 20 → 20 of 20 BUILT.** Built,
> not deployed.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 18 October 2026, by Manas Gawde — IMPORT FROM EXCEL ON EVERY DOCUMENT THAT IS TYPED IN, A COLUMN CHOICE PER COLUMN, AND A LEGEND OF THE COLUMNS EACH ONE NEEDS
>
> ⚠ **Renumbered at the merge of 23 October 2026.** Written on the laptop as
> the **forty-first** block, on a line that had diverged from `antigravity-dev` at
> `383135b`; the office line's blocks forty-one to forty-seven keep their
> numbers and this one follows them. Its content is unchanged; only block and
> §7 gap numbers moved (the laptop's gaps 53–58 are 73–78).
>
> **A new block, not an amendment.** The forty-seventh block and every block before
> it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **forty-eighth** occasion. It covers the items below
> and nothing else. It extends Import BOQ from Excel (the thirty-fourth block
> and the three after it) to other documents and does not re-open any of them.
>
> **What was asked for, in his words:** *"we need to add the import excel to
> every document and letting them choose which column go through"*, and *"a
> legend box to tell them what each column head are what and these only
> contain the important ones like these need to be there for the doc to be
> created"*.
>
> **Decisions taken — his, answered the same day, not the agent's:**
>
> 1. **Which documents.** Line documents: the **purchase order** (its
>    extra-part lines), the **measurement sheet** (its joint grid), the
>    **quotation** and the **delivery challan, the draft PO and the RA bill**.
>    Registers, one row = one record: the **address book**, the **spec
>    library** and the **employee master**. *Attendance was offered and not
>    chosen.* The **proforma** and the **tax invoice** were not offered: each
>    is copied from the document before it and never typed in, so there is
>    nothing to import into.
> 2. **The quotation takes a FOURTH narrow unfreeze of `quotation.py`** —
>    `create_quotation()` only, for the import seam — accepted when it was
>    chosen, with the unfreeze named in the question. No other function in
>    that file is opened.
> 3. **The challan, the draft PO and the RA bill were chosen although a sheet
>    carries no `line_id`.** The question said matching would go by item
>    number and was "not recommended"; it was chosen. What is built honours the
>    fortieth block's constraint instead of breaking it: the item number only
>    PROPOSES a BOQ line, a number the schedule carries more than once is
>    **never chosen for the operator**, every proposal is a dropdown the
>    operator confirms, and what reaches the save is the `line_id` the picker
>    has always posted. Nothing is matched on `item_no` at save.
> 4. **Which column goes through** — every column of the sheet carries a
>    dropdown of what it may be, and **ignore** keeps a column out.
> 5. **The legend lists only the columns the document cannot be made
>    without**, and appears on the upload page (so the sheet can be got ready)
>    and again on the preview beside the dropdowns, each line marked chosen or
>    not.
> 6. **Commercial status: deliberately LEFT UNSTATED, by his choice when
>    asked.** It is neither called chargeable nor called free here, and an
>    agent may not take it, infer it, or extend the thirty-fourth block's
>    classification onto it.
>
> **What was built:** `docimport.py` — one upload → preview → hand-off engine
> for nine kinds, three endpoints per kind under that document's EXISTING
> create permission (no permission minted; `docs/ACCESS_MATRIX.md` 139 → 166
> endpoints); a schema half of `sheetimport.py`; the legend, shared with
> `/boq/import`, which now draws it too; and an `imported` seam on six create
> routes (`purchase`, `quotation`, `measurement`, `challan`, `po_draft`, `ra`)
> plus a `create_record()` lifted out of each register's add route. **Nothing
> is saved until the document's own Save** — or, for a register, its review
> page's *Create*, which writes only the rows that pass that register's own
> validator. Every refusal on the save (the over-claim block, C1, the
> measurement cap, the GST guard, the placeholder mark) checks an imported
> value exactly as a typed one. The judgement calls beyond these six decisions
> are listed in ABOUT.md §5 `/import` and are the agent's, not his.
>
> **Two defects found on the way and closed with it, each declared:** the
> quotation create form echoed a refused POST's `selections_json` raw into a
> `<script>` block (a reflected sink, ABOUT.md §7 gap 73), and a refused
> measurement save re-rendered the grid from its seventeen seeded rows,
> losing every location typed (gap 74).
>
> **One golden moved, declared:** `/po/create`'s `head` block, by exactly the
> Import button (+96 characters — measured by removing the button and getting
> the old digest back). No printed document moved.
>
> It moves no Phase 3 bar and changes no CC-2 item's state.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.


> ### ⚠ AUTHORISATION — 21 October 2026, by Manas Gawde — A PICTURE BESIDE THE DESCRIPTION ON THE PROFORMA INVOICE, THE PURCHASE ORDER AND THE DRAFT PO
>
> ⚠ **Renumbered at the merge of 23 October 2026.** Written on the laptop as
> the **forty-second** block, on a line that had diverged from `antigravity-dev` at
> `383135b`; the office line's blocks forty-one to forty-seven keep their
> numbers and this one follows them. Its content is unchanged; only block and
> §7 gap numbers moved (the laptop's gaps 53–58 are 73–78).
>
> **A new block, not an amendment.** The forty-eighth block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **forty-ninth** occasion. It covers the items below
> and nothing else.
>
> **What was asked for, in his words:** *"In PI and PO they want images to be
> added as well beside description."* A client request after go-live, relayed
> by Manas.
>
> **Decisions taken — his, answered before any code was written, not the
> agent's:**
>
> 1. **Where a line's picture comes from: the library by default, overridable
>    per line.** A picture is set once on a specification-library clause; a
>    proforma line written from that clause carries it automatically. Any PI,
>    PO or draft-PO line can have its own picture uploaded, replaced or
>    removed. *"Per line only" and "library only" were offered and not
>    chosen.*
> 2. **Which purchase orders: the real PO AND the draft PO.** *"Real PO only"
>    was offered and not chosen.*
> 3. **How it sits on the sheet: a separate Image column**, after Part No.
>    *A thumbnail inside the description cell was offered (and recommended)
>    and not chosen.*
> 4. **Commercial status: deliberately LEFT UNSTATED, by his choice when
>    asked.** It is neither called chargeable nor called free here, and an
>    agent may not take it, infer it, or extend another block's classification
>    onto it.
>
> **What was built:** `lineimage.py`, a leaf — pictures re-encoded through
> Pillow (the profile photo's validation, shared through `photo.load()`) and
> written **once** as files under the attachment root, named by their own
> sha256; a line carries only that id. A **Pictures** page on each of the
> three documents (`/proforma/pictures/<id>`, `/purchase/pictures/<id>`,
> `/po/pictures/<id>`) and a picture box on the clause's own page
> (`/spec/picture/<id>`), **four endpoints, each under an EXISTING
> permission** — `proforma.create`, `purchase.create`, `po.edit`,
> `spec.edit`. No permission minted; `docs/ACCESS_MATRIX.md` 166 → 170
> endpoints. A PI raised from a quotation takes the library's picture for
> each line whose part number is a clause's code, exactly; a draft PO
> converted to an order takes each line's picture across.
>
> **Judgement calls — the agent's, not his, each listed in ABOUT.md §5
> *Pictures*:** the per-line override lives on the document's own Pictures
> page rather than as a file box on each of the six create and reprice
> forms, because nginx refuses a request over 8 MB with its own page and a
> phone photo is 3–5 MB, and a browser cannot refill a file box on a refused
> form; a purchase order's pictures follow the reprice route's two refusals
> (never on a Cancelled order, never on an approved one while the ladder is
> on); the column is drawn only on a document that has a picture, so every
> existing document prints exactly as before; a picture file is never
> deleted, because one file may be shared by many lines (ABOUT.md §7 gap 76).
>
> **One defect found on the way and closed with it, declared:** `/spec/view`
> never displayed the message it is redirected with — *"Spec … added"* and
> *"updated"* were sent and never shown. It shows them now; the clause's
> upload needs it, because its refusals arrive the same way.
>
> **One golden moved, declared:** `/proforma/view`'s `head` block, by exactly
> the Pictures button (+91 characters — measured by removing that string and
> getting the old digest back). No printed document moved; the golden PO did
> not move at all (it is an approved order, so no button is drawn).
>
> It moves no Phase 3 bar and changes no CC-2 item's state.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.


> ### ⚠ AUTHORISATION — 21 October 2026, by Manas Gawde — THE CLIENT'S OWN BANNER AT THE TOP OF EVERY PRINTED DOCUMENT
>
> ⚠ **Renumbered at the merge of 23 October 2026.** Written on the laptop as
> the **forty-third** block, on a line that had diverged from `antigravity-dev` at
> `383135b`; the office line's blocks forty-one to forty-seven keep their
> numbers and this one follows them. Its content is unchanged; only block and
> §7 gap numbers moved (the laptop's gaps 53–58 are 73–78).
>
> **A new block, not an amendment.** The forty-ninth block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **fiftieth** occasion. It covers the items below
> and nothing else.
>
> **What was asked for, in his words:** *"you know how every document is
> having a Samrudhhi fire as an header ? well i sort of want this image to be
> there instead"*, with a screenshot of the banner — the SF roundel,
> **SAMRUDDHI FIRE** in red, *FIRE PROTECTION AND SAFETY ENGINEERS* under it.
>
> **The plan he was answering, and how it was answered — recorded exactly,
> because it was not answered item by item.** The agent replied with what the
> change touches and three questions, each with a recommendation: (1) the
> screenshot as sent or a clean rebuild — **rebuild recommended**, because the
> screenshot carries the Excel sheet's gridlines; (2) whether the quotation is
> included, *"That means you authorising the `view_quotation()` edit for the
> header"*; (3) whether the tagline default changes to *"Fire Protection and
> Safety Engineers"* so the foot strip matches. His reply was *"so if you can
> do it plaese start doing it"*. **The agent took that as yes to the plan as
> offered, with each recommended answer** — he did not answer the three
> separately, and each of them is one line to reverse if that reading was
> wrong:
>
> 1. **The banner is rebuilt, not the screenshot.** `assets/build_banner.py`
>    redraws it from the client's own ingredients (the Algerian name in the
>    workbooks' own red, the tagline, the existing 1024 px roundel) with no
>    gridlines.
> 2. **The quotation is included — a FIFTH narrow unfreeze of `quotation.py`,
>    inside `view_quotation()` only**, which was already unfrozen on 29 August,
>    so no function is added to the list. One line: the text letterhead became
>    the same `branding.letterhead_top()` call the other two letterheads make.
>    `VIEW_DOC_STYLES` is not edited. `product.py` is not opened.
> 3. **The tagline default is the client's own wording**, "Fire Protection and
>    Safety Engineers", which the banner says and the client's own
>    `Kalyan_Site.xlsx` / `Skyline.xlsx` say in cell A2. The old one was a
>    guess ABOUT.md §6 had flagged for confirmation. A tagline saved at
>    `/settings` is untouched; no stored data is rewritten.
>
> **One judgement call — the agent's, not his:** the banner prints **130 mm
> wide**, centred, not across the full band. At full width it stood 26 mm tall
> and the golden quotation printed a second page carrying one line; at 130 mm
> every printed document prints on the pages it did before, on A4 and on
> phone-sized paper. ABOUT.md §6 *The letterhead banner* has the measurement.
>
> **What was built:** `branding.letterhead_top()`, the one definition, called
> by all three places that draw a letterhead — `docsheet.letterhead()` (nine
> documents), `boq._document_html()` and `quotation.view_quotation()`; the
> legal name, address and contact line stay text under it. No route, no
> permission, no record shape changed; `docs/ACCESS_MATRIX.md` does not move.
>
> **Goldens moved, declared — every printed document, on purpose:** the
> `letterhead` block on all nine pinned documents (+1,062 bytes a letterhead),
> `foot-strip` on the eight whose strip prints the tagline (−2 bytes, the old
> one's `&amp;`), and `signature` on the four that print a copy set, because
> copies 2 and 3 carry their own letterhead. One screen page: `/settings`'
> `main`, −4 bytes, the tagline box's value and example. **No figure, no
> party block and no items table moved on any document.**
>
> ⚠ **Its commercial status is NOT recorded here** — it was not asked, and how
> it is charged is Manas's call; an agent may not take it, infer it, or extend
> another block's classification onto it. It moves no Phase 3 bar and changes
> no CC-2 item's state.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.


> ### ⚠ AUTHORISATION — 22 October 2026, by Manas Gawde — EVERY DOCUMENT RAISED FROM THE BOQ, THE THREE RA TYPES, AND ONE "FOR" AT THE FOOT OF THE BOQ
>
> ⚠ **Renumbered at the merge of 23 October 2026.** Written on the laptop as
> the **forty-fourth** block, on a line that had diverged from `antigravity-dev` at
> `383135b`; the office line's blocks forty-one to forty-seven keep their
> numbers and this one follows them. Its content is unchanged; only block and
> §7 gap numbers moved (the laptop's gaps 53–58 are 73–78).
>
> **A new block, not an amendment.** The fiftieth block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **fifty-first** occasion. It covers the items below
> and nothing else.
>
> ⚠ **Numbered in THIS checkout's sequence, which has diverged.** Written on
> the laptop on top of its own uncommitted forty-eighth to fiftieth blocks;
> the office PC's `antigravity-dev` carries DIFFERENT blocks forty-one to
> forty-seven. This work was pushed to its own branch,
> `laptop/boq-raise-all`, by Manas's choice; when the two lines are merged,
> which numbers move is his decision, and this block's content is not
> altered by a renumbering.
>
> **What was asked for, in his words:** *"what they wanted was that every
> document could be raised from BoQ only and RA especially all 3 types, Supply,
> Installation and then Supply and Installation both"*; *"in documents that get
> generated near the bottom For Samruddhi is repeated twice once on left and
> once on right, please remove the left one"*; and *"do these changes and push
> them"*. A client request after go-live, relayed by Manas.
>
> **Decisions taken — his, answered before any code was written, not the
> agent's:**
>
> 1. **"Supply and Installation both" is the MERGED RA** (CC-2 C3 — one tax
>    invoice stacking an issued supply bill and an issued installation bill,
>    the client's own ₹500 + ₹700 = ₹1,200 example), reached from the BOQ.
>    *A new single RA bill claiming both legs per line was offered and not
>    chosen* — it would have broken "one leg per bill" and with it the
>    over-claim guard, the challan and measurement caps and the merge.
> 2. **All three RA types are ALWAYS shown on the BOQ**; one whose step is
>    missing is greyed and says what to raise first. *Keeping them hidden, and
>    dropping the challan / measurement prerequisite, were offered and not
>    chosen.* C1's order of working is unchanged.
> 3. **"All means all, even TI"** — offered "just the RA set now", he answered
>    *"bro proforma as well, when i said all i mean all, even TI"*. So the
>    **Proforma Invoice and the Tax Invoice are raised from the BOQ** too.
>    ⚠ **This reverses item 7's recorded answer** (§2 below — *"Tax Invoice
>    directly from the BOQ — answered differently"*), by the person entitled to
>    reverse it. The risk item 7 named is real and is recorded, not closed:
>    ABOUT.md §7 gap 78.
> 4. **The left "For Samruddhi" goes.** Found on one document only — the
>    printed **BOQ**, whose signature panel said it in both cells; every other
>    sheet carries GSTIN / PAN on the left. Removed there.
>
> **Judgement calls — the agent's, not his, each listed in ABOUT.md §5
> (`/boq`, `/proforma`, `/invoice`):** the PI and TI raised from a BOQ are the
> ordinary documents in their ordinary series, written in `proforma.py` and
> `invoice.py` (§2f's precedent — a module owns the shape it writes, and a third
> tax-invoice series would break Rule 46(b)'s one consecutive run) rather than in
> a new BOQ-chain module, which §1.1 below had foreseen for the proforma; each
> lets the operator choose Supply, Installation or both — "both" STACKS the two
> legs, two rows per line each with its own HSN / SAC, never one combined rate;
> the rate is the schedule's selling rate and is not edited, the quantity is;
> the tax head is chosen, never derived (§1.5); the tax is per rate slab; a TI
> raised from a BOQ NAMES the live RA bills and tax invoices already on the
> schedule rather than refusing; every raise control on the BOQ is drawn only
> for a role the gate admits; the action bar became a grouped *Raise from this
> BOQ* bar. **Two defects found on the way and closed with it, declared:** the
> BOQ's right-hand signature escaped an already-escaped company branch
> (`&amp;amp;`), and `proforma._sel_keep()` reached a stored value into a
> dropdown unescaped — `quotation._sel_opts()` does not escape and is frozen.
>
> **What was built:** two routes, `/proforma/from-boq/<id>` and
> `/invoice/from-boq/<id>`, under the EXISTING `proforma.create` and
> `invoice.create` — no permission minted; `docs/ACCESS_MATRIX.md` 170 → 172
> endpoints. The *RA · Supply & Installation* chip opens the existing
> `/merged/create`, which was not changed beyond a link back to the BOQ.
> `cascade.py` gained `boqs → proformas / invoices`, so a BOQ with a tax invoice
> under it is never deleted.
>
> **One golden moved, declared:** the printed BOQ's `signature` block, −83
> bytes — exactly the left cell. No other print golden and no page golden moved;
> the PI and TI goldens are byte-identical.
>
> ⚠ **Its commercial status is NOT recorded here** — it was not asked, and how
> it is charged is Manas's call; an agent may not take it, infer it, or extend
> another block's classification onto it. It moves no Phase 3 bar and changes
> no CC-2 item's state.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 21 October 2026, by Manas Gawde — FOUR DOCUMENT DELETES LEAVE THE OWNER TIER · NO CHARGE · POST-GO-LIVE · PARTLY REVERSES THE THIRTIETH BLOCK
>
> *Recorded as the forty-seventh block on `prod/delete-narrowing-21oct` (`c89c173`), live on prod from 21 Oct 2026; renumbered at the merge of 24 Oct 2026.*
>
> **A new block, not an amendment.** The forty-sixth block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped — **the thirtieth block included**, which this one partly reverses
> and does not rewrite. This is the **forty-seventh** occasion. It covers the
> ruling below and nothing else.
>
> #### What prompted it
>
> **A permission that saved and did nothing.** An Owner ticked `boq.delete`,
> `quotation.delete`, `proforma.delete` and `purchase.delete` on the
> **Director** role at `/roles/edit/role-director`, the page reported
> *"Director updated."*, the grant persisted — and the Director it was granted
> to saw no change whatever, because `auth.OWNER_ONLY` refuses those routes to
> anyone outside the Owner tier *after* the permission check has already
> passed, and `can_reach()` then hides the button so there is not even a
> refusal to read. The thirtieth block built that deliberately and said so:
> *"destroying a document is not a checkbox."*
>
> ⚠ **The editor offered the grant anyway.** The same pass that made the tier
> universal also granted those four permissions to Director in
> `auth.BUILTIN_ROLES` "to keep the catalogue honest about which tier the verb
> belongs to", and the role editor draws them as ordinary tickable boxes — it
> marks a permission frozen by `HIDDEN_BLUEPRINTS` or by the approval ladder,
> and it has nothing to say about the Owner tier. So the application stated the
> grant in three places and honoured it in none.
>
> #### The ruling
>
> **1. Four transaction-document deletes leave `auth.OWNER_ONLY`** and are
> gated by their own permission alone: `/boq/delete/<id>`,
> `/quotation/delete/<id>`, `/proforma/delete/<id>`, `/purchase/delete/<id>`.
> A Director holds all four and from today they work. **The thirtieth block's
> rule is not deleted and is not weakened for anything else** — it is narrowed,
> by name, to these four.
>
> **2. `/wo/delete/<id>` follows the PO, and that is not a second decision.**
> The forty-first block, ruling I, fixes a draft work order's access as
> *exactly* the purchase order's, per action. The PO's delete moved, so this
> moved with it.
>
> **3. The Tax Invoice does not move.** `/invoice/cancel/<id>` stays
> Owner-only. A GST series has to run consecutively, withdrawing an invoice is
> the only way to take one back, and that is not a Director's to do.
>
> **4. Nothing else moves.** `ra.delete_ra`, `receipt.delete_receipt`,
> `po_draft.delete_po`, `challan.delete_dc`, `measurement.delete_ms`, the
> employee / attendance / charge records behind the HR wall, and the master
> data every document points at — Project, Spec, Product, Address — are all
> still Owner-only. **Nothing about the HR wall, the measurement cap, the
> approval ladder or `cascade.py` is touched**: `approval.can_modify()` still
> refuses deleting an approved PO when the ladder is on, and every one of these
> routes still prints its transitive closure, counted and by type, before the
> button.
>
> **5. The permission is still the gate.** Taking the Owner tier off a route
> left it gated, not open: a role holding no `*.delete` is refused exactly as
> before. HR, Sales Manager, Purchase Manager and Accountant reach none of the
> five.
>
> #### What I am accepting, stated plainly
>
> **A Director can now destroy a BOQ, and a BOQ is the largest blast radius in
> this application** — its closure takes the RA bills under it, the receipts
> under those, the delivery challans, the measurement sheets and the POs. The
> confirmation page naming that closure is now the only thing between a
> Director and all of it. That is the trade I am making: the four people who
> hold the Director role are the people answerable for these documents, and a
> grant that silently does nothing is worse than a grant that does what it says.
>
> #### What this does NOT license
>
> **No agent may extend this to a sixth endpoint.** `auth.OWNER_ONLY` and
> `auth.PERMISSION_ONLY_DESTROYS` are both pinned by
> `tests/test_owner_only_delete.py`, and every delete route in the live
> `url_map` must sit in one of them — a new one is a decision, and it is mine.
> **`quotation.py` and `product.py` are NOT unfrozen** and were not edited:
> this block changes `auth.py` and three comments, and the quotation's delete
> button already asks `can_reach()`. **No permission was minted, no role
> definition changed, and no route was added or removed** — which is why
> `docs/ACCESS_MATRIX.md` does not move.
>
> **Commercial status: NO CHARGE, by my ruling** — a post-go-live defect fix on
> work already delivered under the thirtieth block, where the application did
> not do what its own three records said it did. It changes no CC-2 item's
> state and moves no Phase 3 bar.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 26 October 2026, by Manas Gawde — A PRELOADED SIGNATURE AND STAMP, A "MAKE" COLUMN ON THE PO AND DRAFT PO, AND NO BROWSER HEADER OR FOOTER ON A PRINTED DOCUMENT · NO CHARGE · POST-GO-LIVE
>
> **A new block, not an amendment.** The fifty-second block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **fifty-third** occasion. It covers the three client
> asks below and nothing else, built in one pass as three commits, each of
> which records its own part of this block.
>
> **Commercial status: NO CHARGE, on Manas's instruction** — three client asks
> after go-live. They change no CC-2 item's state and move no Phase 3 bar.
>
> #### Change 1 — the director's signature and the company stamp, preloaded
>
> **What was asked for:** the director's signature and the round SAMRUDDHI FIRE
> / NAVI MUMBAI stamp, supplied in a Word file (`sign & stamp.docx`, untracked —
> nothing derived from it is committed), stored once at `/settings` by an Owner
> and printed above *Authorised Signatory* on every print, drafts included, of
> the tax invoice (ordinary, RA-generated, raised from a BOQ), the proforma, the
> quotation, the purchase order, the draft PO, the work order and the delivery
> challan — on the challan our side only.
>
> **What was built:** two keys on the company record, `SIGNATURE_IMAGE` and
> `STAMP_IMAGE`, PNG data URIs re-encoded by Pillow (`photo.load(...,
> keep_alpha=True)`, the profile photo's refusals); an Owner-only *Signature &
> Stamp* section on `/settings` — a Director is refused on the POST with a 403
> and is not shown it; and `docsheet._sig_art()` inside the shared
> `sig_block()`. The proforma's and the quotation's hand-written panels were
> wired through `sig_block()` — **the quotation as a SIXTH narrow unfreeze of
> `quotation.py`, inside `view_quotation()` only** (two lines: a function-body
> import and the call that replaced eleven lines of identical markup). With
> neither mark set every printed document is byte-for-byte what it was; **no
> print golden moved**. One page golden moved, declared: `/settings/`'s `main`,
> +2,959 bytes, the Owner-only section and nothing else. No route and no
> permission — `docs/ACCESS_MATRIX.md` does not move.
>
> **Judgement calls — the agent's, each listed in ABOUT.md §2d and §5:**
>
> 1. **The stamp is not fully transparent, and that premise was corrected
>    rather than built on.** Its corners are clear; its disc is opaque white.
>    It is stored exactly as supplied and printed with
>    `mix-blend-mode:multiply`, so the white vanishes over the signature the
>    way paper does under a rubber stamp.
> 2. **The signed panel is exactly as tall as the unsigned one.** A 40 mm
>    signature is ~20 mm tall against the 15 mm gap it fills; at +7 mm the
>    golden quotation's panel fell onto a second page. The art band is 19 mm
>    (~38 mm of signature) and the panel's top margin gives 4 mm back.
> 3. **Every document whose panel is `sig_block()` carries the marks** — the
>    merged RA and the measurement sheet too, which were not named. The BOQ,
>    whose panel is its own, does not.
> 4. **"This is a Computer Generated Document, no signature required"** still
>    prints under the documents that carried it.
> 5. **The Owner check is in the view, on the existing endpoint**
>    (`/users/edit/<id>`'s photo precedent), not a new route in `OWNER_ONLY` —
>    that set is a rule about destroying a document.
> 6. **The local database was seeded through `settings.set_mark()`**, the
>    upload's own writer, by POSTing the cleaned images to `/settings/` as an
>    Owner — not by a write to the row.
>
> #### Change 2 — a "Make" column on the purchase order and the draft PO
>
> **What was asked for:** Make — the brand of an item, "SANT" on a butterfly
> valve — as a free-text, optional field per line on the purchase order and the
> draft PO, on their create and edit forms, printed as a column immediately
> right of "Description of goods", narrow; snapshotted like every other line
> field; carried by every path that builds PO lines; prefilled only from a make
> field the BOQ line or the spec variant already has; an old order with no make
> printing an empty cell, the column never hidden.
>
> **What was built:** `make` on `line_items`, `extra_lines` and the draft PO's
> `items`, absent when blank; a Make box on `/purchase/create`,
> `/purchase/edit/<id>`, `/purchase/from-boq` (the shared picker's new
> `with_make`), `/purchase/from-draft` (opened at the draft line's own), the
> draft PO's create picker and its edit form; **Make** in the column picker of
> both Excel imports that build PO lines (purchase parts, draft PO); the column
> in `docsheet.BUY_COLUMNS` and `po_draft.PO_COLUMNS`, 18 mm, its width riding
> inside the items block.
>
> **Prefill: none, because there is nothing to prefill from.** No BOQ line and
> no spec variant has a make field. The BOQ importer keeps a sheet's Make column
> inside the line's free-text remark ("Make: Jindal"); a remark is not a field,
> so it is not read — ABOUT.md §7 gap 81 records it as a decision to take.
>
> **ONE declared re-baseline, three goldens:** the purchase order's `items`
> (+262 bytes) and the draft PO's `items` (+262 bytes) — **only the table
> blocks**; each recovers its old whole-page digest exactly when the column is
> stripped back out. ⚠ **And `/po/create`'s picker form** (`tools`, `rows`,
> `js`, +828 characters) — not a printed document, but pinned in the same file:
> the draft PO's create form IS the picker, so "Make on the create form" moves
> it, and it too recovers its old blocks exactly with the column removed. No
> `head` block moved anywhere.
>
> **Five existing tests AMENDED**, each with its old assertion kept verbatim:
> the buy sheet's width (9 → 10 columns, `test_po_discount.py`,
> `test_boq_to_po.py`), the header-row and label colspans with a picture
> (`test_line_pictures.py`, two tests), and the extra-part head
> (`test_po_upstream_repeaters.py`).
>
> #### Change 3 — no browser header or footer on a printed document
>
> **What was asked for:** the date and time, URL, title and page numbers that
> Chrome and Edge print at the top and bottom of every page, gone — by setting
> the `@page` margin to 0 in the shared print CSS and re-creating ~10–12 mm of
> margin inside the page on every page, through the mechanism that already
> repeats the letterhead; on every print route; verified in a real headless
> browser with headers and footers left on; our own page numbers only if
> proved.
>
> **What was built:** `docsheet.PRINT_EDGE_CSS` — `@page { margin:0 }`, 10 mm
> on the body's sides, 10 mm on the `.page-frame`'s `<thead>` and `<tfoot>`
> cells, a title band carrying page one's top margin itself, and anything drawn
> above the sheet on a view page withheld from paper. It ends `SHEET_STYLES`;
> `LANDSCAPE_CSS` asks for margin 0; the proforma, the quotation (one line in
> `view_quotation()`, the same narrow unfreeze as change 1) and the BOQ load it
> last. Every sheet keeps its own size and orientation.
>
> **Verified, not assumed:** headless Chrome 155.0.8059.85 and Edge
> 143.0.3650.96, headers and footers on, 23 documents and multi-page variants,
> portrait and landscape: no date, time, `file://` path, title or page counter
> in any PDF's text, nothing within 5 mm of any edge (9.9 mm the closest). The
> same check on the old CSS found all five on every document.
>
> **Page numbers are LOST, and that is recorded rather than worked round** —
> ABOUT.md §7 gap 82. A CSS counter was proved to render with the browser's
> footer suppressed, but only with a non-zero bottom `@page` margin, and it
> runs on across a statutory copy set; neither was shipped.
>
> **ONE declared re-baseline: the stylesheet block (`head`) of every printed
> document**, +953 bytes (+1,057 on the landscape joint sheet) — eleven
> goldens in `tests/test_print_golden.py` and three in
> `tests/test_work_orders.py`. With the edge stylesheet removed every page is
> byte-identical to its capture from before; **no content block moved**.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 27 October 2026, by Manas Gawde — A DOCUMENT NUMBER TYPED BY HAND, FORWARD ONLY, AND A SEARCH ON THE MUSTER · NO CHARGE · POST-GO-LIVE · TWO AUDITS
>
> ⚠ **An UNPUSHED office-PC pass (HSN / Draft PO editing) may hold this same
> number, and the merge renumbers THIS one, exactly as the 24 October merge
> did.** This block is written on `cloud/yogesh-27oct`, branched from
> `antigravity-dev` at `c6a385a`. The office PC carries work that is not in
> this checkout and that will number its own §0 block from the same free slot.
> When the two lines meet, origin's numbers stand and this block moves —
> its content is not altered by a renumbering, and the same applies to the
> §7 gap this pass mints (**gap 83**, the next free number here) and to
> nothing else: this pass mints no §2b G-item, no CC-2 item and no other id.
>
> **A new block, not an amendment.** The fifty-third block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **fifty-fourth** occasion. It covers the four items
> below and nothing else.
>
> **What prompted it:** a client call on **27 October 2026 with Yogesh
> Bankar**, relayed by Manas.
>
> **Commercial status: NO CHARGE for items A and B, on Manas's instruction** —
> post-go-live work against scope already sold. Items C and D are **audits,
> and no code was written for either**. No CC-2 item changes state and no
> Phase 3 bar moves.
>
> #### What is IN this pass
>
> **Item A — a document number typed by hand, forward only.** On the Proforma
> Invoice, the Tax Invoice (**including a TI raised from a BOQ**), the
> Purchase Order (`purchase.py`, the buy-side order) and the Delivery Challan.
> The create form prefills the next auto number; the prefix and the financial
> year are read-only and only the numeric tail can be typed. A number is
> accepted only when it is **strictly greater than the highest ever used** in
> that series — counting cancelled and deleted documents — and keeping the
> prefilled default is always allowed. On save the series advances to
> entered + 1, and a skipped number is never handed out later.
>
> **Item B — a search on the attendance pages.** Filter by worker, by
> project/site and by a date range, with presets for the last 10 days, this
> month and last month; days present, OT hours and the wage per worker, and a
> totals row. Screen only.
>
> #### What is NOT in this pass, and why — each recorded rather than assumed
>
> 1. ⚠ **The DRAFT PO is deliberately OUT of item A.** `po_draft.py` is being
>    edited by the unpushed office-PC pass (HSN / Draft PO editing). Touching
>    it here guarantees a merge conflict in the one file that pass is about, so
>    the draft PO keeps its stored high-water counter untouched. It is the
>    fifth sell-and-buy document a manual number would naturally reach and it
>    is left for whichever line owns `po_draft.py` when the two meet.
> 2. ⚠ **The RA bill's `ra_no` is OUT, and that is structural rather than a
>    scheduling choice.** It is the per-project RA sequence, reset per BOQ by
>    design — `series.py`'s header already refuses it a floor for the same
>    reason. **The measurement sheet, the work order and the quotation are
>    out** too: the first two were not asked for, and `quotation.py` is frozen
>    and its series deliberately carries no floor (the thirty-first block).
> 3. ⚠ **SALARY SLIP / PAYROLL IS NOT IN THIS PASS and is NEW SCOPE.** It was
>    raised on the call and is **to be quoted separately**. Nothing in this
>    pass moves toward it; `attendance.py`'s own standing note that this is not
>    a payroll system is untouched.
> 4. ⚠ **A PDF work order read into a BOQ is NOT in this pass — PENDING CLIENT
>    SAMPLES.** The client has not yet supplied the PDFs. The existing Excel
>    importers are untouched and no PDF reader was added, because a reader
>    written against a shape nobody has seen is a reader that will be rewritten.
> 5. ⚠ **ROUNDING IS UNCONFIRMED, SO IT IS AUDIT ONLY.** The client said
>    *"rounding off is not happening, .50 stays .50"*. What they want instead
>    — a Round Off line, a rupee-rounded grand total, or per-line rounding — was
>    **not established on the call**. Item D is a written audit of what every
>    document does today and **no rounding behaviour was changed anywhere**.
>    Gap 15's rule applies: do not encode a guess about somebody's numbering or
>    their money.
>
> #### Items C and D — audits, report only
>
> **Item C — the access audit.** Which roles hold `admin.roles` and
> `admin.users` by default, and what a Director can and cannot do about users
> and roles, each answered from `auth.py` with the exact URL. ⚠ **Live roles on
> the production box are editable at runtime and may differ from these
> defaults** — the audit says so in terms. Nothing was built from it.
>
> **Item D — the rounding audit.** Quotation, PI, TI, TI from BOQ, RA tax
> invoice (single and merged), PO, Draft PO, DC and Work Order: whether the
> grand total is rounded to the rupee, whether a Round Off line exists, where
> rounding happens and whether it is per line, per slab or grand total.
> **No code was changed.**
>
> ⚠ **The audit found one thing worth the client's attention and it is
> RECORDED, not fixed — ABOUT.md §7 gap 84.** The only rupee rounding in the
> application, `ra.compute_rounding_off()`, uses Python's `round()`, which is
> round-half-to-**even**: a total of 1456.50 prints 1456 and 1457.50 prints
> 1458. It reaches the RA tax invoice and the merged RA, the two documents
> that carry a *Rounding Off* line at all; the other eight do no rupee
> rounding and print the paise they computed. Changing it would move figures
> on bills already issued, so it needs the client's answer and a cut-over
> date, not a one-word edit.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.


> ### ⚠ AUTHORISATION — 29 October 2026, by Manas Gawde — THE PAYSLIP AND THE ATTENDANCE IMPORT · CHARGED NEW SCOPE, PRICE NOT YET AGREED · POST-GO-LIVE
>
> **A new block, not an amendment.** The fifty-fourth block and every block
> before it stand exactly as recorded. This is the **fifty-fifth** occasion.
> It is written **directly on `antigravity-dev`**, on Manas's instruction for
> this cloud session, so it is origin's number. ⚠ **An unpushed office-PC pass
> (HSN / Draft PO editing) may also have written a "fifty-fifth" block; when
> that line meets this one, origin's number stands and the office block moves**
> — the rule the 24 and 27 October blocks already state.
>
> **What prompted it:** the 28 October 2026 meeting with Yogesh Bankar named
> the payslip as the **first priority** and asked for attendance to be
> importable. The client sent both formats on **29 October 2026**: their
> monthly attendance workbook (`ATTENDANCE DATA.xlsx`, September 2026) and
> their payslip (`Salary Slip Format.xlsx`). Neither file is committed —
> both carry staff names and wages.
>
> **Commercial status: CHARGED — NEW SCOPE.** Manas told the client so on the
> 27 and 28 October calls. **The price is not yet agreed**, and this pass is
> built ahead of an agreed price at Manas's direction. It is not a §0
> no-charge exemption and must not be cited as one.
>
> #### What is IN this pass
>
> 1. **Two more day statuses on the muster (C5): HALF DAY and PAID LEAVE.**
>    The client's sheet marks 1, 0.5 or 0 per day, and records paid leave as a
>    cell comment ("GANPATI PAID LEAVE") on a 1. A half day earns half the day
>    rate; paid leave earns a full day and no overtime; overtime is paid on a
>    present or a half day only. ⚠ **Beyond CC-2**: C5's bullets say 0 or 1.
>    Recorded in PROGRESS.md §4c's sense — nobody may cite it as CC-2 work.
>    The arithmetic stays in `attendance.py`: a share-of-a-day table, no new
>    literal in the calculation path, the OT multiplier still the setting.
> 2. **A pay ledger** (`pay_entries`): advances, travel, loans given, loan
>    deductions and an opening loan balance, dated, per employee. ⚠ **The loan
>    balance is DERIVED by summing and never stored**, `ra.claimed_by_line()`'s
>    rule and the receipts ledger's. A deduction larger than the balance
>    **warns and never blocks**, as an overpayment on a receipt does.
> 3. **A monthly payslip** (`payslips`), one per employee per month, Draft →
>    Issued → Cancelled. It **snapshots** every figure at create and prints
>    from its own rows only (§1.2). The wage comes from `attendance.py`'s one
>    wage path — `payroll.py` is the **third** module allowed to import it and
>    may not reach `cost_of()`, `ot_amount()` or `day_rate_of()`.
>    Printed on the shared sheet (`docsheet.py`), in the client's own layout:
>    earnings left, deductions right, net, in words, Prepared By / Received By.
> 4. **Import the client's monthly attendance workbook**: upload → a preview
>    that changes nothing → commit. Every record carries the import's batch id
>    and a month imported once is refused until that import is removed.
>
> #### Manas's rulings, 29 October 2026 (asked and answered, not inferred)
>
> - **Advance bigger than the wages:** the slip pays ₹0 and the shortfall is
>   **carried** — issuing the slip writes an advance dated the 1st of the next
>   month. Cancelling the slip removes it, and is refused once the next
>   month's slip is issued.
> - **The import brings the money columns too**: the day rate fills a BLANK
>   rate only (a difference is shown, never applied unticked); ADV, EXTRA EXP
>   and LOAN become that month's ledger entries; BALANCE LOAN seeds an opening
>   loan only for somebody with no loan entries yet.
> - **Day rate only.** No monthly-salary mode — the 30 August correction stands.
> - **Net pay is rounded to the nearest rupee, half UP**, with a Round Off
>   line, and the amount in words is the rounded figure. ⚠ This is the
>   payslip's own rule and changes nothing on any other document — gap 84
>   (the RA's half-to-even) is untouched and still needs the client.
>
> #### Decisions taken in this pass, each declared
>
> - **Their slip's two bugs are FIXED, not copied.** PF / ESIC / PT / MLWF are
>   missing from their Total Deduction formula, and their loan cells point at
>   the wrong columns. Here Loan = owed before this month, Loan Deduction = this
>   month, Loan Balance = the first minus the second; and a statutory figure
>   typed on a draft slip IS deducted. ⚠ **None of the four is COMPUTED** —
>   HR types them; MG/SF/2026-02 §5 leaves statutory matters with the client
>   and that is unchanged.
> - **Overtime pays at `settings.ot_multiplier()`**, not a literal 1×. The
>   client's figure is the setting's default, so their slip reproduces exactly.
> - **No new employee code.** The master's existing optional `code` is printed;
>   two people with one short name ("GUDDU" / "GUDDU KUMAR") are kept apart by
>   the import's own matching, which is exact and never fuzzy.
> - **Three destroy routes go in `auth.OWNER_ONLY`**: deleting a pay entry,
>   removing an import, and — by the same reasoning — nothing else. They sit
>   with `attendance.delete_attendance` and `charge.delete_charge`, the records
>   behind the HR wall. ⚠ This means only the Owner (Manas) can remove a wrong
>   import on the client box today; a Director cannot. Reversible in one line,
>   and named in the report so the client's answer can move it.
> - **Five permissions, granted exactly where `attendance.*` is**: Owner,
>   Director, HR (B4's wall). `payroll.view`, `payroll.edit`, `payroll.issue`,
>   `payroll.import`, `payroll.delete`.
> - **No nav entry.** Payroll is reached from the muster (`/attendance/`), as
>   the search page is, so no print golden moves.
>
> #### What is NOT in this pass
>
> 1. ⚠ **The client's real October master is not in hand.** Their payslip
>    links to `HR MASTER FOLDER/ATTENDANCES/ATTENDANCE SHEET.xlsx`, tab
>    *October*, 31 days and more columns than the file they sent. The importer
>    finds every column by its header text and accepts 28–31 days for that
>    reason; it has only been run on the September sheet.
> 2. ⚠ **Opening loan balances are the client's figures and are unconfirmed**
>    (the largest is ₹84,409). Three rows deduct a loan with no balance at all.
>    Questions for HR, not decisions for this pass.
> 3. No bank file, no PF/ESIC return, no statutory register, no minimum-wage
>    check. Payslip only.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 29 October 2026, by Manas Gawde — A BIGGER SF MARK ON EVERY PRINTED DOCUMENT, AND A DIRECTOR'S PER-PERSON ACCESS PAGE · NO CHARGE · POST-GO-LIVE
>
> **A new block, not an amendment.** This is the **fifty-sixth** occasion,
> written directly on `antigravity-dev` like the fifty-fifth. The unpushed
> office-PC pass rule stated there applies here too.
>
> **What prompted it:** the 28 October 2026 meeting with Yogesh Bankar (the
> logo, and "a separate permissions page for the Director where the Owners are
> not listed, so the Director handles permissions for his own employees"), and
> the 27 October call ("his own control over granting / blocking access").
>
> **Commercial status: NO CHARGE**, on the 28 October list Manas recorded as
> free.
>
> #### What is IN this pass
>
> 1. **The SF mark 1.5× on the letterhead banner.** Manas's choice between
>    the mark alone and the whole banner: the mark alone, redrawn from
>    `assets/logo.png` into the white the old one left. **The banner's size
>    does not change**, so the 130 mm width chosen on 21 October — a page-count
>    decision — stands, and no document gains a page. Every print golden's
>    letterhead moves and nothing else; that is a declared re-baseline.
> 2. **Per-person access (Manas's choice B over editing the staff roles).** A
>    login may carry its own ALLOW and BLOCK lists on top of its roles:
>    effective permissions = the roles' union, plus the allowed, minus the
>    blocked. A page, `/access/`, under the existing `admin.users`, lists the
>    staff logins and edits those two lists.
>
> #### The rules of the per-person lists, each declared
>
> - **Nobody on the page may be an Owner or a Director**, and the viewer is
>   never on it. "Owners are not listed" is the client's; leaving Directors off
>   too is this pass's reading of "his own employees" — two Directors could
>   otherwise block each other. One constant, reversible.
> - **A Director may ALLOW only what he holds himself**, and **never an
>   `admin.*` permission** — the person page cannot mint an administrator.
>   BLOCK may take any non-admin permission. A hidden module's permissions
>   are shown disabled, as on `/roles/edit`.
> - ⚠ **Allowing a delete does not get past `auth.OWNER_ONLY`.** The Owner
>   gate is checked on top of the permission and is untouched.
> - ⚠ **CC-2 B3 is NOT overridden.** "A Director cannot alter role
>   definitions" still holds: `/roles` stays Owner-only and no role changes.
>   The lists sit on the USER.
> - Every change is appended to the login's own `access_history` — who, when,
>   what was allowed and blocked — and never edited.
> - ⚠ **`docs/ACCESS_MATRIX.md` is a grid of ROLES and cannot show a person's
>   list.** It says so in its header, and `/access/<id>` shows a login's
>   effective permissions from the same resolver the gate uses.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 29 October 2026, by Manas Gawde — THE SF MARK 1.5x ON SCREEN · NO CHARGE · POST-GO-LIVE
>
> **A new block, not an amendment.** This is the **fifty-seventh** occasion,
> written directly on `antigravity-dev` like the fifty-fifth and the
> fifty-sixth. The unpushed office-PC pass rule stated in the fifty-fifth
> applies here too.
>
> **What prompted it:** the client (Samruddhi Fire) found the logo small
> "wherever the logo shows up". The fifty-sixth block's item 1 answered that
> for PAPER only: the SF mark inside the printed letterhead banner was made
> 1.5× (`ff7e956`). The screen was not touched by it.
>
> **Commercial status: NO CHARGE**, the same 28 October list as the
> fifty-sixth block.
>
> #### What is IN this pass
>
> 1. **Every on-screen SF roundel, 1.5×.** The rail's brand mark (28 → 42 px),
>    the top bar's mark beside the wordmark (26 → 39 px), the login and
>    first-run setup card (42 → 63 px) and the Market News page's bar
>    (26 → 39 px) — each `branding.logo_img()` call and the CSS rule that sizes
>    it, together.
> 2. **The public landing page's header mark, 1.5×** (`deploy/landing/index.html`,
>    44 → 66 px, and 36 → 54 px under its 400 px breakpoint). The file in git
>    does not change the live page: the production copy at
>    `/var/www/samruddhi-landing/` is a separate file that the next deploy
>    copies over, as DEPLOY.md says.
>
> #### What is NOT in it
>
> - **No printed document moves.** The banner was the fifty-sixth block and
>   stays as `ff7e956` left it; `branding.letterhead_top()`'s text fallback
>   (`logo_img(56, doc=True)`) is print-only and is not touched. Every print
>   golden must hold byte-for-byte; one that moves stops the pass.
> - **No new artwork.** The screen roundel is still `assets/logo-64.png`,
>   inlined on every page; a larger source would add weight to every page and
>   is a separate decision.
> - Every screen golden's `chrome` block moves (the rail and top bar draw the
>   mark) and every page's `shell` block moves (the two CSS rules). That is a
>   declared re-baseline, proved by reverting the size numbers alone.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 28 October 2026, by Manas Gawde, relaying Yogesh Bankar — THE PROJECT PAGE BECOMES THE JOB'S OWN PAGE: IT CREATES ITSELF FROM THE BOQ, TAKES ITS LABOUR AND ITS LOOSE DOCUMENTS, SHOWS ITS PROFIT WITH PICTURES, AND THE RA SET IS ONE CLICK · NO CHARGE · POST-GO-LIVE
>
> **A new block, not an amendment.** The fifty-seventh block and every block
> before it stand exactly as recorded. This is the **fifty-eighth** occasion,
> written directly on `antigravity-dev` like the fifty-fifth, the fifty-sixth
> and the fifty-seventh. The unpushed office-PC pass rule stated in the
> fifty-fifth applies here too: origin's number stands and an office block
> carrying the same number moves.
>
> **What prompted it:** the **28 October 2026 meeting with Yogesh Bankar**,
> relayed by Manas Gawde. Two of that meeting's findings were already answered
> as defects against delivered scope and needed no block — documents raised
> from a BOQ not appearing on its project, and BOQ revisions being added
> together (`a6ab6c4`, 28 October 2026). **This block covers the rest of that
> list**, which is new behaviour rather than a defect and therefore needs
> recording:
>
> 1. the project should **make itself** when a BOQ is written, instead of
>    being opened by hand first and picked afterwards;
> 2. the **labour** marked at a site should land on that site's project
>    without anybody tagging it;
> 3. a purchase order, proforma, work order or charge that was **never raised
>    from a BOQ** should be attachable to a project by hand;
> 4. the **profit and loss** should be one click from wherever the job is
>    being looked at;
> 5. it should be **drawn**, not only tabulated — *"I want to see where the
>    money went"*;
> 6. an **RA bill should be one click from the schedule**, for supply, for
>    installation, or for both at once, and should not be held up waiting for
>    a delivery challan or a measurement sheet to exist first.
>
> **Commercial status: NO CHARGE**, the same 28 October list as the
> fifty-sixth and fifty-seventh blocks. It is not a §0 no-charge *exemption*
> either — §0 exempts defect and reachability fixes against scope already sold
> under MG/SF/2026-01, and items 1 to 6 above are neither. Manas's decision is
> that they go in at no charge; that is a commercial decision he is entitled
> to take and this is the record of it, not a precedent.
>
> #### MARGIN AND PROFIT ON THE PROJECT PAGE AND THE DASHBOARD — AUTHORISED BY NAME
>
> ⚠ **`projectview.py`'s prohibition is amended by this block, and this is the
> sign-off it asks for.** The §0 **forty-seventh** block (8 October 2026)
> lifted it *"for one panel and for no other"* — the Profit & Loss panel. The
> client has now asked for the same figures **drawn** on that page and
> **summarised on the dashboard**, so the lift is widened by exactly that much
> and no further:
>
> - the Profit & Loss panel may carry **charts of its own figures** (a
>   waterfall of the money and a progress spider), because a picture of a
>   number the panel already prints is the same disclosure, not a new one;
> - the **dashboard** may carry **one compact row per project** showing that
>   project's margin, gated by the same `project.pnl` permission;
> - **every other panel on `/projects/view` stays under the prohibition word
>   for word.** No revenue total, no cost total, no margin, no profit, no net
>   and no balance anywhere but the P&L panel, and `_sum_cell()` still adds one
>   panel's own column and never two.
>
> ⚠ **Nothing printed gains a margin.** The project page has no print route
> and is not to get one in this pass; the charts are **screen only** and no
> printed document moves.
>
> #### What is IN this pass
>
> 1. **The project makes itself from the schedule.** `/boq/create`'s *File
>    under project* picker defaults to **New project from this BOQ** — name
>    taken from the BOQ's project name, client from the account name, and the
>    normalised name stored so the same job spelled two ways is **one**
>    project and not two. Picking an existing project, or none, still works
>    exactly as before. ⚠ **A revision never makes a second project**: it
>    lands on its chain **root's** project, and attaching or moving one
>    revision moves the whole chain, which is what attach and detach have
>    always done.
> 2. **Labour lands on the project by itself.** The project page shows what
>    each worker cost and what they cost in total — day rate and overtime,
>    through `attendance.cost_of()` and nothing else, ever. ⚠ **Markings whose
>    site maps to no project are COUNTED and named on an amber line**, never
>    dropped: a wage bill that is quietly short is worse than one that says
>    how short it is.
>    ⚠ **An ADVANCE IS NOT A COST.** It is cash handed over ahead of the
>    wages, and the wages are the cost. The P&L subtracts **wages earned** and
>    an advance outstanding is shown as an **information line beside** it,
>    never subtracted a second time. Manas's call, recorded here because
>    getting it the other way round would overstate every project that pays
>    its men in advance.
> 3. **A loose document can be filed by hand.** *Attach document* on the
>    project page offers the purchase orders, proformas, work orders and
>    charges that are **on no project**, and detaches them again. ⚠ **A
>    document that derives its project from a BOQ is REFUSED, and the refusal
>    says why** — it follows its schedule (`pnl.project_of()`, the §0
>    forty-seventh and the 28 October defect fix), and a hand tag that
>    disagreed with its BOQ would be a second answer to a question that has
>    one. A tax invoice still inherits through its proforma **at read time**
>    and nothing is written on it. Every attach and detach is written on the
>    document's own trail — who, when, from which project, to which.
> 4. **The profit and loss is one click.** A **P&L** link per project on the
>    dashboard and on the `/projects` register, straight to the panel, gated
>    by the existing `project.pnl`. The panel itself gains: money
>    **collected** and **outstanding**, the **cost tagged to no project**
>    shown on the page rather than only under the register, the **actual
>    margin** against the **planned** one, and a **coverage** line — *"n of m
>    BOQ lines have a purchase order"* — so a project that has simply not
>    bought anything yet is never read as a profitable one.
> 5. **It is drawn.** A **waterfall** from the BOQ value down through each
>    cost head to the margin, with a negative drawn below the axis, and a
>    **progress spider** on five 0–100% axes: supply dispatched, installation
>    measured, billed, collected and cost covered by a purchase order. ⚠
>    **Each chart carries a plain-text table of the same numbers underneath
>    it**, because an SVG that fails to draw must not take the figures with
>    it, and a reader using a screen reader is owed the numbers and not a
>    picture.
> 6. **The RA set is one click from the schedule, and the proof document is no
>    longer a prerequisite.**
>    - *Raise RA* on `/boq/view` offers **Supply**, **Installation** and
>      **Both**. **Both** writes the supply leg, the installation leg and the
>      merged RA over them in **one POST, atomically**: if either leg would
>      breach the over-claim guard, **nothing at all is written** and the
>      refusal names the line.
>    - ⚠ **Legs raised that way carry NO tax invoice number of their own and
>      cannot print as a tax invoice alone. Only the merged RA carries one.**
>      Rule 46 and GSTR-1 must never see a phantom invoice, and three serials
>      over one billing is exactly that. The guard, the `ra_no` series and the
>      two-leg model are **untouched**.
>    - The RA register shows the combined bill as **one row with its legs
>      collapsed under it**, and cancelling it cancels all three and releases
>      whatever they consumed.
>    - **A delivery challan or a measurement sheet is no longer required
>      before a claim.** ⚠ **Only the PREREQUISITE REFUSAL is relaxed
>      (`ra._c1_refusal()`). The measurement CAP still binds exactly as it
>      does today:** where an approved measurement sheet exists on the chain,
>      `ra.overclaims()` caps the installation claim at the **measured**
>      quantity; where none exists it caps at the **BOQ** quantity, which is
>      the grandfather path that already exists and is **not touched**. Supply
>      still caps at the BOQ quantity, cumulatively, and unbilled challans are
>      offered as an **optional prefill**. **The form says which cap applies.**
>
> #### What is NOT in it
>
> - **No change to the over-claim guard, the `ra_no` series, the leg model,
>   the merged RA's own series or the measurement ceiling.** Item 6 above adds
>   a way to reach them, not a second set of rules.
> - **No second wage formula.** Every figure of labour anywhere in this pass
>   comes through `attendance.cost_of()` / `labour_cost_of()`, which is the
>   fifty-fifth block's rule and this block does not relax it.
> - **No stored margin, no stored total, no stored cumulative quantity and no
>   stored loan balance.** Everything in items 4 and 5 is derived when the page
>   opens, as `pnl.py` has been since the forty-seventh block.
> - **A draft PO / product inquiry is still an INTENT and never a cost**, and
>   only a real `purchase.py` order counts.
> - **No estimate blended with an actual.** The two are set beside each other
>   and the difference is named; neither is folded into the other.
> - **No print golden moves**, and no printed document changes in any way.
> - **No MySQL, and no migration run.** There is no database on the machine
>   this pass was built on, so nothing was migrated and **no backup was
>   taken because none was possible**. Anything that would need existing rows
>   rewritten ships as an idempotent tool with `--dry-run` and is **not run**.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 29 October 2026, by Manas Gawde — TWO LISTS IN ONE PASS: THE 26 OCTOBER RULINGS REBUILT FROM NOTHING (HSN FILL-BLANKS-ONLY, FULL PRODUCT-INQUIRY EDITING, MAKE OFF THE BOQ REMARK, THE SIGNED SHEET DROPS ITS COMPUTER-GENERATED LINE) AND THE 28 OCTOBER LEFTOVERS THAT WERE WAITING ON THEM (THE DRAFT PO BECOMES "PRODUCT INQUIRY", NAMED REUSABLE PICTURES, A UNITS DROPDOWN WITH ITS UQC, AND A BOQ REVISION NUMBERED OFF ITS ROOT) · NO CHARGE · POST-GO-LIVE
>
> **A new block, not an amendment.** The fifty-eighth block and every block
> before it stand exactly as recorded, and none has been edited, reformatted or
> re-scoped. This is the **fifty-ninth** occasion, written directly on
> `antigravity-dev` like the fifty-fifth through the fifty-eighth.
>
> #### ⚠ THE OFFICE-PC PASS THIS BLOCK WAS WAITING FOR DOES NOT EXIST
>
> The fifty-fourth block (27 October) left the draft PO out of the hand-typed
> document number because *"`po_draft.py` is being edited by the unpushed
> office-PC pass (HSN / Draft PO editing)"*. The fifty-fifth, fifty-sixth,
> fifty-seventh and fifty-eighth each repeated the rule that when that line
> met this one, **origin's number would stand and the office block would
> move**. ABOUT.md §7 gaps 83 and 84 each carry a note that their number may
> move at that merge.
>
> **There is no such pass.** Manas confirmed on 29 October 2026 that the
> office-PC work was lost and never pushed. Part A below is therefore **built
> fresh on this line**, not merged, and the four documents that were holding a
> place open for it are released:
>
> * **no block number moves.** This is the fifty-ninth and nothing before it
>   is renumbered;
> * **gaps 83 and 84 keep the numbers they have.** Their "this number may move
>   at a merge" notes are now spent and say so;
> * **the one thing 1fdc09e DID land is reused, not rebuilt.** That commit
>   (28 October 2026, already on this line) made HSN editable on an issued
>   purchase order's item lines and wrote the rule down as
>   `purchase.hsn_editable()`. **A1 below generalises that one predicate; it
>   does not write a second one.**
>
> **What prompted the two lists:** Part A is **Manas's own rulings of 26
> October 2026**, taken alongside the three asks the fifty-third block covers
> and built on the machine whose work was lost. Part B is the remainder of the
> **28 October 2026 meeting with Yogesh Bankar**, relayed by Manas — the items
> that were deferred because each of them lands in a file Part A was expected
> to be rewriting.
>
> **Commercial status: NO CHARGE, on Manas's instruction** — the same standing
> as the fifty-third, fifty-sixth, fifty-seventh and fifty-eighth blocks. It
> is **not** a §0 no-charge *exemption*: §0 exempts defect and reachability
> fixes against scope already sold under MG/SF/2026-01, and nothing below is
> one. No CC-2 item changes state and no Phase 3 bar moves.
>
> ---
>
> ### PART A — the 26 October 2026 rulings, rebuilt
>
> #### A1 — HSN is editable, and the rule is FILL BLANKS ONLY
>
> **What was asked for:** an HSN can be added or corrected on a BOQ line, on a
> Specification Library entry, on every **draft** document that has lines, and
> on an **issued tax invoice** — the ordinary one, an RA bill's tax invoice and
> a tax invoice raised straight from a BOQ. The rule is the same everywhere and
> it is the one 1fdc09e already wrote down: **any HSN while the document is a
> draft; once it is issued only a BLANK HSN may be filled.** A printed HSN is
> never overwritten, the server refuses a changed value and writes nothing, and
> **every fill on an issued document goes on that document's own trail — who,
> when, which line, what value.** A Specification Library HSN fills blanks on
> lines raised *later* and never reaches a document already written.
>
> **One shared predicate**, so the box a page draws and the refusal the POST
> gives can never disagree. `purchase.hsn_editable()` becomes the general rule
> in the new leaf `hsnfill.py` and `purchase.py` reads it from there; the
> predicate's answer for a purchase order is unchanged, which is what keeps
> `tests/test_po_hsn_edit.py` green with its assertions as they stand.
>
> **A blank HSN prints a DASH, not the amber chip** — and this is an
> **intended print change**, the only one in Part A besides A4. ⚠ `B.field()`'s
> amber *add HSN* chip is for a statutory detail the company has not filled in
> at `/settings`; a line's missing HSN is now fillable on the document itself,
> so the chip was telling a customer about a box the reader can no longer reach
> from where the chip is drawn. **On screen, and never on paper, a small note
> names the lines that have none** and links to where they are filled.
>
> #### A2 — the Product Inquiry is fully editable until it is converted
>
> **What was asked for:** every field and every line of an unconverted draft
> PO is editable — add a line, remove a line, quantity, make, HSN, unit,
> description, vendor, dates, terms. **Locked once it has been converted into
> a real purchase order**, and locked on the POST as well as hidden on the GET:
> a form that is merely not drawn is not a lock.
>
> ⚠ **RATE IS THE ONE FIELD ON THAT LIST THAT IS NOT BUILT, and the conflict
> is recorded rather than resolved quietly.** `po_draft.py` has carried
> `PRINT_RATES = False` since it was written: the rates on this document are
> **blank by design** because the supplier fills them in, and its docstring
> says *"nothing on it may read a buy rate from anywhere"* — there is a test
> for that, and the BOQ's own `supply_rate` is what it is protecting the
> document from. B1 below renames the document **Product Inquiry**, which is
> what it has always been. Manas's answer, put to him with the conflict named:
> **no rate box; the printed Rate column stays empty.** Every other field on
> the list is editable.
>
> **The number keeps its existing rules** — one global series, FY-less, and a
> number is never released (`po_draft.next_ref()`, the fifty-fourth block's
> own carve-out). An edit never reissues one.
>
> #### A3 — Make prefills from the BOQ line
>
> **What was asked for:** on the real purchase order and on the Product
> Inquiry, the per-line **Make** prefills from the BOQ line, parsed out of the
> remark the Excel import writes. Parse **only a clear explicit pattern that
> is actually in the import code and in the fixtures** — otherwise leave the
> box blank. **Never guess.**
>
> **This closes ABOUT.md §7 gap 81, which was OPEN BY INSTRUCTION.** The
> fifty-third block's change 2 said in terms: prefill from a make **field** on
> the BOQ line or the spec variant, and neither has one, so every Make box
> opens blank — *"Reading it would be one function over the remark, with the
> risk that a hand-typed remark containing 'Make:' is taken as one; that is a
> decision, not a fix."* **This block is that decision.** The pattern read is
> `boqimport._with_make()`'s own output and nothing wider; a prefilled box is
> marked as a prefill on the form and is editable, so a wrong read costs a
> keystroke and never a document.
>
> #### A4 — a signed sheet stops saying it is not signed
>
> **What was asked for:** where a signature or a stamp has been set at
> `/settings`, **"This is a Computer Generated Document, no signature
> required" is hidden** on every document that prints them.
>
> **An intended print change, and the fifty-third block's own fourth
> judgement call is reversed by name.** That block recorded *"'This is a
> Computer Generated Document, no signature required' still prints under the
> documents that carried it"* — which put a sentence saying the sheet is
> unsigned directly under a signature and a company stamp. One place:
> `docsheet.sig_block()`, which already knows whether the art is there.
>
> ⚠ **With neither mark set, every document still prints byte-for-byte what it
> prints today**, which is what keeps every pinned golden still: the goldens
> are captured against a store with no marks. **The joint measurement sheet
> keeps its signature and stamp** — it never passed
> `computer_generated=True`, so it never carried the line and loses nothing.
>
> ---
>
> ### PART B — the 28 October 2026 leftovers
>
> #### B1 — the Draft PO is called "Product Inquiry"
>
> **DISPLAY ONLY, and that is the whole of the ruling.** Labels, headings,
> navigation, the **printed title**, the register and the dashboard card. The
> module name, the collection key `purchase_orders`, every URL under `/po/`
> and every stored field name are **unchanged**, so no data moves, no link
> breaks and no bookmark dies. ABOUT.md says so in terms.
>
> ⚠ **The printed title moves** — `DRAFT PURCHASE ORDER` becomes
> `PRODUCT INQUIRY`. That is an intended print change and the `/po/print`
> golden moves with it.
>
> #### B2 — named, reusable pictures on the Product Inquiry and the real PO
>
> **What was asked for:** pictures addable from the create form, optional;
> **each picture has a NAME, printed under it**; pictures kept in a **library
> keyed to the item** — the spec id where there is one, otherwise the
> normalised description — so the next document for the same item **offers
> that picture preselected**.
>
> **Built on the existing feature, not beside it.** `lineimage.py` (the
> fiftieth block's leaf) already content-addresses a picture by the sha256 of
> its own bytes and writes it under `attachment.root()`. The library is a
> **name and an item key over those same ids** — no second store, no base64 on
> a record. §3 *Line pictures* is unchanged; the library is its own collection.
>
> ⚠ **THE CREATE FORM OFFERS THE LIBRARY, IT DOES NOT CARRY FILE BOXES — and
> the fifty-third-block reasoning it respects is quoted rather than
> rediscovered.** The forty-ninth block's first judgement call recorded that
> pictures live on each document's own Pictures page *"not as a file box on
> the create and reprice forms"*, because **nginx refuses a request over 8 MB
> with its OWN 413 page** (DEPLOY.md) and a phone photo is 3–5 MB, so a form
> carrying several file boxes fails on the second picture with nothing of ours
> on screen — and a browser cannot refill a file box, so every refused save
> would empty them all. Manas's answer, put to him with that named: the create
> form gets a **per-line dropdown of the named pictures already in the library
> for that item, preselected to the one last used** — no file bytes in the
> POST, so the limit is never approached, and *"the next document for the same
> item offers that picture preselected"* is satisfied exactly. **New uploads,
> with their name, happen on the Pictures page**, which is what registers one
> into the library.
>
> #### B3 — a units dropdown, with the GST UQC behind it
>
> **What was asked for:** every line-item form gets a dropdown — **Nos
> (default)**, Mtrs, Kg, Set, Lot, Sq Ft, Sq M — with **custom units addable
> at `/settings`**. Each unit stores a **display label and its GST UQC code**:
> `NOS`, `MTR`, `KGS`, `SET`, `SQF`, `SQM`, and **Lot and every custom unit
> map to `OTH`**. **Existing free-text units stay exactly as they are.** A
> `--dry-run` cleanup tool maps the old strings (`nos`, `Nos.`, `mtr`,
> `Mtrs`…) onto the new units and **is not run.**
>
> ⚠ **The list lives in a LEAF, `units.py`, and not in `settings.py`** — for
> the reason `series.py` exists: **`boq.py` may not import `settings.py`**
> (`tests/test_import_directions.py` refuses the arrow), and the BOQ's own
> line editor is the most important form the dropdown has to reach. The leaf
> imports `store` and reads `STORE["settings"]` directly; `settings.py` owns
> the page that edits the record, the leaf owns the rule.
>
> ⚠ **`quotation.py` and `product.py` are FROZEN (INTRODUCTION.md §7) and are
> NOT edited, so their unit fields do not get the dropdown.** The catalogue is
> hidden from everybody anyway (`auth.HIDDEN_BLUEPRINTS`). This is recorded
> rather than worked around: a sixth narrow unfreeze needs its own §0 block
> naming the function, and a units dropdown is not a security fix.
>
> #### B4 — a BOQ revision is numbered off its root
>
> **What was asked for:** a new revision is numbered `<root ref>/1`, `/2` —
> `SF/BOQ/26-27/0019/1` — and **no longer takes the next number in the
> series**. **Printed BOQs, and anything citing the BOQ, show the root ref
> without the suffix; screens show the suffix.** **Existing revisions keep
> their numbers and no history is renumbered.** Stored refs stay unique.
> **Duplicate-BOQ detection and the supersedes logic are unaffected, and tests
> prove both.**
>
> ⚠ **This is the other half of the 28 October finding the fifty-eighth block
> named.** `a6ab6c4` fixed revisions being *added together* on the project
> page; this fixes them *consuming a fresh series number each time*, which is
> what made a chain of three revisions look like three separate schedules in
> the client's own book.
>
> ⚠ **A revision raised before this pass is a CLOSED HISTORICAL SET.** Its ref
> is a series number and stays one; it is never rewritten, and the root-ref
> display reads such a ref through unchanged, suffix-less, because it has no
> suffix to strip.
>
> ---
>
> #### What is NOT in this pass
>
> - **No rate on the Product Inquiry** — A2 above, Manas's answer with the
>   conflict named.
> - **No hand-typed number for the Product Inquiry.** The fifty-fourth block
>   left it out only because this pass was expected to be rewriting
>   `po_draft.py`; **the reason it stays out is now its own**, and it is
>   `next_ref()`'s stored global counter, which the fifty-fourth block's
>   forward-only validator has no scan to check against. It needs the client's
>   answer about their paper book, which is gap 15's rule.
> - **No change to `_hsn_cell()`'s rule for a statutory identity field.**
>   `B.field()` keeps the amber chip everywhere else it is used; only the HSN
>   cell stops using it.
> - **No second HSN predicate.** A1 generalises the one 1fdc09e wrote.
> - **No renumbering of any existing document**, BOQ revisions included.
> - **No change to the over-claim guard, the measurement ceiling, the `ra_no`
>   series, the leg model or the merged RA's series.**
> - **No `/templates`, no `/static`, no CDN and no new dependency.**
> - **`quotation.py` and `product.py` are NOT edited** and no sixth unfreeze
>   is opened.
> - **No MySQL, and no migration run.** There is no database on the machine
>   this pass was built on, so nothing was migrated and **no backup was taken
>   because none was possible.** B3's unit cleanup ships as an idempotent tool
>   with `--dry-run` and **is not run.**
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 31 October 2026, by Manas Gawde — THE PURCHASE ORDER'S EMPTY ITEM DROPDOWN: THE SPECIFICATION LIBRARY AND THE BOQ ITEMS ON `/purchase/create` · CLIENT-BLOCKING DEFECT · HOTFIX · NO CHARGE · POST-GO-LIVE
>
> **A new block, not an amendment.** The fifty-ninth block and every block
> before it stand exactly as recorded. This is the **sixtieth** occasion.
>
> **What happened.** On a call on 31 October 2026 the client (Yogesh) raised a
> purchase order on prod and found *Items ordered → Select item* EMPTY. That is
> the twenty-eighth block's change 3 working as written: the catalogue was
> hidden on 12 September and `/purchase/create`'s rows were emptied with it
> (ABOUT.md §7 gap 38), but nothing replaced them — the quotation got the
> Specification library, the purchase order got only the extra free-text
> parts. **It is a defect in OUR 11–12 September design, not a client ask**,
> which is why it is no charge.
>
> **What the client asked for, on the call:** the dropdown filled from the
> **Specification library** and from **the BOQs**, as two separate options;
> whatever is added to a BOQ to appear there permanently; and the library to
> tell MS / GI / seamless pipe, Dia vs NB and wall thickness apart.
>
> **What was decided (Manas, 31 October 2026):**
>
> 1. **Spec picker + free text.** The library in the catalogue's place while it
>    is hidden; the extra parts stay as the way to write anything in neither.
> 2. **The rate prefills from the SUPPLY BASE RATE, editable** — the cost
>    basis, the same rule as the PO raised from a BOQ.
> 3. **The BOQ items are READ DIRECTLY from the current BOQs.** Nothing is
>    written into the library: **the 1 October review-and-tick rule stands**
>    (a BOQ item reaches the library only when someone ticks it).
> 4. **A structured library — material, NB vs OD, thickness as real fields,
>    deduplicated on them — is a separate pass, FREE, and NOT built here.**
>    Until it exists the BOQ items are deduplicated on EXACT text only, and
>    deliberately never merge Dia with NB (150 NB is 168.3 mm OD).
> 5. **Hotfix to prod now**, not held for the consolidated deploy.
>
> **How it ships — a judgement call by the agent, declared, not Manas's
> ruling:** built on the branch `hotfix/po-item-picker` off `c6a385a`, so prod
> can fast-forward to it WITHOUT the 34 outstanding commits in
> `docs/PENDING_DEPLOY.md` (and their role reconcile), then MERGED into
> `antigravity-dev` so the next consolidated deploy still fast-forwards. If
> prod is at `3d4692c` the three fifty-third-block commits ride along; Manas
> had already chosen to deploy those on 27 October.
>
> **What was built:** the leaf `buypick.py` (ABOUT.md §5 `/purchase`, *The
> item picker*). The catalogue rows, the extra parts, the PO raised from a BOQ
> or converted from a Product Inquiry, the reprice form, every print and every
> stored figure are unchanged. A picked line is a SNAPSHOT carrying `src_*`
> reference keys — never `line_id`, so it never counts as PO coverage of a
> schedule it was not raised against.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 31 October 2026, by Manas Gawde — EVERY SAVED BOQ'S ITEMS JOIN THE SPECIFICATION LIBRARY, AND A ONE-TIME BACKFILL OF THE BOQS ALREADY ON THE BOX · NO CHARGE · POST-GO-LIVE
>
> **A new block, not an amendment.** The sixtieth block stands exactly as
> recorded. This is the **sixty-first** occasion.
>
> **What prompted it:** a second call with Yogesh on 31 October, after the
> sixtieth block went live. He wants whatever is in a BOQ to be in the
> Specification library, so it can be picked anywhere the library is offered.
> Manas agreed on the call.
>
> **What was decided (Manas):**
>
> 1. **On every BOQ save, automatically.** This SUPERSEDES the 1 October
>    "review and tick" ruling — which was never built, so nothing is undone —
>    and the sixtieth block's decision 3 ("nothing is written into the
>    library"). The PO's BOQ items group stays as it is.
> 2. **A one-time backfill of the BOQs already on the box**, dry run first,
>    then a write he approves: `tools/backfill_spec_from_boqs.py`.
> 3. **Which lines are left out** was left to the agent (he did not want to
>    decide it). **The agent's call, declared:** the same rule the PO picker
>    already applies — installation-only lines (labour) are not learned;
>    everything else is, lump-sum and civil lines included. A learned clause is
>    ordinary library data and deletable at /spec.
>
> **What was built:** `boq.library_payload()` (a header and its sizes → one
> clause with variants; a stand-alone line → a one-size clause; BASE rates
> only) into `spec.learn_from_clauses()` (add-only: a clause already there is
> reused, a missing size appended, a rate filled only where the library has
> none; exact text only, nothing fuzzy; code `BOQ-0001…`, a title with the
> scope-of-work lead-in stripped, a category guessed from keywords, provenance
> `created_from: "boq"`). Called from `/boq/create` after the save, which can
> never be blocked by it, and the save message says how many items it added.
>
> **Not built, and still a separate free pass:** the structured library
> (material, NB vs OD, thickness as real fields, deduplicated on them). Until
> then two BOQs that word the same item differently make two library entries.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 31 October 2026, by Manas Gawde — THE RUPEE ROUND-OFF ON EVERY MONEY DOCUMENT, AN UNSAVED FORM SURVIVES "BACK", AND THE LIBRARY SKIPS LUMP-SUM LINES · NO CHARGE · POST-GO-LIVE
>
> **A new block, not an amendment.** This is the **sixty-second** occasion.
>
> **What prompted it:** a third call on 31 October. A PO showed ₹11,419.80 —
> the final amount must be a whole rupee, **.50 and above up, below .50 down**
> (Yogesh had also asked for a "round-off fix" on 27 October). And: "I added
> three line items, pressed Back, and had to make it all again."
>
> **What was decided (Manas):**
>
> 1. **Round-off on all money documents**, HALF UP, with a printed "Round off"
>    row. Built on the PO (create, from-BOQ, from-inquiry, reprice), the
>    Proforma (both paths), the Tax Invoice (both paths) and the Work Order;
>    the RA bill's existing rounding fixed from `round()` (which sends .50 to
>    the EVEN rupee) to half up. One rule: the leaf `roundoff.py`.
>    ⚠ **The QUOTATION is not rounded** — its print lives in the frozen part of
>    `quotation.py` (an agent's call, declared); the PI and TI raised from it
>    are. ⚠ **Nothing already saved moves:** a document prints a round-off row
>    only if it stored `round_off`; a work order (whose totals are derived)
>    rounds only if it carries `rounds_to_rupee`, set from today.
> 2. **Unsaved-form recovery on every create form**, as a BROWSER autosave with
>    "Resume your unsaved …?" and Discard — no server drafts. The leaf
>    `formdraft.py`; Resume POSTs the saved fields back with `_resume=1` and the
>    route only REDRAWS (never validates, saves or spends a number).
>    ⚠ **Built on `/purchase/create` only in this pass** — an agent's call,
>    declared, for speed: each other form plugs in with the same two lines in
>    the next pass. Per browser and per device; files are not kept.
> 3. **One prod run** for the deploy and the library backfill write.
>
> **The agent's own call, declared:** the library learner (§0 sixty-first)
> now also skips a line whose unit is LS / Lot / Job, or which charges
> "@ N%" of a total — the first prod dry run showed BIM design, Fire NOC,
> sealant "as per DBR" and a "20% fittings & transport" footer going in.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 31 October 2026, by Manas Gawde — THE ROUND-OFF BECOMES A TICK ON EVERY MONEY DOCUMENT, NO AMOUNT CARRIES A THIRD DECIMAL, THE PROJECT PAGE'S PHASE 4 GAPS, AND THE RA SET RAISED AND CANCELLED AS ONE · NO CHARGE · POST-GO-LIVE
>
> **A new block, not an amendment.** This is the **sixty-third** occasion,
> written directly on `antigravity-dev`.
>
> **What prompted it:** the round-off shipped that morning (sixty-second
> block) rounded every document unconditionally; the client wants it the
> operator's choice per document. Separately, the client's customer portal
> rejected a bill because an amount on it carried **three decimals**. And the
> 28 October Phase 4 list was audited against what the fifty-eighth block had
> built.
>
> #### ⚠ `quotation.py` — A FOURTH NARROW UNFREEZE, ROUND-OFF ONLY
>
> **Manas, 31 Oct 2026: round-off on all documents, nothing left behind.**
> This is the override that lets the quotation carry the tick. It covers
> exactly: the tick on `/quotation/create`, `round_off_on` and `round_off` on
> the record, the paise figures the round-off is taken from (each line, the
> subtotal and each tax head — a rupee rounding is only honest over the
> printed figures), and a *Round off* row in `view_quotation()`'s print only
> when a non-zero `round_off` is stored. Every edit sits inside
> `create_quotation()` and `view_quotation()`, already named by
> `tests/test_nav_user_chip.py`; `quotation._tax_lines()` and every other
> function are untouched. The OFF-state form golden
> (`tests/test_quotation_switch.py`) moved in its `tax` block by +274 bytes —
> the checkbox — and was re-baselined, declared.
>
> #### What is IN this pass
>
> - **A — the tick.** *Round off to nearest rupee*, ticked by default, on the
>   create and edit forms of the quotation, BOQ (grand total only), PO
>   (create, from-BOQ, from-inquiry, reprice), proforma (both paths), tax
>   invoice (both paths; from a PI it opens at the PI's choice), work order,
>   RA bill and payslip (net pay); stored as `round_off_on`. None on the DC,
>   the measurement sheet or the product inquiry. Unticked is the exact
>   two-decimal figure and a round-off of 0. **A record without the field
>   behaves exactly as it did**; the work order's `rounds_to_rupee` is read as
>   its legacy, so no saved work order moves. An RA Supply + Installation set
>   is rounded ONCE, on the merged tax invoice. Issued / locked documents
>   follow their existing lock rule.
> - **B — the paisa.** Every line amount to the paisa HALF UP when computed;
>   subtotal = sum of the stored lines; tax heads to the paisa. A sweep test
>   over every money create path; `tools/scan_paise.py`, **read-only**, lists
>   older records with a third decimal. **Existing records are not
>   rewritten.** `OVERCLAIM_TOLERANCE` unchanged.
> - **C — projects.** Receipts and BOQ-linked work orders on the project by
>   read-time inheritance; an amber band when a document's own tag disagrees
>   with its BOQ's project; an amber *raised under revision N* flag on every
>   document raised under a superseded revision; the PO edit form's project
>   picker; *No bill raised yet: cost so far*; the running position; coverage
>   beside the cost; the dashboard's *Unattributed cost* line and billed %;
>   the spider's axes changed to BOQ, procurement, dispatch, measurement,
>   billed, collected.
> - **D — RA.** The one-click *Supply + Installation together* link on
>   `/ra/create`; a leg of a set is never cancelled alone — both legs and the
>   merged tax invoice go together, with one required reason; the invoice
>   keeps its number under the CANCELLED overprint.
>
> #### The agent's own calls, declared
>
> 1. A POST from no form offering the tick reads as the document's LEGACY
>    behaviour (quotation and BOQ unrounded, the rest rounded), never as
>    unticked — a hidden marker tells the two apart.
> 2. A new work order writes `round_off_on` and no longer writes
>    `rounds_to_rupee`.
> 3. The PO's existing lock (repricable in any status but Cancelled) is the
>    tick's lock too.
> 4. The payslip's tick is on the draft's own form; `/payroll/generate` (a
>    month-wide batch) makes every draft ticked.
> 5. The legs of a set carry their exact totals; receipts against them can
>    leave up to ₹0.50 across the two (ABOUT.md §7 gap 99).
> 6. **C1 not extended:** an explicit *None* on `/boq/create`, and a revision
>    of a chain on no project, still file nowhere, because three existing
>    tests pin that and the standing rule forbids weakening a test (gap 100).
>    The default already reuses-by-name or creates.
> 7. **The Cash section stays GST-inclusive** (gap 102); **the waterfall stays
>    billed-first with the contract value as its reference rule** (gap 103).
> 8. The spider's *BOQ* axis is *lines carrying a quantity and a rate, of all
>    lines*; the old *bought* axis (a count of lines) left the spider and stays
>    on the panel as the coverage line. The pinned axis list in
>    `tests/test_pnl_charts_oct28.py` was amended to the new exact list.
> 9. **C6:** payroll carries no project link; labour reaches a project
>    through the muster's site → address → project join, which already
>    exists and is the P&L's labour row (gap 101). No field was added.
> 10. No MySQL is reachable in the session this was built in: **no backup was
>     taken because none was possible**, and nothing was migrated.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 31 October 2026, by Manas Gawde — EVERY DOCUMENT EDITABLE (THE 28 OCTOBER ASK), AN ISSUED TAX INVOICE EDITABLE WITH ITS NUMBER LOCKED, TYPED NUMBERS ON MORE DOCUMENTS, RESUME AFTER BACK ON EVERY CREATE FORM, EXCEL LINES ON THE PROFORMA · POST-GO-LIVE
>
> **A new block, not an amendment.** This is the **sixty-fourth** occasion,
> written directly on `antigravity-dev` (base `cb64e93` = prod).
>
> #### ⚠ `quotation.py` — A FIFTH NARROW UNFREEZE, THE EDIT ROUTE ONLY
>
> **Manas, 31 Oct 2026: quotation editable (28 Oct all-documents ask).** It
> covers exactly one new function, `edit_quotation()` (its route and its form;
> every import in its body), plus the lines in `view_quotation()` that draw
> its Edit button, the edit-after-issue band and the make / discount note
> under a description. `_tax_lines()`, `create_quotation()` and every other
> function are untouched; `tests/test_nav_user_chip.py` names the function.
>
> #### The rulings, as given
>
> 1. **Proforma: edit every field** — party, addresses, dates, terms, lines
>    (add / remove / reorder; description, HSN, make, qty, unit, rate,
>    discount, GST), the round-off tick, the number (forward only). A PI with a
>    TI raised from it stays editable; **the TI is not changed** and an amber
>    band on both pages names the divergence (`ra.party_drift()`'s shape).
> 2. **Issued tax invoice: editable, number locked.** A standalone TI (from a
>    PI or a BOQ): every field but the number. A TI generated from an RA bill
>    or a merged set: **text fields only** — quantity, rate and amount follow
>    the RA bill, and the form says so. Every edit after issue is logged (who,
>    when, field, before → after) with a screen-only amber band; **the print
>    carries no band**. The same log + band on the DC.
> 3. **Typed numbers on more documents**, forward only, refused at or below
>    the highest used in the series; the RA number per BOQ, above that BOQ's
>    highest.
> 4. **Resume after Back on every create form** — redraw only: no
>    validation, no save, no number spent.
> 5. **Excel lines on the proforma** — **this NARROWS the earlier "PI is
>    copied, never typed" exclusion, per Manas's 28 Oct agreement with the
>    client**: on PI create (both paths) and PI edit, bulk supporting material
>    comes in through the existing column picker as EXTRA lines; the lines
>    copied from the BOQ or quotation are untouched.
> 6. **Small fixes:** gap 99 (a fully paid merged set reads 0.00); unit
>    aliases `rmt.` → Mtrs, `lot.` → Lot, and **"LS" and "Lump Sum" → Lot
>    accepted as decided (Manas, 31 Oct)**; the paise scan reads every money
>    collection; specs get `created_at` on create; the spider reads "BOQ
>    priced".
>
> #### What was built, and what was NOT
>
> **Built:** rulings 1, 2 (TI standalone, RA and merged TI text, DC log), 4
> (nineteen forms), 5, 6; ruling 3 for the receipt, the measurement sheet, the
> work order, the product inquiry and the RA number; the quotation edit.
> **NOT built in this pass** (ABOUT.md §7 gaps 104–106): the typed number on
> the quotation (its frozen `len+1` minter would re-issue a forward number),
> on the BOQ root and on the merged TI, and on any EDIT route; an in-place BOQ
> edit route (a BOQ is still corrected by revision, guards unchanged);
> after-issue editing of an issued PO or WO; editing a DC's lines; full
> (non-text) editing of an issued RA bill. Receipt, measurement sheet, draft
> RA bill and unconverted product inquiry already had full edits and are as
> they were.
>
> #### The agent's own calls, declared
>
> 1. Every new edit route sits under the document's EXISTING create (or, for
>    RA / merged, `ra.edit`) permission — no permission minted. The quotation
>    edit is under `quotation.create`, not `quotation.edit` (the deal-fields
>    update).
> 2. A PI / TI edit taxes per GST slab (`lineedit.tax_figures()`); a line
>    without its own rate is shown and saved at the document's single rate,
>    and that alone is not logged as a change. A quotation keeps ONE tax.
> 3. Make and discount print under the description, only on a line carrying
>    one — so no saved sheet moves.
> 4. The PI's `prior_invoiced` / `prior_refs` stay as stored on edit.
> 5. A TI's date may move only inside its number's financial year; same for
>    the RA and merged TI dates.
> 6. A TI **approved** before the ladder was switched off stays locked
>    (`approval.can_modify()`), gap 108.
> 7. The PI edit is logged too (it is a sent document) though the brief named
>    the log for statutory documents.
> 8. Excel extras on a quotation-path PI make the copied lines carry the
>    quotation's one rate as `gst_rate` (values untouched) so the PI can be
>    taxed per slab; with no extras nothing changes.
> 9. Gap 99 is closed by carrying the set's round-off on the SUPPLY leg's
>    outstanding, once.
> 10. `clean_units`: only `ls` and `lump sum` left the judgement set;
>     `lumpsum`, `l.s.`, `job`, `jobs` are still judgement rows. Dry run only;
>     `--write` was not run anywhere.
> 11. Resume was NOT wired on `/quotation/create` (frozen), `/merged/create`
>     (two dropdowns) or the admin forms; the nineteen are listed in
>     `formdraft.py`.
> 12. Tests amended to the rulings, each with its old assertion kept
>     verbatim: `test_units` (LS / Lump Sum decided), `test_docnum` (a TI now
>     has an edit route — the number-immutability claim asserted harder),
>     `test_approval_b7` (the invoice write-route list gains `edit_invoice`,
>     asserted to go through `can_modify()`), `test_hardening` (an exact
>     script count, now including the Resume script), `test_import_directions`
>     (measurement's auth hosts: two more named, still exact),
>     `test_pnl_charts_oct28` gained a test; none weakened.
> 13. **Goldens moved, all screen-only or form-only, none on paper:** the PI
>     view (+81 bytes, the Edit button); the `/po/create` form (the Resume
>     script, then the number field); the project page (+5 bytes, "BOQ
>     priced").
> 14. No MySQL is reachable in the session this was built in: **no backup was
>     taken because none was possible**, and nothing was migrated. No deploy
>     step needs a migration; every new field is written only on a new save.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 2 November 2026, by Manas Gawde — FULL EDITING ON EVERY DOCUMENT (THE 28 OCTOBER ASK, CLOSED), FIVE LEDGER LOCKS AND NO OTHERS, "EDIT ISSUED INVOICE", QUOTATION NUMBERING, TYPED NUMBERS ON EVERY EDIT ROUTE, RESUME ON THE QUOTATION · POST-GO-LIVE
>
> **A new block, not an amendment.** This is the **sixty-fifth** occasion,
> written directly on `antigravity-dev` (base `5a060e7` = prod).
>
> #### ⚠ `quotation.py` — A SIXTH NARROW UNFREEZE
>
> **Manas, 2 Nov 2026: full editing on all documents, quotation numbering +
> Resume.** It covers exactly `_next_ref()` (highest used + 1), the typed
> number and Resume inside `create_quotation()`, and the number, address book,
> library and Excel sources inside `edit_quotation()`. Recorded in
> `tests/test_nav_user_chip.py`'s unfrozen set. `product.py` untouched.
>
> #### The rulings, as given
>
> 1. **The definition of full edit**: the edit form is the create form
>    prefilled, with the union of every create path's line sources; every
>    header field, party, dates, terms, project, every line column,
>    add/remove/reorder, round-off, the number (forward only). Cancelled =
>    locked. After issue every change is logged with the amber screen-only
>    band; the print carries none; Draft edits are not logged.
> 2. **The only allowed locks**: (1) an issued RA bill's claim figures, and a
>    TI generated from RA bills follows them; (2) a BOQ line claimed on a live
>    RA bill — no delete, no qty below the claim; (3) a challan billed on an RA
>    bill — lines locked; (4) a PO line below its received qty — not tracked
>    per line, so nothing beyond Cancelled; (5) a TI's number once issued.
> 3. **Part 1** — the PO's reprice screen replaced by the full edit; a BOQ line
>    twice refused, pointing at its qty; the rate-change table kept; HSN shows
>    eight digits and is editable at every status; find the description glue.
> 4. **Part 2** — WO full edit with the after-issue log; BOQ in-place edit
>    (lock 2; revision flow unchanged); DC full edit (lock 3); sweep the rest.
> 5. **Part 3** — a new permission *Edit issued invoice*, Owner + Director by
>    default, a tick on the role page, nobody else until ticked.
> 6. **Part 4** — quotation numbering highest used + 1; typed numbers on the
>    quotation, the BOQ root, the merged TI and every edit route (forward
>    only); confirm the RA-number override; Resume on `/quotation/create`.
>
> #### What was found
>
> * **The description glue** ("100 mm pipe cladding Aluminumcladding"): a
>   Specification-library pick stores the spec's **code** as the line's part
>   no (`buypick.resolve()`); a code may hold no spaces (`spec._valid_code()`),
>   so "Aluminum cladding" is typed as `Aluminumcladding`; the reprice screen
>   drew the part no in an unstyled span right after the description. **The
>   stored name was never glued** and stored lines are not affected — the
>   print puts the code in its own Part No column. The new edit form gives part
>   no its own box. Nothing rewritten.
> * **The RA-number override already existed** per BOQ, forward only, with
>   uniqueness/ordering and over-claim-guard tests
>   (`tests/test_ra_number_override.py`); the draft's edit route now types it too.
>
> #### The agent's own calls, declared
>
> 1. The PO's party stays **address book only** on edit — that is what create
>    offers (`purchase._vendor_from()`: GSTIN / ITC), and the edit form is the
>    create form. Its STATUS stays on the lifecycle route (`/purchase/<id>/update`).
> 2. A BOQ-raised PO's project follows its schedule on edit (unchanged rule).
> 3. Rate moves on existing PO lines are keyed by stored position (`line_k`),
>    so a reorder is never a reprice; added/removed lines go to `edit_log`.
> 4. A pre-2-Nov PO reprice POST (no `line_k`) runs the old reprice verbatim,
>    which keeps its Draft-only number; the new form types the number at every
>    live status.
> 5. Every BOQ in-place edit is logged (a BOQ is a sent schedule — the
>    proforma's precedent); a root renumbered carries its revisions'
>    `<root>/N` with it; an edited legacy BOQ is saved with
>    `blank_model: "as_is"` (what it now holds is exactly what was typed).
> 6. Lock 2's quantity floor counts **live** bills only (a cancelled bill
>    frees its claim); the delete guard is `revision_blockers()` unchanged.
> 7. **The product inquiry's "locked once converted" was removed** — it is not
>    one of the five locks. Edits after conversion are logged with the band;
>    the PO raised from it keeps its snapshot. Lines added from the BOQ on its
>    edit form arrive as text (gap 111).
> 8. **Records approved before the ladder was switched off stay locked**
>    (measurement sheet, charge, TI — CLAUDE.md "a decision taken is never
>    overturned"). Not one of the five, not overridden: a standing rule, gap 109.
> 9. The quotation's typed number and Resume are drawn in the **library mode
>    only** — the shipped configuration — so the catalogue mode keeps its
>    pinned `1d7725a` golden byte-identical.
> 10. The docnum ledger is reset per test in `conftest._fresh_store()` (the
>     quotation minter now reads it; the collections it describes were
>     already reset per test).
> 11. Receipts and measurement sheets have no issued state; their edits are
>     not logged (gap 109). Delete of a work order stays Draft-only.
> 12. Tests amended to the rulings, each with its old assertion kept
>     verbatim: `test_po_hsn_edit` (2), `test_hsn_fill` (1), `test_docnum` (1),
>     `test_po_rate_edit` (2), `test_challan` (1), `test_work_orders` (2),
>     `test_po_full_edit` (3), `test_boq_import` (the matrix row). None deleted,
>     none skipped.
> 13. **Goldens moved:** only `/purchase/view`'s `head` block, +10 bytes,
>     SCREEN ONLY — the action bar's "Reprice" now reads "✎ Edit". Measured by
>     rendering on `5a060e7` and on the change: that one line is the diff. Its
>     stored `items` digest was found already stale on the base and re-measured.
>     No printed sheet moved.
> 14. The xdist (`-n 8`) run is order-flaky **on the base as well** (state
>     leaks between tests); every figure here is a serial run.
> 15. No MySQL is reachable in the session this was built in: **no backup was
>     taken because none was possible**, and nothing was migrated. **Deploy
>     needs `tools/reconcile_role_permissions.py --write`** for
>     `invoice.edit_issued`, or no live role holds it.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 5 November 2026, by Manas Gawde — LABOUR INTO THE PROJECT P&L · POST-GO-LIVE
>
> **A new block, not an amendment.** This is the **sixty-sixth** occasion,
> written directly on `antigravity-dev` (base `75720f4`).
>
> **Why it exists.** Site labour was not reaching the project P&L. The diagnosis
> was written and committed BEFORE any code changed —
> [docs/LABOUR_PL.md](docs/LABOUR_PL.md), commit `9df7283` — and found three
> independent defects, each with `file:line`:
>
> * **A.** The import decided the project **per SITE, not per worker**
>   (`payimport.commit()`). Two live projects at one address could not be
>   split, no pick was a hard stop rather than a bucket, and there was no way
>   to say *"this is overhead, not project labour"*.
> * **B.** Nothing assigned the backlog and nothing let a human clear one
>   worker-month. The old route was `/attendance/edit/<id>` — twenty-six pages
>   for one decision. No screen, no permission.
> * **C.** **An issued payslip was not a cost anywhere.** `payroll.snapshot()`
>   freezes what was actually paid; nothing outside `payroll.py` read
>   `payslips`, so the labour row was always the muster's estimate and had no
>   vocabulary for the difference.
>
> The join itself (`pnl.py` → `attendance.markings_for_project()`) was correct
> and read **nothing**, because the demo seeder and every marking older than
> 30 August 2026 carry no `project_id` at all.
>
> **Nothing was unfrozen.** `product.py` and `quotation.py` are untouched.
>
> #### The rulings, as given
>
> 1. **Labour cost = ESTIMATE, then ACTUAL.** Estimate: days counted by the
>    payroll module's **own** day-count rule (reused, never a second rule) ×
>    the day rate stored on each marking, plus OT where the marking carries
>    it. Actual: once a worker's payslip for that month is **ISSUED**, that
>    worker-month's estimate is replaced by the slip's earnings (wages + OT +
>    travel), split by days per project where the month spans several.
>    Advances, loans, loan recovery and other deductions are **never** project
>    cost. Slip cancelled → back to estimate.
> 2. **Site → project is decided PER WORKER at import.** The sheet's site maps
>    to an address-book site as today, plus a **"No project (overhead)"**
>    choice; overhead never lands on a project and never nags. One live project
>    at the site → auto-assigned. More than one → a picker per worker,
>    defaulting to that worker's project last month; no default → must be
>    picked before commit. No project at the site → an **UNASSIGNED** bucket,
>    never silently dropped. Hand-entered attendance gets the same field and
>    the same default rule. Each marking stores its project id.
> 3. **Unassigned labour screen** — lists worker-months with unassigned or
>    ambiguous labour, (re)assigns to a project, logged (who / when / before →
>    after). New permission **`labour.assign`**, Owner + Director by default, a
>    tick on the role page.
> 4. **The P&L, waterfall and dashboard show labour as ONE line with an
>    "Estimated" / "Actual" split.** P&L totals use estimate + actual. Nothing
>    else in the P&L changes.
> 5. **Backfill** — `tools/backfill_labour_projects.py`, `--dry-run` (default)
>    and `--write`. Assigns only where unambiguous. Lists every ambiguous
>    worker-month for the screen. Never changes days, rates or slips. Backup
>    via `tools/backup_db.py` first if MySQL is reachable.
>
> #### The agent's own calls, declared
>
> 1. **All of ruling 1's arithmetic is in `attendance.py`, and it reads
>    `STORE["payslips"]` directly.** `payroll.py` imports `attendance.py` (it
>    is one of the four permitted importers), so an import back is a cycle at
>    boot — the same position this module is in with `project.py`, resolved the
>    same way, and `test_import_directions.py` already refuses that arrow with
>    that reason. The slip's earnings are a FROZEN figure the slip holds, so
>    reading them computes no wage: the one place a wage is computed is
>    unchanged.
> 2. **`labour_cost_of()` is untouched and `labour_split_of()` is new.** The
>    old sum still prices the muster's own presentation
>    (`projectview._labour_group()`) and the import's preview, where an
>    estimate is the right figure; the P&L takes the new one. The new dict
>    carries the old four keys with their old meanings so every reader keeps
>    working. `pnl.py` is asserted NOT to reach the old sum any more — two
>    labour figures on one page is the defect that would hide.
> 3. **The denominator of the split is the worker's WHOLE month**, every
>    project and the overhead days included. Over the rows handed in, each
>    project would take 100 % of one slip and the month would be billed twice.
> 4. **A slip with earnings and no paid day anywhere contributes NOTHING.** The
>    denominator is zero, so there is no share to take; the money is on the
>    slip and on no project. Dividing it equally, or falling back on the
>    estimate, would put a figure nobody can trace on a margin.
> 5. **`other_allowance` and the round-off are NOT project cost.** Ruling 1
>    names three heads. `other_allowance` is typed on the draft and the slip
>    does not say what it was for; read in silently it would put a bonus on one
>    project's margin. The round-off is a rounding of the payment.
> 6. **A pre-day-rate (closed historical) worker-month that was PAID reaches
>    the P&L by the slip, and is not refused.** `share_of()` reads the status,
>    not the rate, so the split needs no day rate — and the slip is the one
>    figure about that month which is not twenty-six times wrong. The estimate
>    still refuses it, as it always has.
> 7. **`labour_overhead` is stored only when TRUE and popped otherwise.** An
>    absent key still means LEGACY, which is the distinction the field exists
>    to draw; writing `False` onto every marking somebody edited would claim a
>    decision for every record that was merely re-saved.
> 8. **`resolve_project()`'s ordinary answer is still `charge.py`'s exactly two
>    keys.** Overhead is a fifth outcome returning three; the other four are
>    byte-identical, which is what keeps `test_attendance.py`'s shape test
>    standing unamended.
> 9. **The import's `addr|project` value is still ACCEPTED and no longer
>    OFFERED.** It is a site-level answer a saved form or a scripted post may
>    carry, and refusing it would turn an old URL into a lost import.
> 10. **Overhead picked with no book site KEEPS the sheet's own site string**,
>     marked `unmapped` — `employee.resolve_site()`'s middle row, for its
>     reason: the string is evidence of where somebody worked. It is reported
>     nowhere as an unanswered question because overhead is excluded from
>     `off_project_labour()`.
> 11. **`project_last_month()` answers only where last month was UNANIMOUS.** A
>     worker who split last month has no single answer, and the project with
>     more days would be the invented default ruling 2 exists to avoid.
> 12. **The unassigned screen is gated on `labour.assign`, the READ included,
>     and `labour.assign` is NOT granted to HR by default.** The ruling says
>     Owner + Director; the reason holds — assigning a worker-month moves money
>     between two projects' margins, which is a commercial act rather than an
>     HR one. Both default holders also hold `attendance.view`, so no role sees
>     a wage there it could not see on `/attendance/`. An Owner grants it to HR
>     with a tick.
> 13. **The screen is OFF the nav rail and linked from `/attendance/`**, its
>     parent — the `/roles`-from-`/users` precedent. It is a worklist, not a
>     register: it is empty most of the time, and a rail entry would move the
>     `head` digest of every pinned page. `UNLINKED_ON_PURPOSE` carries the
>     reason and names the test that proves the link exists.
> 14. **`attendance._month_label()` is `payroll.month_label()`'s twin**, for
>     the cycle reason in call 1. `tests/test_labour_assign.py` asserts the two
>     agree on every month of two years, so it cannot drift.
> 15. **ONE row, in all four display places** (ruling 4). *Spent to date* adds
>     the labour cell and nothing else; two rows would be two cost heads under
>     one heading and a reader would be invited to add them.
> 16. **`pnl.untagged_cost()` still COUNTS overhead** while
>     `off_project_labour()` stopped nagging about it. An office day is cost,
>     and it is on no project — which is exactly what that line says (§7 gap
>     B5: untagged cost cannot vanish). What changed is the question, not the
>     money.
> 17. **The backfill never marks anything overhead.** Ruling 5 says *"or
>     overhead"* among the unambiguous cases, and the only unambiguous overhead
>     is a marking that ALREADY carries the mark — which it counts and leaves.
>     A site with no project may be a site whose project has not been filed
>     yet, and "probably the office" is the guess the rest of that script
>     refuses.
> 18. **A paid worker-month IS linked by the backfill.** Until the days are on
>     a project, the slip's money is on no project's P&L at all — which is the
>     defect ruling 1 closes, and this is the other half of it. The slip is not
>     touched.
> 19. **`tools/backfill_marking_projects.py` is KEPT, working and tested**, with
>     a note naming the new script as its successor and the four differences.
>     Neither writes anything the other would undo.
> 20. **Three tests amended, each with its old assertion quoted verbatim and
>     every old figure kept; none deleted, none skipped:**
>     `test_attendance.py`'s pnl-accessor allowlist (the one sum's name moved;
>     a new assertion was ADDED that `pnl.py` no longer reaches the old one),
>     `test_pnl.py`'s labour dict (the four old keys asserted key-by-key, the
>     five new ones beside them), and `test_nav_reachability.py`'s
>     `UNLINKED_ON_PURPOSE` (one entry added with its reason).
> 21. **Goldens moved: THREE, all SCREEN ONLY, all `main` (plus `head` on one),
>     each measured by stripping the change back out in one process and
>     reproducing the old digest exactly.** `/attendance/` +482 bytes (`head`
>     and `main`); `/projects/view/<id>` +868 bytes (`main`); `/` +50 bytes
>     (`main`). `shell` and `chrome` did not move on any of them — **no rail
>     entry was added, so NO printed document moved at all**, and
>     `tests/test_pnl_access.py`'s four roles-without-`project.pnl` digests did
>     not move either.
> 22. **No MySQL is reachable in the session this was built in: no backup was
>     taken because none was possible, and nothing was migrated.** **Deploy
>     needs `tools/reconcile_role_permissions.py --write`** for
>     `labour.assign`, or no live role holds it, and then
>     `tools/backfill_labour_projects.py` — dry run read, then `--write`.
>     See [DEPLOY.md](DEPLOY.md).
> 23. **No bar moved and no CC-2 item changed state.** This extends **C6** (the
>     project P&L, BUILT since 8 October 2026) and **C5**; it builds neither
>     afresh. `docs/ACCESS_MATRIX.md` was regenerated: **92 → 93 permissions,
>     216 → 218 endpoints**.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 6 November 2026, by Manas Gawde — OTHER ALLOWANCE ON AN ISSUED PAYSLIP IS PROJECT LABOUR · POST-GO-LIVE
>
> **A new block, not an amendment.** The sixty-sixth block stands exactly as
> recorded except for the one call named here. This is the **sixty-seventh**
> occasion.
>
> **What was decided (Manas):** when an ISSUED payslip replaces the estimate
> in a project's P&L labour, its earnings include **other allowance** — so
> the heads read off the slip are basic + OT + travel + other allowance (the
> slip's gross). This **reverses the sixty-sixth block's declared call 5 for
> `other_allowance` only**; the round-off stays out, and so do advances,
> loans, loan recovery and the statutory heads. Everything else in the
> sixty-sixth block is unchanged: the split by paid days over the whole
> month, a Draft or Cancelled slip leaving the month on the estimate, one
> labour row with its Estimated / Actual split.
>
> **What was built:** `attendance.SLIP_COST_HEADS` gains `"other_allowance"`.
> No other code changed; no field, no migration, no permission, no route.
>
> **Payroll is untouched, and pinned.** Every slip figure — basic, OT,
> travel, other allowance, gross, total deduction, net, round-off, payable,
> the carried advance — was measured on `5cc8214` BEFORE the change and is
> pinned by `repr` in `tests/test_labour_other_allowance.py`; it passes on
> both sides of the change. Only the P&L labour figure moves.
>
> **Measured on that file's scenario** (Jamnagar and Jamnagar Shed on one
> site; one issued slip with 1,250.50 of other allowance split 19.5 : 6 paid
> days, one issued slip with none, one draft with 3,000):
>
> | project | before (`5cc8214`) | after |
> |---|---|---|
> | Jamnagar | 8,000.00 est + 17,206.07 actual = **25,206.07** | 8,000.00 + 18,162.34 = **26,162.34** |
> | Jamnagar Shed | 0.00 + 26,094.18 = **26,094.18** | 0.00 + 26,388.41 = **26,388.41** |
>
> The two moves (956.27 + 294.23) are the 1,250.50 exactly; the slip without
> an allowance and the draft move nothing. These are test figures: no live
> database is reachable from where this was built, so the client's real
> Jamnagar figures are not measured here.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 6 November 2026, by Manas Gawde — THE ATTENDANCE IMPORT READS ONE TAB PER SITE, AND A SITE NAME'S PROJECT IS ASKED ONCE AND SAVED · POST-GO-LIVE
>
> **A new block, not an amendment.** The sixty-sixth and sixty-seventh blocks
> stand except where named here. This is the **sixty-eighth** occasion.
>
> **Why.** Workers move between four or five sites in one month. The client's
> workbook keeps **one tab per site**; a worker who moved is on several tabs,
> and their day cells on each tab are their days at that site. The import read
> only the FIRST tab carrying a NAME header, took one SITE per row, and asked a
> shared site's project per worker.
>
> **What was decided (Manas):**
>
> 1. **Read every tab.** A tab's site is its SITE column if filled, otherwise
>    the tab name. Where neither tells which site a tab is, **stop and report**
>    — never guess.
> 2. **The same worker across tabs is ONE worker-month**: days, OT and money
>    summed into one payslip, whose figures are exactly what a single-tab
>    import of the same totals gives.
> 3. **The same worker marked on the same day on two tabs** is flagged on the
>    preview and **neither day is imported** until resolved. Never
>    double-counted.
> 4. **Site name → project, saved and reused.** A site name whose address
>    carries more than one project (RIL Jamnagar / RIL Jamnagar Shed) is asked
>    **once per site name per import**, unless a saved mapping answers it.
> 5. **The last-month default fills only days with no site at all.** It never
>    overrides a site the sheet gives.
> 6. The payslip split across projects stays by paid days (the sixty-sixth
>    block's rule) — unchanged.
>
> **This SUPERSEDES the sixty-sixth block's ruling 2 for the import** in two
> places: the project is asked per SITE NAME, not per worker, and the
> last-month default no longer prefills a sited day. The per-worker
> `proj_<i>` is still ACCEPTED where no site-level answer exists, and no
> longer drawn. Overhead, the unassigned screen and the backfill tool are
> untouched.
>
> **The agent's own calls, declared:**
>
> 1. **A tab name names no site** when it is blank, `SheetN` / `Tab N`, or made
>    only of a month, a year and words like ATTENDANCE, SALARY, MUSTER,
>    SUMMARY, TOTAL, PAYROLL, MASTER (`payimport.tab_site()`). In a
>    single-tab workbook a row with no site is a "no site" day (rule 5); in a
>    workbook of several tabs it stops the parse (rule 1).
> 2. **A hidden tab is listed and not read** — an old copy kept out of sight
>    would otherwise be paid twice.
> 3. **PER DAY SALARY and BALANCE LOAN are one figure about the person**, not
>    a share of the month: taken where every tab that fills them agrees,
>    left out with a note where two differ. ADV, EXTRA EXP, LOAN and the
>    cached ACTUAL SALARY are summed.
> 4. **"Marked on two tabs" means any value in the day cell on two tabs**, a 0
>    included — the conservative reading; a clashing day is marked by hand.
> 5. **A name twice on ONE tab is not merged** with anything, as before.
> 6. **A no-site day stores no site**, only the last-month project (or
>    overhead, or nothing) — the day's site is not invented from the project.
>
> **What was built:** `payimport.parse()` over every tab (`_parse_tab()` is
> the old per-sheet reading, unchanged), `group_workers()`, `worker_days()`,
> `worker_money()`; `commit()` per worker; `sproj_<i>` on the preview; the
> saved mapping `STORE["settings"]["pay_import_sites"]`, created on first use
> (a new settings record — nothing existing changes shape, so no migration).
> No route, no permission, no collection.
>
> **Payroll is untouched, and pinned.** `tests/test_payimport_tabs.py` pins a
> single-tab slip measured on `54a63cc`, before this block, by `repr`, and
> proves a three-tab sheet of the same totals gives exactly it. Every earlier
> payroll pin passes unchanged.
>
> **Not measured:** which layout the client's October workbook uses (SITE
> column or tab name) — the workbook is not in the repository. The preview
> prints it per tab under *Tabs read* the first time it is uploaded.
>
> **For the October backlog — a READ-ONLY dry run, written and NOT run:**
> `tools/dryrun_tab_site_projects.py --dry-run` (the only mode; SELECT only, a
> READ ONLY transaction, no `app`, no `db.init`/`db.sync`) lists, for every
> unassigned marking of a month at a site matching a word (default October,
> "jamnagar", expecting 88), what this rule would give it from the stored
> import: the saved mapping, the one project at the site, a question to ask
> once per site name, or — with no site name — last month's project. ⚠ The
> October import was read by the single-tab parser, so only its first tab is
> stored; the script says so.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 6 November 2026, by the owner's written instruction for this pass — PROJECT PAGE CHARTS REDRAWN (SPIDER → PIE + PROGRESS BARS) AND ONE-WORKER-ONE-DAY LOCKED IN BY TESTS · POST-GO-LIVE
>
> **A new block, not an amendment.** Every earlier block stands except where
> named here. This is the **sixty-ninth** occasion. **Drawing only, screen
> only:** no payroll figure, no P&L number and no printed document moves.
>
> **What was asked:**
>
> 1. **Remove the progress spider.** In its place (a) a **pie of the cost
>    split to date** — purchase orders, PO charges outside the tax base, work
>    orders, charges, site labour — only heads above zero, each slice labelled
>    with head, lakh-format amount and %, a key beside or below, labels never
>    overlapping, small slices to the key, *"No costs yet"* for a zero total,
>    and the same colours as the waterfall's bars; (b) **progress bars** for
>    the spider's six steps, one row each, a step with no data shown as a
>    dash with an empty bar, never 0%.
> 2. **The waterfall's names wrap onto up to two lines within their own bar**
>    (*"PO charges (non-taxable)"* where needed), never rotated, never
>    overlapping; the two dashed plan labels stop overlapping each other.
> 3. **Prove no overlap programmatically** at 360 / 390 / 768 / 1280 px.
> 4. **Prove a worker can never hold two markings on one day** across hand
>    entry, the multi-tab import and reassignment at `/attendance/unassigned`
>    — fix any path that can, and say so.
>
> **What was built:**
>
> - `pnl.cost_split_of()` — the pie's figures. Every amount is
>   `waterfall_of()`'s, the total is *Spent to date*; the only arithmetic is
>   each head's share, which is why it is in `pnl.py` and not the leaf.
> - `pnl_chart.cost_pie_html()` and `pnl_chart.progress_html()`;
>   `spider_html()` is deleted. The waterfall's names wrap inside their bars
>   (`SHORT_HEADS` gives the one long head its short name on the pictures;
>   every table keeps the full name), and its plan labels — now *"BOQ plan"*
>   and *"Planned margin"* on the chart, unchanged in the table — are PLACED
>   from a list of positions clear of every other label.
> - `tests/test_pnl_chart_layout.py` — five worlds (an RIL Jamnagar-like job,
>   all five heads non-zero, two plan rules close together, a sliver slice,
>   no cost) laid out in headless Chromium at the four widths; fails on any
>   two intersecting text boxes, SVG text outside its `<svg>`, or the chart
>   region reaching past the window. **On `5730b15` it fails exactly as
>   reported** (*Purchase orders* / *PO charges outside the tax base* /
>   *Work orders*, and *planned margin* on the closing bar's value) at 768 and
>   1280 px; on this block it passes. Skipped where there is no browser.
> - `tests/test_pnl_pie_progress.py`, `tests/test_one_worker_one_day.py`.
>
> **One worker, one day — nothing was fixed, because nothing could create a
> second marking.** Hand entry and edit refuse through
> `attendance.conflicting_record()`; the import imports a day on two tabs on
> neither and otherwise writes through `import_marking()`, which refuses an
> existing marking; reassignment only rewrites the project fields of markings
> that exist. All 19 new tests passed against `5730b15` unchanged.
>
> **The agent's own calls, declared:**
>
> 1. **The waterfall takes a full row**; the pie and the bars share the next.
>    At half a row its names were ~6 px of ink at 1280 px.
> 2. **Below 560 px the waterfall still hides its names and plan labels**
>    (the 29 October rule — the table carries them). The pie keeps its slice
>    labels at every width; at 360 px they render at about 8 px, and the key
>    under the pie carries every head at full size.
> 3. **A pie label is placed only where it fits** (≥ 5% of the cost and room
>    in the label column); otherwise the slice is named in the key only. A
>    plan label that finds no clear spot is not drawn; its rule keeps a
>    `<title>` and the table carries the figure.
> 4. **"No figure" is an em dash (—)**, the page's existing mark for an absent
>    figure, rather than a hyphen.
> 5. **A negative head** (a credit) cannot be a slice: it is named in the
>    pie's table and the shares are of the other heads.
> 6. **The pie gets its own table** (the rule every picture here holds), so
>    the panel now has three.
>
> **Golden moved:** `tests/test_page_golden.py` *project page*, `main` only,
> +3,340 bytes; old vs new render diffed and every changed line is inside the
> chart block (the reason is recorded beside the row).
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 6 November 2026, by the owner's written instruction for this pass — NO DUPLICATE ADDRESSES, ONLY ID LINKS COUNT, AND MERGE-THEN-DELETE FOR OWNER + DIRECTORS · NO CHARGE · POST-GO-LIVE · CLIENT-BLOCKING
>
> **A new block, not an amendment.** Every earlier block stands except where
> named here. This is the **seventieth** occasion, written directly on
> `antigravity-dev`.
>
> **What prompted it:** on the live database the client created **NEWAGE
> FIRE FIGHTING CO. LIMITED** (GSTIN `24AABCN5691G1ZF`) twice, once as an
> office and once as a vendor. Nothing stopped it, and both cards then read
> "2 refs" because `address.references_of()` counted snapshot NAME matches as
> well as ID links. The live record is being removed by a separate server
> data fix; this pass stops it happening again. **Commercial status: NO
> CHARGE.**
>
> **What was asked, and built** (ABOUT.md §3 *Duplicates and the merge*):
>
> 1. **A duplicate guard in ONE function** every create and edit goes through,
>    not in a form: `address.duplicate_guard()`, called by `create_record()`
>    and the new `update_record()`. The Add form, the edit form, a save
>    carrying a GSTIN auto-fill, and Import from Excel all meet it. EXACT
>    duplicate (same GSTIN + PIN + line 1; without a GSTIN, same company + PIN
>    + line 1), across all types, active or archived: refused, no override,
>    naming and linking the existing record and offering un-archive. Same
>    GSTIN at a different address: the required tick "This is a different
>    branch of the same company".
> 2. **Only ID links count.** `linked_of()` drives the chip, the plain-delete
>    refusal and the merge; name-only matches (`mentions_of()`) are listed as
>    "mentions this name, not linked, not affected" and block nothing.
>    `references_of()` itself is unchanged.
> 3. **Merge-then-delete**, `/address/merge/<id>`, on the existing
>    `address.delete` permission (Owner + Directors), no new permission. The
>    replacement must be active, not itself, and a type every link's own
>    picker offers, read from one table (`address.LINK_TYPES`) the pickers
>    themselves now read. The POST changes the id field and nothing else, logs
>    on the surviving address (user id, time, from, to, each repoint, a full
>    copy of the deleted record), and is re-runnable after a partial persist.
> 4. **An amber band on the register**, `address.delete` holders only, listing
>    existing duplicate groups with Merge links.
>
> **⚠ The tier decision this block takes.** `address.merge_address` destroys
> an address record, so `tests/test_owner_only_delete.py` makes it choose a
> tier. It is in **`auth.PERMISSION_ONLY_DESTROYS`**, on the client's
> instruction (Owner + Directors). **The plain `address.delete_address` is NOT
> moved and stays in `OWNER_ONLY`.** To keep the merge from being a second
> door to the plain delete, `merge_into()` refuses an address with nothing
> linked, unless it is an exact duplicate of the replacement (call 6 below).
> A consequence, declared: a staff login a Director ALLOWS `address.delete` to
> on `/access/` can merge, though not plain-delete; a BLOCK refuses both.
>
> **The agent's own calls, declared:**
>
> 1. **"No GSTIN on either side" is read as "either side lacks one"**: if
>    both records carry a GSTIN the GSTIN decides; otherwise the company does.
>    Read literally, the live pair re-entered without its GSTIN would slip
>    through. Two different GSTINs at one address are not duplicates.
> 2. **A blank key matches nothing**: no line 1 or no PIN is nobody's
>    duplicate, and on the company rule neither is no company
>    (`_snapshot_strings()`'s rule; `tools/backfill_project_sites.py` wrote
>    blank-line site addresses).
> 3. **An edit that moves none of GSTIN, PIN, line 1 or company is not
>    checked**, so a pre-existing duplicate pair can still have a phone number
>    fixed; the band shows the pair instead. The GSTIN check-character's rule.
> 4. **An import has no branch tick**: a same-GSTIN row is refused with a
>    sentence saying to add it on the form; two rows of one file that duplicate
>    each other are refused too.
> 5. **Two writers are left direct**: the demo seeder (fixed ids other demo
>    records point at, off by default) and `tools/backfill_project_sites.py`
>    (a one-off migration already run).
> 6. **An unlinked address is merged only when it is an exact duplicate of the
>    replacement.** Without this the band's Merge link could never work on a
>    link-free pair, and a merge whose documents persisted but whose
>    `addresses` sync did not could not be run again.
> 7. **The merge log lives on the surviving address** (`merged_from`), not in a
>    new collection, so the deletion and the log are written by the same
>    `addresses` sync. Limit: if that whole sync failed and the process
>    restarted, the re-run writes a fresh entry listing only what IT repointed.
> 8. **The type lock now counts ID links only**; the edit log still fires on
>    name mentions as well.
> 9. **The delivery challan's consignee link accepts any type**, because its
>    picker offers the whole book (`CONSIGNEE_TYPES = None`).
> 10. **Print byte-identity is proved for the documents that print**: purchase
>     order, draft PO, delivery challan (all three copy labels) and work order.
>     Projects, employees and attendance markings print nothing; their screens
>     resolve the id and will show the replacement, as intended.
>
> **Golden moved:** `tests/test_page_golden.py` *address book*, `head` and
> `main`, +1,218 bytes: the new styles, "5 refs" → "5 linked", and the demo
> vendor's name-only "2 refs" gone. Diffed, reason recorded beside the row. **No
> print golden moved.** `docs/ACCESS_MATRIX.md`: one new endpoint (218 → 219);
> roles and permissions unchanged (7 / 93).
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 6 November 2026, by the owner's written instruction for this pass — UNASSIGNED LABOUR SPLIT BY SITE, AND TWO ROWS LINKED TO ONE EMPLOYEE ARE A CLASH · POST-GO-LIVE
>
> **A new block, not an amendment.** Every earlier block stands except where
> named here. This is the **seventy-first** occasion. **No payroll figure and
> no P&L number moves**; only which days a single assignment writes, and
> which days an import declines.
>
> **What was asked:**
>
> 1. **`/attendance/unassigned` splits by SITE** — one row per worker x month
>    x site, from the site stored on each marking, never one row spanning
>    several. Assigning a row writes only that site's unassigned days of that
>    worker-month, logged as today. The dropdown lists only that site's
>    projects plus *No project (overhead)*. A site with no project says *No
>    project at this site yet* and links to creating one; overhead stays and
>    **asks for confirmation**, since it removes the row for good. Markings
>    with no site get their own *No site recorded* row, offering every project
>    plus overhead.
> 2. **Two spellings linked to one employee are a clash** — the case the
>    sixty-ninth block's report raised. Two tab rows linked to the same
>    employee that both mark a day: flagged on the preview, imported on
>    neither.
>
> **This SUPERSEDES** the sixty-sixth block's ruling 3 grain (worker-month,
> offered the union of its sites' projects) on the screen, and the
> sixty-ninth block's measured *"written once, from the first row"* for
> linked rows at import.
>
> **What was built:** `attendance.site_key_of()`, `unassigned_worker_months()`
> regrouped (each row gains `site_key`, `site_id`, `site_label`, `site_kind`,
> `no_project`; `sites` is kept with one entry), `assign_month(…, site=)`, the
> screen and route; `payimport.linked_clashes()` / `linked_signature()`, the
> preview flag and the commit gate. No new route, permission, collection or
> stored field.
>
> **The agent's own calls, declared:**
>
> 1. **Overhead asks first on EVERY row**, not only a no-project site's — the
>    reason given (it removes the row for good) is true of all of them. The
>    confirmation is server-side (a refused post, then a panel posting
>    `confirm=1`), so it holds with no script.
> 2. **A legacy marking carrying only a site STRING** (not in the address
>    book) is its own row under that string, marked *not in the address
>    book*, and — like *No site recorded* — offered every project. It is
>    never matched to an address.
> 3. **A no-site row may take any live project**: there is no site to hold
>    the project to. Every other row still refuses a project from another
>    site at the write, not only in the dropdown.
> 4. **"Linked" is the operator's pick, made on the preview.** The preview
>    flags what its own picks link; a commit whose picks link a clash the
>    page did not show writes nothing and returns to the preview with those
>    picks, flagged; the next commit imports, those days on neither row. **A
>    name twice on ONE tab linked to one employee is the same clash** —
>    the sixty-ninth block's test of that case is amended with it.
> 5. The *create a project* link goes to `/projects/create` without a site
>    prefilled — `project.py`'s form takes none, and adding one is a route
>    change this block did not ask for.
>
> **Goldens:** none moved — neither page is pinned in
> `tests/test_page_golden.py`. Amended tests carry the old assertion:
> `tests/test_labour_assign.py` (2), `tests/test_one_worker_one_day.py` (2).
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 8 November 2026, by Yogesh on a call that day — THE SF MARK SITS TOO LOW BESIDE THE NAME ON PRINTED DOCUMENTS · NO CHARGE · POST-GO-LIVE
>
> **A new block, not an amendment.** Every earlier block stands except where
> named here. This is the **seventy-second** occasion. **No figure, no field
> and no route moves** — this is artwork position on the printed letterhead and
> nothing else. **No charge**: it is a correction to the banner delivered under
> the fiftieth block and resized under the fifty-sixth, not new scope.
>
> **What was asked:** the logo sits too low next to the company name on printed
> documents. Move it **up** and **left**. The client said it is fine if the
> logo ends up further from the name. **Printed documents only** — the landing
> page and the on-screen views are not touched.
>
> **What was found, and what was therefore done.** The logo is not laid out in
> CSS: it is baked into `assets/letterhead-banner.png`, the one picture
> `branding.letterhead_top()` draws, and all three letterhead drawers call that
> one function, so there is no second copy to chase. Measured in the artwork:
>
> * **Too low — real, and fixed.** The mark was *centred on the banner's
>   height* while **SAMRUDDHI FIRE** is set with its caps at the top of the
>   ink, so it printed **17 px low** — 1.15 mm on paper. The centring was the
>   whole cause; it is now top-aligned to the cap line, with no corrective
>   offset anywhere.
> * **Left — already there.** The mark's ink begins at x = 12 of 1928, which is
>   the artwork's own left inner edge (`PAD`). There is nothing to its left to
>   move into.
> * **A wider gap — not done, and why.** The name's ink ends at x = 1915 of
>   1928, flush right. Widening the 36 px gap would have meant moving the name,
>   or taking the mark out of the picture and placing it at the *page's* left
>   inner edge — which on the landscape BOQ would have stranded it 75.5 mm from
>   the name. Both were put up; **top-alignment alone was the decision taken**,
>   and the other two were declined. If the client raises the gap again, that
>   is a fresh decision and needs its own block.
>
> **What did not move, and it was measured rather than assumed.** All nineteen
> print routes were rendered before and after. With the inlined pictures
> masked, every page is **text-identical** to its own before-state, so the
> Original / Duplicate / Triplicate labels, the signature and stamp block, the
> Make column, the round-off line, the HSN behaviour, the bank block and the
> amount in words are untouched. In headless Chromium at A4 — landscape for the
> BOQ and the joint sheet — every element rect and every page's scroll height
> is identical, so nothing reflowed and **no document gained a page**. The
> banner is still 130 mm wide and the artwork still 1928 × 274.
>
> **Sixteen print goldens were re-baselined**, deliberately and once:
> `letterhead` on every document, plus the `signature` tail block on the four
> copy-set documents, which carries copies 2 and 3. Every delta is a multiple
> of **+604 bytes**, the PNG's growth in base64. No other block moved.
> ABOUT.md §6 has the measurements, §7 gap 118 records a diagnostic weakness in
> the golden harness that this pass surfaced on the way through.

> ### ⚠ AUTHORISATION — 13 November 2026, by Manas Gawde after a client call with HR — CHOOSE WHICH PAYSLIPS TO PRINT, ISSUE OR DRAFT · NO CHARGE · POST-GO-LIVE
>
> **A new block, not an amendment.** Every earlier block stands except where
> named here. This is the **seventy-third** occasion, written directly on
> `antigravity-dev`.
>
> **What prompted it:** on 13 November 2026 HR (Sonali) got stuck on the
> payslip register, `/payroll/`. It has no way to choose WHICH employees'
> slips to act on: *Print every issued slip* prints every ISSUED slip of the
> month and nothing else, and issuing is one slip at a time.
>
> **Commercial status: NO CHARGE.** A usability fix to the payroll module
> already sold and paid under **MG/SF/2026-08** (the fifty-fifth block's
> payslip). It adds no new figure, no new field on any record, no new
> permission and no new collection; it lets the operator pick rows and run
> the existing actions on them.
>
> **Manas's rulings — not the agent's, and not to be changed by one:**
>
> 1. **The register gets a tick column**: a checkbox on every row, a header
>    select-all, a *Clear* control and a live *N selected* count. Select-all
>    acts on the rows **currently shown** (after filters) only.
> 2. **Filters are GET parameters beside the month picker, applied on the
>    server** so they work with no script: `q` searches name or employee
>    code; `site` keeps workers with **at least one marking at that site in
>    the month** — built only if markings carry a site, through a new READER
>    in `attendance.py`, never an invented site source.
> 3. **One selection form, three buttons:**
>    a. **Print selected** (`GET /payroll/print-selected`, `payroll.view`):
>       each ticked person's LIVE slip for the month. **Issued AND Draft both
>       print**; a draft keeps the existing red **DRAFT** stamp. **A cancelled
>       slip never prints.** Sorted by name, one per page, each sheet
>       byte-identical to that slip's own print. A no-print summary above:
>       *X issued, Y drafts (stamped DRAFT)*, and every ticked person with no
>       slip named with *create the draft first*. Unknown or out-of-month ids
>       are ignored; the number of ids is capped at the employee count.
>    b. **Issue selected** (`POST /payroll/issue-selected`, `payroll.issue`,
>       drawn only for a holder). The **first POST writes nothing**: it lists
>       the drafts to be issued (name, net payable, carry if any), their total
>       net, and every ticked row skipped with its reason (already issued / no
>       slip / cancelled). The **second POST** calls the existing `issue()` per
>       draft — so the refresh and the advance carry-forward are the single
>       issue's, not a reimplementation — and returns to the register with
>       *N issued, M skipped*. Permission and draft status are re-checked on
>       the second POST; the first page is never trusted.
>    c. **Create drafts for selected** (`POST`, `payroll.edit`):
>       `create_draft()`'s rules, for the ticked people only. The existing
>       *Create the month's missing drafts* button stays as it is.
> 4. **`/payroll/print-month` is unchanged** (Issued only) with one exception:
>    when nothing is issued but drafts exist, its empty message says how many
>    are drafts and to issue them or use *Print selected*.
> 5. **No new permission.** Every new endpoint is registered in
>    `auth.ROUTE_PERMISSIONS` under an existing `payroll.*` permission; the
>    access matrix gains the endpoints and no role cell moves.
>
> **The agent may add, and must declare:** a third filter, `status` = All /
> Draft / Issued / No slip, so that *show drafts, select all, issue* is one
> pass. Manas named it as his addition to the brief; it is recorded here as a
> judgement call, not a client ask.
>
> **The gate is not lifted.** It is still the default and it still stands.
> Overrides are not a precedent and do not make a subsequent one automatic; an
> override remains a decision that is taken and recorded, never one an agent may
> take, infer, or extend.

> ### ⚠ AUTHORISATION — 14 November 2026, by Yogesh choosing option A from a mock — THE SF MARK 15 mm LEFT AND 3 mm HIGHER ON PRINTED DOCUMENTS · NO CHARGE · POST-GO-LIVE
>
> **A new block, not an amendment.** Every earlier block stands except where
> named here. This is the **seventy-fourth** occasion, written directly on
> `antigravity-dev`. **No figure, no field and no route moves** — this is the
> position of the artwork on the printed letterhead and nothing else. **No
> charge**: round 2 of the correction under the seventy-second block.
>
> **Why the seventy-second block fell short.** `36a7e95` (8 Nov) moved the mark
> up 17 px inside the banner — **1.15 mm on paper, which nobody can see** — and
> deliberately did not move it left, because the mark already sat at the
> artwork's own left edge. The client saw no change.
>
> **What was asked (option A, chosen from a mock):** on every printed document
> the SF mark moves **15 mm further LEFT and 3 mm HIGHER** than where it printed.
> Its **size does not change**. **SAMRUDDHI FIRE** and the tagline **do not
> move** and do not change size. **Nothing below the banner moves.** Printed
> documents only; the landing page and on-screen chrome are out of scope.
>
> **What was done — one picture, as preferred.** `assets/letterhead-banner.png`
> is now **2150 × 318** (was 1928 × 274), built on Linux by moving pixels, no
> resample, same 64-colour palette: the old artwork pasted at (222, 44) byte for
> byte, then the mark's columns moved back to (0, 0) byte for byte. At 1928 px =
> 130 mm that is 222 px = 14.97 mm left and 44 px = 2.97 mm up. In
> `branding.letterhead_top()` only the img's inline style changed: width
> `130mm × 2150 / 1928` (same scale), left = the old centring less the added
> 222 px, top margin **−11.21875px** (= −718/64 CSS px, the added 44 rows as
> Chromium floors them — `calc(−130mm × 44 / 1928)` left everything below
> 1/64 px low, measured). `max-width:100%` kept; the text fallback unchanged.
> `assets/build_banner.py` carries the new figures (text shifted +222/+44 on a
> canvas grown by the same; the crop does the rest) and the size/ink check.
>
> **Measured on paper** (headless Chromium, A4, PDF rasterised at 600 dpi; ink
> = luminance < 235), 24 renders over 13 endpoints, every page (41):
>
> | | Portrait (PO, TI, PI, RA, merged, DC, DPO, WO, quotation, legacy sheet) | Landscape (BOQ, joint sheet) |
> |---|---|---|
> | Mark left | 40.68 → **25.87 mm** (−14.82) | 84.33 → **69.26 mm** (−15.07) |
> | Mark top | 10.88 → **7.96 mm** (−2.92); 17.23 → 14.31 on label-band pages | same |
> | Mark ink w × h | 17.57 × 14.52 → 17.53 × 14.48 (one 600-dpi pixel) | 17.53 × 14.52 → 17.53 × 14.48 |
> | Name left / top / right / bottom | **+0.127 / +0.042 / 0 / +0.042 mm** | **−0.085 / +0.042 / 0 / +0.042 mm** |
> | Gap mark → name | 2.37 → 17.36 mm | 2.37 → 17.36 mm |
>
> ⚠ **The name's residual is accepted, not zero.** Chromium paints a picture
> into its rect snapped to whole CSS px (492 px for the 1928-px banner before;
> 548 px for 2150 now); holding the scale exactly would need 548.656 px. No
> one-picture layout can avoid it. It was reported as a stop under the brief,
> with two pictures (name banner byte-identical + a separately placed mark) as
> the alternative, and **Manas accepted the one-picture result on 14 Nov 2026**.
> It is under half a CSS pixel and invisible on paper.
>
> **What did not move:** every element rect outside the banner, every scroll
> height and every page count is identical (the 3-copy TI still 6 pages); with
> the inlined PNGs masked every page's HTML is identical except the img style,
> so copy labels, sign + stamp block, Make column, round-off, HSN, bank block
> and amount in words are untouched. Mark top ≥ 5 mm everywhere (minimum 7.96).
> Not clipped on the landscape BOQ or joint sheet; same offset from the name.
> **Fourteen print goldens re-baselined once**: `letterhead` everywhere plus
> `signature` on TI, RA, merged and DC; every delta exactly +1,350 bytes per
> banner. Previews: `docs/previews/2026-11-14-logo/`. **Not deployed** — prod
> waits for the client's OK.

> ### ⚠ AUTHORISATION — 17 November 2026, by Manas Gawde — DELIVERY CHALLAN WITHOUT A BOQ, EXTRA ITEMS ON ANY CHALLAN, AND A PO / PI NO-BOQ CHECK · NO CHARGE · POST-GO-LIVE PROD HOTFIX
>
> **A new block, not an amendment.** Every earlier block stands. This is the
> **seventy-fifth** occasion, written **directly on the production box**
> (`samruddhi-prod`, branch `antigravity-dev`, then 0 ahead / 5 behind
> origin — nothing pulled). Manas chose **"Authorise, no charge"** when asked
> to record this block before any code was written.
>
> **What was asked:** (A) a delivery challan with no BOQ — `boq_id` None,
> consignee picker + free text, optional project with a snapshotted name;
> (B) *Add extra item* rows on every challan, create and edit — Description,
> Qty > 0, Unit — reusing the manual PO's Specification-library picker, never
> writing the library, stored `line_id` None, `extra` True; (C) extras print
> in the same four columns after the BOQ lines, copy labels, sign/stamp and
> the 16 Nov title fix intact, the DC print golden byte-identical; (D) no-BOQ
> challans never on the RA-from-DC picker, rows without `line_id` skipped, an
> extras-only challan never "unbilled", a screen-only *Extra item, not
> billed* chip; (E) the same DC series; (F) a no-BOQ challan with a project
> shows on it; (G) existing permissions, no access-matrix change, no
> migration. Then: confirm a manual PO needs no BOQ or quotation, and a
> proforma can be raised without a BOQ — building a no-BOQ PI only if it
> needs no edit to frozen `quotation.py` / `product.py` and no new tax logic.
>
> **Judgement calls, declared:** the library picker offers the
> **Specification library only** (not the PO's "BOQ items" group — a BOQ line
> taken as an extra would escape dispatch tracking); "Kg" already exists in
> `units.DEFAULTS`, so the unit list is unchanged; while a challan's lines
> are locked (billed, lock 3) its extras are locked with them; `/dc/`'s page
> golden re-baselined `main` only, +78 bytes, the button, proved by stripping
> it back to the old digest; `ra.unmatched_rows()` is untouched, so an extra
> on a challan picked into an RA bill is still listed as *Unmatched, not
> prefilled*.
>
> **What the PO / PI check found.** **Manual PO: no change.** `/purchase/create`
> already takes no BOQ and no quotation (`quotation_id` optional), with
> Specification-library + BOQ picks (`buypick.py`) and free-text extra parts.
> **PI: a gap, closed.** A proforma could be raised only from a quotation or a
> BOQ. `/proforma/new` (`proforma.create_standalone`, under the existing
> `proforma.create`) raises one with neither: customer typed or filled from the
> address book, lines typed or added from the library, figures by
> `lineedit.tax_figures()` — the arithmetic `/proforma/edit` already uses, so
> **no new tax logic** — and **no edit to `quotation.py` or `product.py`**.
> Declared: a new endpoint, so `docs/ACCESS_MATRIX.md` was regenerated (223
> endpoints; no permission, role or grant moved) and PROGRESS.md's B5 count
> follows it; `/proforma/` page golden re-baselined `main` only, +77 bytes,
> the button, proved the same way as `/dc/`.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 17 November 2026, by Manas Gawde — PRODUCT INQUIRY WITHOUT A BOQ, AND EXTRA ITEMS ON ANY INQUIRY · NO CHARGE · POST-GO-LIVE PROD HOTFIX 2
>
> **A new block, not an amendment.** Every earlier block stands. This is the
> **seventy-sixth** occasion, written **directly on the production box**
> (`samruddhi-prod`, branch `antigravity-dev`, from `c96fe71`, then 2 ahead /
> 5 behind origin — nothing pulled). Recorded **"authorised, no charge"** on
> Manas's written brief for this hotfix.
>
> **What was asked:** (A) a Product Inquiry (`po_draft.py`, series `SF/DPO`)
> with no BOQ — `boq_id` None, the supplier picker + free text, an optional
> project with a snapshotted name; (B) *Add extra item* rows on every
> inquiry, create and edit, through the same Specification-library + free-text
> picker as the 17 Nov challan extras — Description, Make, Qty, Unit, Pcs and
> the existing named picture — never writing the library, stored `line_id`
> None, `extra` True, at least one line overall; (C) the same series and
> counter, the print unchanged in layout with extras after the BOQ lines, the
> BOQ-inquiry print golden byte-identical; (D) *Convert to Purchase Order*
> for no-BOQ inquiries and extras, rates prefilled from the library's supply
> base rate else blank, BOQ lines converting exactly as before; (E) a no-BOQ
> inquiry on its project's page with the P&L unmoved; (F) existing
> permissions only.
>
> **Judgement calls, declared:**
> 1. **The challan's extras helpers were LIFTED into a new leaf,
>    `extraitems.py`**, not copied: `po_draft.py` may not import
>    `challan.py` (`test_the_two_consumers_of_the_picker_do_not_know_about_
>    each_other`). `challan.py` keeps its function names as thin wrappers;
>    every `/dc` page (create with and without a BOQ, edit with an extra,
>    view, print) was rendered before and after and is **byte-identical**.
> 2. **An extra converts into the real order's EXTRA LINES**, prefilled on the
>    conversion form's GET, never through the BOQ-line path — that path keys
>    every posted value on `line_id`, so two extras would have collided on
>    `""`. The BOQ-line path is unchanged.
> 3. **An extra's description is capped at 200 characters**, the PO extra
>    line's own cap, so nothing is cut silently at conversion (the challan
>    keeps 500).
> 4. **A picture on an extra**: a select over the item's library on the edit
>    form (and on a refused redraw); a blank new row has no description to
>    offer a library for, so a NEW picture is uploaded on the inquiry's
>    Pictures page, which addresses lines by position and needed no change.
>    The picture's NAME does not travel into a PO extra line (that record
>    carries only `image`).
> 5. **Qty above 0** on an extra, the challan's rule (a BOQ line on this
>    document may still be 0, unchanged).
> 6. **The lock-after-convert rule is untouched** — since 2 Nov 2026 a
>    converted inquiry is editable and the edit is logged; extras follow it.
> 7. No-BOQ create is `?noboq=1` on the existing `/po/create` — **no new
>    endpoint, no access-matrix change**. `pnl.py` is untouched (it counts
>    inquiries by BOQ only and an inquiry carries no money); a test asserts
>    `project_pnl()` is equal before and after.
> 8. Goldens: `/po/print` **byte-identical**; `/po/` register `main` only,
>    +91 bytes (the button; stripping it gives the old digest); the pinned
>    `/po/create` form re-baselined in `js` (the extras section) and `head`
>    (one rail line: *Spec Library* 0 -> 56, because that fixture starts with
>    an empty library and the section seeds the genuine default one, as
>    `/dc/create` already does) — with the section stubbed out the form
>    hashes to the old digest exactly. Every DC page and the BOQ inquiry's
>    view, print and conversion pages were byte-compared before and after.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 17 November 2026, by Manas Gawde — THE TYPED DOCUMENT NUMBER FOR EVERYONE WHO CAN CREATE THE DOCUMENT · NO CHARGE · POST-GO-LIVE PROD HOTFIX 2, PART B
>
> **A new block, not an amendment.** Every earlier block stands except where
> this one says it reverses one. The **seventy-seventh** occasion, written
> directly on `samruddhi-prod`. Recorded **"authorised, no charge"** on
> Manas's written brief, which cites the owner's ruling of 27 October: the
> number may be overridden by hand on ALL numbered documents, Tax Invoice
> included, forward only. The client reported they could not do it on the
> Tax Invoice, PO, DC and others.
>
> **Diagnosis.** The field and the forward-only rule (`docnum.py`) were
> already on every numbered document's create form (and, from 2 Nov, most
> edit forms). The gap was WHO: `docnum.override` was Owner + Director by
> default (fifty-fourth block), and on the live box only those two roles held
> it — the Sales Manager, Purchase Manager and Accountant logins (3 of 7)
> saw the box read-only everywhere.
>
> **What changed.** ⚠ **This reverses the fifty-fourth block's default.** On
> the endpoints of `auth.DOC_NUMBER_CREATE_PERMS`, `docnum.override` is
> IMPLIED by that document's create permission. One rule in `auth.has_perm()`;
> no stored role, grant or route classification moved; no document module was
> edited (`quotation.py` stays frozen); a login's own BLOCK list still wins.
> Forward-only stays server-side and the counter still moves past a typed
> number. The TI's non-printing GSTR-1 gap note already existed
> (`number_field(skip_note=True)`) and now reaches every TI creator.
> `docnum.override`'s panel list gained the eleven forms that already asked
> for it by name; `docs/ACCESS_MATRIX.md` regenerated (counts unchanged).
>
> **Judgement calls, declared:** (1) implied, not granted — granting would
> need a write to the live `roles` table, which this hotfix may not make;
> (2) the existing 2 Nov forward-only number box on the EDIT forms of
> documents with no draft state (PI, quotation, inquiry, DC, RA number,
> receipt, measurement sheet, work order, BOQ) was **left as it is**, though
> the brief says an issued document's number is never editable — removing a
> capability the 2 Nov block granted is a decision for the owner, not a gap
> fix; the TI's edit form keeps its number locked and the PO's stays typeable
> only while `Draft`. **Skipped, needs new numbering logic:** the single-leg
> RA bill's statutory `tax_invoice_ref` (free text, no forward check — §7 gap
> 32) and merged-RA edit (no number field). The payslip carries no number.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 17 November 2026, by Manas Gawde — A DELIVERY CHALLAN FROM A PURCHASE ORDER · NO CHARGE · POST-GO-LIVE PROD HOTFIX 3
>
> **A new block, not an amendment.** The **seventy-eighth** occasion, written
> directly on `samruddhi-prod` from `1c90ab4` (then 4 ahead / 5 behind
> origin, nothing pulled). Recorded **"authorised, no charge"** on Manas's
> written brief.
>
> **What was asked:** a challan raised from a purchase order — *Create DC* on
> the order's view (not on a Cancelled order, refused server-side too) and a
> *DC from PO* chooser on the register; every order line ticked at its
> remainder (ordered minus dispatched on live challans from it, derived),
> amber over the remainder but saved, nothing ticked refused, no rates;
> `source_po_id` / `source_po_ref`; a BOQ order's BOQ lines keeping `line_id`
> so RA-from-DC counts them, a no-BOQ order's lines and every order extra
> line as challan extras; the project from the order; the consignee never the
> vendor, prefilled from the order's delivery address; `po_no` / `po_date`
> left typed by hand; an ordinary challan in every other respect, print
> goldens byte-identical; *Dispatched on DCs* on the order's view, its print
> unchanged; existing permissions only.
>
> **Judgement calls, declared:**
> 1. **A leaf, `dcpo.py`**, holds the order's keyed lines and the dispatched
>    sum: `challan.py` and `purchase.py` may not import each other and both
>    need the same answer. The route is `?po=` / `?frompo=1` on the existing
>    `/dc/create` — no new endpoint, no access-matrix change.
> 2. **"Non-cancelled DCs": a challan has no cancelled state** (no cancel
>    route, no status; the live box's 4 challans carry none). A DELETED
>    challan frees its quantity; `dcpo` also skips a record marked cancelled.
>    No cancel feature was built.
> 3. **"BOQ-linked" means the order line's `line_id` is a line ON the
>    order's BOQ.** A line added by hand to a product inquiry carries a minted
>    id on no BOQ; it becomes an extra so it cannot be tallied against a BOQ
>    line. An order whose BOQ is no longer in the store gives a no-BOQ challan.
>    A superseded BOQ revision is still used (it is on the revision chain).
> 4. A BOQ-linked line is snapshotted through the ordinary picker, so its
>    description, unit and spec header are the BOQ's — exactly a BOQ
>    challan's line — not the order's wording.
> 5. **Project**: offered (prefilled, editable) on a no-BOQ challan only; a
>    BOQ challan's project is its BOQ's, as for every BOQ challan.
> 6. **Consignee name blank**, address from the order's `delivery_to` (the
>    ordinary challan opens at our own name; the brief said blank otherwise).
> 7. Over the remainder: an amber note on the form, a derived screen-only
>    band on `/dc/view`, and the saved message — no new alert style.
> 8. `po_key` survives an edit (BOQ rows by `line_id`; extras by a hidden
>    `xi_ref` that `extraitems.py` carries behind a flag, off by default, so
>    every other challan form is byte-identical). `I:`/`X:` keys are positions
>    on the order.
> 9. A test forbids the word "cancelled" in `challan.py`; the leaf's helper
>    is named `is_withdrawn_po()`.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 17 November 2026, by Manas Gawde — THE TAX INVOICE NUMBER SET TO MATCH TALLY PRIME · NO CHARGE · POST-GO-LIVE PROD HOTFIX 4
>
> **A new block, not an amendment.** The **seventy-ninth** occasion, written
> directly on `samruddhi-prod` from `351eaf5` (then 5 ahead / 5 behind origin,
> nothing pulled). Recorded **"authorised, no charge"** on Manas's written
> brief. ⚠ **It changes the fifty-fourth block's forward-only rule FOR THE TAX
> INVOICE NUMBER when a Tally number is typed**, and the 2 November "number is
> locked" rule on an issued RA bill, merged RA and tax invoice: Tally Prime is
> the master of the GST series.
>
> **What was asked:** a tax invoice number settable on create and edit,
> issued included, cancelled locked, on single-leg and merged RA bills and on
> the standalone tax invoice; any non-blank trimmed value, not forward-only;
> duplicates (trimmed, case-insensitive) across the TI, RA and merged
> collections refused on create and edit, naming the holder; history
> `{old, new, by, at}` on the view only; print unchanged but for the number;
> anyone who can edit, a per-login BLOCK of `docnum.override` still winning.
>
> **Judgement calls, declared:**
> 1. **No new endpoint.** The box rides on pages that exist: `/ra/create`,
>    `/ra/edit` (draft), `/ra/edit-text` (issued), `/merged/create`,
>    `/merged/edit`, `/invoice/from/…`, `/invoice/from-boq/…`,
>    `/invoice/edit`. Access matrix unchanged.
> 2. **The standalone TI was built, not skipped**: its number is `ref`, the
>    record's own field, and setting it is a stored string — no numbering
>    logic changed. A Tally number typed at create spends no series number.
> 3. **On create the series box stays** beside the Tally box; the Tally box
>    wins when filled. Blank keeps every automatic path exactly as it was.
> 4. **An unchanged number is never re-checked for duplicates**, so a legacy
>    collision (none on the live box today — read-only check) cannot lock a
>    record out of its other edits. Blank is refused on an edit.
> 5. **A leg of a live merged RA gets no box**: the merged document carries
>    the one statutory number (Rule 46: one serial per billing).
> 6. **`raboth.py`** (both legs + merge in one POST) was not given a box;
>    the merged document's number is corrected on `/merged/edit` afterwards.
> 7. Length capped at 64 characters (a storage cap, not a GST rule); control
>    characters refused.
> 8. The forward-only `docnum` validator still reads a typed value's trailing
>    digits as an ordinal (`125/26-27` → 27). It matters only to the series
>    box, whose prefill is always accepted (gap 83).
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 17 November 2026, by Manas Gawde — PO AND DC NUMBERS SET BY HAND, FREE FORMAT · NO CHARGE · POST-GO-LIVE PROD HOTFIX 5
>
> **A new block, not an amendment.** The **eightieth** occasion, written
> directly on `samruddhi-prod` from `42d49db` (then 6 ahead / 5 behind origin,
> nothing pulled). Recorded **"authorised, no charge"** on Manas's written
> brief: the client changes the PO and DC number to whatever they need, like
> the tax invoice. ⚠ It changes the fifty-fourth block's forward-only rule
> for these two numbers when the free box is used.
>
> **What was built:** the free-format box on every PO and DC create form; a
> NUMBER-ONLY save for a PO in every status but Cancelled (no fuller editing
> of a non-draft order); the box on the DC edit form; duplicates refused
> within the same type, naming the holder; history `{old, new, by, at}` on
> the view only; print unchanged but for the number; permission = whoever can
> post the page, a per-login BLOCK of `docnum.override` still winning.
>
> **Judgement calls, declared:**
> 1. **One leaf, generalised**: `tinum.py` gained per-type KINDS; the TI
>    entry is hotfix 4's behaviour exactly (its tests pass unchanged).
> 2. **The PO number-only save rides on `/purchase/<id>/update`** (its
>    `purchase.edit` permission) with a `number_only` flag — no new endpoint,
>    access matrix unchanged.
> 3. **On the DC edit form the forward-only box stays**; the free box under
>    it wins when changed. On every create form the free box wins when filled.
> 4. **Counters.** A free PO value whose last `/` segment is digits is
>    counted by the scan (forward only), deliberately: skipping it would let
>    the minter issue a typed number later. A typed DC number in the stored
>    counter's own shape moves the counter past it. ⚠ **A rename could move a
>    scanned series BACK** (the highest number renamed away), so
>    `tinum.keep_counter()` holds the series with its existing FLOOR — and
>    this is applied to hotfix 4's TI / RA / merged renames too, which had
>    the same gap. Recorded as a correction to the seventy-ninth block.
> 5. **A DC from a PO keeps its `source_po_ref` snapshot**; the DC view's
>    button names the order's current number and "(raised as …)".
> 6. A challan has no cancelled state, so nothing locks a DC's number.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 17 November 2026, by Manas Gawde — BILLING ABOVE THE BOQ QUANTITY ON RA AND TI · NO CHARGE · POST-GO-LIVE PROD HOTFIX 6
>
> **A new block, not an amendment.** The **eighty-first** occasion, written
> directly on `samruddhi-prod` from `a359d30` (then 7 ahead / 5 behind origin,
> nothing pulled). Recorded **"authorised, no charge"** on Manas's written
> brief: *billing above BOQ quantity is normal in their trade (site
> measurement exceeds BOQ). It must be allowed, never silent.*
>
> **Diagnosis — which guard fired.** One: `ra.overclaims()` reason
> `"overclaim"` (cumulative claim vs the approved BOQ quantity,
> `OVERCLAIM_TOLERANCE` 0.0), reached through `ra._validate()` on `/ra/create`,
> `/ra/edit` and `/raboth/create`. **Not** the dispatched cap
> (`dc_overclaims()`, only on a bill raised from challans), **not** the
> measurement cap (`"overmeasured"` / `"not_measured"`, only with an approved
> sheet on the chain), **not** an amount check. `/merged/create` (pairing two
> existing bills) has no quantity check. **The TI-from-BOQ path had NO
> quantity check at all** — it billed above the BOQ silently.
>
> **What was built** (`boqexcess.py`, a leaf): the BOQ-quantity ceiling is a
> WARNING. A line whose cumulative claim passes its BOQ quantity draws an
> amber per-line table (BOQ qty, already claimed, this claim, excess) and ONE
> reason box for the bill; blank is refused with a message. Saved, the bill
> carries `excess_lines` `[{line_id, item_no, leg, boq_qty, previously, this,
> cumulative_after, excess}]` and `excess_reason`, snapshotted at save, never
> recomputed; a bill within its schedule carries neither key. A screen-only
> amber "Billed above BOQ" band on `/ra/view`, `/merged/view` (from the legs'
> snapshots), `/invoice/view` and `/boq/view`. Prints unchanged. No permission
> change, no new endpoint.
>
> **Judgement calls, declared:**
> 1. **`ra.overclaims()` is unchanged** — it is still the detector; only
>    `_validate()` decides which reasons are soft. The measurement cap, a line
>    not in the schedule and the dispatched cap stay HARD, reason or none.
> 2. **TI-from-BOQ gained the warning** (it had no guard): cumulative over the
>    chain's LIVE BOQ tax invoices only, summed on `line_id`. RA bills are
>    **not** added in — §7 gap 78 is unchanged. The TI **edit** carries the
>    same rule for a BOQ invoice, so create-then-edit cannot walk round it.
> 3. **The snapshot carries `item_no`, `leg`, `previously` and `this`** besides
>    the four named fields — labels for the band; nothing keys on `item_no`.
> 4. **The merged set takes ONE reason** and stamps it on each leg that is
>    above; the merged record stores nothing (it holds no claims).
> 5. **A draft edit re-snapshots** at its save (the prior reason is
>    prefilled); edited back within the schedule, both keys are removed.
> 6. **The form's cap hint keeps its words** and adds one sentence saying
>    billing above is allowed with a reason.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 17 November 2026, by Manas Gawde — DELIVERY CHALLAN QTY (MTR) AND QTY (NOS) · NO CHARGE · POST-GO-LIVE PROD HOTFIX 7
>
> **A new block, not an amendment.** The **eighty-second** occasion, written
> directly on `samruddhi-prod` from `ac887bc` (then 8 ahead / 5 behind origin,
> nothing pulled). Recorded **"authorised, no charge"** on Manas's written
> brief: the challan's quantity in two columns, matching the client's own
> paper DC 63 — Sr.No | Description | Qty (Mtr) | Qty (Nos) | Unit. Pipe
> carries both (482.4 Mtr, 80 nos); fittings and valves carry Nos only.
>
> **What was built** (`dcqty.py`, a leaf): a DC line gains optional
> `qty_mtr` / `qty_nos`; at least one above 0. `qty` stays and is the
> **billing quantity — the line's OWN unit** (Mtr line → `qty_mtr`, Nos and
> every other unit → `qty_nos`), set at save. Two boxes on every DC form (BOQ,
> no-BOQ, from PO, extras, edit), the source quantity prefilled into the box of
> its unit. RA-from-DC, the dispatched remainder, over-dispatch, the PO
> remainder and the P&L count `dcqty.billing_qty()`; the other column is
> information only. The print: five columns, blank cells where empty. **No
> migration**: a line saved before renders by its unit.
>
> **A deliberate print change**, re-baselined ONCE: `DC_WHOLE` 224faaf4353a2f58
> / 182465 → 24cefc7b6a33e6be / 182918, blocks `items` and `signature` (the
> last marker, which runs through copies 2 and 3's items tables). Proved in the
> golden's own fixture: the new page with its three items tables put back is
> the old digest exactly. No other golden moved.
>
> **Judgement calls, declared:**
> 1. **The Unit column names the unit of the SECOND column** — "Nos" for a
>    Mtr, Nos, No or Pcs line, the line's own unit (Kg, Set, Lot, Sq M …)
>    otherwise, whose quantity sits in the Nos column. A Pcs line prints
>    "Nos".
> 2. **Mtr spellings**: Mtr, Mtrs, m, meter(s), metre(s), rmt, rm. **Nos
>    spellings**: Nos, No, Pcs, Pc, number(s). Case and full stops ignored.
> 3. **`qty` is kept as the stored billing quantity** rather than computed at
>    every read, so every reader written before this block stays correct; the
>    counters also read `billing_qty()` explicitly.
> 4. **A Mtr line with only its Nos box filled is saved** (at least one > 0)
>    and counts 0 toward billing — the other column is never counted.
> 5. **Both boxes blank is refused** on the two-box form; the old rule "a blank
>    box falls back to the BOQ quantity" survives only for a single-`qty` POST
>    (Import from Excel, an older page), placed by unit.
> 6. **The shared BOQ picker and extra-items leaf gained a `two_qty` flag**,
>    off by default, so the PO, PI, TI and measurement forms are unchanged.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 21 November 2026, by Manas Gawde — BOQ RATE BASIS (SUPPLY / INSTALLATION / SITC) AND THE 24 CARAT PRINT · NO CHARGE · POST-GO-LIVE PROD HOTFIX
>
> **A new block, not an amendment.** The **eighty-third** occasion, written
> directly on `samruddhi-prod` from `9932099` (12 ahead / 0 behind origin
> as last fetched, nothing pulled). The two PO *Deliver To* hotfixes
> (`d38687c`, `49d9518`) carried no block of their own; this one does.
> Recorded **"authorised, no charge"** on Manas's written brief: the client's
> BOQ rates are often ONE combined Supply + Installation rate (SITC), the
> import put it on the supply track, and the print read wrong.
>
> **What was built.** A BOQ-level `rate_basis` — `split` (default; an absent
> key reads as it, no backfill), `supply_only`, `installation_only`, `sitc`
> (one rate, stored on the SUPPLY track, installation blank). A select on
> `/boq/create` and `/boq/edit` (the existing edit route, gated `boq.create`,
> every change logged with who and when); Import from Excel asks **"Rate in
> this sheet is for"** at the column step and prefills it. The invariant
> refuses `sitc` / `supply_only` while a line carries a non-zero installation
> rate (unit or base) and `installation_only` while one carries a supply rate,
> naming the items; nothing is zeroed and no amount moves. Revisions carry it.
> The print: SITC one "Supply + Installation (SITC)" pair, single-track bases
> one track, totals foot; `split` byte-identical (no golden moved). RA: the
> SITC rate bills on the supply leg at its full rate; installation skips it
> (no rate). The supply leg reads "Supply (SITC)" on links. No RA / PI / TI
> print changed.
>
> **The print bug.** SF/BOQ/26-27/0010 (`bc79080a-…`, "24 Carat", imported
> 21 Nov) printed 200 with a valid table — the sheet's one rate column is
> headed **SITC** and went to Supply, so 83 lines printed with empty
> Installation columns and "Installation 0.00". The live record was NOT
> flipped; the owner sets *Rate basis* on `/boq/edit`.
>
> **Judgement calls, declared:**
> 1. **A fourth import choice, "Separate Supply and Installation columns"**
>    (`split`). With only the brief's three, every two-track sheet (Kiyan
>    Heights, the Sify shape) would be refused by the invariant.
> 2. **Required on the page, not on the wire**: the card posts
>    `rate_for_offered=1`; a POST without it reads as before (`split`).
> 3. **A known layout skips the preview only when it remembers a choice** —
>    every layout confirmed before today stops once.
> 4. **The invariant counts a base rate as a rate**, so a hidden column can
>    never conceal a figure.
> 5. **`/boq/view` hides the empty track too** (one builder for both).
> 6. **"Amount (SITC)"** heads the SITC amount column; the rate column carries
>    the full "Supply + Installation (SITC)".
> 7. The sheet header's *Project: DATE: 21.02.2024* on 0010 (the name detector
>    took a date line as the title) is **reported, not changed** — an editable
>    suggestion, and a heuristic outside this scope.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 23 November 2026, client-fix brief (ruled 6 November 2026) — ATTENDANCE IMPORT: THE PROJECT AT A SHARED SITE IS PICKED PER WORKER · NO CHARGE
>
> **A new block, not an amendment.** The **eighty-fourth** occasion, written
> on `antigravity-dev` from `1b8137f` (production = origin tip, confirmed
> before any change). Item 1 of the 23 November brief. Recorded **"authorised,
> no charge"**.
>
> **What prompted it.** A sheet site name that maps to an address carrying
> two or more projects refused the commit ("2 projects are at that site") —
> RIL Jamnagar and RIL Jamnagar Shed share one site address, and the
> sixty-eighth block's once-per-site-name answer cannot say that the workers
> on one JAMNAGAR tab are split between them.
>
> **What was built** (`payimport.py`, one new reader in `attendance.py`):
> on the import preview, each worker on a shared site gets a project select
> for their rows at that site (`wproj_<first row>_<site index>`), defaulting
> to the project that worker was on **at that address** last month
> (`attendance.project_last_month_at()`, unanimous only, overhead counts),
> else blank and required. The commit refuses a blank, naming the person and
> the site, and refuses a project not at the row's site. Single-project
> sites behave exactly as before. One worker, one site per day is unchanged.
> Built on `727e28d`.
>
> **Judgement calls, declared:**
> 1. **The saved site mapping no longer answers a shared site's PROJECT**;
>    it still preselects the address. A remembered one-project-per-name
>    answer is the very default this block removes.
> 2. **`sproj_<i>` is no longer drawn and is still ACCEPTED** when posted, as
>    a site-wide answer — refusing it would turn a scripted or saved post
>    into a lost import. `proj_<i>` (sixty-sixth block) likewise.
> 3. **"At that site" is the ADDRESS**, not the sheet's tab name: a marking
>    stores the address, not the tab, so a worker who split last month across
>    the two projects at that one address gets no default.
> 4. **Every refused commit now carries the operator's picks back** (it was
>    only the linked-clash refusal), so a missed per-worker pick does not
>    cost the others.
> 5. **A worker's pick is drawn hidden** until the site's picked address
>    carries two or more projects; the page script reveals it when the site
>    select changes, and without script a refused commit brings it back
>    visible.
> 6. **`/attendance/mark` was checked and has NO such gap**: it already
>    carries a per-worker project select that is required on a shared site,
>    with the (whole-month, unanimous) last-month default. Not changed.
>
> **Tests.** Four tests pinning the sixty-eighth block's rule were rewritten
> with their old assertions quoted verbatim (`test_labour_assign.py` ×2,
> `test_payimport_tabs.py` ×2); five tests added. No golden moved.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 23 November 2026, client-fix brief — OWNER-ONLY SCREEN TO ASSIGN EXISTING UNASSIGNED ATTENDANCE TO PROJECTS · NO CHARGE
>
> **A new block, not an amendment.** The **eighty-fifth** occasion, on
> `antigravity-dev`. Item 2 of the 23 November brief. Recorded
> **"authorised, no charge"**.
>
> **What prompted it.** 81% of production's attendance markings (1,359 of
> 1,668) have no project, so project P&Ls understate labour.
>
> **What was built.** `GET,POST /attendance/assign-projects`
> (`attendance.assign_projects`). GET is a dry-run preview grouped by month
> and site: proposed project, markings, estimated labour Rs, reason. Rules in
> order: **(a)** the October 2026 hand-entered Jamnagar days go to RIL
> Jamnagar (ruled 6 Nov — 88 days); **(b)** a marking whose site carries
> exactly one project goes to it; **(c)** shared-site markings with no rule
> are listed for a per-worker pick on the same page, never guessed. POST
> applies only what was shown plus the picks made, logs who and when (on each
> marking through `editlog`, and per run in
> `STORE["settings"]["labour_assign_runs"]`), and is idempotent. Assigned
> markings are never changed; payslips are never altered. One endpoint added
> (223 → 224), no permission minted.
>
> **Judgement calls, declared:**
> 1. **Owner-only through a NEW set, `auth.OWNER_ONLY_PAGES`**, checked in
>    `_gate()` and `can_reach()`, on top of the existing `labour.assign`
>    (Owner + Director). Not `OWNER_ONLY`: that is the pinned destroy tier
>    and its refusal says "Deleting a document".
> 2. **How rule (a) finds "the 88"**: October 2026, no `import_batch` (hand
>    entered), unassigned, at the address-book site the ONE live project
>    named exactly "RIL Jamnagar" is filed at. The rule is not applied by
>    name-matching a site. **If the count is not 88 the rule is shown
>    UNTICKED** with a warning — the ruling named a number, and a different
>    one is a question for the Owner, not a licence.
> 3. **"Unassigned" = blank project and not overhead** (`assign_month()`'s
>    rule). A marking naming a since-deleted project is not blank and is not
>    touched here.
> 4. **"Only what was shown"** is enforced by signatures of marking ids and
>    targets per rule and per picked group: a POST whose recomputed proposal
>    differs writes nothing at all.
> 5. **Markings with no address-book site, or at a site with no project, are
>    counted and left** for `/attendance/unassigned` (where any live project
>    may be chosen and logged) — not proposed here.
> 6. **It lives in `attendance.py`**, not a module of its own, because the
>    labour-figure allowlist test forbids another importer.
> 7. **The estimate column is `labour_split_of()`'s total** (estimate +
>    actual), the P&L's own figure.
>
> **Tests.** `tests/test_assign_projects.py` (10). No golden moved; the
> Owner's `/attendance/unassigned` gains a button (not a pinned page).
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 23 November 2026, client-fix brief (ruled 23 November 2026) — HR DELETES HER OWN ATTENDANCE IMPORTS AND DRAFT PAYSLIPS · NO CHARGE
>
> **A new block, not an amendment.** The **eighty-sixth** occasion, on
> `antigravity-dev`. Item 3 of the 23 November brief. Recorded
> **"authorised, no charge"**. This block is the §0 decision
> `tests/test_owner_only_delete.py` requires before a destroy route changes
> tier.
>
> **Which delete it was.** On 13 November HR got a 403 "Only an Owner can do
> this" during an import fix. From the code: the only Owner-tier delete on
> the import screen is **`payimport.delete_import`** — `/payroll/import/`
> drew its *Take out* link on `has_perm("payroll.delete")`, which HR holds by
> default, while the endpoint was in `auth.OWNER_ONLY`, so HR was shown a
> link that the gate refused with exactly that page. (The muster's per-day
> *Delete*, `attendance.delete_attendance`, is drawn unconditionally and
> refuses HR the same way; it is not part of this ruling and stays
> Owner-only.) ⚠ The in-app refusal log is in memory and does not survive
> a restart; prod's application log carries the line
> `access refused: user=… endpoint=… reason=Owner tier required` and is the
> confirmation.
>
> **What was built.**
> 1. `payimport.delete_import` left `OWNER_ONLY` for
>    `PERMISSION_ONLY_DESTROYS`: `payroll.delete` **plus**
>    `payimport.may_take_out()` — an Owner any import; anybody else only an
>    import they uploaded. Uploads now stamp `uploaded_by_id`.
> 2. **`GET,POST /payroll/slip/<id>/delete`** (`payroll.delete_slip`, under
>    the EXISTING `payroll.delete`): a **DRAFT** payslip only. Issued slips
>    are not deletable by anyone (they are withdrawn by cancelling, which is
>    unchanged under `payroll.issue`); cancelled stays as is. One endpoint
>    added (224 → 225), no permission minted, no role cell moved;
>    `docs/ACCESS_MATRIX.md` regenerated.
>
> **Role persistence on prod — no manual tick needed, stated plainly.**
> A role's permissions live in the stored role record (`STORE["roles"]`,
> `ensure_builtin_roles()` never rewrites an existing one), and a login may
> carry its own ALLOW/BLOCK lists (`perm_allow` / `perm_deny`). HR already
> holds `payroll.delete` in code since 29 October, and the 13 November
> refusal was the **Owner-tier** page, which `_gate()` only reaches AFTER
> the permission check has passed — so prod's hr@ login demonstrably holds
> `payroll.delete` now. This block changes code (`OWNER_ONLY`) and grants no
> permission, so **nothing needs ticking in /users or /roles**. (If hr@'s
> login ever had `payroll.delete` on its BLOCK list, the page it got would
> have been "You do not have access to this page" instead.)
>
> **Judgement calls, declared:**
> 1. **"Her own"** is enforced: a non-Owner holding `payroll.delete` (HR,
>    Director) may take out only an import they uploaded. An import staged
>    before this block carries only the uploader's NAME and is matched on the
>    user's display name or username exactly.
> 2. **"Issued payslips stay Owner-only"** is read as *no delete for an
>    issued slip at all* — none existed before and none is added; the delete
>    route refuses every non-draft for everybody, an Owner included.
> 3. **Pay ledger entries (`payroll.delete_entry`) and single markings
>    (`attendance.delete_attendance`) stay Owner-only** — not named in the
>    ruling.
> 4. **The Take-out link is now drawn through `can_reach()` and the own-import
>    rule**, so HR is no longer shown a link that refuses.
>
> **Tests.** `tests/test_hr_deletes.py` (10). `test_owner_only_delete.py`'s
> two pinned sets and `test_payroll.py`'s Owner assertion amended with the
> old assertions quoted. No golden moved.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 23 November 2026, client-fix brief (4a ruled 23 November 2026) — SITC FOLLOW-UPS: THE PI/TI LEG HEADING AND THE IMPOSSIBLE RA ACTIONS · NO CHARGE
>
> **A new block, not an amendment.** The **eighty-seventh** occasion, on
> `antigravity-dev`. Item 4 of the 23 November brief; follows the
> eighty-third block (rate basis). Recorded **"authorised, no charge"**.
>
> **4a — what was built.** A PI or Tax Invoice raised from an SITC BOQ
> heads its leg "Supply + Installation (SITC)" instead of "SUPPLY"
> (`proforma.boq_line_items()`, shared by the TI). Amounts, tax and
> numbering unchanged; split / supply_only / installation_only output
> byte-identical (proved per basis against the same schedule with no basis
> key).
>
> **4b — what was built.** On *Raise from this BOQ*, an RA action the rate
> basis makes impossible is drawn disabled with a one-line reason (in the
> chip's title and printed under the bar) instead of opening a form that can
> only refuse. SITC / Supply only: RA · Installation and RA · Supply &
> Installation. Installation only: RA · Supply and RA · Supply &
> Installation. The server-side refusal stays exactly as it was.
>
> **Judgement calls, declared:**
> 1. **The heading is a SNAPSHOT**, like every PI/TI row: documents raised
>    before this block keep "SUPPLY"; nothing is migrated.
> 2. **The exact casing of the ruling** ("Supply + Installation (SITC)",
>    `boq.SITC_TRACK_LABEL`) is used, not upper case like "SUPPLY".
> 3. **The basis alone decides 4b**, not a scan of the rates: the
>    eighty-third block's invariant (`rate_basis_problems()`) already refuses
>    a basis that hides a non-zero rate, so the missing track is empty.
> 4. **The other places a typed URL reaches** (the `/ra/create` leg picker,
>    `/raboth/create` directly) are unchanged — the brief names the BOQ's
>    action bar, and the server refusal holds everywhere.
>
> **Tests.** `tests/test_sitc_followups.py` (10). No golden moved — no
> pinned document is SITC, and the `split` bar is unchanged.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 23 November 2026, client-fix brief (asked 28 October 2026) — PICTURES ON THE REAL PURCHASE ORDER AT CREATION AND EDIT · NO CHARGE
>
> **A new block, not an amendment.** The **eighty-eighth** occasion, on
> `antigravity-dev`. Item 5 of the 23 November brief. Recorded
> **"authorised, no charge"**.
>
> **What prompted it.** The picture picker was only on `/purchase/from-boq`
> and `/purchase/from-draft`; a PO raised from scratch, or edited, could not
> take one at creation.
>
> **What was built.** `/purchase/create` (and so Import from Excel, which
> renders it) and `/purchase/edit/<id>` carry the Product Inquiry's picture
> control: optional, picked from the named reusable library, opening at the
> item's newest picture (the same item reuses the same picture), the name
> snapshotted on the line and printed under the picture. The PO print shows
> pictures the way the PI print does (`lineimage.cell()`); a PO with no
> pictures prints byte-identical — no golden moved. No route, permission or
> collection added.
>
> **Judgement calls, declared:**
> 1. **"Upload or pick" is read as the Product Inquiry has it**: the form
>    PICKS from the library; a new picture is UPLOADED on the order's own
>    Pictures page (`/purchase/pictures/<id>`, which already existed), which
>    registers it into the library under its name. No file box was put on a
>    create form — the forty-ninth and fifty-ninth blocks' measured reason
>    (nginx's own 413 at 8 MB; a refused save empties every file box) still
>    holds.
> 2. **The control appears only when the library offers something** for an
>    item on the form (or the line already carries a picture), so with an
>    empty library both forms are byte-for-byte what they were.
> 3. **On `/purchase/create` the select follows the picked item by script**
>    (the item is chosen in the browser); the server re-checks every id with
>    `apply_choice()` against the line's own identity, so the script decides
>    nothing. Verified in headless Chromium by hand, not by the suite.
> 4. **On the edit form only STORED lines carry the select** (named by
>    their stored position); a line added on the editor takes its picture
>    after the save.
>
> **Tests.** `tests/test_po_create_pictures.py` (5).
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 23 November 2026, client-fix brief — SMALL GAPS: EXCEL LINES ON NEW PI, RESUME AFTER BACK, THE FALLBACK PHONE, THE TI-NUMBER NOTE · NO CHARGE
>
> **A new block, not an amendment.** The **eighty-ninth** occasion, on
> `antigravity-dev`. Item 6 of the 23 November brief. Recorded
> **"authorised, no charge"**.
>
> **What was built.**
> - **6a.** The existing Excel line import (`/import/proforma`) is wired
>   into "New PI (no BOQ)" (`/proforma/new`): an *Add lines from Excel*
>   button, `?new=1` context, the rows landing in the form's own line editor.
>   Nothing is saved until the form's Save. No new route.
> - **6b.** Resume after Back on `/merged/create` and `/attendance/mark`,
>   the only create forms without it (`formdraft.py`).
> - **6c.** The fallback office phone `8898420303` → `8898606303` in
>   `branding.py` and `settings.py` (and the one test that posted it).
>   Prod's `/settings` already shows `8898606303`, so prod output does not
>   change; this is the default a box with no saved setting prints.
> - **6d.** ABOUT.md's note that the tax invoice number is not editable is
>   corrected: `42d49db` (§0 seventy-ninth block) made it editable.
>
> **Goldens moved — 6c only, proved.** The fallback phone prints in every
> letterhead the test fixtures draw, so **17 golden tests** moved: 11 in
> `test_print_golden.py` (TI, PI, PO, RA, DC, joint sheet, BOQ ×3, draft
> PO, merged TI), the PO-extra-lines cross-check that reads those pins,
> 2 page goldens (`/` and `/settings/`) and 3 work-order prints. **Proof:** both numbers
> are 10 digits, so with a test-time shim that maps `8898606303` back to
> `8898420303` inside every sha256 the suite takes, all 264 golden tests
> pass against the OLD digests unchanged — i.e. the phone digits are the
> only bytes that moved, and no length changed. Every re-baselined pin
> keeps its trail: `was <old> (fallback phone 8898606303, 23 Nov 2026)`.
>
> **Judgement calls, declared:**
> 1. **6a puts the rows in the main editor, not an "extra lines" box** — a
>    standalone PI has no copied lines to keep apart from them.
> 2. **6b on `/attendance/mark`** redraws a Resume through `_validate()`
>    (writes nothing) and does not show its refusal.
> 3. **6c re-baselined goldens** as the only declared change; historical
>    measurement tables in ABOUT.md that quote the old number are left as
>    the history they are.
>
> **Tests.** `tests/test_proforma_new_import.py` (3);
> `test_formdraft_everywhere.py` gains two forms (19 → 21, the count pin
> amended with the old value quoted).
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 25 November 2026, client ask — A ONE-PAGE PRICE SUMMARY BEFORE THE PRINTED BOQ AND QUOTATION, AND A PORTRAIT / LANDSCAPE CHOICE FOR THE WHOLE PRINT
>
> **A new block, not an amendment.** The **ninetieth** occasion, on
> `antigravity-dev`. **Commercial status: left for Manas to record.** Not
> deployed; prod deploy is a separate step.
>
> **The ask.** Samruddhi Fire sent their own RIL Jamnagar quotation workbook
> and said, in Marathi, that a quotation should look like it: *"first one page
> summary, then the rest of the sheet"*. Their tab "Summary": letterhead, a
> title band, "To, <client>", a centred subject line, a table of Sr. No. (the
> section letter) / System Description / Supply Amount / Installation Amount
> with a Total row, a "TAXES WILL BE EXTRA" band and a numbered "Terms &
> Condition :-" list. Their tab "Quotation" is what `/boq/print` already is.
>
> **Rulings (Manas, in the brief), as built.**
> - **R1** both prints: `/boq/print/<id>` and `/quotation/view/<id>`.
>   `quotation.py`'s **seventh narrow unfreeze**: one new function,
>   `set_print_orientation()`, plus lines inside `create_quotation()`,
>   `edit_quotation()` and `view_quotation()`; `tests/test_nav_user_chip.py`
>   names it.
> - **R2** the cover is page 1 and the document follows unchanged in
>   content. *Include price summary page* on the BOQ form and the quotation
>   form, default ON; `price_summary_on` absent reads ON, so every existing
>   document gets the cover.
> - **R3** ONE default terms list at `/settings` (add, remove, move up, move
>   down), seeded with the client's eleven terms verbatim, never over a list
>   the client has edited. COPIED into a document at create
>   (`summary_terms`) and edited on its own form after; the print reads the
>   document's copy, never the live list. `tools/backfill_terms.py` (dry run
>   by default, `--write` to apply, idempotent) fills the existing documents.
>   **Not run with `--write`**: it runs at deploy.
> - **R4** the title and the tax line are `/settings` text fields with the
>   client's wording as the defaults.
> - **R5** `print_orientation` on the document; a Portrait / Landscape switch
>   in the print page's action bar saves it. Absent = the document's own
>   page: the BOQ landscape, the quotation portrait.
> - **R6** a portrait BOQ is a RE-LAYOUT: Sr. No | Description | [Make] |
>   Qty | Unit | Supply Rate | Supply Amount | Installation Rate |
>   Installation Amount; area quantities and a discount's net rate print as a
>   small line under the description. The quotation in landscape is the same
>   sheet on the landscape frame (`docsheet.LANDSCAPE_*`).
> - **R7** SITC: ONE "Supply + Installation (SITC)" column. The quotation:
>   one row, one Amount column, then the tax lines, round off and grand total
>   it prints; the tax band only when it prints no tax.
> - **R8** the cover's figures are the chain's own (`boq.section_totals()`,
>   `boq_totals()`, `grand_of()`; the quotation's stored `subtotal`,
>   `tax_info`, `round_off`, `grand_total`). An empty section prints 0.00.
> - **R9** only the BOQ and `/settings` goldens moved (below).
> - **R10** every new string escaped; no em dash in any new printed or
>   on-screen text. **R11** the new leaf `pricesummary.py` (store + pipeline
>   only) holds the layout, the record and the widgets.
>
> **Asked and answered before building (Manas, 25 Nov 2026).**
> 1. **Make on the BOQ**: a BOQ line has no make field. Answer: a Make
>    column in **both** orientations, from the remark's own `Make: X` part
>    only (`boq.make_from_remark()`), drawn **only on a BOQ where a line
>    carries one**, and on `/boq/print` only.
> 2. **The quotation's cover columns**: a single **Amount** column.
> 3. **The footer**: no duplicate contact block; the repeating letterhead
>    already carries the address, phone, e-mail and web.
> 4. **The quotation's subject and row text**: **new fields on the form**,
>    `summary_subject` and `summary_system`; blank prints "<Ship To name, else
>    Customer> Quotation" and the Lead Sub-type, else "Fire Protection
>    System".
>
> **Goldens moved, declared.** `test_print_golden.py`'s three BOQ pins
> (BOQ, discounted BOQ, as-is BOQ), each in `head` and `foot-strip` only.
> **Proved:** with `pricesummary.is_on` forced False, all three differ in
> `head` alone (the new stylesheets and the Portrait / Landscape switch);
> letterhead, doc-box, party, sections, grand and signature are
> byte-identical. `test_page_golden.py`'s `/settings/` in `main` only (the new
> section). The quotation has no print golden. Every other print golden
> (TI, PI, PO, product inquiry, RA, DC, WO, measurement, merged TI, payslip)
> is untouched, and so is the catalogue-mode quotation form's `1d7725a`
> golden: the form section is spliced in the library mode only.
>
> **Judgement calls, declared:**
> 1. **The quotation keeps its own T&C block on the detail pages**
>    (`_build_tnc()`); the snapshot terms print on the cover only. R2 says
>    the document follows unchanged in content, so the two lists both print.
> 2. **`/boq/view` is unchanged**: no cover, no switch, no Make column. The
>    rulings name the print.
> 3. **Supply only / Installation only BOQs** show their one track's column
>    on the cover, the way their sheet prints.
> 4. **A no-tax quotation** (tax head *No tax*) prints the tax band, like
>    the client's own sheet.
> 5. **Permissions**: the BOQ switch under the existing `boq.print`, the
>    quotation's under the existing `quotation.edit`; no permission minted.
>    Without it the bar says which way it prints. Endpoints 225 → 227.
> 6. **A revision opens with its predecessor's terms and tick**; an edit with
>    the record's own; a record with none, with a copy of the default.
> 7. **Terms and tick changes are not edit-logged** (`editlog`): they are
>    not fields on `BOQ_EDIT_FIELDS` or the quotation's list.
> 8. **The orientation switch writes no edit-log row**: a print preference.
>
> **Tests.** `tests/test_price_summary.py` (23); `test_import_directions.py`
> gains the leaf (7 arrows). Counts adjusted with the reason written beside
> them: `test_boq.py` (the first section colgroup), `test_boq_print_columns.py`
> (+1 head each from the cover), `test_hardening.py` (3 settings records;
> the editor's script). Suite **6136 → 6166 passed**, 29 skipped, both runs
> with openpyxl 3.1.5, no client workbooks, no `.env`, no Python Playwright.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 26 November 2026, follow-up to the ninetieth block — THE TERMS LIBRARY, ONE TERMS LIST PER QUOTATION PRINT, AND THE SUMMARY FIELDS IN THE EDIT LOG
>
> **A new block, not an amendment.** The **ninety-first** occasion, on
> `antigravity-dev`, on top of `6fa9b67`. **Commercial status: left for
> Manas to record.** Not deployed.
>
> **The client's ruling (Yogesh, WhatsApp, 25 November 2026):**
> *"Hya aankhi jya hotya tya aani jya astil tujhya mahiti madhe tya add kar
> aani add karnyasathi hi jaga thev"*: add these terms, plus any others there
> are or you know of, and keep a place to add more. **He did not answer
> whether the payment split (50 + 30 + 60 + 10 = 150%) is wrong**, so it stays
> verbatim and the app warns about it.
>
> **Part 1, the terms library** (`pricesummary.py`, `/settings`). Every term
> has text, a category (Scope, Exclusions, Site, Payment, Taxes, Commercial,
> Delivery, Warranty, Legal), an *On by default* tick and an order; /settings
> adds, edits, deletes, reorders, recategorises and ticks. **Migration:** the
> eleven become the first eleven library terms, ON, text unchanged, in the
> categories ruled (Scope, Scope, Exclusions, Exclusions, Site, Exclusions,
> Payment × 4, Taxes); an edited default list migrates as it stands, all ON,
> "Commercial" unless the text is a seed term exactly; nothing is lost
> (`legacy_terms` keeps the old list too). The seventeen extra terms in the
> brief are seeded OFF once and never over an edit. Every BOQ and quotation
> form (create, edit, revision) shows the document's own list plus **Add from
> library** (terms not already on it, grouped by category) and **Add your own
> term** with **Also save to library** for users who can edit /settings. New
> documents start with the ON terms in library order; a revision keeps its
> predecessor's list. Snapshot rule unchanged. `tools/backfill_terms.py` now
> copies the ON terms. **Payment warning**: "Payment terms add up to N%." in
> amber on the form, the print page's action bar and /settings, never blocking,
> never printed.
>
> **Part 2, one terms list per quotation print.** Cover ON: `_build_tnc()`'s
> block does not print; the stored terms are the only list. Its per-quotation
> data prints under them, filled only: **Terms of Delivery** (`delivery_terms`),
> **Delivery** (`delivery_date`), **Dispatch Through** (`dispatch_through`),
> **Validity** (`validity_days` days). **`payment_terms` does not print with
> the cover** (it stays in the header's Mode/Term of Payment row). Cover OFF:
> the printed document is byte-identical to `5c0749c` (pinned), and the whole
> page equals it once the screen-only Portrait / Landscape switch is cut out
> (measured). The quotation form says "With the price summary page on, these
> are the only terms printed."
>
> **Part 3, the edit log.** The tick, the terms list (numbered, before and
> after), the quotation's two summary texts and the orientation saved from
> the print page are logged through `editlog` with who and when, on both
> documents. **/settings keeps no edit log**, so library edits are not
> logged; none was invented.
>
> **`quotation.py` functions touched:** `create_quotation()`,
> `edit_quotation()`, `view_quotation()`, `set_print_orientation()`; no new
> function.
>
> **Goldens moved, declared:** `test_page_golden.py`'s `/settings/`, in `main`
> only (the library editor). No print golden moved: the three BOQ goldens are
> untouched (their BOQs store no terms, so no note is drawn), and every other
> document's print is byte-identical.
>
> **Judgement calls, declared:**
> 1. **A term saved to the library from a document lands OFF by default**,
>    in the category picked beside the box (default Commercial).
> 2. **The old block's other content is not carried over**: the
>    "ex works" wording, the tax clause (the cover prints the tax lines), the
>    payment default and the twelve standing clauses (warranty, commissioning,
>    force majeure and the rest). Anything wanted from them can be added to
>    the library and picked.
> 3. **The print bar's payment note shows only when the cover prints the
>    terms**; with the cover off no terms print, so there is nothing to warn
>    about on paper.
> 4. **In /settings a term is a payment line by category Payment or by the
>    keywords; on a document, by matching a Payment library term's text or by
>    the keywords**, as ruled.
> 5. **Seeded and migrated library ids are stable** (`term-01`, `extra-01`),
>    so the page renders the same bytes every time.
> 6. **A record migrated from an emptied list** has an empty library plus the
>    seventeen extras, all OFF: the emptying is kept.
>
> **Tests.** `tests/test_terms_library.py` (17); `test_price_summary.py`'s
> seed and /settings tests rewritten for the library.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 26 November 2026, prod hotfix — QUANTITY ABOVE THE BOQ ON EVERY PATH, THE BOQ RUNNING ACCOUNT FOR RECEIPTS, AND EVERY TAX INVOICE VISIBLE
>
> **A new block, not an amendment.** The **ninety-second** occasion, built in
> the prod repo on `samruddhi-prod`, on top of `e1ac14f`, committed locally
> and **not pushed**.
>
> **The client call, 26 November 2026 (accounts staff, Marathi, translated):**
>
> 1. *"If the BOQ has 10 and we took 12, billing for 12 should happen against
>    the same BOQ."*
> 2. *"Against an RA we only get the option 'party paid against this RA'. We
>    get payments that are extra, less, more. If excess shows in minus that's
>    fine, but it must get added into the next bill. It doesn't."*
> 3. *"Tax invoices made against RA bills are not visible anywhere: not in the
>    project, not in the RA bill, not on the dashboard. The create option
>    shows, but after creating I can't see how many tax invoices a project
>    has."*
>
> **Fix 1, quantity above the BOQ** (the eighty-first block's rule, carried to
> the paths it had not reached). Diagnosed first, 12 against 10, on ten paths
> (`tests/test_hotfix_excess_paths.py`). Before: the measurement sheet refused
> outright (hard block), an RA from a measurement saved silently with no
> excess record, and the two delivery-challan paths saved silently. After:
> every billing and delivery path (DC from BOQ, DC from PO, measurement, RA
> from DC, RA from measurement, RA direct, RA Supply & Installation, TI from
> BOQ) saves above the BOQ quantity **only with a reason**, keeps the
> `excess_lines` / `excess_reason` snapshot on the document, shows the amber
> band on screen only, and prints nothing new. An RA raised from an excess
> challan or sheet prefills the reason from the source, still editable and
> still required. The measurement cap on installation and "not in the
> schedule" stay hard. The dashboard's claimed bar reads over 100% honestly.
>
> **Fix 2, the BOQ running account.** A receipt is recorded against the BOQ
> (the whole revision chain), optionally tagged to one RA bill, with type
> (Against bills / Advance / Retention release), TDS, retention held and an
> other deduction (its note required). Billed = issued, not cancelled RA bills
> (round-off included) plus tax invoices carrying a stored `boq_id`; Credited
> = amount + TDS + retention + other + A5 write-off for every receipt that is
> not a release; Outstanding = Billed − Credited, a negative figure named
> "Excess received". A new RA bill snapshots that outstanding
> (`balance_model: "boq_account"`) and prints, below the grand total and
> outside the tax block, "Previous balance outstanding" or "Less: excess
> received earlier", then "Net receivable"; a nil balance prints nothing. A
> draft has **Refresh balance** (edit-logged). **Every existing bill prints
> byte-identically** (measured on live). Record payment from the BOQ, project
> and RA views; a statement of account per BOQ. Existing receipts migrated
> through `tools/migrate_receipts_boq_account.py` (fields added, amounts
> untouched, balances checked against the pre-change capture to the paisa).
>
> **Fix 3, every tax invoice visible.** `tilist.py`, a read module nothing
> imports: one list of every tax invoice (`invoice.py` records, RA bills with
> their own TI number, merged RA tax invoices), each once; cancelled struck
> through and out of the totals. A panel on the project page, the TI number
> and the merged TI on `/ra/view`, and a dashboard card behind `invoice.view`.
>
> **Routes added, under EXISTING permissions:** `/ra/refresh-balance/<id>`
> (`ra.edit`), `/receipt/statement` (`receipt.view`), `/tax-invoices/`
> (`invoice.view`). No permission minted. **No Phase 3 item's state changed.**
>
> **Judgement calls, declared:**
> 1. **The proforma and the Product Inquiry from a BOQ are unchanged**; neither
>    bills against the BOQ quantity.
> 2. **A delivery challan above the BOQ now needs a reason** (it was
>    warn-and-save). The call asked for one rule on every path.
> 3. **A5's write-off is kept**, and counts as a credit beside the new
>    deductions.
> 4. **RA Supply & Installation carries the balance on the supply leg only**,
>    and the merged print shows it once against the merged total.
> 5. **Drift is shown on a draft only**; an issued bill said what it said, and
>    the statement of account is where the live position is.
> 6. **A draft RA bill is not billed** on the account; it has not gone out.
> 7. **A tax invoice is billed when it carries a stored `boq_id`**: the ones
>    raised from a BOQ and the ones raised from a BOQ-raised proforma.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 27 November 2026, prod change — RA NUMBERS INTO A GAP, RENUMBERING, AND "EARLIER" MEANS A LOWER RA NUMBER
>
> **A new block, not an amendment.** The **ninety-third** occasion, built in
> the prod repo on `samruddhi-prod`, on top of `4726609`, committed locally
> and **not pushed**.
>
> **The case.** SF/BOQ/26-27/0003 carries RA1, RA3 and RA4 (all supply, all
> issued) and no RA2. The client must raise RA2, or renumber a bill to RA2.
> The create form refused: *"RA number RA2 is not available, the highest
> already used on this schedule is RA4."*
>
> **Fix 1, gap numbers on create.** A typed RA number is valid when it is a
> positive integer no bill on the chain carries, cancelled bills included
> (`docnum.validate_ra_no()`, `ra.ra_nos_in_use()`). A duplicate is refused:
> *"RA&lt;n&gt; already exists on this schedule. Pick a number that is not used
> yet."* The check is run again immediately before the write. The default is
> still max+1. **Every other numbered series keeps the forward-only rule.**
>
> **Fix 1b, renumbering.** `/ra/edit/<id>` on any live bill: a draft's full
> edit carries the number; a bill whose claim is locked (issued, or a later
> bill exists) gets an RA-number-only form at the same route. Same rule, same
> message, under `ra.edit`. Each change appends `{old, new, by, at}` to
> `ra_no_history` (tinum's kind `"ra"`, the 17 Nov TI-number pattern), shown
> on `/ra/view`, never printed. A cancelled bill stays locked. **No stored
> figure on any bill is rewritten.**
>
> **Fix 2, "earlier" is a lower RA number.** A new bill's `prev_qty`, its form
> prefill, its carried running-account balance and `/ra/refresh-balance` all
> read the bills numbered BELOW it (`claimed_by_line(before_ra_no=)`,
> `account_of(before_ra_no=)`). With the default number every other bill is
> lower, so nothing changes for an ordinary bill. **The above-BOQ excess
> check still sums every other live bill**, the cap being cumulative; its
> message now says "already claimed on the other RA bills on this schedule".
> `/ra/view` shows the amber band, with both figures, when a bill's stored
> "already claimed" (`ra.claimed_drift()`) or carried balance no longer
> matches the lower-numbered bills; the document is not restated. The
> register and the payment picker read in RA-number order.
>
> **Fix 3, copy.** The cap box heading is "Billing above BOQ quantity is
> allowed", and its body states the hard limits as the code applies them
> (the dispatched quantity of ticked challans; the approved measured quantity
> once a sheet exists). A save bounced only for the missing reason is an
> amber instruction that scrolls to and focuses the reason box.
>
> **No route, permission or role added. No Phase 3 item's state changed.**
>
> **Judgement calls, declared:**
> 1. **A deleted draft's number may be used again.** The rule is "not carried
>    by a bill on this schedule"; only a draft can be deleted, so the number
>    never went out. The ledger still records the highest ever used.
> 2. **The ninety-second block's call 5 is narrowed, not reversed.** An issued
>    running-account bill drifts only when the set of RA bills numbered below
>    it differs from the set its snapshot carried. Money arriving or corrected
>    later still drifts nothing.
> 3. **In the lower-number account**, an untagged receipt and a BOQ tax
>    invoice carry no RA number and stay in; a receipt tagged to a bill
>    numbered at or above the bill is left out.
> 4. **A draft's full edit re-takes `prev_qty` from the bills below its NEW
>    number**; a draft's claim rows are rebuilt on every save. The
>    number-only form touches nothing but the number and its history.
> 5. **Renumbering on edit follows `ra.edit`**, not `docnum.override`. Create
>    still asks `docnum.override` (implied by `ra.create`), as before.
> 6. **A receipt's stored `ra_no` back-reference is not rewritten** by a
>    renumber; it is a historical copy and the bill is matched by `ra_id`.
> 7. **Unchanged, and noted:** a gap bill is mid-chain from birth, so its
>    claim cannot be edited and it cannot be deleted (latest-only). It can be
>    renumbered, issued or cancelled. The BOQ page's raise-bar advice
>    (`boq.py`) still says "capped at the BOQ quantity"; it is not the cap
>    box and was left. The two-leg route keeps the automatic number.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 1 December 2026, prod change — TYPE-TO-SEARCH ON EVERY ITEM PICKER, AND A FILTER ON THE BOQ LINE TABLES
>
> **A new block, not an amendment.** The **ninety-fourth** occasion, built in
> the prod repo on `samruddhi-prod`, on top of `68fb389`, committed locally
> and **not pushed**. **Client ask from the 1 December 2026 call, no charge.**
>
> **The case.** Staff raising a PO type "pipe" and expect every pipe; instead
> they scroll a long dropdown. Pressing "A" should show the names starting
> with A, then "AB" narrows it. On every document where a material is picked:
> BOQ, DC, PO, Product Inquiry, PI and the rest.
>
> **Fix A, `itemfind.py`** (a new leaf that imports nothing; ABOUT.md §2p). A
> progressive enhancement of `<select data-find="item">`: the select stays,
> named and posting; a text box takes its place and one shared panel lists
> and filters its options as you type. **Nothing server-side changed**: every
> POST, `resolve()`, validation and stored record is what it was. Marked: the
> manual PO's rows and its edit form's add-item picker, the DC and Product
> Inquiry extra items, the Product Inquiry edit form's schedule line, the BOQ
> editor's spec, size and bulk-insert pickers, the quotation's spec and size
> pickers, the add-a-line picker of `lineedit` (PI new / edit, TI edit,
> quotation edit), and Import from Excel's row-match dropdowns. The old
> separate search boxes (`buypick.FIND_JS` / `findItem`, `edFind`, `le-find`)
> are gone, so there is never a second box.
>
> **Fix B, the boqpick FILTER** (PO, DC, Product Inquiry, PI, TI and the
> measurement sheet from a BOQ). Same matching. It hides rows only; a hidden
> line keeps its tick and quantity and still posts. While it is on, Select
> all / Clear all act on the lines shown. "Showing X of Y lines, Z ticked in
> total", and a × to clear. Empty, the table and the POST are today's.
>
> **The `/po/create` FORM golden moved and was re-baselined, by instruction,
> in its own commit** (`tools` and `js` blocks; the measured proof is above
> the constants in `tests/test_print_golden.py`). **No printed document's
> digest moved.**
>
> **No route, permission, role, schema or stored field added. No Phase 3
> item's state changed.** No rate, tax, round-off or numbering logic touched.
>
> **Judgement calls, declared:**
> 1. **Ranking is within each option group**; the groups keep their order
>    (the PO's "Specification library" before its "BOQ items").
> 2. **`·`, `—` and `–` are separators too**, beside `. - / , ( )`: the
>    option labels use them between the size and the clause.
> 3. **Enter with nothing highlighted picks the first result** when something
>    is typed. Enter never submits a form.
> 4. **The blank option is not listed** in the panel; clearing the box and
>    leaving it is how a pick is undone, where the select has a blank.
> 5. **Focus opens the panel** (a click or a Tab), and focusing the hidden
>    select (a `<label for>`, the BOQ editor's refocus) moves to the box.
> 6. **The box follows programmatic changes two ways**: an own-property hook
>    on each enhanced select's `value` / `selectedIndex`, and an explicit
>    `itemFind.sync()` at each reset site this pass could edit.
> 7. **Import from Excel's row-match dropdowns are covered**: each picks a
>    clause or a BOQ line, one per row.
> 8. **The filter's count line shows only while a filter is typed.** A child
>    line is found by its clause's text as well as its own; a heading row
>    shows only when one of its lines does; the fold is left as it was and
>    comes back when the filter is cleared.
> 9. **`specpick` imports the leaf in a function body**, so its module-level
>    whitelist stays `store` + `pipeline`; `tests/test_quotation_switch.py`'s
>    whole-module set gains `itemfind`, which imports nothing.
> 10. **Known, not fixed:** after a BOQ row's spec is picked the editor
>    redraws the row (as it always has) and focus is not put back, so the size
>    box is the next click. Not marked in this pass (no item select or not a
>    select): address, project, tax, status and unit selects; the
>    DC-from-PO line table; the RA claim grid; the hidden product catalogue's
>    picker in the frozen `quotation.py`.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 8 December 2026 — SESSIONS AFTER STAFF LEFT, THE DC REGISTER ORDER, AN EXTRA UNDER ITS BOQ LINE, A BOQ LINE INSERTED UNDER ANOTHER
>
> **A new block, not an amendment.** The **ninety-fifth** occasion, built on
> top of `1c78cdb` (prod synced to GitHub on 9 December 2026). **Client asks
> from the 7 December 2026 meeting with Yogesh, no charge.** Context: the
> client's three office staff (sales/purchase, accounts, HR) left on
> 7 December 2026; their role logins are being reset for replacements.
>
> **A. A password reset signs out every device** (`auth.py`, SESSION STAMP).
> Before: the cookie names a user id and nothing else, so a reset left every
> phone that signed in with the old password signed in for up to 12 hours;
> only deactivation was immediate. Now a user record may carry
> `session_stamp`, copied into the cookie at sign-in and checked on every
> request. **Bumped by:** a password changed at `/account` (that device is
> re-stamped and stays in), a password set at `/users/edit/<id>`,
> `tools/set_password.py`, and a new **Sign out everywhere** button on
> `/users/edit/<id>` (`action=signout_all`, password untouched). **Absent on
> both sides is a match, so the deploy signs nobody out.**
>
> **B. "Keep me signed in"** on `/login`: opt-in, **unticked by default**
> (the office PCs are shared). Ticked: a sliding 30-day session
> (`REMEMBER_DAYS`). Unticked: the sliding 12 hours it always was, now also
> enforced server-side (`_idle_expired()` on the cookie's `"t"`), because
> `app.permanent_session_lifetime` had to become 30 days — Flask uses that
> one figure as every cookie's signature max-age. `_SessionInterface` sets
> each cookie's Expires.
>
> **C. Login names may end in `@samruddhifire.in`** as well as
> `@samruddhifirepvtltd.in` (`auth.COMPANY_DOMAINS`). Yogesh asked for the
> short form; Manas ruled both are allowed. They are login names, not
> mailboxes: nothing sends mail to a username.
>
> **D. The register order** (`docnum.ref_sort_key()`). The client: "serial 10
> went down and 9 went up". Every register sorted the document number as
> TEXT; right while every number was zero-padded, wrong since numbers became
> free-format (17 Nov 2026, §0 seventy-seventh block) — their challan series
> is bare integers and "9" > "10" as text. Now the tail orders as a number.
> Applied to the DC register and both DC lists, the PO register and its two
> other lists, the Tax Invoice, Proforma, Product Inquiry, measurement and
> work order lists. **Not the BOQ register**: a revision's tail is its
> revision suffix, and the BOQ series is never free-format. Every minted
> number is padded, so the order of existing data and every register golden
> are unchanged.
>
> **E. An extra item printed UNDER a BOQ line** (`challan.py`,
> `extraitems.py`). On a BOQ challan each extra row has **Print under**: "Print
> at the end" or any priced line of that schedule. Stored as `after_line_id`
> (a line_id, never an item number). `place_extras()` puts each anchored
> extra directly below its line; absent is "at the end", which is every
> challan saved before this block. An extra is still an extra: never on an
> RA bill, never dispatched against a line.
>
> **F. A BOQ line inserted directly under another** (`boq.py`, `_BOQ_JS`
> `insertBelow()`). A **+ Line below** button on every open line card. The
> new line is that line's child: `parent_item_no` = its item number and
> `item_no` the next free letter (10 → 10.a, then 10.b) — exactly what typing
> "Under item" by hand gives. From a child it is the next sibling (10.a →
> 10.c when 10.b exists). It goes after the line and its existing children.
> Saved and printed in array order; no existing number is changed.
>
> **No route, permission, role or route classification added. No Phase 3
> item's state changed. No golden moved.** New stored fields, both optional:
> `users[*].session_stamp`, a challan extra row's `after_line_id`.
>
> **Judgement calls, declared:**
> 1. **A username rename does NOT sign anyone out** — the rename contract
>    (ABOUT.md §3 *User*) promises a colleague signed in under the old name
>    carries on. Nor does a role edit: permissions resolve per request.
> 2. **Sign out everywhere is not Owner-only**: whoever may reset that
>    person's password may use it, because a reset does the same and more.
> 3. **"Print under" is on BOQ challans only** — not a challan raised from a
>    purchase order (its order lines keep their own layout) and not a no-BOQ
>    challan (every line is an extra, so row order is the order).
> 4. **An anchor whose line is unticked on this load prints at the end and is
>    kept**, so re-ticking the line puts the extra back under it.
> 5. **A crafted anchor (not a priced line of this schedule) is dropped**, not
>    refused.
> 6. **From a child line, insert gives the next free letter**, which may be
>    after a later sibling's (24.a → 24.c when 24.b exists). Renumbering
>    24.b would change a number the client's sheet carries.
> 7. **The BOQ button is styled on the element** so `BOQ_STYLES`, which pinned
>    pages share, did not change.
> 8. **The test suite here ran with Werkzeug 3.1.7, the pin.** 3.1.9 fails
>    four 413 tests on a clean tree (an upstream change), unrelated to this
>    block.
>
> **The gate is not lifted and this is not a precedent.**

> ### ⚠ AUTHORISATION — 9 December 2026 — THE AI ASSISTANT ON SF: DRAFTED DOCUMENTS, A MARATHI MICROPHONE, QUESTIONS
>
> **A new block, not an amendment.** The **ninety-sixth** occasion, on top of
> the ninety-fifth. **Manas Gawde's decision, from the 7 December 2026 meeting
> with Yogesh; pricing to be decided after real usage is measured.** Context:
> the client's office staff left on 7 December 2026; the Director raises
> documents himself and speaks Marathi.
>
> **Built.** The Sample repo's assistant (`feature/ai-assistant`, 8 December
> 2026) ported to SF's own functions, plus: documents DRAFTED from one request
> — delivery challan (BOQ or no BOQ, extras with *Print under*), product
> inquiry, purchase order, expense — opened as the document's own create form,
> prefilled; per-document briefs `ai/docs/*.md`; a microphone using the
> browser's own speech recognition, Marathi first; the cost log in rupees with
> a warning. ABOUT.md §2q has the design.
>
> **Manas's rulings (9 December 2026):** all document types in scope, bills
> next; voice by the browser's free recogniser first, a paid Marathi service
> only if it mishears; **the ₹500 monthly figure WARNS and keeps running**;
> the assistant is for the **Directors only** (`ai.ask`), the cost log for the
> Owner (`ai.log`).
>
> **Two permissions minted** (`ai.ask`, `ai.log`, group "Assistant"), three
> routes classified (`ask.ask_page`, `ask.open_draft` under `ai.ask`;
> `ask.usage_log` under `ai.log`), one collection (`ai_calls`).
> `docs/ACCESS_MATRIX.md` regenerated: 93 → 95 permissions, 230 → 233
> endpoints. Off unless `AI_ENABLED`: with it off the rail draws no link and
> every page golden is byte-identical. **No golden moved. No Phase 3 item's
> state changed.**
>
> **Before switching it on (prod):** `python tools/reconcile_role_permissions.py
> --only ai. --write` (a permission minted later never reaches a stored role on
> its own), then `.env`: `AI_ENABLED=true`, `AI_PROVIDER=anthropic`,
> `AI_TIER=paid`, `ANTHROPIC_API_KEY`.
>
> **Judgement calls, declared:**
> 1. **The AI never saves**, and opens the form through the existing
>    `imported=` seams rather than a new save path, so no document rule can be
>    bypassed by it.
> 2. **A draft that fails validation twice is refused**, not opened half-filled.
> 3. **The BOQ "Set this up with AI" panel was NOT ported** in this pass (SF's
>    importer differs); the question tools for stores were dropped.
> 4. **A daily cap of 200 requests stays** as a runaway guard, far above any
>    real day; Manas's "keep running" is about the monthly money figure.
> 5. **"PI" means Product Inquiry** in the briefs, per Manas's 17 Nov 2026
>    correction; the proforma brief says to ask when unclear.
> 6. **Existing tests amended, each with its reason beside it:**
>    `test_hardening.py` (`ai_calls` is transactional),
>    `test_nav_reachability.py` (the rail link exists only while on),
>    `test_permission_reachability.py` (`ai.log` Owner-only by design),
>    `test_registers.py` (`ask` takes the register pattern deliberately),
>    `test_scan_paise_coverage.py` (`ai_calls` holds no document money),
>    `test_entity_fallbacks.py` (`/ask/draft/<id>` needs a model-made row).
>
> **The gate is not lifted and this is not a precedent.**

The queue lives in [STATE.md](STATE.md). This file feeds it; it is not it.

Phase 3 scope lives in [CLIENT_CHANGES-2.md](CLIENT_CHANGES-2.md). This file is
Phase 2 and earlier. The §0 rule above applies to that file in full.

---

## 1. How we approach this work

These are the standing decisions the items below are built against. They are
not restated per item.

### 1.1 The BOQ chain is deliberately separate from the sell chain

BOQ and RA bills are their own chain, parallel to quotation → proforma → tax
invoice, and they are separated **by import direction**, not by convention:

- `ra.py` may **not** import `invoice.py`. This is the load-bearing
  prohibition — the RA bill's tax block is per rate slab and carries HSN/SAC
  per claim row, while the sell chain's is document-level.
- `boq.py` may **not** import `ra.py` (nor `proforma.py`, `invoice.py`,
  `purchase.py`, `product.py`). The BOQ view page links out with `url_for` and
  reads `STORE["ra_bills"]` directly — the one-way trick.
- `quotation._tax_lines()` stays prohibited to `ra.py` for its own separate
  reasons ([INTRODUCTION.md §7](INTRODUCTION.md)).

[tests/test_import_directions.py](tests/test_import_directions.py) fails if any
of these is reversed. Full graph in [ABOUT.md §2b](ABOUT.md).

**Consequence for the items below:** every new document hung off a BOQ (draft
PO, delivery challan, proforma) is built **in the BOQ chain**, not by reaching
into the existing `/purchase`, `/proforma` or `/invoice` module. Where the
existing module already does a similar job, that is not a reason to import it.

⚠ **Not how the real PO, the proforma or the tax invoice off a BOQ were built.**
The real PO (16 August, ABOUT.md §2f) and, on 22 October 2026, the proforma and
the tax invoice (§0 fifty-first block) are the ORDINARY documents in their own
number series, so they are written by the modules that own those shapes —
`purchase.py`, `proforma.py`, `invoice.py` import `boq.py`, never the reverse. A
tax invoice in a module of its own would have needed a second `TI` counter, and
Rule 46(b) wants one consecutive run. The import prohibitions above all still
hold: `boq.py` imports none of the three and `ra.py` still may not import
`invoice.py`.

### 1.2 Snapshot immutability — a printed document is driven by its own rows

A document that has been issued prints from **its own stored rows**. It is
never re-read from the live BOQ, and no figure on it is recomputed at render
time.

This is not a style preference. `print_ra()` was built as a loop over the live
`boq["line_items"]` and shipped green: a line deleted from the BOQ vanished
from the printed table while its amount stayed inside the printed Claim
Subtotal — an invoice whose rows did not add up to its own total.
[tests/test_ra_print_immutability.py](tests/test_ra_print_immutability.py) is
what now holds it. Detail in [ABOUT.md §5](ABOUT.md) (`/ra`).

**Every new document below inherits this rule**, and every new figure carried
across from another record — a previous balance, a certified amount, a
consignee — is **snapshotted at save**, never derived at print.

### 1.3 Anything hung off a BOQ gets its own collection

New documents get their own top-level collection in `STORE`. They are **not**
embedded as a list on the BOQ record.

The reason is `MAX_JSON_BYTES = 300,000`, the cap that actually binds on the
BOQ form: the client's real data shape reaches it at ~428 lines, below
`MAX_LINES`. Anything appended to the BOQ record eats that headroom and pushes
the failure into the schedule editor, where the user loses work that has
nothing to do with the thing that grew. See [ABOUT.md §5](ABOUT.md) (`/boq`).

### 1.4 `line_id` is the key; `item_no` is a display label

Every reference to a BOQ line — from a claim, a challan, a PO draft, anything
— matches on `line_id`. `item_no` is what a human reads and is editable,
duplicated in the client's own data, and renumbered by revisions.

A row carrying no `line_id` matches nothing and is skipped. It does **not**
fall back to `item_no`; a fallback would resurrect the exact collapse the key
exists to end, on precisely the ambiguous lines, and would do it silently.
[ABOUT.md §3](ABOUT.md) (RA Bill) carries the arithmetic this cost.

### 1.5 No tax head or place of supply gets guessed at

Nothing below adds a place-of-supply field, changes a `tax_type` default, or
encodes a derivation of which tax head applies. **That is pending the client's
CA.** ABOUT.md §7 gap 15 is the open technical record of it; §3 of this file
is the open client-facing question.

The rate-slab work that shipped deliberately stopped at the slab —
`ra._head_split()` splits a rate across whichever head the bill already
carries and decides nothing.

---

## 2. The change list — client meeting, 10 August 2026

| # | What they asked for | Status |
|---|---|---|
| 1 | Hide Base Rate and Escalation % from the printed BOQ | ✅ **Delivered — no charge** (§0 exempt) |
| 2 | Client-wise segregation — per-client totals and outstanding | ✅ **Delivered** — built 15 Aug 2026 under the §0 override; **chargeable under MG/SF/2026-02** |
| 3 | Remove the certified amount / certified qty section from RA bills | ✅ **Delivered** — built 15 Aug 2026 under the §0 override; **chargeable under MG/SF/2026-02** (Section 7, Rs 4,000) |
| 4 | Draft PO from a BOQ | ✅ **Delivered** — built 15 Aug 2026, authorised by the 16 Aug §0 override; **chargeable under MG/SF/2026-02** |
| 5 | Delivery Challan from a BOQ | ✅ **Delivered** — built 16 Aug 2026 under the §0 override; **chargeable under MG/SF/2026-02** |
| 6 | Raise RA1 from the BOQ | ✅ **Delivered — no charge** (§0 exempt) |
| 7 | Tax Invoice directly from the BOQ | ↩ **Answered differently** |
| 8 | Record payment received against an RA bill | ✅ **Delivered** — built 14 Aug 2026 under the §0 override; **chargeable under MG/SF/2026-02** |
| 9 | Employee / miscellaneous charges section | ✅ **Delivered** |
| 10 | Project folder grouping BOQs → net profit / loss | 🚧 Structure Built (Pass A), P&L Deferred |

---

### 1 · Hide Base Rate and Escalation % from the printed BOQ — ✅ Delivered, no charge

Both stay visible in the app; only the issued sheet drops them.

**Delivered under MG/SF/2026-01**, and carried into MG/SF/2026-02 as already
delivered — §0's exemption, at no charge.

**Approach.** `show_rate_breakup` is the single seam, and it defaults to
**False** — the issued document is what you get unless a caller opts in.
`GET /boq/print/<id>` passes False, `/boq/view/<id>` passes True, and the two
routes differ in that one argument and nothing else, so they can never quote
different money for one schedule. The flag gates four columns (base rate and
Esc. % on each of supply and installation); on the seeded schedule the
installation Esc. % is already hidden by `HIDE_EMPTY_ESCALATION`, so the
observed drop is **three columns per section**. The document header's
**Rate Basis** meta row is gated on the same flag — naming the basis on the
very sheet those figures were removed from hands back most of what was
withheld.

**Nothing was removed from storage.** All four fields are still captured,
still stored on every line, still persisted, and still what `_derived_rate`
suggests from.

→ [ABOUT.md §5](ABOUT.md), `/boq` — *"Base rate and escalation are
deliberately NOT on the issued print"*.

---

### 2 · Client-wise segregation — ✅ Delivered

`/client/` — every BOQ grouped by the party it is billed to, with schedule
value, issued, received and outstanding across all of it.

⚠ **Built on 15 August 2026 under the §0 override, with MG/SF/2026-02 still
unsigned.** New scope, **chargeable** under that quotation. See §0's override
block, which was extended rather than overwritten.

**It is a current-state screen, not a document**, so every figure is computed
live. Outstanding is **issued bills less receipts** — a draft has not been sent
and a cancelled one has been withdrawn, and putting either into a figure
somebody is about to chase a customer for would be a demand for money that was
never made or was explicitly retracted. It is not clamped at zero: an
overpayment shows as a credit.

**Near-duplicate names are reported and never merged.** The grouping key is
`pipeline.norm_name(account_name)` — casefolded, whitespace-collapsed,
**punctuation kept** — so `Pvt Ltd` and `Pvt. Ltd.` stay two groups with an
amber band naming them. There is no `customer_id` anywhere in this app; merging
them would be the system deciding two typed names are one party, which it
cannot know (DOMAIN.md §6).

**The minimal party-edit route** (`/client/edit-party/<id>`) writes the
customer block and nothing else — no line, no rate, no quantity, no section, no
project field. It is not the general BOQ edit and must not become one; a test
posts a full set of decoys to hold that.

⚠ **Two corrections to what was first delivered**, both made on 15 August 2026:

- **A GET on a locked schedule now renders the form READ-ONLY** rather than
  bouncing. It refused on GET as well as POST, so a locked BOQ's customer
  details could not even be *looked at* from that page. The controls are
  disabled, the blocking bills are named and linked, and the POST is what
  refuses.
- **The lock was narrowed to DRAFT and ISSUED bills.** It had counted bills of
  any status, and a cancelled bill can never be deleted or un-cancelled — so
  one of them froze that BOQ's customer name permanently with no escape, and
  that client then stayed split across two rows of this very page forever. A
  cancelled bill is excluded from every other total in this app by design.
  Where a bill's frozen party snapshot and the live schedule now disagree,
  `/ra/view` raises an amber band giving both and stating that the document is
  deliberately not restated — the same divergence surface the receipts work
  established, reused rather than rewritten.

⚠ **It inherits [ABOUT.md §7](ABOUT.md) gap 17.** `outstanding_of()` is
`grand_total − receipts` and `grand_total` is what we *claimed*; there is
nowhere to record that the main contractor allowed less. This page rolls that
figure up per client, which widens where the overstatement is visible without
changing its size. §3 below carries the question for them.

→ [ABOUT.md §5](ABOUT.md) (`/client`) for the pages;
[tests/test_client_segregation.py](tests/test_client_segregation.py),
[tests/test_norm_name.py](tests/test_norm_name.py).

---

### 3 · Remove the certified amount / certified qty section from RA bills — ✅ Delivered

Removed entirely, not hidden behind a flag.

⚠ **Built on 15 August 2026 under the §0 override, with MG/SF/2026-02 still
unsigned.** This is **new scope and remains chargeable** under that quotation —
**Section 7 prices it at Rs 4,000** as *"RA issue + cancellation with the
certified section removed"*. It is **not** a §0 no-charge exemption: §0 exempts
defect and reachability fixes against scope already sold under MG/SF/2026-01,
and certification was neither broken nor unreachable. See §0's override block,
which was extended rather than overwritten.

**What went.** The route `/ra/certify/<id>` and its page; `certified_qty` and
`certified_rate` on every claim row; `certified_on` and the old
`draft | submitted | certified` status on the bill; the certified quantity and
amount columns on `/ra/print`, `/ra/view` and the register, with the register's
*Total Certified Amount* tile and *Certification* badge column; and every helper
that computed or validated certification — nine functions in all. Nothing about
it survives in code.

**What replaced the LOCK, which is the part the ask did not mention.**
Certification was doing two unrelated jobs: it was the main contractor's ruling,
*and* it was the only thing stopping an already-submitted bill being edited or
deleted (`has_certification()` gated `can_delete()`, and the old `status` was
the flag). Removing the ruling removed the lock, so the lock is rebuilt as an
explicit lifecycle:

| State | What it permits |
|---|---|
| `draft` | editable, deletable subject to the existing receipts guard, prints with a **DRAFT** marker |
| `issued` | `edit_ra` and `delete_ra` both refuse; prints clean; money may be receipted against it |
| `cancelled` | locked, reason and date recorded, excluded from every total and from outstanding, **cannot be un-cancelled**, prints over a CANCELLED overprint |

**`ra_no` is never reused.** A cancelled RA3 stays RA3 and the next bill is RA4,
the same reasoning that stops a GST serial being reissued — the number has been
quoted in somebody else's ledger. `next_ra_no()` counts cancelled bills, which
makes that true by construction rather than by a rule somebody remembers.

**The over-claim guard now counts drafts and excludes cancelled bills.** Both
halves are load-bearing and neither is obvious: two drafts each claiming a
line's whole remaining balance are both caught, and cancelling a bill releases
its quantity back onto every line it claimed. `OVERCLAIM_TOLERANCE` is still
`0.0` and the control constants are untouched.

**Receipts.** A receipt may only be recorded against an **issued** bill
(`ra.can_receipt()`, stated once and read by both `receipt.py` and the control
on `/ra/view`), and cancelling a bill that carries receipts is **refused** in
the same shape as the existing `can_delete()` refusal.

**Routes** are `GET,POST /ra/issue/<id>` and `GET,POST /ra/cancel/<id>`,
following `9d060ee`'s shape exactly: the GET renders a confirmation page and
mutates nothing, the state change happens only in the POST branch, and there is
no browser `confirm()` anywhere. ABOUT.md §7.9f's `url_map` sweep only walks
rules whose path contains "delete", so **neither route is covered by it** and
each ships its own test asserting a GET changes no status.

**Data migration.** `tools/strip_certification.py` — one-shot, idempotent, not
wired into startup. Applied to the working database on 15 August 2026:
**2 bills, 6 certification keys across 2 claim rows**, both migrated from
`draft` to `issued`. Every existing bill becomes `issued` and none is left a
draft: the old `status` was a certification-tracking field with no gate attached
to it, so a stored `"draft"` said nothing about whether the bill was sent.

⚠ **What this cost, stated plainly:** any certified quantity or rate already
keyed in is destroyed and is recoverable only from the dated dump in
`backups/`. That is what "remove it entirely" means.

⚠ **And what it leaves open:** there is now **no way to record that the main
contractor allowed less than was claimed**, and no credit-note flow to correct
it, so outstanding is overstated for any bill certified down. New in
[ABOUT.md §7](ABOUT.md) gap 17.

→ [ABOUT.md §7](ABOUT.md) gaps 3, 9f and 17; [ABOUT.md §5](ABOUT.md) (`/ra`);
[tests/test_ra_routes.py](tests/test_ra_routes.py),
[tests/test_strip_certification.py](tests/test_strip_certification.py).

---

### 4 · Draft PO from a BOQ — ✅ Delivered

`/po/` — description and quantity only. **Rates blank. No supplier buy-rates on
it. No GST.**

⚠ **Built on 15 August 2026 under the §0 override, with MG/SF/2026-02 still
unsigned.** New scope, **chargeable** under that quotation.

> ⚠ ~~**A gap in the record, reported rather than papered over.**~~ ✅
> **Closed on 16 August 2026.** §0's override block, extended on 15 August
> 2026, names **items 3 and 2** as what proceeded and **does not name item 4**,
> which was built on the same day under the same circumstances. That block is
> still left exactly as it stands — amending an override to cover work it does
> not mention is not an agent's to make. Instead, the **16 August 2026 block**
> is a fresh dated authorisation that covers this item explicitly and names the
> one-day gap between building it and authorising it. It remains **chargeable**
> under MG/SF/2026-02, and if that quotation is never signed this work was done
> against an unsigned one.

**Built in the BOQ chain**, not by reusing `/purchase`. Two client constraints
made that necessary and both are hard: **one running PO number series** across
all suppliers and all sites, and **no GST**. The buy-side PO computes CGST /
SGST / IGST on every order and numbers through an FY-scoped series, and merging
them would put the no-GST rule onto a record that legitimately needs GST —
that PO records **input tax we pay**.

**Separate behaviour, shared appearance.** The document prints on the same A4
sheet as the buy-side PO — same letterhead, same party block, same table shell,
same signature — through the shared `docsheet.py`. It differs only where the
client asked: no GST block at all (not a zero-rated one), rates blank, and a
`Pcs` column beside `Qty`.

**Rates being blank is the point of the document, not an unfinished state.** It
goes to a supplier to be priced, and nothing on it reads a buy rate from
anywhere. The BOQ's own `supply_rate` is the dangerous one — that is what we
*sell* the work for, and printing it on the sheet handed to the person quoting
us is the worst thing this document could do. There is a test for it.

**The line picker.** `/po/create?boq=<id>` lists every BOQ line as a checkbox
row with an editable quantity defaulting to the schedule's, plus select-all and
clear-all. **Every box arrives ticked**, because most orders are the whole
schedule — but the operator can untick down to a few. Only ticked lines are
snapshotted; nothing ticked is **refused with a message**, never written as an
empty PO. A ticked size brings its specification clause with it, carrying no
quantity. Matching is on `line_id` (§1.4).

**Numbering.** The prefix and the next number are **editable at `/settings`**,
defaulting to `SF/DPO` and 1. They have to be: the client's series already
exists on paper, and a hardcoded start would collide with their book on the
first order. The counter is **global, deliberately not per-BOQ** — the opposite
of `ra_no`, which is per project because it is that job's own sequence. **A
deleted draft PO does not release its number.**

**The vendor** is a picker over the shared address book (`type: "vendor"`),
with a **free-text fallback** for a one-off supplier not worth an entry.
The brief specified free-text party fields; the address book is an improvement
on that — it carries the address and the GSTIN and cannot be spelled two ways —
so both are offered and whichever was used is snapshotted onto the PO at create.
It is **still not a vendor master**: [ABOUT.md §7](ABOUT.md) gap B6.

⚠ **Still worth confirming with the client:** "one running series" versus the FY
reset every other series in this app uses. A series that never resets and one
that resets each April are both "one series across all suppliers and sites",
and they produce different numbers. **What was built does not reset**, taking
the ask literally.

⚠ **Nothing captures the rates the supplier quotes back.** The priced copy comes
in on paper and is re-keyed into a buy-side PO, with no link between the two
documents. [ABOUT.md §7](ABOUT.md) gap B7.

→ [ABOUT.md §5](ABOUT.md) (`/po`) for the pages and (`/purchase`) for what the
existing PO is; [tests/test_po_draft.py](tests/test_po_draft.py).

---

### 5 · Delivery Challan from a BOQ — ✅ Delivered

`/dc/` — description, quantity and unit. **No rates, no amounts, no tax, no
totals and no bank block.** A challan that carries money is an invoice wearing
a different heading.

⚠ **Built on 16 August 2026 under the §0 override, with MG/SF/2026-02 still
unsigned.** New scope, **chargeable** under that quotation.

**Built to their own DC54**, which is the ground truth for the layout: the
title band inside the page border and above the letterhead, the two
two-column blocks (office against consignee, then challan meta against
dispatch meta), the **DESCRIPTION OF GOODS** band, and a four-column table —
Sr.No., Description, Qty, Unit — with nothing else in it.

**Built in the BOQ chain**, beside the RA bill and independently of it.
`challan.py` may not import `ra.py`: a challan records material dispatched and
an RA bill records money claimed, and they diverge in both directions on a real
site. Nothing reconciles them, which is recorded as [ABOUT.md §7](ABOUT.md)
gap 19 rather than solved here.

**The consignee is the SITE, not the party being billed.** On DC54 the
consignee is Samruddhi themselves at "Sify Infinit, Bangalore" — they are
moving their own material to their own store (DOMAIN.md §5.1). It defaults to
the company name from `/settings` and is **never** wired to the BOQ's
`account_name`, which is the main contractor. The fields are free text, with
the address book offered beside them as an **optional prefill** — the same
arrangement the draft PO's vendor block has, and for one more reason: a site
store that exists for four months is not worth an address-book entry.

**Numbering.** The prefix and the next number are editable at `/settings`, and
the prefix **defaults to blank**, because their series has none: challan 54 is
the bare integer `54`. So a blank prefix prints the number unpadded and the
series can be seeded to 55 to continue their book; set a prefix and it takes
the padded `PREFIX/0055` shape every other series here uses. The counter is
**global, deliberately not per-BOQ** — the opposite of `ra_no`. **A deleted
challan does not release its number.**

**Over-dispatch warns and never blocks**, which is the opposite call from the
RA over-claim guard and is deliberate. That guard is hard because it guards
money billed to a main contractor and an over-claim is a false claim. This is a
goods-movement note, and real sites have replacements, breakages, free issue
and returns; refusing a lawful movement here would only push it onto paper this
system never sees. An amber band names the lines and the movement stands.
Cumulative dispatched quantity is derived across the revision chain and never
stored.

**The rows are snapshotted at save** and matched to the BOQ on `line_id`
(§1.4), including the parent specification clause for any ticked size — so
unlike `/ra/print`, this document reads nothing at all from the live BOQ
(§1.2).

⚠ **The ~20 blank ruled rows on their form are deliberately not reproduced.**
They exist because DC54 is a spreadsheet printed for a human to write more
lines on by hand. A generated challan lists exactly what left the yard, and
blank ruled rows under a signature are an invitation to add a line after the
receiver has signed for it. Raising a second challan is cheap and leaves a
trail. **Worth confirming with them** — they may want the blank rows back for
hand-written additions at the gate.

⚠ **Whether their challan particulars satisfy Rule 55 of the CGST Rules is a
question for their CA and is not answered here.** Their DC carries no HSN, no
taxable value and no tax rate, and the system reproduces that faithfully. See
[ABOUT.md §7](ABOUT.md) gap 20 and §3 of this file.

→ [ABOUT.md §5](ABOUT.md) (`/dc`) for the pages, §2e for the shared line
picker; [tests/test_challan.py](tests/test_challan.py).

---

### 6 · Raise RA1 from the BOQ — ✅ Delivered, no charge

`/boq/view` now carries **`+ RA · Supply`** and **`+ RA · Installation`** in
its action bar, beside *Revise*.

*(From 22 October 2026 a third, **`+ RA · Supply & Installation`** — the merged
RA — and all three are always shown, greyed with the reason when the step
before is missing; §0 fifty-first block, G10 below.)*

**Built ahead of the Phase 2 gate, and correctly so** — §0's exemption. RA
billing against a BOQ was sold under MG/SF/2026-01 and the billing itself
worked; there was simply no way to reach it from the schedule on screen. That
is a reachability defect in delivered scope, the same class as the BOQ revision
chain being complete but uncalled, and it is not chargeable as new work.

**It was a smaller job than it read as, and the reason is worth keeping.**
When this was scoped, the assumption was that raising a bill from a BOQ meant
building a prefill. It did not. `/ra/create?boq=<id>&leg=<leg>` had always
built the complete claim grid from the schedule — approved quantity,
claimed-to-date, balance and rate per line — and **there is no blank RA entry
form in this app**: with no `boq` parameter the route renders its BOQ picker
instead. The only thing missing was a way in from the schedule on screen; the
operator had to leave the BOQ they were looking at and find it again in `/ra`.

**Approach.** A link, and nothing else. Built with `url_for` in the same
one-way style as the existing RA chips — `boq.py` still may not import `ra.py`
(§1.1) — and `/ra/create`, `_entry_form` and `_claim_rows` were not touched.
Two buttons because a bill covers one leg by construction.

**Offered only on the tip of a revision chain.** A claim is measured against
what is approved now, so a superseded BOQ shows no control; the *Revise* button
is suppressed by the same single predicate, and it names what replaced it, so
the page says why. One caveat is recorded in ABOUT.md §7 gap 16b: the BOQ page
and the RA picker answer "is this the tip?" with two different functions that
diverge on a hand-edited fork.

→ [ABOUT.md §5](ABOUT.md) (`/boq`) — *"RA billing starts here"*;
[tests/test_boq_ra_entry.py](tests/test_boq_ra_entry.py).

---

### 7 · Tax Invoice directly from the BOQ — ✅ Built, not deployed (22 Oct 2026 — the earlier answer reversed)

⚠ **REVERSED 22 October 2026, by Manas Gawde** (§0, fifty-first block —
*"when i said all i mean all, even TI"*). `/boq/view` raises a **Tax Invoice**
and a **Proforma Invoice** directly, through `/invoice/from-boq/<id>` and
`/proforma/from-boq/<id>` — the ordinary documents in their ordinary series,
supply, installation or both. The risk the answer below named is real and is
recorded, not closed: a tax invoice raised from the BOQ and the RA bills on the
same schedule are not counted against each other (ABOUT.md §7 gap 78); the form
names the RA bills already raised instead. **What follows is the answer as it
stood until that date, kept unedited.**

**Not being built as its own path.** The need is met by a **full-value RA
prefill**: an RA bill claiming the full approved quantity is the tax invoice,
and `/ra/print/<id>` already renders it as one. Building a second route to the
same document would create two records that can disagree about one supply.

**Proforma Invoice from the BOQ is a separate matter — it is Pending and is
being built.** Like items 4 and 5 it is a BOQ-chain document: `boq.py` may not
import `proforma.py` (§1.1), so it does not go through the existing
`/proforma` module.

✅ **The dead premise is closed.** `ra.py` and its tests used to assert that an
RA bill is not a tax invoice, while the client's real as-submitted bill is
headed *Tax Invoice*. The assertion was **inverted, not deleted**
(`test_ra_carries_tax_invoice_record_shape` and
`test_ra_forbids_improper_tax_coupling`), and the last two comments still
carrying the old premise — `ra.py:66-68` and the section banner in
`tests/test_ra_record.py` — were corrected on 15 August 2026 alongside item 3.

⚠ **Still not unlocked by any of that:** `quotation._tax_lines()` remains
prohibited to `ra.py` on its own three reasons, which survive the inversion
untouched — [DOMAIN.md §4.9](DOMAIN.md),
[INTRODUCTION.md §7](INTRODUCTION.md).

→ [ABOUT.md §5](ABOUT.md) (`/ra`); [DOMAIN.md](DOMAIN.md) for the
tax-invoice requirement.

---

### 8 · Record payment received against an RA bill — ✅ Delivered

Amount received, balance, and that balance carried onto the next RA bill.

⚠ **Built on 14 August 2026 under the §0 override, with MG/SF/2026-02 still
unsigned.** This is **new scope and remains chargeable** under that quotation —
it is not a §0 exemption, and starting it early changed when it was built, not
what it costs. See §0's override block.

**Built as specified.** Receipts have **their own collection**, `receipts`,
keyed to the bill they pay (§1.3) — not embedded on the RA bill and not on the
BOQ, where they would eat the headroom under `boq.MAX_JSON_BYTES`.

**The previous-balance figure is SNAPSHOTTED** onto each bill by
`ra.create_ra()` at the moment it is raised, and every renderer reads it off
that record. It is not recomputed at print, and not recomputed on edit either.
`tests/test_receipts.py` proves it the strong way: it renders a bill, then adds
a receipt, corrects another and deletes a third underneath it, and asserts the
printed page is **byte-identical**.

**Where the frozen figure and the live ledger disagree, both are shown.**
Editing or deleting a receipt after a later bill has snapshotted its effect is
**allowed** and never touches that bill; the edit form and the delete
confirmation name the bills that will not move, and `/ra/view` flags the
divergence on each of them afterwards. Refusing the correction would protect a
document that is already immune while leaving the ledger permanently wrong.
DOMAIN.md §6: surface it, name it, never silently correct it.

**Receipts follow the revision CHAIN, not the BOQ record** — a payment against
a bill raised on revision 0 still counts once revision 1 is live. Summing
against one record would reset the carried balance to zero on every revision,
which is the trap `claimed_by_line()` already exists to avoid.

⚠ **ASSUMPTION, STILL NOT CONFIRMED BY THE CLIENT — and now built on.** Unpaid
amounts are **not** re-billed as line items on the next RA; the carried balance
is a memo on the face of the bill, absent from `claim_subtotal`, from every tax
figure, from `net_payable`, from `grand_total` and from the over-claim guard.

This was previously marked *"do not build on this assumption until they confirm
it"*. It was built on anyway, on the same 14 August decision as the override
above, and the assumption is recorded in three places rather than buried: in
the record shape comment at `ra.create_ra()`, in
[ABOUT.md §3](ABOUT.md) (RA Bill), and in §3 below, which stays open.

**What changes if they say no.** An arrear re-billed as a claim row would be
taxed a second time on a value already taxed once, and would inflate the
cumulative claim against the approved schedule until the over-claim block
refused a bill for the wrong reason. The test that pins the current behaviour
(`test_the_carried_balance_is_not_billed_taxed_or_claimed`) names itself as
pinning an assumption, so it is the first thing a future reader will find.

**Also shipped, not in the original ask:** `ra.can_delete()` refuses to delete
a bill that has receipts against it — deleting one would leave the money filed
against a document that no longer exists. `/receipt/delete` is POST-only behind
a GET confirmation, with its own test that a GET destroys nothing (§7.9f).

→ [ABOUT.md §2c](ABOUT.md) for the import direction and why the arithmetic
lives in `ra.py`; [ABOUT.md §3](ABOUT.md) (Receipt) for the record shape;
[ABOUT.md §5](ABOUT.md) (`/receipt`) for the pages;
[tests/test_receipts.py](tests/test_receipts.py).

---

### 9 · Employee / miscellaneous charges section — ✅ Delivered

**Delivered.** A separate ledger for recording business expenses (travel, food, wages, etc.) that do not appear in any BOQ.
- Standalone collection `STORE["charges"]`.
- The ledger does not compute margin or net profit (per item 10's deferred status).
- `taxable_amount` and `gst_rate` are stored; `gross_amount` is derived dynamically for display.
- Editable charge heads list via `/settings`.
- Optional association with a project.

---

### 10 · Project folder grouping BOQs, feeding a net profit/loss view — 🚧 Structure Built (Pass A)

**Pass A (Structure Only)** has been implemented. Projects are now a top-level entity, and they act as folders that group BOQs (and their entire revision chains), Proforma Invoices, and Purchase Orders. The `projectview.py` module provides the UI for viewing project details and managing attached documents. By design, no financial figures or profit/loss calculations are shown at this stage.

**Pass B (Profit / Loss View)** remains **Deferred — not scoped**. The commercial logic to compute true profitability requires strict definitions of cost and revenue, which are yet to be finalized.

**Not scoped.** Raised in the meeting, not specified.

Worth knowing before it is scoped: job costing in this app is **material
only** — no labour, no overhead, no allocation of a stock purchase across the
jobs that consume it. A "net profit/loss" view built on what exists today
would be a gross material margin with a name that overstates it, which is a
worse outcome than not having the page.

→ [ABOUT.md §7](ABOUT.md) gap B5.

---

## 2b. Added after go-live

Not items from the 10 August meeting, and not numbered with them. Each is
authorised by its own §0 block, which is where its commercial status lives.

| # | Item | Status |
|---|---|---|
| G1 | BOQ import from Excel v1 | ✅ **Delivered (v1)** — built 29 Sep 2026 under the §0 **thirty-fourth** block; **new chargeable scope outside MG/SF/2026-06** |
| G2 | GSTIN auto-fill on the address book | ✅ **Built, not deployed** — 29 Sep 2026 under the §0 **thirty-fifth** block; **commercial status not yet recorded** |
| G4 | BOQ import from Excel — the sheet's own structure, its totals, and a guided fix on Create BOQ | ✅ **Built, not deployed** — 30 Sep 2026 under the §0 **thirty-seventh** block; extends G1; **extended the same day under the §0 thirty-eighth block** (what a child line belongs to, "not priced", units, placeholders); **commercial status of both not recorded — Manas's call** |
| G5 | BOQ import from Excel — cost sheets, rate-only lines, group labels, nothing below the grand total | ✅ **Built, not deployed** — 1 Oct 2026 under the §0 **thirty-ninth** block (the Iron Mountain sheet); extends G4; **commercial status not recorded — Manas's call** |
| G3 | Joint measurement sheet — the sign-off typed on the form and saved | ✅ **Built, not deployed** — 30 Sep 2026 under the §0 **thirty-sixth** block (item C); **commercial status not recorded — Manas's call**. The same block's items A (copy labels) and B (the joint sheet's print layout) are repairs, not G items |
| G6 | RA bill raised FROM delivery challans or FROM the measurement sheet; a billed challan marked and blocked | ✅ **Built, not deployed** — 4 Oct 2026 under the §0 **fortieth** block (Manas's rulings A / B / C); **no charge, by Manas's ruling** |
| G7 | Work Orders for petty contractors — material and labour rates per line, Excel upload, issued on Samruddhi's letterhead | ✅ **Built, not deployed** — 5 Oct 2026 under the §0 **forty-first** block (Manas's rulings A to J); **no charge, by Manas's ruling** |
| G8 | A picture beside the description on the proforma invoice, the purchase order and the draft PO | ✅ **Built, not deployed** — 21 Oct 2026 under the §0 **forty-ninth** block (Manas's four answers); **commercial status deliberately left unstated, by his choice** |
| G9 | The client's own banner at the top of every printed document | ✅ **Built, not deployed** — 21 Oct 2026 under the §0 **fiftieth** block; **commercial status not recorded — Manas's call** |
| G10 | Every document raised from the BOQ — the three RA types (Supply, Installation, Supply & Installation), the Proforma Invoice and the Tax Invoice — and one "For Samruddhi" at the foot of the printed BOQ | ✅ **Built, not deployed** — 22 Oct 2026 under the §0 **fifty-first** block (Manas's answers); reverses item 7's answer; **commercial status not recorded — Manas's call** |

### G10 · Every document from the BOQ, and three RA types — ✅ Built, not deployed

**What the client gets.** The BOQ page has a **Raise from this BOQ** bar,
grouped by job: *Purchase* (Draft PO, Purchase Order), *Site* (Delivery
Challan, Measurement), *RA bills* (**RA · Supply**, **RA · Installation**,
**RA · Supply & Installation**) and *Invoices* (**Proforma Invoice**, **Tax
Invoice**). All three RA types are always shown; one that cannot be raised yet
is greyed and says what to raise first — a delivery challan for supply, a
measurement sheet for installation, one issued bill of each for *Supply &
Installation*, which is the single combined tax invoice over the two. The
Proforma and Tax Invoice are raised for Supply, Installation or both, each
line at the schedule's own rate with its own HSN / SAC, the lines ticked and
the quantities lowered as needed; they are numbered in the usual series and
the BOQ lists them. The printed BOQ says **For SAMRUDDHI FIRE** once, over the
signature.

**What it does not do.** A tax invoice raised from the BOQ is not counted
against the RA bills on the same schedule, nor they against it — the form names
the RA bills already raised so the same work is not invoiced twice by mistake,
but it does not stop it. No other printed document changed.

Authorised by the §0 **fifty-first** block, where Manas's answers are recorded
and where its commercial status is left for him.

### G9 · The client's own banner on every document — ✅ Built, not deployed

**What the client gets.** Every document the system prints — quotation,
proforma, tax invoice, RA bill, merged tax invoice, purchase order, draft PO,
delivery challan, BOQ and both measurement sheets — now opens with their own
banner: the SF roundel, **SAMRUDDHI FIRE** in red, and *FIRE PROTECTION AND
SAFETY ENGINEERS*. The registered name, address, phone, e-mail and GSTIN still
print underneath as before, and are still changed at **Settings**. The page
footer reads *Fire Protection and Safety Engineers* to match.

**What it does not do.** No document gets longer: each prints on the same
number of pages as before, on paper and from a phone. The screens of the
application are unchanged — only printed documents carry the banner.

Authorised by the §0 **fiftieth** block, where how Manas's reply was read
is recorded, and where its commercial status is left for him.

### G8 · A picture beside the description — ✅ Built, not deployed

**What the client gets.** The proforma invoice, the purchase order and the
draft purchase order can print a picture of each item in an **Image** column
beside its description. A picture is set once on a specification-library
clause, and a proforma invoice raised from a quotation written from that
clause shows it on its own. Any line on any of the three documents can be
given its own picture, or have one replaced or removed, from the document's
**Pictures** button. A draft PO's pictures carry onto the order it is
converted into.

**What it does not do.** A document with no picture prints exactly as it did
— no empty column. The quotation and the tax invoice print no pictures. A
purchase order line raised from a BOQ has no link back to the library, so it
gets a picture only when one is uploaded on the order (or on the draft it came
from). Pictures go up one at a time.

Authorised by the §0 **forty-ninth** block, where its commercial status —
**left unstated** — is recorded as Manas's choice.

### G7 · Work Orders for petty contractors — ✅ Built, not deployed, no charge

**What the client gets.** A new document, the **Work Order**, for work given
to a petty contractor. It is not a purchase order: a purchase order buys
material, a work order gives out work. It prints on Samruddhi's own
letterhead, on the same sheet as their purchase order, headed **WORK ORDER**.

- **Every line has two rates: material and labour.** The printed order shows,
  per line, the material rate and amount and the labour rate and amount, then
  the material total, the labour total and the grand total, with the grand
  total in words. Every amount is worked out from the quantity and the rates,
  so the paper can never disagree with itself.
- **Lines can be typed, added and deleted on the form, or uploaded from an
  Excel sheet.** The upload shows each column with a guess (Material rate,
  Labour rate, Quantity…) for the operator to confirm, then opens the ordinary
  form with every line filled in. **If the sheet has only one rate column, the
  other rate is left blank and marked on every line** — it is never taken as
  zero, and the form will not save until each one is typed (0 where there is
  none).
- **Draft, then issued.** A draft can be changed freely and deleted. Once
  issued it cannot be changed; to change it, cancel it (a reason is required)
  and raise a new one. A cancelled work order still prints, marked
  CANCELLED, and its number is never given out again.
- **Its own number series**, set at Settings — one running series, not reset
  each year.
- **The contractor** is picked from the address book (a new type,
  **Contractor**, whose GSTIN fills itself like any other) or typed for a
  one-off. A work order can be tagged to a project, and the project page lists
  its work orders.

**What it does not do.** No GST on a work order — that is a question back to
you (below). It is not counted into any project profit figure; that is not
built yet. It has not been tried against your own work-order sheet, because
that sample has not arrived — the import is built to the BOQ importer's rules
and will be checked against your sheet when it comes. The Work Orders page is
reached from its own card on the dashboard; a link in the side menu is queued.

**Open questions for you:** does a work order carry GST, and if so on which
part — material, labour, or both? And will you send a sample of the work-order
sheet your contractors use?

Authorised by the §0 **forty-first** block, which is where its commercial
status — **no charge** — is recorded as Manas's ruling.

→ **Three fixes the same day** (the §0 **forty-second** block, no charge):
an Excel upload now waits safely between the upload and the column check the
same way a BOQ upload does, and is not lost if the server restarts; **headings
on the sheet ("A — Civil works", "2 — Pipe work") come in as headings** — no
quantity or rate, nothing to fill in, left out of every total, printed as a
heading — and a heading can be added or removed on the form by hand; and a
contractor can be typed in full — name, address, GSTIN and **phone** — with no
address-book entry at all. Picking a vendor as the contractor is still refused,
and the message now says to type the details or to file the address as a
Contractor.

→ **Your own sheet now imports** (the §0 **forty-third** block, no charge). The
Nxtra work order — Sprinkler and Wet Spray System ticked together — comes in
with nothing to fill in: it is recognised as **labour only** (no material rate
is asked for), the two-row "Installation / Unit Rate" heading is read, the
"INR" row under it is not taken for a line, and the rows with quantity 0 and no
rate are left out (the form lists which). It prints with a subtotal per system,
a summary, **GST at 18 %**, the site, and your terms: 3,07,080 + 45,720 =
3,52,800, GST 63,504, total **4,16,304** — the figures on your cover sheet.
**GST is now on the work order**, 18 % unless changed; that answers the
question above. A split into CGST and SGST (or IGST) is not built yet.

### G6 · RA from a challan / a measurement sheet — ✅ Built, not deployed, no charge

**What the client gets.** On a delivery challan, **Raise RA (Supply)**: the
supply bill opens with the challan ticked in a list of every challan on the
project not yet billed, and each line already filled with what the ticked
challans carried. A line can be lowered but never raised above that — the
save refuses it. On a measurement sheet, **Raise RA (Installation)**: each line
is filled with what was measured and not yet billed. A challan once billed
says **Billed in &lt;RA ref&gt;** on its own page and in the register, is not
offered again, and comes free if that bill is cancelled.

**What it does not do.** A bill entered by hand, without ticking challans,
works exactly as before and is **not** stopped from claiming a quantity a
challan was already billed for — only the schedule's own limit applies there
(ABOUT.md §7 gap 52). Nothing on any printed document changed.

Authorised by the §0 **fortieth** block, which is where its commercial status
— **no charge** — is recorded as Manas's ruling.

### G1 · BOQ import from Excel v1 — ✅ Delivered (v1), chargeable

**Delivered.** The operator uploads their own BOQ workbook — .xlsx or .xls, any
layout — at `/boq/import` (the **Import from Excel** button on Create BOQ),
checks a preview that shows a guessed column for every heading and every cell
the reader could not take as a number, confirms, and the ordinary Create BOQ
form opens with every line filled in.

- **Nothing is saved until Create BOQ is pressed**, and that save runs every
  check it always runs.
- **One rate per track is the selling rate; the base rate stays blank** for the
  client to fill in. A sheet with base + escalation columns imports both.
- **Only the total quantity is read.** Floor and area columns are left out.
- **"R.O." and the like stay blank and flagged — never 0** — and the form will
  not save until each has a quantity typed or its line is removed.
- **A layout confirmed once is remembered**: the same template next time goes
  straight to the filled form, with a link back to the mapping.
- **Nothing is cut off**: a schedule too large for one BOQ is refused whole,
  with the number of lines and the limit named.

**Not in v1** (measured on the client's own files): one sheet per import; the
heading row cannot be chosen by hand; a quantity written with its unit
("10 Nos.") or as "L.S." is flagged rather than read; the remark, HSN/SAC and
area columns are not imported.

⚠ **Limit the client will meet — ABOUT.md §7 gap 42 (OPEN).** A blank quantity
is saved as 0 by the unchanged save path; only the form's own refusal stands in
front of it for an imported line.

→ Technical detail: [ABOUT.md §5 `/boq/import`](ABOUT.md), §3 *BOQ import
staging* and *Import layout*.

→ Extended on 30 September 2026 by **G4** (the §0 thirty-seventh block).

→ And on 1 October 2026 by **G5** (the §0 thirty-ninth block), which changes
one rule above: **"RO" in a quantity is now a rate-only line at 0** with its
rates kept, not blank. Any other word in a quantity ("NA", "I.R.") still stays
blank and flagged.

→ **And on 6 October 2026** (the §0 **forty-fourth** block, no charge): **you
choose the columns.** The check page lists every column of the sheet with
three sample values, an *Import* tick and a one-line suggestion of what to do
with it — the suggestion is already ticked, and a column you untick is left
out completely. **Several tabs can go into one BOQ**, one section per tab, and
the project and customer names written above the heading come through for you
to confirm. A lone rate column is still suggested as your selling rate.

### G4 · BOQ import — the sheet's structure, its totals, a guided fix — ✅ Built, not deployed

**Built.** The importer now reads a BOQ the way it is written:

- **Item numbers are worked out from the sheet.** A size row under item 1 is
  **1.a**, **1.b** … and is marked *auto* for a look; a spec paragraph under an
  item joins that item's description; a sub-heading joins the section title.
  None of these is flagged any more.
- **Totals are checked, not imported.** Subtotals, section totals, the grand
  total and a supply + installation total are recognised by their arithmetic
  and reported as *adds up* or *does not add up*. An amount on its own that is
  none of these comes in as a **lump sum** (1 LS) for review. A 0 is treated as
  blank.
- **What really needs somebody is flagged, and blocks the save:** a line with
  no quantity, an amount or a quantity with no rate, or a rate that does not
  give the sheet's own amount (the rate is then left blank to be typed).
- **Create BOQ leads the way.** Each such box is ringed, a bar at the top says
  how many are left with Prev / Next, and the form goes to the first one. When
  none are left the bar says *All filled — review and save*.

On the client's Jamnagar hydrant sheet: **79 flags before, 11 after** — eleven
lines with a quantity and no rate.

⚠ **Still the case — ABOUT.md §7 gap 42 (OPEN, by decision).** The block is in
the browser; a blank quantity sent another way is still saved as 0.

→ Technical detail: [ABOUT.md §5 `/boq/import`](ABOUT.md) — *The structure*,
*The totals*, *The flags*, *The guided fix*.

**Extended — 30 September 2026, later** (the §0 **thirty-eighth** block), after
the import was tried on the client's own Jamnagar sheet:

- **Every size line says what it is part of.** Above its description a line
  such as *2Kg* now reads *Part of C·3: Clean Agent (HFC-236) fire
  Extinguisher … · Make KANEX*; its folded row, the bar at the top and its
  flag note say the same. Item numbers restart in every section, so a line is
  always matched to the item above it **in its own section**. A line pointing
  at an item that is not there gets a soft amber note, never a block. Every
  other screen and printed document that groups sizes under their item was
  checked against the same rule.
- **"Not priced" is an answer.** Typing 0 in a rate that the import asked for
  now counts as answered, and each such rate has a **Not priced (₹0)** button.
  When everything is answered the bar says *All answered · N not priced*, and
  the BOQ saves as the client quoted it. The BOQ's own page lists those lines
  in an amber note; the printed BOQ is unchanged (a blank rate, 0.00).
- **Blank units** are outlined softly and counted in the bar, but never block
  the save. A *Unit for all N sizes* box under each item fills in only the
  sizes that have none. The import preview says when the sheet has no Unit
  column.
- **Empty boxes on an imported line say "rate", "esc %" or "unit"** rather
  than showing example figures that looked already filled in.

On the Jamnagar sheet: the same 11 lines need a rate, all 11 can be answered
*Not priced*, and 59 lines have no unit.

→ Technical detail: [ABOUT.md §3 *The parent rule*](ABOUT.md) (with the
resolver audit) and §5 `/boq` / `/boq/import`.

→ Extended on 1 October 2026 by **G5** (the §0 thirty-ninth block).

→ **And on 6 October 2026** (the §0 **forty-fourth** block, no charge): **only
what you ticked is asked for.** A line needs a description, a quantity and a
rate (or an amount) — nothing else — and the form never rings a box for a
column you did not import. **Escalation and base rate are never required**: a
line with a rate and no base keeps both blank and the rate stands.

→ **And later on 6 October 2026** (the §0 **forty-fifth** block, no charge):
**your sheet opens as it is.** A blank cell comes in blank and a 0 comes in as
0; nothing is turned red, nothing has to be filled in, and the BOQ saves with
its blanks — a blank quantity is no longer saved as 0 (ABOUT.md §7 gap 42,
closed). Words in a number column ("Included", "By client") go into the line's
remark. Where the sheet's amount is not quantity × rate, both figures are
shown and the rate is kept as you wrote it.

→ **And on 7 October 2026** (the §0 **forty-sixth** block, no charge): **a row
with quantity 0 and no rate is left out.** It is a row you are not doing, so
it no longer comes into the BOQ — and an item or a section left with nothing
under it goes with it. The check page lists every row left out, tab by tab,
by row number and description, and the BOQ form says how many. A row with
quantity 0 **and** a rate is kept (a rate-only line), a row with quantity 0
and an amount is kept and listed, and a **blank** quantity still comes in
blank. BOQs already saved do not change.

### G5 · BOQ import — cost sheets, rate-only lines, group labels, the grand total — ✅ Built, not deployed

**Built**, after the import was tried on the client's Iron Mountain sheet
(for Sterling & Wilson):

- **A sheet priced at our own cost.** The import asks *Rates on this sheet
  are: Selling rates / Our cost*. It picks *Our cost* by itself when the sheet's
  heading says "cost", "own cost", "buy" or "purchase", and says which words it
  saw; either choice can be changed. *Our cost* asks for a **Markup %**: each
  rate on the sheet becomes the line's **base rate**, the markup becomes its
  **escalation**, and the form works out the selling rate — editable per line.
  The sheet's own totals are still checked against its own figures, before the
  markup. **The printed BOQ never shows the base rate or the escalation.**
- **"RO" (rate only) in the quantity** comes in at quantity 0 with its rates
  kept, a grey *rate only* mark and a note in the remark. Only a rate-only line
  with no rate at all needs somebody — and *Not priced* answers it.
- **"PN-25" / "PN-16" inside an item** go in front of each size under them —
  *PN-25 · DN 250* — instead of being added to the item's description.
- **Nothing below the grand total** becomes a line: the 20% add-on, the
  running total and the declarations block are listed as notes, not imported.
- **Item numbers** read as written (*5.2*, not *5.20*), and a **number in the
  Make column** is ignored and noted.

On the Iron Mountain sheet: the right sheet is chosen, 163 lines, 34 rate-only
lines (13 with no rate, which need a rate or *Not priced*), every section and
the grand total add up to the paisa — and at a 0% markup the BOQ's base totals
equal the sheet's. The Jamnagar sheet is unchanged: the same 11 lines need a
rate.

→ **And on 6 October 2026** (the §0 **forty-fourth** block, no charge): **a
discount is a field on the line.** Each line takes a *Disc %* per track; the
line is billed at the rate less the discount, and every total, and every RA
bill raised from now on, uses that net figure. Disc % and Net Rate are printed
only where a line carries a discount — a BOQ with no discount prints exactly as
before. A discount written as a rupee amount rather than a % is not read as a
discount (the check page suggests keeping it in the Remark). The *Our cost*
choice and its markup are unchanged.

⚠ **Not done, by the brief:** a heading stacked over three rows is not read —
on this sheet the four cost columns are picked by hand once; and eleven "Lot"
lines the sheet prices at ₹0 are not asked about, by the nil-priced rule.

⚠ **Still the case — ABOUT.md §7 gap 42 (OPEN, by decision).**

→ Technical detail: [ABOUT.md §5 `/boq/import`](ABOUT.md) — *Rate-only lines*,
*Cost sheets*, *The structure* (group labels), *The totals* (below the grand
total), and *The Iron Mountain sheet's heading and hidden cells*.

### G2 · GSTIN auto-fill on the address book — ✅ Built, not deployed

**Built.** Type a GSTIN at the top of *Add address* or *Edit address*. The
page checks it at once and shows the State and PAN. If the details were
fetched in the last 30 days they fill straight away; otherwise the GST
portal's CAPTCHA appears inside the form, the user types it and presses
*Fetch details*, and the form fills.

- **Nothing is saved until Save is pressed**, and the filled fields are marked
  and can be undone.
- **A project site keeps its own address** — only the company name and the
  State are filled, because a GSTIN's registered address is not the site.
- **A cancelled or suspended GSTIN** shows in red and needs a tick to save.
- **When the portal does not answer**, the page says *"Auto-fill unavailable,
  enter manually."* Typing the details always works.

⚠ **Before it is relied on — ABOUT.md §7 gap 43 (OPEN).** It was proved from
an Indian office connection only. Whether the production server can reach the
GST portal has not been checked; the one-line test is in
[docs/GST_PORTAL.md](docs/GST_PORTAL.md) §6.

→ Technical detail: [ABOUT.md §5 `/address`](ABOUT.md), §3 *Address* and
*GST cache*.

---

## 3. Open questions with the client

Answers to these are blocking. None of them may be guessed at, defaulted, or
inferred from the seeded data.

1. **The GST head / place-of-supply determination.** Which head applies —
   CGST+SGST or IGST — and the place of supply with its State code, which is a
   Rule 46 field and is absent from the printed RA bill entirely. **Pending
   their CA. It must not be guessed at**, and no default may be changed in the
   meantime. Technical detail: [ABOUT.md §7](ABOUT.md) gap 15.

2. **Whether e-invoicing applies to their turnover band.** IRN plus a signed
   QR code is mandatory under Rule 48(4) above a turnover threshold, and the
   same threshold decides how many HSN digits must print. A document out of
   this app is a valid manual tax invoice below the threshold and **not** valid
   above it. We cannot answer this from anything we hold.
   → [ABOUT.md §7](ABOUT.md) gap 9b.

2b. ⚠ **Whether their delivery challan satisfies Rule 55 of the CGST Rules, and
   whether an e-way bill obligation attaches.** Their DC54 carries no HSN, no
   taxable value and no tax rate or amount, and item 5 reproduces that
   faithfully — **we built their document, not a compliant one, and those are
   not necessarily the same thing.** The movement on the sample is Navi Mumbai
   to Bangalore, which is interstate. **Pending their CA.** No agent may encode
   a guess about tax law in this repo: this sits beside question 1 and is
   answered the same way, by them. Technical detail: [ABOUT.md §7](ABOUT.md)
   gap 20.

3. **Retention % and mobilisation-advance figures.** The `deductions` shape
   exists and is deliberately empty; both fit it. We need their actual terms,
   per project if they differ, before anything is computed rather than typed.

3b. ⚠ **Whether an unpaid amount is re-billed on the next RA, or merely
   stated.** Item 8 assumes **merely stated** — a memo line carrying no GST and
   no claim row. **This question is no longer merely open: it has been built
   on**, on the 14 August decision recorded in §0. Answering it "re-bill them"
   is a real change, not a display tweak — see item 8 for what it moves. Ask
   them before the next RA bill goes out.

4. **Five complete BOQs and five as-submitted RA bills, still outstanding
   from them.** Everything above is being designed against one real schedule
   and one real bill. The item-numbering collapse that `line_id` exists to fix
   (§1.4) was found *because* a real workbook arrived; the remaining ten
   documents are the only way to find the next one before the client does.

---

*Section 2's change list is the client meeting of **10 August 2026**, and that
is what it still records. **This file as a whole is later than that**: §0 has
since taken dated blocks on **14, 15 and 16 August 2026** (three overrides and
one authorisation) and a **SUPERSEDED IN PART** block on **23 August 2026** — so
a reader who takes the 10 August date as the file's currency will miss every
commercial decision taken since, which is most of them. **Last updated 23 September
2026** — the most recent §0 block is the **end-to-end chain driver and the
JOINT MEASUREMENT SHEET** of that date, which also records that the brief for
that pass carried **four wrong premises**, the first of which would have deleted
two shipped guards and contradicted CC-2's C2. The block before it is the
**dashboard's BOQ/RA visual cues** of 5 September 2026, which records that a
*"Visual Dashboard is free, not chargeable"* ruling **was cited to that pass and
does not exist in this record**. The most recent block is the **universal
delete, Owner-only** of 23 September 2026, which carries a **third narrow
unfreeze of `quotation.py`** — one function — and rules that a Tax Invoice
is never deleted, only cancelled.** Phase 3 is a different meeting and a different file:
[CLIENT_CHANGES-2.md](CLIENT_CHANGES-2.md), 19 August 2026.*

*When an item's status changes, change it here and in [STATE.md](STATE.md) —
this file records the status, STATE.md orders the work. **When a dated block is
added to §0, update the date above in the same edit.***
