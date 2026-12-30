# A generic look: judgement, direction, and the order of the passes

**Read this before** acting on what `generic-signs.md` found, before proposing a look where no design system exists, and before the first visual fix of a Redesign or a Fix loop.

## 1. What is not a sign

A sign is a choice nobody made. The same thing, chosen, is the project's style: it stays, unreported. Not a sign:

- capitals on labels, a heavy weight on key figures, a greeting by name in a title, a gradient, a pill shape, **when the design system, a numbered decision or an approved drawing has it**;
- a brand colour of a hue that fashion overuses, when the brand decided it;
- dense rows and small type, in a work tool whose density was chosen (`hierarchy-and-layout.md` §3);
- something that pulses, when it is really live; an emoji, in content a person wrote.

**Each candidate is checked against the design system and the decisions register before it is reported** (`divergences.md` §1). A decided style that breaks a standard (contrast, focus, target size) is still a problem, reported with its measure; changing the token is the owner's choice (`design-system-rules.md` §5).

## 2. Triage

The signs are counted, by group, first.

| Found | What is done |
|---|---|
| **Many**, across colour, type, icons and copy | the full pass: a direction first where no design system exists (section 3), then the passes in order (section 4) |
| **Few**, on a screen that is designed | only what was found is fixed, inside the existing style. A larger idea is a suggestion in the reply, never a change |
| **None** | it is said plainly, and the work stops. The discomfort is diagnosed as `redesign.md` §1; at most three refinements are proposed, each with its token, applied only on a yes |

**Never change a good screen to make it different.** A removed decoration is never replaced by another: the next fashion is the next sign. Functions, content and the order of the sections stay (`redesign.md` §2).

## 3. A direction, where no design system exists

**First read the code**: coherent code is a design system, written down and shown to the owner (`system-proposals.md` §2). With none, the direction comes from what the product does and for whom, never from fashion.

**Five lines:**

1. **The product**, in one sentence: what it does, for whom.
2. **Its character**, in two or three concrete words: "calm, exact, a little warm". Banned, because they fit every product: clean, modern, sleek, minimal, premium, simple, intuitive.
3. **The world it belongs to**: a place or a material. A tool for notes lives near paper and ink. The world tints the neutrals and gives the accent.
4. **The one or two moments where richness is allowed**: a chart drawn with care, a figure set large. Everything around them stays quiet.
5. **One signature detail** only this product would have, used the same way everywhere.

**Then one direction, on one named screen:** what leads (`hierarchy-and-layout.md` §1); the roles of colour, described and not yet swatches: action, selection, urgency, data, ground (`colour-and-depth.md` §1); the type roles (`type.md` §2); the density (`hierarchy-and-layout.md` §3); the depth strategy (`colour-and-depth.md` §3).

**Then stop, for the owner's yes** (`replies.md` §3). A direction changed later redoes everything.

- **Palette and typeface are not chosen here.** Founder-OS `brand-system` (Identity mode) decides them: it receives the five lines and the approved direction, and its tokens are applied as they come back (`hand-overs.md` §4).
- An existing brand is kept, the direction built around it. In a work tool the patterns stay familiar (`screen-composition.md` §2). The name test of `generic-signs.md` §10 is run on the result.

## 4. The order of the passes

In Redesign and in Fix loop the look is worked in this order, each pass across the whole screen before the next:

1. **Structure and spacing.** Everything reads differently once grouping and rhythm are right.
2. **Colour roles.** On the right structure, colour shows what leads.
3. **Icons.** They take the colour of their text role.
4. **Copy.** Its length decides the size of the type and where it sits.
5. **Type.** Sized on the final words.
6. **Layout.** Proportions set on the final words and type.
7. **Details**: corners, borders, states, focus, on a layout that no longer moves.
8. **Images and motion**, last: they fit a screen that already works without them.

- **Harm comes before the order.** A problem that blocks a task or misleads is fixed before any pass (`review.md` §4).
- The real words exist since the flow (`interface-copy.md` §1); the copy pass sets their length and tone.
- After each pass the screen is looked at and the click tests run again (`screen-composition.md` §8); in Fix loop a pass is one or more small groups.

## Checks for this file

- [ ] Each candidate checked against the design system and the register; what is decided stays; a default applied only where the project has no token or decision.
- [ ] Signs counted; the work sized by the triage; a screen with none left alone.
- [ ] The code read first. With no system: five lines, no banned word, one direction on one screen, the stop; palette and typeface left to `brand-system`.
- [ ] Passes in order, harm first; the screen looked at after each.
