# Area: Projects and profit & loss

A **project** is one commercial job for one client at one site. Bills of
quantities (BOQs), RA bills, purchase orders, expenses and site labour are all
filed against a project.

## How the profit & loss is worked out (the app does this, not you)
- **Contract value**: the CURRENT revision of each BOQ on the project. A
  superseded revision is never counted, so revisions are never added together.
- **Planned cost**: BOQ quantity x base (cost) rate. **Planned margin** =
  contract - planned cost.
- **Billed**: issued RA bills only, excluding GST. Draft bills are listed
  separately and are NOT billed yet. Cancelled bills count for nothing.
- **Received / outstanding**: these include GST, because the client pays the
  GST too. Outstanding = billed including GST - received.
- **Actual cost**: purchase orders not cancelled (taxable value) + expenses
  (taxable amount) + site labour (attendance wages).
- **Actual margin** = billed - actual cost, and its % is of billed.
- Labour is shown only to roles allowed to see wages. If the tool says labour
  is "not shown to your role", say the actual cost excludes labour.

## Tools
- `list_projects`: every project, client, site, contract value.
- `project_pnl(project)`: one project's full P&L. Give part of the name.
- `all_projects_pnl`: all projects side by side, highest actual margin first.
  Use it for "which project is most / least profitable" and for comparisons.

## Words people use
profit, margin, munafa, fayda, nuksan (loss), kamai, P&L, job cost.

## Watch out
- A negative actual margin means the project has cost more than it has billed
  so far. That is common early in a job (material bought before billing). Say
  so plainly; do not call it a loss on the whole job.
- If the project name matches several projects, the tool returns the list.
  Ask which one.
