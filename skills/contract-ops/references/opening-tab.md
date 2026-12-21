# The opening tab: Contracts at a glance

**Read this before** building or refreshing `contract-register.xlsx` (tabs and columns: `contract-register.md`). The opening tab is a one-page dashboard: what needs me, what we have, what falls due, what was handed over.

## 1. The grid and the blocks

Left band `A:F` (A 38 wide, B to F 12), column `G` blank and 3 wide, right band `H:N` (H 22, I to N 12). Each block: a bold title row, then its header on `#E3E8EF`; one blank row between blocks; gridlines off; landscape, one page. **Every value is a formula into the tab named; every chart reads a block of this tab.** Legends and instructions live in `Notes`.

| Block | Position | Shows | Columns or chart | Reads |
|---|---|---|---|---|
| **State and key numbers** | `A1:F10` | as of (`TODAY()`); in force; out for signature; notice deadlines and ends inside their lead time; open defects; people contracts with a protection `absent` or `weak`; terms waiting to be handed over | `Item` · `Value` · `Source tab` | `Contracts`, `Terms`, `Defects` |
| **What needs you** | `A12:F17` | four rows, always: notice deadlines inside their lead time, contracts expiring, unsigned, open defects; each with its count and first case | `What` · `Count` · `First` · `Date` · `Days` (chip) · `Owner` | `Contracts` helper columns, `Defects` |
| **Contracts by family and status** | `A19:F28` | one row per family, then the total | `Family` · `In force` · `Out for signature` · `Draft` · `Ended` · `Total` | `Contracts` |
| **Terms handed over** | `A30:F34` | one row per term type | `Type` · `In force` · `Handed over` · `Waiting` · `Goes to` | `Terms` |
| **Next and reader** | `A36:F40` | the first thing to do, with owner and date; the reader; the closing line of `standards/legal-desk.md` §2 | `Item` · `Value` | `Contracts`, `Defects` |
| **Contracts by family** (chart) | `H1:N10` | the finding in `H1`, by formula: "`n` contracts in force, `m` waiting for a signature" | horizontal stacked bars, one per family; `In force` in the accent, the rest in grey tints | the family block |
| **Next dates** | `H12:N21` | the next eight dates of contracts in force, soonest first | `Date` · `What` (`notice`, `renewal`, `end`) · `Contract` · `Owner` · `Days` (chip) | `Contracts`, by `Rank` |
| **Dates falling due** (chart) | `H23:N33` | the finding in `H23`, by formula: the busiest of the next twelve months and its count | stacked columns, one per month; notice deadlines in the accent, ends in grey | the month block |
| **By month** (chart source) | `H35:K48` | twelve rows, `COUNTIFS` between the first day of a month and of the next | `Month` · `Notice deadlines` · `Ends` · `Total` | `Contracts` |

## 2. How the blocks are filled

Only functions that Excel, Google Sheets and LibreOffice share: `COUNTIFS`, `SUMPRODUCT`, `INDEX`, `MATCH`, `MIN`, `EDATE`, `TODAY`, `IFERROR`. **No `FILTER`, `LET`, `XLOOKUP` or dynamic array.**

- **Helper columns** at the right end of `Contracts`, a formula on every row:
  - `Notice due`: `Notice by` when the row is `in force` and `Notice by - TODAY() <= Lead`, else blank.
  - `End due`: the same test on `End`, for rows with no automatic renewal.
  - `Next date`: the earlier of `Notice by` and `End` that is not in the past.
  - `Rank`: the position of `Next date` among rows in force (`COUNTIFS` on earlier dates, ties by row).
- **First case of a kind:** `MIN` of the helper column, then `INDEX` and `MATCH` on that date.
- **Next dates:** `INDEX` and `MATCH` on `Rank` 1 to 8.
- **Unsigned:** the first is the oldest `Sent`; `Days` counts the days since.
- **A notice deadline that passed** with the contract still `in force` stays in **What needs you**, first, with negative days, until the row is updated.
- **A chart's finding is a formula cell, not the chart's title**: a title linked to a cell is not drawn by every office suite, so the chart carries none.

## 3. Chips and colour

Only the house chips (`standards/print-and-build.md`): `Days` is red when the date has passed or less than half its lead time is left, amber inside the lead time, plain otherwise. **No person's name, pay or price on this tab**: `Owner` shows roles; `First` and `Contract` show the document's name as a link.

## 4. Before it is saved

1. Recalculate (LibreOffice headless): no error value, no titled block left empty.
2. Render the tab to PDF and look: one page, nothing cut, both charts drawn.
3. Set one `End` to tomorrow and recalculate: the row appears in **What needs you**, **Next dates** and the month chart. Undo.
4. Print `Contracts at a glance render: checked`.

On an existing register only this tab is rebuilt.

## Checks for this file

- [ ] Every block at its place, nothing overlapping, one page.
- [ ] Every value a formula; no `FILTER`, `LET`, `XLOOKUP`.
- [ ] **What needs you** shows its four rows even at zero.
- [ ] Two native charts reading blocks of the tab, findings in formula cells.
- [ ] Recalculated, rendered, looked at; the one-date test passed.
- [ ] No person's name, pay or price.
