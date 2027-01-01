# Criterio di chiusura

Quando si può dire che il lavoro di qualità su un'app è finito. Senza una regola, un giro si chiude quando chi lo fa è stanco, o quando il verde automatico dà l'impressione che basti. La regola è una, ed è verificabile.

## La regola

> Il lavoro è **chiuso** quando **due giri completi consecutivi** non trovano nessun difetto **Alto** o **Critico**.

Un giro solo pulito non basta: può essere pulito perché ha guardato meno. Due di fila, completi, dicono che anche le correzioni del primo non hanno rotto altro.

## Cos'è un giro completo

Tre cose, tutte e tre:

1. **Passata automatica completa**: ogni script del kit che il config rende eseguibile è stato lanciato su ogni vista (`scripts-guide.md`), controlli di mestiere compresi (`craft-checks.md`). Uno script non lanciato, o uscito come non eseguito, rende la passata parziale.
2. **Revisione visiva completa**: ogni schermata, ogni voce con il suo esito (`visual-review.md`, `visual_review.py check`).
3. **Ogni ruolo coperto**: la riga `rotte per ruolo: coperte N su M` con N uguale a M (`coverage-and-states.md`). Un giro con un ruolo mancante non è completo.

Un giro parziale si registra lo stesso, come parziale: è una prova di quello che è stato fatto, e non conta per la chiusura.

## Ogni giro lascia il suo rapporto

Datato, mai sovrascritto, nel pacchetto di prova (`evidence-and-retention.md`). Porta sempre:

- il **conteggio per gravità**: Critico, Alto, Medio, Basso;
- il **confronto col giro precedente**: quanti in più e in meno per gravità, quali problemi sono stati chiusi, quali sono nuovi, quali sono tornati;
- cosa è stato coperto e cosa no (passata automatica, revisione visiva, ruoli);
- l'ambiente in cui è girato.

Un problema che torna dopo essere stato chiuso si segna come tornato, non come nuovo: dice che manca la prova che lo blocca (`report-format.md`, "La prova che la copre"), ed è un gancio per `test-quality-ops`.

## Lo script

```
KIT_CONFIG=kit.config.json python3 round_close.py add --date <AAAA-MM-GG> --automatic complete --review complete \
    --coverage 14/14 --findings security-findings.json --env "<sistema, browser>"
KIT_CONFIG=kit.config.json python3 round_close.py
```

`add` scrive il record del giro in `rounds.dir`, uno per file, numerati. Il conteggio viene dal file dei problemi (`engineering-stack-report-bridge.md`: la gravità di ogni problema aperto) o dai quattro numeri dati a mano. Senza argomenti stampa ogni giro con la differenza dal precedente e il verdetto, ed esce con successo solo se il lavoro è chiuso:

```
closed: yes (rounds 2 and 3 complete, no High and no Critical in either)
closed: no (round 3 is not complete (automatic complete, visual review partial, routes 12 of 14))
```

Lo script non decide la gravità e non conta i problemi al posto di chi fa il giro: verifica la regola sui numeri registrati. Un record non si modifica dopo: un giro nuovo è un file nuovo.

## Righe fisse nella barra di qualità

```
rotte per ruolo: coperte N su M · scoperte <elenco, o nessuna>
revisione visiva: schermate N · voci risposte N su M · no K
da guardare: N · con risposta N
da decidere dal proprietario: <elenco, o niente>
giro <n> del <data>: Critico <n> · Alto <n> · Medio <n> · Basso <n> · rispetto al giro <n-1>: <differenze>
chiuso: sì (giri <a> e <b> completi, nessun Alto, nessun Critico) | no (<motivo>)
```

"Da guardare" sono le righe `look` degli script e gli esiti incerti del motore di accessibilità: ognuna ha una risposta, nessuna sparisce. "Da decidere" sono le divergenze che stanno nel design system o tra due fonti (`design-system-conformance.md`): la skill le elenca, non le corregge.

## Baseline visive

Il confronto di screenshot contro una baseline trova le regressioni di una pagina rispetto a se stessa. Due regole perché non menta:

- **Una baseline si rigenera solo nello stesso ambiente della CI.** Lo stesso sistema, lo stesso browser, gli stessi font. Il rendering cambia tra sistemi, e una baseline fatta su un'altra macchina produce differenze che non sono difetti, o nasconde quelle che lo sono. Lo strumento stesso nomina le baseline per browser e piattaforma, per questo motivo.
- **Rigenerare una baseline è una decisione, non un rimedio.** Una prova rossa non si fa tornare verde rigenerando: prima si guarda la differenza. Una baseline sbagliata, una volta approvata, approva lo stesso difetto per sempre (`test-quality-ops`, asserzioni oltre i pixel).

Il record di ogni giro porta l'ambiente; `round_close.py` avvisa quando due giri consecutivi sono girati in ambienti diversi.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "Un giro pulito, chiudiamo" | Uno solo non distingue "pulito" da "guardato meno". Ne servono due, completi. |
| "Il ruolo che manca lo facciamo dopo" | Senza quel ruolo il giro non è completo e non conta. |
| "È Alto, ma lo declassiamo per chiudere" | La gravità segue la scala (`cvss.md`), non la scadenza. Un declassamento porta il suo motivo nel report. |
| "Gli stessi difetti Medi da tre giri" | Non impediscono la chiusura, ma il confronto li mostra fermi: vanno decisi, non trascinati. |

## Consegna

Il record del giro, il rapporto datato con il conteggio e il confronto, e la riga `chiuso: sì/no` con il motivo. Il disegno dell'andamento tra i giri lo fa `engineering-stack-report`, dai pacchetti datati.
