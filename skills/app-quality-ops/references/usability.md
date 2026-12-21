# Usabilità e accessibilità

Se una persona vera riesce a fare quello che deve, bene, su desktop e telefono. Clic e tocchi veri (Playwright), dati finti. Parte automatica in `scripts/a11y_axe.py`.

## Compiti per tipo di utente

Per ogni tipo di utente (admin, utente base, ospite, e i ruoli del prodotto), i due o tre compiti reali: trovare, creare, modificare, esportare, pagare. Per ciascuno, desktop e telefono, misura:

- **Riuscita**: completato sì o no.
- **Tempo**: passi e secondi.
- **Errori**: strade sbagliate, clic a vuoto, ritorni indietro.

Un compito con troppi passi o che fallisce è un problema (scala semplice: blocca il compito = Critico), con accanto il miglioramento.

## Le 10 euristiche di Nielsen

Ogni schermata contro le dieci: stato del sistema visibile, linguaggio del mondo reale, controllo e libertà (annulla, torna indietro), coerenza, prevenzione degli errori, riconoscere invece di ricordare, flessibilità e scorciatoie, design essenziale, errori chiari che dicono come rimediare, aiuto. Ogni violazione: dove, quale euristica, il miglioramento.

## Accessibilità WCAG 2.2 AA

`a11y_axe.py` con axe-core su ogni rotta, desktop e telefono (contrasto, nomi, ruoli, focus). Il motore non giudica il testo sopra un'immagine di sfondo né il testo coperto: li archivia come dubbi. Lo script li stampa come `look` e li conta; non si scartano mai, ognuno riceve una risposta (`external-tools.md`). I punti che il motore non prende tutti:

- **Contrasto** 4.5:1 (3:1 per testo grande). Sul testo sopra immagini e gradienti lo misura `contrast_on_image.py`, sui pixel, per tema e lingua (`visual-checks.md`).
- **Tastiera**: tutto raggiungibile e azionabile senza mouse, focus visibile, nessuna trappola. `layout.py focus` percorre la pagina con Tab: ogni fermata cambia aspetto e non finisce sotto una barra fissa.
- **Zoom e reflow**: a 320 px CSS (il 400 percento) nessuno scorrimento orizzontale: `layout.py reflow`.
- **Lettori di schermo**: nomi sui controlli, alt sulle immagini, etichette sui form.
- **Bersagli al tocco**: almeno 24x24 px e distanziati (`target-size`, WCAG 2.2). Due controlli troppo vicini sul telefono è un difetto reale.

## Layout: trabocco, testo tagliato, elementi coperti

Sulla pagina resa: barra di scorrimento orizzontale che non dovrebbe esserci, testo che esce dal contenitore, un controllo coperto da un altro e non cliccabile. Non si cerca a occhio: lo misura `overlap.py` (testo coperto, controllo il cui centro risponde a un altro elemento, testo tagliato o accorciato senza modo di leggerlo) su ogni vista, ruolo, fixture e lingua, e `layout.py` per piega, reflow e immagini. Come si leggono le misure e le eccezioni: `visual-checks.md`. Poi ogni schermata si guarda lo stesso (`visual-review.md`).

## Consegna

Ogni compito con riuscita/tempo/errori su entrambi i formati; violazioni WCAG bloccanti; trabocchi e tagli. Ogni problema: vista, formato, misura, miglioramento. Scala semplice, niente CVSS.
