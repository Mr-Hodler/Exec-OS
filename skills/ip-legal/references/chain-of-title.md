# Chain of title: who made it, and the paper that makes it ours

**Read this before** the Chain of title mode: at the first run, before a round or a sale, and whenever `contract-ops` reports a new people or supplier contract.

What passes to the company without a written assignment differs by jurisdiction and by kind of work: **it is read at run time** (`standards/legal-sources.md`) and cited beside the row it decides. Until read, a row is tested as if nothing passed.

## 1. Who is on the list

Everyone who created something the company uses: one row of `Chain of title` per creator and body of work. They are found in `contract-register.xlsx` (`Contracts`: people contracts with their `IP` column, supplier contracts), in the repository's history, and by asking each creator where they were employed or enrolled at the time.

| Relationship | The usual break |
|---|---|
| `founder before incorporation` | first commits, designs, the domain and accounts opened before the company existed: never transferred to it |
| `founder` | no contract at all, so no clause |
| `employee` | work outside the job, or before the start date |
| `consultant`, `intern`, `advisor` | a secrecy clause and no assignment; a school's terms; ideas given informally |
| `agency` | rights kept until paid, a licence instead of an assignment, freelancers never bound |
| `former employer or university` | a claim by an institution we never dealt with |
| `outside contributor` | no contributor agreement or sign-off |
| `partner` | results owned jointly, or by the funder |

**Two lists are compared**: who the contracts say worked for us, and who the work says made it (commit authors, file credits). A name only in the second is `not found`.

## 2. What "covers it" means

Find the signed agreement and apply five tests. The clause itself is checked against `contract-ops/references/checklist-ip-assignment.md` §2, which owns that checklist.

1. **The person**: the creator signed, or their employer did and bound its staff and subcontractors.
2. **The entity**: the assignee is the company that uses and registers the right, not a founder, a sister company or an earlier vehicle.
3. **The work**: the kind of thing made is inside what the clause transfers.
4. **The period**: the work was made between the dates the agreement reaches, earlier work included where it says so.
5. **The paper**: a copy signed by both sides is on file, dated.

`Covers it`: `yes`, all five pass · `partly`, some work, period or right is outside · `no`, the agreement does not transfer it · `not found`, no signed copy.

## 3. Each gap, and the document that closes it

`Gap` says what is missing; `Closing document` names the one paper that ends it; `contract-ops` drafts it; the row stays `gap` until the signed copy is filed.

| Gap | Closing document |
|---|---|
| No agreement, none found, or only a promise to assign | a stand-alone assignment signed now, naming the work and the period |
| Work made before the agreement or before incorporation | an assignment of that earlier work; if contributed for shares, `corporate-legal` records it |
| The wrong entity holds it | an assignment between group companies (`corporate-legal`) |
| A registration, domain or account in a personal name | the assignment, then the transfer recorded by the user |
| An agency kept or only licensed the rights | proof of payment where transfer depends on it, then an assignment or a wide enough licence |
| A former employer or university may claim | a written release from the institution; counsel first |
| Outside contributors without terms | a contributor agreement each, or the lines rewritten by someone covered |
| The creator cannot be reached | counsel: rewrite the part, or record the risk and who accepted it |
| Joint ownership | an agreement on who may use and license what |

## 4. Severity

- `high`: core work with `no` or `not found`; or the creator has left, is in dispute with us, or an institution may claim.
- `medium`: `partly` on core work, or `no` on work that could be replaced.
- `low`: peripheral work, or a formal defect on a paper that covers it.

A `high` gap is a line in **Needs you**. Before a round or a sale each is closed or disclosed: `funding-round-ops` and `ma-ops` read this tab as it stands.

## 5. Keeping it complete

- **On every signature** reported by `contract-ops` for someone who creates: a row, `complete`, linked to the signed copy. A `weak` or `absent` in its `IP` column opens a row here as `gap`.
- **On every leaver**: the `To` date, and a check that nothing they made lies outside the dates covered.
- **On every new asset**: who made it, before any filing brief. `Inventors assigned` in `Patents` must agree with this tab.

## Checks for this file

- [ ] What passes without a written assignment read per jurisdiction and kind of work, with article and date.
- [ ] Contracts and authorship lists compared; founders' work before incorporation has its own rows.
- [ ] Every row has `Covers it` from the five tests; every gap one closing document, a severity, an owner, a date.
- [ ] Gaps handed to `contract-ops`, none drafted here.
