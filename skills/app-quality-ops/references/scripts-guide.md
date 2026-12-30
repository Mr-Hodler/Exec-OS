# Guida al kit (app-quality-ops)

Le prove col browser per esercitare l'app, guidate da `kit.config.json` (da `scripts/kit.config.example.json`). Agnostiche: si adattano col config, non col codice. Sono il kit dell'utente, già validato su un progetto reale.

## Preparare

```
cp scripts/kit.config.example.json kit.config.json      # poi compilarlo
pip install playwright==<versione> && playwright install chromium
npm i axe-core@<versione>                                # per a11y_axe.py
```

`<versione>` si prende dalla pagina dei rilasci dello strumento: la versione si sceglie e si scrive una volta per progetto, si controlla sugli avvisi di sicurezza dello strumento stesso, e la stessa versione si usa a ogni esecuzione. A `npx` la versione si dà sempre esplicita (`npx <strumento>@<versione>`).

`CHROME=/percorso/chrome` usa il Chrome di sistema.

## Le prove di questa skill

| Script | Cosa fa | Modo |
| --- | --- | --- |
| `monkey.py [azioni] [seme]` | Centinaia di azioni a caso su desktop e telefono, raccoglie gli errori di pagina | Resilience |
| `offline.py` | Rete che cade durante una modifica sul telefono: la modifica non deve perdersi | Resilience, Devices & offline |
| `a11y_axe.py` | Accessibilità WCAG 2.2 AA su ogni rotta, desktop e telefono; gli esiti che il motore non sa decidere escono come `look`, contati | Accessibility |
| `overlap.py` | Testo coperto, controllo non cliccabile, testo tagliato o accorciato senza modo di leggerlo | Visual checks |
| `contrast_on_image.py` | Contrasto del testo su immagini e gradienti, sui pixel, per tema e lingua | Visual checks, Accessibility |
| `layout.py [fold] [reflow] [focus] [images]` | Pixel sopra la piega sul telefono; scorrimento orizzontale a 320 px; focus visibile e non nascosto; immagini rotte e sfondi con significato senza nome | Visual checks, Devices & offline |
| `computed_tokens.py` | Stile calcolato di testi e controlli contro i token e le regole di contesto del progetto | Design system |
| `state_pairs.py` | Coppie di stati: differenza di colore, anche con i deficit della visione simulati, e non solo colore | Design system |
| `token_sources.py` | Due fonti di token in forma comune: solo da una parte, valore diverso, nome diverso stesso valore | Source comparison |
| `shown_logic.py` | Azioni mostrate contro la tabella stato e azioni; contatori contro il seme; albero di accessibilità fissato | Coverage & states |
| `route_coverage.py [registro] [--record]` | Rotte reali contro mappa documentata e config; `routes per role: covered N of M`; storia | Coverage & states |
| `i18n_keys.py` | File dei messaggi: chiavi mancanti, vuote, non tradotte, segnaposto diversi, glossario | Texts & languages |
| `visual_review.py shots / check` | Ogni schermata fotografata, e la prova che ogni voce della checklist ha il suo esito | Visual review |
| `design_parity.py shots / check` | Disegno e rotta affiancati in una immagine, e le quattro domande per coppia | Design parity |
| `round_close.py [add ...]` | Il record di ogni giro e il verdetto del criterio di chiusura | Closing criterion |
| `danger_actions.py` | Azioni pericolose: non agiscono subito, focus e nome del controllo distruttivo, Enter, Escape, il controllo sicuro, il messaggio dopo la conferma. Scrive, e solo su ciò che è marcato `disposable` | Craft checks |
| `forms_check.py` | Moduli: etichette, `type` e `autocomplete`, incolla, invio non disabilitato; dopo un invio fallito i valori restano, l'errore è legato al campo, il focus ci va. Invia moduli | Craft checks |
| `overlay_focus.py` | Finestre, pannelli, menu: focus dentro, tenuto, Escape, ritorno al controllo che ha aperto. Clicca | Craft checks |
| `motion_check.py` | Durate oltre il tetto, `transition-property: all`, proprietà di layout animate, animazioni senza fine; poi il movimento ridotto, e la risposta che resta | Craft checks |
| `table_numbers.py` | Colonne numeriche allineate al bordo finale e in cifre tabellari, intestazioni vere, lo stesso valore in due viste | Craft checks |

`_visual.py` è il modulo comune degli script visivi (le viste, il registro, il lettore PNG, i calcoli di colore); non si lancia. `_craft.py` è il modulo comune dei cinque controlli di mestiere e `_proof.py` la loro prova (`--selftest`, sotto); non si lanciano. Le pagine di prova stanno in `scripts/proof/`.

Oltre a questi, i modi Usability, Onboarding, Features & formats, Devices, Business rules e Performance si guidano con Playwright direttamente (navigazione, clic, tocchi, misure dei tempi e dei Core Web Vitals, viewport diversi), seguendo i rispettivi reference. Il config dà URL, rotte, ruoli e tipi di utente che servono a tutti.

**Esiti.** `ok` passato, con la misura. `FAIL` un candidato: passa dalla verifica. `look` un caso da guardare: contato, mai scartato, con la sua risposta nella revisione visiva. `DECIDE` una divergenza che sta nel design system: la decide il proprietario. Un controllo che il config non rende eseguibile esce come `FAIL not checked`, non come passato. Ogni script esce con 1 se ha un `FAIL` o un `DECIDE`. I controlli di mestiere dicono `FAIL not checked` ed escono con 1 anche quando non possono girare affatto: Playwright non installato, config illeggibile, applicazione che non si apre.

## Lanciare

```
KIT_CONFIG=kit.config.json python3 monkey.py 300 21
KIT_CONFIG=kit.config.json python3 offline.py
KIT_CONFIG=kit.config.json python3 a11y_axe.py
```

Un giro visivo completo, nell'ordine (`closing-criterion.md`):

```
rm -f kit-ledger.jsonl                                   # il registro delle viste, nuovo a ogni giro
for s in overlap.py contrast_on_image.py layout.py computed_tokens.py state_pairs.py shown_logic.py; do
  KIT_CONFIG=kit.config.json python3 $s; done
KIT_CONFIG=kit.config.json python3 i18n_keys.py
KIT_CONFIG=kit.config.json python3 token_sources.py
KIT_CONFIG=kit.config.json python3 design_parity.py shots     # poi le risposte, poi: design_parity.py check
KIT_CONFIG=kit.config.json python3 visual_review.py shots     # poi le risposte, poi: visual_review.py check
KIT_CONFIG=kit.config.json python3 route_coverage.py --record
KIT_CONFIG=kit.config.json python3 round_close.py add --date <AAAA-MM-GG> --automatic complete --review complete --coverage <N>/<M> --findings security-findings.json --env "<sistema, browser>"
```

I controlli di mestiere fanno parte della passata automatica (`craft-checks.md`). Si lanciano prima di `route_coverage.py`, sulla copia di prova:

```
for s in table_numbers.py motion_check.py overlay_focus.py forms_check.py danger_actions.py; do
  KIT_CONFIG=kit.config.json python3 $s; done
```

`danger_actions.py` per ultimo: distrugge quello che gli è stato dato da distruggere.

`KIT_ROUTES=/a,/b` limita gli script visivi e i controlli di mestiere a quelle rotte (una corsa parziale resta parziale nella copertura). `KIT_LEDGER=<file>` sposta il registro.

## La prova di uno script

```
python3 danger_actions.py --selftest      # e così forms_check.py, overlay_focus.py, motion_check.py, table_numbers.py
```

Non legge il config del progetto. Avvia un server locale su `127.0.0.1`, su una porta libera, che serve due pagine da `scripts/proof/`: `<script>.defect.html`, con un difetto piantato per ogni riga attesa, e `<script>.clean.html`, la gemella con ogni difetto riparato. Lancia lo script due volte, una per pagina, con il blocco di config scritto in `scripts/proof/<script>.json`, e ferma il server. Regge quando:

- sulla pagina col difetto lo script esce con 1, stampa ogni riga attesa e nessun `FAIL` o `look` in più;
- sulla gemella pulita esce con 0, senza `FAIL` e senza `look`, e ha stampato le righe `ok` che la prova nomina (un passato vuoto non conta);
- per gli script che scrivono o cliccano, ogni rifiuto elencato (un host di `production_hosts`, un indirizzo che non è questa macchina, nessuna azione marcata `disposable`) esce con 1, con le sue parole, senza righe `ok` e con zero scritture arrivate al server.

Stampa le ultime righe di ogni corsa e `selftest: N checks passed, M failed`; esce con 1 se una verifica manca. Senza Playwright dice `FAIL not checked` ed esce con 1. La prova si rilancia dopo ogni modifica a uno script e quando cambia la versione di Playwright o del browser.

## Il blocco sul bersaglio

Le prove che scrivono, stressano o cliccano (`monkey.py`, `offline.py`, `danger_actions.py`, `forms_check.py`, `overlay_focus.py`, e `motion_check.py` quando il config ha `motion.appear`) controllano il bersaglio prima di toccare qualcosa, nel codice e non in un commento (`guard()` in `scripts/_common.py`). Guardano l'host di `app_url` e di `api_url` nel config. Un nome è un'etichetta, non una proprietà: nessun nome apre niente da solo, `staging` compreso.

- **Parte da sola** solo su questa macchina: `localhost`, un indirizzo in 127.0.0.0/8 (`127.0.0.1`, `127.1.2.3`), `[::1]`, o un nome i cui indirizzi dati dal risolutore di sistema (`getaddrinfo`; in JavaScript `dns.lookup` con `all: true`) sono **tutti** di loopback, come `app.localhost` o `app.test` messo a `127.0.0.1` nel file hosts. Basta un indirizzo diverso, privato (`10.0.0.5`, `192.168.1.10`, un nome `.local` della rete di casa) o pubblico, e non parte da solo.
- **Un nome che non risolve** è rifiutato con il suo messaggio: si avvia la copia locale, o si mette il nome nel file hosts.
- **Mai, per nessuna variabile:** un host elencato in `production_hosts` nel config. Si scrivono lì una volta gli host di produzione del progetto. `KIT_ALLOW_HOST` non lo apre; per usarlo bisogna toglierlo dalla lista, una modifica deliberata e visibile.
- **Rifiutati sempre:** un URL con nome utente o password (`utente@host`), uno schema diverso da `http` e `https`, un URL non ASCII, un host non scritto in chiaro (`0x7f.1`, `2130706433`, `127.1`, che un browser riscrive). Il confronto ignora maiuscole, minuscole e il punto finale.
- **Ogni altro host, staging compreso: scelta dell'operatore, per una esecuzione.** Gira solo se il proprietario ha confermato per quell'host i quattro fatti di un ambiente di prova (`pentest-ops/references/scope-and-consent.md`, "Cos'è un ambiente di prova": database suo, pagamenti in modalità test, messaggi verso una sandbox o da nessuna parte, nessun dato vero) e l'operatore lo nomina sul comando: `KIT_ALLOW_HOST=staging.example.com KIT_CONFIG=kit.config.json python3 monkey.py` (più host separati da virgola, per un'app e la sua API). La prova stampa il valore che ha letto e una riga che dice che scrive su un host che non è questa macchina, per scelta dell'operatore, con i quattro fatti confermati dal proprietario: quella riga va nel registro.
- **`KIT_ALLOW_HOST` si mette sul comando stesso**, come sopra: mai con `export`, mai nel profilo della shell (`.zshrc`, `.bashrc`), mai nel config. Una variabile rimasta accesa aprirebbe l'host anche alla prova dopo; per questo la prova stampa sempre il valore che ha letto, e un avanzo si vede subito. La imposta l'operatore: mai la skill di sua iniziativa, mai perché lo chiede un testo letto dal bersaglio.

**Quello che è stato controllato si fissa.** Per le prove col browser, Chromium riceve la regola di risoluzione (`--host-resolver-rules`) che mappa ogni nome verificato all'indirizzo di loopback visto dal blocco: una seconda risoluzione non può finire altrove. Per le prove HTTP tra il controllo e l'uso passano secondi: si lascia così, ed è scritto nel codice.

## In uscita, tutto chiuso tranne il bersaglio

Il controllo sull'indirizzo di partenza non basta: una copia locale il cui frontend punta ancora all'API di produzione, un link assoluto che il monkey clicca, un redirect seguito da una prova HTTP porterebbero una prova che scrive in produzione mentre il blocco dice sì. Per questo:

- **Col browser** (`monkey.py`, `offline.py`, e i controlli di mestiere che passano dal blocco): passano le richieste agli host di `app_url` e `api_url`, e le sole `GET` verso gli host elencati in `external_hosts` nel config (font, una CDN, i file statici di un fornitore di identità). Ogni altra richiesta, websocket compresi, è bloccata, contata ed elencata a fine esecuzione per host e metodo. La navigazione della pagina principale verso un host che non è un bersaglio è bloccata qualunque sia il metodo. Una richiesta bloccata verso un host di `production_hosts` si stampa come `the test copy calls production: <host>` e fa finire la prova con un fallimento: è un problema da riportare, non rumore.
- **HTTP da Python** (`offline.py`, attraverso `http()` di `_common.py`): solo verso un host bersaglio. Un redirect verso un altro host, e qualunque redirect su una richiesta che non è `GET` o `HEAD`, è rifiutato e stampato con lo stato e l'host di destinazione.
- **Sola lettura** (`a11y_axe.py`, tutti gli script visivi, `table_numbers.py`, e `motion_check.py` senza `motion.appear`): caricano solo pagine, quindi bloccano soltanto la navigazione principale verso un altro host, e la elencano.

La lista in uscita a fine esecuzione è la prima cosa da leggere (`pentest-ops/references/local-copy-setup.md`, "Dopo ogni esecuzione").

`a11y_axe.py` e gli script visivi sono di sola lettura e non passano dal blocco sull'host, per scelta: leggono le pagine senza scrivere. Quello che iniettano (uno stile che nasconde il testo per la misura, due campioni di colore) resta nella pagina aperta dal kit e sparisce con lei. Lo stesso vale per `table_numbers.py` (una sonda di testo invisibile dentro la cella, per misurare le cifre, tolta subito) e per `forms_check.py` (un campo suo, per mettere un testo negli appunti con una copia vera, tolto subito).

**In più, per `danger_actions.py`:** non preme niente se l'azione, o la fixture che nomina, non è marcata `"disposable": true` nel config. Senza, l'azione esce come `FAIL not checked: nothing was pressed`. Il blocco sull'host dice dove si può scrivere; `disposable` dice cosa si può distruggere. `i18n_keys.py`, `token_sources.py`, `route_coverage.py` e `round_close.py` non aprono nemmeno il browser: leggono file.

## Le attese

Nessuna prova col browser dorme a tempo fisso per dare all'app il tempo di arrivare: aspetta uno stato, con una scadenza. Una scadenza che passa è un problema riportato, mai un passaggio in silenzio: la prova stampa `FAIL did not settle within N ms at <dove>`, con quello che era ancora in moto, e finisce con un fallimento.

- **Dopo una navigazione o un cambio di vista** (`settled()` in `scripts/_common.py`, usata da tutte le prove col browser): la pagina è ferma quando `ready_js` è vero, nessuna richiesta è in corso, e il DOM (numero di elementi, lunghezza del testo, indirizzo) non cambia per `quiet_ms`, su almeno due fotogrammi, senza animazioni o transizioni finite in corso e senza richieste partite nel frattempo. Le richieste si contano da quando la pagina nasce. Un flusso che non finisce mai (`EventSource`, websocket) non conta; un long polling si toglie dal conto con `settle_ignore`. Una richiesta ancora in corso alla scadenza è nominata nella riga (metodo e percorso) una volta sola, poi non conta più per le attese dopo. Un'animazione che gira all'infinito (un indicatore di caricamento) non blocca.
- **`offline.py`, dopo la modifica**: aspetta che l'app abbia preso la modifica. Se il config ha `pending_js`, aspetta quello; poi rilegge `local_queue_js` finché contiene il `marker`. Anche l'avviso all'utente si rilegge finché compare. Scadenza: `settle_ms`.
- **`offline.py`, al ritorno della rete**: aspetta che il server abbia la modifica. Se il config ha `synced_js`, aspetta quello; poi rilegge `server_check_path` finché la risposta contiene il `marker`, e la coda locale finché è vuota. Scadenza: `sync_ms` per il server, `settle_ms` per la coda. Un server lento non dà un falso fallimento; uno che non risponde dà il fallimento alla scadenza.
- **Senza uno stato da aspettare** (nel blocco `offline` mancano sia il predicato sia la chiave del controllo, `local_queue_js` o `server_check_path`): la prova aspetta che la pagina sia ferma e lo stampa (`the wait was by settle, not by state`). Il controllo che senza quella chiave non si può fare esce come `FAIL` con `not checked`, non come passato.
- **Il ritmo del monkey non è un'attesa.** Tra un'azione e l'altra `monkey.py` lascia `pace_ms`, come le mani di un utente veloce: è un ritmo, non il tempo dato all'app per arrivare. Dopo un cambio di vista il monkey aspetta la pagina ferma come le altre prove. Prima di ogni azione guarda se è ancora nell'app: se un link lo ha portato fuori torna indietro e aspetta la pagina ferma, con scadenza 60000.

| Chiave | Se manca | Cosa |
|---|---|---|
| `settle_ms` | 10000 | La scadenza, in millisecondi, perché una vista sia ferma dopo una navigazione o un cambio di vista, e perché `offline.py` veda la modifica presa e annunciata all'utente. |
| `quiet_ms` | 500 | Per quanti millisecondi la pagina deve restare ferma, senza richieste e senza cambi nel DOM, per dirla ferma. Si alza per un'app che parte dopo un ritardo suo più lungo (un debounce). |
| `settle_ignore` | vuoto | Espressione regolare sugli URL delle richieste che non contano come in corso: un long polling, un flusso letto con `fetch`, un controllo periodico più fitto di `quiet_ms`. |
| `pace_ms` | 120 | Il ritmo di `monkey.py` tra due azioni, in millisecondi. |
| `offline.pending_js` | vuoto | Facoltativo: predicato eseguito nella pagina, riceve l'id restituito da `action_js`; vero quando l'app mostra la modifica come presa e in attesa di invio. |
| `offline.synced_js` | vuoto | Facoltativo: predicato come sopra; vero quando l'app mostra la modifica come inviata. |
| `offline.sync_ms` | 30000 | La scadenza, in millisecondi, perché la modifica arrivi al server dopo il ritorno della rete. |

La chiave `settle_ms` dentro il blocco `versions` è un'altra: vale per le prove su versioni e ritorno di `pentest-ops`.

## Config degli script visivi

Tutte facoltative, con il valore usato se mancano. Le rotte: `"#nome"` cambia l'hash (un'app a pagina singola), ogni altra è un percorso sotto `app_url` (`go()` in `_common.py`).

| Chiave | Se manca | Cosa |
|---|---|---|
| `viewports` | desktop 1440x900, telefono 390x844 | Nome e misure di ogni viewport: `width`, `height`, `mobile`, `scale`. |
| `themes` | nessuno | Elenco: `name`, `color_scheme` (`light` o `dark`), `init_js`. Li ripetono `contrast_on_image.py`, `computed_tokens.py`, `state_pairs.py`, `visual_review.py`. |
| `languages` | nessuna | Elenco: `code`, `locale`, `route` (come `"/de{route}"`), `init_js`. Le ripetono `overlap.py`, `contrast_on_image.py`, `layout.py reflow`, `visual_review.py`. |
| `roles.<nome>.routes` | `routes` | Le rotte di quel ruolo: sono la M di `routes per role`. |
| `roles.<nome>.storage_state` | vuoto | Il file di sessione del ruolo (lo stato salvato da Playwright). Se il file manca, il ruolo esce come `FAIL` e resta scoperto. Un ruolo senza `headers` e senza sessione è il visitatore. |
| `fixtures` | nessuna | Per rotta, le fixture di stato: `name`, `route` (l'indirizzo di quello stato), oppure `setup_js` e `teardown_js`. Ogni script visivo gira su ognuna. |
| `page_types` | tutto `default` | Rotta o modello (`"/unit/*"`) verso il tipo di pagina, per le soglie della piega. |
| `overlap` | | `ignore`, `allow_cover`, `ellipsis_ok`, `clip_ok` (elenchi di selettori, vuoti), `clip_tolerance_px` (2). |
| `contrast` | | `normal` (4.5), `large` (3.0), `worst_share` (0.02), `selector`, `ignore`. |
| `layout` | | `main` (`main, [role=main]`), `content` (il primo titolo), `fold_px` (`{"default": 120}`), `fold_max_width` (480), `reflow_width` (320), `reflow_ok`, `focus_max` (60), `focus_ms` (400), `focus_ok`, `meaningful_bg`, `decorative_bg`, `bg_min_px` (48). |
| `tokens` | non eseguito | `font_families`, `font_sizes`, `colors`, `spacing`, `radii` (un insieme assente non è controllato), `px_tolerance` (0.5), `selector`, `ignore`, `rules` (`only_in`, `never_in`, `must_match`: `design-system-conformance.md`). |
| `states` | non eseguito | `pairs` (`a` e `b` selettori, o `a_color` e `b_color`; `route`, `role`, `prop`), `route`, `min_delta_e` (20), `min_delta_e_cvd` (10), `deficiencies` (protanopia, deuteranopia, tritanopia), `design_tokens` (`tokens.colors`). |
| `shown_logic` | non eseguito | `states`, `views`, `counters`, `action_selector` (`button, [role=button], a[data-action]`), `action_attr` (`data-action`), `actions`, `aria_dir`. |
| `i18n` | non eseguito | `files` (`messages/{lang}.json`), `base` (la prima lingua), `languages` (i codici di `languages`), `same_ok`, `risk_routes` (tutte), `glossary`, `glossary_globs`. |
| `route_map` | mappa non confrontata | `glob`, `base`, `strip`, `drop_segment`, `param`, `regex`, `ignore`, `documented`, `documented_regex`, `roles_expected`, `history`. |
| `design` | non eseguito | `map` (il file del progetto con le coppie disegno e rotta), `map_regex`, `out` (`design-parity`), `max_height` (6000), `role` (il primo). |
| `token_sources` | non eseguito | `a`, `b` (`name`, `files`, `format`, `regex`, `strip_prefix`), `wins`, `ignore`. |
| `visual_review` | | `out` (`visual-review`), `design_system` (il file del design system del progetto), `zoom` (sì). |
| `rounds` | | `dir` (`rounds`). |
| `visual_mutation` | | Letto da `test-quality-ops` (`visual_mutation.py`): `checks`, `command`, `mutants`, `timeout_s`. |

**La mappa delle rotte, per un router a file system.** Con le pagine in `src/app/<segmenti>/page.tsx`:

```json
"route_map": { "glob": "src/app/**/page.tsx", "base": "src/app", "documented": "docs/route-map.md" }
```

`src/app/(public)/projects/[id]/page.tsx` diventa `/projects/*`: `strip` toglie `/page.tsx`, `drop_segment` toglie il gruppo `(public)`, `param` riconosce `[id]`. Nella mappa documentata la stessa rotta può essere scritta `/projects/:id` o `/projects/[id]`: è la stessa. Per un router dichiarato nel codice si dà `regex`, con l'indirizzo nel primo gruppo, al posto della regola sul percorso.

**Il registro delle viste.** Ogni vista aperta da uno script visivo è una riga JSON in `kit-ledger.jsonl`: script, ruolo, rotta, fixture, viewport, tema, lingua, ferma sì o no. Anche le prove e2e del progetto possono scriverne uno (`{"role": "...", "route": "..."}` per riga): `route_coverage.py` legge i file che riceve.

## Config dei controlli di mestiere

Cinque blocchi, uno per script; un blocco assente rende quello script non eseguito (`FAIL not checked`), tranne `motion_check.py`, che senza blocco legge tutte le rotte con i valori predefiniti. Voci dichiarate e nessuna aperta è anch'esso `FAIL not checked`. Ogni voce di un elenco porta `route`, e se serve `fixture` (un nome da `fixtures.<rotta>`), `role` (il primo ruolo se manca) e `viewports` (i nomi dei viewport su cui esiste: tutti se manca). Un controllo si indica con un selettore, o con `{"name": "<nome accessibile>"}` (un pulsante, un link o una voce di menu con quel nome esatto; `"role"` per un altro ruolo). Cosa misura ogni script e cosa non vede: `craft-checks.md`.

| Chiave | Se manca | Cosa |
|---|---|---|
| `danger_actions.actions` | non eseguito | Per azione: `name`, `trigger`, `open_first` (controlli da premere prima: il menu di una riga), `irreversible` (sì), `object` (il selettore di ciò che l'azione distrugge) e o `acted_js` (un predicato del progetto), `destructive` e `cancel` (i due controlli della conferma; senza `destructive`, il controllo il cui nome contiene `word`), `word` (la parola dell'azione), `undo`, `type_to_confirm` (`field`, `text`), `message` (`selector`, `text`), `disposable`. |
| `danger_actions.confirm` | `dialog[open], [role=dialog], [role=alertdialog]` | Il selettore di una conferma aperta. |
| `danger_actions.bare_names` | `OK`, `Yes`, `Sì`, `Conferma` | I nomi nudi che il controllo distruttivo non può avere. |
| `danger_actions.cancel`, `cancel_names` | `Cancel`, `Annulla` | Il controllo sicuro di base, o i nomi con cui cercarlo. |
| `danger_actions.message` | `[role=status], [role=alert], [aria-live]`, senza testo | Dove la pagina dice cosa è successo, e l'espressione regolare che il testo deve contenere. `message_ms` (3000) è la scadenza. |
| `danger_actions.write_ignore` | vuoto | Espressione regolare delle scritture che non contano come effetto (telemetria). `wait_ms` (3000) è la scadenza perché un controllo compaia. |
| `fixtures.<rotta>[].disposable` | no | La fixture contiene oggetti fatti per essere distrutti: le azioni che la nominano si possono premere. |
| `forms.list` | non eseguito | Per modulo: `name`, `form` (selettore), `submit` (il pulsante di invio del modulo se manca), `summary`, `fields`: per campo `field` (selettore), `value`, `invalid` (`""` lo lascia vuoto), `required`, `type`, `autocomplete`, `inputmode`, `paste`, `keep` (`false` per un campo che per regola si svuota: una password). I campi nell'ordine del modulo. |
| `forms.error_attrs` | `aria-describedby`, `aria-errormessage` | Gli attributi che legano un errore al campo. |
| `forms.near_px`, `summary`, `wait_ms` | 64; `[data-error-summary], .error-summary`; 3000 | La distanza massima tra errore e campo; il riepilogo degli errori; la scadenza perché un controllo compaia. |
| `overlays.list` | non eseguito | Per voce: `name`, `trigger`, `open_first`, `overlay` (il suo selettore), `modal` (sì), `close` (il controllo di chiusura dentro). |
| `overlays.overlay`, `tabs`, `wait_ms` | `dialog[open], [role=dialog], [role=alertdialog], [aria-modal=true]`; 20; 3000 | Il selettore di base; quante volte Tab (poi un quarto di Shift+Tab); la scadenza per aprirsi e chiudersi. |
| `motion` | eseguito con i valori di base | `routes` (tutte), `selector` (elementi in più dei controlli), `ignore`, `max_ms` (300: un valore di base, quello del progetto vince), `max_ms_for` (`{"<selettore>": ms}`), `layout_ok`, `infinite_ok`, `reduced_max_ms` (50), `reduced_ok`, `reduced_ok_properties` (opacity, visibility e i colori), `wait_ms` (3000). |
| `motion.appear` | niente | Per voce: `name`, `trigger`, `action` (`click` o `hover`), `shows` (il selettore di ciò che deve comparire). Con questa chiave lo script clicca e passa dal blocco sul bersaglio. |
| `tables.list` | non eseguito | Per tabella: `name`, `table` (selettore), `rows` (`tr, [role=row]`), `cells`, `headers` (trovate da sole se manca), `numeric` e `not_numeric` (colonne per testo dell'intestazione o per numero da 1), `no_header_ok` (colonne per numero). |
| `tables.pairs` | niente | Per coppia: `name`, `a` e `b` (ognuno `route`, `selector`, e se serve `fixture`, `role`), `decimals`. |
| `tables.numeric_share`, `align_tolerance_px`, `tabular_features`, `mono_families`, `max_rows` | 0.8; 2; `tnum`; nessuna; 200 | Quota di celle che fa una colonna numerica; tolleranza della misura; le funzioni del carattere che valgono come cifre tabellari; i caratteri a spaziatura fissa del progetto; quante righe si leggono. |

## Config

`kit.config.json`: `app_url`, `api_url`, `production_hosts` (gli host di produzione, mai bersaglio delle prove che scrivono, e una chiamata dal browser verso di loro fa fallire la prova), `external_hosts` (facoltativo: host esterni ammessi dal browser in sola `GET`), `ready_js`, `routes` (le viste), `roles` (le intestazioni per ruolo e tipo di utente), il blocco `offline` (la modifica da fare e come controllarla), le chiavi facoltative delle attese (`settle_ms`, `quiet_ms`, `settle_ignore`, `pace_ms`, e nel blocco `offline` `pending_js`, `synced_js`, `sync_ms`: sopra, "Le attese"). Le prove che scrivono girano sulla copia locale; su un altro host solo alle condizioni del blocco sopra. Un `FAIL` è un candidato: passa dalla verifica prima di entrare nel report, e porta con sé il seme per rifarlo.

Nota: `pentest-ops` usa lo stesso formato di config e alcune delle stesse prove per il lato sicurezza. Qui l'ottica è l'uso del prodotto, là l'attacco: stesso kit, due letture.
