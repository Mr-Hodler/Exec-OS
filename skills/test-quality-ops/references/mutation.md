# Mutation testing

Reintroduci un difetto nel codice (un mutante) e guarda se una prova fallisce. Se nessuna fallisce, il mutante è sopravvissuto: le prove toccano quel codice ma non si accorgerebbero quando si rompe. Adattato da mutation-testing di Trail of Bits; i comandi per gli strumenti reali sono scritti da zero.

## Strumenti per linguaggio

| Linguaggio | Strumento | Comando base |
| --- | --- | --- |
| JavaScript / TypeScript | Stryker | `npx @stryker-mutator/core@<versione> run` (il pacchetto che dà il comando `stryker`) |
| Python | mutmut o cosmic-ray | `mutmut run` poi `mutmut results` |
| Rust | cargo-mutants | `cargo mutants` |
| Java / Kotlin | PIT | via plugin Maven/Gradle: `mvn org.pitest:pitest-maven:<versione>:mutationCoverage` |
| Go | gremlins | `gremlins unleash` |

Se lo strumento non c'è, dillo e non installarlo di tua iniziativa; proponi il comando all'utente, con la versione fissata (`pip install mutmut==<versione>`, `cargo install cargo-mutants --version <versione> --locked`). `<versione>` si prende dalla pagina dei rilasci dello strumento: la versione si sceglie e si scrive una volta per progetto, si controlla sugli avvisi di sicurezza dello strumento stesso, e la stessa versione si usa a ogni esecuzione. A `npx` la versione si dà sempre esplicita (`npx <strumento>@<versione>`). Se lo strumento è già tra le dipendenze di sviluppo del progetto, vale la versione del suo lockfile.

## Preparare la campagna

1. **Restringi il bersaglio al codice sorgente**, non ai test né al generato: i pattern di mutazione vanno solo su `src/`, altrimenti sprechi tempo mutando le prove stesse.
2. **Cronometra la suite** una volta. Il costo peggiore della campagna = numero di mutanti per tempo della suite.
3. **Decidi dal costo**: sotto un'ora, lancia; tra una e sedici ore, chiedi all'utente; sopra, ottimizza (restringi i file ai più critici, solo le mutazioni ad alto valore, due fasi).
4. **Timeout** per mutante: di solito il doppio del tempo base, così un mutante che manda la prova in loop infinito non blocca tutto.

## Analizzare i sopravvissuti

Per ogni mutante sopravvissuto:
1. **Leggi il sorgente** nel punto mutato: cosa è cambiato.
2. **Equivalente o reale?** Un mutante è equivalente se il cambiamento non altera davvero il comportamento osservabile. Cinque controlli prima di dichiararlo tale: i tipi lo permettono, il punto è raggiungibile, il valore è usato, il confronto semantico cambia qualcosa, e soprattutto **prova a scrivere una prova che distingua** il mutante dall'originale. Se riesci, non era equivalente. L'equivalenza si prova, non si assume.
3. **Se è reale**: quale prova avrebbe dovuto prenderlo e perché non l'ha fatto (manca un'asserzione, il caso non è coperto, l'asserzione è troppo debole). La correzione è rafforzare quella prova, mai cancellare l'asserzione.
4. **Gravità** sulla scala semplice, sul ruolo del codice: un mutante sopravvissuto in un controllo di autorizzazione, in un calcolo di prezzo o nello stato = Critico; in un log = Basso.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "Tasso di uccisione sopra l'80 percento, suite buona" | Il 20 che sopravvive può essere tutto il codice che conta. Guarda quali, non quanti. |
| "Probabilmente è un equivalente" | L'equivalenza si prova con una prova che distingue. Senza, è un buco. |
| "Cambiare `>` in `>=` è sempre equivalente" | Solo se il confine non è mai raggiunto. Spesso lo è. |
| "La suite in pratica lo prende" | Se il mutante è sopravvissuto, non lo prende. "In pratica" non esiste. |
| "Classifico senza leggere il sorgente" | Senza leggere il punto mutato non puoi dire se è reale. |

## Consegna

Per ogni sopravvissuto reale: id del mutante, file e riga, cosa è cambiato, quale prova mancava, la prova che lo ucciderebbe, gravità. Dichiara i denominatori (mutanti totali, uccisi, sopravvissuti, equivalenti provati) e il tempo. Un report onesto separa i sopravvissuti reali dagli equivalenti provati, e non nasconde quanti non ha avuto tempo di analizzare.
