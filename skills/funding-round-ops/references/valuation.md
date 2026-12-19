# Valuation: a range, by method, with every input sourced

**Read this before** Mode 2, and before any skill states what a company or a share is worth: `ma-ops` cites this file for a purchase price, `corporate-legal` for an option strike.

## 1. What is being valued, and for whom

| Purpose | The value meant |
|---|---|
| A financing round | the pre-money of the company, fully diluted |
| A purchase price | the value of the business, then of the shares after debt and cash; that bridge is `ma-ops`'s |
| An option strike | one ordinary share today, as the tax authority accepts it: its practice is read at run time and the tax adviser confirms |

The methods are the same. The purpose is the first line of every valuation: a figure made for one is wrong for another, and the price of a preferred share is not the value of an ordinary one.

## 2. The rules

1. **A range, never a point.** Each method gives Low, Base and High. A method that yields one number gets its range by moving the input it is most sensitive to, which is named.
2. **Every input has a source and a status**: `confirmed`, `to document`, or `assumed` with how it was reached (`standards/evidence-standard.md` §1).
3. **Market data is read at run time**: each comparable with its source by name, the date of the data and the date read, from two sources of different nature (§4 of the same standard). A figure that cannot be read is left out. None is recalled.
4. **A method that does not apply stays empty.**
5. **Disagreement is reported, not averaged away**: where two methods do not overlap, the note says why.
6. **A valuation has a date**: read again yearly, and on a new round, offer or plan (`standards/legal-desk.md` §10).

## 3. The methods, by stage

| Method | Applies when | Needs | Watch |
|---|---|---|---|
| **Comparable rounds** | any stage; the main one before revenue | rounds of the same stage, sector and region in a stated period: pre-money, amount, date | announced figures are often post-money |
| **Multiples of comparable companies** | revenue or profit exists | our figure, defined as in `standards/kpi-definitions.md`; the multiple of named peers, dated; any discount with its reason | listed multiples on an early private company |
| **Venture capital method** | early stage, an exit can be argued | exit value, the return multiple an investor at this stage asks, dilution from later rounds | it shows what an investor must believe |
| **Scorecard and similar** | before revenue | the median pre-money of comparable rounds; factors with weights and our scores, each with a reason | judgment: `assumed` |
| **Discounted cash flow** | only where cash flows exist or are contracted | `Cash Flow` of Founder-OS `financial-planning` by scenario, a discount rate with its build-up, a terminal value | state the terminal value's share of the total |
| **Last round or secondary** | a recent price exists | price per share, date, class, what changed since | a sale under pressure |

The venture capital method is computed on `Valuation`: exit value × (1 − dilution until exit) ÷ return multiple, less the new money. The others are typed there with range, inputs in a few words, source and status. The workings (comparables, factor table, cash flows) live in one file beside the workbook, linked, never pasted into cells.

## 4. Blending

Each method has a `Weight`, with its reason in `Note`. The blended Low, Base and High are the weighted average of the methods filled. The range the round uses is the user's decision, typed on `Inputs`; `Valuation` says whether its Base sits inside, above or below the blended range, and the note explains any distance.

## 5. Cross-checks

| Check | How |
|---|---|
| **Dilution and round size** | new money ÷ the stake the founders accept, less the new money: the pre-money their own limits imply. On `Valuation` |
| **Headline against effective** | a pool created before the money and instruments converting inside the pre-money lower what existing holders get: compare the pre-money with price × fully diluted shares before |
| **The next round** | what must be true at the next milestone for a higher price |
| **The exit** | `Waterfall`: a high valuation with a heavy preference can pay the founders less than a lower one without |

## 6. The valuation note (two pages)

Purpose, subject and date · the range, and the range the round uses · the methods, one row each (range, weight, why it applies or not) · the inputs that move the range most, with source and status · the cross-checks, one line each · when it is read again · the closing lines of `standards/legal-desk.md` §2, the tax adviser first for an option strike. It links the workbook and the workings and restates no table.

## Checks for this file

- [ ] The purpose is in the first line; no single number anywhere.
- [ ] Every comparable has its source, the date of the data and the date read; none recalled.
- [ ] No estimate is `confirmed`; empty methods left empty; disagreement explained.
- [ ] Four cross-checks done; two pages on the export.
