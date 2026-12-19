# The obligations map

**Read this before** the Map mode: the first run for a company, and every time one of its facts changes.

## 1. The facts come first

An obligation applies because of what the company is and does. The facts are the rows of group `Fact` on the register's `Notes` tab, each with its answer, its source and the date. They are read from the legal profile and, in a Founder-OS project, from its files; what is missing is asked as closed questions, six at most per turn.

- An unanswered fact stays empty, and every obligation that depends on it is `not assessed`.
- A fact that changes (a first consumer sale, an employee abroad, a new kind of data, a new country, an AI feature, money held for others) reopens its areas only.
- Size is recorded as figures. Whether a threshold is crossed is decided by the threshold read at run time.

## 2. From facts to areas

| Area | Switched on by | Look for |
|---|---|---|
| `Company` | entities and seats | nothing new: one row per family (meetings, filings, registers, signing authority, tax registrations) pointing to `corporate-register.xlsx`, `Calendar` |
| `Data protection` | personal data held; where it sits; countries of customers | which laws apply and in which role; a legal ground per purpose; the notice to people; the record of processing; processor agreements; transfers abroad; security; an impact assessment where risk is high; an officer or representative where required; request and breach procedures; retention |
| `Sector and licences` | sector; licences held; public money | a licence, registration or notification for the activity; conduct rules; reports to the supervisor; fit and proper persons; capital or insurance required; grant conditions |
| `Money laundering and sanctions` | money it moves; counterparties and goods abroad | whether the activity is in scope (read the definition); if so, identifying customer and beneficial owner, monitoring, reporting, records, affiliation to a supervisor. Sanctions screening for every counterparty abroad, in scope or not; export control |
| `Employment` | people; size | written terms; working time records; pay and social insurance registration; health and safety; compulsory insurance; employee data; people working from another country; representation and whistleblowing channels where size requires |
| `Consumer and marketing` | customers; how it sells; marketing channels | information before the contract; withdrawal; unfair terms; price display; renewal and cancellation; consent and opt-out for direct marketing; cookies and trackers; promotions; endorsements; comparative claims |
| `AI` | AI | the company's role per system; the system's class under the rule; forbidden uses; notice to users; human oversight; documentation; staff literacy; the date each duty starts |
| `Security frameworks` | security commitments | the framework customers name, its edition and scope; each security promise in a contract |
| `Other` | anything left | product safety, accessibility, sustainability reporting, codes the company signed |

A law can apply where the customer is, not only where the company sits: each country of customers and users is a jurisdiction to read (`standards/legal-sources.md`).

## 3. Order of work

1. Answer the facts.
2. List the areas switched on.
3. Per area and jurisdiction, read the law and write the rows (`rows-and-evidence.md`): those with a sanction, a deadline or a licence first.
4. Attach evidence, then set the status.
5. Write dated recurring duties to the corporate `Calendar`.
6. Hand gaps in a text or a control to their owner skill.

A first run that cannot read everything says so: an unread area is a row marked `not assessed`, never left out.

## Checks for this file

- [ ] Every fact answered with source and date, or empty with its obligations `not assessed`.
- [ ] Every area switched on by a fact has rows; an unread area is `not assessed`, not missing.
- [ ] Each country of customers and users read as a jurisdiction.
- [ ] Area `Company` holds pointers only.
- [ ] Nothing about what a law requires written from memory.
