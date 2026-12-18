# Dai segnali del repository ai moduli

La skill madre legge il repository e accende solo i moduli che servono. Nessuna scrittura: sono `ls`, `cat`, `grep`, lettura dei manifesti.

## Segnali e cosa accendono

| Segnale nel repository | Modulo acceso |
|---|---|
| Qualunque codice sorgente | Code (SAST) |
| `package.json`, `requirements.txt`, `pyproject.toml`, `go.mod`, `Cargo.toml`, lockfile | Dependencies (SCA, licenze, typosquatting) |
| Tag `<script src=...>` verso un CDN in HTML o template | Dependencies (controllo SRI) |
| `.github/workflows/*.yml` | Dependencies (Action non fissate) + Infra config (GitHub) + se c'è un'azione con IA, rimanda a pentest-ops/infra per la prompt injection nei workflow |
| Sempre, perché i segreti si nascondono ovunque | Secrets (storia git) |
| `wrangler.toml`, `_worker.js`, binding D1/R2/KV | Infra config (Cloudflare) |
| Un dominio nel README, nel deploy o nel codice | Infra config (dominio e email DNS) |
| Dipendenze o codice che chiamano un LLM (openai, anthropic, langchain, prompt in stringhe) | AI app (LLM Top 10) |
| Migrazioni o file di schema, un endpoint o uno script di export o dump, un job di copia | Infra config ("Recupero": schema contro copia, ripristino, copie fuori dal fornitore, finestra) + Secrets (cifratura delle copie) + CI/PR review (credenziali del CI, modifiche che rompono la copia). Un database senza nessuna copia trovata accende lo stesso Recupero: l'assenza è il primo problema |
| `Dockerfile`, manifesti Kubernetes | Infra config (nota superficie container; l'analisi profonda resta fuori ambito v1) |

## Ordine di esecuzione

Prima i moduli in sola lettura locale (code, dependencies, secrets): non serve rete né connettori. Poi infra config, che usa i connettori cloud. Infine AI app. Ogni modulo scrive i suoi candidati; la verifica e il report vengono dopo, una volta sola.

## Cosa NON dedurre

- La presenza di uno strumento di sicurezza nel repo (un workflow CodeQL, un file semgrep) non significa che il problema sia coperto: lo stesso audit va fatto, e semmai si legge il loro output.
- Un `.env.example` è normale e non è un segreto. Un `.env` tracciato in git lo è: lo prende il modulo secrets.
- Un lockfile mancante non è "pulito": è un buco di copertura da dichiarare, perché senza lockfile le versioni reali non si conoscono.
