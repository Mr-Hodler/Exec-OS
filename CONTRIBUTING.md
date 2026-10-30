# Contributing to Exec-OS

Thanks for improving Exec-OS. This is a skill/plugin suite, so most contributions are edits to Markdown rules and the config schema, not code.

## What lives where

- `skills/<skill>/SKILL.md` - the orchestrator for each skill. Change this for workflow, modes, or triggers.
- `skills/<skill>/references/*.md` - the rule library for each skill (checklists, taxonomies, operations, safeguards).
- `.exec-os-config.yml` - the shared config every skill reads first. Extend the schema here when a skill needs new settings, and document the addition in SETUP.md.
- `.claude-plugin/` - plugin and marketplace manifests. Bump versions here on release.
- `standards/` - rules shared by every skill (evidence, intake, pitch spine, KPIs, deck kit, print and build, verification). Bundled into every package by `scripts/build.py`.
- `knowledge/`, `skills/investor-pitch-ops/references/real-estate/`, `skills/investor-pitch-ops/references/build-notes.md`, `skills/data-room-ops/references/real-estate/`, `skills/data-room-ops/templates/dataroom/` - **a mirror of RealEstate-OS. Never edit here**: edit in RealEstate-OS and run `python3 scripts/sync_re_mirror.py`.

## Ground rules for edits

These mirror what the skills enforce on their own output, so the repo stays consistent with what it preaches:

- **No em dashes (-) anywhere** in docs or skill text. Use a comma, a colon, parentheses, or split the sentence.
- **No bare URLs.** Embed links in descriptive text.
- Keep rules **dense and specific**. Prefer a concrete rule over a vague principle.
- **Safety is non-negotiable** in workspace-ops: never weaken a safeguard (never delete, archive + snapshot + undo log + confirmation + blacklist). Adding safeguards is welcome; removing one is not.
- Every skill **reads `.exec-os-config.yml` first** and degrades gracefully when a path or platform is unreachable. Preserve that contract.

## Proposing changes

1. Fork and branch from `main`.
2. Make focused edits with a clear commit message.
3. If behavior changes, add an entry under "Unreleased" in `CHANGELOG.md`.
4. Open a pull request describing the motivation and any before/after examples.

## Versioning

Semantic Versioning. Bump the version in `CHANGELOG.md`, `.claude-plugin/plugin.json`, and `.claude-plugin/marketplace.json` (both `metadata.version` and the plugin entry) together on release. Run `python3 scripts/sync_re_mirror.py --check` and `python3 scripts/build.py` before committing.

## Testing a change

Install the plugin locally and run the affected skill against a scratch workspace:

```
/plugin marketplace add /path/to/Exec-OS-Repo
/plugin install exec-os@exec-os
```

For workspace-ops, always test against a disposable copy first and confirm no file is ever deleted, only archived.
