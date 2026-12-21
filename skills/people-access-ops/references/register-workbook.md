# The people and access register

**Read this before** any mode writes `people-access-register.xlsx`. It is built once by `scripts/build_access_register.py`, then updated in place: people may have edited it.

## 1. Tabs and columns

One table per tab, header in row 1, house look (`standards/print-and-build.md`). **Computed** columns are formulas and are never typed.

| Tab | Typed | Computed |
|---|---|---|
| `People` | Person, Email, Type, Role, Manager, Start, Last day, Full access, Removed, Note | Status, Open steps, Late steps, Live access, Days to full, Days to remove, Check |
| `Systems` | System, What for, Kind, Admin, Backup admin, Sign-in, Multi-factor, Data, Licence, Read from, Last read, Note | Accounts, Admins, Read |
| `Matrix` | Role, System, Level, Groups, Note | the pair as one key |
| `Access` | Person, System, Account, Type, Level, Groups, Multi-factor, Last sign-in, Granted, Removed, Last read, Note | Matrix (what the role should have), Check, Use |
| `Steps` | Person, Flow, Phase, Step, System, Change, Owner, Due, Status, Done on, Evidence, Order, Note | Timing, Days late |
| `Training` | Person, Item, Kind, Version, Due, Completed, Evidence, Renew months, Note | Current, Next due, State |
| `Devices` | Device, Kind, Serial, Person, Given, Encrypted, Managed, Returned, Wiped, Note | State |
| `Exceptions` | Exception, Person, System, Access, Reason, Owner, Granted, End, Closed, Note | State |
| `Notes` | the company, As of, the last review, periods, lead times and targets, the `Content` block, the meaning of every word and tab | the next review |

- **`People`, `Check`**: `still has access`, `confirm removal`, `steps late`, `ok`. **`Access`, `Check`**: `no person`, `leaver`, `beyond matrix`, `exception`, `shared`, `guest`, `removed`, `ok`. Every word is explained on `Notes`.
- A row is live until its `Removed`, `Closed` or `Returned` date is written. **Rows are never deleted**: a leaver stays as the record.

## 2. The opening tab: `People and access at a glance`

One page, every value a formula.

| Block | Shows |
|---|---|
| **Two state lines** | the company and the date; people active, joining and leaving; how many left and still have access; accounts without multi-factor sign-in; the next access review and whether it is late; steps, exceptions and trainings overdue |
| **Needs you** | twelve counts, each with its tab, red above zero: left and still with access; left, removal not confirmed; accounts with no person, beyond the matrix, without multi-factor sign-in, not used for the period; exceptions expired or with no end date; steps overdue; steps done, to confirm by a read; trainings and acknowledgements overdue; devices to return or to wipe; systems not read in the review period |
| **In progress** | joiners, movers and leavers with open steps: status, date, open, late |
| **Left, still with access** | person, role, last day, accounts, days since |
| **Steps overdue** | step, person, due, days late, owner |
| **People by status** | joining, active, leaving, left, by type of person |
| **Measured over time** | the six measures of the skill: value, target, and `on target`, `off target` or `no data` |
| **Open steps by phase** | open, late, on time, to confirm; the finding in one cell; a stacked bar chart, on time in grey, late in the accent |

## 3. Building it

```
python3 scripts/build_access_register.py --template > rows.json
python3 scripts/build_access_register.py --out people-access-register.xlsx --data rows.json
```

- `--template` prints the fields of every tab. `--sample` fills invented rows, for a first look.
- An existing file is not overwritten without `--force`: only for a file nobody has used yet.
- `--rows` sets how many rows carry formulas (300 by default). Without `--as-of`, `As of` is today.
- Dates are `YYYY-MM-DD`. A word outside a column's list is refused.
- **A cell that looks like a secret, an invitation link or a phone number is refused** (`handbook-and-training.md` §4). Rewrite the line.

## 4. Updating it

```
python3 scripts/build_access_register.py --update people-access-register.xlsx --data rows.json
python3 scripts/build_access_register.py --update people-access-register.xlsx --data rows.json --write
```

- The first command prints the plan: tab, row, field, old and new value. **Show it, then write.**
- A row is found by its key and only the fields given change; an empty string clears a field. A key not found is a new row. Keys: the first column on `People`, `Systems`, `Devices` and `Exceptions`; Role and System on `Matrix`; System and Account on `Access`; Person and Step on `Steps`; Person and Item on `Training`.
- `content` rows change the `Content` block on `Notes`; `last_review` sets the date of the last access review.
- Computed columns cannot be written. A renamed header stops the update: restore it first. Only cells change, never the look.

## 5. After any change

**Open the file**: the state line reads true, the counts match what was written, no error value, no colour beyond the header, the banding and the chips. `--selftest --recalc` proves the script itself.

## Checks for this file

- [ ] Built once; every later change through `--update`, plan shown before `--write`.
- [ ] No computed column typed; no row deleted; leavers kept.
- [ ] No secret, link or phone number in any cell.
- [ ] The opening tab read after the change.
- [ ] The file lives in the folder of the configuration, outside every shared tree.
