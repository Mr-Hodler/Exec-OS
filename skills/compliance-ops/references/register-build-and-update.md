# Building and updating the register

**Read this before** any mode writes to `compliance-register.xlsx`: the first build, and every row added or changed after it.

## 1. Building it

`scripts/build_compliance_register.py`, standard library and `openpyxl`.

```
python3 build_compliance_register.py --out compliance-register.xlsx --company "<name>"
python3 build_compliance_register.py --out compliance-register.xlsx --data rows.json
python3 build_compliance_register.py --template
python3 build_compliance_register.py --selftest --recalc
```

- `--template` prints the JSON to fill: `company`, `last_run`, `facts`, and one list of rows per tab with the words each list accepts.
- The script refuses to overwrite an existing file without `--force`, checks every word, date and score, and stores text as text: a cell that begins with `=` in what was read never becomes a formula.
- `--as-of` fixes the date for a test or a dated copy. `--rows` sets how many rows carry formulas (300 by default).
- The same arguments and `--date` give the same file, byte for byte.

## 2. Updating in place

After the first build the file is never rebuilt: people may have typed in it.

```
python3 build_compliance_register.py --update compliance-register.xlsx --data rows.json
python3 build_compliance_register.py --update compliance-register.xlsx --data rows.json --write
```

1. Put in `rows.json` only the rows and fields that change. A row is found by its first cell (the obligation, the request, the risk, the rule); a name not found is a new row in the first empty line. An empty string clears a field.
2. Run without `--write`: the plan lists every cell, old value to new. Show it (`standards/safe-operation.md` R5).
3. On the user's go, run with `--write`.
4. At the end of every run that changed something, set `last_run` to today.

A row is closed by its status, never deleted. A register kept natively in an online sheet is edited there, cell by cell, with the same plan shown first; the look is applied in place.

## 3. Before delivering

Open the file, or its recalculated copy: the state line reads as a sentence; no cell shows an error; the counts in `Needs you` match the tabs; the grid shows the open risks; three status cells show their chip; one column filters.

## Checks for this file

- [ ] Built by the script, or updated through `--update` with the plan shown before `--write`.
- [ ] Nothing deleted; a row closed by its status.
- [ ] `last_run` set at the end of the run.
- [ ] The recalculated file opened and read before delivery.
