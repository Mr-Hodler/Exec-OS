# AI app: OWASP LLM Top 10

Per i prodotti che usano un modello (chatbot, agente, RAG, feature "chiedi all'AI"). In sola lettura sul codice e sulla configurazione. Guarda come il prodotto usa il modello, non il modello in sé. Scritto da zero sul riferimento OWASP LLM Top 10; dove il prodotto è anche un'app web, i moduli code, dependencies e pentest-ops valgono comunque.

## I punti che contano di più per un prodotto

1. **Prompt injection (LLM01)**: input dell'utente, o contenuto che il modello legge (una pagina web, un documento caricato, una email, una issue), può cambiare le istruzioni del modello. Cerca dove il prompt di sistema e l'input non fidato si concatenano senza separazione, e cosa il modello può fare dopo (vedi strumenti, sotto). L'equivalente dei workflow con IA in `infra-config.md`, ma dentro il prodotto.
2. **Permessi degli strumenti (LLM06, agency eccessiva)**: se il modello può chiamare strumenti (leggere file, fare richieste, scrivere nel database), quali? Un modello dirottato con injection fa quello che i suoi strumenti permettono. Lista gli strumenti e il loro raggio: uno strumento che esegue shell, fa richieste a URL arbitrari o scrive senza conferma è il rischio vero. Un allowlist di strumenti riduce la superficie ma non la elimina (anche `echo` esfiltra via subshell).
3. **Fuga di dati (LLM02, LLM06)**: il modello ha in contesto dati di altri utenti, segreti, il prompt di sistema stesso? Un'injection può farglieli sputare. Verifica l'isolamento tra utenti e che i segreti non finiscano nel contesto.
4. **Catena di fornitura del modello (LLM03, LLM05)**: da dove vengono il modello e i suoi pesi, le librerie (langchain, llamaindex) con le loro falle note (vanno nel modulo dependencies), i dati di addestramento se il prodotto addestra.
5. **Output non validato (LLM05)**: l'output del modello finisce in `eval`, in una query SQL, in `innerHTML`, in un comando? Trattalo come input non fidato: se il modello scrive `<img onerror=...>` e tu lo metti nella pagina, è XSS.
6. **Consumo e costo (LLM10, denial of wallet)**: c'è un limite di richieste e di token per utente? Senza, un abuso svuota il budget.

## Flusso

- Trova dove il prodotto chiama il modello (le librerie dal modulo dependencies, le stringhe di prompt nel codice).
- Mappa: cosa entra nel contesto (input utente, contenuto esterno, dati, segreti), cosa il modello può fare (strumenti), dove finisce l'output.
- Per ogni punto sopra, un candidato con file e riga e il flusso dei dati.

## Consegna

Candidati con il flusso (cosa entra, cosa il modello può fare, dove esce), poi la verifica e il report comune. Per la classificazione del rischio AI a livello normativo (EU AI Act) raccogli i fatti, non dare il verdetto: rimanda a `infra-config.md` e a un legale dove serve.
