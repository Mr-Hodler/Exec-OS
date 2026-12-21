# The health check

**Read this before** the Health check mode: at a change of stage (after incorporation, before a round, a sale or a restructuring, when an entity is added), once a year, or on request.

## 1. What is read

- The legal profile and, per entity, the official register, opened at its own address and dated (`standards/legal-sources.md`).
- The documents the user names, `corporate-register.xlsx` and `corporate-cap-table.xlsx`.
- The registers of the other legal skills, counted, never judged again: `contract-register.xlsx` (`contract-ops`), the IP register (`ip-legal`), the compliance register (`compliance-ops`).

## 2. What the stage and the jurisdiction require

The checklist says what to look for. **Whether the law requires it, by when and in what form is read at run time**, per entity: the deadline of the yearly shareholders meeting, the filings, whether an audit is required or may be waived, which registers the law asks for, how long records are kept, what must be notarised or registered. Unread, a rule is `not verified` and goes to **What counsel must confirm**.

The stage (from the Founder-OS configuration, or asked once) decides what counts as a gap now: a missing option plan is none for two founders, and critical once grants are promised.

## 3. The checklist

| Area | In place when | A gap goes to (mode, or skill) |
|---|---|---|
| **Constitution** | the articles match the official register; the shareholders agreement is signed by every current shareholder, later ones by accession; board regulations exist where the board delegates management | Constitution and shareholders |
| **Bodies** | directors, their terms and the auditor (elected or validly waived) match the official register | Registers and books |
| **Meetings** | the yearly shareholders meeting was held in time each year, minutes signed and filed; board minutes exist for every decision; no resolution is late | Meetings and resolutions |
| **Registers** | share register, cap table and registered capital agree; every transfer carries the approval the articles ask for; every option grant and incentive award has its plan, its approval and its signed agreement (`incentive-plans.md`); no pool is exceeded | Registers and books |
| **Books** | every book the law asks for exists, has a keeper and a place, was reconciled this year; no register filing is outstanding (`company-books.md`) | Registers and books |
| **Authority** | the signatories in the official register, the `Authority` tab and the bank mandates agree | Registers and books |
| **Restructuring** | no step late, none started with a tax question open | Restructuring |
| **Group** | every entity has a purpose in one line; every flow between two entities has a signed agreement, a supported price and a review date | Group and holding |
| **Tax** | the tax map exists; no question open past its date; rulings and their conditions listed | Corporate tax map |
| **Insurance** | the policies are in force; the gap check against the risks was run this year | Insurance |
| **Calendar** | every dated obligation has an owner and a lead time; none is late | Corporate calendar |
| **People and IP** | every employee, consultant and founder has a signed contract assigning intellectual property (counted from `contract-register.xlsx`); the chain of title has no break (the IP register) | `contract-ops`, `ip-legal` |
| **Compliance** | the obligations register exists and nothing in it is overdue | `compliance-ops` |
| **Round or sale in sight** | the data room holds the corporate documents in final form | `data-room-ops` |

Where the company builds or deploys AI, add `ai-checklist.md`.

## 4. Severity

| Severity | Meaning |
|---|---|
| `critical` | the company or a director is in breach, a decision taken could be challenged, or a transaction in sight would stop on it |
| `important` | to close before the next change of stage, or within the quarter |
| `recommended` | good practice, no deadline |

Every gap has: what is missing, why it matters in one line, the severity, **an owner by name or role**, the skill that closes it, a date. Two readings of one fact that disagree (register against cap table, matrix against official register) are a gap, `critical` until explained.

**No cost and no hours.** The check ends with what to ask counsel a quote for, related gaps grouped.

## 5. The output

`corporate-health-check`, **two pages**, counted on the export:

- **Page one:** the state in three lines; gaps by severity as three numbers; the critical gaps, each with owner and date; `Next`.
- **Page two:** the gap table by area; the rules read (rule, article, source, date read); **What counsel must confirm**; the closing line.

In the same run:

- every `critical` and `important` gap becomes a row of `Calendar`, kind `gap`, with owner, date and lead time;
- `Last health check` in `Notes` takes the date;
- a gap closed since is marked `done`.

## Checks for this file

- [ ] The official register read for every entity, with the date.
- [ ] Every requirement stated carries article, source and date, or reads `not verified`.
- [ ] Every gap has a severity, an owner, an owner skill and a date; no cost or hours anywhere.
- [ ] Two pages on the export; critical and important gaps on `Calendar`; `Last health check` updated.
