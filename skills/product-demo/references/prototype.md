# Prototype: a product to try, and ways of building it compared

Read when the mode is Prototype: before writing screens, state, actions or walkthroughs, before comparing variants, and before the case "an app with its real design, two ways of implementing one technology, material from the repository and the design tool". The keys are in `references/data-schema.md`.

## What the page is

A numbered top bar with the tabs present: Brief, Prototype, Complexity, Threats, How we got here, Decision, Sources; the assumption switch, the hint, the provenance and light or dark sit at its end.

- **Brief**: the headline, the ways compared, "30 seconds" (three or four cards, each with a figure the page computes and a button that plays that walkthrough on both phones), what to judge and what not, the glossary.
- **Prototype**: with one variant, its device, its walkthroughs and its facts. With two or more, **two phones side by side**, each with its own picker of the variant it shows, both driven by the same walkthrough buttons on one clock; under them the facts with every variant as a column, what the page counted, and the open items beside them. The switches: captions, reduce motion, reset, expand to the window.
- **Complexity** and **Threats**: below. **Sources**: the one numbered list, and where what is shown came from.

`h` flashes once what can be tapped, `p` shows where each image came from, Escape leaves the expanded view.

It is a small state machine played by the engine, not code, and nothing in its data is an expression.

## Writing a prototype

**Screens.** One per state the viewer must see, five to nine. A screen is blocks (wireframe, or styled by the tokens) or one image with `regions`. A screen of `kind` `sheet` rises from the bottom, a `dialog` sits in the middle; both are opened by an action and leave the screen under them inert. Give an `id` to everything that can be tapped.

**State: what is worth keeping.** A variable exists only if a later screen shows it or a condition reads it: a balance, a count, a switch, a typed value, a list that gains a row. Four types: `number` (with `min`, `max`, and `decimals` for a keypad), `text`, `boolean`, `list` of small rows (`title`, `sub`, `amount`) held to its `max`. A value nobody reads later is not a variable. A derived value is its own variable, written by the actions: copy the balance, subtract the amount, show the result.

**Actions**, up to eight on a tap, run in order:

| Action | Does |
|---|---|
| `go`, `back` | another screen, with `via`: `push`, `back`, `modal`, `fade`, `none`; `back` returns the way it came |
| `set`, `add`, `subtract`, `toggle` | a variable, from a constant (`value`) or from another variable (`from`) |
| `append` | a row to a list variable, its texts filled at that moment |
| `toast` | a short message that goes by itself |
| `sheet` | `open` a sheet or a dialog, or `close` the one that is open |
| `wait` | a short delay before the next action: a loading state |
| `type` | one `key` of a keypad, or a `text`, into a variable |

What a screen does by itself when it is shown is its `enter` list. The engine follows every such chain and refuses one that comes back to where it began.

**Showing and hiding.** `when` on a block or a region is one comparison of a variable with a constant or another variable: `is`, `is not`, `above`, `at least`, `below`, `at most`. An enabled and a disabled button are two blocks with opposite conditions. A list block shows a list variable with `from`; a toggle shows a boolean with `bind`.

**Over a real frame.** A region draws live text over the image (`text`, with `paper`, `ink`, `align`, `weight`, `size`, `radius`): this is how an exported frame gets a balance that changes or an amount being typed. Export the frame with the live layers hidden, or give the region the `paper` that covers them. A region with `tap` and no text is an invisible hot spot over the button drawn in the frame.

**Walkthroughs** (`flows`). Each is one job in the user's words, two to eight steps, each step one user action: `tap` a block or a part of it, `type` a text, or `wait`. A walkthrough always starts from the first screen and the initial values, which is what makes two variants comparable. A caption says what the user gets, not what the cursor does, and holds no figure. A wait the user really faces (a mail to read, an approval by someone else) is a `wait` step with a caption, never cut.

- **How many:** two to five. The ones that show the difference, one that is identical on every side (the control), and the one where things go wrong (a lost device, an empty list).
- **Named by the point in the lifecycle**: "First launch", "Add a second wallet", "Lost phone". Never a bare verb ("Get a wallet", "Use the app"): the engine refuses a title that starts with get, use, open, do, try or see.
- **Dead ends say so.** A row or a button the prototype does not wire answers with a toast ("Not part of this prototype"), so a viewer who strays is not left with a dead screen.
- **The validator plays every walkthrough** against the machine before anything is built. A step that taps something not on the screen at that moment, or something that does nothing, is refused with its number.

## Comparing variants honestly

`variants` holds one to four ways of doing the same thing. Each has its `name`, one `line` saying what carries it, a `status`, and only what differs: its own `screens`, `state`, `flows`, `theme`, `fidelity`. The rest falls back to the shared lists.

- **The same walkthroughs on every side.** Every walkthrough is named once, at the top. A variant that cannot do one declares it in `not_applicable` with the reason; that absence is shown as a fact, and the engine refuses a walkthrough that is merely missing.
- **The frame of the judgement** (`judge`) is required with two variants or more: what to judge (`this`), what not (`not_this`), the decision taken elsewhere that every variant assumes (`assumes`: its name, its owner, the document that holds it, as text), and what changes and what stays if that decision changes (`if_it_changes`).
- **Facts**, per variant. Kinds: `effort`, `dependency`, `risk`, `reversibility`, `what the user must do`, `what the user must know`, `works offline`, `built today`, `source in the repository`, `source in the design tool`, and `other` with a `label`. Each row has a `value`, how it `weighs` for that variant (`for`, `neutral`, `against`), and either `source` with `checked` or `basis` `estimate`; `ref` keeps an identifier (a branch, a change, a folder, a frame) as text.
- **`built today`** carries the `state` of that way as read: `planned` (nothing exists), `in build`, `merged`, `released`. A way that is not released is stamped on its device and in every rendered frame, the way an unreleased clip is, with no switch.
- **What the page counts.** By playing each walkthrough the page counts, per variant: user actions (taps and typed entries), screens seen (sheets and dialogs included), things typed (runs of typing into the same field). They are shown as counted from the prototype, and never typed by hand into a fact.
- **Nobody wins every row.** The engine refuses a table where one variant is better or equal on every weighed row. Keep the row where the other way is stronger. A row whose answer was taken elsewhere is marked `decided_elsewhere` and not weighed; `judge.assumes` then names that decision.
- **Each side at its own fidelity.** A variant may say `fidelity` itself. It never wears frames or tokens that belong to another.

The two phones play the same walkthrough on one clock. Identical steps stay in step; a shorter way finishes first, and that is the point.

## Beyond the device: what a person carries, what each way survives

Taps are one cost. The decision often turns on what a person must keep, and on what goes wrong. Keys in `references/data-schema.md`.

- **Complexity.** Rows from a closed list: hardware to own, paper to keep, secrets to remember, outside parties to trust, and `other` with a label. A count per variant and per competitor, one weight per row, declared once and applied to every column; the page computes the score. Count the same way on every side: a card and a phone are each one piece of hardware.
- **Competitors** are scored the same way, each with its source and date, read from Founder-OS `market-intel-gap` where it exists. A competitor is named only with its source.
- **Claims.** Any sentence that compares a score or a count ("below every shared custody app", "the fewest taps") is a claim: the sentence, and its assertion (subject, operator, object, measure). The page shows what it computed beside it; a false one refuses the build. A comparing sentence outside the claims is refused.
- **Threats.** Rows are threats, columns are variants, each cell a verdict with its reason and where it stops (`references/threat-presets.md`). Start from the preset of the product's kind; every variant loses at least one row.
- **The assumption switch.** When the owner wants the target judged as finished, the page gets a switch ("Built today", "Finished"): the second state changes only the verdicts, counts and facts the data lists, every table it changes says so, the open items sit beside the facts, and the stamps and the row `built today` never change.
- **Glossary.** The intake asks for the terms a viewer could stop at; they are defined on the first tab, and the words to watch are refused where they are used undefined.
- **Words.** Each tab has a budget of words (defaults in the schema); a point is made on one tab. The brief says what to look at; the facts say it once.

## Playbook: one app, its real design, two ways of implementing one technology

Sources are read read-only, through whatever connector the session has (`references/sources-and-connectors.md`).

**1. Intake, as closed questions.**

- Who decides, and by when? What happens if nobody does?
- What exactly differs between the two ways, and what is identical? The identical part is built once, as shared screens.
- Which walkthroughs show the difference? Name them in the user's words.
- Which decision taken elsewhere do both ways assume? Its owner, and the document that holds it.
- Where does each way live: which file and page of the design tool, which branch, change, folder or spike of the repository? Or nothing yet.

**2. From the design tool.**

- **Frames**: one per screen and per variant where the two differ, exported as PNG with invented content, saved under plain names. Each is an asset of kind `design frame` whose `source` names the file, the page, the frame and its identifier, and whose `captured` is the day of the export.
- **Variables**: read once and mapped to the `theme`, shared or per variant, with `source` and `checked`.
- **Layer bounds become regions.** Ask the tool for the bounds of the frame and of each layer that is tapped or shows a live value: `x`, `y`, width and height in the frame's own units. Then, for each layer: `x = (layer.x - frame.x) / frame.width * 100`, `y = (layer.y - frame.y) / frame.height * 100`, `w = layer.width / frame.width * 100`, `h = layer.height / frame.height * 100`, rounded to two decimals. Percentages do not depend on the export scale. Use absolute bounds for nested layers, and the visible box of a clipped one. The region is the element, not the area around it.

**3. From the repository and the code host**, for each way, each answer a `facts` row with its source and date:

| Read | Becomes |
|---|---|
| where it lives: a branch, a change, a folder, a spike | `source in the repository`, with `ref` |
| what exists today, by the table of states in `references/sources-and-connectors.md` | `built today`, with `state` |
| what it needs: a service, a library, a platform capability | `dependency` |
| what it would take | `effort`, an `estimate` unless a plan with an owner states it |
| how it is undone | `reversibility` |

Where `engineering-stack-report` has run, its dossier is read first (state table, integrations, decisions log) and the code host confirms the branch or the change. One branch or change per variant: a way spread over several is described by its folder.

**4. What the user does differently in each way becomes the walkthroughs**: shared steps where the two agree, the variant's own steps where they differ. The counts then say the difference without anyone claiming it.

**5. Build, check, play.**

```
python3 -B scripts/build_demo.py product-proto-<slug>.json --check
python3 -B scripts/build_demo.py product-proto-<slug>.json product-proto-<slug>.html
python3 -B scripts/render_clip.py product-proto-<slug>.html <folder> --flow <id> --variant <id>
```

`--check` prints what each walkthrough counts on each variant, each claim with its values, what each variant loses, and the words per tab. Then tap through each variant by hand, play every walkthrough on both phones with every variant on a side at least once (`window.productDemo.fast(true)` for the quick run, once more at normal speed), stop one and continue by hand, switch the assumption and back, open a threat row, look at both themes and at 390 px. Export the text (`scripts/export_text.py`) for the independent pass. The pass by someone who did not write it asks: what of each way exists today, and can I tell from the page alone? Is the judgement framed? Says who, for each fact?

**When one way has no design yet.** That side is built in `wireframe` fidelity and says so on its device. It never borrows a real frame or the tokens of the other way: a wireframe beside a real design is an honest picture of where the two stand.

**When the repository holds nothing for one way.** Its `status` is `planned`, its `built today` row says `planned` with the source "nothing found" and where it was looked for, its effort and dependencies say `estimate`, and its device carries the stamp.
