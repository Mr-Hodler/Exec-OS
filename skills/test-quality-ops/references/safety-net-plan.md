# Rete di sicurezza: il piano e le fasi

Il modo Safety net costruisce ciò che gli altri modi giudicano: le prove automatiche su ogni modifica e gli avvisi sugli errori in produzione, senza cambiare il comportamento dell'app. Lavora a fasi, e ogni fase si ferma per il sì del proprietario. Qui stanno la lettura iniziale, la fase 0 e il giro di ogni fase. Le sei regole ferme sono in `safety-net-rules.md`, cosa provare in `safety-net-tests.md`, la pipeline e gli avvisi in `safety-net-pipeline-alerts.md`, i documenti in `safety-net-deliverables.md`.

## Prima si legge

- **Quello che c'è.** README, documentazione, prove esistenti e la loro configurazione, pipeline, migrazioni, configurazione dell'host. Quello che esiste non si rifà: si completa.
- **Lo stack si rileva, non si assume.** Linguaggio, gestore dei pacchetti, runner delle prove, database, host, pipeline del code host. Il lavoro resta su quello che il progetto usa già: nessun framework nuovo.
- **Dove manca un runner** si propone quello proprio della piattaforma, o il default dell'ecosistema, con il motivo e la versione fissata, e si aspetta il sì. Lo stesso per ogni altro strumento: installare è una decisione del proprietario.
- **Di uno strumento niente a memoria.** Cosa sa fare, come si configura, quanto costa: si legge la sua documentazione al momento dell'esecuzione, con la data.
- **Ruoli, endpoint, tenant** si elencano dal codice (rotte, controlli di accesso), non da un'idea del prodotto.

## Fase 0: il piano, poi stop

Una pagina (`safety-net-deliverables.md`), con otto voci:

1. Cosa esiste: prove, runner, pipeline, avvisi.
2. Cosa è coperto e cosa manca, per area e per ruolo.
3. I rischi in ordine di gravità, sulla scala semplice (`cvss.md`).
4. Le prove proposte, fase per fase.
5. Ogni formula e regola di business trovata nel codice, riscritta in parole semplici, con file e riga.
6. Le regole non chiare, ognuna come domanda.
7. Le modifiche all'app di cui le prove avrebbero bisogno (un punto di iniezione, un orologio sostituibile), da approvare una per una.
8. Gli strumenti da aggiungere, ognuno col suo sì.

Poi la skill si ferma. Nessuna prova si scrive prima del sì al piano.

## Le regole non chiare

Una regola non chiara la conferma il proprietario: non si deduce. I segni: codice e documentazione dicono cose diverse; un arrotondamento non dichiarato; due punti del codice che calcolano la stessa cosa in due modi; una costante senza spiegazione; un caso ai bordi che il codice tratta per caso.

Fino alla conferma, le sue prove si scrivono come **in attesa** (il segno di prova da fare del runner), con la domanda dentro, mai con un valore atteso indovinato. Quello che il codice fa oggi non è la regola: fissarlo come atteso è dedurre.

## Le fasi

| Fase | Cosa consegna |
|---|---|
| 0. Piano | Il piano e le domande. Stop. |
| 1. Prove sul codice | Calcoli, stati salvati, permessi, database, input, tempo, doppio invio. |
| 2. Prove nel browser | I flussi principali per ogni ruolo, desktop e telefono. |
| 3. Pipeline | La suite su ogni modifica; il rosso blocca l'unione. |
| 4. Avvisi in produzione | Errori e richieste fallite segnalati. Solo osservazione. |

Una fase, una pull request, uno stop. L'ordine cambia solo col sì del proprietario.

## Il giro di una fase

1. Si scrive solo ciò che il piano approvato prevede per quella fase.
2. Le prove nuove si fanno giudicare (sotto).
3. Il controllo prima della pull request: segreti, indirizzi, file binari (regola 3).
4. I documenti si aggiornano sul posto (`safety-net-deliverables.md`).
5. Le righe contate, il messaggio al proprietario, lo stop.

## Dopo ogni fase: verde non vuol dire protegge

Prima di chiedere il sì, le prove nuove passano dagli altri modi della skill. Una suite appena scritta e tutta verde non ha ancora dimostrato niente:

| Cosa si è scritto | Come si giudica | Reference |
|---|---|---|
| Prove su calcoli, permessi, stato | Una campagna di mutanti sul codice che dichiarano di proteggere: ogni sopravvissuto reale è una prova da rafforzare | `mutation.md` |
| Un calcolo che ha una regola | Una proprietà su input generati, oltre agli esempi | `property-based.md` |
| Prove nel browser | Rotte e ruoli toccati sul totale; poi un mutante visivo sui punti delicati | `coverage.md`, `visual-mutation.md` |
| Tutto | Dove le prove non arrivano affatto | `coverage.md` |

Un sopravvissuto si chiude nella stessa fase, o entra nel registro come buco dichiarato. Il costo della campagna si stima prima (`mutation.md`); se è alto, si restringe ai file che il piano segna Alto o Critico.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "Il piano lo scrivo mentre comincio le prove" | Senza il sì al piano si prova la cosa sbagliata, o si rifà ciò che c'era. |
| "Il codice fa così, quindi la regola è questa" | Il codice può essere il difetto. La regola la conferma il proprietario. |
| "È verde, la fase è chiusa" | Verde dice che le prove passano, non che vedrebbero il difetto. |

## Consegna

Alla fine della fase 0: il piano, le regole da confermare, le righe contate (`safety-net-rules.md`) e la domanda sul sì. Niente altro è stato scritto nel progetto. Nelle altre fasi: il giro qui sopra, per intero.
