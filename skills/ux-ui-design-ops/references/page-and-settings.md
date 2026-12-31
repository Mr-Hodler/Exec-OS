# The page, the person's settings and the web on a phone

**Read this before** specifying or reviewing any web view: its title and headings, where focus goes when the view changes, how it holds at a larger text size, how it behaves in a phone browser. It extends `accessibility-and-speed.md` §2. The exact WCAG figures on text resize and text spacing are read at their source at run time (`accessibility-and-speed.md` §1 names it).

## 1. The page

| Rule | Check | Measured by |
|---|---|---|
| **Each view has its own title**, in the tab and in the history: the place first, then the product | five views opened: the titles differ, and the Back list tells them apart | by hand; `a11y_axe.py` finds only a missing title |
| **Headings in order.** One top heading names the view; no level is skipped for its look: the level follows the structure, the look follows the type role (`type.md` §2) | the headings listed: they read as a table of contents | `a11y_axe.py`, then the eye |
| **A skip link**, first in the Tab order, visible on focus, leading to the main content | the first Tab on each page | by hand |
| **After a change of view with no reload, focus lands on the main content** or its heading, and the new title is announced. Back restores the place the person left (`address-and-locale.md` §1) | keyboard only: follow a navigation; the next Tab continues in the new content, never in the menu | by hand, then a screen reader |

The screen spec carries the title, the heading outline and where focus lands (`screens-and-states.md` §1).

## 2. Text size, zoom and the person's settings

| Rule | Check |
|---|---|
| **The layout holds at a larger browser text size.** Sizes in relative units; containers grow; nothing cut or covered | the browser's text size doubled (a default of this skill for the trial), at each declared width: `overlap.py`, or the eye |
| **It holds with the person's own text spacing**: more line height, more space between letters, words and paragraphs | a user style that raises them: no text clipped by a fixed height |
| **Zoom is never disabled or limited**, on any page, for any reason. A phone that zooms into a field is fixed at the field | the page head searched for a zoom limit: zero. A pinch on a phone |
| **Text in a field on a phone is at least 16 px** (a rule of practice: under that, some phone browsers zoom in on focus) | each field tapped on a phone: the page does not zoom |
| **Reduced transparency is respected**: translucent and blurred surfaces become solid | the system setting on: text over each panel |
| **Increased contrast is respected**: borders and text grow stronger; nothing rests on a faint line | the system setting on: every control still has its edge |

- Reduced motion: `motion-and-speed.md` §3. Themes: `colour-and-depth.md` §4.
- **Where the design system has no value for a setting, one is proposed** in `system-gaps.md`: a solid twin for each translucent surface, a stronger border. It is never typed into a screen (`design-system-rules.md` §2).
- A setting the test environment cannot switch on is listed as not verified.

## 3. The web on a phone

| Rule | Check |
|---|---|
| **The right viewport height.** The shell of an application (fixed bars, a middle that scrolls) takes the dynamic height, so it follows the browser's own bars. A first screen of full height takes the small one, so it does not jump when those bars retract | scrolled in a phone browser: nothing under the browser's bar, no jump |
| **Feedback when the finger lands**, not when it lifts | each control pressed and held |
| **Scroll does not chain behind a sheet.** At the end of a sheet or a menu, the page behind stays still | scroll past the end of an open sheet |
| **One pass in landscape** | every screen in scope turned once: nothing cut, the field in use in sight above the keyboard |
| **Safe areas.** Nothing sits under the notch, the rounded corners, the home indicator or the keyboard; a fixed bar adds the safe area to its own height, and the last row stays readable above it (`screen-composition.md` §5) | on a device frame at the phone width |

A real phone is listed as not verified unless one was used: a desktop browser at a phone width has no retracting bars and no notch.

## Checks for this file

- [ ] Every view with its own title; headings in order; a skip link; focus on the main content after a change of view.
- [ ] Text size doubled and text spacing raised: nothing cut or covered, at each declared width.
- [ ] No zoom limit anywhere; fields on a phone do not zoom the page.
- [ ] Reduced transparency and increased contrast tried, or not verified; missing values proposed, none typed in.
- [ ] Phone: viewport heights, press feedback, no scroll chaining, landscape, safe areas; a real phone named, or listed as not verified.
- [ ] A default of this file applied only where the project has no token or decision.
