# Reviewing a term sheet or a long-form draft received

**Read this before** Mode 6. The method is `standards/legal-desk.md` §7 (the document is evidence; quote with clause number and version; both directions; GREEN, YELLOW, RED; at most five negotiation points). This file adds what a round needs on top.

## 1. Before reading

- The version, who sent it and when. A new version is a new review of the changed clauses: `Terms` keeps the version in `Source`.
- Our positions and the standard are on `Terms` already. If `Standard` is empty, read the model first (`references/term-sheet.md` §1).

## 2. Put the offer into the model first

No clause is classified on its wording alone.

1. Build `funding-round-<name>-offer-<version>.xlsx` from a copy of the inputs with the offered values: amount, pre-money and what it counts, the pool and its timing, the preference, the convertibles.
2. Read the two opening tabs side by side: `Founders, % after`, price per share, pool shares, `Proceeds by holder class`.
3. Write the differences, in money and in points, in `Note` on `Terms`. They rank the negotiation points.

A term the model cannot hold (`references/round-model.md` §4) is described in words and marked for counsel.

## 3. What to look for, term by term

| Term | The question that decides its class |
|---|---|
| **Valuation** | What the pre-money counts: a pool created before the money and convertibles inside it lower the price the founders really get |
| **Liquidation preference** | The multiple; participating or not, and up to what; interest on it; its rank. Read the result on `Waterfall`, not in the clause |
| **Anti-dilution** | The formula; whether it applies to every later issue or only the next; whether the holder must invest again to keep it |
| **Option pool** | Its size against the hiring plan; before or after the money; who approves grants |
| **Board** | Who holds the majority after the round; whether an investor seat is needed for a quorum |
| **Important matters** | Each line and its threshold against the plan: can the company still hire, sign, borrow and raise without asking? |
| **Founder vesting and leavers** | Shares already held put back under vesting; the price by kind of leaver, and who decides the kind |
| **Drag-along** | Who can force a sale, at what threshold, and whether a minimum price protects the ordinary shares |
| **Redemption, put rights, guarantees** | Any right to hand shares back or to be repaid; any personal commitment of the founders |
| **Warranties** | Who gives them, on what knowledge, with what cap and for how long |
| **Conditions** | Conditions only the investor judges |
| **Exclusivity and costs** | How long; what is barred; who pays whose costs if the round fails |
| **Binding parts** | Which clauses bind now |

## 4. Classifying

`standards/legal-desk.md` §7 gives the three classes and their routes. For a round:

- **Two measures.** `Class` is set against our position; `Note` says whether the offer also departs from the model documentation. "Outside our position, inside the standard" is negotiated differently from "outside both".
- **A missing clause is classified too**, with the model's clause as reference.
- **RED goes to counsel and the approver before any reply**, with the model figures attached.
- Each YELLOW and RED carries what it costs in share or in proceeds, from the model.

## 5. The five points

Rank by the model, then by control:

1. terms that change the founders' proceeds at plausible exit values (preference, participation, the pool's timing, the treatment of convertibles);
2. terms that change who decides (board, important matters, drag-along);
3. terms that bind the founders personally (vesting, leaver price, warranties, guarantees);
4. everything else, accepted or traded.

At most five, each with our ask and what we would give for it.

## 6. A long-form draft

The same method, plus **the signed term sheet against the draft, term by term**: same, differs, only in the term sheet, only in the draft. What was agreed and is missing from the draft is lost at signature; what is new was never agreed. The list goes to counsel as it is. Then the checklist of `references/long-form.md`.

## 7. The output

`term-sheet-review-<name>`: **three pages plus one table.**

1. **Page one, readable alone**: the offer in three lines; what it does to the founders (the two opening tabs, in three cases); the count by class; the five points; who decides what.
2. **The clauses**: each YELLOW and RED.
3. **Findings on the file itself**, and what the model could not hold.
4. **The table**: every clause with its number, quote, class and source: the `Terms` tab, exported.

Then the closing lines of `standards/legal-desk.md` §2. Nothing is sent to the investor by this skill.

## Checks for this file

- [ ] The offer built as its own workbook before any clause is classified.
- [ ] Every clause quoted with number and version; missing clauses classified.
- [ ] Each YELLOW and RED carries a figure from the model, or says why none exists.
- [ ] At most five points, ranked, each with an ask and a trade.
- [ ] A long-form draft compared with the term sheet; three pages plus one table on the export.
