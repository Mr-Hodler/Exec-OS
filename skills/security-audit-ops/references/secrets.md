# Secrets

Segreti in tutta la storia git, non solo nei file di oggi. Un segreto rimosso in un commit recente resta nella storia e resta valido finché non lo si ruota. Base: `gitleaks`, più lo script `supply_chain.sh` dell'utente.

## Comandi

```
git fetch --unshallow 2>/dev/null   # un clone parziale nasconde quasi tutta la storia
gitleaks git . --no-banner --redact   # tutta la storia, tutti i commit
gitleaks dir . --no-banner --redact   # anche l'albero di lavoro, non solo i commit
```

- `--redact`: non stampa mai il valore del segreto, solo dove sta. Obbligatorio.
- **Clone parziale**: se il repo è stato clonato con `--depth`, `gitleaks` vede solo i commit scaricati. Fai `git fetch --unshallow` prima, o dichiara nel report che la storia era troncata e il risultato è parziale.
- Tutti i rami e i tag: `gitleaks` di default guarda il ramo corrente. Per coprire tutto, `git log --all` deve essere raggiungibile; con `--unshallow` lo è.

## Identificativo pubblico contro segreto vero

Non tutto quello che "sembra una chiave" lo è. Un ID di progetto pubblico, una chiave pubblica, un identificativo di cliente non sono segreti. La regola:

- Un valore **pubblico per progetto** (publishable key, project id, chiave pubblica) che `gitleaks` segnala: aggiungi la sua impronta a `.gitleaksignore`, **non** cancellare il controllo. Così resta documentato perché quel match è innocuo, e il controllo continua a prendere i veri.
- Un valore **segreto** (token, password, chiave privata, stringa di connessione con credenziali): è un problema. Va ruotato, non solo rimosso dalla storia, perché potrebbe essere già stato copiato.

## Cifratura delle copie e chiavi

Le copie dei dati (dump, export, artifact di backup) portano tutto quello che il sistema protegge: valgono quanto la chiave che le apre. Controlli in sola lettura sul codice che cifra e sul job che copia, secondo `standards/recovery.md` (sezione 3). Richiamati da `infra-config.md` ("Recupero") e da `code-sast.md` ("Crypto debole").

| Controllo | Passa quando | Problema quando |
|---|---|---|
| Algoritmo | cifratura autenticata: AES-GCM o ChaCha20-Poly1305, da una libreria nota | modalità non autenticata (CBC o CTR senza MAC), schema fatto in casa, nonce fisso o riusato, copia in chiaro |
| Chiave privata | la chiave che decifra non sta con la copia, non presso il fornitore principale, non nel CI; si sa dove sta e chi la tiene | la chiave nello stesso bucket o account della copia, in un segreto del CI, nel repository (anche nella storia: è il controllo `gitleaks` qui sopra) |
| Il CI | ha solo la chiave pubblica, o una chiave che sa solo cifrare | il CI può anche decifrare: chi prende il CI prende tutte le copie |
| Allineamento post-quantistico | l'incapsulamento della chiave segue le indicazioni attuali: ML-KEM-1024 dove il runtime lo supporta; dove non ancora (alcuni runtime LTS), un ibrido o P-384, scritto come **limite datato**: la data di oggi, il runtime e la sua versione, la data in cui ricontrollare | curve o lunghezze più deboli senza motivo; un limite del runtime non dichiarato o senza data |

Come si legge: il codice che cifra (chiamate alla libreria crittografica, il nome dell'algoritmo, come nasce il nonce), il workflow che copia (quali segreti usa e per cosa), la configurazione dello storage di destinazione. Il valore di una chiave non si stampa mai: si cita per tipo, file e riga, come ogni segreto. I permessi del token che fa la copia stanno in `ci-pr-review.md`, "Credenziali del CI".

## Nel report

- Il segreto si cita per **tipo, file e riga**, mai col valore (è già oscurato da `--redact`).
- La correzione non è "rimuovilo dal commit": è **ruotalo** (invalidalo e creane uno nuovo), poi rimuovilo dalla storia, poi metti un controllo che impedisca il prossimo (un hook pre-commit o il secret scanning del code host).
- La prova che la copre: il controllo pre-commit o CI che fa fallire il prossimo tentativo.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "L'ho tolto dall'ultimo commit, a posto" | Resta in tutta la storia precedente e resta valido. Ruotalo. |
| "È un clone shallow, nessun segreto" | Shallow nasconde la storia. Non è pulito, è cieco. |
| "Sembra una chiave, è un problema" | Potrebbe essere un id pubblico. Distingui prima di allarmare. |
| "Lo cancello e basta" | Un segreto committato va considerato già compromesso: ruotarlo è l'unica difesa. |
