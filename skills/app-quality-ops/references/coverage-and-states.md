# Copertura: ruoli, rotte, stati, logica mostrata

Un giro pulito su metà dell'app è un giro su metà dell'app. Qui si dichiara cosa va coperto, si misura cosa è stato coperto davvero, e si prova che l'interfaccia mostri quello che lo stato dei dati permette.

## Ruoli: una riga fissa

Ogni ruolo del prodotto ha le sue rotte in `roles.<nome>.routes` e il suo modo di entrare: le intestazioni sulle chiamate (`headers`), una sessione salvata (`storage_state`), o niente per il visitatore. Ogni vista che un controllo visivo apre finisce nel registro dell'esecuzione (`KIT_LEDGER`), e `route_coverage.py` lo legge:

```
routes per role: covered N of M
  <ruolo>: n of m
  uncovered: <ruolo> <rotta>
```

Nel report diventa la riga **fissa della barra di qualità**, `rotte per ruolo: coperte N su M`, con le scoperte elencate (`closing-criterion.md`). Regole:

- **Un giro con un ruolo mancante non si chiude.** Un ruolo senza sessione non è un dettaglio di configurazione: le sue pagine non sono state viste da nessuno.
- Un ruolo che il progetto ha e il config non conosce (`route_map.roles_expected`) è un ruolo mancante.
- Una vista che non si è fermata non conta come coperta.
- Il registro si azzera a ogni giro: si cancella il file prima di cominciare.

## Mappa delle rotte

La mappa documentata invecchia, e il config del kit con lei. `route_coverage.py` elenca le rotte **reali** dai file del framework, con una regola dal config, e le confronta:

| Esito | Cosa vuol dire |
|---|---|
| mancante | una rotta reale che la mappa documentata non ha |
| superata | una rotta nella mappa che nei file non esiste più |
| non provata | una rotta reale che nessuna rotta del config apre |

La regola è nel config, non nel codice. Per un router a file system: `route_map.glob` trova i file delle pagine, `base` è la cartella radice delle rotte, `strip` toglie il nome del file, `drop_segment` toglie i segmenti che non fanno parte dell'indirizzo (i gruppi), `param` riconosce un segmento che è un parametro. Per un router dichiarato nel codice: `route_map.regex` legge gli indirizzi dai file. I parametri si scrivono in un modo solo, così una rotta con un identificatore è la stessa comunque sia scritta. Esempio e chiavi in `scripts-guide.md`.

## Fixture di stato

Una pagina non è una: è vuota, in caricamento, in errore, con molte righe, e cambia con la configurazione del cliente (una funzione spenta, un'integrazione assente, un'organizzazione non verificata). I difetti di queste varianti non si vedono sui dati di esempio.

In `fixtures`, per ogni rotta, l'elenco delle sue fixture: un nome e come ci si arriva (un indirizzo, o uno script che prepara lo stato e uno che lo toglie). La regola: **ogni pagina gira su ogni fixture dichiarata**, in tutti i controlli visivi e nella revisione visiva. Il kit lo fa da sé, e la copertura lo conta (`state fixtures: covered N of M`).

Le fixture minime per una pagina che mostra dati: vuoto, errore, molte righe (dal seme di volume del progetto, se c'è), e ogni variante di configurazione che toglie o aggiunge qualcosa alla pagina. Dove una fixture non si può produrre, lo si scrive nella copertura.

## Logica mostrata (`shown_logic.py`)

`business-rules.md` prova che le regole diano il risultato giusto. Qui si prova un'altra cosa: che l'interfaccia **mostri** solo quello che lo stato dell'oggetto permette. Un pulsante che compare su uno stato sbagliato è un difetto anche quando il server lo rifiuta.

- **Tabella stato e azioni** (`shown_logic.states`): per ogni stato dell'oggetto, le azioni ammesse e, se serve, quelle obbligatorie. Si prende dalle macchine a stati del progetto, non si inventa.
- **Viste** (`shown_logic.views`): dove guardare. Una vista di un oggetto solo con il suo stato, o un elenco i cui elementi portano lo stato in un attributo.
- **Esito**: un'azione mostrata su uno stato che non la ammette è un `FAIL`; un'azione obbligatoria assente è un `FAIL` (il pulsante che sparisce con una certa configurazione); un'azione ammessa e assente è un `look`.
- **Contatori** (`shown_logic.counters`): il numero che la vista mostra contro il conteggio nel seme, o contro le righe sulla pagina. Un contatore che non torna è un difetto di fiducia.

Gira su ogni viewport: sul telefono un'azione può finire in un menu, o comparire due volte.

### Fissare i pulsanti per stato

Con `shown_logic.aria_dir` lo script salva, per ogni vista, l'albero di accessibilità (lo snapshot aria di Playwright: ruoli e nomi, quindi quali pulsanti esistono e come si chiamano) e ai giri dopo lo confronta. Non vede colori né posizioni, e per questo non si rompe a ogni ritocco grafico: si rompe quando compare o sparisce un controllo. Un file fissato si rigenera solo di proposito, cancellandolo.

## Gravità, scala semplice

| Caso | Gravità |
|---|---|
| Un ruolo intero non coperto | il giro non si chiude |
| Un'azione mostrata su uno stato che non la ammette, su soldi o impegni | Critico o Alto |
| Un'azione obbligatoria che sparisce in una variante di configurazione | Alto |
| Un contatore diverso dai dati | Medio, Alto se guida una decisione |
| Una rotta reale non provata o non documentata | Medio |

## Consegna

La riga fissa dei ruoli con le scoperte; i tre elenchi della mappa; le fixture coperte su quelle dichiarate; per la logica mostrata la vista, lo stato, l'azione e la tabella che la vieta.
