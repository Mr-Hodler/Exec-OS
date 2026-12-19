# Convertible loans and SAFEs

**Read this before** Mode 4: writing the terms of a convertible loan or a SAFE, or reading one that converts in this round. The checklist says what the instrument must settle; how local law treats it is read at run time (`standards/legal-sources.md`).

## 1. Read the law first

Before any term is proposed, read and cite, or mark `not verified` and list for counsel:

- the **form** the instrument needs, and whether an electronic signature is enough;
- what **existing holders must waive or approve** for the conversion to work, and what capital must be ready for it;
- how a loan to a company with thin equity must be **subordinated**, and what the board must do if equity runs short;
- whether taking money from several lenders touches **financial market rules**;
- how the instrument sits in the **accounts**, and its **tax** at issue and at conversion.

## 2. The clause checklist

| Clause | What it must settle |
|---|---|
| **Parties and round** | lender and company; several lenders on the same terms or not; the most the company may take |
| **Amount and payment** | principal, currency, when it is paid, what must be in place first |
| **Interest** | none or a rate; simple or compounding; paid, or converted with the principal |
| **Maturity** | the date; what is due then; whether repayment waits while the loan is subordinated |
| **Prepayment and security** | allowed or not and with whose consent; secured or not |
| **Conversion triggers** | the next qualifying round and what makes it qualify; a change of control; maturity. Each automatic or by choice, inside which window |
| **Conversion price** | per trigger: the discount and whether it grows with time; the cap; at maturity, the valuation or how fair value is set |
| **Cap basis** | the share count the cap is divided by: issued or fully diluted, with or without the pool and the other instruments. It moves the price more than the cap does |
| **Shares received** | the class; what happens to fractions |
| **Exit before conversion** | conversion just before, repayment, or the greater of the two |
| **Mechanics** | subscription by set-off; joining the shareholders agreement first; adjustment for splits |
| **Ranking** | against other creditors and the other lenders; when subordination ends |
| **Rights before conversion** | information, consent to new debt, most-favoured terms, a right to invest in the round |
| **General** | the lender's statements, assignment, notices, form, governing law and venue |
| **Annex** | the existing holders' consent: waiver of their rights, undertaking to vote for the capital needed |

**A SAFE** is read with the same table. It has no interest and usually no maturity, so the exit row weighs more; its cap may be defined before or after the SAFEs convert, which changes who bears the dilution. **Name the version of the model** (`standards/legal-sources.md` §2). Outside its home jurisdiction it is an imported form: whether it works as written leads **What counsel must confirm**.

## 3. Into the model

Each instrument is one row of `Inputs`, group `Convertibles`: principal, interest, months until conversion, cap, discount, with the agreement and its clause as source.

- The workbook converts at **the lower of the cap price and the discounted round price**, the better for the holder. `What converts` on the opening tab says which decided.
- **The cap is read against the fully diluted shares before the round.** A cap defined otherwise is restated to that basis first, and the restatement written in `Note`.
- `Conversion shares counted in the pre-money` decides who pays for the conversion: the existing holders alone, or the new investors too. It is a term of the round and a row of `Terms`.
- **Read Low and High.** A cap that does not bite at the Low pre-money can decide the price at Base.
- Conversion shares take the round's preference on the amount converted. A document that gives them the preference on the full round price hands the holder more than was paid: flag it.

## 4. What to test before signing one

- **The founders' share** after conversion at the cap and at the discount: `Cap table after`.
- **Maturity with no round**: a repayment the company cannot make, or a conversion at a price nobody agreed.
- **A sale before conversion**: what the holder receives, against `Waterfall`.
- **Stacking**: how many instruments convert together, on `Conversion of each instrument`.

Maturity and conversion windows go to `Closing` now, and to the `Calendar` of `corporate-legal` at signature.

## 5. Output

The terms for counsel, **as long as the model, no longer**: the checklist filled, each departure from the model with its reason, the figures from the workbook, the closing lines of `standards/legal-desk.md` §2.

## Checks for this file

- [ ] Section 1 read with article and date, or `not verified` and listed for counsel.
- [ ] Every row of the checklist settled or marked open; the model and its version named.
- [ ] The instrument is on `Inputs` with its clause as source; the cap restated where needed.
- [ ] Low, Base and High read; maturity and conversion windows dated on `Closing`.
