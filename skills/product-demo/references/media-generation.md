# Media generation: hardware in motion, photorealistic images and video

Read when the product is a physical thing, or when a demonstration or a clip is asked to look photorealistic: before drawing an `object` stage, accepting photos or footage, or calling a media generation service.

## Three routes, cheapest first

| Route | What it gives | Costs | Honest as |
|---|---|---|---|
| **1. The `object` stage, drawn in code** | a clean technical animation: the product assembled, exploded, turned, with callouts and dimensions | nothing | a drawing, at the fidelity the page declares |
| **2. Real photos or footage the owner supplies** | the product as it is | the owner's time | a `photo`, or a recording joined to the clip |
| **3. A media generation service, where one is connected** | a photorealistic image or a few seconds of video of a product that may not exist yet | money, per batch | a `rendering`, tagged on its face |

Take the first route that carries the sentence the clip must leave. A battery that slides out is clearer as a drawing than as a photograph. The third route is for the hero image and the mood, not for proof.

## Route 1: the `object` stage

A physical product is drawn from a closed list of shapes: `rect`, `rounded`, `circle`, `line`, `polygon` (3 to 24 points), or `image` (an asset). No path string is read. The keys are in `references/data-schema.md`.

- **Draw one view**, the one that shows the feature: a front or a side elevation. Eight to fourteen parts: the shell, what is inside it, the part the clip is about. A part too small to read at the size of a phone is left out.
- **Layers** (`layer`, 0 to 9) say what is in front. The shell is `glass` when what matters is inside.
- **Fills** are materials, not colours: `body`, `shell`, `dark`, `metal`, `glass`, `none`, and `accent` for the one part the clip is about.
- **Explode.** Each part carries the offset it has when the object is fully apart (`explode`: `[dx, dy]`). Parts that leave together share an offset. The plane is drawn large enough to hold the exploded view with its callouts. A step sets `explode` from 0 to 1 and the engine eases it, with a dashed guide from where each part sat.
- **Turn.** `rotate` turns the whole object in the plane; a part turns around its `pivot` (a latch, a lid, a dial).
- **Light and pulse.** A part lights (`light`: `ok`, `warn`, `stop`, `info`, `off`) for an indicator, and pulses once to draw the eye.
- **Callouts** name a part with a leader to one side (`left`, `right`, `top`, `bottom`): five words, what it does for the user. Two on screen at most; drop them before the object closes.
- **Dimension lines** carry a measure the owner states, with its unit. A dimension is a figure: it comes from the product's owner, never from the drawing.
- **Pacing.** Assembled for a second, apart in 1.2 to 1.5 s, hold, one callout at a time, together again, the indicator lights. The camera zooms a little, if at all.

It must read as a technical drawing: thin strokes, fills from the neutral ramp, one accent. It is not a toy and not a rendering, and it says nothing false about finish, colour or scale.

## Route 2: photos and footage the owner supplies

- A photo becomes an asset of kind `photo`, with `source` saying who took it, of which unit (a prototype, a production unit), and `captured` the date. It is shown by an `image` block on a screen, or as an `image` part on the object stage, with regions the cursor, a ring and the camera can target.
- A photo of a prototype says prototype in its source, and the clip's feature state stays what the code host and the product owner say.
- Footage stays a file beside the clip and is **joined by the renderer's encoder step**, never embedded in the page: `render_clip.py <page> <folder> --before intro.mp4 --after hands-on.mp4 --footage-kind recording`. It is brought to the size and rate of the clip. `recording` is said only of real footage of a real unit; the default is `rendering`, which tags the footage on its face.
- No person is shown without their consent recorded in this run; no third party's product, mark or premises in frame.

## Route 3: a media generation service

Only where the session has one connected, detected like any other connector (`references/sources-and-connectors.md`), and only on the owner's request.

**It costs money, so every batch waits for a yes.**

1. Show the owner the batch before anything is generated: each image or shot in one line (subject, view, aspect, length for video), how many variants, and **the cost as the service states it** for that batch. Where the service states no cost before generating, say so and ask for a ceiling.
2. Generate only on the owner's yes **for that batch**. A second batch, a retry or more variants is a new list and a new yes (`standards/safe-operation.md`, R2: no standing permission).
3. Report what was spent, as the service reports it.

**What a prompt carries, and what it never carries** (R7: nothing leaves to third parties beyond what the owner sends):

- It carries the object's generic description, its view, its setting, its light: "a small matte desk sensor with a rounded shell, front view, on a wooden desk, soft daylight".
- It carries **no confidential detail**: no unreleased name, no internal code name, no roadmap date, no customer, no figure, no text of a ticket.
- **No real person**: no name, no likeness, no "in the style of" a living artist or of a named photographer.
- **No third party's mark**: no brand, logo, product or recognisable design of someone else, as subject or as backdrop.
- A reference image is uploaded only if it is the owner's own and already public, or the owner says in the session that this image may go to this service.

**What comes back:**

- Every generated image is an asset of kind **`rendering`**. The engine tags it on its face, in its own word for the page's language, and that tag has no switch. Its `source` records the service, the date and the subject of the prompt in words; the prompt itself is kept beside the data file, not in it.
- A rendering never raises the fidelity of a page: `captured` is said only of design frames, build screenshots and photos.
- **Generated footage is never presented as a recording of a product that exists.** It is joined by the renderer with `--footage-kind rendering` (the default), which burns the tag into every frame of it, and the clip's own stamp still follows the state of the feature.
- A generated image is not retouched to remove its tag, and is not handed to marketing outside the clip without it.
- **Who owns the output and who may publish it is the owner's to check**, in the terms of the service on the day, and is written down: in the facts sheet of the kit, one line names the service, the date, and "rights checked by the owner on <date>" or "rights not checked: not cleared for publication". The skill gives no opinion on those terms (`product-legal` and counsel do).

## What is never generated

- A screen of the product. A screen is a wireframe, a styled wireframe, a design frame or a build screenshot.
- A person using the product, a customer, a testimonial, a crowd.
- Evidence: a test bench, a certificate, a chart of results, a shelf in a shop.
- A competitor's product, for comparison or for contrast.

## In the self-check

`generated media: <n batches>, each with the owner's go and its stated cost; renderings: <n>, each tagged; prompts kept beside the data: <n>; rights: <checked by the owner on <date> | not checked>`, and in the counted lines of safe operation, the service appears under "sent to a third-party service" with what was sent.
