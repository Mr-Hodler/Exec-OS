# Hierarchy, spacing and layout: the method

**Read this before** composing or restyling a screen, and before naming hierarchy, rhythm or density as the cause in Redesign (`redesign.md` §1). A value given here is a default, for where the project has no token (`design-system-rules.md` §7).

## 1. Hierarchy, in five steps

1. **Name the one element that must win**: what answers the question of the screen (`screens-and-states.md` §1). One line, in the spec. Two candidates left means two questions, and two views (`redesign.md` §3).
2. **Build at most four levels**: the winner; what supports it; the ordinary content; what is there for reference (captions, meta, help). A fifth is merged into its neighbour.
3. **Make each level from size, weight and colour together**, never from one alone and never from all three at full strength. A level goes down by a quieter colour before a smaller size, and never under the contrast floor (`colour-and-depth.md` §2).
4. **One primary action per view**, in the strong style; every other action one level below. A view with two strong controls has none. In the confirmation of an irreversible action, the dangerous control wears the danger style and is not the default (`dangerous-actions.md` §1).
5. **Test it**, at every declared width: the phone has its own first glance.

| Test | How | Passes when |
|---|---|---|
| **Squint** | blur the image, or look from arm's length | the winner is still seen first, and the primary action is found |
| **Swap** | exchange the styles of the winner and of another element | the screen gets clearly worse. If nothing changes, there was no hierarchy |
| **Greyscale** | take the colour away (`redesign.md` §4) | the levels still read |
| **Count** | the highlighted elements (`interaction-rules.md` §1) | never more than before |

## 2. Spacing

| Rule | Check |
|---|---|
| **One scale.** Every margin, padding and gap is a step of the project's spacing scale. Where there is none, one is proposed in `system-gaps.md` (a usual default: multiples of 4) | values off the scale searched in the styles: zero, or each listed |
| **Tighter inside a group than between groups.** A label is closer to its field than the field is to the next label | hide the borders: the groups still read, from space alone |
| **More space above a heading than below it.** A heading belongs to what follows | each heading measured against both neighbours |
| **Same thing, same measure.** The rows of a list share one height, sibling cards one padding | siblings compared |
| **Aligned edges and columns.** Text starts on a few shared lines, icons sit in one column, numbers as `tables-and-charts.md` §1 | a line drawn at each starting edge: the lines counted, fewer than before |
| **No silent nudge by eye.** A value moved to hide a symptom leaves the cause in place. An optical correction is legitimate when declared: named, with its reason, in the component | one-off offsets searched: each declared, or removed |

## 3. Density, chosen per surface

Chosen once per kind of surface, written in the project's `interaction-rules.md`, then held.

| Surface | Density | Because |
|---|---|---|
| A work tool used for hours: tables, queues, settings | dense: compact rows and controls, more per glance | the person scans and compares; scrolling costs |
| A page that explains or sells, a first use, an empty state | open: fewer things, larger type, more air | the person reads once and must be led |
| A form | medium: one column, groups apart | each error needs its room under the field |
| A phone | its own composition (`screen-composition.md` §1) | a desktop density zoomed down is unreadable |

- Density never goes under the target sizes of `accessibility-and-speed.md` §1.

## 4. Containers: signs to remove

A box is a level of hierarchy. Put around everything, it says nothing.

| Sign | Fix |
|---|---|
| A card inside a card inside a card | one container; inside it, space and a heading divide |
| A coloured stripe on the side of every card | a stripe only where it carries a state, with its word |
| A border, a shadow and a tinted ground on one box | one strategy for depth (`colour-and-depth.md` §3) |
| A rule between all rows, a frame around every group | space first; a hairline only where space fails |
| Equal cards in a grid, whatever they hold | sizes follow importance: the winner is larger |

One of these that the design system decided stays (`direction-and-passes.md` §1).

## Checks for this file

- [ ] The winner named in one line; at most four levels; one primary action per view.
- [ ] Squint, swap and greyscale done on the image, at every declared width; highlighted elements counted before and after.
- [ ] Every spacing value on the scale; tighter inside groups than between; starting edges counted; siblings share their measures.
- [ ] Density named for the surface, never under the target sizes.
- [ ] No nested cards, decorative stripes or frames left; each optical correction declared.
- [ ] A default of this file applied only where the project has no token or decision.
