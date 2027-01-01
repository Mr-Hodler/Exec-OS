# The workbook: tabs, commands, checks

**Read this before** building `finance-control.xlsx`, adding rows to it, or checking it. One script builds and fills it: `scripts/build_finance_control.py` (standard library and openpyxl).

## 1. Tabs, in order

| Tab | Holds | Typed or computed |
|---|---|---|
| `Costs at a glance` | What needs a decision (ten counts); the year in twelve figures; then by department, company, owner, payment method and status | All formulas |
| `Decisions` | What is to decide, who, by when; the decision and its date | Typed; `When` computed (`Late`, `Soon`, `Later`) |
| `Register` | One row per cost that comes back (`references/register-and-renewals.md`) | Typed; cost per year, in budget, still to pay, renewal, decide by computed |
| `Budget vs actual` | One row per cost: to pay this year, planned to date, paid to date, variance, check, reason, latest estimate | All formulas; the reason is typed on the register row |
| `Cash by month` | Twelve months: planned, paid, difference, running totals | All formulas |
| `Actuals` | One row per payment | Typed; amount in the reporting currency, match, department, company, month computed |
| `Claims` | One row per line of an expense claim | Typed; amount in the reporting currency computed |
| `Notes` | The parameters, the exchange rates with source and date, how to read the workbook | Typed |

The opening tab is read first and starts with what needs a decision. **No number is typed on it.**

## 2. Commands

```
python3 scripts/build_finance_control.py --template                         # the model to fill
python3 scripts/build_finance_control.py --data control.json --check        # validate, print the three counted lines
python3 scripts/build_finance_control.py --data control.json --out finance-control.xlsx
python3 scripts/build_finance_control.py --data control.json --summary      # the figures of the one-page report
python3 scripts/build_finance_control.py --add finance-control.xlsx --data rows.json          # the plan
python3 scripts/build_finance_control.py --add finance-control.xlsx --data rows.json --write  # append
python3 scripts/build_finance_control.py --selftest --recalc                # figures here against a recalculation
```

- **Built once, then filled in place.** `--out` refuses an existing file. Rows are added with `--add`: it shows the plan, and writes only with `--write`, in the first empty rows, in the typed columns. People may have edited the file: it is never rebuilt over them.
- **Changing a row** (a price, a status, a date, a reason) is done on the row, in the workbook and in the model, and said in the reply.
- **The model** (`finance-control.json`) holds the same rows: `--check` and `--summary` read it. Kept beside the workbook.

## 3. The model, in short

`company`, `year`, `as_of` (empty for today), `currency`; `parameters`: `tax_rate`, `reserve`, `optional_in_budget`, `variance_pct`, `variance_amount`, `renewal_days`, `plan_ceiling`; `rates`: currency, rate, source, date; the lists that shape the opening tab: `companies`, `departments`, `owners`, `payment_methods`; and the rows: `register`, `actuals`, `claims`, `decisions`. Dates as YYYY-MM-DD. A name typed on a row and missing from its list still counts: it shows under "Other or not set", which is the signal to add it to the list.

## 4. What the script refuses

- A card number, a bank account number, a password or a key, in any cell. A long number is refused only when its check digit makes it a valid card.
- A status, a type or a period outside its list; a date that is not a date; an amount below zero outside `Actuals`, where a refund is negative.
- The same item twice; a payment or a claim that names a cost that is not in the register.
- A currency with no rate; a rate with no source or date.
- A computed column typed by hand.

## 5. Checking the figures

- `--check` prints three lines computed in Python, the way the formulas compute them: counts, figures, what needs attention. They are copied into the self-check.
- Where an office suite is installed, the workbook is recalculated and its opening tab compared with those figures (`--selftest --recalc` does this on the made-up model; on the real file, open it and read the same cells). A difference means a row was edited into a shape the formulas do not expect: find it before reporting.
- Where none is installed, say "not recalculated".

## 6. The look

The house look of `standards/print-and-build.md`: header row on soft grey-blue, rows banded, status words as soft chips and nothing else coloured; headers frozen, list tabs filtered, one page wide when printed. No chart. Open the file and look at the opening tab before hand-over.

## 7. Known limits

- Rows are appended, never updated by key: a change is made on the row by hand or by the agent, and said.
- The planned amount of a yearly price falls in one month; a price billed quarterly is entered as four `Once` rows or as a monthly average, and the note says which.
- One reporting currency; rates are typed, with their source, and are not fetched.
- Not tested here on a real company's exports: the first real run is reported as such.

## Checks for this file

- [ ] Built with `--out` once; rows added with `--add`, plan shown first.
- [ ] `--check` lines printed and copied into the self-check.
- [ ] Recalculated and compared, or "not recalculated" said.
- [ ] The opening tab opened and read before hand-over.
- [ ] Model and workbook in the restricted folder, never in a repository.
