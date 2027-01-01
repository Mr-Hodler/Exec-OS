# Evidence standard: provenance, one source, names that carry their denominator, one subject

Read by every Exec-OS skill that writes or files something an outside party reads: `investor-pitch-ops`, `collateral-pitch-ops`, `data-room-ops`, `investor-relations-ops`, `engineering-stack-report`. Numbers in an outward document carry a source and a date. **Prose usually does not, and that is where the damage happens.** A miscalculated number is caught by a recomputation; a sentence asserting that a permit is pending, when it was granted, is caught by the recipient.

> Real estate deals follow the mirrored RealEstate-OS version of this file, `knowledge/evidence-standard.md`, word for word. This file is the same discipline written for any subject: a company, an asset, a vehicle, a project.

Upstream of everything here sits `standards/deal-intake.md`: the closed-answer questions that create the facts. Intake answers land in `deal-intake.yml` beside the subject's brief and feed the claims ledger with `source = principal`.

---

## 1. Claims ledger: provenance for assertions

Every **non-numeric factual assertion** that enters an outward document gets a row in `claims-ledger.md`, kept beside the subject's brief. **No row, no assertion.** Before writing the intake, the ledger or the spine into a folder under version control, read the remote's visibility; public or not read: write them beside the repository and say so.

| # | Claim | Source | Channel | Confirmed by | Date | Status | Re-verify |
|---|---|---|---|---|---|---|---|
| 7 | Municipal ordinance bans variable-message displays on this street | ordinance, art. and paragraph | official text | [role] | 2026-10-29 | confirmed | on any ordinance change |
| 8 | No facade fee is due to the building owner | owner | message | [role] | 2026-10-29 | **to document** | on signed lease |
| 9 | Commercial partner earns a 20% success fee and keeps 5 reserved slots | partner | email | [role] | 2026-10-30 | confirmed | on signed contract |

**Status values**

- `confirmed`: stated by someone who knows, on an identifiable channel, on a date.
- `to document`: believed true, no written evidence yet. It may appear **only** with the hedge that matches its evidence ("indicated verbally, to be confirmed in the contract").
- `assumed`: nobody said it; it was inferred. **Never a statement of fact.** It becomes an explicit assumption ("we assume X") or it comes out.
- `superseded`: was true, no longer is. Keep the row with the number of the row that replaced it.

`confirmed` needs a named person on the principal's side or an official document. A counterparty's or examiner's statement, a web page or a received file is `to document` until the principal confirms.

**Rules**

1. **Claims expire.** Every row carries a re-verify date or a trigger event. Past it, the status falls back to `to document` until someone re-confirms.
2. **Show the ledger before generating.** The `to document` and `assumed` rows go to the principal before the document exists. Two minutes of conversation prevent a document that contradicts, in writing, what its signatory said last week.
3. **Confirmation needs a person and a channel.** "The owner" is not provenance; "the owner, by message, on 30.10" is.
4. **Hedge to the evidence.** The strength of the wording matches the strength of the source.

## 2. One source: no document restates a fact

Two documents that each restate the same facts in prose will diverge. The failures are always the same three: a metric with two denominators, a positioning claim that contradicts its twin, a party described two ways.

**Rule.** Numbers come from one model or parameter file; assertions come from the claims ledger. A figure changes in one place. Teaser, deck, memo, FAQ, DD answers and sales material are **views** of those two sources. Before two companion documents ship together, diff them line by line on every shared fact.

## 3. Metric names carry their denominator

Build the denominator into the name everywhere: variables, column headers, prose.

```
dscr_annual_min            not   dscr
ebitda_margin_on_revenue   not   margin
revenue_per_slot_month     not   revenue_per_slot
cost_per_m2_commercial     not   cost_per_m2
```

Labelling makes the error detectable; naming makes it impossible. Two bases for the same quantity appear side by side, both denominators visible, with the one used for comparisons stated. The same applies to time bases (`return_annual_simple` vs `return_annual_compound`) and to populations (`average_equal_weighted` vs `average_capital_weighted`).

## 4. External data: two sources of different nature, two dates

A single source is not verifiable. A conclusion resting on outside figures needs **at least two sources of different nature**, a source code beside every number, and two dates: of the data and of the consultation. Where an official site blocks automated reading, use an accessible official mirror or aggregator of the same text and say which one; a figure that could only be read by hand is marked `to request` with who holds it. A private aggregator is a pointer, never the source.

## 5. One subject per document

A folder often holds several projects, entities or deals. **A document about one subject uses only that subject's documents.** Material from other projects enters at most as a labelled benchmark with its source, never as a fact of the subject. When the source folder is mixed, list at the start of the run which documents belong to the subject and which were excluded, and why.

## 6. The same discipline, three places

| Kind of fact | Record | Expiry |
|---|---|---|
| Legal and regulatory rules | the source table of the skill that cites them | last-verified date; re-verified at each use |
| Subject facts | the claims ledger | re-verify date or trigger |
| Market data | a sources register beside the analysis | date of the data, distinct from date of consultation |
