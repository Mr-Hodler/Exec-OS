# Performance

Quanto è veloce e leggera l'app per l'utente, non solo per il server. Misurata col browser vero, non a sensazione.

## Cosa misurare

- **Caricamento**: tempo alla prima vista utile e all'interattività. Con Playwright si leggono i tempi di navigazione e i Core Web Vitals (LCP tempo del contenuto principale, CLS spostamenti del layout, INP risposta all'interazione).
- **Peso**: dimensione del bundle JavaScript e delle risorse scaricate alla prima pagina; immagini non ottimizzate o troppo grandi; font che bloccano il render.
- **Reattività**: task JavaScript lunghi che bloccano l'interazione; una lista lunga che non è virtualizzata e inchioda lo scorrimento.
- **Memoria**: la pagina cresce in memoria se la usi a lungo (perdita di memoria), soprattutto in un'app che resta aperta.
- **Chiamate dalla UI**: la stessa schermata che fa decine di richieste (il problema N+1 lato interfaccia); dati richiesti e non usati; nessuna cache dove servirebbe.

## Come

- Con throttling di CPU e rete (Playwright li simula) per vedere l'esperienza su un device medio, non sul portatile dello sviluppatore.
- Confronta desktop e telefono: spesso il telefono è dove la performance crolla.
- Misura su una pagina fredda (prima visita) e calda (seconda): la cache aiuta, ma la prima impressione conta.

## Soglie di riferimento

Core Web Vitals "buoni": LCP sotto 2,5 s, CLS sotto 0,1, INP sotto 200 ms. Sono riferimenti, non legge: la gravità dipende da quanto l'utente la sente.

## Consegna

Per ogni problema: la misura (il numero, il device, la condizione di rete), la causa dove si vede (un bundle grosso, un'immagine da 4 MB, una lista non virtualizzata, N chiamate uguali), il miglioramento concreto. Scala semplice: una prima vista oltre i secondi su telefono = Alto.
