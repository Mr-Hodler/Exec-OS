# Motion, and speed by cause

**Read this before** adding, keeping or judging an animation or a transition, and before fixing a screen that feels slow. The thresholds of speed are in `accessibility-and-speed.md` §4; section 4 here extends them with the causes. Every duration is a default, where the project has no motion token (`design-system-rules.md` §7).

## 1. The gate: should it move at all

1. **Frequency.** An action done many times a day, or driven by the keyboard, is not animated: the result is simply there. What pleases the first time is a wait the hundredth.
2. **Purpose.** Every motion has one, named: it **shows where something came from**, or went; it **confirms an action**; it **keeps continuity** while the view changes. With no purpose it goes, unless the approved design has it (`screens-and-states.md` §1).
3. **No choreography on page load in a work tool.** The content is there. A page that sells may have one short entrance.
4. **Nothing loops** unless something is really live or in progress.

**Taking a motion away never takes the feedback away.** The state still changes, at once (`screens-and-states.md` §3).

## 2. Durations

| What moves | Default |
|---|---|
| A press, a switch, a change on pointer | about 100 to 160 ms |
| A menu, a tooltip | 150 to 250 ms |
| A dialog, a panel, a change of page | 200 to 500 ms; above 300 only for a surface as large as the page |

- **Interface motion stays under 300 ms by default.**
- **The exit is shorter than the entrance.**
- One small set of durations and one curve, as tokens. A missing one is proposed in `system-gaps.md`, never typed into a screen.

## 3. How it moves

| Rule | Check |
|---|---|
| **Ease out for what enters**: a quick start, a soft landing. Never a slow start on a response to the person | record the screen and step through it: the first frame after the press already moves |
| **Animate position, scale and opacity. Never layout**: width, height, margins, offsets. A group that opens appears at once, or fades | the animated properties, listed from the styles |
| **Motion starts at the control that caused it.** A menu grows from its button, a panel from its edge | each overlay opened: where does it come from? |
| **Named properties, never "everything"** | a catch-all transition searched in the styles |
| **Motion never blocks input.** The person can act before it ends | type or click during the motion |
| **Effects on pointer only for a fine pointer.** On touch nothing depends on hovering, and nothing stays lit after a tap | on a phone: whatever a hover reveals is reached another way |
| **Reduced motion means gentler, never missing feedback.** A movement becomes a fade or an instant change; progress, confirmation and state remain | with the system setting on, every action still answers |

The "Keyboard and motion" section of the screen spec lists each motion: what moves, its purpose, its duration token. Motion is checked by hand, and said so (`accessibility-and-speed.md` §2).

## 4. Speed, by cause

| Symptom | Cause | Fix | Seen in |
|---|---|---|---|
| **The page jumps while it loads** | images and late blocks with no reserved size | every image carries its dimensions; room is kept for what comes late | Cumulative Layout Shift |
| **The main content comes late** | images heavier than their place; everything loaded at once | each image at the size of its place; what is in view first, the rest as it is approached | Largest Contentful Paint |
| **A blank wait** | nothing is shown until everything is ready | once the wait passes about a second: a skeleton in the final shape, or the first useful value. Under that, nothing: a skeleton that flashes is noise | the screen at one second, on a slow network |
| **The list freezes** | every row is rendered | paged or virtualised (`tables-and-charts.md` §3) | the fixture of ten thousand rows |
| **Input feels dead** | the control waits for the server before it answers | it answers at once, in its in-progress look, and reconciles after: confirmed, it becomes done; refused, it returns to what it was, says why, and keeps what was typed | Interaction to Next Paint; then the network cut |

- **An answer at once is never a result shown as done.** Until the server confirms, the screen shows sending (`interaction-rules.md` §6).
- The measure is `app-quality-ops/references/performance.md`, on a slow network, at the phone width.

## Checks for this file

- [ ] Every motion passed the gate: not a frequent or keyboard action, a named purpose, no loop, no choreography on load in a work tool.
- [ ] Durations from tokens, or the defaults said as defaults; exits shorter than entrances.
- [ ] Only position, scale and opacity animated; no catch-all transition.
- [ ] Reduced motion tried: every action still answers. On a phone, nothing depends on hovering.
- [ ] Each slow screen named by its cause; images with dimensions; a skeleton only past about a second.
- [ ] Input answers at once, never shown as done before it is confirmed.
