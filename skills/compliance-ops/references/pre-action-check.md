# The check before an action

**Read this before** the Check mode: a feature, a campaign, a deal, a new market or a new activity that has not happened yet.

The check answers one question: what must be true before this goes ahead. It is done while the plan can still change.

## 1. Pin the action down

Ask, as closed questions, only what the request and the register do not already say:

- **What exactly will happen, and when does it go live?** The rule that applies on that date.
- **Where are the people it reaches?** Each country is a jurisdiction to read.
- **Whose personal data, which kinds, any special kinds or children?** Most of data protection turns on this.
- **Who pays whom, and does the company hold or pass on money?** Consumer, payment and money laundering rules.
- **What is promised in public, and where?** The promise must be true and carried by the terms.
- **Does a system decide, score, generate or recommend?** The AI rules and their classes.
- **Who is the counterparty, and in which country?** Sanctions, licences, the contract.

## 2. Which obligations it touches

Walk the nine areas of the map (`obligations-map.md` §2).

- **An existing row** the action relies on: its status and evidence are read as they are today.
- **A new fact**: when the action changes a fact of the company, the area it switches on is mapped now, and the new rows are written `not assessed` or `not met`.
- **A signed contract**: `contract-register.xlsx`, `Terms`, is read for exclusivity, non-compete, a customer's data clause or a licence limit the action would break.
- **A public text**: where the action changes what the product does with data, money or AI, the text that must change belongs to `product-legal`; the check names it and does not draft it.

Each rule that decides is read now, with article, source and date. A rule that could not be read is `not verified`.

## 3. Conditions

For every obligation touched, one line: what the rule requires, the state today (`met`, `not met`, `unknown`), what must be done, who owns it, and by when: `before launch`, or inside the period the rule sets after an event. A condition with no owner is a reason to stop.

## 4. The stop list

Any of these gives the verdict `stop and ask counsel`, whatever else is true:

- the activity may need a licence, a registration or an authority's approval;
- a system that may fall in a forbidden or high-risk class of the AI rules;
- special kinds of personal data, children's data, or systematic monitoring of people, where the law asks for an impact assessment first;
- personal data leaving for a country with no transfer mechanism in place;
- a sanctions hit, or a counterparty or destination on a restricted list;
- holding, moving or safeguarding other people's money or assets;
- a promise to consumers the terms do not carry, or a prize, a draw or a credit offer;
- a conflict with a signed contract;
- a deciding rule that is `not verified`;
- any contact with a regulator, or a step that would notify one.

## 5. The verdict

- `go`: every obligation touched is `met` or `not applicable`, with evidence.
- `go with conditions`: conditions exist, each with an owner and a date, and nothing on the stop list.
- `stop and ask counsel`: anything on the stop list, or a condition nobody can own.

The verdict is on compliance only. Whether the action is worth doing is not this skill's question.

## 6. The check note

One page, in this order:

1. **Verdict**, in one line, with the date and what was checked.
2. **What is proposed**, in two lines, as understood. A wrong reading is caught here.
3. **The table**: `Obligation` · `Rule` (article, source, read on) · `Requires` · `State` · `Condition` · `Owner` · `By`.
4. **Risks**: the rows added to `Risks`, by name and level.
5. **Approvals**: who must approve, from the profile's `approvers`.
6. **Passed on**: the text `product-legal` must change, the agreement `contract-ops` must draft, the control `security-audit-ops` must verify.
7. `Next`, `What counsel must confirm`, the closing line.

Filed as `check-<action>-<date>` in `06-legal/compliance/checks/`. An earlier check on the same action is read first and its conditions carried over, met or not.

## 7. After the note

- Each condition becomes a row in `Obligations`, status `not met`, `Next check` on its date, `Note` naming the check. It shows in **Needs you** until evidence closes it.
- A `stop` opens a row in `Risks` with the trigger "the action proceeds before counsel answers".
- When the action goes live the rows are re-read: a condition still open on launch day is reported first.

## Checks for this file

- [ ] The action restated in two lines.
- [ ] Every area walked; new facts mapped; signed contracts read.
- [ ] Each deciding rule read with article and date, or `not verified` and the verdict `stop`.
- [ ] Each condition with an owner and a date; the stop list checked line by line.
- [ ] One page; conditions written to the register.
