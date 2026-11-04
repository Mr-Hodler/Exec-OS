<!-- MIRROR of RealEstate-OS `knowledge/evidence-standard.md` at commit 6f1953c, synced 2026-11-04. Do not edit here: edit it in RealEstate-OS and run scripts/sync_re_mirror.py. Inside Exec-OS, `knowledge/...` is this mirror; the RealEstate-OS skills named below (business-plan, market-research, deal-validator, folder-management, foreign-investment-compliance, capital-structuring, investor-teaser, dd-dataroom) run from the realestate-os plugin when it is installed, otherwise follow the routing table in the Exec-OS skill that cites this file. -->

# Evidence standard — provenance, single source, naming

Numbers in our documents carry a source and a date. **Prose does not, and that is where the damage happens.** A model that miscalculates is caught by a recomputation; a sentence that asserts "the permit is pending" when the permit was granted is caught by the recipient, who wrote to you about it last week.

This file defines three disciplines that apply to every investor-facing output: a claims ledger for assertions, a single source for facts, and metric names that make a denominator mix-up impossible.

> Upstream of all three sits `deal-intake.md`: the closed-answer questionnaire that *creates* the facts. Intake answers land in `deal-intake.yml` and feed this ledger with `source = principal`. Asking beats inferring — a state deduced from a dated document is a correction waiting to happen.

---

## 1. Claims ledger — provenance for assertions

Every **non-numeric factual assertion** that enters an investor-facing document gets a row in `claims-ledger.md`, kept in the operation's `_Claude/` folder next to the project brief. No row, no assertion.

| # | Claim | Source | Channel | Confirmed by | Date | Status | Re-verify |
|---|---|---|---|---|---|---|---|
| 12 | Building permit granted, not yet collected | project owner | message | [role] | 2026-08-13 | confirmed | 2026-11-13 |
| 13 | Land held under a purchase right, not owned | project owner | message | [role] | 2026-08-13 | confirmed | 2026-11-13 |
| 14 | Pre-sales threshold ~30% required by the lender | lender, verbal | call | [role] | 2026-08-13 | **to document** | on term sheet |

**Status values**
- `confirmed` — stated by someone who knows, on an identifiable channel, on a date.
- `to document` — believed true, no written evidence yet. May appear in the document **only** with the hedge that matches its evidence ("indicated verbally by the lender, to be confirmed in the term sheet").
- `assumed` — nobody said it; the model or the drafter inferred it. **Cannot appear as a statement of fact.** Either it becomes an explicit assumption ("we assume X") or it comes out.
- `superseded` — was true, no longer is. Keep the row with the replacement's number; the history is what stops the error coming back.

**Rules**

1. **Claims expire.** A fact confirmed by message in August is not confirmed in December — permits get collected, term sheets get signed, land changes hands. Every row carries a re-verify date or a re-verify trigger (an event, e.g. "on term sheet"). Past that point the status reverts to `to document` until someone re-confirms. This mirrors the freshness protocol we apply to legal rules: same discipline, applied to project facts.
2. **Show the ledger before generating, not after.** The `to document` and `assumed` rows go to the client *before* the document is produced. That conversation takes two minutes and prevents the failure this discipline exists for: a document that contradicts, in writing, what its own signatory said last week.
3. **Confirmation needs a person and a channel**, not just a source. "The owner" is not provenance; "the owner, by message, on 13.08" is.
4. **Hedge to the evidence.** The strength of the wording must match the strength of the source. A verbal indication is not "required by the bank"; it is "indicated verbally, to be confirmed".

**Where it lives.** In `_Claude/`, with the project brief and alongside the numeric provenance produced by `folder-management`. Numbers and claims are the two halves of the same record.

---

## 1b. The same discipline, three places

Provenance is not a rule about assertions only. It is the same discipline applied to three different kinds of fact, and each has its own record:

| Kind of fact | Record | Expiry mechanism |
|---|---|---|
| **Legal rules** | the country module's source table | `Last verified` date; re-verified against official sources at each use |
| **Deal facts** | the claims ledger (above) | re-verify date or trigger event |
| **Market data** | the **sources register** (`market-research`) | date of the data, distinct from date of consultation, so the next reading is comparable |

The failure is identical in all three: a value that was true once, restated later as if it still were. And in all three the fix is the same — record the value, its origin and its date, so that re-checking is mechanical rather than a fresh investigation.

**One further rule for external data:** a single source is not verifiable by definition. Where a conclusion rests on outside figures, it needs **at least two sources of different nature**, and a reader must be able to tell which figure came from which — hence a source code beside every number. See `market-research` for the full treatment.

## 2. Single source — no document restates a fact

When two documents that travel together each restate the same facts in prose, they will diverge. Not may: will. The observed failures are always the same three — a metric quoted with two different denominators, a positioning claim that contradicts its twin, and a party described two ways.

**Rule.** Numbers come from one model or parameter file; assertions come from the claims ledger. A figure is changed in one place. No deliverable recomputes or re-narrates what another deliverable already states.

Practically: the model (or a `project.yml` derived from it) is the numeric source; `claims-ledger.md` is the prose source; teaser, FAQ, memo and DD responses are **views**. Before any two companion documents ship, diff them line by line for the same facts — that check belongs to `deal-validator` Mode B.

---

## 3. Metric names carry their denominator

The most common silent contradiction is a per-unit metric computed on two different bases — cost over saleable area in one document and investment over gross floor area in another. Both are defensible; quoted side by side without their denominators they look like an error, and the reader cannot tell which.

**Rule.** Build the denominator into the name, everywhere — variables, tab headers, table columns, prose:

```
cost_per_m2_commercial          not   cost_per_m2
investment_per_m2_GFA           not   cost_per_m2
price_per_m2_commercial         not   price_per_m2
cost_per_m3_gross_volume        not   cost_per_m3
```

Labeling makes the error *detectable*; naming makes it *impossible*. Where a document shows two bases for the same quantity, show them adjacent with both denominators visible and state which one is used for comparisons.

The same applies to time bases (`return_annual_simple` vs `return_annual_compound`, see `kpi-definitions.md`) and to population (`average_equal_weighted` vs `average_capital_weighted`, and over which deals).
