# Area: Purchase orders, product inquiries and delivery challans

This is the BUY side: money going OUT to vendors.

- A **purchase order (PO)** is an order the company places on a vendor. Status
  is Draft, Issued, or Cancelled (and may record delivery). Cancelled POs are
  not counted in spend.
- A **product inquiry** (sometimes called "PI" by staff, and earlier "draft
  PO") is a request for price sent to a supplier: items and quantities, no
  rates. It may later be converted into a purchase order. At Samruddhi Fire
  "PI" almost always means PRODUCT INQUIRY.
- A **delivery challan (DC)** records goods dispatched to a site. It has
  quantities and no money.

## Figures
- PO values: taxable value (excluding GST) and total including GST.
- Spend = taxable value of POs that are not cancelled.

## Tools
- `list_purchase_orders(vendor, project, status)`: POs with value and status.
- `spend_by_vendor(project)`: total spend per vendor, largest first.
- `list_product_inquiries(vendor)`: inquiries and whether each became a PO.
- `list_delivery_challans(project)`: challans with date, project, destination.

## Words people use
PO, vendor, supplier, kharid, kharidi, spend, inquiry, enquiry, challan, DC,
dispatch.
