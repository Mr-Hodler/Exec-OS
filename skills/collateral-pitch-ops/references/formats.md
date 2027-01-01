# Formats: what each document for customers, partners and press contains

Per document: the reader, the skeleton, the length, the file name. A required spine block that is `MISSING` stops the document; an optional one is omitted and noted. Nothing invented to fill a slot.

## Sales deck (the master)

**Reader:** a prospect customer in a meeting or a first read. **12 to 17 slides plus appendix**, `sales-deck.pptx` with `sales-deck.pdf`. Built per `standards/deck-kit.md`, about 140 visible words per slide.

The order that worked:

1. **Cover**: what changes for them, in one line ("You have things to say, not time to write them").
2. **The shift or the pain**: their situation now, in their words, with what it costs them.
3. **Today**: how they solve it now, the alternatives they actually use (from `icp-ops`, observed, not assumed).
4. **What it does for you**: three to five outcomes, each in the customer's words, each with its status chip (`IN THE PREVIEW`, `EARLY VERSION`, `COMING`, `A RULE`).
5. **One slide per customer type** where the offer differs by segment: their situation, what changes, the money.
6. **How it works, in plain words**: one diagram, no architecture jargon.
7. **Works with what you have**: integrations, equipment, data, named.
8. **Rules, not settings**: the promises that hold whatever the plan (approval, data ownership, no training on their data), each a `A RULE` chip.
9. **Honest status**: what is available now, what is coming, side by side.
10. **Proof, honestly**: the evidence there is, its size stated ("one contractor, one data centre, our own building"). A customer, partner, logo or quote appears only with a ledger row "consent to be named"; otherwise proof is stated by size and segment.
11. **Where we sit**: the positioning map, two questions, every alternative a dot.
12. **Feature by feature against the alternatives**: the columns where they win today kept in, verified on a date.
13. **How to start and what it costs**: the entry path (a free session, a pilot on one real project), the price ladder in the customer's units.
14. **Questions you may be asking**: the three real objections and the honest answers.
15. **The next step**: one concrete action, with whom.
16. **Appendix**: glossary, sources, the status legend.

**Never in a sales deck:** the funding round, valuation, investor metrics (TAM as a headline, multiples, returns), internal margins, team org beyond who they will deal with.

**Master and variants.** This skill writes the master. Variants per vertical, channel or campaign are `marketing-ops` (Founder-OS) as part of its content cascade, and cite the master's version.

## One-pager

**Reader:** a prospect in outbound or after a call. **1 page**, `sales-one-pager.pdf`. Problem in their words · the outcome · three differentiators · one proof point with its size · the next step and contact.

## Product deck

**Reader:** a buyer's technical or operational team. **15 to 30 slides**, `product-deck.pptx`. Capability map with status chips · scenario walkthroughs · architecture and security · integrations · data handling · roadmap with conditions, not dates. Architecture, security and authentication content comes only from the outside copy of `engineering-stack-report` and from published API documentation: no hostname, resource identifier, account or finding.

## ROI calculator

**Reader:** the buyer who has to justify the purchase internally. `roi-calculator.xlsx` plus a one-page memo. Inputs the customer edits (light yellow fill), every default with its source, the calculation by formula, a sensitivity on the two inputs that move it most, and the memo stating every assumption. **No ROI claim without its stated assumptions.**

## Partner deck

**Reader:** a strategic or ecosystem partner. **8 to 12 slides**, `partner-deck.pptx`. Mutual value · customer overlap · the integration surface · commercial mechanics (as published, offered or agreed, from Founder-OS `gtm-bd`) · the next step.

## Integration brief

**Reader:** the partner's technical team. **3 to 5 pages**, `integration-brief.docx`. Technical surface · data flow · authentication · support model · joint go-to-market. Architecture, security and authentication content comes only from the outside copy of `engineering-stack-report` and from published API documentation: no hostname, resource identifier, account or finding.

## Press kit

**Reader:** journalists. Folder `press-kit/`: boilerplate · founder bios · fact sheet (every figure with its source and date, consistent with the investor documents) · approved quotes · images and logos with their rights · contact. A customer, partner, logo or quote appears only with a ledger row "consent to be named"; otherwise proof is stated by size and segment.

## Launch page

**Reader:** the public. One page, `launch-page.html`: hero · problem · outcome · proof · call to action. Built on the issuer's design tokens, self-contained.

## File names

The reader is in the name: `sales-deck`, `sales-one-pager`, `product-deck`, `roi-calculator`, `partner-deck`, `integration-brief`, `press-kit/`, `launch-page`. A PDF beside every pptx that leaves.

**Where the files go.** For a company with a Founder-OS project: its `09-narratives/` folder, under the project's canonical names (`narrative-sales-deck`, `narrative-sales-one-pager`, `narrative-product-deck`, `narrative-roi-calculator` ...), because a filename does not follow a skill's move; the spine is `pitch-spine.yml` at the project root. For any other subject: beside its brief, under the names above. With `investor-relations-ops` (board pack, investor letter) and `engineering-stack-report` (the technical dossier, in `03-product/`), these are the only Exec-OS skills that write into a Founder-OS project, and there they follow its output rules: the internal changelog block at the top, the previous version archived to `_OLD/YYYY-MM/`, one row per document in `START-HERE` (Founder-OS C11). `data-room-ops` reads those signals to decide what is final.
