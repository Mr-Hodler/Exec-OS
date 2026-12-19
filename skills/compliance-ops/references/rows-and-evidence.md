# Obligation rows, status and evidence

**Read this before** writing or changing a row of `Obligations` or `Evidence`, in any mode.

## 1. One row per obligation

- `Obligation`: what must be done, as a short imperative. One duty per row: a law is not a row.
- `Area`, `Entity`: one of the nine areas; the company of the group it binds.
- `Rule`, `Read on`: the article and the source by name, read now. A contract clause or a framework control where that is the origin. Unread: `not verified` and the address to open.
- `Requires`: one plain line: what, how often, by when after which event. Never the article pasted.
- `Owner`: a role.
- `Evidence`: computed, the `current` rows of `Evidence` that name this obligation.
- `Next check`: one year ahead by default, the rule's own period when it recurs sooner, or the date a known change takes effect.
- `Framework`: the controls it also satisfies, by identifier.
- `Note`: the fact that switches it on; the reason for `not applicable` and who confirmed it.

The same rule gets its row in `Sources watch` (`law-watch.md` §1).

## 2. Status

- `met`: done, and it can be shown. Needs at least one `current` evidence row.
- `partly`: some of it done, or done and not provable. What is missing goes in `Note`.
- `not met`: required and not done. Needs an owner and a date, and a row in `Risks` when a sanction or a licence is at stake.
- `not assessed`: may apply; a fact or the rule is missing. The open question goes in `Note`.
- `not applicable`: read and found not to apply. Needs the reason and who confirmed it; counsel for anything on a licence.

A status never improves because someone said so: the statement is `to document` and the row waits for its evidence.

## 3. Evidence

One row per item: what it is, the obligation it serves (its exact name), what it proves, where it is kept, owner, date, `Valid until`.

- **A policy proves intent; a record proves practice.** Where both exist, both are rows; a policy alone leaves the obligation `partly`.
- Good evidence is dated and made by the process itself: a signed agreement in the contract register, minutes, a system export, a log, a training record, a report of `security-audit-ops`, a filing receipt.
- `Where` names the place (a register and its tab, a folder). The file is not copied, and nothing restricted is pasted into a cell.
- Past `Valid until`, the obligation falls back to `partly` on the next run.

## Checks for this file

- [ ] Each row one duty, with article, source, date read, owner and `Next check`.
- [ ] No `met` without a `current` evidence row; every `not applicable` with its reason.
- [ ] Every evidence item names its obligation exactly, and where it is kept.
- [ ] No file copied, nothing restricted in a cell.
