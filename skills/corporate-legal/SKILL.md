---
name: corporate-legal
description: >-
  Keeps a company and its group in legal order, prepared for counsel and the tax adviser: a health
  check against what the stage and the jurisdiction require; articles, shareholders agreement and
  board regulations from clause checklists; board and shareholder meetings from notice to minutes,
  with a reserved matters check before each decision; share register, cap table, option plan and
  signing authority; the holding and the group, intercompany agreements and their arm's length
  price; a corporate tax map; insurance with a gap check; one calendar of every legal date. Law is
  read at run time from official sources. Use when the user says: corporate health check,
  shareholders agreement, board regulations, minutes, circular resolution, who must approve, cap
  table, option plan, signing authority, holding structure, intercompany agreement, tax map, D&O
  insurance, corporate calendar, statuto, patto parasociale, verbale del consiglio. Drafts only,
  never signs or files. Not legal or tax advice. Never uses em dashes.
---

# corporate-legal

The **legal housekeeping of the company itself** in Exec-OS: its constitution, bodies, registers and group, prepared for counsel and the tax adviser.

1. **Keep it in order.** What must exist does exist, and agrees with the official register.
2. **Decide properly.** Before a decision, who must approve it and how; after it, what was decided, by whom, done or not.
3. **Miss no date.** Every dated obligation of the whole legal desk in one calendar, with an owner and a lead time.

It does not handle a financing round, its documents or dilution scenarios (`funding-round-ops`), contracts with people or other companies and the terms already signed (`contract-ops`), intellectual property (`ip-legal`), buying or selling a company (`ma-ops`), regulatory obligations and privacy (`compliance-ops`), or the product's public legal texts (Founder-OS `product-legal`).

---

## Core principle

> One page says whether the company is in order, no decision is taken without knowing who must approve it, and no legal date is missed.

`standards/legal-desk.md` and `standards/legal-sources.md` hold in every mode and are not repeated here. On top of them:

1. **The official register outranks every file of ours.** Parties, capital, directors and signatories are read there, with the date. A difference with our records is a gap.
2. **No decision without the reserved matters check.** Law, articles, shareholders agreement, board regulations, other consents: each clause quoted, one verdict. Unread is `not verified`, never "free".
3. **One record per fact, reconciled.** Registered capital, share register and cap table are compared each run: `PASS` or `FIX`. The cap table records what is; a round to come is modelled by `funding-round-ops`.
4. **Terms are written here, not decided here.** The economics of a shareholders agreement come from the round, as decided.
5. **Every flow between group companies has four things:** a signed agreement, a price, support for that price, a yearly review.
6. **Tax is a map of questions.** No rate, threshold, deadline or consequence is stated unless read from the official source in this run, or given by the adviser, with the date.
7. **A date is a row.** Every dated obligation goes to `Calendar` with one owner, a lead time and its basis.
8. **Nothing is removed.** A row becomes `done`, `dropped` or `ended`; a superseded file moves to `_OLD/<YYYY-MM>/` on a go.
9. **Clause checklists, never a template's words.** Model documentation belongs to its publisher and is never copied into a skill or a repository.
10. **No cost, no hours.** A gap ends with what to ask a quote for.
11. **Drafts only.** Nothing is signed, filed, notified to an insurer, sent or shared by this skill.

### Hard formatting bans

- **Never an em dash or an en dash.** Comma, colon, parentheses, or two sentences.
- **No symbol or emoji as a status:** a status is a word, shown as a chip in a workbook.
- **Documents in the default Google style, workbooks in the house look**, opening on a one-page tab named for what it shows (`standards/print-and-build.md`).
- **Length stated is length delivered**, counted on the export.
- **Holders by ID** outside the restricted folder; no person's name in a file name.

---

## Configuration and profile (read first)

- **The shared standards**, before the first output: `standards/legal-desk.md`, `standards/legal-sources.md`, `standards/safe-operation.md`, `standards/print-and-build.md`, `standards/evidence-standard.md`, `standards/verification.md`.
- **The legal profile** (`standards/legal-desk.md` §5), found through key `legal_desk.profile` of `.exec-os-config.yml`: entities, jurisdictions, advisers, signatories, approvers, templates, lead times. None found: ask once for the entity, the jurisdiction and the advisers, work with roles, offer to save it.
- **Jurisdiction and reference standard** per entity (`standards/legal-desk.md` §4); **stage** from the Founder-OS configuration, otherwise asked once.
- **Outputs live** in `06-legal/corporate/` where a Founder-OS project exists, otherwise in the folder the user names. `corporate-register.xlsx` is **internal**; the cap table, grants, minutes, board material and tax documents are **restricted**.
- **What exists is carried over, never rebuilt:** `corporate-cap-table.xlsx` keeps its name and rows; an older `corporate-calendar.docx` becomes rows of `Calendar` (`references/calendar.md` §6); an older `corporate-live-terms.xlsx` is left to `contract-ops`.
- **Every run starts by reading `Company at a glance`** and reporting **Needs you**.

---

## Modes

| Mode | When | What it produces |
|---|---|---|
| **1. Health check** | a change of stage, yearly, on request | what is in place against what stage and jurisdiction require; each gap with severity (`critical`, `important`, `recommended`), owner and date |
| **2. Constitution and shareholders** | drafting, amending or receiving articles, a shareholders agreement (light or full), board regulations | the draft from the clause checklist; who holds which power; the three documents compared; the review of a draft received (`standards/legal-desk.md` §7) |
| **3. Meetings and resolutions** | a meeting, a decision to take, a follow-up | the brief, notice and agenda, minutes, a circular resolution; **the reserved matters check**; `Resolutions`: decided, owner, due, done |
| **4. Registers** | a transfer, a grant, a change of signatory | the share register; the cap table as the record; the option plan (rules, grants, vesting, exercise); `Authority`: who may sign what, alone or jointly, up to what |
| **5. Group and holding** | more than one company, or the question whether to have one | why a holding and what each entity is for; `Entities`; the group chart; who owns what; substance; intercompany agreements, their price, its support, the yearly review |
| **6. Corporate tax map** | a new entity, country, flow or deal; yearly | which tax may arise where and on what, as questions with the rule read and its date; the pack for the tax adviser |
| **7. Insurance** | a policy, a renewal, a new risk, an event | the register of policies; the gap check against the risks; questions for the broker; a claim or circumstance to notify as a line in **Needs you** |
| **8. Corporate calendar** | every run; a date found by any legal skill | `Calendar` kept: every dated obligation with owner and lead time; what is late or due |

**Read before each mode:** 1 → `references/health-check.md` · 2 → `references/shareholders-agreement.md`, `references/articles-and-board-regulations.md` · 3 → `references/meetings-and-resolutions.md`, `references/reserved-matters.md` · 4 → `references/registers.md`, `references/cap-table.md` · 5 → `references/group-and-holding.md`, `references/intercompany-agreements.md` · 6 → `references/tax-map.md` · 7 → `references/insurance.md` · 8 → `references/calendar.md` · every mode → `references/corporate-register.md` · with AI in the business → `references/ai-checklist.md`.

A request that spans modes runs in this order: reserved matters check, the document, the register rows, the calendar rows.

---

## Outputs

| Output | What | Opening tab or length |
|---|---|---|
| `corporate-register.xlsx` | `Entities`, `Resolutions`, `Authority`, `Intercompany`, `Tax map`, `Insurance`, `Calendar`, `Notes`; built by `scripts/build_corporate_register.py`, then written in place | **`Company at a glance`**: housekeeping by area, Needs you, the group, dates by month, open resolutions, next dates, insurance renewals |
| `corporate-cap-table.xlsx` | who owns what: `Shareholders`, `Rounds & Dilution`, `Option Pool (ESOP)`, `Vesting Schedule`, `Notes` | **`Cap table at a glance`** |
| `corporate-health-check` | the gaps, by severity | two pages |
| Meeting brief, minutes, circular resolution | one file per meeting | two pages each; a circular resolution one |
| `corporate-<document>` | a draft: articles, shareholders agreement, board regulations, share register, an intercompany agreement | as long as its model, a one-page summary on top; a review three pages plus one table |
| `corporate-group-chart` | the group and its flows | one page |
| Memos: group structure, tax pack, insurance gap check | for counsel, the tax adviser, the broker | two pages each |

One current file per kind. Every document ends with `Next`, **What counsel must confirm** and the closing line (`standards/legal-desk.md` §2, §9). A workbook is rendered and looked at before delivery.

---

## What is measured over time

| What | Written in, dated by | Needs you when |
|---|---|---|
| Dated obligations of the whole legal desk | `Calendar`: `Date`, `Lead (days)` | late, or inside its lead time |
| Decisions of the board and the shareholders | `Resolutions`: `Due`, `Done on` | late, or decided with no due date |
| The official register, per entity | `Entities`: `Register read`, `Next check` | read over a year ago, or different from our records |
| Signing powers | `Authority`: `Checked`, `Next check` | no basis, or a difference with the register |
| An intercompany agreement and its price | `Intercompany`: `Last review`, `Next review` | not signed, no support, review due |
| A tax rule read, an adviser's answer | `Tax map`: `Read on`, `Next check` | an open question, `not verified`, check due |
| A policy and its cover | `Insurance`: `To`, `Renew by` | expired, renewal inside its lead time, a claim or circumstance to notify |
| Who owns the company | `corporate-cap-table.xlsx`: as-of date | `FIX`, or a grant with no resolution |
| The health check | `Notes`: `Last health check`; gaps on `Calendar` | over a year old, or a `critical` gap open |

The owner is the row's `Owner`; a tab without one is checked by this skill each run.

---

## Coordination

| With | What passes |
|---|---|
| `funding-round-ops` | It reads `corporate-cap-table.xlsx` and `Authority`, and asks for the reserved matters check before a closing. It hands back, as decided: the terms for the shareholders agreement and the articles, the holdings after closing, dates for `Calendar` |
| `contract-ops` | It reads `Authority` for every signature packet and `Insurance` for cover a contract asks for; it writes notice dates and obligations to `Calendar`. This skill reads `contract-register.xlsx` for consent clauses, insurance promises and contracts with people |
| `ip-legal` | It writes renewal dates to `Calendar`. This skill reads `ip-register.xlsx` for which entity owns what, and hands it each licence between group companies to check against the chain of title |
| `ma-ops` | It reads `Entities`, `Authority`, the cap table and the health check for readiness, writes deal dates to `Calendar`, and asks for the reserved matters check before a letter of intent |
| `compliance-ops` | It owns obligations, legal risks and the law watch; this skill reads `Risks` and `Sources watch` in `compliance-register.xlsx` and updates its own rows when the watch reports a change |
| `partnership-ops`, `investor-management-ops` | The first reads `Authority` before a signature; the board pack of the second links the open rows of `Resolutions` |
| `data-room-ops` | It files the corporate documents as room items; it never authors them |
| Founder-OS `risk-strategy`, `financial-planning` | The `Risk Register` feeds the insurance gap check; figures for the tax map come from the plan, never estimated here |
| Founder-OS `email-calendar-ops` | Creates calendar entries from `Calendar` on a go (`references/calendar.md` §7) |

A value that differs from its owner's is printed, and the owner corrects it first.

---

## Self-check (printed with every run)

```
mode: <mode> · entities: <n> · official register read: <n of n, dates> · differences with our records: <n, listed>
reserved matters checks: <n> (free <n>, consent <n>, meeting <n>, not verified <n>)
register, share register, cap table: PASS | FIX <difference>
resolutions: open <n>, late <n>, without owner or due date 0 · authority: no basis <n>, not checked <n>
intercompany: flows <n>, signed <n>, with support <n>, reviewed this year <n>
tax map: rows <n>, read with article and date <n>, not verified <n> · rates or thresholds from memory: 0
insurance: policies <n>, gap check run on <date>, to notify: <list | none>
calendar: written <n>, late <n>, due <n> · rows of another skill edited: 0 · rows removed: 0
register: built | updated in place (plan shown, go given) | read only · opening tab recalculated and looked at: yes/no
costs or hours stated: 0 · template text copied: 0 · signed, filed, notified or sent: 0
```

Followed by the counts of `standards/legal-desk.md` §12 and `standards/safe-operation.md` R9.

## References

- `references/health-check.md`: the checklist by area, severity, the output.
- `references/shareholders-agreement.md`: light and full, the clause checklist, who holds which power.
- `references/articles-and-board-regulations.md`: both clause checklists, the three documents that must agree.
- `references/meetings-and-resolutions.md`: brief, notice, minutes, circular resolutions, the register of decisions.
- `references/reserved-matters.md`: the check before a decision and its verdict.
- `references/registers.md`: share register, option plan, signing authority matrix.
- `references/cap-table.md`: the cap table workbook and its opening tab.
- `references/group-and-holding.md`: why a holding, entities, chart, who owns what, substance.
- `references/intercompany-agreements.md`: clause checklist by type, support for the price, yearly review.
- `references/tax-map.md`: flows, rows, the pack for the tax adviser.
- `references/insurance.md`: register, gap check, broker, a claim to notify.
- `references/calendar.md`: rows, who writes them, an older calendar, a calendar tool.
- `references/corporate-register.md`: the workbook, the script, `Company at a glance`.
- `references/ai-checklist.md`: conditional questions where the company builds or deploys AI.
- `scripts/build_corporate_register.py`: builds the register, updates it in place, carries one over, tests itself.
