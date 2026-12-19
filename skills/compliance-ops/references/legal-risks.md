# The legal risk register

**Read this before** the Risks mode: when another mode finds a gap or a risk, and at the quarterly review. A dispute, a formal notice or an authority's letter: `disputes-and-notices.md` first.

## 1. What becomes a row

| `Source` | Comes from |
|---|---|
| `contract` | a `RED` or `YELLOW` clause accepted, a deviation in `contract-register.xlsx`, `Deviations` |
| `dispute` · `threatened dispute` | a claim filed, or announced in writing or by word |
| `formal notice` | a letter that sets a deadline or reserves rights: a default notice, a cease and desist, a termination |
| `regulator` | any inquiry, inspection or request from an authority |
| `gap in the map` | an obligation `not met` where a sanction or a licence is at stake |
| `incident` | exposure left after a breach |

One risk per row, stated as an event and its consequence: "the customer ends the contract for missed service levels and claims the fees back". `Linked to` names the contract, the obligation or the incident.

## 2. The scale

Two whole numbers from one to five. The words and their anchors are on the register's `Notes` tab and are the ones used in every document.

| | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **Severity**, if it happens | Negligible | Minor | Moderate | Major | Severe |
| **Likelihood** | Remote | Unlikely | Possible | Likely | Certain |

- **Severity** looks at money, at whether an activity stops, at a regulator or the press, and at the personal exposure of a director. Where the profile gives amounts for each step they replace the words; this skill invents none.
- **Likelihood** looks at whether the trigger is already present, at what happened in similar cases, and at how the other side has behaved.
- `Score` is the product. `Level` follows the score: `Low`, `Medium`, `High`, `Critical`, starting at the values on `Notes`. The defaults are the bands of the strategic register, so a row passes to Founder-OS `risk-strategy` without rescoring.
- The reason for each number is one line in `Note`. A score with no reason is not accepted at the review.
- Scored as things stand today, mitigation in place included. A change of score is dated in `Note` with the old value.

## 3. What each level requires

| Level | Must know | Then | Reviewed |
|---|---|---|---|
| `Low` | the owner | accept and record | at the quarterly review |
| `Medium` | the owner and the business lead | a mitigation with an owner and a date; a trigger | at the quarterly review, and when the trigger fires |
| `High` | the approver and counsel | a plan; what we do if it happens; the risk note (§4) | monthly, and when the trigger fires |
| `Critical` | the board or the founders, counsel, the insurer | the same day: counsel instructed, evidence preserved, roles named, the insurer's notice condition read, duties to notify an authority checked | at every run until it falls |

`Must know` is computed from the level and the names on `Notes`. **A row at `High` or `Critical` with `Counsel told` empty is a line in Needs you.**

Every row has one **trigger**: an observable event that makes it worse (a second missed service level, a letter from a lawyer, a new counterparty abroad). When it fires the row is rescored that day.

## 4. The risk note

One page, for `High` and `Critical`: the risk in two lines; the facts with their dates and sources; severity and likelihood with the reason for each; what makes it worse and what limits it; the options in one table (option, effect on severity or likelihood, effort, recommended or not); the recommendation; the level expected after it; the trigger and the review date; `Next`. Whether it is marked as prepared for counsel is counsel's instruction, never a default.

## 5. Hand-overs

- **Founder-OS `risk-strategy`**: every `High` and `Critical` row, as name, score, level and one sentence.
- **`corporate-legal`**: its insurance gap check reads `Risks` and answers, per row, insured, partly, not or unknown.
- **The owner skill** of the cause: the clause to `contract-ops`, the control to `security-audit-ops`, the text to `product-legal`.

## Checks for this file

- [ ] Each row one event with its consequence, two scores with a reason, an owner, a trigger and a `Next review`.
- [ ] `Must know` told at each level; `High` and `Critical` with counsel.
- [ ] `High` and `Critical` rows with a risk note of one page, handed to `risk-strategy`.
- [ ] No amount invented.
