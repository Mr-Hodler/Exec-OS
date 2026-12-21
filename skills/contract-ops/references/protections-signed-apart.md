# Protections signed apart from the contract

**Read this before** marking a protection `absent` or `weak` in a contract with a person, and before marking one `elsewhere`. Not everything belongs in one document: a company with a security management system has its people sign the policies apart, and the contract is right to stay short. What must be in the contract is a different matter.

## 1. Two classes

| Class | Protections | Where it may live |
|---|---|---|
| **Contract matter** | confidentiality; IP assignment; non-compete and non-solicitation; what continues after the end | a clause, an annex, or a stand-alone agreement signed by the person and the company (a person NDA, an IP assignment). **Never a policy: acknowledging a policy assigns nothing and waives nothing** |
| **House rules** | data protection; AI and tools; company systems and devices; policies and training; return and access at the end | the contract, or a policy set the person signed or acknowledged in writing: the policies of a security management system, a staff handbook, an acceptable use policy, an AI policy, a privacy notice for staff |

Contract matter found in a stand-alone agreement is `present`, with that document as its own row in `Contracts`. Contract matter found only in a policy is `absent`.

## 2. When `elsewhere` is no finding

All four hold. One missing makes the protection `weak`, with the missing condition as the fix.

1. **Produced.** The signed copy or the record of acknowledgement is on file, for this person. `onboarding-ops` keeps it (`team-access-register.xlsx`, tab `Training`). "Everyone signs it at onboarding" is not a record.
2. **Versioned.** The document carries a version and a date, and the acknowledgement names them.
3. **This company.** It binds the person to the employer or client that signed the contract, not to another company of the group.
4. **Current.** The version in force is the one acknowledged, or the new one was acknowledged again where it changes what the person must do.

Then the lines of `checklist-people-tools.md` are read **in that document**: a policy set that says nothing of AI tools leaves `AI` `absent`, wherever it was signed.

## 3. What still needs a rule read

- **Monitoring.** Whether notice in a policy is enough is read at run time for the place of work (`standards/legal-sources.md`), or `not verified`.
- **A new version.** Whether it binds without a new acknowledgement is read the same way.
- **Form.** Where the law asks a written form or the person's signature for a clause, a policy acknowledged by a click does not meet it: counsel confirms.

## 4. How it is written

- Register: the cell reads `elsewhere`. The proof is not typed twice: it is the person's row in `team-access-register.xlsx`, tab `Training`. With no such register, a note on the cell names the document, its version and the date of acknowledgement.
- Review and cover note, one line: `Elsewhere: AI and tools, systems and devices. Information security policies v3, acknowledged 2027-01-10, record on file.`
- A contract that does not cite the policy set gains one line at its next amendment ("the policies acknowledged by the person, as listed in the register, apply"). It is a note, not a defect.
- A certificate held by the company proves nothing about one person: only that person's acknowledgement does.

## Checks for this file

- [ ] No contract matter marked `elsewhere`; a stand-alone agreement is `present` and has its own row.
- [ ] Each `elsewhere` passes the four conditions, with document, version and date on record.
- [ ] The lines of `checklist-people-tools.md` read in the document that carries them.
- [ ] Monitoring, a new version and form: the rule read and cited, or `not verified`.
