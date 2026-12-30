# Controlli di mestiere misurati

Le regole di mestiere di un'interfaccia (un'azione pericolosa che chiede prima di agire, un modulo che non perde quello che è stato scritto, un movimento che dura poco e si può spegnere, le cifre che si impilano, una finestra che tiene il focus) di solito si controllano a occhio, e a occhio se ne controlla una su dieci. Qui sono cinque script del kit che le misurano nel browser, con clic e tasti veri, sugli elementi che il config elenca. Le regole sono di `ux-ui-design-ops` (`dangerous-actions.md`, `forms.md` e `fields.md`, `motion-and-speed.md`, `tables-and-charts.md`, `overlays-and-icons.md`, `type.md`, e la sua guida `routing.md` che dice quale controllo copre cosa); qui si misura e si elenca, non si corregge.

Niente del prodotto sta nel codice: azioni, moduli, finestre, tabelle e soglie arrivano dal config (`scripts-guide.md`, "Config dei controlli di mestiere"). Un blocco assente rende quel controllo non eseguito, e lo si scrive nella copertura. Ogni vista aperta finisce nel registro delle viste come per gli script visivi.

Una riga `FAIL` è un candidato che passa dalla verifica (`finding-verification.md`); una riga `look` riceve la sua risposta nella revisione visiva (`visual-review.md`). Le due righe che lo script segna `[High by default]` sono Alte di base: la verifica può cambiarle solo con un motivo scritto.

## Chi scrive e chi legge

| Script | Cosa fa al bersaglio | Blocco sul bersaglio |
|---|---|---|
| `danger_actions.py` | preme azioni distruttive e le conferma | sì, e in più preme solo ciò che è marcato `disposable` |
| `forms_check.py` | scrive nei campi e invia il modulo con valori che deve rifiutare | sì |
| `overlay_focus.py` | clicca i controlli che aprono una finestra | sì |
| `motion_check.py` | legge gli stili; con `motion.appear` clicca i controlli elencati | sì, solo con `motion.appear` |
| `table_numbers.py` | legge | no, come gli script visivi |

Il blocco è quello del kit (`guard()` in `scripts/_common.py`): da soli partono solo su questa macchina, un altro host solo con `KIT_ALLOW_HOST` e i quattro fatti confermati dal proprietario, un host di `production_hosts` mai. In uscita passa solo il bersaglio. `production_hosts` confronta i nomi come sono scritti: ogni nome e indirizzo della produzione va in elenco, e un tunnel o un proxy locale verso la produzione è produzione, quindi resta chiuso durante le prove. Il `setup_js` di una fixture può scrivere: gli script che solo leggono non lo eseguono se un bersaglio non è questa macchina. `"disposable"` vale solo se è `true`, non una stringa.

## Azioni pericolose (`danger_actions.py`)

Per ogni azione elencata in `danger_actions.actions`, su ogni viewport, la vista si ricarica prima di ogni passo e il passo è un clic o un tasto vero.

- **Non agisce subito.** Dopo il clic, un'azione irreversibile non deve avere avuto effetto: o si apre una conferma, o agisce e mostra un annulla. Agisce subito senza conferma e senza annulla: `FAIL`, Alto di base. Con l'annulla, lo script lo preme e l'oggetto deve tornare nella pagina.
- **Il focus.** La conferma si apre con il focus dentro, e non sul controllo distruttivo.
- **Il nome.** Il controllo distruttivo non dice un nudo "OK", "Yes", "Sì", "Conferma" (`bare_names`, del progetto); se non contiene la parola dell'azione data dal config (`word`) è un `look`.
- **Enter.** Premuto appena la conferma si apre, non conferma.
- **Escape e il controllo sicuro.** Chiudono, e niente è cambiato. Se l'azione avviene lo stesso: `FAIL`, Alto di base.
- **Dopo la conferma.** Sulla copia di prova si conferma davvero: l'azione ha effetto e la pagina dice cosa è successo (`message`: un selettore, un testo). Dove il config dà un testo da scrivere per confermare (`type_to_confirm`), prima di scriverlo il controllo non deve agire.
- **La conferma del browser.** Se l'azione usa la finestra propria del browser, è un `FAIL` unico: i suoi controlli dicono OK e Annulla e Enter conferma. Su quell'azione non si controlla altro.

"Ha avuto effetto" si legge in tre modi, quelli che il config dà: l'oggetto non è più nella pagina (`object`), un predicato del progetto (`acted_js`), una richiesta di scrittura partita verso il bersaglio. La riga dice quale segno ha visto.

**Solo su ciò che si può buttare.** Lo script non preme niente se l'azione, o la fixture che nomina, non è marcata `"disposable": true`: l'oggetto che distrugge è fatto per la prova. La fixture lo rimette con `setup_js`, che gira prima di ogni caricamento; senza, i passi dopo la prima distruzione escono come non eseguiti.

**Cosa non vede.** Se il testo della conferma è vero (l'oggetto giusto, il numero, le conseguenze). Se l'annulla ripristina davvero sul server: vede solo che l'oggetto torna nella pagina. Un effetto che non lascia nessuno dei tre segni. Dove sta il controllo nella riga e se manca per il ruolo senza diritto (quello è `shown_logic.py`). La selezione in blocco e il conteggio annunciato. La doppia pressione. Se il messaggio dopo dice il vero.

## Moduli (`forms_check.py`)

Per ogni modulo di `forms.list`, su ogni viewport:

- **Campi.** Ogni campo elencato ha un'etichetta programmatica (un `label`, `aria-labelledby` o `aria-label`: un segnaposto o un `title` non lo sono), e il `type`, l'`autocomplete` e l'`inputmode` che il config si aspetta.
- **Invio.** Il controllo di invio non è disabilitato prima che si scriva qualcosa.
- **Incolla.** Sui campi marcati `paste`: una copia e un incolla veri, con i tasti. Il campo vuoto dopo l'incolla è un `FAIL`; un testo arrivato cambiato è un `look`.
- **Invio fallito.** I campi si scrivono con tasti veri: il valore `invalid` dove c'è, altrimenti `value`; senza nessun `invalid`, il modulo si invia vuoto. Poi:
  - ogni campo scritto con un valore valido lo contiene ancora. Sparito: `FAIL`, Alto di base. Cambiato: `look`;
  - ogni campo non valido ha `aria-invalid="true"`;
  - un testo che prima dell'invio non c'era è legato al campo (`aria-describedby`, `aria-errormessage`, o un attributo nominato in `error_attrs`) e sta entro `near_px` dal campo. Un suggerimento di formato già presente non conta come errore. Un errore vicino ma non legato, un errore legato ma lontano, nessun errore: tre righe diverse;
  - il focus è sul primo campo non valido, o dentro il riepilogo degli errori (`summary`).

Un modulo convalidato solo dal fumetto del browser fallisce di proposito: il fumetto se ne va da solo e nella pagina non resta niente.

**Cosa non vede.** Se il testo dell'errore dice cosa fare. I rifiuti che arrivano solo dal server, la rete persa, la sessione scaduta: prova solo i valori non validi dati. Quando compare l'errore mentre si scrive. Il doppio invio. La guardia sulle modifiche non salvate. Se l'etichetta resta in vista. Un modulo che accetta i valori non validi esce come non eseguito, con la domanda scritta, e va guardato a mano.

## Finestre e focus (`overlay_focus.py`)

Per ogni voce di `overlays.list` (una finestra di dialogo, un pannello, un menu), su ogni viewport:

- **Dentro.** Aperta con un clic vero, il focus è dentro.
- **Tenuto.** Tab venti volte e Shift+Tab cinque: il focus non finisce mai su un elemento dietro. Uscire verso la barra del browser non è un difetto e la riga lo conta. Una voce con `"modal": false` (un menu, un popover) può lasciar uscire il focus: non si controlla.
- **Dietro.** Una finestra modale lo dice alla tecnologia assistiva: un elemento `dialog` aperto come modale, o `aria-modal="true"`, o il resto della pagina inerte.
- **Escape** la chiude; il controllo di chiusura nominato (`close`) anche.
- **Ritorno.** Dopo ogni chiusura il focus è di nuovo sul controllo che l'ha aperta.

**Cosa non vede.** Cosa legge davvero un lettore di schermo. Il clic fuori. Una seconda finestra sopra la prima. Il titolo contro le parole del controllo. L'indirizzo. La forma sul telefono. Quello che è stato scritto e si perde chiudendo.

## Movimento (`motion_check.py`)

Su ogni vista (viewport, ruolo, rotta, fixture), per ogni controllo visibile e ogni elemento di `motion.selector`, legge le transizioni e le animazioni che il browser ha calcolato:

- **Tetto.** Una transizione o un'animazione finita più lunga del tetto del progetto (`max_ms`, 300 se manca: il valore del progetto vince; `max_ms_for` per una superficie grande come la pagina).
- **Tutto.** `transition-property: all` con una durata: le proprietà non sono nominate.
- **Layout.** Una transizione, o i fotogrammi chiave di un'animazione, su una proprietà di layout (larghezza, altezza, scostamenti, margini, spaziature), fuori da `layout_ok`.
- **Senza fine.** Un'animazione infinita fuori da `infinite_ok` (qualcosa davvero in corso).

Poi emula `prefers-reduced-motion: reduce`, ricarica la vista e rilegge: è un `FAIL` ogni transizione o animazione ancora più lunga di `reduced_max_ms`, a meno che muova solo proprietà di `reduced_ok_properties` (una dissolvenza è più mite, uno scorrimento no) o che l'elemento stia in `reduced_ok` o in `infinite_ok`.

Con `motion.appear` controlla anche ciò che compare a un'interazione: un clic (o un passaggio del puntatore) vero sul controllo, l'elemento deve comparire, e il suo movimento si legge come sopra. Poi lo stesso con il movimento ridotto: l'elemento deve comparire ancora. Togliere il movimento non toglie la risposta.

**Cosa non vede.** Un movimento fatto da uno script fotogramma per fotogramma, fuori dalle animazioni del browser. Una transizione dichiarata solo dentro uno stato (al passaggio del puntatore) su un elemento non elencato in `appear`. I fogli di stile di un altro host, per i fotogrammi chiave. Lo scopo del movimento, la curva, da dove parte, se blocca l'input, se l'uscita è più corta dell'entrata, se un'azione fatta cento volte al giorno dovrebbe muoversi.

## Numeri e tabelle (`table_numbers.py`)

Per ogni tabella o elenco di `tables.list`, su ogni viewport:

- **Intestazione.** Ogni colonna ha una cella di intestazione, la cella è una vera intestazione (`th`, o `role="columnheader"`) e ha un nome.
- **Colonne numeriche.** Quelle nominate in `numeric`; altrimenti quelle in cui la maggior parte delle celle si legge come una cifra (`numeric_share`). Un identificativo, un anno, un numero di telefono sono cifre e non importi: si escludono con `not_numeric`. La riga dice come la colonna è stata riconosciuta.
- **Allineate.** Ogni cifra finisce sul bordo finale della sua cella: a destra, o a sinistra dove il testo corre da destra a sinistra. Si misura sul testo reso, qualunque stile lo metta lì.
- **Tabellari.** `font-variant-numeric` contiene `tabular-nums`, o `font-feature-settings` accende una funzione di `tabular_features`, o il carattere è a spaziatura fissa (nominato in `mono_families`, o misurato). La riga dice anche se nel carattere in uso le dieci cifre misurano uguale: quando sì, la colonna si impila oggi per merito del carattere e non della regola, e la gravità scende.

Per ogni coppia di `tables.pairs` (un elenco e un dettaglio), sul primo viewport: i due testi sono lo stesso valore tolto il formato (separatori, segno di valuta, spazi). Stesso numero con l'unità scritta in due modi: `look`. Con `decimals` il confronto è dopo l'arrotondamento.

**Cosa non vede.** Se il numero è giusto. Gli stessi decimali lungo la colonna e l'unità nell'intestazione. Le righe oltre `max_rows` e quelle che un elenco virtualizzato non ha ancora reso. Una data scritta in due formati: esce come diversa, quindi in coppia si mettono cifre e parole, non date. Una tabella che sul telefono cambia forma si elenca con i suoi `viewports`.

## La prova di ogni script

Ogni script porta la sua prova: `python3 <script>.py --selftest`. Avvia un server locale su `127.0.0.1`, serve due pagine da `scripts/proof/` (quella col difetto piantato e la gemella pulita), lancia lo script su tutte e due e lo ferma. La prova regge se sulla pagina col difetto esce ogni riga attesa e nessuna in più, e se sulla gemella pulita non esce nessun `FAIL` e nessun `look`. Per gli script che scrivono prova anche i rifiuti: un host di `production_hosts`, un indirizzo che non è questa macchina, un'azione non marcata `disposable`, con zero scritture arrivate al server. Senza Playwright la prova dice che non è girata ed esce con 1: mai un passato.

## Gravità, scala semplice

| Caso | Gravità |
|---|---|
| Un'azione irreversibile che agisce subito, senza conferma e senza annulla; Escape o il controllo sicuro che eseguono lo stesso l'azione | Alto di base; Critico se tocca molti oggetti o qualcosa di condiviso |
| Un modulo che dopo un invio fallito perde quello che era stato scritto | Alto di base |
| Con il movimento ridotto l'azione non risponde più; il focus finisce dietro una finestra modale e l'utente da tastiera resta fuori | Alto |
| Enter che conferma; il focus sul controllo distruttivo; la conferma del browser; un nudo "OK" | Medio, Alto se l'azione è irreversibile su molti oggetti |
| Un campo senza etichetta; un errore non legato al campo o senza `aria-invalid`; il focus che non va all'errore; l'invio disabilitato in anticipo; l'incolla bloccato | Medio, Alto su un campo obbligatorio di un compito principale |
| Escape che non chiude; il focus che non torna; una finestra modale non dichiarata | Medio |
| Lo stesso valore diverso in due viste | Medio, Alto se guida una decisione (un importo, un saldo) |
| Un'intestazione di colonna assente o finta | Medio |
| Un movimento che ignora il movimento ridotto; un'animazione senza fine | Medio |
| Una durata oltre il tetto, `all`, una proprietà di layout animata; cifre non allineate o non tabellari | Basso, Medio dove si confrontano importi |

## Consegna

Per ogni difetto: la vista (viewport, ruolo, rotta, fixture), la riga dello script con la misura, il miglioramento concreto. Le righe `look` chiuse una per una. Le eccezioni dichiarate nel config (`infinite_ok`, `layout_ok`, `reduced_ok`, `not_numeric`, `no_header_ok`, `"modal": false`, `"keep": false`), elencate con il loro motivo: un'eccezione senza motivo scritto è un difetto nascosto. Ogni azione, modulo o finestra non controllata, con il perché, nella copertura. E per ogni script la frase di quello che non vede: va guardato a mano, e lo si dice.
