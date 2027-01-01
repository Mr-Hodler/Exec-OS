# The budget of the year

**Read this before** the Budget mode. The budget is not a second list: it is the register, read with three parameters, and one page the owner approves.

## 1. What the budget is made of

| Part | From | In the budget |
|---|---|---|
| Active costs | Rows with status `Active` | Yes |
| Decided, not yet bought | `To activate` | Yes |
| Being looked at, or an idea | `Evaluating`, `Possible` | Yes while the row stays: the owner sees what the year could cost. Set `Excluded` to take one out |
| Optional rows | `Type`: `Optional` | Only where the parameter `Optional costs in the budget` says `Yes` |
| Decided against, or stopped | `Excluded`, `Cancelled` | No |
| Reserve | A share on top, one parameter | Yes, shown apart |

Three totals read at once: what runs today, what the year costs if everything listed is bought, and the same with the reserve.

## 2. The steps

1. **Start from the register as it is today** (`references/register-and-renewals.md`). Every active cost priced and dated first: a budget built on unread prices is refused.
2. **Add what is planned**, one row each, with the owner who asks for it, the price read from a page or an offer, and its status. A need with no price yet is a decision row, not a cost row.
3. **Set the parameters** on `Notes`: the tax rate and whether prices hold it, the exchange rates with their source and date, the reserve, whether optional rows count.
4. **Read the ceiling.** Where Founder-OS `financial-planning` has a plan for the year, its figure for these cost lines goes in `Ceiling in the plan`, with the file and the date it was read from. Where there is none, the field stays empty and the note says so.
5. **Compare.** `Room under the ceiling` on the opening tab. Above the ceiling: list what would bring it under, in order (optional rows, rows being looked at, the largest active ones to review), and hand the question back to the plan. **Neither file is changed to make them agree.**
6. **Cut by who answers.** By department, by company of the group, by owner: the three blocks of the opening tab. A cost shared by two companies is one row per company, with the split the owner states.
7. **List the decisions**: every open question with its owner and the date by which it must be answered, in the `Decisions` tab.
8. **Write the note** (section 3) and stop: the owner approves, changes or sends back.

## 3. The budget note, one page

In this order:

1. The total with reserve, and per month. One sentence.
2. Three figures: active today, in budget, reserve. The ceiling of the plan and the room under it, where there is one.
3. By department: in budget, active today.
4. What is new this year, as a short table: item, owner, cost per year, status.
5. Decisions to take, each with its owner and date.
6. What the figures rest on: the tax rate, the rates and their date, what is not in (payroll, one-off purchases, anything the owner left out).

Amounts in the reporting currency, with the date of the state. No row of the register is pasted: the workbook is the detail.

## 4. Approval

- **Who approves is read, never assumed**: the profile, or the `Authority` tab of `corporate-legal` where it exists. The note names the role.
- An approval is recorded in `Decisions`: what was approved, by whom, on which date, for which total. A later change above the owner's limit is a new decision.
- **The approved budget is frozen by keeping the model**: `finance-control.json` as approved is copied beside the workbook with the date in its name. The register goes on living; the comparison with the approved total is one line of each monthly note.

## 5. During the year

- A new cost enters as a row with its status; the opening tab shows the budget moving. A cost above the room left is raised before it is bought, not after.
- A cost that stops is set `Cancelled`, never deleted: the year keeps its history.
- A change of price is a change of the row, with the new source and date, and a line in the monthly note.
- At mid-year, or when the latest estimate differs from the budget by more than the variance share, the owner is asked whether to rebase. A rebase is a new approved model, dated.

## 6. What the budget is not

Not the forecast of revenue, the runway or the funding need: those are the plan's. Not the accounts. It says what the company decided to spend on what comes back, and it is checked against payments.

## Checks for this file

- [ ] Every row in the budget priced, sourced and dated; nothing guessed.
- [ ] Parameters set, each rate with its source and date.
- [ ] The ceiling read from the plan with file and date, or stated as not set; the comparison printed.
- [ ] Decisions listed with owner and date.
- [ ] The note is one page; the approver is named by role; the approved model is kept, dated.
