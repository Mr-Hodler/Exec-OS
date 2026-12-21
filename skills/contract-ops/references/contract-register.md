# The contract register

**Read this before** the Register mode: on every signature, at the quarterly check, and the first time over everything already signed. This file is the workbook. What is extracted from a signed contract and where it goes is `signed-terms.md`.

## 1. The file

`contract-register.xlsx`, in `06-legal/contracts/` or the folder the user names. Tier **internal**. House look (`standards/print-and-build.md`). Tabs: `Contracts at a glance` (`opening-tab.md`) · `Contracts` · `Terms` · `Defects` · `Deviations` · `Notes`.

**An existing `corporate-live-terms.xlsx` is this register under its old name.** Its `Terms` and `Defects` rows stay; the missing tabs and columns are added in place; `Terms to act on` is replaced by `Contracts at a glance`; the new name is applied on a go (`standards/safe-operation.md` R5). Never two registers.

## 2. `Contracts`: one row per signed document

| Column | Holds |
|---|---|
| `Counterparty` · `Entity` | as in the signature block · which company of ours signed |
| `Type` · `Family` | the document · `NDA`, `people`, `customer`, `supplier`, `licence`, `partner`, `other` |
| `Sent` · `Signed` · `Start` · `End` | dates; an end with no date is `open` |
| `Renewal` | `automatic`, `by agreement`, `none` |
| `Notice` · `Unit` | the notice period as written: a number, and `days` or `months` |
| `Notice by` | **computed, never typed**, the last day to give notice: `=IF(Unit="months",EDATE(End,-Notice),End-Notice)` |
| `Lead` | days of warning wanted: from the profile, else the house default of the `Calendar` kind (`corporate-legal/references/calendar.md` §3) |
| `Owner` · `Status` | the role that acts on the dates · `draft`, `out for signature`, `in force`, `expired`, `terminated`, `superseded` |
| `Data` · `Filed` · `Amends` | `yes` when personal data is processed · a link on the document's name · for an amendment, the row it changes |
| `Conf` `IP` `DP` `AI` `Sys` `Pol` `Exit` `NC` `NS` | people rows only (`people-protections.md` §5); `elsewhere` as `protections-signed-apart.md` §4 |

Helper columns at the right end feed the opening tab (`opening-tab.md` §2).

- **The notice deadline is the date that costs most when missed.** It is a formula on every row with a notice period, and how notice must be given (form, address) is a `Terms` row: notice in the wrong form is no notice.
- **After an automatic renewal** `End` moves to the end of the new term and the old date is noted. A renewal nobody decided is reported first.
- An amendment is its own row; the terms it changes are updated in `Terms` with `superseded by`.

## 3. `Terms`: one row per term in force

| Column | Holds |
|---|---|
| `Term` | what was agreed, one plain line |
| `Contract` · `Clause` | the `Contracts` row · the clause number |
| `Type` | `commercial`, `posture`, `obligation` (`signed-terms.md` §1) |
| `Binds until` | a date, a condition, or `open` |
| `Who needs to know` | the skill or role that would otherwise decide this again |
| `Handed to` · `Handed on` | blank means waiting |
| `Status` | `in force`, `expired`, `superseded by <document>` |

## 4. `Defects` and `Deviations`

| Tab | Columns | One row per |
|---|---|---|
| `Defects` | `Document` · `Clause` · `Words around` · `Kind` · `Fix` · `Owner` · `Status` (`open`, `fixed by <document>`, `accepted by <role>`) | finding of the placeholder scan, or other defect of a signed document (`signed-terms.md` §4) |
| `Deviations` | `Contract` · `Clause` · `Our position` · `Accepted` · `Approved by` · `Date` | time a signed contract departs from the playbook; counted per clause each quarter (`playbook.md` §4) |

`Notes`, last: what each tab is for, the status words, the list values.

## 5. First run

1. List every signed document in the folders the user names. Documents another skill owns (a round's, the corporate ones, a company sale) are left to their owner.
2. Read each; write its `Contracts` row and its `Terms` rows; scan it.
3. An image with no text is `not read`, listed with what it needs.
4. Report: found, read, not read, defects, terms waiting to be handed over.

## 6. Every quarter, and on every signature

| Check | Result |
|---|---|
| each `Status` against today's date | `expired` where `End` passed with no renewal; a contract still performed after its end is a defect |
| renewals that passed | `End` moved, the unnoticed ones reported |
| `Terms` past `Binds until` | `expired`, and the skill it was handed to is told |
| hand-overs with no `Handed on` | listed |
| `Defects` still `open` | listed with their age |
| `Deviations` by clause | counted for the playbook |

What is inside its lead time is a line in **Needs you**. The opening tab is recalculated and looked at.

## Checks for this file

- [ ] One register; an old `corporate-live-terms.xlsx` carried over in place, renamed only on a go.
- [ ] `Notice by` a formula on every row with a notice period; the form of notice recorded.
- [ ] Every term has a clause, a type, `Binds until` and `Who needs to know`.
- [ ] First run reported with found, read and not read.
- [ ] No pay or personal data in `Terms` or on the opening tab.
