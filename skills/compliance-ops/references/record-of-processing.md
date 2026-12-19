# The record of processing and transfers abroad

**Read this before** building or reviewing the record of processing, and before personal data goes to another country.

Which data protection laws apply, and what each requires in a record or for a transfer, is read at run time (`standards/legal-sources.md`). This file says what to cover.

## 1. The record of processing

`record-of-processing.xlsx`, beside the register, house look. Tabs: `Processing at a glance` · `Activities` · `Notes`.

`Activities`, one row per purpose (not per system, not per data field):

- `Activity`: the purpose in plain words, such as "paying salaries".
- `Entity`, `Role`: which company; `controller`, `joint controller` or `processor` for this activity.
- `People`, `Data`, `Special`: whose data; which kinds; `yes` for special kinds, children's data or criminal records.
- `Ground`: the legal ground relied on, with its article.
- `Recipients`: processors and others who receive it, named as in the contract register.
- `Countries`, `Mechanism`: every country the data reaches, access from abroad included; the transfer mechanism per country outside (§2).
- `Retention`: how long, and what triggers deletion.
- `Security`: where the measures are described.
- `System`, `Owner`, `Reviewed`, `Next review`: one year by default, sooner on a change.

`Processing at a glance`, every value a formula: a state line (activities, entities, oldest review); **Needs you** as counts (no ground, special kinds with no assessment, a country outside with no mechanism, no retention, a recipient with no agreement in force, review late); activities by role; activities by legal ground with a bar chart.

It is built from the systems in use, the processors paid, the forms that collect data and the privacy mapping of `product-legal`. Then three lists are compared, and each difference is a finding: recipients in the record, agreements in `contract-register.xlsx` (`Contracts`, `Data` = `yes`), and the sub-processor list `product-legal` publishes. The record is one `Evidence` row.

## 2. Transfers abroad

1. **List the flows** from `Activities`: country, recipient, data, purpose. Remote access from another country (support, administration, a parent company) is a flow.
2. **Per exporting law, read whether the destination is recognised as adequate**, from the official list, with its date. The list is a row in `Sources watch`.
3. **Where it is not**, name the mechanism: standard clauses in their current official version with the right module for the roles, binding corporate rules, or an exception with its conditions. Then the assessment of the destination's law where the rule asks for one, the extra measures it led to, and the addendum a second jurisdiction requires when its people's data is in scope.
4. **Record** the mechanism per country in `Activities`, the signed clauses in the contract register, the assessment as an `Evidence` row with `Valid until`.
5. A flow with no mechanism is an obligation `not met`, a `Risks` row, and a line on the stop list of the Check mode.

## Checks for this file

- [ ] One activity per purpose, with role, ground, recipients, countries, retention and owner.
- [ ] The three lists compared; differences returned to their owners.
- [ ] Each country outside with a mechanism read as current, or the flow `not met`.
- [ ] No list of countries and no version of a clause written from memory.
