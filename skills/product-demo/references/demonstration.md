# Demonstration: scenarios, the stage, the four tabs, "Built today"

Read when the mode is Demonstration: before writing a scenario, choosing the stage, adding a camera, a tour or notes, or filling "Built today". The keys are in `references/data-schema.md`.

## What the page is

A top bar with the product's name and one line of positioning, up to four tabs, and the switch between the target product and what is built today. The first tab is the product's main screen, named as the product names it (console, app, message path): scenarios and brief on the left, the stage with its player in the centre, and on the right what an operator sees: the entities with their state, the decision card, the log, newest line first. Where the page declares its fidelity or shows images, a line under the stage lists the sources of what is shown.

## Choosing the stage

| Stage | The product is about | The viewer watches |
|---|---|---|
| `map` | things that move or sit in a place: fleets, sites, networks of devices | actors moving along paths, zones changing state, short notes where something happens |
| `screen` | what a person sees and taps: apps, web products, kiosks | a device frame whose screen changes, a ring where the user tapped, a second device when two people are involved |
| `flow` | messages between parts: APIs, integrations, pipelines | boxes and labelled links, a dot travelling each hop, the link taking the colour of its result |
| `object` | a physical thing: a device, a machine, a package | the product drawn from simple shapes, opening into an exploded view, a part that lights, callouts and dimension lines |

One stage per page: the thing the audience must believe. The rest goes in "How it works" as the diagram.

- **Map.** Draw the plane as an operator would sketch it: four to six zones, the few paths that matter, at most a dozen actors. Give each actor that matters an entity with the same id, so its colour follows its state. Notes are short, and dropped when they stop being true.
- **Screen.** Real words only where the viewer must read them, grey bars elsewhere. One element per screen is the accent: the one the step is about. A state that must survive a change of screen is a second screen, because `show` starts clean. Mark the tap one step before the screen answers it.
- **Flow.** Up to six columns and four rows; from five columns keep labels to two words. The main path on the first row, what happens when things go wrong on the second. Use `clear` when a second message starts.
- **Object.** One view of the product, eight to fourteen parts, the one the scenario is about in the accent. How to draw it, explode it and annotate it: `references/media-generation.md`, route 1.

## Real screens on the screen stage

The fidelity of the page is declared and true (`fidelity`): `wireframe` blocks; `styled`, the same blocks wearing the product's tokens through `theme`; or `captured`, where an `image` block shows a frame exported from the design tool or a screenshot of a build on a test copy. Where the material comes from, read-only, and what may never be captured: `references/sources-and-connectors.md`.

- An image that is the whole screen (`fill`) gives the device frame its own proportions. Name its `regions` in percent of the image: the element itself, so that a cursor lands on it, a ring surrounds it and typed text sits in it.
- Move through a flow with `show` and a transition: `slide` for going deeper, `fade` for a result arriving, `cut` for the rest.
- The viewer turns on the provenance of each image with `p`. A rendering carries its tag always.
- Do not mix rungs to flatter: a real first screen followed by an invented result is a wireframe scenario, and says so on the invented screen.
- A scenario is watched. When the viewer must tap through the product themselves, or choose between two ways of building it, it is a prototype (`references/prototype.md`): the same blocks and the same images, with state and actions.

## Camera, cursor, typing, rings

Every stage takes the same layer: a `camera` that zooms and pans to a target, a `cursor` that travels and clicks, text typed into a field (`type`), rings around what matters (`highlight`). In a demonstration they are for the moment a viewer would otherwise miss: the row that changes, the field that is filled. One of them per step is enough. The rules of pacing are those of a clip (`references/clips.md`), and a scenario that uses them reads well when it is rendered to video.

## Writing a scenario

1. **Take it from its owner.** A scenario or use case of `product-design`, or a case a customer told, recorded in `origin`.
2. **One claim.** Write the sentence the viewer should repeat afterwards. If it needs "and", it is two scenarios.
3. **Title in the viewer's words, naming what goes wrong.** "The same order arrives twice", not "Idempotent ingestion". The context line says where, and what is at stake.
4. **The brief**: the situation, and what goes wrong today without the product.
5. **Five to nine steps.** The first, at `t` 0, sets the scene: every entity has a state, the stage is populated. Each later step changes one thing the viewer can see and says it in a caption of one sentence. Three to eight seconds between steps.
6. **The turn.** One step is the moment the product notices; the next is what it decides. Do not merge them.
7. **End on a decision or an outcome.** The card: a verdict in the product's own word (release, hold, block), a title that is the action, two lines of why, three or four pieces of evidence ticked or crossed, one key number with what it measures, a record id. Include what was **not** true: a card with only ticks reads as staged.
8. **Under ninety seconds** at normal speed, usually thirty to fifty.

Three to seven scenarios, from the one the audience already fears to the one they had not thought of. Vary the verdict: if every scenario ends in a success, add the one where the product holds, refuses or hands over to a person.

## Presenting it

- **The tour** (`t`, or its button) plays the scenarios in order. With `tour.pause` in the data it waits that many seconds at each end and goes on: for a screen left running at a stand. Without it, it stops at each end until the presenter continues: for a meeting, where the pause is the question from the room.
- **Presenter notes** (`note` on a step, shown with `n`): what to say, the question to expect. They show in a strip under the caption only when toggled and are never printed. They travel inside the page: write nothing in them that the audience may not read.
- **A deep link.** The page writes the scenario shown and the time into its own address: send that address to bring someone to the moment that answers their question.
- **Print.** One sheet per view, with the scenario shown at the time shown. `print: "all scenarios"` adds a sheet with every scenario at its decision: title, status, the decision card or the outcome, where it stops. It is the leave-behind.
- **Video.** `render_clip.py <page> <folder> --scenario <id>` renders one scenario: the stage alone, the caption as a lower third, the scenario's status in a corner, the decision card when it comes. For a post, write a clip instead.

**Where it stops.** At least one scenario states its `limit`, taken from an anti-scenario of the owner: what the product does not decide, does not guess, or leaves to a person.

## "Built today"

The switch changes the page honestly. It is present whenever the audience is an investor, a customer or a partner, and its content comes from the owner of that fact: the product state of `product-manager` and the state table of `engineering-stack-report`, named with their date in `source` and `checked`.

- **`text`**: one or two sentences that state exactly what exists, with counts, and where it runs. "Two of five scenarios run in the lab. Nothing has run at a customer yet."
- **`items`**: what exists, item by item, each with its status and a note of a few words. The page itself is an item, `simulated`, when the main screen is not the real one.
- **`never`**: what was never done: a pilot with a paying customer, a run at scale, a review by a regulator.
- **Each scenario** carries its `status` and a `status_note`: "designed from a case a customer told, not built".

A status is the weakest link of what the scenario shows: a built rule on a simulated screen is `simulated` unless the note says which part is which. The page counts the scenarios by status itself, and a printed copy always carries the banner.

## The other three tabs

Each is optional and opens with a headline that is a claim, not a topic.

**How it works.** One paragraph, a diagram of boxes and labelled links with the one box that carries the idea emphasised, up to six numbered steps. Architecture and security content comes from the outside copy of `engineering-stack-report`: no hostname, no resource name.

**Why it matters.** Two lists side by side: what today's approach proves, what the product adds. Then **one** measured comparison: two figures, today and with the product, each with a sentence and its source. A figure from a simulation or a model says `simulated` or `estimate` under the number.

**Sources.** The last tab: every source the page names, numbered once; a figure carries only its number, which opens the list.

**Compared.** A claim that concedes something ("Others record better. None of them decides in transit."), then the matrix. Rows are **categories** of alternatives, the status quo included (a spreadsheet, a script, doing nothing), with example names only where each has a source. Columns are capabilities a buyer would name, including those where others are stronger. `unknown` is an answer about someone else, never about the product. The note says where the product loses.

Last check: switch to "Built today" and ask what a viewer would now believe that is not true. The note or the banner must say it.
