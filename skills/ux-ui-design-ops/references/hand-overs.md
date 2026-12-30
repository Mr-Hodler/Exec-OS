# Hand-overs: what passes to each neighbour, and what comes back

**Read this before** asking `product-demo` for a prototype, calling `app-quality-ops` as the measurer, or handing a direction to Founder-OS `brand-system`. Who owns what is in `boundaries.md` §1. A hand-over is a list of files, never a retelling, and what comes back is recorded before work goes on.

## 1. To whoever builds

The screen specs and `acceptance.md` (`deliverables.md` §1). A spec is buildable as written: what it leaves to guess is a defect of the spec.

## 2. `product-demo`: a decision that must be tried

**When.** A question to the owner (`decisions-and-owner.md` §3) that two images cannot settle, because the difference is in how it behaves: the steps, their order, what is kept. It is asked in its **Prototype** mode, with the two options as its variants. Which product to build is its Direction mode, and is not a question of this skill.

| Handed over | It answers, in its intake |
|---|---|
| **The flow file** | the path and its branches, which become the walkthroughs (`flow-file.md`) |
| **The screen specs** of every screen on the path | the screens, their states and the real words |
| **The two options** | what differs between them and what is identical |
| **The question to decide** | who decides, and what: one question, its consequence, this skill's recommendation |
| **The decisions both options assume**, by their numbers | the decision taken elsewhere |
| **The worst-case fixtures** (`worst-case-data.md` §3) | data that shows the screen as it will be |

**What comes back.** The choice, and the facts it was taken on: its counted user actions, screens and things typed. **It goes into the decisions register at once**, with its number, date, reason and the option set aside (`decisions-and-owner.md` §4). The flow file and the specs follow in the same piece of work.

- A prototype is a simulation and says so. It shows a preference between two ways; it does not prove that people can use either (`fix-loop.md` §7).
- `product-demo` builds the page and decides nothing about the product. This skill builds no demo page.

## 3. `app-quality-ops`: the measurer

Everything is written where the measurer reads it, the kit config and `acceptance.md`, never in a second copy (`project-file.md` §1).

| Handed over | What it is |
|---|---|
| **Acceptance criteria** | numbered, each checkable (`screens-and-states.md` §6) |
| **Context rules** | where each token may and may not be used (`design-system-rules.md` §3) |
| **Fixtures** | every state of every screen, and the worst-case records (`worst-case-data.md` §3) |
| **The dangerous actions to try** | each with its rung, the roles that may, what the screen must say before and after (`dangerous-actions.md` §5) |
| **State pairs and glossary terms** | what must read apart; the names to enforce |

| Its mode | Receives |
|---|---|
| Coverage & states, Visual checks, Design system, Visual review | fixtures, context rules, state pairs: a round on the interface |
| Business rules, Resilience (break-it) | the dangerous actions, the forms: permissions, a double submit, the network cut |
| Accessibility, Devices & offline | the keyboard-only walks, the phone widths |
| Texts & languages, Performance | the glossary and the longest language; the screens that feel slow |

**What comes back.** Defects, each with the way to redo it, on its own severity scale (`review.md` §4), and the rounds recorded by `round_close.py` (`fix-loop.md` §5). This skill fixes them and restates no measure. A line it prints as `DECIDE` is the owner's.

## 4. Founder-OS `brand-system`, Identity mode: where no design system exists

| Handed over | Comes back |
|---|---|
| the five lines; the direction the owner approved on one screen (`direction-and-passes.md` §3); the roles a software product needs (`design-system-rules.md` §4) | the palette, the typeface, the measured tokens |

The tokens are applied and never changed here. Until they come back, every value on a screen is provisional and said so.

## 5. Founder-OS `interviews-testing-ops`

The tasks to try with three to five outside people: the task in one sentence, the starting screen, what to observe, what counts as success (`fix-loop.md` §7). The results come back as problems.

## 6. A neighbour that is missing

A skill that is not installed is named as missing (`boundaries.md` §1). The files are prepared all the same, so the hand-over can happen later; nothing is invented in its place, and no measure or choice is pretended.

## Checks for this file

- [ ] Each hand-over is a list of files that exist, named by what they are.
- [ ] A prototype was asked only for a decision two images could not settle, with both options and one question.
- [ ] The choice that came back is in the decisions register, numbered, before anything else used it.
- [ ] The measurer received criteria, context rules, fixtures with worst-case data, and the dangerous actions.
- [ ] Defects and rounds read from the measurer, never typed again.
- [ ] The five lines went to `brand-system` (Identity mode); its tokens applied unchanged.
