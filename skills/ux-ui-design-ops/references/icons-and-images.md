# Icons and images

**Read this before** choosing, placing or reviewing an icon or an image, and before writing a text alternative. **A default here applies only where the project has no token or decision** (`design-system-rules.md` §7): the family, the sizes and the weight of the icons are the design system's.

## 1. Icons

| Rule | Check |
|---|---|
| **One family and one weight**, at the sizes of the design system | the icons of a screen side by side: one hand drew them |
| **An icon alone only for the few everybody knows**: close, search, add, menu, back. Every other one goes with its word. The product's own notions have no known picture | cover the words: a person new to the product names each icon. Each one missed gets its word |
| **Never an emoji as an icon.** It changes with the device and ignores the theme and the colour roles | search the visible strings for emoji |
| **An icon-only control has a name for assistive technology**, in the words of its tooltip, and the target size of `accessibility-and-speed.md` §1 | `a11y_axe.py`, then a screen reader |
| **A decorative icon is hidden from assistive technology** | read the screen with a screen reader: no stray picture named |
| **An icon takes the colour of its text role.** It gets its own colour only when it carries a state, with its word | icons with a colour of their own, counted |
| **One icon, one meaning, everywhere** | the icons listed with their meanings: none has two, no meaning has two icons |
| **Icons sit in one column**, in a box of fixed width, at a fixed distance from the word (`hierarchy-and-layout.md` §2) | a line drawn through a list of entries |
| **An icon that adds nothing goes.** One before every title is decoration (`generic-signs.md` §4) | remove it: is anything lost? |
| **A directional icon is mirrored in a right-to-left language**; a check mark, a clock and media controls are not (`right-to-left.md` §2) | back and next, in that language |

A missing icon is proposed in `system-gaps.md`, from the design system's family; none is borrowed from another.

## 2. Images

| Rule | Check |
|---|---|
| **Every image carries a text alternative** that says what the image tells in this place, never what it looks like in general | cover the image and read the alternative: is anything lost? |
| **A decorative image has an empty alternative**, so assistive technology passes over it | read the page with a screen reader: no file name, no "image" with nothing after |
| **An image that acts** (a link, a control) says where it leads or what it does | each one read alone |
| **A chart or a diagram has a short alternative and its figures nearby** (`charts-and-maps.md` §2) | the figures reached without the image |
| **No text baked into an image**: it cannot be translated, selected, enlarged or read aloud (`site-check.md` §3) | select all on the page |
| **Dimensions reserved; a neutral fallback when the image is missing** (`worst-case-data.md` §1, `loading-and-speed.md` §1) | the fixture with no image: nothing jumps, nothing looks broken |
| **A dark version, or a ground that holds** (`colour-and-depth.md` §4) | every image on the dark theme |
| **Text on an image only with a veil from the design system** (`screen-composition.md` §4) | `contrast_on_image.py` |

Photographs, illustrations and how they are made belong to the brand (Founder-OS `brand-system`): what is found wrong in them goes back as a proposal (`system-proposals.md` §3).

## 3. Who measures

`a11y_axe.py` of `app-quality-ops` finds an image with no alternative and a control with no name. It never finds a wrong alternative, a decorative image that is announced, or an icon nobody understands: those are read by a person, with a screen reader where one is at hand, and said "not verified" where none was. The craft checks see nothing of icons (`app-quality-ops/references/craft-checks.md`).

## Checks for this file

- [ ] Icons of one family and weight; no emoji.
- [ ] Each icon alone is one everybody knows; each icon-only control has its name and its target size.
- [ ] One icon per meaning, in one column, in the colour of its text; directional ones mirrored right-to-left.
- [ ] Every image: an alternative that says what it tells here, or an empty one when decorative.
- [ ] No text in an image; dimensions reserved; a fallback; a dark version or a ground that holds.
- [ ] Alternatives read by a person, never taken from a green automatic check.
- [ ] A default of this file applied only where the project has no token or decision.
