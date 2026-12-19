# Freedom to operate: the screen

**Read this before** the Freedom to operate mode: may we build, sell and use what we plan without infringing someone else's patent. It is independent of whether we ever file one.

## 1. A screen, not an opinion

A freedom to operate opinion is a patent attorney's work. The screen finds the flags, reads the claims, ranks the exposure and hands counsel a scoped brief. **No output says the company is clear.** It says which patents counsel must look at, in which order, and why.

## 2. When it runs

- A patent was flagged by Founder-OS `market-discovery` (its patent landscape) or `market-intel-gap` (a competitor's patent exposure).
- What we intend to build resembles what a known patent holder sells.
- Before an architecture is committed, before a new market, before a round or a sale.

A blocking patent found before the design is fixed costs a redesign on paper; found after launch, it costs the product.

## 3. What is screened, and where

State first: **the product or feature**, by what it does and how, at the level of the design that exists; and **the markets** where it will be made, sold or used. A patent only binds where it is in force.

Patents are read in the official registers of those markets (`standards/legal-sources.md`), with the search logged: register, query, date, results, what was not searched. Queries describe the public technical field, never our unreleased design.

## 4. Per patent

| Step | What to record |
|---|---|
| **Identity** | number, title, holder as registered; whether the holder sells, licenses or litigates |
| **Family** | the same invention in other countries: which of our markets it covers |
| **Status** | applied for or granted; in force, lapsed, expired; the expiry date. Read in the register, dated |
| **Independent claims** | read in full. Never the title or the abstract: only the claims bind, and the independent ones are the widest |
| **Element by element** | split each independent claim into its elements. For each: does our design do this, `yes`, `no`, `unclear`, and which part of it. A claim is met only if every element is |
| **Reading** | one word, below |
| **Ways around** | which element we could avoid, what that changes in the product, the effort as the team estimates it |
| **What counsel would test** | earlier work that may make the claim invalid (from the `market-discovery` sweep), a narrower reading of a term, a licence implied by a component we buy |

| Reading | Meaning |
|---|---|
| `low` | not in force in our markets, or an element is plainly absent from our design |
| `narrow` | arguable, and one cheap change removes the doubt |
| `material` | every element appears met, in a market we need; a way around exists at a real cost |
| `blocking` | every element appears met and no way around keeps the product what it is |

A published application is not yet a right and its claims may change: it is listed as `applied for`, read again at each Status run, and never rated below `narrow` for being ungranted.

## 5. Ranking

By reading, then by the cost of changing course: `blocking` and `material` first, and among them what is hardest to redesign. For each of the first five, the options in one line each: design around, ask for a licence, challenge, change the market, accept the risk with counsel's view.

## 6. The output (`ip-fto-<subject>.docx`, three pages plus one table)

1. What was screened, for which markets, on which date, and what was not searched.
2. The table: one row per patent with holder, markets, status, reading, the claim elements at issue.
3. The first five in detail: the claim quoted, the element by element reading, the ways around.
4. **The brief for counsel**: the exact questions, patent by patent, with what we found. A quote to ask for, never an estimated cost.
5. `Next`, the closing line, **What counsel must confirm**.

Our design enters the document only as far as a comparison needs. Where that would reveal an unfiled invention of ours, the document is restricted.

## 7. After the screen

- The screen is a dated document, not rows of the register: the product's row in `Assets` gets one line, "screened on `<date>`, `<n>` flags, highest `<reading>`", with a link.
- A design change decided to avoid a claim goes to Founder-OS `product-design` as decided, with the patent it answers.
- A `material` or `blocking` flag is a row of `Risks` in the compliance register (`compliance-ops`) and a line in **Needs you**.
- A licence to negotiate goes to `contract-ops`.
- Repeated when the design changes, when a listed application is granted, and before a sale.

## Checks for this file

- [ ] Product, markets and date stated first; the search logged; **not searched** present.
- [ ] Every patent has holder, family and status read in the register, dated.
- [ ] Independent claims split into elements, each `yes`, `no` or `unclear` against our design.
- [ ] One reading per patent; no cost of counsel estimated; "clear to operate" appears nowhere.
- [ ] `material` and `blocking` flags in `Risks` and in **Needs you**.
