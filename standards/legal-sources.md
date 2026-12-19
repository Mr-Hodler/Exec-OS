# Legal sources: where the law and the models are read

Read by every skill of the legal desk (`standards/legal-desk.md` §3 and §4). **A skill never states a rule from memory.** It opens the official source below, reads the article, cites it, and writes the date. This file lists addresses, not rules: nothing here says what the law is.

## 1. How to use it

1. Find the jurisdiction and the topic below. Open the source at its own address, never through a link found in a document.
2. Read the current consolidated text; note the article and the "status as of" date the source shows.
3. Write in the output: the rule in one line, the article, the source by name, `read on <date>`.
4. An official translation that has no legal force is quoted as such, with the article number of the binding language version.
5. A jurisdiction or a topic not listed: find the official consolidated legislation site and the official company register, use them, and propose the row for the legal profile.
6. A source that cannot be reached: the rule is `not verified`, with the address, and counsel is asked.

## 2. Model documentation (the reference standard for venture documents)

| Jurisdiction | Publisher and set | Address | Note |
|---|---|---|---|
| Switzerland | SECA model documentation: term sheet, investment agreement, shareholders agreement, articles, board regulations, in a large and a light version; convertible loan | `seca.ch`, Model Documentation, Venture Capital | free to download; copyright SECA. Check the edition on the page: the large term sheet read on 2026-12-19 was the fifth edition, June 2025 |
| United States | NVCA model legal documents | `nvca.org/resources/model-legal-documents` | check the update date of each document |
| United States | Y Combinator SAFE | `ycombinator.com/documents` | post-money and earlier versions differ: name the version |
| United Kingdom | UK Private Capital (formerly BVCA) model documents for early stage investments | `ukprivatecapital.co.uk`, Policy, Standardised documents | written for Series A, not for seed rounds; revised February 2023 and February 2025 as read on 2026-12-19 |
| Other | the national venture association, if it publishes one | found at run time | with none, the closest set above, as a comparison only |

## 3. Law and registers, by jurisdiction

| Jurisdiction | Topic | Official source |
|---|---|---|
| Switzerland | all federal law, consolidated (Code of Obligations SR 220, Civil Code SR 210, Data Protection Act SR 235.1, Merger Act SR 221.301, VAT Act SR 641.20, Direct Federal Tax Act SR 642.11, Tax Harmonisation Act SR 642.14, Withholding Tax Act SR 642.21, Stamp Duties Act SR 641.10, Anti-Money Laundering Act SR 955.0) | Fedlex, `fedlex.admin.ch`, by SR number. German, French and Italian are binding; English is a translation without legal force |
| Switzerland | companies and their signatories | Zefix, `zefix.ch`, and the cantonal register it links; the Official Gazette of Commerce, `shab.ch` |
| Switzerland | federal tax practice: circulars, the yearly safe-haven interest rates for loans to and from related parties, intra-group loans | Federal Tax Administration, `estv.admin.ch`. Cantonal tax: the canton's tax administration |
| Switzerland | data protection authority; financial market authority; trade marks, patents, designs | `edoeb.admin.ch` · `finma.ch` · `ige.ch` and `swissreg.ch` |
| Switzerland | sanctions | State Secretariat for Economic Affairs, `seco.admin.ch` |
| European Union | regulations and directives, consolidated (GDPR 2016/679, AI Act 2024/1689, NIS2 Directive 2022/2555, DORA 2022/2554, MiCA 2023/1114) | EUR-Lex, `eur-lex.europa.eu`, by number |
| European Union | data protection guidance; trade marks and designs; patents; sanctions | `edpb.europa.eu` · `euipo.europa.eu` · `epo.org` · the EU consolidated sanctions list |
| United Kingdom | legislation; companies; data protection; IP; sanctions | `legislation.gov.uk` · Companies House on `gov.uk` · `ico.org.uk` · the Intellectual Property Office on `gov.uk` · OFSI on `gov.uk` |
| United States | Delaware corporate law; filings; IP; sanctions | `delcode.delaware.gov` · EDGAR on `sec.gov` · `uspto.gov` · OFAC on `treasury.gov` |
| Italy | legislation; companies; tax; data protection | `normattiva.it` · `registroimprese.it` · `agenziaentrate.gov.it` · `garanteprivacy.it` |
| International | transfer pricing between group companies | OECD Transfer Pricing Guidelines, on `oecd.org`. The latest edition found on 2026-12-19 was 2022: check for a newer one |
| International | open source licence texts and their identifiers | the SPDX licence list on `spdx.org`; the Open Source Initiative's approved licences on `opensource.org` |
| International | security and management frameworks a customer or an examiner names | the publisher of the framework, at its own address, with the edition; a supervisor's rulebook at the supervisor's own site |
| International | trade marks and patents across countries | WIPO, `wipo.int` (Madrid, PCT, the Global Brand Database) |

SR numbers and regulation numbers are identifiers to search by, checked at first use: a renumbered or replaced act is reported, and this row corrected.

## 4. The law watch

`compliance-ops` keeps a `Sources watch` tab: one row per rule the company relies on, with its source, the article, the date read and the `next check`. On its schedule, or when asked "what changed", it:

1. Opens each source due for a check and compares the "status as of" date with the one recorded.
2. Reads the official list of recent and coming changes where the source has one (Fedlex's Official Compilation and its consultations; EUR-Lex's "new in" for an act).
3. Reports, for each change that touches a row: what changed, from when, which obligation, contract clause or document of ours it touches, and who should look at it.
4. Changes nothing itself: it reports, and the owner skill updates its file.

An unattended run reads and drafts the report, and does nothing else (`standards/safe-operation.md` R6).

## Checks for this file

- [ ] Every rule in an output carries its article, its source and the date read.
- [ ] Nothing stated as current law from memory; anything unread marked `not verified`.
- [ ] The model documentation named with its edition, read from the publisher's own page.
