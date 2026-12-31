# The edges of data: scripts, characters, numbers, time

**Read this before** preparing fixtures, writing a screen spec for a field whose content the product does not control, and counting what breaks in Review or Fix loop. It extends the cases of `worst-case-data.md` §1; the choice each field makes for a long value is its §2.

## 1. The limits come from the schema

| Rule | Check |
|---|---|
| **The limits of each field are read from the data schema**: the type, the length, the range, what is required, what the validators accept. The worst case is the limit, never a guess | each field of the screen spec carries its limits and where they were read |
| **"No limit" is itself a finding.** A text with no maximum, a number with no range: reported to whoever owns the schema, as a question. Until it is answered, the screen is designed for a stated maximum, and says so | the fields with no limit, listed |
| **The screen and the schema agree.** A field that accepts on the screen what the schema refuses, or the reverse, is a problem | the limit typed, and the limit plus one |

## 2. The cases

| Case to try | Symptom | Fix |
|---|---|---|
| **Non-Latin scripts**: tall or stacked letters, joined letters, text with no spaces | marks cut at the top or the bottom; a line that never breaks; a fallback face of another size | line height with room; line breaking by the language; a typeface that covers the script, or a proposal for one. Right-to-left: `right-to-left.md` |
| **Emoji and combined characters** | a character cut in half by a truncation; a counter that disagrees with what is seen | truncate and count by what the person sees as one character |
| **Markup characters typed as data**: angle brackets, an ampersand, quotation marks, a line of code | the text shown as markup, or the layout broken | always shown as typed. Where it runs instead, that is a security defect: it goes to `security-audit-ops` |
| **Null and out-of-range numbers**: missing, negative, zero, enormous, too many decimals, not a number | a programmer's word in sight; a bar that runs backwards; "0" for "not entered" | missing is worded (`interface-copy.md` §5); zero, empty and missing are three (`screens-and-states.md` §2); the range is the schema's |
| **The edges of time**: midnight, the end of a month and of a year, the leap day, the day the clocks change, two time zones | an item on the wrong day; a duration off by an hour; "today" that differs for two readers | stored with its zone, shown in the person's, the zone said (`address-and-locale.md` §2); a fixture at each edge |
| **Page size plus one** | the extra item vanishes; a second page of one row with no way back; the pager missing | a fixture of exactly one page, and of one page plus one |
| **The user's own row** | the person can remove or demote themselves by mistake; nothing says which row is theirs | the row is marked; an action on oneself sits on its rung of `dangerous-actions.md` §1, or is absent with its reason |

A case the product can never meet is marked `not applicable`, with the reason.

## 3. Fixtures

- Each case that applies is a fixture in the kit config, beside the worst record of `worst-case-data.md` §3, so the measurer opens it: `overlap.py` finds what is covered and what is cut.
- Invented, never a real person's data (`standards/safe-operation.md` R8). A name in another script is an invented name.
- **Time is fixed in the fixture**, never read from the clock of the day: an edge of time that shows only at midnight is otherwise never seen.
- What `overlap.py` cannot see is looked at: a wrong day, a wrong count, a programmer's word in a visible text (`interface-copy.md` §4).

## Checks for this file

- [ ] Each field's limits read from the schema, with where; every "no limit" listed as a finding.
- [ ] The limit and the limit plus one typed into each field.
- [ ] The seven cases tried on every screen in scope, or `not applicable` with the reason.
- [ ] Truncation and counters by visible character; markup shown as typed.
- [ ] A fixture at each edge of time, with the time fixed; one of a page plus one.
- [ ] The user's own row marked, its actions on their rung or absent with a reason.
- [ ] A default of this file applied only where the project has no token or decision.
