# Type

**Read this before** setting or judging any text style: a size, a weight, a case, a line length, the figures in a table. **Every value here is a default, for where the project has no token or decision: the project's design system wins** (`design-system-rules.md` §7). The typeface itself belongs to the brand (Founder-OS `brand-system`, Identity mode): this file is about how type is used.

## 1. The rules

| Rule | Default where the project has none | Check |
|---|---|---|
| **A scale by ratio, from the design system.** Never a size made up for one screen | one ratio, a handful of steps | the sizes rendered, listed (`computed_tokens.py`): each is a step |
| **Body lines of readable length, as a range by width** | roughly 45 to 75 characters on a desktop width, 35 to 60 on a phone | a full line counted, at each declared width |
| **Sizes in relative units**, so the text size the person set is followed (`page-and-settings.md` §2) | relative | the browser's text size raised: every text grows |
| **A small number of weights** | two, a third for rare emphasis | the weights rendered, listed |
| **Tabular numerals wherever numbers are compared**, or change in place: tables, totals, timers, counters. The tabular figures of the project's own typeface first; a monospaced face only where the design system has one | on | a column of figures: the digits stack (`table_numbers.py`); a changing number does not shake |
| **One format for one kind of value** on a screen: decimals, separators, units (`address-and-locale.md` §2) | by the locale | two figures of the same kind, compared |
| **Case decided once by the project**, recorded as a decision, for titles, controls, labels and menu entries. In a native application the platform's convention decides, where the project has none (`native-apps.md` §3) | sentence case | a label in another case, searched |
| **No all-capital labels** | none | the visible strings searched |
| **No decorative numbering** ("01", "02") unless there is a real sequence | none | each numbered thing: would another order be wrong? |
| **Headings balanced**, never one orphan word on the last line | balanced wrapping | each heading, at every width, in the longest language |
| **Emphasis in one way**, used little: never weight, italic and colour at once | weight | the stressed words of a screen, counted |
| **Small text is never tightened**; the line height grows as the size shrinks | normal letter spacing | the smallest text read on a phone |

## 2. Type roles

A screen asks for a role, never for a size: page title, section title, body, label, figure, caption. Each role is one step of the scale with one weight, written in the design system. Check: no size and no weight in a screen spec, only roles.

- **A level is made from size, weight and colour together** (`hierarchy-and-layout.md` §1). A heavier weight alone, on every heading, flattens the page.
- **One family for the interface**, and at most one partner with a stated role: figures, or large titles. A second family for variety is decoration.
- **A role that is missing is proposed** in `system-gaps.md`, with where it is needed (`design-system-rules.md` §2).

## 3. Where the project decided otherwise

Capitals on a label, a heavy weight on key figures, a tighter display title: where the design system or a numbered decision has it, it stays, and it is not reported (`direction-and-passes.md` §1). What never yields is the standard: text keeps its contrast (`colour-and-depth.md` §2) and its reflow at zoom (`accessibility-and-speed.md` §2), whatever the style. A default that looks better than a decided style is a proposal, never a change (`system-proposals.md` §3). Another script has rules of its own: `right-to-left.md` §4.

## 4. In the screen spec

The Text section carries the real words, each with its type role, and the choice each field makes when the value is long (`worst-case-data.md` §2). A heading is tried with its longest real text before the size is settled: the length of the words decides the size of the type (`direction-and-passes.md` §4).

## Checks for this file

- [ ] Sizes and weights listed from the rendered page: each a step of the scale, few weights.
- [ ] Body lines counted at each declared width, against the range for that width; sizes relative.
- [ ] Figures tabular wherever compared; one format per kind of value.
- [ ] Case as the project decided; no all-capital label; no decorative numbering.
- [ ] No orphan word in a heading, at any width, in the longest language.
- [ ] The spec asks for type roles, never for sizes.
- [ ] A default of this file applied only where the project has no token or decision, and said as a default; a decided style was left alone.
