# Rete di sicurezza: la ripulitura prima dell'invio

Nella fase 3 del modo Safety net niente lascia l'app senza essere ripulito. Qui stanno l'elenco chiuso di ciò che si toglie, le prove che lo dimostrano, lo strumento pronto per quelle prove, la prova che l'app funziona quando il servizio non risponde, e la prova a secco. Le altre decisioni della fase sono in `safety-net-pipeline-alerts.md`.

## L'elenco chiuso

Prima dell'invio si tolgono, da ogni campo dell'evento (il messaggio dell'errore, la traccia, il contesto, le etichette):

1. Nomi di persone.
2. Email.
3. Numeri di telefono.
4. Indirizzi.
5. Identificativi del prodotto che portano a una persona o a un bene: quali, lo dice il piano della fase.
6. Coordinate.
7. Prezzi e importi.
8. Note a testo libero.
9. Cookie.
10. Token e intestazioni di autorizzazione.
11. I parametri di un indirizzo di rete: resta il percorso, senza.
12. Il contenuto delle richieste e delle risposte.

L'elenco è chiuso: un genere si può aggiungere, toglierne uno lo decide il proprietario.

- **La scia.** Gli eventi che precedono l'errore (navigazioni, pressioni, richieste, messaggi della console) passano dalla stessa ripulitura.
- **Un punto solo.** La ripulitura è una funzione, nel linguaggio del progetto, chiamata dal punto che il servizio offre prima dell'invio (dalla sua documentazione, letta al momento), lato client e lato server.
- **Ammessi, non vietati.** Meglio un elenco dei campi che partono che una caccia alle forme: ciò che non è nell'elenco non parte. Le forme (un'email dentro un messaggio d'errore) si cercano in più, sui campi di testo che restano.
- **Quello che il servizio aggiunge da solo** (dati del browser, dell'utente, della richiesta) si spegne nella configurazione e si ripulisce lo stesso.

## Le prove che lo dimostrano

1. **Un evento finto con uno di ogni genere.** Valori generati e riconoscibili, nei posti dove capiterebbero davvero: nel messaggio, in un indirizzo, in un'intestazione, nel contenuto, nella scia.
2. **Dopo la ripulitura**, nessuno di quei valori c'è più, da nessuna parte; e ciò che serve resta (il tipo dell'errore, la versione). Una ripulitura che toglie tutto non prova niente.
3. **Sui due lati**, client e server, ognuno col suo evento.
4. **Un mutante sulla ripulitura**: tolta una riga, una prova deve diventare rossa (`mutation.md`).
5. **Su ogni pull request**, tra le prove veloci: una ripulitura che si rompe ferma l'unione.

Lo strumento pronto: la prova scrive l'evento ripulito in un file e lo passa a `scripts/safety_net_guard.py`, copiato nel repository del prodotto.

```
python3 safety_net_guard.py event <evento ripulito.json> --planted-file <valori finti, uno per riga> --keep <campi che devono restare>
```

- **Vede per forma**: email, numeri che sembrano telefoni, indirizzi con parametri, cookie scritti come testo, credenziali e token dalla forma nota, coppie di coordinate.
- **Vede per nome della chiave**, se il valore non è vuoto: cookie, intestazioni di autorizzazione, token e segreti, coordinate, contenuto di richieste e risposte, parametri, indirizzo del client, il blocco dell'utente.
- **Vede perché glielo dice la prova**: i valori finti messi nell'evento (`--planted-file`), cercati ovunque; le chiavi che devono essere vuote (`--empty-key`).
- **Non vede**: un nome, un indirizzo, un prezzo o una nota che non sono nell'elenco dei valori finti; un identificativo dentro un percorso; un valore codificato. Prova la ripulitura sull'evento che riceve, non su ogni evento vero.

Un falso allarme si dichiara con `--allow-path` e resta contato nell'ultima riga. I limiti completi sono in testa allo script.

## Se il servizio non risponde

L'app funziona normalmente. La prova sostituisce il servizio con uno che rifiuta, uno che non risponde mai e uno che risponde con un errore, e afferma che la risposta dell'app all'utente è la stessa e non aspetta il servizio: l'invio non blocca, non si ritenta all'infinito, non alza un secondo errore.

## La prova a secco

Fuori dalla produzione il servizio è spento. La prova a secco gira quindi con un invio finto, che raccoglie l'evento invece di spedirlo: si alza un errore di prova innocuo, da un punto che esiste solo lì, e si guarda ciò che sarebbe partito (ripulito, con versione e commit, senza sorgente). La catena vera, fino all'avviso sul canale, si vede solo in produzione: quando e come provarla lo decide il proprietario.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "Il servizio ripulisce già da solo" | Ripulisce dopo aver ricevuto. Qui si toglie prima di inviare, e lo si prova. |
| "Tolgo le email con un'espressione regolare, basta" | Un nome e una nota non hanno forma. Servono i campi ammessi e i valori finti. |
| "La scia è solo contorno" | Porta indirizzi con parametri e testi digitati. Passa dalla stessa ripulitura. |
| "Lo strumento è verde, la ripulitura è giusta" | È verde sull'evento finto. Ciò che l'evento non contiene non è provato. |

## Consegna

La funzione di ripulitura, le prove sui due lati con l'evento finto, l'uscita di `safety_net_guard.py event` (l'ultima riga a 0), il mutante ucciso, la prova del servizio che non risponde, l'esito della prova a secco con data e ambiente.
