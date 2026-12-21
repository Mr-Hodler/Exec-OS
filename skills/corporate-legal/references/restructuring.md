# Restructuring in phases

**Read this before** the Restructuring mode: moving a group from the structure it has to the one agreed, or building a group from nothing, step by step.

## 1. Scope

Changes inside the group, the same owners before and after. A third party buying or selling is `ma-ops`; new money, `funding-round-ops`. This file plans and tracks: counsel and the tax adviser decide how each step is done.

## 2. From the structure as it is to the target

1. **As it is:** `Entities` read against the official register today; share registers and cap tables reconciled (`registers.md` §1).
2. **The target:** the structure agreed (`group-proposal.md`), each entity with its purpose.
3. **The difference**, as steps: one legal act on one entity each.
4. **The first step verifies each existing vehicle the target reuses**: form, capital, contracts, staff, permits, insurance, disputes.

## 3. Phases

A phase is a set of steps finished and checked before the next begins. Each has **an entry and an exit condition**, facts someone can verify ("the holding is entered in the register"), held in a row of kind `phase gate`.

The usual order, to adapt: **prepare** (vehicles verified, agreement in principle, tax answers), **build** (new companies, shares contributed), **move** (business, contracts, people, names), **tidy** (close what is empty, reconcile the registers).

## 4. A step

One row of `Restructuring` per step:

| Column | Holds |
|---|---|
| `Kind` | new company; contribution of shares or of a business; sale between related parties; merger; split; conversion; move of seat; capital increase or reduction; change of purpose or name; liquidation |
| `Act` | the legal act and its form: private writing, notarised deed, approval by an authority |
| `Consent` | the resolutions at each level and every other consent: the reserved matters check (`reserved-matters.md`), lenders, landlords, licensors, an authority |
| `Filing` | what is filed with the commercial register and what is published (`company-books.md` §2); `Filed on` once done |
| `Books` | what to update: share register, beneficial owners, minutes, `Entities`, `Authority`, the cap table |
| `Moves` | what moves or is told: contracts with a change of control or assignment clause (`contract-ops`), employees, licences and permits (`compliance-ops`), IP (`ip-legal`), bank accounts and mandates, insurance (`insurance.md`) |
| `Tax question` | the question for the adviser, also a row of `Tax map`. `Ruling`: `not needed`, `to ask`, `asked`, `obtained`, `not verified` |
| `Before`, `After` | what must be true before the step starts, and once done |
| `No.`, `Depends on` | the step's number; the steps that come first |
| `Irreversible` | `yes`: cannot be undone, or only by a new transaction |
| `Owner`, `Due`, `Status` | one person or role; a date; `planned`, `in progress`, `done`, `dropped` |

`Timing` reads `ruling first` until that ruling is `obtained`.

## 5. The law, read per step

Read at run time and cited with article and date (`standards/legal-sources.md`), or `not verified`:

- the form of the act, who signs or appears;
- majority and quorum of each resolution; rights of holders who disagree;
- reports, audits or valuations required;
- creditors: notices, waiting periods, security;
- employees: what they are told or asked, and when;
- the filing, its deadline, when the step takes effect;
- **what makes the step tax neutral, on which conditions, binding for how long**, and which transfer taxes or duties it triggers.

Where one statute covers mergers, splits, conversions and transfers of assets, start there. A condition that binds afterwards (a holding period, a ruling's terms) is a row of `Calendar`.

## 6. Order

1. **The tax answer before the act.** No step starts with its tax question open. Whether a ruling is needed is asked before anything is done; if so, it is `obtained` first.
2. Consents before the act; the act before the filing; the entry in the register before our records change; third parties told when the contract or the law says.
3. **An irreversible step waits** for every step it depends on, and for a second reading by counsel.
4. Moving shares or the assets themselves triggers different taxes: the adviser's question, before the route is chosen.
5. A phase closes when its exit condition is verified, evidence linked.

## 7. What it feeds

| To | What |
|---|---|
| `Calendar` | every `Due`, each filing deadline (kind `filing`), the end of each waiting period, a ruling's conditions (kind `tax`) |
| `Resolutions` | one row per resolution a step needs, with its consent and basis |
| The registers and the cap table | updated the day the register shows the change |
| The proposal page | its sequence |

## 8. Output

The `Restructuring` tab. On request `corporate-restructuring-plan`, **two pages**: as it is, the target, the phases and their conditions, what cannot be undone, the questions for counsel and the tax adviser.

## Checks for this file

- [ ] The official register read for every entity before the plan.
- [ ] Every phase has entry and exit conditions; every step an owner and a date.
- [ ] Forms, majorities, deadlines and tax conditions cited with article and date, or `not verified`.
- [ ] No step started with a tax question open or a consent `not verified`.
- [ ] Dates on `Calendar`, resolutions on `Resolutions`, registers updated after the entry.
