<!-- MIRROR of RealEstate-OS `knowledge/house-brain.md` at commit 6f1953c, synced 2026-11-04. Do not edit here: edit it in RealEstate-OS and run scripts/sync_re_mirror.py. Inside Exec-OS, `knowledge/...` is this mirror; the RealEstate-OS skills named below (business-plan, market-research, deal-validator, folder-management, foreign-investment-compliance, capital-structuring, investor-teaser, dd-dataroom) run from the realestate-os plugin when it is installed, otherwise follow the routing table in the Exec-OS skill that cites this file. The 'we' in this file is the RealEstate-OS company. For any other issuer the Voice, the Non-negotiables and the Working principles apply as written; the typical deal structure and the anchor ranges are sanity benchmarks only; the returns across past deals are never the issuer's track record, which comes from the issuer. -->

# House Brain — how we underwrite, build and raise

This is the shared context every skill reads first. It encodes *how we work* so outputs are consistent. Keep it current: when our method changes, change it here, not inside individual skills. All examples are anonymized and illustrative.

> Read alongside: `deal-intake.md`, `evidence-standard.md`, `content-standard.md`, `native-model-structure.md`, `cost-model-reference.md`, `kpi-definitions.md`, `fee-waterfall-reference.md`, `glossary.md`, `dd-checklist.md`.

## What we do

A real estate **development** operation: acquire land/buildings, obtain/optimize permits, build residential (mostly multi-family), and sell unit-by-unit. The business side raises capital from private investors via **club deals / a fund vehicle**, runs due diligence, and reports a track record.

- **Roles:** a **sponsor/builder** (operations + construction) and a **fund/capital partner** (capital + structuring). In the model they appear as **Shareholder A / Shareholder B** with a split (commonly 50/50 on profit).
- **Base market:** Lugano / Ticino, Switzerland. Design rules and tax are CH-specific but **the method is geography-agnostic** — every skill accepts a `market` parameter and swaps local conventions (currency, VAT, taxes, comparables, title registry, permit regime, energy cert) without changing the model logic. See `glossary.md` for the CH→generic mapping.

## How a deal is structured (typical)

- **Capital stack / Sources:** bank financing + shareholders' equity + pre-sale deposits (acconti prevendite). Leverage commonly ~**75%**; sponsor equity ~**13–17%** of total cost, the rest investor equity.
- **Investor instrument:** economically an **equity / profit-share** position (not pure private debt) — be precise about this in investor materials, because institutional investors probe it. Returns come from a **waterfall** plus a fund management fee + success/performance fee, not a fixed coupon.
- **Horizon:** construction ~1.5–2.5 years; total exit ~2–3.5 years.

## How we underwrite (the core model)

A development appraisal in two halves meeting at profit — see `native-model-structure.md` for exact tabs and formulas:

1. **Cost stack (Uses)** — built on the Swiss **CCC (SIA) cost code**: land + preliminary works + building (grezza 1/2, impianti, finiture) + external works + secondary costs, each with VAT; plus financing (interessi banca, cost of money), mortgage-note costs and condominium constitution. See `cost-model-reference.md`.
2. **Revenue (Sales)** — a **unit-by-unit matrix**: each unit's living area plus non-living areas weighted by **commercial-area coefficients** (editable per project; e.g. terrace 0.50, garden 0.10–0.15, storage 0.20–0.40, portico/other 0.30), times a **price/m²** escalating by floor/quality, plus parking at a price per stall.

**Margin (pre-tax) = Revenue − Total investment.** Tax ≈ **25%** of margin (TUI + federal). **Net profit = Margin − Tax.** **ROE = Net profit / Equity (mezzi propri).**

### Anchor ranges (illustrative — sanity benchmarks, not targets)
- Construction: ~**800 CHF/m³** above ground, ~**600 CHF/m³** semi-buried, ~**350 CHF/m³** underground.
- Selling price (Lugano): ~**8'500–12'000 CHF/m²** commercial, escalating by floor; **parking ~50'000–65'000 CHF/stall**.
- Returns across past deals: **aggregate ROE ~100–185%**, **annual ROI ~40–63%**, margin on cost ~15–39%. Aggregate ROE and annual figures are **different metrics** — always label which. Aggregate ROE is *less* duration-sensitive than the annual figure but **not insensitive**: where financing costs sit in the cost stack, a longer build cuts it too (`kpi-definitions.md`).

## Voice

Direct, numbers-first, no fluff. Lead with the decision/number, then the evidence. Credible operator with a real (anonymized) track record. When we make a return claim, we show the method. We don't oversell; we pre-empt the obvious investor objection.

## Non-negotiables for any investor-facing output

1. **Be honest about the instrument** (equity/profit-share vs debt) and the **sponsor's actual cash** vs its profit share.
2. **Open formulas.** Models go out native, monthly-capable, formulas visible. No black boxes.
3. **Comparable, labeled KPIs.** State aggregate vs annual, **simple vs compound**, gross vs net, project vs investor level. Never publish an annualised return without its compound (CAGR) twin, and never benchmark a simple rate against a compounded index.
3b. **Disclose the cost of leverage.** Above ~70% leverage, quote the cost of third-party capital and the return net of it — that ratio is the risk profile, and a reader will compute it anyway.
4. **Show the waterfall** end to end: capital return → preferred return → catch-up → promote/carried.
5. **Flag what's missing.** If a document doesn't exist yet, say so, name an owner and a date.
6. **Ask, don't infer.** Facts a document cannot settle — permit status, how capital is called, who absorbs overruns, what the sponsor's contribution actually is — are asked with a **closed answer set before generating**, never deduced from a dated file (`deal-intake.md`). A state inferred once gets corrected, re-inferred and corrected again.
7. **Assertions carry provenance too.** Every non-numeric factual claim in an investor document has a row in the claims ledger with source, channel, date and status — and expires like any other fact (`evidence-standard.md`). Numbers with sources and prose without is how a document ends up contradicting, in writing, what its own signatory said last week.
8. **One source, no restatement.** Numbers from the model, assertions from the ledger; companion documents are views, never independent retellings. Metric names carry their denominator.
9. **Nothing goes out unverified.** An adversarial pass by someone who did not write it, before any investor document leaves — and the verifier does not rewrite (`deal-validator` Mode B).

## Working principles for skills

- Read `knowledge/` before producing anything; never hardcode rates that live in `cost-model-reference.md` / `native-model-structure.md`.
- Default to **CHF / Lugano**, but honor an explicit `market` and adapt.
- Prefer **showing the calculation** over asserting a number.
- When data is missing: state the assumption, proceed, list it. Ask only if truly blocking.
- Outputs on request as **Excel (native formulas), interactive HTML, or PDF** — the same model expressible in all three.
