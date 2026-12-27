# Clause checklist: incentive and award agreements

**Read this before** drafting or reviewing the paper a person signs to receive an incentive over time: a bonus letter, a share or option award, an award paid in another asset. The plan, its approval and the grants register are `corporate-legal` (for equity, `Option Pool (ESOP)` in `corporate-cap-table.xlsx`; the approval, `Resolutions` in `corporate-register.xlsx`): this file checks the agreement against them and against the person's own law.

## 1. Three facts first

1. **Who grants.** The employer, or another company of the group: then who owes the award, who reports it and who withholds.
2. **The approval.** The plan and the resolution are read from `corporate-legal`. An award with neither is `RED`.
3. **The person's law.** The mandatory terms of the place of work are read at run time (`standards/legal-sources.md`): whether the award counts as pay that is owed whatever the text calls it, and whether a forfeiture or a discretion clause holds.

## 2. The points

| Point | Must settle | Watch |
|---|---|---|
| **What is awarded** | cash, shares, options or another asset; the number or amount; a promise to deliver or a transfer now; what the person owns before delivery | an amount fixed in one currency or asset and paid in another, with no conversion date |
| **Schedule** | start, cliff, instalments, each settlement date, the delay allowed; the condition, usually still in service on the date | instalments that do not add up to the whole; "in service" unclear during notice or release from work |
| **Each exit** | resignation, dismissal with cause, dismissal without cause, death, change of control: for each, what happens to the vested and the unvested part, and when it is settled | an exit with no line; a term defined and never used, the sign of a clause cut out; a "cause" wider than the person's law accepts |
| **Tax and social contributions** | questions for the adviser, never answered here: when the award is taxed, at what value, who withholds, who bears the employee's and the employer's contributions, how it is reported | withholding in kind with no valuation rule; "the person bears all taxes", with the employer's own contributions left unsaid |
| **No acquired right, discretion** | voluntary; no right to a future award; what the granting body may change or cancel, and whether consent is needed for the part already vested | discretion described as final over what is already earned |
| **Clawback** | when a delivered award is returned, within which period, and how | none; or one with no period |
| **Valuation** | for an asset paid in kind: the date, the price source and who decides, the same for withholding | a value set "in the discretion" of the payer with no source |
| **Transfer limits** | no sale or pledge before delivery; any holding period after; for shares, the transfer rules of the shareholders agreement | |
| **Law and venue** | the same as the employment contract, or the difference explained; whether the person's law lets an employment claim be taken elsewhere is read at run time | a clause overriding the employment contract "notwithstanding" it |
| **Fit** | which document prevails among plan, award and employment contract; cross-references resolve | a plan cited that the person never received |

## 3. Boilerplate from another legal system

A group's standard form signed by a local employee carries clauses written for another law: a jury trial waiver, a foreign tax-code clause and its deferral rules, service of process by a foreign post. Each is quoted and **flagged for counsel** with two questions: does it have any effect under the person's law, and does the foreign rule apply to this person at all? It is `YELLOW`, never deleted in silence: the group may need it for other signatories.

## 4. After signature

- A row in `Contracts`, family `people`, type `award`; each vesting and settlement date is an `obligation` row in `Terms` and goes to `Calendar` (`signed-terms.md` §3). Amounts stay in the document.
- The signed award is reported to `corporate-legal`, which registers it: an option or share grant in `Option Pool (ESOP)` of `corporate-cap-table.xlsx`, any other award in `Awards` of `corporate-register.xlsx` (`corporate-legal/references/incentive-plans.md`). No copy of the grant is kept here.

## Checks for this file

- [ ] Grantor, approval and the person's law fixed before reading.
- [ ] Every exit has a line; instalments add up; defined terms all used.
- [ ] Tax and contributions written as questions for the adviser.
- [ ] Each clause from another legal system quoted and flagged for counsel.
- [ ] Dates to `Calendar`; the grant reported to `corporate-legal`.
