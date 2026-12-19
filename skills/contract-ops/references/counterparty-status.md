# Counterparty status: everything we have with one party

**Read this before** the Counterparty status mode: before a renewal, a new order, a dispute or a review of their new draft.

## 1. Who exactly

1. **Legal name and trade name** often differ, and a group has several entities. Resolve the name against `Counterparty` in the register and, where it matters, the official register of their country (`standards/legal-sources.md`).
2. **One entity or the whole group?** Ask when it is not clear. A contract signed with a sister company does not cover the entity we are dealing with: that is the first gap to look for.
3. For a person, the status covers every contract with that person, and stays **restricted**.

## 2. Where it is read

In this order, and only what the user or the profile names (`standards/safe-operation.md` R4):

| Source | Gives |
|---|---|
| the register, `Contracts`, `Terms`, `Defects` | what is signed, its dates, its terms, its defects |
| the counterparty's folder | drafts, documents out for signature, signed copies not yet registered (they are registered now) |
| the partner folder of `partnership-ops`, where they are a partner | the terms sheet, the stage, the conflicts list |
| a thread, a tracker or a customer record the user names | what is being negotiated; what is actually being delivered |

A mailbox or a chat is never searched at large. **The status says which sources were read and which were not.**

## 3. Per agreement

| Field | Content |
|---|---|
| Type and entities | which document, between which entities |
| Status | `in force`, `out for signature`, `in negotiation`, `expired`, `terminated` |
| Dates | signed, start, end, renewal, `Notice by` |
| Key terms | the `Terms` rows: price or discount, exclusivity, cap, law and venue, how notice is given |
| Amendments | each, in order, with what it changed |
| Filed | a link on the document's name |
| Still binding after the end | confidentiality, restrictions, indemnities that survive, with their last day |

## 4. What is missing

The facts of the relationship are asked from the user or read from the sources, then set against what is signed:

| Fact | Needs | Gap when |
|---|---|---|
| Confidential information goes either way | an NDA, or a confidentiality clause in the main contract | it was shared before any was signed, or the NDA has expired while talks go on |
| They deliver a service or goods to us, or we to them | a main agreement in force | **services run with no agreement**, on an expired one, or on an order under a framework that has ended |
| Personal data is processed by one for the other | a data processing agreement | **data is shared with no data processing agreement**, or the agreement names subprocessors or countries that are no longer true |
| They create something for us | an IP assignment or a contract with one | work delivered with no assignment (`people-protections.md`) |
| We use their software, content or brand, or they use ours | a licence covering the actual use | use beyond the field, the territory or the term |
| We depend on their availability | service levels | a critical supplier with none |
| They sell or refer for us | a reseller or referral agreement | commissions paid on an email |
| The contract asks for insurance | a current certificate | none on file, or out of date |

Each row reads `signed`, `in force`, `expiring`, `expired`, `missing` or `not needed`. `Not needed` carries its reason in three words.

## 5. Where a gap goes

| Gap | Goes to |
|---|---|
| any | a row in `Defects` of the register, with its fix: which document, from which template (Draft mode) |
| personal data with no agreement | also `compliance-ops`, for `compliance-register.xlsx` |
| work with no assignment | also `ip-legal`, for `Chain of title` |
| a date inside its lead time | **Needs you**, and `Calendar` in `corporate-register.xlsx` if it is not there |
| a deviation from the playbook found in a signed contract | `Deviations` |

## 6. The page (one page)

1. **State**, one line: "three agreements in force, one expiring in the lead time, one gap".
2. The agreements, one table (§3, short).
3. **Gaps**, worst first, each with its fix.
4. Upcoming dates: `Notice by` first.
5. Sources read, sources not read.
6. `Next`, then the closing lines of `standards/legal-desk.md` §2.

## Checks for this file

- [ ] The entity resolved; one entity or the group stated.
- [ ] Sources read and not read both listed; no mailbox searched at large.
- [ ] Every agreement has status, dates, `Notice by` and what survives its end.
- [ ] All eight facts of §4 answered; each gap has a fix and a destination.
- [ ] Signed copies found outside the register were registered in the same run.
- [ ] One page.
