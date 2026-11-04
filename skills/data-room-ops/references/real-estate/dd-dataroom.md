<!-- MIRROR of RealEstate-OS `skills/dd-dataroom/SKILL.md` at commit 6f1953c, synced 2026-11-04. Do not edit here: edit it in RealEstate-OS and run scripts/sync_re_mirror.py. Inside Exec-OS, `knowledge/...` is this mirror; the RealEstate-OS skills named below (business-plan, market-research, deal-validator, folder-management, foreign-investment-compliance, capital-structuring, investor-teaser, dd-dataroom) run from the realestate-os plugin when it is installed, otherwise follow the routing table in the Exec-OS skill that cites this file. -->

# DD Data Room

Turns the investor DD demand into an organized, auditable data room with live gap analysis, Q&A, and drafted responses. Read `knowledge/dd-checklist.md` (master checklist), `house-brain.md`, `fee-waterfall-reference.md` first.

## When to use vs adjacent skills
- Organizing docs, finding gaps, answering investors, drafting SHA/term-sheet → **this skill**.
- Producing the financial model they ask for → `business-plan`.
- Producing the teaser → `investor-teaser`.
- Foreign-investor structuring / KYC → `foreign-investment-compliance`.
- Auditing what this skill drafted, before it is sent → `deal-validator` Mode B. DD responses and the FAQ are in its scope, and the rule holds here too: whoever wrote the answers does not clear them.

## Workflow

1. **Scope the deal.** Project, market, vehicle, stage. Default folders from `dd-checklist.md`: Corporate · Legal/Title · Permits · Technical · Financial Model · Debt · Commercial · Tax · Compliance/ESG · Insurance. Template in `templates/dataroom/`.
2. **Read `deal-intake.yml`** if it exists (`knowledge/deal-intake.md`) — the deal facts answered once, which the FAQ and every drafted response must agree with. If it is absent and the deal is heading to investors, run the questionnaire before drafting anything.
3. **Inventory existing material.** Scan provided files / connected sources (Drive, Notion, Box). Classify each into a folder + checklist item; note format and date.
4. **Gap analysis** — per checklist item, a row: `Item | Folder | Exists? | Where/link | Owner | Expected date | Priority`. Priority = how blocking for an investor decision (instrument clarification, native model, permit, debt term sheet, waterfall = high).
5. **Status roll-up.** Per folder: % complete + high-priority gap count. Headline: "ready for first investor package: Y/N + top 5 blockers."
6. **Claims ledger.** Every non-numeric factual assertion that will appear in an answer or a generated document gets a row per `knowledge/evidence-standard.md` — source, channel, who confirmed, date, status, re-verify date. No row, no assertion; `assumed` claims never go out as fact.
7. **Q&A + responses.** One row per investor question: question · maps to checklist item(s) · owner · status · answer link. Seed from any DD email provided. **Draft answers** in our voice (numbers-first, cite the data-room location); for gaps, state exists?/owner/date rather than improvising.
8. **Investor documents.** Generate from templates when asked: SHA / patti parasociali, term sheet, cap table, waterfall memo, instrument-clarification note. Flag which need counsel/tax sign-off.

## Heuristics from a real institutional DD round (pre-empt these)
- They challenge the **instrument** (equity/profit-share vs debt) — Corporate must hold a one-line instrument statement + waterfall.
- They want the **native monthly Excel with open formulas** — Financial Model holds the `business-plan` output, not a PDF.
- They want **sponsor cash vs profit-share** reconciled — Corporate.
- They want the **TUI/federal tax line broken out** — Tax.
- "Other sources / mortgage notes / recovery of mortgage-note costs" detail — Financial Model + Debt.
- Always name a **single Q&A coordinator**.

## FAQ mode — the published view of the Q&A register

A data-room FAQ is a recurring deliverable, and it is **not a new document**: it is the Q&A register, published. Generate it from here so it cannot drift from the questions actually asked.

**Admission criterion — this is what makes it useful.** A question goes in only if:
- it was **actually asked** by an investor, bank or advisor (it is in the Q&A register), or
- it is a **standard due-diligence question the dossier does not answer** — i.e. a known gap.

Process questions ("how do we proceed", "what does the data room contain", "what are the next steps") are **excluded by construction**. They pad the document and nobody reads them. A first draft that reaches 35 questions is usually half process and half teaser summary; both get cut.

**Fixed skeleton**, reusable across projects — same eight sections every time, so a returning reader knows where to look:

`A` capital and return · `B` costs · `C` revenue and market · `D` product · `E` investor protections · `F` governance and exit · `G` financing, pre-sales and timeline · `H` the sponsor

**Ceiling: 20 questions.** Beyond that, **merge rather than add**. If a section is bursting, the underlying document is unclear and the fix belongs there, not in the FAQ.

**Every answer cites its source** in the data room, or states plainly that it has none. Answers come from the model and the claims ledger (`knowledge/evidence-standard.md`) — the FAQ restates nothing on its own authority.

**Cross-check before output is mandatory.** The FAQ and the teaser travel in the same folder and someone will read them side by side. Diff them line by line on every shared fact — figure, denominator, party description, positioning claim. **If an answer contradicts the teaser, block the output** and resolve at the source rather than in the FAQ.

## Outputs
- **Folder structure:** instantiate `templates/dataroom/` into a gitignored `dataroom-live/<project>/`.
- **Interactive HTML tracker:** folders as columns, checklist rows, color by status, filter by priority, clickable to source.
- **Market annex + sources register** (produced by `market-research`): a three-page analysis with a source code beside every figure, the reconciliation of what the sources disagree about, and actionable limits — plus the register (xlsx) that records each reading with its value and its two dates, so the analysis can be re-verified rather than redone. Both file under **Commercial**, alongside the factsheet, sales matrix, shareholders' agreement, drawings and FAQ.
- **FAQ** (md/PDF/HTML): eight fixed sections, max 20 questions, each answer sourced, cross-checked against the teaser before release.
- **Excel/PDF gap report + drafted responses:** via `xlsx`/`pdf`/`docx` skills.

## Privacy
Live data rooms hold PII/KYC/banking data — keep them in gitignored `dataroom-live/`, never commit. Redact before any example enters the repo.
