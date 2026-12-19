# The round workbook

**Read this before** Mode 5, and before building or changing `funding-round-<name>.xlsx`. The script builds it, never a hand: every figure is typed once, with its source, and everything else is a formula.

## 1. Running the script

```
python3 scripts/build_round_model.py --out <folder>/funding-round-<name>.xlsx --name "<round>"
        [--currency CHF] [--inputs <file.json>] [--date YYYY-MM-DD] [--force]
python3 scripts/build_round_model.py --template              # the JSON to fill
python3 scripts/build_round_model.py --selftest [--recalc]   # checks the script itself
```

- **With no `--inputs`** every value is a placeholder marked `assumed`, counted on the opening tab and never quoted.
- **`--force` replaces the file** and everything typed in it since: once the workbook is in use, change the yellow cells instead.
- The same arguments and `--date` give the same file. `--selftest --recalc` recalculates sample rounds with LibreOffice and compares every figure with a separate calculation.

## 2. The inputs

`--template` prints the JSON. Rates are fractions. `confirmed` and `to document` need a source.

| Key | Holds |
|---|---|
| single values | each `{"value", "source", "status", "note"}`: new money; pre-money Low, Base, High; whether conversion shares count in the pre-money; the pool target and its timing; the preference (multiple, participating, cap, rank); the venture capital method's inputs; the dilution the founders accept |
| `exit_values` | six, rising: at least one under the preferences, one between, one far above |
| `holders` | up to twelve: `name`, `class`, `shares`, `preference` (earlier investors only), `source`, `status`; written from `Shareholders` and `Option Pool (ESOP)` of `corporate-cap-table.xlsx`. Classes: `Founders`, `Other common`, `Earlier investors`, `Options granted`, `Pool unallocated` |
| `convertibles` | up to five: `name`, `principal`, `interest`, `months`, `cap`, `discount` |
| `valuation`, `terms` | per method: `low`, `base`, `high`, `weight`, `inputs`, `source`, `status`; per term: `position`, `standard`, `offered`, `class`, `source`, `note` |
| `closing`, `about` | the steps where the default list does not fit; `jurisdiction`, `reference_standard` |

Group small holders by class; a role where a person's name is not needed.

## 3. The tabs

**`Round at a glance`**, the opening tab. Blocks on a grid, every value a formula:

| Block | Shows |
|---|---|
| State line and checks line, rows 1 and 2 | round, model date, inputs still assumed and to document, terms offered with RED and YELLOW, closing steps open · price and waterfall checks, Base against the blended range, the new money's stake against what the founders accept, the reference standard |
| The ask and the valuation, top left | Low, Base, High: new money, pre-money, post-money, price per share, the shares issued, new investors and founders after, the blended range |
| Ownership before and after, left; its chart top right | by holder class: before, after, change in points. One stacked column before, one after, founders in the dark tone |
| Option pool, left | granted and unallocated, before and after; target and timing in its title |
| What converts, left | per instrument: balance, price, shares, cap or discount decided |
| Key terms against the standard, right | the first seven rows of `Terms` |
| Open points, right | the RED then YELLOW terms, with their note |
| Next dates, right | open closing steps, earliest first |
| Proceeds by holder class, bottom left; its chart bottom right | each class at each exit value; one line per class |

Then: **`Inputs`** (one table, yellow cells, `Source`, `Status`, `Note` per row) · **`Valuation`** (one row per method, the blended range, the dilution cross-check, the round's range) · **`Cap table after`** (Base, per holder: before, conversion, new, pool, after; under it the round arithmetic in three cases, each conversion, the price candidates) · **`Waterfall`** (Base, per holder and per class at each exit value) · **`Terms`** · **`Closing`** · **`Notes`** (tabs, method, limits, colours, version).

## 4. The method, in five lines

- **Price per share**: the pre-money ÷ the shares it counts (fully diluted before, the new pool if created before the money, the conversion shares if counted). The lowest listed candidate holds.
- **Conversion**: balance ÷ the lower of discounted round price and cap price, rounded down.
- **Pool**: new shares bringing the unallocated pool to its target share after the round.
- **Preference**: the multiple × the amount paid; for conversion shares, the balance converted.
- **Waterfall**: under the total of the preferences, their holders share the exit (pro rata, or new shares first). Above it, a non-participating holder takes the greater of its preference and its as-converted share; a participating one takes both, up to the cap, or converts when that pays more.

**Not modelled**, and said in the output where it exists: participating earlier classes, more than two ranks, anti-dilution adjustments, option strike prices, a cap defined after conversion (`references/instruments.md` §3).

## 5. Reading it

- **Cap table and waterfall are the Base case.** For another, type its pre-money into Base, read, and put Base back.
- **A `fix`** is repaired at its input, never over a formula.
- **Quote three cases with the model date**, or none.
- Before delivery, render the opening tab and look at it (`standards/verification.md`, line 11).

## Checks for this file

- [ ] Built by the script, `--selftest` passes; every input sourced, no placeholder quoted.
- [ ] Both checks on the opening tab read `ok`; what is not modelled and applies is stated.
