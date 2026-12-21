# Mutation visiva

Il mutation testing chiede se una prova fallirebbe quando il codice si rompe. La mutation visiva fa la stessa domanda alle prove che guardano l'interfaccia: **se la schermata si rompe, qualcosa diventa rosso?** Un giro di schermate tutto verde su un'interfaccia con un titolo coperto dice che la suite non guarda i titoli.

Un mutante qui è un difetto di interfaccia iniettato nella pagina in esecuzione, con uno stile o uno script aggiunto prima del codice della pagina. Non tocca il sorgente, non tocca il server, non resta da nessuna parte: vive nella pagina aperta dalla prova. Gira sulla copia locale.

## I mutanti

Si dichiarano in `visual_mutation.mutants` nel config del kit, ognuno con un `id` e un tipo. I primi cinque coprono le famiglie di difetto che un giro verde lascia passare; `raw` è per tutto il resto:

| Tipo | Cosa inietta | Chi dovrebbe ucciderlo |
|---|---|---|
| `cover` | Un blocco opaco in posizione assoluta esattamente sopra il bersaglio (un titolo) | Un controllo di sovrapposizione |
| `same_colour` | I colori di uno stato copiati su un altro stato | Un controllo sulle coppie di stati |
| `font` | Un'altra famiglia di font sul bersaglio (monospazio su un pulsante) | Un controllo dei token calcolati e delle regole di contesto |
| `show` | Un elemento aggiunto dentro il bersaglio (un pulsante d'azione su uno stato che non lo ammette) | Un controllo della logica mostrata, o uno snapshot dell'albero di accessibilità |
| `long_text` | Il testo del bersaglio ripetuto tre volte | Un controllo di testo tagliato o di trabocco |
| `raw` | Qualunque altro stile o script | Quello che il progetto vuole proteggere |

I bersagli sono selettori del progetto. Si scelgono dove un difetto costerebbe: il titolo della pagina principale, gli stati che cambiano cosa l'utente può comprare, i pulsanti delle azioni irreversibili.

## Lo script

```
KIT_CONFIG=kit.config.json KIT_DIR=<cartella scripts di app-quality-ops> python3 scripts/visual_mutation.py
```

1. **Prima senza mutante.** Ogni controllo deve passare. Se uno è già rosso, lo script si ferma: un mutante ucciso da un controllo che fallisce comunque non prova niente.
2. **Poi un mutante per volta.** Lancia i controlli; al primo che fallisce il mutante è ucciso, e la riga dice da chi e con quale riga `FAIL`.
3. **Esito per mutante:**
   - `killed`: almeno un controllo è fallito.
   - `survived`: nessun controllo è fallito. È un buco nella suite.
   - `idle`: il bersaglio non corrisponde a niente in nessuna pagina. Non è stato provato niente: va corretto il mutante, non contato come ucciso.

I controlli sono una di due cose, in `visual_mutation`:

- **`checks`**: script del kit col browser di `app-quality-ops` (`overlap.py`, `computed_tokens.py`, `state_pairs.py`, `shown_logic.py`, `layout.py`), lanciati su una copia del config che porta il mutante in `init_js`.
- **`command`**: il comando e2e del progetto. Il mutante arriva come file, nel percorso della variabile `VISUAL_MUTANT_JS` (`VISUAL_MUTANT_ID` ne porta l'id), e le prove lo aggiungono come script iniziale delle pagine. In Playwright è una riga nella fixture della pagina: `if (process.env.VISUAL_MUTANT_JS) await page.addInitScript({ path: process.env.VISUAL_MUTANT_JS })`. Senza quella riga il mutante non entra, e ogni mutante sopravvive: lo si verifica con un mutante che deve morire per forza.

Il costo è numero di mutanti per tempo dei controlli: si stima prima, come per il codice (`mutation.md`).

## Analizzare i sopravvissuti

Per ogni sopravvissuto, le stesse domande del mutation testing sul codice:

1. **Il mutante ha davvero rotto qualcosa?** Si apre la pagina col mutante e si guarda. Un testo tre volte più lungo in un contenitore che va a capo bene non rompe niente: è un **equivalente**, e si dichiara tale solo dopo averlo guardato, con lo screenshot. Poi si sposta il bersaglio su un elemento che non regge (un'etichetta a larghezza fissa).
2. **Se ha rotto qualcosa: quale controllo doveva accorgersene?** Manca del tutto (nessuna prova guarda le sovrapposizioni), o c'è ma non su quella pagina, quel ruolo, quel viewport.
3. **La correzione è aggiungere o estendere un'asserzione semantica** (`visual-assertions.md`), mai allargare la tolleranza di un confronto di pixel, mai togliere il mutante dalla lista.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "Il confronto di screenshot l'avrebbe preso" | Solo se la baseline era giusta, e solo sopra la sua tolleranza. Si prova lanciandolo, non a parole. |
| "È sopravvissuto perché è un mutante irrealistico" | Un titolo coperto e uno stato del colore sbagliato sono difetti trovati in produzione. Se è equivalente, lo dimostra lo screenshot. |
| "Tutti uccisi, la suite è buona" | Uccisi i mutanti di quella lista, su quelle pagine. La lista cresce a ogni difetto visivo che arriva in produzione: quel difetto diventa un mutante. |
| "Idle, quindi ucciso" | Un mutante che non si applica non ha provato niente. |

## Gravità, scala semplice

Segue il ruolo dell'elemento, come per il codice: un sopravvissuto su un'azione di pagamento o sullo stato di un oggetto in vendita è Alto o Critico; su un'etichetta secondaria è Basso.

## Consegna

Per ogni mutante: id, tipo, bersaglio, esito, e per gli uccisi il controllo e la riga. Per ogni sopravvissuto reale: lo screenshot col mutante, quale asserzione mancava, quella che lo ucciderebbe, la gravità. I denominatori: mutanti totali, uccisi, sopravvissuti, equivalenti provati, non applicati. La riga fissa: `mutanti visivi: <n> · uccisi <n> · sopravvissuti <elenco> · non applicati <n>`.
