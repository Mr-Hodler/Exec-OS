# Explain and Vertical: the two documents written on request

Read when the mode is E or F: before resolving a unit of work, choosing the changes that carry it, or writing either document. The unit is resolved with `references/discovery.md`, section 2.

Both live in the repository, both point into the code instead of copying it, and both are short: a reader finishes one in ten minutes.

**Tiers** (`references/safe-operation.md`). Both are open tier by default, so they may sit in a public repository, with three limits. A secret or a variable is named in a private repository and referred to by its role in a public one; where it is kept is written in neither. A security defect met while writing is a finding: it goes to the security register (`security-register.json`, beside the internal dossier) and the document says only that one was recorded. A vertical on sign-in, permissions, payments or the deploy path is internal tier: private repository, or an annex of the internal dossier. In a vertical, gaps in tests or in failure handling that weaken security go to the security register, with a count in the document.

## Explain (mode E): `docs/milestones/<id>.md`

A unit of work is whatever the team calls one: a milestone, an epic, a release or tag, a sprint, a phase, a pull request, a range of commits or dates. **Every unit resolves to a commit range and a set of issues and pull requests** before a word is written (`references/discovery.md`, section 2): `scripts/repo_facts.py --since <from> --until <to> --unit` gives the range, its dates and size, the areas touched, the references found in the commit subjects, and the ten commits that weigh most, from which the three to seven that carry the unit are chosen by reading them. The file takes the team's own identifier (`docs/milestones/M1.md`, `M2.md`, `v1.4.md`, `epic-<name>.md`). Header line: unit by its name in plain words (the one on the `Roadmap` tab of the backlog workbook where it exists), state (planned, in progress at <date>, closed on <date>) with progress read from that tab (`references/documents.md`, section 10), how it was resolved. The key goes in the table of section 1, not in the title or the sentences.

| # | Section | Content |
|---|---|---|
| 1 | In one line | What the product can do after this unit that it could not do before. Then a small table: key, dates (each fixed or target), range, pull requests, commits, files changed, lines added and removed, people |
| 2 | Why it existed | The goal **quoted from its owner** (the "In plain words" line of the `Roadmap` tab and, for a gate, what must be true to pass it; else the tracker milestone or the plan) with the link. No stated goal: say so, and label the goal read back from the code as an inference |
| 3 | What changed, by area | Area of the system (the components of the system model or the top-level folders) · what it does now · pull requests. An area untouched is not listed |
| 4 | The changes that carry it | Three to seven commits or pull requests, each with what it did and why it mattered. **The rest are counted, never listed**: "34 further commits: tests, dependency updates, formatting" |
| 5 | Decisions taken | The rows of the decisions log dated inside the range, and any decision visible only in a pull request discussion, now written into the log. A product decision recorded by its owner is cited by its identifier, not restated |
| 6 | Data and interfaces changed | Migrations, schema or contract changes, new or removed endpoints, configuration and environment variables **by name only** (by role in a public repository), anything a consumer or an operator must do |
| 7 | Tests and checks | What was added, the state of the pipeline at the closing commit, what review found (a security defect as "one finding recorded"), what was not tested |
| 8 | Left out or deferred | What was in the goal and did not enter, with where it went (issue, next unit) |
| 9 | How to verify | The commands or the steps that show it working, on which environment |
| 10 | Links | Issues, pull requests, release, the dossier chapters and the verticals this unit touched, the previous and the next unit |

Rules:

- **Choosing the changes that carry it.** In this order: a change that introduced a new entry point, entity, store or external dependency; one that changed a contract or a migration; one that a later change in the same unit depended on; one the review discussed at length. Size alone is never the criterion: a generated file can be the largest diff.
- **Reverts and reworks are part of the story.** Something merged and reverted inside the unit is said in section 4 or 8, not hidden by the net diff.
- **Tiers.** In a public repository a secret or a variable is named by its role, not its name. A security defect met while writing goes to the security register (SKILL.md section 8); the document says only that one was recorded.
- **No judgement on people.** The document says what changed, not who was slow.
- **Words, not codes.** Milestone and issue keys stay in their own column (section 1, the Links table, the index); sentences name the unit and the issues in plain words. "Closed with CORE-07 and CORE-09" becomes the two things they did, with the keys in the table.
- **The index.** `docs/milestones/README.md`: one row per unit, in order, with key, name in plain words, dates, state (from the `Roadmap` tab where it exists), the one line of section 1 and the link.
- **A planned unit** has no code section: it says "nothing merged yet" and lists what the plan holds.
- **A unit still open** (in progress) is rewritten in place at each run, with its date in the header; when it closes, the header changes and nothing else is duplicated.
- **A batch** ("write M1 to M4") is done oldest first, so each document can link to the one before.
- **The milestone report (mode C) links here.** Its section 2 becomes the one line and the table of section 1, plus the link.

## Vertical (mode F): `docs/verticals/<topic>.md`

One topic, followed through every layer it touches, for a reader who needs one thing whole: authentication, payments, one entity's life, the deploy path, one integration, one feature end to end.

| # | Section | Content |
|---|---|---|
| 1 | Scope | The topic in two lines, and what is deliberately out |
| 2 | The path through the system | One sequence or flow diagram, from the entry point to storage and back, drawn from the system model where it exists: `build_system_view.py <model> --mermaid all --focus <item> --depth 2` gives the neighbourhood of the item the topic starts from |
| 3 | Where it lives | Layer · file and function · what it does there. Pointers by path and name |
| 4 | Data | What is read and written, in which store, what is personal data, how long it is kept |
| 5 | Rules and edge cases | The rules the code enforces, each with its pointer; what happens at the limits |
| 6 | Configuration and secrets | What must be set, per environment: by name in a private repository, by role in a public one. Never a value, never where a secret is kept |
| 7 | Failure modes | What can fail, what the user sees, what is logged, which alert fires. A failure that opens a way in is a finding, recorded in the security register and counted here |
| 8 | Tests | What covers it, and the gaps. A gap on an authorisation or a payment path is a finding, counted here |
| 9 | History | The units of work that shaped it (links to their Explain documents) and the decisions |
| 10 | Open points | With owner where there is one |

Rules:

- **A vertical is written when a reader needs the topic whole** and it is spread over three or more places. One file that already explains itself gets a link, not a document.
- **Pointers, never copies.** A function is cited by path and name; code is quoted only where three lines explain more than a paragraph.
- **It cites the dossier, it never restates it.** Chapter 6 owns the data model, chapter 8 the roles, chapter 10 the security findings. A vertical takes the slice it needs by reference. Where a dossier chapter already covers the topic in full, no vertical is written: the reply gives the chapter.
- **It expires.** The header carries the commit it was verified against. A later run that finds the cited functions moved or changed marks the vertical stale in the index until it is rewritten.
- **The index.** `docs/verticals/README.md`: one row per topic, with the commit it was verified against and whether it is current or stale.
- **Typical topics**, as examples only: sign-in and sessions, permissions, payments and billing, one entity from creation to deletion, the path of a deploy, one external integration, notifications, background jobs, search, import and export, how errors are handled.

## Check lines

Printed in the self-check of SKILL.md section 14, never assumed: `unit explained` (identifier, range, changes that carry it, where the goal was quoted from), and for a vertical `tiers` (an internal-tier topic written only in a private repository or the internal dossier).
