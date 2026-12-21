# The corporate register workbook

**Read this before** building, reading or writing `corporate-register.xlsx`, in any mode.

## 1. What it is

One workbook per company or group, **internal** tier (`standards/legal-desk.md` §11): no cap table detail, no pay, no bank detail. It opens on `Company at a glance`; then one table per tab, header in row 1, frozen and filtered; `Notes` last, with the meaning of every tab and word.

## 2. Built once, then written in place

`scripts/build_corporate_register.py` (standard library and `openpyxl`; `--selftest --recalc` checks it):

| Step | Command | Rule |
|---|---|---|
| Build | `--out corporate-register.xlsx --company "<name>"`, with `--data rows.json` when rows exist | refuses to replace a file without `--force` |
| Row shape | `--template` | headers and allowed words per tab |
| Write rows | `--update corporate-register.xlsx --data rows.json` prints the plan; `--write` **after the go** | a row matching on its key columns is changed in the fields given; any other goes to the first empty row; nothing is deleted or blanked |
| Change the structure, or carry over an older register | `--dump`, then build again with `--data` and `--force` | what could not be carried is listed, and placed by hand |

In a workbook kept natively in a spreadsheet tool, type the same cells in the first empty row. **Never type on the opening tab, in `Timing`, or in a rank or key column.** After every write: recalculate, read `Company at a glance` back, render it, look.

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
| **Calendar** | dated obligation (`calendar.md`) | `later`, `due`, `late`, `no date`, `done`, `dropped` |

- `Timing` is a formula on the typed facts and the date in `Notes`. `check`: past its `Next check`, one year by default.
- A link: the address in `URL`, the last column; the column beside shows a word.
- First-column text under about forty characters reads whole on the opening tab.

## 4. Company at a glance

One page, landscape, gridlines off. Left band `A:F`, column `G` blank, right band `H:M`. **Every value is a formula.**

| Block | Place | Shows |
|---|---|---|
| **State line** | row 1 | company, date, items that need the user, open resolutions, areas to act on, dates in the next 90 days, the restructuring in progress |
| **Housekeeping** | top left | one row per register tab, plus the health check gaps: `Records`, `Act` (late, missing, no basis), `Watch` (due soon, incomplete), `Status` as a chip (`in order`, `watch`, `act`, `no data yet`); the title dates the last health check |
| **The group** | top right | the first ten entities, with role, seat, holder and how each signs; the title counts entities and jurisdictions |
| **Needs you** | middle left | dated obligations `late` or inside their lead time, merged with `late` resolutions, soonest first, with what to do, owner, due and where |
| **Dates by month** (chart) | middle right | twelve months, stacked: inside lead time in the accent, later in grey; its title cell states the count and the busiest month |
| **Open resolutions** | lower left | by due date, with body, owner and timing |
| **Next dates, 90 days** | lower right | by date, with kind, owner and lead days |
| **Dates by month** (chart source) | bottom left | the table the chart reads; under it the closing line |
| **Insurance renewals** | bottom right | by renewal date, with insurer, limit and timing |
| **Restructuring** | under the renewals | in the title, the phase in progress and steps done of total; one row per phase (steps, done, late, ruling first, status); the next filing, with owner and date |

A longer list says "first n shown".

## 5. Reading it in a run

Every run reads the opening tab first and reports: the state line, each line of **Needs you** with what to do, any area reading `act`, the restructuring phase and its next filing. A claim to notify, a reserved matter about to be missed and a `FIX` in the cap table reconciliation are reported the same way, dated or not.

## Checks for this file

- [ ] Built by the script or carried over with nothing lost; never rebuilt over typed rows.
- [ ] A plan shown and a go given before every `--write`.
- [ ] Nothing typed on the opening tab or in a formula column.
- [ ] Recalculated, read back, rendered and looked at after each write.
