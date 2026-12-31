# Dangerous actions: nobody loses work by mistake

**Read this before** specifying, reviewing or fixing any action that deletes, overwrites, sends for good, revokes, or changes many items at once. The rule of `interaction-rules.md` §3 becomes a ladder here.

## 1. The ladder

Two questions place an action: can it be reversed, and how much does it touch: one item, many, something shared.

| Rung | The action is | It gets |
|---|---|---|
| 1 | reversible and small | **Undo, no confirmation.** It happens at once; the screen says what happened and offers the undo |
| 2 | reversible and large | **A confirmation that states the count and the names**: the first few named, the rest counted |
| 3 | irreversible | **A confirmation that names the object and the consequence.** The safe choice has the default focus. The dangerous control is visually apart from the primary one |
| 4 | irreversible, and large or shared | rung 3, and **the person types the object's name, or a word the dialog shows**, before the control acts. The name is in sight and can be pasted (`fields.md` §1) |

- **A confirmation on rung 1 is a defect**: asked every time, it is no longer read. "Confirmed" for a light action (`interaction-rules.md` §2) means the screen says it happened, never a question.
- **Where the product can, the action is made reversible**: a soft delete, its recovery window stated on the screen.
- Each rung is written once, in the confirmation pattern of the project's grammar (`interaction-rules.md` §8): action, object, rung, recovery.

## 2. The confirmation

**Never "Are you sure?".** The dialog says what will be deleted, by name; how many; what goes with it (the files inside, the links that break, the people who lose access); whether it can be recovered, where, and for how long.

| Rule | Check |
|---|---|
| **The control says the action and the object**: "Delete 3 drafts", never "OK" or "Yes". The safe control says what stays: "Keep drafts" (`interface-copy.md` §3) | each control read alone |
| **Enter never triggers the dangerous control**, in a dialog or in a form. Escape and the safe control both close, with nothing changed; focus as `overlays-and-icons.md` §2 | keyboard only: Enter as it opens, then Escape |

## 3. Where the control sits

| Rule | Check |
|---|---|
| **Never beside the most used control**, nor where that control was a moment before. **Never first in a row of actions**; in a menu: last, apart, in the danger style of the design system | every width, row and menu; two quick clicks on a list that shifts |
| **Absent for a role without the right**, with a line saying who can: `cannot` in `screens-and-states.md` §4. Never a disabled control, never a refusal by the server. `hidden` stays for a role whose task never meets the action | the product walked as each role |
| **A bulk action shows the selection it will hit**: the count in the control, and whether "all" means this page, this filter, or everything | select all with a filter on; read the control |
| **On a phone, the same words, the same rung, the same undo.** A swipe deletes only on rung 1 | each action at the phone width |

## 4. After the action

- The screen says **what happened**, with the count and the name: "3 drafts deleted". A partial result is said: "2 deleted, 1 kept: it is in use".
- **The undo is offered there, where one exists**, and stays reachable for the whole recovery window (a bin, the versions): a message that leaves by itself never holds the only way back.
- The person lands where the work continues; an old link to the deleted item opens the "no longer available" page (`structure.md` §3).

## 5. The walk that proves it

Every dangerous action is listed, from `objects` in the project file, and each is tried **with the keyboard only** (reached, confirmed, cancelled; Enter alone never fires it), **as each role** (present only with the right), **twice in a row** (one result), **in bulk** with a filter and with "select all" (the count announced is the count hit), **then undone** at the four timings of `interaction-rules.md` §3, **at the phone width**.

The list and its rungs go to `app-quality-ops` (`hand-overs.md` §3); each flow answers for its own (`flow-file.md` §2).

**Who measures.** `danger_actions.py` of `app-quality-ops`, on actions marked disposable: nothing acts before a confirmation or an undo; focus off the dangerous control; Enter, Escape and the safe control (`app-quality-ops/references/craft-checks.md`). **It does not see** whether the text is true, the undo real on the server, where the control sits, the bulk count, the double press. The walk stays by hand.

## Checks for this file

- [ ] Every action on its rung; none confirmed on rung 1; each dialog says what, how many, what goes with it, recovery.
- [ ] Controls say action and object; the safe choice focused; the dangerous one apart, and absent, with who can, where the role lacks the right.
- [ ] Each walked as section 5: the green of `danger_actions.py` is not proof; the undo reachable for the whole window.
- [ ] A default of this file applied only where the project has no token or decision.
