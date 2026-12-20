# Copertura, letta con onestà

La copertura dice quali righe le prove toccano. Non dice se se ne accorgerebbero quando si rompono: quella domanda è del mutation testing. Serve come mappa dei buchi, non come voto.

## Strumenti per linguaggio

| Linguaggio | Strumento | Comando |
| --- | --- | --- |
| JavaScript / TypeScript | c8 o istanbul | `npx c8@<versione> --reporter=html --reporter=text <comando dei test>` |
| Python | coverage.py | `coverage run -m pytest` poi `coverage html` |
| Rust | cargo-llvm-cov | `cargo llvm-cov --html` |
| Java | JaCoCo | via plugin |
| Go | integrato | `go test -coverprofile=cover.out ./...` poi `go tool cover -html` |

`<versione>` si prende dalla pagina dei rilasci dello strumento: la versione si sceglie e si scrive una volta per progetto, si controlla sugli avvisi di sicurezza dello strumento stesso, e la stessa versione si usa a ogni esecuzione. A `npx` la versione si dà sempre esplicita (`npx <strumento>@<versione>`). Se lo strumento è già tra le dipendenze di sviluppo del progetto, vale la versione del suo lockfile; uno strumento che manca si propone all'utente con la versione fissata (`pip install coverage==<versione>`), non si installa di propria iniziativa.

## Leggerla bene

- **Filtra harness e generato.** Codice di test, mock, file autogenerati, migrazioni: non vanno nel denominatore, altrimenti gonfiano o sgonfiano il numero senza significato.
- **Guarda il branch, non solo la riga.** Una riga con un `if` conta come coperta anche se solo un ramo è stato preso. La copertura dei rami è più onesta di quella delle righe.
- **Guarda cosa manca, non la percentuale.** La domanda utile non è "quanto", è "quali percorsi importanti sono a zero": un gestore d'errore mai eseguito, un ramo di autorizzazione mai preso. Quelli sono i buchi da riempire.
- **Nel tempo, non in assoluto.** Un numero da solo non dice nulla; la direzione sì. Un file critico la cui copertura scende tra due versioni è un segnale, anche se il totale sale.

## Copertura delle rotte, non solo delle righe

Per le prove e2e la domanda non è quante righe eseguono, è **quante pagine dell'app aprono, e con quali ruoli**. Una suite e2e con molte prove sulle stesse dieci pagine lascia scoperte le altre, e nessuna copertura di righe lo dice: il codice di una pagina mai aperta può risultare coperto dalle prove unitarie dei suoi pezzi.

- **Il denominatore** sono le rotte per ruolo: per ogni ruolo del prodotto, le rotte che quel ruolo raggiunge. Stanno nel config del kit (`roles.<nome>.routes`), e la loro completezza si controlla contro le rotte reali, elencate dai file del framework con una regola dal config: rotte mancanti dalla mappa documentata, superate, mai provate.
- **Il numeratore** sono le rotte toccate davvero. Le prove e2e scrivono un registro, una riga JSON per pagina aperta: `{"role": "<ruolo>", "route": "<rotta>"}`. In Playwright sono poche righe nella fixture della pagina, sull'evento di navigazione.
- **Il conto** lo fa `route_coverage.py` del kit col browser di `app-quality-ops`: `KIT_CONFIG=kit.config.json python3 <kit>/route_coverage.py <registro> --record`. Stampa `routes per role: covered N of M`, le rotte scoperte per ruolo, i ruoli senza nessuna rotta toccata, e con `--record` aggiunge una riga datata alla storia e la confronta con la precedente.
- **Nel tempo**: come per le righe, conta la direzione. Rotte nuove senza prove fanno scendere il rapporto anche se nessuna prova è stata tolta: è il segnale giusto.
- **Toccata non è protetta.** Una pagina aperta senza un'asserzione è coperta e non protetta, esattamente come una riga: il passo dopo è la mutation visiva (`visual-mutation.md`).

La riga fissa nel report: `rotte toccate dalle e2e: N su M · ruoli senza prove <elenco>`.

## Il tranello

Una riga coperta senza un'asserzione che controlli il risultato è coperta e non protetta: la prova la esegue e non guarda cosa è successo. Per questo la copertura alta non basta e il passo dopo è il mutation testing: la copertura dice dove guardare, il mutante dice se la prova vede.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "90 percento, siamo a posto" | 90 di righe toccate non è 90 di comportamento protetto. Guarda i rami e gli equivalenti. |
| "Copertura come obiettivo" | Diventa un numero da gonfiare con prove senza asserzioni. L'obiettivo è prendere i difetti. |
| "La copertura del fuzzer vale come quella dei test" | Misure diverse, non confrontabili. Tienile separate. |

## Consegna

La mappa dei buchi importanti (percorsi critici non coperti), la direzione tra due versioni sui file che contano, e il rimando: dove la copertura è alta ma incerta, manda al mutation testing. Non consegnare una percentuale come se fosse un giudizio.
