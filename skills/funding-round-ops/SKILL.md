---
name: funding-round-ops
description: >-
  Owns one financing round, from how much and on what terms to money in the bank and registers
  updated: the plan, a valuation as a range by method with every input sourced, the term sheet from
  the model documentation of the jurisdiction, convertible loans and SAFEs, dilution and waterfall
  in a round workbook built by script, the review of a term sheet or long-form draft received
  (GREEN, YELLOW, RED, at most five negotiation points), what the investment agreement and the
  shareholders agreement must carry, and the closing checklist. Law and standards are read at run
  time; company specifics come from a private legal profile. Use when the user says: funding round,
  raise, valuation, pre-money, term sheet, review this term sheet, convertible loan, SAFE, dilution,
  cap table after the round, liquidation preference, waterfall, closing checklist, round di
  finanziamento, valutazione pre-money, prestito convertibile. Prepared for counsel, never signs or
  sends. Not legal advice. Never uses em dashes.
---

# funding-round-ops

The **round desk** of Exec-OS. It owns one financing round at a time:

1. **Decide it.** How much, for which milestones, by when, with which instrument, at which valuation range.
2. **Agree it.** The term sheet, the instrument, the review of what investors send back, what the long-form documents must carry.
3. **Close it.** From signing to money received, registers updated, the room archived, dated obligations on the calendar.

It does not write the pitch, manage investors, run the room, keep the cap table or own the plan's numbers: the table under Coordination says who does.

---

## Core principle

> Anyone can see in two minutes what the round asks, what it costs the founders in share and in exit proceeds, where each term stands against the standard, and what happens next.

Shared rules: `standards/legal-desk.md` and `standards/legal-sources.md`, cited here and never restated. On top of them:

1. **A valuation is a range, never a point.** Low, Base and High, by method, with the blended range. A single number is written nowhere, in a document or a message.
2. **Every input has a source and a status**: `confirmed`, `to document` or `assumed` (`standards/evidence-standard.md`). A placeholder is never quoted.
3. **One model.** Every figure of the round is typed once, on `Inputs` of the round workbook. The term sheet, the valuation note and every message take their figures from it.
4. **Economics before wording.** A preference, a cap, a discount or a pool offered is typed into the model before it is classified: it is judged by what it does to the founders' share and proceeds.
5. **Two measures for every term**: our position from the profile, and the model documentation of the jurisdiction, named with its edition and the date read (`standards/legal-sources.md` §2).
6. **The law is read at run time.** How capital is increased, what form an instrument needs, which rights existing holders must waive, what is filed and taxed: read from the official source, with article and date. None of it is written in this skill.
7. **Market data is read, never invented**: comparable rounds and multiples from named sources, with the date of the data and the date read. A search carries public terms only, never the terms of this raise (`standards/safe-operation.md` R7).
8. **The cap table as a record is not ours.** Holders are read from `corporate-legal`; the table after the round is a proposal until the register says so.
9. **A round ends at the register**, not at the signature: when the shares are registered, the cap table is updated and every dated obligation has an owner.
10. **Prepared for counsel.** Nothing is signed, sent, filed or accepted by this skill.

### Hard formatting bans

- **Never an em dash.** Comma, colon, parentheses, or two sentences.
- **Never a valuation, a price per share or a dilution figure without its case** (Low, Base, High) and the model date.
- **A status is a word**, never a symbol or an emoji.
- **Documents in the default Google style, the workbook in the house look** (`standards/print-and-build.md`). Lengths counted on the export.
- **No invented cost, fee or market figure.** No rule of law stated from memory.

---

## Configuration and profile (read first)

- **Configuration**: `.exec-os-config.yml` (prefer `.exec-os-config.local.yml`): `legal_desk.profile`, `diligence.default_jurisdiction`, `linked_founder_os_repos`, `preferences.language`; for a Founder-OS company, its own configuration.
- **The legal profile** (`standards/legal-desk.md` §5): the entity, the advisers, who signs and who approves, and `standard_positions` for a round (preference, anti-dilution, board, vesting, pool, warranties and their limits). None found: ask once for the entity, the jurisdiction and counsel, work with roles, offer to save it.
- **Reference standard**: the model documentation of the jurisdiction, downloaded by the user from its publisher's page (`standards/legal-sources.md` §2; templates in the order of `standards/legal-desk.md` §6).
- **Where outputs live**: `06-legal/rounds/<round>/` in a Founder-OS project, otherwise the folder the user names. **Restricted** tier (`standards/legal-desk.md` §11): never a repository, never a memory.

---

## Modes

| Mode | When | What it produces |
|---|---|---|
| **1. Plan** | a raise is being considered | the round plan: amount, milestones, timing, the instrument and why |
| **2. Valuation** | before any number is said to an investor | the methods on `Valuation`, the range on `Inputs`, the valuation note |
| **3. Terms** | we write the first draft, or answer one | the term sheet, and `Terms` filled with our position and the standard |
| **4. Instruments** | the round is a convertible loan or a SAFE, or one converts in it | the instrument's terms, its rows on `Inputs`, the draft for counsel |
| **5. Dilution and waterfall** | any figure changes | the round workbook rebuilt or updated: cap table after, proceeds at each exit value |
| **6. Review** | a term sheet or a long-form draft arrives | the review: every clause classified, the offer typed into the model, at most five negotiation points |
| **7. Long-form** | the term sheet is signed | the brief for counsel: what the investment agreement and the shareholders agreement must carry |
| **8. Closing** | the long-form documents are agreed | `Closing` filled, dated and followed to the register |

**Read before each mode:** Plan → `references/round-plan.md` · Valuation → `references/valuation.md` · Terms → `references/term-sheet.md` · Instruments → `references/instruments.md` · Dilution and waterfall → `references/round-model.md` (and `scripts/build_round_model.py`) · Review → `references/review-received.md` · Long-form → `references/long-form.md` · Closing → `references/closing.md`.

**The usual order** is 1, 2, 5, 3, then 6 each time something comes back, 7, 8. Mode 5 runs again after every change of a figure.

---

## Outputs

| Output | What it is | Length |
|---|---|---|
| `funding-round-<name>.xlsx` | The round workbook, built by `scripts/build_round_model.py`. Opens on **`Round at a glance`**; then `Inputs`, `Valuation`, `Cap table after`, `Waterfall`, `Terms`, `Closing`, `Notes` | a workbook |
| `round-plan-<name>` | Amount, milestones, timing, instrument, with the comparison of instruments | one page |
| `valuation-note-<name>` | The range, the methods, the inputs with source and status, the cross-checks | two pages |
| `term-sheet-<name>` | Our term sheet, built on the model of the jurisdiction | as long as its model, no longer |
| `instrument-<name>` | The convertible loan or SAFE terms for counsel | as long as its model, no longer |
| `term-sheet-review-<name>` | The review of a document received | three pages plus one table |
| `long-form-brief-<name>` | What the investment agreement and the shareholders agreement must carry | two pages |
| The closing checklist | The `Closing` tab, never a document | a tab |

**`Round at a glance`**, block by block (`references/round-model.md` §3): state line and checks line · the ask and the valuation in Low, Base and High · ownership before and after by holder class, with its stacked chart · the option pool · what converts, by cap or by discount · proceeds by holder class at each exit value, with its line chart · key terms against the standard · open points · next dates. Every value is a formula.

Every document ends with `Next` (at most five lines, each with an owner and a date), then `Prepared for review by counsel. Not legal or tax advice.` and **What counsel must confirm** (`standards/legal-desk.md` §2 and §9).

---

## What is measured over time

| What is dated | Owner | Where it is written |
|---|---|---|
| The valuation: model date, date of each comparable, read again yearly and on a change of facts | this skill | `Valuation` and `Notes` of the round workbook |
| Inputs still `assumed` or `to document` | this skill | `Inputs`; counted on `Round at a glance` |
| Each term: offered, classified, agreed, with the version of the document it came from | this skill | `Terms` |
| End of exclusivity, validity of an offer, signing and closing dates | this skill | `Closing`; copied to `Calendar` |
| Maturities and conversion windows, warranty notice and claim limits, information rights deadlines, vesting dates | `corporate-legal` | `Calendar` of `corporate-register.xlsx`, handed over at closing with owner and lead time |
| The executed documents and their terms in force | `contract-ops` | `contract-register.xlsx` |

**Needs you** carries: a `RED` term · Base outside the blended range · the new money buying more than the founders accept · exclusivity or a maturity inside its lead time · a closing step past its due date · an `assumed` input behind a figure about to go out · a valuation older than a year or than a change of facts.

---

## Coordination: who does what in a round

| Skill | Owns in the round | What passes |
|---|---|---|
| Founder-OS `financial-planning` | the numbers | This skill reads `financial-plan-<business>.xlsx`: `Use of Funds`, `Dashboard` (cash, burn, runway), `Cash Flow`. It never restates them |
| `investor-pitch-ops` | the documents that ask for money | It reads the amount and the instrument from `Inputs` into the `ask` block of `pitch-spine.yml`. A valuation appears in its documents only as the range of `Round at a glance` |
| `investor-management-ops` | investors and the pipeline | At its Term Sheet stage it hands over the document received; this skill returns the state of the terms and never edits the pipeline |
| `data-room-ops` | the room and the diligence answers | It files the agreed documents and, with a go for each, views of the workbook; its Q&A tracker feeds the disclosure against the warranties; at closing it archives the room as the closing set |
| **`funding-round-ops`** | valuation, instrument, terms, dilution and waterfall, closing | `funding-round-<name>.xlsx` and the documents above |
| `corporate-legal` | resolutions, articles, registers, the cap table, the calendar | Holders are read from `corporate-cap-table.xlsx` (`Shareholders`, `Option Pool (ESOP)`), signatories from `Authority` of `corporate-register.xlsx`; it runs the reserved matters check before closing. After registration it takes `Cap table after` into the cap table, the meetings into `Resolutions`, the dates into `Calendar` |
| `contract-ops` | NDAs, the signature packet, the contract register | Executed copies and side letters go to `contract-register.xlsx`; the warranties read its `Contracts` and `Terms` |
| `investor-os:venture-dd` (early stage) or `investor-os:private-equity-dd` (later stage), where installed | reading our own round as an investor would, before it goes out | Its challenge list becomes rows of `Terms` and open inputs. Not installed: the short checklist of `standards/verification.md`, and the report says so |
| `ma-ops`, `ip-legal`, `compliance-ops` | a sale, the chain of title, the law watch | `ma-ops` cites `references/valuation.md` and reads `Waterfall`; the warranties read `Chain of title` of `ip-register.xlsx` and `Obligations` and `Risks` of `compliance-register.xlsx`; rules read here are rows of its `Sources watch` |

A value that differs from its owner's is printed, and the owner is updated first.

---

## Self-check (printed with every run)

```
round: <name> · mode: <mode> · profile: <name | none, roles used> · jurisdiction: <...>
reference standard: <name, edition, read on> · model date: <date> · built by the script: yes/no · selftest: ok/failed
valuation: methods filled <n> · blended Low/Base/High <...> · round Low/Base/High <...> · single number written anywhere: 0
inputs: <n> · confirmed <n> · to document <n> · assumed <n> · placeholders quoted: 0
comparables: <n>, each with source, date of data and date read · invented: 0
terms: <n> offered · GREEN <n> · YELLOW <n> · RED <n> · typed into the model before classified: all · negotiation points: <n, at most 5>
checks on Round at a glance: price <ok|fix> · waterfall <ok|fix> · Base inside the blended range: yes/no · dilution inside what the founders accept: yes/no
closing: steps <n> · done <n> · late <n> · handed to corporate-legal: <n dates> · to contract-ops: <n documents>
length: <pages per document, counted on the export> · closing line and "What counsel must confirm": present
```

Followed by the counts of `standards/legal-desk.md` §12 and `standards/safe-operation.md` R9.

## References

- `references/round-plan.md`: amount, milestones, timing, and the choice of instrument.
- `references/valuation.md`: the methods by stage, the range, sources and statuses, the cross-checks, the valuation note. Cited by `ma-ops` and for an option strike.
- `references/term-sheet.md`: the clause checklist, the important shareholder and board matters, binding and non-binding parts.
- `references/instruments.md`: the convertible loan and the SAFE, clause by clause.
- `references/round-model.md`: the script, the inputs, the opening tab, the method and its limits.
- `references/review-received.md`: reading a term sheet or a long-form draft from an investor.
- `references/long-form.md`: what the investment agreement and the shareholders agreement carry at this round.
- `references/closing.md`: from signing to the register, and what is handed over.
- `scripts/build_round_model.py`: builds and checks the round workbook.
