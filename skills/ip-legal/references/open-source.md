# Open source: the licence for our code, and the dependency audit

**Read this before** the Licence and Dependencies modes.

**The licence text decides.** Every statement about a licence is read in the text itself: the file shipped in the package at the version we use, or the steward's own page. The identifier comes from the SPDX licence list; whether a licence counts as open source, from the list of the Open Source Initiative.

## 1. Licence families

| Family | Lets others | Asks of them |
|---|---|---|
| `permissive` | use, change and sell, inside closed products | keep the notice; some add a patent grant |
| `weak copyleft` | the same, linked into closed products | publish changes to the component itself |
| `strong copyleft` | use and change | publish the whole work that contains it, under the same licence, when distributed |
| `network copyleft` | use and change | the same, also when only offered over a network |
| `source available` | read and use within limits | **not open source**: say so wherever it is named |
| `proprietary` | what the contract says | what the contract says |
| `none found` | nothing: no licence means no permission | ask the author, replace, or remove |

## 2. The licence for our own code

**The choice is a product decision, owned by Founder-OS `product-design`.** This mode lays out the consequences.

| Question | Points towards |
|---|---|
| Do we want the widest adoption, inside others' closed products too? | `permissive`, with a patent grant where patents matter |
| Must whoever improves it give the improvement back? | `weak copyleft` or `strong copyleft` |
| Could a larger company offer our code as its own hosted service? | `network copyleft`, or `source available` at the cost of the open source name |
| Do we sell exceptions to the public licence? | copyleft in public plus a commercial licence: only if we own every line |

Decided at the same time:

- **What we include limits what we may choose**: our licence must be compatible with every component shipped inside the work. Run §3 first.
- **Outside contributions.** Without an agreement or sign-off from each contributor we do not own their lines and cannot change the licence later. Each is a row of `Chain of title`.
- **The name is not licensed with the code**: a trade mark policy says who may use it.
- **Publishing cannot be undone.** No unfiled invention and no row of `Secrets` is in the release.
- **A model or a dataset** is licensed separately: `ai-layer.md`.

**The decision note** (`ip-licence-decision.docx`, two pages): the decision asked; the options with what each gives and costs in adoption, revenue and control; what our dependencies allow; the recommendation; how to apply it; `Next`; **What counsel must confirm**. Making the repository public is the user's act.

## 3. The dependency audit

**What is read**, in the repository the user names, read only: manifests and lock files of every package manager, a bill of materials where one exists, container base images, code copied into the tree, and what is not code: fonts, icons, images, datasets, models. **Dependencies of dependencies count**: the lock file is the list.

One row of `Open source` per component and version:

- `Licence`: the identifier declared in the package at that version. Two offered: both, and the one we take.
- `Family`: from §1.
- `How used`: `build only`, `internal`, `served over a network`, `shipped to users`.
- `Modified`, `Direct`: did we change it; did we choose it.
- `Compatible` with our own licence and our distribution: `yes`, `no`, `check`.
- `Risk`: `none`, `watch`, `fix`.
- `Read on`: the date the licence text was read.

**`fix`**, always:

- `strong copyleft` shipped inside a closed product; `network copyleft` in a service offered to users;
- `none found`;
- a limit on commercial use or on a field of use that we breach;
- a licence that changes in the next version we plan to take;
- a component offered under copyleft or a paid licence, where we have neither complied nor paid.

**`watch`**: an obligation we meet today and must keep meeting.

**Routes for a `fix`**, one in `Action`: replace; isolate so the obligation does not reach our code (counsel confirms); comply by publishing what is asked; buy the commercial licence (`contract-ops`); remove.

**The notices file.** `THIRD-PARTY-NOTICES` is generated from the audit, each text taken from the package, and ships with every release.

**When.** Before each release, before a round or a sale, and on the user's schedule. The run prints: components, licence read in the package `n of n`, `fix`, `none found`, changes since the last run.

A `fix` on a product in the market is a row of `Risks` (`compliance-ops`) and a line in **Needs you**.

## Checks for this file

- [ ] Every licence read in the package at the version used, dated; none from a summary.
- [ ] Transitive dependencies and non-code assets included.
- [ ] Every row has a family, a use, a risk; every `fix` one action, an owner, a date.
- [ ] Our own licence checked against what we ship inside it; outside contributors in `Chain of title`.
- [ ] `source available` never called open source; the licensing decision recorded as `product-design`'s.
