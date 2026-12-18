# Recovery: can the data come back, and can a user undo a mistake

**Shared by `app-quality-ops`, `security-audit-ops` and `pentest-ops`.** Each skill runs the part its rules allow: `security-audit-ops` reads the code and the configuration (sections 1 to 5, read-only); `app-quality-ops` exercises the user side on a test copy (section 6); `pentest-ops` attacks the restore and version endpoints and checks that copies are not served (section 7). Every check produces evidence through the shared finding engine (file and line, a reproducible proof, the test that covers it). **A question is not a check**: "are there backups?" never appears in a report; the answer to each check below does.

> Three audits in a row missed three recovery defects, found only because the founder asked: the full export did not carry the version history and the feedback, so a restore would have lost every version; there was no copy outside the provider, so a lost or blocked account left only a manual copy someone might remember; and a user who got an edit wrong could undo it only in the same session, because saved versions were visible to coordinators only.

## 1. Completeness of the copy

1. **List the tables of the schema** from the migrations (or the ORM models, or the schema file), in their latest state.
2. **List what the copy exports**: the export endpoint, the dump script, the backup job, read in the code.
3. **Compare.** Every table or column outside the copy is a finding: name it, say what a restore would lose ("every version of every document"), point to the migration that added it and the export that did not follow.
4. **Print:** `tables in schema <n> · in the copy <n> · missing <list>`.

## 2. Restore, proven

- **The copy loads into an empty database with today's schema and the row counts match, table by table.** That is the proof; a restore described in a document is not.
- **If the repository has no automatic test that does this** (in CI, or as a script with a recorded run), it is a finding, not a recommendation. Severity follows what a failed restore would lose.
- Where the skill may run code (`app-quality-ops`, `pentest-ops` on a local copy): run the restore on a scratch database and print the counts. Where it may not (`security-audit-ops`): read the test, and say whether it exists, what it compares and when it last passed in CI.

## 3. Copies off the provider (3-2-1, adapted)

| Check | Pass when |
|---|---|
| A copy outside the main provider | at least one copy lives with another provider or on media the main account cannot delete |
| Encrypted | authenticated encryption (AES-GCM, ChaCha20-Poly1305); no unauthenticated mode, no home-made scheme |
| The key elsewhere | the private or decryption key is neither with the copy, nor at the main provider, nor in CI; CI holds only a public key or an encryption-only key |
| Post-quantum posture | key wrapping follows current guidance: ML-KEM-1024 where the runtime supports it, a hybrid or P-384 where it does not yet (some LTS runtimes), stated as a dated limit with the date to revisit |
| Fresh | the date of the last successful copy, read from the job history, inside the agreed interval |
| Kept | retention in days, written down and matching what the jobs do |
| Owned | a named person holds the key and knows how to restore |

Each failed row is a finding. The report prints the date of the last good copy and the retention.

## 4. The provider's own window

Read what the provider keeps on its own (point-in-time recovery of a managed database: often 7 days on a free tier, 30 on a paid one; object versioning on storage; retention of CI artifacts) and the interval of the project's own copies. **Compute the gap**: a mistake discovered after the provider's window and before the next good copy is unrecoverable. Print it in days.

## 5. Changes that break the copy (CI and PR review)

A pull request that adds a table, a column or a store **without updating the export and the restore test** is flagged at review. This is how the first defect in the story above was born: a migration added the version table and nobody touched the export. The check: any change under the migrations or the schema with no change under the export and the restore test is a finding on that PR.

**The copy job's credentials:** the token that runs the copy has the minimum permission (read on the database, write on the copy destination only); no token in CI can write to production data. Read the declared scopes where the provider exposes them, and the workflow that uses them.

## 6. Recovery on the user's side

For **each role**, the task "I got it wrong, I want to go back", in four timings:

| Timing | The user can |
|---|---|
| Right away | undo |
| After reloading the page | still undo, or find the previous version |
| The next day | return to the version before the mistake |
| After a colleague saved over it | find and restore their own earlier version |

And, for every way back:

- **It respects permissions**: whoever cannot write a document cannot restore it either.
- **A restore is itself undoable**: it creates a new version, it never deletes the later ones.
- **A restore does not change system fields** the server protects (owner, assignee, creation date, status set by a workflow).
- **The report carries one fixed line:** `what the user loses if they get it wrong: <answer per role>`, beside usability and accessibility.

## 7. Attacks on versions and restore, and on the copies

When an endpoint that lists versions or restores one moves from a restricted role to everyone (with limits), test:

1. Read the versions of a document I cannot read.
2. Restore a document I cannot write.
3. Use a restore to change a field the server protects (owner, assignee).
4. Restore a version that was deleted, or one from a different document by changing its identifier.
5. Get round the write limit by restoring instead of writing.

**The copies are not served:** request the copy paths, the artifact names, the export file extensions and the backup folders from the public site; any answer other than not found is a critical finding.

## Checks for this file

- [ ] Schema compared with the copy, missing tables named with what a restore loses.
- [ ] Restore proven by counts, or its absence reported as a finding.
- [ ] Off-provider copy, encryption, key location, freshness, retention and owner each passed or failed with evidence.
- [ ] Gap between the provider's window and the copies computed in days.
- [ ] User-side recovery tested per role in four timings, with the fixed report line.
- [ ] Version and restore endpoints attacked; copy paths requested from the public site.
