# Provenienza e licenze dei contenuti di sicurezza

Questo file tiene traccia di cosa, nelle skill `security-audit-ops`, `pentest-ops` e `test-quality-ops`, deriva da fonti esterne. Il repository è privato e non distribuito, quindi nessuna di queste licenze impone obblighi adesso: valgono solo se un giorno il repository viene condiviso o pubblicato. In quel caso, i file marcati CC BY-SA 4.0 vanno condivisi con la stessa licenza, con credito. Questo file è la rete di sicurezza per quel momento.

Non sono un avvocato: per una pubblicazione commerciale serve un controllo legale.

## Fonti

| Fonte | Licenza | Obbligo se distribuito |
|---|---|---|
| Trail of Bits skills (github.com/trailofbits/skills) | CC BY-SA 4.0 | Attribuzione + stessa licenza sui file derivati |
| Transilience communitytools (github.com/transilienceai/communitytools) | MIT | Attribuzione |
| OWASP ASVS 5.0, WSTG 4.2, LLM Top 10 | CC BY-SA 4.0 | Attribuzione + stessa licenza sui file derivati |
| Kit break-it dell'utente | proprio dell'utente | nessuno |
| security-guidance (Anthropic) | Apache 2.0 | solo richiamata, non copiata |
| spec-security-review | installata | solo richiamata, non copiata |
| Claude Security (plugin ufficiale) | n/a | solo citata come complementare |

## Derivazione per file

Adattato da Trail of Bits (CC BY-SA 4.0), rielaborato in italiano:
- `security-audit-ops/references/finding-verification.md` - da vulnerability-triage-brocards e fp-check, più il validatore cieco di Transilience (MIT).
- `security-audit-ops/references/cvss.md` - da cvss-scoring.
- `security-audit-ops/references/report-format.md` - da differential-review.
- `security-audit-ops/references/code-sast.md` - da static-analysis, insecure-defaults, sharp-edges.
- `security-audit-ops/references/dependencies.md` - da supply-chain-risk-auditor, più lo script dell'utente.
- `security-audit-ops/references/infra-config.md` - parte workflow-con-IA da agentic-actions-auditor; il resto scritto da zero.
- `test-quality-ops/references/mutation.md` - da mutation-testing (comandi strumenti scritti da zero).
- `test-quality-ops/references/property-based.md` - da property-based-testing (esempi fast-check scritti da zero).
- Le copie di `finding-verification.md`, `cvss.md`, `report-format.md`, `rules-of-engagement.md` in `pentest-ops/` e `test-quality-ops/` sono le stesse.

Adattato da Transilience (MIT) e OWASP WSTG (CC BY-SA 4.0), metodologia rielaborata:
- `pentest-ops/references/tokens-jwt.md`, `authz-idor.md`, `csrf-cors.md`, `injection.md`, `limits.md`, `perimeter-recon.md`.

Kit proprio dell'utente (nessun obbligo), incluso come è:
- `pentest-ops/scripts/*` e `app-quality-ops/scripts/*` (monkey, offline, a11y e il resto del kit break-it) e i reference che li descrivono.

app-quality-ops, scritto da zero (metodologia nota, nessuna copia): usability (euristiche di Nielsen, WCAG 2.2 AA), onboarding-and-flows, features-and-formats, devices-and-offline, business-rules, performance (Core Web Vitals), resilience (dal kit dell'utente), customer-feedback, improvements.

security-audit-ops, parità con Claude Security scritta da zero sul metodo noto (STRIDE, OWASP), nessuna copia dal plugin ufficiale: threat-model.md, attack-surface.md, scanner-triage.md, ci-pr-review.md.

Scritto da zero (nessuna derivazione):
- gli SKILL.md delle tre skill, `rules-of-engagement.md`, `repo-detection.md`, `secrets.md`, `ai-app.md`, `scope-and-consent.md`, `local-copy-setup.md`, `coverage.md`.

## Desk legale (v0.25.0)

| Fonte | Licenza | Uso |
|---|---|---|
| Plugin `legal` di Anthropic (knowledge-work-plugins, v1.1.0) | Apache 2.0 | Metodo adattato e riscritto, senza cifre né testo copiato. Se il repository viene distribuito: attribuzione e copia della licenza |
| Plugin `operations` (v1.3.0), skill `compliance-tracking` | stesso repository del plugin `legal` (knowledge-work-plugins di Anthropic), la cui copia installata porta la licenza Apache 2.0; gli elenchi pubblici letti il 20.12.2026 danno Apache 2.0 per l'intero repository. La copia installata di `operations` non contiene un file LICENSE: confermare sul repository prima di distribuire | Metodo per la prontezza all'audit, riscritto |
| Documentazione modello SECA (seca.ch) | copyright SECA, scaricabile gratis | Solo letta per ricavare elenchi di clausole in parole nostre. Nessun testo copiato nel repository |
| Modelli propri dell'utente (cartella privata) | propri dell'utente | Solo letti. Restano fuori dal repository: le skill li usano dal profilo legale privato |
| Skill `corporate-legal` e `ip-legal` di Founder OS | proprie | Spostate qui e riscritte |

Derivazione per file, dal plugin `legal`:
- `corporate-legal/references/meetings-and-resolutions.md` (§1, §5): da `skills/meeting-briefing`.
- `contract-ops/references/triage.md`, `checklist-nda.md`: da `skills/nda-triage`, `commands/triage-nda`.
- `contract-ops/references/review-and-redlines.md`, `checklist-commercial.md`, `checklist-dpa.md`, `playbook.md`: da `skills/contract-review`, `commands/review-contract`.
- `contract-ops/references/signature-packet.md`: da `commands/signature-request`. `counterparty-status.md`: da `commands/vendor-check`.
- `compliance-ops/references/obligations-map.md`, `processor-agreement-checklist.md`, `record-of-processing.md`, `data-subject-requests.md`, `data-breach.md`, `law-watch.md`: da `skills/compliance`. `pre-action-check.md`: da `commands/compliance-check`.
- `compliance-ops/references/legal-risks.md`, `disputes-and-notices.md`: da `skills/legal-risk-assessment`. `responses.md`, `no-template-list.md`: da `skills/canned-responses`, `commands/respond`. `briefs.md`: da `commands/brief`.
- `compliance-ops/references/audit-readiness.md`, `rows-and-evidence.md`: dal plugin `operations`, `skills/compliance-tracking`.
- `funding-round-ops`, `ip-legal`, `ma-ops`: nessun file del plugin.

## Onboarding e accessi (v0.27.0, rinominata in v0.28.0)

| Fonte | Licenza | Uso |
|---|---|---|
| Plugin `human-resources` (v1.3.0), skill `onboarding` | stesso repository dei plugin `legal` e `operations`; licenza da confermare sul repository prima di distribuire | Struttura a fasi dell'inserimento, riscritta in `onboarding-ops/references/onboard-and-move.md`. Nessuna dipendenza |
| `email-calendar-ops` | propria | Spostata da Founder OS |

## Design (v0.29.0)

| Fonte | Licenza | Uso |
|---|---|---|
| Due documenti di feedback del proprietario (27.12.2026) | propria | Requisiti e casi di `ux-ui-design-ops`, riscritti in parole neutre. Nessun nome, dato o schermata dei prodotti di origine |
| W3C, "What's New in WCAG 2.2" | materiale W3C, citato con link | Criteri nuovi della 2.2 citati per numero in `ux-ui-design-ops/references/accessibility-and-speed.md`. Letto il 27.12.2026 |
| web.dev, "How the Core Web Vitals metrics thresholds were defined" | CC BY 4.0 | Le tre soglie al 75° percentile, citate con link. Letto il 27.12.2026 |
| `unslop` di Damir Sokolovsky | CC BY 4.0, attribuzione richiesta | Dalla v0.30.0 la lista dei segni di interfaccia generica, la direzione in cinque righe, il triage e l'ordine delle passate sono adattati (riscritti con parole nostre, nessuna frase o valore copiato) in `ux-ui-design-ops/references/generic-signs.md` e `direction-and-passes.md`. Il credito è nella riga 5 di `generic-signs.md`. La skill non è più richiamata |
| Plugin `design` | dei rispettivi autori | Richiamato come griglie dentro un passo. Nessun testo copiato |
| W3C, Understanding 1.4.3 e 1.4.11 (WCAG 2.2) | materiale W3C, citato con link | Soglie di contrasto in `ux-ui-design-ops/references/colour-and-depth.md`. Letto il 30.12.2026 |
| `frontend-design` (Anthropic, Apache 2.0), Impeccable (Apache 2.0), skill di Emil Kowalski (MIT), Interface Design (MIT), Vercel Web Interface Guidelines (MIT), `ui-ux-pro-max` (MIT) | come indicato; quelle MIT lette dalla pagina del repository | Lette il 28.12.2026 per trovare cosa mancava. Dalla v0.30.0 le regole di mestiere di `ux-ui-design-ops` coprono gli stessi temi con parole nostre: nessun testo, tabella o script copiato |
| Apple, Human Interface Guidelines (Layout, Accessibility, Buttons, Tab bars, Dark Mode, Right to left, Privacy, Playing haptics, Gestures) | documentazione Apple, citata per pagina | Cifre e regole per le app native in `ux-ui-design-ops/references/native-apps.md` e `right-to-left.md`. Lette il 30.12.2026. Non lette: Typography, Navigation |
| Android developers ("Make apps more accessible", "Use window size classes") | documentazione Google, citata per pagina | Cifre per Android in `native-apps.md`. Lette il 30.12.2026. Material Design 3 non è stato raggiunto |
| Seconda lettura delle skill pubbliche (v0.31.0): skill di Emil Kowalski, Impeccable, `ui-ux-pro-max`, Vercel Web Interface Guidelines, Interface Design, `frontend-design`, `unslop` | come sopra | Lette quasi per intero il 30.12.2026 per trovare ciò che mancava. Regole riscritte con parole nostre, nessun testo copiato. Le regole deboli o datate sono elencate in `ux-ui-design-ops/references/platforms-and-limits.md` per non importarle |

