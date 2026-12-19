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

## Ho sbagliato, voglio tornare indietro

Il compito dei quattro tempi (`business-rules.md`, "Tornare indietro"; `standards/recovery.md`, sezione 6), per ogni ruolo, con clic veri su desktop e telefono:

- **Subito**: si fa una modifica sbagliata e si annulla dall'interfaccia. Il contenuto torna identico a prima, campo per campo.
- **Dopo aver ricaricato**: stessa modifica, poi ricarica della pagina (e una seconda volta chiudendo la scheda). Si cerca l'annulla o la cronologia delle versioni. Un annulla che vive solo nella memoria della pagina sparisce qui: è il difetto che questa prova trova.
- **Il giorno dopo**: nuovo contesto del browser e nuovo login, la sessione di ieri non c'è più. Se il prodotto lega le versioni al tempo (scadenze, pulizie notturne), sulla copia di prova si datano a ieri le versioni nei dati finti o si sposta l'orologio del server locale; mai si aspetta un giorno vero, e se il tempo non si può simulare si dice in copertura e limiti.
- **Dopo che un collega ha salvato sopra**: due sessioni con due utenti (come in "Due utenti insieme"); il secondo salva sopra la modifica del primo, poi il primo cerca la sua versione e la riprende. Il lavoro del collega non deve sparire: il ritorno crea una versione nuova.

Su ogni ritorno riuscito, gli stessi tre controlli: si annulla a sua volta, non cambia proprietario, responsabile né gli altri campi di sistema (confronto prima e dopo), e un ruolo senza permesso di scrittura non lo può fare. Ogni ruolo per cui un tempo fallisce porta la risposta a `cosa perde l'utente se sbaglia` nel report.

## Il ripristino, provato sulla copia di prova

Dove la skill gira su una copia di prova, la prova del ripristino di `standards/recovery.md` (sezione 2) si fa qui, perché qui si può eseguire codice:

1. Si prende la copia completa come la fa il prodotto (la funzione di esportazione dell'app, o lo script di copia del repository).
2. Si crea un **database vuoto, nuovo e solo locale**, con lo schema di oggi (le migrazioni applicate da zero). Mai il database della copia di prova in uso, mai uno remoto.
3. Si carica la copia e si confronta il **numero di righe tabella per tabella** con il database di partenza.
4. Si stampa: `tabelle <n> · righe uguali <n> · diverse o mancanti <lista>`. Una tabella che non torna (o che la copia non porta proprio) è un difetto, con cosa perderebbe un ripristino vero ("tutte le versioni di tutti i documenti").

Se la copia non si può produrre o caricare sulla copia di prova, lo si dice in copertura e limiti, con il motivo: non è un "pulito".

## Consegna

Zero errori sotto il monkey; modifica offline mai persa; nessuna scrittura persa in concorrenza; nessun errore per azione prematura; stato chiaro con rete lenta; i quattro tempi del tornare indietro provati per ogni ruolo; il ripristino provato con i conteggi dove si gira su una copia di prova. Ogni fallimento: seme e passi per rifarlo, il miglioramento, la gravità (perdere una modifica = Critico). Questi stessi difetti, visti dal lato sicurezza, li guarda `pentest-ops`: qui contano come qualità del prodotto.
