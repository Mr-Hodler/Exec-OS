# Rete di sicurezza: le prove nel browser

La fase 2 del modo Safety net: i compiti principali del prodotto, fatti in un browser vero da ogni ruolo. La pipeline che lancia le prove entra nella stessa pull request (`safety-net-pipeline-alerts.md`). Valgono le regole ferme (`safety-net-rules.md`). Lo strumento è quello che il progetto usa già, o quello che il proprietario nomina (se manca si propone): cosa sa fare si legge nella sua documentazione, al momento.

## Dove girano

- **Più di un motore di browser, su desktop e a una larghezza da telefono.** Quali, lo dice ciò che gli utenti del progetto usano davvero: le sue statistiche d'uso, o il proprietario.
- **Su una copia locale, o su un host dell'elenco** (regola 1), con account di prova, uno per ruolo, fatti di dati generati.

## Cosa si prova

I flussi sono i compiti principali per ruolo, presi dai percorsi e dai flussi documentati del prodotto: il percorso dell'utente di Founder-OS `product-design`, i file di flusso di `ux-ui-design-ops` dove esistono (`ux-ui-design-ops/references/flow-file.md`). Dove non sono scritti, si parte da questi dieci generi; il piano dice quali valgono:

1. **L'accesso**, e cosa vede ogni ruolo: le sue pagine, le sue azioni, niente di più.
2. **Ricerca e navigazione**: per testo, e muovendosi dentro una vista ricca (trascinare, ingrandire).
3. **Aprire il dettaglio giusto**, da un elenco e da ogni vista ricca: quello dell'elemento scelto, non del vicino.
4. **Due viste degli stessi dati concordano**: con gli stessi filtri, mostrano gli stessi elementi.
5. **Selezione di più elementi**, e un totale corretto.
6. **Un calcolo che si aggiorna**: cambia un valore, il risultato cambia come dice la regola.
7. **Uno stato che avanza**, con il suo responsabile e il suo promemoria.
8. **Annulla, ripeti e cronologia**, visti dall'interfaccia.
9. **Ogni esportazione**: il file si apre, e i suoi numeri sono quelli dello schermo.
10. **Senza rete, o con una fonte esterna che non risponde**: un messaggio chiaro, niente perso.

## Ogni controllo visibile ha un effetto

Per ogni vista e ruolo, ogni controllo visibile si aziona e deve seguire qualcosa che si osserva: la pagina cambia, parte una richiesta, compare un messaggio. Quelli che non fanno niente si elencano (vista, ruolo, controllo): difetti da riportare, non da correggere qui. Un controllo che distrugge si aziona solo su dati generati.

Non si rifà ciò che esiste. `ux-ui-design-ops` lo chiama controllo muto (`ux-ui-design-ops/references/interaction-rules.md`) e confronta le azioni dichiarate con quelle mostrate (`actions_diff.py`, `ux-ui-design-ops/references/deliverables.md`); `app-quality-ops` legge le azioni mostrate per stato (`shown_logic.py`, `app-quality-ops/references/coverage-and-states.md`). Da lì viene l'inventario; qui si aggiunge l'asserzione sull'effetto.

## Una vista ricca si prova sui dati e sullo stato

Una mappa, un canvas, un grafico non si provano mai con la sola schermata: uno screenshot dice che la vista è uguale a ieri, non che è giusta (`visual-assertions.md`). La prova legge cosa la vista contiene e in che stato è (quali elementi mostra, quale è selezionato, quale area o filtro è attivo) da ciò che la vista espone: l'albero di accessibilità, un attributo di stato, un punto di lettura attivo solo in prova (aggiungerlo si chiede). Poi afferma: dopo lo spostamento gli elementi sono quelli dell'area nuova; il dettaglio aperto è dell'elemento scelto; vista ed elenco contano gli stessi elementi.

## L'accesso simulato esiste solo in prova

Saltare il modulo di accesso si può solo nell'ambiente di prova. La scorciatoia non deve poter esistere in produzione: è assente dalla build di produzione, o il server la rifiuta lì; meglio tutte e due.

Si scrive la prova che lo dimostra: nell'uscita della build di produzione il segno della scorciatoia non c'è; il server avviato su questa macchina in modalità di produzione, contro il database di prova, la rifiuta. Se la scorciatoia non esiste, crearla è una modifica all'app, da approvare (regola 5): fino ad allora si entra dal modulo vero.

## Le fonti esterne si simulano

Ogni fonte esterna di dati è sostituita da una simulazione con risposte finte, così la suite non dipende da lei: una richiesta verso un host non simulato fa fallire la prova. La simulazione sa anche non rispondere, per il genere 10.

Un controllo separato, fuori dalla suite che blocca l'unione, confronta la forma della simulazione con quella della fonte vera (campi, tipi, codici): a orario o a mano. Se non può girare, si scrive `non fatto`.

## Come si scrivono

- **Asserzioni su fatti**: il risultato è quello giusto, l'azione vietata a quel ruolo non c'è.
- **Selettori stabili**: ruolo ed etichetta, o un attributo di prova (aggiungerlo all'app si chiede).
- **Il registro delle rotte**: ogni prova scrive ruolo e rotta toccati (`coverage.md`, sezione rotte).
- **Niente attese a tempo fisso.** Una prova instabile non si rilancia finché passa: si trova la causa, o si salta con motivo e responsabile.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "L'accesso simulato lo spegne una variabile" | In produzione basta un errore per accenderla. Assente dalla build o rifiutato dal server, con la prova. |
| "Provo i pulsanti che contano" | Quello che non fa niente è tra gli altri. Tutti i visibili, e l'elenco dei muti. |

## Consegna

Le prove per ruolo, motore e larghezza; i controlli senza effetto; la prova che l'accesso simulato non esiste in produzione; le simulazioni e l'esito del controllo della forma; la pipeline (`safety-net-pipeline-alerts.md`); il giudizio degli altri modi (`safety-net-plan.md`, "Dopo ogni fase"). Poi lo stop.
