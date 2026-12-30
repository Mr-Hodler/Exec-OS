---
name: ip-legal
description: >-
  What the company owns in ideas, and the proof that it owns it. Keeps an IP register (assets,
  registered signs, patents, open source, secrets, chain of title) that opens on IP at a glance, and
  prepares for counsel: the IP strategy and a two-page brief, name clearance before a name is
  adopted, trade mark filing, the decision to patent or keep secret, the disclosure package, a
  freedom to operate screen, the licence for our own code, the dependency audit, the trade secret
  protocol, the chain of title with the document that closes each gap, the review of an outside IP
  document. Registers and law are read at run time at their official addresses. Use when the user
  says: IP strategy, trade mark, name clearance, is this name free, patent, freedom to operate, open
  source licence, dependency audit, trade secret, who owns the code, chain of title, IP register,
  review this licence, marchio, brevetto, verifica del nome. Prepared for counsel, not legal advice.
  Never files or signs. Never uses em dashes.
---

# ip-legal

The **intellectual property desk** of Exec-OS. It answers three questions and keeps the answers current:

1. **What do we rely on?** Names, inventions, code, designs, know-how, data, and what we license from others.
2. **How is each protected, and until when?** Registered, filed, kept secret, or not protected, with the next deadline.
3. **Can we prove it is ours?** For every person and supplier who made it, the signed paper that says so.

It does not draft the assignment clause or a licence agreement (`contract-ops`), write the product's public legal texts (Founder-OS `product-legal`), judge whether an idea is new (Founder-OS `market-discovery`), or file anything.

---

## Core principle

> For everything the company relies on, anyone can see in two minutes what it is, how it is protected, when the next deadline falls, and the signed document that makes it the company's.

Rules that override everything else. `standards/legal-desk.md` and `standards/safe-operation.md` hold in every mode and are not repeated here.

1. **A screen, never an opinion.** No output says a name is "available", an invention "patentable" or the company "clear to operate": it says what was searched, what was found, and what counsel must confirm.
2. **Every search is logged**: which registers, at which official address (`standards/legal-sources.md`), which query, which date, how many results, and **what was not searched**. A register behind a login is `needs the user`.
3. **Queries carry public terms only.** Never an unfiled invention, an unannounced name beside its sector, a counterparty with its terms, or text from a contract. No sign-up, trial or paywall workaround. Nothing uploaded to a service the user did not connect.
4. **Ownership before protection.** No filing brief leaves before the chain of title of that asset was checked.
5. **Novelty is never asserted here.** The prior art sweep belongs to Founder-OS `market-discovery`. With no sweep, the patent modes say so and stop.
6. **An unfiled invention is restricted**: marked prepared for counsel, never in a data room before filing, a working title everywhere else. A planned publication, demo or pitch that would show it is a line in **Needs you**.
7. **A secret is named, never described.** The register holds its name, owner and place: no content, path or credential.
8. **The licence text decides**, read in the package at the version used, never from a summary or its name.
9. **Fees are read or asked, never estimated.** An office fee comes from the office's fee page with the date; counsel's cost is a quote to ask for.
10. **One fact, one place.** An asset sits once in the register; a deadline sits on `Calendar` of `corporate-register.xlsx`.

### Hard formatting bans

- **Never an em dash.** No symbol or emoji as a status: a status is a word.
- **Documents in the default Google style; the register in the house look**, opening on `IP at a glance`, links on a word (`standards/print-and-build.md`).
- **Length is counted on the export.** Every document ends with `Next`, the closing line and **What counsel must confirm** (`standards/legal-desk.md` §2, §9).

---

## Configuration and profile (read first)

- **The legal profile** (`standards/legal-desk.md` §5): entities, jurisdictions, counsel and the patent or trade mark attorney by role, templates. None found: ask once for the entity that should own the rights and the jurisdictions, and work with roles.
- **Markets.** The seat comes from the profile, or `diligence.default_jurisdiction` in `.exec-os-config.yml` (prefer the `.local` file). Where the company sells and builds, which decides where to protect, is read from Founder-OS `gtm-bd` or asked once.
- **Folder.** `06-legal/ip/` where a Founder-OS project exists, otherwise the folder the user names. Superseded files move to `_OLD/<YYYY-MM>/` on a go; nothing is deleted.
- **Tiers.** The register is internal. Invention disclosures, signed assignments and anything about a dispute are restricted.
- **The AI layer.** When the product trains, embeds or ships a model, or generates content, read `references/ai-layer.md` too.

---

## Modes

| Mode | When | What it produces |
|---|---|---|
| **Strategy** | first run, yearly, before a round or a sale | the inventory in `Assets` with a decision per asset; the IP brief |
| **Clearance** | before a name or a logo is adopted | the clearance note with its search log |
| **Mark filing** | a name is cleared and chosen | the filing brief; rows in `Marks`; the dates |
| **Patent decision** | an invention may be worth protecting | the decision brief: file, keep secret, publish, defer |
| **Patent filing** | the decision is to file | the disclosure package; rows in `Patents`; the dates |
| **Freedom to operate** | a patent was flagged, or our design resembles a known holder's | the screen, patent by patent, and the brief for counsel |
| **Licence** | before our code is published or licensed out | the licence decision note |
| **Dependencies** | before a release, a round or a sale; on schedule | `Open source` filled, the notices file, the fix list |
| **Secrets** | know-how is the protection chosen | `Secrets` filled; the protocol |
| **Chain of title** | before a round or a sale; on every new person or supplier | `Chain of title` filled; each gap with its closing document |
| **Review** | an IP document arrives from outside | the review, clause by clause, `GREEN`, `YELLOW`, `RED` |
| **Status** | on schedule, or on request | the register refreshed, **Needs you**, dates checked against the calendar |

**Read before each mode:** Strategy: `references/strategy.md` · Clearance, Mark filing: `references/trademarks.md` · Patent decision, Patent filing: `references/patents.md` · Freedom to operate: `references/freedom-to-operate.md` · Licence, Dependencies: `references/open-source.md` · Secrets: `references/trade-secrets.md` · Chain of title: `references/chain-of-title.md` · Review: `references/document-review.md` (the method is `standards/legal-desk.md` §7) · Status, and any mode that writes a row: `references/ip-register.md` and `references/opening-tab.md`.

**Chain of title, in brief.** For every person and supplier who created something the company uses (founders before incorporation, employees, consultants, interns, advisors, agencies): is there a signed assignment that covers that work, that period and the right entity? Each gap is a finding with the one document that closes it, drafted by `contract-ops`.

---

## Outputs

| File | What it is | Limit |
|---|---|---|
| `ip-register.xlsx` | Built once by `scripts/build_ip_register.py`, then updated in place with `--update`. Opens on **`IP at a glance`**; tabs `Assets`, `Marks`, `Patents`, `Open source`, `Secrets`, `Chain of title`, `Notes` | a workbook |
| `ip-brief.docx` | The state of the company's IP, for a founder, a board or an investor | two pages |
| `ip-clearance-<name>.docx` | One candidate name or logo: result, hits, search log | two pages plus one table |
| `ip-mark-filing-<name>.docx` | The brief counsel files from | two pages |
| `ip-patent-decision-<subject>.docx` | File, keep secret, publish or defer, with reasons | two pages |
| `ip-disclosure-<subject>.docx` | The invention, for the patent attorney. Restricted | five pages plus drawings |
| `ip-fto-<subject>.docx` | The freedom to operate screen | three pages plus one table |
| `ip-licence-decision.docx` | The licence for our code and how to apply it | two pages |
| `THIRD-PARTY-NOTICES` | Generated from `Open source` | as the licences require |
| `ip-secrets-protocol.docx` | Who may know what, and how it is kept | two pages |
| `ip-review-<document>.docx` | The review of an outside document | three pages plus one table |

**`IP at a glance`** is one page, formulas only: what we own by kind and status, what is unprotected, the deadlines ahead, the chain of title gaps, the open source risks, and **Needs you** (`references/opening-tab.md`).

**The old `ip-roadmap.docx` is recognised**: its assets become rows of `Assets`, its cost columns are dropped unless they hold a quote received, the file moves to `_OLD/<YYYY-MM>/` on a go, and `ip-brief.docx` replaces it.

---

## What is measured over time

| What | Dated in | Owner | Checked |
|---|---|---|---|
| Renewals, opposition and priority periods, proof of use, yearly fees | `Marks`, `Patents` (the next one); all on `Calendar` of `corporate-register.xlsx` | the row's owner | each run |
| Clearance age | `Marks`, `Searched on` | brand owner | before filing |
| Chain of title | `Chain of title` | whoever hires or buys | on every signature reported by `contract-ops`; before a round or a sale |
| Dependencies | `Open source`, `Read on` | engineering lead | each release |
| Secrets | `Secrets`, `Next review` | the secret's owner | by its date; on every leaver |
| Protection decisions | `Assets`, `Decision`, `Due` | founder or board | yearly; when product or markets change |

**Needs you** carries: a deadline overdue or inside its window; an asset in use and unprotected; a sign in use and never filed; a high chain of title gap; a component to fix or with no licence; a secret exposed or past its review; a planned disclosure of an unfiled invention; a claim letter, the day it arrives.

---

## Coordination

| With | What passes |
|---|---|
| Founder-OS `brand-system` (Identity mode for the logo) | Candidate names arrive with the naming record **before a name is adopted**, the leading logo for clearance, the final mark as a filing kit. A `conflict` sends the name back with its reason |
| Founder-OS `product-design` | It owns **the licensing decision** (open, closed, dual). This skill supplies the licence families and their consequences and records the decision in `Assets` |
| Founder-OS `market-discovery`, `market-intel-gap` | Read: the prior art and what is ours; the patents flagged per competitor |
| `contract-ops` | It drafts **assignment clauses, stand-alone assignments and licence agreements** (`contract-ops/references/checklist-ip-assignment.md` §2) and reports each signed people contract and each `no` in the `IP` column of `Contracts`, `contract-register.xlsx`. This skill hands it each gap: who, which work, which period, which document |
| `corporate-legal` | Every deadline goes to `Calendar` of `corporate-register.xlsx`, `From` this skill, with owner and lead time. A transfer of IP inside the group, or IP contributed for shares, is its own. Its health check counts the gaps here |
| `funding-round-ops`, `ma-ops` | They read `IP at a glance`, `Chain of title` and `Open source` for **the IP part of a diligence**; a finding returns here as a row to close |
| `compliance-ops` | A claim received is a row of its `Risks`; personal data in a dataset is its question |
| `data-room-ops` | It files the brief, registrations and signed assignments. Never an unfiled disclosure or the detail of a secret |

A value that differs from its owner's is printed, and the owner is updated first.

---

## Self-check (printed with every run)

```
profile: <name | none, roles used> · owner entity: <name> · markets: <list> · mode: <mode>
searches: <n> logged (register, address, query, date) · not searched: <list> · needs the user: <n>
rules and fees read at the official source: <n> (article or page, date) · not verified: <n, listed>
"available", "patentable", "clear to operate" in the output: 0 · novelty asserted here: 0
assets: <n> · unprotected or lapsed <n> · each with a decision or a next step: yes/no
chain of title: <n> creators · gaps <n> (high <n>) · each with its closing document: yes/no · handed to contract-ops: <n>
open source: <n> components · licence read in the package <n> of <n> · fix <n> · none found <n>
secrets: <n> · content, path or credential written: 0 · unfiled inventions outside the restricted folder: 0
deadlines on Calendar: <n> · filed, signed or sent by this skill: 0
register: <built | updated, plan shown> · typed numbers on IP at a glance: 0 · rendered and looked at: yes/no
length: <pages per document, on the export> · closing line and "What counsel must confirm": present
```

Followed by the counts of `standards/legal-desk.md` §12 and `standards/safe-operation.md` R9.

## References

- `references/strategy.md`: the inventory, the route per kind, what a reader checks, the IP brief.
- `references/trademarks.md`: clearance and its search log, the filing brief, the dates.
- `references/patents.md`: file or keep secret, the disclosure package, the dates.
- `references/freedom-to-operate.md`: the screen, claim by claim, and the brief for counsel.
- `references/open-source.md`: the licence for our code, the dependency audit, the notices file.
- `references/trade-secrets.md`: the register of secrets and the protocol.
- `references/chain-of-title.md`: who is on the list, the five tests, each gap's closing document.
- `references/document-review.md`: what to look for in each kind of outside IP document.
- `references/ai-layer.md`: models, training data, inventorship, outputs; AI products only.
- `references/ip-register.md`: the tabs, build and update, the calendar.
- `references/opening-tab.md`: `IP at a glance` and its check.
