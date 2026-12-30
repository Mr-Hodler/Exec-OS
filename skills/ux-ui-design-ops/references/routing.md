# Routing: which references to open

**Read this before** opening any other reference. Find the row of the request, and the row of each thing the screen holds; open those files and no others. A question about one control is one row and at most eight lines of reply (`replies.md` §2).

## 1. The table

The last column names the check of `app-quality-ops` that measures part of the row. "None" means the eye and the hand.

| The request, or the thing on the screen | Mode | Open | Measured by |
|---|---|---|---|
| "design the flow", a new function, a confusing path | Flow | `flows.md`, `flow-file.md`, `interface-copy.md` | none: `scripts/check_flows.py`, then the walk |
| menus, navigation, where things live, a first run | Structure | `structure.md`, `interface-copy.md` | `route_coverage.py` |
| a new screen, or one to rebuild | Screen | `screens-and-states.md`, `screen-composition.md`, `hierarchy-and-layout.md`, `worst-case-data.md` | `overlap.py`, `layout.py`, `state_pairs.py`, `shown_logic.py` |
| "I do not get this page", "too full", "more intuitive" | Redesign | `redesign.md`, `hierarchy-and-layout.md`, `screen-composition.md` | none: `scripts/before_after.py` shows it |
| "it looks generic", "made by a machine" | Redesign | `generic-signs.md`, `direction-and-passes.md`, `redesign.md` | `visual_review.py` |
| "how is this screen", one control | Review | `review.md`, and the row of that thing | that row's |
| a release, "check the design" | Review | `review.md`, `accessibility-and-speed.md`, `deliverables.md`, and the rows of what the screens hold | a full round, `round_close.py` |
| "fix everything", "until it is perfect" | Fix loop | `fix-loop.md`, `direction-and-passes.md`, `review.md` | every script, each round |
| design, system and code disagree; the system lacks the software part | System | `design-system-rules.md`, `divergences.md` | `token_sources.py`, `computed_tokens.py`, `design_parity.py` |
| "your default is better than our token"; "use a nicer colour than our brand's"; no written system; the owner corrected by hand | System | `system-proposals.md`, `design-system-rules.md` | none: `scripts/check_proposals.py` reads the rows |
| a form, a sign-in, a field | any | `forms.md`, `fields.md`, `interface-copy.md` | `forms_check.py` |
| a delete, or another action that cannot be undone | any | `dangerous-actions.md`, `interaction-rules.md`, `overlays-and-icons.md` | `danger_actions.py` |
| a table, a list | any | `tables-and-charts.md`, `worst-case-data.md`, `data-edges.md` | `table_numbers.py`, `state_pairs.py` |
| a chart, a map | any | `charts-and-maps.md`, `colour-and-depth.md` | none |
| an animation, a transition, a gesture | any | `motion-and-speed.md`, `gestures.md` | `motion_check.py`; a gesture: none |
| a dialog, a panel, a menu, a tooltip | any | `overlays-and-icons.md`, `icons-and-images.md` | `overlay_focus.py` |
| an icon, an image | any | `icons-and-images.md`, `colour-and-depth.md` | `a11y_axe.py`: a missing name only |
| colour, contrast, dark mode, depth | any | `colour-and-depth.md`, `design-system-rules.md` | `a11y_axe.py`, `contrast_on_image.py` |
| type: a size, a line length, case | any | `type.md`, `hierarchy-and-layout.md` | `computed_tokens.py` |
| words, filters, Back, a search, dates, plurals | any | `interface-copy.md`, `address-and-locale.md` | `i18n_keys.py` |
| a slow screen, a loading state | any | `loading-and-speed.md`, `accessibility-and-speed.md` | its Performance mode |
| keyboard, focus, text size, zoom, the web on a phone | any | `accessibility-and-speed.md`, `page-and-settings.md` | `a11y_axe.py`, `layout.py` |
| a site or a landing page, once built | Review, Fix loop | `site-check.md`, `interface-copy.md`, `page-and-settings.md`, `loading-and-speed.md` | as `site-check.md` §8 lists |
| a native application | any | `native-apps.md`, `native-practice.md`, `gestures.md` | none: no script opens a native screen |
| a right-to-left language | any | `right-to-left.md`, `address-and-locale.md`, `icons-and-images.md` | `table_numbers.py`: the end edge only |
| a question for the owner, a decision, the reply | any | `replies.md`, `decisions-and-owner.md`, `prototype-hand-over.md` | none |
| a request that may belong elsewhere; a site's look; work for a neighbour | any | `boundaries.md`, `platforms-and-limits.md`, `hand-overs.md` | none |
| the first run on a project; where files live | any | `project-file.md`, `deliverables.md` | none |
| changing a rule of this skill | none | `acceptance-cases.md`, `acceptance-cases-craft.md`, `acceptance-cases-ground.md` | none |

## 2. Reading it

- **One row for the request, one for each thing on the screen.** A delete in a table opens two rows, not the table.
- **`replies.md` is read before every reply**, whatever the row.
- **A measured check proves part of its row.** The craft file says what its check cannot see, and that part is tried by hand (`hand-overs.md` §3).
- **A file not named in the row is opened only when the open one sends there** for the case in hand.
- A row that names four files does not ask for four answers: the reply stays the size of the request.

## Checks for this file

- [ ] The rows of the request and of each thing on the screen found before any other reference was opened.
- [ ] No reference opened that no row, and no open file, called for.
- [ ] The measured check of each row called, or said not run; what it cannot see tried by hand.
- [ ] The reply kept to the size of the request.
