# Insurance

**Read this before** the Insurance mode: building the register of policies, checking cover against the risks, preparing a renewal or the questions for the broker, or when something happened that an insurer may need to know.

## 1. The register

One row of `Insurance` per policy, read from its schedule and wording, quoted with the clause number (`standards/legal-desk.md` §7).

| Column | Holds |
|---|---|
| `Policy`, `Entity`, `Insurer`, `Broker` | the kind of cover; **which group companies are insured**, and whether a new subsidiary is covered without notice |
| `Covers` | what is insured in one line; where (territory, courts); claims made or occurrence, with the retroactive date |
| `Limit`, `Deductible`, `Currency` | per claim and in total for the period; sublimits that matter in `Covers` |
| `Exclusions` | the ones that touch this business, quoted short |
| `From`, `To`, `Renew by`, `Lead (days)` | the period; the last day to renew, change or give notice; how long before that the decision must be on the table |
| `Notify` | what must be reported to the insurer, how and how fast: a claim, a circumstance, a change of risk, a change of control |
| `Status`, `File` | `in force`, `quote asked`, `ended`; the link to the policy |

A premium is never estimated.

## 2. The kinds, and when the business needs each

| Cover | Protects against | Usually asked for by |
|---|---|---|
| **Directors and officers** | claims against directors and officers personally | board members, investors (a full shareholders agreement often requires it) |
| **Cyber** | a breach or an outage: response costs, liability, business interruption | customers, lenders |
| **Professional liability** | loss caused by an error in a service or advice | customers of services and software |
| **Product liability** | harm caused by a product | distributors, any physical or safety-relevant product |
| **General liability** | injury or damage to third parties | landlords, customers |
| **Key person** | the loss of someone the business depends on | investors, lenders |
| **Legal expenses** | the cost of disputes | the company itself |
| **Others** | property and interruption, transport, crime; **covers the law makes compulsory for an employer or an activity**, read at run time and owned as obligations by `compliance-ops` | the law, a contract |

## 3. The gap check

Three lists, read and not copied, matched against the policies:

1. **Risks:** the `Risk Register` of Founder-OS `risk-strategy` and `Risks` in `compliance-register.xlsx` (`compliance-ops`).
2. **Promises:** insurance clauses in signed contracts (`contract-register.xlsx` of `contract-ops`), the shareholders agreement, loan terms.
3. **Conditions:** a cyber policy often assumes security measures; compare with the open findings of `security-audit-ops`.

| Risk or promise | Policy | Limit against exposure | Excluded? | Reading |
|---|---|---|---|---|
| from its source, by name | the row of `Insurance` | exposure only from a figure the user or a contract gave | the clause | `covered` · `partly` · `not covered` · `not insured, accepted by <role> on <date>` |

`not covered` against a contractual promise is a `critical` gap. An uninsured risk is a decision: recorded with who accepted it, and handed to the owner of the risk register.

**Two pages**: the table, the three largest gaps, the questions for the broker.

## 4. Questions for the broker

Drafted for the user to send:

- which entities and countries are insured; is a new subsidiary covered automatically;
- claims made or occurrence; the retroactive date; cover for claims after the policy ends;
- does a round, a sale or a change of directors need notice or end the cover;
- the exclusions that matter here (named), and the price to remove them;
- are limits shared between entities or covers;
- what the insurer must be told before renewal, and by when;
- for each gap: the cover, limit and deductible to quote.

## 5. When something happens

**A claim, or a circumstance that may become one, is a line in Needs you the same run**: a demand letter, an incident, a data breach, a regulator's inquiry, a dispute with an employee, a product complaint with harm.

1. Find the policies that may respond; quote each notification clause.
2. Write a row of `Calendar`, kind `insurance`, with the earliest notification deadline read from the policy and an owner.
3. Draft the notice: facts, dates, what is known and not, no admission. **The user or the broker sends it.**
4. Tell the owner of the matter (`compliance-ops` for an incident, counsel for a dispute) that cover may exist, before any admission or settlement.

Whether late notice loses the cover is read in the policy; the broker confirms.

## 6. Renewal and review

Each policy has a row of `Calendar` at `Renew by`. At renewal and once a year: limits against today's exposure, new entities, countries and products, the facts the insurer must be told, the gap check again.

## Checks for this file

- [ ] Every policy read from its own wording, clauses quoted; no premium or limit estimated.
- [ ] The gap check run against risks, promises and policy conditions.
- [ ] Every renewal and every notification deadline on `Calendar` with an owner.
- [ ] A claim or circumstance raised in **Needs you**; the notice drafted, not sent.
