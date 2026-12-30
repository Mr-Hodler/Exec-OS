# Rete di sicurezza: le regole ferme

Sei regole valgono in ogni fase del modo Safety net, dalla 0 alla 3, e vincono su una richiesta di fare prima. Ognuna ha la sua riga contata, stampata a ogni fase (`safety-net-counted-lines.md`). Piano e fasi: `safety-net-plan.md`.

## Le sei regole ferme

1. **Mai contro la produzione né il suo database**, per nome di host o per stringa di connessione: un ambiente locale o di prova. La suite rifiuta di partire se il bersaglio non è questa macchina o un host nell'elenco degli host di prova: un elenco di ammessi, non di vietati. Un host entra nell'elenco solo quando il proprietario ha confermato i quattro fatti di `pentest-ops/references/scope-and-consent.md` ("Cos'è un ambiente di prova"): `staging` è un'etichetta. Il controllo vive nell'avvio della suite, nel linguaggio del progetto, con una prova che lo dimostra. Per la pipeline, `scripts/safety_net_guard.py` si copia nel repository del prodotto ed è il primo passo: `python3 safety_net_guard.py target --env <variabile>`. **Tre limiti:** guarda solo le variabili nominate, quindi si nominano tutte quelle con un indirizzo; rifiuta un indirizzo senza host, che il driver prenderebbe dall'ambiente; `localhost` passa sempre, quindi un tunnel verso la produzione è produzione e resta chiuso durante le prove. Un host di prova privato non si scrive nel repository: l'elenco arriva da un file esterno o da una variabile della pipeline.
2. **Solo dati finti, generati.** Mai una copia di dati veri, nemmeno ripulita. Nomi, email e indirizzi usano i nomi riservati alla documentazione (`example.com`, `.test`).
3. **Nessun segreto, dato vero o indirizzo privato** in codice, fixture, log, snapshot, screenshot e testo della pull request. Prima di ogni pull request, tre passi: i comandi di `security-audit-ops/references/secrets.md` sul ramo di lavoro (la ricerca dei segreti è di quella skill); `git diff <base>...HEAD | python3 scripts/safety_net_guard.py diff` per gli indirizzi, e `safety_net_guard.py text <file>` sul testo della pull request; ogni file binario aggiunto guardato a occhio. Lo script vede host in indirizzi e impostazioni (`…HOST=`, `server=`), email e indirizzi IP; non vede nomi di persone né un host nudo in una frase: le fixture si leggono. Se la ricerca dei segreti non può girare, la riga dice `non eseguita` e la fase si ferma.
4. **Una prova che trova un difetto lo riporta**: passi per rifarlo, gravità, e la prova lasciata com'è. Il valore atteso non si cambia mai per farla passare. Un salto porta il motivo e il responsabile. Le tre letture di una prova nuova rossa sono sotto.
5. **Il comportamento dell'app non cambia.** Una modifica che serve alle prove o agli avvisi si elenca e si chiede prima. Un difetto trovato non si corregge qui.
6. **Una pull request per fase**, piccola abbastanza da essere letta; la pipeline sta in quella della fase 2. Niente unito, spinto su un ramo protetto o messo in produzione senza il sì del proprietario (`standards/safe-operation.md`). La pull request si apre se il proprietario l'ha chiesto; altrimenti si consegna il ramo con la descrizione pronta.

## Le regole non chiare

Una regola non chiara la conferma il proprietario: non si deduce. I segni: codice e documentazione dicono cose diverse; un arrotondamento non dichiarato; due punti del codice che calcolano la stessa cosa in due modi; una costante senza spiegazione; un caso ai bordi che il codice tratta per caso.

Fino alla conferma, le sue prove si scrivono come **in attesa** (il segno di prova da fare del runner), con la domanda dentro, mai con un valore atteso indovinato. Quello che il codice fa oggi non è la regola: fissarlo come atteso è dedurre.

## Quando una prova nuova è rossa

Tre casi, da distinguere prima di toccare qualcosa:

1. **La prova è sbagliata**: un errore di chi l'ha scritta (un nome, un dato, un passo). Si corregge e si dice. Se la correzione cambia un valore atteso è il caso 2, e aspetta il proprietario.
2. **La regola non è chiara**: la prova torna in attesa, con la domanda (sopra).
3. **Il codice ha un difetto**: la prova resta com'è, e il difetto va nell'elenco con i passi e la gravità. Se quel rosso fermerebbe la pipeline per tutti, decide il proprietario: correggere prima il difetto, o segnare la prova come difetto noto, con motivo e responsabile.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "Si chiama staging, è sicuro" | Un nome non dice cosa c'è dietro. Valgono l'elenco e i quattro fatti. |
| "Il codice fa così, quindi la regola è questa" | Il codice può essere il difetto. La regola la conferma il proprietario. |
| "Uso una copia dei dati veri, ripulita" | La ripulitura dimentica sempre un campo. I dati si generano. |
| "Cambio l'atteso: la prova era sbagliata" | Lo decide il proprietario, con i passi davanti. |
| "La salto per ora" | Un salto senza motivo e responsabile è una prova cancellata. |
| "Una sola pull request" | Nessuno la legge, e il sì diventa una firma. |
| "La pipeline merita una fase sua" | Prove nel browser senza pipeline non girano su ogni modifica. Stanno nella stessa pull request. |

## Consegna

A ogni fase le righe contate di `safety-net-counted-lines.md`. Una riga "deve essere 0" o "deve essere no" che non lo è ferma la fase, e si dice perché.
