# Sync protocol

Sync is **hybrid**: index everything by reference, copy only the approved finals into the room. The goal is a room that is stable enough to show an examiner, with an unbroken trail back to the live Founder-OS source.

## 1. Resolve sources

- From `linked_founder_os_repos`, find the entry whose `company` matches the target. Its `path` is the **Founder-OS project root**: the folder that holds `START-HERE` (`.md`, `.docx` or `.html` by the project's platform) and `.founder-os-config.yml`. Deliverables live in its numbered subject folders (`00-strategy` to `11-brand`, per Founder-OS `file-hygiene-convention.md` section 6), never in an `outputs/` folder.
- **Read `START-HERE` first.** It is the project index (Founder-OS C11): one row per deliverable with its path, what it says, the producing skill and a stale mark. Sync walks the index, then the folders for anything the index missed, and reports the difference.
- If the path is unreachable (not mounted, moved, offline), record it in the manifest under "skipped: unreachable" and continue with the sources you can read. Never abort the whole Sync for one missing source.
- **The version signal is inside the file, not in its name.** Founder-OS filenames are canonical and carry no version or date (unless the project runs `filename_mode: dated`); the version is the internal changelog block near the top of every deliverable (file-hygiene section 2), and for narrative deliverables the `spine_version` in the embedded metadata. Read those. The file mtime is the fallback and is labelled as such.

## 2. Classify each deliverable

For each candidate file, decide:

- **Canonical folder** (00 to 09): map by Founder-OS subject folder first, by content where a folder holds mixed items.

| Founder-OS folder | Room folder |
|---|---|
| `09-narratives/` (investor deck, teaser, IM, business plan) | `00_Overview` |
| `06-legal/corporate/` (bylaws, SHA, cap table, live terms) | `01_Corporate_&_Governance`, cap table to `08_Cap_Table_&_Financing` |
| `04-revenue-business-model/financials/` (statements, budget, use of funds) | `02_Financials` |
| `04-revenue-business-model/` (business model, pricing) | `07_Market_&_Commercial` |
| `06-legal/product/` (ToS, privacy, AI and data compliance) | `03_Legal_&_Compliance` |
| `06-legal/ip/` | `04_IP_Data_&_Security` |
| `03-product/` (product definition, architecture page, roadmap, feature map) | `06_Product_&_Technology` |
| `02-market-intel/`, `07-gtm/`, `01-validation/` (ICP register, value proposition, evidence) | `07_Market_&_Commercial` |
| `10-metrics/` | `09_Traction_&_Metrics` |
| `05-risk/` | `00_Overview` (risk narrative) and `99_DD_QA_&_Trackers` (register) |
| `11-brand/` | `00_Overview`, only the brand book and the one-pager |

- **lens:** finance, legal, product, commercial, governance, hr, ip. One primary lens per item.
- **source_skill:** read from the `START-HERE` row or the file's own metadata (for example `market-intel-gap`, `revenue-business-model`, `metrics-dashboard`). Never inferred from a guess.
- **final vs draft:** "final" means safe to show an examiner. Signals, in order: a copy in the project's `_snapshots/` (an explicit founder-requested snapshot, such as a diligence copy) · the deliverable's own Tab 0 line **whether any output is safe to quote externally** and its placeholder count (Founder-OS C4, R8) · a `stale` mark in `START-HERE` means not final · a narrative deliverable is final only when its `spine_version` matches the current spine. When unsure, treat as draft: index and flag, do not copy.

## 3. Hybrid pickup

- **Index every relevant deliverable** by reference: record title, source path (as a descriptive link, never a bare URL), classification, and detected version in the room's index.
- **Copy into the room only finals.** A copied item is a stable snapshot the examiner sees. A draft is indexed and flagged ("final pending"), not copied.
- If "final" is genuinely ambiguous, index and flag for one confirmation rather than copying a possibly-wrong draft into an examiner-facing room.

## 4. Stamp metadata

Apply the full `dataroom.metadata_schema` to every item (copied or indexed):

- `audience`: default by folder. 00 = public/investor; 02, 03, 08 = confidential; PII, litigation, key IP = restricted. Refine if the source declares an audience.
- `lens`: from classification.
- `version`: the detected source version, else the sync date.
- `source_skill`: from classification.
- `sensitivity`: from `diligence.sensitivity_tiers`, defaulted by folder (see the audience defaults above). This is what investor-ops uses for access control, so never leave it blank.

On Notion, metadata is page properties (read the live schema first). On Drive/SharePoint, metadata is rows in the folder's `_index` file. On Confluence, labels plus a page-properties macro.

## 5. Version and archive (never delete)

- If an item already exists in the room and a **newer version** arrives: place the new version in the room, then **move the prior version to the archive** (`workspace_ops.archive_folder_name`, default `_archive/`) under a path that preserves the folder and adds a timestamp, for example `_archive/02_Financials/model_2026-03-01T1200.xlsx`.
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

## 8. The narrative receipt: which story the room holds, and whether it is current

The manifest says what moved. It does not say whether the data room holds the current deck or the green one from last week, and on one project the founder could not tell. Every Sync ends with a second table, printed and appended to the room index:

| Narrative artefact | Spine version it carries | Generated | Spine version now (from the repo) | Stale |
|---|---|---|---|---|
| narrative-investor-deck.pptx | 1.4 | 2026-10-12 | 1.6 | yes |
| narrative-investor-teaser.docx | 1.6 | 2026-10-19 | 1.6 | no |

The spine version is read from the metadata narrative-assets-ops embeds in every deliverable, never guessed from a date. **A stale row is a line in the Audit punch list and a flag on the item in the room**, so an investor-facing file two spine versions behind is visible before an investor opens it. Where a narrative deliverable exists in the repo and not in the room, it appears in the table as *not filed*, with the reason.
