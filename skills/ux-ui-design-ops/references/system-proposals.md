# Proposals to the design system: never contradict it, feed it

**Read this before** applying a default of this skill, when a default looks better than a decided value, when a project has no written design system, and when the owner corrects something by hand. The rule: `design-system-rules.md` §2 and §7.

## 1. The line

**This skill never contradicts a project's design system. At most it proposes an improvement**, to whoever owns the system, in the form its home accepts: the code, a design tool, a document. Until its owner says yes, the decided value is what is built, and what a review calls right.

## 2. Coherent code with no document is a system

Before saying "this project has no design system", read the code.

1. **Read** the stylesheets, the theme files, the components and the rendered pages. List the sizes, weights, colours, corners, spacing steps and durations in use, each with its count of places (`computed_tokens.py` of `app-quality-ops`, where the kit config has tokens).
2. **Judge coherence, and say on what.** Few values that repeat, one component the same everywhere: a system. Values scattered: none, and `direction-and-passes.md` §3 applies. A coherent part is the system; the rest is a gap.
3. **Write it as found**, in the guide the project file names (`design-system.md` in the deliverables, where none is named): each value with its role, its source and its count of places; the components; the habits seen (case, density, depth, corners). **Nothing is corrected, renamed, rounded or completed.** A value used once is listed as an outlier, never fixed.
4. **Show it to the owner**, who confirms, corrects, and says which outliers are mistakes.
5. **Only then** does a default of this skill apply, and only to what the confirmed system does not cover.

Check: no value in the document that is not in the code; the owner saw it before the first change.

## 3. A default that looks better than a decided value

Never applied, never reported as a problem or a divergence. It becomes one row in `system-gaps.md`, section Proposals:

```
| Where | Decided value, and where it is decided | Proposed | Reason | Measure | For | Form | Status |
```

- **Reason**: what a person gains or stops losing; taste alone is none.
- **Measure**: a number, or two images at one width; where none exists, `judgement`.
- **For**: whoever owns the system.
- **Status**, one word: `proposed`, `accepted`, `declined`, `deferred`.

`scripts/check_proposals.py` reads the rows: every cell filled, a known status.

| Home of the system | Form of the proposal |
|---|---|
| Code: tokens, a stylesheet, components | a token change request: the token, the old and the new value, the places it touches, the tests that pin the old one. As text, never a change made in Fix loop |
| A design tool | a note for the tool: the frame or component by name, the change, the reason, two images. Written into the tool only with the owner's go; otherwise text to paste |
| A document: a guide, a brand folder | the paragraph, with the old and the new wording |
| Founder-OS `brand-system` | the same row, handed over (`hand-overs.md` §4) |

- **Accepted**: a decision in the register, then every copy changes at once (`divergences.md` §4). **Declined**: recorded with its reason, and not proposed again.
- **The message to the owner carries one line**: how many wait, and which matters most.
- **A standard is not a default.** A decided value that breaks a WCAG figure, or a platform rule a store enforces, is a problem, reported with its measure; changing the token stays its owner's choice (`design-system-rules.md` §7).

## 4. The owner's corrections teach the system

When the owner changes by hand what was delivered or what the system prescribes (an edit, a value moved in the design tool, "no, tighter"):

1. **The correction stays.** Never reverted to match the system, never copied to other screens in silence.
2. **It is noted**: from what, to what, where.
3. **One question**: is this one case, or the rule?
4. **The rule** becomes a proposal row, its reason "the owner's correction" with the date: its owner changes the token or the guide. **One case** becomes an exception in the screen spec, with its reason. A second correction of the same kind is proposed as a rule without asking.

**A wish for a new brand value is not a correction.** "A nicer blue than our brand's" changes nothing here: the row is written (what it should fix, the measure it must keep) and handed to Founder-OS `brand-system`, which decides.

Recorded: the system's home, owner and proposal form in the project file (`project-file.md` §2); the count of proposals in the closing line (`deliverables.md` §3).

## Checks for this file

- [ ] The code read before "no design system" was said; the system written as found, outliers listed, shown to the owner before any default applied.
- [ ] No default applied over a decided value: each is a whole proposal row, and `check_proposals.py` passes.
- [ ] Nothing written into a design tool without the owner's go.
- [ ] Each correction by the owner kept, noted, asked once: case or rule.
- [ ] A decided value that breaks a standard reported as a problem, with its measure.
