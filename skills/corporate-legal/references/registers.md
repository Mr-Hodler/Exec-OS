# Registers: share register, option plan, signing authority

**Read this before** the Registers and books mode. The cap table workbook is specified in `cap-table.md`; the `Authority` tab sits in the corporate register (`corporate-register.md`); the commercial register, the other books and where each is kept are in `company-books.md`.

## 1. Three records of ownership that must agree

| Record | What it is | Kept by |
|---|---|---|
| Official register | the registered capital and the number of shares, public | the authority; read, never written |
| Share register | the company's own legal record of who holds each share | the board; a signed document |
| Cap table | the working record: holders, classes, options, fully diluted | this skill, `corporate-cap-table.xlsx` |

**Each run reconciles the three**: registered capital against the total of the share register against `Shareholders` in the cap table, and prints `PASS` or `FIX` with the difference. A difference is a `critical` gap until explained. The pro forma of a round lives with `funding-round-ops` and enters the cap table only after closing, handed over as decided.

## 2. The share register

`corporate-share-register`, one document per entity, drafted for the board to sign, with its row in `Books`. Per holder:

- name and address (a company: its name, seat and register number);
- number of shares, class, nominal value, how much is paid in;
- how and when acquired (founding, capital increase, purchase, inheritance), from whom;
- the date the board approved the transfer, where the articles ask for approval;
- every transfer out: date, kind, acquirer;
- the beneficial owners behind a holder, with the date reported, where the law asks for that record;
- where shares exist without certificates, the ledger of those rights: each issue and each change, with date and number.

Which of these the law requires, who must sign, and how long the register and its supporting documents are kept is read at run time. **An entry is made only against its document**: the signed transfer, the resolution, the accession to the shareholders agreement. A transfer missing one is a gap, not an entry.

## 3. The option plan

Lives in the cap table workbook, tabs `Option Pool (ESOP)` and `Vesting Schedule`.

| Part | What to settle or record |
|---|---|
| **Rules** | the kind (options, restricted shares; phantom rights: `incentive-plans.md`); the pool and the resolution that created it; who is eligible; vesting period, cliff, what speeds it up; exercise price and window; what a leaver keeps; what happens at a sale; who administers the plan |
| **Grants** | one row per grant: holder ID, date, number, price, vesting start, cliff, end, **the board resolution** (a row of `Resolutions`), the signed grant letter (a row of `contract-register.xlsx`) |
| **Vesting** | computed from the grant, never typed: vested to date, unvested, the next vesting date |
| **Exercise** | the notice, the payment, the shares issued and from which capital, the entry in the share register |

- **Granted never exceeds the pool**, and the check is on the opening tab.
- A grant with no resolution is not a grant: it is a promise, listed as a `critical` gap.
- Each cliff and each end of an exercise window is a row of `Calendar`, kind `vesting`.
- Issuing shares on exercise needs capital to issue them from: run the reserved matters check before a grant, not at exercise.
- **Tax and social charges on a grant are questions for the tax adviser** (`tax-map.md`).

## 4. The signing authority matrix

The `Authority` tab: **who may sign what, for which entity, alone or jointly, up to what, after which approval, on what basis.**

Built from four sources, in this order of weight:

1. the official register: who is entered, with single or joint signature;
2. the articles and the board regulations: what the board kept, what it delegated;
3. the shareholders agreement: the important matters and their consents (`shareholders-agreement.md` §5);
4. the profile's `signatories` and `approvers`, the bank mandates, powers of attorney.

One row per act and entity. The acts every company has: customer contracts; supplier contracts; employment and consultants; bank payments; borrowing, guarantees and security; licences and transfers of intellectual property; leases; issuing and transferring shares; filings with the register and the authorities; agreements between group companies; disputes and settlements.

- **The official register outranks the matrix.** A person who signs under an internal limit but is not entered, or is entered jointly and signs alone, is a `critical` gap.
- A row with no `Basis` reads `no basis`; a row never compared with the register reads `not checked`; both show on `Company at a glance`.
- The matrix is checked against the register after every change of director or signatory, and once a year.
- Every other skill that prepares a signature reads this tab and cites the row (`standards/legal-desk.md` §8): `contract-ops`, `funding-round-ops`, `ma-ops`, `partnership-ops`. None keeps a copy.

## Checks for this file

- [ ] Official register, share register and cap table reconciled: `PASS`, or `FIX` with the difference.
- [ ] Every share register entry rests on a document that exists.
- [ ] Granted is at or below the pool; every grant has its resolution and its letter; vesting dates on `Calendar`.
- [ ] Every `Authority` row has a basis and a date checked against the official register.
