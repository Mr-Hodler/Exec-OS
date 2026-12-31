# Right-to-left languages

**Read this before** specifying, reviewing or fixing any screen that will be read in a right-to-left language, and before preparing its fixtures. Locale, plurals and formats: `address-and-locale.md`. The sizes given here are defaults, for where the project has no token or decision (`design-system-rules.md` §7).

## 1. Direction comes from one place

| Rule | Check |
|---|---|
| **`dir` and `lang` on the root**, and on any part written in another language | the page source, and a quoted passage in another language |
| **Direction comes from `dir` alone, never from alignment rules.** Layout is written by start and end; no left or right in a style | switch `dir` on the root of the test copy: the whole layout mirrors with no other change. Left and right searched in the styles: zero, or each listed with its reason |
| **A whole container is never flipped as an image.** Mirroring by a transform turns the text and the pictures inside it over | a flip transform searched in the styles |

## 2. What mirrors, and what does not

| Mirrors | Does not mirror |
|---|---|
| the layout, the order of columns, the navigation, where a panel opens | media controls: play, forward, the time line |
| directional icons: back, next, a chevron (`icons-and-images.md` §1) | a clock; a check mark |
| progress bars, sliders and steppers: **they fill from the right** | logos |
| the end edge of a number column: it is now the left (`tables-and-charts.md` §1) | real objects and photographs |

Check: every screen in scope opened in the right-to-left language, beside its left-to-right twin; each icon and each bar named as mirrored or kept, with the reason.

## 3. Mixed text and numbers

| Rule | Check |
|---|---|
| **Mixed text is isolated.** A name, a code or a number in the other direction never reorders its neighbours | a sentence holding a Latin name and a figure: the order reads right; the punctuation stays at its end |
| **Signed numbers stay left-to-right**: the sign stays before its figure | a negative amount and a percentage, in a sentence and in a cell |
| **Email, address and code inputs stay left-to-right**, aligned to the end edge | each one typed in |
| **One digit system per screen**, by the locale, through the platform's formatter (`address-and-locale.md` §2) | the digits on one screen, compared |
| **A paragraph aligns by its own language.** Text a person wrote takes its direction from its first strong letter | a Latin paragraph in a right-to-left page, and the reverse |

## 4. Arabic script

| Rule | Check |
|---|---|
| **No letter spacing, no italic.** The letters join: spacing breaks the word, and the script has no italic | the styles of every text role, in that language |
| **A larger size and line height** than the Latin of the same role (a default) | marks above and below the letters: none cut, none touching the next line |
| **Beside Latin capitals, about 2 points larger** (Apple Human Interface Guidelines, Right to left, read 2026-12-30) | the two scripts on one line, compared |
| **A typeface drawn for the script**, never a fallback picked by the device. It is the brand's choice: a missing one is a proposal to Founder-OS `brand-system` | the rendered family, read in that language |
| **Its own punctuation**: the comma, the question mark, the quotation marks of the language | the visible strings searched for Latin punctuation |

## 5. Data and search

- **Joiners are preserved.** The invisible characters that join or part letters are stored, shown, and never removed by trimming or truncating (`worst-case-data.md` §2).
- **Letter variants are equal in search**: the forms of one letter find each other, as accents do (`address-and-locale.md` §2).
- **Local calendars**: a date is shown in the calendar of the locale, through the platform's formatter, never converted by hand.

## 6. Who measures, and who reads

- `table_numbers.py` of `app-quality-ops` measures the end edge of figures, right-to-left included. `overlap.py` and `layout.py` run with the language added to `languages` in the kit config. Nothing measures what mirrors, the mixed text or the script.
- **A model that does not read the script says so.** A reader of the language looks at the screens, or "read by a native reader" is listed as not verified.
- In a native application the platform mirrors much itself: its page is read at run time (`native-apps.md` §1).

## Checks for this file

- [ ] `dir` and `lang` on the root; `dir` switched on the test copy mirrors everything; no left or right in the styles.
- [ ] Each icon and bar named as mirrored or kept; no container flipped as an image.
- [ ] Mixed text isolated; signed numbers, emails, addresses and codes left-to-right; one digit system.
- [ ] Arabic script: no letter spacing, no italic, room above and below, a typeface for the script, its punctuation.
- [ ] Joiners kept, variants found in search, the local calendar shown.
- [ ] A reader of the language looked, or it is listed as not verified.
- [ ] A default of this file applied only where the project has no token or decision.
