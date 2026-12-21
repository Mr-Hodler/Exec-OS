# Film: the intake, the outline and its gate

**Read this before** asking the first question of a film, writing its outline, showing it to the owner, or deciding which films, clips, formats and languages are rendered. The grammar of a scene: `references/film.md`. The commands and the checks: `references/film-engine.md`.

## The order

Intake, the outline, **the owner's yes**, then assets and render. No image is generated, no music chosen and no frame rendered before the outline is approved: a film started from its assets was rejected.

## Three blocking questions

Asked once, with the rest of the intake. Without them there is no outline.

1. **Which campaign brief does the film serve?** The one-page brief of Founder-OS `marketing-ops`, by path. It must be `approved` before a render; a `draft` brief allows the outline only. No brief: stop and name `marketing-ops`; this skill writes none.
2. **Which audience, one per film?** By name and ICP id, as the brief's `Audience` writes them.
3. **What must not be shown?** A closed list: `prices`, `names`, `group`, `real data`, `unreleased features`. Barring names or the group needs the exact names (`forbidden`). The brief's `Do not show` is the floor: the owner may bar more, never less.

## What is read, never asked

| Field of the outline | Read from | Becomes |
|---|---|---|
| Audience, sentence to leave | the brief: `Audience`, `Sentence to leave`, word for word | `films[].audience`, `films[].sentence` |
| The hook and every pain, ranked | "What hurts" on the audience's page of the value proposition by customer type (`icp-ops`), with the register's ICP id | `films[].pains`; `rank` 1 hurts most |
| The USP of each scene | "What we offer" on the same page | `usps[]` |
| The state of each feature shown | the code host or the tracker, the repository's screen map and product model, read now | `features[]`: `state`, `source`, `read_on` |
| Formats, languages, lengths, call to action | the brief: `Formats`, `Languages`, `Duration`, `CTA` | `brief.formats`, `.languages`, `.duration`; `films[].cta` |
| What is barred | the brief: `Do not show`, and the third answer | `brief.do_not_show`, `brief.forbidden` |
| Colours, type, the name as written | the brand system and its tokens | `brand` |

The brief's fields are read **by name**: a missing or renamed one is a broken hand-off, reported to `marketing-ops`. A pain or an offer missing on the page is a gap for `icp-ops`.

**Several audiences in one brief.** Each field that differs holds one line per audience, `audience: value` (`Shift leads: A shift is handed over in two taps`); the data carries one film per audience. One brief per audience is one data file per brief.

## The outline: one table, which becomes the data file

Per film, one row per scene:

| Column | Holds |
|---|---|
| Seconds | from, to |
| What is seen | an interface and what happens on it, an environment, or the sentence alone |
| On-screen text | the one sentence, per language of the brief |
| USP shown, pain answered | from the audience's page; the pain with its rank; the hook has no USP |
| Feature, state, read on, source | every feature the scene shows |
| Stamp | what the state requires |

Above it: the brief, what is barred, the sentence to leave, the pains with their sources, the closing. Below it: the layout per scene and per format, and the clips. `render_film.py --outline` prints all of it from the data: the table the owner reads is the data, not a copy.

## The rules, each refused by the engine

- **Scenes go in the order of what this audience values**, not in the order of the product: the rank of the pain answered never goes back up.
- The first scene is the hook and names a pain. Every later scene names its USP.
- **At most one scene with no pain.**
- **A scene with a feature that is not released carries the stamp, or leaves**: the stamp is automatic; where the brief bars features not released, the scene is refused.
- One audience per film; 3 to 12 scenes.
- No text, screen or frame holds a barred name. **Where prices are barred, every text and every frame is also searched for an amount of money**: a currency sign or code beside a number.

## The gate

1. Write the data and print the outline: `python3 -B scripts/render_film.py <data>.json --outline outline.md`. It ends with a digest.
2. **Show the outline to the owner and wait.** The yes is the owner's, in this run; the skill never records its own.
3. Record it in the data: `"outline": {"approved_by": ..., "approved_on": ..., "digest": ...}`.
4. A change to a scene, a sentence, an order, a pain, a USP, a state, a format, a language or a length changes the digest, and the engine refuses to render until the outline is shown again. Reading a state again on a later day does not.

## Variants

- **A film per audience**, from one library of scenes, ordered by its own pains; a sentence may be reworded for it.
- **A 15 second clip per USP, cut from each audience film** where that USP appears: its scenes, then the closing from the complete logo.
- **Formats and languages are the brief's, never all by default.** `--film`, `--lang` and `--aspect` only narrow them.

## Checks for this file

Print each line as PASS or FIX with what is missing.

- [ ] The three blocking questions answered; the brief named by path, with its status.
- [ ] Pains and USPs read from the audience's page with the ICP id, each with source and date; none written here.
- [ ] Every feature state read at its source within 7 days of the render.
- [ ] Scenes in the order of the pains; one scene at most with no pain; unreleased features stamped or out.
- [ ] The outline shown to the owner; the yes recorded with the digest; nothing rendered before it.
- [ ] One film per audience; clips cut from the films; only the brief's formats and languages.
