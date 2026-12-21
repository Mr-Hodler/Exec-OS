# The protections in a contract with a person

**Read this before** any contract with a person who works for the company is drafted, reviewed, signed or registered. This check is never skipped.

## 1. Who it applies to

Employees, consultants and freelancers, interns, advisers. Founders, for what they made before the company existed, are followed by `ip-legal` (`Chain of title`).

**A form's name says nothing about its content.** A consultant mandate commonly carries professional secrecy and neither an IP assignment nor a data protection clause: **a consultant template with no IP assignment is a finding.** Read the clauses, never the title.

## 2. The set

Each one is marked `present`, `weak` (there, but a point of "Must settle" is missing or vague) or `absent`. A house rule signed apart from the contract is `elsewhere`, and no finding: `protections-signed-apart.md` says which may be, and on what proof.

| Protection | Must settle | Absent is | Fix |
|---|---|---|---|
| **Confidentiality** | scope, naming the categories of `checklist-nda.md` §3; duration, during the contract and after; what survives the end; no copying or other use; return of materials | `RED` | annex `Confidentiality`, or the person NDA |
| **IP assignment** | past, during, after, a licence for what cannot be assigned, moral rights, what stays the person's: line by line in `checklist-ip-assignment.md` §2. "Work during the contract" alone leaves the past and the registrations open | `RED` for anyone who has created or will create | annex `IP assignment`; a stand-alone assignment where the contract cannot be amended |
| **Data protection** | **towards the person:** what we process about them, why, transfers abroad. **By the person:** personal data handled only on our instructions, kept secret and secure, returned or deleted at the end | `RED` where the person handles personal data, else `YELLOW` | annex `Data protection`; a contractor who processes personal data for us may need `checklist-dpa.md` |
| **AI and tools** | approved tools, what never goes in, AI-assisted work, training, third-party terms: `checklist-people-tools.md` §1 | `RED` where the person handles source code, personal data or a customer's information, else `YELLOW` | annex `AI and tools` |
| **Company systems and devices** | what they are for, security rules, monitoring and its notice: `checklist-people-tools.md` §2 | `YELLOW`; monitoring with no notice `RED` | annex `Systems and devices` |
| **Policies and training** | policies by reference with version and place, acknowledged; training by a date: `checklist-people-tools.md` §3 | `YELLOW` | annex `Policies acknowledged` |
| **At the end** | return, access removed, what continues: `checklist-people-tools.md` §4 | `YELLOW` | clause `Return and exit`; at the end itself, the termination document (`checklist-people.md` §3) |
| **Non-compete**, **non-solicitation** | only where the owner wants one | no finding when recorded `not used` | drafted only after §3 |

## 3. Non-compete and non-solicitation: read first, draft second

Where used, each states activity or people, place and time. Nothing is drafted from memory: the official source for the person's jurisdiction is read for whether such a clause is valid for this kind of worker; its form; its conditions; its limits in time, place and subject; whether compensation is due; when it lapses. Each answer carries its article and date, or `not verified`.

A restriction on an independent contractor is also a sign that the relationship may be employment (`checklist-people.md` §1).

## 4. What each contract is expected to carry

`required` means covered: in the contract or, where allowed, `elsewhere`.

| | Confidentiality, AI and tools, at the end | IP assignment | Data protection | Systems and devices, policies and training | Restrictions |
|---|---|---|---|---|---|
| Employment | required | required | required | required | where used |
| Consultant, freelancer | required | **required: usually absent** | **required where data is handled: usually absent** | where given an account or a device | where used and valid |
| Internship | required | required | required | required | not expected |
| Advisor | required | required for what is made for us | where data is handled | where given an account or a device | where used |

## 5. How a gap is written

One line, in the review, the cover note and the register:

`Absent: IP assignment. Work made under this contract may still belong to the person. Fix: annex "IP assignment", signed before work starts; for work already made, a stand-alone assignment listing it.`

- In a draft the annex is produced with the contract, never promised for later.
- In the register each people contract carries `Conf`, `IP`, `DP`, `AI`, `Sys`, `Pol`, `Exit`, `NC`, `NS`: `present`, `elsewhere`, `weak`, `absent`, `not used` or `n/a`. Each `weak` or `absent` is a row in `Defects`; in `IP` it is reported to `ip-legal` for `Chain of title`.
- A gap in a signed contract is a defect, repaired as `signed-terms.md` §4 says.

## Checks for this file

- [ ] Every protection read in the clauses, not the title, and marked; each `elsewhere` proven (`protections-signed-apart.md`).
- [ ] The assignment checked line by line (`checklist-ip-assignment.md`).
- [ ] Restrictions: the law read and cited, or `not used`.
- [ ] Every gap written with its consequence and the annex or clause that fixes it.
- [ ] Register columns filled; each `weak` or `absent` in `Defects`, and in `IP` reported to `ip-legal`.
