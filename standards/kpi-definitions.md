# KPI definitions for outward documents

Every number in a teaser, deck, memo, FAQ or board pack follows this file. **Real estate development** uses the mirrored RealEstate-OS file `knowledge/kpi-definitions.md` word for word (aggregate ROE, simple and compound annual return, margin on cost, waterfall metrics). **A company** reads its unit economics from Founder-OS `revenue-business-model` and its statements, burn and runway from Founder-OS `financial-planning`, and never recomputes them here. This file adds what neither covers: the rules every number obeys, and the **lender set**.

## Four rules for every number

1. **Never a bare percentage.** Tag every return or ratio with what it is: `DSCR 1.42x (annual minimum, years 1 to 5, base case)`, `IRR 18.0% (annual, investor-level, net of fees)`.
2. **The denominator is in the name** (`standards/evidence-standard.md` §3).
3. **Simple and compound side by side** whenever a multi-year result is expressed per year: `simple = total / years`, `compound = (1 + total)^(1/years) - 1`. Benchmarks compare the compound figure only.
4. **Gross or net, stated once per document**: of fees, of tax, of debt service. Where there is no management fee, say so.

## The lender set

A lender asks one question: **will the cash cover the debt, in the bad year too?** The headline is coverage and the downside, never upside.

| Metric | Formula | Notes |
|---|---|---|
| **Capex (total, by line)** | sum of offers and benchmarks | each line labelled `offer` or `benchmark` with source and date |
| **Revenue (year n)** | capacity × price per unit and period × fill rate | show the three drivers, not only the product |
| **EBITDA (year n)** | revenue − opex (incl. partner fees and owner payments) | partner fee and owner payment on their own lines |
| **EBITDA margin on revenue** | EBITDA / revenue | named with its denominator |
| **Debt service (year n)** | interest + principal due in year n | from the requested tenor and amortisation |
| **DSCR (year n)** | (EBITDA − taxes paid − maintenance capex) / debt service | report **every year** and the **minimum**, not an average |
| **Cash before debt, cumulative** | running sum of EBITDA − taxes − maintenance capex | the line a lender reads to see when the asset carries itself |
| **Break-even in units** | fixed costs and debt service per period / contribution per unit | in the unit the asset sells (slots, rooms, kWh, seats) |
| **Payback (years)** | years until cumulative cash before debt covers capex | state undiscounted, and discounted at the debt rate if asked |
| **Loan to cost** | debt / total capex | and equity in, in money |
| **Collateral cover** | collateral value / debt | with the basis of the collateral value |

**Stress test, always.** Three cases at least: base; fill rate down (to the level that brings DSCR to 1.0x, stated as a number); price down and opex up together. Show the DSCR minimum in each, and the year it occurs.

**Permits are a KPI for a lender.** A permits table (permit, authority, status, date, condition) sits next to the numbers, not in an annex.

## The equity investor set, outside real estate

Read from the owner skill, label per the four rules: round size, instrument and its terms (pre-money or cap and discount), use of funds and the milestone it buys, runway before and after, revenue and growth with their basis, gross margin, burn multiple, and for a buyout or a stake in an operating business the EBITDA multiple at entry and the leverage. **Realised and projected never in the same headline.**

## Required disclosures, any reader

- **Leverage and its cost** whenever third-party debt is above roughly 70% of total cost: the ratio, the rate and terms, and the result net of it.
- **What is not available**, as a line with who holds it, never an omitted row.
- **Benchmarks** are the compound figure against a named index or market rate, with the source and date.
