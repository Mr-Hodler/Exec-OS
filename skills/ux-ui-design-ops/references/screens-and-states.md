# Screens and states

**Read this before** the Screen mode, and before a screen is changed in Redesign or Fix loop. A screen spec is one page a developer or an agent can build from, with nothing left to guess. The rules of composition are in `screen-composition.md`.

## 1. The spec, one file per screen

```
# Screen: <name>

- Route: <as in the route map, or "new">
- Roles: <who opens it>
- Question it answers: <one>
- Main action: <one>
- Leads: <the one element that must win>
- Flows: <the flow files it serves>

## Blocks              order on desktop and on the phone, with the reason where it differs
## Components          the existing ones used; a new one with why the existing do not do
## States              the table of section 2
## Controls            the states of section 3, per control
## Roles and actions   the table of section 4
## Text                the real words, in every language where a line can break; per field, its choice for long values
## Keyboard and motion title, focus order, where focus lands, names for screen readers, each motion with its purpose, reduced motion
## Acceptance          numbered criteria, for whoever builds and for app-quality-ops
```

**One question, one main action, the rest on demand.** A movement says what it explains; one that explains nothing comes out, unless the approved design has it. A screen with no drawing is built from existing components and declared so (`divergences.md` §3).

**The craft file of each thing the screen holds is read first** (`routing.md`).

## 2. States of the screen

Every row is filled, or says `not applicable` with the reason: that is how a state left out on purpose differs from one forgotten.

| State | What it must settle |
|---|---|
| Initial, full | the normal case, with real data |
| Loading | what is shown at once, and what never jumps when the rest arrives |
| Empty, never used | what the screen is for and the first action |
| Empty, cleared by the person | that the work is done, or the items were removed: no first-use pitch |
| No result | that the search or filter found nothing, and the way out |
| Partial | some data or some setup missing: what is shown, nothing false asserted |
| One item; very many items | both ends of the count |
| Long text | long names, full dates, large numbers, the longest language |
| Error | what happened, whether the work is safe, what to do |
| No network | what still works and what is kept |
| No permission; read only | what the role sees and why |
| Disabled | the reason, in sight |
| Saving; saved | in progress and confirmed look different |
| Conflict | another person changed the same item |
| Success | how the person knows it is done, and the next step |

Each state the application can show is declared as a fixture in the kit config (`fixtures`), so the measurer opens every one (`app-quality-ops/references/coverage-and-states.md`).

**Three values, never two.** Yes, no and unknown are three states. Zero, empty and missing are three too. Each field shows them apart. Check: every field seen in each case.

## 3. States of each control

Rest, pointer, focus, pressed, disabled with its reason, in progress, done. A control with no visible focus or no in-progress state is a row left empty, and the spec is not finished.

## 4. Roles and actions

```
| Action  | State     | <role> | <role>  |
| Publish | draft     | can    | cannot  |
| Delete  | draft     | can    | hidden  |
| Share   | published | can    | can     |
```

- `can`: the action is shown and enabled.
- `cannot`: the role sees, in place of the control, a line on who can do it.
- `hidden`: nothing is shown.
- States and the actions each allows come from `objects` in the project file; roles from its `roles`. A state or an action that is not there is added there first.

`scripts/actions_diff.py` reads this table and compares it with what the application shows, per role, state and width (`deliverables.md` §4).

## 5. Data that tells the truth about the screen

A spec, a prototype and a test copy use data that is rich and invented: the cases of `worst-case-data.md` and `data-edges.md`. Tidy sample data hides the defects. No real person's data and nothing from another product (`standards/safe-operation.md` R8).

## 6. Acceptance

Numbered criteria, each one checkable by a person or by the measurer: the main action reachable in so many steps, every state present, every role's row true, nothing cut at the declared widths, the thresholds of `accessibility-and-speed.md`. They are collected in `acceptance.md` (`deliverables.md` §1) for `app-quality-ops`.

## Checks for this file

- [ ] One question and one main action named; blocks ordered for desktop and phone.
- [ ] Every state filled or `not applicable` with its reason; each declared as a fixture.
- [ ] Every control with its seven states, disabled always with its reason; roles and actions complete, in the words of the project file.
- [ ] Real words in every language, no filler; data rich and invented; acceptance criteria numbered and handed to `app-quality-ops`.
