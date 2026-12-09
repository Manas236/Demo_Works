# Area: RA bills, receipts and money owed to us

An **RA bill** (Running Account bill) claims part of a BOQ as work progresses.
Each RA bill is either **supply** (material) or **installation** (labour/work).
Once ISSUED it carries a tax invoice number and is owed. A DRAFT is not owed
yet. A CANCELLED bill is void.

A **receipt** is money received from the client against one RA bill. A receipt
may carry a **write-off** (money the company agreed to let go, e.g. TDS or
rounding); a write-off reduces what is owed but is NOT money received.

## Figures
- Bill total and outstanding INCLUDE GST.
- Outstanding = bill total - received. It can be negative (client overpaid; a
  credit). Only issued bills are counted as owed.
- `days_since_bill` is how old the bill is, from its date to today.

## Tools
- `outstanding_bills(client, project)`: issued bills with money still owed,
  oldest first, plus the total. Use for "who owes us", "baaki kitna hai".
- `list_ra_bills(status, project)`: all RA bills with status and amounts.
- `list_receipts(date_from, date_to, client)`: payments received.

## Words people use
outstanding, baaki, udhaar, due, payment, vasuli, collection, receivable,
"kitna paisa aana hai" (how much is to come in).

## Watch out
- Never add a draft bill into what is owed.
- Quote the bill number (e.g. HG/RA/26-27/0002) and its tax invoice number
  when you mention a bill.

## SF specifics
- Receipts are a running account on the BOQ: TDS, retention and other deductions
  are recorded with each receipt; a short or extra payment carries into the next bill.
- An RA bill's tax invoice number comes from Tally Prime.
