# The export: how a page built by hand is held to the engine's rules

Read when a page cannot be built by `scripts/build_demo.py` (a look the engine and a theme file cannot reach, a component it does not have), before writing that page. First try a theme file (`--css`, below): a page built by the engine is checked whole. A page that bypasses the engine is not delivered until its export passes `--check-export`.

## The theme file first

```
python3 -B scripts/build_demo.py <data>.json <page>.html --css theme.css
```

A full CSS file, inlined after the engine's styles in the same style element, followed by the engine's guard; the content security policy does not change. It may set variables (`:root`, `html[data-theme="light"]`) and restyle the engine's classes. It is refused, and nothing is built, when it holds `@import`, `@font-face`, `@namespace` or another at-rule beyond `@media`, `@supports` and `@keyframes`; `url(` to anything but a PNG, JPEG or WebP embedded as data; `expression(`, `javascript:`, `behavior`, `-moz-binding`, `</`, `<!--`, a backslash, `!important`; the properties `content`, `clip`, `clip-path`, `mask` and `visibility`, `display: none`, an opacity at or under one half, transparent text, a font under 6 px, a move or a scale that takes something out of sight; a selector that names a class saying what is real (a status, a stamp, a basis tag, the built-today banner, the sources, a threat verdict, the switch tag, the open items); a class of the engine given a second meaning (laid out as a block where the engine lays it out inline, or the reverse); a file over 100 KB or a symbolic link. Light and dark both come from variables: set both.

## The export format

One JSON object. Every key but `export`, `mode`, `variants`, `flows` and `tabs` is optional; each key has the shape it has in a prototype's data (`references/data-schema.md`), except where said.

| Key | Holds |
|---|---|
| `export` | `product-demo/1` |
| `mode` | the mode the page plays: `prototype`, `demonstration`, `direction` or `clip` |
| `variants` | `id`, `name`, `status` of each way shown (1 to 4) |
| `flows` | each walkthrough: `id`, `title`, `counts` per variant (`user actions`, `screens`, `things typed`, whole numbers), and `not_applicable` per variant with the reason |
| `facts` | per variant id, its rows of facts as in the data |
| `sources` | the one numbered list: `n` (1, 2, 3 in order), `source`, `checked` |
| `judge`, `competitors`, `complexity`, `claims`, `threats`, `assumptions`, `glossary`, `watch`, `budget`, `repeats` | as in the data |
| `thirty` | the cards of the first tab as in the data, each with `shown`: the figure the page shows per variant, which must equal the one computed |
| `tabs` | `id`, `title`, `text`: what each tab shows, as a list of texts. Ids `brief`, `prototype`, `complexity`, `threats`, `trail`, `decision` take their default budgets; another id takes 250 words |

## What `--check-export` checks

```
python3 -B scripts/build_demo.py --check-export export.json
```

Every rule that does not need the engine's own rendering: the statuses and the closed lists; every walkthrough on every variant or declared not applicable; facts with a source in the numbered list or the word estimate; a `built today` row per variant of a comparison, a judgement frame, and no variant winning every weighed row; competitors with their sources; complexity rows with weights, scored by the checker; every claim evaluated, in every state of the switch, and the export refused when one is false; the threats complete against their preset, every variant losing a row; the open items with the switch; the cards' figures equal to the computed ones; the glossary and the watched terms; the walkthroughs named by the point in the lifecycle; the words per tab against the budgets; one point said once; no comparison in prose outside the claims; no address, secret or invisible character anywhere. It prints the same report as `--check`.

It cannot check what only the engine knows: that the walkthroughs play (the counts are the page's word), that the device keeps its state, that the stamps are on every frame. The independent pass looks at those on the page (`references/independent-pass.md`).

## The snippet

`scripts/export_snippet.js` is pasted into the page built by hand, in its own script, before the page's own code. The page then:

1. marks each tab: `<section data-export-tab="brief" data-export-title="Brief">`;
2. marks what is not prose with `data-export-skip`: the device, the sources list, each claim (exported with its assertion), and detail shown only on a click;
3. hands over its data once it has it, from inside its own scope: `productDemoExport.use(data)`, where `data` holds the keys above (without `tabs` and `export`, which the snippet adds).

`scripts/export_text.py <page> <folder>` then writes `export.json` beside the text of each tab; in a browser console, `productDemoExport()` returns the same text. The snippet adds one name to the page, reads nothing from the network, stores nothing and evaluates nothing.

## A page built by hand still follows the house

Everything the engine enforces by construction is the author's to keep: one self-contained file, the same content security policy, no network, no storage, every string from the data set as text, all code in one scope with each name declared once, one meaning per class, light and dark from variables with a switch, the stamps and statuses never hidden, the sources in one numbered list.
