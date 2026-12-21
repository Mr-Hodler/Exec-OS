# Connections, operations, fallbacks

**Read this before** the first call of a run, in Setup mode, and whenever a call fails.

## 1. What to connect, and where it runs

The skill uses whatever the person has connected; the profile's `connections` section says which, per account.

| Need | Either | Or |
|---|---|---|
| Mail: read, draft, move, bin | a **mail client** exposed to the assistant (a desktop app with its own extension or command interface) | the **mail provider's connector** (cloud), often read-only or refusing writes in unattended runs |
| Calendar: read, and write on a yes | the mail client's calendar, when it shows the person's calendars | the **calendar provider's connector** (cloud) |
| Vault and log | a **folder mounted** in the session (a synced drive folder on the computer) | the **drive connector** (cloud), into a folder identifier from the profile |

**Where the run happens decides what it reaches.**

- **On the person's computer** (an attended session in the desktop app, or a scheduled task that runs locally): a desktop mail client is reachable only when the computer is on and the app is open, with its assistant interface enabled. Mounted folders are reachable when the session has them.
- **In the cloud** (a scheduled task moved to the cloud): no desktop app and no mounted folder. Only the providers' connectors. Mail writes through a connector may be refused without a person present; the run then reports what it would have done.

Say this to the person in Setup, once, with the choice it implies: a full weekly run with writes needs the local run and the mail app open; a cloud run gives the briefing and the week ahead, and the rest waits for an attended session.

**Connecting** is the person's step, done in the app's settings for connectors or extensions, and in the mail client's own settings for its assistant access level (read, triage, write). The skill never handles a password, a token or a calendar feed link; it names what is missing and stops there.

## 2. Abstract operations

The method names what it does, not how a tool spells it: **list** (a folder, with filters by sender, category, date, reply status), **search** (by keyword, across accounts and folders), **read** (a thread), **draft as reply** (attached to a thread) and **draft** (new, with a recipient), **move to folder**, **move to bin**, **mark as spam**, **download attachment**, **unsubscribe**, **list events** (a range, all calendars), **answer invitation**, **create event**, **update event**, **delete event**. The profile's `client` section maps any operation that behaves differently, with the exact error text and its workaround.

## 3. Fallbacks, in order

1. **Reading a thread fails:** search with distinctive keywords of the thread. If that returns nothing, work on the metadata and say so.
2. **Moving to the bin fails on an email already archived:** move it to the account's bin folder instead.
3. **The mail client is unreachable:** retry twice, 20 seconds apart. Still down: read through the provider's connectors, read-only, produce the briefing and the week anyway, and name the accounts and calendars not analysed.
4. **The calendar is unreachable through the client:** use the calendar connector; if neither, the week ahead is one line saying so, and the email cross-check is skipped.
5. **A write refused in an unattended run:** do not insist; list what would have been done, and close.
6. **An account or calendar the profile lists is not visible:** say so; do not guess its content.

## 4. Volume

Over about 500 emails in an inbox, work by sender or domain, never page by page (`cleanup.md` §4).

## 5. What never changes, whatever the tool

Nothing is sent; no invitation is answered and no event written without a yes; nothing is permanently deleted; no folder is created or deleted without a yes; no rule or unsubscribe without a yes. A tool that offers a shortcut to any of these is not used for it.

## Checks for this file

- [ ] Connections listed at the start, the unreachable ones named in the opening.
- [ ] Every failed call followed by the fallback in order, and the gap said in the briefing.
