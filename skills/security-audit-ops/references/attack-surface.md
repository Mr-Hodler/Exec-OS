# Attack surface

La mappa di tutto ciò che un attaccante può toccare. Alimenta il threat model e dice ai moduli dove guardare. In sola lettura, da codice e configurazione. Copre l'attack-surface-analysis di Claude Security.

## Cosa mappare

- **Endpoint e rotte**: ogni endpoint HTTP, metodo, parametro; le rotte del frontend; le API pubbliche e interne. Dalle definizioni di rotta, dai file OpenAPI/GraphQL, dal router.
- **Ingressi di dati**: form, upload, webhook in ingresso, parametri URL, header letti, messaggi da code, contenuto che un modello legge.
- **Superficie autenticata e non**: cosa è raggiungibile senza login, cosa dietro un ruolo. Ogni endpoint classificato: pubblico, autenticato, admin.
- **Superficie di terzi**: pacchetti, servizi esterni chiamati, CDN, webhook in uscita, chiavi verso API esterne.
- **Superficie di configurazione e infra**: porte aperte, bucket, sottodomini e anteprime, variabili d'ambiente che cambiano comportamento, workflow CI che eseguono su input esterno.
- **Superficie dell'agente/AI**: dove un modello riceve input non fidato e quali strumenti può usare (lega con `ai-app.md`).

## Come

Dal codice (grep dei router, dei decoratori di rotta, dei gestori), dai manifesti (OpenAPI, `wrangler.toml`, workflow), dalla configurazione letta via connettori in sola lettura. Niente scansione attiva di porte in produzione: quello, se serve, lo fa `pentest-ops` dal perimetro con consenso.

## Dove porta

Ogni elemento della superficie è un punto di ingresso per il threat model e un bersaglio per un modulo: gli endpoint vanno a `pentest-ops` (authz, injection, limiti), i pacchetti a `dependencies`, i segreti e le variabili a `secrets` e `infra-config`, la superficie AI a `ai-app`. Un endpoint non raggiungibile riduce la gravità di un bug che lo tocca (brocard 3).

## Consegna

Un inventario: elemento, tipo, autenticazione richiesta, da dove si raggiunge, verso quale modulo va. La dimensione della superficie è essa stessa un risultato: meno superficie, meno rischio. Segnala la superficie inutile (un endpoint di debug esposto, una API vecchia ancora viva) come riduzione da fare.
