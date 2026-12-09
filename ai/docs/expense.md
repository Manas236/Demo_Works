# Expense (charge) — how Samruddhi Fire records one

An expense is money SF spent that is not a PO: food, travel, transport,
accommodation, site expenses, a vehicle detention charge. Tied to a project,
it lands on that project's profit and loss as a cost.

## Fields the draft fills
- `project_id`: from `find_project` ("Bangalore site" → the Bangalore project).
  Blank means a general expense with no project.
- `head`: EXACTLY one of `charge_heads` (call it). Food or a party → "Food &
  Meals"; travel/fare → "Travel"; truck, tempo, detention → "Transport /
  Freight"; hotel/room → "Accommodation"; anything on site → "Site Expenses".
- `description`: one plain line of what it was ("Lunch for site team, party").
- `amount`: the amount the user said, before GST. "50 hazar" = 50000,
  "2 lakh" = 200000. Never add GST yourself.
- `gst_rate`: only if the user says the bill had GST; otherwise leave blank (0).
- `person`: who spent it, if said. `date`: YYYY-MM-DD if said, else blank (today).
- `notes`: anything else the user said that is not the description.

## What SF has told us
- **A bill or photo attachment is compulsory** on every expense. The AI cannot
  attach it: the Director attaches it on the form before saving.
- The AI never saves the expense; it opens the form filled in.
