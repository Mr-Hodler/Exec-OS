# Operate, review, amend

**Read this before** the Operate, Review and Amend modes. A signed deal is measured, or it drifts.

## 1. Launch

- **Live means seen.** The Launch stage closes when the partner is visible in the product (dated, with where it was seen) and a test order or referral shows up in the tracking both sides use.
- **Tracking before volume.** How referred volume is counted, by whom, and where each side reads it, is written in the terms sheet before launch. Two counts that cannot be compared make every payout a discussion.
- The launch date and its dependencies go to the shared timeline where one exists (Founder-OS `roadmap-ops`), marked fixed or target.

## 2. Payouts

For each period the agreement defines:

1. **Due:** computed from the partner's statement and the signed rate, not from our forecast.
2. **Checked:** the statement's volume against our own tracking. A difference above the profile's tolerance (default 5%) is a question to the partner, with both numbers.
3. **Received:** amount, date, method, as the agreement says (a balance, an invoice, a transfer). Days late counted from the due date.
4. **Recorded:** a row in the desk's `Payouts` tab and the quarter's line in the model's `Actuals`.

This skill reads statements and records. **It never issues an invoice, moves money or confirms bank details.**

## 3. Dated obligations

Every date in the signed agreement is a row of the desk's `Dates` tab, with its clause:

| Kind | Example | Lead time by default |
|---|---|---|
| Review | "the parties review the terms after six months" | 30 days |
| Renewal | automatic renewal on the anniversary | 60 days |
| Notice deadline | the last day to give notice before renewal | notice period plus 30 days |
| Exclusivity | the end of an exclusive period | 60 days |
| Minimums | a volume or revenue to reach by a date | one period before |
| Price or rate change | a tier that starts at a date or a volume | 30 days |

A date inside its lead time appears in **Needs you** with what must be decided. **The notice deadline is the date that costs most when missed**: it is computed and written, never left to be worked out from the renewal date.

## 4. Risks

One row per risk in the desk's `Risks` tab, opened at the contract check and kept alive:

| Risk | Watch |
|---|---|
| Liability above our standard | the accepted cap, who accepted it, any incident |
| Exclusivity or most-favoured terms | new partners in the same category |
| Dependency | the share of our revenue or of a feature that rests on this partner |
| Payout | days late, disputes on volume, a change of method |
| Data | what is shared, a change in what the partner does with it |
| Regulatory | the partner's licence still valid at each review; a rule that changes what we may show or say |
| Tax | who bears VAT or withholding, a change of the partner's country |
| Brand | how the partner uses our name, complaints that reach us |
| Change of control | the partner is acquired, or changes entity |

Each has an owner and a trigger. A trigger that fires is a line in **Needs you**.

## 5. Forecast against actual

Each quarter the model's `Actuals` tab gets volume, revenue to us and payouts. The reading follows the model's bands: `on plan`, `watch`, `review`. Two quarters on `watch`, or one on `review`, bring the review forward.

## 6. The review

On the review date (the agreement's, or the profile's cadence, six months by default):

1. **The numbers:** actual against Low, Base and High, by quarter; payouts due against received.
2. **The terms:** each obligation of each side, kept or not, with the evidence.
3. **What changed:** in the partner (price, product, entity), in our product, in the market (a comparable offer on better terms, read from its public page with the date).
4. **The recommendation:** continue as is · renegotiate (which term, toward what, with what argument) · change shape (referral to widget to resale) · end (with the notice deadline).
5. **One page**, then a row in `Approvals` if a decision is needed.

A review held is recorded with its date and outcome. A review that the agreement promises only by email is asked for in writing before it is due.

## 7. Amendments

A change of scope, economics or shape opens a new version of the terms sheet (the old one to `_OLD`), and the deal goes through **Check, Model and Memo again**: an approval covers the terms it saw. Moving to resale adds the pricing analysis (`model-and-pricing.md` §6) and usually new questions: who is the seller to the user, who supports the user, who bears refunds and tax.

## Checks for this file

- [ ] Launch closed on what was seen; tracking agreed before volume.
- [ ] Every payout: due from the statement, checked against our tracking, received with date, recorded.
- [ ] Every date of the signed agreement in `Dates` with its clause and lead time; notice deadlines computed.
- [ ] Every risk with an owner and a trigger.
- [ ] The review held on its date, one page, with a recommendation.
