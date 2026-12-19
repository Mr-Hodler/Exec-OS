# Group and holding

**Read this before** the Group and holding mode: designing or reviewing a structure of more than one company, adding or closing an entity.

## 1. Why a holding: the questions that decide

For each reason, ask whether it applies to this business now, or by a date:

| Reason | The question |
|---|---|
| **Separating risk** | is there an activity whose failure or liability should not reach the others (a regulated business, a product with liability, a new country)? |
| **Holding the IP apart** | should the intellectual property sit away from the operating risk and be licensed in? |
| **One door for investors** | should investors and the option plan enter at one level, above every business? |
| **Selling a part** | could one business be sold or partnered without the rest? |
| **Moving cash** | does profit in one company need to fund another, as dividends up and loans down? |
| **Countries** | does a market need a local company to hire, sell or hold a licence? |

Against them, the cost of each entity, listed and never estimated: accounts and audit, filings, a board, substance, agreements with the other entities, tax returns. **Tax is never the reason on its own**: a tax effect is a question for the tax adviser (`tax-map.md`), who will ask for the business reason first.

**The test:** every entity has a purpose in one line that justifies its running cost. An entity that fails it is a candidate to merge or close, listed for counsel.

Whether the founders hold their shares through personal companies is their own matter and their own adviser's.

## 2. The Entities tab

One row per company: role (`holding`, `operating`, `IP holder`, `financing`, `services`, `dormant`), form, seat, jurisdiction, register number, who holds it and how much, purpose, directors, how it signs, tax residence, substance, the date the official register was read. A fact not in the register is asked from the user and marked with its source.

## 3. The group chart

`corporate-group-chart`, **one page**, drawn from `Entities` and nothing else:

- one box per entity: name, form, seat, role;
- one line per holding with its percentage; the shareholders of the top company as one box pointing to the cap table;
- a second view on the same page: the flows between entities (services, licence, loans, staff), each labelled with its `Intercompany` row.

A box with no purpose, a flow with no agreement and a percentage that does not sum are shown as they are and listed under the chart.

## 4. Who owns what

Shares are one answer. The other is which entity owns each thing the business runs on:

| Asset | Read from | Owner entity | Used by | Allowed by |
|---|---|---|---|---|
| intellectual property | the IP register (`ip-legal`) | | | the `Intercompany` licence |
| customer and supplier contracts | `contract-register.xlsx` (`contract-ops`) | | | a services or resale agreement |
| employees | the employer in each contract | | | a secondment or services agreement |
| cash and bank accounts | the user | | | a loan or pooling agreement |
| licences and permits | the compliance register (`compliance-ops`) | | | the permit's own terms |
| personal data | the compliance register | | | the roles recorded there |

**An entity using what another owns, with no agreement, is a gap**, and a row of `Intercompany` to open (`intercompany-agreements.md`). An asset in the wrong entity (IP still with a founder) is reported with what moving it involves: an assignment (`ip-legal`, `contract-ops`), consents (`reserved-matters.md`), tax questions first.

## 5. Substance

Per entity, in the `Substance` column:

- where its board meets and decides, and whether the minutes show it;
- where its directors live and work;
- its own people, premises, bank account and books;
- whether it bears the risks and performs the functions its agreements pay it for.

Facts and claimed tax residence pointing to different countries: a question at the top of the tax map.

## 6. Changing the structure

A new entity, a transfer of shares or assets inside the group, a merger, a liquidation:

1. the business reason in one line, and the purpose of each entity after the change;
2. the reserved matters check, at each level that must approve;
3. the tax questions, answered by the adviser **before** the step;
4. what moves with it: contracts (`contract-ops`), IP (`ip-legal`), people, permits (`compliance-ops`), insurance (`insurance.md`);
5. `Entities`, `Authority`, `Intercompany`, `Calendar` and the chart updated the day the official register shows the change.

A third party buying or selling is `ma-ops`.

## 7. Output

`Entities` and the chart always. On request a memo of **two pages**: what each entity is for, who owns what, the gaps, the questions for counsel and the tax adviser.

## Checks for this file

- [ ] Every entity has a purpose in one line and a register reading with its date.
- [ ] The chart is one page, drawn from `Entities`, every flow tied to an `Intercompany` row.
- [ ] Every asset class has an owner entity; a use with no agreement is listed.
- [ ] No tax effect stated as a fact; no cost estimated.
