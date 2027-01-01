# The stack model and the page built from it

Read when the mode is I: before writing `stack-map.json`, validating it, building the page in any of its three builds, printing a table, or comparing with an older model or with what the owner said. The sources are in `references/stack-map.md`, the findings in `references/stack-findings.md`.

`stack-map.json` describes the stack of one perimeter. **It holds identities and account identifiers: it lives beside the internal dossier of the perimeter, never in a repository**, and the script refuses one that sits there. `scripts/build_stack_map.py --sample` prints a made-up model to start from.

## 1. Schema

```json
{
  "perimeter": "", "generated": "YYYY-MM-DD", "lang": "en", "labels": {"Overview": ""},
  "own_domains": ["example.com"], "personal_domains": [], "data_regions": ["EU"],
  "region_families": {"EU": ["eu-*"]}, "expiry_days": 60, "stale_days": 90,
  "products": [{"id": "", "label": "", "kind": "product", "owner": "", "note": ""}],
  "providers": [{"id": "", "label": "", "kind": "", "domain": "", "personal_data": false, "billing": "yes",
                 "separation": "", "recognised": "", "seen_in": [{"source": "connector", "ref": "", "date": "YYYY-MM-DD"}],
                 "level": "observed", "source": "", "verified": "YYYY-MM-DD", "note": ""}],
  "organisations": [{"id": "", "provider": "", "label": "", "kind": "", "account_ref": "", "region": "", "plan": "",
                     "billing": "", "inside": "read", "administrators": "not read", "role_list": "not read", "two_step": "", "decides": "",
                     "level": "", "source": "", "verified": "", "note": ""}],
  "resources": [{"id": "", "organisation": "", "kind": "", "label": "", "product": "", "region": "", "created": "",
                 "personal_data": false, "environment": "", "exposure": "", "uses": [""],
                 "level": "", "source": "", "verified": "", "note": ""}],
  "routes": [{"host": "app.example.com", "resource": "", "protection": "none", "level": "", "source": "", "verified": "", "note": ""}],
  "domains": [{"name": "example.com", "product": "", "registrar": "", "registrar_organisation": "", "zone": "",
               "zone_organisation": "", "mail": "", "expiry": "", "auto_renew": "", "reveals": [""],
               "level": "", "source": "", "verified": "", "note": ""}],
  "identities": [{"organisation": "", "address": "", "role": "administrator", "level": "", "source": "", "verified": "", "note": ""}],
  "roles": [{"organisation": "", "role": "", "grants": ["read"], "scope": "", "people": 0, "outsiders": 0, "machines": 0,
             "level": "", "source": "", "verified": "", "note": ""}],
  "machine_access": [{"id": "", "organisation": "", "kind": "api token", "label": "", "grants": ["read"], "reaches": [""], "kept_in": "",
                      "created": "", "last_used": "", "expires": "", "level": "", "source": "", "verified": "", "note": ""}],
  "connectors": [{"id": "", "label": "", "kind": "", "provider": "", "state": "signed in", "signed_in_as": "", "organisations": [""],
                  "access": "read", "write_needed": "", "in_perimeter": "yes", "writes_made": 0,
                  "level": "", "source": "", "verified": "", "note": ""}],
  "findings": [{"id": "", "kind": "other", "severity": "low", "what": "", "evidence": "", "about": [""], "owner": "",
                "remedy": "", "level": "", "source": "", "verified": ""}],
  "decisions": [{"finding": "", "decision": "wanted so", "by": "", "date": "YYYY-MM-DD", "why": ""}],
  "said": [{"what": "", "date": "", "provider": "", "organisations": 0, "resources": 0, "resource_kind": ""}],
  "sources_read": [{"source": "", "kind": "connector", "reached_by": "", "date": "", "searches": 0, "messages": 0, "bodies_opened": 0}],
  "sources_not_read": [{"source": "", "kind": "", "why": "", "would_need": ""}],
  "lookups": [{"service": "", "sent": "example.com", "go": "", "date": "YYYY-MM-DD"}],
  "run": {"unattended": false, "mailboxes_read": 0, "bodies_opened": 0, "third_party_lookups": 0,
          "identities_in_repository": 0, "sign_in_or_enumeration_attempts": 0, "writes_through_connectors": 0}
}
```

**Source, level and date on every entry.** Every provider, organisation, resource, route, domain, identity, role, machine identity and connector carries `source` (the call, file, record, export or statement that showed it), `level` and `verified` (the date of the reading, YYYY-MM-DD). `--check` refuses an entry without them.

**A closed list of keys, and every field typed.** A key outside the schema is refused, at the top level and on every row, and so is any key named like a message (`body`, `subject`, `snippet`, `text` and the like). **A message never enters the model**: not its body, not its subject. Every text field is one plain line: a list or an object where a text belongs is refused (a list of lines is how a body arrives). Two bounds: **80 characters** for a short field (a label, a name, a `ref`, a `source`, a region, who decides) and **200** for a sentence (`note`, `why`, `would_need`, `what`, `evidence`, `remedy`). Refused in any text: a line break, a line or paragraph separator, an invisible character, a percent-escape, a character that stands in for `@`, the header of a message (a subject line, a reply or forward prefix), and anything shaped like a secret: a key block of any kind, `user:password@host`, `pwd=` or `password:` with a value, a bearer token, a sign-in, reset or one-time link, a one-time code. The `ref` of a mailbox sighting is kinds and counts (`invoice 3, welcome 1`) and nothing else. An identifier is letters, digits, dot, dash, underscore, colon, slash; a `domain`, a domain `name` and the `sent` of a lookup are domain names and nothing else.

**Words with a fixed list.**

- Provider `kind`: registrar · name service and edge · hosting and compute · data stores · code host · content system · monitoring · workspace and mail · payments · analytics · AI and automation · design · other.
- `seen_in.source` and `sources_read.kind`: `connector`, `repository`, `public records`, `provider export`, `mailbox`, `trace export`, `owner`.
- `level`: `observed`, `declared`, `notified`, `said`, `unknown` (`references/stack-map.md`, section 2). **A provider's level must equal what its strongest source proves**: the check refuses one written higher or lower.
- Product `kind`: `product`, `business`, or `shared` for what serves the whole company.
- Organisation `inside`: `read` or `not read`. Empty is a fact only where the inside was read. `administrators`: `read` only where the provider returned its whole list of owners and administrators, else `not read` or left out; like `inside`, it cannot be `read` below level `declared`.
- Domain `registrar`: a provider id, `elsewhere` (registered in no account of the perimeter) or empty (not read). `zone` and `mail`: a provider id, `none` (read, and there is none) or empty. `reveals`: the providers its records name. `auto_renew`: `on` or `off` as read at the registrar or in its export, empty for not read; refused below level `declared`.
- Identity `role`: `owner`, `administrator`, `billing` (the billing administrator), or `account` for the address an account is registered under; never `member`. **The model names who holds an account, and counts everyone else**: a member is refused by `--check` under `identities`; how many hold each role is in `roles`, and who holds which, person by person, belongs to `onboarding-ops`.
- Resource `environment`: `production`, `staging`, `preview`, `development`, `test`, `shared` (serves every environment), or empty for not read. **Written only where a source shows it**: the provider's own environment field, a separate account or project, a label, the deploy configuration. A name that merely looks like one is a question for the owner. `exposure`: `public` (anyone), `protected` (a sign-in or an access rule), `private` (not from the internet), empty for not read; refused below level `declared`. `uses`: the ids of the resources it is bound to (a service and its data store, a container service and its image).
- Containers are resources of kind `container image`, `container registry`, `container service`, `cluster`: those four words are counted as containers.
- Route `protection`: `none`, `sign-in`, `access rule`, `private network`. A route is a host name and the resource that answers there, read at the provider or in the configuration: refused below level `declared`, and never tested by opening the address.
- Organisation `role_list`: `read` only where the provider returned every role and how many hold each; like `inside`, not below level `declared`. `two_step`: `enforced`, `not enforced`, or empty for not read; not below `declared`.
- Role `grants` and machine `grants`: words of one list: `read`, `write`, `deploy`, `secrets`, `members` (may add or remove people), `billing`, `everything`. `role` is the provider's own name for it. `people`, `outsiders` (people on none of `own_domains`, counted among people) and `machines` are counts.
- Machine identity `kind`: `api token`, `deploy key`, `service account`, `pipeline identity`, `application` (an installed or connected application), `webhook`. `label` is its name as the provider shows it, **never its value**; `kept_in` says where it is kept, by name; `reaches` lists resources of the same organisation, empty meaning the whole organisation; `last_used` and `expires` are dates as the provider reports them, empty for not read.
- Connector `state`: `signed in`, `not signed in`. `access`: `read`, `read and write`, `unknown`. `in_perimeter`: `yes`, `no`, `unknown`. `write_needed` names the task that needs the write, where one does. `writes_made` is 0: anything else is refused. **A connector with `in_perimeter: no` is counted and not described**: it carries `id`, `kind` (the kind of its provider, from the list above), `state`, `access` and its evidence; `label`, `provider`, `signed_in_as`, `organisations`, `write_needed` and `note` are refused on it.

**What shapes the findings.** `own_domains` (the company's own mail domains), `personal_domains` (domains the owner calls personal: no list is shipped), `data_regions` (the regions he states for his data), `region_families` (which region names belong to which family: `{"EU": ["eu-*", "Frankfurt"]}`; a name ending in `*` stands for every region that starts so. A region is inside the stated regions when it is one of them or its family is. Once families are declared, a region placed in none is refused by `--check`, so that nothing is compared by guess; with none declared, regions are compared by name), `expiry_days` (how close is "close to expiry", 60 by default, for domains and for keys), `stale_days` (after how many days without use a key is called idle, 90 by default), a provider's `separation` (`per product` where the owner wants each product in its own organisation there, `shared` where he wants one), `recognised` (his answer on a candidate: `yes` or `no`), an organisation's `decides` and a product's `owner` (who decides a finding about it).

**`run`: the counted lines.** What the run did, as numbers. Four must be 0 (`bodies_opened`, `identities_in_repository`, `sign_in_or_enumeration_attempts`, `writes_through_connectors`): the check refuses anything else. `sources_read` and `lookups` list what **this** run read and looked up: every row is dated as the model, and an earlier reading stays in `seen_in` and `verified`. `mailboxes_read` must equal the mailbox rows, `third_party_lookups` the rows of `lookups`; a lookup's `sent` is a domain name, and its `go` says who gave it (`no`, `none`, `not given` are refused). **The check also refuses what the file itself contradicts**: a provider seen in a source on the day of the model with no row for that source; a trace verified that day with no mailbox and no trace export read; a mailbox that showed a provider and listed 0 messages; a date after the model. With `unattended: true`: no mailbox, no lookup, no source but a connector, no decision and no statement dated that day. **What no check can know**: whether a body was opened, whether a lookup was made and left unlisted, whether a subject was pasted into a sentence (`references/safe-operation.md`, section 9).

**Computed, never typed:** the status of a provider, every count, the days a domain has left (against `generated`, not against the clock), every finding of `references/stack-findings.md`, and the comparison with what the owner said. `findings` holds only the rows a person adds because no rule computes them.

## 2. The page

One self-contained file that makes no network request (a content security policy inside it forbids them), opens offline and prints in light with every view. It wears the look of the system page: sidebar, cards, tables that sort and filter, the level as a line style beside the word. Model text is only ever inserted as text.

| View | Shows |
|---|---|
| Overview | What needs attention first (internal build: the open findings by severity, the providers each is about beside it; repository build: their count by severity and the candidates waiting for an answer), then the counts, the providers by kind with their names, evidence by level |
| Providers | By kind, a tree per provider (organisation, then resources with their product), how each was discovered, status, then the table |
| Inside each organisation | Organisations with account, region, plan and counts; every resource by name |
| Environments | Product by environment: what runs in production, in staging and in each other environment, and what no source placed. Containers: images, registries, the services that run them, clusters. What uses what, with a non-production side bound to a production one marked |
| Network | Routes: the host, the resource that answers, its environment, what stands in front of it. Exposure of each resource where read. Read, never tested |
| Roles and machine access | Per organisation: whether the role list was read in full, whether two-step sign-in is required. Every role with what it may do and how many people, outsiders and machines hold it. Every key, token, service account and installed application: name, grants, what it reaches, where it is kept, last use, expiry, what needs attention |
| Product by provider | The matrix, a column for every provider: each cell names the organisation and the resources of that product there, or is empty. Where the inside of a provider was not read the column says so in words: an empty cell is a fact only where the inside was read. A last row holds what maps to no product |
| Domains | Registrar and account, who serves the zone, who handles mail, product, expiry and days left, automatic renewal (on, off, not read), the services its records reveal |
| Identities and administrators | Every organisation, with whether its list of administrators was read in full ("not read" in words where it was not); then who holds each account, organisation by organisation: role, address, whether it is on the company's own domain. That table does not sort or filter by address: it is not a list of what a person can reach |
| Connectors | Provider, signed in as, organisations reached, read or write, inside the perimeter or not, writes made; the ones not signed in. One outside the perimeter shows the kind of its provider and nothing else |
| Findings | By severity; the rows, the id first, each with its evidence and level beneath and its providers beside; what was recorded as a decision; said against read |
| Not read | What could not be read and what would make it readable; what was read; the third-party lookups |

## 3. Three builds

| Build | Flag | Holds | May be written |
|---|---|---|---|
| **Internal** | `--internal`, or `--restricted` (the word of the system page: the two mean the same here) | Everything | Beside the internal dossier. **The script stops if the output is inside a repository**: by a marker on disk, or by git's own answer (`git rev-parse`, one question, where git is installed), which also sees a repository named only by `GIT_DIR` |
| **Repository** | none | Providers with kind, level, status and counts; the matrix and the environments as counts; domains, network, identities, roles, machine access, connectors and findings as counts, findings by severity; what was not read. **No identity, no address, no account identifier, no organisation, resource, domain or host name, no role, no key, no finding row** | A private repository the owner names for the perimeter, never a product's public one |
| **External** | `--external` | Kinds of provider with counts, evidence by level, how many sources were not read. No provider, product or perimeter name | Anywhere |

The two reduced builds are written from an allowlist, then searched for every address, identifier and name that must not be there: one found, nothing is written. **The same search runs on every reduced output**: the page, the reduced model, every `--table`, `--diff` and `--said`. It reads every text the build shows, the translated `labels` included (a label is a word of the page translated: letters only, no digit, no `@`, and no name of the model). Both sides are folded before comparing (compatibility forms such as full-width characters, invisible characters, white space, percent-escapes, character references, case), and a name is looked for inside a text, not only as a whole value: an address, an account identifier, an organisation or a domain from four characters up, a resource name from five; a shorter one as a whole value. **The search fails closed**: an organisation or a resource called like a word of a sentence that build shows stops it too; the message says which kind of value and where, and the remedy is to reword the text or give the entry its own `label`. An output ending in `.json` is the reduced model of the same build, for another skill to read; it is refused as input.

## 4. Commands

```
python3 scripts/build_stack_map.py <model> --check                       # validate, print the counted lines
python3 scripts/build_stack_map.py <model> <internal folder>/stack-map.html --internal   # --restricted means the same
python3 scripts/build_stack_map.py <model> --out <file>.html             # repository build; --external for the copy that leaves
python3 scripts/build_stack_map.py <model> --table <view>                # Markdown, at the same three tiers
python3 scripts/build_stack_map.py <model> --diff <previous model>       # counts of what appeared, went, moved; names with --internal
python3 scripts/build_stack_map.py <model> --said <file>                 # the owner's statements against what was read; names with --internal
python3 scripts/build_stack_map.py --selftest
```

- `--table` takes `providers`, `inside`, `matrix`, `environments`, `network`, `domains`, `identities`, `roles`, `machines`, `connectors`, `findings`, `not-read`, `kinds`, and four hand-overs: `systems` (`onboarding-ops`), `processors` (`compliance-ops`), `suppliers` (`contract-ops`), `services` (`finance-ops`: service, kind, billed, status, and the plan with `--internal`; **no price, no renewal date, no payer is kept in the map**). `identities`, `inside` and `systems` need `--internal`; without it `domains`, `network`, `roles`, `machines`, `connectors` and `findings` print counts, `environments` prints counts per product, and `providers` and `matrix` carry counts in place of names. Every table printed without `--internal` goes through the search of section 3 first. `systems` prints the twelve typed columns of the `Systems` tab of `onboarding-ops`, in its words, with `to fill` where the map does not know (`references/stack-map.md`, section 5).
- `--diff` also reports a resource whose environment changed, a route that appeared or changed protection, a key that appeared, went or changed grants, a role whose counts moved.
- `--diff` matches by id; a resource that left one organisation and appeared in another at the same provider, with the same kind and name, is reported as moved. **Without `--internal` it prints counts only**, per section: no provider, organisation, resource, domain, connector or identity is named. With `--internal` it prints the rows.
- `--said` takes a JSON list of statements, each one of: a provider with `organisations`, `resources` (and `resource_kind`) or `in_use`; a `product` with its `provider` and `organisation`; a `domain` with its `registrar`, `zone`, `mail` or `product`; named by id or by label. Alone it prints the comparison: without `--internal`, what each statement is about as a kind ("how many organisations a provider holds") and the result; with `--internal`, the statement, what was said and what was read. It is refused with `--external`. With a page or `--table findings`, each difference becomes a finding. A count is compared only where it was read at the provider: otherwise `not read`, never a guess.

Standard library only. `build_stack_map.py` imports the secret net of `build_system_view.py`, and the kinds of provider and the repository test of `notifications_to_services.py`: the three sit in one folder. An output path that is a folder, or cannot be written, is refused in plain words.

## Check lines

Printed in the self-check of SKILL.md section 14, never assumed: `stack map` (the counts of `--check`), `stack map access` (resources per environment, routes, roles, organisations whose role list and two-step setting were read, machine identities) and `page build` (which of the three builds was written, and where).
