# Prova dell'audit e conservazione (compliance)

Ogni esecuzione di una delle quattro skill salva un **pacchetto di prova**: immutabile, datato, con hash. È l'evidenza che l'audit è stato fatto, cosa ha guardato e cosa ha trovato, da mostrare a un revisore, a una due diligence, a un auditor. Non è il report che leggi: è la prova che non si tocca.

## Dove e come

Dal config, `audit_evidence.path` (default `audit-evidence/`, relativo al workspace del soggetto, o assoluto; mai dentro un albero scansionato o condiviso). Ogni run crea una cartella nuova, mai sovrascritta:

```
<audit_evidence.path>/<soggetto>/<YYYY-MM-DDTHHMM>-<skill>/
├── report.md            il report leggibile di quel run (o .pdf)
├── security-findings.json   i dati, schema del ponte
├── raw/                 gli output grezzi degli strumenti: SARIF, json di gitleaks, osv, npm audit, l'output del kit
├── coverage.md          cosa è stato coperto e cosa no, con strumenti e versioni
└── manifest.json        la carta d'identità del run
```

## manifest.json

La prova che rende il pacchetto verificabile:

```json
{
  "subject": "<repo o sistema>", "skill": "<skill>@<versione>", "generated": "YYYY-MM-DDTHH:MM:SSZ",
  "operator": "<chi, da config o utente connesso>", "scope": "<ambito e consenso per il live>",
  "tools": [{"name": "semgrep", "version": "x.y.z"}, {"name": "gitleaks", "version": "x.y.z"}],
  "counts": {"critical": 0, "high": 0, "medium": 0, "low": 0, "dismissed": 0},
  "files": [{"path": "report.md", "sha256": "..."}, {"path": "security-findings.json", "sha256": "..."}],
  "bundle_sha256": "<hash dell'insieme dei file>"
}
```

## Regole

- **Append-only.** Un audit nuovo è una cartella nuova con una data nuova. Non si sovrascrive né si cancella un run passato: la storia degli audit è essa stessa la compliance. Un run che supera uno precedente non lo rimuove, lo affianca.
- **Integrità.** Ogni file ha il suo sha256 nel manifest, e c'è un hash dell'intero pacchetto. Chi verifica ricalcola gli hash e sa che niente è stato alterato dopo.
- **Niente segreti nel pacchetto.** I segreti trovati restano oscurati anche qui (come nel report). Il pacchetto è prova dell'audit, non un deposito di segreti.
- **Tier.** Il pacchetto completo è interno. Quello che si manda fuori (a un auditor esterno, in un data room) è la copia tagliata, senza percorsi di exploit e senza nulla che aiuti un attaccante; la assembla `data-room-ops` leggendo da qui, non questa skill.

## Rapporto con data-room-ops

Quando serve mettere la prova dell'audit in un data room per un esaminatore, `data-room-ops` la prende da questa cartella (è una fonte come le altre) e la classifica. Queste skill producono e conservano la prova; data-room-ops la impacchetta per il terzo. Non duplicare: la fonte unica è la cartella `audit_evidence`.
