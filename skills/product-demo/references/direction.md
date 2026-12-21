# Direction: a deck that ends in decisions

Read when the mode is Direction, before laying out chapters and pages. The keys are in `references/data-schema.md`.

## What the deck is

A paged deck: arrows, dots, a counter that opens the index, the page number in the address, keyboard arrows. Each page shows the product, the topic and the month, its position in the chapter ("A · Strategy · 3 / 4"), and the stamp. It prints one page per sheet.

It is **internal by default** (`standards/safe-operation.md`, R3): it holds options not taken, objections by role and figures that are still estimates.

**The stamp.** `draft` until every blocking question of the intake is answered and every objection is `answered` or `moved`; then `final`.

**What a deck does not take from the other modes.** Its screens are drawings: a deck has no assets, no camera and no cursor, and is not rendered to video. A proposed flow that needs to be seen moving is a clip of a `planned` feature, stamped as a concept (`references/clips.md`), shown beside the deck. A deck decides which product to build; once that is agreed, two ways of building it are compared by trying them, in a prototype with variants (`references/prototype.md`). The status words on a page are the engine's own, in the language of the page: `labels` translates the rest.

## Structure

1. **One question.** The cover's title is the question the meeting answers, written as a question. Two lines under it say what the deck does and what it does not (nothing here is built, every screen is a drawing).
2. **Chapters with a letter and a name**, three to five. Each carries the decision it asks in two or three words: decide direction, pick a side, approve, agree the order. The cover shows them as cards; a card opens its chapter.
3. **Each chapter ends in its decision.** The pages before it give what is needed to decide.
4. **Twelve to twenty-five pages**, one idea each, under a headline that is a statement.

A later chapter never reopens an earlier decision: it says which one it assumes.

## The page kinds

| Kind | Use it for | Rules |
|---|---|---|
| `cover` | the question and the chapters | first page, only one |
| `text` | where we are: a few paragraphs, up to three figures | every figure with its source or its basis |
| `compare` | two or three options across the same dimensions | a row whose figures are directional is marked `estimate`; the footnote says which, where they come from and what sizes them before the decision is final |
| `objections` | what was said against | below |
| `patterns` | how other products do it | below |
| `options` | two to four ways forward | each with what it gains and what it costs, never empty; at most one recommended, and the note says on what the recommendation rests |
| `screens` | a proposed flow, two to five wireframes read left to right | a caption each saying what the user does or learns, one accent per screen; the page carries a status, usually `designed` |
| `decision` | what is asked | below |
| `roadmap` | what ships first | in order, each piece with what it earns; no date unless `date_owner` names who owns the dates |

`pick` on a compare page highlights the column the authors lean to: use it only when the deck has a view.

## The decision page

Five things, all required:

- **`ask`**: what is asked, in one or two sentences, with what it closes ("The other one stops, it is not kept warm").
- **`of`**: who decides, by role.
- **`by`**: by when. A date only as its owner stated it; otherwise the event ("the planning session").
- **`options`**: the two to four answers on the table, one line each.
- **`default`**: what happens if nobody decides. It turns "let us think about it" into an option with a cost.

Number the decisions in their titles, so the minutes can refer to them.

## Objections

List what was actually said, in the words it was said, with who said it by role (sales, operations, an investor), never by name. They come from real conversations (Founder-OS `interviews-testing-ops`, notes the owner supplies), never invented to be knocked down. The strongest goes first.

- **`answered`**: with the answer, and its evidence when the answer is a fact. An answer resting on a figure needs the page's source.
- **`open`**: no answer yet, with `who` must confirm and with what ("operations lead, with the repair cost of the pilot"). Open objections are the agenda of the meeting.
- **`moved`**: belongs to another chapter, named in `chapter`.

An objection with no answer is never dropped to make a page look settled.

## Patterns and their sources

A patterns page shows how other products solve the same step, two to six cards. Each card:

- a **wireframe** drawn from grey blocks, with the one element that is the pattern in the accent. No real screenshot, no logo, no copy of another product's wording;
- a **title** naming the pattern as a thing ("Deposit hold"), and one line saying what it does for the user;
- **how many** products do it out of how many were looked at ("5 of 9 products"), and **which**, as small tags.

The page carries one `source` and `checked`: what was read (store listings, help pages, public documentation) and the month it was checked. Products are named only from what they publish; nothing comes from behind a login. Where Founder-OS `market-intel-gap` holds the competitor set, names and date come from it and are not searched again.

A pattern is evidence of what users already know, not an argument that it suits this product.

## Figures in a deck

A figure is sourced, an `estimate` (the footnote says from what), or absent. A range is better than a false point. A figure that would change the decision if wrong is named in the footnote with what would size it: a third pilot, a paid test, a quote.

The deck closes on a page the engine adds: the numbered list of every source its pages name; a page carries only the numbers.

Last check: the headlines alone should tell the argument, and the decision pages alone should tell someone who missed the meeting what was asked.
