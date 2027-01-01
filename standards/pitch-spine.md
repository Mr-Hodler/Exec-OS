# The pitch spine: one story per subject, every claim once

Read by `investor-pitch-ops` and `collateral-pitch-ops`. Every outward document about a subject (teaser, deck, memo, business plan, sales deck, one-pager, press kit) is a **view** of one file: `pitch-spine.yml`, beside the subject's brief. Numbers come from the model, assertions from the claims ledger (`standards/evidence-standard.md`), the story from the spine. **A company that keeps one spine produces any document from one update; without it, every round rewrites everything and the documents contradict each other.**

For a Founder-OS project the spine lives at the project root. A project started before this file existed carries `.founder-os-narrative-spine.yml`: read it, write `pitch-spine.yml` from it with the same version number, and keep the old file as history. Before writing the intake, the ledger or the spine into a folder under version control, read the remote's visibility; public or not read: write them beside the repository and say so.

## Schema

```yaml
version: 1
last_refreshed: ISO_TIMESTAMP
subject: { term: "", kind: company | asset | real_estate, entity: "", seat: "" }
source_versions: {}          # per source: skill or file, version, date

company:      { name: "", tagline: "", one_sentence_what_we_do: "" }
problem:      { primary: "", who_has_it: "", what_they_do_today: "", cost_of_status_quo: "" }
solution:     { form: "", how_it_works: "", defensibility: [] }
market:       { tam: {value, source, date}, sam: {value, source, date}, som: {value, source, date},
                growth: {value, source}, position: "", competitors_top: [] }
business_model: { revenue_model: "", ladder: [], unit_economics: {}, projection: {} }
traction:     { metrics_snapshot: {period, headline}, references: [], press: [] }
team:         { founders: [], key_people: [], advisors: [], commitment: "", open_roles: [] }
financials:   { cash: {value, date}, burn: {value, date}, runway_months: {value, date}, last_round: {} }
asset:        { spec: "", capex: {}, revenue_drivers: {}, opex: {}, permits: [], financing_request: {} }
ask:          { amount: "", instrument: "", use_of_funds: [], milestones: [] }
vision:       { long_term: "", mission: "", moonshot: "", expansion: [] }
risks:        { top: [] }          # each with its mitigation and owner
states:       {}                    # per block: MISSING | PRODUCED-UNCONFIRMED | CONFIRMED
confidence:   {}                    # per block: Validated | Hypothesis | Missing
```

`asset` is filled for an asset or vehicle; `market` and `business_model` may be thin for one. Fill only what the subject has.

## Where each block comes from

**A company with a Founder-OS project:** read, never re-derive.

| Founder-OS skill | Read from | Blocks |
|---|---|---|
| `business-validation` | `idea-scorecard`, Problem and Positioning, Vision and Moonshot, Assumptions, the verdict | problem, vision, validation confidence |
| `icp-ops` | `icp-register.xlsx`, `value-proposition-by-customer-type.docx` | who has the problem, the customer lens |
| `market-intel-gap` | `product-position` (Position at a glance, Positioning and gaps, Feature matrix, Market and strategic frames), `commercial-position` (Prices at a glance), `digital-position` (Site at a glance) | market, competitors, position. **The positioning map and the comparison table of each opening tab are the deck's competition slides**: taken as they are (chart and table, same axes, same competitors), never redrawn or re-scored in the deck |
| `gtm-bd` | `gtm-strategy.docx` (beachhead, distribution model, phases, long-term vision), `pricing-and-conversion.xlsx` | expansion, the go-to-market slide |
| `revenue-business-model` | `business-model.xlsx` (Packaging, Economics, Inputs, Value-creation roadmap) | business model, ladder, unit economics |
| `financial-planning` | `financial-plan.xlsx` (Dashboard, P&L, Cash Flow, Use of Funds), the investor pack | financials, projection, use of funds |
| `product-design` · `product-manager` | the canvas (Feature Catalog, Maturity Level, Certification Path), the product state and "Product Roadmap and Backlog" (its `Roadmap` tab), the capability sheet | solution, defensibility, what exists today |
| Exec-OS `engineering-stack-report` | the technical dossier's current-state part: the state table (done, partial, missing) | what exists today in the code; a deck never claims beyond it |
| `roadmap-ops` | `timeline.xlsx` (gates with their exit metric, the round) | milestones, round timing |
| `brand-system` | the brand book | name, tagline, voice, visual identity |
| `risk-strategy` | `risk-register.xlsx`, Risk Register; `risk-narrative.docx` | risks with mitigation |
| `metrics-dashboard` | the latest snapshot | traction |
| `marketing-ops` | the canvas Marketing KPIs and Channel Mix | traction (channel economics, content evidence) |

**An asset, a vehicle or a company without a Founder-OS project:** the intake (`standards/deal-intake.md`) and the documents the principal supplies, each fact entering the claims ledger.

**A real estate project:** the mirrored RealEstate-OS method (`knowledge/`), with the model from `realestate-os:business-plan` when installed, or supplied.

## Rules

1. **Readiness before the run, printed.** Every input with its date, marked `STALE` where it predates the last decision on record. **More than two stale inputs: stop**, say which, and what would clear them. A story assembled from stale parts is consistent and wrong.
2. **Three states per block.** `MISSING` (nothing upstream) · `PRODUCED-UNCONFIRMED` (it exists, nobody confirmed it: a positioning still a proposal, a price still a hypothesis) · `CONFIRMED`. **Nothing unconfirmed leaves the company**; it may appear in an internal draft, marked.
3. **The owner is updated first.** Where the principal states a vision, mission, problem, price or positioning that differs from the owning file, the spine keeps the owner's text and prints "the owner says X, you said Y: update the owner first".
4. **Provenance on every field**: source, version, date. A number without one cannot be defended in diligence.
5. **Conflicts surface.** Two sources that disagree are both recorded and flagged before generation, never resolved quietly.
6. **Never invent a missing field.** Mark it `MISSING`, name what fills it, and list the documents it blocks.
7. **The first build prints a readiness scorecard**: blocks populated, their states and confidence, then "ready for: teaser, lean business plan · not yet for: investor deck (traction missing), full business plan" and the next step that unblocks each. **Scope follows the stage**: a solo founder before revenue gets a teaser and a lean plan, not the full catalogue.
8. **Refresh, never rewrite.** When an upstream source changes, update the affected blocks, add a line to the spine's change log (date, block, old value, new value, source), raise the version, and flag every document built on an older spine version as stale.
9. **A platform mirror** of the spine (a Notion page, a Google Doc) is pushed only to a destination the user named in the session or in the Exec-OS configuration, after its sharing was read; the YAML stays canonical.

## Consistency audit

On request, or before any round: read every published document about the subject and report drift, each with the document, the page or slide, the drift, a severity, and the canonical value from the spine:

- the same number with different values (ARR, customers, capex, DSCR);
- the same claim worded incompatibly (vision, position, status);
- the same data point with different dates;
- **lens leakage**: investor vocabulary in a customer document, sell language in a lender or board document.

## Metadata every document embeds

```yaml
document: investor_deck            # or teaser, credit_memo, sales_deck ...
reader: equity_investor            # lender, existing_investor, customer, partner, press, grant_evaluator, insider
subject: ""
spine_version: 1.4
ledger_version: 16
model_version: 2026-10-19
generated: ISO_TIMESTAMP
source_skills: []                   # the owners the blocks came from
confidence_summary: { validated: 0, hypothesis: 0, missing: 0 }
voice_pass: PASS                    # brand voice check; above the threshold of deviations, the founder reviews before release
verification: PASS                  # standards/verification.md
```

**Every document's footer** carries its reader and its spine version (`Reader: lender · spine 1.6`), so a printed copy can be traced.

`data-room-ops` reads this to file the document and print which version of the story the room holds.
