# Data schema: the JSON that `build_demo.py` reads

Read when writing or checking `product-demo-<slug>.json`. Every object is read against a closed key list: an unknown key is refused, and nothing is written.

## Keys shared by both modes

- `mode`: `demonstration` or `direction`.
- `product`: `name`, and `line`, one line of positioning.
- `generated`: the day the data was written, `YYYY-MM-DD`.
- `audience`: `investor`, `customer`, `partner`, `press`, `internal`.
- `lang`, optional: language code of the page, `en` by default.
- `labels`, optional: a fixed word of the page mapped to its translation. The words are `LABEL_KEYS` in the script.
- `theme`, optional: `mode` (`dark`, `light`, `auto`), `neutral` (`graphite`, `warm`, `ink`), `accent`, `accent_ink` (`#rrggbb`), `font`, `mono`, `radius` (0 to 20), `name`.

## Closed lists

- **Tone** of a state, log line, note or outcome: `ok`, `warn`, `stop`, `info`, `dim`.
- **Verdict**, and **result** of a hop or a toast: `ok`, `warn`, `stop`, `info`.
- **Basis** of a figure with no source: `estimate`, `simulated`.
- **Matrix cell**: `full`, `partial`, `none`, `unknown`.
- **Frame**: `phone`, `desktop`, `panel`. **Block tone**: `accent`, `dim`.
- **Status**, wherever something is shown that is not yet real, with the house chip for when a deck restates it (`standards/deck-kit.md`):

| Status | Means | Chip in a deck |
|---|---|---|
| `live` | real users rely on it | none: a fact with a `confirmed` ledger row |
| `built` | the code runs, outside production | `EARLY VERSION` |
| `in test` | exercised on a test copy or by first testers | `IN ALPHA`, `IN THE PREVIEW` |
| `simulated` | played from data, nothing computes it | `PROTOTYPE` |
| `designed` | specified or drawn, not built | `PLANNED` |
| `planned` | intended, not designed yet | `PLANNED`, `COMING` |

For `engineering-report`: `live` and `built` are done, `in test` partial, the others missing.

## Figures and sources

A **figure** is `value`, `text`, and either `source` with `checked` (`YYYY-MM` or `YYYY-MM-DD`) or `basis`. The same pair, or `basis`, may sit on `how`, `why`, a decision's `key` and any page of a deck; `compared`, `built_today` and a `patterns` page require it. A source is words: who published it, its title. Prose holding a percentage, a multiple or an amount is refused when its block has neither.

## Wireframe blocks

A wireframe is `frame` and `blocks` (1 to 16). A block shows text where it has some, grey bars where it has none. Each has a `type` and may carry `id` (to be patched or tapped), `tone`, `hidden`.

- `bar`: `title`, `back`, `action`.
- `title`: `text`, `sub`.
- `text`: `text`, or `lines` (1 to 6).
- `list`: `rows` (1 to 8), each `title`, `sub`, `amount`, `avatar`, `tone`.
- `card`: `title`, `text`, `blocks` (one level).
- `button`: `label`, `kind` (`primary`, `ghost`).
- `chips`, `tabs`: `items` (2 to 6) or a `count` of blank ones, `active`.
- `input`: `label`, `value`, `placeholder`.
- `toggle`: `label`, `on`.
- `figure`: `value`, `label`.
- `chart`: `values` (2 to 24 numbers), `kind` (`bars`, `line`), `label`.
- `toast`: `text`, `result`.
- `modal`: `title`, `text`, `actions` (1 or 2).

## Demonstration

- `main`: `label` of the first tab, `entities_label` of the side list.
- `verdicts`: a label for each verdict a decision uses.
- `entities`, optional, up to 12: `id`, `label`, `sub`.
- `readouts`, optional, up to 2: `id`, `label`. The figures beside the clock.
- `stage`: one of the three kinds below.
- `scenarios`: 1 to 12.
- `built_today`, required for `investor`, `customer`, `partner`: `text`, `items` (`label`, `status`, `note`), `never`, `source`, `checked`.
- `how`, optional: `claim`, `text`, `diagram` (`nodes`, `links`), `steps` (up to 6: `title`, `text`).
- `why`, optional: `claim`, `text`, `left` and `right` (`title`, `items`), `measure` (`label`, and two figures: `today`, `with`).
- `compared`, optional: `claim`, `text`, `capabilities` (2 to 8), `rows`, `note`, `source`, `checked`. A row is `label`, `examples`, `cells` (one per capability), and `us: true` on exactly one. That row has no `unknown`, and another row must beat it in at least one column.

**Stage, by `kind`:**

- `map`: `width`, `height`, `actors` (`id`, `label`, `x`, `y`, `shape`: `circle`, `square`, `triangle`, `diamond`), `zones` (`id`, `label`, `x`, `y`, `w`, `h`), `paths` (`id`, `points`: 2 to 24 `[x, y]`), `sites` (`id`, `label`, `x`, `y`). An actor with the id of an entity takes its tone.
- `screen`: `devices` (1 or 2: `id`, `frame`, `label`), `screens` (`id`, `blocks`).
- `flow`: `nodes` (`id`, `label`, `sub`, `col` 0 to 5, `row` 0 to 3, `emphasis`), `links` (`id`, `from`, `to`, `label`). The diagram of `how` has the same shape.

**Scenario:** `id`, `title`, `context`, `status`, `origin` (`kind`: `use case` or `customer case`, `ref`), `brief` (1 to 4: `label`, `text`), `steps` (2 to 40). Optional: `status_note`, `limit`, `duration`, `clock_start` (`HH:MM`), `time_scale` (story seconds per second played). At least one scenario carries `limit`.

**Step:** `t` in seconds, strictly ascending, and any of:

- `caption`: the line under the stage.
- `entities` (`id`, `state`, `tone`) and `readouts` (`id`, `value`, `tone`).
- `log`: `text`, `chip`, `tone`.
- `decision`: `verdict`, `title`, `why` (1 to 3), `evidence` (`text`, `ok`), `key` (`value`, `meaning`, a source or a basis), `record`.
- `outcome`: `title`, `text`, `tone`.
- `stage`: what changes on the stage.

The last step holds a `decision` or an `outcome`. **`stage` in a step:**

- `map`: `actors` (`id` with `x` and `y`, or `path` and `at` from 0 to 1, or `hidden`), `zones` (`id`, `state`: `idle`, `watch`, `alert`, `ok`), `notes` (`id`, `text`, `tone`, at `x` and `y` or following an `actor`), `drop` (note ids), `focus`. An actor reaches its new position at the step's time, in a straight line, or along the path when both positions name it. To hold it still, repeat its position.
- `screen`: `show` (`device`, `screen`), `patch` (`device`, `id`, `set`: fields to change), `tap` (`device`, `id`). `show` starts from the screen as defined: patches do not survive it. The first step shows a screen; a device with none is not drawn.
- `flow`: `hops` (`link`, `result`, `note`), `nodes` (`id`, `state`, `tone`), `clear`.

## Direction

`topic`, `stamp` (`draft`, `final`), `chapters` (1 to 8: `id` as one capital letter, `name`, `text`, `decision`), `pages` (2 to 60). Every page: `id`, `kind`, `title`; optional `text`, `status`, `source` with `checked`, `basis`; `chapter` on all but the cover. By `kind`:

- `cover`: no own key. First page, only one; the title ends with a question mark.
- `compare`: `options` (2 or 3), `rows` (`dimension`, `cells`, `basis`), `pick`, `footnote` (required with an estimate row).
- `objections`: `items`, each `said`, `by`, `answer`, `status` (`answered`, `open`, `moved`), `who` when open, `chapter` when moved.
- `patterns`: `items` (2 to 6), each `title`, `line`, `wire`, `count`, `names`.
- `options`: `items` (2 to 4), each `label`, `text`, `gains`, `costs`, `recommended` (at most one); `note`.
- `screens`: `items` (2 to 5), each `caption`, `wire`; `status` required.
- `decision`: `ask`, `of`, `by`, `options` (2 to 4: `label`, `text`), `default`.
- `roadmap`: `items` (2 to 8), each `label`, `text`, `earns`, `status`, `date`; `date_owner` when any item has a date.
- `text`: `paragraphs`, `bullets`, `figures` (up to 3).

A chapter's pages stay together, and each chapter holds a page that puts a choice: `compare`, `options`, `decision` or `roadmap`. A `final` stamp is refused while an objection is open.

## What the engine refuses

An unknown key; a missing field; an id used twice or not a plain name; a reference that does not resolve; times not ascending; a scenario that ends on nothing; a figure with no source and no basis; a missing status; a text or list over its cap; a value shaped like a secret; an address; an invisible character; a matrix the product wins or ties everywhere; an outside audience with no `built_today`; a symlinked input or output.

## One example per mode

```json
{"mode": "demonstration", "product": {"name": "Name"}, "generated": "2026-01-15", "audience": "internal",
 "main": {"label": "Demo"}, "verdicts": {"ok": "Delivered"},
 "stage": {"kind": "flow", "nodes": [{"id": "a", "label": "In", "col": 0, "row": 0}, {"id": "b", "label": "Out", "col": 1, "row": 0}],
           "links": [{"id": "ab", "from": "a", "to": "b"}]},
 "scenarios": [{"id": "s1", "title": "A message gets through", "context": "One path.", "status": "simulated",
   "origin": {"kind": "use case", "ref": "send"}, "brief": [{"label": "Now", "text": "One hop."}], "limit": "No retry.",
   "steps": [{"t": 0, "caption": "It leaves."},
             {"t": 3, "stage": {"hops": [{"link": "ab", "result": "ok"}]}, "decision": {"verdict": "ok", "title": "Delivered"}}]}]}
```

```json
{"mode": "direction", "product": {"name": "Name"}, "generated": "2026-01-15", "audience": "internal", "topic": "Direction", "stamp": "draft",
 "chapters": [{"id": "A", "name": "Strategy", "decision": "decide"}],
 "pages": [{"id": "cover", "kind": "cover", "title": "One or the other?"},
           {"id": "ask", "kind": "decision", "chapter": "A", "title": "Decision 1", "ask": "Choose.", "of": "the founders", "by": "the next session",
            "options": [{"label": "One", "text": "First."}, {"label": "Other", "text": "Second."}], "default": "Both continue."}]}
```
