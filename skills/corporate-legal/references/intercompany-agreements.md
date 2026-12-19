# Intercompany agreements

**Read this before** drafting, reviewing or pricing an agreement between two companies of the group, and before the yearly review of each (Group and holding mode).

## 1. The rule

**Arm's length: priced as between independent parties.** Every flow between two group companies has four things, or it is a gap:

1. a **signed agreement**, dated before the flow starts;
2. a **price**, with its base and its method;
3. **support** for that price, on file;
4. a **yearly review**, with a date and an owner.

This is preparation for the tax adviser and counsel, never transfer pricing advice.

## 2. Find the flows first

Ask finance for the balances and invoices between group companies; read `Entities` and the "who owns what" table (`group-and-holding.md` §4). Each flow is one row of `Intercompany`: services, IP used, money lent or pooled, costs shared, staff lent, guarantees. **A flow with no agreement is a row with `Status` = `draft` and no `Signed` date**: it reads `not signed` on `Company at a glance`.

## 3. Clause checklist by type

| Type | Must settle |
|---|---|
| **Services** | the services, and what is left out (a parent's own shareholder activities); the cost base; the markup or fee; how the service is evidenced (time records, deliverables); invoicing and payment; term and notice; liability; confidentiality and data |
| **IP licence** | what is licensed, by its row in the IP register; exclusive or not; territory and field; sublicensing; the royalty, its base and rate; who owns improvements; who registers, maintains and defends; quality control for marks; audit right; what happens to the licence at the end |
| **Loan** | amount, currency, purpose; interest rate and the reference it is read from; how interest accrues and when it is paid; repayment and early repayment; ranking and any subordination; security; default. Whether the borrower can carry the debt. **A loan up to a parent or across to a sister company** may be limited by rules on distributions and on the lender's own interest: read, and counsel confirms |
| **Cash pooling** | physical or notional; who leads the pool; a limit per participant; interest both ways; the right to leave; what each owes the others; information; the same caution on money flowing up or across |
| **Cost sharing** | the participants, the activity and the benefit each expects; the key that splits the cost and why it fits; adjustments when benefits shift; payments on entry and exit; who owns the results |
| **Secondment** | who stays the employer; duration; who gives instructions; what is recharged; work permit and social security position; who owns what the person creates (`ip-legal`); whether the person creates a taxable presence for the lender (`tax-map.md`) |
| **Guarantee** | the obligation guaranteed, for whom, the cap, the duration; the fee; the benefit to the guarantor; the same caution when a subsidiary guarantees its parent's or a sister's debt |

Every type also has: the parties by exact name from the official register, start date, governing law, how it is amended, signatures that follow `Authority`. **Where the same person would sign for both companies**, the conflict rule of the board regulations and the law is read first (`reserved-matters.md` §6).

Drafting follows `standards/legal-desk.md` §6. As long as its model; a one-page summary of terms on top.

## 4. Support for the price

A short file per agreement, linked in `Support`:

- **the facts:** what each party does, the assets it uses, the risks it bears;
- **the method**, named as the OECD guidelines name it, with why it fits; the edition read and the date (`standards/legal-sources.md`);
- **the data:** a comparable price charged to or by an outsider, a benchmark study, or for a loan the rates the tax authority publishes for related-party loans, read at run time with the year they apply to;
- **the result** and who prepared it, when.

Whether the group must keep formal transfer pricing documentation, from what size and in what form, is read per jurisdiction or marked `not verified`. **No rate, markup or threshold from memory**: a number comes from a source read in this run or from the adviser, with the date.

## 5. The yearly review

For each agreement, once a year and on any change of facts:

1. **Performed as written?** The services, the licence, the loan as they really run.
2. **Invoiced and paid as agreed?** Balances outstanding, and why.
3. **Price still supported?** New published rates, a new benchmark year, changed functions or risks.
4. **Term:** renewal, notice date, anything expiring.
5. The outcome in one line, `Last review` and `Next review` updated, the next review as a row of `Calendar`, kind `intercompany review`.

A change of price or terms is an amendment: reserved matters check first, then a signed amendment before the new price applies.

## Checks for this file

- [ ] Every flow in the books has a row; an unsigned one is reported.
- [ ] Every clause of its type settled; parties and signatories checked against the registers.
- [ ] Every price has a method, data read in this run with its date, and a file linked.
- [ ] Every agreement has a review date on `Calendar`.
- [ ] No rate or threshold stated from memory; nothing presented as tax advice.
