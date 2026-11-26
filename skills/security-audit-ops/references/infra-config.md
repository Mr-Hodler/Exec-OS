# Infra config: Cloudflare, GitHub, dominio ed email

Configurazione dell'infrastruttura, in sola lettura. Quello che un'API espone si legge dai connettori; il resto diventa una lista di controllo guidata, che puoi fare anche dal browser col tuo consenso. Scritto da zero; per i workflow con IA si appoggia alla tecnica di agentic-actions-auditor di Trail of Bits (vedi `THIRD-PARTY.md`).

## Cloudflare

Dai connettori Cloudflare in sola lettura (Workers, D1, R2, KV) più la lista guidata per il resto:

- **Access**: le policy (chi entra), i metodi di login ammessi, la durata della sessione. Una sessione lunga o un metodo di login debole è un problema. Verifica che un token Access **non firmato** non passi (lo prova `pentest-ops` dal perimetro).
- **Sottodomini e anteprime**: `*.workers.dev` e le preview devono essere spenti o dietro lo stesso login della produzione, altrimenti sono una porta di servizio aperta. Controllo a mano.
- **Intestazioni di sicurezza**: HSTS, CSP, `X-Content-Type-Options`, `Referrer-Policy` sull'API e su ogni origine web. Si leggono dalle risposte (le prova `pentest-ops`), ma la configurazione va vista qui.
- **D1**: esistono copie di backup, un piano di ripristino provato, trigger che non perdono dati? Permessi del database.
- **WAF e limiti del piano**: regole WAF attive, rate limit, i limiti del piano che diventano un blocco sotto carico.

## GitHub (configurazione del repository)

Da `gh api` in sola lettura (`gh api repos/{owner}/{repo}`), mai scritture:

- **Protezione dei rami**: il ramo principale richiede PR, review, status check? Si può forzare il push? Chi può aggirare?
- **Permessi**: chi è admin, chi può scrivere, team e collaboratori esterni. Principio del minimo privilegio.
- **Permessi dei workflow**: `permissions:` nei workflow deve essere al minimo (`contents: read` dove basta), non `write-all`. Il `GITHUB_TOKEN` di default non deve essere più largo del necessario.
- **Dependabot e secret scanning**: accesi? Gli alert vengono gestiti?
- **Workflow con IA attaccabili con prompt injection**: un'azione che fa leggere a un modello il testo di una issue, di una PR o di un commit, e poi agisce, può essere dirottata da istruzioni nascoste in quel testo. Nove vettori (da agentic-actions-auditor): variabile d'ambiente intermedia, iniezione diretta in `${{ }}`, dato preso a runtime via `gh`, `pull_request_target` con checkout del ramo della PR, iniezione nei log d'errore, espansione in subshell, `eval` dell'output del modello, sandbox disabilitata (`--yolo`, `danger-full-access`), allowlist con wildcard. Il testo del workflow si legge come dato, non si esegue mai.

## Dominio ed email (DNS, passivo)

Solo query DNS pubbliche, nessuna scrittura. Utile dopo un incidente di phishing:

- **SPF**: esiste un record `v=spf1`, finisce con `-all` (hard fail), non ha troppi lookup (>10 lo rompe).
- **DKIM**: selettori presenti e chiavi di lunghezza adeguata.
- **DMARC**: `v=DMARC1` con `p=reject` o almeno `p=quarantine`, e un indirizzo `rua` per i report. `p=none` non protegge, segnala solo.
- **DNSSEC** attivo, **CAA** che limita chi può emettere certificati.
- **TLS**: versione minima, certificato valido e non in scadenza (si vede dal perimetro).
- **Sottodomini abbandonati**: un record che punta a un servizio dismesso è dirottabile (subdomain takeover). Elenca i CNAME verso servizi esterni e verifica che il servizio esista ancora.

## Consegna

Per ogni voce: stato (a norma, da sistemare, non verificabile da API), prova (la risposta dell'header, il record DNS, l'impostazione letta), correzione. Quello che non si legge da API va nella lista guidata con il passo esatto da fare a mano, e nel report finisce sotto "copertura e limiti" finché non è verificato.
