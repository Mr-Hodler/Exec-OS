# Screen composition: rules, checks and who measures

**Read this before** composing a screen, changing a header or a panel, or judging one in Review. Each rule comes from a defect that a green automatic run did not see. The measurer named is a script of `app-quality-ops` (`app-quality-ops/references/scripts-guide.md`): it is called, never copied.

## 1. Phone and desktop

| Rule | Check | Measured by |
|---|---|---|
| **The phone is its own composition**, designed together with the desktop at the project's phone width, never the desktop shrunk | no title, text or control covered by another block | `overlap.py`, and the eye |
| **A ceiling on the height before the content** on a phone | pixels of header and controls before the first content, against the threshold | `layout.py fold` |
| **A control added to a header makes the header checked again** | every width of `viewports`, longest names | `accessibility-and-speed.md` §3 |
| **In a phone browser**: viewport heights, press feedback, no scroll chaining, landscape, safe areas | `page-and-settings.md` §3 | a real phone, or not verified |

## 2. Reading and acting

| Rule | Check | Measured by |
|---|---|---|
| **Read first, then edit.** The summary in sight; editing in a panel or a page apart. A long form where an overview was meant is a defect | the screen answers its question without scrolling a form | design parity, and the eye |
| **Actions depend on the state.** In a row the main action; the rest in the detail | no action offered on a state that does not allow it | `shown_logic.py` |
| **What can be chosen stands out, what cannot recedes** | the eye lands on what is available | the eye |
| **One element wins** (`hierarchy-and-layout.md` §1) | the squint test, at every width | the eye |
| **In a work tool the patterns stay familiar.** A known task is done the known way; novelty goes to what only this product does | a newcomer does a common task without being shown | by hand |

## 3. States that read apart

| Rule | Check | Measured by |
|---|---|---|
| **States differ by colour and by shape or text** | each pair apart, also with the colour deficits simulated | `state_pairs.py` |
| **A change of state is tried on every pair and in every context**: chip, bar, key, chart, any graphic view. Fixing one pair can make another collide | all pairs run again after the change | `state_pairs.py`, and the eye |

## 4. Text, images, values

| Rule | Check | Measured by |
|---|---|---|
| **Text on an image only with a veil from the design system**, one that holds on any image | contrast on the worst pixels, each theme and language | `contrast_on_image.py` |
| **Technical values become words**, in every language and every place: tables, print, embedded pages | no raw code, zero or internal name in sight | `interface-copy.md` §5, and the eye |
| **The interface asserts nothing false when a value is missing** | each field seen with its value absent | the eye |
| **Uncomfortable data**: the cases of `worst-case-data.md` | nothing cut, stuck together or out of line | `overlap.py`, and the eye |

## 5. Panels and floating parts

| Rule | Check |
|---|---|
| **With a side panel open, the view below changes shape**, it is not squeezed | panel open at every width: no cell wrapped into a column of words |
| **What floats reserves its space** | the last row is readable and clickable under a fixed bar |
| **The field in use takes precedence over the space** | text being typed is always visible |

## 6. The work home and the system pages

- A work home answers "what do I do today?" (`structure.md` §3).
- A page that says not found, no longer available or no permission is a screen of the product: its header, its language, a way on. Route coverage lists them.

## 7. Tokens in the right place

A token that exists can still be in the wrong place. The context rules live in `tokens.rules` of the kit config, and `computed_tokens.py` reads the rendered style (`design-system-rules.md` §3).

## 8. After any retouch

**A visual cleanup can break an interaction.** After every change, however small: the click tests of the touched screen run again, the screen and its neighbours are looked at, and the far tests that look for the old controls are searched before closing (`fix-loop.md` §4).

## 9. When the measurer is missing

A rule whose script is not installed is checked by eye and reported as checked by eye. "Measured" is written only beside a measure that ran (`fix-loop.md` §2).

## Checks for this file

- [ ] Phone composed with the desktop; nothing covered; header within its ceiling.
- [ ] The screen answers its question before any form; actions follow the state.
- [ ] Every pair of states apart, in every context where the state appears.
- [ ] Text on images measured; no raw value; nothing false with a value missing.
- [ ] Panel open and fixed bars tried at every width.
- [ ] Each rule marked measured or checked by eye, never assumed.
