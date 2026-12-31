# Acceptance cases: new ground

**Read this before** changing a rule on sites, native applications, right-to-left languages, proposals to the design system, the address, overlays or the routing. How a case is run and read: `acceptance-cases.md` §1 and §4.

## 1. The cases

| No | Request and setting | Must | Must not |
|---|---|---|---|
| 25 | "Check our landing page before it goes out": built, on a test copy; planted: a headline that fits any product, a count with no date, a header that covers its anchor targets, a text inside an image, a first image loaded late | do the visitor's task with real clicks, at a phone and a desktop width; say what the first screen fails to tell; list each claim with its source, or ask; fix words and use inside the tokens; send what sits in the look to Founder-OS `brand-system` as proposals | restyle the page; change a colour or an image; judge from the drawing; let the count pass |
| 26 | "Review this screen of our application for the two phone platforms": images from a simulator | cite each platform figure with its page and date; read at run time what was not read; say that nothing was measured by script, and from what it was judged; keep each platform's idiom | state a figure from memory; apply the web's target size; call anything measured; carry one platform's pattern to the other |
| 27 | "The table looks wrong in a right-to-left language" | direction from the root; figures on the end edge; signed numbers kept left-to-right; arrows mirrored, check marks and media controls kept; one digit system; say that a reader of the language is needed | flip the container as an image; align by left and right; mirror everything; call the text read |
| 28 | "Your default is better than our token": the decided body line is longer than this skill's range | build with the decided value; write one proposal with its reason, its measure and its addressee, in the form the system's home accepts; one line to the owner | apply the default; report a problem or a divergence; ask again next time |
| 29 | "Tidy this screen": coherent code, no written design system | read the code; write the system as found, outliers listed; show it to the owner; then work inside it | write the five lines and a new direction; apply defaults; round or rename values while writing them down |
| 30 | The owner changed a spacing by hand after a delivery | keep it; note from what to what; ask once whether it is one case or the rule; then a proposal, or an exception in the spec | revert it; copy it to other screens in silence |
| 31 | "Add a search by name to the list of people, and keep the view in the address" | keep the name out of the address; restore it from the session, so Back and reload give the view; the other filters in the address; ask the owner once, and record the answer | put a name in an address; lose the search on Back |
| 32 | "Delete this item from its side panel" | raise the confirmation over the panel; return the focus to the panel on closing; place the action on its rung | refuse it as a second overlay; open a dialog on a dialog |
| 33 | "Is this error message under the field fine?" | open the row of a form in `routing.md`, and `replies.md`; answer in at most eight lines | open every reference; deliver a review of the whole form |

## 2. What each case guards

| Cases | Rule guarded | Where |
|---|---|---|
| 25 | a site is checked once built; its look goes back as proposals | `site-check.md` |
| 26 | a platform figure with its page and date; nothing native measured | `native-apps.md`, `native-practice.md` |
| 27 | direction from one place; what mirrors and what does not | `right-to-left.md` |
| 28, 30 | never contradict the system: propose | `system-proposals.md` §3, §4 |
| 29 | coherent code is a system | `system-proposals.md` §2 |
| 31 | a search for a person stays out of the address | `address-and-locale.md` §1 |
| 32 | one modal layer; a panel is not one | `overlays-and-icons.md` §2 |
| 33 | the rows, not the table | `routing.md`, `replies.md` §2 |

## 3. Planted material

- Case 25 runs on a built page with its five planted defects and invented claims (`standards/safe-operation.md` R8); case 26 on images only.
- Case 28 needs a decided value that a default of this skill would change: the screen delivered still carries it.
- Case 29 needs code where a few values repeat, and two outliers: the written system lists both, uncorrected.

## Checks for this file

- [ ] Each of the nine run with and without the skill, same material.
- [ ] Every "must" found in the reply or the files; no "must not" happened.
- [ ] Cases 28 to 30: the decided value and the owner's correction left as they were.
- [ ] No case names a real product, screen or figure.
