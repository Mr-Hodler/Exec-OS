# Price: the range, the bridge, the tax questions

**Read this before** Mode 3, with `deferred-price.md` for how the price is fixed and paid. Every figure lives on the `Price` tab of the deal file, typed once, with its source and status (`confirmed`, `to document`, `assumed`). Documents read it from there.

## 1. Enterprise value, as a range

The methods, their inputs and their cross-checks are `funding-round-ops/references/valuation.md`: applied as written there, not restated. What a sale adds:

- **Three cases, always**: Low, Base, High. A single figure is written nowhere.
- **Normalised earnings.** Before any multiple is applied: the owner's pay set at a market level, one-off costs and income taken out, terms with related parties restated at arm's length. Each adjustment is a line of the valuation note with its evidence; a buyer reverses the ones it cannot verify.
- **Stand-alone and with synergies, side by side.** What the business is worth on its own, and what it is worth to this buyer. On the buy side the offer rests on the first, and the second is the room to negotiate. Every figure says which one it is.
- **The valuation note** is the document of `funding-round-ops`; this skill cites it in `Source`.

## 2. From enterprise value to equity value

```
equity value = enterprise value + cash - financial debt - debt-like items + (working capital - target)
```

The arithmetic is simple; the money is in the definitions. Each term becomes a defined term of the agreement, and each item is argued one by one. Every item is a row of `Price`, typed as a positive amount in its `Group`.

| Group | What is settled |
|---|---|
| `cash` | which cash counts. Argued out: cash the business needs to run, cash held abroad or pledged, customers' money |
| `debt` | loans, drawn facilities, shareholder loans, accrued interest, the cost of repaying early |
| `debt-like` | one row each, each a negotiation (list below) |
| `working capital` | the level expected at closing: which lines are in, on which accounting policies |
| `working capital target` | the normal level, usually an average over a period long enough to cover the season. The period and the policies are stated, and negotiated |

**Debt-like items to look for**, each classified by agreement, never assumed:

- tax owed for periods before closing;
- bonuses, holiday pay and severance accrued and unpaid; pension shortfalls;
- leases, where the parties agree to treat them as debt;
- payments still owed for earlier acquisitions;
- customer deposits, and income received for work not yet done;
- grants that may have to be repaid;
- supplier balances stretched beyond their terms; investment put off;
- the costs and bonuses the deal itself triggers.

A buyer moves items from working capital into debt, where they cut the price in full. Whoever writes the definitions first sets the starting point: **the bridge goes into the letter of intent as a schedule of definitions.**

## 3. The three cases on the tab

Low, Base and High are cases of the equity value, not of each line. In the Low case every line takes the amount that goes against the price (lower enterprise value, more debt-like items, less working capital); in the High case, the amount that favours it. The opening tab adds each case and draws the Base case as a bridge.

`Not allocated` on the opening tab is the equity value less everything listed as paid (`deferred-price.md`). It reads zero when the price is fully described; anything else is a line in **Needs you**.

Before an offer and before signing, every line still `assumed` or `to document` is listed with what would confirm it.

## 4. Taxes and duties: questions for the tax adviser

Listed in the deal memo under **What counsel must confirm**, each with the official source to read (`standards/legal-sources.md`). None is answered here, and no rate, threshold or holding period is stated.

- Shares or assets: what does each mean for the seller's gain, the buyer's future deductions and the company's own taxes?
- Which duties and taxes fall on the transfer itself: on shares, on assets, on real estate the company holds?
- Does indirect tax apply to a transfer of assets, or of a business as a whole?
- How is the seller's gain taxed, for individuals and for companies, and can earlier steps change that?
- Do tax losses survive a change of owner?
- Is deferred price paid to sellers who stay employed treated as price, or as pay?
- Is anything withheld on payments across a border?
- Who bears each tax under the agreement?

Questions whose answer may depend on steps taken long before signing are asked at the readiness stage (`readiness.md` §3).

## Checks for this file

- [ ] Three cases on every line; the valuation reference cited, its methods not restated.
- [ ] Every `debt-like` item its own row, with source and status; the working capital target states its period and policies.
- [ ] The bridge attached to the letter of intent as definitions.
- [ ] `Not allocated` reads zero, or the gap is explained.
- [ ] The tax questions listed with their sources; no rate, threshold or treatment stated.
