# Redesign: simpler without removing

**Read this before** the Redesign mode: "I do not get this page", "too full", "more intuitive without removing anything", "I do not like how it looks". It ends in a diagnosis, a proposal, the before and after, and the list of functions before and after.

## 1. From discomfort to diagnosis

"I do not like it" is valid information, not answered with questions about taste.

1. Open the real screen, at the width and theme the person was looking at.
2. Name the cause in one line, in one of these terms: **contrast** (too strong, too weak, two things fighting), **weight** (too heavy for what it means), **shape** (a form that reads as something else), **density** (too much per glance), **hierarchy** (nothing dominates, or the wrong thing does), **rhythm** (uneven spacing). A cause that is not visual is named by the interaction rule it breaks.
3. Propose one solution, with its reason; an alternative only if a real choice exists.
4. Show it: before and after, side by side (section 5).

**Correctness is not enough.** A solution that is right and looks wrong is replaced by a better one, not defended.

## 2. Count the functions first

Before anything moves, list every function of the page: each action, filter, option, setting and piece of information a person can reach. After the proposal, list them again.

```
functions before: 37 · after: 37 · moved: 12 · renamed: 3 · removed with the owner's yes: none
```

**Simplifying is grouping, ordering and opening on demand. Removing is the owner's decision**, asked once, with what is lost. The two lists are in the deliverable, so anyone can check that nothing disappeared.

## 3. Moves that simplify, each with its check

| Move | Check |
|---|---|
| **The person's levels first.** A choice that lists every record becomes the few levels the person reasons with; the detail comes after | the first choice fits in one glance |
| **Groups closed when nothing in them is on, open when something is**, with the count of what is on in the title | what is active is seen without scrolling |
| **Long text in chapters that open and close** | height measured before and after, the text compared: none lost |
| **Each addition says what is switched off or moved to make room.** A dense view starts with the minimum; the rest is turned on | the first view holds only what the main task needs |
| **Read first, edit apart** (`screen-composition.md` §2) | the page answers its question before any form |
| **A better name before an explanation.** Text is added only where no name can carry the meaning | the control read alone |
| **One question per screen.** A page that answers two is two views | each view states its question |

**Even a cleanup can break something.** Shortening or tidying an element can break the interaction that hung on it: the click tests run again after every retouch.

## 4. Looks, inside the design system

- **With a design system** ("make it more beautiful"): work on hierarchy, rhythm, density and states. No new colour, font or shadow. What the system lacks is proposed in `system-gaps.md` and waits.
- **Without one**: propose a direction, on one screen, and stop for the owner's approval before touching the rest (`design-system-rules.md` §7).
- **A new meaning gets a new colour, with its own name from the first day.** A colour borrowed from another meaning collides with it within hours. Check: compared with every colour already in use, in both themes. The new colour is a token proposal.
- **The strong colour belongs to the data; the ground stays neutral.** Meaning never rests on colour alone. Check: the screen in greyscale still reads.

## 5. Show it

```
python3 scripts/before_after.py before.png after.png --out <screen>-before-after.png \
    --title "<screen>, <width>" --note "same data, light theme"
```

Same width, same data, light and dark where the product has both. The script refuses two images of different widths. Words alone do not get an interface approved.

## 6. The deliverable

1. **Diagnosis**: what the person cannot do or cannot see, and the cause, in the terms of section 1.
2. **Proposal**: what is grouped, ordered, renamed, opened on demand; what the first view holds.
3. **Before and after**: the images, and the measures that changed (height, steps to the main action, highlighted elements per screen).
4. **Functions before and after**: the two lists and the line of section 2.
5. **What changes elsewhere**: the flows, texts and tests the redesign touches.

A redesign is specified here and built in Fix loop, or by the developers, from the screen spec.

## Checks for this file

- [ ] The real screen opened; the cause named in one line; no list of questions about taste.
- [ ] Functions listed before and after; same number, or each removal with the owner's yes.
- [ ] Each move checked: first choice in one glance, active things in sight, no text lost.
- [ ] No new colour, font or shadow where a design system exists; a new meaning has its own named colour.
- [ ] Greyscale view reads; before and after at the same width, same data, both themes.
- [ ] Click tests run again after the last retouch.
