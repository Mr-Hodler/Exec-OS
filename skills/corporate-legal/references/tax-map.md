# The corporate tax map

**Read this before** the Corporate tax map mode: a new entity or country, the first employee abroad, the first loan or dividend inside the group, a round, a sale, a change reported by the law watch, or once a year.

## 1. What it is, and is not

**A map of questions, prepared for the tax adviser.** It says which tax may arise where and on what, what the official source says as read on a date, and what the adviser answered. It never says what the company owes, never recommends a structure, and never states a rate, a threshold or a deadline not read in this run.

## 2. Draw the flows

From `Entities` and `Intercompany`, one line per flow, with the two entities and their countries:

- dividends up; interest and principal on loans; royalties; service fees; guarantee fees;
- sales to customers, by country of the customer;
- people: where each employee, director and secondee actually works;
- capital: contributions, share issues, transfers of shares or assets inside the group;
- an exit: a sale of shares or of a business, as a question only.

Amounts come from figures the user gave (Founder-OS `financial-planning`, the accounts). With none, the row reads "not quantified": no figure is estimated.

## 3. The rows

For each entity and each flow, one row of `Tax map` per tax that may apply:

| Tax | The question to put |
|---|---|
| **Profit tax** | where is each entity taxed, on what profit; losses carried forward and until when |
| **Capital or net worth tax** | does it exist for this entity, on what base |
| **Withholding on dividends** | is tax withheld at source; is relief available under a treaty or a directive, at source or by refund, with what form and by when |
| **Withholding on interest and royalties** | the same, per flow |
| **Relief on participations** | does the holding qualify, on what conditions of size and holding period |
| **VAT** | where must each entity register; how are supplies inside the group treated; is a VAT group possible; where are digital services taxed |
| **Stamp and transfer duties** | on issuing shares, transferring shares, contributions, loans |
| **Tax residence** | where is each entity effectively managed; do the facts of `Substance` match |
| **Permanent establishment** | does a person working or contracting in another country create a taxable presence there |
| **Related-party pricing** | does the price of each `Intercompany` row hold; what documentation is required |
| **Interest limits** | is the deduction of interest on group loans limited; how much debt can the borrower carry |
| **Equity for people** | when is an option or a share taxed for the holder, what must the company withhold or report |
| **Rulings** | which are in force, on what conditions, until when; would a ruling settle an open row |

Add the rows the activity brings (customs, a sector levy); drop none without a line saying why.

## 4. Each row

`Question`: one line the adviser can answer. `Rule read`: the rule in one line, with the year a published rate applies to. `Source`: the article and the source by name (`standards/legal-sources.md`). `Read on`. `Status`: `open question`, `read`, `not verified` or `adviser confirmed`. `Adviser answer`: the answer, who gave it by role, the date. `Next check`: one year by default, or the date a known change takes effect.

- **Read, do not remember.** Published yearly figures (the rates a tax authority accepts on related-party loans, the edition of the transfer pricing guidelines) are read each year when they come out: a `Calendar` row, kind `tax`.
- A treaty is read in its own text, with the article.
- `not verified` goes to the adviser with the address to open.
- A ruling's conditions are dated obligations: `Calendar`.

## 5. The pack for the adviser

A memo of **two pages**, plus the `Tax map` tab:

1. the group chart and what each entity is for;
2. the flows, with amounts where the user gave them;
3. **the open questions, ordered by what is at stake**, each with the facts the adviser needs;
4. what was read, with article and date, for them to confirm or correct;
5. the documents they will ask for, and who holds each.

It closes with the closing line and **What the tax adviser must confirm**. The user sends it.

## 6. After the answer

The row becomes `adviser confirmed` with the date. What the answer changes goes to its owner: a price or a clause to `Intercompany`, a filing or a form to `Calendar`, a residence fact to `Entities`, a figure to Founder-OS `financial-planning`. A step that waits on an answer (a dividend, a transfer, a secondment) is not prepared as decided until its row is confirmed.

## Checks for this file

- [ ] Every flow of `Entities` and `Intercompany` has its rows; a tax left out says why.
- [ ] Every rule carries article, source and date read, or `not verified`.
- [ ] No rate, threshold or deadline from memory; no figure estimated.
- [ ] Every answer attributed to the adviser, with role and date.
- [ ] The memo is two pages; yearly readings on `Calendar`.
