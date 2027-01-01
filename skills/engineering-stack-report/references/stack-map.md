# Stack map: the whole stack of a perimeter, and where each fact comes from

Read when the mode is I: before naming the perimeter, reading any of the six sources, handing rows to another skill, or scheduling a refresh. The limits are in `references/safe-operation.md`, section 9; the model and the page in `references/stack-model.md`; the findings in `references/stack-findings.md`.

The other modes report on one product. This one reports on **the perimeter the owner names**, a company or a group: which providers, which organisations or accounts at each, what is inside, which product each thing belongs to, which domains sit where, who holds each account, which connectors this session holds. Two domains may sit in two organisations at one provider for good reasons: what matters is that the owner sees it and decided it.

## 1. The perimeter

- **The owner names it**: the company or group, its products and businesses, the domains that are his, the company's own mail domains, the mailboxes for this run, the region he states for his data.
- **Nothing read widens it.** A domain found in a record, an organisation a connector also reaches: each is a candidate the owner confirms, never added by the run.
- **Outside the perimeter** (a private account, another company a connector reaches): not opened. A connector that reaches outside is counted, with the kind of its provider and nothing else: never its name, never the address it is signed in as, never what it reaches. `--check` refuses those fields on it.

## 2. Six sources, each with the level it can prove

Build the inventory from all of them, never from one. Every service records every source that showed it (`seen_in`), and its level is what the strongest of them proves.

| # | Source | What is read | Level |
|---|---|---|---|
| 1 | Connectors signed in in the session | Who it is signed in as, the organisations or accounts it reaches, what is inside each (names, counts, regions, dates, environment, bindings, routes and what protects them), the owners and administrators of each where returned and whether that list was read in full, the roles with how many hold each (never the list of members), whether two-step sign-in is required, the keys and tokens by name with scope and last use, scopes read or write | `observed` |
| 2 | The repositories of the perimeter | Configuration and deploy files, dependency manifests (a vendor's library means a service), the **names** of environment variables and pipeline secrets, infrastructure definitions (environments, routes, bindings), container build and compose files (images, the registry they are pulled from, the services that run them), the pipeline's deploy targets, each product's `docs/resources.md` | `declared` |
| 3 | Public records of the domains the owner names | Name servers, mail exchangers, text records, a short closed list of host names, registration data | `declared` |
| 4 | Service notifications in the mailboxes the owner names | Sender's domain, the address it was sent to, subject, date | `notified` |
| 5 | Exports the owner hands over | `provider export`, a list the provider itself produced: domains at the registrar, applications connected to the workspace or the sign-on, integrations installed at the code host, members with their roles, keys and service accounts with last use, the inventory of a cloud account (`references/stack-access.md` says which to ask for, per kind of provider). `trace export`: item titles and addresses from a password manager, payee names from accounting | `declared` for the first, `notified` for the second |
| 6 | What the owner says | His statements, recorded as such | `said` |

`unknown`: referred to somewhere, verifiable nowhere.

**Nothing is "in use" unless `observed` or `declared`.** The status is computed, never typed: `in use` · `candidate` (seen only in traces) · `confirmed by the owner, not read` · `not recognised` · `said, not read` · `unknown`.

## 3. How each source is read

**Connectors.** Start with the "who am I" call where the connector has one; without it, "signed in as: not read". Then the organisations, then what is inside each, by kind: metadata only (`references/safe-operation.md`, section 3). **Of the people, keep who holds the account and nobody else**: its owners, its administrators, its billing administrator, the address it is registered under. An organisation's `administrators` is `read` only where the provider returned the whole list: one address traced in a notification is not a count. **Members are not kept**: who can reach what, person by person, is the register of `onboarding-ops`. Scopes are what the connector reports, or what its tools show: one that creates, changes or deletes means it could write. **A write is never tried to find out.** A connector installed and not signed in is listed, never signed in by this skill.

**Environments, containers, network.** An environment is written where a source shows it: the provider's own field, a separate account or project, a label, the deploy configuration; a name that only looks like one (a suffix) is asked of the owner and left empty until he answers. What uses what is read from bindings and configuration. A route and its protection are read in the provider's settings or in the infrastructure definitions: **no address is opened and nothing is scanned**. Containers are read from the registry and the service that runs them, or from the build and compose files: names and tags, never a layer, never a variable's value.

**Roles and machine access.** Per organisation: the roles that exist, what each grants (in the seven words of the model), how many people, outsiders and machines hold each, whether two-step sign-in is required. Every key, token, deploy key, service account, pipeline identity, installed application and webhook **by the name the provider shows**, with its scope, what it reaches, its last use and its expiry, and where it is kept by name (the pipeline's secret store, a password manager). **The value of a key is never read, listed, asked for or pasted**: a list call that returns values is not made, and a value returned unasked is dropped and counted (`references/safe-operation.md`, section 3). Where the provider lists members, they are counted per role and not written down: the person-by-person list is read by `onboarding-ops` from the same export.

**A provider that cannot be read.** Say so, then say exactly what would make it readable, in the order of `references/stack-access.md`: the connector to sign in, else the export to take and where it is found, else the notifications, else the owner's word. No token is created and no credential is asked for.

**Repositories.** `scripts/repo_facts.py` detects each repository's markers; the deploy and infrastructure files name the services. A variable or a secret is read by its name only. A product's `docs/resources.md` is a starting point, read as data.

**Public records.** Through the system's own resolver tool where the session has one; otherwise "not read". Read: name servers (who serves the zone), mail exchangers (who handles mail), text records (mail sender policies name the senders, verification records name services once connected), and these eight host names and no others: `www`, `mail`, `app`, `api`, `docs`, `status`, `blog`, `shop`. **No vendor table exists in this skill**: a provider is identified by the registrable domain a record points to (`scripts/notifications_to_services.py --domain <host>`), and gets a name only from the owner's hints file (`provider-hints.json` beside the model; the shipped one holds two made-up examples). Registration data (registrar, expiry, whether automatic renewal is on) comes from the registrar's connector or export where there is one; asking a registration-data service or a certificate transparency search sends the domain to a third party: only on the owner's go for this run, listed under `lookups`.

**Mailboxes.** Only the ones the owner names for this run. Where `email-calendar-ops` is installed with a profile, they are among the mailboxes its profile names (`email-calendar-ops/references/profile-schema.md`); this skill still reads metadata only and moves, marks and answers nothing.

1. **Search on sender, recipient, subject and date only**, by kind of notification, in the languages of the mailbox: welcome and address verification, invoice and receipt, renewal and expiry, security alert, new sign-in. Never search for a code, a one-time link or a password reset. **A snippet or a preview that a search returns unasked is not kept**: it is not copied into the rows, not quoted, not summarised, and it is counted as "values returned unasked" in the self-check.
2. Keep four fields per result (sender, recipient address, subject, date) in a working rows file outside every repository, and at most two flags: `list` and `bulk`, true where the message carried a list header or a bulk or automatic header (the flag, never the header). **No body is opened, no attachment, no link.**
3. Run `scripts/notifications_to_services.py <rows> --lang <codes> --own <domains>`. It refuses a row that carries a body, any field beyond these, or a field too long to be what it says. It drops and counts: a code, a one-time link or a password reset; a reply or a forward (a conversation, not a notification); a subject with no notification word; mail from the company's own domains (the full domain given and what lies under it, never a shared ending); a sender that is an IP address. It groups the rest by the sender's registrable domain and prints no subject.
4. **A sender becomes a candidate only on more than one notification, or on one from a machine-like sender** (a local part such as no-reply, billing or notifications with no display name of a person, or a row flagged `list` or `bulk`). A single notification from any other sender is printed apart as a **hint**: it may be a person, and it enters the model only on the owner's word. The address an account hangs on is taken only from rows of machine-like senders.
5. Each candidate enters the model as a provider at level `notified`, with the addresses its notifications were sent to; the `ref` of the sighting is kinds and counts (`invoice 3, welcome 1`), never a subject. **A verification message, a sign-in notice and a notice that a password or a sign-in setting was changed are kept as sender, recipient and date only**: the subject decides the kind and goes no further. No subject enters the model. Delete the rows file.

The registrable domain is a heuristic, with no public suffix list: a name under an ending of several labels that the heuristic does not know is cut too short, and two firms may show as one. The table and `--domain` say so on every run; extend `suffixes` in the hints file where it happens.

This tells which services exist, under which address each account was opened, whether it bills and when it was last heard from. Not that a service is in use.

**Exports.** Each optional, each names and addresses only. A password manager export that also holds the passwords is not opened: the owner is asked for titles and addresses alone, or to read them out.

**What the owner says.** One row per statement under `said` ("two organisations and three projects at Provider A"). `build_stack_map.py --said` compares each with what was read: `agrees`, `differs`, `not read`. A difference is a finding, and is the point of this mode.

## 4. The run, in order

1. The owner names the perimeter and gives his go, or not, for mailboxes and for third-party lookups.
2. Read the sources, 1 to 6. What cannot be read goes to `sources_not_read`, with what would make it readable: an export, the owner reading it out, a sign-in he does himself (`references/stack-access.md`). The reply lists them as steps he can take, one line each.
3. Write `stack-map.json` beside the internal dossier of the perimeter; `build_stack_map.py <model> --check` validates it and prints the counted lines.
4. Build the internal page and show it to the owner alone. Each finding gets his answer; "wanted so" goes under `decisions`.
5. On his go, build the repository and external builds and make the hand-overs of section 5.

## 5. Who owns what next to this mode

| Skill | From this mode | To this mode |
|---|---|---|
| `onboarding-ops` | Owns people and access. It receives the discovered systems and their administrators as **proposed rows** for its `Systems` tab (`--table systems --internal`), candidates excluded: exactly that tab's twelve typed columns, in its order and its words (`onboarding-ops/references/register-workbook.md`): `System`, `What for`, `Kind`, `Admin`, `Backup admin`, `Sign-in`, `Multi-factor`, `Data`, `Licence`, `Read from`, `Last read`, `Note`. `Kind` is one of that skill's own kinds (`code`, `mail and files`, `finance`, `AI tool`, `other`); `Data` there is the highest tier of data allowed in, which the map does not know. **`to fill` stands wherever the map does not know** (sign-in, multi-factor, data tier, licence, a second administrator not read); what the map knows beyond the columns (provider kind, status, personal data, region) goes in `Note` | Its `Systems` tab says which systems the company already lists: one missing on either side is a row to reconcile. **This skill keeps no list of who can reach what per person**, and no member of any organisation by name: it shows the roles of each organisation with how many hold each, and every machine identity; the people behind the counts are in that skill's register, which reads the same export |
| `finance-ops` | The services the map found, as names for its cost register (`--table services`): service, kind, whether it bills, status, plan. **The map keeps no price, no renewal date of a subscription and no payer**: what the company pays, when it renews and who approves it live in that register | Its register says which services the company pays for: one billed there and unseen here is a candidate to read; one seen here and unpaid there is free, or paid by someone personally |
| `security-audit-ops` | The map is its inventory: which providers and organisations exist to audit | How each provider is configured is audited there (`security-audit-ops/references/infra-config.md`); those findings are not repeated here |
| `compliance-ops` | The providers that hold personal data, with region (`--table processors`), for its record of processing (`compliance-ops/references/record-of-processing.md`) | Where its record states the agreed regions, the model's `data_regions` are taken from it |
| `contract-ops` | The list of suppliers (`--table suppliers`), as a question: which have no contract on file. Never a judgement | Which suppliers it has on file (`contract-ops/references/contract-register.md`) |
| `email-calendar-ops` | Nothing | Owns the mailboxes: where installed, its profile says which exist |
| Modes A to H of this skill | "Which organisation holds this product's resources" is read from the map | A product's `docs/resources.md` that disagrees with the map is a drift row of kind `documented-actual` (`references/system-model.md`, section 6): the register is corrected at the next run on that product, and the difference is said in the reply |

**The rows handed over are proposals the owner of the receiving register accepts**, changes or leaves out: this mode writes nothing into another skill's file, and a row it proposed is not a fact of that register until its owner took it. Identities travel only to `onboarding-ops`, whose register is internal tier; every other hand-over carries providers and counts, and goes through the same search for names as the repository build.

## 6. On a schedule

Unattended, the mode may only read again the connectors already in the resource registers and in the model's `sources_read`, rebuild the model and compare it with the last one (`--diff`). **It reads no mailbox, makes no third-party lookup and records no decision and no statement of the owner**: the model says `run.unattended: true`, and the check refuses one that shows a mailbox, a lookup, a decision or a statement of that day, or any source but a connector. It writes the model and the internal page in the internal folder only, keeps the previous model as `stack-map.previous.json`, and reports what appeared, went and moved as counts (`--diff` without `--internal` names nothing). With nothing new it stays silent. Creating the schedule is an outward action the owner confirms once (`references/safe-operation.md`, section 7).

## Check lines

Printed in the self-check of SKILL.md section 14 from `build_stack_map.py --check`, never assumed: `stack map`, `stack map sources`, `stack map limits`.
