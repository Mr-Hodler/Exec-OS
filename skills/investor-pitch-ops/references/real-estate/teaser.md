<!-- MIRROR of RealEstate-OS `skills/investor-teaser/SKILL.md` at commit 6f1953c, synced 2026-11-04. Do not edit here: edit it in RealEstate-OS and run scripts/sync_re_mirror.py. Inside Exec-OS, `knowledge/...` is this mirror; the RealEstate-OS skills named below (business-plan, market-research, deal-validator, folder-management, foreign-investment-compliance, capital-structuring, investor-teaser, dd-dataroom) run from the realestate-os plugin when it is installed, otherwise follow the routing table in the Exec-OS skill that cites this file. -->

# Investor Teaser

Turns a deal into a credible, numbers-first investor document that survives institutional scrutiny. Read `house-brain.md` (voice + non-negotiables), `kpi-definitions.md`, `fee-waterfall-reference.md` first. Pull figures from the `business-plan` output — never invent numbers.

## When to use vs adjacent skills
- Outward-facing summary document → **this skill**.
- The underlying model → `business-plan`.
- The full DD document set → `dd-dataroom`.

## Required content (answer what investors actually ask)
1. **Headline:** project, location (address + microzona), GDV, total cost, net profit, target investor return (labeled: annual, net).
2. **The asset:** unit count, commercial m², renderings/plan thumbnails, unit mix, cronoprogramma (start → completion → exit).
3. **The numbers:** Sources & Uses; cost stack chart; revenue by unit/floor; pricing grid; KPI cards (ROE aggregate, annual ROI, XIRR project/investor, MOIC, margin on cost) — **every metric labeled** per `kpi-definitions.md`.
4. **The instrument (honest):** state plainly it's equity/profit-share (or whatever it is), sponsor cash vs profit share, fees (2–2.5% / 19.5–20%), hurdle.
5. **The waterfall:** capital return → preferred → catch-up → promote, visualized.
6. **Market:** the positioning summary, **generated from the `market-research` annex** and citing it. Where the project has two measurement bases — the model's internal area and the area comparable to how the market quotes — show **both, labelled**: it is the single biggest source of confusion in an investor conversation. The teaser never computes market statistics of its own: if the annex does not exist, state the project price and say the market benchmark has not yet been produced. No figure appears here that is absent from the annex.
7. **Sensitivity:** price × cost heatmap on margin.
8. **Sponsor & track record:** prior deals with realized returns (anonymized unless cleared); benchmark vs a public index.
9. **Risk & mitigants:** short, honest — pre-sales, cost, permit, market, rate; what de-risks each.
10. **Next steps / contact + data-room pointer + disclaimer.**

## Voice
Direct, numbers-first, no fluff (see `house-brain.md`). Credible operator tone. Pre-empt the obvious objection. Never print a bare percentage.

## Outputs
- **Interactive HTML:** single self-contained file — hero KPIs, charts (Chart.js via CDN), sortable unit table, waterfall, Gantt cronoprogramma, sensitivity heatmap.
- **PDF investment memo (designed):** multi-page A4 via weasyprint — read `references/build-notes.md` first (flex does not fragment across pages, assert the page count in the build, measure overflow rather than guessing) — cover with render + KPI tiles, executive summary, asset, financial plan (donut charts for uses/sources), revenue & market, structure/risks/exit, disclaimer. Use `@page` for page numbers and a confidentiality footer; charts as base64 PNG from matplotlib.
- **Slides:** via the `pptx` skill when a deck is requested.

## Intake gate — ask before generating

Documents settle what was true when they were written. They do not settle the deal facts only the principals know, and **inferring those from a dated file is how a status gets asserted wrongly, corrected, and asserted wrongly again next round**.

Run the questionnaire in `knowledge/deal-intake.md` **as one block, before generating anything**, and write the answers to `deal-intake.yml` beside the project brief. The FAQ, the market annex and the model all read that same file — nobody asks twice, nobody answers differently.

**This skill blocks on the full BLOCKING set**, not just the subset that moves the numbers: prose is where a wrong inference becomes a false statement. Unanswered blocking items → output is stamped `DRAFT — NOT FOR CIRCULATION` with the open questions on page one.

Closed answers only where the questionnaire gives an enum. Record the local term alongside the enum value, never instead of it.

## Writing rules derived from the intake

Each answer switches phrasing on or off. These are constraints, not suggestions — the full set is in `knowledge/deal-intake.md`; the ones that bite most often:

| Intake answer | Forbidden | Required |
|---|---|---|
| sponsor contribution = subordinated works / deferred fees | "paid out of their own pocket", "advanced the costs" | "contributes no cash; subordinates X of works, deferred and subordinated to [target]" |
| capital mode = on call | "single tranche", "paid at closing" | "drawn on call, against [trigger]" — propagated to FAQ, waterfall and KPI table |
| permit status ≠ issued | "obtained", "only collection remains" | the exact status, plus the closing condition if one exists |
| overruns absorbed by the main contractor | a two-variable price × cost sensitivity | price-only sensitivity, **and a line explaining why cost is not a variable** — otherwise the absence reads as an omission |
| market analysis = annex | any market statistic computed here | the summary, citing the annex |

**State consistency.** A status appears in roughly six places — subtitle, operation section, risk table, timeline, next steps, disclaimers. Write it from **one variable**, and when it changes, enumerate and update every occurrence together. Editing them one at a time is how a document ends up contradicting itself about its own permit.

**One term for the sponsor party**, taken from `lexicon.sponsor_term`, never alternated. After any global replacement, verify grammatical agreement **on the rendered output** — a singular-to-plural switch leaves verbs behind, and `grep` will not find them.

## Claims ledger — before writing a word

Numbers arrive with provenance; sentences do not. The failure this prevents is specific and embarrassing: a teaser asserting that a permit is pending, that the land is owned, or that the sponsor contributes no cash — when the person who signs it said the opposite, in writing, the week before.

Build `claims-ledger.md` per `knowledge/evidence-standard.md` **before generating**: one row per non-numeric factual assertion, with source, channel, who confirmed, date, status and re-verify date. Then:

- **No row, no assertion.** A claim that isn't in the ledger doesn't go in the document.
- Show the `to document` and `assumed` rows to the client **before** generating, not after.
- **Hedge to the evidence.** A verbal indication is "indicated verbally, to be confirmed", never "required".
- `assumed` claims never appear as statements of fact — they become explicit assumptions or they come out.

Facts also come with the mandatory blocks from `business-plan` (indirect tax treatment, land title and who receives the funds, financing status on the four-level ladder, conditions precedent to the equity call). Without them the output is stamped `DRAFT — NOT FOR CIRCULATION` with the gaps listed on page one.

## One source, no restatement

The teaser does not recompute or re-narrate anything. Numbers come from the model; assertions come from the claims ledger; the teaser is a **view**. Its companion documents (FAQ, memo, DD responses) read the same two sources, so a figure changes in one place only.

Every derived metric carries its denominator in the name (`cost_per_m2_commercial`, `investment_per_m2_GFA`) — see `knowledge/evidence-standard.md`. Two bases for the same quantity are shown adjacent with both denominators visible, never one in each document.

## Return disclosure (non-negotiable)

Investor-facing returns carry four things or they don't go out — see `knowledge/kpi-definitions.md`:

1. **Simple and compound** annualised figures side by side, formula visible. Any benchmark comparison uses the compound one.
2. **Leverage and its cost** — the ratio, the rate and terms, and the return net of it. Above ~70% leverage this is the reader's first question.
3. **Gross or net of fees**, with the schedule — or an explicit statement that there is no management fee.
4. **Realised vs projected kept apart.** Closed deals and open deals never blended into one headline.

For open deals also show **pre-sales and absorption**, or an explicit `not available — held by [who]` line. A return on an open deal with no sales evidence is an assertion.

## Before it goes out

Run **`deal-validator` Mode B** on the finished document. It returns the challenge list a competent investor would produce, by severity, plus the lines to add for gaps that can't be closed. An acknowledged gap costs credibility once; a discovered omission costs it permanently.

## Guardrails
- Pull every number from the model; missing figure → `[tbd]`, not a guess.
- One consistent terminology set (`glossary.md`).
- No confidential investor PII in a teaser; anonymize party names unless cleared.
- Always include a disclaimer: not an offer or solicitation; estimates based on assumptions.
