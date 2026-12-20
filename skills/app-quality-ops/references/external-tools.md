# Strumenti esterni: cosa vedono e cosa no

Il kit usa strumenti di altri e ne nomina alcuni. Uno strumento verde copre solo quello che lo strumento guarda: sapere cosa **non** vede è la metà che conta, perché i difetti passano di lì.

## Tre regole

1. **Mai una versione, una data o un prezzo scritti qui o nella skill.** Invecchiano il giorno dopo. Si leggono al momento dell'esecuzione dalla pagina dello strumento o dal suo registro, e nel report si scrivono con la data in cui sono stati letti. La versione usata si sceglie una volta per progetto e si scrive nel progetto (`scripts-guide.md`).
2. **Uno strumento che manda le schermate a un servizio esterno ha bisogno del via del proprietario.** Uno screenshot dell'app è un dato dell'app: può contenere nomi, numeri, schermate non ancora pubbliche. Vale per i servizi di revisione visiva in rete, per i convertitori e per qualunque strumento che carichi immagini o pagine fuori dalla macchina (`standards/safe-operation.md`, niente esce verso terzi). Senza quel via lo strumento non si usa, e lo si scrive nella copertura.
3. **Uno strumento non si installa di propria iniziativa.** Se manca lo si dice, e si propone il comando con la versione fissata.

## Cosa non vede ognuno

| Strumento | Cosa prende | Cosa non vede | Come si chiude il buco |
|---|---|---|---|
| Motore di accessibilità automatico (axe-core, e gli strumenti che lo usano sotto) | Nomi, ruoli, etichette, contrasto su sfondi pieni, dimensione dei bersagli | **Non valuta il testo sopra un'immagine di sfondo né il testo coperto da altri elementi**; i casi dubbi li archivia come `incomplete`, e una prova che legge solo le violazioni li perde | `a11y_axe.py` stampa gli `incomplete` come `look`; `contrast_on_image.py` e `overlap.py` misurano quei casi (`visual-checks.md`) |
| Audit di pagina che usa lo stesso motore (prestazioni, accessibilità, SEO in un voto) | Budget di prestazioni, i controlli del motore | Gli stessi limiti sul contrasto; poche pagine per costo; un voto alto non è una pagina accessibile | Si usa per le prestazioni; l'accessibilità si legge dal motore e dai controlli sopra |
| Confronto di screenshot contro una baseline | Le regressioni di pixel di una pagina rispetto a se stessa | **Approva per sempre una baseline già sbagliata**; il rendering cambia con sistema e browser | Baseline solo nell'ambiente della CI (`closing-criterion.md`); asserzioni semantiche accanto ai pixel (`test-quality-ops`) |
| Snapshot dell'albero di accessibilità (ruoli e nomi) | Quali controlli esistono in una vista, e come si chiamano | Colori, posizioni, sovrapposizioni | Per fissare i pulsanti per stato (`coverage-and-states.md`); il resto lo misurano gli script visivi |
| Simulazione dei deficit della visione dei colori nel browser | Come appaiono i colori a chi non li distingue | Solo sul motore che la offre; è una simulazione, non una persona | `state_pairs.py`, con la regola che lo stato non sia affidato al solo colore |
| Controllo statico dei token nel sorgente | Valori scritti a mano invece dei token | **Un token valido usato nel posto sbagliato**; lo stile che arriva alla pagina resa | `computed_tokens.py` con le regole di contesto (`design-system-conformance.md`) |
| Controllo dei file dei messaggi | Chiavi mancanti, sintassi dei messaggi | Se il testo ci sta nell'interfaccia | Il giro visivo in ogni lingua (`texts-and-languages.md`) |
| Lettore di schermo guidato da una prova | Quello che viene letto davvero in un flusso | Gira solo sul sistema che ha quel lettore | Facoltativo, sui flussi critici; non sostituisce la passata a mano |

## Quello che nessuno strumento pronto fa

Sono i controlli scritti in questo kit, perché sul mercato non c'è una regola automatica che li copra:

- la sovrapposizione di testi e controlli;
- il contrasto del testo sopra una fotografia, sui pixel;
- l'uso di un token nel contesto giusto;
- il confronto tra due fonti di design system, e tra l'app e i suoi disegni;
- la coerenza tra lo stato di un oggetto e le azioni mostrate;
- la chiusura a giri, con due giri puliti.

Prima di aggiungere uno strumento per uno di questi punti, si guarda se lo script del kit lo copre già: un doppione dà due liste da riconciliare e nessuna copertura in più.

## Prima di proporre uno strumento nuovo

Quattro domande, con la risposta letta al momento e datata:

1. **È mantenuto?** La data dell'ultimo rilascio, letta dal suo registro. Uno strumento fermo da tempo non si propone.
2. **Cosa copre che il progetto non copre già?** Si guarda prima cosa fanno le prove esistenti. Uno strumento che ripete un controllo già presente non serve.
3. **Dove vanno i dati?** Locale, o un servizio in rete. Se in rete: regola 2.
4. **Cosa costa e con quale licenza?** Letto dalla pagina dello strumento, con la data. Non si riporta un prezzo ricordato.

La proposta al proprietario porta le quattro risposte, la fonte di ognuna e la data di lettura. La decisione di aggiungere una dipendenza o un servizio è sua.

## Nel report

Nella sezione "Copertura e limiti" (`report-format.md`): ogni strumento usato con la versione letta in quella esecuzione, cosa non vede, e con quale controllo è stato chiuso quel buco, o che è rimasto aperto. Un limite taciuto è un verde che non vale.
