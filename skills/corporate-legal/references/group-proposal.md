# The group proposal

**Read this before** the Group proposal mode: writing or revising the document that proposes a group structure, new or reorganised, to the people who must agree to it.

## 1. What it is

`corporate-group-proposal.html`: **one self-contained page** that a partner reads in ten minutes, on a phone or printed, and answers with yes, no or "change this". It argues for a structure; the group chart (`group-and-holding.md` §3) records one. **Restricted** tier: it shows who owns what and how people are paid.

Written for a group designed from nothing or for a reorganisation, and as a new revision whenever the partners change something. Built with `scripts/build_group_page.py` (`group-page.md`).

## 2. The sections

Each is optional, the order is fixed, **one page at most each**.

| Section | Must contain | Read from |
|---|---|---|
| **Where we start** | each existing company, who owns it, what it does; the chart of today; **what has no owner today** (the name, the track record, a function nobody holds) | `Entities`; share registers and cap tables, dated; "who owns what" (`group-and-holding.md` §4) |
| **What the current structure costs** | by area, today against with the group: facts, no promise | the reasons of `group-and-holding.md` §1; open health check gaps |
| **The proposed structure** | the target chart: each company with form, seat and role, marked new, changed or later; what stays outside | the Group and holding mode |
| **What each company does** | one purpose, its income, who holds it | `Entities`; `Intercompany` |
| **Roles and responsibilities** | per partner or role: the function, what it answers for, what it leaves to others | the user; `Authority`; the board regulations |
| **How the money moves** | numbered steps from the profit of one operation to the dividend, each naming payer and receiver | `Intercompany`; the flows of `tax-map.md` §2 |
| **Pay in layers** | salary for the role, bonus for the result of the company one runs, dividend for ownership: the mechanism, never the amounts | the user; the shareholders agreement |
| **The same operation, before and after** | one typical operation, line by line: where each part lands today and with the group; what does not change first | the accounts or model of that operation |
| **The protections** | reserved matters, exclusivity, deadlock, a partner's exit, who owns name and materials, the board: what is proposed, in which document, what counsel must verify | `shareholders-agreement.md`, `reserved-matters.md` |
| **Name and brand** | who owns the name, marks and domains; how the companies may use them | the IP register (`ip-legal`); the licence, an `Intercompany` row |
| **What stays as it is** | companies, contracts and operations the change does not touch | `Entities`; `contract-register.xlsx` |
| **The sequence** | phases with entry and exit condition; steps with act, filing, owner, due, what each waits on, what cannot be undone | the `Restructuring` tab (`restructuring.md`) |
| **Decisions still open** | each with its options, **who decides and by when** | the user; `Authority`; the reserved matters check |

On top: the status block (status, revision, date, prepared by, for, validation) and the notice that everything is to be verified with a lawyer and a tax adviser. At the end: `Next`, **What counsel must confirm**, the closing line.

## 3. Rules

1. **A figure is illustrative unless it comes from a file.** An amount with a `source` prints with it; one without prints as illustrative. Ownership today comes from the share registers and the official register: the chart gives the date, or says it was not checked.
2. **Every legal, tax and contractual choice is a proposal to verify.** No form, majority, deadline or tax effect is stated as law: each is a line of **What counsel must confirm** or a row of `Tax map`. "Tax neutral" is a question. Whether to ask a ruling before the first step is put to the tax adviser early.
3. **An open decision names who decides and by when.** The script refuses one that does not.
4. **The cost of the change is said too**: companies to run, meetings to hold, advice to buy, listed and never priced.
5. **Mechanism before amounts.** Bonus shares, limits and prices stay open decisions until whoever has the power sets them.
6. **Plain and short.** No praise of the plan, no named competitor, no sentence a partner would skip. **Length: one page per section at most, the whole in ten minutes**; the build counts the words, the pages are counted on the PDF.
7. **Roles where a role is enough.**

## 4. After it is read

A yes from the partners is not a decision of a body. What they agree becomes a new revision, rows of `Resolutions` once the board or the shareholders decide, steps of `Restructuring`, terms for the shareholders agreement. The earlier revision moves to `_OLD/<YYYY-MM>/` on a go.

## Checks for this file

- [ ] Every section fits one page; the whole reads in ten minutes.
- [ ] Every amount has a source or is marked illustrative; today's ownership carries its date.
- [ ] No rule of law or tax effect stated as fact; notice, **What counsel must confirm** and closing line present.
- [ ] Every open decision has who decides and by when.
