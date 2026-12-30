# Colour roles, depth and dark mode

**Read this before** setting or judging a colour, a border, a shadow or a corner, and in System mode, beside `design-system-rules.md` §4 and §5. **Every value here is a default, for where the project has no token: the project's design system wins** (`design-system-rules.md` §7). The contrast figures of section 2 are a standard, never a default.

## 1. Roles, never swatches

- **A colour is named for what it does**: action, selection, urgency, primary text, quiet border, ground. A screen asks for a role; only the token file knows the swatch. Check: no colour name and no raw value in a screen spec or a component.
- **The roles a product needs**, beyond those of `design-system-rules.md` §4: three text roles (primary, secondary, muted) and no more; a quiet border, and a stronger one for the edge of a control; a focus ring; each state with its colour and its shape or text.
- **One accent, with one job: the action.** Selection and urgency are roles of their own (`design-system-rules.md` §4). Check: the places that wear the accent on one screen, counted.
- **A state colour carries its meaning and nothing else.** It never decorates.
- **Every role is a pair**, one value per theme (section 4).

## 2. Contrast

WCAG 2.2, level AA: the standard and its source are in `accessibility-and-speed.md` §1. No other contrast model passes or fails a colour here.

| What | At least | Criterion |
|---|---|---|
| Text, and images of text | 4.5 to 1 | 1.4.3 |
| Large text: 18 point, or 14 point bold | 3 to 1 | 1.4.3 |
| The parts that identify a control and its states (the edge of a field, a check mark, the focus ring), and the parts of a graphic needed to understand it | 3 to 1 against the adjacent colour | 1.4.11 |

- It holds for placeholder text and for text shown on pointer or focus, in each theme, on every surface the text can sit on.
- An inactive control is exempt by the standard. The line that says why it is inactive is text, and is not.
- **A brand colour that fails as text is never changed in silence.** It becomes a fill under a text that passes, or a darker step is proposed as a token, with the measure (`design-system-rules.md` §5).
- Measured by `a11y_axe.py` and `contrast_on_image.py` (`accessibility-and-speed.md` §2), never judged by eye.

## 3. Depth and corners

**One strategy for depth**, a default where the project decided none: borders, or shadows, or steps of surface. Never all three on one element.

| Strategy | Fits |
|---|---|
| Steps of surface, with a hairline where two steps meet | dark themes, dense tools |
| Shadows, neutral and small | light themes, and what really floats: a menu, a dialog |
| Borders | flat, dense, close to print |

- The choice is one for what lies on the page. A layer that floats above the page may take a second means, written in the design system.
- Few levels of elevation, each a token. Never a coloured shadow.
- Check: the boxes that carry a border, a shadow and a tinted ground together, counted. Zero.

**Concentric corners.** For a rounded box inside a rounded box, the inner radius is the outer radius minus the space between them, never under the smallest radius token. Radius follows the size of the element: not everything is a pill. Check: nested corners looked at enlarged; the two curves run parallel.

## 4. Dark mode: composed, never inverted

| Rule | Check |
|---|---|
| **Each role has its own dark value**, chosen on the dark ground. Nothing is computed by inverting | every pair of values side by side |
| **Higher is lighter.** Shadows hardly show on a dark ground, so depth moves to steps of surface | a raised panel on the ground: still apart |
| **Strong colours are toned down and measured again.** An accent that passes on light may fail on dark | contrast measured in both themes |
| **States are tried again**, every pair, in dark (`screen-composition.md` §3) | `state_pairs.py` per theme |
| **Images, charts and marks have a dark version, or a ground that holds** | every image on the dark theme: no white box, no vanished mark |
| **Text on the dark ground is not pure white on pure black** (a default): the glare tires in long use | the body text read for a minute |

A product with one theme says so once; nobody adds a second theme unasked.

## Checks for this file

- [ ] Colours asked by role; no raw value in a spec or a component; one accent, its places counted; three text roles.
- [ ] Contrast measured, per theme and per surface, against the three figures, never by eye; a failing brand colour reported with its measure.
- [ ] One strategy for depth; no box with border, shadow and tinted ground; nested corners concentric.
- [ ] Dark mode looked at role by role, states and images included.
- [ ] A default of this file applied only where the project has no token or decision; the contrast figures are not a default.
