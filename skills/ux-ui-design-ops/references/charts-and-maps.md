# Charts and maps

**Read this before** specifying, reviewing or fixing a chart or a map. The chart is drawn by the chart skill where one is installed (`boundaries.md` §1); this file says which form, with which limits, and how it reads. Tables: `tables-and-charts.md`. **A value here is a default, for where the project has no token or decision** (`design-system-rules.md` §7).

## 1. The form follows the question

**The question the data answers is the title of the chart.**

| The question | The form | Its limits |
|---|---|---|
| How did it change over time? | a line | time runs one way, at even steps |
| Which is larger? | bars from zero, sorted | a bar that does not start at zero lies |
| What share of the whole? | one stacked bar; a pie only up to five slices (a default), bars beyond | the parts add up to the whole |
| How do two measures relate? | points on two axes | it shows a relation, never a cause |
| How far from the target? | one bar with its mark, or the figure alone | the target is named and dated |
| How many pass each step? | a funnel: bars in the order of the steps, each with its count and its share of the first | the same people counted at every step; lengths to scale, never a drawn cone |
| What made up the change? | a waterfall: the start, each rise and fall, the end | few steps; rise and fall told apart by a label, never by colour alone |
| How are the values spread? | a distribution: bins of a stated width, or a box with its median | the count of values is said; other bins tell another story |
| What is expected? | a forecast: the past solid, the expected part visibly other, with its range | never drawn as a fact: it says when it was made and on what (`interaction-rules.md` §6) |
| Where is it dense? | intensity: a grid in steps of one hue, with a key in figures | exact values live in the table; never a rainbow |
| What is the exact value? | a table | |

## 2. How a chart reads

| Rule | Check |
|---|---|
| **One accent per chart, the rest quiet.** The series that matters wears the accent, a data colour of the design system; the others, neutral steps. Several hues only where series must be told apart, each named | cover the legend: the point is still seen |
| **Never colour alone.** Series differ also by a label on the line, a shape or a pattern | the chart in greyscale, and with the colour deficits simulated |
| **A text summary beside every chart**: one sentence that says what it shows | the summary read with the chart covered |
| **A table alternative**: the same figures reachable as rows | each chart has the control that shows them |
| **Axes carry their unit; nothing decorates**: no third dimension, no glow, no gradient fill | each mark means a figure |
| **A chart has states**: empty, loading, error, one point, very many points. The error says what failed and keeps the last good figures apart from new ones | each state opened |

## 3. Maps

A map is used only where the place is the question.

| Rule | Check |
|---|---|
| **The attribution of the map data is in sight.** Its wording is the provider's, read at its page at run time | each map, at every width |
| **A text alternative**: the places and their values as a list | the list reached without the map |
| **Keyboard.** Every marker is reached and opened by keyboard; moving and zooming have controls | keyboard only |
| **Rates, not raw counts**, when areas are coloured: a count per area mostly shows where people are | the key read: per what? |
| **Never colour alone**, and a key in figures | the map in greyscale |

## 4. Who measures

No script of `app-quality-ops` looks at a chart or a map: its craft checks say so (`app-quality-ops/references/craft-checks.md`). `a11y_axe.py` finds a missing name, nothing more. Everything here is looked at: in greyscale, with the colour deficits simulated, at every declared width, in each theme (`colour-and-depth.md` §4).

## Checks for this file

- [ ] Each chart answers a written question, in the form of that question, within its limits.
- [ ] One accent; reads without colour; a text summary and a table alternative.
- [ ] Empty, loading, error, one point and very many points opened.
- [ ] A forecast never drawn as a fact; a funnel to scale.
- [ ] Each map: attribution, a list alternative, keyboard, rates.
- [ ] Looked at, never called measured.
- [ ] A default of this file applied only where the project has no token or decision.
