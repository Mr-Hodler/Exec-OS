# Interaction rules: the grammar of a product

**Read this before** specifying any action, selection, confirmation or number, and before judging one in Review. A product has one grammar: the same gesture means the same thing on every screen. It is written once per project in `interaction-rules.md` of the deliverables, in the words of its design system, and every screen spec points to it.

## 1. Three levels that never mix

| Level | Looks like | Used for |
|---|---|---|
| Where one acts | the design system's action style; a default where it has none: a strong outline | actions only |
| A filter or a state | its filter and state style; a default: a pill | filters and states only |
| A fact | plain text | everything that does nothing |

- Check: from a screenshot, a person points at every action without trying one.
- **An explained term and a link look different**, both used sparingly. Check: the highlighted elements counted per screen; a list where everything looks clickable is a defect.

## 2. Actions

| Rule | Check |
|---|---|
| **No mute control.** A control that cannot act yet says what is missing and puts the cursor there | every action tried with its fields empty |
| **Actions depend on the state** of the object, from `objects` in the project file | `shown_logic.py` of `app-quality-ops` |
| **Permissions are seen before.** In place of a control the role may not use: a line on who can. Never a form the server then refuses | the whole product walked as each role: no refusal by surprise |
| **Light actions happen in place**, confirmed, with the state changed | the person stays on the page |
| **The selection bar offers every action allowed** for that role on what is selected | the task is finished without changing page |
| **In a row the main action; the rest in the detail** | no row with a line of controls |
| **A control says the action and its object** (`interface-copy.md` §3) | read alone, it says what changes |

## 3. Going back

- **Undo for the last action, versions for the past.** A restore is itself undoable: it adds a version and deletes none.
- It respects permissions: whoever may not write may not restore.
- Tried as each role, at the four timings of `standards/recovery.md` §6: right away, after a reload, the next day, after a colleague saved over it.
- What cannot be undone is confirmed, in words that name what is lost (`dangerous-actions.md`).

## 4. Two people on one item

**Never touch the field, the cursor or the position of the person who is working.** A colleague's update arrives beside the work, not over it. When both changed the same value, the screen shows the conflict state and both versions (`screens-and-states.md` §2). Check: two sessions on the same item, one typing while the other saves.

## 5. Numbers and order

| Rule | Check |
|---|---|
| **One item, one number, everywhere**: in the list, in the detail, in any graphic view. Two numbers that differ need a note that says why | the same item compared in every view; `table_numbers.py` on listed pairs |
| **A calculated number opens into its rows**, each with its source and how reliable it is | the total is rebuilt by hand from the rows |
| **A row ordered by a calculation shows its distinctive reason** | with the names covered, the reasons of the first five rows differ from each other |
| **Counters and steps come from the real state** | the count against the items, after a change and a reload |

## 6. Truth on the screen

- **Nothing unconfirmed is shown as done.** Draft, sending and sent look different.
- **Yes, no and unknown are three states**; zero, empty and missing too (`screens-and-states.md` §2).
- **Unverified data says so**, beside the value.
- **Generated content is labelled as generated**, with a way to stop it and to make it again; unverified until a person checks it.
- **A new function starts off or neutral.**

## 7. Clicks that land

Real clicks and taps prove an interaction; a panel opened from code proves nothing (`accessibility-and-speed.md` §3).

## 8. Writing the project's grammar

The project's `interaction-rules.md` holds, in this order: the three levels with the component that carries each; the confirmation pattern (`dangerous-actions.md` §1); the selection pattern; undo and versions; the conflict pattern; how numbers open. A rule added there is a decision: in the register first, then every screen the old rule shaped changes in the same piece of work (`divergences.md` §4). An exception is said in the screen's spec, with its reason.

## Checks for this file

- [ ] Actions, filters or states, and facts look different, each in the design system's own style; highlighted elements counted.
- [ ] Every action tried with empty fields, none mute; walked as each role: no surprise refusal, a complete selection bar.
- [ ] Undo and versions tried per role at the four timings; two sessions on one item: no field, cursor or position touched.
- [ ] Generated content labelled, with stop and regenerate.
- [ ] Each number equal across views; each calculated number opens; ranked rows show their reason.
