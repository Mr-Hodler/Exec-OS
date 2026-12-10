# Resilienza (prova a romperlo)

La tenuta quando l'utente, la rete o il caso non collaborano. Copia locale, o un ambiente di prova confermato (`pentest-ops/references/scope-and-consent.md`). Script: `scripts/monkey.py`, `scripts/offline.py`.

## Monkey test (azioni a caso)

Centinaia di clic, tocchi, tasti e valori assurdi, desktop e telefono, raccogliendo gli errori di pagina. Passa solo con zero errori e zero payload eseguiti. Stesso seme, stessa esecuzione: il fallimento si replica (`monkey.py 300 21`).

- Valori assurdi in ogni campo: vuoto, spazio, `-1`, `1e309`, `NaN`, numeri enormi, HTML, 300 caratteri accentati, cifre non latine, data impossibile, `null`, percorsi, emoji.
- Segue solo i link interni, torna indietro se esce, apre i `details`. Un errore raccolto è un difetto: lo stack e il seme per rifarlo.

## Rete che cade a metà modifica

`offline.py`: modifica dal telefono mentre la rete cade. Non deve perdersi: tenuta sul device, utente avvisato, inviata al ritorno della rete; la coda locale si svuota; nessun errore. È il difetto che solo questa prova trova (una modifica persa non lascia traccia).

## Due utenti insieme (concorrenza)

Due sessioni sulla stessa risorsa. L'ultimo che scrive non cancella in silenzio il lavoro dell'altro: blocco ottimistico (409 con versione) o merge, mai perdita muta. Due PUT a cavallo in locale.

## Azioni prima del caricamento

Cliccare, inviare, navigare prima del `ready`. Niente richiesta a metà, niente doppioni, niente errore: controlli disabilitati finché non è pronto, o azione ignorata.

## Rete lenta o assente, sessione scaduta

Rete lenta: stato di caricamento e errore comprensibile, mai pagina bianca o spinner infinito. Sessione che scade mentre l'utente compila: lo deve dire e non perdere quello che ha scritto.

## Consegna

Zero errori sotto il monkey; modifica offline mai persa; nessuna scrittura persa in concorrenza; nessun errore per azione prematura; stato chiaro con rete lenta. Ogni fallimento: seme e passi per rifarlo, il miglioramento, la gravità (perdere una modifica = Critico). Questi stessi difetti, visti dal lato sicurezza, li guarda `pentest-ops`: qui contano come qualità del prodotto.
