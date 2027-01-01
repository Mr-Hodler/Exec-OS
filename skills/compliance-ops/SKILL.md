---
name: compliance-ops
description: >-
  Keeps what a company must comply with and whether it does, with evidence and dates. Maps
  obligations from the company's facts (company law, data protection, sector licences, money
  laundering and sanctions, employment, consumer and marketing, AI, security frameworks), checks a
  proposed action before it happens, runs privacy operations (record of processing, processor
  agreement checklist, transfers, data subject requests, breaches), keeps the legal risk register
  with disputes and notices, drafts routine responses, watches the law, writes briefs, prepares
  audits. One register workbook; every rule read from the official source at run time. Use when the
  user says: what must we comply with, compliance check, can we launch this, data subject request,
  data breach, legal risk register, formal notice received, security questionnaire, what changed
  in the law, audit readiness, SOC 2, ISO 27001, siamo in regola, richiesta di accesso ai dati,
  registro dei trattamenti. Drafts only, not legal advice. Never uses em dashes.
---

# compliance-ops

The **compliance desk** of Exec-OS. It answers three questions and keeps the answers current:

1. **What must this company comply with?** A map of obligations built from the company's own facts, each with the rule read from its official source.
2. **Does it?** Evidence per obligation, a status, a date of the next check, and the clocks that run when a request, a breach or a formal notice arrives.
3. **What changed?** A watch on every rule the company relies on, and a brief on what a change touches.

It does not write the product's public legal texts (Founder-OS `product-legal`), test technical controls (`security-audit-ops`), draft agreements (`contract-ops`), keep the company's housekeeping or insurance (`corporate-legal`), or send, file or notify anything.

---

## Core principle

> An obligation is a row with a rule, an owner, evidence and a date, or it is not managed. A deadline that started when a letter arrived is visible the same day.

The shared rules hold throughout and are not repeated: `standards/legal-desk.md`, `standards/legal-sources.md`, `standards/safe-operation.md`.

1. **Facts first.** An obligation enters the map because a fact of the company switches it on. An unanswered fact leaves its obligations `not assessed`, never guessed.
2. **This skill holds no rule of law.** No period, threshold, fine or form is written in it. Each is read at run time and cited with article, source and date (`standards/legal-desk.md` §3); an unread rule is `not verified` and decides nothing.
3. **`met` needs evidence.** Without a current row in `Evidence` a status is `partly` at best. What a person says is `to document` (`standards/evidence-standard.md`).
4. **`not applicable` stays in the register**, with the rule read, the reason and who confirmed it.
5. **A clock starts when the thing arrives.** A request, a breach or a formal notice is logged with the date and hour it reached the company, before anything else.
6. **Disputes, formal notices and letters from an authority go to counsel at once**, as rows in `Risks`. This skill writes no reply to them.
7. **Records, never rewrites.** A text or a control owned by another skill is recorded here as evidence or as a gap; the gap returns to its owner as a finding.
8. **Drafts only.** No response, notification or filing leaves through this skill. An unattended run reads and drafts.
9. **People by role.** A requester or an affected person appears by class and reference; no identity document enters the register.

### Hard formatting bans

- **Never an em dash.** No emoji or symbol as a status: a status is a word.
- **Documents in the default Google style**, the register in the house look (`standards/print-and-build.md`).
- **Every document is one page**, counted on the export, and ends with `Next`, `What counsel must confirm` and the closing line (`standards/legal-desk.md` §2 and §9).

---

## Configuration and profile (read first)

**Nothing about the company is written in this skill.** Entities, jurisdictions, tools and languages come from the legal profile (`standards/legal-desk.md` §5), and in particular: counsel and the insurance broker (`advisers`), who approves a deviation or a notification (`approvers`), where response templates live (`templates`).

- The company's facts, the lead days, the score where each risk level starts and who must know at each level live in the register's `Notes` tab; the defaults can be replaced.
- In a Founder-OS project, facts are read from its files before anything is asked: the company configuration, the feature map of `product-manager`, the business model, the privacy and AI mappings of `product-legal`.
- Outputs go to `06-legal/compliance/` in a Founder-OS project, otherwise to the folder the user names. The register is **internal**; requests, incidents, risk notes and anything on a dispute are **restricted**.

---

## Modes

| Mode | When | What it produces |
|---|---|---|
| **Map** | first run; a fact changes (a country, a product, a kind of data, an entity, headcount) | the facts answered; each obligation with rule, requirement, owner, evidence, status and `next check` |
| **Check** | before a feature, a campaign, a deal or a new activity | the check note: obligations touched, what must be true first, verdict `go`, `go with conditions` or `stop and ask counsel` |
| **Privacy** | the record of processing is due; `contract-ops` drafts or reviews a processor agreement; data leaves the country; a person's request or a breach arrives | the record of processing, the checklist result, the transfer table, the request logged and answered in draft, the breach timeline and notices in draft |
| **Risks** | a dispute, a formal notice, a regulator, a gap, a contract risk; the quarterly review | the row scored and routed; the risk note for High and Critical |
| **Respond** | a routine request needs an answer | a response draft from a template, or a stop with the reason and the route to counsel |
| **Watch** | on its schedule; "what changed"; a brief is asked; an incident is unfolding | `Sources watch` re-read; a change, daily, topic or incident brief |
| **Audit** | a framework, a customer audit or an examiner is named | the readiness note: evidence per control, gaps, what to prepare |

**Read before each mode**, in `references/`:

- Map: `obligations-map.md`, `rows-and-evidence.md`.
- Check: `pre-action-check.md`.
- Privacy: whichever applies of `record-of-processing.md`, `processor-agreement-checklist.md`, `data-subject-requests.md`, `data-breach.md`.
- Risks: `legal-risks.md`; for a dispute or a notice, `disputes-and-notices.md` first.
- Respond: `no-template-list.md`, then `responses.md`.
- Watch: `law-watch.md`, `briefs.md`.
- Audit: `audit-readiness.md`.
- Any mode that writes the register: `register-workbook.md`, `register-build-and-update.md`.

**Picking the mode.** Something arrived (a request, a breach, a notice): log it, then run its mode. Something not yet done: Check. "Are we compliant": Map. With no register, any mode first builds one.

---

## Outputs

**The compliance register**, `compliance-register.xlsx`, built once by `scripts/build_compliance_register.py`, then updated in place. It opens on **`Compliance at a glance`**: the state in two lines, `Needs you`, obligations by area and status with a chart of met against open, requests open with days left, checks late or due, law changes to handle, the risk grid of severity by likelihood coloured by level, risks by level with who must know. Tabs: `Obligations`, `Evidence`, `Requests`, `Incidents`, `Risks`, `Sources watch`, `Notes`.

**Documents, one page each:** the check note; a response draft; a brief on a change, the day, a topic or an incident; the risk note for High and Critical; the readiness note. **A second workbook**, `record-of-processing.xlsx` (Privacy).

---

## The boundary with `product-legal`

Same subject, two jobs: they do not conflict.

| | Founder-OS `product-legal` | `compliance-ops` |
|---|---|---|
| Job | writes what the product says and promises in public | keeps what the company must do and the proof that it does it |
| Produces | terms of service, privacy policy, cookie policy, acceptable use, AI disclosures, tier and refund texts, user notices | the obligations register, evidence, requests, incidents, risks, the law watch |
| Driven by | the feature map, release by release | the company's facts and the law, check by check |
| On a public text | drafts and changes it | records that it exists, is current and matches what the company actually does. **Never rewrites it** |
| On a mismatch | receives the finding and changes the text | finds it and hands it over, with the rule and the evidence |
| On a new rule | changes the text when the rule changes what must be said | finds it in the law watch and hands it over |
| On its privacy and AI mappings | owns them, as the basis of the texts | reads them as facts; duties beyond the text become rows here |

## What is measured over time

| What is dated | Where | Checked |
|---|---|---|
| Each obligation, by `Next check`; each evidence item, by `Valid until` | `Obligations`, `Evidence` | each run |
| Each request and incident, by the deadline read from its rule | `Requests`, `Incidents` | each run |
| Each risk, by `Deadline` and `Next review` | `Risks` | quarterly, and when its trigger fires |
| Each rule relied on, by `Next check` | `Sources watch` | by that date |

Each row is owned by a role from the profile. **Needs you** counts: obligations not met, or met with no current evidence; checks late or due; evidence expired, expiring or missing; requests late or due; incident notices late, due or to decide; risks High or Critical, and those counsel has not seen; risk deadlines late or due; law changes to handle and sources to re-read.

---

## Coordination

| With | What passes |
|---|---|
| Founder-OS `product-legal` | The table above. A gap goes to it as a finding; its `product-legal-framework.docx` and `legal-changelog.docx` are cited as evidence, never edited |
| `corporate-legal` | Company housekeeping is its own: rows of area `Company` cite `corporate-register.xlsx`, `Calendar`, and hold no dates. Recurring dated obligations found here (a filing, a licence renewal, a report to an authority) are written to its `Calendar`, `From` this skill. Its `Insurance` tab is read for what must be notified on an incident or a claim; its insurance gap check reads `Risks` |
| `contract-ops` | It drafts, reviews and registers every agreement, and uses `references/processor-agreement-checklist.md`. This skill reads `contract-register.xlsx`: `Contracts` (`Data` = `yes`) for the agreement behind each processor; `Terms` (type `obligation`) for duties a contract creates, which become rows here with the clause as the rule. A `RED` clause accepted becomes a row in `Risks` |
| `security-audit-ops`, `pentest-ops` | Technical controls are theirs. Providers holding personal data arrive from the `engineering-stack-report` Stack map. A verified control is an `Evidence` row citing the report and its date; a critical or high finding on personal data or a framework control is a gap and a row in `Risks` |
| `ip-legal` | An infringement claim received is logged in `Risks` and routed to counsel; the substance is its own |
| `data-room-ops` | It builds the room for an auditor or an examiner and answers diligence questionnaires. This skill hands it the evidence list per control and the gaps |
| `funding-round-ops`, `ma-ops`, `partnership-ops` | The first two read `Obligations` and `Risks` for disclosures and diligence; a partner deal runs through Check before signature |
| Founder-OS `risk-strategy` | It owns the strategic register. `Risks` rows at High or Critical are handed over on the same one to five scale and bands, so nothing is rescored; the detail stays here |
| Founder-OS `product-manager`, `marketing-ops` | A feature, a release or a campaign asks for Check; the conditions return as dated rows |

A value that differs from its owner's is printed, and the owner is updated first.

---

## Self-check (printed with every run)

```
mode: <mode> · entities: <list> · facts answered: <n> of <n>
obligations: <n>, met <n>, partly <n>, not met <n>, not assessed <n>, not applicable <n> (each with its reason)
met with no current evidence: <n> (each in Needs you) · next check set: all
check: obligations touched <n> · conditions <n> (each with owner and date) · verdict: <go | go with conditions | stop and ask counsel>
requests: open <n> · late <n> · deadline from the rule read on <date> · identity settled before data left: <yes | no>
incidents: open <n> · clock started <date hour> · notices drafted <n> · sent by this skill: 0
risks: open <n>, High <n>, Critical <n> · disputes and notices with counsel: <n> of <n> · handed to risk-strategy: <n>
responses drafted: <n> · stopped on the no-template list: <n> (each routed to counsel)
law watch: due <n>, read <n>, changed <n>, coming <n> · handed to the owner skill: <n>
register: <built | updated in place, plan shown> · typed numbers on the opening tab: 0
findings returned to an owner skill: <n> · texts of another skill edited: 0
```

Followed by the counts of `standards/legal-desk.md` §12 (profile, rules read and not verified, length) and `standards/safe-operation.md` R9.

## References

- `references/obligations-map.md`: facts, areas, order of work.
- `references/rows-and-evidence.md`: a row, statuses, evidence.
- `references/pre-action-check.md`: questions, stop list, verdict, check note.
- `references/record-of-processing.md`: the record, transfers abroad.
- `references/processor-agreement-checklist.md`: what a data processing agreement must cover.
- `references/data-subject-requests.md`: a person's request, intake to log.
- `references/data-breach.md`: a breach, first hour to closure.
- `references/legal-risks.md`: scale, levels, who must know, the risk note.
- `references/disputes-and-notices.md`: same-day steps; when counsel is always needed.
- `references/responses.md`: templates, categories, drafting steps.
- `references/no-template-list.md`: when a template must not be used.
- `references/law-watch.md`: what is watched, classifying and routing a change, unattended runs.
- `references/briefs.md`: change, daily, topic and incident briefs.
- `references/audit-readiness.md`: scope, controls, evidence, gaps, the readiness note.
- `references/register-workbook.md`: tabs, columns, the opening tab.
- `references/register-build-and-update.md`: the script, updating in place.
- `scripts/build_compliance_register.py`.
