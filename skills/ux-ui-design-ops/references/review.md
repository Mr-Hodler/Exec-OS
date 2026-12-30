# Review

**Read this before** the Review mode: "how is this screen", "check the design before the release". It ends in problems by harm, a verdict, and what could not be judged.

## 1. Proportion

The scope is what was asked. A question about one control gets an answer about that control: what is wrong, the fix, what the fix touches (`replies.md` §2). A release review covers every screen in scope, every role, desktop and phone.

## 2. The order of work

1. **Frame**: the sources and their order, the decisions register, the roles, the screens in scope.
2. **Look at every screen in scope, desktop and phone, before reading the code.**
3. **Check each candidate against the decisions register** (`divergences.md` §1). A recorded decision is not reopened; a decided value that differs from a default of this skill is a proposal, never a problem (`system-proposals.md` §3).
4. **Look for the common cause.** One wrong base rule can look like dozens of separate defects: it is one problem, with its list of places.
5. **Order by harm** (section 4).

## 3. What can be judged, and from what

| From | Can be judged | Cannot |
|---|---|---|
| **Images alone** | hierarchy, spacing, alignment, the accent, states that read apart, the words, what is covered or cut in that image | clicks, keyboard and focus order, speed, what an error does, permissions, other widths and languages |
| **The running application, real clicks, on a test copy** | all of the above, each role's path, every state reached, keyboard, the way back | real phones, other browsers, real users, real network |
| **The measurer** (`app-quality-ops`) | what each script measures, with its number | what no script looks for yet |

**The reply says which of the three it had.** With images only, clicks, keyboard and speed are listed as not judged, never as verified.

## 4. Order by harm to the person

| Harm | Meaning | In a measured round, usually |
|---|---|---|
| **Blocks a task** | the person cannot finish | Critical or High |
| **Misleads** | the screen says something untrue, or hides a consequence | High |
| **Slows** | more steps, more reading, a search for the control | Medium |
| **Jars** | uneven, off the design system, harmless | Low |

The harm word orders the work and is written on the problem. In a round measured by `app-quality-ops` the severity that counts for closing is its own scale (`app-quality-ops/references/report-format.md`), written beside. A harm is never lowered to close a round.

## 5. The format of a problem

One row in `problems.md` of the deliverables, updated in place:

```
| Id | Screen | Role | Width | Image | Harm | Cause | Fix | Status | Pinned by |
```

- **Image**: the file of this round, opened. A problem with no proof is a candidate, not a problem.
- **Cause**: the rule broken (a rule of this skill, of the design system, or a decision by its number). Places that share a cause share a row.
- **Fix**: concrete, inside the design system. Never a new value.
- **Status**, one word: `open`, `fixed`, `verified`, `decided` (the owner chose to keep it), `returned` (it came back after being closed).
- **Pinned by**: the test that would have failed before the fix (`fix-loop.md` §3).

The id is for the file. A message to the owner names the screen and the harm in plain words, never the id.

## 6. Grids, used and not restated

- The ten items of the visual review of `app-quality-ops` (`app-quality-ops/references/visual-review.md`): each answered yes or no on each image.
- The rules of this skill: `screen-composition.md`, `interaction-rules.md`, `interface-copy.md`, `accessibility-and-speed.md`, and the craft file of each thing the screen holds (`routing.md`). A built site or landing page: `site-check.md`. A native screen: `native-apps.md`.
- `design:design-critique` as a grid. The signs of `generic-signs.md`, each checked against the design system and the register first (`direction-and-passes.md` §1).

**"Looked at" means the image was opened and each item answered.**

## 7. Green is not a verdict

With every automatic test green, a page can still show squeezed rows, uneven spacing, a number on top of a name, a title covered on the phone. A review never closes on scripts alone (each craft file says what its check cannot see), and never on a sample of screens.

## 8. The verdict

One of three words: `ready`, `ready with reservations` (named), `not ready`; with nothing looked at, `not judged`. Then the closing line of `deliverables.md` §3, counted, and the list of what could not be judged.

## 9. What a review never does

- Give a generic list about a product not seen.
- Propose a new visual direction where a design system exists.
- Change code: that is Fix loop, or the owner's request.
- Call "usable" what no person used (`fix-loop.md` §7).

## Checks for this file

- [ ] Scope as asked; every screen in scope looked at, desktop and phone, before the code.
- [ ] Each problem checked against the register, common causes merged, with image, harm, cause, fix and one status word.
- [ ] The reply says what it judged from; what could not be judged is listed, never verified.
- [ ] Verdict in one of three words, with the counted closing line.
