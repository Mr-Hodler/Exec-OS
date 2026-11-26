# Dependencies

Quattro controlli sulla catena di fornitura, tutti in sola lettura. Parte adattata da supply-chain-risk-auditor di Trail of Bits, parte dallo script `supply_chain.sh` dell'utente (vedi `THIRD-PARTY.md`).

## 1. SCA multilingua (falle note nelle librerie)

Per ogni ecosistema presente, la versione **esatta** dal lockfile:

- npm: `npm audit --omit=dev` (serve `package-lock.json`); in alternativa `osv-scanner --lockfile=package-lock.json`.
- PyPI: `pip-audit -r requirements.txt` o su `poetry.lock`; usa l'indice OSV pubblico, nessun dato in uscita oltre i nomi.
- Go: `osv-scanner --lockfile=go.mod` (o `govulncheck`).
- Cargo: `osv-scanner --lockfile=Cargo.lock` (o `cargo audit`).
- Librerie caricate da CDN o vendored, che nessun lockfile vede: elencale come `nome@versione` e interroga OSV una per una (`api.osv.dev/v1/query`), come fa `supply_chain.sh`.

Senza lockfile le versioni reali non si conoscono: dichiaralo come buco di copertura, non come pulito. Un CVE conta solo se il percorso vulnerabile è raggiungibile qui: passa dalla verifica (`finding-verification.md`, brocard 7).

## 2. Licenze

Elenca la licenza di ogni dipendenza diretta (`license` nei metadati del pacchetto). Segnala: copyleft forte (GPL, AGPL) in un prodotto che non vuole esserlo, licenze assenti o "UNLICENSED", licenze cambiate tra due versioni. Non è consulenza legale: raccogli i fatti, segnala i casi da far vedere a un legale.

## 3. Script da CDN senza SRI

Ogni `<script src="https://cdn...">` o `<link>` verso un host esterno **deve** avere `integrity="sha384-..."` e `crossorigin`. Senza SRI, se il CDN viene compromesso, esegue codice arbitrario nella pagina. Cerca i tag, segnala quelli senza `integrity`. Per ricostruire l'hash giusto: `openssl dg: sha384` sul file scaricato una volta (lettura), e confronta.

## 4. GitHub Action non fissate a uno SHA

In `.github/workflows/*.yml`, ogni `uses: owner/action@v3` o `@main` è un rischio: il tag si può spostare su codice ostile. Devono essere `uses: owner/action@<sha completo>`. 

```
grep -rnE 'uses: [^@]+@v?[0-9]|uses: [^@]+@(main|master)' .github/workflows
```

Dove c'è `zizmor` (MIT), usalo: trova anche template injection nei workflow, permessi troppo larghi, commit impostori. `zizmor .github/workflows` (non carica nulla di rete per l'analisi locale; la modalità che carica su GitHub Advanced Security va spenta con `advanced-security: false`).

## 5. Typosquatting

Nomi di pacchetto quasi uguali a librerie note ma non quelle (`reqeusts`, `lodahs`, scope sbagliato, un trattino di troppo). Confronta i nomi diretti con l'elenco reale dei pacchetti popolari dell'ecosistema; segnala i sospetti. Un pacchetto pubblicato da poco, con pochi download e un nome vicino a uno famoso, è il segnale classico.

## Consegna

Per ogni falla: pacchetto, versione esatta, advisory, se il percorso è raggiungibile. Per le licenze: tabella. Per SRI e Action: file e riga, correzione (l'hash SRI, lo SHA della action). Dichiara sempre cosa non hai potuto valutare (pacchetti privati in offline, assenza di lockfile).
