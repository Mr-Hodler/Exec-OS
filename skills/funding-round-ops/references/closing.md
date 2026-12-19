# Closing: from signing to the register

**Read this before** Mode 8. Closing is done when the shares are registered, the registers and the cap table show them, the room is archived and every dated obligation has an owner. A signature is the middle, not the end.

## 1. The checklist is a tab

`Closing` of the round workbook: `Phase`, `Step`, `Owner`, `Due`, `Status`, `Evidence`. The script writes the default steps. Rows are added, never deleted: a step that does not apply is `not applicable`, with the reason in `Evidence`.

- **Status**: `to do`, `in progress`, `done`, `blocked`, `not applicable`.
- **`done` needs its evidence**: the document, its date, where it is filed. A step is never done because time passed.
- **Owner** is a role or a skill, with a name from the profile where one exists.
- **Due** is a date. `Next dates` on the opening tab lists the open steps, earliest first; a past date shows red.

## 2. The steps

**The form of each step is read at run time** (`references/long-form.md` §2): who must attend, what must be notarised, what is filed, when the shares exist. The jurisdiction decides the order and the form; this is the frame.

| Phase | Steps, each with the evidence that closes it |
|---|---|
| **Before signing** | term sheet signed and the end of exclusivity noted · diligence answered and the room frozen as shown (`data-room-ops`) · long-form documents agreed, with no open line against the term sheet (counsel) · disclosure against the warranties complete · approvals and waivers collected, and the reserved matters check run: board, shareholders, subscription rights, convertible holders (`corporate-legal`) · signature packet checked, `standards/legal-desk.md` §8 (`contract-ops`) |
| **Signing** | agreements signed by every party: the executed copies |
| **Closing** | a subscription form per investor · money received on the account the law requires: the bank's confirmation, amount by amount · shareholders' meeting held: minutes in the required form (`corporate-legal`) · board resolutions and the board's report where required · convertibles converted: notices, set-off, shares issued · the register filing prepared for whoever files it |
| **After closing** | registration confirmed and money released: the register extract · share register and register of beneficial owners updated (`corporate-legal`) · cap table equal to the register, share for share (`corporate-legal`) · option pool created or increased, grants approved separately · duties on the issue assessed (tax adviser) · dated obligations on the calendar · room archived and executed copies filed (`data-room-ops`, `contract-ops`) · investors moved to regular reporting (`investor-management-ops`) |

This skill prepares and tracks. **It files nothing, moves no money and signs nothing** (`standards/safe-operation.md` R2): each of those steps has a human owner.

## 3. Three checks before the closing date

1. **The numbers.** Subscription amounts, share numbers and price in the documents equal `Cap table after` and the round arithmetic, to the share. A difference is fixed in the model first, then in the documents.
2. **The conditions.** Each condition to closing is `done` with its evidence, or waived in writing by whoever may waive it.
3. **The money.** Every amount on the bank's confirmation is matched to an investor and a subscription form. A missing amount is `blocked`; the user decides whether closing moves or, if the documents allow it, proceeds in part.

## 4. After registration: what is handed over

| To | What |
|---|---|
| `corporate-legal` | `Cap table after`, checked against the register extract, as the new state of `corporate-cap-table.xlsx`; the meetings for `Resolutions` |
| `corporate-legal` | every dated obligation the documents create, as rows of `Calendar` with an owner and a lead time: information rights deadlines, board meeting rhythm, warranty notice and claim limits, vesting dates, maturities and conversion windows still open, the term of the shareholders agreement |
| `contract-ops` | the executed copies and side letters, for `contract-register.xlsx` |
| `data-room-ops` | the room as shown, the disclosure and the executed set: the archived closing set, evidence of what was disclosed |
| `investor-management-ops` | the investors, their amounts and their information rights: the reporting list |
| Founder-OS `financial-planning`, `investor-pitch-ops` | the amount received and its date; the round as closed. Each owner updates its own file |

A term another skill would otherwise decide again is handed over as decided, with its clause (`standards/legal-desk.md` §8).

## 5. Closing the file

- `Notes` gets the closing date. The valuation is now the last round's price: the next one starts from it (`references/valuation.md` §3).
- Every `Inputs` row still `assumed` or `to document` is settled from the executed documents or listed as open.
- The final report says what differs between the model and the register, and who corrects which.

## Checks for this file

- [ ] Every step has an owner; every `done` has its evidence and date; no row deleted.
- [ ] The form of each step read with article and date, or `not verified`.
- [ ] Documents equal the model to the share; conditions done or waived in writing; money matched amount by amount.
- [ ] Registers and cap table updated by `corporate-legal`; room archived by `data-room-ops`.
- [ ] Dated obligations handed to the calendar, counted; filed, paid or signed by this skill: 0.
