# Packaging and access

Delivery is **hybrid**: an access-filtered view by default, plus a standalone export bundle on demand. Sensitivity is enforced hard, and every disclosure is logged.

## Sensitivity tiers (the gate)

Read `diligence.sensitivity_tiers`. The default meaning:

- **public** - shareable openly (pitch deck, public one-pager). Goes into any package.
- **confidential** - NDA-gated (financials, contracts, cap table, most of the room). Goes into a package only after the recipient is under NDA; the NDA status is recorded in the access log. NDA status is `signed` only when the signed NDA is a room item and the user confirmed the recipient.
- **restricted** - principals and counsel only (employee PII, active litigation detail, core IP/source, anything whose leak is irreversible). **Hard-blocked from packages by default.**
- **internal (never packaged, no override):** the investor pipeline, access log, Q&A tracker, evidence index, every `_index`, `_archive/`, claims ledger, `deal-intake.yml`, pitch spine, and board material for anyone but the board. They live under `_internal/` beside the room root, never in a shared folder. The FAQ leaves as a copy in `00_Overview`. An item enters a package only if its `audience` includes the recipient's class AND its tier is at or below the granted one.

## Hard-block rule for restricted

A `restricted` item never enters a package automatically. To include one:

1. The user must explicitly request that specific item.
2. A reason is recorded with the override (why this recipient needs it).
3. The access log captures the override, the item, the recipient, and the timestamp.

Never override silently, never override a whole tier at once, and never include restricted content in a board pack or investor view unless that exact body owns it and the override is logged. When in doubt, exclude and ask.

## Gating granularity

Gating is **file-level by default**: an item is either in the package or not, based on its tier and the recipient's access level. This is robust and auditable.

Document-level **redaction** (obscuring parts of a file while sharing the rest) is offered only when the user explicitly asks, and is treated as higher risk: it is fragile on PII and legal documents, must be reviewed by the user before sharing, and the redacted output is saved as a new file (the source is never modified). Prefer excluding a sensitive document over redacting it.

## Mis-tier handling

If an item's tier looks wrong for its content (PII tagged public, a deck tagged restricted for no reason), flag it before packaging. A too-open tag on sensitive content is a blocker: stop and confirm, do not ship it. Correct the tag in the room index with the reason logged; never silently retag a source item at its origin.

## Delivery mode A: access-filtered view (default)

On the data room platform (`dataroom.platform`), prepare a view scoped to the recipient's access level:

- **Notion:** a filtered view or a sub-page tree holding only items at or below the granted tier.
- **Google Drive / SharePoint:** a copy-curated folder containing only the permitted items.
- **Confluence:** a space or page tree holding only the items the tier permits.

The skill prepares the view and stops. It never changes sharing, sends an invitation or creates a link. It lists items, recipient and tier; the user grants access. A recipient's view never receives a new or updated item from Sync: each addition is a new confirmation and a new access-log row. A room folder open by link or to a whole organisation stops the run.

## Delivery mode B: export bundle (on demand)

When the third party needs an offline package:

- Assemble the permitted items into a standalone bundle: a zip preserving the canonical folder structure, or a single combined PDF for a reading package (use the relevant document skill).
- Stamp a cover sheet: company, stage/framework, generation date, sensitivity level of the bundle, and a contents index.
- An export is a **snapshot**: record its generation in the access log and note that it does not auto-update. Regenerate on material change.
- Never put `restricted` content in an export without a logged override.

## The access log (non-negotiable)

Maintained in `_internal/Access_Log`, beside the room root, never in a shared folder. One row per disclosure:

- recipient (name, organization), process (which raise / DD / audit / board),
- what was granted (view or export, which folders/items),
- sensitivity level granted, NDA status,
- any restricted-item overrides with their reasons,
- timestamp, and who authorized it.

In a live process the access log is updated at the moment of disclosure, not reconstructed later. It is the record that lets you answer "who saw what" months later, which is exactly what an examiner or a dispute will ask.
