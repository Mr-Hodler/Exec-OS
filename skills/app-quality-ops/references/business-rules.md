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
- **Macchine a stati**: ogni transizione permessa funziona, ogni transizione vietata è bloccata; non si torna a uno stato da cui non si dovrebbe; due transizioni insieme non lasciano uno stato incoerente (lega con la concorrenza in `resilience.md`).

## Oracolo

Dove una regola è un calcolo, confrontala con un calcolo indipendente e ovvio (fatto a mano o con una formula semplice): è l'oracolo del property-based, applicato dal lato prodotto. Un totale che non torna contro il conto a mano è un difetto.

## Consegna

Per ogni regola rotta: la regola, l'input, il risultato atteso contro quello avuto, il miglioramento. Scala semplice: un prezzo sbagliato o una quota aggirabile = Critico (tocca soldi e fiducia).
