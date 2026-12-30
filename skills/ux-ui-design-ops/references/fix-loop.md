# Fix loop

**Read this before** the Fix loop mode ("fix everything", "until it is perfect"), and before changing any line of a product's code.

## 1. When code may change, and how

Only in this mode, or when the owner asks for the change. Then:

- on a **working branch** of the product's repository; never on production; never a push, a merge or a deploy;
- **inside the design system and the repository's own rules**: its components, its tokens, its tests, its conventions. Never a hand-written value where a token exists;
- **one small verifiable group at a time**: one cause, the screens it touches;
- each fixed defect **pinned by a test that would have failed before**.

Work already approved, with tests green, goes on without asking. A new choice, a surprise or a change of plan is asked (`decisions-and-owner.md` §2).

## 2. Before the first measure

The measurer is `app-quality-ops`, called, never copied. **Check that the installed one has the visual scripts**, by listing its `scripts` folder:

`overlap.py` · `contrast_on_image.py` · `layout.py` · `computed_tokens.py` · `state_pairs.py` · `shown_logic.py` · `design_parity.py` · `visual_review.py` · `route_coverage.py` · `token_sources.py` · `round_close.py`

An older copy inside a product's repository does not count: it may lack them. If any is missing, **say which, and review by eye. Never pretend a measure.** The reply then says "checked by eye" beside each rule, and the round is not a full round.

## 3. One round

1. **Frame**: sources, decisions, roles, screens in scope.
2. **Look** at every screen in scope, desktop and phone, before reading the code.
3. **Order** the problems by harm: blocks a task, misleads, slows, jars (`review.md` §4).
4. **Find the common cause.** One wrong rule can look like dozens of defects.
5. **Fix** in small verifiable groups. Harm first; then the look, in one order: structure and spacing, colour roles, icons, copy, type, layout, details, then images and motion. Each later pass reads differently once the earlier one is right; copy length decides type size (`direction-and-passes.md` §4).
6. **Verify**: the scripts of `app-quality-ops`; then the eye on every touched screen and its neighbours; then the whole flow walked with real clicks.
7. **Pin** each fixed defect with a test that would have failed before. Where no check sees that kind of defect yet, `test-quality-ops` proves it with a visual mutant (`test-quality-ops/references/visual-mutation.md`).
8. **Repeat** until the closing criterion holds.

## 4. Rules learned in the field

- **"Looked at" means the image opened and each item answered** (`review.md` §6).
- **Visual baselines are regenerated only in the environment of the automatic tests, and only after being looked at.** A wrong baseline approves the error for ever (`app-quality-ops/references/closing-criterion.md`).
- **Changing a page breaks far tests that look for the old controls.** They are searched for and updated before the group is closed.
- **Coverage is declared per role.** A green round that left out a role is a round on part of the product.
- **Test data is rich and invented**: the worst record of `worst-case-data.md` §3. Many defects show only then.
- **A check reads the real page**, and is seen to fail when the thing is broken on purpose (`divergences.md` §6).
- Lines the measurer prints as `DECIDE` belong to the owner: listed, never fixed here.

## 5. Closing

The criterion is the one written in `app-quality-ops/references/closing-criterion.md`, cited, not restated here: its `round_close.py` records each round and prints the verdict. This skill adds nothing to it and removes nothing.

**A limit to the rounds.** If two rounds in a row do not reduce the open problems, stop and say why: a cause not found, a rule that contradicts another, a decision that is missing.

## 6. The rounds file

`rounds.md` in the deliverables, one dated block per round, appended, earlier blocks never edited:

```
## Round 3, 2027-01-14
fixed: <groups, one line each, with the cause>
pinned by: <tests added>
measurer: <full round | partial: what did not run | by eye>
severity counts: as recorded by round_close.py, round 3
closing line: <deliverables.md §3>
```

The severity counts are read from the measurer's record, never typed a second time with other numbers.

## 7. What the loop does not prove

**A model looking at screens is not people.** For a critical flow this skill prepares a test with three to five outside people and hands it to Founder-OS `interviews-testing-ops`: the task in one sentence, the starting screen, what to observe, what counts as success. The results return as problems (`hand-overs.md` §5). Until then the flow is "walked by the model", never "usable". Figures on completion or abandonment, where the product has them, outrank a rule of this skill.

## Checks for this file

- [ ] Code changed only in this mode or on request, on a working branch, nothing pushed, merged or deployed.
- [ ] The installed `app-quality-ops` checked for the eleven scripts; a missing one named, no measure pretended.
- [ ] Each group small, verified by scripts, eye and real clicks, and pinned by a test.
- [ ] Far tests searched; baselines regenerated only in the test environment, after being looked at.
- [ ] Every role covered, or the round declared partial.
- [ ] Closing read from `round_close.py`; the limit of two rounds without progress applied.
- [ ] Critical flows prepared for people; nothing called usable that nobody used.
