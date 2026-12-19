# A person's request about their data

**Read this before** handling a request from a person to see, correct, delete, move or stop the use of their data.

The request runs against a clock set by law. **The period, the event it runs from, the extension and what the reply must contain are read at run time** and written in the row's `Rule` with article, source and date. This skill drafts; the user sends.

## 1. Log it first

A row in `Requests` before anything else: a reference, the type, who it is from (a class of person and the reference, no more), the date it **reached the company** by any channel, not the date someone noticed it. A request needs no form and no legal wording: "what do you have on me" in a support chat is one.

Types: a copy of the data, correction, erasure, restriction, portability, objection, opting out of marketing or of a sale or sharing, review of an automated decision, withdrawal of consent.

## 2. Which law, which role

Where the person is, which entity holds the data, and our role for that activity (`record-of-processing.md` §1). **Where we are the processor we do not answer**: the request goes to the controller inside the period the agreement states, and the row says so.

## 3. The deadline

Read: the period and its start; whether receipt must be acknowledged and by when; whether a request for proof of identity pauses the clock; the extension, its conditions and the notice it requires. Write `Due`, and `Extended to` only once the extension notice has been drafted.

## 4. Identity

Proportionate to the data. Confirm through a channel already trusted (a signed-in account, the address on file). Ask for more only on reasonable doubt, and never for more than is needed. Proof of identity is looked at, not kept: `Identity` reads `confirmed`, `asked` or `not needed`, and no data leaves before it is settled.

## 5. Stop and route

Check `no-template-list.md`. A request on that list goes to counsel and gets only a draft marked for counsel.

## 6. Search, limits, answer

1. **Search** every system the record of processing lists for that person, and ask each processor. Note system, who searched, result.
2. **Limits**, each read in the law before it is used: data under a preservation notice or a dispute is not deleted; a legal duty to keep outweighs erasure for those records; other people's data in the same documents is removed; a request that looks unfounded or excessive is counsel's call, never this skill's.
3. **Draft** from the template (`responses.md` §2): what was asked, what is provided or done, what is refused and on which article, the right to complain and to which authority, a contact. A refusal, whole or partial, always states its basis.
4. **After the user sends it**: `Answered on`, what was provided, the limits applied. An erasure is passed to every processor and noted for back-ups.

## Checks for this file

- [ ] The row written before any other step, with the date the request reached the company.
- [ ] The deadline read from the official source, with article and date; `not verified` means counsel now.
- [ ] Identity settled before data left; no identity document kept.
- [ ] The no-template list checked; every refusal with its basis.
- [ ] Nothing sent by this skill.
