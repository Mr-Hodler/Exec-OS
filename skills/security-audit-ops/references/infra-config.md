# Infra config: Cloudflare, GitHub, dominio ed email

Configurazione dell'infrastruttura, in sola lettura. Quello che un'API espone si legge dai connettori; il resto diventa una lista di controllo guidata, che puoi fare anche dal browser col tuo consenso. Scritto da zero; per i workflow con IA si appoggia alla tecnica di agentic-actions-auditor di Trail of Bits (vedi `THIRD-PARTY.md`).

## Cloudflare

Dai connettori Cloudflare in sola lettura (Workers, D1, R2, KV) più la lista guidata per il resto:

- **Access**: le policy (chi entra), i metodi di login ammessi, la durata della sessione. Una sessione lunga o un metodo di login debole è un problema. Verifica che un token Access **non firmato** non passi (lo prova `pentest-ops` dal perimetro).
- **Sottodomini e anteprime**: `*.workers.dev` e le preview devono essere spenti o dietro lo stesso login della produzione, altrimenti sono una porta di servizio aperta. Controllo a mano.
- **Intestazioni di sicurezza**: HSTS, CSP, `X-Content-Type-Options`, `Referrer-Policy` sull'API e su ogni origine web. Si leggono dalle risposte (le prova `pentest-ops`), ma la configurazione va vista qui.
- **D1**: trigger che non perdono dati, permessi del database. Copie, ripristino e finestra del fornitore non sono una domanda: sono i controlli della sezione "Recupero" qui sotto.
- **WAF e limiti del piano**: regole WAF attive, rate limit, i limiti del piano che diventano un blocco sotto carico.

## Recupero: copie e ripristino (in sola lettura)

I controlli di `standards/recovery.md`, sezioni 1 a 4, fatti leggendo il codice, la configurazione e la storia dei job: niente si esegue, niente si scrive, quindi stanno in questa skill. Qualunque fornitore, non solo Cloudflare. Ogni controllo dà una prova (file e riga, impostazione letta, esecuzione del job) e ogni fallimento è un problema nel formato comune. "Esistono copie di backup?" non compare mai nel report: compare la risposta di ogni controllo.

### 1. Completezza della copia

1. **Le tabelle dello schema**, nel loro stato più recente, dalle migrazioni (o dai modelli dell'ORM, o dal file di schema). Per esempio: `grep -rhiE "create table|alter table .* add" <cartella migrazioni>`, poi si toglie quello che una migrazione successiva cancella.
2. **Quello che la copia esporta**: l'endpoint di esportazione, lo script di dump, il job di copia, letti nel codice. Si elencano le tabelle e le colonne che toccano davvero (una lista scritta a mano nel codice copre solo quello che nomina; un dump di tutto il database copre tutto, ma va verificato che non escluda nulla).
3. **Confronto.** Ogni tabella o colonna fuori dalla copia è un problema: il nome, cosa perderebbe un ripristino ("tutte le versioni di tutti i documenti"), la migrazione che l'ha aggiunta e l'export che non l'ha seguita (file e riga di entrambi).
4. **Riga da stampare:** `tabelle nello schema <n> · nella copia <n> · mancanti <lista>`.

### 2. Ripristino provato

- La prova è una sola: la copia si carica su un database vuoto con lo schema di oggi e il numero di righe torna uguale, tabella per tabella. Un ripristino descritto in un documento non è una prova.
- Qui non si esegue: si **legge il test** (in CI o come script con un'esecuzione registrata) e si dice se esiste, cosa confronta (tutte le tabelle o alcune, le righe o solo "non va in errore") e quando è passato l'ultima volta nella storia del CI.
- **Nessun test automatico del ripristino è un problema, non un consiglio.** La gravità segue quello che un ripristino fallito perderebbe. Dove si può eseguire codice su una copia di prova, la prova con i conteggi la fa `app-quality-ops` (o `pentest-ops` sulla copia locale).

### 3. Copie fuori dal fornitore (3-2-1 adattata)

| Controllo | Passa quando | Dove si legge |
|---|---|---|
| Una copia fuori dal fornitore principale | almeno una copia sta presso un altro fornitore o su un supporto che l'account principale non può cancellare | il job di copia e la sua destinazione |
| Cifrata, con chiave altrove | cifratura autenticata, chiave privata non con la copia, non dal fornitore principale, non nel CI; il CI ha solo la chiave pubblica | `secrets.md`, "Cifratura delle copie e chiavi" |
| Fresca | la data dell'ultima copia riuscita, letta dalla storia del job, sta dentro l'intervallo concordato | la storia delle esecuzioni (`gh run list --workflow <job>` in sola lettura, o l'equivalente del CI) |
| Conservata | conservazione in giorni scritta, e uguale a quello che i job fanno davvero (pulizia delle copie vecchie, retention degli artifact) | il job, la regola di ciclo di vita dello storage |
| Con un responsabile | una persona nominata tiene la chiave e sa ripristinare | la documentazione del repository; se manca, si chiede al proprietario e si scrive la risposta |

Ogni riga che fallisce è un problema. Il report stampa la data dell'ultima copia riuscita e la conservazione. Una copia che vive solo dove vive la produzione (stesso account, stesso fornitore) non è una copia fuori dal fornitore: con l'account perso o bloccato sparisce insieme ai dati.

### 4. La finestra del fornitore

Si legge quanto tiene il fornitore da solo: il ripristino a un punto nel tempo del database gestito (spesso 7 giorni sul piano gratuito e 30 su quello a pagamento; per D1 è Time Travel), le versioni sullo storage di oggetti, la conservazione degli artifact del CI. Poi l'intervallo delle copie del progetto. **Si calcola il buco**: un errore scoperto dopo la fine della finestra del fornitore e prima della copia buona successiva non si recupera. Riga da stampare: `buco tra la finestra del fornitore e le copie: <giorni>`. Un buco maggiore di zero è un problema, con la gravità di quello che quei giorni perderebbero.

Il controllo che la PR successiva non rompa la copia (una tabella nuova senza export) e i permessi del token che fa la copia stanno in `ci-pr-review.md`.

## GitHub (configurazione del repository)

Da `gh api` in sola lettura (`gh api repos/{owner}/{repo}`), mai scritture:

- **Protezione dei rami**: il ramo principale richiede PR, review, status check? Si può forzare il push? Chi può aggirare?
- **Permessi**: chi è admin, chi può scrivere, team e collaboratori esterni. Principio del minimo privilegio.
- **Permessi dei workflow**: `permissions:` nei workflow deve essere al minimo (`contents: read` dove basta), non `write-all`. Il `GITHUB_TOKEN` di default non deve essere più largo del necessario. I token dei fornitori salvati nei segreti del CI seguono la stessa regola: `ci-pr-review.md`, "Credenziali del CI".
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

Per ogni voce: stato (a norma, da sistemare, non verificabile da API), prova (la risposta dell'header, il record DNS, l'impostazione letta), correzione. Per il recupero, in più, le righe fisse del report (`report-format.md`): tabelle nello schema contro la copia, ripristino provato o no, ultima copia riuscita e conservazione, buco in giorni. Quello che non si legge da API va nella lista guidata con il passo esatto da fare a mano, e nel report finisce sotto "copertura e limiti" finché non è verificato.
