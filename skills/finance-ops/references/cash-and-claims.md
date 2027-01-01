# Cash by month, payment methods and expense claims

**Read this before** reading the `Cash by month` tab, looking at how costs are paid, or the Claims mode.

## 1. Cash by month

The tab shows, for each month of the year, what is planned to leave and what left.

- **Planned**: a monthly price in twelfths; a yearly or one-off price in its pay month (the month of `Renews on`, January where none is given). What was paid in advance is already taken off.
- **Paid**: every payment of that month, matched or not.
- Read it for three things: the heavy months (several yearly renewals falling together), the months already behind or ahead, and the running totals at the date of the state.
- **Four figures say the year**, and the one-page report opens on them: the cost of the year of what is active, what was already paid in advance, what is still to pay, and the real amount per month (still to pay, spread over the twelve months).
- A heavy month is said one month before, with its rows: the owner may move a renewal, or simply know.

This is the cash of recurring costs, not the cash of the company: receipts from customers, salaries, tax and funding are in the plan of Founder-OS `financial-planning`, which reads this tab as one of its lines.

## 2. How costs are paid

The opening tab cuts costs by payment method. Look for:

| Sign | Why it matters | What to propose |
|---|---|---|
| Active costs with no payment method | Nobody knows which card a renewal will hit | Ask the owner of the row |
| Active costs paid by a person | The service stops when that person's card does, and the company owes them every month | Move the cost to a company means of payment; until then, a claim per period |
| Most costs on one card | One expired or blocked card stops everything at once | A second means for the critical rows; the expiry month of the card noted as a decision with a date |
| A cost paid twice, from two means | A duplicate | One line for the owner |

**A payment method is a label**: "company card ending 1234", "invoice", "direct debit". Never the number, the expiry date or the holder's account: the script refuses numbers.

## 3. Expense claims

A claim is what the company owes a person who paid for it.

**One claim, one page**, plus its receipts beside it:

1. Who, for which period, and the total in the reporting currency.
2. The lines: date, what, amount, currency, the cost of the register it belongs to where there is one, the receipt by file name.
3. What the total covers in time: the part that belongs to this year and the part paid in advance for the next, where a yearly price crosses the year.
4. Who approves, by role, and how it is to be paid.

Rules:

- **Every line has a receipt**, named by its file. A line without one is listed apart as "no receipt", for the approver to decide.
- **A line that is a recurring cost names its item**: the register row then says `Paid by` that person until the cost is moved to the company.
- **Statuses**: `Draft`, `Submitted`, `Approved`, `Paid`, `Refused`. The dates are kept: the days from submitted to paid are measured.
- **A claim once paid enters `Actuals`** as payments on the dates the person paid, with the claim as source: so the cost shows in the right month, and is not counted again when the reimbursement leaves the bank.
- **Business lines only.** What is private is not listed, and a receipt that mixes both is split by the person.
- **Whether a line may be reimbursed, and how it is taxed, is not decided here**: the company's own rule is read where it is written, and a question of law goes to `compliance-ops` or the accountant.
- A superseded claim is kept in the folder's archive, marked, never deleted.

## 4. People data

A claim holds a name, dates and amounts: business data only (`standards/safe-operation.md` R8). No private address, no personal account number, no reason for a journey beyond its business purpose. Claims are restricted tier: the person, the approver and whoever pays.

## Checks for this file

- [ ] Heavy months named a month ahead, with their rows.
- [ ] Every active cost with a payment method; costs paid by a person listed with a proposal.
- [ ] Each claim one page, every line with a receipt or listed as without.
- [ ] A paid claim entered in `Actuals` on the dates paid, once.
- [ ] No card number, account number or private detail in a claim or a row.
