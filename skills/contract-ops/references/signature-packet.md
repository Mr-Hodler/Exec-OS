# The signature packet

**Read this before** the Signature packet mode. `standards/legal-desk.md` §8 lists the checks; this file says how each is run. **The packet is handed to the user. This skill never signs, never sends, and never creates a signing request that sends.**

## 1. The checks, in order

| # | Check | How |
|---|---|---|
| 1 | **Final form** | `python3 scripts/scan_placeholders.py <file> --names "<each party name of the template>"`: exit 0 required. Signature blanks are expected and counted apart. Tracked changes, comments and hidden text in a `.docx` are resolved one by one by the user |
| 2 | **The text agreed** | compared with the last version both sides approved. A difference stops the packet |
| 3 | **Parties** | each entity's exact name, seat and number read from its official register (`standards/legal-sources.md`), with the date; the signature block matches letter for letter |
| 4 | **Our signatories** | the profile's `signatories` and `Authority` in `corporate-register.xlsx` (`corporate-legal`): this person may sign this type and amount, alone or jointly. Joint means two lines |
| 5 | **Their signatories** | from their register entry, or a power of attorney we have seen. Unverified: `not checked`, with what to ask for |
| 6 | **Approvals** | each one the profile's `approvers` requires: who, when, which channel. Where the board or the shareholders may have to consent, the reserved matters check of `corporate-legal` is asked for. A missing approval stops the packet |
| 7 | **Open points** | no `YELLOW` or `RED` without a recorded decision; in a contract with a person, no protection `absent`, none `weak` without a recorded decision (`people-protections.md`) |
| 8 | **Annexes** | each one the text refers to is attached, numbered as the text numbers it, and final |
| 9 | **Dates** | start, end and deadlines agree; the signing date filled, or left to the signers on purpose; law and venue filled |
| 10 | **Form** | §2 |

## 2. The form of signature is read, not assumed

Some documents need more than a simple electronic signature: written form, a qualified electronic signature, a handwritten one, a notary. It depends on the jurisdiction and the clause (an assignment of certain rights, a restriction after employment, a guarantee). Before the plan is written:

1. Read the requirement for this document type from the official source, cited with article and date.
2. Read what kind of electronic signature the profile's tool produces.
3. If the two do not match, or the rule could not be read: the plan says `sign by hand`, and counsel is asked.

## 3. The signing plan

| Order | Signer | Role | Entity | Business email | Signs or approves |
|---|---|---|---|---|---|

- **Order:** in turn or at the same time; an internal approver before the counterparty.
- **Copies and filing:** who receives the executed document; the folder it goes to.
- **Chase:** the date after which an unsigned document is a line in **Needs you**.

## 4. With or without a tool

| The profile names | The skill prepares | The user does |
|---|---|---|
| **an e-signature tool** | the final PDF; the signers in order with their fields (signature, initials, date); the message text | creates the request and sends it. Where the tool keeps drafts, the skill may fill one on a go; the user sends |
| **none** | the final PDF and one page of instructions: who signs where, in which order, by which method, how many originals, where to return them | prints or forwards, and sends |

Storage is whatever the profile names, else the folder the user names. No tool is assumed and none is required.

## 5. The packet (one page, plus the document)

1. **Status:** `ready to send` or `issues to resolve first`, with the issues listed.
2. Document, type, parties, pages, annexes.
3. The checks of §1, each `pass`, `fix` or `not checked`.
4. The form required and its source.
5. The signing plan.
6. `Next`, with owners and dates.

## 6. When it comes back

1. **Check the executed copy:** every signature, date, page and annex present; the text the same as the version sent.
2. **Scan it once more**: a placeholder in an executed document is a defect (`signed-terms.md` §4).
3. **File it** as `<counterparty> <type> <signed date>`; drafts move to the counterparty's `_OLD/` on a go.
4. **Run the Register mode the same day.**
5. A request refused, expired, or signed by someone other than planned is reported at once.

## Checks for this file

- [ ] Scan exit 0; tracked changes, comments and hidden text resolved one by one.
- [ ] Entity names read from the register with the date; block and register match.
- [ ] Each signatory's power shown; approvals recorded; nothing open from the review.
- [ ] The form of signature read from the official source, or `sign by hand`.
- [ ] Sent by this skill: 0.
- [ ] The executed copy compared, scanned, filed, and registered the same day.
