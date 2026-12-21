# The handbook page and the training register

**Read this before** the Handbook and Training modes. The company's own site is the source of the content: this skill links it, shows the gaps, and tracks who completed what.

## 1. What a newcomer needs

One list, for the map of a site (§2) and for the first page (§3):

1. **Before you start**: the hour and place of day one, who meets you, what to bring.
2. **Day one**: first sign-in, multi-factor sign-in, the password manager: who hands each to you, and how.
3. **First week**: the trainings and the policies to acknowledge, each a link with its due day.
4. **Signing in safely**: the rules for passwords and second factors, as a link to the policy.
5. **Tools and internal services**: what each is for, which one for which kind of message or file, the channels to join first, how you get in.
6. **Devices**: what is given, encryption and updates, what to do if one is lost.
7. **Policies**: security, data protection, AI use, acceptable use, each with version and link.
8. **Money and travel**: how to book, what is refunded, who approves.
9. **Who to ask**, by role: access, devices, pay and leave, security, a buddy.
10. **When something is wrong**: how to report a lost device, a suspicious message or a mistake.
11. **When you leave**: what is returned and what you keep.

## 2. Where a site exists: the map

Read the site at the address the user gives; links leading outside it are not followed (`standards/safe-operation.md` R1). One table: each block of §1 and each item of `Content`, the page that holds it, its state: `covered`, `out of date`, `missing`, `should not be there`.

`should not be there` is anything of §4 found on a page. It is reported first, by where it is and never by its content, with the fix: remove it and **rotate it**.

The gaps go to whoever maintains the site: this skill does not edit it.

## 3. Where none exists: the first page

One page for a role or for the company, **structure only**: the blocks of §1 in order, filled with what the register knows (`Systems`, `Content`, the role's row of `Matrix`), with a marked place for what only the company can write. A policy that does not exist is named as missing, never invented.

- **One self-contained HTML file**: nothing loaded from elsewhere, readable on a phone, printable, text from the register inserted escaped (`standards/print-and-build.md`).
- Every person is a **role**: "the access administrator", "your buddy". Names live in the register.
- Before it is handed over: the scan of §4, the short checklist of `standards/verification.md`, a look at the rendered page.

## 4. What a page or a plan never holds

- **A password, a recovery code, a key, a token.** Instead: "the access administrator gives it to you on day one".
- **An invitation or join link** to a vault, a chat, a workspace. Instead: "the tool's administrator sends an invitation to your work address".
- **A personal phone number or a private address.** Instead: a role, and the company channel to reach it.
- **A staff member's name** as the way to get access. Instead: the role. People change; pages are not updated when they do.
- **A link that opens without the company sign-in.** A list of who has access to what.

**The scan**, on every page and plan:

```
python3 scripts/build_access_register.py --scan page.html plan.md
```

It looks for an invitation, join or token address, a word such as password or token followed by a value, a private key, a phone number. It prints the line and the kind, never the value, and exits 1 on a hit. A hit is rewritten. A person's name and a private address are found by reading.

## 5. The training register

- **`Notes`, block `Content`**: each training and policy, its **current version**, where it lives.
- **`Training`**: one row per person and item: the version completed or acknowledged, the due date, the date completed, where the proof is, the months after which it is due again.

1. **Assigned at onboarding and at a move**, from what the role needs.
2. **Completed means evidence**: a certificate, the platform's record, a signed form, a kept message. `Evidence` says where. The row is the proof behind an `elsewhere` in the contract register (`contract-ops/references/protections-signed-apart.md`).
3. **A new version of a policy** is one change on `Content`. Every row on the old version then reads `old version`: the acknowledgement is asked again.
4. **Due again**: a row with `Renew months` reads `due` inside the lead days and `late` after.
5. People who left stay as the record, for as long as `compliance-ops` says.

Whether a training is good belongs to the content's owner; whether a rule requires it, to `compliance-ops`.

## Checks for this file

- [ ] The site read at the address given; every block and every item of `Content` mapped with a state.
- [ ] Anything that should not be on a page reported first, with "rotate it".
- [ ] A first page: structure only, self-contained, roles not names, no invented policy.
- [ ] The scan run on every page and plan; zero hits.
- [ ] `Content` current; every `Training` row with its version, its date and where the proof is.
