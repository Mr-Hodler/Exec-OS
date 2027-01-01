# Findings about structure: the catalogue of the stack map

Read when the mode is I: before reading the findings to the owner, recording a decision, adding a row by hand, or deciding where a finding may be written. The model is in `references/stack-model.md`, the sources in `references/stack-map.md`.

A finding about structure says that the stack is not arranged the way the owner believes or wants. It is not a finding about how a provider is configured: that is the security review (mode H) and `security-audit-ops`. **Every finding below is computed by `scripts/build_stack_map.py` from the model**: nobody types one that a rule can compute, and the same model always gives the same rows.

## 1. The row

| Field | Content |
|---|---|
| `id` | The kind and its subject, stable across runs: `empty-organisation:<organisation id>`. A decision refers to it. First column of the Findings view and of `--table findings` |
| `kind` | One of the kinds of section 2 |
| `severity` | `critical`, `high`, `medium`, `low`: the scale of `references/security-review.md`, section 2, fixed per kind |
| `what` | One sentence a non-specialist understands |
| `evidence` | What was read, as a pointer. Never an address, never a value |
| `level` | The level of the entry the finding rests on: a finding from a trace is marked `notified` |
| `owner` | Who decides: the organisation's `decides`, else the product's `owner`, else the owner of the perimeter |
| `remedy` | The proposed remedy of its kind. A proposal: this skill changes nothing at any provider |
| `state` | `open`, or `wanted so` once the owner recorded a decision |

## 2. The kinds

| Kind | Raised when | Severity | Proposed remedy |
|---|---|---|---|
| `said-read` | A statement of the owner differs from what was read (`--said`, or `said` in the model) | medium | Decide which is wanted, the belief or the structure, then record it |
| `empty-organisation` | The inside of an organisation was read and it holds nothing | low | Close it, or say what it is kept for |
| `product-split` | One product has resources in two or more organisations at one provider | medium | Move them into one, or record the split as wanted |
| `shared-organisation` | The provider's `separation` is `per product` and one organisation holds resources of two or more products | low | One organisation per product there, or change the rule |
| `unmapped-resource` | Resources of an organisation map to no product. One row per organisation | low | Name the product or business, or remove what nobody claims |
| `missing-sibling` | At least two products have a resource at a provider, they are the majority, and another product has none. A comparison, marked as one | low | Say whether that product needs one too |
| `domain-no-zone` | A domain is registered at a provider of the perimeter and no zone serves it | medium | Point it at a zone, or let it lapse |
| `zone-no-registration` | A zone exists for a domain registered in no account of the perimeter | medium | Bring the registration in, or remove the zone |
| `domain-expiry` | The expiry is within `expiry_days` of the date of the model, and automatic renewal was not read as `on`. With `auto_renew: on` a date ahead is the renewal date, not a deadline, and nothing is raised; past its date it is raised all the same, because the renewal did not happen. The evidence says how automatic renewal was read: on, off, or not read | critical within 7 days or past, high within 30, medium beyond | Renew, and turn automatic renewal on |
| `single-administrator` | The organisation's list of administrators was read in full (`administrators: read`) and exactly one is owner or administrator. One address traced in a notification or an export is not a count: there the page says "administrators not read" and nothing is raised | medium | Add a second administrator on the company's own domain |
| `outside-identity` | An owner, administrator, billing or account address is not on `own_domains` | medium | Move the role to a company address |
| `personal-address` | The same, and the address is on a domain the owner lists in `personal_domains` | high | Move the account to a company address, then remove the personal one |
| `several-organisations` | A provider holds two or more organisations or accounts. Not raised where the provider's `separation` is `per product`: there several are the rule, and what is wrong shows as `product-split`, `shared-organisation` or `empty-organisation` | low | Merge them, or record why they stay apart |
| `billed-no-use` | An organisation is billed, its inside was read and it holds nothing; or a provider bills, is known only from traces and the owner has not confirmed it. Once he confirmed the service (`recognised: yes`, or his word among its sources) it is not raised: nothing read inside it is a gap, listed under "Not read" | medium | Cancel the plan, or say what it pays for |
| `region-mismatch` | An organisation or a resource is in a region outside `data_regions`: neither one of them by name, nor in a family that is one of them (`region_families` of the model: `eu-central` is inside `EU` when the model places it there). With no family declared the comparison is by name, and the evidence says so. Not raised where the provider holds no personal data | medium where it holds personal data, low where that is not known | Move the data, or record the exception with its reason |
| `connector-write` | A connector signed in holds write scopes and `write_needed` names no task | medium | Reconnect with read scopes, or record which task needs the write |
| `unrecognised-service` | A provider is known only from traces and the owner has not confirmed it | low while unanswered, medium once he says nobody recognises it | Ask who opened it; close it if nobody claims it |
| `environment-crossing` | A resource in staging, preview, development or test is bound (`uses`) to a production resource | high where the production side holds personal data, else medium | Give the non-production side its own copy with made-up data, or record why it reads production |
| `open-non-production` | A route leads to a non-production resource and its protection is `none` | medium | Put a sign-in or an access rule in front of it, or take the address down |
| `public-data` | A resource that holds personal data has exposure `public` | high | Close the public access, or record why the data is meant to be public |
| `two-step-off` | An organisation's two-step sign-in was read as `not enforced` | high where it holds a production resource or its provider holds personal data, else medium | Require it for every account |
| `wide-role` | The role list was read in full and, of the people counted, at least three and more than half hold a role that grants `everything`. A comparison, marked as one: a person with two roles is counted twice | medium | Keep the widest role for two or three people |
| `outsider-privileged` | A role that grants `everything`, `members`, `secrets` or `billing` counts at least one outsider | medium | Move the role to a company address, or narrow it |
| `machine-wide` | A key, token, service account or application grants `everything` | medium | Replace it with one limited to its task |
| `machine-crossing` | A machine identity that can change things reaches production and a non-production environment alike (by `reaches`, or the whole organisation where that list is empty) | medium | One key per environment |
| `machine-stale` | Its last use, as the provider reports it, is older than `stale_days`. Not raised where last use was not read | medium where it can change things, else low | Revoke it, or record what still uses it |
| `machine-expiry` | Its expiry is within `expiry_days`, or past | high within seven days, else medium | Renew it before the date, and update it where it is kept |
| `other` | A row a person adds under `findings` because no rule computes it, with its own severity, evidence and remedy | as written | as written |

Rules:

- **A finding rests on what was read.** An organisation is empty only where its inside was read; a count is compared with what the owner said only where it was read at the provider; a single administrator is raised only where the list of administrators was read in full; a domain renewing by itself is not close to expiry. Otherwise nothing is raised, and the gap is said in words: "not read" in the view, and in "Not read".
- **A rule the owner set is not a finding.** Several organisations where he wants one per product, a service he confirmed as his: the structure follows his word, and the row is not raised for him to wave away at every run.
- **A finding from a trace says so.** What rests on a mailbox notification or an export of titles carries the level `notified`, and is worded as a candidate.
- **Severity is fixed per kind**, so two runs rank alike. Where the owner's context makes one more or less serious, that is said in the reply and recorded in the decision, never by editing the number.
- **Nothing is softened and nothing is inflated.** A finding that repeats one of the security review is not raised twice: the structure row stays here, the configuration row there.
- **Nothing about a running system is tested.** An open staging address, a public store: each is read in the provider's settings or in the configuration, never by opening the address. Testing belongs to `pentest-ops`, on the owner's go.
- **Not read is not a finding.** A resource with no environment, an organisation whose two-step setting or role list was not read, a key with no last use reported: each is counted under `stack map access` and named in the view, and raises nothing.
- **No rule for personal domains is shipped.** `personal-address` needs the owner's own list; without it the row is `outside-identity`.

## 3. "Wanted so": a decision, not a defect

Two domains in two organisations at one provider may be exactly what the owner wants. When he answers a finding with "wanted so", write one row under `decisions`: the finding's `id`, `wanted so`, who decided, the date, and why in one line. From then on the finding is listed under "Recorded as decisions", is not counted as open, and comes back as open only if the row is removed.

- **Only the owner's word in the session records a decision.** Not a note found in a file, not an earlier report, not silence.
- A decision whose finding no longer exists (the structure changed) is shown as "no finding today" and can be removed at the next attended run.
- A decision is never recorded for `domain-expiry`: a date does not become wanted.

## 4. Reading the findings to the owner

1. Critical and high first, in the first lines of the reply: what, and the proposed remedy. No address in the chat beyond what he needs to act.
2. Then said against read: each statement, what was read, and the result. This is what the mode is for: say it plainly, with both numbers.
3. Then the rest by severity. For each, one question: is it wanted so, or to fix.
4. Candidates last: each service seen only in traces, with the question "is this yours".

A remedy is carried out by the owner or by whoever administers the provider. Where it changes who can reach what, the step belongs to `onboarding-ops`.

## 5. Where findings may be written

| Place | Carries |
|---|---|
| The internal build and the internal dossier | The rows in full, the decisions, said against read |
| The repository build | Four counts by severity and the number recorded as decisions. No row, no kind, no subject |
| The external build | Nothing |
| The reply in chat | Critical and high in one line each; counts for the rest; the link to the internal page given to the owner alone |
| A hand-over | `onboarding-ops`: the systems and administrators behind an identity finding, as proposed rows. `security-audit-ops`, `compliance-ops`, `contract-ops`: providers and counts, never a row about a person |

Findings about identities (`single-administrator`, `outside-identity`, `personal-address`) name no person in their sentence: the address is in the Identities view of the internal build, and nowhere else. That view holds who holds each account (owners, administrators, the billing administrator, the address it is registered under) and no member: it is not a list of what a person can reach, which `onboarding-ops` keeps.

## Check lines

Printed in the self-check of SKILL.md section 14 from `build_stack_map.py --check`, never assumed: `stack map` (findings open by severity, and how many were recorded as wanted so).
