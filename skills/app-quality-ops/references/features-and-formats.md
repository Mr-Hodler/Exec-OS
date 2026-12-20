# Feature e formati

Ogni funzione esercitata fino in fondo, e i formati che entrano ed escono. È la parte che un test del percorso felice salta.

## Ogni feature end to end

Elenca le funzioni del prodotto (dal menu, dalla documentazione, dalle rotte) e per ognuna percorri il ciclo completo: crea, leggi, aggiorna, cancella, annulla, rifai. Non solo che "si apre": che fa quello che promette, che si può disfare, che lo stato resta coerente dopo. Segna le funzioni che esistono nell'interfaccia ma non fanno niente, o fanno una cosa diversa da quella attesa.

## Formati di input

Ogni campo con valori ai bordi: vuoto, spazi, zero, negativo, enorme, con caratteri speciali e accentati, emoji, HTML, una data impossibile, un numero con virgola vs punto, un fuso diverso. L'app deve accettare il legittimo strano e rifiutare con un messaggio chiaro l'impossibile, senza rompersi. Si appoggia al monkey (`resilience.md`) ma qui è mirato sui campi che contano.

## Formati di output, import ed export

- **Export**: CSV, Excel, PDF, JSON. Apri il file esportato e controlla che sia valido, completo, con le intestazioni giuste, le date e i numeri nel formato dichiarato, e che caratteri speciali e accenti non rompano il file (un CSV con una virgola nel campo, un apice, un a capo).
- **Import**: carica un file giusto, uno malformato, uno enorme, uno di tipo sbagliato. L'app deve accettare il buono, rifiutare con chiarezza il cattivo, e non perdere dati a metà.
- **Round-trip**: esporta e reimporta. Quello che esce deve poter rientrare senza perdita (è la stessa idea del property-based roundtrip, qui dal lato utente).

## Internazionalizzazione

- **Lingue**: cambia lingua, controlla che non resti testo non tradotto, che le stringhe non siano tagliate (il tedesco è più lungo), che l'ordine delle parole regga.
- **Date, numeri, valute**: formato locale (1.000,50 vs 1,000.50), fuso orario (una scadenza alle 23:00 di che fuso?), prima giornata della settimana.
- **Direzione del testo** se il prodotto punta a lingue da destra a sinistra.
- **Eseguito, non solo guardato**: chiavi mancanti, vuote, non tradotte e segnaposto diversi con `i18n_keys.py`; testo coperto, tagliato e trabocco in ogni lingua con gli script visivi; il glossario del progetto su tutti i file (`texts-and-languages.md`).

## Consegna

Per ogni feature: funziona, si disfa, stato coerente. Per i formati: il file di prova, cosa è rotto (una colonna sfasata, un accento che spacca il CSV, una data nel fuso sbagliato), il miglioramento. Scala semplice: perdere dati in import/export = Critico.
