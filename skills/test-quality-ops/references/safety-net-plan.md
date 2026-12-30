# Rete di sicurezza: il piano e le fasi

Il modo Safety net costruisce ciò che gli altri modi giudicano: le prove automatiche su ogni modifica e gli avvisi sugli errori in produzione, senza cambiare il comportamento dell'app. Lavora a fasi, dalla 0 alla 3, e ogni fase si ferma per il sì del proprietario. Qui stanno la lettura iniziale, la fase 0 e il giro di ogni fase. Accanto: regole ferme (`safety-net-rules.md`), righe contate (`safety-net-counted-lines.md`), prove sul codice (`safety-net-tests.md`) e nel browser (`safety-net-browser.md`), pipeline e avvisi (`safety-net-pipeline-alerts.md`), ripulitura (`safety-net-scrub.md`), documenti (`safety-net-deliverables.md`).

## Prima si legge

- **Quello che c'è.** README, documentazione, prove esistenti e la loro configurazione, pipeline, migrazioni, configurazione dell'host. Quello che esiste non si rifà: si completa.
- **Percorsi e flussi documentati**, dove esistono: da lì vengono i compiti principali per ruolo della fase 2 (`safety-net-browser.md`).
- **Lo stack si rileva, non si assume.** Linguaggio, gestore dei pacchetti, runner delle prove, database, host, pipeline del code host. Il lavoro resta sul linguaggio e sull'host che il progetto usa già: nessun framework nuovo.
- **Dove manca uno strumento** (un runner, lo strumento per il browser, il servizio degli errori) si propone quello della piattaforma, o il default dell'ecosistema, con il motivo e la versione fissata, e si aspetta il sì: installare lo decide il proprietario.
- **Di uno strumento niente a memoria.** Cosa sa fare, come si configura, quanto costa: si legge la sua documentazione al momento, con la data.
- **Ruoli, endpoint, tenant** e ogni interfaccia per le macchine (un server di strumenti per agenti AI, un'API pubblica, una riga di comando) si elencano dal codice, non da un'idea del prodotto.

## Fase 0: il piano, poi stop

Una pagina (`safety-net-deliverables.md`), con otto voci:

1. Cosa esiste: prove, runner, pipeline, avvisi.
2. Cosa è coperto e cosa manca, per area e per ruolo.
3. I rischi in ordine di gravità, sulla scala semplice (`cvss.md`).
4. Le prove proposte, fase per fase.
5. Ogni formula e regola di business trovata nel codice, riscritta in parole semplici, con file e riga.
6. Le regole non chiare, ognuna come domanda: le conferma il proprietario, non si deducono (`safety-net-rules.md`).
7. Le modifiche all'app di cui prove e avvisi avrebbero bisogno (un punto di iniezione, un orologio sostituibile, l'accesso simulato, il servizio degli errori), da approvare una per una.
8. Gli strumenti da aggiungere, ognuno col suo sì.

Poi la skill si ferma. Nessuna prova si scrive prima del sì al piano.

## Le fasi

| Fase | Cosa consegna |
|---|---|
| 0. Piano | Il piano e le domande. Stop. |
| 1. Prove sul codice | Calcoli, stati salvati, permessi per ogni ruolo e da ogni interfaccia, database, annulla e ripeti, cronologia, modifiche simultanee. |
| 2. Prove nel browser, con la pipeline | I compiti principali per ruolo, su più motori e sul telefono. Nella stessa pull request, la pipeline che le lancia. |
| 3. Avvisi sugli errori in produzione | Solo errori, ripuliti prima dell'invio. Solo osservazione. |

Una fase, una pull request, uno stop. La pipeline non è una fase: sta nella pull request della fase 2. L'ordine cambia solo col sì del proprietario.

## Il giro di una fase

1. Si scrive solo ciò che il piano approvato prevede per quella fase.
2. Le prove nuove si fanno giudicare (sotto).
3. Il controllo prima della pull request: segreti, indirizzi, file binari (regola 3).
4. I documenti si aggiornano sul posto, e il README del progetto riceve i comandi per lanciare le prove (`safety-net-deliverables.md`).
5. Le righe contate (`safety-net-counted-lines.md`), il messaggio al proprietario in poche righe (esito, difetti per gravità, cosa resta scoperto, cosa deve decidere), lo stop.

## Dopo ogni fase: verde non vuol dire protegge

Prima di chiedere il sì, le prove nuove passano dagli altri modi della skill. Una suite appena scritta e tutta verde non ha dimostrato niente:

| Cosa si è scritto | Come si giudica | Reference |
|---|---|---|
| Prove su calcoli, permessi, stato | Una campagna di mutanti sul codice che dichiarano di proteggere: ogni sopravvissuto reale è una prova da rafforzare | `mutation.md` |
| Un calcolo che ha una regola | Una proprietà su input generati, oltre agli esempi | `property-based.md` |
| Prove nel browser | Rotte e ruoli toccati sul totale; poi un mutante visivo sui punti delicati | `coverage.md`, `visual-mutation.md` |
| La ripulitura degli avvisi | Un mutante sulla funzione: tolta una riga, una prova diventa rossa | `mutation.md` |
| Tutto | Dove le prove non arrivano affatto | `coverage.md` |

Un sopravvissuto si chiude nella stessa fase, o entra nel registro come buco dichiarato. Il costo della campagna si stima prima (`mutation.md`); se è alto, si restringe ai file che il piano segna Alto o Critico.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "Il piano lo scrivo mentre comincio le prove" | Senza il sì al piano si prova la cosa sbagliata, o si rifà ciò che c'era. |
| "È verde, la fase è chiusa" | Verde dice che le prove passano, non che vedrebbero il difetto. |

## Consegna

Alla fine della fase 0: il piano, le regole da confermare, le righe contate e la domanda sul sì. Niente altro è stato scritto nel progetto. Nelle altre fasi: il giro qui sopra, per intero.
