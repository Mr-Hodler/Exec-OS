# The round plan

**Read this before** Mode 1: how much, for which milestones, by when, with which instrument. It ends with one page and the first rows of `Inputs`.

## 1. How much: the amount follows the milestones

Read Founder-OS `financial-planning` (`financial-plan-<business>.xlsx`): `Use of Funds`, `Cash Flow`, and `Dashboard` for cash, burn and runway. Without a plan, ask for those figures and mark them `to document`.

State three sizes, each with what it reaches:

| Size | What it is |
|---|---|
| Minimum | reaches the next milestone and nothing more |
| Target | reaches it with a margin, in months, chosen by the user |
| Maximum | the most the founders would take, given the dilution they accept |

The target goes to `New money` on `Inputs` with its source. The dilution the founders accept goes to its two rows (from, to): their own answer, asked once, `confirmed` with the date.

## 2. For which milestones

A milestone is what the next investor will ask to see, not an internal task. For each: the measure, the target, the date, the cost, the owner. Read the gates of Founder-OS `roadmap-ops` (`timeline.xlsx`) where they exist. The plan names **the one milestone that makes the next round possible**, and what happens if it slips by a quarter.

## 3. By when: work back from the cash

1. The month cash runs out, from `Dashboard`, with the plan's date.
2. The latest date money must arrive: that month less the margin the user sets.
3. Back from there, the stages: prepare, approach investors, term sheet, diligence and long-form documents, closing and registration.

**Each duration is the user's assumption, written as one.** None is supplied by this skill. The dates go to `Closing` and to the shared timeline. A plan whose stages do not fit before the cash date says so in its first line and proposes a bridge (section 4) or a smaller first closing.

## 4. Which instrument

| | Priced equity | Convertible loan | SAFE or its local equivalent |
|---|---|---|---|
| What it is | new shares at a price agreed now | a loan that becomes shares at the next round, under a cap, at a discount, or both | a right to future shares, with no interest and usually no maturity |
| Dilution | known at signing | known only at conversion | the same; several of them stack |
| Control | investor rights start now: board, consent matters, information | the holder is a creditor until conversion | few rights until conversion; read the side letters |
| Cost and form | the full set of documents and the formalities of a capital increase | one short agreement now; the formalities at conversion | the shortest, where local law knows the instrument |
| Speed | slowest | fast | fastest |
| What it defers | nothing | the valuation and the investor rights | the same, and repayment |
| What can go wrong | a price fixed in a weak moment | maturity with no round; debt on the balance sheet | local law or tax may treat it as debt, as equity or as something else |
| Fits | a lead investor exists and the company can be priced | a bridge to a round expected inside the term | the same, where the instrument is established |

Rules for the choice:

- **Model every candidate** before recommending one: the same amount as priced equity and as a convertible, at the cap and at the discount. The comparison is `Founders, % after` and the proceeds at each exit value.
- **How local law treats the instrument is read at run time** (`standards/legal-sources.md`): form, the rights existing holders must waive, subordination, the balance sheet, taxes. Unread: `not verified`, first in **What counsel must confirm**.
- **A deferred valuation is not a higher one.** The cap is a valuation: it goes through Mode 2 like a pre-money.
- **Existing instruments decide too.** List every convertible already signed, with its maturity and conversion terms (`references/instruments.md`): a round that makes them convert changes the price everybody pays.

## 5. What Plan writes

- **`Inputs`**: `New money`; the dilution the founders accept; the pool target and its timing; holders, from `corporate-cap-table.xlsx`; every convertible already signed.
- **`Closing`**: the target date of each stage.
- **`round-plan-<name>`, one page**: the ask in one line; the three sizes; the milestones (milestone, measure, date); the timeline back from the cash date; the instrument and the two figures that decided it; what is still `assumed`; `Next`.

The plan carries no valuation: the range comes from Mode 2. Amount and instrument go to `investor-pitch-ops` (`ask` in the pitch spine) once the user confirms them.

## Checks for this file

- [ ] The amount is derived from the milestones and the plan's cash, with the plan's file and date as source.
- [ ] The cash date and the latest arrival date are stated; every duration is marked as an assumption.
- [ ] Each instrument considered was modelled; the recommendation cites two figures from the workbook.
- [ ] The local treatment of the instrument read from the official source, or `not verified` and first for counsel.
- [ ] One page on the export, with no valuation.
