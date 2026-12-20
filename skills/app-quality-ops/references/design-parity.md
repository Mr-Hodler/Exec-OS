# Parità col design

Per ogni pagina che ha un disegno (un canvas in HTML, un'immagine esportata), il disegno e la pagina vera messi **uno accanto all'altra**, alla stessa misura, e l'elenco di cosa è diverso. Risponde a una domanda che nessun altro modo fa: "abbiamo costruito quello che era stato disegnato?".

## Il metodo, e quello che non lo è

**Un diff di pixel tra disegno e app non è il metodo.** I dati sono diversi, i font si rendono in modo diverso, le immagini sono segnaposto: due schermate fedeli differiscono in ogni pixel, e due schermate infedeli possono differire di poco. Il confronto qui è di **contenuto**, fatto da un modello con visione che guarda le due metà della stessa immagine.

Il diff di pixel resta utile per un'altra cosa: la regressione della stessa pagina contro la sua baseline (`closing-criterion.md`). Sono due strumenti per due domande.

## La mappa disegno e rotta

Quale disegno corrisponde a quale rotta lo dice **un file del progetto**, nominato in `design.map` nel config. La skill non la indovina e non la tiene per sé. Due forme accettate:

- un file JSON: `[{"design": "<file>", "route": "<rotta>"}]`;
- un file di testo, di solito una tabella Markdown con il file del disegno in una cella e la rotta nella successiva (un'altra forma si legge con `design.map_regex`).

I percorsi dei disegni sono relativi al file della mappa. Un disegno elencato che non esiste è un `FAIL`: la mappa è superata. Una rotta senza disegno non è un difetto di questo modo; che la mappa sia completa lo dice il confronto delle rotte (`coverage-and-states.md`).

## Come si esegue

```
KIT_CONFIG=kit.config.json python3 design_parity.py shots    # un'immagine affiancata per coppia e viewport, e parity.json
KIT_CONFIG=kit.config.json python3 design_parity.py check    # ogni coppia ha le sue quattro risposte?
```

`shots`, per ogni coppia e per ogni viewport del config:

1. apre il disegno dal disco, con la rete chiusa, alla larghezza del viewport (un canvas è una tavola ferma: stessa misura, senza emulazione del telefono);
2. apre la rotta nell'app, con il ruolo di `design.role`, e aspetta che sia ferma;
3. fotografa i due lati a pagina intera e li compone in una sola immagine, disegno a sinistra e app a destra, con la didascalia di ognuno;
4. scrive `parity.json` con le quattro domande di ogni coppia ancora aperte.

Il modello apre ogni immagine e risponde alle quattro domande. `check` fallisce finché ne resta una aperta.

## Le quattro domande

Per ogni coppia, la risposta è `"same"` oppure l'elenco delle differenze, una per riga, ciascuna con dove sta.

1. **Struttura** (`structure`). Gli stessi blocchi, nello stesso ordine, nelle stesse posizioni relative? Un blocco che manca, uno in più, uno spostato, una colonna che è diventata una riga.
2. **Gerarchia** (`hierarchy`). Lo stesso elemento domina? Le dimensioni relative dei titoli, il peso dell'azione principale, cosa viene prima sopra la piega.
3. **Testi** (`texts`). Le etichette, i titoli, i testi dei pulsanti e dei messaggi sono quelli del disegno? Qui i dati di esempio (un nome, un prezzo, una data) non contano: conta la parola dell'interfaccia.
4. **Stati** (`states`). Gli stati che il disegno mostra (selezionato, disattivo, errore, vuoto, badge) esistono nell'app e si presentano allo stesso modo?

Non si confrontano: i dati di esempio, le fotografie segnaposto, il rendering dei caratteri, un pixel di differenza negli spazi. Gli spazi e i colori precisi li misura `computed_tokens.py` contro i token (`design-system-conformance.md`): è più affidabile di un occhio su due immagini.

## Una differenza non è sempre un difetto dell'app

Tre casi, da tenere separati nel report:

- **L'app si è allontanata dal disegno**: un problema, con la sua gravità.
- **Il disegno è rimasto indietro**: l'app è cambiata per una decisione presa dopo. Il disegno è superato e va detto, perché chi lo apre domani costruirà sulla versione sbagliata.
- **Non si sa quale dei due sia giusto**: una decisione aperta per il proprietario.

La skill non sceglie tra i primi due da sola quando non ha una regola del progetto che lo dica. Elenca la differenza e chiede.

## Gravità, scala semplice

| Caso | Gravità |
|---|---|
| Manca un blocco o un'azione che il disegno prevede su un compito principale | Alto |
| Gerarchia rovesciata: l'azione principale non è più la più visibile | Alto o Medio |
| Un testo dell'interfaccia diverso dal disegno | Medio |
| Uno stato disegnato che nell'app non esiste | Medio, Alto se cambia cosa l'utente capisce |
| Un disegno superato | Basso, ma sempre riportato |

## Consegna

Per ogni coppia: l'immagine affiancata, le quattro risposte, e per ogni differenza da che parte sta l'errore o la decisione aperta. In fondo il conto: coppie, risposte, coppie con differenze. Le coppie non rese (disegno mancante, rotta che non si ferma) elencate nella copertura, non taciute.
