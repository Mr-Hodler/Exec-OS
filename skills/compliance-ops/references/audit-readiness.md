# Audit readiness

**Read this before** the Audit mode: a certification against a security or privacy framework, a customer's audit under a contract, an inspection, or a compliance section of a diligence.

This skill says what will be asked, what exists and what is missing. The room where the evidence is shown is built by `data-room-ops`.

## 1. Name the examiner and the scope

| Examiner | First step |
|---|---|
| A certification or attestation auditor | the framework, its current edition, and the kind of report: a design at one date, or operation over a period |
| A customer, under an audit clause | the clause in `contract-register.xlsx`, `Terms`: what may be audited, how often, with what notice, at whose cost |
| An authority | counsel first (`disputes-and-notices.md`); this mode only prepares what counsel asks for |
| An investor, a lender or an acquirer | `data-room-ops` leads, with `funding-round-ops` or `ma-ops`; this skill supplies its part |

Then the scope, in three lines: which entities, which systems and services, which date or period, and what is out. A scope nobody wrote down grows during the audit.

## 2. The control list

- Taken from the framework's **current official edition**, obtained by the user from its publisher. Many are licensed: the text is never copied into the register or a repository. A row cites the control by its identifier and a title in our own words.
- Each control maps to a row in `Obligations` through the `Framework` column. A control with no row gets one, area `Security frameworks`.
- **Map once, reuse.** One obligation often satisfies controls of several frameworks and a legal duty: its `Framework` cell lists them all, and its evidence is collected once.
- A customer's contractual security promises are controls too, with the clause as the rule.

## 3. Evidence per control

Two things are asked per control, as separate rows in `Evidence`:

| | Shows | Typical items |
|---|---|---|
| **Design** | the control exists and is assigned | a policy or procedure in force, with owner and approval date; a configuration; a contract clause |
| **Operation** | it was actually done, across the period | dated records: access reviews, change approvals, onboarding and leaving checklists and training records (`people-access-register.xlsx` of `people-access-ops`: `Steps`, `Training`, and its access review note), incident logs, restore tests, supplier reviews, meeting minutes |

- For a period report, operation needs records spread over the whole period. A control that started late is evidenced only from that date: say so, do not backfill.
- Where the examiner samples, note the population (how many events in the period) so a sample can be drawn.
- Sources: reports of `security-audit-ops` and `pentest-ops` for technical controls; `corporate-register.xlsx` for governance and insurance; `contract-register.xlsx` for suppliers; people records for joiners, leavers and training; this register for legal duties.
- Status, `Valid until` and what counts as evidence follow `rows-and-evidence.md`.

## 4. Gaps and the plan

A control is `met` only with design and operation both evidenced; evidence for part of the period is `partly`. Gaps are ordered by what they block:

1. a control whose absence prevents the report or the certificate;
2. a control that exists and cannot be shown: evidence to produce;
3. a control to design from nothing.

Each gap gets an action, an owner and a date in `Obligations`. A technical fix goes to its owner; this skill tracks the date and the evidence.

**The calendar is counted backwards from the audit date**: the evidence freeze, an internal dry run where every control owner shows the evidence to someone else, the time to close what the dry run finds. For a period report the first day of the period is the day the controls must already be running: read in the framework how long the period must be.

## 5. The readiness note

One page:

1. **Verdict**: `ready`, `ready with gaps` or `not ready`, with the examiner, the framework and edition, the scope and the audit date.
2. **Counts**: controls `met`, `partly`, `not met`, by formula from the register.
3. **The gaps that matter**, five at most: control, what is missing, owner, date.
4. **To prepare**: documents to collect, people who will be interviewed and on what, walkthroughs to rehearse.
5. **Dates**: freeze, dry run, audit.
6. `Next`, `What counsel must confirm`, the closing line.

The full list of evidence per control stays in the register and is handed to `data-room-ops` as its request list.

## 6. During and after

- Questions from the examiner are logged and answered through `data-room-ops`. An answer states what the evidence shows, never more.
- A finding becomes a row: the obligation reset to `partly` or `not met`, and a `Risks` row when a contract or a customer depends on the result.
- The report or certificate is an `Evidence` row with `Valid until`; the next surveillance or renewal date goes to the corporate `Calendar`.

## Checks for this file

- [ ] Examiner, framework edition, scope and date written before any mapping.
- [ ] Every control mapped to an obligation; no framework text copied.
- [ ] Design and operation evidenced separately; the period covered stated honestly.
- [ ] Gaps ordered by what they block, each with owner and date; the calendar counted back from the audit.
- [ ] One page; the evidence list handed to `data-room-ops`, no file copied.
