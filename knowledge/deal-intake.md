<!-- MIRROR of RealEstate-OS `knowledge/deal-intake.md` at commit 6f1953c, synced 2026-11-04. Do not edit here: edit it in RealEstate-OS and run scripts/sync_re_mirror.py. Inside Exec-OS, `knowledge/...` is this mirror; the RealEstate-OS skills named below (business-plan, market-research, deal-validator, folder-management, foreign-investment-compliance, capital-structuring, investor-teaser, dd-dataroom) run from the realestate-os plugin when it is installed, otherwise follow the routing table in the Exec-OS skill that cites this file. -->

# Deal intake — ask, don't infer

Documents tell you what was true on the day they were written. They do not tell you what is true now, and they never tell you what was agreed verbally. **Every fact a document cannot settle must be asked with a closed answer set, before anything is generated.**

The failure this prevents is specific and repeats: a permit status inferred from a dated file, written as fact, corrected by the client, re-inferred from another dated file the next round, corrected again. Three rounds, three different states, because nobody ever asked the question with a fixed list of possible answers.

> Related: `evidence-standard.md` records assertions and their provenance; this file is how the assertions get *created*. Intake answers feed the claims ledger with `source = principal`, `channel`, `date`.

## How to run it

**One block, before generating.** Not drip-fed. Answers go to `deal-intake.yml` in the operation's `_Claude/` folder, next to the project brief, and **every downstream deliverable reads that one file** — teaser, FAQ, market annex, model. No deliverable asks these questions again or answers them differently.

**Closed answers.** Where an enum is given below, the answer is one of those values. Free text invites the drafter to interpret, which is the failure mode. Local terminology maps *into* the enum — record the local term alongside, never instead.

**BLOCKING vs recorded.** `BLOCKING` items stop generation of an investor-facing document until answered: these are the ones where a wrong inference produces a false statement rather than a missing number. The rest are recorded and marked `[not provided]` if absent.

`business-plan` blocks on the subset that changes the numbers. `investor-teaser` blocks on the full set — prose is where false statements land.

---

## A · Costs and capital structure

- **BLOCKING** — For each cost heading, **what exactly does it contain?** Land, design, professional fees, financing charges, contingency: which heading holds which. A heading whose contents are assumed is a heading that will be described wrongly.
- **BLOCKING** — **Indirect tax regime:** `included` | `excluded` | `partially_recoverable`, and on which lines. Where sales of the asset class are exempt, input tax is not recoverable and stays in the cost stack.
- **BLOCKING** — **How investor capital is paid in:** `single_tranche_at_closing` | `on_call` | `predefined_tranches`. If `on_call`, what event triggers a call?
- **BLOCKING** — **Conditions precedent to closing:** permit issued, credit approved, pre-sales threshold, other. List them.
- **BLOCKING** — **Form of the sponsor's own contribution:** `cash_already_paid` | `subordinated_works` | `deferred_fees` | `contribution_in_kind`. And **subordinated to what** — repayment of the lender, or of the investor? The distinction decides whether the sponsor is exposed or merely deferred.

## B · Land and site

- **BLOCKING** — Current owner, and the title by which the vehicle acquires: `already_owned_by_sponsor` | `purchase_right_or_option` | `purchase_from_third_party` | `contributed_in_kind` | `leasehold`.
- **BLOCKING** — **Who receives the purchase price?** If wholly or partly a related party, it is declared (feeds the related-party register in `capital-structuring`).
- Original purchase price and date, where different from the value carried in the model.

## C · Permits and authorisations

- **BLOCKING** — **Status of the authorisation process, one value only:**
  `not_filed` | `filed` | `filed_and_approved` | `permit_issued` | `final_and_unappealable`
  Record the local term for the state alongside the enum. Never describe a state you inferred from a document date.
- **BLOCKING** — **Objections / appeals:** none, pending, resolved. If resolved, how.
- When the construction start period begins to run, and its expiry.

## D · Construction contract and warranties

- **BLOCKING** — **Who is the main contractor**, and how is it to be named in the documents: legal name, or generic role? (Where the contractor is a related party, this is also a related-party disclosure.)
- **BLOCKING** — **Who contractually absorbs cost overruns** not arising from an approved variation: `main_contractor` | `vehicle` | `shared_pro_rata`. This decides where the risk sits, and therefore where it must be measured.
- Contract form: `lump_sum` | `fixed_price` | `measured_unit_rates`. **These are not synonyms** and they differ in renegotiability — use the local standard's term of art, never a paraphrase (`capital-structuring`, terms of art).
- Warranties and durations: apparent defects, latent defects, delay penalties, performance bond.
- **BLOCKING** — **Who handles warranties, remedial work and the customer after completion**, and at whose cost. It is a real obligation and usually an unclaimed strength.

## E · Financing

- **BLOCKING** — **Status:** `no_contact` | `indicative_discussion` | `term_sheet` | `credit_approved`.
- LTV by phase (site acquisition, construction facility) and the average LTV carried in the model.
- Rate: fixed or to be fixed. Personal guarantees required from the sponsor.
- Pre-sales threshold required for drawdown.

## F · Lexicon and placement

- **BLOCKING** — **One term for the sponsor party**, used across the entire document set, never alternated. Record it in `deal-intake.yml` as `lexicon.sponsor_term`, with its grammatical number — a singular-to-plural switch breaks verb agreement everywhere it appears.
- In the waterfall, are beneficiaries named by legal entity or by role?
- Does the market analysis sit inside the teaser, or in a dedicated annex? (Default: annex — see `market-research`.)

---

## Derived writing rules

The point of the intake is not to collect data. It is to make the prose **mechanical**: each answer switches a phrasing on or off, so the wording stops being a judgment call.

```
if sponsor_contribution.form == subordinated_works:
    forbidden  "paid out of their own pocket", "costs advanced", "contributed cash"
    required   "contributes no cash", "subordinates <amount> of works, deferred and
                subordinated to <subordination target>"

if capital.mode == on_call:
    forbidden  "single tranche", "paid in full at closing"
    required   "drawn on call, against <trigger>"
    propagate  teaser, FAQ, waterfall, KPI table — every place capital timing appears

if permit.status != permit_issued:
    forbidden  "obtained", "granted", "only collection remains"
    required   state the exact status, and the closing condition if one exists
    consistency the SAME status in every place it appears — see below

if overruns.absorbed_by == main_contractor:
    teaser     sensitivity varies the SALE PRICE only
    internal   the price × overrun matrix belongs in the sponsor's own business plan,
               because the risk is theirs and must be measured where it falls
    required   explain in the teaser WHY cost is not a variable, or the absence reads
               as an omission
if overruns.absorbed_by == vehicle:
    teaser     the two-variable matrix stays in the teaser

if market_analysis.placement == annex:
    teaser     positioning section carries the summary and cites the annex
    constraint no market statistic in the teaser that is not in the annex

lexicon:       one term for the sponsor party, and after any global replacement
               verify grammatical agreement on the RENDERED text, not the source
```

## The state-consistency rule

A status is not written once. A permit status typically appears in the **subtitle, the operation section, the risk table, the timeline, the next steps, and the disclaimers** — six places, edited one at a time, which is how a document ends up asserting two different states about itself.

**Rule:** when a status changes, enumerate every occurrence and update them together, then verify. Applies to any state-like fact: permit, financing status, pre-sales, land title, contractor appointment. `deal-validator` Mode B check 3 tests for it; do not rely on that alone — build the document so the status is written from one variable.

## Grammatical agreement after a global replacement

Changing the term for a party across a document leaves verbs, articles and adjectives agreeing with the old word. `grep` proves the old string is gone; it says nothing about whether the sentences still work. **Read the rendered output.** A singular-to-plural change is the worst case and the most common.
