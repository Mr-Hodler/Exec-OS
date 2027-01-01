# Diligence: answers on the sell side, requests and findings on the buy side

**Read this before** Mode 5.

## 1. Sell side

**Every answer goes through `data-room-ops`**: one coordinator on our side, each question mapped to a room item, each disclosure logged in its access log. This skill discloses nothing itself. What it adds:

- **Stages** (`approach.md` §5): a request ahead of its stage is answered with the stage at which it opens.
- **Sensitive items** (customer names and prices, people by name, source code, a secret, an unfiled invention): released late, to the small named team, or described without being handed over. Personal data is minimised as `compliance-ops` says.
- **Consistency.** An answer agrees with the memorandum, the model and the readiness findings; a difference is fixed at its source first.
- **What is disclosed limits what can be claimed**: the room index on the day of signing is kept as the record.
- **A question that reveals a weakness** not in `Findings` opens a row there, `Origin` = `their question`, with its route (`readiness.md` §2).

## 2. Buy side: the request list

`deal-requests-<name>.xlsx`: one table (area, request, why, priority, asked on, received on, where filed, status). Short first, deeper after exclusivity. Sent by the user.

- **Corporate**: register extract, articles, shareholders agreement, share register and transfers, minutes, options and convertibles.
- **Financial**: accounts, the bridge items with their evidence, debt and security, working capital by month, forecasts.
- **Tax**: returns and assessments, open years, rulings, disputes.
- **Contracts**: the largest customers and suppliers, with change of control, assignment, exclusivity, termination; related parties.
- **IP**: what is owned and registered, assignments from everyone who created, licences in and out, outside components.
- **People**: key contracts, pay and bonus plans, payments the deal triggers, disputes, contractors.
- **Compliance**: licences and approvals, privacy records, incidents, letters from authorities.
- **Technology**: architecture, security posture, incidents, single suppliers.
- **Disputes**: claims made, received and threatened; insurance.
- **Assets**: leases, real estate, equipment, what is pledged.
- **Commercial**: customers by revenue and tenure, churn, pipeline, pricing.

**Who runs what.** Commercial and financial: `investor-os:private-equity-dd` or `investor-os:venture-dd` where installed; this skill reads the note. Legal: counsel. Technical, where access to the code is granted: `engineering-stack-report`, `security-audit-ops`. With none of these, the lists above are worked with the user's advisers, and the output says so.

## 3. The findings register

One row of `Findings` per finding:

- `Finding`: one line, a fact: "the assignment from the first developer is not in the room".
- `Area`, `Origin`: from the lists. `Origin` is `our diligence` or `adviser report`; `after closing` for what surfaces later.
- `Source`: the document and the page or clause, the room item, or the report and its section. **Quoted, not paraphrased**, in `Note` where the words matter.
- `Severity`: `high`, changes whether or at what price we buy; `medium`, needs a specific protection; `low`, to tidy after closing.
- `Effect`: one of four, §4. `Fix or ask`: exactly what we ask for.
- `Amount`: where it can be quantified.
- `Status`: `open`; `agreed`, the other side accepted the ask; `closed`.

Rules:

- **"Not provided" is a finding.** A request unanswered past its date is entered as one, `high` if the area is core.
- A statement by management with no document behind it is entered as such (`to document` in `Note`) and backed by a warranty.

## 4. From finding to effect

| The finding is | Effect | Becomes |
|---|---|---|
| certain and quantifiable | `price` | a row of `Price`: lower enterprise value, or a `debt-like` item |
| a known risk of uncertain size | `protection` | a specific indemnity, with an escrow or holdback sized to it: a row of `Terms` |
| unknown, of a kind that could exist | `protection` | a warranty covering it: a row of `Terms` |
| something that must be true before we own the business | `condition` | a row of `Conditions`: the consent obtained, the assignment signed, the licence transferred |
| small, fixable after closing | `protection`, or none | a covenant, and a row of `After closing` |
| a blow to the reason for the deal, a matter of integrity, a risk nobody can size | `walk away` | a decision for the approver, in the deal memo, today |

**One finding, one effect**: the same amount is never taken off the price and also covered by an indemnity. `to decide` is a line in **Needs you** at each run. Before signing: none `to decide`, every `high` `agreed` or behind a decision in the memo.

## 5. Confirmatory checks

Read in official sources, dated (`standards/legal-sources.md`): the target's register entry, signatories and capital against what the room says; registered IP rights and their owner; public registers of the licences the activity needs. A difference from the room is a `high` finding.

## Checks for this file

- [ ] Sell side: every answer through the room, logged there.
- [ ] Buy side: the request list covers the eleven areas; unanswered requests entered as findings.
- [ ] Every finding has a quoted source, a severity and one effect; none counted twice.
- [ ] Each effect carried to its tab: `Price`, `Terms`, `Conditions` or `After closing`.
- [ ] The register checks done at the official source, dated; the output says which commercial and financial pass ran.
