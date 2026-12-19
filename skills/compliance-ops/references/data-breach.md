# A personal data breach

**Read this before** anything else, the moment a personal data breach is suspected.

Notification runs against a clock set by law. **The period, the event it runs from, the level of risk that triggers a notice and what it must contain are read at run time** and written in the row's `Rule` with article, source and date. This skill drafts; the user sends.

## 1. Start the clock

A row in `Incidents` with `Aware on`, date and hour, the moment someone in the company is reasonably sure personal data was lost, changed, disclosed or made unavailable. The notification period usually runs from there: read it. Nobody waits for the full picture.

## 2. The first hour

- **Contain**: with the engineering owner. This skill touches no system.
- **Preserve**: logs, messages and affected machines are kept as they are; automatic deletion is paused.
- **Tell**: the privacy lead, counsel, the approver. `Counsel told` carries the hour.
- **Insurance**: read `corporate-register.xlsx`, `Insurance`, column `Notify`, for what the policy wants notified and when; hand the draft to `corporate-legal`.
- **Our role**: where we are the processor, the controller is told inside the period of the agreement (`contract-register.xlsx`, `Terms`), and decides the rest.

## 3. Establish the facts

A timeline, each line with its hour and its source: what happened; when it began and when it was found; which systems; which kinds of data; roughly how many people and records, and where they are; whether the data was readable; whether it is still going on; who else is involved. An estimate is written as an estimate.

## 4. Who must be told, and by when

Each read at run time, then recorded in the row:

| Whom | Read |
|---|---|
| The data protection authority | which authority; the level of risk that triggers notice; the period and its start; the content; whether notice in stages is allowed |
| The people affected | the level of risk that triggers it; the content; when it may be left out |
| Customers and partners | the clause of each contract |
| A sector supervisor, the police | the sector rule; whether a crime is suspected |
| The insurer, the board | the policy; the board regulations |

`Authority` and `People` read `to decide`, `yes` or `no`. **A decision not to notify is recorded with its reasons and who took it**; the law may require every breach to be kept on record, notified or not.

## 5. Drafts, never submissions

The notice to the authority (what happened, kinds and rough numbers of people and records, likely consequences, measures taken and planned, a contact), the notice to people in plain words, the notice to customers, and the incident brief (`briefs.md` §2). Counsel reads each before the user sends it. This skill never opens an authority's portal.

## 6. Close

Notices done and recorded, measures in place, a `Risks` row where exposure remains, the obligations that failed reset to `not met`, the lesson in `Next`. Then `Status` is `closed`.

## Checks for this file

- [ ] The row written first, with the date and hour of awareness.
- [ ] Every notification rule read from the official source; `not verified` means counsel now.
- [ ] Each party to notify decided `yes` or `no`, with reasons and who decided.
- [ ] The insurer's notice condition read; evidence preserved.
- [ ] Nothing sent or submitted by this skill.
