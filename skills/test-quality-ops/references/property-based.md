# Property-based testing

Invece di pochi esempi scelti a mano, asseri una **regola** che deve valere su tanti input generati. Lo strumento genera i casi, inclusi quelli che non avresti pensato, e se trova un controesempio lo riduce al più piccolo. Vale soprattutto per calcoli e trasformazioni. Adattato da property-based-testing di Trail of Bits; gli esempi fast-check sono scritti da zero.

## Strumenti per linguaggio

| Linguaggio | Strumento | Nota |
| --- | --- | --- |
| Python | Hypothesis | `@given(...)`, `@settings(max_examples=...)` |
| JavaScript / TypeScript | fast-check | `fc.assert(fc.property(...))` |
| Rust | proptest o quickcheck | |
| Java | jqwik | |
| Go | testing/quick o rapid | |

Aggiungere uno strumento è una decisione di dipendenza dell'utente: proponila una volta, non imporla.

## Trovare la regola

La parte difficile non è lo strumento, è la proprietà. Le forme ricorrenti:

- **Andata e ritorno (roundtrip)**: `decode(encode(x)) == x`. La più forte e la più comune (serializzazione, parse, cifratura simmetrica).
- **Inverso**: due operazioni che si annullano.
- **Oracolo**: un'implementazione lenta ma ovviamente giusta contro quella vera.
- **Idempotenza**: `f(f(x)) == f(x)` (normalizzazione, deduplica).
- **Invariante**: qualcosa che non cambia mai (il totale di un carrello non è mai negativo, la somma delle quote fa 100).
- **Commutatività**: l'ordine non conta dove non dovrebbe.
- **Azioni ammesse per stato**: la funzione che decide quali azioni l'interfaccia mostra per un oggetto. Per ogni stato generato (e ogni ruolo), le azioni restituite sono un sottoinsieme di quelle che la macchina a stati ammette: l'oracolo è la tabella delle transizioni. È il lato codice del controllo che `app-quality-ops` fa sulla pagina resa.

## Forza della proprietà

Asseri la più forte che puoi. La scala, dal debole al forte: non va in crash < il tipo si conserva < un invariante vale < idempotenza < roundtrip o oracolo. "Non va in crash" è meglio di niente ma dice poco; un roundtrip inchioda il comportamento.

## I due modi di sbagliare

- **Tautologia**: la prova riscrive il codice che testa, quindi passa sempre e non dimostra niente (`assert add(a,b) == a+b` dove `add` è `a+b`). Critica: sembra una prova, non lo è.
- **Vacuità**: un filtro (`assume()`) scarta quasi tutti gli input generati, quindi la proprietà gira su pochissimi casi. Critica: il verde è vuoto. Controlla quanti input sopravvivono al filtro.

## Se non c'è una proprietà

Alcune funzioni non ne hanno una ovvia. Spesso la causa è che il calcolo è sepolto in un gestore web pieno di effetti collaterali: estrai prima il nucleo puro (la funzione che prende dati e torna dati, senza rete né database), e la proprietà diventa evidente. Rifattorizzare il codice di produzione è una decisione dell'utente, non tua: proponila.

## Consegna

Per ogni funzione di calcolo degna: la proprietà scelta, perché è quella giusta, il test nello strumento del progetto, e se trova un controesempio, quello ridotto al minimo. Dove una proprietà manca o è tautologica/vacua, segnalalo con la scala semplice (una tautologia in un calcolo di prezzo è Alto) e la versione corretta.
