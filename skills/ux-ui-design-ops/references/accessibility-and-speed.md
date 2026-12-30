# Accessibility, widths and speed

**Read this before** specifying or reviewing any screen, and before writing the word "accessible" or "fast" anywhere. The thresholds here are standards read at their source on 2026-12-27; a claim about them is cited with its link, and re-read when the work depends on a detail.

## 1. The reference: WCAG 2.2, level AA

WCAG 2.2 is a W3C Recommendation of 5 October 2023. Source: [What's new in WCAG 2.2, W3C](https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/). New in 2.2 and relevant to flows and screens:

| Criterion | Level | What it asks of the design |
|---|---|---|
| 2.4.11 Focus Not Obscured (Minimum) | AA | the focused element is never fully hidden by a fixed bar or a panel |
| 2.5.7 Dragging Movements | AA | whatever is done by dragging can be done without it |
| 2.5.8 Target Size (Minimum) | AA | targets of at least 24 by 24 CSS pixels, with the listed exceptions |
| 3.2.6 Consistent Help | A | help in the same place on every page |
| 3.3.7 Redundant Entry | A | nothing already given is asked again in the same process |
| 3.3.8 Accessible Authentication (Minimum) | AA | signing in without a memory test |

- **A 44 px target is a good project threshold. It is declared as the project's** (`project_thresholds` in the project file), never as AA.
- `design:accessibility-review` is on WCAG 2.1 and lists 44 px among AA criteria: it is a grid, not copied as it is.
- **Contrast** (1.4.3 and 1.4.11, AA since earlier versions): figures in `colour-and-depth.md` §2. Source: [Understanding WCAG 2.2, W3C](https://www.w3.org/WAI/WCAG22/Understanding/), read 2026-12-30.

## 2. What every screen covers, and who measures

| Point | Measured by |
|---|---|
| Everything done by pointer is done by keyboard, in reading order, with no trap | `layout.py focus`, then by hand |
| Focus visible, never covered | `layout.py focus` |
| Contrast, also on images and gradients | `a11y_axe.py`, `contrast_on_image.py` |
| Target size and spacing | `a11y_axe.py`, then the eye on the phone |
| An alternative to dragging | by hand |
| A closed panel is not reachable with Tab | by hand |
| Names for screen readers; states announced | `a11y_axe.py`, then a person with a screen reader |
| Reduced motion respected | `motion_check.py`, then by hand |
| Reflow at a narrow width and at zoom | `layout.py reflow` |
| The page and the person's settings: title, headings, skip link, focus after a change of view, text size, zoom | `page-and-settings.md` |
| Text alternatives for images | `icons-and-images.md` §2 |

The scripts are those of `app-quality-ops` (`app-quality-ops/references/visual-checks.md`, `app-quality-ops/references/craft-checks.md`).

**"Accessible" is never written after one automatic check.** The line says what was checked, by which means, and what was not: a screen reader used by a person, real devices.

## 3. Widths, clicks and touch

The widths are the `viewports` of the kit config. A project that declares one phone and one desktop adds two more of each.

| Rule | Check |
|---|---|
| **A control added to a header makes the header checked again** | three phone widths and three desktop widths: nothing cut, nothing pushed out |
| **A cut entry is not only a phone problem** | the same widths, with the longest names in every language |
| **Real clicks and taps.** A test that opens a panel from code is green while no click opens it | the share of clicks that land, on a sample of real targets |
| **A small movement of the hand is still a click**, and the touch area is larger than the visible mark | a click with a slight shift, on the phone and with a pointer |

## 4. Speed is design

Core Web Vitals, "good" at the 75th percentile of page views. Source: [Defining the Core Web Vitals thresholds, web.dev](https://web.dev/articles/defining-core-web-vitals-thresholds), last updated 2025-05-07.

| Measure | Good |
|---|---|
| Largest Contentful Paint | at most 2,500 ms |
| Interaction to Next Paint | at most 200 ms |
| Cumulative Layout Shift | at most 0.1 |

- **Load what is being looked at; show something useful at once.** Causes, fixes and the loading indicator: `loading-and-speed.md`.
- **Measure on a slow network**, on the phone width. The measure is `app-quality-ops/references/performance.md`.
- **The threshold is never raised to pass.**
- A measure on the test copy is not the 75th percentile of real page views: the line says which one it is.

## 5. Native applications

`native-apps.md`: the platforms' own figures, each with its page and the date read. The figures of section 1 are for the web.

## Checks for this file

- [ ] WCAG 2.2 AA cited with its link; the project's own target threshold declared as the project's.
- [ ] Each point of section 2 marked measured, checked by hand, or not checked; "accessible" written only with what was checked and what was not.
- [ ] Headers and menus tried at three phone and three desktop widths, longest names; interactions proven by real clicks, with a slight movement.
- [ ] Speed measured on a slow network against the three thresholds, none raised.
- [ ] Native: the platform's figures, from `native-apps.md`, never those of section 1.
