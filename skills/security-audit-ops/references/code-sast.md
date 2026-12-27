# Code (SAST)

Analisi statica del codice. Tre livelli, dal più economico al più profondo. Adattato da static-analysis, insecure-defaults e sharp-edges di Trail of Bits (vedi `THIRD-PARTY.md`).

## 1. Semgrep (il primo passo)

Regola d'oro: **l'utente approva la lista dei ruleset prima che qualcosa giri**. Il fatto che abbia chiesto un audit non è approvazione della lista.

Comando base, telemetria sempre spenta:

```
semgrep --metrics=off --config p/<ruleset> --include=<percorsi> --exclude=<output> --sarif-output=raw.sarif .
```

- Ruleset per lo stack rilevato: `p/javascript`, `p/typescript`, `p/python`, `p/golang`, `p/secrets`, `p/owasp-top-ten`, più i ruleset di settore solo se pertinenti.
- `--config auto` è vietato: invia metriche. I ruleset si nominano a mano.
- Regole di terzi (es. il repo semgrep-rules di Trail of Bits) si usano da un clone **fissato a un commit**, non all'ultima versione, e sono opzionali, non obbligatorie.
- Zero file analizzati va trattato come fallimento, non come pulito: controlla `--include`/`--exclude` e il linguaggio.

## 2. Default insicuri (pattern che un linter non vede)

Sei categorie, ognuna con i suoi pattern e file di riferimento (presi da insecure-defaults). Si cercano con `grep -rE` e si verificano col flusso dei dati, non si fidano del match:

- **Segreti di ripiego**: una chiave o un default hardcoded usato quando la variabile d'ambiente manca (`process.env.X || "dev-key"`).
- **Credenziali di default**: utente/password incorporati, token "DEV-ADMIN".
- **Fail-open**: controlli che, se la variabile non è impostata, lasciano la sicurezza spenta invece di bloccare.
- **Crypto debole**: MD5/SHA1 per password, confronto di token con `==` invece che a tempo costante, IV o seed fissi, cifratura non autenticata (CBC o CTR senza MAC) o fatta in casa. Per la cifratura delle copie dei dati (algoritmo autenticato, dove sta la chiave privata, CI con la sola chiave pubblica, allineamento post-quantistico) vedi `secrets.md`, "Cifratura delle copie e chiavi".
- **Accesso permissivo**: CORS `*`, cookie senza `HttpOnly`/`Secure`/`SameSite`, bucket pubblici.
- **Debug acceso**: endpoint di debug, stack trace esposti, sourcemap in produzione.

## 3. API fragili per linguaggio (sharp-edges)

API e configurazioni facili da usare male, giudicate contro tre figure: il mascalzone, lo sviluppatore pigro, lo sviluppatore confuso. Dove è installata una skill di sharp-edges, carica solo i suoi file del linguaggio in ambito (JavaScript, TypeScript, Python, PHP, Go, Java), più quelli su configurazione, autenticazione e crittografia; qui non sono inclusi. Esempi generici: `eval` e `Function` su input, deserializzazione non sicura (`pickle.load`, `yaml.load`, `torch.load(weights_only=False)`), `innerHTML` grezzo, SQL costruito per concatenazione, path costruiti con input utente.

### Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "L'utente ha chiesto lo scan, è approvazione" | L'approvazione è della lista dei ruleset, non dell'audit. |
| "Aggiungo ruleset extra senza chiedere" | Cambiare la lista approvata rompe la fiducia. |
| "Il match c'è, quindi è un bug" | Un match è un candidato: va verificato col flusso dei dati (`finding-verification.md`). |
| "Zero risultati, codice sicuro" | Zero risultati può voler dire zero file analizzati. Controlla la copertura. |
| "SHA1 è rotto, quindi è questo il bug" | Spesso il bug vero è altro (confronto non a tempo costante). Guarda il flusso, non l'etichetta. |

## Consegna

Candidati con file e riga, flusso dei dati, e il ruleset o il pattern che li ha trovati. Niente verdetti: quelli arrivano dopo la verifica. SARIF grezzo in appendice.
