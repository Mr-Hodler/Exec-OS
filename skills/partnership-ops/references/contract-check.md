# KYB and the contract check

**Read this before** the Check mode: when a draft agreement arrives or changes, and before signature.

**This is a comparison of two texts, not legal advice.** The review of the draft against the company's playbook, clause by clause with GREEN, YELLOW and RED, is `contract-ops` (`standards/legal-desk.md` §7); this check adds the comparison with what was agreed. It says where the terms sheet and the draft differ and what is missing. Legal decides what each difference means and what to accept. That sentence is printed at the top of every conflicts list.

## 1. KYB: knowing who signs

Before a draft is worth reviewing, the counterparty is checked. What is required comes from the profile (`kyb`); where it says nothing, this minimum:

| Item | Read from | Recorded |
|---|---|---|
| The legal entity that signs: exact name, registered office, registration number | the official company register of its country, reached by its own address | the extract, with the date read |
| Who may sign for it | the register's signatories, or a board resolution | name, role, single or joint signature |
| Beneficial owners, where the profile asks | the partner's declaration, the register where one is public | the document and its date |
| Sanctions and restricted-party screening | the official lists the profile names | the result and the date; a hit stops the run and goes to Legal |
| Licences, where the partner's activity needs one | the regulator's public register | the licence, its scope, the date read |
| Bank details for payouts | the partner, on its letterhead or portal | **confirmed through a second channel** before any use |

- **The entity in the draft is compared with the entity in the register.** A different entity from the one we talked to (a sister company, another country) is a conflict, line one.
- **A change of bank details by email is a possible fraud**: it is reported to the user at once and never recorded as the new details.
- KYB documents are restricted (`standards/safe-operation.md` R3): filed in the partner's `KYB/`, never copied into a memo or a message.
- **A register this skill cannot reach is `not checked`**, with what to open and where, never `ok`.

## 2. The comparison, clause by clause

Every row of the terms sheet is looked up in the draft, and every clause of the draft is looked up in the terms sheet. Both directions, because a conflict is as often a clause nobody discussed as a term that changed.

| Family | What is compared |
|---|---|
| Parties | entities, signatories (against §1) |
| Scope | products, territories, channels; **what the commission applies to** (one product or every purchase) |
| Economics | rate, base (order value, partner revenue, margin), tiers, minimums, how long a referred customer counts |
| Payout | currency, method, timing, statement or invoice, who issues it, set-off, reporting and its frequency |
| Term | start, length, renewal, termination, notice |
| Review | a review clause and its date; what either side may change at review |
| Exclusivity | exclusivity, non-compete, most-favoured terms |
| Liability | cap, indemnities, warranties, insurance |
| Data | personal data shared, roles of each side, a data processing agreement |
| IP and brand | licence to use names and marks, approvals, what happens at the end |
| Compliance | licences, sanctions, consumer and marketing rules, who is responsible for what |
| Control | audit and information rights, change of control, assignment |
| Confidentiality | confidentiality, announcements, use of the partner's name |
| Law | governing law, disputes, **entire agreement** |
| Tax | VAT or sales tax on the commission, withholding, who bears it |

Each row gets one verdict:

| Verdict | Meaning | What happens |
|---|---|---|
| `same` | the draft says what the terms sheet says | nothing |
| `differs` | both speak, and differ | conflict: both texts quoted with their sources |
| `only in email` | agreed in writing or on a call, absent from the draft | conflict: with an entire agreement clause it is lost at signature |
| `only in draft` | the draft has a clause nobody discussed | conflict: the clause quoted, with what it would commit us to in plain words |
| `silent` | neither says anything on a point every deal needs | question for the Q&A |

**Quote, do not paraphrase**, the clause and the sentence of the email, each with its place (clause number and draft version; sender and date). A paraphrase is where the next mistake is born.

## 3. The conflicts list (for Legal)

One document in `Agreements/`, one table, worst first:

| # | Point | Terms sheet says (source) | Draft says (clause) | Verdict | Why it matters | Proposed fix | Owner | Status |
|---|---|---|---|---|---|---|---|---|

- **Why it matters** is one sentence in money, time or risk: "we would be paid by invoice at 60 days instead of on the balance".
- **Proposed fix** is the business position, never drafting: "ask for the review at six months to be written in".
- **Standard positions** from the profile (a liability cap, payment terms) are compared too: a deviation is a conflict with the decision it needs, and it goes into the memo's decisions asked.
- **Status:** open, fixed in draft `<version>`, accepted by `<name>` on `<date>`.

**Things to fix before signature** is the open part of this list. The Signature stage cannot start while a line is open.

## 4. A new draft

Every new version is compared with the previous one and with the terms sheet: what changed, which conflicts closed, which appeared. A change the partner made without mentioning it is listed first.

## 5. After signature

- The signed copy is filed in `Agreements/Signed/`, with the effective date and both signatures checked against §1.
- **The terms sheet is rewritten from the signed text**: every source becomes a clause of the signed agreement, and anything that was only in email and did not make it in is struck with a note.
- The signed copy goes to the contract register of `contract-ops` (`contract-register.xlsx`): the terms in force are read from there from then on.
- Every dated obligation in the signed text becomes a row of the desk's `Dates` tab (`operate-and-review.md` §3).

## Checks for this file

- [ ] The signing entity and its signatories read from the official register, with the date; anything unreachable marked `not checked`.
- [ ] Bank details confirmed through a second channel; a change by email reported as a possible fraud.
- [ ] Every term looked up in the draft and every clause in the terms sheet; each row has one verdict.
- [ ] Conflicts quoted with their place, worst first, with the line "a comparison, not legal advice".
- [ ] No open conflict at signature; the terms sheet rewritten from the signed text.
