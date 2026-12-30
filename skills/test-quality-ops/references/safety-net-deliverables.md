# Rete di sicurezza: i documenti

Cinque documenti accompagnano il modo Safety net, più il README del progetto e il messaggio di fine fase. Stanno accanto al progetto, nel posto che il proprietario indica, e si **aggiornano sul posto**: un file per documento, mai una copia nuova per fase. Nessuno porta un segreto, un dato vero o un indirizzo privato (regola 3 di `safety-net-rules.md`), e l'elenco dei difetti non entra in un repository la cui visibilità non è stata letta come privata (`standards/safe-operation.md`). Il report comune (`report-format.md`) e il pacchetto di prova (`evidence-and-retention.md`) restano quelli della skill.

## 1. Il piano

Una pagina. In testa cosa è coperto e cosa no, per area e per ruolo:

| Area | <ruolo 1> | <ruolo 2> | Senza sessione | Note |
|---|---|---|---|---|
| Calcoli | coperto | non applicabile | non applicabile | due regole da confermare |
| Permessi | coperto | scoperto | coperto | |

Ogni cella è una parola: coperto, parziale, scoperto, non applicabile. Sotto la tabella: i rischi per gravità, le prove proposte per fase, le formule e le regole trovate nel codice in parole semplici, le modifiche all'app da approvare, gli strumenti da aggiungere.

## 2. Il registro delle prove

Una riga per regola provata. È la fonte: il piano e i messaggi leggono da qui.

| Area | Regola, in parole semplici | Dove sta nel codice | Prova | Stato |
|---|---|---|---|---|
| Calcoli | Il totale non conta le voci annullate | `<file>:<riga>` | `<file della prova>`, `<nome>` | passa |

Lo stato è una di quattro parole, con il suo seguito:

- **passa**
- **fallisce, difetto <numero>**: rimanda all'elenco dei difetti.
- **in attesa di una regola, domanda <numero>**: rimanda alle regole da confermare.
- **saltata, <motivo>, <responsabile>**

Una riga non si cancella: una prova tolta resta, con "tolta" e il motivo. Dopo il giudizio degli altri modi la riga porta anche i mutanti sopravvissuti su quel codice, o "nessuno".

## 3. I difetti trovati

Per ogni difetto: un numero, un titolo in una riga, la gravità sulla scala semplice (`cvss.md`), i passi per rifarlo (dati di partenza, azione, risultato atteso, risultato ottenuto), la prova che lo mostra, lo stato (aperto, corretto, accettato com'è dal proprietario). La skill non lo corregge. Un difetto che è anche una vulnerabilità passa a `security-audit-ops` o a `pentest-ops`, e lo si dice.

## 4. Le regole da confermare

Per ogni domanda: un numero, la regola come si legge oggi nel codice (file e riga), perché non è chiara, le due o tre letture possibili con un esempio numerico ciascuna, le prove in attesa. La risposta del proprietario si scrive accanto, con la data: solo allora le prove prendono il valore atteso.

## 5. La descrizione della pull request, per fase

La legge chi non scrive codice. Quattro titoli, parole semplici:

- **Cosa protegge**: le regole ora provate, in frasi ("se il totale conta una voce annullata, una prova diventa rossa").
- **Cosa ha trovato**: i difetti per gravità, con il rimando all'elenco. "Niente" si scrive.
- **Cosa non copre**: aree, ruoli e casi rimasti fuori, e perché.
- **Cosa serve da te**: le regole da confermare, i sì richiesti.

In fondo: i comandi per lanciare le prove, gli stessi del README, e le righe contate (`safety-net-counted-lines.md`). Niente sigle interne, niente nomi di host privati, niente dati. Il testo passa da `scripts/safety_net_guard.py text` prima di essere pubblicato.

## Il README del progetto

A ogni fase il README del prodotto riceve i comandi per lanciare le prove: tutte, una sola area, quelle nel browser, e cosa serve prima (il database di prova, le variabili, i dati generati). È una modifica alla documentazione del repository del prodotto, dentro la pull request della fase. I comandi sono quelli lanciati davvero in quella fase: un comando non provato non si scrive.

## Il messaggio al proprietario

A fine fase, in poche righe (sotto le dieci), in quest'ordine:

1. **L'esito**, in una frase: cosa è protetto da oggi.
2. **I difetti trovati**, per gravità, il primo detto in parole. "Nessuno" si scrive.
3. **Cosa resta scoperto**: aree, ruoli e casi fuori dalla fase, e i buchi dichiarati.
4. **Cosa deve decidere**: le domande, il sì alla pull request e alla fase dopo; con la fase 2 anche il controllo da rendere obbligatorio, con durata e minuti della pipeline.

Niente codici interni, nessun elenco di tutto il lavoro fatto. I dettagli stanno nei documenti.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "Un file nuovo per ogni fase" | Cinque versioni del registro, nessuna vera. Si aggiorna sul posto. |
| "Lo stato con un simbolo" | Un simbolo non dice perché. Lo stato è una parola con il suo seguito. |
| "Nella descrizione metto la lista dei file" | Chi decide vuole sapere cosa è protetto e cosa no. |
| "Non ha trovato niente, non lo scrivo" | "Niente" è un esito, e va detto insieme a cosa non è stato guardato. |

## Consegna

I cinque documenti aggiornati e coerenti tra loro (ogni difetto e ogni domanda del registro esiste nel suo elenco), il README con i comandi, il messaggio al proprietario, le righe contate di `safety-net-counted-lines.md`.
