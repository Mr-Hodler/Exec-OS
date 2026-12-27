# Design system rules

**Read this before** the System mode, before any value is written into a screen, and before another design skill is called. The project's design system wins over this skill's taste and over any other skill. Divergences: `divergences.md`.

## 1. The order of the sources

The project file names it (`sources_order`). A usual order: written decisions, the product model, the design system, the drawings, the code. Without an order every difference becomes a discussion. Where the file gives none, it is asked once and recorded.

## 2. Four rules with no exception

1. **Never a hand-written value where a token exists.**
2. **A missing token is proposed, never invented on the spot.** It goes into `system-gaps.md`: name, value, where it is needed, which existing token was tried and why it does not do. The owner decides; until then the screen uses the nearest existing token and says so.
3. **Never a new direction where a design system exists.** If the work needs something the system does not cover, stop and propose.
4. **If the design system and the product disagree, the design system wins**, unless a written decision says otherwise (`divergences.md` §1).

## 3. Tokens have a place

That a token exists is not enough: a font or a colour is allowed in some areas and not in others. These context rules are written in `tokens.rules` of the kit config (`only_in`, `never_in`, `must_match`), taken from the design system document, never invented. `computed_tokens.py` reads the rendered style against them (`app-quality-ops/references/design-system-conformance.md`).

**After a design system is imported, check the rendered style before retouching single pages.** Base rules written outside the layers of the stylesheet can beat every component: one cause then looks like dozens of separate defects.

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

Where a page carries a customer's brand, the project file says which pages (`host_brand`). **The host changes the header, the colours and the fonts. States, trust marks, actions and system pages stay the product's.** The host's colour passes a contrast check on every page that carries it; one that fails is reported with its measure.

## 7. Other design skills

| Skill | Use |
|---|---|
| `unslop` | Where a design system exists: only its list of signs, as things to look for. Its whole method only where none exists, and after the owner approved the direction |
| Style libraries, taste packs | May feed a direction proposal only where no design system exists |
| `design:design-critique`, `design:ux-copy`, `design:design-system`, `design:design-handoff` | Grids to use inside a step |
| `design:accessibility-review` | It is on WCAG 2.1: this skill states 2.2 itself (`accessibility-and-speed.md`) |

**Known conflicts with `unslop`, each settled for the project:** its spacing grid against the project's own scale; its ceiling on font weights against a heavier weight the design system gives to key figures; its ban on greetings in titles against an approved design that greets the person by name. Without the rule "the project wins" the two skills undo each other.

**Without a design system.** Propose one direction on one screen and stop until the owner approves (`replies.md` §3). Palette and typeface are decided by Founder-OS `visual-identity`: the proposal is provisional and goes there.

## 8. Exchange format

The Design Tokens Format Module of the Design Tokens Community Group is a possible exchange format between tools, never an obligation. Its text is read at run time; no version is stated from memory. A project living well in stylesheets stays there.

## 9. What System mode delivers

`system-gaps.md`: the tokens and components to propose, each with its reason; section 4 marked present, missing or not needed; the context rules to add to the kit config; the divergences (`divergences.md` §5).

## Checks for this file

- [ ] Order of sources read from the project file, or asked once and recorded.
- [ ] No hand-written value; each missing token in `system-gaps.md`, none invented.
- [ ] Context rules in the kit config, from the design system document; rendered style checked after an import.
- [ ] The eleven points of section 4 marked present, missing or not needed.
- [ ] Host brand: what changed and what stayed; the host colour measured.
- [ ] `unslop` and other design skills used only as section 7 allows.
