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

`a11y_axe.py` con axe-core su ogni rotta, desktop e telefono (contrasto, nomi, ruoli, focus). A mano i punti che axe non prende tutti:

- **Contrasto** 4.5:1 (3:1 per testo grande).
- **Tastiera**: tutto raggiungibile e azionabile senza mouse, focus visibile, nessuna trappola.
- **Lettori di schermo**: nomi sui controlli, alt sulle immagini, etichette sui form.
- **Bersagli al tocco**: almeno 24x24 px e distanziati (`target-size`, WCAG 2.2). Due controlli troppo vicini sul telefono è un difetto reale.

## Layout: trabocco, testo tagliato, elementi coperti

Sulla pagina resa: barra di scorrimento orizzontale che non dovrebbe esserci, testo che esce dal contenitore, un controllo coperto da un altro e non cliccabile. Si misura confrontando le dimensioni rese col contenitore, desktop e telefono.

## Consegna

Ogni compito con riuscita/tempo/errori su entrambi i formati; violazioni WCAG bloccanti; trabocchi e tagli. Ogni problema: vista, formato, misura, miglioramento. Scala semplice, niente CVSS.
