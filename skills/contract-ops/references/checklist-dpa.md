# Clause checklist: the data processing agreement

**Read this before** drafting or reviewing a data processing agreement, alone or as an annex to a customer, supplier or consultant contract. This file says when one is needed and what it must contain. **What good looks like on each point, and the position where the playbook is silent, is `compliance-ops/references/processor-agreement-checklist.md`**: both are run, in that order.

## 1. Is one needed

A question of fact, asked for every contract: **does either side process personal data on behalf of the other?**

| Answer | Then |
|---|---|
| Yes, they for us | our template, or theirs reviewed against §2 |
| Yes, we for them | usually their template: reviewed against §2 and against what our product really does |
| Each decides its own purposes | no processing agreement; a clause on who is responsible for what, and counsel on whether more is required |
| No personal data | `not needed`, with the reason, and `Data` = `no` in the register |

`Yes` with no agreement is `RED` in a review and a gap in the Counterparty status.

## 2. The points

What the law requires of each point, the time allowed to report a breach and the mechanisms for transfers abroad are **read at run time** for the jurisdictions of both sides and of the people concerned (`standards/legal-sources.md`), cited with article and date.

| Point | Must cover |
|---|---|
| **Roles** | who decides the purposes (controller) and who processes for them (processor), per flow, matching what really happens |
| **Description** | subject, duration, nature and purpose; the kinds of data and of people |
| **Instructions** | processing only on documented instructions; no use of the data for the processor's own ends |
| **People** | staff bound to secrecy |
| **Security** | the measures, in an annex, true today (asked of `security-audit-ops`) |
| **Subprocessors** | the list; notice of a change; the right to object; the same duties passed down |
| **Help** | with requests from the people concerned, with assessments, with incidents |
| **Breach** | notice without delay, inside the time the law sets, and what the notice contains |
| **Transfers abroad** | where the data goes and under which mechanism |
| **End** | return or deletion, back-ups included, and proof |
| **Audit** | information and inspection, on reasonable notice |
| **Liability** | how it sits with the cap of the main contract: stated, never silent |

Each point is `present`, `absent` or `unusual`, then classified with the checklist of `compliance-ops`.

## 3. When the processing involves AI

Added to §2 whenever a model touches the data, on either side. Own use by the processor is judged with the checklist of `compliance-ops`; the commercial clauses are `checklist-ai-clauses.md`.

| Point | Must also cover |
|---|---|
| **Training and fine-tuning** | whether the data may train or tune any model: no, or only on the controller's documented instruction; what happens at the end to a model tuned on it |
| **Prompts and outputs** | whether they are logged, where and for how long; inside the description, the deletion and the breach points |
| **Human review by the provider** | whether its staff read inputs or outputs, for what, from where, and how it is switched off |
| **Model providers** | each one behind the service is a subprocessor: on the list, with its country and transfer mechanism |
| **Automated decisions** | whether a decision about a person is taken with no human; who tells the person and hears an objection: what the law asks is read at run time |

## 4. It must stay true

The annexes describe facts that change. After signature:

- Subprocessors, countries and security commitments are `Terms` rows of type `posture`: a product or supplier change that would break one is seen first (`signed-terms.md` §2).
- Every promise we make as a processor (a notice period, an audit right, a deletion period, a location) is a `Terms` row of type `obligation`: `compliance-ops` reads it into `Obligations` with an owner who can keep it. A promise nobody can keep is `RED` before signature.
- The `Contracts` row carries `Data` = `yes`, so the record of processing of `compliance-ops` finds the agreement behind each processor.

## Checks for this file

- [ ] The question of §1 answered for the contract, with the reason when `not needed`.
- [ ] Every row of §2 present, absent or unusual; legal requirements cited with article and date, or `not verified`.
- [ ] The checklist of `compliance-ops` run on top; the rows of §3 where a model touches the data.
- [ ] Postures and promises entered in `Terms`; `Data` = `yes` on the contract row.
