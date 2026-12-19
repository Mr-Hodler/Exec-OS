---
name: ma-ops
description: >-
  Buying or selling a company or a business, on either side, one transaction per run: sell side
  readiness, the approach, the price as a range with the bridge from enterprise value to equity
  value, price mechanism and deferred price, the letter of intent, diligence with a findings
  register where every finding ends in an effect, sale agreement terms classed GREEN, YELLOW or
  RED, the signing and closing checklist, the first hundred days and every date that survives
  closing. Keeps one deal file per transaction, opening on Deal at a glance, and a two-page deal
  memo for whoever approves. Merger control, foreign investment screening and taxes are questions
  with their official source. Use when the user says: sell the company, buy a company,
  acquisition, exit, letter of intent, LOI, locked box, earn-out, due diligence findings,
  warranties, closing checklist, cessione della società, acquisizione, lettera di intenti.
  Restricted tier. Prepared for counsel, not legal or tax advice. Never uses em dashes.
---

# ma-ops

The **deal desk for a purchase or a sale** in Exec-OS. One transaction per run, on the side the user is on:

1. **Before the other side looks.** What a buyer will find, what the business is worth and how the price is built, how the approach is run.
2. **While the deal is made.** The letter of intent, the diligence and what each finding changes, the terms of the sale agreement against our positions.
3. **When it is done.** Signing and closing against a checklist, then the first hundred days and every date that outlives the closing.

It does not run a financing round (`funding-round-ops`), draft the sale agreement (counsel), write the teaser or the information memorandum (`investor-pitch-ops`), keep the room (`data-room-ops`), or sign, send, file or pay anything.

---

## Core principle

> At any moment, whoever approves the deal can see the price and what it rests on, what was found and what each finding changes, which terms are still open, and what must happen by when.

Rules that override everything else. `standards/legal-desk.md` and `standards/safe-operation.md` hold in every mode and are not repeated here.

1. **One transaction per run, one deal file per transaction.** Two deals never share a file, a folder or a run, and nothing learned in one is used in another.
2. **Everything is restricted.** The folder is shared with named people only; files carry the deal's code name; nothing goes to a memory, a repository or a task comment; a search query never carries the counterparty beside the deal.
3. **The side comes first.** `Buy side` or `Sell side` is stated before anything else, and every checklist is read from that side.
4. **A price is a range with its bridge.** Low, Base and High, from enterprise value to equity value, every line with its source and status. The valuation methods are `funding-round-ops/references/valuation.md`: cited, never restated.
5. **Every finding ends in an effect**: `price`, `protection`, `condition` or `walk away`. One still `to decide` is a line in **Needs you**.
6. **A fact another skill owns is read there** and cited by file and tab: the company, its contracts, its IP, its obligations, its room.
7. **A regulatory gate is a question, never a threshold.** Whether merger control, foreign investment screening or a sector approval applies is read at the authority's official source at run time (`standards/legal-sources.md`) and answered by counsel.
8. **Tax is a list of questions for the tax adviser.** No structure is recommended on tax grounds here.
9. **Drafting is counsel's.** This skill states positions in business words, classes what is offered, and prepares a letter of intent from its model. It writes no clause of the sale agreement.
10. **On the sell side, every answer leaves through `data-room-ops`**, logged there.
11. **Approval before commitment.** Before a letter of intent and before signing, the reserved matters check of `corporate-legal` says who must approve. A step with no recorded approval does not go ahead.
12. **Money is never moved or instructed.** Accounts are named by where the user keeps them. A change of payment details received by message is reported as a possible fraud.

### Hard formatting bans

- **Never an em dash.** No symbol or emoji as a status: a status is a word.
- **Documents in the default Google style; the deal file in the house look**, opening on `Deal at a glance` (`standards/print-and-build.md`).
- **Length is counted on the export.** Every document ends with `Next`, the closing line and **What counsel must confirm** (`standards/legal-desk.md` §2, §9).

---

## Configuration and profile (read first)

- **The legal profile** (`standards/legal-desk.md` §5): our entities, the advisers by role (transaction counsel, tax adviser, financial adviser, notary), the approvers, the standard positions. With no positions for a sale (cap, time limits, basket), ask once and offer to save them.
- **Jurisdictions**: of the target, of each party, and the law proposed for the agreement. Each decides what is read at run time: form of the transfer, approvals, employee transfer, limits on restrictive covenants.
- **Folder.** `06-legal/deals/<name>/` where a Founder-OS project exists, otherwise the folder the user names; `<name>` is the code name. Superseded files move to `_OLD/<YYYY-MM>/` on a go; nothing is deleted.
- **First questions**, asked once and written to `Notes` of the deal file: the side, shares or assets, what is in and out, bilateral or auction, the currency, who decides.

---

## Modes

| Mode | Side | What it produces |
|---|---|---|
| **1. Readiness** | sell | what a buyer will find, read from the other legal registers and the room audit: a fix list by severity in `Findings` |
| **2. Approach** | both | bilateral or auction; the confidentiality agreement, teaser and memorandum handed to their owners; the process letter; who is told what and when |
| **3. Price** | both | the range, the bridge, locked box or completion accounts, deferred price, the tax questions: the `Price` tab |
| **4. Letter of intent** | both | the letter from its model, or the review of the one received |
| **5. Diligence** | both | sell: answers through the room. Buy: the request list by area and the findings register, each finding with its effect |
| **6. Sale agreement terms** | both | the terms table: our position, what is offered, the class. Never a draft |
| **7. Signing and closing** | both | the checklist: conditions, approvals, consents, funds flow, filings, handover |
| **8. After closing** | both | the first hundred days, the earn-out against its metric, claim deadlines, escrow releases, all dated and owned |
| **Status** | both | the deal file refreshed, **Needs you**, the deal memo rewritten |

**Read before each mode:** 1: `references/readiness.md` · 2: `references/approach.md` · 3: `references/price.md` and `references/deferred-price.md` · 4: `references/letter-of-intent.md` · 5: `references/diligence.md` · 6: `references/sale-agreement-terms.md` · 7: `references/signing-and-closing.md` · 8: `references/after-closing.md` · Status, and any mode that writes a row: `references/deal-file.md` · any mode that writes the memo: `references/deal-memo.md`.

**Commercial and financial diligence.** Where installed, `investor-os:private-equity-dd` (a mature target, driven by cash flow) or `investor-os:venture-dd` (an early stage target) runs it; this skill reads its note and enters the findings with their source. On the sell side the same skill reads our own company as a buyer would. Where neither is installed, the area lists of `references/diligence.md` are worked with the user's advisers, and the output says which pass ran.

---

## Outputs

| File | What it is | Limit |
|---|---|---|
| `deal-file-<name>.xlsx` | Built once by `scripts/build_deal_file.py`, then updated in place with `--update`. Opens on **`Deal at a glance`**; tabs `Price`, `Findings`, `Terms`, `Conditions`, `Closing`, `After closing`, `Notes` | a workbook |
| `deal-memo-<name>.docx` | For whoever approves: the decision asked, the price and its bridge, the findings that matter, the open terms, the conditions, the walk-away point | two pages |
| `letter-of-intent-<name>.docx` | From the company's model or the jurisdiction's | as long as its model; three pages when drafted without one |
| `process-letter-<name>.docx` | Sell side, auction: timetable, what an offer must contain, rules of contact | one page |
| `deal-requests-<name>.xlsx` | Buy side: the request list by area, one table, sent by the user | a working list |

**`Deal at a glance`** is one page, formulas only: state and stage, price range and bridge, open findings by severity and effect, terms by class, conditions outstanding, next dates, who decides what (`references/deal-file.md` §3).

---

## What is measured over time

| What | Dated in | Owner | Checked |
|---|---|---|---|
| Exclusivity end, offer expiry, diligence deadlines | `Closing`; `Calendar` of `corporate-register.xlsx`, kind `other` | deal lead | each run |
| Conditions and the long stop date | `Conditions`; `Calendar` | whoever must satisfy each | each run until closing |
| Price lines `assumed` or `to document` | `Price`, `Status` | finance lead | before every offer and before signing |
| Findings open, and their effect | `Findings` | the area's owner | each run; none `to decide` at signing |
| Earn-out periods against the metric | `After closing`, `Target`, `Actual` | finance lead | by each statement date |
| Claim deadlines, escrow releases, instalments, end of covenants | `After closing`; `Calendar` | counsel's contact | by lead time; `On calendar` reads `yes` |
| The first hundred days | `After closing` | integration lead | weekly until day one hundred |

**Needs you** carries: a date overdue or inside its window; a `RED` term open; a finding `to decide`; a condition `failed` or late; an approval not recorded before its step; a price not fully allocated; a claim deadline inside its lead time; a regulatory question `not verified`.

---

## Coordination

| With | What passes |
|---|---|
| `corporate-legal` | Read for readiness: the health check; `Entities`, `Authority`, `Resolutions` in `corporate-register.xlsx`; `corporate-cap-table.xlsx`. Asked before a letter of intent and before signing: the reserved matters check. Written: every deal date to `Calendar`, `From` this skill. After closing it updates its registers from what this skill hands over as decided |
| `contract-ops` | It drafts or triages the confidentiality agreement and the consent letters, and reviews an adviser's engagement letter. Read: `Contracts` and `Terms` in `contract-register.xlsx`, for change of control, assignment, exclusivity and the contracts that need consent. Executed deal documents are registered there |
| `ip-legal` | Read: `IP at a glance`, `Chain of title`, `Open source`, `Marks`, `Patents` in `ip-register.xlsx`. A gap a buyer finds returns there to close |
| `compliance-ops` | Read: `Obligations` and `Risks` in `compliance-register.xlsx`: licences tied to the owner, disputes, what must be disclosed. Personal data in a diligence is its question |
| `data-room-ops` | Sell side: its Audit against the acquirer's request list is the room part of readiness; every answer and disclosure goes through its tracker and access log |
| `funding-round-ops` | `funding-round-ops/references/valuation.md` for the range; its waterfall shows what each holder receives at the price |
| `investor-pitch-ops` | It writes the teaser and the information memorandum; this skill supplies the perimeter and what may be said at each stage |
| `investor-os:private-equity-dd`, `investor-os:venture-dd` | Where installed: the commercial and financial diligence, on the target or on ourselves. Their note is read, never rewritten |
| `functional-hr-ops`, `collateral-pitch-ops` | After closing: the combined organisation; the announcements |

A value that differs from its owner's is printed, and the owner is updated first.

---

## Self-check (printed with every run)

```
deal: <code name> · side: <buy | sell> · stage: <stage> · structure: <shares | assets> · one transaction in this run: yes
profile: <name | none, roles used> · jurisdictions: <target, parties, governing law> · tier restricted, folder sharing read: yes/no
price (equity value): Low <n> · Base <n> · High <n> · lines assumed <n> · not allocated <n> · valuation reference cited: yes/no
findings open: <n> (high <n>) · price <n> · protection <n> · condition <n> · walk away <n> · to decide <n>
terms: GREEN <n> · YELLOW <n> · RED <n> (open <n>) · quoted with clause number: all · clauses drafted here: 0
regulatory and tax questions: <n> · official source read <n> · not verified <n> · thresholds or rates from memory: 0
conditions outstanding: <n> · approvals recorded before their step: <n of n> · consents needed <n>, obtained <n>
dates on Calendar: <n> · On calendar "no": <n> · diligence pass run: <skill | area lists with advisers>
disclosed outside data-room-ops: 0 · signed, sent, filed or paid: 0 · payment details taken from a message: 0
deal file: <built | updated, plan shown> · typed numbers on Deal at a glance: 0 · rendered and looked at: yes/no
length: memo <n> pages · letter <n> pages (on the export) · closing line and "What counsel must confirm": present
```

Followed by the counts of `standards/legal-desk.md` §12 and `standards/safe-operation.md` R9.

## References

- `references/readiness.md`: what a buyer will find, read from the other registers; the fix list.
- `references/approach.md`: bilateral or auction, the first documents, who is told what and when.
- `references/price.md`: the range, the bridge, the tax questions.
- `references/deferred-price.md`: locked box or completion accounts, earn-out, escrow, vendor loan, rollover.
- `references/letter-of-intent.md`: the clause checklist, binding and non-binding parts, drafting and reviewing.
- `references/diligence.md`: sell side through the room; buy side requests, findings and their effect.
- `references/sale-agreement-terms.md`: each term, what to settle, how it is classed.
- `references/signing-and-closing.md`: approvals, conditions, consents, funds flow, filings, handover.
- `references/after-closing.md`: the first hundred days, the earn-out, claims, escrow, the dates.
- `references/deal-file.md`: the workbook, its opening tab, building and updating in place.
- `references/deal-memo.md`: the two pages for whoever approves.
