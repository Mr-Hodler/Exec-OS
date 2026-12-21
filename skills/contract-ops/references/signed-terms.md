# Signed terms: what is extracted, where it goes, what is broken

**Read this before** reading a signed contract into the register, and before any skill decides a point a contract may already have settled. Signed agreements are the only documents in the folder that are already true, and a plan that ignores them is wrong on the day it is written.

## 1. What is extracted

Not every clause: the terms another decision depends on. One row in `Terms` each (`contract-register.md` §3).

| Type | Examples | Who would otherwise decide it again |
|---|---|---|
| `commercial` | a price, a discount and how long it runs, exclusivity, a minimum, a revenue share, a price lock, the term and the notice | pricing and the revenue model |
| `posture` | where data is held, who owns what is built, hosting and deployment promised, what licence was granted, a security commitment | product and engineering |
| `obligation` | something we must do, by a date or at an interval: a report, an audit, an insurance cover, a renewal decision | whoever owns the date |

Each term is one plain line, with its clause number, and `Binds until`: a date, a condition, or `open`.

## 2. A signed term is an input, not a decision to reopen

**Re-deciding a signed term gives the company a plan its own contracts contradict**, with neither document aware of the other. Where another skill would run a decision on the point:

- the decision is **answered**;
- its basis is the contract and its date is the signature;
- the one live question is whether to renegotiate, and it is raised when `Notice by` enters its lead time, not before.

A skill that proposes to change a signed term is told the clause and the date it binds until.

## 3. The hand-over

| Type | Goes to | Enters as |
|---|---|---|
| `commercial` | Founder-OS `revenue-business-model` | a **fixed** input, marked contractual: no pricing rule proposes to move it |
| `posture` | Founder-OS `product-design` | a **decided** record: basis the contract, date the signature |
| `obligation`, and every `Notice by` and `End` | `Calendar` in `corporate-register.xlsx` (`corporate-legal`) | a dated row, kind `notice deadline`, `renewal` or `other`, with owner, lead time and the clause as `Basis`, `From` this skill; written through that workbook's own update, plan shown, on a go |

- **What is passed:** the term, the clause and the document's name. Never the contract itself, never a person's pay or data.
- **Receiving skill not installed:** `Handed to` names the role, and the term waits until the user confirms it was taken.
- **An amendment** changes the register first; then the same hand-over is repeated, and the old term reads `superseded by`.
- **A term that ends** is reported to where it was handed: the input is free again.

## 4. Defects in a signed document

**Scan every executed copy, and report what is found before anything else:**

```
python3 scripts/scan_placeholders.py <file> --names "<template party names>" --csv <out>
```

An executed document is the one file where a typo can be enforced. Brackets left around a legible number ("a discount of [30] per cent") make the term arguable: the worst of both. Each finding is a row in `Defects` with its clause and the words around it.

Also defects:

- a signature, a date, a page or an annex missing;
- a party name that differs from the official register;
- a protection `absent` or `weak` in a contract with a person (`people-protections.md`);
- a contract still performed after its `End`.

**The executed document is never edited.** `Fix` names what repairs it: an amendment or a confirmation signed by both sides, prepared for counsel. Any open defect produces a cover note of one page: each defect, its clause, what it puts at risk, its fix.

## Checks for this file

- [ ] Every extracted term has a type, a clause and `Binds until`.
- [ ] Every commercial, posture and obligation term handed over or waiting; none reopened.
- [ ] Hand-overs carry the term and the clause, never the contract or a person's pay.
- [ ] Every executed copy scanned; each finding in `Defects` with its fix.
- [ ] Executed documents edited: 0.
