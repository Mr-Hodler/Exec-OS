# Revisione visiva

Un giro automatico tutto verde non dice che le schermate vanno bene: dice che i controlli scritti finora non hanno trovato niente. La revisione visiva è il passaggio in cui ogni schermata viene **guardata**, da un modello con visione, contro una sola checklist. Senza questa passata un giro non è chiuso (`closing-criterion.md`).

## Regole

1. **Ogni schermata, non un campione.** Ogni vista che il config chiede: larghezza desktop e larghezza telefono, ogni ruolo, ogni rotta, ogni fixture di stato, e temi e lingue dove sono elencati. Un campione trova i difetti delle pagine campionate.
2. **Ogni voce ha un esito: sì o no.** Mai "più o meno". Un no porta la nota di cosa non va e diventa un problema del report, con la sua gravità e il suo miglioramento.
3. **Lo screenshot è la prova.** Ogni esito si riferisce a un file di quella esecuzione, non a un ricordo della pagina.
4. **Si guarda contro il design system del progetto**, il file nominato in `visual_review.design_system`. La checklist dice cosa guardare; che cosa sia giusto (la scala degli spazi, l'accento, la gerarchia dei titoli) lo dice quel file. Senza quel file la revisione si fa lo stesso, e il report dice che è stata fatta senza le regole del progetto.
5. **Si giudica, non si riprogetta.** La revisione trova dove la schermata si allontana dal design system deciso. Non propone una direzione nuova.

## Come si esegue

```
KIT_CONFIG=kit.config.json python3 visual_review.py shots    # fotografa ogni schermata, scrive review.json
KIT_CONFIG=kit.config.json python3 visual_review.py check    # ogni voce di ogni schermata ha il suo esito?
```

`shots` salva ogni schermata a pagina intera, e la stessa schermata al 200 percento di zoom per le larghezze non da telefono. Scrive `review.json`: per ogni schermata le dieci voci, tutte aperte. Il modello apre ogni immagine, risponde a ogni voce, e scrive `yes` o `no` in `answers` e la nota in `notes`. `check` fallisce finché resta una voce aperta o un no senza nota: è quello che rende la regola 1 verificabile.

Prima di guardare si leggono le righe `look` degli script (`visual-checks.md`): sono i punti che la macchina ha segnato come dubbi, e ognuno riceve la sua risposta qui.

## La checklist

Dieci voci, sempre le stesse, nell'ordine in cui l'occhio le incontra. L'identificatore tra parentesi è quello di `review.json`.

1. **Prima impressione** (`first_impression`). In due secondi si capisce che pagina è e qual è l'azione principale? Niente è coperto, tagliato, illeggibile o visibilmente rotto?
2. **Gerarchia** (`hierarchy`). Un solo elemento domina; titoli, sottotitoli e testo scendono in ordine di peso; l'azione principale si distingue da quelle secondarie.
3. **Spaziatura sulla scala** (`spacing`). Le distanze tra i blocchi sono quelle della scala del progetto: niente spazi doppi, niente elementi attaccati, lo stesso respiro tra blocchi dello stesso tipo.
4. **Allineamento** (`alignment`). I bordi stanno in colonna; etichette e campi, numeri e intestazioni delle tabelle sono allineati; niente sfasato di pochi pixel.
5. **Un solo accento** (`accent`). Il colore di accento segna una cosa sola per schermata, quella che conta. Due accenti in gara sono un no.
6. **Stati che si leggono separati** (`states`). Gli stati delle righe, dei badge e dei controlli (attivo, disattivo, selezionato, errore, vuoto) si distinguono a colpo d'occhio, e non solo per il colore.
7. **Primo schermo senza fasce vuote** (`first_screen`). Nella prima schermata, soprattutto sul telefono, il contenuto comincia subito: nessuna fascia vuota, nessuna intestazione che spinge il contenuto sotto la piega.
8. **Tastiera** (`keyboard`). Tutto quello che si fa col puntatore si fa con la tastiera, nell'ordine in cui si legge. Si risponde percorrendo la schermata con Tab, con l'esito di `layout.py focus` accanto.
9. **Focus** (`focus`). L'elemento che ha il focus si vede sempre, con uno stile coerente col design system, e non finisce sotto una barra fissa.
10. **Zoom** (`zoom`). Al 200 percento il contenuto resta leggibile e usabile, senza sovrapposizioni e senza scorrimento in due direzioni. Si risponde sull'immagine a zoom, con l'esito di `layout.py reflow` accanto.

Le voci 8 e 9 non si giudicano da una foto ferma: si risponde dopo aver percorso la schermata con la tastiera.

## Cosa esce

- `review.json` completo, con il conto: schermate, voci, risposte, no.
- Ogni no come problema nel report: schermata, voce, screenshot, cosa non va, il miglioramento. La gravità segue la scala semplice: una prima impressione rotta su un compito principale è Alta, uno sfasamento di pochi pixel è Bassa.
- La riga fissa nella barra di qualità: `revisione visiva: schermate N · voci risposte N su M · no K`.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "Gli script sono verdi, la revisione è superflua" | Gli script misurano quello che è stato scritto. Il difetto nuovo è quello che nessuno script cerca ancora. |
| "Guardo le pagine principali" | I difetti stanno nelle pagine che nessuno apre: un ruolo secondario, uno stato vuoto, una lingua lunga. |
| "Sì, con qualche riserva" | Una riserva è un no con la sua nota. |
| "La stessa schermata l'ho già vista al giro scorso" | Ogni giro guarda le immagini di quel giro. |
