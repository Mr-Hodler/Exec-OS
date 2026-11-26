# Verifica dei problemi: uccidere i falsi positivi

Ogni candidato parte come "da confutare" e diventa un problema del report solo se sopravvive a tre filtri: i sette brocard, i sei gate, l'avvocato del diavolo. Chi non passa va nella lista "considerati e scartati" con il motivo. Un LLM sovrastima la gravità: questo è il contrappeso.

Adattato dai pattern di Trail of Bits (vulnerability-triage, fp-check) e dal validatore cieco di Transilience. Vedi `THIRD-PARTY.md` del repo.

## I sette brocard (regole del pollice, in ordine, fermati al primo che scarta)

1. **Serve un threat model.** Chi è l'attaccante, cosa controlla, come arriva al punto, che danno fa. Senza i quattro, non è un problema: è un'osservazione.
2. **Niente "attacco dal cielo".** Se per sfruttarlo l'attaccante deve già avere il potere che l'exploit gli darebbe, scarta.
3. **Non raggiungibile nell'uso reale.** Se il percorso non si attiva in produzione (solo in debug, solo con un flag che nessuno mette), scarta o declassa.
4. **Implementazione corretta di uno standard.** Se il codice segue lo standard, il problema è nello standard, non nel codice. Eccezione: il codice dichiara di essere più severo dello standard.
5. **Comportamento documentato.** Se è scritto nel contratto dell'API, il problema è di chi la usa male a valle, non di chi la espone (a meno che la documentazione stessa sia la falla).
6. **La correzione fa più danno del difetto.** Se sistemarlo rompe più di quanto protegge, scarta o declassa, e spiega.
7. **Un CVE o un punteggio CVSS da soli non provano niente.** Giudica l'evidenza, non l'etichetta: un CVE in una libreria conta solo se il percorso vulnerabile è raggiungibile qui, in questa versione.

## I sei gate (devono passare tutti, un solo fallimento = falso positivo)

1. **Process.** L'analisi è stata fatta, non saltata con "sembra pericoloso".
2. **Reachability.** C'è un percorso da un ingresso controllabile dall'attaccante fino al punto pericoloso. Mappa la catena: sorgente, passaggi, punto, dove si valida.
3. **Real impact.** Il danno è reale (esecuzione di codice, scalata di privilegi, fuga di dati, perdita di integrità, blocco del servizio), non solo robustezza operativa. Per usabilità e qualità il metro cambia, ma il danno va comunque nominato.
4. **PoC validation.** Esiste una prova riproducibile che mostra il problema. Pseudocodice sempre; comando o test eseguibile dove si può; una prova negativa che mostra le precondizioni.
5. **Math bounds.** Se è una questione di limiti (overflow, off-by-one, dimensioni), l'algebra torna, passo per passo. Se non è una questione di limiti, segna "non applicabile".
6. **Environment.** Le protezioni d'ambiente (WAF, CSP, sandbox, tipi, framework) sono state considerate: dici se fermano del tutto il problema o solo alzano l'asticella. Una difesa che regge da sola non basta: se domani si allenta, la falla è aperta. Per questo una iniezione va contata anche quando il payload entra ma non parte perché lo ferma la CSP.

## Avvocato del diavolo (prima di scrivere il problema, prova a demolirlo)

Argomenta contro il tuo stesso problema. Domande tipiche:
- Sto scambiando un pattern che "sembra" pericoloso per una vulnerabilità vera?
- Sto copiando un verdetto da codice simile altrove, senza verificarlo qui?
- Sto gonfiando la gravità perché "meglio prudenti"?
- L'attaccante ha davvero il controllo di quell'ingresso, o lo sto assumendo?
- La prova dimostra il problema, o solo che il codice si comporta in modo strano?

Se il problema regge a queste, entra nel report. Se cade, va negli scartati, con una riga sul perché era sicuro: quella riga è ciò che permette di non ridiscuterlo la volta dopo, e diventa una regola di CI contro la regressione.

## Confidenza separata dalla gravità

Due assi diversi. Un problema può essere **grave** (se vero fa danno) ma a **bassa confidenza** (non sei sicuro che sia vero). Dichiarali separati. Non alzare la confidenza perché la gravità è alta.

## Doppia direzione, non solo scartare

Lo stesso rigore vale al contrario: non scartare per pigrizia ("raggiungibile solo in debug", "serve accesso locale") senza provarlo, e non accettare per etichetta ("ha un CVE", "il CVSS è alto", "meglio prudenti", "così il report è più pieno"). Un report gonfio di falsi positivi vale meno di uno corto e vero.
