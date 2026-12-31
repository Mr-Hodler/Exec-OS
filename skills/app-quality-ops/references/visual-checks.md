# Controlli visivi misurati

Quello che un occhio vede in un secondo e che un giro automatico su trabocco, console ed errori di rete non vede: un modulo sopra un titolo, un sottotitolo illeggibile su una foto, un'intestazione che occupa mezzo schermo. Qui sono misure sulla pagina resa, non impressioni. Tre script del kit (`scripts-guide.md`), tutti in sola lettura, su ogni vista che il config chiede: viewport, ruolo, rotta, fixture di stato, e dove serve tema e lingua.

Una riga `FAIL` è un candidato che passa dalla verifica (`finding-verification.md`); una riga `look` è un caso da guardare, che non sparisce: riceve la sua risposta nella revisione visiva (`visual-review.md`).

Le regole di mestiere che si misurano con clic e tasti (azioni pericolose, moduli, finestre e focus, movimento, numeri in tabella) hanno i loro script e il loro reference: `craft-checks.md`.

## Sovrapposizioni, controlli non cliccabili, testo tagliato (`overlap.py`)

Per ogni testo e ogni controllo visibile lo script porta l'elemento al centro dello schermo e chiede alla pagina, nei punti del testo, quale elemento sta sopra (`document.elementFromPoint`). È più preciso del solo confronto dei riquadri: due riquadri possono intersecarsi senza che niente sia coperto.

- **Coperto**: un testo sotto un altro elemento che lì dipinge qualcosa (uno sfondo, un'immagine, un controllo, altro testo). Un elemento trasparente sopra un testo non lo copre.
- **Non cliccabile**: un controllo il cui centro risponde a un altro elemento. Il clic finisce altrove, anche se a occhio il controllo si vede.
- **Tagliato**: un testo che esce da un riquadro con trabocco nascosto. Un testo accorciato con i puntini è un difetto solo se non ha un `title` né un modo di espanderlo.

Eccezioni, dichiarate in `overlap` nel config e mai nel codice: `allow_cover` (un menu aperto, un overlay voluto; le finestre di dialogo sono già ammesse), `ignore`, `ellipsis_ok`, `clip_ok` (un carosello). Il testo sopra l'immagine di un hero non è un'eccezione da dichiarare: l'immagine sta sotto, non sopra. Un'eccezione senza motivo scritto nel report è un difetto nascosto.

Gira in ogni lingua del config: una stringa più lunga è il modo più comune di coprire o tagliare qualcosa.

## Contrasto del testo su immagini e gradienti (`contrast_on_image.py`)

Il motore di accessibilità non giudica il testo sopra un'immagine di sfondo né il testo coperto: lo archivia come dubbio (`external-tools.md`). Questo script misura proprio quei casi.

1. Trova i testi che, scendendo nella pila sotto la loro prima riga, incontrano un'immagine, un video, un canvas o un gradiente prima di un colore pieno opaco.
2. Nasconde il testo, fotografa il suo riquadro e legge i pixel.
3. Confronta il colore del testo con quello che c'è davvero sotto: il **pixel peggiore** (il più chiaro sotto un testo chiaro, il più scuro sotto un testo scuro) e la **luminanza media**.

Fallisce quando la media è sotto la soglia, o quando i pixel sotto soglia sono almeno `worst_share` del riquadro. Pochi pixel isolati sotto soglia sono una riga `look`. Le soglie sono quelle WCAG (4,5 a 1; 3 a 1 per il testo grande) e si leggono da `contrast` nel config. Si ripete per ogni tema e ogni lingua elencati: il testo va a capo in punti diversi della foto, e un tema scuro cambia il colore del testo ma non la foto.

Gli esiti `incomplete` del motore di accessibilità non si buttano: `a11y_axe.py` li stampa come `look` e li conta. Quelli sul contrasto si chiudono con questa misura.

## Layout (`layout.py`)

Quattro controlli, lanciabili anche uno per volta.

- **`fold`, densità sopra la piega.** Alle larghezze da telefono misura quanti pixel di intestazione e controlli vengono prima del primo elemento del contenuto principale (il titolo, la prima scheda). La soglia è per tipo di pagina (`layout.fold_px`, `page_types`). Una pagina senza contenuto principale riconoscibile esce come `FAIL` non misurato, non come passata.
- **`reflow`.** A una larghezza stretta, 320 px CSS, cioè quello che una finestra da 1280 px mostra al 400 percento di zoom: nessuno scorrimento orizzontale, niente tagliato di lato. Una tabella di dati o una mappa con il suo scorrimento sono ammesse (`layout.reflow_ok`).
- **`focus`.** Preme Tab attraverso la pagina. A ogni fermata l'elemento deve cambiare aspetto rispetto a prima (contorno, bordo, ombra, sfondo) e non deve finire sotto una barra fissa o appiccicata. Tutto nascosto è un `FAIL`; in parte nascosto è un `look`. Se Tab non avanza, è una trappola.
- **`images`.** Immagini che non si sono caricate (dimensione naturale zero, o richiesta fallita, sfondi compresi). Immagini di sfondo che portano significato (`layout.meaningful_bg`) senza `role="img"` e un nome. Uno sfondo grande senza testo e senza nome, non dichiarato, è un `look`: decorativo, o significato senza alternativa?

## Come si leggono i numeri

Ogni riga porta la misura: i punti coperti su quelli provati, i pixel del testo e del riquadro, i due rapporti di contrasto, i pixel sopra la piega. Il numero va nel report così com'è, con la vista (viewport, ruolo, rotta, fixture, tema, lingua).

## Gravità, scala semplice

| Caso | Gravità |
|---|---|
| Un controllo non cliccabile su un compito principale; un titolo o un'azione coperti | Critico o Alto, secondo quanto blocca |
| Testo illeggibile su una foto; focus nascosto o invisibile; scorrimento orizzontale a 320 px | Alto |
| Testo tagliato senza modo di leggerlo; intestazione oltre soglia sul telefono; immagine rotta | Medio, Alto se è l'unica via a un dato |
| Uno sfondo decorativo da dichiarare | Basso |

## Consegna

Per ogni difetto: la vista, la riga dello script con la misura, lo screenshot, il miglioramento concreto. Le righe `look` chiuse una per una. Le eccezioni dichiarate nel config, elencate con il loro motivo.
