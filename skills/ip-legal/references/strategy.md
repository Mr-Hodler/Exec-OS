# IP strategy: the inventory, the route per kind, the brief

**Read this before** the Strategy mode: the first run, the yearly review, and before a round or a sale.

## 1. The inventory

One row of `Assets` per thing the company relies on, built from what exists, never from memory:

- Founder-OS `product-design`: what is distinctive in the product (inventions, software, designs, data).
- Founder-OS `brand-system` (its Identity mode draws the logo): names, logos, domains, handles.
- The repository the user names, read only, or the dossier of `engineering-stack-report`: code bases, outside components, who wrote what.
- `contract-register.xlsx` of `contract-ops`, family `licence`: what we license in and out.
- The user: know-how nobody wrote down, registrations held in a personal name.

Every row says **what it is used in**: the product or the revenue that depends on it. A product with no asset behind it is a finding.

## 2. The route per kind

The skill proposes; the founder or the board decides; the decision and its date go in `Decision`.

| Kind | Routes | What decides |
|---|---|---|
| `mark` | register, in the classes and markets we sell in | `trademarks.md` |
| `invention` | file a patent, keep secret, publish so nobody else can patent it, nothing | `patents.md` |
| `software` | source kept secret, or published under a licence; owned through the chain of title | `open-source.md`, `chain-of-title.md` |
| `design` | register the appearance where it sells the product | the markets; how fast the look changes |
| `domain` | registered to the company, never to a person | who the registrant is |
| `know-how` | the secret protocol | `trade-secrets.md` |
| `content`, `data` | contracts with whoever supplied it, secrecy, the rights the law gives without registration | read per jurisdiction |
| `licensed in` | nothing to protect: terms to keep | can the licence end, and what then |

Which rights arise without registration, and for how long, is read at run time (`standards/legal-sources.md`), never assumed.

- **Status**, one word: `registered`, `filed`, `protected` (a secret under the protocol, or a work whose chain of title is complete), `unprotected`, `lapsed`.
- **Priority** is tied to an event, never to a guessed date: `now` (before the name is public, the first disclosure, the release, the round), `next`, `later`.
- **Markets**: where we sell, where we build, where a copier would make or sell. Not "everywhere".

## 3. What a reader checks

An investor, a buyer or a lender reads a company's IP along these lines. Each is a line of the brief with one state: `in order`, `gap`, `not checked`.

| Line | The question |
|---|---|
| Ownership | does the company own all it relies on, or is part licensed, or still with a person (`Chain of title`) |
| Registered rights | scope, territories; granted or only applied for; still valid, or lapsed for lack of use or of a fee |
| Outside components | does any licence force us to publish our own code (`Open source`) |
| Source code | who can reach it, employees and customers included, under which agreement or escrow |
| Hardware | outside parts we cannot replace: a single supplier goes to Founder-OS `risk-strategy` |
| Licences in | can a key licence be ended easily; does it survive a sale of us or the licensor's failure |
| Licences out | did we give away exclusivity, a territory, a long term, a right to buy our IP |
| Fit | do our rights cover the products we sell, in the markets we sell them |
| Filing strategy | is there one, and who runs it |
| Freedom to operate | screened or not, for which product, where |
| Watching | does anyone look for conflicting filings |
| Disputes | claims against us and by us |

## 4. The IP brief (`ip-brief.docx`, two pages)

1. **State**, three lines: what protects the business, what does not yet, the one thing to do now.
2. **What we own**: one table by kind, with count and status, from `IP at a glance`.
3. **Unprotected, and the decision asked**: each asset in use with no protection, the routes, our recommendation.
4. **Ownership**: the chain of title gaps, high first, each with its closing document.
5. **Outside components**: what must be fixed before the next release.
6. **Dates**: the deadlines of the next twelve months.
7. **The reader's lines** of §3, each with its state.
8. `Next`, the closing line, **What counsel must confirm**.

Figures are read from the register in the same run.

## 5. The old roadmap

`ip-roadmap.docx` and the older per-mode briefs are read once: each asset becomes a row of `Assets`, the old priority mapped to `now`, `next`, `later`. Cost and hour estimates are dropped unless the user confirms they were quotes received. The old files move to `_OLD/<YYYY-MM>/` on a go.

## Checks for this file

- [ ] Every asset names what depends on it; every product has an asset or a finding.
- [ ] Every row has one status, a decision or a next step, a priority tied to an event.
- [ ] The twelve reader's lines each carry `in order`, `gap` or `not checked`.
- [ ] The brief is two pages on the export; its figures equal the register's.
