# Loading, and speed by cause

**Read this before** specifying a loading state, adding an indicator of progress, or fixing a screen that feels slow. The thresholds are in `accessibility-and-speed.md` §4; here are the causes. **Every delay and duration is a default, for where the project has no token or decision** (`design-system-rules.md` §7).

## 1. Symptom, cause, fix

| Symptom | Cause | Fix | Seen in |
|---|---|---|---|
| **The page jumps while it loads** | images and late blocks with no reserved size | every image carries its dimensions; room is kept for what comes late | Cumulative Layout Shift |
| **The main content comes late** | images heavier than their place; everything loaded at once | each image at the size of its place; what is in view first, the rest as it is approached | Largest Contentful Paint |
| **Text comes late, or shifts when its font arrives** | web fonts: many files, text hidden until they load, a fallback of other proportions | only the weights in use; the text shown at once in a fallback of close proportions; the font of the first screen first | both of the above |
| **The page is slow though its own content is light** | third-party scripts, loaded before the content | each one listed with what it is for and who asked for it; loaded after the content, or at the action that needs it. Removing one is the owner's decision | the list of requests |
| **Input lags on an ordinary phone** | the weight of scripts: every view ships the code of all | each view loads what it uses, the rest as it is approached | Interaction to Next Paint, on a slow device |
| **A blank wait** | nothing is shown until everything is ready | the first useful value as soon as there is one; otherwise a skeleton in the final shape, after the delay of section 2 | the screen at one second, on a slow network |
| **The list freezes** | every row is rendered | paged or virtualised (`tables-and-charts.md` §3) | the fixture of ten thousand rows |
| **Input feels dead** | the control waits for the server before it answers | it answers at once, in its in-progress look, and reconciles after: confirmed, it becomes done; refused, it returns to what it was, says why, and keeps what was typed | Interaction to Next Paint; then the network cut |

**An answer at once is never a result shown as done.** Until the server confirms, the screen shows sending (`interaction-rules.md` §6).

## 2. The indicator

| Rule | Check |
|---|---|
| **The control answers at once; the indicator waits.** The pressed control changes to in progress from the first press (`forms.md` §3). A spinner or a skeleton comes after a delay | press on a fast network: the control changed, no indicator flashed |
| **The delay is a default range, from 150 ms to about one second.** Public guidance gives several figures and does not agree. **The short end, 150 to 300 ms**, is for the answer to a press, shown on the control: later than that, the press reads as not received. **The long end, about one second**, is for a skeleton or an indicator of a whole view: sooner, it flashes on every fast answer and becomes noise. The project keeps one token for each | the same action on a fast and on a slow network |
| **Once shown, it stays a minimum time** (a default: a few hundred milliseconds, as a token), so it never flashes | an answer that arrives just after the indicator |
| **The button keeps its label.** In progress is shown beside the words, or by a changed word, and the width does not change. Never a spinner in place of the label | press: the control still says what is running |
| **Progress is never invented.** A bar shows counted progress. Where it is not known: an indicator with no measure, and words on what is happening. Never a bar that advances on a timer | cut the network midway: the bar stops |
| **A long wait says what is happening**, and whether the person may leave and come back | a wait of ten seconds |

The loading state of each screen says what appears first (`screens-and-states.md` §2).

## 3. The measure

`app-quality-ops/references/performance.md`, on a slow network, at the phone width. A measure on the test copy is not the 75th percentile of real page views: the line says which it is.

## Checks for this file

- [ ] Each slow screen named by its cause; images with dimensions; fonts and third-party scripts listed.
- [ ] The control answers at once, never shown as done before it is confirmed; no indicator flashes; once shown it stays its minimum time.
- [ ] The delays are tokens, or the default range said as one, with the end chosen and why.
- [ ] Buttons keep their label and width; no progress invented.
- [ ] Speed measured on a slow network at the phone width, or said not measured.
- [ ] A default of this file applied only where the project has no token or decision.
