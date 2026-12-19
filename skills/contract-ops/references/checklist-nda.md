# Clause checklist: the NDA family

**Read this before** drafting an NDA (Draft mode) or screening one from outside (Triage mode). It says what the document must cover; what the law requires is read at run time (`standards/legal-desk.md` §3).

## 1. Which NDA

| Form | When | Who is bound |
|---|---|---|
| **Mutual** | both sides will show something | both, in the same words |
| **One-way, we disclose** | we show and receive nothing confidential: a candidate, a supplier quoting, a tester | the other side |
| **One-way, we receive** | their form, their secrets | us: screen it hardest |
| **Between companies** | the other side is an entity | adds affiliates, representatives, the signatory's authority |
| **With a person** | the other side is an individual | the person's identity and address; no affiliates |

**The title must match the obligations.** A document called mutual whose duties bind one side only is one-way and is treated as one-way. Check this first, on our own template too.

## 2. The points

Every row is checked in a draft and in a triage. The last column makes an incoming NDA `RED` whatever the playbook says.

| Point | A sound NDA says | Does not belong, or `RED` |
|---|---|---|
| **Parties and purpose** | the exact entities or person; one stated purpose | a purpose so wide that any use fits |
| **Definition** | non-public information disclosed for the purpose, marked or plainly confidential by nature; a workable way to confirm what was said orally | "all information of any kind"; catching public or independently developed information |
| **Use and care** | use for the purpose only; the care we give our own secrets, at least reasonable care; no reverse engineering where that matters | duties nobody can meet: a log of every access |
| **Who may see it** | employees, contractors and advisers who need it and are bound alike; affiliates where needed | naming every individual in advance |
| **Exceptions** | all five: public, now or later, through no fault of the receiver; already known to the receiver; developed independently; received lawfully from a third party; disclosure required by law or a court, with notice where allowed | independent development or compelled disclosure missing |
| **Term and survival** | a term for the talks and a period the duty survives, both inside the playbook; trade secrets protected while they stay secret | perpetual for everything, with no trade secret reason |
| **Return and destruction** | on request or at the end; written confirmation; a copy kept where law, compliance or back-ups require it | a sworn statement; no retention exception |
| **Ownership** | nothing is transferred or licensed | **any assignment or licence of IP, including a clause giving the other side the feedback or ideas we share** |
| **Remedies** | breach may justify a court order; the same for both sides in a mutual form | a penalty or fixed damages; one-sided remedies |
| **Residuals** | none | a right to use what stays in people's memory, unless narrow: unaided memory, no trade secrets, no licence |
| **Restrictions** | none | **non-solicitation, non-compete, exclusivity, standstill** (a standstill only in a company sale, with counsel), audit rights |
| **No obligation** | no duty to conclude a deal; no warranty on what is shown | a duty to negotiate only with them |
| **Law and venue** | inside the playbook; law and venue in the same place | a distant venue with compulsory arbitration |
| **Boilerplate** | assignment only with consent; changes in writing; whole agreement; a form of signature the law accepts | terms that are not about confidentiality |

## 3. What the definition must name

A generic definition loses what matters most to a technical company. Read `Secrets` in `ip-register.xlsx` (`ip-legal`) and name its categories: source code, architecture and security design, data sets, models and their weights, prompts and evaluation methods, pricing, customer lists, the road map. The secrets themselves are never written into the NDA.

## 4. What an NDA cannot do

| Need | Document |
|---|---|
| The other side will create something for us | IP assignment (`people-protections.md`) or a services agreement (`checklist-commercial.md`) |
| Personal data will be shared | data processing agreement (`checklist-dpa.md`) |
| Exclusive talks | a separate exclusivity letter, with counsel |
| A candidate or an employee | the confidentiality clause of the contract; an NDA only before it |

## 5. Before it leaves

- **Our own template is screened once against §2**; gaps are fixed in the template, not in each copy.
- **Template party names and our company description are replaced**: the scan runs with `--names`.

## Checks for this file

- [ ] The form matches who discloses; a "mutual" title checked against the duties.
- [ ] Every row of §2 checked; all five exceptions present.
- [ ] No IP assignment, feedback grant, non-solicitation, non-compete, exclusivity or standstill.
- [ ] Term and survival inside the playbook, or `no position recorded`.
- [ ] The definition names the categories of `Secrets`.
