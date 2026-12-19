# The processor agreement checklist

**Read this before** `contract-ops` drafts or reviews a data processing agreement, and before this skill records one as evidence.

What the law requires in such an agreement, and the time it allows to report a breach, are read at run time. This file says what to cover and what good looks like.

## 1. How it is used

Used by `contract-ops` on top of its own table (`contract-ops/references/checklist-dpa.md` §2), in both directions: a supplier's agreement where we are the controller, a customer's where we are the processor. Each point is classified `GREEN`, `YELLOW` or `RED` (`standards/legal-desk.md` §7).

## 2. What good looks like

- **Description**: an annex a stranger could read: subject, duration, purpose, kinds of data, categories of people. "As needed to provide the services" is not a description.
- **Instructions**: processing only on documented instructions; the processor says so when a law forces it to do otherwise.
- **Own use**: none. Analytics, product improvement or model training on our data make the processor a controller: `RED` unless the playbook allows it.
- **Security**: the measures written out in an annex and true today, with a duty to keep them at that level.
- **Sub-processors**: a list; notice before a change, with a right to object; the same duties passed down in writing; the processor answerable for them.
- **Help**: with people's requests, impact assessments, breaches and an authority's questions, and whether it is charged.
- **Breach notice**: a stated period from when the processor becomes aware, short enough to leave us time for our own deadline (read at run time); what the notice contains.
- **End**: return or deletion at our choice, a stated period, back-ups included, confirmation in writing.
- **Audit**: information and reports as a rule, inspection where there is cause.
- **Locations and transfers**: where the data is processed, and the mechanism per country outside (`record-of-processing.md` §2).
- **Fit with the main contract**: whether the liability cap covers data breaches is stated, not left silent; term, precedence, law and insurance agree.

## 3. Default position where the playbook is silent

| Found | Why it matters | Position |
|---|---|---|
| general permission for sub-processors, no notice | the chain is out of our control | notice and a right to object |
| a breach notice period that eats our own deadline | we notify late | a period that fits the rule read |
| audit only through the processor's own reports | nothing can be verified after an incident | reports, plus inspection on cause |
| no deletion period | data kept without end | a stated period and a confirmation |
| locations not listed | transfers we do not know of | a list, changed only with notice |
| transfer clauses in a superseded version | the mechanism may not hold | the current official version |
| liability for data excluded or silent | the largest exposure is uncovered | stated, inside the playbook's limit |

## 4. When we are the processor

Every promise in the customer's agreement (a notice period, an audit right, a deletion period, a location) becomes a row in `Obligations` with the clause as its rule and an owner who can keep it. A promise nobody can keep is `RED` before signature.

## Checks for this file

- [ ] The direction fixed first: we are the controller, or the processor.
- [ ] Every point present, absent or unusual, and classified.
- [ ] Each promise we make as a processor written as an obligation with an owner.
- [ ] No period written from memory.
