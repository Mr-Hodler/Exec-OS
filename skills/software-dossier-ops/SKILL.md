---
name: software-dossier-ops
description: >-
  Writes and keeps the technical documentation of a software product from its repository, so a
  developer and a non-specialist both understand how it is built, where every piece of data lives,
  what works today, what is missing and what comes next. Four modes: full dossier (architecture,
  flows, data, roles, security, path to production), dated status update with a message ready to
  send, milestone report, repo sync of README, CHANGELOG.md, decisions log and version strings. The
  repository is the source, one visual document is the reading copy; every number comes from a
  command in the run; states are done, partial or missing. Use when the user says: report di
  sviluppo, dossier tecnico, documentazione tecnica, stato dello sviluppo, aggiornamento tech,
  architettura e flussi, cosa abbiamo fatto per il dev, changelog del repo, aggiorna il README,
  technical documentation, dev report, dev status update, document the architecture. Never changes
  application code. Never uses em dashes.
---

# software-dossier-ops

One place where a developer and a non-specialist both understand, at first read, how a product is built, where every piece of data lives, what works today, what is missing and what comes next.

Two homes, one truth:

- **The repository is the source.** Decisions, architecture notes and diagrams live there as Markdown and Mermaid, next to the code they describe.
- **The reading copy is one visual document per product** (a Google Doc by default), built from the repository, never typed by hand in parallel.

It works on any product, stack, host, language and team size.

**What it touches, and what it never touches.** It writes documentation: the docs folder, the README, `CHANGELOG.md`, the decisions log, the version strings and the reading copy. **It never changes application code, tests, CI configuration, infrastructure or secrets.** Where the code and a document disagree, the code is the fact: the document is corrected and the difference is reported. A defect found while reading is a finding in the report, not a fix.

**Configuration.** Where `.exec-os-config.yml` exists, read it first for the language, the platforms and the linked Founder-OS projects. Nothing in it is required: without it the defaults in this file apply. Shared rules: `standards/evidence-standard.md` (one source per fact, one subject per document), `standards/print-and-build.md` (readability floor, render before delivery), `standards/verification.md` (the short checklist before a message leaves).

## 1. Pick the mode

Ask nothing: infer the mode from the request, say which one you picked in the first line of your reply.

| Mode | When | You deliver |
|---|---|---|
| **A. Full dossier** | First documentation of a product, or "document everything" | Repo docs complete, one reading copy with all chapters, README and CHANGELOG aligned |
| **B. Status update** | "Where are we", "send an update to X", a dated snapshot between milestones | A short dated part ("Part 0, state at <date>") plus a message of at most 12 lines to send. It then replaces the current-state part of the full document |
| **C. Milestone report** | A milestone, version or sprint just closed | One historical part with the 12 fixed sections, appended to the full document; README and CHANGELOG updated |
| **D. Repo sync** | "Update the README", "write the changelog", after any merge that changes behaviour | README first screen, CHANGELOG entry, decisions log, version strings: all consistent |

Modes combine. B always ends with D. C always ends with B (the state changed) and D. A contains all of them.

## 2. Read first, ask last

Never ask what a file answers. Read in this order, stop when you have enough:

1. Decisions log (`docs/00-decisions.md`, an ADR folder, or equivalent), `CLAUDE.md` or `AGENTS.md`.
2. `README.md`, `CHANGELOG.md`, package and deploy configuration, CI workflows.
3. The code map: folders, entry points, data files and their own metadata, migrations, tests.
4. Git history since the last report: merged pull requests, tags, closed issues.
5. The existing reading copy and the project notes, if any.

**One product per dossier.** In a folder or an organisation that holds several products, list what belongs to this one before reading further; the others enter at most as a named dependency.

Ask the owner only for what no file holds: who reads the report, people and roles, legal entity, who owns accounts and DNS, dates promised to someone. If the owner is not there, state the assumption in the document and continue.

## 3. Fact discipline

These rules decide whether the report can be trusted.

- **Every number is produced by a command in this run.** Counts of files, tests, tables, issues, records, sizes, versions. If it differs from an older document, fix the older document and say so in the reply.
- **Keep the commands.** Each recurring figure is listed once in the repo docs with the command that produces it, so the next run measures the same way and a difference means the product changed, not the method.
- **Three states only:** done, partial, missing. "Partial" names what exists and what does not.
- **Say what was not done.** Example: "not a penetration test: production does not exist yet". An unexplained absence reads as an omission.
- **Decision versus proposal.** What the owner did not decide is labelled `to confirm`, with who took it.
- **Dates are absolute**, in the format the existing documents use (for example 22.11.2026), never "last week". Every part carries the date of its state.
- **Costs, limits, laws, prices:** verified in this run, with source and date. What cannot be verified is written as "Uncertainty: X / Reduce by: Y".
- **One source per fact.** A figure lives in one file; other places link to it or are generated from it.
- **No secrets, no real personal data** in examples, screenshots or logs. **A secret found in the repository or its history is reported to the owner at once as a security finding**, with file and commit, and never copied into the document or the reply.

## 4. Structures

Section and part titles below are the canonical names. They are written in the language of the document; a document that already has its own titles keeps them.

### 4.1 Full dossier (mode A): chapters

1. In one page: state table, key figures, three things to do now
2. Context: who uses it, which sources feed it, what leaves it and to whom (one diagram)
3. How it is built today (containers, components table)
4. How it will run in production (diagram, phases table)
5. Sequences: the two or three flows that explain most behaviour
6. Data: pipeline, files, entities, production schema, personal data and where it flows
7. Process, states and rules (state machine with time limits, scoring or business rules with pointers to the functions)
8. Users and roles (permission matrix)
9. Stack and libraries (today versus production), with the licence of the main dependencies and anything copyleft or commercial flagged
10. Security: tested, open findings with severity, remedy and when, not done
11. Going to production: phases, who does what, the pieces, accounts and who owns them, backup and restore, monitoring, limits and costs
12. Standards followed and where each chapter lives in the repo
13. Decisions and open items

Sources.

### 4.2 Status update (mode B): "Part 0, state at <date>"

Opening line: who it is for and what to read first. Then:

1. **In short**: a two-column table (repository and last merge, issues closed over total by milestone, what is being worked on now, code size, tests, environments, name or version) and one line that says it all.
2. **What exists today on the default branch**: area, what it does, issue or PR.
3. **Architecture**: one figure of the system today, then "rules the code always respects".
4. **Recent decisions that touch the code**: only those since the previous report.
5. **What is missing, by milestone**: content, state, what holds it back.
6. **Order of work**: numbered, with what can run in parallel.
7. **Next steps and owners**: step, owner, when.
8. **Risks and open points**: point, effect, how it is reduced. A single person who alone knows or holds something the product needs is a risk, named.
9. **Where to find what**: thing, path.
10. **How the work is done**: branch and PR rules, CI, who merges.

Target: four pages. It is a snapshot, not a history.

### 4.3 Milestone report (mode C): one historical part

Title "Part N, <milestone> (historical)". Twelve fixed sections, all present, an empty one says "nothing in this milestone":

1. In short (indicator table, what works today, what is needed from the reader)
2. Changelog of the milestone: date, issue and PR, what entered, what review or tests found
3. Tech stack and code structure
4. Architecture and flows (figures)
5. Database
6. Domain objects, states and permissions
7. Development process and CI/CD
8. DevSecOps: what is in place, gaps to close (gap, proposal, when), errors met and mitigations (error, cause, mitigation)
9. Decisions
10. Risks
11. Product requirements: done, partial, by milestone, excluded, missing non-functional requirements
12. Next steps, by owner

### 4.4 The message to send (modes B and C)

At most 12 lines, plain text, ready to paste in chat or email:

- line 1: the outcome in one sentence, with the date
- three to five lines: what changed, with numbers
- what is needed from the reader, with a date
- link to the document and to the repository

No greeting formulas, no recap of the process. **The skill drafts the message; the owner sends it.**

## 5. How an update folds into the full document

**The skeleton, in order:** the header sentence · the current-state part · the dossier chapters (4.1), the stable reference · the historical parts (4.3), one per milestone · sources.

- The document always has exactly one current-state part, first, dated. **In a fresh dossier that part is chapter 1 ("In one page").** The first status update replaces it with Part 0 (4.2), and from then on chapter 1 does not come back: one state table, one place.
- A new status update replaces the current-state part. The previous one is not kept as a second "current state": its lasting facts are already in the historical parts and in the changelog.
- A milestone report is appended among the historical parts, newest first or oldest first as the document already does. Never reorder old parts.
- The header sentence of the document says which part to read first and the date of each part.
- Superseded documents are marked in their title ("[Superseded by ... of <date>]"). Never trash, never duplicate.

## 6. Repo sync (mode D)

**README, first screen.** A reader who opens only the README must get, in this order: what the product is and for whom (two lines), state with date and version, one Mermaid diagram of how it works, one table "where each piece of data lives, today and in production, and who updates it", how to give people access, commands, index of the docs, link to the reading copy. Detail stays in `docs/`.

**CHANGELOG.md.** Newest first. One section per version or dated release, with groups Added, Changed, Fixed, Security, Removed. One line per change a user or a developer would notice, written as an outcome, with the PR number. Internal refactors go in one line or not at all. Never rewrite past entries.

**Decisions log.** One row per decision: number, date, decision, who took it. A changed decision is a new row, the old one stays.

**Version strings.** Find every place the version is written (package file, app footer, README, agent instructions) and change them together. Print the list in the reply. **The number itself is decided by the owner or the release process; this skill aligns the strings, it never picks the version.**

**Consistency check before commit:** version identical everywhere, counts in README equal to the counts produced in this run, every doc listed in the README exists, every Mermaid block renders.

**Git.** Branch, commit, pull request, checks green. Merge only if the owner asked for the push. Never force-push, never rewrite history. Commit messages in the language the repository already uses.

## 7. Figures

- Diagrams are Mermaid blocks inside the repo docs. The reading copy uses their rendered images: change the file, the picture changes.
- Keep each diagram under about 1000 px wide: a list inside one node with line breaks instead of many nodes, long chains split in rows, tall narrow diagrams placed beside their explanation.
- Render at 2x in a headless browser, read the error list, look at every image before using it. Where no browser is available, use the Mermaid command-line renderer; where neither works, say so and state which check was run instead.
- Minimum set: context, system today, system in production, one sequence for the main flow, data flow, state machine if there is one, path to production.
- Charts only where the data has magnitude: horizontal bars, one hue, value beside the bar, a source line under the chart. Three numbers are a table.
- Every figure has a numbered caption and is referenced in the text.

## 8. Building the document

1. Write the content from the repo docs, do not retype numbers.
2. Look: the owner's document template or brand tokens where they exist; otherwise neutral ink and grey with a serif body (Georgia or equivalent), never a colour that reads as a brand choice. Layout in both cases: A4, justified body, left-aligned tables with a shaded header row, footer with confidentiality line and page number, page break before main chapters.
3. Build a .docx, render it to PDF, look at every page: small text, orphan headings, clipped labels, tables split badly.
4. Upload to the product folder on the owner's platform, converting to its native document (a Google Doc on Drive by default). Read it back and count the images.
5. If the platform is not available: a Notion page, or the .docx as a file. Say which one and why. **A connector signed in to an account that does not hold the product folder is reported at once**; ask before opening a browser to reach it.
6. Link the document from the README and update the project notes.

**Who gets which copy.** The full dossier is an internal document: open security findings, the map of accounts and credentials and the detail on personal data are confidential. A copy for an outside reader (an investor's technical due diligence, a client, a lender) is cut by chapter for that reader, never softened fact by fact, and says on its first page which chapters were left out.

## 9. Language and style

- The report follows the language of the existing documents and of the repository.
- Written for a reader who was not there: a term is explained the first time it appears.
- Tables for facts, short paragraphs for reasoning, one idea per sentence.
- No em dashes anywhere. No filler, no praise, no story of how the work was done.
- Confidential products carry the confidentiality line on the cover and in the footer.

## 10. Works anywhere

- No repository: write the docs as files in a `docs/` folder and say that the source is not versioned yet.
- No access to the issue tracker or the host: work from local git (log, tags, merges) and say which facts could not be read.
- No CI: say so in section 7 of the milestone part and propose the smallest useful check.
- No production: write the path to production as phases, with who does what; never describe as existing what is only planned.
- Another host, stack or country: the structure does not change. Replace only the pieces table, the limits and the legal references, each verified in the run.
- Several repositories for one product: one dossier, one "where to find what" table that names each repo.

## 11. Anti-patterns

- A second current state next to the old one.
- Numbers copied from the previous report.
- A diagram drawn by hand in the document and absent from the repo.
- "In progress" without what exists and what is missing.
- A security chapter that lists only what went well.
- A README that needs the reading copy to be understood.
- A changelog that lists commits instead of outcomes.
- A fix to the code slipped into a documentation run.

## 12. Self-check, printed before delivering

```
mode: A | B | C | D
product: <one>, other products in the folder excluded: <list or none>
numbers produced in this run: yes / no (which not), commands kept in the repo: yes / no
state parts in the document: exactly 1 current, dated
sections present: all / missing <which> (with reason)
figures: <n> rendered, <n> looked at, errors 0
README first screen: what, state, diagram, where data lives, access, commands, docs, link
CHANGELOG entry: <version or date>
version strings aligned: <list>
files changed outside docs, README, CHANGELOG, decisions log, version strings: 0
secrets found: <n> (reported, not copied)
not done, stated in the document: <list>
proposals marked "to confirm": <n>
document read back after upload: yes / no, images <n>
```

## 13. Reply in chat

In this order, short: outcome with links; decisions taken on the owner's behalf; what the owner must decide or do; next step. Numbers and problems always. The message of section 4.4 goes in a block ready to copy.

## 14. Other skills, where they are installed

This skill documents **what is built**. It decides nothing about the product.

| Skill | Relationship |
|---|---|
| Founder-OS `product-design` | Owns what the product should be: the three decisions on licence, data and deployment, the journeys, and the technical spec written before building. The dossier is the after: what the repository actually holds. A difference between the two is reported to it, never resolved here |
| Founder-OS `product-manager` | Owns the feature registry, **the version number**, and the product changelog and release notes written for users. The repo `CHANGELOG.md` written here is the developers' record, one line per merged change. Two changelogs, two readers, **one set of versions and dates**: a mismatch is printed and the release owner is updated first |
| Founder-OS `roadmap-ops` | Reads tags and releases for the company timeline. Dated next steps in a status update are reported to it; this skill moves no date it does not own |
| Founder-OS `product-legal` · `ip-legal` | The dossier states where personal data lives and flows, and which licences the dependencies carry. The legal judgement on either belongs to them |
| `data-room-ops` | Files the reading copy under product and technology and answers a technical due diligence from its chapters. The dossier is the evidence; the gating by sensitivity is done there |
| `investor-pitch-ops` · `collateral-pitch-ops` | Read the state table (done, partial, missing) for "what exists today" and for the product deck. A claim in a deck never goes beyond that table |
| `investor-management-ops` | The board pack reads the latest status update for what shipped and what is next |
| `workspace-ops` | Organizes the folders around the product. Superseded copies are marked or archived, never deleted, in both |

**In a Founder-OS project** the reading copy is filed in its `03-product/` folder under the canonical name `technical-dossier`, with one row in `START-HERE` and the previous copy archived to `_OLD/`, as that project's rules require. Everywhere else it goes in the product's own folder.

**Not this skill:** deciding the product or its roadmap, running a security test or an audit (it reports what was tested and what was not), writing the pitch, packaging a data room.
