# Rete di sicurezza: le prove sul codice

La fase 1 del modo Safety net, in parole generali: formule e ruoli cambiano da un progetto all'altro, i generi di prova no. Le prove si scrivono nel runner che il progetto usa già, o in quello che il proprietario nomina, accanto a quelle che esistono e nel loro stile. Regole ferme: `safety-net-rules.md`. Prove nel browser, fase 2: `safety-net-browser.md`.

## Cosa si prova

| Area | Cosa si prova |
|---|---|
| **Calcoli** | Ogni formula del piano: il caso centrale, i valori al confine (appena sotto, sul confine, appena sopra), zero, negativo dove può capitare, dato mancante, arrotondamento (quando e a quante cifre), unità di misura, e **cosa non va contato**: la voce esclusa per regola resta fuori dal totale. |
| **Stati salvati** | Classifiche, filtri, pesi, insiemi di criteri: salva, ripristina, passa da un insieme all'altro, torna al default. Ciò che si ripristina è uguale a ciò che si è salvato; cambiare insieme non sporca l'altro; un salvataggio vecchio si apre ancora. |
| **Permessi** | Dalla tabella dei ruoli per endpoint del piano, per ogni ruolo. Ogni endpoint si prova tre volte: col ruolo che ha il diritto, con un ruolo che non lo ha, senza accesso. Dove il prodotto ha tenant, anche un tenant contro l'altro. Il rifiuto arriva dal server e non rivela niente. |
| **Interfacce per le macchine** | Ogni interfaccia che il prodotto espone oltre alla sua applicazione (un server di strumenti per agenti AI, un'API pubblica, una riga di comando) ha gli stessi permessi dell'applicazione e si prova allo stesso modo, anche senza credenziali. Ciò che un ruolo non può fare nell'applicazione non lo può fare da lì. |
| **Database** | Migrazioni in avanti da vuoto e dalla versione precedente, indietro dove il progetto lo prevede; i vincoli rifiutano il dato sbagliato. Una migrazione che distrugge senza un passo di copia nominato si riporta. |
| **Rimozione di un utente** | Togliere un utente non perde dati: ciò che ha creato o cambiato resta, leggibile, e niente sparisce a cascata. A chi resta attribuito è una regola: se non è scritta, si chiede. |
| **Annulla e ripeti** | Annullare riporta lo stato esatto di prima, ripetere quello di dopo; una serie di annulla e di ripeti torna al punto di partenza; senza niente da annullare non succede niente. È una regola da proprietà (`property-based.md`). |
| **Cronologia** | Ogni modifica lascia una voce con chi, quando e cosa, nell'ordine vero. Una voce non si riscrive e non sparisce, nemmeno quando il suo autore è rimosso. Cosa lascia un annulla nella cronologia è una regola da confermare. |
| **Modifiche simultanee** | Due persone cambiano la stessa cosa nello stesso momento: nessuna modifica si perde in silenzio. Vince una regola dichiarata, o la seconda riceve un conflitto chiaro: quale, lo conferma il proprietario. La prova intreccia davvero due scritture sul database di prova. |
| **Input e formati** | Ai bordi: vuoto, lunghissimo, caratteri inattesi, un numero dove va un testo, data o decimale nel formato di un'altra lingua, file vuoto o del tipo sbagliato. |
| **Tempo** | Fine mese, anno bisestile, cambio dell'ora, mezzanotte in due fusi. L'orologio si sostituisce nella prova; un punto di iniezione nell'app si chiede prima. |
| **Doppio invio** | Ciò che può partire due volte (un invio ripetuto, una chiamata ritentata) non crea un doppione e non conta due volte. |

Una riga che non vale per il prodotto (non ha cronologia, non espone altre interfacce) si scrive nel piano come non applicabile, con il motivo.

## Come si scrivono

- **Il nucleo puro prima.** Un calcolo si prova meglio come funzione che prende dati e torna dati. Se è sepolto in un gestore, estrarlo è una modifica all'app: si propone (`property-based.md`), non si fa.
- **Il database è di prova**: locale, in memoria o creato per l'esecuzione, nel modo che la piattaforma del progetto offre (dalla sua documentazione, letta al momento). Ogni prova parte da uno stato noto e non dipende dall'ordine.
- **I dati si generano** con un seme fisso, così un fallimento si rifà.
- **Il nome della prova dice la regola** in parole semplici: chi legge il rosso capisce cosa si è rotto.
- **Un'asserzione per ogni fatto che conta.** Una prova che esegue e non guarda il risultato copre e non protegge.
- **Una prova nuova che esce rossa** ha tre letture, da distinguere prima di toccare qualcosa: `safety-net-rules.md`.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "Provo solo il ruolo giusto" | Il difetto di permessi sta nel ruolo sbagliato e nell'accesso assente. |
| "L'interfaccia per gli agenti passa dall'app, è già coperta" | È un'altra porta sugli stessi dati. Si prova da quella porta, anche senza credenziali. |
| "Fotografo l'uscita di oggi e la fisso" | La fotografia fissa anche l'errore. Serve la regola. |
| "Imito il database, è più veloce" | Un'imitazione non ha vincoli, migrazioni né scritture simultanee. Serve un database vero, di prova. |

## Consegna

Le prove nel runner del progetto, il registro aggiornato (`safety-net-deliverables.md`), i difetti trovati, il giudizio degli altri modi con i suoi numeri (`safety-net-plan.md`, "Dopo ogni fase"), la descrizione della pull request, il README con i comandi. Poi lo stop.
