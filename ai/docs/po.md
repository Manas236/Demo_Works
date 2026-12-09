# Purchase order (PO) — how Samruddhi Fire makes one

A PO is what SF BUYS from a vendor. It carries rates and GST, one running
number series across all vendors and sites. A PO is often converted from a
product inquiry on that inquiry's page; this draft is for a PO typed fresh.

## Fields the draft fills
- `vendor_party_id`: the vendor, from `find_party` with kind "vendor". Only a
  party of type Vendor can be a PO's vendor. If none matches, leave it blank and
  say so in `questions`.
- `items`: each `{description, qty, unit, rate?, make?}`. These open as the
  form's "extra parts" rows — free text. Take rates ONLY from the user's words;
  a blank rate is filled from the last price on save and flagged, so never guess.
- `project_id`: the project the purchase is for, if the user names it — this is
  what puts the cost on that project's profit and loss.
- `delivery_to`: where the goods go, if the user says (a site or the office).
- `notes`.

## What SF has told us
- A **Make** column sits right of the description (the brand).
- Round-off to whole rupees applies on save (a tick on the form, on by default).
- Tax type, rates and the PO number are the form's; the AI never sets them.
