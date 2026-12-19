# Signing and closing

**Read this before** Mode 7. Every item is a row of `Closing` (group `approval`, `consent`, `signing`, `funds flow`, `filing`, `handover`) or of `Conditions`, with who acts, the basis, the date and the evidence. The skill prepares and tracks; it never signs, files, pays or instructs a bank.

## 1. Approvals: who decides what

Read, never restated: the reserved matters check of `corporate-legal` and `Authority` in `corporate-register.xlsx`. One row of `Closing`, group `approval`, per decision: signing the letter of intent; signing the sale agreement; consent to the transfer of the shares, where the articles ask for it; the buyer's financing and security; the waiver of a condition, in writing, by whoever benefits from it. The evidence is the resolution, a row of `Resolutions`. Rights of other shareholders (pre-emption, tag-along, drag-along) each have a notice, a form and a period: prepared with `corporate-legal`, dated on the calendar. **A step whose approval is not recorded does not go ahead**: it is a line in **Needs you**.

Whether the transfer needs a form (writing, a notary, a deed), whether a spouse or another third party must consent, and what makes a power of attorney valid, is read at the official source for the target's jurisdiction (`standards/legal-sources.md`) and confirmed by counsel.

## 2. Before signing

- **The signature packet** of `standards/legal-desk.md` §8 for every document, with the placeholder scan.
- The disclosure letter final, and consistent with the room.
- **The room frozen**: `data-room-ops` archives it as it stood, with its index, as the record of what was disclosed.
- Every `RED` term closed or accepted by the approver; no finding `to decide`.
- `Price` rows the agreement fixes are `confirmed`.

## 3. Between signing and closing

**Conditions** (`Conditions` tab), each with who must satisfy it, the clause, the long stop date:

| Kind | What to do |
|---|---|
| `regulatory` | **Questions, never thresholds.** Does merger control apply, and where? Does a foreign investment screening apply to this buyer and this activity? Must a sector regulator approve a change of owner? For each: the authority's official page, read at run time, the date read, counsel's answer. Until read, `not verified`. No turnover figure, share or deadline is stated by this skill |
| `third party consent` | from `Terms` in `contract-register.xlsx`: every contract with a change of control or assignment clause. One row each; the letter is drafted by `contract-ops` and sent by the user; the signed consent is the evidence |
| `corporate approval` | §1, on the other side as well |
| `financing` | the commitment, its own conditions, its expiry |
| `people` | the key people's new contracts signed, effective at closing |
| `other` | a fix a finding requires: the assignment signed, the licence transferred, the dispute settled |

**Until closing:**

- **Conduct of business.** The acts that need the buyer's consent are listed for management on one page; each request and answer is kept.
- **Leakage or working capital**, as the mechanism says (`deferred-price.md` §1).
- **Anything that may be a material adverse change or a breach of a warranty repeated at closing** is reported the day it is known and entered in `Findings`.

## 4. Closing day

In order, each a row with its evidence:

1. **Conditions**: each `met` with its document, or `waived` in writing.
2. **The figures**: the estimate under completion accounts, or the confirmation of no leakage.
3. **Funds flow** (group `funds flow`): one row per payment: who pays whom, for what, the amount by reference to the `Price` line, the order. Lenders repaid and their security released against a written payoff statement; the escrow funded. **Accounts are named by where the user keeps them, never written.** The user confirms payment details through a second channel.
4. **Transfer**: the instruments signed in the form the law requires; the share register updated (`corporate-legal`). In an asset sale, each asset by its own route: contracts with consent, employees as the law provides, registered IP by assignments prepared by `ip-legal`.
5. **People**: resignations and appointments of directors and officers; new signatories.
6. **Filings** (group `filing`): the company register, the register of beneficial owners where one exists, tax and other notifications. Each read at its source; filed by the user, the notary or counsel.
7. **Handover** (group `handover`): books and records; bank mandates; systems, domains and accounts, transferred by the people who hold them; insurance; premises.

## 5. After the closing meeting

- Executed documents are registered by `contract-ops`; the list of everything signed, with where each is filed, stays in the deal folder.
- `corporate-legal` updates `Entities`, `Authority`, the cap table and the share register from what this skill hands over as decided.
- Every date that survives is written to `After closing` and to the calendar; `Stage` on `Notes` moves to `after closing`.

## Checks for this file

- [ ] Each approval read from `corporate-legal`, a row of `Closing` with its resolution; none assumed.
- [ ] Form requirements for the transfer read at the official source, with article and date.
- [ ] Every regulatory condition a question with its authority's page read; no threshold stated.
- [ ] Every contract needing consent listed from the contract register, with its letter and its answer.
- [ ] No account number written; the room frozen at signing; surviving dates on the calendar.
