# Rete di sicurezza: la pipeline e gli avvisi in produzione

Le fasi 3 e 4 del modo Safety net: la suite gira da sola su ogni modifica, e un errore in produzione arriva a una persona. Valgono le regole ferme (`safety-net-rules.md`). Gli strumenti sono quelli che il code host e l'host del progetto offrono, o quelli che il proprietario nomina: nessuno è richiesto, e di ognuno si legge la documentazione al momento dell'esecuzione.

## Fase 3: la suite su ogni modifica

- **La pipeline è quella del code host**, nel suo formato. Se il progetto ne ha già una, si estende: non se ne affianca una seconda.
- **Quando gira**: su ogni pull request e su ogni modifica del ramo principale, in ordine di costo: prima le prove veloci sul codice, poi quelle col database di prova, poi il browser. Il rosso arriva presto.
- **Il rosso blocca l'unione.** La protezione del ramo la accende il proprietario nelle impostazioni del code host: la skill scrive quale controllo rendere obbligatorio, non cambia impostazioni.
- **Il bersaglio si controlla per primo**: il primo passo è il controllo della regola 1 (`safety_net_guard.py target`, copiato nel repository del prodotto). Se rifiuta, la suite non parte.
- **Stesse versioni che in locale**: il lockfile del progetto, strumenti a versione fissata.
- **I segreti**: alle prove non servono quelli di produzione, e non si danno. Una pipeline avviata da una modifica esterna non vede segreti. Permessi minimi e credenziali della pipeline li controlla `security-audit-ops` (`security-audit-ops/references/ci-pr-review.md`).
- **Quello che la pipeline conserva** (log, screenshot, tracce) segue la regola 3: dati finti, nessun indirizzo privato.
- **Le campagne lunghe** (mutation) non stanno su ogni modifica: a orario, o a mano. La durata della suite si misura e si scrive.
- **Si prova che blocca**: su un ramo di prova, che non si unisce mai, si rompe apposta una regola e si guarda la pipeline diventare rossa. Una pipeline mai vista rossa non ha provato niente.

## Fase 4: avvisi sugli errori in produzione

**Solo osservazione.** Niente in questa fase cambia cosa l'app risponde, a chi, in quanto tempo. Il codice che cattura un errore non lo inghiotte: lo segnala e lo lascia andare come prima. Se la segnalazione fallisce, l'app continua.

Sette decisioni, scritte nel piano della fase e approvate prima del codice:

| Decisione | Contenuto |
|---|---|
| **Cosa si cattura** | Errori non gestiti e richieste fallite, con: l'errore, la rotta, il ruolo (mai la persona), la versione rilasciata, un identificativo di correlazione per ritrovare la richiesta nei log. Abbastanza per rifare l'errore. |
| **Cosa si toglie** | Corpi delle richieste, parametri, intestazioni di accesso, cookie, email, nomi, indirizzi di rete: tolti prima dell'invio, con una prova automatica che lo dimostra. |
| **Dove va** | Lo strumento dell'host, o quello nominato dal proprietario. Si scrive dove stanno i dati e per quanto. |
| **Chi è avvisato, e in quanto** | Il canale nominato dal proprietario, la persona o il turno, il tempo atteso per gravità. |
| **Soglia e raggruppamento** | Lo stesso errore è un avviso solo, con il conto; un limite per periodo, perché un errore rumoroso non riempia il canale. |
| **La prova a secco** | Sotto. |
| **La riga del runbook** | Chi guarda, dove, cosa fa per primo, a chi passa. |

**Canale e credenziali.** Un indirizzo di notifica o una chiave li crea il proprietario, nel deposito dei segreti dell'host. La skill scrive il codice che li legge per nome: non li crea, non li legge, non li stampa (`standards/safe-operation.md`).

**La prova a secco.** In un ambiente che non è la produzione si alza un errore di prova innocuo, da un punto che esiste solo lì, e si controlla tutta la catena: l'avviso arriva sul canale, porta il contesto per rifare l'errore, non porta dati personali né segreti, e più errori uguali fanno un avviso solo. Un avviso mai visto arrivare non è un avviso. La prima accensione in produzione la decide il proprietario.

**Controlli di raggiungibilità o sintetici**: solo letture, su percorsi pubblici o su un percorso di salute che non scrive. Nessun accesso, nessun dato creato. È la regola 1 di `rules-of-engagement.md`.

**Un servizio nuovo a pagamento** è una domanda al proprietario: cosa darebbe in più dello strumento dell'host, e il costo scritto come "da leggere sulla pagina del fornitore". Mai una cifra a memoria.

**Dopo.** Lo stato della pipeline e gli avvisi aperti li legge `engineering-report` (`engineering-report/references/signals.md`). Questo modo li accende e prova che funzionano: non li sorveglia e non risponde agli incidenti.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "Mando tutto il contesto, serve a capire" | Il contesto intero porta dati personali e segreti in un altro sistema. |
| "Un avviso per ogni errore" | Dopo il primo giorno nessuno li legge. |
| "Aggiungo un nuovo tentativo, già che ci sono" | Cambia il comportamento. Questa fase osserva. |

## Consegna

Fase 3: il file della pipeline, il controllo da rendere obbligatorio, la durata misurata, la prova del rosso. Fase 4: le sette decisioni approvate, il codice che segnala, la prova che i dati sono tolti, l'esito della prova a secco con data e ambiente, la riga del runbook. Per entrambe la descrizione della pull request (`safety-net-deliverables.md`), le righe contate e lo stop.
