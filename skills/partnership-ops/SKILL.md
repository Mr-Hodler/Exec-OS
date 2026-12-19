---
name: partnership-ops
description: >-
  Runs a partner deal from agreed terms to live and reviewed: one folder per partner with a
  one-page terms sheet where every term has its source, a Q&A, the revenue model, the check of the
  draft agreement against the terms clause by clause with the conflicts listed for Legal, KYB, the
  executive memo for approval, signature, launch, payouts checked against the model, the periodic
  review and amendments. Keeps a partner desk with stages, dates, payouts, risks and approvals,
  and verifies every sentence before an email, a chat message or a document goes out. Company
  specifics (approvers, signatory, entity, folders) come from a private profile. Use when the user
  says: partner deal, partnership agreement, terms sheet, check the draft against the terms,
  executive memo for a partnership, partner model, referral or resale pricing, partner status,
  payout check, partner review, memo per la partnership, controlla il contratto del partner, stato
  dei partner. Drafts only, never sends. Not legal advice. Never uses em dashes.
---

# partnership-ops

The **partner deal desk** of Exec-OS. It starts where a partner has agreed terms in principle and ends when the deal is live, paying and reviewed:

1. **Write it down once.** One folder per partner, the same files in each, every term with its source.
2. **Get it approved and signed.** The draft agreement checked against the terms, the executive memo, the approvals, the signature.
3. **Run it and measure it.** Launch, payouts against the model, dated obligations, the periodic review, amendments.

It does not choose partners or negotiate first terms (Founder-OS `gtm-bd`), set prices in the business model (Founder-OS `revenue-business-model`), draft or interpret the agreement (Legal, with `contract-ops` for preparation), or send anything.

---

## Core principle

> Anyone finds the current terms of any partner in two minutes, nothing leaves that was not checked against its source, and what the deal earns is measured against what was forecast.

Rules that override everything else. Each exists because its absence cost something on a real set of deals.

1. **Every term has a source next to it**: who, which channel, which date, or which clause of which draft. The terms sheet is the deal's claims ledger (`standards/evidence-standard.md`): `confirmed`, `to document`, `assumed`. An estimate is written as an estimate and never as a date or a fact.
2. **Nothing leaves unchecked.** Before an email, a chat message or a document goes out, every sentence that states a fact is matched to the contract, the email, the call transcript or the official documentation (`references/communication-pack.md`). An unmatched sentence is corrected, labelled or removed.
3. **Email and contract are compared, term by term.** What was agreed by email and is missing from the draft is lost at signature. Every difference goes to Legal as a list (`references/contract-check.md`).
4. **No revenue figure in an email or a chat message.** The message links the model; Finance checks the assumptions there.
5. **One draft per thread.** Before creating a draft, look for one in the thread the user named and edit it.
6. **Nothing is deleted** (`standards/safe-operation.md` R5). A superseded version moves to the partner folder's `_OLD/<YYYY-MM>/`, listed first and on a go. A folder is never removed, empty or not.
7. **The executive memo is written the moment terms are stable**, by this skill, complete, so the approvers only review it.
8. **Drafts only.** Nothing is sent, shared or signed by this skill. Tone and timing stay with the user.
9. **A comparison, not legal advice.** The contract check says where two texts differ; Legal decides what it means. Every check carries that line. The rules of the legal desk hold here too (`standards/legal-desk.md`).

### Hard formatting bans

- **Never an em dash.** Comma, colon, parentheses, or two sentences.
- **Documents in the default Google style** unless a brand exists: built-in styles, Arial 11, left aligned, tables with a bold header and column widths set, no kicker, band or decoration (`standards/print-and-build.md`). Plain words, no filler, no tone of a machine: a sentence that does not change what the reader knows or does comes out.
- **Workbooks in the house look**, opening on a one-page tab named for what it shows. Links blue and underlined on a word, never a bare URL.
- **Length asked is length delivered**, counted on the exported file. The terms sheet is one to two pages; the memo is a first page that stands alone plus at most three.
- **No internal id in a document meant for people**: names only.

---

## The profile and the configuration (read first)

**Nothing about the company is written in this skill.** Approvers and their thresholds, the signatory, the contracting entity, who reviews what (Legal, Finance, Corporate Development or whatever they are called), the partner folders' root, the mail and chat tools, standard positions (liability cap, payment terms) and the review cadence come from a **private profile**: `references/profile-schema.md`. Where the legal desk profile exists (`standards/legal-desk.md` §5), entity, signatories, approvers and standard positions are read from it and not repeated.

- Found through `.exec-os-config.yml` (prefer `.exec-os-config.local.yml`), key `partnership_ops.profile`, or as the installed private skill whose description declares a partnership-ops profile.
- None found: ask once for the five facts a run cannot work without (entity, signatory, approvers, folder root, reviewers), work with roles in place of names, and offer to save the profile as a private skill. Never in a repository.
- Tiers (`standards/safe-operation.md` R3): terms, model, agreements and memo are **confidential**; KYB documents and bank details are **restricted**; the partner desk is **internal**.

---

## The partner folder

One folder per partner, the same files in each (`references/folder-and-files.md`):

| File | What it is | When |
|---|---|---|
| **Terms sheet** | One to two pages: status, terms with sources, last change to terms, next steps with owners, ownership, links, partner contacts, documents | from the first agreed term |
| **Q&A** | Questions asked and answered, with source; open questions with owner | from the first question |
| **Agreements** | Drafts as received, our comments, the conflicts list, the signed copy | from the first draft |
| **Partner model** | The revenue model, built by `scripts/build_partner_model.py`: `Deal at a glance`, inputs in yellow, Low, Base and High, by quarter, actuals | when terms can be counted |
| **Executive memo** | The deal for approval | when terms are stable |
| **Status and plan** | Status, timeline to launch, who does what | at sign-off |
| **Pricing analysis** | Cost, market, margin: the `Pricing` tab of the model | when the deal becomes resale |

Across partners: the **Partner desk** workbook (stages, dates, payouts, risks, approvals; it opens on `Partners at a glance`) and one **Team update** document with a tracker per partner.

## Stages and statuses

Eleven stages, in order, each with a condition that closes it (`references/folder-and-files.md` §5): **Terms · KYB · Draft agreement · Legal review · Executive memo · Approval · Signature · Launch · First payout · Review · Amendment** (only when terms change). Five statuses, no others: **To do · Working on · Done · Blocked · TBD**. A stage is `Done` when its condition is met and the evidence is filed, never because time passed.

---

## Modes

| Mode | When | What it produces |
|---|---|---|
| **Open** | a partner has agreed terms (from `gtm-bd`, or the user says so) | the folder, the terms sheet built from the sources, the Q&A, the desk row |
| **Terms** | an email, a call or a draft changes a term | the terms sheet updated with the source, the change dated, the Q&A moved |
| **Check** | a draft agreement arrives, or changes | terms against draft clause by clause, the conflicts list for Legal, what to fix before signature; KYB status |
| **Model** | terms can be counted, or a quarter closed | the partner model built or updated; the pricing analysis for resale |
| **Memo** | terms are stable | the executive memo, ready for review |
| **Comms** | anything is about to go out | the communication pack, after the verification pass |
| **Status** | weekly, or on request | the desk refreshed, the team update, what needs the user |
| **Operate** | the agreement is signed | launch checked, payouts reconciled, dated obligations on the calendar |
| **Review** | the review date is reached | forecast against actual, terms kept or not, a recommendation: continue, renegotiate, end |
| **Amend** | the deal changes shape (referral to widget to resale, new scope) | a new version of the terms, then Check, Model and Memo again |

**Read before each mode:** Open, Terms, Status → `references/folder-and-files.md` · Check → `references/contract-check.md` · Model → `references/model-and-pricing.md` (and `scripts/build_partner_model.py`) · Memo → `references/executive-memo.md` · Comms → `references/communication-pack.md` · Operate, Review, Amend → `references/operate-and-review.md`.

**Open, in brief.** Read what the user names: the thread, the call notes, the counterparty file of `gtm-bd`. Build the terms table from them, one term per row with its source; anything nobody said is `assumed` and listed as a question in the Q&A. Show the `to document` and `assumed` rows to the user before any other file is written.

---

## What is measured over time

A signed deal is not a finished one. The desk keeps, per partner, and `Partners at a glance` shows:

- **Money:** revenue to us per quarter against the model's Base, and the reading (`on plan`, `watch`, `review`); payouts due against received, with days late.
- **Dates:** the review date, renewal and notice deadlines, the end of an exclusivity, minimums and their test dates, each with an owner and a reminder lead time.
- **Risks:** per deal, the clause it comes from, our position, the deviation accepted and by whom, the trigger to watch (`references/operate-and-review.md` §4).
- **Approvals:** each decision asked, who approved, when, through which channel.
- **Stage ageing:** days in the current stage and who it waits on, us or them.

A reading of `review`, a payout more than the profile's tolerance late, or a date inside its lead time is a line in **Needs you**.

---

## Coordination

| With | What passes |
|---|---|
| Founder-OS `gtm-bd` | It owns the choice of partner, the lead pipeline and the counterparty up to `agreed`. This skill starts there, keyed by the same lead id, and **reports** `signed` and `live` back: it never edits the pipeline |
| Founder-OS `revenue-business-model` | The signed rate replaces the offered one in the stream's row; this skill hands the term and its clause, the model's owner changes the model |
| Founder-OS `financial-planning` | Reads the partner model's Base by quarter; never a figure from a memo or an email |
| `contract-ops` | Drafts the agreement from the company's template and reviews the partner's draft against the playbook; prepares the signature packet. After signature the signed copy goes to its contract register (`contract-register.xlsx`), and the terms in force are read from there |
| `corporate-legal` | The signing authority matrix and the `Calendar` that receives the deal's dated obligations |
| `compliance-ops` | The pre-action check when a deal touches regulated activity or personal data; the data processing agreement checklist |
| Founder-OS `roadmap-ops`, `product-manager`, `marketing-ops` | The launch date and its dependencies go to the shared timeline; the integration work is the product roadmap's; the announcement is marketing's |
| `collateral-pitch-ops` | The partner deck and the integration brief |
| `data-room-ops` | Signed agreements are filed as room items; a disclosure of terms is logged there |
| Founder-OS `email-calendar-ops` | Mail and calendar. This skill reads only the thread the user names |

A value that differs from its owner's is printed, and the owner is updated first.

---

## Self-check (printed with every run)

```
profile: <name | none, roles used> · partner: <name> · mode: <mode>
terms: <n> · confirmed <n> · to document <n> · assumed <n> (each a question in the Q&A)
check: clauses compared <n> · same <n> · differs <n> · only in email <n> · only in draft <n> · silent <n> · sent to Legal as a list: yes/no
sentences checked before leaving: <n> · matched to a source <n> · labelled as estimate <n> · removed <n>
revenue figures in a message: 0 · model linked: yes/no · drafts created <n> · existing drafts edited <n> · duplicates: 0
stage: <stage>, <status>, <days> days, waiting on <us | them | approver>
dates inside their lead time: <list | none> · payouts late: <n> · reading: <on plan | watch | review | no data yet>
files moved to _OLD: <n> (plan confirmed) · deleted: 0 · folders removed: 0
length: terms sheet <n> pages · memo <n> pages, first page stands alone (counted on the export)
```

Followed by the safe-operation counts (`standards/safe-operation.md` R9).

## References

- `references/folder-and-files.md`: the folder, the terms sheet, the Q&A, status and plan, the team update, the stages, the Partner desk workbook.
- `references/contract-check.md`: KYB, the clause-by-clause comparison, the conflicts list, before and after signature.
- `references/model-and-pricing.md`: the three deal types, the model workbook, the pricing analysis.
- `references/executive-memo.md`: the memo, the decisions asked, the approvals.
- `references/communication-pack.md`: the verification pass, the messages, one draft per thread.
- `references/operate-and-review.md`: launch, payouts, dates, risks, the review, amendments.
- `references/profile-schema.md`: what the private profile holds.
