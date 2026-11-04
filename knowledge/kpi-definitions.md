<!-- MIRROR of RealEstate-OS `knowledge/kpi-definitions.md` at commit 6f1953c, synced 2026-11-04. Do not edit here: edit it in RealEstate-OS and run scripts/sync_re_mirror.py. Inside Exec-OS, `knowledge/...` is this mirror; the RealEstate-OS skills named below (business-plan, market-research, deal-validator, folder-management, foreign-investment-compliance, capital-structuring, investor-teaser, dd-dataroom) run from the realestate-os plugin when it is installed, otherwise follow the routing table in the Exec-OS skill that cites this file. -->

# KPI definitions

Single source of truth for every return metric. Investors flag ambiguity between "aggregate ROE" and "annual ROE" — so **every reported metric must state: aggregate vs annual, gross vs net, project-level vs investor-level.** All figures here are illustrative.

> Metric names carry their denominator — `cost_per_m2_commercial`, not `cost_per_m2`. See `evidence-standard.md`.

## Area metrics

| Metric | Definition |
|--------|------------|
| **Net / living area** | Internal living area (m²), coefficient 1.00. |
| **Gross effective area** | Living + non-living areas (terrace, garden, storage, portico, other). |
| **Commercial area** | Weighted saleable area = living + Σ(non-living × coefficient). Coefficients editable per project (e.g. terrace 0.50, garden 0.10–0.15, storage 0.20–0.40, portico/other 0.30). Base for €/m² pricing. |
| **SUL** | Superficie Utile Lorda — gross usable floor area (planning index numerator). |

## Cost / revenue ratios

| Metric | Formula |
|--------|---------|
| **Total investment** | Σ cost stack + financing/closing lines (see `cost-model-reference.md`) |
| **Total revenue (Value)** | Σ unit prices + parking |
| **`cost_per_m3_gross_volume`** | (construction + secondary + interest) / total volume |
| **`cost_per_m2_commercial`** | (construction + secondary + interest) / commercial m² |
| **`price_per_m2_commercial`** | Revenue (units) / commercial m² |
| **Pre-tax margin** | Revenue − Total investment |
| **Margin on cost** | Pre-tax margin / Total investment |

## Return metrics

| Metric | Formula | Notes |
|--------|---------|-------|
| **Tax (TUI + federal)** | −Margin × ~25% | Break out the tax line; investors ask for the detail. |
| **Net profit (after tax)** | Margin + Tax (tax negative) | |
| **ROE (aggregate)** | Net profit / Equity (mezzi propri) | Whole-deal, **not** annualized — but **not duration-independent** either, see below. |
| **Annual ROI (simple)** | ROE / years to exit | Not capitalised. Always label as *simple*. |
| **Annual return (compound, CAGR)** | **(1 + ROE)^(1/years) − 1** | Capitalise on the **multiple**, not on the ROE. See the dual-reporting rule below. |
| **Sponsor exposure %** | Sponsor equity / Total equity | |
| **Third-party %** | Third-party funds / Total cost | |
| **Cost of third-party capital** | Rate and terms on debt / third-party funds | Required disclosure — see below. |
| **Return net of debt cost** | Net profit after servicing third-party capital / Equity | The figure that survives a leverage-aware reader. |
| **IRR / XIRR** | IRR on dated cash flows | Compute project-level AND investor-level, gross AND net. Investors ask for XIRR explicitly. |
| **MOIC** | Total distributions / Total invested | Project + investor level. |
| **Cash-on-cash** | Annual cash distribution / Equity invested | |

## Mandatory labeling rule

When emitting any return number, tag it: `ROE 71.5% (aggregate, project-level, gross)` or `XIRR 20.0% (annual, investor-level, net of fees)`. **Never print a bare percentage.** This single discipline resolves the main DD objection.

## Aggregate return is less duration-sensitive, not insensitive

A common shortcut treats aggregate ROE as a pure "how much did we make on the equity" figure, unaffected by how long the deal took. That is wrong whenever **financing costs sit inside the cost stack**, which is the normal case in development: a longer build accrues more interest, interest reduces net profit, and net profit is the numerator of aggregate ROE.

So: annualised return falls with duration *and* aggregate return falls with duration — just more slowly. Any delay scenario must move both.

Order of magnitude on a leveraged development: **six additional months of construction costs roughly 2–5 points of aggregate ROE** (≈2 pt at 75% leverage / 3.5%, ≈5 pt at 85% / 5%). Compute it rather than quoting it — it is `Δinterest × (1 − tax rate) / equity`.

## Dual return reporting — simple AND compound

A "% per year" obtained by dividing an aggregate return by the number of years is a **simple** rate. It is not comparable with the compound returns quoted for other asset classes, and it always flatters the deal. A competent reader recomputes it in seconds and the gap is large.

**Rule: never publish an annualised figure alone.** Show both, labelled, with the formula visible:

```
simple  = ROE / years
compound (CAGR) = (1 + ROE)^(1/years) − 1        # capitalise on the multiple
```

Worked illustration (three closed deals):

| ROE (aggregate) | Years | Simple | Compound (CAGR) |
|---|---|---|---|
| 106% | 2.5 | 42.5% | **33.6%** |
| 125% | 2.0 | 62.7% | **50.1%** |
| 159% | 3.0 | 52.8% | **37.3%** |
| *average* | | *52.7%* | ***40.3%*** |

Roughly 12 points of difference on the average. Both are true; only one is comparable to a benchmark. When comparing against a public index, **use the compound figure** — comparing a simple rate to a compounded index return is not a comparison.

Same rule for portfolio aggregates: state whether an average is equal-weighted or capital-weighted, and over which deals.

## Portfolio-level compound return — three answers, and which one is right

A portfolio has no single duration, so "the CAGR of the portfolio" is not one number. Three are defensible, they answer different questions, and quoting one without naming it is the portfolio-level version of quoting a simple rate as if it were compound.

```
weighted_avg_years   = Σ(equity_i × years_i) / Σ equity_i        # equity-weighted duration

1. capital-weighted average of deal CAGRs
   = Σ(equity_i × CAGR_i) / Σ equity_i
   Answers: what the average unit of capital earned per year while it was employed.
   Ignores: gaps between deals, and overlap.

2. pooled aggregate CAGR                                          ← the headline
   = (1 + Σ net_i / Σ equity_i) ^ (1 / weighted_avg_years) − 1
   Answers: the compound companion to aggregate portfolio ROE — treats the whole
   portfolio as one deal of weighted-average duration.
   Assumes: capital continuously employed for that duration.

3. pooled XIRR                                                    ← the correct one
   = XIRR over one dated series: every equity outflow and every distribution
     inflow across all deals, in date order.
   Answers: what the capital actually returned, per year, as it was really
   committed and released.
```

**Rule.** Report **2** as the headline compound figure, beside aggregate ROE — the reader expects the compound twin of the number above it. Report **3** wherever the dates exist, and treat it as authoritative. **When 2 and 3 diverge materially, say which assumption drives the gap** — that sentence is worth more than either number.

Three things break the pooled arithmetic, and each must be declared:

- **Recycled capital double-counts equity.** If proceeds from one deal fund the next, `Σ equity_i` counts the same money twice. State whether equity means **external cash contributed** or **equity employed per deal**; they give different denominators and only the first is what an investor put in.
- **Idle capital is invisible to a deal-by-deal average.** Money that sat between deals earned nothing, and only method 3 sees it. A portfolio quoting 1 or 2 alone is reporting the return of the deals, not the return of the capital.
- **Overlapping deals make "years" meaningless.** With overlap, no single duration figure describes the portfolio; say so and lead with XIRR.

If the dated flows do not exist, publish 2 with its assumption stated in the same line and note that the dated series has not been reconstructed — an acknowledged approximation, not a silent one.

## Cost of capital and leverage — required disclosure

At high leverage the cost of third-party capital dominates the risk profile, so a return quoted without it is unreadable. Whenever leverage exceeds ~70% of total cost, disclose alongside the returns:

- **Leverage** — third-party funds / total cost, per deal and weighted average.
- **Cost of that capital** — rate, structure (senior bank, mezzanine, private, participatory), and the terms that matter (drawdown, covenants, guarantees, priority).
- **Return net of that cost**, next to the gross figure.
- **Sensitivity** — what the return does at +200 bps on the debt cost, and at a 6-month delay. Under high leverage these two move the answer more than sale prices do.

If the cost of capital is not available, write the line explicitly as unavailable with who holds it — never omit the row.

## Benchmarking
- Compare the **compound** annualised net investor return vs a public benchmark (e.g. **S&P 500 ~7%/yr**) and state the multiple of outperformance. Never benchmark a simple rate against a compounded index.
- For a private-debt-comparable framing investors request, also express the investor return as an annual net %.

## Gross or net — state the fee position

Returns are meaningless until the reader knows what has been deducted. On any track record or investor-facing return, state in one line:

- whether the figure is **gross or net of vehicle management and performance fees**;
- the **fee schedule** applied to investors (base, rate, timing) — see `fee-waterfall-reference.md`;
- and if there is **no management fee**, say so explicitly. Silence reads as concealment, and it is the first thing a prospective equity investor asks.
