# Gestures, and motion that is interrupted

**Read this before** specifying or judging anything dragged, swiped or pulled, on the web or in a native application, and any motion that can be triggered again before it ends. It extends `motion-and-speed.md` §3. Every threshold, duration and curve is a token of the project; a missing one is proposed in `system-gaps.md`, never typed into a screen.

## 1. Gestures

| Rule | Check, on a touch screen |
|---|---|
| **The element follows the finger one to one.** No lag and no easing between the finger and what it holds | drag slowly, then fast: the element stays under the finger |
| **Dismiss on distance or on speed.** Far enough, or a short quick flick: either closes | a long slow drag; a short flick |
| **Reversing cancels.** Nothing is committed before the release; moving back returns it | drag out, drag back, release: nothing changed |
| **The exit runs along the entry axis.** What came up from the bottom leaves towards the bottom | each sheet and panel, opened then dismissed |
| **An interrupted drag returns to rest.** A second finger, a call, the pointer leaving the window: the element settles open or closed, never between | start a drag, then change application |
| **A gesture is never the only way.** A visible control does the same, and whatever is dragged can be done without dragging (`accessibility-and-speed.md` §1, criterion 2.5.7). On a native platform the standard gestures keep their meaning (`native-apps.md` §2) | keyboard only, then single taps only: every result of a gesture reached |
| **A swipe acts at once only on rung 1** of `dangerous-actions.md` §1 | each swipe that deletes or sends |

**The spring of a gesture.** What the finger releases may land with a spring that carries the finger's speed: it is the one curve allowed beside the ease out of `motion-and-speed.md` §3. It settles without bouncing back and forth, and it is a token. Under reduced motion it becomes a fade or an instant change.

## 2. Motion triggered again

| Rule | Check |
|---|---|
| **A motion triggered again continues from its current value.** It never restarts from the beginning, and never jumps to the end first | open and close a panel five times, quickly |
| **State never waits for an animation to end.** The state changes at once, for the data and for assistive technology; the motion follows. No code waits for "the animation ended" to do the real work | act, then at once act on the result, by keyboard: it works before the motion ends |
| **One entrance per container.** When a panel enters, what it holds does not enter again piece by piece | open a panel and count what moves |

Motion never blocks input (`motion-and-speed.md` §3).

## 3. Before a motion is removed or changed

Taking a motion away can break what leaned on it. Three things are searched first:

1. **The hidden start state.** An element that begins invisible or displaced and waited for the motion to show it: without the motion it stays hidden.
2. **Code that waits for its end**: an end event, or a timer of the same length, that changes the state, closes or removes.
3. **Focus timed after it**: focus moved by a timer or at the end of the animation must still move.

Check, after the change: the element appears, the state changes, the focus lands, with the keyboard only and under reduced motion. In Fix loop this is part of the group that removes the motion (`fix-loop.md` §4).

## 4. Who measures

- `motion_check.py` of `app-quality-ops` reads durations, catch-all transitions, animated layout, endless animations and reduced motion, and with `motion.appear` proves that an element still appears when its motion is reduced (`app-quality-ops/references/craft-checks.md`).
- **It sees no gesture**, no motion a script draws frame by frame, no purpose, curve or origin, and not whether input is blocked.
- A gesture is tried by hand on a touch device. Tried with a pointer only, the reply says so.

## Checks for this file

- [ ] Each gesture: follows the finger, dismisses on distance or speed, cancels on reversing, exits along its entry axis, rests when interrupted.
- [ ] Every result of a gesture reached by a visible control and by keyboard.
- [ ] A spring only on the release of a gesture, as a token, settling without bounce.
- [ ] Motion triggered again continues; state never waits for an animation; one entrance per container.
- [ ] Before a motion was removed: hidden start state, code waiting for its end, timed focus, each searched.
- [ ] Gestures tried on a touch device, or said tried with a pointer only.
- [ ] A default of this file applied only where the project has no token or decision.
