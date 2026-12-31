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

and the five craft checks: `danger_actions.py` · `forms_check.py` · `overlay_focus.py` · `motion_check.py` · `table_numbers.py`. Each craft file says what its check cannot see: that part is tried by hand.

An older copy inside a product's repository does not count: it may lack them. If any is missing, **say which, and review by eye. Never pretend a measure.** The reply then says "checked by eye" beside each rule, and the round is not a full round.

## 3. One round

1. **Frame**: sources, decisions, roles, screens in scope.
2. **Look** at every screen in scope, desktop and phone, before reading the code.
3. **Order** the problems by harm: blocks a task, misleads, slows, jars (`review.md` §4).
4. **Find the common cause.** One wrong rule can look like dozens of defects.
5. **Fix** in small verifiable groups. Harm first; then the look, in the order of `direction-and-passes.md` §4.
6. **Verify**: the scripts of `app-quality-ops`; then the eye on every touched screen and its neighbours; then the whole flow walked with real clicks. A built site: `site-check.md`. A native screen: by hand (`native-apps.md` §4).
7. **Pin** each fixed defect with a test that would have failed before. Where no check sees that kind of defect yet, `test-quality-ops` proves it with a visual mutant (`test-quality-ops/references/visual-mutation.md`).
8. **Repeat** until the closing criterion holds.

## 4. Rules learned in the field

- **"Looked at" means the image opened and each item answered** (`review.md` §6).
- **Visual baselines are regenerated only in the environment of the automatic tests, and only after being looked at.** A wrong baseline approves the error for ever (`app-quality-ops/references/closing-criterion.md`).
- **Changing a page breaks far tests that look for the old controls.** They are searched for and updated before the group is closed.
- **Coverage is declared per role.** A green round that left out a role is a round on part of the product.
- **Test data is rich and invented**: the worst record of `worst-case-data.md` §3.
- **A check reads the real page**, and is seen to fail when the thing is broken on purpose (`divergences.md` §6).
- **A fix never applies a default over a decided value**: that is a proposal; a correction by the owner is kept and harvested (`system-proposals.md` §3, §4).
- **A motion removed can break what leaned on it**: `gestures.md` §3 is read first.

## 5. Closing

The criterion is the one of `app-quality-ops/references/closing-criterion.md`, cited, not restated: its `round_close.py` records each round and prints the verdict. This skill adds and removes nothing.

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

**A model looking at screens is not people.** For a critical flow this skill prepares a test with three to five outside people and hands it to Founder-OS `interviews-testing-ops` (`hand-overs.md` §5); the results return as problems. Until then the flow is "walked by the model", never "usable".

## Checks for this file

- [ ] Code changed only in this mode or on request, on a working branch, nothing pushed, merged or deployed.
- [ ] The installed `app-quality-ops` checked for its eleven visual scripts and five craft checks; a missing one named, no measure pretended.
- [ ] Each group small, verified by scripts, eye and real clicks, pinned by a test; no default applied over a decided value.
- [ ] Far tests searched; baselines regenerated only in the test environment, after being looked at.
- [ ] Every role covered, or the round declared partial; closing read from `round_close.py`; the limit of two rounds applied.
- [ ] Critical flows prepared for people; nothing called usable that nobody used.
