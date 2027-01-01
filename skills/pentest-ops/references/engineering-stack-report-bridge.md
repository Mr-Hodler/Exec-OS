# Ponte con engineering-stack-report

Le quattro skill del CSO desk (security-audit-ops, pentest-ops, app-quality-ops, test-quality-ops) producono un report che `engineering-stack-report` può incastonare, e che vale anche da solo. Questo file definisce il contratto, uguale per tutte.

## Tre forme di output, dallo stesso contenuto

1. **Report autonomo.** Il documento leggibile per chi ha chiesto l'audit (`report-format.md`): i tre in testa, i problemi, la sintesi non tecnica. È il default quando la skill gira da sola.
2. **Sezione per engineering-stack-report.** La stessa sostanza come blocco pronto da inserire nel dossier di engineering-stack-report, nella sua sezione sicurezza (mode H) o in una sezione qualità prodotto. Niente intestazione propria, così si innesta.
3. **File macchina `security-findings.json`.** Una riga per problema, così engineering-stack-report e un confronto tra due audit lo leggono senza rileggere il testo. Schema:

```json
{
  "schema": "cso-findings/v1",
  "skill": "security-audit-ops | pentest-ops | app-quality-ops | test-quality-ops",
  "subject": "<repo o sistema>",
  "generated": "YYYY-MM-DD",
  "scope": "<cosa coperto>",
  "findings": [
    {"id": "F-001", "area": "code|deps|secrets|infra|ai|perimeter|authz|injection|usability|performance|business-rules|test-quality",
     "title": "", "severity": "critical|high|medium|low", "cvss": "CVSS:4.0/... oppure null",
     "confidence": "high|medium|low", "location": "file:line o endpoint o vista",
     "evidence": "comando o passo per rifarlo", "fix": "", "covering_test": "", "status": "open"}
  ],
  "coverage": ["cosa non coperto e perche"],
  "dismissed": [{"candidate": "", "reason": ""}]
}
```

## Chi parte in automatico e chi no

engineering-stack-report è **in sola lettura** e non tocca mai un sistema in esecuzione. Quindi, quando si aggiorna engineering-stack-report (mode A, B, C o H):

- **security-audit-ops** può partire in automatico: legge e basta, è sicura ovunque. Il suo `security-findings.json` alimenta la sezione sicurezza del dossier.
- **test-quality-ops** può partire in automatico se la suite gira in locale senza effetti esterni.
- **pentest-ops** e **app-quality-ops** toccano un sistema vivo: **non** partono in automatico dentro engineering-stack-report. Si offrono, e partono solo col via dell'utente e su copia di prova (le loro regole d'ingaggio valgono sopra la richiesta di engineering-stack-report).

engineering-stack-report resta la fonte unica del dossier; queste skill gli danno il contenuto di sicurezza e qualità, non scrivono il dossier al posto suo. I tier di engineering-stack-report valgono: nel dossier interno il dettaglio, nella copia esterna niente che aiuti un attaccante, mai un segreto, mai un percorso di exploit completo.

## Le dashboard stanno in engineering-stack-report

Il visuale (cruscotto della postura, grafici per area, andamento tra due audit) non lo fanno queste skill: lo costruisce la **Live view di engineering-stack-report** leggendo `security-findings.json` e i pacchetti in `audit_evidence`. Queste skill producono i **dati** (findings.json), il **documento** (report) e la **prova** (pacchetto in audit_evidence); engineering-stack-report li disegna. Così il visuale è in un posto solo e il confronto tra due audit nel tempo nasce dai pacchetti datati, non da uno stato riscritto.

## La prova di compliance

Ogni run salva il suo pacchetto immutabile in `audit_evidence` (`evidence-and-retention.md`), indipendentemente da dove va il report. engineering-stack-report e data-room-ops leggono da lì: engineering-stack-report per la Live view e la sezione sicurezza, data-room-ops per mettere la prova dell'audit in un data room davanti a un esaminatore. La cartella `audit_evidence` è la fonte unica di quella prova.

## Uso indipendente

Ognuna gira anche da sola e consegna il report autonomo. app-quality-ops in particolare serve spesso fuori dalla sicurezza (product, marketing, support, customer success): il suo report sta in piedi senza il resto. Di base, se lanci l'audit completo, le quattro confluiscono in un report solo; se ne lanci una, consegna il suo.
