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
