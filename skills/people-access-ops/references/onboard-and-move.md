# Onboard a person, move a person

**Read this before** the Onboard and Move modes. The plan is built from the role's row of the matrix, phase by phase.

## 1. What is needed first

The person's name and work email, type, **role as named in `Matrix`**, manager, start date, and a **buddy who is not the manager**. A role with no matrix row stops the plan: Setup first (`setup-and-matrix.md` §3).

## 2. The four phases

Each line becomes a row on `Steps`, flow `onboard`. A line that does not apply is `not needed`, never deleted.

**Before day one**, due the days `Notes` gives before the start date:

- **Contract signed, with confidentiality, IP assignment and data protection.** Evidence: the person's row in `contract-register.xlsx` (`Signed`, `Conf`, `IP`, `DP`). Not signed, or a protection missing: the account steps are `blocked`.
- The person on `People`.
- **One step per matrix row that grants something**: the account, its level, its groups. Owner: that system's administrator.
- A licence free for each seat.
- A device ordered, encrypted and managed before it is handed over: a row on `Devices`.
- Trainings and policies assigned: rows on `Training`, with due dates.
- A welcome note and the first week's meetings, drafted for the manager to send and book: the hour and place of day one, who meets them, what to bring.

**Day one**, kept light: sign-in, safety and people.

1. First sign-in with the administrator present, or on a call both sides recognise. The first secret passes between them and is written nowhere.
2. **Multi-factor sign-in enrolled** with an authenticator application or a security key. A text message to a phone number is the last resort, replaced within the week.
3. **The password manager joined**, from an invitation its administrator sends to the work address.
4. The security basics, from the company's own site: the device locked and encrypted, updates, what never to share, how to report something odd.
5. The first tools and channels, and what each is for.
6. Introductions: the manager, the buddy, the team, who to ask.

**First week:**

- Each training completed (security, data protection, AI use, what the role adds), written to `Training` with where the proof is.
- **Each policy acknowledged in writing**, with its version: a signature, a form, a kept message. "I was told" is not evidence.
- A first small task on the real tools, so a missing access shows now.
- An end-of-week check with the manager. When every matrix line is `confirmed`, the date goes in `People`, `Full access`.

**First ninety days.** The goals belong to `functional-hr-ops`: the plan links them and holds none. This skill adds one step at thirty days: does the access match the work? An access asked for twice in a role is a proposed matrix row; one never used, a proposed removal.

## 3. The step line

The form is in `SKILL.md`. For example: `Directory · c@company-a.example · create, groups: staff, engineering · by 2027-01-20 · owner access administrator`.

- **One change per line.** "Set up the new engineer" is not a step.
- **Groups by their exact names**, from the matrix.
- **No secret, no invitation link, no personal phone number.** The line says who hands it over and how: "the access administrator sends the invitation to the work address".
- The plan goes to the administrator as a list: this skill sends nothing and opens no ticket.

## 4. Done is not confirmed

A step is `confirmed` only after a **new read**: a new export, or the connector read again. The administrator's message makes it `done`, and `Timing` reads `confirm` until then. `Evidence` says where and when ("directory export read 2027-01-20"). What was read goes to `Access`, with `Last read`. A `blocked` step names who unblocks it.

## 5. Move: a change of role

1. Read the old and the new row of the matrix for every system.
2. Write the difference, one step line each, due the change day: **add** (none to user or admin), **raise** (user to admin), **lower** (admin to user), **remove** (to none), **groups** (same level: out of these, into those). Same row, no line.
3. **Removals are neither optional nor later.** A person who changes role keeps the old access unless a line removes it. An overlap the hand-over needs is an exception with an end date.
4. What only the old role owned (files, shared accounts, an administrator duty, an outside account) is re-owned as in `offboard.md` §3.
5. The new role's trainings and policies go to `Training`.
6. **`People`, `Role` changes on the change day**, not before: until then the register checks the person against the old row.

Steps use flow `move`, phase `role change`.

## Checks for this file

- [ ] Role found in the matrix first; a buddy who is not the manager.
- [ ] Contract and protections read from the contract register before the account steps.
- [ ] One step per granting matrix row, each a full step line with exact groups.
- [ ] Multi-factor sign-in and the password manager on day one.
- [ ] Every policy acknowledged in writing with its version; `Full access` dated.
- [ ] Move: every removal a dated line; the role changed on the change day.
- [ ] No secret, link or personal number in the plan (the scan of `handbook-and-training.md` §4).
