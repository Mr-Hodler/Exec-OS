# Routine responses from templates

**Read this before** the Respond mode: a routine request needs a written answer.

A template saves time on the request that is truly routine and does harm on the one that only looks routine. **`no-template-list.md` is checked before a single word is drafted.**

## 1. A template

Templates live in the library named in the legal profile (`templates`). Each one holds:

| Field | Holds |
|---|---|
| Name · category | what it answers |
| Use when · never use when | the conditions, and its own additions to the no-template list |
| Variables | each value that changes: names, dates, references, the deadline, the article |
| Subject · body | the text, variables marked |
| Follow-up | what is logged, dated or filed after it is sent |
| Approved by · last reviewed · `next check` | counsel's name or role, and dates |

- **A template past its `next check`, or citing a rule that `Sources watch` shows as `changed`, is not used** until counsel has reviewed it.
- With no template in the library the draft is built from the skeleton in §2, marked `drafted without a template`, and the approved result is offered for saving to the library.
- When the user edits a draft the same way twice, the change is proposed for the template.

## 2. The categories

| Request | The response must contain | Read from |
|---|---|---|
| **A person's data request**: acknowledgement, proof of identity, fulfilment, partial or full refusal, extension | the reference and the date received; what was asked; what is done or refused, and on which article; the deadline; the right to complain and to which authority; a contact | `Requests`; the rule read at run time (`data-subject-requests.md`) |
| **A security, privacy or compliance questionnaire** from a customer or a supplier | one answer per question, each resting on a named `Evidence` row; no evidence means `to confirm`, never yes; a promise beyond today's practice is flagged, because an answer attached to a contract becomes an obligation | `Evidence`, `Obligations`; reports of `security-audit-ops` |
| **A request for our NDA** | the standard form from the library, with a cover note: purpose, one-way or mutual, the parties, how to sign. Any change asked goes to `contract-ops` | the profile's library |
| **A preservation notice** to the people who hold documents on a matter | the matter by a neutral reference; what to keep (subject, period, kinds: mail, chat, files, devices, paper); do not delete, alter or tidy; automatic deletion paused; acknowledge by a date; whom to ask; that it lasts until released in writing | counsel's instruction; `Risks` |
| **A question about what we do with data** | an answer from the published notice, in its words, never beyond it; a gap between the notice and the practice is a finding for `product-legal`, not an answer | `product-legal-framework.docx` |
| **A supplier or customer asks for a fact**: the status of an agreement, an insurance certificate, a compliance statement | the fact, from the register that owns it, with its date; no interpretation of the contract | `contract-register.xlsx`; `corporate-register.xlsx`, `Insurance` |

Reminders, a change of scope and the release of a preservation notice are drafted the same way, each on counsel's word. An insurer's notification is drafted for `corporate-legal`.

## 3. The steps

1. Name the category. Unclear: ask which.
2. Check `no-template-list.md` and the template's own "never use when".
3. Gather the variables from the registers; ask only for what is missing, as closed questions.
4. Fill the template. A deadline or an article is the one read at run time, never the one printed in an old template.
5. Scan for placeholders (`standards/legal-desk.md` §8).
6. Set the tone by reader: plain and courteous for a person, factual for a company, formal for anything that may be read later by a court.
7. Run the short checklist of `standards/verification.md`: a response is an outward document.

The output is one page: `To`, `Subject`, the body, then below a line: **Checked against the no-template list** (`none met`, or the line met), and **Follow-up** (the register row to update, the date for the calendar, the evidence to file). The response is never sent by this skill, and a draft in a mail tool is created only in the thread the user names.

## Checks for this file

- [ ] The no-template list checked before drafting, and the result printed under the draft.
- [ ] Template in date and not touched by a changed rule, or the draft marked `drafted without a template`.
- [ ] Every deadline and article read at run time; every questionnaire answer tied to evidence.
- [ ] No placeholder left; one page; nothing sent.
