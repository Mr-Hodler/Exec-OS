# Asserzioni semantiche oltre i pixel

Una prova e2e visiva che confronta uno screenshot con una baseline risponde a una domanda sola: "è cambiato qualcosa rispetto a ieri?". Non risponde a "è giusto?". Se la baseline è stata approvata con il titolo coperto, **il confronto di pixel approva il titolo coperto per sempre**, e con una tolleranza lascia passare anche le rotture piccole. Per questo le prove visive falliscono su **fatti dell'interfaccia**, non solo su differenze di pixel.

## Cosa è un'asserzione semantica

Un'affermazione sulla pagina resa che è vera o falsa da sola, senza un'immagine di ieri con cui confrontarla:

| Difetto | Asserzione che lo prende | Un diff di pixel lo prende? |
|---|---|---|
| Un elemento copre un titolo o un controllo | Nei punti del testo, l'elemento in cima è il testo stesso; al centro di un controllo risponde il controllo | Solo se la baseline era giusta e la differenza supera la tolleranza |
| Testo illeggibile su una foto | Il contrasto del colore del testo contro i pixel sotto di lui è sopra soglia | No: è uguale alla baseline, che era già illeggibile |
| Un font o un colore fuori posto | Lo stile calcolato appartiene ai token del progetto, e ogni regola di contesto vale | Un cambio di font sì, ma senza dire quale regola è violata |
| Due stati indistinguibili | La differenza di colore tra i due stati è sopra soglia, anche con i deficit della visione simulati; lo stato non è affidato al solo colore | No |
| Un'azione sullo stato sbagliato | Per ogni stato dell'oggetto, i pulsanti presenti sono quelli ammessi (uno snapshot dell'albero di accessibilità lo fissa) | Sì, se quello stato è nella baseline; di solito non c'è |
| Testo tagliato, scorrimento orizzontale | Il testo sta nel suo riquadro; la pagina non è più larga del viewport | A volte |
| Focus nascosto o invisibile | A ogni fermata di Tab l'elemento cambia aspetto e non è sotto una barra fissa | No: la baseline non ha il focus |

Sono gli stessi controlli del kit col browser di `app-quality-ops` (`app-quality-ops/references/visual-checks.md` e i reference accanto), usati come asserzioni.

## Due modi di averle nella suite

1. **Gli script del kit come passo delle prove.** Girano sulle stesse rotte e gli stessi ruoli delle e2e, escono con un fallimento, e la CI li tratta come una prova qualunque. È il modo più rapido: nessun codice da scrivere, solo il config.
2. **La stessa asserzione dentro le prove del progetto.** Dove una pagina ha un punto delicato, la prova lo afferma nel suo linguaggio: l'elemento in cima al centro del titolo è il titolo; il pulsante ha il font del token; lo snapshot dell'albero di accessibilità di una scheda in stato "archiviato" non contiene il pulsante di pubblicazione. Vive accanto alla prova di quella pagina e fallisce con il suo nome.

La regola per scegliere: un'asserzione generale (niente è coperto, in nessuna pagina) sta nel kit; un'asserzione su una promessa di quella pagina sta nella sua prova.

## Cosa resta al confronto di pixel

Non si butta: trova la regressione che nessuno aveva pensato di affermare. Ma con tre regole.

- **La baseline si rigenera solo nello stesso ambiente della CI.** Stesso sistema, stesso browser, stessi font. Il rendering cambia tra sistemi, e lo strumento stesso nomina le baseline per browser e piattaforma: una baseline fatta sul portatile di qualcuno produce differenze che non sono difetti, e spinge ad alzare la tolleranza.
- **Una baseline si approva guardandola.** Chi la rigenera guarda l'immagine nuova contro la checklist della revisione visiva (`app-quality-ops/references/visual-review.md`), non accetta il file perché "così passa".
- **La tolleranza non è una manopola per far tornare il verde.** Alzarla per far passare una prova è indebolire una prova: la regola 4 di questa skill vale anche qui.

## Come si giudica una suite visiva

Quattro domande, ognuna con la sua prova:

1. **Le prove visive hanno asserzioni semantiche, o solo screenshot?** Si legge il codice delle prove. Solo screenshot è una debolezza, di gravità Alta se copre le pagine principali.
2. **Un difetto iniettato le fa fallire?** È la mutation visiva (`visual-mutation.md`): ogni mutante sopravvissuto nomina l'asserzione che manca.
3. **Dove sono state generate le baseline?** Si legge dove e quando sono state rigenerate (la storia del repository, la configurazione della CI). Baseline generate fuori dalla CI: debolezza Media, con la correzione.
4. **Quante rotte e quanti ruoli toccano?** È la copertura delle rotte (`coverage.md`): un'asserzione perfetta su tre pagine di cento protegge tre pagine.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "Abbiamo le baseline visive, siamo coperti" | Coperti contro il cambiamento, non contro l'errore già approvato. |
| "Alziamo la tolleranza, è instabile" | L'instabilità viene quasi sempre dall'ambiente o da una pagina che non è ferma. Si corregge quello. |
| "Rigenero le baseline in locale e le carico" | Un altro ambiente: differenze false per tutti gli altri. |
| "Lo screenshot basta, l'asserzione è un doppione" | Lo screenshot dice che è uguale a ieri. L'asserzione dice che è giusto. |

## Consegna

Per ogni prova visiva debole: la prova, cosa afferma oggi, il difetto che lascerebbe passare (con il mutante che lo dimostra), l'asserzione semantica che la chiude scritta nello strumento del progetto, la gravità. Per le baseline: dove sono state generate e la regola mancante.
