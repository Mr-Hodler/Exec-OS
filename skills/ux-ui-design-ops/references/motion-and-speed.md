# Motion, and speed by cause

**Read this before** adding, keeping or judging an animation or a transition. Gestures and interrupted motion: `gestures.md`. A slow screen and its loading: `loading-and-speed.md`. Every duration and curve is a default, for where the project has no motion token or decision (`design-system-rules.md` §7).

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
- One small set of durations and one curve, as tokens; where the product has gestures, one spring beside it (`gestures.md` §1). A missing one is proposed in `system-gaps.md`, never typed into a screen.

## 3. How it moves

| Rule | Check |
|---|---|
| **Ease out for what enters**: a quick start, a soft landing. Never a slow start on a response to the person. What a finger releases may land with a spring | record the screen and step through it: the first frame after the press already moves |
| **Animate position, scale and opacity. Never layout**: width, height, margins, offsets. A group that opens appears at once, or fades. Blur and masks stay still too: public guidance is split, and this is the safer default | the animated properties, listed from the styles |
| **Motion starts at the control that caused it.** A menu grows from its button, a panel from its edge | each overlay opened: where does it come from? |
| **Named properties, never "everything"** | a catch-all transition searched in the styles |
| **Motion never blocks input.** The person can act before it ends | type or click during the motion |
| **Effects on pointer only for a fine pointer.** On touch nothing depends on hovering, and nothing stays lit after a tap | on a phone: whatever a hover reveals is reached another way |
| **Reduced motion means gentler, never missing feedback.** A movement becomes a fade or an instant change; progress, confirmation and state remain | with the system setting on, every action still answers |

A motion triggered again continues from where it is, and state never waits for a motion to end: `gestures.md` §2. The "Keyboard and motion" section of the screen spec lists each motion: what moves, its purpose, its duration token.

## 4. Speed, by cause

`loading-and-speed.md`: the causes of a slow screen, each with its fix, and the indicator of loading. Two of its rules stay in sight here: **an answer at once is never a result shown as done**, and an indicator waits its delay, so it never flashes.

## 5. Who measures

`motion_check.py` of `app-quality-ops` reads what the browser computed: a duration over the project's ceiling, a catch-all transition, an animated layout property, an endless animation; then, with reduced motion on, what still moves, and whether a listed element still appears (`app-quality-ops/references/craft-checks.md`). **It does not see**: a motion a script draws frame by frame; a transition that exists only inside a state, on an element nobody listed; keyframes in a stylesheet from another host; the purpose, the curve, the origin; whether input is blocked; whether the exit is shorter than the entrance; whether a frequent action should move at all. Those are looked at, on a recording stepped frame by frame: green is not proof.

## Checks for this file

- [ ] Every motion passed the gate: not a frequent or keyboard action, a named purpose, no loop, no choreography on load in a work tool.
- [ ] Durations from tokens, or the defaults said as defaults; exits shorter than entrances.
- [ ] Only position, scale and opacity animated; no catch-all transition; a spring only on the release of a gesture.
- [ ] Reduced motion tried: every action still answers. On a phone, nothing depends on hovering.
- [ ] What `motion_check.py` cannot see was looked at; slowness and loading as `loading-and-speed.md`.
- [ ] A default of this file applied only where the project has no token or decision.
