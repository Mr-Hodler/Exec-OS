# The monthly close, the one-page report and the reply

**Read this before** closing a month, writing the cost report, or answering "how are we doing". Sized for a company with no finance team.

## 1. The monthly close, in order

| Step | Done when |
|---|---|
| 1. Collect | Every invoice and receipt of the month is in the folder; what is missing is listed by supplier |
| 2. Load | The card and bank exports of the month are read; payments added, none twice (`references/actuals-and-variance.md`) |
| 3. Match | Each payment names its cost, or is explained; new costs added to the register |
| 4. Claims | Claims of the month written, submitted or paid; paid ones entered |
| 5. Correct | Prices, seats and renewal dates that changed are corrected on their rows, with source and date |
| 6. Explain | Every line off budget has a reason that names its cause |
| 7. Look ahead | Renewals due in the warning period listed with the date to decide by; heavy months named |
| 8. Hand over | Invoices, claims and the matched payments go to whoever keeps the books, in the form they ask for |
| 9. Check | `build_finance_control.py --check` on the model; the workbook recalculated and compared where an office suite is there |
| 10. Note | The monthly note written, dated, and kept in the folder; measures copied into it |

A step not done is written in the note as not done, with why. The date on `Notes` is fixed to the last day of the month for the close, then set back to today.

## 2. The monthly note

Half a page, kept as `finance-note-<yyyymm>`:

- The state in one sentence: on budget, over or under, by how much.
- The measures of `SKILL.md`, "What is measured over time", with last month's value beside each.
- What changed: costs added, stopped, repriced.
- Decisions taken, and those still open with their dates.
- What was not done.

## 3. The one-page cost report

For the owner, the board, an investor or the accountant. In this order:

1. **Four figures, in a row**: the cost of the year of what is active · what was already paid in advance · what is still to pay this year · the real amount per month. One line under each saying what it means.
2. **The active costs**, as one table: item, supplier, paid until, paid in advance, cost of the year, still to pay, per month. Yearly prices first, then monthly ones, each with its subtotal, then the total. Free plans in one line, so nobody asks whether they were forgotten.
3. **How to read it**, three sentences: what is already paid costs nothing more this year; what the monthly amount is made of; any price to verify.
4. **To approve**: what is not yet active, by department, with the reserve and the total. Marked as not running costs.
5. **Source line**: the workbook, its date, where the paid amounts were read. The currency, and whether tax is in.

`build_finance_control.py --summary` prints the figures; the table is read from the register. **A report for someone outside carries no payee of a private payment, no person's name beside an amount and no payment method**; the internal one may.

Rendered and looked at before it leaves: one page, default document style, figures right-aligned, no colour beyond what the standard allows (`standards/print-and-build.md`). It is drafted; the owner sends it.

## 4. The reply in chat

Ten lines at most, in this order:

1. The state, with the date: on budget or not, and by how much.
2. What needs a decision, each with its date and who decides: renewals first, then lines over budget, then anything that escaped the register.
3. What was corrected in this run.
4. What could not be read, and what would make it readable: which export, from whom.
5. The next date that matters.

Numbers always, adjectives never. A measure that worsened two months running is the first line. Files are named by what they are, with where they were saved. No internal code, no tab letter, no formula.

## 5. When something expected is missing

| Missing | Then |
|---|---|
| No invoices folder | Work from the exports; every price is `to check` until an invoice is seen |
| No export | The owner reads the payments out, or the month is not closed: said so |
| No plan, so no ceiling | The budget stands alone; the note says no ceiling was set |
| No office suite to recalculate | The figures of `--check` are reported, and "not recalculated" is said |
| A cost in a currency with no rate | Counted on the opening tab; the rate is read at a named source in the run |

## Checks for this file

- [ ] The ten steps each done or written as not done.
- [ ] The note dated, with the measures and last month's values.
- [ ] The report one page, four figures first, sources named; nothing private in a copy for outside.
- [ ] The reply ten lines at most, decisions with dates and owners.
- [ ] Nothing sent: drafts only.
