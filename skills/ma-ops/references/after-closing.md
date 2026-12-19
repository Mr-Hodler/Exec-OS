# After closing

**Read this before** Mode 8: from the closing day until the last date in the agreement has passed.

A deal is not over at closing. Money is still owed, claims can still be made, and the business has to become one. **Everything here is a row of `After closing`, with a date and an owner, and `On calendar` = `yes`** once it is on `Calendar` of `corporate-register.xlsx` (kind `other`, `From` this skill, with a lead time).

## 1. The first hundred days

Built before closing, from what diligence found and what the agreement promises. One row per action; `Fixed or target` says which dates are contractual.

| Group | What goes on the list |
|---|---|
| `people` | the day one message and who gives it; the key people's new terms in force; reporting lines; pay and benefits; what the agreement promised the team. The combined organisation is designed with `functional-hr-ops` |
| `contracts` | contracts to transfer or renew in the new owner's name; the notices of the change that contracts ask for; consents still to obtain |
| `systems` | access added and removed; finance, payroll and reporting on the new owner's calendar; data moved, with the privacy steps `compliance-ops` names |
| `brand` | names and domains transferred and recorded (`ip-legal`); what changes name, when; what the seller may keep using, until when |
| `entities` | new directors and signatories entered; group structure; agreements between group companies; registers updated (`corporate-legal`) |
| `finance` | the opening balance; bank mandates; the price adjustment timetable (`deferred-price.md` §1); insurance from day one |
| `other` | each `low` finding left to fix; services one side gives the other, with their end date |

At day one hundred: one page, planned against done, what is late and why, what the diligence got wrong.

## 2. The earn-out

One row per period, group `earn-out`: `Item` is the period and the metric as the agreement names it, with the clause in `Note`; `Date` is the day the statement is due; `Target` and `Actual` hold the threshold and the figure once known; `Reading` is computed. Further rows carry the end of the review period, the last day to dispute, the payment date.

- **The metric is computed as the agreement defines it**, on the policies written there, never on the management accounts as they happen to be kept.
- **Sell side**: information rights are used on their dates. Anything that looks like a breach of the protections (customers moved, costs loaded, the business reshaped) is recorded the day it is seen, with its evidence, and goes to counsel.
- **Buy side**: the conduct promised is listed for whoever runs the business; a decision that could affect the metric is recorded with its reason before it is taken.
- A statement received is checked line by line against the definition, inside the review period.

## 3. Claims under the warranties and indemnities

Rows, each `fixed`, each with a lead time long enough for counsel to prepare a notice in the form the agreement requires: the last day to notify a general warranty claim; the same for tax, for title, for each specific indemnity; the last day to start proceedings after a notice, where one is set.

- **Buy side**: anything that may be a breach is entered in `Findings` the day it is known (`Origin` = `after closing`, `Effect` = `protection`), with the warranty concerned, the amount and the notice deadline that follows. It is a line in **Needs you**. Notices are counsel's.
- **Sell side**: a notice received is handled as a claim letter. Nothing is answered before counsel has read it; the date, the amount and the deadline to respond are recorded; the insurer is told where a policy asks for it (`Insurance` in `corporate-register.xlsx`).
- A third party's claim against the business: the row says who runs the defence under the agreement.

## 4. Money still to move

- `escrow`: each release date and what releases it; what happens to an amount under an open claim.
- `finance`: vendor loan instalments and interest dates; deferred fixed payments; the price adjustment and its payment.
- `claims`: set-off rights and the dates they depend on.

## 5. Covenants that continue

The end of each non-compete and non-solicit; confidentiality; the period of any service between the parties; a rollover holder's lock-up and exit rights (`corporate-legal`). For the sellers, a date after which they are free; for the buyer, a date before which a breach must be noticed.

## 6. Closing the file

When the last row is `done`, the deal file and the executed documents stay in the restricted folder. Lessons go to the profile as standard positions for the next transaction, on a go. Nothing is deleted.

## Checks for this file

- [ ] The hundred days list exists before closing, with owner and date on every row.
- [ ] Every earn-out period has its statement date, review end, dispute deadline and payment date; the metric computed as defined.
- [ ] Every claim deadline, escrow release, instalment and covenant end is a row, and `On calendar` reads `yes`.
- [ ] A possible breach entered the day it is known, with its notice deadline; no notice drafted here.
- [ ] A notice received: nothing answered before counsel.
