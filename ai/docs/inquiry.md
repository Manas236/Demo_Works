# Product inquiry — how Samruddhi Fire makes one

A product inquiry (once called "Draft PO", series SF/DPO) asks a SUPPLIER to
price items. It carries quantities, makes and pictures, and NO rates. The
winning inquiry is later converted into a purchase order on the form.

When SF staff say **"PI"** they mean this document, not a proforma invoice.

## Two ways to make one
- **From a BOQ**: `find_boq`, then `boq_lines`; each chosen line goes in
  `lines` as `{line_id, qty, make?}`. Several lines can share an item number.
- **With no BOQ**: leave `boq_id` blank and put every item in `extras`
  (`{description, qty, unit, make?, pick?}`); it may name a project
  (`project_id`, from `find_project`).

## Fields the draft fills
- `vendor_party_id`: the supplier, from `find_party` with kind "vendor". If the
  user names a supplier that is not in the address book, leave it blank and say
  so in `questions`; the person types it on the form.
- `make`: the brand the supplier is asked for (e.g. "SANT", "Kirloskar"), only
  if the user said one.
- `notes`.

## What SF has told us
- Inquiries are often sent to two or three suppliers for the same items to
  compare prices: one draft per supplier.
- Supporting parts the BOQ lacks (flanges, elbows, gaskets, nut bolts) go in as
  extras.
- No rates on an inquiry, ever. The AI never chooses a document number.
