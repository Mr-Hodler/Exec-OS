# Clips: one feature, one job, ten seconds

Read when the mode is Clip, or when a scenario of a demonstration or a walkthrough of a prototype is rendered to video: before writing the shot list, choosing aspects, rendering, or handing a clip to marketing. The keys are in `references/data-schema.md`.

## What a clip is

A scenario with a camera and no panel beside it. The page is one frame of a fixed aspect: the stage fills it, the caption is a lower third, the state of the feature is stamped in a corner, and an end card closes it. It plays once and holds on the end card, or loops. It is watched without sound, in a feed, by someone who did not ask for it: what is not understood in the first two seconds is not watched.

## Before writing

1. **The one sentence it must leave.** "You can hand a shift to a teammate in two taps." If it needs "and", it is two clips.
2. **The job, in the user's words** (`job`): when, what they want, so that what. It comes from a use case of Founder-OS `product-design` or from the release highlight `product-manager` proposes, confirmed by the owner. It is not drawn on the frame: it is what the clip is checked against.
3. **The feature and its state**, read at the code host or the tracker today (`references/sources-and-connectors.md`). The state decides the stamp and what may be claimed.
4. **The channels**, so the aspects. One clip per aspect.

## The four beats

The engine refuses a clip that does not have them.

| Beat | What it does | Rule |
|---|---|---|
| **Opening frame** | sets the context: where the user is, what they are about to do | the first step is at 0 with the stage and a caption; the action starts 0.3 to 1.5 s in |
| **Action** | the cursor does the job: it travels, clicks, types | on a screen, at least one cursor that travels or one typed text; on another stage, a step that changes it |
| **Result** | what the user now has, held still | nothing moves for at least 1.5 s before the end card |
| **End card** | the product's name, one line naming the feature in the user's words, the stamp | 1.5 to 5 s; the line is 12 words at most |

Total 6 to 30 seconds. Ten is the target: an opening of one second, five to six of action, two of result, two of end card.

## The shot list

Write it as a table before the data: time, what the viewer sees, what moves, the caption. Then each row is a step.

- **Three to five actions.** A click, a typed word, a screen change, a result. A feature that needs nine actions to show is shown from its third screen, with the opening frame saying where we are.
- **Captions are lower thirds of seven words at most** (the engine counts). They say what the user gets, not what the cursor does: "Only Ana's tasks stay", not "Type a name in the filter". Three or four in a clip. The opening caption names the situation.
- **One thing moves at a time.** The cursor travels, then the screen answers. A camera move and a screen change in the same step read as noise.
- **Real words on the stage** wherever the viewer's eye will land; invented names and amounts, never a real person's.

## Cursor, typing, highlight

- Place the cursor in the opening frame, at rest, away from its first target: it then travels instead of appearing on the button. On a phone frame it is a touch dot, elsewhere a pointer.
- A travel takes 0.5 to 0.8 s; a click ripples for half a second. Leave a second between a click and the next travel.
- The screen answers a click in the **next** step, 0.2 to 0.4 s after the ripple starts, as a real product would.
- Typed text is short: a name, a number, three words. It is typed at reading speed by the engine; a long sentence is a clip about typing.
- A ring (`highlight`) shows what to look at when the result is small on the frame. One ring at a time, removed when the eye should move on.

## Camera

- The camera is for legibility, not for drama. Zoom when the thing that matters is smaller than a sixth of the frame; otherwise leave it at 1.
- Zoom between 1.2 and 1.6. Above 2 the frame loses its context and the viewer loses the place.
- A move takes 0.8 to 1 s and is eased by the engine. At most three moves in ten seconds, and the last one returns to 1 so that the result is seen whole.
- Never move the camera while text is being typed or a screen is sliding.

## The end card and the stamp

The end card carries the product's name as a wordmark, the line (`end.line`) and the stamp. The line names the feature as the user would ask for it ("See one person's tasks in a keystroke"), not as the roadmap calls it.

| State of the feature | Stamp, on every frame and on the end card | What may be said around the clip |
|---|---|---|
| `released` | none | it is available, in the release named |
| `merged`, `in build` | "Coming soon" | it is coming; no date unless the owner of the dates gives one |
| `planned` | "Concept" | this is a direction being explored; nothing is promised |

The words of the stamp are the engine's, in the language of the page. They cannot be translated, renamed or removed from the data, and the interface the renderer uses hides the controls, never the stamp.

## Aspects, one per channel

| Aspect | Rendered at | Where it goes | What changes in the writing |
|---|---|---|---|
| `16:9` | 1920x1080 | a site, a deck, a video platform, a desktop feed | a desktop frame fits; two devices fit side by side |
| `1:1` | 1080x1080 | most feeds | one device; the hardware stage reads well here |
| `4:5` | 1080x1350 | feeds that favour height | one phone, or a desktop frame with a zoom |
| `9:16` | 1080x1920 | stories and short vertical video | one phone; captions sit higher, clear of the platform's own controls |

The same steps rarely serve two aspects unchanged: a camera move tuned for `16:9` cuts a phone in `9:16`. Copy the data file, change `aspect`, look at six frames, adjust the camera and the captions. Which channel gets which aspect is the channel plan of Founder-OS `marketing-ops`.

## Rendering

```
python3 -B scripts/render_clip.py product-clip-<feature>-<aspect>.html <folder> --register clips.json
python3 -B scripts/render_clip.py <page>.html <folder> --formats mp4,gif,poster --size 1080 --fps 30
python3 -B scripts/render_clip.py product-demo-<slug>.html <folder> --scenario <id> --from 0 --to 20 --aspect 16:9
python3 -B scripts/render_clip.py product-proto-<slug>.html <folder> --flow <id> --variant <id>
```

- The renderer opens the page in a headless browser with the network off, hides the controls, and asks the page for the frame at each time through its one interface. The page computes every position from the time, so the same page gives the same frames on the same machine: the digest printed at the end is compared between two runs.
- It writes an MP4 (H.264, yuv420p, faststart: plays everywhere), a WebM, a GIF with a palette computed from the clip and a size cap (it is made smaller until it fits), and a **poster**: the frame at the result, just before the end card. The poster is the still of the kit and the thumbnail of the post.
- It needs two things on the machine, a headless browser driver and a video encoder. It names what is missing in one line and how the operator installs it, and never installs anything. With no encoder it leaves the numbered frames and prints the exact commands.
- It refuses a page that is not a file on disk, an output through a link, and a page that asks for anything beyond itself.
- `--scenario` renders one scenario of a demonstration the same way: the stage alone, its caption as a lower third, its status in a corner, the decision card when it comes.
- `--flow` with `--variant` renders one walkthrough of one variant of a prototype: the device alone, each step's caption as a lower third, the variant's status in a corner, and the stamp its `built today` row requires, which nothing hides. A walkthrough is a timeline the page lays out by running it, so two renders give the same frames. The frame is `9:16` for a phone and `16:9` otherwise, unless `--aspect` says so. It is not a clip of a feature: it gets no row in the register, and a walkthrough declared not applicable on a variant cannot be rendered there. Meant for a post, its captions follow the rule of seven words; the rendering of a way that was not chosen stays internal.
- The page of a clip has a light and a dark theme, switched among its controls (`c`); the render uses the one the page opens in.
- Fonts are the machine's: a product's own typeface shows only where it is installed on the machine that renders. Say which face the render used.
- Text is not burnt in twice: the clip has no subtitles track and no sound. Music, voice and platform captions are added by whoever posts, in their own tool.

## After rendering

Watch the file. Then look at six frames spread over it and answer, for each: is the cursor where the eye expects it; is the text legible at the size of a phone; is the stamp there; is anything cut by the frame. Read the duration, the size and the frame rate from the file. Write the row in the register (`--register`), and hand over the kit: clip, poster, data file, facts sheet.

## What makes a clip dishonest

A clip is the most quotable thing this skill makes, and the easiest to stretch. Each line below is a FIX in the independent pass.

- **A feature shown as shipped when it is not.** The state is whatever was read at the source on the day; a stamp is never avoided by calling a merged feature released, by cropping the corner, or by posting the poster without it.
- **A screen that never existed, presented as the product.** A wireframe says wireframe; a design frame is a design; a generated image is a rendering, tagged on its face. A frame retouched after capture is a rendering.
- **A result the product does not produce.** The result frame shows what the build or the design shows for that input: no number made rounder, no list made shorter, no step skipped that the user must take.
- **A speed the product does not have.** A wait the user really faces (an upload, an approval by someone else, a delivery) is said in a caption, not cut.
- **A figure with no source** in a caption or on the end card: the engine refuses it unless the clip carries its source or says `estimate` or `simulated`.
- **A real person's data** on a screen, or a customer's name or logo without the consent recorded in this run.
- **A stale clip left in circulation.** When the state, the release or a source changes after the render, the register says so, and marketing is told with the reason.
