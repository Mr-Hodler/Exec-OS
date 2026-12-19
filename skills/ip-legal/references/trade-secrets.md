# Trade secrets: the register and the protocol

**Read this before** the Secrets mode.

## 1. What the law protects

Know-how is protected as a secret only while the company treats it as one. What exactly qualifies (commonly: it is not generally known, it has value because of that, and its holder took reasonable steps to keep it so) is read in the law of each jurisdiction at run time (`standards/legal-sources.md`) and cited. **The steps are the part the company controls**, and they are what this mode builds. A secret with no steps behind it is listed as `gaps`, whatever its value.

What can be reverse engineered from what we ship belongs in `patents.md`.

## 2. The register (`Secrets`)

One row per secret. **A name and a place, never the thing itself.**

| Column | Holds | Never holds |
|---|---|---|
| `Secret` | a name the team recognises | the formula, the parameters, the list |
| `Category` | `source code`, `algorithm`, `data`, `process`, `commercial`, `model`, `other` | |
| `Owner` | the role answerable for it | |
| `Kept in` | the system or the room, by its name | a path, a link, a credential |
| `Access` | the roles that may know | a list of people with personal details |
| `Measures` | which of §3 are in place | |
| `Last review`, `Next review` | dates | |
| `Status` | `protected`, `gaps`, `exposed` | |

`exposed` means the secret has, or may have, left: it is a line in **Needs you** the day it is written, and §4 starts.

## 3. The protocol (`ip-secrets-protocol.docx`, two pages)

Written for the people who must follow it, in plain words. One short section each:

| Section | What it settles |
|---|---|
| **What is secret** | the categories, with the register as the list. Marked as confidential where it is stored |
| **Who may know** | by role and by need. Access is given by the owner, recorded, and removed when the need ends |
| **Where it lives** | the systems allowed; no copy on a personal device or account; who administers access. The technical evidence is read from `security-audit-ops`, never re-tested here |
| **Before telling an outsider** | a signed confidentiality agreement that names the category of secret, from `contract-ops`; only what the outsider needs; a record of what was shown, to whom, when |
| **People joining** | confidentiality and assignment clauses signed before access (`contract-ops`); a short briefing on this protocol |
| **People leaving** | access removed the same day; material returned or deleted and confirmed in writing; the continuing duty recalled in the exit letter. A leaver who created a secret is checked in `Chain of title` |
| **Suppliers and customers** | what a supplier with access signs; where a customer may see source code, under which terms or escrow |
| **Before anything goes public** | a check by the secret's owner of papers, talks, job adverts, pitch material, public repositories and releases (`open-source.md`) |
| **Outside tools** | what may be typed or pasted into a tool run by someone else, an AI assistant included: nothing from the register unless the contract with that tool forbids reuse and the owner agreed |
| **Review** | each secret reviewed on its date: is it still secret, still valuable, still limited to the right roles |

The protocol states duties the company chooses. Where it touches employment law (monitoring, what a leaver may take with them as general skill, limits on restraint after the job), the rule is read at the source and the wording is counsel's.

## 4. When a secret may have left

1. Tell the owner and the user at once; write `exposed` and the date.
2. Preserve what shows what happened: logs, messages, the agreement the person signed. Nothing is deleted, nothing is confronted by this skill.
3. Counsel, the same day: the measures available and their deadlines are read at the source.
4. A row in `Risks` of the compliance register (`compliance-ops`); where personal data was involved, its incident path runs too.
5. Afterwards: what failed, and the row of the protocol that changes.

## 5. Over time

- `Next review` is a date in the register; past it, `Timing` reads `overdue` and **Needs you** shows it.
- Every leaver reported by `contract-ops` or `functional-hr-ops` triggers the leaving section for the secrets that role could reach.
- A decision in `patents.md` to keep an invention secret opens a row here in the same run.
- Before a round or a sale, a buyer asks how secrets are kept: the protocol and the counts of the register are the answer; the register's rows are not shared.

## Checks for this file

- [ ] The legal test read per jurisdiction, with article and date.
- [ ] Every row names a secret, an owner and a place; no content, path, link or credential anywhere in the workbook.
- [ ] Each secret has its measures listed and a `Next review` date.
- [ ] The protocol is two pages on the export and covers the ten sections.
- [ ] `exposed` reached **Needs you**, counsel and `Risks` the same day.
- [ ] Leavers and secrecy decisions from other modes entered in the same run.
