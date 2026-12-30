# The flow file

**Read this before** writing or updating a flow file, and before running `scripts/check_flows.py`. One file per flow, in the flows folder named by the project file, updated in place.

## 1. The format

Written in the user's language. English and Italian labels are built into the script; `--labels` adds another language, `--print-labels` shows them.

```
# Flow: <the task in a few words>

- Role: <one role>
- Task: <who, in which situation, wants what>
- Entry: <every place the person comes from, a direct link included>
- Success: <what the person counts as done, and how the screen says so>
- Use case: <the id from product-design, or none>

## Diagram
<the main path and every branch: Mermaid, or an image>

## Steps
| Step | Screen | Sees | Action | State | Outcome | If it goes wrong | Way back |

## Questions
| Question | Answer |

## Measure
<steps, fields and decisions before the result; each field with its reason>

## Other channels
<email, notification, print, an embedded page; or not applicable, with the reason>
```

- **`Action`** holds the name the interface shows. Several in one step are separated by `;`. A step with no action says `none`.
- **`State`** is the state of the object when the action is offered, from `objects` in the project file. Empty means any.
- **`If it goes wrong`** and **`Way back`** are filled on every step.
- A second role that sees something else gets its own file, or its own branch in the diagram and its own rows.

## 2. The mandatory questions

Each has its row in `Questions`. **`not applicable: <reason>` is an answer. An empty cell, a dash, a question mark or a bare "not applicable" is not.**

| Question | The answer says |
|---|---|
| Needed first | what must exist or be true before the first step |
| Not signed in | where the person goes, and that they come back with the action done |
| Data missing | what the screen shows, and that it asserts nothing false |
| Permission denied | what the role sees in place of the action |
| Session or link expired | the page shown and the way on |
| Outside service fails | the same, for each outside service on the path |
| Network drops | what is kept and what the screen says |
| Sent twice | that a second tap or submit changes nothing |
| Goes back | that nothing typed is lost |
| Leaves and resumes tomorrow | what remains, and where the person comes back in |
| Arrives from an outside link midway | which step opens, signed in or not |
| Changes language or device | what follows the person |
| Someone else changed the same item | what the person sees, with their own input untouched |
| Dangerous action | each action of the flow that deletes, overwrites or sends for good: its rung, how it is confirmed and how it is undone (`dangerous-actions.md` §1) |
| Next step | what the person does after success |

A project may add questions of its own through `--labels`. It never removes one: a question that does not concern the product is answered `not applicable`, with the reason, in every flow.

## 3. The check

```
python3 scripts/check_flows.py <flows folder>
python3 scripts/check_flows.py <one file> --lang it
```

It prints one `ok` line per ready flow and one `FAIL` line per problem, then the count: `check flows: files N · ready to become screens N · findings N`. It fails when:

- the header lacks the role, the task, the entry or the success;
- there is no step table, or a step has an empty "If it goes wrong" or "Way back";
- a mandatory question is missing or unanswered;
- the diagram, the measure (it carries a number) or the other channels section is missing or empty.

**A flow that fails is not ready to become a screen.** The script reads the file and nothing else. Whether an answer is true is proven by walking the flow with real clicks (`flows.md` §6).

## 4. Keeping it current

- The file is changed when the flow changes, in the same piece of work as the screens and the texts.
- A decision that changes a flow is in the decisions register first (`decisions-and-owner.md` §4); the file cites it by its number.
- The measure of the previous version stays on one line, so the change is visible: `was: steps 5, fields 4, decisions 2`.

## Checks for this file

- [ ] One file per flow, in the folder of the project file, in the user's language.
- [ ] Header complete; every step with its wrong turn and its way back.
- [ ] Fifteen questions answered, or `not applicable` with the reason.
- [ ] `check_flows.py` passes; the reply says so in plain words.
- [ ] The previous measure kept; the decision that changed the flow cited.
