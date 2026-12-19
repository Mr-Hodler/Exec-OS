# The corporate register workbook

**Read this before** building, reading or writing `corporate-register.xlsx`, in any mode.

## 1. What it is

One workbook per company or group, **internal** tier (`standards/legal-desk.md` §11): no cap table detail, no pay, no bank detail, never in a folder an outsider can open. It opens on `Company at a glance`; then one table per tab, header in row 1, frozen and filtered; `Notes` last.

## 2. Built once, then written in place

`scripts/build_corporate_register.py` (standard library and `openpyxl`; `--selftest --recalc` checks it):

| Step | Command | Rule |
|---|---|---|
| Build | `--out corporate-register.xlsx --company "<name>"`, with `--data rows.json` when rows exist | refuses to replace a file without `--force` |
| Row shape | `--template` | headers and allowed words per tab |
| Write rows | `--update corporate-register.xlsx --data rows.json` prints the plan; `--write` **after the user's go** | a row matching on its key columns is changed in the fields given; any other goes to the first empty row; nothing is deleted or blanked |
| Change the structure | `--dump`, then build again with `--data` and `--force` | what could not be carried is listed, and placed by hand |

In a workbook kept natively in a spreadsheet tool, write the same typed cells in the first empty row. **Never type on the opening tab, in `Timing`, or in a rank or key column.** After every write: recalculate, read `Company at a glance` back, render it, look.

## 3. The tabs

| Tab | One row per | `Timing` reads |
|---|---|---|
| **Entities** | company of the group (`group-and-holding.md`) | `read`, `check`, `not read` |
| **Resolutions** | decision of a board or of shareholders (`meetings-and-resolutions.md` §5) | `open`, `late`, `no due date`, `done`, `dropped` |
| **Authority** | act and entity (`registers.md` §4) | `checked`, `check`, `not checked`, `no basis` |
| **Intercompany** | agreement between two group companies (`intercompany-agreements.md`) | `reviewed`, `review`, `no support`, `not signed`, `ended` |
| **Tax map** | tax, entity and flow (`tax-map.md`) | `read`, `adviser confirmed`, `open question`, `not verified`, `check`, `no date` |
| **Insurance** | policy (`insurance.md`) | `in force`, `renew`, `expired`, `no end date`, `ended` |
| **Calendar** | dated obligation (`calendar.md`) | `later`, `due`, `late`, `no date`, `done`, `dropped` |
| **Notes** | | the company, the date every `Timing` reads, the reference standard, the last health check, the meaning of each tab and word |

- `Timing` is a formula on the typed facts and the date in `Notes`. `check`: past its `Next check`, one year by default.
- **A row is never removed**: it becomes `done`, `dropped` or `ended`.
- A link: the address in `URL`, the last column; the column beside shows a word.
- First-column text stays under about forty characters, to read on the opening tab.

## 4. Company at a glance

One page, landscape, gridlines off. Left band `A:F`, column `G` blank, right band `H:M`. **Every value is a formula.**

| Block | Place | Shows |
|---|---|---|
| **State line** | row 1 | company, date, items that need the user, open resolutions, areas to act on, dates in the next 90 days |
| **Housekeeping** | top left | one row per area (entities and registers, resolutions, signing authority, intercompany agreements, tax map, insurance, dated obligations, health check gaps): `Records`, `Act` (late, missing, no basis), `Watch` (due soon, incomplete), `Status` as a chip (`in order`, `watch`, `act`, `no data yet`); the title gives the date of the last health check |
| **The group** | top right | the first eight entities: `Entity`, `Role`, `Seat`, `Held by`, `% held`, `Signs`; entities and jurisdictions counted in the title |
| **Needs you** | middle left | dated obligations `late` or inside their lead time, merged with `late` resolutions, soonest first: `What`, `Do`, `Owner`, `Due`, `Timing`, `Where` |
| **Dates by month** (chart) | middle right | stacked columns, next twelve months: inside lead time in the accent, later in grey, under a title cell stating the count and the busiest month |
| **Open resolutions** | lower left | by due date: `Decision`, `Body and entity`, `Owner`, `Due`, `Timing`, `Decided` |
| **Next dates, 90 days** | lower right | `What`, `Kind`, `Owner`, `Date`, `Lead days`, `Timing` |
| **Dates by month** (chart source) | bottom left | `Month`, `Inside lead time`, `Later`, `Total` |
| **Insurance renewals** | bottom right | by renewal date: `Policy`, `Insurer`, `Limit`, `Ends`, `Renew by`, `Timing`; the closing line |

A list longer than its block says "first n shown".

## 5. Reading it in a run

Every run of every mode reads the opening tab first and reports, before anything else: the state line, each line of **Needs you** with what to do, any area reading `act`. A claim to notify to an insurer, a reserved matter about to be missed and a `FIX` in the cap table reconciliation are reported the same way, with or without a date.

## Checks for this file

- [ ] Built by the script or carried over with nothing lost; never rebuilt over typed rows.
- [ ] A plan shown and a go given before every `--write`.
- [ ] Nothing typed on the opening tab or in a formula column; no row removed.
- [ ] Recalculated, read back, rendered and looked at after each write.
