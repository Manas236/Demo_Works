# Access matrix — who can do what

> **Generated file. Do not edit it by hand.**
> Written by [`tools/dump_access_matrix.py`](../tools/dump_access_matrix.py)
> from `auth.PERMISSIONS`, `auth.ROUTE_PERMISSIONS` and
> `auth.BUILTIN_ROLES`. Regenerate it after any change to a role:
> `python tools/dump_access_matrix.py`.

**7 roles · 95 permissions · 233 classified endpoints.**

---

## ⚠ Read this before you show anyone the grid

⚠ **This grid is ROLES. A login may also carry its own ALLOW and BLOCK
lists** (29 October 2026, CLIENT_CHANGES.md §0 fifty-sixth block), set
by an Owner or a Director at `/access/<id>`, and no grid of roles can
show them. What one person can do is that page's *What this login can
do now*, drawn by the same resolver the gate uses.

⚠ **`docnum.override` is wider than its column** (17 November 2026,
CLIENT_CHANGES.md §0 seventy-seventh block). On the 34 endpoints in
`auth.DOC_NUMBER_CREATE_PERMS` it is IMPLIED by that document's create
permission, so anyone who can raise a document can type its number
forward. The column shows the grant alone.

**CLIENT_CHANGES-2.md contains no per-role permission grid.** B4 names six roles and states exactly one restriction. B3 describes the Owner/Admin split in five lines. That is the whole of the specification on this subject.

This grid has **665 cells**. **52** of them can be traced to a line of the specification. The rest — **613** — are a **starting position we chose**, and they are marked so that nobody presents them to the client as something he asked for.

| mark | meaning |
|---|---|
| `§` | **Specification.** Traceable to a quoted line of CLIENT_CHANGES-2.md B2/B3/B4. Listed in full below the grid. |
| `·` | **Our derivation.** A reasonable starting position, not a client instruction. Editable with a checkbox on `/roles`. |
| *(blank)* | The role does not hold this permission. |
| `§` *on a blank cell* | The specification requires this to be **withheld**. Shown so a deliberate exclusion is not mistaken for an oversight. |
| `–` | **Withheld by our derivation.** The specification says nothing either way; we chose not to grant it. A **reversible default, not a policy** — an Owner grants it at `/roles/edit/<id>` with a checkbox, no code change and no re-login. |
| `⊘` | **Module hidden.** The role holds this grant, kept exactly as it was, but the module is switched off in `auth.HIDDEN_BLUEPRINTS` and **opens nothing for anybody, an Owner included**. `/roles` draws the box disabled and a save cannot add or remove it. Un-hiding the module is one line in `auth.py`; every cell then reads as it did before. |
| `⊗` | **Approvals switched off.** The role holds this grant, kept exactly as it was, but the approval ladder is switched off in code (`approval.LADDER_ON = False`, 12 September 2026, for a trial period) and the approve/reject routes it gates are **refused to everybody, an Owner included**. `/roles` draws the box disabled, labelled *switched off*, and a save cannot add or remove it. Switching the ladder back on is one line in `approval.py`; every cell then reads as it did before. |

Every derived cell is a question for the client, and none of them is expensive to change: an Owner reassigns any of it with checkboxes at `/roles`, with no deployment and no developer.

---

## 1. The grid

Grouped the way the role editor groups them, so this page and that screen can be read side by side.

### General

| Permission | Owner | Director | Operation Head | HR | Sales Manager | Purchase Manager | Accountant |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| View the dashboard<br/>`dashboard.view` | · | · | · | · | · | · | · |
| View market news<br/>`extractor.view` | · | · |  |  |  |  |  |

### BOQ chain

| Permission | Owner | Director | Operation Head | HR | Sales Manager | Purchase Manager | Accountant |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| View bills of quantities<br/>`boq.view` | · | · | · |  | · | · | · |
| Create and revise a BOQ<br/>`boq.create` | · | · | · |  | · |  |  |
| Delete a BOQ and everything under it<br/>`boq.delete` | · | · |  |  |  |  |  |
| Print a BOQ<br/>`boq.print` | · | · | · |  | · |  |  |
| View measurement sheets<br/>`measurement.view` | · | · | · |  | · |  | · |
| Raise a measurement sheet<br/>`measurement.create` | · | · | · |  |  |  |  |
| Edit a measurement sheet<br/>`measurement.edit` | · | · | · |  |  |  |  |
| Delete a measurement sheet<br/>`measurement.delete` | · | · | · |  |  |  |  |
| Print a measurement sheet<br/>`measurement.print` | · | · | · |  | · |  | · |
| Approve or reject a measurement sheet ⊗ *switched off*<br/>`measurement.approve` | ⊗ | ⊗ | ⊗ |  |  |  |  |

### RA billing

| Permission | Owner | Director | Operation Head | HR | Sales Manager | Purchase Manager | Accountant |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| View RA bills<br/>`ra.view` | · | · | · |  | · |  | · |
| Raise an RA bill<br/>`ra.create` | · | · | · |  |  |  |  |
| Edit a draft RA bill<br/>`ra.edit` | · | · | · |  |  |  |  |
| Delete a draft RA bill<br/>`ra.delete` | · | · | · |  |  |  |  |
| Issue an RA bill<br/>`ra.issue` | · | · | · |  |  |  |  |
| Cancel an issued RA bill<br/>`ra.cancel` | · | · | · |  |  |  |  |
| Print an RA bill<br/>`ra.print` | · | · | · |  | · |  | · |
| Approve or reject an RA bill ⊗ *switched off*<br/>`ra.approve` | ⊗ | ⊗ | ⊗ |  |  |  |  |

### Money in

| Permission | Owner | Director | Operation Head | HR | Sales Manager | Purchase Manager | Accountant |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| View receipts<br/>`receipt.view` | · | · | · |  |  |  | · |
| Record a receipt<br/>`receipt.create` | · | · |  |  |  |  | · |
| Edit a receipt<br/>`receipt.edit` | · | · |  |  |  |  | · |
| Delete a receipt<br/>`receipt.delete` | · | · |  |  |  |  | · |
| View the client register<br/>`client.view` | · | · | · |  | · |  | · |
| Edit a client's party details<br/>`client.edit` | · | · |  |  | · |  |  |

### Quotation chain

| Permission | Owner | Director | Operation Head | HR | Sales Manager | Purchase Manager | Accountant |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| View quotations<br/>`quotation.view` | · | · |  |  | · |  |  |
| Create a quotation<br/>`quotation.create` | · | · |  |  | · |  |  |
| Update a quotation's deal fields<br/>`quotation.edit` | · | · |  |  | · |  |  |
| Delete a quotation<br/>`quotation.delete` | · | · |  |  |  |  |  |
| View proforma invoices<br/>`proforma.view` | · | · |  |  | · |  | · |
| Raise a proforma invoice<br/>`proforma.create` | · | · |  |  | · |  |  |
| Delete a proforma invoice<br/>`proforma.delete` | · | · |  |  |  |  |  |
| View tax invoices<br/>`invoice.view` | · | · |  |  | · |  | · |
| Raise a tax invoice<br/>`invoice.create` | · | · |  |  | · |  |  |
| Cancel a tax invoice<br/>`invoice.cancel` | · | · |  |  |  |  |  |
| Approve or reject a tax invoice ⊗ *switched off*<br/>`invoice.approve` | ⊗ | ⊗ | ⊗ |  |  |  |  |
| Edit issued invoice<br/>`invoice.edit_issued` | · | · |  |  |  |  |  |

### Buy side

| Permission | Owner | Director | Operation Head | HR | Sales Manager | Purchase Manager | Accountant |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| View purchase orders<br/>`purchase.view` | · | · | · |  |  | · | · |
| Raise a purchase order<br/>`purchase.create` | · | · | · |  |  | · |  |
| Update a purchase order's status<br/>`purchase.edit` | · | · | · |  |  | · |  |
| Delete a purchase order<br/>`purchase.delete` | · | · |  |  |  |  |  |
| Approve or reject a purchase order ⊗ *switched off*<br/>`purchase.approve` | ⊗ | ⊗ | ⊗ |  |  |  |  |
| View product inquiries<br/>`po.view` | · | · | · |  |  | · |  |
| Raise a product inquiry<br/>`po.create` | · | · | · |  |  | · |  |
| Edit a product inquiry<br/>`po.edit` | · | · | · |  |  | · |  |
| Delete a product inquiry<br/>`po.delete` | · | · | · |  |  | · |  |
| Print a product inquiry<br/>`po.print` | · | · | · |  |  | · |  |

### Dispatch

| Permission | Owner | Director | Operation Head | HR | Sales Manager | Purchase Manager | Accountant |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| View delivery challans<br/>`dc.view` | · | · | · |  |  | · |  |
| Raise a delivery challan<br/>`dc.create` | · | · | · |  |  | · |  |
| Edit a delivery challan<br/>`dc.edit` | · | · | · |  |  | · |  |
| Delete a delivery challan<br/>`dc.delete` | · | · | · |  |  |  |  |
| Print a delivery challan<br/>`dc.print` | · | · | · |  |  | · |  |

### Employee costs

| Permission | Owner | Director | Operation Head | HR | Sales Manager | Purchase Manager | Accountant |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| View employee and misc charges<br/>`charge.view` | · | · | · | · | § | § | § |
| Record a charge<br/>`charge.create` | · | · | · | · | § | § | § |
| Edit a charge<br/>`charge.edit` | · | · | · | · | § | § | § |
| Delete a charge<br/>`charge.delete` | · | · |  | · | § | § | § |
| Approve or reject a charge ⊗ *switched off*<br/>`charge.approve` | ⊗ | ⊗ | ⊗ | ⊗ | § | § | § |
| View the employee master<br/>`employee.view` | · | · | – | · | § | § | § |
| Add an employee<br/>`employee.create` | · | · | – | · | § | § | § |
| Edit an employee's details and salary<br/>`employee.edit` | · | · | – | · | § | § | § |
| Remove an employee from the register<br/>`employee.delete` | · | · | – | · | § | § | § |
| View attendance and site-wise labour cost<br/>`attendance.view` | · | · | – | · | § | § | § |
| Mark attendance for a day<br/>`attendance.create` | · | · | – | · | § | § | § |
| Correct an attendance record<br/>`attendance.edit` | · | · | – | · | § | § | § |
| Remove an attendance record<br/>`attendance.delete` | · | · | – | · | § | § | § |
| View payslips and the pay ledger<br/>`payroll.view` | · | · |  | · |  |  |  |
| Draft payslips and keep the pay ledger<br/>`payroll.edit` | · | · |  | · |  |  |  |
| Issue or cancel a payslip<br/>`payroll.issue` | · | · |  | · |  |  |  |
| Import the monthly attendance workbook<br/>`payroll.import` | · | · |  | · |  |  |  |
| Delete a pay entry or take an import out<br/>`payroll.delete` | · | · |  | · |  |  |  |
| Assign unassigned labour to a project<br/>`labour.assign` | · | · |  |  |  |  |  |

### Projects

| Permission | Owner | Director | Operation Head | HR | Sales Manager | Purchase Manager | Accountant |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| View projects<br/>`project.view` | · | · | · |  | · | · | · |
| Create a project<br/>`project.create` | · | · | · |  |  |  |  |
| Edit a project<br/>`project.edit` | · | · | · |  |  |  |  |
| Delete a project<br/>`project.delete` | · | · |  |  |  |  |  |
| View a project's profit and loss<br/>`project.pnl` | · | · |  |  |  |  |  |

### Library

| Permission | Owner | Director | Operation Head | HR | Sales Manager | Purchase Manager | Accountant |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| View the specification library<br/>`spec.view` | · | · | · |  | · | · |  |
| Add a specification<br/>`spec.create` | · | · | · |  |  |  |  |
| Edit a specification<br/>`spec.edit` | · | · | · |  |  |  |  |
| Delete a specification<br/>`spec.delete` | · | · |  |  |  |  |  |
| View the product catalogue ⊘ *module hidden*<br/>`product.view` | ⊘ | ⊘ | ⊘ |  | ⊘ | ⊘ |  |
| Add a product ⊘ *module hidden*<br/>`product.create` | ⊘ | ⊘ |  |  |  |  |  |
| Delete a product ⊘ *module hidden*<br/>`product.delete` | ⊘ | ⊘ |  |  |  |  |  |
| View the address book<br/>`address.view` | · | · | · | · | · | · |  |
| Add an address<br/>`address.create` | · | · | · |  | · | · |  |
| Edit an address<br/>`address.edit` | · | · | · |  | · | · |  |
| Delete an address<br/>`address.delete` | · | · |  |  |  |  |  |

### Assistant

| Permission | Owner | Director | Operation Head | HR | Sales Manager | Purchase Manager | Accountant |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Ask the AI assistant, and have it draft documents<br/>`ai.ask` | · | · |  |  |  |  |  |
| Read the AI assistant's call log and cost<br/>`ai.log` | · |  |  |  |  |  |  |

### Administration

| Permission | Owner | Director | Operation Head | HR | Sales Manager | Purchase Manager | Accountant |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Edit company identity and bank details<br/>`settings.edit` | · | · |  |  |  |  |  |
| Set a document number by hand<br/>`docnum.override` | · | · |  |  |  |  |  |
| Create, edit and deactivate users<br/>`admin.users` | § | § |  |  |  |  |  |
| Define what a role means<br/>`admin.roles` | § | § |  |  |  |  |  |
| Read the refused-access log<br/>`admin.access_log` | · | · |  |  |  |  |  |

### Totals

| Permission | Owner | Director | Operation Head | HR | Sales Manager | Purchase Manager | Accountant |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| **Total permissions held** | **95** | **93** | **49** | **20** | **23** | **20** | **15** |

---

## 2. The cells the specification settles

Every cell marked `§` above, with the line it comes from. This list is short, and its shortness is the point.

**CLIENT_CHANGES-2.md B4 — "HR information is restricted from Sales, Purchase and Accounts."**

- Accountant **does not hold** `attendance.create`
- Accountant **does not hold** `attendance.delete`
- Accountant **does not hold** `attendance.edit`
- Accountant **does not hold** `attendance.view`
- Accountant **does not hold** `charge.approve`
- Accountant **does not hold** `charge.create`
- Accountant **does not hold** `charge.delete`
- Accountant **does not hold** `charge.edit`
- Accountant **does not hold** `charge.view`
- Accountant **does not hold** `employee.create`
- Accountant **does not hold** `employee.delete`
- Accountant **does not hold** `employee.edit`
- Accountant **does not hold** `employee.view`
- Purchase Manager **does not hold** `attendance.create`
- Purchase Manager **does not hold** `attendance.delete`
- Purchase Manager **does not hold** `attendance.edit`
- Purchase Manager **does not hold** `attendance.view`
- Purchase Manager **does not hold** `charge.approve`
- Purchase Manager **does not hold** `charge.create`
- Purchase Manager **does not hold** `charge.delete`
- Purchase Manager **does not hold** `charge.edit`
- Purchase Manager **does not hold** `charge.view`
- Purchase Manager **does not hold** `employee.create`
- Purchase Manager **does not hold** `employee.delete`
- Purchase Manager **does not hold** `employee.edit`
- Purchase Manager **does not hold** `employee.view`
- Sales Manager **does not hold** `attendance.create`
- Sales Manager **does not hold** `attendance.delete`
- Sales Manager **does not hold** `attendance.edit`
- Sales Manager **does not hold** `attendance.view`
- Sales Manager **does not hold** `charge.approve`
- Sales Manager **does not hold** `charge.create`
- Sales Manager **does not hold** `charge.delete`
- Sales Manager **does not hold** `charge.edit`
- Sales Manager **does not hold** `charge.view`
- Sales Manager **does not hold** `employee.create`
- Sales Manager **does not hold** `employee.delete`
- Sales Manager **does not hold** `employee.edit`
- Sales Manager **does not hold** `employee.view`

**CLIENT_CHANGES-2.md B3 — the Admin tier "Cannot alter role definitions."**

- Director **does not hold** `admin.roles`

**CLIENT_CHANGES-2.md B3 — the Admin tier may "Create users, deactivate users, assign existing roles."**

- Director holds `admin.users`

**CLIENT_CHANGES-2.md B6 — "Charges: three-step ladder — Director → Operations Head → HR, in sequence."**

- Director holds `charge.approve`
- HR holds `charge.approve`
- Operation Head holds `charge.approve`

**CLIENT_CHANGES-2.md B6 — "RA / Tax Invoice / PO: Operations Head + Director."**

- Director holds `invoice.approve`
- Director holds `purchase.approve`
- Director holds `ra.approve`
- Operation Head holds `invoice.approve`
- Operation Head holds `purchase.approve`
- Operation Head holds `ra.approve`

**CLIENT_CHANGES-2.md B3 — the Owner tier "Defines what a role *means*."**

- Owner holds `admin.roles`
- Owner holds `admin.users`

Everything else in the grid is ours.

---

## 3. Each role, in plain English

Written for somebody who has not read the code, and checked against the grid above every time this file is generated — a claim here that the permissions do not support fails the generator.

### Owner

*95 of 95 permissions.*

**What they can do.** Everything, including the one thing nobody else can do: change what a role means. An Owner ticks and unticks the boxes that define Director, HR, Sales Manager and the rest, which is effectively the power to grant themselves or anybody else any permission in the system.

**What they explicitly cannot do.** Nothing is withheld. There is one thing an Owner is stopped from doing to themselves: if they are the last active Owner, they cannot deactivate their own account or edit the Owner role off it, because that would leave an installation nobody can administer and there is no password-reset e-mail to recover from it.

### Director

*93 of 95 permissions.*

**What they can do.** Everything operational, plus the whole of user administration: create staff accounts, deactivate someone who has left, assign any existing role whose permissions they hold themselves, reset a member of staff's password, and read the refused-access log. They can also edit the company identity and bank details at Settings, and read each project's profit and loss.

**What they explicitly cannot do.** **Change what a role means.** This is the single line between Director and Owner, and it is the point of the split: a Director who could edit role definitions could give themselves any permission in the system, so "cannot alter role definitions" would mean nothing. They also cannot grant anybody the Owner role, or create a new Owner account — that would be the same escalation by another door. **Nor can they touch an Owner's account at all**: not its password, not its roles, not whether it is switched on. Setting an Owner's password is signing in as an Owner, which is the same door again with no role change needed to walk through it. The rule underneath all three is one rule — a permission you do not hold, you cannot confer, and an account holding one you do not hold, you cannot take over.

### Operation Head

*49 of 95 permissions.*

**What they can do.** Run the work. Write and revise schedules, raise measurement sheets and approve them, raise and issue RA bills, cancel them, print everything, raise delivery challans and draft product inquiries, convert those into real purchase orders, and record wages and site expenses against a project.

**What they explicitly cannot do.** Touch the sell chain — no quotations, proforma invoices or tax invoices. Record or edit money received. Administer users or roles. Delete a charge once it is recorded, or change the company identity. See a project's profit and loss — margin is commercially sensitive, and it is Owner and Director only by default.

### HR

*20 of 95 permissions.*

**What they can do.** **The employee master** — add somebody to the register, record their designation, site, joining date and monthly salary, change it, and remove a record entered by mistake. **And attendance** (C5): mark who was on which site each day, record overtime, and read the site-wise labour cost that comes out of it. Also the wages and site-expense ledger, and the address book.

**What they explicitly cannot do.** Everything else. HR sees no schedule, no bill, no quotation, no purchase order and no money received. This is still the narrowest role in the system and deliberately so. ⚠ Read what the employee master **is**: CLIENT_CHANGES-2.md C4 is *"employee details and salary"* and that is the whole of it — the master itself holds no attendance, no overtime and no wage calculation; those are C5's, in their own module. HR's right to *edit* a salary is still an untagged line the client stated and nobody has priced. ⚠ Attendance is a **labour cost tracker, not payroll**: no PF, no ESIC, no professional tax, no minimum-wage check and no payslip. Its wages feed the project profit and loss (C6, 8 October 2026) as the site-labour row — which HR does not see, because HR holds neither the project page nor `project.pnl`.

### Sales Manager

*23 of 95 permissions.*

**What they can do.** The whole sell chain: write quotations, raise proforma invoices, raise tax invoices, and keep the client register and the address book up to date. They can also write and print schedules, and read and print RA bills and measurement sheets.

**What they explicitly cannot do.** **See the wages ledger** — this is B4's one stated restriction, applied literally. They cannot raise or issue an RA bill (reading and printing only), record money received, touch the buy side at all, or administer users. They read a project page but not its profit and loss.

### Purchase Manager

*20 of 95 permissions.*

**What they can do.** The whole buy side: raise purchase orders and update their status, write product inquiries, and raise and print delivery challans. They can read schedules and the specification library, and keep the address book current. (They hold `product.view` too, but the catalogue is hidden — see the `⊘` mark.)

**What they explicitly cannot do.** **See the wages ledger** — B4's stated restriction again. They cannot touch the sell chain, RA bills or money received, delete a delivery challan once raised, or administer users. They read a project page but not its profit and loss.

### Accountant

*15 of 95 permissions.*

**What they can do.** Money in. Record, edit and delete receipts against RA bills, and read the client register. They can read — and print — RA bills and the measurement sheets those bills were built from, and read tax invoices, proforma invoices, purchase orders, schedules and projects.

**What they explicitly cannot do.** **See the wages ledger** — B4's stated restriction, and the one most likely to be questioned, because an accountant booking wages is ordinary. It is withheld because the specification says Accounts is on the far side of the HR wall; if the client wants it, it is a checkbox and not a deployment. They also cannot create or edit any document — no quotation, no invoice, no bill, no purchase order — and cannot administer users. They read a project page but not its profit and loss; granting `project.pnl` is a checkbox, and its labour row would still be withheld from them by the same HR wall.

---

## 4. Five things the grid does not show

**1. A user may hold several roles, and gets the union.** CLIENT_CHANGES-2.md B4: *"One user may hold several roles — the client explicitly wants Sales and Purchase linkable."* So somebody who is both Sales Manager and Purchase Manager can do everything in both columns. Read the grid as *what each role adds*, never as *what a person is limited to*.

**2. Withholding a permission does not withhold the information.** The HR wall is now drawn at three surfaces — the wages ledger, the **employee master** (CLIENT_CHANGES-2.md C4) and **attendance** (C5, 29 August 2026) — and the last two are the ones that carry salary and what a day of it cost. A Sales Manager who can open neither can still read a project page, and B4's restriction is about pay, not about projects. What the wall does **not** do is hide a person's existence: their name is on a delivery challan, a site note or a project page like anybody else's, and nothing here changes that.

**3. Permissions are per page, not per record.** The gate answers *"may this user issue RA bills"*. It cannot answer *"may this user issue **this** RA bill"*. Nothing here restricts anybody to their own projects, their own clients or their own documents. This is ABOUT.md §7 gap 24, and it is the load-bearing part of the approvals work (B6): *"a user cannot approve a record they created"* is a per-record question and cannot be expressed in this grid at all.

**4. A page that accepts both reading and writing is classified once.** The registry maps an endpoint to one permission, and most pages answer both GET and POST on one endpoint. Usually that is right and is stricter than splitting them. One route needed a separate guard for its write path — `/projects/view/<id>`, where attaching a schedule to a project is a change made through a page that is otherwise a read. ABOUT.md §7 gap 24b.

**5. One permission opens part of a page, not a page.** `project.pnl` (CC-2 C6, 8 October 2026) decides whether the Profit & Loss panel renders on a project's page and whether the *Cost not tagged to any project* line renders under the projects register. Both pages are `project.view`'s, which Sales Manager, Purchase Manager and Accountant hold; margin is commercially sensitive, so the panel is Owner and Director by default and the page is otherwise unchanged. **The panel's site-labour row also needs `attendance.view`** — the HR wall again — so a role granted `project.pnl` without it is told that row is withheld.

---

## 5. Appendix — which pages each permission opens

Read off the live route registry, so it cannot drift from what the application actually enforces.

| Permission | Opens |
|---|---|
| `dashboard.view` | `dashboard.index` |
| `extractor.view` | `extractor.index` |
| `boq.view` | `boq.list_boqs`, `boq.view_boq` |
| `boq.create` | `boq.create_boq`, `boq.edit_boq`, `boq.fill_hsn`, `boqimport.form`, `boqimport.preview`, `boqimport.upload` |
| `boq.delete` | `boq.delete_boq` |
| `boq.print` | `boq.print_boq`, `boq.set_print_orientation` |
| `measurement.view` | `measurement.list_ms`, `measurement.view_ms` |
| `measurement.create` | `docimport.apply_measurement`, `docimport.preview_measurement`, `docimport.upload_measurement`, `measurement.create_ms` |
| `measurement.edit` | `measurement.edit_ms` |
| `measurement.delete` | `measurement.delete_ms` |
| `measurement.print` | `measurement.print_ms` |
| `measurement.approve` | `approval.approve_measurement`, `approval.reject_measurement` |
| `ra.view` | `merged_ra.list_merged`, `merged_ra.view_merged`, `ra.list_ras`, `ra.view_ra` |
| `ra.create` | `docimport.apply_ra`, `docimport.preview_ra`, `docimport.upload_ra`, `merged_ra.create_merged`, `ra.create_ra`, `raboth.create_both` |
| `ra.edit` | `ra.edit_ra`, `ra.fill_hsn`, `ra.refresh_balance` |
| `ra.delete` | `ra.delete_ra` |
| `ra.issue` | `ra.issue_ra` |
| `ra.cancel` | `merged_ra.cancel_merged`, `ra.cancel_ra` |
| `ra.print` | `merged_ra.print_merged`, `ra.print_ra` |
| `ra.approve` | `approval.approve_merged_ra`, `approval.approve_ra`, `approval.reject_merged_ra`, `approval.reject_ra` |
| `receipt.view` | `attachment.download_receipt`, `attachment.view_receipt`, `receipt.list_receipts`, `receipt.statement` |
| `receipt.create` | `receipt.new_receipt` |
| `receipt.edit` | `receipt.edit_receipt` |
| `receipt.delete` | `attachment.delete_receipt`, `receipt.delete_receipt` |
| `client.view` | `client.list_clients` |
| `client.edit` | `client.edit_party` |
| `quotation.view` | `quotation.list_quotations`, `quotation.view_quotation` |
| `quotation.create` | `docimport.apply_quotation`, `docimport.preview_quotation`, `docimport.upload_quotation`, `quotation.create_quotation`, `quotation.edit_quotation` |
| `quotation.edit` | `quotation.set_print_orientation`, `quotation.update_quotation` |
| `quotation.delete` | `quotation.delete_quotation` |
| `proforma.view` | `proforma.list_proformas`, `proforma.view_proforma` |
| `proforma.create` | `docimport.apply_proforma`, `docimport.preview_proforma`, `docimport.upload_proforma`, `proforma.create_proforma`, `proforma.create_standalone`, `proforma.edit_proforma`, `proforma.fill_hsn`, `proforma.from_boq`, `proforma.pictures` |
| `proforma.delete` | `proforma.delete_proforma` |
| `invoice.view` | `invoice.list_invoices`, `invoice.view_invoice`, `tilist.list_all` |
| `invoice.create` | `invoice.create_invoice`, `invoice.fill_hsn`, `invoice.from_boq` |
| `invoice.cancel` | `invoice.cancel_invoice` |
| `invoice.approve` | `approval.approve_invoice`, `approval.reject_invoice` |
| `invoice.edit_issued` | `invoice.edit_invoice`, `merged_ra.edit_text`, `ra.edit_text` |
| `purchase.view` | `purchase.list_purchases`, `purchase.view_purchase`, `workorder.list_wos`, `workorder.print_wo`, `workorder.view_wo` |
| `purchase.create` | `docimport.apply_purchase`, `docimport.preview_purchase`, `docimport.upload_purchase`, `purchase.create_purchase`, `purchase.edit_purchase_rates`, `purchase.from_boq`, `purchase.from_draft`, `purchase.pictures`, `workorder.create_wo`, `workorder.edit_wo`, `workorder.import_preview`, `workorder.import_wo` |
| `purchase.edit` | `purchase.update_purchase`, `workorder.cancel_wo`, `workorder.issue_wo` |
| `purchase.delete` | `purchase.delete_purchase`, `workorder.delete_wo` |
| `purchase.approve` | `approval.approve_purchase`, `approval.reject_purchase` |
| `po.view` | `po_draft.list_pos`, `po_draft.view_po` |
| `po.create` | `docimport.apply_dpo`, `docimport.preview_dpo`, `docimport.upload_dpo`, `po_draft.create_po` |
| `po.edit` | `po_draft.edit_po`, `po_draft.pictures` |
| `po.delete` | `po_draft.delete_po` |
| `po.print` | `po_draft.print_po` |
| `dc.view` | `challan.list_dcs`, `challan.view_dc` |
| `dc.create` | `challan.create_dc`, `docimport.apply_challan`, `docimport.preview_challan`, `docimport.upload_challan` |
| `dc.edit` | `challan.edit_dc` |
| `dc.delete` | `challan.delete_dc` |
| `dc.print` | `challan.print_dc` |
| `charge.view` | `attachment.download_charge`, `attachment.view_charge`, `charge.list_charges` |
| `charge.create` | `charge.new_charge` |
| `charge.edit` | `charge.edit_charge` |
| `charge.delete` | `attachment.delete_charge`, `charge.delete_charge` |
| `charge.approve` | `approval.approve_charge`, `approval.reject_charge` |
| `employee.view` | `employee.list_employees`, `employee.view_employee` |
| `employee.create` | `docimport.apply_employee`, `docimport.preview_employee`, `docimport.upload_employee`, `employee.new_employee` |
| `employee.edit` | `employee.edit_employee` |
| `employee.delete` | `employee.delete_employee` |
| `attendance.view` | `attendance.list_attendance`, `attendance.search_attendance` |
| `attendance.create` | `attendance.mark_attendance` |
| `attendance.edit` | `attendance.edit_attendance` |
| `attendance.delete` | `attendance.delete_attendance` |
| `payroll.view` | `payroll.list_entries`, `payroll.payroll_register`, `payroll.print_month`, `payroll.print_selected`, `payroll.print_slip`, `payroll.view_slip` |
| `payroll.edit` | `payroll.add_entry`, `payroll.create_selected`, `payroll.edit_entry`, `payroll.generate`, `payroll.refresh_slip`, `payroll.save_extras` |
| `payroll.issue` | `payroll.cancel_slip`, `payroll.issue_selected`, `payroll.issue_slip` |
| `payroll.import` | `payimport.commit_import`, `payimport.preview`, `payimport.upload` |
| `payroll.delete` | `payimport.delete_import`, `payroll.delete_entry`, `payroll.delete_slip` |
| `labour.assign` | `attendance.assign_labour`, `attendance.assign_projects`, `attendance.unassigned_labour` |
| `project.view` | `project.list_projects`, `projectview.view_project` |
| `project.create` | `project.create_project` |
| `project.edit` | `project.edit_project` |
| `project.delete` | `project.delete_project` |
| `project.pnl` | part of `projectview.view_project`, `project.list_projects`, `dashboard.index` — a panel, no page of its own (`auth.PANEL_PERMISSIONS`) |
| `spec.view` | `spec.list_specs`, `spec.view_spec` |
| `spec.create` | `docimport.apply_spec`, `docimport.preview_spec`, `docimport.upload_spec`, `spec.add_spec` |
| `spec.edit` | `spec.edit_spec`, `spec.picture` |
| `spec.delete` | `spec.delete_spec` |
| `product.view` | `product.list_products`, `product.view_product` |
| `product.create` | `product.add_product` |
| `product.delete` | `product.delete_product` |
| `address.view` | `address.list_addresses`, `address.view_address` |
| `address.create` | `address.add_address`, `address.gst_captcha_add`, `address.gst_lookup_add`, `docimport.apply_address`, `docimport.preview_address`, `docimport.upload_address` |
| `address.edit` | `address.edit_address`, `address.gst_captcha_edit`, `address.gst_lookup_edit` |
| `address.delete` | `address.archive_address`, `address.delete_address`, `address.merge_address`, `address.unarchive_address` |
| `ai.ask` | `ask.ask_page`, `ask.open_draft` |
| `ai.log` | `ask.usage_log` |
| `settings.edit` | `settings.edit_settings` |
| `docnum.override` | part of `invoice.create_invoice`, `invoice.from_boq`, `proforma.create_proforma`, `proforma.from_boq`, `proforma.create_standalone`, `proforma.edit_proforma`, `ra.create_ra`, `receipt.new_receipt`, `measurement.create_ms`, `workorder.create_wo`, `po_draft.create_po`, `purchase.create_purchase`, `purchase.from_boq`, `purchase.from_draft`, `purchase.edit_purchase_rates`, `challan.create_dc`, `quotation.create_quotation`, `quotation.edit_quotation`, `boq.create_boq`, `boq.edit_boq`, `merged_ra.create_merged`, `po_draft.edit_po`, `challan.edit_dc`, `ra.edit_ra`, `receipt.edit_receipt`, `workorder.edit_wo`, `measurement.edit_ms` — a panel, no page of its own (`auth.PANEL_PERMISSIONS`) |
| `admin.users` | `auth.activate_user`, `auth.create_user`, `auth.deactivate_user`, `auth.edit_staff_access`, `auth.edit_user`, `auth.list_users`, `auth.staff_access` |
| `admin.roles` | `auth.create_role`, `auth.edit_role`, `auth.list_roles` |
| `admin.access_log` | `auth.access_log` |

Two endpoint classes carry no permission at all:

- **Reachable with no account at all:** `auth.login`, `auth.setup`, `static`. `auth.setup` is public only while no user exists and refuses — GET and POST both — the moment one does.
- **Any signed-in user, no permission needed:** `auth.account`, `auth.logout`.

**Hidden modules — `auth.HIDDEN_BLUEPRINTS = ['product']`.** These endpoints are classified as shown above and are **refused to everybody, an Owner included**, until the module is switched back on: `product.add_product`, `product.delete_product`, `product.list_products`, `product.view_product`. The permissions that gate them (`⊘` in the grid) are held exactly as they were and grant nothing while the module is hidden.

**The approval ladder is switched off — `approval.LADDER_ON = False`** (12 September 2026, for a trial period; CLIENT_CHANGES.md §0, twenty-eighth block). These endpoints are classified as shown above and are **refused to everybody, an Owner included**, until the ladder is switched back on: `approval.approve_charge`, `approval.approve_invoice`, `approval.approve_measurement`, `approval.approve_merged_ra`, `approval.approve_purchase`, `approval.approve_ra`, `approval.reject_charge`, `approval.reject_invoice`, `approval.reject_measurement`, `approval.reject_merged_ra`, `approval.reject_purchase`, `approval.reject_ra`. The permissions that gate them (`⊗` in the grid) are held exactly as they were and grant nothing while the ladder is off. There is deliberately no `/settings` control for it.

**Anything not in the registry is refused to everybody, including an Owner.** That is the design: a page added later is unreachable until somebody classifies it, rather than being open until somebody notices.

