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
5. **Verdetto da cancello**: approva, approva con riserva, blocca. Blocca su un problema alto nuovo, su un segreto aggiunto, su una action non fissata introdotta, su un controllo di sicurezza rimosso (soprattutto se il commit dice "fix", "security", "CVE").

## Come controllo di CI (opzionale)

Si può incastonare in un workflow come gancio in sola lettura: gira sul diff della PR, scrive un commento con i problemi, e fallisce la pipeline solo sopra la soglia concordata. Il workflow che lo ospita deve avere permessi minimi e non eseguire input della PR (lega con i vettori di `infra-config.md`): una CI di sicurezza mal fatta è essa stessa una superficie.

## Consegna

Il verdetto (approva, con riserva, blocca) e i problemi nuovi nel formato comune, con file e riga nel diff, la correzione e la prova che la copre. Per il confronto tra versioni: cosa è peggiorato, cosa è migliorato, cosa è nuovo.
