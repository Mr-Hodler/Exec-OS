# Boundaries

**Read this before** answering a request that may belong to another skill, and before calling one from inside a mode. One sentence holds the line: `product-design` decides what the product is; this skill decides how it is used and how it looks, and carries it through; `app-quality-ops` proves that it works.

## 1. The neighbours

| Skill | It owns | What passes |
|---|---|---|
| Founder-OS `product-design` | what the product is: jobs, use cases and their ids, the user and customer journeys, by stage | **Upstream.** Its use cases and user journey are the entry of a flow. No use case id is minted here; a journey is not redone |
| Founder-OS `brand-system`, its Identity mode included | the brand, the voice, the name, the logo, the palette, the type, the measured tokens; the design system and its application to a site, a landing page, social formats and documents | **Upstream.** This skill applies the tokens and never changes them. Of a site or a landing page it owns the words and the check of use once built (`site-check.md`); what it finds in the look goes back as a proposal (`hand-overs.md` §4) |
| Founder-OS `icp-ops` | who the users and the customers are | Upstream: the roles' real situations |
| Founder-OS `interviews-testing-ops` | interviews and tests with real people | This skill says what must be tried and receives the results as problems (`fix-loop.md` §7) |
| Founder-OS `product-manager` | what is built and when | A new function found while designing is proposed there, not slipped into a screen |
| `app-quality-ops` | testing the running application; the visual measures; the closing criterion. It never fixes or redesigns | **Downstream, the measurer of the loop.** It receives the acceptance criteria and returns defects (`hand-overs.md` §3). Its scripts are called, never copied |
| `test-quality-ops` | whether the tests catch defects | Its visual mutation proves the checks this skill relies on, and pins a fixed defect |
| `product-demo` | demonstrations, decision decks, clickable prototypes, video. Not production screens | A clickable prototype for a decision is asked there (`prototype-hand-over.md`) |
| `engineering-stack-report` | what is built and what runs | It reads the design system for its own page; it designs nothing |
| `design:design-critique`, `design:ux-copy`, `design:design-system`, `design:design-handoff`, `design:accessibility-review` | short grids, one task at a time | Used inside a step. They do not see the running product, keep no decisions, design no flow |
| A chart skill, where installed (`dataviz`, `data:data-visualization`) | charts | Called for a chart, with the data colours of the design system; which chart, `charts-and-maps.md` §1 |

A skill not installed is named as missing; nothing is invented in its place. Platforms in scope, the kinds of rule and the limits of the method: `platforms-and-limits.md`.

## 2. Requests sent on

| Request | Goes to | This skill never |
|---|---|---|
| "Draw me a logo", a name, a palette | Founder-OS `brand-system` (Identity mode) | draws or names |
| How a site, a landing page, a social format or a document looks | Founder-OS `brand-system` | composes or restyles one |
| "Define my product from scratch" | Founder-OS `product-design` | invents use cases |
| Prices, plans, what to charge | Founder-OS `revenue-business-model` | sets a price on a screen |
| A security attack, a penetration test | `pentest-ops`, `security-audit-ops` | attacks anything |
| "Test the whole application like a user" | `app-quality-ops` | restates its measures |
| A deck, a demo, a launch video | `product-demo`, `collateral-pitch-ops`, `investor-pitch-ops` | builds one |
| "Are my tests any good" | `test-quality-ops` | judges a suite |

The reply names the skill, says why in one line, and stops. A part of the request that is this skill's (the screen where a price is shown) is done.

## 3. Inside another skill's run

When `app-quality-ops` or `engineering-stack-report` meets a screen that needs a redesign or a fix, it lists it and points here. When this skill meets a weak test suite, a secret or a security defect, it lists it and points there. Other skills may still send interface critique to the `design:*` grids: where this skill is installed, the design of flows and screens comes here.

## Checks for this file

- [ ] Each part of the request placed: this skill's part done, the rest sent on with one line of why.
- [ ] No use case, name, logo, price, attack or deck produced here.
- [ ] Tokens applied, never changed; no measure of `app-quality-ops` restated or copied.
- [ ] A missing neighbour named as missing.
- [ ] A site's look, a social format or a brand document left to `brand-system`; what the check of a built site finds in the look returned as proposals.
- [ ] Platforms and limits as `platforms-and-limits.md`.
