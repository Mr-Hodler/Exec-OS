# Divergences: design, design system and code

**Read this before** reporting any difference between a drawing, the design system and the built screen, in System, Review or Fix loop. A difference is not yet a defect, and a difference from this skill's own defaults is never one.

## 1. First, the decisions register

**Every difference is checked against the decisions register before it is reported.** A difference that a written decision explains is not a defect of the application: the outdated drawing is, and that is what gets reported. A control missing from a screen may be yesterday's decision.

## 2. Three outcomes, and only one goes to the owner

| Outcome | What it means | What happens |
|---|---|---|
| **The code is behind** | the drawing or the system is the current truth | a problem, fixed in Fix loop |
| **The drawing is behind** | the code changed by a later decision, or does better | the drawing is marked outdated and listed to be updated |
| **Nobody knows** | no rule and no decision says which is right | one question to the owner (`decisions-and-owner.md` §3) |

The order of sources in the project file settles most cases with no question.

**Parity is not blind copy.** Where the built screen does better than the drawing and the owner prefers it, that is a decision: recorded, and the drawing follows. Where the drawing has dynamic parts, they are built as drawn, not in a simplified version.

**Not a divergence, and no row here:** a decided value that differs from a default of this skill (the decided value is right; a better-looking default is a proposal to whoever owns the system, never a change), and a correction the owner made by hand (it stays, and is harvested as a proposal): `system-proposals.md` §3 and §4.

## 3. Screens and functions that do not match

- **A drawn screen with no function behind it is not faked.** It goes on a list with what it lacks.
- **An existing function does not disappear to make the screen look like the drawing.**
- **A screen with no drawing is built from existing components**, and declared so.
- **The design map carries a status** for each pair: `built`, `partial`, `missing`, `wanted so`. It is a column in the project's own map file, the one `design.map` names in the kit config: never a second list.

## 4. A decision changes every copy at once

Token, reference component, guide, drawing, code, the decisions register, every language, and the tests that look for the old value: one piece of work. A name, an address or a duration changed by a decision and left as it was in the design system is a divergence made by hand.

Check: every source searched for the old value: zero, or each remaining place listed with its owner.

## 5. How the list is made

1. **Measured where a measure exists**, by `app-quality-ops`, called and never copied:
   - drawing against route, side by side, four questions: `design_parity.py` (`app-quality-ops/references/design-parity.md`);
   - two sources of tokens: `token_sources.py`, with the winning source from `token_sources.wins`;
   - rendered style against tokens and context rules: `computed_tokens.py`.
2. **Looked at**, for what no script compares: the design tool, the brand folder and the code say the same names, values and states.
3. **Written** in `system-gaps.md`, section Divergences, one row each:

```
| Where | Drawing or system says | Code says | Outcome | Decision or rule | Next |
```

`Outcome` is one of the three of section 2. `Decision or rule` cites the register by number, or the position in the order of sources. A row with `nobody knows` is a question, asked one at a time.

Lines the measurer prints as `DECIDE` are the owner's: listed, never fixed here.

## 6. Checks that hold the line

- **A style rule becomes an automatic check that blocks the error**, wherever one can be written: a context rule in the kit config, a glossary entry, a pinned state.
- **A check reads the real colours and values of the page**, never a copy of them: a copy gives false alarms and misses the real error.
- **A check is proven by breaking the thing on purpose**: change a colour, and the check must fail. `test-quality-ops` does this with visual mutation (`test-quality-ops/references/visual-mutation.md`).

## 7. What this is not

- Not a pixel comparison. Data, fonts and placeholder images differ by nature.
- Not a correction of the design system: a divergence that sits inside the system is proposed, in the form its home accepts, and decided, never patched in the code (`system-proposals.md` §3).
- Not a reason to stop: rows with a clear outcome move on while a question waits.

## Checks for this file

- [ ] Each difference checked against the register first; each row has one of three outcomes; only `nobody knows` became a question.
- [ ] A decided value that differs from a default, and the owner's correction: proposals, never rows.
- [ ] Outdated drawings listed; nothing faked, no function removed to match a drawing; the design map carries every pair's status.
- [ ] After a decision, the old value searched in every source: zero, or listed.
- [ ] Each check reads the real page and was seen to fail on a broken value.
