# Tables, lists and charts

**Read this before** specifying, reviewing or fixing a table, a list of records or a chart. Whether the numbers are true is `interaction-rules.md` §5; here is how they are laid out. A chart is drawn by the chart skill where one is installed (`boundaries.md` §1); section 5 says which chart, and how it reads.

## 1. Columns and numbers

| Rule | Check |
|---|---|
| **Numbers right-aligned, in tabular numerals, with the same decimals down the column.** Text starts at the start edge; a header aligns as its column | a column read from the top: the digits stack |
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
| **A long list is paged or virtualised, never rendered whole** (`motion-and-speed.md` §4). The count of everything is shown, every row is reached by keyboard, and Back returns to the same position | ten thousand rows: scroll, open one, go back |

## 4. On a phone

**A table reflows or changes shape. It is never the desktop table shrunk.** One shape per table, written in the spec:

| Shape | When |
|---|---|
| Each row a card: what names it as the title, two or three values, the rest in the detail | records are read one at a time |
| Fewer columns, by priority; the rest in the detail | one or two columns are compared |
| Sideways scroll, the first column sticky | comparing across many columns is the task |

Check, at the phone width: no cell wrapped into a column of words (`screen-composition.md` §5); sort, filter and the main action of a row still reached.

## 5. Charts

**The chart follows the question the data answers.** The question is the title of the chart.

| The question | The form |
|---|---|
| How did it change over time? | a line |
| Which is larger? | bars from zero, sorted |
| What share of the whole? | one stacked bar; a pie only up to five slices (a default), bars beyond |
| How do two measures relate? | points on two axes |
| How far from the target? | one bar with its mark, or the figure alone |
| What is the exact value? | a table |

| Rule | Check |
|---|---|
| **One accent per chart, the rest quiet.** The series that matters wears the accent, a data colour of the design system; the others, neutral steps. Several hues only where series must be told apart, each named | cover the legend: the point is still seen |
| **Never colour alone.** Series differ also by a label on the line, a shape or a pattern | the chart in greyscale, and with the colour deficits simulated |
| **A table alternative for every chart**: the same figures reachable as rows | each chart has the control that shows them |
| **Axes carry their unit; nothing decorates**: no third dimension, no glow, no gradient fill | each mark means a figure |
| **A chart has states**: empty, loading, one point, very many points | each opened |

## Checks for this file

- [ ] Figures right-aligned, tabular, same decimals; the unit in the header.
- [ ] Row states apart, focus included and never hidden by a sticky part; one main action per row.
- [ ] Sort and filter visible and in the address; totals follow the filter and say what they count.
- [ ] Empty, loading and ten thousand rows opened; position kept on going back.
- [ ] The phone shape of each table decided and looked at.
- [ ] Each chart answers a written question, has one accent, reads without colour, has its table.
