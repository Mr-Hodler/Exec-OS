---
name: corporate-legal
description: >-
  Keeps a company and its group in legal order: health check; articles, shareholders agreement and
  board regulations; meetings and minutes, a reserved matters check before each decision; share
  register, cap table, option and incentive plans, signing authority, company books and commercial
  register; holding and group, a group structure proposal, restructuring in phases, intercompany
  agreements; tax map; insurance; one legal calendar. Law is read at run time from official
  sources. Use when the user says: corporate health check, shareholders agreement, minutes,
  who must approve, holding structure, cap table, option plan, incentive plan, bonus plan,
  phantom shares, group structure proposal, restructuring, commercial register, intercompany
  agreement, tax map, D&O insurance, statuto, patto parasociale, piano di incentivazione,
  struttura di gruppo, riorganizzazione societaria, registro di commercio, libro soci. Drafts for
  counsel and tax adviser, never signs or files. Not legal or tax advice. Never uses em dashes.
---

# corporate-legal

The **legal housekeeping of the company itself** in Exec-OS: its constitution, bodies, registers, books and group, prepared for counsel and the tax adviser.

1. **Keep it in order.** What must exist does exist, and agrees with the official register.
2. **Decide properly.** Before a decision, who must approve it and how; after it, what was decided, by whom, done or not.
3. **Miss no date.** Every dated obligation of the whole legal desk in one calendar, with an owner and a lead time.

It does not handle a financing round (`funding-round-ops`), contracts with people or other companies (`contract-ops`), intellectual property (`ip-legal`), buying or selling a company (`ma-ops`), regulatory obligations and privacy (`compliance-ops`), or the product's public legal texts (Founder-OS `product-legal`).

---

## Core principle

> One page says whether the company is in order, no decision is taken without knowing who must approve it, and no legal date is missed.

`standards/legal-desk.md` and `standards/legal-sources.md` hold in every mode. On top of them:

1. **The official register outranks every file of ours.** Parties, capital, directors and signatories are read there, with the date. A difference with our records is a gap.
2. **No decision without the reserved matters check.** Law, articles, shareholders agreement, board regulations, other consents: each clause quoted, one verdict. Unread is `not verified`, never "free".
3. **One record per fact, reconciled.** Registered capital, share register and cap table are compared each run: `PASS` or `FIX`. The cap table records what is; a round to come is modelled by `funding-round-ops`.
4. **Terms are written here, not decided here.** The economics of a shareholders agreement come from the round, as decided.
5. **Every flow between group companies has four things:** a signed agreement, a price, support for that price, a yearly review.
6. **Tax is a map of questions.** No rate, threshold, deadline or consequence is stated unless read from the official source in this run, or given by the adviser, with the date.
7. **A structure is proposed, then changed in phases.** In a proposal a figure is illustrative unless it comes from a file. No restructuring step starts with its tax question open.
8. **A date is a row.** Every dated obligation goes to `Calendar` with one owner, a lead time and its basis.
9. **Nothing is removed.** A row becomes `done`, `dropped` or `ended`; a superseded file moves to `_OLD/<YYYY-MM>/` on a go.
10. **Clause checklists, never a template's words.** Model documentation is its publisher's, never copied into a skill or a repository.
11. **No cost, no hours.** A gap ends with what to ask a quote for.
12. **Drafts only.** Nothing is signed, filed, notified to an insurer, sent or shared by this skill.

### Hard formatting bans

- **Never an em dash or an en dash**, never a symbol or emoji as a status: a status is a word.
- **Documents in the default Google style, workbooks in the house look** opening on a one-page tab named for what it shows, a page in ink and one accent (`standards/print-and-build.md`).
- **Length stated is length delivered**, counted on the export.
- **Holders by ID** outside the restricted folder; no name in a file name.

---

## Configuration and profile (read first)

- **The shared standards**, before the first output: `standards/legal-desk.md`, `legal-sources.md`, `safe-operation.md`, `print-and-build.md`, `evidence-standard.md`, `verification.md`.
- **The legal profile** (`standards/legal-desk.md` §5), key `legal_desk.profile` of `.exec-os-config.yml`. None found: ask once for entity, jurisdiction and advisers, work with roles, offer to save it.
- **Jurisdiction and reference standard** per entity (§4); **stage** from the Founder-OS configuration, or asked once.
- **Outputs live** in `06-legal/corporate/` where a Founder-OS project exists, otherwise where the user says. The register is **internal**, **restricted** once `Awards` has a row; cap table, grants, minutes, board material, the group proposal and tax documents are **restricted**.
- **What exists is carried over, never rebuilt:** `corporate-cap-table.xlsx` keeps its name and rows; an older `corporate-calendar.docx` becomes rows of `Calendar` (`references/calendar.md` §6); `corporate-live-terms.xlsx` is left to `contract-ops`.
- **Every run starts by reading `Company at a glance`** and reporting **Needs you**.

---

## Modes

| Mode | When | What it produces |
|---|---|---|
| **1. Health check** | a change of stage, yearly, on request | what is in place against what stage and jurisdiction require; each gap with severity, owner and date |
| **2. Constitution and shareholders** | articles, a shareholders agreement (light or full) or board regulations to draft, amend or review | the draft from the clause checklist; who holds which power; the three documents compared; a received draft reviewed |
| **3. Meetings and resolutions** | a meeting, a decision, a follow-up | brief, notice, minutes, circular resolution; **the reserved matters check**; `Resolutions`: decided, owner, due, done |
| **4. Registers and books** | a transfer, a grant, a change the commercial register must show; an examiner asks | share register, cap table, option and incentive plans; `Authority`: who may sign what; the commercial register as read, the filing a change needs; `Books`: keeper, place, last reconciled |
| **5. Group and holding** | more than one company, or whether to have one | what each entity is for; `Entities`; the group chart; who owns what; substance; intercompany agreements: price, support, yearly review |
| **6. Group proposal** | a structure, new or reorganised, to put to those who must agree | one page with charts: where we start, the target, roles, money flow, pay, protections, sequence, open decisions |
| **7. Restructuring** | from the structure as it is to the one agreed | phases with entry and exit conditions; per step the act, consents, filing, books, what moves, the tax question: `Restructuring` |
| **8. Corporate tax map** | a new entity, country, flow or deal; yearly | which tax may arise where, as questions with the rule read and its date; the adviser's pack |
| **9. Insurance** | a policy, a renewal, a new risk, an event | the policies; the gap check against the risks; questions for the broker; a claim to notify |
| **10. Corporate calendar** | every run; a date found by any legal skill | `Calendar`: every dated obligation with owner and lead time; what is late or due |

**Read before each mode**, in `references/`. 1: `health-check.md`. 2: `shareholders-agreement.md`, `articles-and-board-regulations.md`. 3: `meetings-and-resolutions.md`, `reserved-matters.md`. 4: `registers.md`, `cap-table.md`, `incentive-plans.md`, `company-books.md`. 5: `group-and-holding.md`, `intercompany-agreements.md`. 6: `group-proposal.md`, `group-page.md`. 7: `restructuring.md`, `company-books.md`. 8: `tax-map.md`. 9: `insurance.md`. 10: `calendar.md`. Every mode: `corporate-register.md`. With AI in the business: `ai-checklist.md`.

A request spanning modes runs in order: reserved matters check, document, register rows, calendar.

---

## Outputs

| Output | What | Opening tab or length |
|---|---|---|
| `corporate-register.xlsx` | `Entities`, `Books`, `Resolutions`, `Authority`, `Intercompany`, `Restructuring`, `Tax map`, `Insurance`, `Incentive plans`, `Awards`, `Calendar`, `Notes`; built by `scripts/build_corporate_register.py`, then written in place | **`Company at a glance`**: housekeeping by area, Needs you, the group, dates by month, open resolutions, next dates, insurance renewals, the restructuring in progress, incentives |
| `corporate-cap-table.xlsx` | who owns what (`references/cap-table.md`) | **`Cap table at a glance`** |
| `corporate-group-proposal.html` | the proposal, built by `scripts/build_group_page.py` | one self-contained page; a printed page per section at most, a ten minute read |
| `corporate-health-check` | the gaps, by severity | two pages |
| Meeting brief, minutes, circular resolution | one file per meeting | two pages each; a circular resolution one |
| `corporate-<document>` | a draft: articles, shareholders agreement, board regulations, share register, intercompany agreement, register filing pack | as long as its model, a one-page summary on top; a review three pages plus one table |
| `corporate-group-chart` | the group and its flows | one page |
| Memos: group structure, restructuring plan, tax pack, insurance gap check | for counsel, the tax adviser, the broker | two pages each |

One current file per kind. Every document ends with `Next`, **What counsel must confirm** and the closing line (`standards/legal-desk.md` §2, §9). A workbook or a page is rendered and looked at before delivery.

---

## What is measured over time

| What | Written in, dated by | Needs you when |
|---|---|---|
| Dated obligations of the legal desk | `Calendar`: `Date`, `Lead (days)` | late, inside its lead time |
| Board and shareholder decisions | `Resolutions`: `Due`, `Done on` | late, no due date |
| The official register | `Entities`: `Register read`, `Next check` | read over a year ago, differs from our records |
| The company books | `Books`: `Reconciled`, `Next check` | missing, never reconciled, check due |
| Signing powers | `Authority`: `Checked`, `Next check` | no basis, differs from the register |
| Intercompany agreements and prices | `Intercompany`: `Last review`, `Next review` | not signed, no support, review due |
| A restructuring | `Restructuring`: `Due`, `Filed on`, `Done on` | a step late, undated, waiting on a ruling |
| The group proposal | its revision and date; each open decision's date | a decision past its date |
| Tax rules read, the adviser's answers | `Tax map`: `Read on`, `Next check` | open question, `not verified`, check due |
| Policies | `Insurance`: `To`, `Renew by` | expired, renewal due, a claim to notify |
| Incentives | `Incentive plans`: `Next check`; `Awards`: `Next vesting` | `fix`, vesting inside 90 days |
| Ownership | `corporate-cap-table.xlsx`: as-of date | `FIX`, a grant with no resolution |
| The health check | `Notes`: `Last health check`; gaps on `Calendar` | over a year old, a `critical` gap open |

The owner is the row's `Owner`; a tab without one is checked by this skill each run.

---

## Coordination

| With | What passes |
|---|---|
| `funding-round-ops` | Reads the cap table and `Authority`; asks for the reserved matters check before a closing. Hands back, as decided: terms for the shareholders agreement and the articles, holdings after closing, dates for `Calendar` |
| `contract-ops` | Reads `Authority` for each signature packet, `Insurance` for cover a contract asks for; writes notice dates to `Calendar`. Read here: `contract-register.xlsx`, for consent and change of control clauses, insurance promises, contracts with people, signed awards |
| `ip-legal` | Writes renewal dates to `Calendar`. Read here: `ip-register.xlsx`, for which entity owns what. A licence or transfer inside the group goes to it for the chain of title |
| `ma-ops` | Reads `Entities`, `Authority`, `Books`, the cap table and the health check; writes deal dates to `Calendar`; asks for the reserved matters check before a letter of intent |
| `compliance-ops` | Owns obligations, legal risks, the law watch. Read here: `Risks` and `Sources watch` of `compliance-register.xlsx`. Told which permits a restructuring step moves |
| `partnership-ops`, `investor-management-ops` | The first reads `Authority` before a signature; the second's board pack links the open `Resolutions` |
| `data-room-ops` | Files corporate documents and books as room items; never authors them |
| Founder-OS `risk-strategy`, `financial-planning` | The `Risk Register` feeds the insurance gap check; figures for the tax map and the proposal come from the plan, which takes incentive cost |
| `email-calendar-ops` | Creates calendar entries from `Calendar` on a go |

A value that differs from its owner's is printed, and the owner corrects it first.

---

## Self-check (printed with every run)

```
mode: <mode>; entities: <n>; official register read: <n of n, dates>; differences with our records: <n, listed>
reserved matters checks: <n>, not verified <n>
register, share register, cap table: PASS | FIX <difference>; books: <n>, missing <n>, not reconciled <n>
resolutions: open <n>, late <n>, without owner or due date 0; authority: no basis <n>, not checked <n>
intercompany: flows <n>, signed <n>, with support <n>, reviewed this year <n>
restructuring: phase <n>, steps done <n of n>, ruling first <n>; started with a tax question open: 0
group page: sections <n>, words <n>, illustrative amounts <n>, PDF pages <n>; seen on desktop, phone, PDF: yes/no
tax map: rows <n>, read with article and date <n>, not verified <n>; rates or thresholds from memory: 0
insurance: policies <n>, gap check run on <date>, to notify: <list | none>
incentives: plans <n>, awards <n>, check failing <n>
calendar: written <n>, late <n>, due <n>; rows of another skill edited: 0; rows removed: 0
register: built | updated in place (plan shown, go given) | read only; opening tab recalculated and looked at: yes/no
costs or hours stated: 0; template text copied: 0; signed, filed, notified or sent: 0
```

Followed by the counts of `standards/legal-desk.md` §12 and `standards/safe-operation.md` R9.

## References

- `references/health-check.md`
- `references/shareholders-agreement.md`
- `references/articles-and-board-regulations.md`
- `references/meetings-and-resolutions.md`
- `references/reserved-matters.md`
- `references/registers.md`
- `references/company-books.md`
- `references/cap-table.md`
- `references/incentive-plans.md`
- `references/group-and-holding.md`
- `references/intercompany-agreements.md`
- `references/group-proposal.md`
- `references/group-page.md`
- `references/restructuring.md`
- `references/tax-map.md`
- `references/insurance.md`
- `references/calendar.md`
- `references/corporate-register.md`
- `references/ai-checklist.md`
- `scripts/build_corporate_register.py`: builds, updates in place, carries over, tests itself.
- `scripts/build_group_page.py`: builds the page and its charts, tests itself.
