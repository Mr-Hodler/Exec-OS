# Data schema: the JSON that `build_demo.py` reads

Read when writing or checking a data file, an assets folder or the clip register. Every object is read against a closed key list: an unknown key is refused, and nothing is written.

## Keys shared by the three modes

- `mode`: `demonstration`, `direction` or `clip`.
- `product`: `name`, and `line`, one line of positioning.
- `generated`: the day the data was written, `YYYY-MM-DD`.
- `audience`: `investor`, `customer`, `partner`, `press`, `internal`.
- `lang`, optional: language code of the page, `en` by default.
- `labels`, optional: a fixed word of the page mapped to its translation. The words are `LABEL_KEYS` in the script. **The words that say what is real are not among them**: the six statuses, `estimate` and `simulated`, the line "Everything shown is the target product, simulated.", the stamps "Coming soon" and "Concept", the tag "Rendering" and the feature states are `OWN_WORDS`. The page takes them from its own table for `lang` (`en`, `it`, `de`, `fr`, `es`, `pt`; English for any other), and a `labels` entry for one of them is refused.
- `theme`, optional: `mode` (`dark`, `light`, `auto`), `neutral` (`graphite`, `warm`, `ink`), `accent`, `accent_ink`, `surface` (`#rrggbb`: the product's own screen surface), `font`, `display` (headings), `mono`, `radius` (0 to 20), `radii` (a radius per block, 0 to 40: `button`, `card`, `input`, `chip`, `modal`, `toast`), `name`, and `source` with `checked`: where the tokens were read, and when. A font shows only where it is installed on the machine that views or renders.

## Closed lists

- **Tone** of a state, log line, note or outcome: `ok`, `warn`, `stop`, `info`, `dim`.
- **Verdict**, and **result** of a hop or a toast: `ok`, `warn`, `stop`, `info`.
- **Basis** of a figure with no source: `estimate`, `simulated`.
- **Matrix cell**: `full`, `partial`, `none`, `unknown`.
- **Frame**: `phone`, `desktop`, `panel`. **Block tone**: `accent`, `dim`.
- **Stage**: `map`, `screen`, `flow`, `object`.
- **Fidelity**: `wireframe`, `styled`, `captured`.
- **Aspect** of a clip: `16:9`, `1:1`, `4:5`, `9:16`.
- **Feature state**: `planned`, `in build`, `merged`, `released`.
- **Asset kind**: `design frame`, `build screenshot`, `rendering`, `photo`.
- **Transition**: `cut`, `fade`, `slide`. **Cursor**: `pointer`, `touch`.
- **Part shape**: `rect`, `rounded`, `circle`, `line`, `polygon`, `image`. **Part fill**: `body`, `shell`, `dark`, `accent`, `glass`, `metal`, `none`. **Light**: `ok`, `warn`, `stop`, `info`, `off`. **Side** of a callout: `left`, `right`, `top`, `bottom`.
- **Print** of a demonstration: `current`, `all scenarios`.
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

A **figure** is `value`, `text`, and either `source` with `checked` (`YYYY-MM` or `YYYY-MM-DD`) or `basis`. The same pair, or `basis`, may sit on `how`, `why`, a decision's `key`, any page of a deck, and a clip as a whole; `compared`, `built_today` and a `patterns` page require it. A source is words: who published it, its title. Prose holding a percentage, a multiple or an amount is refused when its block has neither; in a clip that covers the captions, the job and the end line.

## Fidelity and assets (demonstration and clip)

`fidelity` says what is on the stage; `wireframe` when absent.

- `styled` needs a `theme` with at least `accent`, and `source` with `checked`.
- `captured` needs at least one design frame, build screenshot or photo on the stage; and a stage that shows one must say `captured`. A `rendering` may sit at any rung: it proves nothing and is tagged on its face.

`assets` (1 to 12), each: `id`, `file` (one file name, no folder), `kind`, `source` (where it came from, in words), `captured` (`YYYY-MM` or `YYYY-MM-DD`), optional `alt`. An asset declared and never shown is refused.

The files sit in a folder beside the data file, `<data file name>-assets` unless `--assets` names another. The builder reads each one itself and embeds it as a data URI; the page never loads a file. It refuses: a file that is not a PNG, a JPEG or a WebP **by its own bytes** (an SVG or a page renamed is refused), a file over 1,500 KB or a page over 6,000 KB of images, a side over 8000 px, a file or a folder that is a symbolic link, a file outside the folder.

## Wireframe blocks

A wireframe is `frame` and `blocks` (1 to 16). A block shows text where it has some, grey bars where it has none. Each has a `type` and may carry `id` (to be patched, tapped or targeted), `tone`, `hidden`.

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
- `image` (screen stage only, top level): `asset`, `fill` (true: the image is the whole screen, and the device frame takes its proportions), `regions` (1 to 16), each `id`, `x`, `y`, `w`, `h` in percent of the image, and optional `paper` and `ink` (`#rrggbb`: the field and its text, for what is typed over it). A screen filled by an image holds that image alone, with a toast or a modal over it at most.

## Demonstration

- `main`: `label` of the first tab, `entities_label` of the side list.
- `verdicts`: a label for each verdict a decision uses.
- `entities`, optional, up to 12: `id`, `label`, `sub`.
- `readouts`, optional, up to 2: `id`, `label`. The figures beside the clock.
- `stage`: one of the four kinds below.
- `scenarios`: 1 to 12.
- `fidelity`, `assets`: above.
- `tour`, optional: `pause` (1 to 30 s). A tour plays the scenarios in order; with a pause it goes on by itself, without one it waits for the viewer at each end.
- `print`, optional: `all scenarios` adds a sheet with every scenario at its decision.
- `built_today`, required for `investor`, `customer`, `partner`: `text`, `items` (`label`, `status`, `note`), `never`, `source`, `checked`.
- `how`, optional: `claim`, `text`, `diagram` (`nodes`, `links`), `steps` (up to 6: `title`, `text`).
- `why`, optional: `claim`, `text`, `left` and `right` (`title`, `items`), `measure` (`label`, and two figures: `today`, `with`).
- `compared`, optional: `claim`, `text`, `capabilities` (2 to 8), `rows`, `note`, `source`, `checked`. A row is `label`, `examples`, `cells` (one per capability), and `us: true` on exactly one. That row has no `unknown`, and another row must beat it in at least one column.

**Stage, by `kind`:**

- `map`: `width`, `height`, `actors` (`id`, `label`, `x`, `y`, `shape`: `circle`, `square`, `triangle`, `diamond`), `zones` (`id`, `label`, `x`, `y`, `w`, `h`), `paths` (`id`, `points`: 2 to 24 `[x, y]`), `sites` (`id`, `label`, `x`, `y`). An actor with the id of an entity takes its tone.
- `screen`: `devices` (1 or 2: `id`, `frame`, `label`), `screens` (`id`, `blocks`).
- `flow`: `nodes` (`id`, `label`, `sub`, `col` 0 to 5, `row` 0 to 3, `emphasis`), `links` (`id`, `from`, `to`, `label`). The diagram of `how` has the same shape.
- `object`: `width`, `height` (the plane, large enough for the exploded view), `parts` (1 to 24), `dimensions` (up to 8: `id`, `from` and `to` as `[x, y]`, `text`, `offset`). A **part** is `id`, `shape` and its geometry (`rect`, `rounded`, `image`: `x`, `y`, `w`, `h`; `circle`: `cx`, `cy`, `r`; `line`: `x1`, `y1`, `x2`, `y2`; `polygon`: `points`, 3 to 24 `[x, y]`), and optional `label`, `layer` (0 to 9), `fill`, `explode` (`[dx, dy]` when fully apart), `pivot` (`[x, y]` it turns around), `r` on `rounded`, `stroke` on `line`, `asset` on `image`. No path string exists.

**Scenario:** `id`, `title`, `context`, `status`, `origin` (`kind`: `use case` or `customer case`, `ref`), `brief` (1 to 4: `label`, `text`), `steps` (2 to 40). Optional: `status_note`, `limit`, `duration`, `clock_start` (`HH:MM`), `time_scale` (story seconds per second played). At least one scenario carries `limit`.

**Step:** `t` in seconds, strictly ascending, and any of:

- `caption`: the line under the stage (the lower third, in a clip or a rendered scenario).
- `note`: a presenter note, shown only when toggled, never printed.
- `entities` (`id`, `state`, `tone`) and `readouts` (`id`, `value`, `tone`).
- `log`: `text`, `chip`, `tone`.
- `decision`: `verdict`, `title`, `why` (1 to 3), `evidence` (`text`, `ok`), `key` (`value`, `meaning`, a source or a basis), `record`.
- `outcome`: `title`, `text`, `tone`.
- `stage`: what changes on the stage.
- `camera`, `cursor`, `type`, `highlight`: the layer over the stage, below.

The last step of a scenario holds a `decision` or an `outcome`. **`stage` in a step:**

- `map`: `actors` (`id` with `x` and `y`, or `path` and `at` from 0 to 1, or `hidden`), `zones` (`id`, `state`: `idle`, `watch`, `alert`, `ok`), `notes` (`id`, `text`, `tone`, at `x` and `y` or following an `actor`), `drop` (note ids), `focus`. An actor reaches its new position at the step's time, in a straight line, or along the path when both positions name it.
- `screen`: `show` (`device`, `screen`, and optional `via` with `over` from 0.2 to 1.5 s: the screen it comes from fades or slides out), `patch` (`device`, `id`, `set`: fields to change), `tap` (`device`, `id`). `show` starts from the screen as defined: patches, typed text and rings do not survive it. The first step shows a screen.
- `flow`: `hops` (`link`, `result`, `note`), `nodes` (`id`, `state`, `tone`), `clear`.
- `object`: `explode` (0 to 1), `rotate` (degrees, the whole object), `over` (0.2 to 4 s for what this step moves), `parts` (`id` with `light`, `pulse`, `hidden`, `rotate`), `callouts` (`id`, `part`, `text`, `side`), `drop` (callout ids), `dimensions` (the ids to show; an empty list hides them).

**The layer over the stage, on every kind.** Each starts at the step's time and is eased; every position is computed from the time.

- `camera`: `zoom` (1 to 3), optional `to` (a target; the centre when absent), `over` (0.3 to 4 s, 0.9 by default).
- `cursor`: `to` (a target) with optional `click`, `over` (0.2 to 3 s, 0.6 by default) and `kind`; or `hidden: true`. The first one appears where it is sent; the next ones travel. A touch dot on a phone frame.
- `type`: `into` (an `input` block, or a region of an image), `text` (80 characters at most), `over`.
- `highlight`: up to 3 targets to ring; an empty list removes the rings.
- **A target** is a point, `x` and `y` in percent of the stage, or a thing: on a screen `device` and `id` (and `region` for a region of an image); on an object `part`; on a map `actor` or `zone`; on a flow `node`.

## Clip

`aspect`, `feature`, `job`, `stage`, `steps`, `end`, `duration`; optional `fidelity`, `assets`, `theme`, `loop`, `lang`, `labels`, and `source` with `checked` or `basis` for a figure in a caption.

- `feature`: `id` (a plain name), `title`, `state`, `source` (where the state was read, in words), `read_on` (`YYYY-MM-DD`, not after `generated`); `release`, required when `released`; `refs` (up to 8 identifiers as text: an issue, a change, a branch, a release).
- `job`: the job to be done, in the user's words, 140 characters at most.
- `steps` (2 to 40): the step model above, with `caption`, `note`, `stage`, `camera`, `cursor`, `type`, `highlight`. A caption is 7 words at most.
- `end`: `at` (when the end card comes) and `line` (12 words at most).
- `duration`: 6 to 30 s. `loop`: true to start again instead of holding the end card.

What the engine enforces: the first step at 0 with a caption; the second step 0.3 to 1.5 s in; something done (on a screen a cursor that travels or typed text, on another stage a step that changes it); `end.at` at least 1.5 s after the last motion has ended; the end card for 1.5 to 5 s. The stamp follows `feature.state` and has no key.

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

A chapter's pages stay together, and each chapter holds a page that puts a choice: `compare`, `options`, `decision` or `roadmap`. A `final` stamp is refused while an objection is open. A deck has no assets: its wireframes are drawings.

## What the engine refuses

An unknown key; a missing field; an id used twice or not a plain name; a reference or a target that does not resolve; times not ascending; a scenario that ends on nothing; a figure with no source and no basis; a missing status; a text or list over its cap; a value shaped like a secret; an address (a source is words, an identifier is text); an invisible character; a matrix the product wins or ties everywhere; an outside audience with no `built_today`; a label on a word that says what is real; a fidelity that does not match the stage; an asset that is not an image by its bytes, too large, outside its folder or never shown; a released feature with no release; a clip without its four beats; a symlinked input, asset or output.

## The page: keys, address, interface

- **Demonstration**: space plays and pauses; `t` starts the tour; `n` shows the notes; `p` shows the provenance of images. The page writes its own fragment, `#<scenario id>` or `#<scenario id>@<seconds>`, and opening that address shows that scenario at that time. Anything else in the address is ignored.
- **Clip**: it plays by itself (not where the viewer asked for reduced motion: it then shows its result). Space plays and pauses; `c` shows the controls and the feature's facts; `p` the provenance; the arrows step half a second. The address is not read.
- **Direction**: the page number is the fragment, as before.
- `window.productDemo`, fixed and frozen: `ready`, `mode`, `aspect`, `frame`, `scenarios`, `duration`, `poster`, `scenario(id)`, `seek(t)`, `chrome(false)`. `seek` rebuilds the exact frame at a time; `chrome(false)` hides every control and stills every style that moves by itself. It never hides a stamp, a status or a rendering tag. `render_clip.py` uses nothing else.

## The clip register: `clips.json`

One file beside the clips: `{"clips": [row, ...]}`, one row per feature and aspect. `render_clip.py --register` writes or replaces the row; `build_demo.py <data>.json --check --register clips.json` compares and prints the stale ones; nothing else writes it.

| Key | Holds |
|---|---|
| `feature`, `title` | the feature's id and title |
| `state`, `release`, `refs` | as they were on the day of the render |
| `read` | `source` and `on`: where and when the state was read |
| `sources` | each `kind`, `source`, `date`: the assets, and the design tokens of a styled clip |
| `fidelity`, `aspect`, `seconds` | what was rendered |
| `rendered` | the day of the render |
| `page`, `files` | the page it was rendered from, the files written |
| `frames_sha256` | the digest of the frames: two renders of the same page give the same one |

A row is **stale** when `state` or `release` differs from the data file as it stands now, or when its `sources` differ. The data file is brought up to date first (the feature read again at its source), then the check is run.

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

```json
{"mode": "clip", "product": {"name": "Name"}, "generated": "2026-01-15", "audience": "customer", "aspect": "1:1",
 "feature": {"id": "save-draft", "title": "Save a draft", "state": "in build", "refs": ["#12"], "source": "the code host, issue 12 open, no change merged", "read_on": "2026-01-14"},
 "job": "When I am interrupted, I want my text kept, so that I can come back to it.",
 "stage": {"kind": "screen", "devices": [{"id": "p", "frame": "phone"}],
           "screens": [{"id": "edit", "blocks": [{"type": "input", "id": "text", "label": "Note", "placeholder": "Write"}, {"type": "button", "id": "save", "label": "Save draft"},
                                                 {"type": "toast", "id": "ok", "text": "Draft saved", "result": "ok", "hidden": true}]}]},
 "steps": [{"t": 0, "caption": "A note, and an interruption", "stage": {"show": [{"device": "p", "screen": "edit"}]}, "cursor": {"to": {"x": 70, "y": 80}}},
           {"t": 1, "cursor": {"to": {"device": "p", "id": "text"}, "click": true}},
           {"t": 2, "type": {"into": {"device": "p", "id": "text"}, "text": "Call the supplier"}},
           {"t": 3.4, "cursor": {"to": {"device": "p", "id": "save"}, "click": true}},
           {"t": 4.6, "caption": "Kept until you come back", "stage": {"patch": [{"device": "p", "id": "ok", "set": {"hidden": false}}]}, "cursor": {"hidden": true}}],
 "end": {"at": 6.5, "line": "Your text is kept when you leave"}, "duration": 8.5}
```
