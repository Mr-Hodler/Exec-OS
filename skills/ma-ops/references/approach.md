# The approach: the process, the first documents, who is told what and when

**Read this before** Mode 2, on either side.

## 1. Bilateral or auction

| | Bilateral | Limited auction | Wide auction |
|---|---|---|---|
| **What** | one counterparty | a handful, chosen | many, in rounds |
| **Gives** | speed, confidentiality, less work for management | price tension with control | the most tension, a tested price |
| **Costs** | no competing offer to point to | more people who know | time, leaks; a failed process becomes known |
| **Fits** | one natural buyer, or a seller who cannot afford a leak | several credible buyers | an asset many could own, a seller with time |

The choice is the user's, written to `Notes` of the deal file.

## 2. Advisers

From the profile. An adviser's engagement letter is reviewed by `contract-ops` before signature: what the fee is counted on, the fee owed if a deal closes after the mandate ends, exclusivity.

## 3. The confidentiality agreement

Drafted or triaged by `contract-ops`, with the deal as context. This skill hands it what a sale adds, as positions:

- the talks themselves are confidential;
- no approach to employees, customers or suppliers without consent;
- no hiring of the people met in the process, for a period;
- who on the other side may see what, their advisers and lenders included;
- return or destruction at the end, confirmed in writing;
- between competitors, the most sensitive information only to a small named team or to advisers. Whether and how competitors may exchange such information before closing is a question for counsel, with the authority's source read.

Nothing beyond the teaser leaves before it is signed and registered.

## 4. The documents, and who writes them

- **Teaser** (no name, enough to decide to sign a confidentiality agreement) and **information memorandum**: written by `investor-pitch-ops` from the claims ledger and the model. This skill supplies what is sold, what may be said without identifying the company, the facts cleared for the stage, and the open readiness findings with their route.
- **Approach letter** (buy side), one page, by this skill: who we are, why this target, the next step proposed, our confidentiality agreement. No price.
- **Process letter** (auction), one page, by this skill:
  1. the timetable: questions, offers, the next round;
  2. what an offer must contain: the price as an enterprise value with its assumptions on debt, cash and working capital (`price.md`); shares or assets; how it is financed, with proof; conditions and approvals still needed; what diligence remains; who decides on the bidder's side;
  3. the rules of contact: one channel, no contact with the company;
  4. that the seller commits to nothing and may change or stop the process.

Offers are compared in the deal memo, one row per bidder (`deal-memo.md` §3). Price is one column, not the ranking.

## 5. Who is told what, and when

Information is released in stages, each to a named circle, each logged by `data-room-ops`:

| Stage | Released | To | Protection |
|---|---|---|---|
| Before a confidentiality agreement | the teaser | the parties approached | no name |
| After it | the memorandum | named people of each party | the agreement |
| After an indicative offer | the room, general level | the shortlist | access by person, logged |
| After exclusivity | contracts, people by role, the model | one party | staged by sensitivity |
| Shortly before signing | customer names and prices, key people, source code | the small named team, or advisers only | as agreed in §3 |

Inside the company:

- **The insider list**: who knows, by role, since when. It grows only on a decision.
- **The board and the shareholders**: told when their approval or their rights come into play. Notices under the shareholders agreement are prepared with `corporate-legal`, on its dates.
- **Key people**: before the buyer meets them, with what is offered to them.
- **The team, customers, suppliers**: at signing or closing, with one message, drafted with `collateral-pitch-ops` and sent by the user.

Who signed a confidentiality agreement is read from `contract-register.xlsx`; who received what, from the room's access log. This skill keeps neither list.

## 6. Buy side

- The target's legal entity, signatories and owners are read in the official register before the first letter (`standards/legal-sources.md`), dated.
- An offer made before diligence states its assumptions; each is a row of `Price` with status `assumed`.
- Screening of the counterparty and its owners against the official sanctions lists is asked of counsel and recorded with its date.

## 7. Dates

The end of each round, the validity of an offer, the end of a no-hire period: rows of `Closing` and of `Calendar` in `corporate-register.xlsx`.

## Checks for this file

- [ ] The process chosen by the user and written to `Notes`; advisers named by role.
- [ ] The confidentiality agreement signed and registered before anything beyond the teaser leaves.
- [ ] Teaser and memorandum written by `investor-pitch-ops`; the process letter one page with its four points.
- [ ] Every release of information has a stage, a circle and a protection; the insider list exists.
- [ ] Buy side: the target read in the official register, dated.
