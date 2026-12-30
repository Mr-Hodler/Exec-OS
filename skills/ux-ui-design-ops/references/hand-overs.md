# Hand-overs: what passes to each neighbour, and what comes back

**Read this before** asking `product-demo` for a prototype, calling `app-quality-ops` as the measurer, handing anything to Founder-OS `brand-system`, or sending a proposal to whoever owns the design system. Who owns what is in `boundaries.md` §1. A hand-over is a list of files, never a retelling, and what comes back is recorded before work goes on.

## 1. To whoever builds

The screen specs and `acceptance.md` (`deliverables.md` §1). A spec is buildable as written: what it leaves to guess is a defect of the spec.

## 2. `product-demo`: a decision that must be tried

`prototype-hand-over.md`: when a clickable prototype is asked, what is handed over, and the choice that comes back into the decisions register at once.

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
| Craft checks | the dangerous actions marked disposable (`danger_actions.py`), the forms (`forms_check.py`), the overlays (`overlay_focus.py`), the motions (`motion_check.py`), the tables and their list-and-detail pairs (`table_numbers.py`) |

**What comes back.** Defects, each with the way to redo it, on its own severity scale (`review.md` §4), and the rounds recorded by `round_close.py` (`fix-loop.md` §5). This skill fixes them and restates no measure. A line it prints as `DECIDE` is the owner's.

**Green is not proof.** A craft check measures part of its rule (`app-quality-ops/references/craft-checks.md`); what it cannot see is written where the rule is (`dangerous-actions.md` §5, `fields.md` §3, `forms.md` §6, `overlays-and-icons.md` §5, `motion-and-speed.md` §5, `tables-and-charts.md` §6) and is tried by hand. Charts, icons and native screens have no measured check.

## 4. Founder-OS `brand-system`, and whoever owns the design system

| When | Handed over | Comes back |
|---|---|---|
| **No design system**, written or in the code | the five lines; the direction the owner approved on one screen (`direction-and-passes.md` §3); the roles a software product needs (`design-system-rules.md` §4) | the palette, the typeface, the measured tokens |
| **A site, a landing page, a social format or a document is to be designed** | the request: its look is theirs (`platforms-and-limits.md` §1) | for a site or a landing page: the tokens, the composition, the image direction, and the built page to check |
| **A built site or landing page was checked** (`site-check.md`) | every finding on the look, as a proposal with its image and its measure; the list of what was fixed here in words and in use | which proposals were accepted, and the changed tokens |
| **A default looks better than a decided value, or the owner corrected by hand** | the proposal row, in the form the home of the system accepts: a note for a design tool, a token change request for code, a new wording for a document (`system-proposals.md` §3) | accepted, declined or deferred, recorded in the register |

The tokens are applied and never changed here. Until they come back, every value on a screen is provisional and said so. Where the system belongs to a designer or to the developers, the last row goes to them, not to `brand-system`.

## 5. Founder-OS `interviews-testing-ops`

The tasks to try with three to five outside people: the task in one sentence, the starting screen, what to observe, what counts as success (`fix-loop.md` §7). The results come back as problems.

## 6. A neighbour that is missing

A skill that is not installed is named as missing (`boundaries.md` §1). The files are prepared all the same, so the hand-over can happen later; nothing is invented in its place, and no measure or choice is pretended.

## Checks for this file

- [ ] Each hand-over is a list of files that exist, named by what they are.
- [ ] A prototype asked as `prototype-hand-over.md` says; its choice in the register first.
- [ ] The measurer received criteria, context rules, fixtures with worst-case data, the dangerous actions and the lists for its craft checks; its defects and rounds never typed again.
- [ ] What a craft check cannot see tried by hand.
- [ ] To `brand-system`: the five lines where no system exists; a built site's look findings as proposals; its tokens applied unchanged.
- [ ] Each proposal sent to who owns the system, in the form its home accepts; the answer recorded.
