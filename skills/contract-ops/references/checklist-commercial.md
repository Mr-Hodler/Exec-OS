# Clause checklist: commercial contracts

**Read this before** drafting or reviewing a customer contract, a supplier contract, a licence, service levels, or a reseller or referral agreement (the data processing agreement: `checklist-dpa.md`). Fix two facts first: **the type** and **which side we are on**. The one who sells and the one who buys read the same clause in opposite ways.

## 1. Clauses every commercial contract has

An absent clause is a finding, as much as a wrong one.

| Clause | Must cover | Watch |
|---|---|---|
| **Parties and scope** | the exact entities; what is delivered; which document prevails among contract, annexes, orders and online terms | terms pulled in by a link nobody read |
| **Price and payment** | price, currency, taxes, invoicing, days to pay, late interest, how the price may change | an increase with no cap or notice; set-off |
| **Term and end** | start, length, renewal and the notice that stops it; ending without cause; ending for breach after a period to cure; at the end: data returned, help with the move, what survives | a long first term with no exit; a short window to stop a renewal |
| **Liability** | the cap and its base (per claim, per year, in total); mutual or not; indirect loss; what sits outside the cap | exceptions that swallow the cap ("any breach of clause X", where X is most duties) |
| **Indemnities** | which third-party claims each side covers; inside or outside the cap; notice, control of the defence, settlement | an indemnity for "any breach"; no end date |
| **IP** | each side keeps what it had; who owns what is made; the licence: scope, exclusivity, territory, sublicensing; feedback; open source delivered | an assignment reaching our earlier IP; a perpetual licence on feedback |
| **Confidentiality** | the points of `checklist-nda.md` §2 | weaker than the NDA already signed |
| **Data protection** | whether personal data is processed for the other side: if yes, a data processing agreement (`checklist-dpa.md`) | data flowing with no agreement |
| **Warranties** | what is promised, for how long, the remedy, what is disclaimed | "as is" from a supplier we depend on |
| **Insurance** | the cover required and its evidence | a cover we do not hold (`Insurance` in `corporate-register.xlsx`) |
| **Assignment and change of control** | consent to transfer; what a sale of either company triggers | their right to leave if we are acquired: a term for the register |
| **Events outside control** | what counts, notice, the right to end after a period | payment duties excused |
| **Law and disputes** | law, venue, steps before a claim, arbitration seat and rules | law and venue in different places |

## 2. What each type adds

| Type | Adds |
|---|---|
| **Customer** | what is sold and how it is accepted; the product's terms of service by version (owned by Founder-OS `product-legal`); use of the customer's name only with consent |
| **Supplier** | what happens if the service stops; exit and data returned in a usable format; subcontractors; security duties and audit; for a critical supplier, service levels |
| **Licence**, in or out | the thing licensed; field, territory, exclusivity; sublicensing; fees or royalties with reports and audit; improvements by either side; source code deposit where we depend on it; what the end does to what was built on it |
| **Service levels** | what is measured, by whom, over which period; exclusions; the credit, and whether it is the only remedy; the right to end after repeated misses. **A level we cannot measure is not offered**: the figures come from the engineering owner |
| **Reseller or referral** | the deal and its terms sheet belong to `partnership-ops`; the agreement is drafted here from that terms sheet: territory, exclusivity, what the commission applies to and its base, payout, tracking, brand use, who contracts with and supports the end customer, tax |

## 3. The data processing agreement

Needed whenever either side processes personal data on behalf of the other. Its own checklist: `checklist-dpa.md`.

## 4. Where AI is involved

Our product or service uses a model, or we buy an AI service or tool: `checklist-ai-clauses.md` is run as well, in the direction that fits.

## 5. For the register

Every term that will matter after signature is marked in the draft so that the Register mode extracts it: a price, a discount, exclusivity, a minimum, a notice period, a data location, a change of control right.

## Checks for this file

- [ ] Type and side fixed before reading.
- [ ] Every row of §1 present, absent or unusual; the rows of §2 for the type.
- [ ] Personal data processed for the other side: `checklist-dpa.md` run. AI involved: `checklist-ai-clauses.md` run.
- [ ] No service level, price or cap figure supplied by this skill.
- [ ] Terms for the register marked.
