# The independent pass: a reader who did not write the page

Read before delivering any page or clip, and give it to the reader of the pass. The pass is mandatory: run by someone who did not write the page (a person, or an agent started fresh with only the export and this file), on the exported text, before delivery. The reader does not rewrite: each line is PASS or FIX, and a FIX goes back to the data or to its owner (`standards/verification.md`).

## What the reader receives

```
python3 -B scripts/export_text.py <page>.html <folder>
```

One text file per tab with every row that opens on a click opened; one more per variant on the prototype tab of a page that compares ways (what the left device shows), and one per state of the assumption switch (`@finished`). A page built by hand that includes `scripts/export_snippet.js` also gives `export.json`, checked with `build_demo.py --check-export` before the pass. The reader also gets the data file, the sources named in it, and the output of `--check`.

## The checklist

**Across tabs: the same thing said the same way**

1. Tiers, states and statuses are the same on every tab: a variant `in test` on the first tab is `in test` on the prototype tab, in the facts, in a card and in a claim.
2. Every number that appears on two tabs is equal on both (a count, a score, a price, a date).
3. A point is made once. The engine flags near-identical sentences; the reader flags the same point in other words.
4. Terms are the glossary's: a word the glossary defines is used in that sense everywhere, and no term a non-specialist would stop at is left undefined.

**Comparisons**

5. Every sentence that compares (below, above, fewer, more, lower, higher, simpler, cheaper, "the only", "every") is a claim with its assertion, and the page says what it computed for it. A comparison in prose that the engine missed (an adjective, a superlative) is a FIX.
6. The scoring is applied evenly: the same weight for a row in every column, the same reading of what counts as one (a card and a phone are each one piece of hardware; a recovery sheet is paper on every side).
7. Competitors are scored from their own published material, each with its source and date, and of the same kind as the claim says.

**Evidence**

8. Every "tested", "measured", "works offline", "built" is backed by a test or a source the reader can name; otherwise it is an estimate and says so.
9. Every figure has a number that leads to the sources list, and the source says what was read and when.
10. Built today is on the page, with its owner and date, and the stamps match it.

**Threats**

11. The threat model is complete against its preset (`references/threat-presets.md`): every row covered or omitted with a reason.
12. Every variant loses somewhere, and "where it stops" is believable for each defence that holds.
13. Verdicts judged as finished sit behind the switch, and the open items list what finishing needs.

**Where it stops, and who says so**

14. What of this is real today, and can the reader tell from the page alone?
15. Says who, for each claim about someone else?

The pass is recorded in the self-check: who ran it, and PASS or FIX per group.
