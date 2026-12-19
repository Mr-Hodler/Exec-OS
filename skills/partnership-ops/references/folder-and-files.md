# The partner folder, its files, the stages and the desk

**Read this before** opening a partner, updating terms, or writing a status.

## 1. The folder

```
<partner folders root>/<Partner name>/
  Terms sheet
  Q&A
  Partner model
  Executive memo                 (from the Memo mode)
  Status and plan                (from sign-off)
  Agreements/
    drafts as received, dated     (never edited)
    our comments, dated
    Conflicts list
    Signed/                       (the signed copy, restricted to named people)
  KYB/                            (restricted)
  _OLD/<YYYY-MM>/                 (superseded versions, never deleted)
```

- **The same names in every partner folder**, so nobody learns a folder twice. On Google Drive the files are native Docs and Sheets with these plain titles; elsewhere `.docx` and `.xlsx`.
- **One current file per kind.** A new version replaces the old one, which moves to `_OLD/<YYYY-MM>/`, listed first and on a go. Drafts received from the partner are kept as received, with the date in the name.
- **A folder is never removed**, empty or not, and nothing is deleted.

## 2. The terms sheet (one to two pages)

In this order:

1. **Status.** One line: the stage, its status, what it waits on, the date of this version.
2. **Terms.** One table, one term per row:

   | Term | Value | Source | Status | In the draft |
   |---|---|---|---|---|
   | Commission | the rate and its base | who, channel, date; or clause and draft version | `confirmed` · `to document` · `assumed` | clause number and `same` · `differs` · `absent`, once a draft exists |

   The rows every deal has: parties and entities; what is covered (products, territories, channels); the economics (rate, base, tiers, minimums); the payout (currency, method, timing, statement or invoice); where the partner appears in our product; launch (a date only when its owner confirmed it, otherwise "estimate"); term, renewal, notice; review; exclusivity; liability and indemnities; data shared; brand use; governing law.
3. **Last change to terms.** What changed, from what to what, on which date, from which source. The previous value is kept in the line.
4. **Next steps.** Action, owner, date. Three to seven lines.
5. **Ownership.** Who owns the relationship, who reviews (Legal, Finance, the approvers), by role where the profile has no name.
6. **Links.** The Q&A, the model, the current draft, the memo: each a link on its name.
7. **Partner contacts.** Name, role, business contact, what each decides. Business data only.
8. **Documents.** What exists in the folder, with dates.

**An estimate stays an estimate.** "About two weeks after signature" written by us is `assumed` and reads "our estimate, not confirmed by the partner". **Two sources that disagree are both shown**, with the dates, and the row is `to document` until the partner confirms one in writing.

## 3. The Q&A

Two tables in one document:

- **Answered:** question, answer, who answered, channel and date. An answer that changes a term updates the terms sheet in the same run.
- **Open:** question, why it matters (the term or the decision it blocks), who asks, who should answer, asked on, due.

A question is closed only by the partner's own words or a document, never by our reading of them.

## 4. Status and plan (at sign-off)

One page: where the deal stands, the timeline from signature to launch with the dependency of each step (integration work, KYB, legal entity, marketing), who does what on each side, what could delay it. Dates the partner has not confirmed are marked as estimates.

## 5. The stages

| Stage | Closed when |
|---|---|
| **Terms** | every commercial term (scope, economics, payout, term) is `confirmed` with a source; none `assumed` |
| **KYB** | the documents of `contract-check.md` §1 are filed and checked against the official register, with the date |
| **Draft agreement** | a draft exists, filed as received, with its version and date |
| **Legal review** | the conflicts list has no open line: each fixed in the draft, or accepted by a named person |
| **Executive memo** | the memo is with its reviewers, verified |
| **Approval** | every approver's yes is recorded with date and channel |
| **Signature** | the copy signed by both sides is filed, with the effective date |
| **Launch** | the partner is live in the product, seen and dated, and the tracking of volume works |
| **First payout** | the first payout is received and matches the partner's statement |
| **Review** | the review was held on its date and its outcome recorded |
| **Amendment** | opened only when terms change; closes like Signature |

Statuses: **To do · Working on · Done · Blocked · TBD**. `Blocked` names what blocks and who can unblock. `TBD` means nobody has decided whether the stage applies.

## 6. The Partner desk (workbook)

One workbook for all partners. It is internal: it never sits in a folder a partner can open.

| Tab | One row per | Columns |
|---|---|---|
| **Partners at a glance** | (opening tab) | below |
| **Deals** | partner | Partner (link to the folder) · Type (referral, widget, resale) · Stage · Status · Waiting on · Days in stage · Next step · Owner · Due · Signed on · Live on · Next review · Lead id |
| **Stages** | partner and stage | Partner · Stage · Status · Since · Closed on · Evidence (link) · Note |
| **Dates** | dated obligation | Partner · What (review, renewal, notice deadline, exclusivity end, minimum test) · Date · Fixed or target · Lead time (days) · Owner · Clause · Status |
| **Payouts** | partner and period | Partner · Period · Due · Due date · Received · Received on · Days late · Statement (link) · Reconciled |
| **Risks** | risk | Partner · Risk · Clause · Our standard · What was accepted · Accepted by · Trigger to watch · Status |
| **Approvals** | decision | Partner · Decision asked · Approver · Asked on · Answer · Answered on · Channel |
| **Notes** | | what each tab is for, the status and stage words, the version block |

**`Partners at a glance`** is a one-page dashboard, every value a formula into the tabs above:

- **Where we are:** deals by stage; blocked; waiting on us against waiting on them; dates inside their lead time; payouts late; deals reading `review`.
- **Needs you:** blocked stages, open approvals, late payouts, dates inside their lead time, oldest first, each with what to do.
- **Stage board:** one row per partner, the eleven stages across, each cell the status as a chip.
- **Next dates:** the next 90 days from `Dates`.
- **Money:** per live partner, revenue to us this year against Base, the reading, payouts due against received.
- Two native charts: deals by stage; actual against Base per partner.

House look (`standards/print-and-build.md`): header bold on `#E3E8EF`, rows banded, status and timing as green, amber and red chips, nothing else coloured, blocks on a grid, gridlines off on the opening tab. Rendered and looked at before delivery.

## 7. The team update (document)

One document for the team, regenerated from the desk: a short opening (what moved this week, what needs someone), then one small table per partner: stage, status, next step, owner, date. No terms and no figures: links to the terms sheets.

## Checks for this file

- [ ] Every partner folder has the same file names; one current file per kind; superseded versions in `_OLD`, nothing deleted.
- [ ] Every term has a source and a status; estimates read as estimates; disagreeing sources both shown.
- [ ] The terms sheet is one to two pages on the export.
- [ ] A stage is `Done` only with its condition met and the evidence linked.
- [ ] The desk opens on `Partners at a glance`, every value a formula, rendered and checked.
