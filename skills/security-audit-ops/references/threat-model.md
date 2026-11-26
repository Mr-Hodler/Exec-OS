# Threat model

Prima di cacciare i bug, capire cosa c'è da proteggere, da chi, e per dove entra. Copre la stessa esigenza del threat-model di Claude Security, così non serve quel plugin. In sola lettura: legge codice, configurazione, architettura.

## I quattro elementi

1. **Asset**: cosa vale la pena proteggere. Dati degli utenti, segreti, soldi e pagamenti, integrità dei dati, disponibilità del servizio, reputazione. Elencali, con dove vivono.
2. **Attaccanti**: chi, con quale capacità. Anonimo da internet, utente autenticato con ruolo basso, utente di un'altra organizzazione, insider, una dipendenza compromessa, un modello dirottato con prompt injection. Per ognuno, cosa controlla.
3. **Punti di ingresso (entry points)**: da dove entra l'input non fidato. Endpoint HTTP, form, upload di file, webhook, parametri URL, header, contenuto che un modello legge, un pacchetto di terzi, una variabile d'ambiente, un workflow CI che legge testo esterno. Da `attack-surface.md`.
4. **Confini di fiducia (trust boundary)**: dove il dato passa da non fidato a fidato, e chi dovrebbe validarlo lì. Il perimetro, il proxy di accesso, il confine tra un servizio e l'altro, il confine tra il browser e il server.

## Scenari

Combina attaccante, ingresso e asset in scenari concreti: "un utente con ruolo basso cambia un id nell'URL e legge i dati di un'altra organizzazione" (porta a `pentest-ops` authz-idor), "una dipendenza con una falla nota raggiungibile esegue codice" (porta a dependencies), "un token non firmato passa il proxy di accesso" (perimeter). Ogni scenario diventa una cosa da verificare, non un'ipotesi da dare per buona.

## Framework di appoggio

STRIDE come lista per non dimenticare categorie: Spoofing (identità), Tampering (integrità), Repudiation (tracce), Information disclosure (fuga), Denial of service (disponibilità), Elevation of privilege (scalata). Non è una gabbia: è un promemoria.

## Consegna

Una tabella: asset, attaccante, ingresso, confine dove si valida, scenario, e verso quale modulo va la verifica. Questo orienta tutto l'audit: i moduli non cercano a caso, cercano gli scenari del threat model. Nel report finisce come contesto, e i tre problemi in testa sono gli scenari del threat model che si sono avverati.
