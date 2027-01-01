# Setup

Exec-OS is configuration-driven. Every skill reads `.exec-os-config.yml` **first**, before doing any work. Set that file up once and every skill shares it.

## 1. Connect your platform

- **Notion** (default for the canonical data room): connect the Notion connector. data-room-ops reads and writes the data room pages and assembles packages from them.
- **Google Drive / SharePoint / Confluence**: connect if your data room lives there instead. Set `dataroom.platform` accordingly.
- **GitHub**: used to read linked Founder-OS repos when they are git remotes rather than local clones.
- For PDF/doc deliverables (board packs, DD evidence bundles) a document tool is used; no extra config needed.

## 2. Configure `.exec-os-config.yml`

The committed file is a **template** with placeholders: it holds no name, no path and no account of yours. Your real values live in `.exec-os-config.local.yml`, which git ignores and every skill prefers. Two keys are worth setting on day one: `workspace_ops.connector_scope` (a connector with no entry is not scanned) and `outreach.crm_location` (beside the room, never inside a folder that gets shared).

Key sections:

### `linked_founder_os_repos`
Point the skills at each Founder-OS company project (data-room-ops Sync, investor-pitch-ops and collateral-pitch-ops read them). Sync is not limited to these: any folder, drive or attachment named in a run is a source. Each entry is a `path` plus a `company` label. Paths may exist on disk even if a given Cowork session has not mounted them; skills degrade gracefully and report what they could not reach rather than failing.

### `dataroom`
- `platform`: where the canonical data room lives.
- `root_name`: the name of the canonical root folder/page.
- `canonical_structure`: the top-level taxonomy (see `skills/data-room-ops/references/canonical-structure.md`, which also defines the `real_estate` and `asset` profiles). Synthesized from Swiss venture DD standards; edit to taste, but keep the numbering so ordering is stable.
- `metadata_schema`: the fields stamped on every synced deliverable (audience, lens, version, source_skill, sensitivity).

### `realestate_os_repo`
Path of the RealEstate-OS repo. `scripts/sync_re_mirror.py` copies its investor teaser, its data room method and its knowledge files into Exec-OS unchanged, and `--check` reports drift. Run the sync after every RealEstate-OS change you want reflected here.

### `diligence`
- `default_jurisdiction`: `CH` for the Swiss venture context (high requirement).
- `stage_profiles`: which stages you raise/operate at; drives the applicable checklist and folder subset (seed is SICTIC-grade, M&A is acquisition-grade).
- `sensitivity_tiers`: what is shareable openly, NDA-gated, or principals/counsel-only. data-room-ops uses these for access control during a live process.

### `legal_desk` and `partnership_ops`
- `legal_desk.profile`: the name of the private skill that holds the legal desk profile (entities, jurisdictions, advisers, signatories, standard positions, templates): see `standards/legal-desk.md` §5. Never a path inside a repository.
- `partnership_ops.profile`: the same for partner deals (approvers, reviewers, folders).
- `email_calendar_ops.profile`: the private skill with one person's accounts, calendars, folders and rules.
- `onboarding_ops.profile` and `onboarding_ops.folder`: the private skill with the company's systems and administrators, and where the team and access register lives.

### `workspace_ops` (read carefully)
This section is a **safety boundary**, not a preference.
- `scope_paths`: the only folders the skill may scan and, in v1.1, reorganize.
- `never_touch`: an absolute blacklist. The skill never reads, moves, or touches anything under these paths. Keep `Library/Application Support`, `Keychains`, and `.ssh` here.
- `archive_folder_name` / `snapshot_folder_name`: where moved files and pre-action snapshots go. The skill **never deletes**; it moves to a timestamped archive.
- `confirm_batch_over`: batches larger than this require explicit confirmation (v1.1 Execute mode).

### `preferences`
- `visual_artifact`: `always | ask | never` for HTML dashboards and visual maps.
- `ai_ops_autonomous`: allow skills to chain steps without per-step confirmation.
- `language`: default output language.

## 3. First run

Start with the skill that matches your immediate need:

```
Bootstrap my data room on Notion.                      # data-room-ops
Sync the latest documents, including these attachments. # data-room-ops
Prep a seed-stage data room for SICTIC investors.      # data-room-ops
Write the bank teaser for the screen project.          # investor-pitch-ops
Write the sales deck from my Founder-OS project.       # collateral-pitch-ops
Build an investor list and score it.                   # investor-relations-ops
Write the technical dossier of this repository.        # engineering-stack-report
Send a dev status update on the product.               # engineering-stack-report
Explain milestone M2: what it was for, what changed.   # engineering-stack-report
Map the system and show me the open alerts.            # engineering-stack-report
Review the security of this repository.                # engineering-stack-report (read-only)
Map our tech stack: staging, production, roles, keys.   # engineering-stack-report (read-only)
What do we pay for, and what renews next?               # finance-ops
Build the budget of the year and check it each month.   # finance-ops
Scan my Documents folder and advise on cleanup.        # workspace-ops (read-only)
```

workspace-ops in v1.0 will only ever *advise*. It makes no filesystem change until Execute mode ships in v1.1, and even then only under the safeguards above.
