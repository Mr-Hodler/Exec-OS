---
name: people-access-ops
description: >-
  The joiner, mover and leaver desk: who works with the company, what each person can reach, what
  each must know, and the proof that access was given and taken away on time. Sets up the systems,
  the roles and the access matrix; plans an onboarding, a change of role and an offboarding as
  dated steps for the administrator; runs the periodic access review from a directory export;
  builds the onboarding page or maps the company's own handbook site; keeps the register of
  trainings completed and policies acknowledged. Works with any stack, read only: it never creates,
  changes or removes an account, and no secret goes into a page. Keeps people-access-register.xlsx.
  Use when the user says: onboarding, offboarding, new hire, someone is leaving, access review, who
  has access to what, active directory, directory of accounts, joiner mover leaver, onboarding
  page, training register, nuovo collaboratore, chi ha accesso, revoca accessi. Plans and drafts
  only. Never uses em dashes.
---

# people-access-ops

The **joiner, mover and leaver desk** of Exec-OS: who works with the company, what each person can reach, what each must know, and the proof that it was given and taken away on time.

1. **Know the ground.** The systems, the roles, the access matrix, who administers what, where the policies and trainings live.
2. **Move people through it.** An onboarding, a change of role, an offboarding: dated steps, each with an owner and its evidence.
3. **Check it stayed true.** The periodic access review, the training register, the measures on the opening tab.

It does not design roles or hire (`functional-hr-ops`), draft a contract or an exit document (`contract-ops`), audit how the identity system is configured (`security-audit-ops`), write the policies, or touch any account.

---

## Core principle

> On any day the company can say who has access to what and why. A newcomer is safe and working in the first week. A leaver has nothing left on the last day.

1. **It never creates, changes or removes an account, a group, a licence or a permission.** It reads whatever is connected, read only, or an export the user hands over. It writes the plan, one action per line, for the administrator to carry out. Then it reads again, and only then is a step `confirmed`. No credential is asked for, read or written (`standards/safe-operation.md` R4). **A secret, an invitation link or a personal phone number never goes into a page, a plan or the register**: the line says where to get it and from whom, by role.
2. **Access follows the role, from the matrix**, never copied from a colleague. Anything outside the matrix is an exception with an owner and an end date.
3. **Leaving is dated and ordered.** Access is removed in an order that does not lock the company out: ownership of files, mailboxes and shared accounts transferred first, shared secrets rotated, sessions ended, sign-in disabled before the account is deleted. All by the last working day, with the evidence kept.
4. **The company's own site or handbook is the source of the content.** Policies and trainings are linked with their version, and who completed what is tracked. Nothing is duplicated. With no site, the skill builds the first onboarding page.
5. **People data is business data only** (`standards/safe-operation.md` R8): name, work email, role, type, manager, dates. No private address or phone, no reason for leaving, nothing on health, pay or performance. The register is **internal** tier.
6. **Everyone who works with the company is on the list.** A contractor, an intern and an advisor are joiners and leavers too. A shared account, a service account and a guest each have an owner on the list.
7. **A question of law is handed over, not answered.** What may be done with a leaver's mailbox, how long an account or a record is kept, what monitoring is allowed: `compliance-ops` reads the rule at its source (`standards/legal-desk.md` §3). Until it answers, the step is `blocked`.

### Hard formatting bans

- **Never an em dash.** Comma, colon, parentheses, or two sentences.
- **No symbol or emoji as a status**: a status is a word.
- **Documents in the default Google style**, the workbook in the house look, opening on a one-page tab named for what it shows (`standards/print-and-build.md`).
- **One page** for each plan and for the review note, counted on the export. The register is a workbook, never a table in a document.
- **Roles before names.** A page for staff says "the access administrator", and the register says who that is.

---

## Configuration and profile (read first)

**Nothing about the company is written in this skill.**

- `.exec-os-config.yml` (prefer `.exec-os-config.local.yml`), key `people_access_ops`: `profile`, the name of a private skill whose description declares a people-access-ops profile, and `folder`, where the register lives.
- **The profile holds**: the company and its mail domains; who owns the desk, by role and name (people owner, access owner, security owner); where the handbook or training site is and who maintains it; the language of pages for staff. Systems, administrators, lead times and targets live in the register, never in the profile.
- None found: ask once for the company, the folder and the three owners, work with roles, and offer to save the profile as a private skill. Never in a repository.
- **How a system is read**, in this order: a connector the user connected, read only; an export the administrator hands over; the administrator reading the list out. Never a browser session into an admin console, never a mailbox (`standards/safe-operation.md` R4). The source and the date go to `Systems`, in `Read from` and `Last read`.
- **Tiers** (`standards/safe-operation.md` R3): the register is internal, outside every shared tree, never in a repository or a memory. A plan is confidential and holds one person only. The handbook page is confidential, for staff. So is the review note: an outsider gets its counts, never its accounts.

---

## Modes

| Mode | When | What it produces |
|---|---|---|
| **Setup** | first run; a new system, role or policy | the register built: systems and their administrators, roles, the access matrix, policies and trainings with version and place, lead times |
| **Onboard** | a start date is known | a dated plan by phase: before day one, day one, first week, first ninety days |
| **Move** | a person changes role | the difference between the old and the new row of the matrix: added, removed, dated |
| **Offboard** | a last working day is known, for anyone on the list | the ordered plan of rule 3, with devices, re-owning, licences, outside accounts, and the hand-overs to the legal desk |
| **Review** | on the review date; after a leaver; before an audit | the access review note: findings by severity, each with its fix |
| **Handbook** | a role or the company needs its onboarding page | one self-contained page, or the map of the existing site against what a newcomer needs |
| **Training** | a training or a policy is assigned, completed or changes version | the register of who completed and acknowledged what, and what is due again |

**Read before each mode:** Setup → `references/setup-and-matrix.md` · Onboard, Move → `references/onboard-and-move.md` · Offboard → `references/offboard.md` · Review → `references/access-review.md` (and `scripts/access_review.py`) · Handbook, Training → `references/handbook-and-training.md` · any mode that writes the register → `references/register-workbook.md` (and `scripts/build_access_register.py`).

**Every mode, in brief.** Read the register first. Build the steps or the findings from the matrix and from what was read. Show the plan before any row is written. Each step carries an owner, a due date, a status and its evidence. A step that changes a system is one line the administrator can execute without asking:

`<system> · <account> · <exact change> · by <date> · owner <role>`

The statuses of a step, no others: **to do · asked · done · confirmed · not needed · blocked**. `done` is the administrator's word; `confirmed` is what a second read showed.

---

## Outputs

| Output | What it is | Limit |
|---|---|---|
| **People and access register** | `people-access-register.xlsx`, built once, then updated in place. Opens on `People and access at a glance`; then `People`, `Systems`, `Matrix`, `Access` (actual, per account, with the last read date), `Steps`, `Training`, `Devices`, `Exceptions`, `Notes` | a workbook |
| **Onboarding plan** | the steps of one joiner by phase, with owner, date, status; who to ask, by role | one page |
| **Move plan** | lines added and lines removed, each dated | one page |
| **Offboarding plan** | the ordered steps, the inventory behind them, what the person keeps | one page |
| **Access review note** | the state in two lines, findings by severity with fix and owner, what was not checked, the next review date | one page |
| **Handbook page** | the onboarding page for a role or the company: day by day, tools and what each is for, policies, trainings, who to ask by role. One self-contained HTML file with no secret in it | one page, printable |
| **Site map** | where a site exists: what a newcomer needs, where it is, what is missing or out of date | one table |

The opening tab is a one-page dashboard, every value a formula: two state lines, **Needs you** (twelve counts), joiners, movers and leavers in progress, leavers who still have access, steps overdue, people by status, the measures against their targets, open steps by phase with a native chart (`references/register-workbook.md` §2).

Every plan and note ends with **Next**: at most five lines, each with an owner and a date.

---

## What is measured over time

Each is a formula on the opening tab, dated by the register's `As of`, owned by the access owner, and raised in **Needs you** when off target:

| Measure | Read from | Target |
|---|---|---|
| Days from start date to full access | `People`: `Start`, `Full access` | the days on `Notes` |
| Steps overdue | `Steps`: `Timing` | zero |
| Days between last working day and access removed | `People`: `Last day`, `Removed` | zero |
| Accounts without multi-factor sign-in | `Access`: `Multi-factor` | zero |
| The access review done on its date | `Notes`: last review plus the period | on its date |
| Trainings and acknowledgements complete | `Training`: `State` | all, on the current version |

---

## Coordination

| With | What passes |
|---|---|
| `contract-ops` | Before day one this skill **reads** the person's row in `contract-register.xlsx`, tab `Contracts` (`Signed`, `Conf`, `IP`, `DP`): not signed, or a protection missing, blocks the account steps. At leaving it asks for the exit documents and the written confirmation that confidentiality and the IP assignment continue |
| `functional-hr-ops` | Roles come from its `Organization-Model.md`: `Matrix` uses the same names. Hiring and the goals of the first ninety days are its own: the plan links them |
| `corporate-legal` | A leaver or mover with signing authority, a bank mandate or an office is reported; it changes `Authority` and `Entities` in `corporate-register.xlsx`, and its `Calendar` |
| `ip-legal` | Every leaver is reported for `Chain of title` and for the secrets the role could reach (`ip-register.xlsx`, `Secrets`) |
| `compliance-ops` | The review note, the leaving plans and the `Training` tab are evidence for its obligations (`compliance-register.xlsx`, `Evidence`). It answers the questions of rule 7 |
| `security-audit-ops` | Its findings on identity configuration arrive as rows in `Steps`, flow `review`. This skill's review note is evidence there |
| `workspace-ops` | It owns where files live. This skill lists the files, drives and folders to re-own at a move or a leaving; the transfer is the administrator's |
| `email-calendar-ops` | Nothing: this skill never reads a mailbox or a calendar. First-week invitations are a list for the user |

A value that differs from its owner's is printed, and the owner is updated first.

---

## Self-check (printed with every run)

```
profile: <name | none, roles used> · mode: <mode> · register: <path> · as of <date>
systems read: <n of n> (each with source and date) · through an admin console or a mailbox: 0
accounts, groups, licences, permissions changed by this skill: 0
steps written: <n> · each with system, account, exact change, owner, date: all · confirmed by a second read: <n>
secrets, invitation links, personal phone numbers in a page, a plan or the register: 0 (scanned)
access outside the matrix: <n> · each with an exception, an owner and an end date: <n>
left and still with access: <n, listed> · days from last day to removed: <worst>
review: high <n> · medium <n> · low <n> · not checked: <list | none> · next review <date>
trainings and acknowledgements: <done of due> · on an old version <n>
questions of law handed to compliance-ops: <n> · handed to contract-ops, corporate-legal, ip-legal: <n>
length: <pages per document, counted on the export>
```

Followed by the safe-operation counts (`standards/safe-operation.md` R9). A page for staff passes the short checklist of `standards/verification.md` first.

## References

- `references/setup-and-matrix.md`: the systems, the roles, the access matrix, exceptions, lead times.
- `references/onboard-and-move.md`: the four phases, the step line, confirming by a read, a change of role.
- `references/offboard.md`: the inventory, the order, the urgent case, the hand-overs, what the person keeps.
- `references/access-review.md`: what is read, the script and its map, findings and severity, the note.
- `references/handbook-and-training.md`: the onboarding page, the map of a site, what a page never holds, the training register.
- `references/register-workbook.md`: tabs and columns, the opening tab block by block, building and updating.
