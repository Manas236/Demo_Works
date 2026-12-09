# Proforma invoice — how Samruddhi Fire makes one (reference; not drafted yet)

A proforma asks the client for an advance before supply (default advance
percentage on the form). Raised three ways: from a quotation, from a BOQ
(`/proforma/from-boq`, supply and installation legs stacked, never one combined
rate), or standalone with no BOQ (`/proforma/new`, lines typed or from the
specification library).

- Payment terms, delivery terms, validity days, PO number and date, project.
- Tax head: CGST+SGST inside Maharashtra, IGST outside; the form decides.
- Round-off to whole rupees, a tick on by default.
- A BOQ with SITC rates heads its leg "Supply + Installation (SITC)".
- In SF's speech "PI" usually means PRODUCT INQUIRY, not this document. Ask
  when it is unclear.
