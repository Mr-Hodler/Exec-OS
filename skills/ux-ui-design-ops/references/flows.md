# Flows

**Read this before** the Flow mode, and before a screen is specified for a path that has no flow file yet. A flow is the path of one role through one task, with every branch, error and way back. Its file: `flow-file.md`.

## 1. Before drawing

1. **Read first**: the decisions register, the use cases and the user journey of Founder-OS `product-design`, the design system, feedback, technical limits. The journey is the entry: it is not redone and no new use case id is minted. The user journey, never the customer journey: who uses is not always who buys.
2. **Open the real product and do the task**, with real clicks, before proposing anything.
3. **Write the task in one sentence**: who, in which situation, wants what, and how they know they are done. If it does not fit, it is two tasks and two flows.
4. **Find the person's level.** Steps follow how the person divides the matter, not how the tables are made.

## 2. Rules, each with its check

| Rule | Check |
|---|---|
| **Every action has a visible outcome in every condition.** For each: who sees it, what happens signed out, what happens with no data | each action tried signed out and with no data: none does nothing, none points to a place that does not exist |
| **Intent survives the interruption.** Sign-in, consent, verification and payment return to the starting point with the action done and confirmed | start the action signed out: after signing in the person is on the same screen and the action is done |
| **Outside services are part of the flow.** Their error pages (an expired link, a refused payment) keep the language and the brand and offer a way on | open an expired link: same language, same brand, a control that leads on |
| **The label and what opens use the same words** | the title of each panel or form equals the control that opened it |
| **Light actions happen in place**: the screen says so, state changes, no question | the person stays on the page and the control shows the new state |
| **Counters and steps come from the real state**, never from a separate list | complete a step and reload: the count agrees with the items |
| **The landing page depends on the role** | each role signs in and lands on its own start |
| **Nothing unconfirmed is shown as done.** Draft, sending and sent look different | cut the network and act: the screen says not saved |
| **"No result" is an answer of the flow**, never a not-found page | look up something that does not exist: the same screen answers |
| **One branch per role** when roles see different things | each role of the project file has its branch, or is named as not concerned |
| **The happy path alone is an unfinished flow** | `scripts/check_flows.py` passes |

## 3. What a complete flow answers

Where the person enters, a direct link included. What is needed first. What happens when a value is missing, the network drops, the permission is not there, someone else changed the same thing. How the person goes back without losing anything. What remains when they resume tomorrow. How they know they are done. How a dangerous action is confirmed and undone. What comes next. These are the mandatory questions of `flow-file.md` §2, each answered, or `not applicable` with its reason.

## 4. Measure

Count the steps, the fields and the decisions before the result. **A field without a reason comes out.** The count stays in the flow file, so the next version is compared with it.

## 5. Other channels

An email, a notification, a printed page, a page embedded in another site: each is a step of the flow when a person passes through it. Same names, same language, same brand, and a link that returns to the right step.

## 6. From flow to screens

1. The flow lists its screens. Each gets a spec (`screens-and-states.md`), or names the existing one it changes.
2. Every "If it goes wrong" of the step table becomes a state of a screen.
3. Every action of the step table is an action of a screen spec, for that role and state: `scripts/actions_diff.py` compares the two with what the application shows (`deliverables.md` §4).
4. Once built, the flow is walked whole with real clicks, as each role, on desktop and phone. A flow not walked is counted so in the closing line.
5. A critical flow (money, a commitment, the first use) is prepared for a test with three to five outside people (`fix-loop.md` §7).

## Checks for this file

- [ ] Sources read and the task done in the real product before the first diagram.
- [ ] One sentence per task, one file per flow, one branch per role.
- [ ] Every rule of section 2 checked, each action tried signed out and with no data.
- [ ] Steps, fields and decisions counted; every field with its reason; other channels listed.
- [ ] Every wrong turn is a state of a screen; every action is in a screen spec.
- [ ] The flow walked whole as each role, or counted as not walked.
