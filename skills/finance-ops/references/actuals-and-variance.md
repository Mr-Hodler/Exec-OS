# Payments and budget against actual

**Read this before** the Month mode: loading payments, matching them to costs, explaining a gap. The payments are the `Actuals` tab; the comparison is `Budget vs actual`.

## 1. Loading payments

- **Sources, in this order**: the export of the company card, of the bank account, of the accounting or spend tool; invoices marked paid; a claim once paid. The file and its period go in `Read from`.
- **Only the payment columns of an export are read**: date, payee, amount, currency, the label of the means of payment. Account numbers and balances are not copied. An export of a personal account is not opened: the person files a claim.
- **One row per payment, as paid**: the amount that left, tax included, in its currency. A refund is a negative row.
- **The same payment from two sources is one row**: compare date, amount and payee first.

## 2. Matching

- Each payment names the `Item` of its cost exactly, or none.
- `Matched`: it names a cost of the register. `Unmatched`: it names none. `Unknown item`: it names one that is not there, usually a typing difference: correct it.
- **An unmatched payment that comes back is a missing row**: add the cost to the register, then name it. One that will not come back stays unmatched with a note saying what it was.
- Payments matched to no cost are counted on the opening tab. The aim is none left unexplained, not none at all.

## 3. How the comparison is computed

On cash, item by item:

| Column | Meaning |
|---|---|
| To pay this year | What the budget says will leave this year for the item, less what was paid in advance |
| Planned to date | A monthly price: the months elapsed, in twelfths. A yearly or one-off price: all of it from its pay month on, nothing before |
| Paid to date | The payments of the year that name the item |
| Variance | Paid less planned. Above zero: more left than planned |
| Check | `Over` or `Under` only when the gap passes **both** thresholds, a share and an amount, so small lines do not raise noise. Else `On budget` |
| Latest estimate | Paid to date, plus what is still planned for the rest of the year |

Months elapsed follow the date on `Notes`: compare at month end, on a closed month, or the current month counts as elapsed before its payments arrive.

## 4. Explaining a gap

Every `Over` and every `Under` gets one reason, written in `Variance reason` on the register row, starting with its cause:

| Cause | Looks like | What follows |
|---|---|---|
| **Price** | The supplier changed the price, or a discount ended | Correct the row with the new price and source; the budget moves, and the note says by how much |
| **Quantity** | Seats added or removed, more use than expected | Correct the quantity; ask who added the seats |
| **Timing** | Paid earlier or later than planned, a yearly price in another month | Correct `Renews on`; the year is unchanged |
| **Rate** | The exchange rate moved | Update the rate on `Notes` with its source and date |
| **Not budgeted** | A cost nobody listed | Add the row; raise it as a decision if nobody approved it |
| **Stopped or not started** | Cancelled, or planned and not yet bought | Set the status; the saving is real only once the row says so |
| **Error** | Charged twice, charged after cancelling | One line for the owner to claim it back; nothing is disputed by this skill |

"Higher than planned" is not a reason. One that repeats three months is a wrong budget: correct the row.

## 5. The latest estimate and the plan

- The latest estimate of cash for the year: paid, plus what is still planned, plus payments matched to no cost.
- Where it differs from the budget by more than the variance share, say it first in the reply, with the two or three rows that explain most of it.
- **What goes back to the plan**: the active costs per month and the latest estimate, with the date, for Founder-OS `financial-planning` to compare with its own lines. A change of a driver there is its decision.

## 6. What this comparison is not

It is not the accounts. A cost paid in December for next year is cash this year and next year's expense for the accountant; here it is `Already paid for this year` of the next workbook. Where the accounting view is needed, the accountant's export is read beside this one and the difference explained, never forced to zero.

## Checks for this file

- [ ] Every payment with its source file and period; no account number, no balance copied.
- [ ] No payment twice; refunds negative.
- [ ] Unmatched payments each explained, or turned into a row of the register.
- [ ] Every `Over` and `Under` with a reason that names its cause; rows corrected where the cause is lasting.
- [ ] The latest estimate read out, and handed to the plan with its date.
