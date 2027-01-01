# Config and handoff (data-room-ops)

## Reading config, always first

Every run begins with `.exec-os-config.yml`, or `.exec-os-config.local.yml` when it exists (machine-specific paths). Fields this skill depends on:

- `dataroom.platform`, `dataroom.root_name`, `dataroom.canonical_structure`, `dataroom.metadata_schema`.
- `diligence.default_jurisdiction` (read it; there is no built-in default), `diligence.stage_profiles`, `diligence.sensitivity_tiers`, `diligence.qa_tracker`.
- `linked_founder_os_repos` and any other source the user names for this run (`sync-protocol.md` §1).
- `workspace_ops.archive_folder_name`, reused as the room's archive convention, kept under `_internal/` beside the room root.
- `preferences.visual_artifact`, `preferences.language`.

Never hardcode a platform, an ID or a tier.

## Resolving the subject

One subject per run: a company, a real estate project or an asset. Resolve it from the user's request, else from the active folder's mapping to a configured entry, else ask once. Never package two subjects together, never default silently when several are configured. Record the profile (`company`, `real_estate`, `asset`) in the room index at Bootstrap.

## Graceful degradation

- A source path unreachable: do the rest, report it under "skipped: unreachable" with the path and the reason. Never fail the run.
- A connector on the wrong account stops that source: the user reconnects it or hands the files over. No browser session is used to reach internal documents.
- The room's platform unavailable: stop before writing or disclosing anything, explain what is missing, offer to continue once connected. Never write a partial room or ship a partial package from a guessed location.
- A config field missing: use the documented default where one exists and flag the gap; ask for safety-relevant fields with no safe default.

## Inside this skill: the library and the counter

The data room modes (Bootstrap, Sync, Audit) build the library; the diligence modes (prep, grant submission, DD support, FAQ, audit prep) package it for a named examiner. They share three contracts:

1. **The structure is stable.** Numbering and folder meaning per `canonical-structure.md` and the chosen profile.
2. **Every item carries the full metadata**, `sensitivity` and `audience` above all. Packages are built from the tags; an item without `sensitivity` is treated as `restricted`.
3. **Audit is the single gap list.** The diligence modes consume it and add audience, sensitivity and the access log; they never recompute what is missing.

The diligence modes write only into `_internal/` beside the room root (Q&A tracker, evidence index, access log), never into a shared folder. The published FAQ leaves as a copy in `00_Overview`. They never edit source items. A configuration that still places a tracker, the investor pipeline, an `_index` or `_archive/` inside the room is not followed: the file goes under `_internal/` and the user is told.

**A missing or stale room stops the package.** If the room does not exist, or the Audit is older than the last Sync or flags blockers for this examiner, run Bootstrap, Sync or Audit first. Packaging a stale or incomplete room is worse than a short delay.

## Routing missing items, never fabricating

When a checklist item or a DD question has no evidence in the room:

1. It exists at a source: Sync it.
2. It does not exist yet: route a **produce request** to the skill that owns it. Founder-OS for strategy, numbers, product and legal (for example `financial-planning`, `revenue-business-model`, `corporate-legal` for an SHA, term sheet or cap table); `investor-pitch-ops` for a teaser, memo, instrument note or waterfall memo; `collateral-pitch-ops` for customer-facing material; `engineering-stack-report` for the outside copy of the technical dossier of a software product: the architecture, the engineering evidence and the security posture as a summary. Its internal dossier and its security register are never requested for a room. A real estate project of the company that owns RealEstate-OS does not belong in this room at all: it stays in `realestate-os:dd-dataroom`.
3. Mark the row **missing** with owner, route and expected date. Never answer from assumption.

## Handoffs with the other Exec-OS skills

- **investor-relations-ops**: when an investor or a lender reaches diligence in the pipeline, the data room work moves here; this skill reports readiness back to the pipeline. **Every document that skill sends is a disclosure** and gets its row in this room's `Access_Log` (under `_internal/`), beside the touch in its CRM. The board pack and investor letters that skill writes are filed here by Sync, with their audience.
- **investor-pitch-ops and collateral-pitch-ops**: they write; this skill files. A document that fails its verification line is indexed as draft, never copied as final.
- **workspace-ops**: organizes the raw working folders. If Sync meets a chaotic source, it may recommend a workspace-ops Scan or Advise pass on it; it never reorganizes a source itself. workspace-ops never builds or curates the room.
- **Legal**: this skill assembles evidence and drafts factual answers; legal judgment and formal opinions go to counsel, prepared by the legal desk (`corporate-legal`, `funding-round-ops`, `contract-ops`, `ip-legal`, `ma-ops`, `compliance-ops`) or Founder-OS `product-legal`.
- **Scheduling**: recurring audits or readiness checks may register a scheduled task; the logic stays here. A scheduled run drafts into its working folder and stops: no send, no share, no Sync into a room, no archive move, no new scheduled task. Registering one needs the user's go, with what it will read and write.
