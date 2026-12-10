# Deck kit: how every Exec-OS deck is built

Read by `investor-pitch-ops` and `collateral-pitch-ops`. **A deck is a design system in a container, not a format.** Three versions of one deck were rejected on look before the content was read ("the design sucks", then "I like the style but light mode and more readable"); the system has to be in the skill, not in the taste of whoever runs it.

## The kit

- **Tokens first.** The issuer's brand tokens where they exist (Founder-OS `brand-system` design-system spec, or the brand package the user names); otherwise the default Google Slides look: Arial, black text on white, no colour that reads as a brand choice. Light and dark from one switch.
- **Masters:** title, section, statement, two-column, full-bleed figure, table, appendix.
- **Blocks:** stat blocks, nodes and flows, a timeline, a ring, bars, a two-axis map, a comparison table, icons, procedural backgrounds.
- **One accent**, plus at most one second accent **scoped to one named class of thing** (one product line, one customer class) and nowhere else.
- Where a packaged kit exists for the issuer (a `deckkit/` folder with theme and blocks), it is the implementation of this spec and is named in the deck's build note.

## Every slide, the same anatomy

The decks that worked share it:

1. **A headline that is a statement**, not a topic: "The rules turn energy into revenue", not "Market drivers".
2. **One visual carrying the content**: a diagram, a chart, a stat block or a table. Prose is the caption, never the content.
3. **A status chip on every claim that is not yet fact**: `IN ALPHA`, `PROTOTYPE`, `PLANNED`, `HYPOTHESIS`, `A RULE`, `PUBLIC PRICE, VERIFIED <date>`, `ANALYST ESTIMATE`. The chip comes from the claims ledger status; a reader always knows what is built, what is planned and what is a guess.
4. **Visible words under budget**: about **110 per slide in an investor or lender deck, 140 in a customer deck**. The rest goes to speaker notes, the appendix, or a `data-tip` in an HTML companion. Speaker notes are outward content: they are checked like the slide, or removed (`standards/verification.md`). Print the per-slide count; over budget is a FIX.

**No AI-style decoration, with or without a brand.** No kicker or eyebrow above the headline (`04 / WHY NOW`), no spaced capitals, no grey micro title, no coloured section band, no coloured header row in a table, no grey title row above a table, no decorative rule. The brand sets the font and the colours of text and figures; it adds none of these. A reader who needs to know the section reads it in the headline.

## Slides that are mandatory where the data exists

| Slide | Reads from | Rule |
|---|---|---|
| **Positioning map** | Founder-OS `product-position`, Positioning and gaps | two axes, every named player a dot, **our path a line**, the date the players were verified |
| **Feature comparison** | `product-position`, Feature matrix | symbols `✓` shipped, `◐` partial, `no` only with proof, a `planned` chip for us; **the columns where we lose stay in** |
| **Vision and mission as a system** | `idea-scorecard`, Vision and Moonshot | drawn: the thing being changed at the centre, the classes of things it touches around it |
| **Business model as a ladder** | `business-model.xlsx`, Packaging, Pricing architecture | layer × size band, prices per cell, not tier cards |
| **Honest status** | the product state and the claims ledger | what is available now and what is coming, side by side, each with its chip |
| **Open questions** | the claims ledger, `to document` and `assumed` rows | what we know and what we do not know yet, in two columns |
| **Glossary** | the market primer glossary | appendix only, for readers outside the sector |
| **Sources and status legend** | the claims ledger and the sources register | appendix: each source with its date, and what every chip means |

## What never goes in a deck

- **Internal codes** (`UC-003`, `ICP-002`, `D07`). Traceability lives in the spine and the ledger; the deck carries the claim and, where needed, the public source.
- **A date invented for a plan.** Where dates are not decided, the roadmap says so ("conditions, not dates") and shows the exit condition of each phase.
- **A team page that hides the facts**: part-time, no entity yet, nobody full time are stated, because the reader will find out.

## pptx or HTML

**Ask once: review or presentation?** A deck that will be read, commented and forwarded is a review artefact: `pptx` with its PDF, because nobody can comment on HTML. A live walkthrough with embedded data and interaction is an HTML companion, built on the same tokens. `preferences.visual_artifact` decides the companion for everything else: `always` produce it beside the primary document, `ask` once per session, `never` skip it.

## Rendering is part of the run

**Every slide is rendered to an image and viewed before the file is saved**; the check prints `slides rendered and viewed: N of N, overlaps found and fixed: K`. On one project eleven overlaps were found that way before the founder saw a file. **Look at each rendered slide for anything banned above** (a kicker, spaced capitals, a band, a coloured table header) and remove it; the check prints `decoration found and removed: K`. Where rendering is not possible in the environment, say so and run the per-slide density check in its place. A **PDF goes beside every pptx**, same stem. Mechanics: `standards/print-and-build.md`.
