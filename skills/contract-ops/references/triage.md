# Triage: an incoming NDA or short agreement

**Read this before** the Triage mode. A triage is a screen of minutes that ends in one of three routes. It is not a review.

## 1. Before the screen

1. **Evidence pass** (`standards/legal-desk.md` §7 step 1). `scripts/scan_placeholders.py` lists hidden text, comments and tracked changes in a `.docx`.
2. **What is it really?** Read the whole text, not the title. A document labelled NDA that carries prices, exclusivity, an IP transfer or delivery duties is a commercial contract: `RED`, and it goes to Review.
3. **Who and why**, from the user in one line: the counterparty, who discloses, the deal behind it (a sale of the company changes what is normal).
4. **The basis**: the playbook, with its date. With none, the screen runs on the checklist alone and says so.

## 2. An NDA

Screen every row of `checklist-nda.md` §2: `ok`, `flag` or `fail`, with the clause number and the words quoted.

| Class | When |
|---|---|
| `GREEN` | **all** hold: the form fits who discloses; the definition is tied to the purpose; all five exceptions; employees, contractors and advisers may see it; a retention exception; term, survival, law and venue at our standard; ordinary remedies; nothing from the checklist's last column |
| `YELLOW` | **one or more**, and nothing `RED`: a definition wider than we like but not catching public information; a term or survival beyond our standard, inside what we accept; one exception missing that is easy to add; a narrow residuals clause; an acceptable law that is not our preferred one; a small imbalance in a mutual form; a workable marking duty; no retention exception; an unusual clause that does no harm |
| `RED` | **one or more**: one-way when both sides disclose; independent development or compelled disclosure missing; a definition that catches public or independently developed information; a term beyond what we accept, or perpetual with no trade secret reason; a broad residuals clause; any transfer or licence of IP; a penalty; non-solicitation, non-compete, exclusivity or standstill with no deal that explains it; audit rights; a venue and arbitration we never accept; the document is not an NDA |

**A number with no position.** Term, survival, law and venue are judged against the playbook only. Where it is silent the point is `YELLOW`, `no position recorded`: the owner decides once, the answer is saved (Playbook mode), and the next NDA with that term is `GREEN`. No market figure is supplied from memory.

## 3. A short agreement

A letter, an order form, a pilot, a supplier's online terms. Eight questions, each answered with the clause quoted or `silent`:

| Question | Leaves triage for Review when |
|---|---|
| What do we pay or owe, and for how long? | any commitment above the signatory's limit in the profile, or with no end |
| Does it renew by itself, and how is notice given? | automatic renewal: the notice deadline is computed now |
| Does it restrict us: exclusivity, non-compete, most-favoured terms, minimum volumes? | any |
| Does anything we own or create pass to them, or is licensed? | any transfer; a licence wider than the purpose |
| What are we liable for: cap, indemnities, penalties? | no cap on our side, an indemnity for "any breach", a penalty |
| Is personal data involved? | yes with no data processing agreement |
| Which law, which venue, which entity of theirs and of ours? | outside the playbook; an entity that is not the one we deal with |
| What other documents does it pull in by reference? | terms we have not read: they are asked for before any class is given |

All eight inside the playbook: `GREEN`. Anything in the right column: at least `YELLOW`, and a full review (`review-and-redlines.md`).

## 4. Routes

| Class | Route | Who |
|---|---|---|
| `GREEN` | to the Signature packet mode | the signatory under the authority matrix; no counsel needed |
| `YELLOW` | the flagged points, each with a proposed wording | the business owner or the reviewer the profile names |
| `RED` | counsel and the approver before any reply | propose our own template as the counter-offer; do not sign |

Reviewer and approver are roles from the profile's `approvers`. No turnaround time is promised.

## 5. The triage note (one page)

1. **Class**, in one line with its reason: "`YELLOW`: survival period with no position recorded".
2. Parties and entities · form · term and survival · law and venue · basis (playbook of `<date>` or `checklist only`).
3. The screen: one table, `Point · Clause · Status · Words quoted`.
4. Each `flag` and `fail`: what it says, what could go wrong, the fix marked as a proposal.
5. The route, `Next`, and the closing lines of `standards/legal-desk.md` §2.

## Checks for this file

- [ ] Evidence pass done; the document is what its title says, or `RED`.
- [ ] Every row of the checklist, or all eight questions, answered with a clause quoted.
- [ ] One class, one reason, one route; no number judged without a recorded position.
- [ ] An automatic renewal has its notice deadline computed in the note.
- [ ] One page.
