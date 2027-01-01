# Security review: what the report says about security, all the way round

Read when the mode is H, and inside every A, B and C: before running the security candidates, placing a candidate, writing a finding, or deciding where a piece of security content may be written.

A read-only review of the product's security posture, from what the repository and the reachable resources show. It runs on request (mode H) and inside every dossier, status update and milestone report.

**What it is not.** Not a penetration test, not an audit, not a certification, not a code review of a change. Nothing is attacked, scanned from outside or executed. The report says so in its first line, and every area not looked at is listed: an unexplained absence reads as a clean bill.

## 1. The ten areas

For each: what to read, and what counts as a finding. The examples are prompts, not a closed list.

| # | Area | Read | A finding is |
|---|---|---|---|
| 1 | **Secrets** | Tracked files that usually hold secrets; shapes of keys and tokens in code, configuration, pipeline files and history; how secrets reach the running system | A secret in the repository or its history; a secret file tracked; secrets passed in plain variables or baked into an image; no secret store; no rotation after an exposure |
| 2 | **Access and identity** | Who administers the host, the cloud, DNS and the registrar; branch protection; tokens and deploy keys with their scope and expiry; second factor as the host reports it | An account the product needs held privately by one person; no second factor; admin rights wider than the role; a long-lived broad token; a former collaborator still in; the default branch open to force-push or to merge without review |
| 3 | **Dependencies and supply chain** | Lock files; the update tool; advisories at the host; how pipeline steps and base images are referenced; runtimes against their end-of-life dates (verified in the run) | A manifest with no lock file; known vulnerabilities open past the team's limit; a step or image referenced by a movable tag; an end-of-life runtime; a dependency installed from an unpinned source |
| 4 | **Code, as patterns to verify** | Entry points and whether each passes an authorisation check; input handling at the boundaries; query construction; dynamic execution and deserialisation; debug switches; cross-origin and header configuration; what is logged | An entry point with no check found; input reaching a query, a shell or a template unescaped; debug left on; a wildcard origin with credentials; personal data or secrets in logs; home-made cryptography or a weak password hash |
| 5 | **Data** | Where personal data lives and flows; encryption in transit and at rest as declared; backups and the date of the last restore test; retention; fixtures and test data | A store reachable from the internet; a public bucket; no backup, or one never restored; real personal data in the repository; data sent to a third party that the documents do not name |
| 6 | **Infrastructure and network** | What is exposed and on which ports; certificates and their expiry; DNS records; infrastructure definitions and their public-access flags; how containers run | An admin panel or a staging environment open without sign-in; a record pointing at a resource that no longer exists; an expiring certificate; a rule open to everyone on an administrative port; a container running as root or privileged; production and staging sharing secrets |
| 7 | **Delivery** | Pipeline permissions; which events can reach secrets; who can deploy to production and with what review; where artefacts come from | A pipeline token with write access it does not need; secrets reachable from an outside contribution; a path to production with no review; an artefact of unknown origin deployed |
| 8 | **Third parties** | Each external service: what it receives, with which key and scope; whether incoming calls are verified | A key wider than its use; an incoming webhook accepted without verifying its sender; a service receiving personal data that no document names; one supplier whose failure stops the product |
| 9 | **Detection and response** | Logging, alert rules, who receives them; a security policy and a contact for reports; the dates of the last access review and restore test | Nothing would notice an intrusion; alerts land in one person's mailbox; no way for an outsider to report a vulnerability; signals open longer than the team's own limit |
| 10 | **Product-specific surface** | Whatever the architecture adds: uploaded files, payments, multi-tenancy, a public programming interface, a model that reads untrusted text or calls tools, a client that stores data on a device | Tenants not separated at the data layer; uploads served from the application's own origin; a model whose instructions can be overridden by the content it reads, or whose tools exceed its task; secrets inside a prompt or a client build |

**In the security register an area is one of ten names, exactly:** Secrets · Access and identity · Dependencies · Code · Data · Infrastructure · Delivery · Third parties · Detection and response · Product-specific surface. **Each of the ten is listed as checked, or as not checked with its reason**: the page does not build otherwise, because an area left out reads as a clean bill.

**Nothing is probed.** No request is sent to the product's domains or ports, no sign-in is tried, no port is scanned. "Open without sign-in" is read from configuration, basis `declared`, with "to verify by the owner". `observed` means read from the platform's own control plane.

`scripts/repo_facts.py --security-out <path outside every repository>` writes the draft of the register, with the ten areas marked "not reviewed yet", and produces the mechanical candidates for areas 1, 3, 4, 6, 7 and 9: code and infrastructure patterns to verify by path and line (dynamic execution, a shell or a query built from input, unsafe deserialisation, certificate checks off, debug left on, a wildcard origin, raw markup, a weak hash, a rule open to everyone, public storage), tracked secret-like files, secret shapes as a masked descriptor, manifests without a lock file, pipeline steps and base images on a movable tag, pipeline events that can reach secrets from outside, containers with no declared user, missing policy and update configuration. It prints what it did not cover (files not opened, binary or large files, the history), and its "none found" means the pattern did not match where it looked.

**A candidate is not a finding until it has been placed.** A secret candidate is placed from its descriptor alone: kind, path and line, variable name, length, whether the path looks like a fixture, the last commit on that line. The line is never opened, a file that holds secrets is never opened, and no command is run with the value in it. Whether the secret is live is asked of the owner; until the answer, the finding stands as `pattern`, and it is still reported at once. **The history is "not checked"** unless a scanner at the host reports on it: this skill never searches it, because every way of searching it prints what it finds.

## 2. The finding

One row per finding:

| Field | Content |
|---|---|
| `id` | Stable across runs: the area and a short slug |
| `area` | One of the ten |
| `what` | One sentence, in plain words, that a non-specialist understands |
| `evidence` | A pointer: path and line, a setting and where it was read, a record. Never the secret, never the payload. It stays in the security register and the internal dossier: it is not handed on and not written in a repository |
| `basis` | `observed` (read at the running resource in this run) · `declared` (in the repository) · `pattern` (looks like it, to verify) |
| `severity` | See the scale below, with the reason in the row |
| `remedy` | The smallest change that closes it, and what it costs |
| `owner` · `due` | Who and when, or `to confirm` |
| `first_seen` · `state` | The date it first appeared; `open`, `accepted` (by whom, when, why), `fixed` (verified in which run) |

**Severity, one scale for the skill's own findings.** Alerts keep the severity their source gave them (`references/signals.md`); these four words are only for what the review itself found.

| Severity | Meaning |
|---|---|
| **Critical** | Exposed or exploitable now, with no further step: a live secret in the repository, a store open to the internet, production reachable without sign-in |
| **High** | One realistic step from harm: a known vulnerability on a reachable path, an account without a second factor that administers production, secrets reachable from an outside contribution |
| **Medium** | Weakens a defence or widens the damage of another failure: no review before production, a movable reference in the pipeline, no restore ever tested |
| **Low** | Hygiene: a missing policy file, a stale collaborator with read access, an unpinned development dependency |

- **`pattern` findings never rank above medium** until someone has verified them: a search hit is not a vulnerability.
- **Nothing is softened and nothing is inflated.** A finding the owner has accepted stays in the table as `accepted`, with the reason.
- **A fixed finding is closed by reading the fix**, not by the absence of the pattern in a new search.

## 3. Where it goes, and at which tier

| Output | Carries |
|---|---|
| The internal dossier, chapter 10 | The full table by area, the areas checked and not checked, the alerts |
| The outside copy, chapter 10 | A posture summary: what is in place, counts by severity, the dates of the remediation plan |
| The status update, section 8 | Internal dossier: what is new, what closed, what is still critical or high, since the previous update. Outside copy and message: counts |
| The milestone report, section 8 | Internal dossier: in place, gaps to close with proposal and date, errors met. Outside copy: what is in place, and counts |
| The internal system page | The security view: findings by area and severity, alerts |
| A private repository (README, docs, the committed page and model) | **The date of the review and two totals, findings open and alerts open, or "not read".** No severity, no area. A zero is written only where something was read |
| A public repository, or one whose visibility was not read | Only that a security process exists and where to report |
| The reply in chat | A critical one first, before the outcome: a secret exposed, a critical vulnerability on a reachable path, production reachable without sign-in or down, an expiry within seven days. Critical and high in one line each: what, remedy and, for a secret, the file path. No line, no commit, no account holder |

- **Handed on, never duplicated.** A critical or high finding is offered to Founder-OS `risk-strategy` as a candidate risk, where it is scored with the others. Anything about personal data or a third party's terms is offered to `product-legal`. What is handed on is the identifier, the area, the severity and one sentence that states the consequence for the business, with no location and no mechanism ("customer data could be read by someone outside", never where or how): a risk register travels further than this one. The evidence stays here, and so does the technical finding. The business judgement is theirs.
- **Not checked** is its own list: the area, why (no access, not applicable, out of this run), and what would make it checkable.
- **The first review of a product** will usually find more than the team expects. It is delivered to the owner alone, before any outside copy exists.
- **From the register to the documents:** `build_system_view.py <model> --restricted <register> --findings` prints the tables of chapter 10 for the internal dossier; `--posture` prints the summary for the outside copy, with no text of any finding. Once its candidates are placed, the `candidates` list is deleted from the register.
- **The register file** (`security-register.json`, schema in `references/system-model.md`) also lists the alert sources read in the run: with none read, the page says "alerts: not read" and never zero.

## 4. When the CSO desk is installed (security-audit-ops, pentest-ops, app-quality-ops, test-quality-ops)

Exec-OS carries a dedicated security and quality desk. When it is present, mode H does not do the deep work by hand: it **delegates to `security-audit-ops`** and reads back its `security-findings.json` (schema in the CSO desk shared bridge, `engineering-stack-report-bridge.md`), then files the results into the ten-area register. The contract holds in both directions and the posture of this skill is never weakened.

Mapping of the ten areas to `security-audit-ops` modules: Secrets -> its secrets module (whole git history, which this skill never searches on its own); Dependencies -> its dependencies module (SCA, licences, SRI, unpinned actions, typosquatting); Code -> its SAST module; Infrastructure, Delivery, Access -> its infra-config module (Cloudflare, GitHub, DNS); Product-specific surface and a model that reads untrusted text -> its ai-app and attack-surface modules; Third parties and Detection -> read as before, corroborated by its threat-model and attack-surface. `security-audit-ops` also ingests other scanners' output (`scanner-triage.md`), so a Dependabot or code-scanning alert enters the same register already triaged.

What stays automatic and what does not. `security-audit-ops` is read-only and safe, so mode H may run it automatically as part of a dossier, status update or milestone report. `test-quality-ops` may run too when the suite runs locally with no external effect. **`pentest-ops` and `app-quality-ops` touch a running system**, so they never run automatically inside engineering-stack-report: mode H names them as offered, and they run only on the owner's explicit go and against a test copy, under their own rules of engagement. This preserves this skill's promise that nothing is probed, scanned from outside or executed.

Tiers are unchanged: the internal dossier may carry the detail `security-audit-ops` produces; the external copy carries none of it, no secret, no exploit path, only that a review was done and its headline posture. If the CSO desk is not installed, mode H runs the ten-area review by itself exactly as in sections 1 to 3.

**The dashboard is engineering-stack-report's job.** The CSO skills produce data (`security-findings.json`), a written report and an immutable evidence bundle (in their `audit_evidence` folder); they do not draw dashboards. The security and quality posture dashboard, the per-area charts and the trend between two audits are built here, in the **Live view** (mode G), from the latest `security-findings.json` and the dated bundles in `audit_evidence`. So the visual lives in one place and the trend is read from the compliance trail, not from a rewritten state. Live view stays within the tiers: the external page carries figures and posture, never a finding's detail, a secret or an exploit path.

## Check lines

Printed in the self-check of SKILL.md section 14, never assumed: `security review`, `secrets found`, `tiers`.
