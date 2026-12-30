# Native mobile applications: the platforms' own rules

**Read this before** designing, reviewing or fixing a screen of a native iOS or Android application. The flows, the states, the roles, the words, the decisions and the loop of this skill hold as everywhere. **The platform decides components, navigation and gestures.** Rules of practice: `native-practice.md`.

## 1. What was read, and what was not

- **Read at the platforms' official pages on 2026-12-30**: the rules of section 2, each with its page. A figure is never restated without its page and date, and one the work depends on is read again at its page, with the new date: the pages change.
- **Not read at the source**: Apple's pages on typography and on navigation; all of Material Design 3, whose site could not be fetched. For these, and for anything not in section 2, **the platform's official page is read at run time**. Nothing is stated from memory; what was not read is said in the reply.

## 2. The official rules

"Apple HIG" is Apple's Human Interface Guidelines; "Android" is the Android developers site.

| Group | Rule | Page, read 2026-12-30 |
|---|---|---|
| Layout | by size class, never by device or orientation; the same functions at every size; safe areas respected | Apple HIG, Layout |
| Layout | window widths: compact under 600 dp, medium up to 840, expanded up to 1200 | Android, Use window size classes |
| Touch | a hit region of at least 44 by 44 pt: design to this | Apple HIG, Buttons |
| Touch | 28 pt is the least a control may ever be, never the target; about 12 pt of padding around bezelled controls, 24 otherwise | Apple HIG, Accessibility |
| Touch | at least 48 by 48 dp | Android, Make apps more accessible |
| Type | 17 pt by default, 11 pt at the least; text enlarges to at least 200 percent; rows grow, and items side by side stack | Apple HIG, Accessibility and Layout |
| Contrast | 4.5 to 1 up to 17 pt; 3 to 1 from 18 pt, or bold | Apple HIG, Accessibility |
| Contrast | 4.5 to 1 under 18 sp, or bold under 14 sp | Android, Make apps more accessible |
| Dark mode | not inverted; elevated surfaces lighter; no appearance switch inside the application | Apple HIG, Dark Mode |
| Navigation | a tab bar is for sections, never for actions; always visible; tabs never disabled; no overflow | Apple HIG, Tab bars |
| Back | a Back button, with the edge swipe as a shortcut | Apple HIG, Gestures |
| Gestures | the standard ones keep their meaning; a custom one is never the only way | Apple HIG, Gestures |
| Haptics | system patterns, by their documented meaning; short, optional, never the only signal | Apple HIG, Playing haptics |
| Motion | under Reduce Motion: fades, tighter springs, no blur transitions | Apple HIG, Accessibility |
| Permissions | asked at the moment of use; a specific purpose sentence; a screen shown before the system prompt has one button, and it is not named "Allow" | Apple HIG, Privacy |
| Store | privacy details are required at submission; a misleading screen before a tracking prompt is rejected | Apple HIG, Privacy |

## 3. How these meet the rest of the skill

- **Order.** The project's design system, then the platform, then a default of this skill. Where the project's system goes against a platform rule, that is a proposal with the page as its reason (`system-proposals.md` §3); against a rule the store enforces, a problem.
- **Targets and contrast.** In a native application the platform's figures apply. The figures of `accessibility-and-speed.md` §1 and `colour-and-depth.md` §2 are for the web. No figure is converted from one unit to another.
- **Case, components, sheets, alerts**: the platform's (`type.md` §1). The ladder of `dangerous-actions.md` §1 and the words of a confirmation stay.
- **Permissions and first run** are steps of the flow (`flow-file.md` §2, `structure.md` §3).
- **Dark mode, motion, gestures**: `colour-and-depth.md` §4, `motion-and-speed.md`, `gestures.md`.

## 4. Nothing here is measured by script

The scripts of `app-quality-ops` open a browser: none measures a native screen. Every rule is checked by hand, on a device or a simulator, and the reply says which, with the system version. Images from a simulator are judged as images alone (`review.md` §3). Real devices not used are listed as not verified.

## Checks for this file

- [ ] Each platform figure cited with its page and its date; none from memory.
- [ ] What section 2 does not hold was read at the official page at run time, or said not read.
- [ ] Size classes, never devices; the same functions at every size.
- [ ] Targets, type and contrast against the platform's figures, on each platform.
- [ ] Permissions asked at the moment of use, with a purpose; no screen that pushes the system prompt.
- [ ] Nothing called measured; the device or simulator named; real devices not used listed.
- [ ] A decided value of the project that goes against a platform rule proposed, never overridden.
