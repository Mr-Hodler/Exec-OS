# Review di una PR, di un diff e in CI

Rivedere una modifica prima che entri, come cancello, e girare come controllo di CI. Copre la ci-review di Claude Security e si incastra con security-guidance (che rivede il codice appena scritto e al commit) senza duplicarla: security-guidance è il riflesso automatico mentre scrivi, questo è la revisione mirata di una PR o di un diff, con la stessa profondità dell'audit.

## Quando

- Una PR o un diff da rivedere prima del merge.
- Il confronto tra due versioni (cosa è cambiato dal punto di vista sicurezza).
- Un controllo in CI che fa da cancello su una soglia (nessun problema alto nuovo).

## Il metodo

1. **Prendi il diff**, non tutto il repo: `git diff` tra la base e la PR. Per non toccare l'albero di lavoro usa `git worktree` o `git show`, mai `git checkout` che sposta i file su cui lavori.
2. **Concentrati sul nuovo e sul cambiato**, ma guarda il contesto cross-file: una modifica a un controllo di autorizzazione, a una query, a un gestore di input, a un workflow CI pesa più di un refactor. Il diff da solo non basta per IDOR o auth-bypass, che vivono tra più file (è la cosa che il livello 3 di security-guidance fa, e che qui si fa comunque leggendo i file toccati e i loro chiamanti).
3. **Applica i moduli pertinenti** al cambiato: SAST sul codice nuovo, dependencies se il lockfile cambia, secrets sul diff (un segreto aggiunto), infra se cambia un workflow o la configurazione.
4. **Verifica** (`finding-verification.md`) e **scala** (`cvss.md`).
5. **Verdetto da cancello**: approva, approva con riserva, blocca. Blocca su un problema alto nuovo, su un segreto aggiunto, su una action non fissata introdotta, su un controllo di sicurezza rimosso (soprattutto se il commit dice "fix", "security", "CVE"), su una tabella nuova di dati che l'utente non può rifare lasciata fuori dalla copia (sotto).

## Modifiche che rompono la copia

Una PR che aggiunge una tabella, una colonna o un archivio di dati **senza aggiornare l'export e il test del ripristino** si segnala (`standards/recovery.md`, sezione 5). È così che nasce il difetto più caro: una migrazione aggiunge la tabella delle versioni e nessuno tocca l'export, così un ripristino le perderebbe tutte senza che nessuno se ne accorga.

- **Il controllo**: il diff tocca le migrazioni o lo schema (`CREATE TABLE`, `ADD COLUMN`, un modello nuovo dell'ORM, un binding di storage nuovo) e non tocca né l'export (endpoint, script di dump, job di copia) né il test del ripristino. Allora è un problema su quella PR, con file e riga della migrazione e il nome dell'export che non l'ha seguita.
- **La gravità** segue quello che un ripristino perderebbe: una tabella di cache che si ricostruisce da sola è Bassa; versioni, storico, documenti o segnalazioni degli utenti sono Alta e bloccano.
- **La prova che la copre**: il test del ripristino che confronta tutte le tabelle dello schema (non una lista fissa), così la prossima tabella dimenticata lo fa fallire. Il confronto completo tra schema e copia sta in `infra-config.md`, "Recupero".

## Credenziali del CI

I token che il CI tiene nei suoi segreti seguono il minimo privilegio, e quello che fa la copia più di tutti (`standards/recovery.md`, sezione 5):

- **Il token del job di copia** ha solo la lettura sul database e la scrittura sulla sola destinazione della copia. Niente scrittura sul database, niente permessi sull'account intero.
- **Ogni token nei segreti del CI** ha l'ambito minimo per il job che lo usa: si leggono gli ambiti dichiarati dove il fornitore li espone (in sola lettura) e il workflow che li usa, e si confrontano con quello che il job fa davvero. Un token più largo del suo job è un problema.
- **Il CI non può scrivere in produzione**: nessun token nei segreti permette di modificare i dati di produzione, salvo il job di deploy dichiarato, con un token suo, i soli permessi del deploy e nessun accesso agli altri job. Un workflow avviabile da una PR esterna che vede questi segreti è un problema a sé (lega con i vettori di `infra-config.md`).
- Il CI ha solo la chiave pubblica per cifrare le copie, mai quella che decifra: `secrets.md`, "Cifratura delle copie e chiavi".

## Come controllo di CI (opzionale)

Si può incastonare in un workflow come gancio in sola lettura: gira sul diff della PR, scrive un commento con i problemi, e fallisce la pipeline solo sopra la soglia concordata. Il workflow che lo ospita deve avere permessi minimi e non eseguire input della PR (lega con i vettori di `infra-config.md`): una CI di sicurezza mal fatta è essa stessa una superficie.

## Consegna

Il verdetto (approva, con riserva, blocca) e i problemi nuovi nel formato comune, con file e riga nel diff, la correzione e la prova che la copre. Per il confronto tra versioni: cosa è peggiorato, cosa è migliorato, cosa è nuovo.
