# Verification before anything leaves

**Whoever wrote a document does not clear it.** Every outward document gets a pass by a reader who did not write it, and **the verifier reports, it does not rewrite**: fixes go back to the source (the model, the claims ledger, the intake), and the document is regenerated.

## Short documents (under 3 pages): the inline checklist

A full adversarial pass is too heavy for a two-page teaser. Run these, print each line with PASS or FIX, and do not deliver on a FIX:

1. **Numbers recalculated from zero**, from the model inputs, not read back from the document.
2. **Every citation resolves**: each `[n]` in the text has a source, and every listed source is cited.
3. **States consistent** across subtitle, body, risk table, timeline, next steps and disclaimer (permit, financing, contract, title).
4. **Every metric labelled** and carrying its denominator; simple and compound side by side where annualised.
5. **Every assertion has a ledger row** with status `confirmed`, or carries the hedge its status requires; no `assumed` row stated as fact.
6. **One subject**: no fact from another project in the folder, unless labelled as a benchmark.
7. **No em dash** anywhere in the output.
8. **Print floor met** (`standards/print-and-build.md`) and the page count asserted.
9. **For a technical document from `engineering-stack-report`: the tier check.** The first page says which copy it is. No finding or alert in detail, no account holder, no identifier of a resource, no place where a secret is kept. Security appears as a posture summary and counts. Every link in it points to an outside copy.
10. **Outward hygiene.** No link to a drive, a repository, a workspace page or a local path; a room pointer is the room's name. Speaker notes, comments, tracked changes, hidden slides and sheets, external workbook links are read as outward content or removed. Author, company and path properties cleared. Embedded metadata limited to the block `standards/pitch-spine.md` defines.
11. **The look, checked on the rendered file.** Opened, not assumed: no fill in a document and no colour in a workbook beyond the header, the banding and the status chips; no grey label, kicker, spaced capitals, odd font, band or merged header (`standards/print-and-build.md`); a length the reader asked for counted on the export; every table with its column widths set; no internal id, names only. In a workbook, three links clicked and one column filtered.

## Long documents (memo, deck, business plan, FAQ, DD answers): the adversarial pass

The pass that returns the challenge list a competent reader would produce, by severity, plus the lines to add for gaps that cannot be closed. Run it with the skill that reads from the other side of the table:

| Subject | Verifier |
|---|---|
| Real estate development | `realestate-os:deal-validator` Mode B, when installed |
| A company raising equity | `investor-os:venture-dd` (early stage) or `investor-os:private-equity-dd` (mature, buyout), reading the document as an investor would |
| An asset or vehicle financed by debt | the lender checklist below, then `investor-os:private-equity-dd` on the cash flows if it is installed |

Where the verifier skill is not installed, run the short checklist plus the questions below, and say in the report which pass was run. **Line 11 of the short checklist (the look, on the rendered file) runs on every document and workbook, long or short.**

## The lender checklist

1. Is the DSCR shown **every year and as a minimum**, with the downside case?
2. Is every capex line an offer or a labelled benchmark?
3. Are partner fees, owner payments and reserved inventory stated as **contracted** or **indicated**?
4. Is every permit and authorisation in the permits table with its status and authority, and does the **intended use comply with the local ordinance and licence conditions**?
5. What is the collateral, and on what basis is it valued?
6. What documents will the lender receive, and when?
7. Is anything upside-only (market size, vision) taking space a lender would give to coverage?
