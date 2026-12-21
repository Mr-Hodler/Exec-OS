# Film: the engine, its checks and the kit

**Read this before** running `scripts/render_film.py`, reading one of its refusals, looking at a contact sheet, or handing a film and its clips to marketing. The outline and its gate: `references/film-outline.md`. The grammar: `references/film.md`. The keys of the data file: `references/data-schema.md`, section Film.

## What it is

The renderer of the fifth mode, built on `scripts/build_demo.py`: its reader, its feature object, its wireframe blocks, its own words for the stamps. It needs `playwright` with its Chromium, and ffmpeg with ffprobe; `scripts/preflight.py` says what is missing and installs nothing.

## Running it

```
python3 -B scripts/render_film.py product-film-<slug>.json --outline outline.md
python3 -B scripts/render_film.py product-film-<slug>.json --check-only --brief <brief>.docx
python3 -B scripts/render_film.py product-film-<slug>.json <folder> --brief <brief>.docx --register clips.json
python3 -B scripts/render_film.py product-film-<slug>.json <folder> --film <id> --lang it --aspect 9:16
python3 -B scripts/render_film.py --selftest <empty folder>
```

- `--outline` prints the outline and its digest; the gate is not asked for, and a draft brief is accepted.
- `--check-only` runs every check, the browser's included, and renders nothing. With `--register` it first lists the stale rows.
- `--brief` holds the data to the brief, field by field, by name: a `.docx` whose body is the two-column table, or that table as `.md`.
- Fonts, the mark, environments and music sit in `<data file name>-assets`.
- **Nothing is overwritten silently.** A file of an earlier render, an earlier outline file or the kit of another outline stops the run; `--replace` renders again and says what it replaces. A run of another part of the same outline adds to the kit that is there.
- The same data gives the same frames; the kit records their digest.

## The checks, before anything is delivered

| Check | Refused when |
|---|---|
| The gate | the outline has no recorded yes, or changed since |
| The brief | a field read by name is missing; audience, sentence, a format, a language, a length or what is barred differs; the brief is a draft |
| Feature states | a state was **read more than 7 days before the render** |
| The stamp | a scene with a feature not released lacks it on a frame, or it lies over something |
| The brand name | a text or a frame writes it otherwise than the brand system: another case, a space, a hyphen |
| Colours and fonts | a colour on a frame is not a token; a font is not an embedded file |
| Text in its box | in any language and format: a word outside its box, over eight words on a line, a box not where the layout says, a block outside its screen, type under 9 px |
| What is barred | a barred name in a text or a frame; with `prices`, an amount of money anywhere |
| Formats and languages | a text in a language the brief does not name; a desktop screen in 9:16 with no stage of its own |
| Cursor and camera | a click on a bare point, a cursor that leaves the interface, a camera that moves while something else does |
| The files | frames, size or length differ from the plan; loudness is over 1 LU from -16 LUFS |

**Three errors a film engine has made before, each with its check:**

1. **A doubled percent sign** in a style, left by a string never formatted: invalid CSS the browser drops without a word. The styles are read before the browser opens them, and every box is measured against the layout afterwards.
2. **Ambient video without dense keyframes**: a seek lands on the wrong frame. It is re-encoded all-intra, and the encoder's probe must count as many keyframes as frames.
3. **A clip cut before the logo is complete.** Each cut is checked against the moment the logo completes, and that frame is asked again while rendering.

A refusal is fixed in the data or with the owner, never by weakening the check.

## Look at the contact sheet

One sheet of 20 frames per film, format and language. **Open every sheet** before anything leaves: the checks measure boxes, not whether the sentence reads or the cursor path makes sense. Then watch each file once.

## What is delivered

Per film, language and format the brief names: `<stem>-<film>-<lang>-<aspect>.mp4` with its poster; per USP `<stem>-<film>-clip-<usp>-<lang>-<aspect>.mp4`; the contact sheets; and **the kit**, which adds to the feature kit of the skill:

| In `<stem>-kit.json` | Holds |
|---|---|
| `outline` | who approved, when, the digest; the outline itself is `<stem>-outline.md` |
| `features` | each state with its source and **the date it was read** |
| `music` | title, **licence**, source, date, the loudness target |
| `batches`, `credits_spent` | **what each batch of generated media cost**, who approved it, the total |
| `pieces` | each file: audience, USP, language, format, seconds, loudness, stamps |

The words of the post, the channel and publishing stay with Founder-OS `marketing-ops`. This skill hands the kit over and stops.

## The register

`--register clips.json` writes one row per file beside the rows of the clips, with the `states` and `stamps` as rendered. A row is **stale** when a feature it shows changed state or release: it is reported to marketing with the reason, never re-rendered silently. A changed state also changes the outline, so the owner sees it again.

## Checks for this file

Print each line as PASS or FIX with what is missing.

- [ ] `--check-only --brief` passes on the data that was rendered; `preflight.py` clean.
- [ ] Rendered only what the brief names; each file probed: frames, size, seconds, loudness.
- [ ] Every contact sheet opened; every file watched once.
- [ ] The kit holds the approved outline, the feature states with their dates, the music licence, the credits per batch.
- [ ] Register rows written; stale rows reported with their reason; nothing published.
