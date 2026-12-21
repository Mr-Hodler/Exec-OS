# The cap table workbook and its opening tab

**Read this before** building, updating or carrying over `corporate-cap-table.xlsx` in the Registers and books mode.

## 1. What it is

**The record of who owns what today**, and how that came about round by round. Not a model of a round to come: pro forma, dilution scenarios and exit waterfall belong to `funding-round-ops`, which reads this file and, after a closing, hands the new holdings back as decided. Restricted tier: outside the restricted folder holders appear by ID. Cash, phantom and in-kind awards: `incentive-plans.md`.

## 2. Tabs, in this order

| Tab | One row per | Holds |
|---|---|---|
| **Cap table at a glance** | (opening tab) | §3 |
| **Shareholders** | holder and class | holder ID, name, group (founders, employees and advisors, investors), class, shares, nominal value, paid in, acquired on and how, % outstanding and % fully diluted by formula |
| **Rounds & Dilution** | closed round | round, date, pre-money, amount, price per share, new shares, post-money, and founders, investors and pool as % fully diluted after it. Closed rounds only |
| **Option Pool (ESOP)** | grant | the pool and its resolution on top of the rules block; then holder ID, grant date, number, price, vesting start, cliff, end, resolution, status; granted, unallocated and the check `granted <= pool` by formula |
| **Vesting Schedule** | grant and vesting date | date, shares vesting, cliff or periodic, cumulative vested, all by formula from the grant |
| **Notes** | | what each tab is for, how fully diluted is defined, the reference standard, the closing line, the version |

- **The file keeps its name.** A cap table found with another layout (a summary tab, numbered tabs, a single sheet) is carried over: rows mapped to these tabs, the mapping written in `Notes`, nothing dropped, the old file to `_OLD` on a go.
- **Arithmetic is checked, not trusted:** the sum of shares equals total outstanding; percentages sum to one; vested plus unvested equals granted. Each check is a cell reading `PASS` or `FIX`.
- Nothing typed twice: shares on `Shareholders` only, a grant on `Option Pool (ESOP)` only.

## 3. Cap table at a glance

A one-page dashboard: who owns the company now, how that moved, what comes next. Left band `A:F` for tables, `G` blank, right band `H:N` for pictures. Each block: a bold title, a header row in the house look; one blank row between blocks; gridlines off; landscape, one page. **Every value is a formula into the tab named; every chart reads a block of this tab.**

| Block | Place | Shows | Reads |
|---|---|---|---|
| **State and key numbers** | top left | the state line (as-of date, jurisdiction, last round, `sum of shares = total outstanding` as `PASS` or `FIX`); shares outstanding and fully diluted; founders, investors and pool, each % fully diluted; last round pre-money, post-money, price per share; options unallocated. Columns `Item`, `Value`, `Source tab` | Shareholders, Rounds & Dilution, Option Pool (ESOP) |
| **Ownership by holder group** | below | one row per group (founders, employees and advisors, investors, pool unallocated) and the total: `Group`, `Shares`, `% outstanding`, `% fully diluted` | Shareholders, Option Pool (ESOP) |
| **Vesting, next six months** | below | the vesting events due, soonest first: `Holder ID`, `Date`, `Shares`, `Cliff or periodic` | Vesting Schedule |
| **Next** | bottom left | the corporate action due (a register entry, a grant to approve, a filing) with owner and date; the closing line | Notes |
| **Ownership, fully diluted** (chart) | top right | a donut or a bar, one slice per holder group, founders in the accent, the others in grey, labels in % | the ownership block |
| **Ownership after each round** (chart) | right, below | 100% stacked columns, one per closed round from incorporation: the dilution path | the rounds block |
| **Rounds** (chart source) | bottom right | `Round`, `Founders`, `Investors`, `Pool`, `Post-money` | Rounds & Dilution |

Each chart sits under a title cell that states the finding by formula ("Founders hold n% fully diluted"): a chart's own title does not follow the numbers in every program.

## 4. When it changes

| Event | What is written | And |
|---|---|---|
| a closing | the new holders and the round's row, from `funding-round-ops`, with its closing documents as source | share register entry (`registers.md` §2); official register read again |
| a transfer | both holders' rows, with the approval date | the share register; accession first |
| a grant, an exercise, a leaver | the grant row and its status | the resolution in `Resolutions`; vesting dates to `Calendar` |
| a split or a conversion | every affected row, with the resolution | the reconciliation (`registers.md` §1) |

After every change: recalculate, read the values back, render the opening tab, look.

## Checks for this file

- [ ] Tabs named and ordered as above; an older layout mapped in `Notes`, nothing dropped.
- [ ] The arithmetic checks read `PASS`; a `FIX` is reported first.
- [ ] The opening tab: every value a formula, both charts with their source blocks, rendered and looked at.
- [ ] No pro forma of an open round in this file.
