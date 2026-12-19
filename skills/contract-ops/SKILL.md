---
name: contract-ops
description: >-
  Owns every contract with a person or another company, from the first read to the register of
  what is signed. Triage of an incoming NDA or short agreement (GREEN, YELLOW, RED with reason and
  route); drafting from the company's template (NDA, employment, consultant, internship, advisor,
  IP assignment, termination, customer, supplier, licence, service levels, data processing
  agreement); review of an outside contract against the playbook with redlines and business
  impact; the playbook of standard positions; the signature packet with a placeholder scan; the
  contract register with notice deadlines computed and signed terms handed over as decided;
  the status of one counterparty. Use when the user says: review this contract, triage this NDA,
  employment contract, IP assignment, redline, playbook, ready for signature, what did we sign,
  contract register, notice deadline, controlla il contratto, prepara un NDA, cosa abbiamo
  firmato. Prepared for counsel, never signs or sends. Never uses em dashes.
---

# contract-ops

The **contract desk** of Exec-OS. It owns every contract with a person or another company, from the first read to the register of what is signed:

1. **Read and write.** Triage what arrives, draft from the company's template, review an outside contract against the playbook.
2. **Sign safely.** The playbook of standard positions, and a signature packet in which every open placeholder was found first.
3. **Remember.** The register of signed contracts, their dates and their terms in force, handed to the skills that would otherwise decide them again.

It does not own corporate documents: articles, shareholders agreement, board regulations, intercompany agreements (`corporate-legal`); a round's documents (`funding-round-ops`); the sale agreement of a company (`ma-ops`); the product's terms of service and privacy policy (Founder-OS `product-legal`). It never signs or sends.

---

## Core principle

> Nothing is signed that was not read against our positions, nothing signed is forgotten, and no signed term is decided twice.

Rules that override everything else:

1. **The shared rules come first.** `standards/legal-desk.md` (counsel line, law read at run time, legal profile, templates, reading an outside document, signature, lean output) and `standards/legal-sources.md` are read before the first output: cited here, never restated.
2. **Template first** (`legal-desk.md` §6): the company's template, then the jurisdiction's model documentation, then the clause checklist, marked `drafted without a template`. Every departure is listed with its reason. A template's text never enters a repository.
3. **The playbook decides, not this skill.** A clause is judged against the company's recorded position. With none it is `no position recorded` and `YELLOW`: the owner decides once and the answer is saved. No market figure is supplied from memory.
4. **A person who creates something: five protections, every time.** Confidentiality; IP assignment (past, during, after; moral rights where the law allows a waiver); data protection; and, where used, non-compete and non-solicitation within what the local law allows, read at run time. A consultant mandate commonly carries secrecy and neither an IP assignment nor a data protection clause. **A missing protection is a finding with the annex that fixes it** (`references/people-protections.md`).
5. **A signed term is an input, not a decision to reopen.** It is handed, as decided, to the skill that would otherwise decide it again (`references/signed-terms.md`).
6. **Placeholders are hunted twice**: before signature and on every executed copy (`scripts/scan_placeholders.py`). An executed document is never edited: a defect is reported with its clause and repaired by a new signed document.
7. **The notice deadline is computed and written**, never left to be worked out from the end date.
8. **A missing clause is a finding**, as much as a wrong one: every review runs in both directions.
9. **Agnostic of tools.** The e-signature tool and the storage are whatever the legal profile names. With none, the packet is prepared for the user to send.
10. **Prepared, never done.** Nothing is signed, sent, shared or filed by this skill (`standards/safe-operation.md` R2). Every output ends with the counsel line and **What counsel must confirm** (`legal-desk.md` §2).

### Hard formatting bans

- **Never an em dash.** Comma, colon, parentheses, or two sentences.
- **A status is a word**: `GREEN`, `YELLOW`, `RED`, `pass`, `fix`, `open`. No symbol, no emoji.
- **Quote, never paraphrase**, with the clause number and the version of the draft.
- **Documents in the default Google style, workbooks in the house look** (`standards/print-and-build.md`).
- **Length is the limit in the modes table**, counted on the export.
- **No pay and no personal data** in a message, a hand-over or the opening tab; roles where a role is enough.

---

## Configuration and profile (read first)

**Nothing about the company is written in this skill.** The legal profile (`legal-desk.md` §5) gives the `entities`, `jurisdictions`, `signatories`, `approvers`, `standard_positions` (the playbook), `templates` by document type, `tools` (e-signature, storage, mail) and `language`.

- Found through `.exec-os-config.yml` (prefer `.exec-os-config.local.yml`), key `legal_desk.profile`, or as the installed private skill that declares itself a legal desk profile.
- None found: ask once for the entity, the jurisdiction and the advisers, work with roles, offer to save it as a private skill. Never in a repository.
- **Outputs** go to `06-legal/contracts/` where a Founder-OS project exists, otherwise the folder the user names: the register at the root, one folder per counterparty (documents as received and never edited, drafts, `Signed/`, `_OLD/`).
- **Tiers** (`standards/safe-operation.md` R3): contracts with people and every signed copy are **restricted**; drafts and reviews **confidential**; the register **internal**.
- **Jurisdiction** per entity (`legal-desk.md` §4); for a contract with a person, the mandatory terms of the place of work are read too.

---

## Modes

| Mode | When | Produces | Limit |
|---|---|---|---|
| **Triage** | an NDA or a short agreement arrives | the class, its reason, the route | one page |
| **Draft** | we need a contract | the draft from the template, its annexes, a cover note: departures, open points | as long as its template; note one page |
| **Review** | an outside contract that is long, commercial, or failed triage | findings table, redlined copy, business impact, negotiation plan | three pages plus the table |
| **Playbook** | a position is missing, a year passed, the law changed | `standard_positions` in the private profile; a change note | half a page |
| **Signature packet** | the text is agreed | the checks, the signing plan, the final PDF; then the executed copy checked | one page plus the document |
| **Register** | a signature; each quarter; the first run over what is signed | `contract-register.xlsx`; hand-overs; a cover note when a defect is open | a workbook; note one page |
| **Counterparty status** | before a renewal, an order, a dispute | everything we have with one party, and what is missing | one page |

**Read before each mode:** Triage → `references/triage.md`, `references/checklist-nda.md` · Draft → the family's checklist below · Review → `references/review-and-redlines.md` and the family's checklist · Playbook → `references/playbook.md` · Signature packet → `references/signature-packet.md` · Register → `references/contract-register.md`, `references/signed-terms.md`, `references/opening-tab.md` · Counterparty status → `references/counterparty-status.md`.

| Family | Documents | Checklist |
|---|---|---|
| **NDA** | mutual, one-way, between companies, with a person | `checklist-nda.md` |
| **People** | employment, consultant, internship, advisor, IP assignment (annex or stand-alone), termination and waiver | `checklist-people.md`, `people-protections.md`, `checklist-ip-assignment.md` |
| **Commercial** | customer, supplier, licence, service levels, data processing agreement; reseller or referral, drafted from the terms sheet of `partnership-ops`, which owns the deal | `checklist-commercial.md`, `checklist-dpa.md` |

**Draft, in brief.**

1. Take the template in the order of rule 2; say which one, with its edition.
2. Fill it from the user's facts. Nothing is invented: an unknown stays a visible `[...]` and is listed in the cover note.
3. Run the family's checklist; for a person, the five protections, with any missing annex produced now.
4. Read the mandatory terms at run time and cite them (`legal-desk.md` §3).
5. Run the scan with `--names` for every party name of the template.
6. Cover note: departures with reasons, open points, what counsel must confirm.

---

## Outputs

- **Documents**, in the counterparty's folder, each within the limit of the modes table: the triage note, the draft with its cover note, the review with its redlined copy, the signature packet, the status page.
- **One workbook:** `contract-register.xlsx`, opening on **`Contracts at a glance`** (`references/opening-tab.md`).
- **The script:** `scripts/scan_placeholders.py <files> [--names NAME] [--csv OUT]` reads `.docx`, `.txt`, `.md`, and `.pdf` when `pdftotext` is on the path. It reports every unfilled placeholder and, in a `.docx`, tracked changes, comments and hidden text, each with its paragraph number, its clause and the words around it. Exit 1 when anything is found; `--selftest`.

---

## What is measured over time

Written in `contract-register.xlsx`, owned by the role in each row's `Owner`, checked on every signature and each quarter (`legal-desk.md` §10):

- **Per contract:** signed, start, end, renewal, `Notice by` (a formula), lead time, status.
- **Per term in force:** what it binds, until when, who was told and on which date.
- **Defects:** each open one with its age and its fix.
- **People contracts:** the five protections, one column each.
- **The playbook:** each position's date and next check; deviations accepted, counted per clause.

**Needs you**, in every run: a notice deadline or an end inside its lead time; a document unsigned past its chase date; an open defect; a person creating with no IP assignment; personal data shared with no data processing agreement; a service running with no agreement in force; a term waiting to be handed over; a position conceded more than once.

---

## Coordination

| With | What passes |
|---|---|
| `corporate-legal` | This skill **reads** `Authority` and `Insurance` in `corporate-register.xlsx`, and asks its reserved matters check before a signature that may need a consent. It **writes** every `Notice by`, `End` and dated obligation to `Calendar`, as its own rows, on a go. Equity in a contract refers to its option plan |
| `ip-legal` | Reads `Secrets` in `ip-register.xlsx` for an NDA's definition, and its open source policy. Reports every signed people contract and every `no` in `IP` for `Chain of title`; drafts the document that closes each gap it hands back |
| `compliance-ops` | A data processing agreement is drafted and reviewed here with its `references/processor-agreement-checklist.md`. It reads `Contracts` (`Data`), `Terms` (`obligation`) and `Deviations` into `compliance-register.xlsx`; a gap (data shared with no agreement) is reported to it; its law watch says when a rule behind a clause or a position changed |
| `partnership-ops` | It owns the partner deal and its terms sheet. This skill drafts and reviews the agreement, prepares the signature packet and registers the signed copy |
| `funding-round-ops`, `ma-ops` | An NDA before a round or a sale is triaged here with that context; their diligence reads `Contracts` and `Terms` (change of control, assignment, exclusivity) |
| Founder-OS `revenue-business-model` | Receives `commercial` terms as **fixed** inputs, with the clause |
| Founder-OS `product-design` | Receives `posture` terms as **decided**, with the contract as basis |
| Founder-OS `product-legal` | Owns the terms of service and the privacy policy; a customer contract cites them by version |
| `data-room-ops` | Files signed contracts as room items, on a per-item go; the register is never packaged |
| `functional-hr-ops` | Its role definition (function, reporting line, site) feeds a people draft. Pay comes from the user |
| `security-audit-ops` | What security measures are true, before they are promised in an annex |

A value that differs from its owner's is printed, and the owner is updated first.

---

## Self-check (printed with every run)

```
mode: <mode> · counterparty: <name or role> · family: <NDA | people | commercial> · our side: <side>
template: <company's | model documentation, edition | drafted without a template> · departures listed: <n>
playbook: <dated | none> · positions used <n> · no position recorded <n> (asked <n>, saved <n>)
person: confidentiality <yes|no> · IP assignment <yes|no> · data protection <yes|no> · non-compete <yes|no|not used> · non-solicitation <yes|no|not used> · missing: <list, each with its annex>
review: both directions run · absent clauses <n> · redlines <n>, each with impact and priority · negotiation points <n, at most 5>
scan: files <n> · placeholders <n> · signature blocks <n> · tracked changes, comments, hidden text <n>
register: contracts <n> · terms in force <n> · Notice by computed <n> of <n> · inside lead time <list | none> · defects open <n>
handed over: commercial <n> · posture <n> · to Calendar <n> · waiting <n> · signed terms reopened: 0 · executed documents edited: 0
counterparty gaps: <list | none> · sources read <list> · not read <list>
```

Followed by the legal desk counts (`standards/legal-desk.md` §12) and the safe-operation counts (`standards/safe-operation.md` R9).

## References

- `references/triage.md`: the screen, the classes, the routes, the note.
- `references/checklist-nda.md`: which NDA, the points, what does not belong.
- `references/checklist-people.md`: employee or independent; employment, consultant, internship, advisor, termination.
- `references/people-protections.md`: the five protections and how a gap is written.
- `references/checklist-ip-assignment.md`: annex or stand-alone; past, during, after.
- `references/checklist-commercial.md`: the common clauses, and what each type adds.
- `references/checklist-dpa.md`: the data processing agreement.
- `references/review-and-redlines.md`: the order of work, the findings table, the redline, business impact.
- `references/playbook.md`: a position, building the playbook, keeping it.
- `references/signature-packet.md`: the checks, the form of signature, the signing plan, the executed copy.
- `references/contract-register.md`: tabs and columns, the first run, the quarterly check.
- `references/signed-terms.md`: what is extracted, the hand-over, defects.
- `references/opening-tab.md`: `Contracts at a glance`, block by block.
- `references/counterparty-status.md`: one party, its agreements, the gaps.
- `scripts/scan_placeholders.py`: the placeholder scan.
