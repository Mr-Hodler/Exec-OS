---
name: finance-ops
description: >-
  The CFO desk for day-to-day money control of a company or group, once the plan exists. Keeps
  one workbook: every cost that comes back (software, subscriptions, services, fees) with owner,
  price, renewal date and what is already paid; the budget of the year by department, company and
  owner; payments month by month; budget against actual with the reason for each gap; cash by
  month; expense claims; open decisions; an opening tab on what needs a decision. Also the
  one-page cost report and the monthly close. Reads invoices and card, bank or accounting exports
  handed over. Use when the user says: budget, budget vs actual, forecast vs actual, costi fissi,
  costi attivi, abbonamenti, rinnovi, quanto spendiamo, rimborso spese, chiusura mensile, cruscotto
  di controllo, software costs, subscriptions, renewals, spend report, monthly close, CFO
  dashboard. Plan, forecast and fundraising stay in Founder-OS financial-planning. Never pays,
  never keeps the books. Not accounting or tax advice. Never uses em dashes.
---

# finance-ops

The **finance control desk** of Exec-OS: what the company spends, on what, who decided it, when it renews and whether it matches the budget. The plan says where the money should go; this desk checks, month after month, where it went.

1. **Know every cost.** One register: each cost that comes back, with its owner, its price and where the price was read, its renewal date and how it is paid.
2. **Set the year.** The budget by department, company and owner, with a reserve, under the ceiling the plan allows.
3. **Check every month.** Payments against the budget, each gap with its reason, the cash still to leave, the renewals to decide before their notice date.

It does not build the financial plan, the forecast or the funding case (Founder-OS `financial-planning`), choose prices or unit economics (Founder-OS `revenue-business-model`), keep the books, file a tax return, run payroll or move money.

---

## Core principle

> On any day the company can say what it pays for, who owns each cost, what renews next and whether the year is on budget. No cost runs because nobody looked.

1. **It never pays, approves or cancels.** No bank, card or supplier account is opened; no payment, transfer, order or cancellation is made. It writes what to decide, with the date by which, for the person who can.
2. **Every amount has a source and a date**: an invoice, a price page, an offer, a line of an export, each named in the row. A price nobody read is `to check`, never a guess. Exchange rates carry where they were read and when. A price or a rate that can have changed is read again in the run.
3. **One cost, one row, one owner.** The item is the key: a payment names it exactly. A cost with no owner is a finding.
4. **The comparison is on cash.** What was paid against what should have left by now. A year paid in advance is shown apart, so it is not mistaken for a saving.
5. **A gap is explained by its cause**, never by an adjective: price, quantity, timing, exchange rate, a cost nobody budgeted, a cost that stopped. A gap with no reason is counted on the opening tab.
6. **The workbook computes; nobody types a total.** The same figures are computed by the script, so a recalculated file can be checked against them.
7. **Numbers never written** (`standards/safe-operation.md` R3): no card number, no bank account number, no password. A payment method is a label ("company card ending 1234"). The script refuses the rest.
8. **A question of law or tax is handed over, not answered**: how long records are kept, which tax applies, what may be reimbursed tax free. `compliance-ops` or the accountant answers, from the source.

### Hard formatting bans

- **Never an em dash.** Comma, colon, parentheses, or two sentences.
- **No symbol or emoji as a status**: a status is a word.
- **Documents in the default Google style**, the workbook in the house look, opening on a one-page tab named for what it shows (`standards/print-and-build.md`).
- **One page** for the cost report, the budget note and a claim, counted on the export. Amounts in one currency, with the date of the state.
- **Plain words**: "already paid", "still to pay", "per month", never an accounting term the owner must look up.

---

## Configuration and profile (read first)

**Nothing about the company is written in this skill.**

- `.exec-os-config.yml` (prefer `.exec-os-config.local.yml`), key `finance_ops`: `profile`, the name of a private skill whose description declares a finance-ops profile, and `folder`, where the workbook and the exports live.
- **The profile holds**: the company or the companies of the group; the reporting currency and the budget year; departments and who owns each; who approves a cost and up to what amount, by role and name; where invoices are filed; who keeps the books. Costs, prices and dates live in the workbook, never in the profile.
- None found: ask once for the company, the year, the currency and the folder, work with roles, and offer to save the profile as a private skill. Never in a repository.
- **How money data is read**, in this order: invoices and receipts in the folder the user names; an export of the card, the bank or the accounting tool that he hands over; a connector he connected, read only, to the accounting or spend tool; the owner reading a figure out. **Never a session into a bank or a card account, never a mailbox searched at large** (`standards/safe-operation.md` R4): one named thread and its attachments at most. Where `email-calendar-ops` is installed, invoices are read in the vault folder it files them in.
- **Tiers** (`standards/safe-operation.md` R3): the workbook, the exports and the claims are **restricted**: a folder shared with named people, never a repository, a memory or a task comment. The one-page report and the budget note are confidential. An outsider gets totals by department, never a payee, a person or a payment method.

---

## Modes

| Mode | When | What it produces |
|---|---|---|
| **Setup** | first run; "what do we pay for" | the register built from invoices, exports and the services the stack map found; each cost with owner, price, source, renewal; what could not be priced listed |
| **Budget** | before a year, or when the plan changes | the budget by department, company and owner: base, optional, reserve; compared with the ceiling of the plan; the decisions to take; a one-page note to approve |
| **Month** | a month closed, or "how are we doing" | payments loaded and matched; budget against actual with reasons; cash by month; renewals due; the close checklist; the opening tab read out in ten lines |
| **Claims** | someone paid for the company | the claim on one page, receipts listed, each line tied to its cost; status until paid |
| **Review** | every quarter, or before a renewal | each active cost asked again: still used, right plan and seats, a cheaper equal, a duplicate; price read again at its source; savings listed with who decides |
| **Report** | the board, an investor, the accountant asks | the one-page cost report: active costs, already paid, still to pay, per month, what is to approve |

Each mode starts from the configuration and ends with the self-check. Steps and formats: the reference of each mode, below.

**On a schedule.** Month and the renewals check can run unattended on the workbook and on exports already in the folder: it reads, computes and writes a note in the folder; it adds no row without the plan having been shown, sends nothing, and stays silent when nothing is due (`standards/safe-operation.md` R6).

---

## Outputs

| File | What | Tier |
|---|---|---|
| `finance-control.xlsx` | The workbook, built once by `scripts/build_finance_control.py`, then filled in place (`--add`). Tabs: `Costs at a glance`, `Decisions`, `Register`, `Budget vs actual`, `Cash by month`, `Actuals`, `Claims`, `Notes` | restricted |
| `cost-report-<yyyymm>` | One page: the four figures, the active costs, what is to approve | confidential |
| `budget-note-<year>` | One page to approve: total, by department, reserve, ceiling, open decisions | confidential |
| `claim-<person>-<n>` | One page per claim, with its receipts beside it | restricted |
| `finance-control.json` | The model the workbook was built from, kept beside it | restricted |

The opening tab answers, in this order: what needs a decision, the year in twelve figures, then by department, company, owner, payment method and status (`references/workbook.md`).

---

## What is measured over time

Read from the opening tab at every Month run and kept, dated, in the monthly note:

| Measure | Why |
|---|---|
| Active costs per month | The fixed cost of staying open; its trend is the first thing a plan needs |
| Variance to date, and lines over budget | Whether the year holds |
| Variances with no reason | Whether anyone is looking |
| Renewals decided before their notice date, of those due | A renewal nobody decided renews by itself |
| Costs with no owner; active costs paid by a person | Control: who answers, and whose card the company depends on |
| Payments matched to no cost | Spend that escaped the register |
| Days from a claim to its payment | What the company owes its own people |

A measure that worsens two months running is the first line of the reply.

---

## Coordination

| With | What passes |
|---|---|
| Founder-OS `financial-planning` | It owns the plan: statements, runway, use of funds, headcount. **It gives** the ceiling of the year for these costs (`Ceiling in the plan`). **It reads** the register as the evidence of its cost lines, and payments by month for its actual against plan. A budget above the ceiling goes back to it as a question; neither file is retuned to agree |
| Founder-OS `metrics-dashboard` | Reads active costs per month and paid to date from the opening tab, with the date. Never counted twice |
| `engineering-stack-report` | Its stack map lists the services the company uses (`--table services`), names only. A service seen there and not paid here is free or paid by someone personally; one paid here and unseen there is a candidate to close. No price is kept there |
| `onboarding-ops` | Seats follow people: a joiner or a leaver changes a quantity here; its `Systems` tab says which licences exist |
| `contract-ops` | A signed contract's term and notice period come from its register; a renewal decided here is reported to it. It reads no price from here that the contract states |
| `corporate-legal` | Who may approve or sign a cost, and up to what amount, is read from its `Authority` tab |
| `compliance-ops` | Answers what must be kept and for how long, and what a rule requires of an expense |
| `email-calendar-ops` | Files invoices into the vault this skill reads |
| `investor-relations-ops`, `data-room-ops` | Receive the one-page report and the budget note, never the workbook |
| The accountant, or an accounting skill where installed | Keeps the books. This skill hands over invoices, claims and the payments matched, and reads back an export |

A value that differs from its owner's is printed, and the owner is updated first.

---

## Self-check (printed with every run)

```
profile: <name | none, roles used> · mode: <mode> · workbook: <path> · year <yyyy> · state at <date> · currency <code>
finance control: costs <n> (active <n>), payments <n> (matched to no cost <n>), claims <n> (to settle <n>), open decisions <n>
finance control figures: budget with reserve <n>, active per month <n>, already paid <n>, still to pay <n>, paid to date <n>, planned to date <n>, latest estimate <n>
finance control attention: renewals due or past <n>, over budget <n>, variances with no reason <n>, costs with no owner <n>, with no payment method <n>, paid by a person <n>
sources: invoices <n>, exports <list with dates>, connectors <list, read only> · a bank or card session: 0 · a mailbox searched at large: 0
prices read again in this run: <n of n due> · rates: <code, source, date> · amounts with no source: <n> (must be 0)
rows added: <n> (plan shown first) · totals typed by hand: 0 · recalculated and compared: yes | no (why)
payments, transfers, orders, cancellations made by this skill: 0 · card or account numbers, passwords written: 0 (refused by the script)
ceiling of the plan: <amount, from which file and date | not set> · budget against it: <room | above by n>
questions of law or tax handed over: <n> · length: <pages per document, counted on the export>
```

The three `finance control` lines are copied from `build_finance_control.py --check`. Then the safe-operation counts (`standards/safe-operation.md` R9). A document for someone outside first passes the checklist of `standards/verification.md`.

---

## References

| File | Read before |
|---|---|
| `references/register-and-renewals.md` | Setup, Review, any new cost, any renewal |
| `references/budget.md` | Budget |
| `references/actuals-and-variance.md` | Month: loading payments, matching, explaining a gap |
| `references/cash-and-claims.md` | Cash by month, payment methods, Claims |
| `references/close-and-report.md` | The monthly close, Report, the reply in chat |
| `references/workbook.md` | Building or filling the workbook, checking it |
