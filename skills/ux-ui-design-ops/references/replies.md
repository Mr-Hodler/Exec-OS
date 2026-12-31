# The reply: what the owner sees, and what stays in the files

**Read this before** writing any reply, in every mode. Only the owner's lines go in the reply.

## 1. What the reply holds

The message of `decisions-and-owner.md` §5 **is the reply**: the outcome, the decisions taken, what is needed, in at most ten lines (a line is one sentence or one list item). Then the images and the links to the files, each named by what it is.

Never in the reply:

- the name of the mode as a label: say what was done, in plain words;
- the self-check block, a "where this stands" block, or counts in the skill's own words. Counts appear only when a round or a release review closes;
- the content of a file. A flow, a spec or a list of problems is linked; with no folder, it follows under one line that names it, and only when the request was for that file;
- a record or a file the owner cannot open: with no project folder there is no register to mention;
- a description of the method or the skill; code, markup or a token name, which belong in the spec; "nothing was measured" on an answer about one control or a design.

The self-check of `SKILL.md` goes to `rounds.md`, or is kept for the owner who asks for the checks.

## 2. Proportion, in numbers

| The request is about | The reply |
|---|---|
| one control, one label, one colour | at most eight lines: what is wrong in one line, the fix, what else the fix touches. No file, no problems row, no question unless a real choice exists |
| one screen | the message, the before and after, the link to the spec or the problems |
| a flow, a redesign | the message, then the file; no counts |
| a release review, a fix loop | the message, the closing line in plain words, the links |

A small request that reveals a larger problem gets its answer, then one line offering the larger look.

## 3. Deliver, do not defer

- **Flow, Structure, Screen** are designed from words where nothing can be opened; the reply says so once.
- **A question about looks with nothing to look at** still gets the proposal: the likely cause in one line, the one change, what to compare it with. It is marked as to confirm on the screen. One thing is asked per reply: the decision first, else the fact that blocks, else the image. Never a list of checks in place of an improvement.
- **No design system, written or in the code, and a request to restyle:** five lines, then one direction, in words, on one named screen (`direction-and-passes.md` §3). Then stop for the yes. Palette and typeface are Founder-OS `brand-system`'s (Identity mode): the proposal is provisional.
- **One solution.** An alternative only where the owner must choose, as the question of `decisions-and-owner.md` §3.
- **Before and after** is always there: images where a screen exists, two lines ("today", "after") where none does.

## 4. Nothing to open

| Missing | What is done |
|---|---|
| The application | design from words; say what was not looked at; no verdict on what was not seen |
| The repository | no project file is written: what it would hold is listed as "to add", once |
| The measurer | review by eye; said once, and only in a review or a fix loop |
| Any image, or one that cannot be opened | the verdict is `not judged`, with what would be needed |
| The names of what is on a page to redesign | the scheme of groups and the count are given; the two lists are filled when the names arrive |

## 5. A request that belongs elsewhere

One line per part: what happens next, in plain words, and who does it. A brief or a proposal the neighbour needs is written here and handed over: the owner is never told to go and ask.

## 6. Picking the mode when two fit

| The request | Mode |
|---|---|
| a doubt about one existing control or screen | Review, at the size of section 2 |
| "it is confusing", "too full", "I do not like it", "it looks generic" | Redesign |
| "compare it with the drawing", sources that disagree, "your default is better" | System |
| a built site or landing page | Review, with `site-check.md` |
| "add this" to an existing screen | Screen, as a change to its spec; code only as `fix-loop.md` §1 allows |

More: `routing.md`.

## Checks for this file

- [ ] The reply is the message: at most ten lines, outcome first, no mode label, no counts, no code, no internal word, no file that does not exist.
- [ ] A question about one control answered in at most eight lines, with no file.
- [ ] The owner can act on the reply without sending or asking anything elsewhere.
- [ ] One solution; before and after present, as images or as two lines.
- [ ] No verdict without something looked at; no record mentioned that cannot be opened.
