# Film: the grammar

**Read this before** writing a scene of a film, choosing what stands beside a sentence, placing a cursor or a camera move, or looking at a contact sheet. The intake, the outline and the variants: `references/film-outline.md`. The commands, the checks and the kit: `references/film-engine.md`. The keys: `references/data-schema.md`.

## What a film is

One audience, one thesis, 30 to 90 seconds. It leaves **one sentence the audience can repeat** and the answer to **"can I have it today?"**, said by the stamps and the closing. A clip shows one feature; a film argues one sentence over several scenes.

| Piece | Length | Made by |
|---|---|---|
| Film | 60 s as a rule; 30 to 90, within 2 s of the brief | `scripts/render_film.py` |
| Clip of one USP | 15 s as a rule; 6 to 30 | cut from its film in the same run |
| Recorded demo | 3 minutes | a scenario or a walkthrough through `scripts/render_clip.py`: not a film |

## The scene

One sentence, and one thing beside it or nothing: an interface, an environment, or the sentence alone. A scene lasts 2 to 20 seconds and leaves time to read: at least 1.8 s plus 0.16 s per word.

## Text stands on the clean ground of the brand

The sentence sits in its own box on the brand's paper colour. **Never on a band, a veil or a gradient laid over an image**: no key puts text over a picture, and no box of the layout lies over another.

## Moving type

- **Word by word**, each word 0.16 s after the one before. One sentence per scene, 18 words at most.
- **At most eight words on a line.** The engine sets the largest type that fits the box, narrowing the measure before shrinking the type, and counts the words per line in the browser, in every language.

## The layout, per format

Boxes in percent of the frame (x, y, width, height); the outline prints them per scene and per format.

| Format | Caption | Beside it | The sentence alone |
|---|---|---|---|
| 16:9 | left: 6, 12, 36, 76 | right: 46, 13, 48.5, 76 | 12, 20, 76, 60 |
| 1:1 | top: 7, 6, 86, 24 | below: 7, 36, 86, 58 | 9, 20, 82, 60 |
| 4:5 | top: 7, 5, 86, 22 | below: 7, 32, 86, 62 | 9, 22, 82, 56 |
| 9:16 | top: 8, 8, 84, 20 | below: 6, 33, 88, 58 | 8, 26, 84, 44 |

**Recomposed, never shrunk.** 9:16 keeps its top 8 percent and bottom 9 percent clear of a platform's controls. A desktop screen in 9:16 needs **its own stage** (`interface.portrait`: a `panel` or `phone` screen built for the tall frame); the 16:9 stage scaled down is refused. In 1:1 the pane is short: fewer blocks, or the audit refuses the block that falls outside.

## The interface is the real one, rebuilt from tokens

Screens are the engine's wireframe blocks wearing the brand's colours, radius and embedded fonts. No screenshot, no image block, no generated interface: a finished-looking interface that does not exist is the failure this mode was written against. Invented people, never real data.

## Cursor

- It appears at rest, away from its first target, then travels 0.4 to 1.5 s, eased, resting 0.2 s between moves. On a phone it is a touch dot.
- **A click lands on a named block** and ripples; the screen answers in the next step.
- A path that leaves the interface, or a target not on the screen at that time, is refused.

## Camera

Slow, and only for legibility. A move takes 0.8 to 4 s, zooms to 1.6 at most and stays inside the pane. One move every 3 seconds of scene at most, never while the cursor travels or text is typed; the last returns to 1, and the result is held for at least 1 s.

## Environments and generated images

An environment is a `photo`, a `recording` the owner supplied, or a `rendering` from a media generation service, by batch, with the owner's yes (`references/media-generation.md`). **Generated images are for environments only** (light, a room, a site), never for the interface. In a film they are credited **once, by one line on the closing** ("Images generated", in the film's language, the engine's own words), not by a tag on each image. Ambient video is re-encoded all-intra before the page seeks it.

## The stamp

It follows the state of the features a scene shows and has no key: `planned` gives "Concept", `in build` or `merged` "Coming soon", `released` none. It has its own strip above what the scene shows, on every frame. Where the brief bars features not released, the scene leaves.

## The closing

The mark and the name drawn letter by letter, then **one line** (the brief's call to action, 12 words at most), then **the contact**: a bare domain, a mailbox or a phone number, with no scheme and no `www`. The complete logo is held at least 1.5 s. **A clip takes its ending from the moment the logo is complete** and keeps it to the last frame.

## Checks for this file

Print each line as PASS or FIX with what is missing.

- [ ] One sentence per scene, on the brand's clean ground; none over an image.
- [ ] Eight words a line at most, in every language and format, seen on the contact sheet.
- [ ] 16:9 caption left, interface right; taller formats caption on top; a desktop screen in 9:16 has its own stage.
- [ ] Interfaces built from blocks and tokens; generated images only as environments, credited once on the closing.
- [ ] Clicks on named blocks; one camera move at a time, the last back to 1; the stamp where a feature is not released.
- [ ] The closing: logo, one line, contact; every clip ends on the complete logo.
