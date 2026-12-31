# Rete di sicurezza: la pipeline e gli avvisi in produzione

Due cose del modo Safety net: la pipeline, che entra nella pull request della fase 2 e non è una fase a sé, e la fase 3, gli avvisi sugli errori in produzione. Valgono le regole ferme (`safety-net-rules.md`). Gli strumenti sono quelli che il progetto usa già, o quelli che il proprietario nomina: nessuno è richiesto, e di ognuno si legge la documentazione al momento dell'esecuzione.

## La pipeline, nella pull request della fase 2

- **È quella del code host**, nel suo formato. Una pipeline già presente si estende, non se ne affianca una seconda.
- **Su ogni pull request**: le prove veloci sul codice e le prove nel browser su un solo motore. **Gli altri motori e il telefono** solo sulle pull request verso il ramo principale, per contenere il costo.
- **Il rosso blocca l'unione.** L'obbligo lo accende il proprietario nel code host: la skill scrive quale controllo rendere obbligatorio e dove, non cambia impostazioni.
- **Durata e minuti.** Al proprietario si dicono la durata e i minuti consumati, per i due casi (ogni pull request, verso il ramo principale). Si leggono dall'esecuzione della pipeline stessa, mai stimati. Far girare la pipeline spinge un ramo e consuma minuti: serve il sì del proprietario; senza, `non letti`.
- **Il bersaglio si controlla per primo**: il primo passo è il controllo della regola 1 (`safety_net_guard.py target`, copiato nel repository del prodotto). Se rifiuta, la suite non parte.
- **Stesse versioni che in locale**: il lockfile del progetto, strumenti a versione fissata.
- **I segreti** di produzione alle prove non servono, e non si danno. Una pipeline avviata da una modifica esterna non vede segreti. Permessi e credenziali li controlla `security-audit-ops` (`security-audit-ops/references/ci-pr-review.md`).
- **Quello che la pipeline conserva** (log, screenshot, tracce) segue la regola 3.
- **Le campagne lunghe** (mutation) e il controllo della forma delle fonti esterne non stanno su ogni pull request: a orario, o a mano.
- **Si prova che blocca**, col sì del proprietario: su un ramo che non si unisce mai si rompe apposta una regola e si guarda la pipeline diventare rossa. Senza il sì: `non fatta`.

## Fase 3: avvisi sugli errori in produzione, solo errori

**Solo osservazione.** Niente in questa fase cambia cosa l'app risponde, a chi, in quanto tempo. Il codice che cattura un errore non lo inghiotte: lo segnala e lo lascia andare come prima. Le decisioni si scrivono nel piano della fase e si approvano prima del codice: aggiungere il servizio è una modifica all'app (regola 5).

| Decisione | Contenuto |
|---|---|
| **Cosa si cattura** | Solo errori, lato client e lato server: il tipo, la traccia, la rotta senza parametri. |
| **Cosa resta spento** | Registrazione delle sessioni, tracciamento delle prestazioni, invio dei log, invio di dati personali: spenti in modo esplicito, non lasciati al default. |
| **Quando è attivo** | Solo in produzione. Altrove il servizio non parte. |
| **La chiave** | Da una variabile d'ambiente, mai nel repository. La crea il proprietario: la skill scrive il codice che la legge per nome, non la crea e non la stampa. |
| **Dove stanno i dati** | Nella regione che il proprietario nomina. Si scrive anche per quanto restano. |
| **Cosa si toglie** | La ripulitura prima dell'invio, con le sue prove: `safety-net-scrub.md`. |
| **Il sorgente** | Niente mappe del sorgente e niente codice caricati sul servizio. Si collegano solo la versione e il commit. |
| **Il rumore** | Gli errori che vengono dalle estensioni del browser e dai bot si filtrano. |
| **Gli avvisi** | Solo per un errore nuovo, uno che è tornato, un picco. Sul canale e alla persona che il proprietario nomina. |
| **La politica di sicurezza dei contenuti** | Si apre solo per l'unico indirizzo che serve al servizio. Nient'altro si allarga. |
| **Se il servizio non risponde** | L'app funziona normalmente; una prova lo dimostra (`safety-net-scrub.md`). |
| **L'informativa sulla privacy** | Sotto. |
| **La riga del runbook** | Chi guarda, dove, cosa fa per primo, a chi passa. |

**L'informativa sulla privacy.** Si controlla se nomina il servizio. Se manca, si propone il testo e lo si passa a Founder-OS `product-legal`. Se il servizio è un responsabile del trattamento, e cosa l'informativa deve dire, lo legge alla fonte `compliance-ops` (`compliance-ops/references/record-of-processing.md`, `compliance-ops/references/processor-agreement-checklist.md`): mai a memoria.

**Un servizio nuovo** è una domanda al proprietario, col costo scritto come "da leggere sulla pagina del fornitore": mai una cifra a memoria.

## Scorciatoie da rifiutare

| Scorciatoia | Perché è sbagliata |
|---|---|
| "Accendo anche le sessioni registrate, serve a capire" | Portano dati personali in un altro sistema. Solo errori. |
| "Carico le mappe del sorgente, la traccia si legge meglio" | Il codice è riservato. Bastano versione e commit. |
| "Aggiungo un nuovo tentativo, già che ci sono" | Cambia il comportamento. Questa fase osserva. |

## Consegna

Con la fase 2: il file della pipeline, il controllo da rendere obbligatorio, durata e minuti letti, la prova del rosso. Fase 3: le decisioni approvate, il codice che segnala, le prove della ripulitura e del servizio che non risponde, l'esito della prova a secco, il testo proposto per l'informativa, la riga del runbook. Poi la descrizione della pull request (`safety-net-deliverables.md`), le righe contate e lo stop.
