# Regole di business (rule-based)

La logica che decide prezzi, limiti, permessi e stati. Non è sicurezza (quella è l'autorizzazione lato server in `pentest-ops`): qui è "le regole del prodotto danno il risultato giusto per l'utente?".

## Dove vivono le regole

Prezzi e sconti, quote e limiti di piano, scadenze e rinnovi, validazioni dei form, macchine a stati (bozza, in revisione, pubblicato), permessi come esperienza (cosa un ruolo vede e può fare nell'interfaccia). Elencale dal prodotto e dalla documentazione.

## Come si provano

Per ogni regola, i casi ai bordi, non solo quello centrale:

- **Prezzi e sconti**: il totale con zero articoli, con un articolo, con il massimo; uno sconto che non deve andare sotto zero; due sconti che si sommano quando non dovrebbero; arrotondamenti (0,005 che diventa 0,01 o 0,00?); valuta e IVA.
- **Quote e limiti**: l'utente al limite, un passo sotto, un passo sopra. Al superamento, un messaggio chiaro e un blocco, non un errore crudo o un silenzioso "non è successo niente".
- **Scadenze e rinnovi**: cosa succede il giorno della scadenza, il giorno dopo, al rinnovo; i fusi orari (una scadenza a mezzanotte di dove?).
- **Validazioni**: ogni regola di un form (campo obbligatorio, formato email, lunghezza) provata col valore giusto, quello al limite, quello oltre. Le regole lato client devono esistere anche lato server: una regola solo nel browser si aggira (è anche una nota per pentest-ops).
- **Macchine a stati**: ogni transizione permessa funziona, ogni transizione vietata è bloccata; non si torna a uno stato da cui non si dovrebbe; due transizioni insieme non lasciano uno stato incoerente (lega con la concorrenza in `resilience.md`). Il ritorno a una versione precedente è una transizione come le altre e ha i suoi controlli fissi:
  - **è a sua volta annullabile**: crea una versione nuova, non cancella quelle successive; dopo un ritorno, si torna alla versione di prima del ritorno;
  - **non cambia i campi di sistema** che il server protegge (proprietario, responsabile, data di creazione, stato impostato da un flusso): si confrontano prima e dopo il ritorno, e un campo cambiato è un difetto;
  - **rispetta i permessi**: chi non può scrivere un documento non può nemmeno riportarlo indietro (nell'interfaccia il comando non c'è o è spento, e il tentativo non passa).

## Tornare indietro: "ho sbagliato, voglio tornare indietro"

Un compito fisso, per **ogni ruolo**, secondo `standards/recovery.md` (sezione 6). Si prova con clic veri, sulla copia di prova, in quattro tempi:

| Tempo | L'utente riesce a |
|---|---|
| Subito | annullare |
| Dopo aver ricaricato la pagina | annullare ancora, o trovare la versione di prima |
| Il giorno dopo | tornare alla versione di prima dell'errore |
| Dopo che un collega ha salvato sopra | trovare e riprendere la sua versione precedente |

Per ogni ruolo e ogni tempo: riuscito sì o no, passi, secondi, e cosa resta perso se non riesce. Un tempo che funziona solo per un ruolo (per esempio solo per chi coordina) è un difetto per tutti gli altri ruoli, non un dettaglio di permessi. Come si eseguono i tempi difficili (ricarica, giorno dopo, collega che sovrascrive) e la prova del ripristino sta in `resilience.md`.

La risposta va nel report come riga fissa, accanto a usabilità e accessibilità: `cosa perde l'utente se sbaglia: <risposta per ruolo>` (`report-format.md`).

## Quello che l'interfaccia mostra

Una regola giusta sul server non basta se l'interfaccia mostra un'azione che lo stato non permette, o un contatore che non torna coi dati. La tabella "stato dell'oggetto, azioni ammesse" sta nel config e `shown_logic.py` la prova vista per vista, su ogni viewport (`coverage-and-states.md`).

## Oracolo

Dove una regola è un calcolo, confrontala con un calcolo indipendente e ovvio (fatto a mano o con una formula semplice): è l'oracolo del property-based, applicato dal lato prodotto. Un totale che non torna contro il conto a mano è un difetto.

## Consegna

Per ogni regola rotta: la regola, l'input, il risultato atteso contro quello avuto, il miglioramento. Scala semplice: un prezzo sbagliato o una quota aggirabile = Critico (tocca soldi e fiducia). Un ruolo che non può tornare indietro dopo un errore, o un ritorno che cambia un campo di sistema, = Alto almeno; Critico se il lavoro perso non si può rifare.
