# Tables, lists and charts

**Read this before** specifying, reviewing or fixing a table or a list of records. Whether the numbers are true is `interaction-rules.md` §5; here is how they are laid out. Charts and maps: `charts-and-maps.md`. A default here applies only where the project has no token or decision (`design-system-rules.md` §7).

## 1. Columns and numbers

| Rule | Check |
|---|---|
| **Numbers aligned to the end edge, in tabular numerals, with the same decimals down the column.** The end edge is the right in a left-to-right page and the left in a right-to-left one (`right-to-left.md` §2). Text starts at the start edge; a header aligns as its column | a column read from the top: the digits stack |
| **The unit lives in the header**, once, never in every cell. Two units in one column are two columns | each header of figures read |

## 2. Rows

| Rule | Check |
|---|---|
| **Row states read apart**: rest, pointer, keyboard focus, selected, disabled with its reason, expanded | each pair, with `state_pairs.py` |
| **In a row the main action; the rest in the detail** (`interaction-rules.md` §2). A row that opens its detail is a real link (`address-and-locale.md` §1) | no row with a line of controls |

Long content follows the choice of its field (`worst-case-data.md` §2); bulk actions, `dangerous-actions.md` §3.

## 3. Scrolling, sorting, filtering

| Rule | Check |
|---|---|
| **A sticky header, and a sticky first column where the table scrolls sideways.** Neither hides the focused cell (`accessibility-and-speed.md` §1, criterion 2.4.11) | scroll both ways with the keyboard |
| **Sort and filter are visible**: which column sorts and which way, which filters are on, how many, one control to clear them | an image alone tells the sort and the filters |
| **Sort, filter, page and the open row live in the address** (`address-and-locale.md` §1) | the address pasted in another window gives the same view |
| **Totals change with the filter, and say what they count**: "12 of 340". Two numbers that differ carry their note (`interaction-rules.md` §5) | filter, then rebuild the total by hand |
| **Empty and loading rows.** Loading keeps the header and the row height, so nothing jumps; "no result" says what was filtered and how to widen it (`screens-and-states.md` §2) | each state opened |
| **A long list is paged or virtualised, never rendered whole** (`loading-and-speed.md` §1). The count of everything is shown, every row is reached by keyboard, and Back returns to the same position | ten thousand rows: scroll, open one, go back |

## 4. On a phone

**A table reflows or changes shape. It is never the desktop table shrunk.** One shape per table, written in the spec:

| Shape | When |
|---|---|
| Each row a card: what names it as the title, two or three values, the rest in the detail | records are read one at a time |
| Fewer columns, by priority; the rest in the detail | one or two columns are compared |
| Sideways scroll, the first column sticky | comparing across many columns is the task |

Check, at the phone width: no cell wrapped into a column of words (`screen-composition.md` §5); sort, filter and the main action of a row still reached.

## 5. Charts and maps

`charts-and-maps.md`: which form answers which question and within which limits, how a chart reads, its states, maps. **The chart follows the question the data answers**, and that question is its title.

## 6. Who measures

`table_numbers.py` of `app-quality-ops` measures, on each listed table: real header cells with a name, numeric columns ending on the end edge of their cells, tabular figures, and the same value in a list and in its detail (`app-quality-ops/references/craft-checks.md`). **It does not see**: whether a number is right, the same decimals down a column, the unit in the header, the rows past its limit or not yet rendered by a virtualised list, sticky headers, sorting, and anything of a chart. Row states: `state_pairs.py`. The rest is tried by hand: green is not proof.

## Checks for this file

- [ ] Figures on the end edge, tabular, same decimals; the unit in the header.
- [ ] Row states apart, focus included and never hidden by a sticky part; one main action per row.
- [ ] Sort and filter visible and in the address; totals follow the filter and say what they count.
- [ ] Empty, loading and ten thousand rows opened; position kept on going back.
- [ ] The phone shape of each table decided and looked at.
- [ ] What `table_numbers.py` cannot see was tried by hand; charts as `charts-and-maps.md`.
- [ ] A default of this file applied only where the project has no token or decision.
