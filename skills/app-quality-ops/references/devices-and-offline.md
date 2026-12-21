# Device, browser, online e offline

L'app su schermi, browser e reti diverse da quella dello sviluppatore. Qui si rompe quello che "da me funziona".

## Matrice device e viewport

Prova su una matrice piccola ma vera, con Playwright:

- **Telefono** (390x844), **tablet** (768x1024), **desktop** (1440x900), e uno schermo stretto (360) e uno largo (1920).
- Orientamento verticale e orizzontale sul telefono.
- Controlla: trabocco orizzontale, testo tagliato, bersagli troppo piccoli o vicini, menu che non si apre, modali più grandi dello schermo, tastiera del telefono che copre il campo attivo.
- **Densità sopra la piega sul telefono**: quanti pixel di intestazione e controlli vengono prima del primo elemento del contenuto principale, per rotta, contro la soglia del suo tipo di pagina (`layout.py fold`, soglie in `layout.fold_px`). Un'intestazione impilata che spinge il contenuto sotto la piega è un difetto misurato, non un'impressione.
- **Reflow**: a 320 px CSS, l'equivalente del 400 percento di zoom, nessuno scorrimento orizzontale (`layout.py reflow`). Le viewport sono quelle di `viewports` nel config. Dettaglio in `visual-checks.md`.

## Browser

Almeno Chromium e WebKit (Playwright li ha entrambi): un'app che gira solo su Chrome è un difetto. Segna le funzioni che si comportano diversamente o si rompono su WebKit (Safari, iOS).

## Online, offline, rete lenta

- **Offline da fermo**: apri l'app senza rete. Deve dire che manca la rete, non una pagina bianca o uno spinner infinito.
- **Offline a metà azione** (`resilience.md` e `scripts/offline.py`): la modifica non si perde, è tenuta sul device, l'utente è avvisato, e parte da sola quando la rete torna.
- **Rete lenta**: con throttling, stati di caricamento chiari, niente blocchi; le azioni non si duplicano se l'utente ritocca per l'attesa.
- **Rete che torna**: la coda locale si svuota, niente doppioni, niente conflitti silenziosi.

## PWA e installazione (se c'è)

Se il prodotto è una PWA: si installa, funziona offline come promette, il service worker non serve una versione vecchia dopo un aggiornamento (il caso classico: utente bloccato su una build vecchia).

## Consegna

Per ogni combinazione rotta: device o browser o condizione di rete, la vista, cosa succede, il miglioramento. La prova con Playwright è ripetibile (stesso viewport, stesso seme). Scala semplice: dati persi offline = Critico; rotto solo su un browser diffuso = Alto.
