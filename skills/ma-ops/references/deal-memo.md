# The deal memo

**Read this before** writing or updating `deal-memo-<name>.docx`: the two pages on which whoever approves the deal decides.

## 1. What it is

One document per transaction, **two pages on the export**, rewritten whole at each stage and never appended. It can be read alone: a director who opens nothing else knows what is asked, at what price, with which risks, and what happens next. Everything else is behind it, in the deal file.

Restricted tier: it goes to the approvers named in the profile, by the user. It names the counterparty only inside the restricted folder; its file name carries the code name.

## 2. The nine sections

1. **The decision asked**: what, by when, and who decides. The body and its majority come from the reserved matters check of `corporate-legal`, cited; they are the `approval` rows of `Closing`.
2. **The deal in five lines**: what is bought or sold, with whom, shares or assets, the price range and how it is paid, the timetable.
3. **Why**: what the deal gives that the company cannot get otherwise, and the alternatives, doing nothing included.
4. **Price**: the three cases from enterprise value to equity value, as one small table read from `Deal at a glance`; what the Base case rests on; the lines still `assumed` or `to document`; how it is paid, and what is `not allocated`.
5. **What was found**: the `high` findings, each in one line with its effect and what was asked; the count of the rest by effect.
6. **Terms**: the `RED` ones and the open `YELLOW` ones, each with our position and what is offered.
7. **What must still happen**: conditions outstanding, approvals not yet given, regulatory questions and whether their source was read.
8. **The walk-away point**: the price, the finding or the term at which the recommendation changes. Written before the negotiation, so that it is not moved during it.
9. `Next`, at most five lines with owner and date; `Prepared for review by counsel. Not legal or tax advice.`; **What counsel must confirm**, three to seven lines, the tax questions of `price.md` §4 among them.

## 3. What changes by stage

| Stage | The decision asked | What leads |
|---|---|---|
| readiness | start the process, or fix first | findings by severity, the `high` ones with their route (`readiness.md` §2), what must be done before the room opens |
| approach | which process, which parties, at what first price | the process options; in an auction, one row per offer: price and its assumptions, structure, deferred part, conditions, certainty of financing and approvals, timetable |
| letter of intent | sign this letter, grant or accept exclusivity | the clauses that bind, the price and its assumptions, the end of exclusivity |
| diligence | continue, reprice, protect or walk | section 5, and what each finding did to sections 4 and 6 |
| sale agreement | sign | section 6 with no `RED` open; section 7 complete |
| closing | close | conditions met or waived, funds flow agreed |
| after closing | none, or a claim to bring | the first hundred days, the earn-out against its metric, the dates ahead |

## 4. Rules

- **Figures are read from the opening tab in the same run.** A figure that differs from the deal file is a defect: the file is corrected first.
- **Three cases, never one number**, each named.
- **A fact has its source**: a finding names its document; a term quotes its clause; a regulatory question names the authority's page and the date read, or says `not verified`.
- **Nothing is hedged twice.** One closing line; no "may", "could" or "it seems" where the deal file says what is known and what is not.
- **A recommendation is stated**, in section 1 or 8, with the one reason that carries it. Where the skill cannot recommend, it says what is missing to decide.
- **No clause wording, no tax answer, no threshold.**
- **Plain words**: a legal term is explained the first time in six words or fewer.
- Default Google style, Arial 11, tables with a bold header and set column widths, no decoration (`standards/print-and-build.md`).

## 5. Before it goes to the approvers

The short checklist of `standards/verification.md`, run by a reader who did not write the memo, each line `PASS` or `FIX`:

1. Every figure recomputed from the deal file.
2. States consistent across sections: the stage, the mechanism, the structure.
3. Every finding and term traced to its row.
4. No em dash; two pages on the exported file.
5. Outward hygiene: no comment, tracked change or author property; no link to a drive or a local path other than the room's and the deal folder's names.

The user sends it. The approvals that come back are recorded as rows of `Resolutions` by `corporate-legal` and as `done` on `Closing`.

## Checks for this file

- [ ] Two pages on the export; the nine sections present; rewritten whole.
- [ ] The decision, the body that decides and its majority stated, from `corporate-legal`.
- [ ] Every figure equals the opening tab; three cases named.
- [ ] The walk-away point written.
- [ ] The verification pass run by another reader; nothing sent by this skill.
