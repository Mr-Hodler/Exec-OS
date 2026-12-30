# Design system rules

**Read this before** the System mode, before any value is written into a screen, and before another design skill is called. The project's design system wins over this skill's taste and over any other skill, wherever it lives: the code, a design tool, a document. It is never contradicted: at most a proposal feeds it (`system-proposals.md`). Divergences: `divergences.md`.

## 1. The order of the sources

The project file names it (`sources_order`). A usual order: written decisions, the product model, the design system, the drawings, the code. Where the file gives none, it is asked once and recorded.

## 2. Five rules with no exception

1. **Never a hand-written value where a token exists.**
2. **A missing token is proposed, never invented on the spot.** It goes into `system-gaps.md`: name, value, where it is needed, which existing token was tried and why it does not do. The owner decides; until then the screen uses the nearest existing token and says so.
3. **Never a new direction where a design system exists.** If the work needs something the system does not cover, stop and propose.
4. **If the design system and the product disagree, the design system wins**, unless a written decision says otherwise (`divergences.md` §1).
5. **A default of this skill that looks better than a decided value is never applied.** It becomes a proposal, with its reason and its measure, to whoever owns the system, in the form its home accepts. So does a correction the owner makes by hand (`system-proposals.md` §3, §4).

## 3. Tokens have a place

That a token exists is not enough: a font or a colour is allowed in some areas and not in others. These context rules are written in `tokens.rules` of the kit config (`only_in`, `never_in`, `must_match`), taken from the design system document, never invented. `computed_tokens.py` reads the rendered style against them (`app-quality-ops/references/design-system-conformance.md`).

**After a design system is imported, check the rendered style before retouching single pages.** Base rules written outside the layers of the stylesheet can beat every component: one cause then looks like dozens of separate defects.

Tokens may travel between tools in the format of the Design Tokens Community Group, read at run time: never an obligation.

## 4. The software part a site-born system lacks

A system made for a site does not cover an application. System mode checks each of these and proposes what is missing:

- three distinct surfaces (ground, panel, raised);
- a row on pointer and a row selected;
- the roles of the accent: action, selection, urgency, each apart;
- a minimum size for labels;
- compact controls for tables;
- colours for data and for graphic views, apart from the colours of the interface;
- states, each with colour and shape or text;
- the style of an explained term, apart from a link;
- rules for corners;
- an invisible touch area larger than the mark;
- where the product makes documents: a minimum body size in print, and selectable text in the PDF.

## 5. Colour

- A new meaning gets a new colour with its own name; the strong colour belongs to the data; meaning never rests on colour alone (`redesign.md` §4).
- Two state colours too close that are both tokens are a decision for the owner, with the numbers, never a silent change.

## 6. Host brand

Where a page carries a customer's brand, the project file says which pages (`host_brand`). **The host changes the header, the colours and the fonts. States, trust marks, actions and system pages stay the product's.** The host's colour is measured for contrast on every page that carries it; a failure is reported with its measure.

## 7. This skill's defaults, and other design skills

**A default of this skill applies only where the project has no token or decision**: a spacing grid, a ceiling on weights, a naming habit. What the project decided stays (`direction-and-passes.md` §1). A standard is not a default: the WCAG figures hold whatever was decided; a token that breaks one goes to the owner, with its measure.

The `design:*` skills are grids to use inside a step, under these rules (`boundaries.md` §1).

**No written design system: the code is read first.** Coherent code is a system, written down as found and shown to the owner before any default applies (`system-proposals.md` §2). **None at all:** five lines, one direction on one screen, then the stop (`direction-and-passes.md` §3); palette and typeface are decided by Founder-OS `brand-system` (Identity mode).

## 8. What System mode delivers

`system-gaps.md`: the tokens and components to propose, each with its reason; the proposals to the system (`system-proposals.md` §3); section 4 marked present, missing or not needed; the context rules to add to the kit config; the divergences (`divergences.md` §5); the guide, where it was written from the code.

## Checks for this file

- [ ] Order of sources read from the project file, or asked once and recorded.
- [ ] No hand-written value; each missing token in `system-gaps.md`, none invented.
- [ ] Context rules in the kit config; rendered style checked after an import; section 4 marked; the host colour measured.
- [ ] A default applied only where the project has no token or decision; a better-looking one proposed, never applied.
- [ ] With no written system: the code read, written down, shown to the owner first.
