# Rete di sicurezza: le righe contate

Le righe che il modo Safety net stampa a ogni fase, insieme alla barra di qualità della skill. Dicono in numeri se le regole ferme (`safety-net-rules.md`) hanno tenuto e cosa la fase ha consegnato. Un numero, una parola o un elenco, mai una stima: ciò che non è stato misurato si scrive `non fatto`, `non letti` o `manca`.

## A ogni fase

```
rete di sicurezza: fase <n>, da 0 a 3 · stato <in attesa del sì | consegnata | ferma: motivo>
bersagli delle prove: <n> · fuori dall'elenco degli host di prova: <n> (deve essere 0)
dati di prova: generati · copie di dati veri: <n> (deve essere 0)
prima della pull request: segreti <n | non eseguita: la fase si ferma> · indirizzi <n> (devono essere 0) · binari guardati <n> su <n>
difetti trovati: <n>, ognuno con i passi · valori attesi cambiati: <n> (deve essere 0) · salti senza motivo e responsabile: <n> (deve essere 0)
modifiche al comportamento dell'app: <n>, ognuna approvata prima
pull request: <n>, una per fase · unite, spinte o pubblicate senza il sì: <n> (deve essere 0)
regole da confermare: <n> · prove in attesa di una regola: <n> · valori attesi dedotti: <n> (deve essere 0)
prove nuove giudicate: mutanti <n> · uccisi <n> · sopravvissuti <elenco> · proprietà scritte <n>
README: comandi delle prove <aggiornati | non ancora, fase 0 | mancano>
```

## Dalla fase 1

```
interfacce per le macchine: <n> · provate anche senza credenziali <n> su <n>
dati e storia: utente rimosso <provato | non applicabile | manca> · annulla e ripeti <idem> · cronologia <idem> · modifiche simultanee <idem>
```

## Dalla fase 2

```
browser: motori <elenco> · telefono <sì | no> · controlli senza effetto <elenco | nessuno> · viste ricche provate su dati e stato <n> su <n>
accesso simulato: <assente dalla build di produzione | rifiutato dal server | non usato>, prova <nome> · in produzione può esistere: <sì | no> (deve essere no)
fonti esterne: simulate <n> su <n> · controllo della forma <riuscito il <data> | non fatto>
pipeline: durata <minuti> · minuti consumati <n, letti dall'esecuzione | non letti> · controllo da rendere obbligatorio <nome>
```

## Dalla fase 3

```
avvisi: solo errori · sessioni, prestazioni, log, dati personali <spenti | elenco di ciò che è acceso> · sorgente caricato: <sì | no> (deve essere no)
servizio: regione <nome> · attivo fuori dalla produzione: <sì | no> (deve essere no) · chiave nel repository: <sì | no> (deve essere no) · informativa sulla privacy <lo nomina | testo proposto | non controllata>
ripulitura: evento finto con <n> generi su 12 · rimasti dopo la ripulitura <n> (deve essere 0) · mutante sulla ripulitura <ucciso | sopravvissuto>
servizio che non risponde: l'app funziona, prova <nome | manca> · prova a secco <riuscita il <data> in <ambiente> | non fatta>
```

## Come si leggono

- **"Deve essere 0" e "deve essere no"** sono regole ferme: se non lo sono, la fase si ferma e si dice perché.
- **Le righe di una fase restano** in quelle dopo: alla fase 3 si stampano anche quelle delle fasi 1 e 2, aggiornate.
- **Un numero viene da un'esecuzione**: i mutanti dalla campagna (`mutation.md`), i minuti dall'esecuzione della pipeline, i rimasti dall'ultima riga di `scripts/safety_net_guard.py event`. Un numero senza la sua esecuzione non si scrive.
- **I dodici generi** della ripulitura sono l'elenco chiuso di `safety-net-scrub.md`.

## Consegna

Le righe comuni e quelle delle fasi fatte, stampate per intero a fine fase, sotto il messaggio al proprietario, e in fondo alla descrizione della pull request (`safety-net-deliverables.md`).
