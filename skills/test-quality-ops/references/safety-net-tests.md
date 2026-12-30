# Rete di sicurezza: cosa provare, fase per fase

Le prove delle fasi 1 e 2 del modo Safety net, in parole generali: le formule e i ruoli cambiano da un progetto all'altro, i generi di prova no. Si scrivono nel runner del progetto, accanto alle prove che esistono già e nel loro stile. Le regole ferme sono in `safety-net-rules.md`.

## Fase 1: prove sul codice

| Area | Cosa si prova |
|---|---|
| **Calcoli** | Ogni formula del piano: il caso centrale, i valori al confine (appena sotto, sul confine, appena sopra), zero, negativo dove può capitare, dato mancante, arrotondamento (quando e a quante cifre), unità di misura, e **cosa non va contato**: la voce esclusa per regola resta fuori dal totale. |
| **Stati salvati** | Classifiche, filtri, pesi, insiemi di qualunque cosa: salva, ripristina, passa da un insieme all'altro, torna al default. Ciò che si ripristina è uguale a ciò che si è salvato; cambiare insieme non sporca l'altro; un salvataggio vecchio si apre ancora. |
| **Permessi** | Dalla tabella dei ruoli per endpoint del piano. Ogni endpoint si prova tre volte: col ruolo che ha il diritto, con un ruolo che non lo ha, senza sessione. Dove il prodotto ha tenant, anche un tenant contro l'altro: stesso ruolo, dati dell'altro. Il rifiuto arriva dal server e non rivela niente. |
| **Database** | Migrazioni in avanti da vuoto e dalla versione precedente; indietro dove il progetto lo prevede; i vincoli (unico, obbligatorio, riferimenti) rifiutano il dato sbagliato. Una migrazione che distrugge (toglie una colonna o una tabella, cambia un tipo) senza un passo di copia nominato è un problema da riportare. |
| **Input e formati** | Ai bordi: vuoto, lunghissimo, caratteri fuori dall'alfabeto atteso, un numero dove va un testo, data o decimale nel formato di un'altra lingua, file vuoto o del tipo sbagliato. |
| **Tempo** | Dove il prodotto dipende dal tempo: fine mese, anno bisestile, cambio dell'ora, mezzanotte in due fusi, lingua e formato dell'utente. L'orologio si sostituisce nella prova; se serve un punto di iniezione nell'app, si chiede prima. |
| **Doppio invio** | Tutto ciò che può partire due volte (un invio ripetuto, una chiamata ritentata, un messaggio consegnato due volte): il secondo non crea un doppione e non conta due volte. |

Come si scrivono:

- **Il nucleo puro prima.** Un calcolo si prova meglio come funzione che prende dati e torna dati. Se è sepolto in un gestore, estrarlo è una modifica all'app: si propone (`property-based.md`), non si fa.
- **Il database è di prova**: locale, in memoria o creato per l'esecuzione, nel modo che la piattaforma del progetto offre per le prove (dalla sua documentazione, letta al momento). Ogni prova parte da uno stato noto e non dipende dall'ordine.
- **I dati si generano** con un seme fisso, così un fallimento si rifà.
- **Il nome della prova dice la regola** in parole semplici: chi legge il rosso capisce cosa si è rotto senza aprire il codice.
- **Un'asserzione per ogni fatto che conta.** Una prova che esegue e non guarda il risultato copre e non protegge.
- **Una prova nuova che esce rossa** ha tre letture, da distinguere prima di toccare qualcosa: `safety-net-rules.md`.

## Fase 2: prove nel browser

- **I flussi principali per ogni ruolo**, dall'ingresso al risultato: quelli del piano, pochi e interi, non ogni pagina.
- **Due larghezze**: desktop e telefono.
- **Su una copia locale, o su un host dell'elenco** (regola 1). Gli account sono di prova, uno per ruolo, fatti di dati generati.
- **Lo strumento è quello che il progetto ha.** Se non ne ha, si propone e si aspetta il sì; il kit col browser di `app-quality-ops` (`app-quality-ops/references/scripts-guide.md`) porta controlli già pronti su rotte e ruoli.
- **Asserzioni su fatti, non solo schermate**: il risultato mostrato è quello giusto, l'azione vietata a quel ruolo non c'è (`visual-assertions.md`). Le baseline, se servono, nascono nell'ambiente della pipeline.
- **Selettori stabili**: ruolo ed etichetta, o un attributo di prova. Aggiungere un attributo all'app è una modifica: si chiede.
- **Il registro delle rotte**: ogni prova scrive ruolo e rotta toccati (`coverage.md`, sezione rotte).
- **Niente attese a tempo fisso.** Una prova instabile non si rilancia finché passa, perché insegna a ignorare il rosso: si trova la causa, o si salta con motivo e responsabile.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "Provo solo il ruolo giusto" | Il difetto di permessi sta nel ruolo sbagliato e nella sessione assente. |
| "Fotografo l'uscita di oggi e la fisso" | La fotografia fissa anche l'errore. Serve la regola. |
| "Imito il database, è più veloce" | Un'imitazione non ha vincoli né migrazioni. Quelle prove vogliono un database vero, di prova. |

## Consegna

Per fase: le prove nel runner del progetto, il registro aggiornato (`safety-net-deliverables.md`), i difetti trovati, il giudizio degli altri modi con i suoi numeri (verde non vuol dire protegge: `safety-net-plan.md`, "Dopo ogni fase"), la descrizione della pull request. Poi lo stop.
