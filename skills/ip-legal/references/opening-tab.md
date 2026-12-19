# `IP at a glance`: the opening tab

**Read this before** the Status mode, and after every build or update of `ip-register.xlsx`: what the opening tab shows, and how it is checked.

## 1. What it is

One page, landscape, gridlines off. **Formulas only**: every figure counts the other tabs, and nothing is typed on it. It answers, without scrolling: what do we own, what is exposed, what is due, who still has to sign.

## 2. The blocks

Three columns of blocks, a blank row and a blank column between them.

| Block | Shows |
|---|---|
| **State** | one line: assets; how many unprotected or lapsed; chain of title gaps; deadlines overdue and inside the window. Beside it, the `As of` date |
| **What we own, by kind and status** | nine kinds down (`mark`, `invention`, `software`, `design`, `domain`, `know-how`, `content`, `data`, `licensed in`), five statuses across (`registered`, `filed`, `protected`, `unprotected`, `lapsed`), totals |
| **Chart** | the same table as stacked bars: `unprotected` in the one dark tone, the rest in greys, readable in greyscale |
| **Needs you** | eleven counts, each with a reading (`in order` when zero, otherwise `watch` or `act`): assets unprotected or lapsed · deadlines overdue · deadlines due soon · signs in use, not filed · patents whose inventors are not fully assigned · chain of title gaps, high · chain of title gaps, all · open source to fix · open source with no licence found · secrets with gaps or exposed · secret reviews overdue |
| **Deadlines ahead** | signs and patents, by `overdue`, `due soon`, `later` |
| **Next for signs**, **Next for patents** | the five soonest of each: what, where, what is due, the date, the timing |
| **Chain of title: gaps to close first** | five, `high` first: creator, relationship, closing document, due, severity |
| **Open source: components to fix first** | four: component, licence, action, due, compatible |
| **Secrets** | `protected`, `gaps`, `exposed` |
| **Chain of title, by relationship** | ten relationships down; `complete`, `in progress`, `gap` across; totals |
| **Open source, by licence family and risk** | seven families down; `none`, `watch`, `fix` across; totals |

A list block shows its empty state in words (`no gap`, `nothing to fix`, `no dated deadline`), never a blank.

## 3. The words it uses

| Word | Meaning |
|---|---|
| `overdue` | the date has passed |
| `due soon` | the date falls inside the deadline window set on `Notes` |
| `later` | beyond the window |
| `in order` | the count is zero |
| `watch` | to look at this month |
| `act` | needs a decision now |

A row whose right is dead (`lapsed`, `refused`, `abandoned`, `kept secret`) has no timing and is not counted as a deadline.

## 4. The look

`standards/print-and-build.md`, workbooks: Arial 10, black text; header bold on `#E3E8EF`; data rows banded; status and timing words as green, amber and red chips; nothing else coloured; links blue and underlined on a word. No title row above a table, no merged cell, no coloured tab.

## 5. The check after every build or update

1. **Recalculate.** Open the file in a spreadsheet engine (LibreOffice headless is enough) so that every formula has a value.
2. **No error value** in any tab.
3. **Totals agree**: the total of **What we own** equals the rows of `Assets`; the totals of the chain of title and open source tables equal the rows of their tabs that carry a status and a risk.
4. **Render the opening tab** to an image and look at it: nothing cut, no `###` in a date, the chart present, no colour beyond the look of §4.
5. **Three links clicked, one column filtered.**
6. **Print the state line** in the run's output, and read any figure used in a document from this tab in the same run, never from memory of an earlier run.

A figure that looks wrong is traced to its row and fixed there; the opening tab is never edited.

## 6. What the reader does with it

| Reader | Looks at | Then |
|---|---|---|
| Founder | **Needs you** | decides the lines reading `act`, this week |
| Board | **What we own**, the chart | asks about every `unprotected` asset in use |
| Investor or buyer, through the IP brief | the chain of title and open source tables | asks for the closing documents |
| Counsel | **Deadlines ahead** and the two lists | confirms the dates against the offices' records |

## Checks for this file

- [ ] No typed number on the opening tab; no error value after recalculation.
- [ ] Totals agree with the rows of the tabs.
- [ ] The rendered tab opened and looked at; three links clicked, one column filtered.
- [ ] Figures in documents read from this tab in the same run.
