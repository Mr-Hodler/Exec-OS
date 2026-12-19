# The partner model and the pricing analysis

**Read this before** building or updating a partner model, and before a pricing analysis.

One workbook per partner says what the deal is worth to us, on which assumptions, and how the forecast compares with what happened. It is built by `scripts/build_partner_model.py`, never by hand: every driver is typed once, with its source, and everything else is a formula.

## 1. The three deal types and what each earns

| Type | What happens | What we earn |
|---|---|---|
| `referral` | We send users to the partner, who sells to them | A commission: a rate on order value (or on the partner's revenue from the order), a fixed fee per new customer, or both |
| `widget` | The partner's product is embedded in ours | A share of the partner's revenue, or of its margin, on the volume that goes through the widget |
| `resale` | We buy from the partner (API or wholesale) and sell under our own price | Our sales, less the cost paid to the partner: cost, markup, price, margin. Needs a pricing analysis (section 6) |

In a `resale` model "revenue to us" is our sales. Gross margin and contribution after variable costs are separate lines: quote the one the reader asks about, by name.

## 2. The inputs, and where each comes from

Each input comes from one of three places. Ask the right one, and write who answered.

| Comes from | Inputs |
|---|---|
| **The terms sheet** | Commission rate, fixed fee per new customer, our share and the share base (revenue or margin), unit cost from the partner, how long a referred customer keeps paying commission |
| **The partner's own data** | Conversion rate of comparable placements, average order value, partner revenue per active user, repeat rate, churn |
| **Our analytics, our plans, Finance** | Users reaching the offer, adoption of the widget, units per buyer, the ramp (launch plan), payment cost (our payment provider's terms), other variable cost per unit and the two variance bands (Finance), the markup (our pricing decision) |

By type:

- **referral:** users reaching the offer per quarter, conversion rate, average order value, commission rate, fixed fee per new customer, repeat rate.
- **widget:** users reaching the widget per quarter, adoption rate, partner revenue per active user per quarter, our share, share base, churn.
- **resale:** users reaching the offer per quarter, conversion rate, units per buyer, repeat rate, unit cost, **markup**, payment cost, other variable cost per unit.
- **all three:** the ramp (share of full volume in quarter 1, quarter that reaches full volume) and the two variance bands (section 9).

**Every input carries a source and a status.** The source says who, through which channel, on which date, or which clause of which contract version. The status is one of three:

- `confirmed`: a named source said it and the evidence is filed (the clause, the export, the email).
- `to document`: the source is known and named, the evidence is not filed yet.
- `assumed`: our estimate. Nobody confirmed it.

**An estimate is labelled as an estimate.** A figure we reasoned out stays `assumed` however reasonable it looks, and its note says how it was reached. A partner's own figure for its own product is the partner's claim: the source names the partner, and a first test of ours replaces it as soon as it exists. The script refuses `confirmed` or `to document` without a source.

## 3. Running the script

```
python3 scripts/build_partner_model.py --type referral|widget|resale --out <path.xlsx>
        [--partner "<name>"] [--currency CHF] [--start 2027-Q1] [--quarters 8]
        [--inputs <file.json>] [--date YYYY-MM-DD] [--force]
python3 scripts/build_partner_model.py --type resale --template     # the JSON to fill
python3 scripts/build_partner_model.py --selftest [--recalc]        # checks the script itself
```

- **With no `--inputs`** every value is a placeholder marked `assumed`. The model computes, and the opening tab says how many inputs are still assumed. Placeholders are not market figures and are never quoted.
- **With `--inputs`**, a JSON of input key to `{"value", "source", "status"}`, plus optional `note` and `url`. Rates are fractions: `0.02` for 2%. Two optional keys: `scenarios` (the Low and High multipliers with their reasons) and, for resale, `comparables` (the market prices). `--template` prints the keys for a type.
- **The script refuses to overwrite** an existing file. `--force` replaces it, and with it everything typed since: actuals, sources, notes. Once a workbook is in use, change it in place (the yellow cells) and leave the script alone.
- Standard library plus `openpyxl`. The same arguments and the same `--date` give the same file. Formulas use only functions that Excel, Google Sheets and LibreOffice share.

## 4. The tabs

1. **Deal at a glance.** The page people read: a state line (deal type, partner, model date, inputs still assumed), key figures in Low, Base and High (year 1 and year 2 revenue to us, revenue per order or per active user; for resale the gross margin percent and the markup), revenue by quarter with its chart, the model against actuals, and **Next**: the inputs still open.
2. **Inputs.** One row per input: `Input`, `Value`, `Unit`, `Source`, `Status`, `Note`. Values are yellow. Status is a chip: `confirmed` green, `to document` amber, `assumed` red.
3. **Scenarios.** Low and High multipliers on volume, conversion and value, each with its reason. Base is 1.
4. **Model.** Quarters across, one block of rows per scenario, year totals. Formulas only, from `Inputs` and `Scenarios`.
5. **Pricing** (resale only). Market prices, then our price, margin and position against the market.
6. **Actuals.** One row per quarter, typed: volume, revenue to us, payout due, payout received, date received, days late. Variance against Base and a reading are computed. An empty quarter reads "no data yet", never zero.
7. **Notes.** What each tab is for, the method, how to change the markup, the colour legend, the version block.

No revenue number is typed outside `Inputs`. A figure that looks wrong is fixed at its input, never over a formula.

## 5. Scenarios: never a single number

A forecast is three cases. **Low** is what happens if the things we do not control go against us: a weaker placement, a lower conversion than the partner's own, smaller orders. **High** is the same reasoning the other way. Neither is a worst or a best case, and neither is a symmetric percentage applied without thought: each multiplier has its reason written beside it, and a reason that cannot be written means the multiplier is a guess and says so.

Wherever a figure is given, all three are given, with the model date. "Between Low and High, Base in the middle" is the sentence. A lone Base figure reads as a commitment.

## 6. The pricing analysis (resale)

Three things, in this order:

1. **Cost.** The unit cost from the partner, from the price list or the supply terms, with its clause. Add what moves with volume: payment cost and the other variable cost per unit.
2. **Market.** The prices of comparable offers, one row each on `Pricing`: `Offer`, `Price`, `Unit`, `Source`, `Date read`, and a status. **Each price is read from the offer's own public page, on the day**, and the row carries that page and that date. Not from memory, not from a comparison site when the offer's own page exists. A price that cannot be read on a public page is `assumed`, or left out. Bring every price to the same unit as ours before comparing. Re-read the prices before a pricing decision and at each periodic review: a row older than the last review is stale.
3. **Margin.** Our price is cost × (1 + `Markup`). The tab gives the gross margin per unit and as a percent of our price, the contribution after variable costs, and our price against the market low, median and high.

**The markup is one cell**, the named range `Markup` on `Inputs`. Change it there and the price, the margin, the revenue and the market comparison follow. Markup and margin are different numbers (margin on price = markup ÷ (1 + markup)): say which one is meant, every time.

The model does not lower volume when the price rises. After a change of markup, look at where the price sits against the market and review the conversion rate.

## 7. No revenue figure in an email or a chat message

**Link the model.** A forecast figure in a message loses its assumptions on the way, and gets quoted back as a promise. A message says what the deal is, where the model stands (how many inputs are still assumed) and links the workbook on a word. The reader opens `Deal at a glance` and sees the three cases with their date.

A contract term is not a forecast: the agreed commission rate or unit cost may be written, with its clause.

## 8. Who checks it

**Finance checks the assumptions**, before the deal is signed and at each periodic review. So the inputs must be readable by someone who was not in the room:

- every `Source` complete: who, channel, date, or the clause and the contract version;
- every `Note` says what the input means in plain words, with no abbreviation and no internal id;
- every unit explicit, every rate on a named base;
- the reasons for Low and High written out.

Send Finance the link and ask for `Inputs`, `Scenarios` and, for resale, `Pricing`. Their name and the date go in the version block of `Notes`. Until then it reads "not yet", and the model is a draft.

## 9. Actuals each quarter, and what the variance triggers

After each quarter closes, type the quarter's row on `Actuals`, from the partner's statement and our own records. The workbook computes the variance against Base and reads it against two bands kept on `Inputs` (house defaults 10% and 25%, to agree with Finance):

- **on plan** (inside the first band): nothing to do.
- **watch** (between the bands): write the likely reason in the row's note and look again next quarter.
- **review** (beyond the second band, or `watch` two quarters running): re-open the inputs. Find which driver moved (volume, conversion, value), replace the input with what the actuals show, give it its new source and status, date the model, and tell Finance and the owner of the deal. The old value goes in the note: a forecast is corrected in the open.

A variance above plan triggers the same review as one below: the model was wrong either way. A `review` on the low side that survives a corrected model goes to the partner's periodic review, where the deal is renegotiated, re-scoped or ended.

**Days late** is a chip: on time green, up to 30 days amber, beyond red. A late payout is followed up as `operate-and-review.md` §2 says. In a resale deal our customers pay us, so the payout columns stay empty unless the partner owes a rebate or a refund.

## Checks for this file

- [ ] The workbook was built by the script, and `--selftest` passes.
- [ ] Every input has a source and one of the three statuses; no estimate is marked `confirmed`.
- [ ] No placeholder is quoted anywhere as a figure.
- [ ] No revenue number is typed outside `Inputs`; no formula was typed over.
- [ ] Low and High each have a written reason; no forecast is given as a single number.
- [ ] Resale: every market price has its source page and the date read; the markup was changed in the one cell.
- [ ] No message carries a revenue figure: it links the model.
- [ ] Finance's check is in the version block, or the model is called a draft.
- [ ] The last closed quarter is on `Actuals`; a `review` reading has an owner and a corrected input.
- [ ] The opening tab was opened and read after the last change: no error value, nothing clipped.
