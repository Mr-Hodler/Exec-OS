# Offboard a person

**Read this before** the Offboard mode. A leaving done in the wrong order leaves a door open or locks the company out of its own files.

## 1. Who and when

Anyone on `People`. Needed: the **last working day** (`People`, `Last day`), the hour access ends, who already knows, and whether the leaving is planned or urgent (§5).

## 2. The inventory, before any step

Read, never assumed. What is found and not on the register is added first.

- **Every live account**: `Access`, then a fresh read of each system.
- **What the person owns**: files, drives, repositories, calendars, mailboxes. `workspace-ops` says where files live.
- **Shared accounts and secrets the person knows**: `Access`, type `shared`, and the vaults the person is a member of.
- **Systems where the person is the only administrator**: `Systems`.
- **What runs under the person's account**: integrations, scheduled jobs, forwarding rules, personal keys. Asked.
- **Outside accounts where the person is the company's contact**: suppliers, registrars, stores, banks, authorities, social accounts. Asked.
- **Devices and security keys**: `Devices`. **Exceptions** in the person's name.
- **Signing authority, a bank mandate, an office in the company**: for `corporate-legal`.

## 3. The order

Each line is a row on `Steps`, flow `offboard`, numbered in `Order`, as a step line (`onboard-and-move.md` §3).

**Before the last day:**

1. **A second administrator confirmed** wherever the person was the only one.
2. **Ownership transferred** to a named person or a role account: files, drives, repositories, calendars, recurring meetings.
3. **The mailbox decided**: delegated, made a shared mailbox, forwarded, or closed with an automatic reply. It holds the person's data: `compliance-ops` answers first, and the step is `blocked` until it does.
4. **What runs under the account moved** to a service account with an owner.
5. **Outside accounts handed over**: the contact changed to a role address, the sign-in moved.
6. The knowledge handed over, with the manager.

**On the last day, at the agreed hour, in this order:**

7. **Shared secrets the person knew rotated**: shared accounts, keys, door and network codes.
8. **Removed from groups and administrator roles.**
9. **Sessions ended** and every standing way in revoked: tokens, application passwords, personal keys, connected applications, remembered devices.
10. **Sign-in disabled**, in the directory or single sign-on first, then in each system with its own sign-in.
11. **Devices and security keys returned**, then wiped or reset (`Devices`, `Returned`, `Wiped`).
12. Company data on a personal device or in a contractor's own tools deleted, confirmed in writing by the person.

**After the last day:**

13. **Every system read again.** Each account on `Access` gets its `Removed` date: the day it was disabled, as read. When none is live, the latest goes in `People`, `Removed`, and the day count stops.
14. **Licences released.** Exceptions closed. Guests the person sponsored get a new sponsor or are removed.
15. **The account deleted**, only after the retention period the company set: asked of `compliance-ops`, never assumed.

**Why disabled before deleted:** deleting an account can delete what it owns and the trail of what it did.

## 4. To the legal desk, and what the person keeps

- **`contract-ops`**: the exit documents; the written confirmation that confidentiality and the IP assignment continue; the return or deletion of materials. It drafts, this skill tracks the step.
- **`corporate-legal`**: signing authority, bank mandates and offices to remove from `corporate-register.xlsx`, with the date.
- **`ip-legal`**: the leaver, for `Chain of title` and the secrets the role could reach.
- **`compliance-ops`**: the mailbox and retention questions; the finished plan as evidence.

**The person keeps**, received before access ends: pay slips and tax documents, the work certificate or reference, pension and insurance papers, their own files, a contact for later questions. Which are owed is read by `contract-ops` and `compliance-ops`.

## 5. The urgent case

When access must end at once, the order reverses: **steps 9 and 10 first**, at the hour the person is told; 7 and 8 the same day; then the transfers of 1 to 5, by the administrator, from the disabled account. Nothing is deleted. The plan is prepared beforehand and shown to the user only.

## 6. Contractors, interns, advisors

- **A contractor** often sits outside the directory: guest accounts, single tools, own devices. Read each system for the contractor's own address too.
- **An intern** often shares accounts and devices: rotate and collect.
- **An advisor** usually has guest access to documents and a channel.
- **A mandate with an end date** is a leaving with a known last day: open the plan when `End` in `contract-register.xlsx` enters its lead time.

## 7. The plan, one page

The person, role and last day; the inventory as counts; the ordered steps with owner, date and status; what passes to whom; what the person keeps; **Next**. No reason for leaving.

## Checks for this file

- [ ] Inventory read from the systems: owned items, shared secrets, sole administration, outside accounts.
- [ ] Ownership moved and a second administrator confirmed before anything is disabled.
- [ ] Last day in order: secrets rotated, groups, sessions, sign-in, devices.
- [ ] Every system read again; `Removed` dated; days from last day to removed zero, or explained.
- [ ] Nothing deleted before the retention answer; the mailbox decided by `compliance-ops`.
- [ ] Hand-overs to `contract-ops`, `corporate-legal`, `ip-legal` written; what the person keeps listed.
