# Punteggio: CVSS v4.0

Per i problemi di sicurezza si usa **CVSS v4.0**, non la 3.1. Per usabilità, accessibilità e qualità delle prove non si usa CVSS: scala semplice Critico, Alto, Medio, Basso, perché CVSS misura l'impatto di sicurezza, non la fatica di un utente. Adattato da cvss-scoring di Trail of Bits (vedi `THIRD-PARTY.md`).

## Prima: è davvero una vulnerabilità?

Se non c'è un attaccante e un danno di sicurezza, niente CVSS. Un difetto di robustezza, un valore di default scomodo o un problema di usabilità prendono la scala semplice. Non forzare un vettore CVSS su qualcosa che non è una vulnerabilità.

## Metodo, in ordine

1. **Se l'input è in termini v3.1**, dichiara la traduzione: la 3.1 e la 4.0 non sono intercambiabili, e alcune metriche cambiano significato.
2. **Estrai gli otto fatti**: chi attacca, da dove, cosa serve per riuscire, se serve un'interazione della vittima, cosa si rompe (confidenzialità, integrità, disponibilità) sul sistema vulnerabile e su quelli a valle.
3. **Assegna le 11 metriche base, in quest'ordine**: Attack Vector, Attack Complexity, Attack Requirements, Privileges Required, User Interaction; poi l'impatto sul sistema vulnerabile (VC, VI, VA); poi l'impatto sui sistemi successivi (SC, SI, SA). Le metriche Threat, Environmental e Supplemental si aggiungono solo con prova, non di default.
4. **Se una metrica di sfruttabilità è incerta**, chiedi all'utente. Se è incerto un impatto, segnalo `[ASSUNTO]` e vai avanti.
5. **Tara su due o tre esempi noti** (Log4Shell, Heartbleed) per non derivare.
6. **Output**: una tabella con la giustificazione metrica per metrica, la stringa del vettore, e il link al calcolatore FIRST con il vettore dopo il `#`. Non calcolare il numero a mano: la 4.0 usa una tabella di lookup, quindi il punteggio lo dà il calcolatore.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "Accessibile dalla rete quindi AV:N" | AV è da dove parte l'attacco, non se c'è una rete di mezzo. |
| "AC:H perché ci sono prerequisiti" | I prerequisiti stanno in Attack Requirements (AT), non in Complexity. |
| "Nel dubbio, caso peggiore" | La 4.0 chiede un caso peggiore *ragionevole*, non il massimo teorico. |
| "È grave quindi tutti gli impatti sono High" | Ogni impatto si valuta da solo, con la sua evidenza. |

## Scala semplice (non sicurezza)

Per usabilità, accessibilità, break-it e qualità delle prove:

- **Critico**: blocca il compito o perde i dati dell'utente.
- **Alto**: fa fallire molti utenti o nasconde una funzione chiave.
- **Medio**: rallenta o confonde, aggirabile.
- **Basso**: fastidio estetico.

La gravità si giudica sulla conseguenza per l'utente, non su quanto è vistoso il difetto.
