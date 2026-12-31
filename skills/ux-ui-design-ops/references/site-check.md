# Site check: a site or a landing page, once it is built

**Read this before** reviewing or fixing a public site or a landing page, in Review or Fix loop. **This skill owns the words and the usability of the page that really runs.** The design system and its application to a site, a landing page, social formats and documents belong to Founder-OS `brand-system` (`boundaries.md` §1).

## 1. On the built page, with real clicks

- The check runs on the page as built, on a test copy, at a phone and a desktop width. A drawing is judged as images alone (`review.md` §3).
- First the visitor's task is done: understand, then act. A page that does not say what it is, or whose action fails, blocks the task (`review.md` §4).

## 2. The first screen

| Rule | Check |
|---|---|
| **It says what this is and for whom** | ten seconds, to someone who never saw it: they say what is offered and to whom. With no person, "walked by the model" |
| **One primary action, and it works** | the strong controls on the first screen counted, at each width: one. Clicked: it leads where its words say |
| **The headline fits this product only** | the name test of `generic-signs.md` §10, on the headline |

## 3. The message and the words

| Rule | Check |
|---|---|
| **Each section answers one question of the visitor** | the headings, read in order, tell the offer |
| **A control says the action and its object**, and one action has one wording down the page (`interface-copy.md` §3) | every control read alone; the wordings of the primary action listed |
| **The page reads without its scroll effects.** Nothing needed appears only when a scroll triggers it, or only inside a carousel | reduced motion on, then scripts off: every text and image is there |
| **No text baked into an image.** It cannot be translated, selected, enlarged or read aloud | select all; translate the page in the browser |

What the product is and for whom is never invented here: missing, it is asked of the owner.

## 4. The proof

| Rule | Check |
|---|---|
| **Every count is dated and verified** | each figure listed with its date and a source the owner can show |
| **No invented scarcity or urgency.** A counter or a deadline comes from the real state (`interaction-rules.md` §5) | reload, and return the next day: the same truth |
| **An example is labelled as an example**: sample data, an illustrative screen or quote | each one read |
| **A quote or a customer's mark only from who agreed** | asked of the owner, once |

A claim nobody can check goes to the owner (`generic-signs.md` §6). At closing, the unverified claims are zero.

## 5. The action, the navigation, the forms

- **The action works to its end**, as `forms.md` asks, and success says what comes next.
- **A sticky header never covers an anchor target** (`accessibility-and-speed.md` §1, criterion 2.4.11). Check: every link inside the page followed by keyboard: its heading is in sight.
- **Navigations are real links**; the phone menu works by keyboard; the not-found page is a page of the site (`address-and-locale.md` §1, `structure.md` §3).
- **A banner covers no control.** Legal texts are not written here.

## 6. Media and motion

| Rule | Check |
|---|---|
| **A carousel or a video has controls and a pause**; a video has captions; nothing plays sound by itself | keyboard only: paused, moved, read |
| **Under reduced motion, a still** | the setting on: nothing moves by itself |

## 7. Speed, phone, accessibility

- **The first image is prioritised, sized for its place, in a modern format**, with its dimensions reserved. **Fonts and third-party scripts are checked.** Causes and fixes: `loading-and-speed.md` §1; thresholds: `accessibility-and-speed.md` §4.
- **Phone**: `page-and-settings.md` §3. **Title, headings, skip link, text size, alternatives**: `page-and-settings.md` §1 and §2, `icons-and-images.md` §2.

## 8. Who measures, and what goes back

- **Measured by `app-quality-ops`**: `a11y_axe.py`, `layout.py`, `overlap.py`, `contrast_on_image.py`, `forms_check.py`, `motion_check.py`, its Performance mode. None sees whether the message is clear or a claim true, nor an effect a script ties to scrolling: green is not proof.
- **From `brand-system`**: the tokens, the composition of the page, the image direction: applied, never changed.
- **Back to `brand-system`**: every finding on the look (no calm room for the longest headline, an image too busy under its text), as a proposal with its image and measure (`system-proposals.md` §3). A broken standard is a problem all the same.
- **Fixed here**, in Fix loop, inside the tokens: words, navigation, forms, speed, accessibility.

## Checks for this file

- [ ] Judged on the built page, real clicks, phone and desktop.
- [ ] First screen: what, for whom, one primary action that works.
- [ ] Every figure, quote and mark sourced and dated; no invented urgency; examples labelled.
- [ ] Reads with effects and scripts off; no text in an image; anchors uncovered; media with controls, captions, a still.
- [ ] First image, fonts and third-party scripts checked; speed measured, or said not measured.
- [ ] Findings on the look sent to `brand-system` as proposals; nothing of the look changed here.
