# Coerenza col design system

Il design system è del progetto, non della skill: i suoi token, le sue regole e il file che lo descrive arrivano dal config. La skill misura se la pagina resa li rispetta e stampa le divergenze. **Elenca, non corregge mai**: una divergenza può essere un errore del codice o una scelta del design system, e quella differenza la decide il proprietario.

## Token calcolati (`computed_tokens.py`)

Un controllo statico del sorgente blocca i valori scritti a mano e lascia passare un token valido usato nel posto sbagliato. Sulla pagina resa lo script legge lo stile calcolato (`getComputedStyle`) di ogni testo e di ogni controllo visibile e lo confronta con gli insiemi dei token in `tokens`:

| Proprietà | Insieme nel config |
|---|---|
| Famiglia del font (la prima della pila) | `font_families` |
| Dimensione del font | `font_sizes` |
| Colore del testo e dello sfondo | `colors` |
| Padding e gap | `spacing` |
| Raggio | `radii` |

Un insieme assente non è controllato, e lo script lo dice: non è un passato. Senza il blocco `tokens` il controllo esce come `FAIL` non eseguito.

### Regole di contesto

Sono il pezzo che nessun controllo generico ha, perché sono regole del progetto. Tre forme, in `tokens.rules`:

- **Ammesso solo in un'area** (`only_in`): un font o un colore che vale solo dentro una certa zona dell'interfaccia.
- **Mai in un'area** (`never_in`, `"*"` per ovunque): un colore che non si usa mai come testo.
- **Obbligatorio su certi elementi** (`selector` con `must_match`): certi elementi sempre in un dato font.

Ogni regola ha un nome, e il nome esce nella riga: chi legge il report sa quale regola del design system è stata violata. Le regole si prendono dal documento del design system del progetto, non si inventano.

Le divergenze uguali sono raggruppate: una riga per valore, con quanti elementi e un esempio. Si ripete per ogni tema.

## Stati che si leggono separati (`state_pairs.py`)

Due stati che l'utente deve distinguere (disponibile e non disponibile, aperto e chiuso, due serie di un grafico) si dichiarano a coppie in `states.pairs`, con i loro selettori o direttamente con i loro colori. Per ogni coppia tre controlli:

1. **Differenza di colore** (CIEDE2000) tra i due colori di stato, sopra `min_delta_e`.
2. **La stessa differenza dopo la simulazione** di ogni deficit della visione dei colori in `deficiencies`, sopra `min_delta_e_cvd`. La simulazione la fa il browser (`Emulation.setEmulatedVisionDeficiency`, attraverso una sessione del protocollo DevTools): i due colori sono dipinti come campioni e riletti da uno screenshot, quindi i valori sono quelli resi. Solo Chromium.
3. **Non solo colore**: i due elementi differiscono anche nel testo o nella forma (un'icona, un bordo, una decorazione). Stesso testo e stessa forma: lo stato è affidato al solo colore, ed è un difetto qualunque sia la differenza.

Le soglie sono valori di partenza: si tarano sul progetto e si scrivono nel config, non nel report.

**Da decidere, non da correggere.** Se i due colori troppo vicini sono token del design system (`states.design_tokens`, o `tokens.colors`), la riga esce come `DECIDE`: la divergenza è nel design system, e la correzione non è un cambio di codice. Va nel report come decisione aperta per il proprietario, con i numeri.

## Confronto fonti (`token_sources.py`)

Quando i token vivono in due posti (il codice e il design system canonico, due pacchetti, un file esportato e uno scritto a mano), le due fonti derivano. Il modo **Confronto fonti** le mette in una forma comune, nome e valore, e stampa quattro elenchi:

- solo nella prima fonte;
- solo nella seconda;
- stesso nome, valore diverso;
- nome diverso, stesso valore.

Legge proprietà personalizzate CSS, un albero JSON di token, o qualunque file con un'espressione regolare dal config. I valori si confrontano dopo averli scritti in un modo solo (minuscole, colori come `#rrggbb`, riferimenti a un altro token risolti). Le unità non si convertono: due misure equivalenti in unità diverse restano due valori, ed è giusto vederle.

**Quale fonte vince è la regola del progetto**, scritta in `token_sources.wins` e stampata con l'elenco. La skill non allinea niente: consegna la lista, e chi decide sa da che parte sta la regola. Se il config non nomina una fonte vincente, ogni riga è una decisione aperta.

## Gravità, scala semplice

| Caso | Gravità |
|---|---|
| Due stati indistinguibili che cambiano cosa l'utente può fare o comprare | Alto |
| Uno stato affidato al solo colore | Alto |
| Una regola di contesto violata su un compito principale | Medio |
| Valori fuori token, divergenze tra fonti | Medio o Basso, secondo quanti elementi e quanto si vede |

## Consegna

Le divergenze raggruppate per regola o per valore, con la vista e l'esempio; le coppie di stati con i numeri, normale e simulato; l'elenco del confronto fonti con la regola di chi vince; le righe `DECIDE` in un blocco a parte, intitolato alle decisioni del proprietario. Nessuna correzione applicata.
