# The access review

**Read this before** the Review mode. The review compares the people who should have access with the accounts that exist, one system at a time, and ends in one page.

## 1. When

On the date `Notes` gives (the last review plus the period); after every leaving, for the systems that person used; before an audit or a diligence; after a security incident.

## 2. What is read

For each system on `Systems`, a fresh list of its accounts: a read-only connector, or an export the administrator hands over (CSV or JSON). An export holds people's data: it is read in the working folder and removed when the note is delivered (`standards/safe-operation.md` R5). A system that cannot be exported is read out by its administrator and marked so. A system not read is **named in the note as not reviewed**, never left out.

Per account: the account, the person or email, active or not, the last sign-in, multi-factor on or off, admin or not, the groups, the type (person, shared, service, guest). A column the export lacks is a check not run, and the note says so.

## 3. The script

```
python3 scripts/access_review.py --people people-access-register.xlsx \
    --directory export.csv --system "Directory" --map map.json --rows review-rows.json
```

- **`--people`**: the register (`People`, `Matrix`, `Exceptions`, `Access` and the days on `Notes` are read), or a CSV of people. With a CSV the matrix and the exceptions are not checked.
- **`--map`** fits any export: which column is which, and which words mean active, on, admin, guest, shared, service. Start from `scripts/directory-map.example.json`. **A word the map does not know stops the run**: add it, never guess it.
- **`--system`**: the name on `Systems`. Without it the matrix check is skipped.
- **`--domains`**: the company's mail domains. An account outside them is a guest.
- **`--rows`** writes what was read as `Access` rows and one `Steps` row per high or medium finding, for `build_access_register.py --update`.

Exit code 1 when a finding is high. The script signs in nowhere and changes nothing.

## 4. Findings and severity

| Severity | Finding |
|---|---|
| **high** | a person who left, account still active; an administrator without multi-factor sign-in; an administrator account with no person; admin where the matrix gives less |
| **medium** | an account with no person; no multi-factor sign-in; access the matrix does not give; a shared account with no owner; a guest who is admin or unused; an exception expired or with no end date; an administrator account unused |
| **low** | a guest; a service account; a shared account with its owner; an account unused for the period, or never used |
| **info** | each administrator; access under a live exception |

The script prints the fix beside each finding, worded for the administrator. A leaver's account follows the leaving order (`offboard.md` §3), starting today.

Two things the script cannot see are checked by hand and written in the note:

- **Access given outside the directory**: a document shared with a private address, an invitation to a single tool, a key handed over. Asked of each administrator.
- **What each group really opens.** The matrix trusts a group's name. Whether the group grants more is a finding of `security-audit-ops`, which arrives here as a step.

## 5. The note, one page

1. **The state in two lines**: systems reviewed of how many, accounts read, findings by severity, the date.
2. **Findings**, high then medium, one line each: the account, what is wrong, the fix, its owner, its date. Lows and infos as counts.
3. **Not checked**: systems not read, columns missing, a hand check not done.
4. **Since the last review**: findings closed, findings still open with their age.
5. **Next**: at most five lines, with the next review date.

The note is confidential and names accounts. For an auditor or a customer, `compliance-ops` passes the counts, the date and the fact that it was done.

## 6. After the review

1. The plan of `build_access_register.py --update` is shown, then written: `Access` rows with their `Last read`, and the fixes as steps, flow `review`. Each step gets an owner and a due date before it is handed over.
2. An account on `Access` that is no longer in the export gets its `Removed` date only when the administrator confirms it was removed, not renamed.
3. `Systems`, `Last read` is set for each system read.
4. **`Last access review` on `Notes` is set when the note is delivered**, not when the script ran.
5. The note is filed as evidence for `compliance-ops` (`compliance-register.xlsx`, `Evidence`).
6. Each fix is confirmed by a new read. A high finding is read again within the week, not at the next review.

## Checks for this file

- [ ] Every system on `Systems` reviewed, or named as not reviewed.
- [ ] Exports read in the working folder and removed; no account changed.
- [ ] Unknown words added to the map, never guessed; checks not run listed.
- [ ] Each finding with severity, fix, owner and date; the two hand checks done or listed.
- [ ] Rows written by `--update` after the plan was shown; `Last read` and `Last access review` dated.
- [ ] The note is one page and filed as evidence.
