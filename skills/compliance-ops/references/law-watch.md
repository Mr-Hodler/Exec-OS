# The law watch

**Read this before** the scheduled re-read of sources, and whenever the user asks what changed in the law.

The steps of the watch are in `standards/legal-sources.md` §4 and are not repeated. This file adds what gets a row, how a change is classified, and where it goes.

## 1. What gets a row in `Sources watch`

One row per rule the company relies on:

- every `Rule` cited in `Obligations`, in a response template and in the playbook positions of `contract-ops` that rest on a law;
- lists that move: countries recognised for data transfers, the official version of standard transfer clauses, sanctions lists, the edition of a security framework;
- the guidance page of each authority that supervises the company;
- acts adopted and not yet applicable that touch a fact of the company.

Each row: the rule, the jurisdiction, the source by name, the article, the source's own "status as of" date, the date read, and `Next check`. One year by default; the date a change takes effect; a shorter period, set in the profile, for lists that move.

## 2. Classifying what was read

| `Change` | Means | Then |
|---|---|---|
| `none` | read again, same text | `Read on` and `Next check` move forward |
| `changed` | the text in force is different | what changed in one line, `Effective`, `Touches`, `Who looks`, `Found on` |
| `coming` | adopted, applicable later | the same, with the date it starts; `Next check` on that date |
| `not verified` | the source could not be read | the address to open; counsel is asked |

Commentary, a newsletter or an enforcement report explains and points; the row changes only when the official text was read. A fine reported elsewhere in the sector is noted in `What changed` as "enforcement, reported" and may raise the likelihood of a row in `Risks`.

## 3. What a change touches, and who gets it

The watch changes nothing itself beyond its own tab.

| It touches | Goes to | As |
|---|---|---|
| an obligation here | `Obligations` | `Requires` rewritten from the new text, status back to `not assessed`, `Next check` today |
| a public text of the product | Founder-OS `product-legal` | a finding: the rule, the article, the date, the text concerned |
| a playbook position or a clause in signed contracts | `contract-ops` | the same; its position's `next check` becomes today |
| company housekeeping, tax or insurance | `corporate-legal` | the same, and a `Calendar` row when it carries a date |
| a response template | the profile's library | not used until reviewed |

`Handled on` is filled when the owner has acted. Until then the row is counted on the opening tab.

**Straight to the approver and counsel** when the change touches the core activity or a licence, removes a transfer mechanism the company uses, sets a date that needs the organisation to change, or when an authority opens an inquiry into the company or its sector.

## 4. An unattended run

A scheduled watch reads the sources already in `Sources watch` that are due, drafts the change brief into the working folder, and prepares the register update as a plan (`register-build-and-update.md` §2) without writing it. It sends nothing, hands nothing over and registers no schedule (`standards/safe-operation.md` R6). The next attended run shows the plan first.

## Checks for this file

- [ ] Every rule cited anywhere on the desk has a row, with source, article, date read and `Next check`.
- [ ] Each change classified from the official text, with what it touches and who looks.
- [ ] Findings handed to the owner skill; nothing of another skill edited.
- [ ] Unattended: a draft and a plan, nothing written to the register, nothing sent.
