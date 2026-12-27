# The corporate register workbook

**Read this before** building, reading or writing `corporate-register.xlsx`, in any mode.

## 1. What it is

One workbook per company or group, **internal** tier (`standards/legal-desk.md` §11): no cap table detail, no salary, no bank detail; **restricted** once `Awards` has a row. It opens on `Company at a glance`; one table per tab, header frozen and filtered; `Notes` last, every tab and word explained.

## 2. Built once, then written in place

`scripts/build_corporate_register.py` (needs `openpyxl`; `--selftest --recalc` checks it):

| Step | Command | Rule |
|---|---|---|
| Build | `--out corporate-register.xlsx --company "<name>"`, plus `--data rows.json` | refuses to replace a file without `--force` |
| Row shape | `--template` | headers and allowed words per tab |
| Write rows | `--update corporate-register.xlsx --data rows.json` prints the plan; `--write` **after the go** | a row matching on its key columns is changed in the fields given; any other is added; nothing is deleted or blanked |
| Change the structure, carry over an older register | `--dump`, then build again with `--data` and `--force` | what was not carried is listed |

In a native workbook, type the same cells in the first empty row. **Never type on the opening tab, in `Timing`, `Check`, or a rank or key column.** After every write: recalculate, read the opening tab, render.

## 3. The tabs

| Tab | One row per | `Timing` reads |
|---|---|---|
| **Entities** | company (`group-and-holding.md`) | `read`, `check`, `not read` |
| **Books** | book and entity (`company-books.md`) | `reconciled`, `check`, `not reconciled`, `missing`, `not required` |
| **Resolutions** | decision (`meetings-and-resolutions.md` §5) | `open`, `late`, `no due date`, `done`, `dropped` |
| **Authority** | act and entity (`registers.md` §4) | `checked`, `check`, `not checked`, `no basis` |
| **Intercompany** | agreement (`intercompany-agreements.md`) | `reviewed`, `review`, `no support`, `not signed`, `ended` |
| **Restructuring** | step of a phase (`restructuring.md`) | `open`, `late`, `no due date`, `ruling first`, `done`, `dropped` |
| **Tax map** | tax, entity and flow (`tax-map.md`) | `read`, `adviser confirmed`, `open question`, `not verified`, `check`, `no date` |
| **Insurance** | policy (`insurance.md`) | `in force`, `renew`, `expired`, `no end date`, `ended` |
| **Incentive plans** | plan (`incentive-plans.md`) | `in force`, `check`, `draft`, `fix`, `closed` |
| **Awards** | award outside equity, by holder ID | `vesting`, `vests soon`, `vested`, `ended`, `settled`, `fix`, `dropped` |
| **Calendar** | dated obligation (`calendar.md`) | `later`, `due`, `late`, `no date`, `done`, `dropped` |

- `Timing` is a formula on the typed facts and the date in `Notes`. `check`: past its `Next check`, one year by default. `fix`: the row's `Check` says what is wrong, in words.
- A link: the address in `URL`, the last column; a word shows beside it.
- Keep first-column text under forty characters: the opening tab shows it.

## 4. Company at a glance

One page, landscape, gridlines off. Left band `A:F`, column `G` blank, right band `H:M`. **Every value is a formula.**

| Block | Place | Shows |
|---|---|---|
| **State line** | row 1 | company, date, what needs the user, open resolutions, areas to act on, dates inside 90 days, the restructuring |
| **Housekeeping** | top left | one row per area, plus the health check gaps: `Records`, `Act`, `Watch`, what each counts, `Status` as a chip; the title dates the last health check |
| **The group** | top right | the first ten entities: role, seat, holder, how each signs; the title counts entities and jurisdictions |
| **Needs you** | middle left | dated obligations `late` or inside their lead time, merged with `late` resolutions, soonest first: what to do, owner, due, where |
| **Dates by month** (chart) | middle right | twelve months, stacked: inside lead time in the accent, later in grey; the title cell states the finding |
| **Open resolutions** | lower left | by due date: body, owner, timing |
| **Next dates, 90 days** | lower right | by date: kind, owner, lead days |
| **Dates by month** (chart source) | bottom left | the table the chart reads |
| **Incentives** | under the chart source | plans, awards, vesting inside 90 days and failing checks in the title; what is owed outside equity per currency or unit, never added across them; then the closing line |
| **Insurance renewals** | bottom right | by renewal date: insurer, limit, timing |
| **Restructuring** | under the renewals | the title gives the phase in progress and steps done; one row per phase (steps, done, late, ruling first, status); the next filing, owner and date |

## 5. Reading it in a run

Every run reads the opening tab first and reports: the state line, each line of **Needs you**, any area reading `act`, the restructuring phase and its next filing. Reported the same way, dated or not: a claim to notify, a reserved matter about to be missed, a `FIX` in the cap table.

## Checks for this file

- [ ] Built once or carried over with nothing lost; never rebuilt over typed rows.
- [ ] A plan shown and a go given before every `--write`.
- [ ] Nothing typed on the opening tab or in a formula column.
- [ ] Recalculated, read back, rendered and looked at after each write.
