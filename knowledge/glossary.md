<!-- MIRROR of RealEstate-OS `knowledge/glossary.md` at commit 6f1953c, synced 2026-11-04. Do not edit here: edit it in RealEstate-OS and run scripts/sync_re_mirror.py. Inside Exec-OS, `knowledge/...` is this mirror; the RealEstate-OS skills named below (business-plan, market-research, deal-validator, folder-management, foreign-investment-compliance, capital-structuring, investor-teaser, dd-dataroom) run from the realestate-os plugin when it is installed, otherwise follow the routing table in the Exec-OS skill that cites this file. -->

# Glossary & geography mapping

CH/Ticino terms used in our docs, with generic equivalents so skills can adapt to other markets. When operating outside CH, swap the right-hand column.

## Swiss real estate terms

| Term | Meaning | Generic / foreign equivalent |
|------|---------|------------------------------|
| **SUL** | Superficie Utile Lorda — gross usable floor area (planning index) | GFA / gross floor area |
| **SUP commerciale** | Commercial surface used for pricing | Saleable/commercial area |
| **IS / indice** | Plot ratio / utilization index (e.g. 0.6 → 0.7 variante) | FAR / plot ratio |
| **RFD** | Registro Fondiario Definitivo — definitive land registry | Land registry |
| **EGRID** | Federal property identifier | Parcel ID |
| **Mappale / particella** | Cadastral parcel | Lot / parcel |
| **PPP / PPE** | Proprietà Per Piani (Eng. condominium ownership) | Condominium / strata title |
| **Cartelle ipotecarie** | Mortgage notes / mortgage certificates | Mortgage instruments |
| **RDPP** | Cadastre of public-law restrictions on land ownership | Public-law encumbrances register |
| **Direzione lavori (DL)** | Works supervision / site management | Construction supervision |
| **Costo del denaro** | Cost of money (financing carry during build) | Financing cost / interest carry |
| **Sistemazione esterna** | External/landscaping works | Site/external works |
| **IVA** | VAT — currently **8.1%** standard rate (CH) | VAT / sales tax (local rate) |
| **TUI** | Property transfer tax (imposta) | Transfer tax |
| **IFD** | Imposta Federale Diretta — federal direct (income) tax | Federal income tax |
| **CECE / CECE Plus** | Cantonal energy certificate for buildings | EPC / energy performance cert. |
| **Licenza edilizia** | Building permit | Building permit |
| **Variante** | Permit/design amendment | Permit variation |
| **Millesimi** | Condominium ownership shares per unit | Strata/unit entitlement shares |
| **Acconti prevendite** | Pre-sale deposits (a source of funds) | Pre-sale deposits |

## Volume categories (construction pricing)

| Term | Meaning |
|------|---------|
| **Volume fuori terra** | Above-ground volume (m³) — highest unit rate |
| **Volume SPA** | Semi-buried / service plenum volume |
| **Volume interrato** | Underground volume (m³) — lowest unit rate |

## Commercial-area coefficients (pricing weights)

terrace **0.50** · garden **0.10–0.15** · storage **0.20–0.40** · portico **0.30** · other **0.30** · living **1.00**

## Lex Koller / foreign-investor compliance (CH)

| Term | Meaning | Generic equivalent |
|------|---------|--------------------|
| **LAFE / Lex Koller (Lex Friedrich)** | Federal law on acquisition of real estate by persons abroad | Foreign real-estate ownership restriction law |
| **OLAFE** | Implementing ordinance to LAFE | Implementing regulation |
| **Persona all'estero** | "Person abroad" (art. 5 LAFE): foreign-domiciled, or non-EU/EFTA without C permit; entity with foreign seat or foreign-controlled | Foreign person / foreign-controlled entity |
| **Owner-equivalent position** | art. 4 para. 1 lett. g — the trigger for authorization | Control akin to ownership |
| **Soglia TF / UFG** | 2/3 (66.7%) Federal Tribunal / 80% Office of Justice limits of venal value | Loan-to-value authorization thresholds |
| **Chirografario** | Unsecured loan (no real security) | Unsecured / participatory loan |
| **PropCo / SPV** | Project/special-purpose vehicle holding the deal | Holding/financing vehicle |
| **Accertamento** | Preliminary ruling from the cantonal authority | Pre-clearance / advance ruling |
| **KYC / UBO** | Know-Your-Customer / Ultimate Beneficial Owner | Investor identity & ownership checks |

> Each market has its own foreign-ownership regime — replace LAFE thresholds/structures with the local equivalent via `skills/foreign-investment-compliance/references/<country>.md`.

## Geography adaptation checklist (when `market` ≠ CH/Lugano)

1. Currency & VAT rate.
2. Tax lines: replace TUI/IFD with local transfer + income/corporate taxes.
3. Title/registry: replace RFD/RDPP/EGRID with local registry + encumbrances.
4. Permit regime & energy certificate (CECE → local EPC).
5. Comparables source and microzona logic.
6. Condominium regime (PPP → local strata/condo law).
7. Foreign-ownership regime (LAFE → local equivalent).
