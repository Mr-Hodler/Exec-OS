# Worst-case data

**Read this before** writing a screen spec, preparing fixtures, and counting "texts cut" in Review or Fix loop. `screens-and-states.md` §5 asks for rich, invented data; here are the cases, what each breaks, and the one choice every field makes.

## 1. Symptom, cause, fix

| Case to try | Symptom | Cause | Fix |
|---|---|---|---|
| **A long text in a narrow place** | text cut, with no way to read it | nobody chose what the field does | one of the four choices of section 2, the full value reachable |
| **A long text in a row** | one row grows to several heights; the columns lose their line | the cell wraps freely | clamp or truncate in the cell; the whole value in the detail |
| **A large number** | it pushes its neighbour out, or breaks between two digits | the width was sized on the sample | room for the largest realistic value; tabular numerals; never a break inside a number |
| **A name of two characters** | a chip that looks broken, a target too small to hit | no minimum width | a minimum width, and the target sizes of `accessibility-and-speed.md` §1 |
| **A name of two hundred characters**, with no space | it leaves its box and covers the neighbour | a string that cannot break | the field may break anywhere, or is truncated in the middle |
| **Zero items** | a frame around nothing, a "0" that reads as a fault | the empty state was never designed | the empty and no-result states (`screens-and-states.md` §2) |
| **One item** | a grid made for many looks broken; the text says "1 items" | designed for the middle of the range | the one-item state; plurals by the language (`address-and-locale.md` §3) |
| **Ten thousand items** | the page freezes; "select all" is unclear | the whole list is rendered | paged or virtualised, the count shown (`tables-and-charts.md` §3) |
| **A missing image** | a broken mark, a box that collapses and moves the page | no fallback, no reserved size | reserved dimensions, a neutral fallback carrying the name |
| **A translation 30 to 40 percent longer** (a default, with no source claimed: the longest real language decides) | controls wrap, tabs overflow, the header breaks | sized on the shortest language | sized on the longest; a control grows with its text (`interface-copy.md` §6) |
| **A right-to-left language** | the layout is not mirrored, arrows point the wrong way, signs land on the wrong side of a number | left and right written into the styles | `right-to-left.md` |

A case the product can never meet is marked `not applicable`, with the reason. More cases, and the limits read from the data schema: `data-edges.md`.

## 2. One choice per field

| Choice | For | The full value |
|---|---|---|
| **Truncate at the end** | names and titles on one line: lists, tabs, chips | reached by pointer, by focus and by tap; a tooltip alone is not enough on a phone |
| **Wrap** | what must be read whole: messages, errors, descriptions, the label of a control | always whole; the container grows |
| **Truncate in the middle** | values told apart by their end: a file name, an address, a long identifier | copying gives the whole value |
| **Clamp to n lines** | previews: a description in a card, a comment in a row | "show more", or the detail |

- **The choice is written in the screen spec, per field**, in the Text section: `name: truncate at the end, full on focus and tap`. A field with no choice is a row left empty.
- **Never truncated:** an error, an amount, a legal text, a control's label.
- **What tells two rows apart stays in sight.** Rows that share their first twenty characters are truncated in the middle.
- **A declared truncation with the full value reachable is not a "text cut"** in the closing line (`deliverables.md` §3). An undeclared one is, at any width.

## 3. Fixtures

- Each case is a fixture in the kit config (`screens-and-states.md` §2), so the measurer opens it: `overlap.py` finds what is covered and what is cut.
- **One worst record per object** carries everything at once: the longest name, the largest number, no image, every optional value absent. It sits among ordinary records, where a row that explodes shows.
- Invented, never a real person's data (`standards/safe-operation.md` R8); looked at on every declared width and theme.
- The fixtures go to `app-quality-ops`, and to `product-demo` when a prototype is asked (`hand-overs.md`): a decision taken on tidy data is taken on the wrong screen.

## Checks for this file

- [ ] The eleven cases, and those of `data-edges.md`, tried on every screen in scope, or `not applicable` with its reason.
- [ ] Every field has one of the four choices, written in the spec.
- [ ] Every truncated value reached by pointer, focus and tap; nothing that must be read whole is truncated.
- [ ] The worst record is a fixture in the kit config, invented.
- [ ] A default of this file applied only where the project has no token or decision.
