# Deal intake: ask, don't infer

Documents say what was true on the day they were written. They do not say what is true now, and never what was agreed verbally. **Every fact a document cannot settle is asked with a closed answer set, before anything is generated.**

The failure this prevents repeats: a status inferred from a dated file, written as fact, corrected by the principal, re-inferred from another dated file, corrected again. On one asset-financing teaser the first version gave the commercial partner a 30% cut and no reserved inventory; the real terms (a 20% success fee and five reserved slots) arrived only after the document had gone out.

> **Real estate:** run `knowledge/deal-intake.md`, the RealEstate-OS questionnaire mirrored word for word. The sets below cover every other subject.

## How to run it

- **One block, before generating.** Not drip-fed. Answers go to `deal-intake.yml` beside the subject's brief, and every deliverable reads that one file: teaser, deck, memo, FAQ, DD answers, data room index. Nobody asks twice, nobody answers differently. Before writing the intake, the ledger or the spine into a folder under version control, read the remote's visibility; public or not read: write them beside the repository and say so.
- **Closed answers** where an enum is given. Local terminology maps *into* the enum, recorded beside it, never instead of it.
- **BLOCKING vs recorded.** A `BLOCKING` item stops any outward document until answered: these are the ones where a wrong inference produces a false statement rather than a missing number. Unanswered blocking items stamp the output `DRAFT, NOT FOR CIRCULATION` with the open questions on page one. Other items are recorded and marked `[not provided]` if absent.
- **Light path.** A one-off document for a small vehicle does not need the whole machinery of a company project: this intake, the claims ledger and the model are enough. Nothing else is created.

## Set 0: every subject

- **BLOCKING** Who is the subject: the legal entity, or the asset and its owner. One term for it, used everywhere (`lexicon.subject_term`, with its grammatical number).
- **BLOCKING** Who is the reader: `equity_investor` | `lender` | `existing_investor` | `customer` | `partner` | `press` | `grant_evaluator` | `insider`.
- **BLOCKING** What is asked of the reader: amount, instrument (`equity` | `convertible` | `profit_share` | `senior_debt` | `subordinated_debt` | `lease` | `purchase` | `partnership` | `none`), and by when.
- **BLOCKING** Which documents in the folder belong to the subject, and which are other projects (evidence-standard §5).
- The issuer's own track record, if any: deals or periods closed, with realised figures. Never borrowed from another entity.

## Set A: a company raising equity or convertible capital

- **BLOCKING** Stage and round: amount, instrument, pre-money or cap and discount, lead if any, what is already committed.
- **BLOCKING** Use of funds over a stated period, and the milestone it reaches.
- **BLOCKING** Runway today, from the financial plan, with its date.
- **BLOCKING** Cap table before and after, fully diluted, with the option pool.
- **BLOCKING** Traction claims the document will make, each with its source (contract, invoice, dashboard, letter of intent).
- The Founder-OS project path, if one exists: then vision, problem, market, competitors, pricing, plan and voice are read from it (see the routing in `investor-pitch-ops`), and only what it cannot answer is asked. The intake is written into that project only after its remote's visibility was read (How to run it).

## Set B: an operating asset or a vehicle financed by debt

- **BLOCKING** Asset specification: what it is, capacity, location, expected life.
- **BLOCKING** Capex: total and by line, each line `offer` (with the supplier and date) or `benchmark` (with its source).
- **BLOCKING** Sales model: `own_sales` | `concessionaire` | `mixed`.
- **BLOCKING** Commercial partner terms: fee type and level (success fee, retainer, revenue share), and on what base.
- **BLOCKING** Reserved inventory: capacity kept by the owner, capacity given to the partner, capacity sold.
- **BLOCKING** Payments to the site or asset owner: rent, fee or revenue share, or `none_confirmed_in_writing`.
- **BLOCKING** Financing request: amount, tenor, amortisation, collateral offered, guarantees, equity in.
- **BLOCKING** Permits and authorisations: each one `granted` | `applied` | `to_apply` | `not_required_confirmed`, with the authority. The local regulatory check in `investor-pitch-ops` runs on these.
- Revenue drivers: capacity, price per unit and period, fill rate assumption with its source.
- Opex by line, with offer or benchmark.

## Derived writing rules

The intake exists to make the prose mechanical: each answer switches a phrasing on or off.

```
if instrument in (senior_debt, subordinated_debt):
    forbidden  equity vocabulary as the headline: "return on equity", "multiple", "upside"
    required   debt service coverage per year, the downside case, collateral, documents to deliver

if permit.status != granted:
    forbidden  "obtained", "granted", "only collection remains"
    required   the exact status, the authority, and the condition it places on the deal

if capex.line.source == benchmark:
    required   "benchmark, [source], [date]" beside the figure; never presented as a quote

if owner_fee == none_confirmed_in_writing:
    forbidden  "no fee is due"
    required   "no fee indicated by the owner, to be confirmed in the lease"

lexicon:       one term for the subject and one for each party; after any global
               replacement, verify grammatical agreement on the RENDERED text
```

## The state-consistency rule

A status appears in several places: subtitle, body, risk table, timeline, next steps, disclaimer. **Write it from one variable**, and when it changes enumerate every occurrence and update them together. Applies to any state-like fact: permit, financing, contract, title, commitment.
