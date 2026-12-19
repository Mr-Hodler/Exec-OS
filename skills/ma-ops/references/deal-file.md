# The deal file workbook

**Read this before** the Status mode and before any mode writes a row: building the file, updating it in place, reading its opening tab, handing dates to the calendar.

## 1. The file

`deal-file-<name>.xlsx`, in `06-legal/deals/<name>/` or the folder the user names; `<name>` is the deal's code name. **One file is one transaction.** Restricted tier: the folder's sharing is read before the first write, and the file is never attached to a message.

**Built once** by `scripts/build_deal_file.py`:

```
python3 scripts/build_deal_file.py --template                     # the columns of every tab, as JSON
python3 scripts/build_deal_file.py --out deal-file-<name>.xlsx --name "<code name>" --side "Sell side" \
        --stage readiness --currency <code> --data rows.json
```

With no `--data` the file holds the price lines to fill, empty. The script never writes an amount of its own, and `--selftest --recalc` checks every figure of the opening tab against LibreOffice.

**Then updated in place**, because people type in it:

```
python3 scripts/build_deal_file.py --update deal-file-<name>.xlsx --data rows.json            # prints the plan
python3 scripts/build_deal_file.py --update deal-file-<name>.xlsx --data rows.json --write    # after the go
```

- A row is matched by its key: `Line`; `Finding`; `Term` and `Document`; `Condition`; `Item`.
- A match changes only the columns given; a column given as `""` is emptied; anything else takes the first empty row.
- The computed columns (`Days left`, `Timing`, `Reading`, `Link`, `Order`, `Approval no.`) are never given.
- The plan is shown to the user before `--write`.

## 2. The tabs

One table per tab, header in row 1, frozen and filtered. Statuses are words from lists; the lists are in `Notes`.

| Tab | One row per | Columns |
|---|---|---|
| `Price` | line of the bridge or of the payment | Line, Group, Low, Base, High, Source, Status, Note |
| `Findings` | finding | Finding, Area, Origin, Source, Severity, Effect, Fix or ask, Amount, Status, Owner, Due, Raised on, Note, URL |
| `Terms` | term of the letter of intent or the sale agreement | Term, Group, Document, Our position, Offered, Clause, Class, Why it matters, Decided by, Status, Note |
| `Conditions` | condition between signing and closing | Condition, Kind, Who satisfies, Basis, Official source, Read on, Status, Due, Owner, Note, URL |
| `Closing` | step of the checklist | Item, Group, Who, Basis, Status, Due, Owner, Note, URL |
| `After closing` | action or date after closing | Item, Group, Date, Fixed or target, Owner, Target, Actual, Status, On calendar, Note |
| `Notes` | | settings, what each tab is for, the words, the colours, the version |

- **`Price`**: every amount is typed positive; the `Group` decides whether it adds or subtracts (`price.md` §2, §3).
- **`Notes` holds the settings**, typed in yellow and changed by hand: the deal, the side, the stage, the structure, the process, the price mechanism, the currency, `As of`, the deadline window in days (a house default).
- **A link** is a word in the computed `Link` column; its raw address is typed in `URL`, the last column.

## 3. `Deal at a glance`

One page, **formulas only**: nothing is typed on it.

| Block | Shows |
|---|---|
| **State** | side, deal, stage; open findings and how many are high; `RED` terms open; conditions outstanding; structure, process, mechanism, currency; the `As of` date |
| **Price** | Low, Base, High: enterprise value, plus cash, less financial debt, less debt-like items, working capital against target, **equity value**; then paid at closing, escrow or holdback, earn-out at its maximum, vendor loan, rollover, **not allocated** |
| **Chart** | the Base case as a bridge, equity value in the one dark tone |
| **Open findings, by severity and effect** | three severities down, five effects across, totals, and the open amounts per effect |
| **Terms, by class** | `GREEN`, `YELLOW`, `RED` down; `open`, `agreed`, `conceded`, `escalated` across |
| **Conditions, by kind** | six kinds down, five statuses across |
| **Closing checklist, by group** | six groups down, four statuses across |
| **Who decides what** | the approvals of `Closing`: decision, who, status, due |
| **Conditions outstanding**, **Closing steps open**, **After closing, next dates** | five each, soonest first, with timing |
| **`RED` terms still open** | four: term, document, who decides, clause |

**After every build or update**: recalculate; no error value in any tab; `not allocated` is zero or explained; render the opening tab and look at it; three links clicked, one column filtered. A figure in the memo or the letter is read from this tab in the same run.

## 4. Dates and the calendar

Every date in `Closing`, `Conditions` and `After closing` is also a row of `Calendar` in `corporate-register.xlsx`: kind `other`, `From` this skill, with an owner and a lead time. A difference is printed and the calendar corrected first. `On calendar` in `After closing` says whether it was done; a `no` is counted in the self-check.

## Checks for this file

- [ ] One transaction in the file; the folder's sharing read; the code name in the file name.
- [ ] Built once; afterwards `--update`, with the plan shown before `--write`.
- [ ] No typed number on `Deal at a glance`; no error value after recalculation; `not allocated` zero or explained.
- [ ] Every date on the calendar with owner and lead time.
