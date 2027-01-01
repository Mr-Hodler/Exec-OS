# Formato del report

Un solo documento, qualunque modulo l'abbia prodotto. Due letture: chi decide in trenta secondi e chi corregge riga per riga. Base adattata da differential-review di Trail of Bits (vedi `THIRD-PARTY.md`).

## Struttura

1. **I tre in testa.** I tre problemi che un utente o un attaccante incontra per primi, una riga ciascuno, con gravità. Non i tre più gravi in astratto: i primi che si incontrano davvero.
2. **Sintesi per chi non è tecnico.** Mezza pagina, niente gergo: cosa può andare storto, per chi, cosa costa non sistemarlo, cosa fare per primo. Verdetto: pronto, pronto con riserva, non pronto.
   - **Righe fisse del recupero** (`standards/recovery.md`), in fondo alla sintesi, ognuna stampata dalla skill che fa quella parte e assente se nessuna skill dell'esecuzione la fa. Una riga non si sostituisce mai con una domanda ("esistono copie?"): porta la risposta del controllo.
     - Uso (app-quality-ops), accanto a usabilità e accessibilità: `cosa perde l'utente se sbaglia: <risposta per ruolo>`, dai quattro tempi del tornare indietro.
     - Codice e configurazione (security-audit-ops): `tabelle nello schema <n> · nella copia <n> · mancanti <lista>`; `ripristino provato: sì (test, ultima riuscita <data>) / no`; `ultima copia riuscita <data> · conservazione <giorni> · fuori dal fornitore sì/no`; `buco tra la finestra del fornitore e le copie: <giorni>`.
     - Sistema vivo (pentest-ops): `percorsi delle copie richiesti dal sito pubblico <n> · serviti <n>`.
   - **Righe fisse del giro di qualità**, in fondo alla sintesi, ognuna stampata dalla skill che fa quella parte e assente se nessuna skill dell'esecuzione la fa. Portano un numero o un elenco, mai una stima.
     - Uso (app-quality-ops): `rotte per ruolo: coperte N su M · scoperte <elenco, o nessuna>`; `revisione visiva: schermate N · voci risposte N su M · no K`; `da guardare: N · con risposta N`; `da decidere dal proprietario: <elenco, o niente>`; `giro <n> del <data>: Critico <n> · Alto <n> · Medio <n> · Basso <n> · rispetto al giro precedente: <differenze>`; `chiuso: sì (giri <a> e <b> completi, nessun Alto, nessun Critico) / no (<motivo>)`.
     - Prove (test-quality-ops): `mutanti visivi: <n> · uccisi <n> · sopravvissuti <elenco> · non applicati <n>`; `rotte toccate dalle e2e: N su M · ruoli senza prove <elenco>`.
3. **Problemi, dal peggiore.** Uno per blocco (sotto il formato).
4. **Copertura e limiti.** Cosa è stato scansionato e cosa no, con quali strumenti e versioni, cosa non è stato verificato e perché. Zero file scansionati è un fallimento dichiarato, non un silenzio. Di ogni strumento la versione letta in quella esecuzione e cosa lo strumento non vede; mai una versione, una data o un prezzo scritti a memoria. Ogni controllo non eseguito (un ruolo senza sessione, uno stato non producibile, un controllo senza il suo blocco di configurazione) è elencato qui.
5. **Considerati e scartati.** I candidati che non hanno passato la verifica, con il motivo. Dà fiducia nel resto e evita di ridiscuterli.
6. **Appendici.** Tabelle, output grezzi, SARIF, comandi esatti per rifare.

## Formato di un problema

Ogni problema porta, sempre:

- **Titolo** in una riga: cosa, dove.
- **Gravità**: CVSS v4.0 con vettore per i problemi di sicurezza (`cvss.md`), o la scala semplice per usabilità e qualità. Confidenza separata dalla gravità.
- **Posizione**: file e riga, o endpoint e metodo, o la vista. Per una dipendenza: pacchetto e versione esatta.
- **Prova riproducibile**: il comando, la richiesta o il test che lo mostra, e cosa ci si aspetta di vedere. Per i segreti, oscurati. La prova deve girare su copia locale, mai in produzione.
- **Flusso dei dati**: da dove entra l'input controllabile, dove arriva, dove manca la difesa.
- **Correzione proposta**: concreta, con il codice dove serve.
- **La prova che la copre**: il test che fallisce se reintroduci il difetto. Se non c'è, è un gancio per `test-quality-ops`. Questo campo non è opzionale: una correzione senza una prova che la blocca torna.

## Regole

- Mai inventare passi di attacco o cifre di danno che non hai dimostrato.
- Un segreto non si stampa mai col valore, nemmeno in appendice.
- I link stanno dentro le parole, niente URL nudi. Niente trattini lunghi.
- Un numero (quante viste, quante dipendenze) va messo solo se l'hai misurato; altrimenti descrivilo a parole.
- `chiuso: sì` si scrive solo con due giri completi consecutivi (passata automatica, revisione visiva di ogni schermata, ogni ruolo coperto) senza difetti Alti né Critici. Un giro parziale si riporta come parziale e non conta.
- Una riga "da guardare" o "da decidere" non sparisce tra un giro e l'altro: o porta la sua risposta, o resta elencata. Una divergenza che sta nel design system si elenca, non si corregge.

## Formati di uscita

- Il report leggibile come documento (il formato nativo del posto dove vive: una pagina, un doc, un PDF).
- I dati macchina come SARIF dove gli strumenti lo producono, più `security-findings.json` (schema in `engineering-stack-report-bridge.md`), così si possono ricaricare, diffare tra due audit e far leggere a engineering-stack-report.

## Destinazioni, stesso contenuto

Lo stesso report serve usi diversi (dettaglio in `engineering-stack-report-bridge.md`): il **report autonomo** quando la skill gira da sola; una **sezione pronta** da incastonare nel dossier di engineering-stack-report; il **file `security-findings.json`** per le macchine; e il **pacchetto di prova** salvato come evidenza di compliance (`evidence-and-retention.md`). Di base, un audit completo fa le quattro skill confluire in un report solo; una skill da sola consegna il suo. app-quality-ops in particolare gira spesso da sola, per product, marketing, support e customer success.

**La prova si salva sempre.** Ogni run, anche uno parziale, scrive il suo pacchetto immutabile e datato in `audit_evidence` (`evidence-and-retention.md`): report, `security-findings.json`, output grezzi, copertura, manifest con gli hash. È la prova che l'audit è stato fatto, non un passo opzionale.

**Le dashboard non le fa questa skill.** Il report qui è un documento e dei dati. La vista interattiva, i grafici e il cruscotto della postura di sicurezza e qualità li costruisce `engineering-stack-report` (Live view) leggendo `security-findings.json`, così il visuale sta in un posto solo e queste skill restano concentrate sull'analisi. Se vuoi vedere l'andamento tra due audit, è engineering-stack-report a disegnarlo, dai pacchetti di prova in `audit_evidence`.
