# Guida al kit (app-quality-ops)

Le prove col browser per esercitare l'app, guidate da `kit.config.json` (da `scripts/kit.config.example.json`). Agnostiche: si adattano col config, non col codice. Sono il kit dell'utente, già validato su un progetto reale.

## Preparare

```
cp scripts/kit.config.example.json kit.config.json      # poi compilarlo
pip install playwright && playwright install chromium
npm i axe-core                                           # per a11y_axe.py
```

`CHROME=/percorso/chrome` usa il Chrome di sistema.

## Le prove di questa skill

| Script | Cosa fa | Modo |
| --- | --- | --- |
| `monkey.py [azioni] [seme]` | Centinaia di azioni a caso su desktop e telefono, raccoglie gli errori di pagina | Resilience |
| `offline.py` | Rete che cade durante una modifica sul telefono: la modifica non deve perdersi | Resilience, Devices & offline |
| `a11y_axe.py` | Accessibilità WCAG 2.2 AA su ogni rotta, desktop e telefono | Accessibility |

Oltre a questi, i modi Usability, Onboarding, Features & formats, Devices, Business rules e Performance si guidano con Playwright direttamente (navigazione, clic, tocchi, misure dei tempi e dei Core Web Vitals, viewport diversi), seguendo i rispettivi reference. Il config dà URL, rotte, ruoli e tipi di utente che servono a tutti.

## Lanciare

```
KIT_CONFIG=kit.config.json python3 monkey.py 300 21
KIT_CONFIG=kit.config.json python3 offline.py
KIT_CONFIG=kit.config.json python3 a11y_axe.py
```

## Config

`kit.config.json`: `app_url`, `api_url`, `ready_js`, `routes` (le viste), `roles` (le intestazioni per ruolo e tipo di utente), il blocco `offline` (la modifica da fare e come controllarla). Le prove che scrivono girano solo su copia locale o di prova. Un `FAIL` è un candidato: passa dalla verifica prima di entrare nel report, e porta con sé il seme per rifarlo.

Nota: `pentest-ops` usa lo stesso formato di config e alcune delle stesse prove per il lato sicurezza. Qui l'ottica è l'uso del prodotto, là l'attacco: stesso kit, due letture.
