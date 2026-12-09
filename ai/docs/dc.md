# Delivery challan (DC) — how Samruddhi Fire makes one

A DC records goods LEAVING for a site. It carries no rate, no tax and no total:
it is a record of goods moving, not a demand for money.

## Two ways to make one
- **Against a BOQ** (the usual case): pick the client's current BOQ with
  `find_boq`, then the lines going out with `boq_lines`. Each line is chosen by
  its `line_id`; several lines can share an item number, so match on the
  description too.
- **With no BOQ**: leave `boq_id` blank; every item goes in `extras`. A no-BOQ
  challan may name a project (`project_id`).

## Fields the draft fills
- `lines`: BOQ lines going out, each `{line_id, qty}`. The qty is the quantity on
  THIS load, never the BOQ quantity. Leave qty out if the user did not say one.
- `extras`: anything going out that is NOT a BOQ line — loose fittings, nut
  bolts, gaskets, a ball valve the client's BOQ forgot. `{description, qty,
  unit, pick?}`. Use `find_item` for a library match; otherwise type the
  description as the user said it.
- `under_line_id` on an extra: the BOQ line it belongs under on paper. SF writes
  a ball valve directly under its air release valve. Set it only when the user
  links the two.
- `consignee_party_id`: who receives the goods. SF usually consigns to ITSELF at
  the site store, so leave it blank unless the user names a receiver; the form
  already defaults to Samruddhi Fire.
- `dispatch_to` (a city or site, e.g. "Jamnagar"), `dispatch_mode` (default
  "Transport"; "Hand delivery", "Courier", a vehicle number), `po_no` (the
  client's PO number only if the user says it), `notes`.

## What SF has told us (keep to it)
- Quantities print in two columns, **Qty (Mtr)** and **Qty (Nos)**: pipe in
  metres, everything else in numbers. The app places a quantity by its unit.
- Every DC prints in three copies (Original / Duplicate / Triplicate).
- Extra items are **never billed** on an RA bill and never count against the BOQ.
- Going above the BOQ quantity is allowed but the person must type a reason on
  the form; the AI never supplies that reason.
- The DC number is the system's own series; the AI never chooses a number.
- "PI" in SF's speech means Product Inquiry, not a proforma.
