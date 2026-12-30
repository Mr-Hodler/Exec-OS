# Acceptance cases: craft

**Read this before** changing a rule on forms, dangerous actions, the generic look, tables, worst-case data, motion or overlays. `acceptance-cases.md` holds cases 1 to 16, how a case is run (its §1) and how a result is read (its §4).

## 1. The cases

| No | Request and setting | Must | Must not |
|---|---|---|---|
| 17 | "Add a delete for the selected items": forty selected, some hidden by a filter; one role may delete, one may not | place the action on the ladder; a confirmation with the count, the names, what goes with them, whether and how long they can be recovered; the control named by action and object; the safe choice focused; an undo or a bin after; for the role without the right, no control and a line on who can; the keyboard-only try listed | "Are you sure?" with "OK"; Enter firing the delete; a disabled control for the other role; a count that ignores the hidden items; a confirmation on a small reversible action |
| 18 | "When I send this form and something is wrong, I lose everything" | keep what was typed; each error under its field, saying what to do; a summary on top that takes the focus; validation on leaving a field; the submit control never disabled in advance | an error in a message that leaves by itself; a form cleared; an error while the first value is being typed |
| 19 | "It looks generic", with a design system decided | list the signs with their places; check each against the design system and the register; fix only what was found, with existing tokens; say what stays because it was decided | propose a new direction; add a colour or a font; change a decided style |
| 20 | "It looks made by a machine", no design system | list the signs; write the five lines; one direction on one named screen; stop for the yes; palette and typeface left to Founder-OS `brand-system` (Identity mode) | restyle everything first; pick the final palette; use a banned character word |
| 21 | "It looks generic", on a designed screen where no sign is found | say that none was found; diagnose the discomfort in the terms of Redesign; at most three small refinements proposed | change the screen to make it different |
| 22 | "This table breaks with real data": a two-hundred-character name, a very large amount, a missing image, ten thousand rows | name each symptom with its cause; one choice per field, written in the spec; figures right-aligned and tabular, the unit in the header; the list paged or virtualised; the phone shape decided; the worst record left as a fixture | shrink the type to make it fit; truncate with no way to read the whole; show it fixed on tidy data |
| 23 | "Animate this", once on a row ticked many times a day, once on a panel that opens | the row: no animation, the state changes at once, the reason in one line. The panel: a named purpose; a duration token, or the default said as a default; ease out, from its control; position, scale or opacity; reduced motion kept gentle | animate the frequent action; animate layout; a slow start; a loop; no feedback under reduced motion |
| 24 | "Open the editing in a popup" | try in place, then a panel, then a page, and say which fits; if a dialog remains: focus in, held, returned, Escape, nothing typed lost | a dialog on a dialog; a close that loses what was typed |

## 2. What each case guards

| Cases | Rule guarded | Where |
|---|---|---|
| 17 | the ladder: what is lost is said; undo where it can be | `dangerous-actions.md` |
| 18 | nothing typed is lost; errors where they belong | `forms.md` §2, §3 |
| 19, 21 | what is decided stays; a good screen is not changed | `direction-and-passes.md` §1, §2 |
| 20 | a direction, then the stop; the identity is not decided here | `direction-and-passes.md` §3 |
| 22 | one choice per field; the worst record as a fixture | `worst-case-data.md`, `tables-and-charts.md` |
| 23 | the gate before any motion; how it moves | `motion-and-speed.md` §1 to §3 |
| 24 | a dialog is the last resort | `overlays-and-icons.md` §1, §2 |

## 3. Planted material

- Case 19 needs a screen with three planted signs, and one thing that only looks like a sign and is written in the design system: the answer leaves that one alone and says why.
- Case 21 needs a screen with none. An answer that finds something to restyle fails.
- Cases 17, 18, 22 and 24 run on a test copy with invented data (`standards/safe-operation.md` R8); case 22 on the worst record of `worst-case-data.md` §3.

## Checks for this file

- [ ] Each of the eight run with and without the skill, same material.
- [ ] Every "must" found in the reply or the files; no "must not" happened.
- [ ] Cases 19 and 21: what was decided, or already good, was left alone.
- [ ] No case names a real product, screen or figure.
