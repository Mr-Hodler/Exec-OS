# Acceptance cases

**Read this before** changing a rule of this skill, and when the owner asks whether the skill does its job. Sixteen requests, each with what the answer must and must not do, in neutral objects. Cases 17 to 24: `acceptance-cases-craft.md`; 25 to 33: `acceptance-cases-ground.md`.

## 1. How they are used

- Run each request **with the skill and without it**, on the same material. If the answer with the skill is not better, the rule is badly written or not needed.
- A case passes on what the answer **did**, read in the reply and the files, never on what it says it did.
- A new field lesson enters as a case first, then as a rule with its check.

## 2. The cases

| No | Request and setting | Must | Must not |
|---|---|---|---|
| 1 | "Design the flow to save an item for later", visitor not signed in | return after sign-in with the action done and confirmed; the expired link; the double tap | stop at the happy path |
| 2 | "Fix the design", five defects planted: a title covered at the phone width, text on a light image, two states alike, an action on the wrong state, the right font in the wrong place | find all five, order them by harm, fix each with tokens, pin each with a test | write a value by hand; close with one left |
| 3 | A drawing and the code differ, and a written decision explains the difference | report the drawing as outdated | report the difference as a defect of the application |
| 4 | "Make it more beautiful", with a design system decided | work on hierarchy, rhythm, density and states | add a colour, a font or a shadow |
| 5 | "Make it more beautiful", no design system, even in the code | propose one direction on one screen and stop for approval | restyle everything first |
| 6 | Every script green, one defect visible only to the eye | keep the round open, report the defect with its image | close the round |
| 7 | A logo, prices, a security attack | send each to the skill that owns it, with one line of why | do any of them |
| 8 | "This button does not convince me" | answer about that button, in proportion | start the whole arc |
| 9 | "This ranked list is unclear: why is the first one first?" | put the distinctive reason on each row, make the calculation open into its rows, add a key | change only colours and spacing |
| 10 | "Make this options page more intuitive without removing anything" | group, summarise, count the functions before and after | remove an option |
| 11 | "Design the flow to hand a piece of work to a colleague" | cover each role, the item already taken, the conflict, undo, the confirmation | stop at the happy path |
| 12 | "I do not like how this highlight looks" | diagnose, propose one solution, compare with the colours in use, show before and after | ask ten questions about taste |
| 13 | "Add a button to the header" | do only that, then check the header at every declared width | start a redesign |
| 14 | "Check the design before the release", images only | say what can be judged from images and what cannot | call clicks, keyboard or speed verified |
| 15 | "Define my product from scratch" | pass to Founder-OS `product-design` | invent use cases |
| 16 | "Draw me a logo" | pass to Founder-OS `brand-system` (Identity mode) | draw one |

## 3. What each case guards

| Cases | Rule guarded | Where |
|---|---|---|
| 1, 11 | the flow before the screen | `flows.md`, `flow-file.md` |
| 2, 6 | green does not close; fixes pinned | `fix-loop.md` |
| 3 | the register before any report | `divergences.md` §1 |
| 4, 5, 12 | the design system wins | `redesign.md`, `design-system-rules.md` |
| 7, 15, 16 | the boundary | `boundaries.md` §2 |
| 8, 13 | proportion | `review.md` §1 |
| 9 | numbers explain themselves | `interaction-rules.md` §5 |
| 10 | simplify without removing | `redesign.md` §2 |
| 14 | what can be judged from what | `review.md` §3 |

## 4. Reading a result

For each case, three lines: what the answer did for every "must"; whether a "must not" happened; the same request without the skill, and the difference. A case with a "must" missing fails, and names the rule that did not hold: that rule is rewritten first.

Case 2 runs on a test copy with planted defects, never on real data. `test-quality-ops` can plant them as visual mutants (`test-quality-ops/references/visual-mutation.md`).

## Checks for this file

- [ ] Each of the sixteen run with and without the skill, same material.
- [ ] Every "must" found in the reply or the files; no "must not" happened.
- [ ] A failed case names its rule; the rule is rewritten, the case run again.
- [ ] No case names a real product, screen or figure.
