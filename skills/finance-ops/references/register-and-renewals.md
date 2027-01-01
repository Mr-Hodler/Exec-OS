# The cost register and its renewals

**Read this before** Setup, Review, adding a cost or deciding a renewal. The register is the `Register` tab of `finance-control.xlsx`: one row per cost that comes back.

## 1. What is a row

A cost the company pays more than once, or once a year: a subscription, a licence, seats, a domain, hosting, a fee, rent, insurance. One plan at one supplier is one row. A one-off purchase is a payment in `Actuals`, and enters the register only when it is budgeted (`Per`: `Once`).

**Payroll is never listed person by person**: where wanted in the budget, one row per company; the detail stays with the plan and whoever runs payroll.

## 2. Where rows come from

All of them, never one:

1. **Invoices and receipts** in the folder the user names: supplier, plan, quantity, price, period, date.
2. **Exports** of the card, the bank or the accounting tool: every payee that comes back is a candidate row.
3. **The stack map** of `engineering-stack-report`, where it exists (`--table services`): the services in use, by name. One with no row here is asked about: free plan, or paid by someone personally.
4. **The licences** in the `Systems` tab of `onboarding-ops`, where it exists.
5. **The owner**, for what is planned.

A candidate the owner does not recognise is a row with status `Evaluating`, and a decision.

## 3. The fields that matter

| Field | Rule |
|---|---|
| `Item` | What it is and the plan. Unique: the key a payment names |
| `Owner` | The person who decides on it, by role or name. Empty is a finding |
| `Type` | `Base` (needed to work) or `Optional` (wanted, can wait). A parameter says whether optional rows count |
| `Status` | `Active` (paid today), `To activate` (decided, not bought), `Evaluating`, `Possible` (an idea), `Excluded` (decided against, kept so nobody asks again), `Cancelled` |
| `Quantity`, `Unit price`, `Currency`, `Per` | As the supplier bills: seats and price per seat, per `Month`, `Year` or `Once`. `Tax in price`: `No` where the price is before tax; the tax rate is one parameter |
| `Price read from` | The invoice, the price page or the offer, with its date. Never empty on an active row |
| `Last checked` | The day the price was last read at its source |
| `Paid until`, `Already paid for this year` | For a year paid in advance: the date it covers to, and the part of this year's cost already paid before the year began |
| `Renews on`, `Notice days`, `Automatic renewal` | The next renewal, how many days before it a cancellation must be given, and whether it renews by itself |
| `Payment method`, `Paid by` | A label for the card or "Invoice"; `Company`, or the person who pays and is reimbursed |

Computed: cost per year, in budget, still to pay this year, the renewal word (`Past`, `Due`, `Later`), the date to decide by. A card or account number, a password or an access code never enters a row: the script refuses them.

## 4. Prices

- A price is read at its source in the run that writes it: the invoice for what is paid, the price page or a written offer for what is planned.
- At Review, every active row whose `Last checked` is older than the review period is read again; a change is a decision row with the old and the new price.
- A price in another currency keeps it; the rate is on `Notes`, with its source and date.
- A cost by use is entered at the average of the last three invoices, with `variable` in the note.

## 5. Renewals

- **The date that matters is `Decide by`**: the renewal less the notice. After it the cost is committed again.
- Every Month run lists what is `Due` or `Past` with its cost per year, owner and date to decide by, and one question: renew as is, change plan or seats, or cancel.
- `Past` means the date went by and the row was not updated: read the new term and correct the row.
- A renewal decided is written under `Decisions`, and reported to `contract-ops` where a contract exists. The term and notice of a signed contract are read from its register, never guessed.

## 6. Review: each active cost asked again

Once a quarter, and before any renewal. For each active row: is it still used, and by how many (seats against people); is the plan the right size; does another row do the same; would yearly be cheaper than monthly, or the reverse; is it still paid by a person. Each saving is one line with the amount per year and who decides. **Nothing is cancelled by this skill.**

## Checks for this file

- [ ] Every active row with an owner, a price, where it was read and when.
- [ ] Invoices, exports, the stack map and the licence list read where they exist; each candidate answered.
- [ ] Renewals due or past listed with the date to decide by and the owner.
- [ ] No price older than the review period left unread; changes raised as decisions.
- [ ] No card or account number, no password in any cell.
