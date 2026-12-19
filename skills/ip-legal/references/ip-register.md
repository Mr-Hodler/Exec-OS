# The IP register workbook

**Read this before** any mode writes a row: building the register, updating it in place, handing dates to the calendar. The opening tab is `opening-tab.md`.

## 1. The file

`ip-register.xlsx`, in `06-legal/ip/` or the folder the user names. Internal tier. It holds no content of a secret, and an unfiled invention only as a working title.

**Built once** by `scripts/build_ip_register.py`:

```
python3 scripts/build_ip_register.py --template                    # the columns of every tab, as JSON
python3 scripts/build_ip_register.py --out ip-register.xlsx --subject "<company>" --data rows.json
```

`--data` is optional: with none the register is empty and ready to fill. The script refuses to replace an existing file.

**Then updated in place**, because people type in it. A run never rebuilds the register:

```
python3 scripts/build_ip_register.py --update ip-register.xlsx --data rows.json            # prints the plan
python3 scripts/build_ip_register.py --update ip-register.xlsx --data rows.json --write    # after the go
```

- A row is matched by its key: `Asset`; `Sign` and `Jurisdiction`; `Title` and `Jurisdiction`; `Component` and `Version`; `Secret`; `Creator` and `What they created`.
- A match changes only the columns given; a column given as `""` is emptied; anything else takes the first empty row.
- The computed columns (`Days left`, `Timing`, `Link`, `Order`) are never given.
- The plan (rows to add, cells to change, old value and new) is shown to the user before `--write`.

On Google Drive the register is a native Sheet converted from the built file; rows are written there by the same rules: same keys, same plan, same go.

## 2. The tabs

One table per tab, header in row 1, frozen and filtered. A status is a word from a list; the lists are in `Notes`.

| Tab | One row per | Columns |
|---|---|---|
| `Assets` | thing the company relies on | Asset, Kind, Used in, Status, How protected, Owner entity, Markets, Decision, Priority, Next step, Owner, Due, Note |
| `Marks` | registered sign (trade mark, design, domain) and jurisdiction | Sign, Type, Owner entity, Jurisdiction, Classes, Number, Status, Searched on, Filed on, Registered on, Next deadline, What is due, Owner, Note, URL |
| `Patents` | filing | Title, Family, Owner entity, Jurisdiction, Route, Number, Status, Priority date, Filed on, Next deadline, What is due, Inventors assigned, Owner, Note, URL |
| `Open source` | outside component and version | Component, Version, Licence, Family, How used, Modified, Direct, Compatible, Risk, Action, Owner, Due, Read on, Note, URL |
| `Secrets` | secret, by name | Secret, Category, Owner, Kept in, Access, Measures, Last review, Next review, Status, Note |
| `Chain of title` | creator and body of work | Creator, Relationship, What they created, Asset, From, To, Agreement, Signed on, Covers it, Gap, Closing document, Severity, Status, Owner, Due, Note, URL |
| `Notes` | | settings, what each tab is for, the words, the colours, the version |

- **An asset appears once in `Assets`.** Its registrations, filings, components and secrets are rows of their own tabs, under the same name.
- **`Marks` and `Patents` hold the next deadline only**, with what is due. All the dates of a right live on the calendar (§3).
- **A link** is a word in the computed `Link` column, blue and underlined; its raw address is typed in `URL`, the last column. A register entry is linked by its public address, a signed agreement by its place in the restricted folder.
- **`Notes` holds three settings**, typed in yellow: whose register it is; `As of` (today, or a fixed date for a dated copy); the deadline window in days, a house default to set to the lead time counsel needs.
- Each tab counts a fixed number of rows, listed in `Notes`.

## 3. Dates and the calendar

The register dates the next step of each right; the corporate calendar owns every dated obligation of the company. On each run:

1. For every dated row of `Marks`, `Patents` and `Secrets`, and every `Due` of `Assets` and `Chain of title`: find or add the row in `Calendar` of `corporate-register.xlsx`, `From` this skill, with what, the date, fixed or target, the owner, the lead time.
2. A date present here and absent there, or different, is printed; the calendar is corrected first.
3. When a deadline passes because the step was taken, the row here moves to its next deadline and the calendar row closes.

With no corporate register yet, say so and keep the dates here.

## 4. The script

Standard library plus `openpyxl`. The same arguments and `--date` give the same file. Formulas use only functions that Excel, Google Sheets and LibreOffice share. `--selftest` builds an empty and a sample register, runs an update, and checks structure, look and formulas; `--selftest --recalc` also recalculates with LibreOffice and compares every figure of the opening tab with the same counts made in Python.

## Checks for this file

- [ ] Built once by the script; afterwards `--update`, with the plan shown before `--write`.
- [ ] Every asset once; every status a word from its list; every link on a word, the address in `URL`.
- [ ] No content of a secret, no path, no credential, no unfiled invention beyond a working title.
- [ ] Every date matched to a row of `Calendar`, with owner and lead time; differences printed.
