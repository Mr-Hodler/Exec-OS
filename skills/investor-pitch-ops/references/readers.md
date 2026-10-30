# Readers: the same facts, a different selection

The reader never changes a fact. It decides **which sections exist**, in what order, and in what vocabulary. Each document has exactly one primary reader, declared in its footer and in its metadata. **A reader switch that does not remove sections should not exist**: every document lists, before writing, what its reader does not get, and the self-check prints that list with the word count before and after.

Existing investors and the board are not here: reporting to people who already invested is `investor-management-ops`. Customers, partners and press are `collateral-pitch-ops`.

## Equity investor (a prospect)

- **Posture:** persuasive and evidenced. Upside, and the risks named before the reader finds them.
- **Lead with:** the shift and why now · the problem in the customer's words · what exists today · proof · market built bottom-up · the ask.
- **Does not get:** operational detail, internal org, margins per line unless asked, internal codes.
- **Framing example:** "From 350k to 1.2M ARR in four quarters; two thirds from one segment, named on slide 9."
- **Anti-patterns:** a hockey stick with no named driver · TAM by top-down multiplication with no bottom-up check · risks omitted (an investor who finds one later stops believing the rest) · a competitor slide claiming nobody else does this.

## Lender (a bank, a credit fund, a leasing company)

- **Posture:** prudent. The question is whether the cash covers the debt in the bad year too.
- **Lead with:** the request (amount, tenor, collateral) · repayment capacity, **DSCR every year and its minimum** · the downside and the fill or volume that brings DSCR to 1.0x · permits and contracts with their status · collateral · the documents the lender will receive.
- **Does not get:** TAM, upside scenarios as the headline, vision, equity return vocabulary (multiples, IRR to equity) unless asked.
- **Framing example:** "DSCR 2.8x in year one in the prudent case; break-even at 3 slots of 25; in the stress case DSCR 1.3x."
- **Anti-patterns:** a pitch deck sent to a bank · a benchmark presented as a quote · a permit described as obtained when it is pending · a fee to a third party stated as absent without a written confirmation.

## Grant evaluator or competition jury

- **Posture:** compliant and comparative: scored on a published rubric, against the other submissions in the round.
- **Lead with:** the funder's own sections, in the funder's order · innovation stated against the state of the art and the solutions already available, with the honest delta · a market built bottom-up · the implementation plan with milestones.
- **Does not get:** sell language, unverifiable superlatives, a top-down market figure with no build.
- **Anti-patterns:** an integration of existing technologies presented as innovation · market projections too large and unspecific · a missing mandatory annex.

## Insider (co-founder, core team, an advisor who was in the room)

- **Posture:** what changed, what is decided, what is open, who does what.
- **Lead with:** decisions and open questions; offers and prices in one table when tiers are named; the who-pays rule with its edge cases.
- **Does not get:** product description, why us, market primer, team page, margin columns.
- **Length:** two pages. Filed as internal, never pushed outside.
- One co-founder summary took seven drafts because each kept content the reader already knew.

## Voice

The issuer's voice comes from its brand (Founder-OS `brand-system`, or the brand package the user names): brand voice on for prospects, the founder's voice in selected moments (vision, why now); for a lender, plain and factual. Run `brand-voice:enforce-voice` when available, or a local consistency check, on every draft before delivery.
