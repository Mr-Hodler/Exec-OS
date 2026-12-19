# The reserved matters check

**Read this before** any decision is taken, signed or put on an agenda: does the law, the articles, the shareholders agreement or the board regulations require a consent, a majority or a notice, and from whom. It runs inside the Meetings and resolutions mode and when another skill asks "who has to approve".

## 1. State the decision

One line: what, which entity, the amount and currency, the counterparty, whether the counterparty is a shareholder, a director or someone close to one. **A series of related transactions is one decision**: add them up before reading a threshold.

## 2. Read the layers, in this order

| Layer | Where | What to look for |
|---|---|---|
| **Law** | the official source for the entity's jurisdiction | what only the shareholders may decide; what the board cannot delegate; qualified majorities; form (notary, filing) |
| **Articles** | the filed text | majorities and quorum stricter than the law; approval of share transfers; limits on the purpose |
| **Shareholders agreement** | the signed copy | important shareholder matters, important board matters, consent of a named investor or of its director, pre-emption and information rights that a decision triggers |
| **Board regulations** | the adopted text | what the board kept for itself, thresholds, who signs, the conflict of interest rule |
| **Other consents** | `contract-register.xlsx` of `contract-ops`, the option plan rules, a round's documents | a lender's or a grant body's consent, a change of control clause, a plan limit |

Start from the `Authority` tab, which indexes these clauses by act. **The tab finds the clause; the document is the source**: quote the clause with its number from the document, and if the tab and the document differ, the document holds and the tab is corrected.

## 3. Answer five questions per layer

1. **Who decides:** shareholders, board, management, a named person.
2. **With what majority and quorum**, counted on what: all members or those present, votes or capital, per class or together.
3. **Whose consent in addition:** a named investor, an investor director, a class of shares, a lender.
4. **What notice or information is due**, to whom, by when, before or after the decision.
5. **In what form:** in writing, at a meeting, before a notary, with a filing.

## 4. The result

One table, then one line.

| Requirement | Source and clause | Who | State | By when |
|---|---|---|---|---|
| the requirement as quoted | document, clause number, version or date read | the body or the person | `met` · `to do` · `not verified` | the date |

The verdict is one of:

- `free to decide`: no layer reserves it; say who may sign, from `Authority`.
- `needs consent`: of whom, under which clause, in what form.
- `needs a meeting`: of which body, with which majority; go to `meetings-and-resolutions.md` §2.
- `not verified`: a layer could not be read; the decision waits or counsel confirms.

**Where two layers differ, both are shown and the stricter is followed** until counsel says which governs. A consent given by message is recorded with who, channel and date, and is `to do` until it exists in the form the clause asks.

## 5. Who can pass or block

For a majority or a threshold on shares, compute from `corporate-cap-table.xlsx`: the votes needed, who reaches them together, who can block alone. For a board majority, the same on the seats in `Entities` (`Directors`). The numbers come from the files, never from memory.

## 6. Conflicts of interest

A director or shareholder with a personal interest in the decision is named before the vote. What follows (disclosure, abstention, a special majority, approval by the other body) is read from the board regulations and the law. A related-party transaction also needs its price supported (`intercompany-agreements.md`).

## 7. Traps

- A threshold in one currency, a contract in another: convert at a dated rate and say so.
- "In the approved budget" as an exception: check the budget was approved, and by whom.
- The consent of an investor is not the vote of its director, and the reverse.
- A decision of a subsidiary that the parent's agreement reserves at group level.
- An observer or an investor entitled to the papers before the meeting.
- A written form requirement met only by a message.
- An old version of the agreement or the articles: check its date against the last amendment.

## 8. Written where

- The decision, once taken: a row of `Resolutions`, with `Consent needed` and `Basis` filled from the table above.
- A notice or filing date: a row of `Calendar`.
- A new or corrected clause reference: the row of `Authority`.
- To a skill that asked (`contract-ops` before a signature, `funding-round-ops` before a closing, `ma-ops` before a letter of intent): the table and the verdict, as decided.

## Checks for this file

- [ ] The decision stated with entity, amount and related-party status; related transactions added up.
- [ ] Every layer read, each clause quoted with its number from the document itself.
- [ ] One verdict; anything unread is `not verified`, never assumed free.
- [ ] Majorities computed from the cap table and the board seats.
- [ ] The result written to `Resolutions`, `Calendar` and `Authority`.
