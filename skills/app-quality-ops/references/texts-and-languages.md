# Testi in ogni lingua

Un'app in più lingue ha tanti modi di rompersi quante sono le lingue: una chiave che manca, un testo rimasto nella lingua base, un segnaposto sbagliato che stampa una graffa all'utente, una parola più lunga che esce dal pulsante. `features-and-formats.md` dice cosa guardare cambiando lingua; qui ci sono i tre controlli che lo eseguono.

## 1. Le chiavi (`i18n_keys.py`)

Legge i file dei messaggi come file, senza browser: un file JSON per lingua, annidato o piatto (`i18n.files`, con `{lang}` nel percorso). La lingua base è `i18n.base`.

| Controllo | Difetto |
|---|---|
| **Mancante** | una chiave della lingua base che una lingua non ha. L'utente vede la chiave, o il testo nella lingua sbagliata |
| **Vuota** | una chiave con il testo vuoto, in qualunque lingua |
| **Non tradotta** | un testo uguale alla lingua base. Le chiavi che devono restare uguali (un marchio, una sigla) si dichiarano in `i18n.same_ok` |
| **Segnaposto diversi** | i segnaposto di un testo non sono quelli della lingua base: `{nome}`, gli argomenti ICU come `{count, plural, ...}` anche dentro i rami, `{{nome}}`, `%s` |

Una chiave in più rispetto alla lingua base è un `look`: un avanzo, o una chiave che manca alla base.

Un segnaposto tradotto per sbaglio è il difetto più costoso tra questi: non si vede finché quel messaggio non compare, e quando compare mostra codice all'utente o fa cadere la vista.

Se il progetto ha già una prova sui messaggi, si guarda prima cosa copre: questo script non la sostituisce, la completa dove non arriva.

## 2. Il giro visivo in ogni lingua

Le chiavi a posto non dicono se il testo ci sta. `overlap.py`, `layout.py reflow` e `contrast_on_image.py` girano in ogni lingua elencata in `languages` (`visual-checks.md`):

- il testo coperto, il controllo non più cliccabile, il testo tagliato o accorciato senza modo di leggerlo, sulla stringa più lunga;
- il trabocco: lo scorrimento orizzontale alla larghezza stretta, che una parola lunga basta a provocare;
- il contrasto sulle immagini, perché il testo va a capo in un altro punto della foto.

Dopo la prima lingua il giro si fa sulle **pagine a rischio**, `i18n.risk_routes`: quelle con titoli grandi, pulsanti stretti, tabelle, schede con altezza fissa, testo sopra immagini. Senza quella chiave girano tutte le rotte. Come si passa da una lingua all'altra è del progetto: un prefisso nell'indirizzo (`route`), la lingua del browser (`locale`), uno script (`init_js`).

La revisione visiva segue la stessa regola: ogni schermata a rischio in ogni lingua (`visual-review.md`).

## 3. Il glossario

I termini del progetto si scrivono in un modo solo: il nome del prodotto con le sue maiuscole, il nome di una funzione, il verbo scelto per un'azione. Il glossario sta in `i18n.glossary`: per ogni termine, le forme da non usare mai, e se serve le lingue a cui vale. Le forme si cercano come parole intere, con maiuscole e minuscole che contano.

Si controlla su **tutti i file dei messaggi**, e su ogni altro file elencato in `i18n.glossary_globs` (la documentazione, le pagine statiche, i modelli delle email). Il glossario è del progetto: si prende dal suo documento, e una forma vietata che la skill non trova nel documento non si aggiunge di propria iniziativa.

## Cosa non fa

- **Non giudica la qualità di una traduzione.** Trova quello che manca e quello che si rompe, non una frase che suona male. Quel giudizio è di una persona che parla la lingua.
- **Non traduce e non corregge i file.** Elenca chiave, lingua e difetto.
- **Non trova le chiavi inutilizzate nel codice.** È un'analisi del sorgente, non dell'app in esecuzione.

## Gravità, scala semplice

| Caso | Gravità |
|---|---|
| Un segnaposto diverso su un messaggio di un flusso principale (pagamento, conferma) | Alto |
| Una chiave mancante o vuota su una schermata principale | Alto |
| Un testo non tradotto | Medio |
| Un testo coperto o tagliato in una lingua | come in `visual-checks.md` |
| Un termine fuori glossario | Basso, Medio se è il nome del prodotto in una pagina pubblica |

## Consegna

Per ogni difetto: lingua, chiave, cosa c'è e cosa dovrebbe esserci. La riga di conto dello script (lingue, chiavi, mancanti, vuote, non tradotte, segnaposto, glossario). Per il giro visivo, la vista con la lingua nel nome. Le chiavi dichiarate uguali di proposito, elencate.
