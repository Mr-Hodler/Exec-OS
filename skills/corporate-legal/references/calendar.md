# The corporate calendar

**Read this before** the Corporate calendar mode, and before any mode or any other legal skill writes a date.

## 1. One calendar for the legal desk

**Every dated legal obligation of the company is a row of `Calendar`** in `corporate-register.xlsx`, whichever skill found it (`standards/legal-desk.md` §10). The fact behind the date stays with its owner (the contract register, the `Insurance` tab, the IP register); the calendar holds the date, the action and who acts, and cites where it comes from.

## 2. A row

- `What`, `Kind`, `Entity`: the obligation in a few words, its kind (§3), the company it binds.
- `Date`, `Lead (days)`: the day it must be done by; how long before it must be on the table.
- `Owner`, `Action`: one person or role; what has to be done or decided.
- `Basis`: the article, clause or resolution that sets the date. **Empty means the date is our own target.**
- `From`, `Repeats`: the skill that wrote the row; `none`, `monthly`, `quarterly`, `yearly`.
- `Status`, `Done on`: `open`, `done`, `dropped`.

`Timing` is computed: `later`, `due` (today is inside the lead time), `late`, `done`.

## 3. Kinds, and who writes them

| Kind | Examples | Written by | Lead, house default |
|---|---|---|---|
| `meeting` | shareholders and board meetings, the last day to send a notice | this skill | the notice period plus 30 days |
| `filing` | accounts, returns and changes to report to the register or an authority | this skill; `compliance-ops` for regulatory filings | 30 |
| `renewal` | a trade mark, a domain, a licence, a contract that renews | `ip-legal`, `contract-ops`, `compliance-ops` | 60 |
| `notice deadline` | the last day to give notice before a renewal; the end of an exclusivity or a lock-up | `contract-ops`, `partnership-ops`, this skill | 30 |
| `vesting` | a cliff, the end of an exercise window | this skill | 14 |
| `insurance` | a renewal, a duty to notify | this skill | 60; a notification 0 |
| `tax` | a return, a form for relief, the yearly reading of published rates, a ruling's condition | this skill | 30 |
| `intercompany review` | the yearly review of an agreement and its price | this skill | 30 |
| `gap` | a gap of the health check with its date | this skill | 14 |
| `other` | a closing condition, a diligence deadline, a payment under a deal | `funding-round-ops`, `ma-ops` | set by the writer |

The profile's lead times replace these. They are reminders, never legal deadlines.

## 4. Rules

1. **A date set by law is read**, with article and date read, in `Basis`. Unread, it is written as our best date with `Basis` = `not verified` and the address to open.
2. **A notice deadline is computed and written as its own row**, never left to be worked out from the renewal date.
3. **One owner.** A row with no owner goes to the user as a question before it is written.
4. **Repeating dates:** when a row is marked `done`, the next occurrence is written in the same run, as a new row. The done row stays.
5. **Nothing is removed.** A date that no longer applies is `dropped`, with why in `Action`.
6. **Other skills write only their own rows**, found by `What`, `Entity` and `From`, through `--update` with the plan shown first (`corporate-register.md` §2). A row written by another skill is never edited: a disagreement on a date is printed, and its owner corrects it.

## 5. Each run

Read the tab. Report under **Needs you** every `late` and `due` row with its action and owner. Ask what was done since the last run and mark it, with the date. A row `late` for a second run goes to the top, with the consequence of missing it read from its `Basis`.

Once a year, and after a health check, sweep for missing dates: every policy, intercompany agreement, tax row with a `Next check`, signed contract with a notice date, registered right, and meeting the articles require.

## 6. An older calendar

A `corporate-calendar.docx` from an earlier version is carried over, not rewritten:

1. `--docx-tables corporate-calendar.docx` prints its tables as rows.
2. Map each to the columns above; ask `Kind` and `Owner` where missing; show the mapping.
3. `--update` with the plan, then `--write` on the go.
4. The old document moves to `_OLD/<YYYY-MM>/` on a go.

## 7. Into a calendar tool

**Offer it, never do it unasked.** On a yes: the calendar the user names, private, no attendees, a reminder at the lead time, a neutral title ("Legal deadline, row 14"). The detail stays in the register. Each batch of entries needs its own go (`standards/safe-operation.md` R2); the register remains the source.

## Checks for this file

- [ ] Every dated obligation found in this run is a row with an owner, a lead time and a source.
- [ ] Dates set by law carry article and date read, or `not verified`.
- [ ] Notice deadlines computed and written as rows; repeating dates rolled forward.
- [ ] No row of another skill edited; no row removed.
- [ ] Calendar entries created only on a go, private, with neutral titles.
