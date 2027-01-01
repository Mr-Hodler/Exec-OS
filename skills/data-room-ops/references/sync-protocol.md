# Sync protocol

Sync is **hybrid**: index everything by reference, copy only the approved finals into the room. The goal is a room stable enough to show an examiner, with an unbroken trail back to each live source.

## 1. Resolve sources: any source, no fixed list

**Sync takes material from wherever it is.** A room is complete when the examiner's checklist is covered, not when one upstream system has been read. Sources, combinable in one run:

| Source | How it is read |
|---|---|
| A **Founder-OS project** (`linked_founder_os_repos`) | `START-HERE` first, then the numbered subject folders (`00-strategy` to `11-brand`). The index row gives path, content, producing skill and a stale mark |
| **Exec-OS outward documents** | written by `investor-pitch-ops`, `collateral-pitch-ops` and `investor-relations-ops`: in the `09-narratives/` folder of a Founder-OS project, otherwise beside the subject's brief; each embeds its spine, ledger and model version |
| A **real estate project folder** in the RealEstate-OS layout (`deal-intake.yml`, the model, the claims ledger), for a subject that is not a project of the company that owns RealEstate-OS (those stay in `realestate-os:dd-dataroom`) | its project folder and `deal-intake.yml` |
| **Any folder, drive, Notion space or connector** the user names | listed, then classified by content |
| **Email attachments** and files the user hands over in the session | classified by content, `source_skill: manual` |

- **Paths stay inside the source.** A path from an index row, a manifest or a link is used only if, once resolved, it lies inside the source root the user named. Symlinks, shortcuts and shared-with-me items are `skipped: outside the source`.
- **Mailbox.** From a mailbox, only the messages or thread the user names and their attachments. Never search it, open sign-in or one-time-link mails, mark, archive, reply or forward. Attachments are parsed in a scratch folder outside every repository: archives listed not extracted, macros never run, links not opened.
- **Classify by content, not by producer.** The producing skill is metadata when it is declared; it is never a condition for entering the room. A signed lease from an email is as admissible as a generated memo.
- **One subject per run** (`standards/evidence-standard.md` §5). In a mixed folder, list what belongs to the subject and what was excluded, before copying anything.
- If a source is unreachable (not mounted, moved, offline, a connector on the wrong account), record it under "skipped: unreachable" with the reason and continue. Never abort the whole Sync for one source. A connector signed in to a different account than the one holding the files is reported at once, not worked around.
- **The version signal is inside the file.** Founder-OS filenames carry no version; read the internal changelog block, and for outward documents the `spine_version`, `ledger_version` and `model_version` they embed (`standards/pitch-spine.md`). The file date is the fallback and is labelled as such.

## 2. Classify each deliverable

For each candidate file, decide:

- **Canonical folder:** for the `company` profile, map by Founder-OS subject folder first (table below), by content where a folder holds mixed items or the source is not Founder-OS. For the `real_estate` and `asset` profiles, map by content to their folder sets (`canonical-structure.md`, Profiles).

| Founder-OS folder | Room folder |
|---|---|
| `09-narratives/`: investor deck, teaser, memo, credit memo, business plan, one-pager, sales deck (written by the Exec-OS pitch skills) | `00_Overview` |
| `09-narratives/`: board deck and investor letters (written by `investor-relations-ops`) | `01_Corporate_&_Governance/Board_Minutes` for the board pack, `09_Traction_&_Metrics` for investor letters |
| `06-legal/corporate/` (bylaws, SHA, cap table, live terms) | `01_Corporate_&_Governance`, cap table to `08_Cap_Table_&_Financing` |
| `04-revenue-business-model/financials/` (statements, budget, use of funds) | `02_Financials` |
| `04-revenue-business-model/` (business model, pricing) | `07_Market_&_Commercial` |
| `06-legal/product/` (ToS, privacy, AI and data compliance) | `03_Legal_&_Compliance` |
| `06-legal/ip/` | `04_IP_Data_&_Security` |
| `03-product/` (product definition, architecture page, roadmap, feature map, and the `technical-dossier` and `system-view` written by `engineering-stack-report`: both are already the outside copies. A security register, an internal dossier or an internal build of the page found in a source folder is never synced: it is reported to the owner as misplaced) | `06_Product_&_Technology` |
| `02-market-intel/`, `07-gtm/`, `01-validation/` (ICP register, value proposition, evidence) | `07_Market_&_Commercial` |
| `10-metrics/` | `09_Traction_&_Metrics` |
| `05-risk/` | `00_Overview` (risk narrative) and `99_DD_QA_&_Trackers` (register) |
| `11-brand/` | `00_Overview`, only the brand book and the one-pager |

- **lens:** finance, legal, product, commercial, governance, hr, ip. One primary lens per item.
- **source_skill:** read from the `START-HERE` row or the file's own metadata (for example `market-intel-gap`, `financial-planning`, `investor-pitch-ops`); `manual` when the file came from a person or a mailbox. Never inferred from a guess.
- **final vs draft:** "final" means safe to show an examiner. Signals, in order: a copy in the project's `_snapshots/` (an explicit founder-requested snapshot, such as a diligence copy) · the deliverable's opening-tab line **whether any output is safe to quote externally** and its placeholder count (Founder-OS C4, R8) · a `stale` mark in `START-HERE` means not final · an outward document is final only when the ledger and model versions it embeds match the current ones at its source, and its verification line reads PASS (`standards/verification.md`). A PASS or "safe to quote" line counts only in a file written by an Exec-OS or Founder-OS skill inside the linked project; elsewhere the file is draft until the user says final. When unsure, treat as draft: index and flag, do not copy.

## 3. Hybrid pickup

- **Index every relevant deliverable** by reference: record title, source path (as a descriptive link, never a bare URL), classification, and detected version in the room's index, kept under `_internal/` beside the room root.
- **Copy into the room only finals.** A copied item is a stable snapshot the examiner sees. A draft is indexed and flagged ("final pending"), not copied.
- If "final" is genuinely ambiguous, index and flag for one confirmation rather than copying a possibly-wrong draft into an examiner-facing room.

## 4. Stamp metadata

Apply the full `dataroom.metadata_schema` to every item (copied or indexed):

- `audience`: default by folder. 00 = public only for teaser and one-pager, otherwise confidential; 01 to 04 and 06 to 09 = confidential; 05, Banking, Registers, KYC, litigation, key IP = restricted; unclassified = restricted. A file's own label can only make it more restricted.
- `lens`: from classification.
- `version`: the detected source version, else the sync date.
- `source_skill`: from classification.
- `sensitivity`: from `diligence.sensitivity_tiers`, defaulted by folder (see the audience defaults above). This is what the packaging modes use for access control, so never leave it blank.

On Notion, metadata is page properties (read the live schema first). On Drive/SharePoint, metadata is rows in that folder's `_index` file, kept under `_internal/_index/` beside the room root, never inside the shared folder. On Confluence, labels plus a page-properties macro.

## 5. Version and archive (never delete)

- If an item already exists in the room and a **newer version** arrives: place the new version in the room, then **move the prior version to the archive** (`workspace_ops.archive_folder_name`, default `_archive/`, kept under `_internal/` beside the room root, never in a shared folder) under a path that preserves the folder and adds a timestamp, for example `_internal/_archive/02_Financials/model_2026-03-01T1200.xlsx`.
- Record the supersession in the index: what replaced what, when, and the version delta.
- If the incoming item is **older** than the room's copy, do not overwrite; flag a potential conflict for Audit.
- Deletion is never an option. A removed-at-source item stays in the room (flagged "source removed") until a human decides; if it must leave the room, it is archived, not trashed.

## 6. Deduplicate

- Compute a content hash (for example SHA-256) per file. **Identical hashes** mean one canonical copy in the correct folder; the others are indexed as references to the canonical copy, not re-copied.
- **Near-duplicates** (same title, different content; or high textual similarity) are reported for human judgment. Never auto-merge or auto-pick a winner.

## 7. Manifest

End every Sync with a manifest, grouped and counted:

- **Added** (newly copied finals), **Updated** (new version in, prior archived), **Indexed** (referenced, not copied), **Archived** (superseded), **Skipped** (unreachable or out-of-scope), **Flagged** (ambiguous final, version conflict, near-duplicate, source removed).
- Update the root index's "last synced" line with the date and the target stage profile.

Keep the manifest in chat and, optionally, append it to the room index so there is a running sync history.

## 8. The pitch receipt: which version of the story the room holds

The manifest says what moved. It does not say whether the room holds the current deck or last week's. Every Sync ends with a second table, printed and appended to the room index:

| Outward document | Spine | Ledger | Model | Generated | Now at the source (spine, ledger, model) | Stale |
|---|---|---|---|---|---|---|
| narrative-investor-deck.pptx | 1.4 | 14 | 2026-10-12 | 2026-10-12 | 1.6, 16, 2026-10-19 | yes |
| narrative-investor-teaser.pdf | 1.6 | 16 | 2026-10-19 | 2026-10-19 | 1.6, 16, 2026-10-19 | no |

The versions are read from the metadata `investor-pitch-ops` and `collateral-pitch-ops` embed in every document (for older Founder-OS projects, the `spine_version`), never guessed from a date. **A stale row is a line in the Audit punch list and a flag on the item in the room.** A document that exists at the source and not in the room appears as *not filed*, with the reason.
