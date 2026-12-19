# The playbook: the company's standard positions

**Read this before** the Playbook mode, and whenever a triage or a review meets `no position recorded`. The playbook is `standard_positions` in the legal profile (`standards/legal-desk.md` §5): **private, never in a repository**, and the owner's. This skill asks, records and reminds; it fills nothing in.

## 1. One position

| Field | Holds |
|---|---|
| **Clause** | the point, in plain words: "liability cap", "survival of confidentiality" |
| **Applies to** | the family (NDA, people, commercial) and the side: when we sell, when we buy, both |
| **Standard** | what we ask for and what our templates say |
| **Acceptable** | what we take without asking anyone |
| **Never** | what we do not sign |
| **Who may deviate** | the role that can say yes between acceptable and never, and up to what |
| **Why** | one line: the reason a newcomer needs to defend it |
| **Decided** | by whom, on which date |
| **Next check** | one year later, or sooner when the law watch reports a change |

A position can be compared with a clause: a number with its unit and base, a list, or yes or no. "Reasonable" is not a position.

## 2. The clauses to cover first

| Family | Clauses |
|---|---|
| **NDA** | mutual or one-way by default; term; survival; residuals; law and venue; who may sign one without review |
| **Commercial, when we sell** | liability cap and its base; indirect loss; indemnities we give; ownership of what we build; licence scope; payment days; renewal and notice; price changes; service credits; publicity; law and venue |
| **Commercial, when we buy** | the cap we need from a supplier; data protection and where data may be held; exit and data return; price increases; automatic renewal; audit; insurance; assignment and change of control |
| **People** | notice and probation above the legal minimum; outside activities; remote work; whether we use non-compete and non-solicitation at all; equity only under the plan; what an IP assignment excludes |
| **All** | governing law and venue; who signs up to what (read from the authority matrix of `corporate-legal`, not copied) |

## 3. Building it

1. **Start from what exists**, side by side per clause: what our templates ask; what the signed contracts in the register contain; what the reference standard says (`standards/legal-desk.md` §4). The gap between template and signature is the most useful line: "the template asks for X; the signed contracts have Y".
2. **Ask one clause at a time, three questions:** what do we ask for; what would we accept without a discussion; what would we never sign. Then: who can say yes in between.
3. **Record the answer as said.** An unanswered field is `no position recorded`. Nothing is completed from market practice or from memory.
4. **Check each position against the law, read at run time.** One the law does not allow (a notice below the minimum, a void restriction) is not saved: it goes to counsel with the article.
5. **Read it back** as one table; save it to the profile on the owner's go.

A first session covers the NDA rows and the commercial clauses the owner meets most. The rest fills in as triages and reviews ask.

## 4. Keeping it alive

| Event | What happens |
|---|---|
| A review meets `no position recorded` | the owner is asked once; the answer is saved with its date |
| A deviation is accepted | a row in `Deviations` of the contract register (`contract-register.md` §4): the profile holds positions, never a deal's terms |
| The quarterly check of the register | each position conceded more than once is shown with its count: the owner keeps it, or moves the standard to where the company really signs |
| The law watch of `compliance-ops` reports a change that touches a position | its `next check` becomes today |
| A template changes | the position it reflects is compared and one of the two is corrected |
| `Next check` is reached | the position is read back to the owner: still true? |

**A standard nobody holds is not a standard**: a position conceded every time is reported as such, with the contracts.

## 5. What it never holds

A counterparty's terms, a price list, pay, a person's data, a password or a bank detail; nor the signatory limits, which are the authority matrix of `corporate-legal`.

## 6. What the mode delivers

The updated `standard_positions`, saved on a go, and a change note of half a page: positions added, changed, conceded, still empty; what counsel must confirm; `Next`.

## Checks for this file

- [ ] Every position has standard, acceptable, never, who may deviate, who decided and when.
- [ ] Nothing filled in by this skill; empty fields read `no position recorded`.
- [ ] Each position compared with the law read at run time; conflicts sent to counsel.
- [ ] Deviations logged in the register; repeated concessions shown to the owner with their count.
- [ ] Saved in the private profile only, on a go.
