# Formats: what each document for investors and lenders contains

Per document: the reader, the skeleton, the length, the file name. **Global fallback:** a required spine block that is `MISSING` stops the document and is surfaced; an optional one is omitted and noted in the footer. Nothing is fabricated to fill a slot. The **real estate** teaser and memo follow the mirrored RealEstate-OS spec (`references/real-estate/teaser.md`), not this file.

## Teaser (first contact)

**Reader:** an investor or a lender who has not met you. **1 to 2 pages, A4.** The page count is asserted in the build.

- **Company teaser:** one-paragraph what, who and why now · the market in one figure with its source · the traction headline · the ask (amount, instrument, use) · contact · disclaimer.
- **Asset teaser for a lender:** the anatomy in `references/modes/asset.md`: a KPI strip on top, then activity, site and permits, market and prices, applicable rules, revenue and costs with a status column, the result by scenario with DSCR, sensitivity, risks, sources.

Market facts sit **inline** with a source code and two dates when the teaser is under 3 pages; above that, the market goes to an annex the teaser cites.

File: `teaser.pdf` (plus `teaser.html` when asked), or `credit-teaser.pdf` for a lender.

## Investor deck

**Reader:** an equity investor in a live pitch or a first read. **12 to 20 slides plus appendix**, `investor-deck.pptx` with `investor-deck.pdf` beside it. Built per `standards/deck-kit.md`.

The order that worked, adapted to the subject (drop a slide whose block is missing rather than fill it):

1. **Cover**: the one-liner that describes what the company becomes, not only what ships first; the layers or the offer in one line.
2. **Vision and mission**, drawn as a system.
3. **Thesis**: the shift that makes this a business now.
4. **Problem**: in the customer's words, with the evidence chip (`HYPOTHESIS, 3 CONVERSATIONS`, `INTERVIEWS: 10`).
5. **Why now**: a dated timeline of the rules, prices or technology changes.
6. **What exists today**: an honest count (features built, partial, missing), with the chips.
7. **Product**: layers or modules, each with its release window or `PLANNED`.
8. **How it works**: architecture or the loop, one diagram.
9. **Proof**: the strongest evidence, public data or a back-test, sourced.
10. **Market**: TAM, SAM, SOM **built bottom-up**, each figure labelled (`ANALYST ESTIMATE`, `HYPOTHESIS`) with its source and date.
11. **Competition**: the comparison table, the columns where we lose kept in, verified on a date.
12. **Positioning map**: two axes, players as dots, our path as a line.
13. **Business model**: the ladder, layer × size, prices per cell, placeholders marked.
14. **Go-to-market**: phases with entry and exit **conditions**, not dates.
15. **Where we are**: a dated timeline of what has actually happened.
16. **Roadmap**: each release waits for its gate.
17. **Team**: who, why them, commitment stated as it is (part-time, no entity yet).
18. **Risks and the ask**: risk, mitigation; what we raise or what we look for (introductions, counsel, early believers).
19. **Appendix**: glossary, sources with dates, the status legend, open questions.

Word budget about 110 visible words per slide; the rest in notes or appendix.

## Investment memorandum (IM)

**Reader:** an investor deciding after the deck. **10 to 30 pages**, `investment-memo.docx` and `.pdf`. The written form of the deck with the evidence: every section of the deck at depth, plus the financial plan from `financial-planning`, the risk register summary from `risk-strategy`, the cap table and the instrument terms from `corporate-legal`, and an evidence appendix (sources register, claims-ledger statuses). Executive summary written last, one page.

## Credit memo (bank memo)

**Reader:** a lender's credit committee. **4 to 10 pages**, `credit-memo.docx` and `.pdf`, in the lender lens (`references/readers.md`).

1. **Request**: borrower, amount, purpose, tenor, amortisation, collateral, guarantees, equity in.
2. **Borrower and sponsors**: entity, owners, track record of the people, related entities named once.
3. **The asset or business**: what generates the cash, with its drivers.
4. **Permits and contracts**: the permits table, the material contracts with their status.
5. **Repayment capacity**: EBITDA and debt service by year, **DSCR every year and its minimum**, cash before debt cumulative, break-even in units.
6. **Downside**: the stress cases from `standards/kpi-definitions.md`, the fill rate that brings DSCR to 1.0x.
7. **Collateral and structure**: collateral value and its basis, covenants proposed, ranking.
8. **Risks and mitigations.**
9. **Documents delivered and pending**, each with owner and date.
10. **Sources.**

## Business plan

Assembled from the spine; the Founder-OS skills that own each block are never re-run here. **Before writing, a short questionnaire of the decisions a plan depends on**: which tracks are kept, which revenue streams are dropped, which price anchors hold, which round and instrument. Discovered halfway through, they cost a rewrite. Header: "Reflects the sources as of [date], spine v[N]". Every section opens with its confidence badge (Validated / Hypothesis / Missing) and names the spine blocks it came from. **Solution (3) and Roadmap (11) are Hypothesis by default** until external evidence exists: the vision-derived content and the long-term roadmap are the parts a reader discounts first.

| # | Section | Spine source | Content bar |
|---|---|---|---|
| 1 | Executive summary | all | 2 pages, written last: problem, solution, market, model, go-to-market, traction, vision, ask |
| 2 | Problem and opportunity | problem, market | in customer language, root cause, quantified cost of the status quo, why now |
| 3 | Solution and product | solution | how it works in one paragraph, a scenario walkthrough, defensibility |
| 4 | Market and competition | market | TAM, SAM, SOM with method and sources, the map, the gap, why incumbents cannot close it easily |
| 5 | Business model and pricing | business_model | revenue model and why, the ladder, unit economics, path to profitability as a milestone |
| 6 | Go-to-market | expansion | beachhead and winning condition, distribution model, phases with entry and exit conditions |
| 7 | Traction and validation | traction | what is measured, over what period, against what target; what has been invalidated |
| 8 | Team | team | who, why them, named gaps and how they are filled, what advisors actually contribute |
| 9 | Financial plan | financials, projection | Bear, Base, Bull over the horizon the model chose, break-even, burn and runway, outer years labelled as projection |
| 10 | Risks | risks | top risks with impact and likelihood, mitigation, residual position |
| 11 | Roadmap | milestones | product, go-to-market and company tracks with their dependencies |
| 12 | Ask and use of funds | ask | amount, instrument, allocation, milestones it buys, what the next round requires |
| 13 | Appendices | | linked documents, sources register, data-room pointers |

- **Full**, 20 to 50 pages: `business-plan-full.docx`.
- **Lean**, 5 to 10 pages: the 13 sections at one or two paragraphs and their single most important number, no appendices: `business-plan-lean.docx`.
- **Operational**, 10 to 20 pages: the full structure plus, per section, what we do in the next 90 days, the owner, the KPI. Internal: `business-plan-operational.docx`.

A grant or competition application is the business plan cut to the funder's own template and rubric: the funder's sections and order, its financial template filled in its own line items, its annexes listed. `data-room-ops` checks eligibility and the annexes.

## Instrument note and waterfall memo

**Instrument note**, 1 page: what the investor holds (equity, profit share, convertible, debt), the sponsor's cash against its profit share, fees, ranking, conditions precedent. The answer to the question every institutional investor asks first.

**Waterfall memo**, 1 to 2 pages: capital return, preferred return, catch-up, promote, with a worked example at three outcomes and the formula visible.

## File names

The reader is in the name, never a date unless the project runs dated filenames: `teaser`, `credit-teaser`, `investor-deck`, `investment-memo`, `credit-memo`, `business-plan-full`, `business-plan-lean`, `business-plan-operational`, `instrument-note`, `waterfall-memo`. A PDF beside every pptx and docx that leaves.

**Where the files go.** For a company with a Founder-OS project: its `09-narratives/` folder, under the project's canonical names (`narrative-investor-deck`, `narrative-investor-teaser`, `narrative-credit-memo`, `narrative-business-plan-full` ...), because a filename does not follow a skill's move; the spine is `pitch-spine.yml` at the project root. For any other subject: beside its brief, under the names above. With `investor-relations-ops` (board pack, investor letter) and `engineering-stack-report` (the technical dossier, in `03-product/`), these are the only Exec-OS skills that write into a Founder-OS project, and there they follow its output rules: the internal changelog block at the top, the previous version archived to `_OLD/YYYY-MM/`, one row per document in `START-HERE` (Founder-OS C11). `data-room-ops` reads those signals to decide what is final.
