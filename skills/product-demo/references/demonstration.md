# Demonstration: scenarios, the stage, the four tabs, "Built today"

Read when the mode is Demonstration, before writing a scenario, choosing the stage or filling "Built today". The keys are in `references/data-schema.md`.

## What the page is

A top bar with the product's name and one line of positioning, up to four tabs, and the switch between the target product and what is built today. The first tab is the product's main screen, named as the product names it (console, app, message path): scenarios and brief on the left, the stage with its player in the centre, and on the right what an operator sees: the entities with their state, the decision card, the log, newest line first.

## Choosing the stage

| Stage | The product is about | The viewer watches |
|---|---|---|
| `map` | things that move or sit in a place: fleets, sites, networks of devices | actors moving along paths, zones changing state, short notes where something happens |
| `screen` | what a person sees and taps: apps, web products, kiosks | a device frame whose screen changes, a ring where the user tapped, a second device when two people are involved |
| `flow` | messages between parts: APIs, integrations, pipelines | boxes and labelled links, a dot travelling each hop, the link taking the colour of its result |

One stage per page: the thing the audience must believe. The rest goes in "How it works" as the diagram.

- **Map.** Draw the plane as an operator would sketch it: four to six zones, the few paths that matter, at most a dozen actors. Give each actor that matters an entity with the same id, so its colour follows its state. Notes are short, and dropped when they stop being true.
- **Screen.** Real words only where the viewer must read them, grey bars elsewhere. One element per screen is the accent: the one the step is about. A state that must survive a change of screen is a second screen, because `show` starts clean. Mark the tap one step before the screen answers it.
- **Flow.** Up to six columns and four rows; from five columns keep labels to two words. The main path on the first row, what happens when things go wrong on the second. Use `clear` when a second message starts.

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

**Where it stops.** At least one scenario states its `limit`, taken from an anti-scenario of the owner: what the product does not decide, does not guess, or leaves to a person.

## "Built today"

The switch changes the page honestly. It is present whenever the audience is an investor, a customer or a partner, and its content comes from the owner of that fact: the product state of `product-manager` and the state table of `engineering-report`, named with their date in `source` and `checked`.

- **`text`**: one or two sentences that state exactly what exists, with counts, and where it runs. "Two of five scenarios run in the lab. Nothing has run at a customer yet."
- **`items`**: what exists, item by item, each with its status and a note of a few words. The page itself is an item, `simulated`, when the main screen is not the real one.
- **`never`**: what was never done: a pilot with a paying customer, a run at scale, a review by a regulator.
- **Each scenario** carries its `status` and a `status_note`: "designed from a case a customer told, not built".

A status is the weakest link of what the scenario shows: a built rule on a simulated screen is `simulated` unless the note says which part is which. The page counts the scenarios by status itself, and a printed copy always carries the banner.

## The other three tabs

Each is optional and opens with a headline that is a claim, not a topic.

**How it works.** One paragraph, a diagram of boxes and labelled links with the one box that carries the idea emphasised, up to six numbered steps. Architecture and security content comes from the outside copy of `engineering-report`: no hostname, no resource name.

**Why it matters.** Two lists side by side: what today's approach proves, what the product adds. Then **one** measured comparison: two figures, today and with the product, each with a sentence and its source. A figure from a simulation or a model says `simulated` or `estimate` under the number.

**Compared.** A claim that concedes something ("Others record better. None of them decides in transit."), then the matrix. Rows are **categories** of alternatives, the status quo included (a spreadsheet, a script, doing nothing), with example names only where each has a source. Columns are capabilities a buyer would name, including those where others are stronger. `unknown` is an answer about someone else, never about the product. The note says where the product loses.

Last check: switch to "Built today" and ask what a viewer would now believe that is not true. The note or the banner must say it.
