# Deliverables and the closing line

**Read this before** writing any file for a project, and before closing any run. The files live beside the project, are updated in place, and never become a second parallel set.

## 1. The files

Created only when the mode needs them, where the project file says (`deliverables`).

| File | Holds | Written by |
|---|---|---|
| `design-decisions.md` | numbered decisions: date, why, the alternative set aside | every mode (`decisions-and-owner.md` §4) |
| `flows/<task>.md` | one flow per file | Flow (`flow-file.md`) |
| `screens/<screen>.md` | one spec per screen | Screen (`screens-and-states.md`) |
| `structure.md` | areas by role, the names, navigation | Structure |
| `interaction-rules.md` | the product's grammar | Flow, Screen, System (`interaction-rules.md` §8) |
| `system-gaps.md` | tokens and components to propose; proposals to the system; divergences | System (`divergences.md` §5, `system-proposals.md` §3) |
| `design-system.md` | the system as found in the code, where none was written | System (`system-proposals.md` §2) |
| `problems.md` | one row per problem | Review, Fix loop (`review.md` §5) |
| `acceptance.md` | numbered criteria, for whoever builds and for `app-quality-ops` | Flow, Screen, Redesign |
| `rounds.md` | one dated block per round | Fix loop (`fix-loop.md` §6) |
| `images/` | before and after, option A and B | `scripts/before_after.py` |

## 2. How they are kept

- **Each piece of information lives in one file; the others point to it.** A name is in the project's `structure.md`, a state in the project file, a decision in the register.
- **Updated in place.** A new round appends a block, never a second set. No date in a file name.
- **Format.** Markdown for flows, specs and lists; a design tool only where the project uses one or the owner asks.
- **Language.** The user's. Roles, never names; no real person's data.
- **Tier** (`standards/safe-operation.md` R3): confidential. In the product's repository only when it is private; nothing goes to an outside service without the owner's consent.

## 3. The closing line

Written to `rounds.md` at every run, counted, never "all good"; in the reply, in plain words, as `replies.md` §2 says. A line with no use says `not applicable`.

```
roles covered <n> of <m> · flows walked <n> of <m> · screens looked at <n> of <m>
flows ready <n> of <m> · screens with every state <n> of <m>
open problems: blocks a task <n> · misleads <n> · slows <n> · jars <n>
mute controls <n> · technical codes in visible text <n> · texts cut at the declared widths <n>
dangerous actions tried <n> of <m> · values outside the design system <n>
proposals to the design system <n> · defaults applied over a decided value <n>
functions before <n> · after <n> · removed with the owner's yes <list, or none>
consecutive clean rounds <n> · closed: yes | no (<reason>)
not verified: <real phones, a named browser, real users, ...>
```

- **Looked at** means the image was opened and each item answered.
- **Walked** means real clicks, as that role, to the end.
- **Flows ready**: the count of `check_flows.py`.
- **Clean rounds** and **closed** are read from `round_close.py` of `app-quality-ops`.

## 4. Declared against shown

```
python3 scripts/actions_diff.py --declared <flows> <screens> --shown shown-actions.json
```

It lists **declared and absent** (a file gives the role the action in that state; no view shows it) and **present and undeclared** (a view shows an action no file declares, or one declared `cannot` or `hidden`). A declared role and state with no view is **not compared**: no pass.

The shown file is written during the walk, one row per role, state, route and width:

```
{"role": "editor", "state": "draft", "route": "/items/41", "viewport": "phone",
 "actions": ["edit", "publish"], "disabled": ["delete"]}
```

Actions are named as the application names them (its `data-action`, else the label); `--aliases` maps one to the other. The shape is this script's own, on the keys of the kit's run ledger: `shown_logic.py` writes no such file.

## 5. Done when

1. Every flow has its entry, its errors, its way back, its interruption and its end.
2. Every screen has every state, or `not applicable` with the reason.
3. Every role was walked from start to end.
4. No mute control, no technical code in a text, no text cut at the declared widths, every dangerous action tried (`dangerous-actions.md` §5).
5. No value invented outside the design system; no default applied over a decided value.
6. In a redesign, the functions before and after are the same, save removals the owner approved.
7. The screens were looked at, not only run by a program.
8. What was not verified is written.

A point not met is said, by its number.

## 6. Hand-overs

What passes to each neighbour, and what comes back: `hand-overs.md`.

## Checks for this file

- [ ] Only the files the mode needs, in the places of the project file, updated in place; no fact in two files; no date or version in a name.
- [ ] The closing line whole, every count a number, `not applicable` where it is.
- [ ] `actions_diff.py` run on a shown file from this walk, or said not run.
- [ ] The eight points of section 5 each met or named; nothing sent to an outside service without the owner's consent.
