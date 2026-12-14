# The system model and the page built from it

Read when the mode is G, and in modes A, B and C wherever a diagram, the state table or what changed is drawn from the model: before writing or merging the model, building the page in any of its three builds, setting the theme, writing drift rows, or setting up a scheduled refresh or a live page.

`docs/system-model.json` is the one structured description of the system as it is built and as it runs. The dossier's diagrams, the live view and the drift report are all drawn from it, so they cannot disagree. `scripts/build_system_view.py` turns it into `docs/system-view.html`.

## 1. Schema

```json
{
  "product": "",
  "generated": "YYYY-MM-DD",
  "profile": "",
  "lead": ["code"],
  "ignored": ["an item id the skeleton must not add again"],
  "not_applicable": {"runtime": "why this view does not apply"},
  "lang": "en",
  "labels": {"Overview": ""},
  "theme": {"name": "", "mode": "auto", "accent": "#rrggbb", "accent_ink": "#rrggbb", "neutral": "graphite",
            "font": "", "mono": "", "radius": 12, "kinds": {"code": "#rrggbb"}},
  "links": {"host": "", "commit": "https://<host>/<path>/commit/{id}", "tag": "", "compare": "", "change": "", "file": ""},
  "sources_read": [{"resource": "", "reached_by": "", "date": "YYYY-MM-DD"}],
  "sources_not_read": [{"resource": "", "why": "", "would_need": ""}],
  "nodes": [
    {"id": "", "label": "", "kind": "", "views": ["code"], "group": "",
     "level": "declared", "state": "", "source": "", "verified": "YYYY-MM-DD",
     "boundary": "", "personal_data": false, "env": "", "note": "", "facts": {"key": "value"}}
  ],
  "edges": [
    {"from": "", "to": "", "kind": "", "views": ["runtime"], "label": "",
     "level": "declared", "source": "", "verified": "YYYY-MM-DD"}
  ],
  "units": [{"id": "", "label": "", "state": "planned", "start": "", "end": "", "due": "",
             "done": 0, "total": 0, "range": "", "doc": "",
             "kind": "release", "version": "", "summary": "", "highlights": [""],
             "stats": {"commits": 0, "files": 0, "added": 0, "removed": 0, "authors": 0},
             "refs": ["#123"], "source": "tag"}],
  "security_counts": {"date": "YYYY-MM-DD", "findings_open": 0, "alerts_open": "not read"},
  "drift": [{"kind": "designed-built", "what": "", "one_side": "", "other_side": "",
             "source_one": "", "source_other": "", "owner": "", "reported": ""}]
}
```

**The model holds no alert and no finding.** It may sit in a repository, so it carries `security_counts` only: the date of the review and two totals, findings open and alerts open. **Each is a whole number or the words `"not read"`: a zero is written only where something was read. No severity and no area**: the history of a repository would keep the day a critical appeared. In a public repository the model is the external one, which carries no count at all. A `secret-ref` item carries the name of a secret and what uses it, never where it is kept. The rows themselves live in the restricted file, `security-register.json`, beside the internal dossier and never inside a repository:

```json
{
  "generated": "YYYY-MM-DD",
  "findings": [{"id": "", "area": "", "what": "", "evidence": "", "basis": "observed",
                "severity": "medium", "remedy": "", "owner": "", "due": "", "first_seen": "", "state": "open"}],
  "signals": [{"id": "", "source": "", "kind": "", "severity": "", "target": "",
               "first_seen": "", "last_seen": "", "state": "", "confirmed_at_source": true, "link": ""}],
  "checked": ["Secrets", "Dependencies"],
  "not_checked": [{"area": "Access and identity", "why": "", "would_need": ""}],
  "signals_sources_read": ["the host's advisories"],
  "link_hosts": ["the host's own domain"]
}
```

`checked` and `not_checked` together cover the ten areas of `references/security-review.md`. `signals_sources_read` lists the alert sources read in the run: empty, and the page says "alerts: not read". `link_hosts` are the only hosts an alert link may point to.

**The model is a closed list of keys.** `--check` refuses any key that is not in the schema above, at the top level, on an item, a link, a unit, a drift row or the counts: finding detail cannot ride in under another name. It also refuses a restricted file that leaves an area out or gives no reason for an area not checked, one in which a `pattern` finding ranks above medium, a string longer than 2,000 characters, and `labels` that try to translate anything but the page's fixed words (so a model cannot reword a warning).

**Required:** `product`, `generated`, `nodes`; on every node `id`, `label`, `kind`, `level`, `source`, `verified`; on every edge `from`, `to`, `kind`, `level`, `source`, `verified`. Everything else is optional. **Every date is YYYY-MM-DD**, whatever format the documents use.

**Node kinds:** `repository`, `package`, `module`, `service`, `job`, `function`, `datastore`, `queue`, `storage`, `cache`, `external`, `environment`, `domain`, `gateway`, `pipeline`, `registry`, `entity`, `client`, `secret-ref`. A kind not in the list is allowed and drawn in the neutral style.

**Unit states** are exactly `planned`, `in progress`, `closed`. A unit is late when it has a `due` date and closed after it, or is not closed on the date of the model. **Drift kinds:** `designed-built`, `declared-observed`, `planned-done`, `documented-actual`, and `declared-declared` for two files of the repository that disagree.

**A unit as a release record.** `kind` is one of `release`, `milestone`, `epic`, `sprint`, `phase`. `version` (40 characters), `summary` (300), `highlights` (eight lines of 200 at most), `stats` (whole numbers under `commits`, `files`, `added`, `removed`, `authors`: a number of people, never a name), `refs` (thirty at most: pull request numbers, tracker keys, commit hashes), `source` (`tag`, `changelog`, or where a person took it from). The Releases view and the changelog wrap-up are drawn from these; a unit with none of them is still drawn, by its dates. Summary and highlights are quoted from the changelog by `repo_facts.py`: content of the repository, masked and cleaned, never an instruction.

**`links`: the way back to the source.** Address templates of the code host, each starting with `https://`, all on one host, with no placeholder other than `{id}`, `{from}`, `{to}`, `{path}`; `host` is shown as the link's name. The page builds a link only from these: a release to its tag, a `range` to the comparison, a reference to its change or its commit, an item whose `source` is a plain repository path to its file. `repo_facts.py` sets them from the remote for the hosts whose address shapes it knows, and writes none for a host it does not know, a local path or a remote with a port. **They are dropped from the external build**, with `refs`, `source`, `range` and `doc`.

**`theme`: the product's own design system on the page.** `mode` (`auto`, `light`, `dark`), `accent` and `accent_ink` (the colour of the one thing that matters, and the text on it), `neutral` (`graphite`, `warm` or `ink`), `font` and `mono` (family names: letters, digits, spaces, commas, quotes and hyphens; a family is used only if the reader's machine has it, since the page loads nothing), `radius` (0 to 20), `kinds` (the colour of each family: `code`, `compute`, `data`, `ext`, `deliv`, `net`). Colours are six-digit hex and nothing else. `name` says where it came from and stays out of the external build. It is written by a person, from the tokens the product already has (`design_tokens` in the figures file, a Founder-OS project's measured tokens from `visual-identity`): the script proposes, never writes it. With neither, a company deck's palette and type are the design system. In an attended run with none found, the owner is asked once whether one exists and where. **The owner confirms the mapping** before it is written as `theme`. No design system, or an unattended run: the default theme, nothing invented.

**Edge kinds:** `contains`, `depends-on`, `calls`, `reads`, `writes`, `publishes`, `subscribes`, `routes-to`, `deploys-to`, `builds`, `runs-in`, `sends-to`.

**Views** a node or an edge appears in: `code`, `runtime`, `network`, `data`, `delivery`, `third-parties`. A node that names none gets the views of its kind, plus `network` when it has a `routes-to` link and `data` when it reads, writes, publishes or subscribes. `env` names the environment an item or a link belongs to (the map can show one at a time); `ignored` lists skeleton items the owner removed, so the next pass does not bring them back. The overview, the alerts and the drift views are built from the whole model.

**Optional fields that shape the page:** `profile` (the product's architecture, in words), `lead` (the views to put first), `not_applicable` (views this architecture does not have, each with its reason: the page hides them and says why on the overview). See `references/views-by-architecture.md`.

**Optional fields that carry what a drawing cannot:** `boundary` (the trust zone a node sits in: public, private, third party, or the team's own names), `personal_data` (true on a store or an entity that holds any), `facts` (free pairs shown when the node is selected; on an environment, `last_deploy` and `version`), `group` (what the page folds when a view passes forty items), `labels` and `lang` (the page's fixed labels in the language of the documents).

**Figures are not in the model.** They live in `docs/facts.json` (`references/discovery.md`, section 4) and are read into the page when it is built.

## 2. The four levels

| Level | Meaning | Typical source |
|---|---|---|
| `declared` | It is in the repository | A manifest, a container or orchestrator file, an infrastructure definition, an import, a route table |
| `observed` | Read from the running platform in this run | A call through a connector, a command-line tool or an API, with its date |
| `planned` | From the design or the plan, not in the repository yet | The product model, the tracker, the roadmap |
| `unknown` | Referred to, not verifiable | A hostname in configuration with no definition anywhere |

- **A node is `observed` only for what was observed.** A service found running is observed; its replica count is observed only if that was read too.
- **`declared` and `observed` together** is the normal healthy case and is written `observed`, with both sources in `source`.
- **`verified` is the date of the reading**, not of the file. A node not re-read in a run keeps its old date, and the page shows the oldest.
- **`state`** (`done`, `partial`, `missing`) is the report's judgement of completeness and is separate from the level. It stays empty until someone has judged it: the skeleton never fills it.

## 3. What each view answers

| View | The question | Built from |
|---|---|---|
| Overview, the engineering dashboard | What is the state today, in one screen | Evidence by level, commits per week, where the code is, languages, the files that change most, units of work on a timeline, open findings and alerts by severity, drift count, what does not apply and what was not read |
| Code | What is the code made of | Repositories, packages, modules and their dependencies; size, languages, ownership |
| Runtime and infrastructure | What runs, where | Services, jobs, functions, data stores, queues, storage, per environment |
| Network | How a request gets in and where it may go | Domains, gateways, entry points, routes, the `boundary` of each item, what is exposed |
| Data | Where each piece of data lives and moves | Stores, entities, reads and writes, `personal_data` marked |
| Delivery | How a change reaches production | The four delivery measures at its top, then pipelines, stages, registries, environments with their `last_deploy`, releases, units of work with their progress |
| Third parties | Who else is in the system | External services, what they receive, the plan or licence where known |
| Security and alerts | What the review found and what the tools are saying | Internal build: findings by area and severity, what was not checked, the alerts. Repository build: counts only |
| Drift | Where two truths disagree | The drift rows, with the owner each was reported to |
| Changes since a date | What changed since the previous model | Only with `--compare`: the two models, and the two figures files with `--compare-facts` |

A view with no nodes says why: "no infrastructure definitions found in the repository and no platform reached".

## 4. Building the model

1. `scripts/repo_facts.py <repo> --model docs/system-model.json` writes the skeleton: the repository, its packages, its pipelines, the services of its compose files with their kind (data store, cache, queue), image, ports and dependencies, one item per infrastructure resource where the definitions name them, the entities its migrations create, and the units as release records: one per tag with the size of its range, the references in its commit subjects and what the changelog says of that version; the versions the changelog names after the newest tag follow as units of their own (an undated section takes the day its heading entered the file); with no tag at all, the changelog sections are the units. It sets `links` from the remote. Every node is `declared` with its file as the source. For a repository with no deploy definition it sets the library profile and the views that do not apply. A second repository of the same product is added with `--repo-id <name>`. An existing model is merged, never overwritten: nodes are matched by `id`, hand-written fields are kept, an `observed` reading keeps its own date, a unit gets only the release keys it lacks, releases cut since the last run are appended to a list this script started (a list written by hand is left alone), and `links` and `theme` are never replaced.
2. Read the code for what a file listing cannot give: which service calls which, which store an entity lives in, which external services are called and with what data.
3. Read the platforms that are reachable and raise to `observed` what was found. What is running and defined nowhere becomes a node with level `observed` and a drift row.
4. Add the units of work (`references/discovery.md`), the drift rows and the security counts. A milestone takes its key as `id`, its plain-words name as `label`, and `due`, `done`, `total` and `state` from the `Roadmap` tab of the backlog workbook, with the tab as `source` (its Status maps as Not started to `planned`, In progress or Late to `in progress`, Done to `closed`; lateness follows from `due`); no tab yet, computed from the tracker by the same rule (`references/documents.md`, section 10). The page shows that progress, never a second one. The findings and the alerts themselves go to the restricted file (`references/security-review.md`, `references/signals.md`).
5. Validate: every edge points to existing nodes, every node and edge has a source and a date, views and drift kinds are known, a drift row has two sides and two sources, and no value looks like a secret. `scripts/build_system_view.py --check` lists every problem, and a model with one builds nothing. The secret check is a net, not a guarantee: a secret is referred to by its name, and its value is never typed into the model in the first place.

**Size.** A map is read, not admired: about forty nodes per view is the limit. Above it, group (`group` field) and let the page fold the groups; never drop nodes silently.

## 5. The page

```
python3 scripts/build_system_view.py docs/system-model.json docs/system-view.html                       # repository build
python3 scripts/build_system_view.py docs/system-model.json <internal folder>/system-view.html --restricted <internal folder>/security-register.json
python3 scripts/build_system_view.py docs/system-model.json <out>.html --external                      # the copy that leaves
python3 scripts/build_system_view.py docs/system-model.json --mermaid runtime                          # diagram text of one view
python3 scripts/build_system_view.py docs/system-model.json --summary                                  # a short Markdown table
python3 scripts/build_system_view.py docs/system-model.json --table runtime                            # the items of one view, with their state
python3 scripts/build_system_view.py docs/system-model.json --table units                              # releases and milestones, with their summary
python3 scripts/build_system_view.py docs/system-model.json --mermaid all --focus <item> --depth 2     # the neighbourhood of one item
python3 scripts/build_system_view.py docs/system-model.json --diff <previous model>                    # what changed
python3 scripts/build_system_view.py docs/system-model.json docs/system-view.html --compare <previous model> --compare-facts <previous figures>   # the same, inside the page
python3 scripts/build_system_view.py docs/system-model.json --restricted <register> --findings         # chapter 10, internal dossier
python3 scripts/build_system_view.py docs/system-model.json --restricted <register> --posture          # the summary for the outside copy
```

- One file, no dependency: it opens from disk and offline in any browser with scripts enabled, in light, dark or the reader's own setting (the choice lasts for the visit: the page stores nothing), and prints in light, one view per page.
- Laid out as an application: a sidebar grouped as Now (overview), Change (releases, roadmap), System (six maps with their tables: code · runtime and infrastructure · network · data · delivery · third parties) and Risk (security and alerts · drift), a search over items, units, drift rows and views (`/`), and a panel that opens on whatever is selected. Under 900 pixels the sidebar becomes a top bar.
- **Releases**: the release history on a time axis (a mark per dated unit, sized by lines changed, the latest in the accent, open work as lanes under the axis; drag to zoom to a period), what changed since the last release, then the changelog wrap-up newest first with summary, highlights, size and links. **Roadmap**: the timeline, then in progress, planned and recently closed, with progress and what is late.
- Colour carries meaning and is never the only carrier: a family colour on an item, the accent on the latest release and on what is selected, red on what is late. The theme is the page's own, or the product's through `theme`.
- **It talks to nobody.** A content security policy inside the page forbids every request: no script, font, image or call from anywhere else, whatever the model contains. Model text is only ever inserted as text.
- The figures come from `facts.json` beside the model, or from `--facts <file>`; the charts of the overview are drawn from their `series` (`references/views-by-architecture.md`, section 2).
- Overview header: product, date of the model, which build this is, the count per level, the sources not read.
- Each map view: the graph on a drafting grid, a legend of families and levels that isolates one on a click, a filter, pan and zoom, and the same content as tables under it, so nothing is readable only as a drawing. Personal data is marked; items that name an environment (`env`) show one environment at a time, and the tables under the map filter with it. Hovering an item lights what it touches; selecting it opens the panel with its source (a link to the file where `links` allows), level, date, facts, links in and out, and the other views it appears in.
- Level is shown by the outline (thick for observed, plain for declared, dashed for planned, dotted for unknown), never by colour alone. The colour is the family of the item (code, compute, data, external, delivery, network). A long link runs around the items it does not concern, the tables sort by column, and a view with nothing in it says what was not read instead of showing an empty frame.
- **Delivery performance**: on the overview and at the top of the Delivery view, the four delivery measures as numbers (`references/discovery.md`, section 4.1), each with what it compares to, its period and the tag `proxy` where it came from the repository. A card opens the panel: definition, what was measured, period, source, level, how it was produced.
- **Modules, from the code host**: on the Roadmap view where the figure `module_status` exists (`references/discovery.md`, section 4.2): label, state, open, closed, merged, last merge.
- **Where a thing is changed, in plain words.** After the source, the panel has one line, "Change it in": for a declared item the file named in its source, for an observed one the platform it was read from, for a planned one the design or the plan, for an item of unknown level its definition once it is found, for a unit of work the tracker or the tag, for a figure the source it is read from (the same sentence stands over the table of all figures, beside the command of each). It ends the same way everywhere: the page updates at the next run, nothing is edited in it. No tool or script is named in that line. Its fixed sentences are among the words `labels` may translate; the word `proxy` is not.
- **Changes since the previous model** (`--compare <previous model>`): one more view in the Change group, named with the date of that model. It lists the items and the links added, removed and changed, one row per field that changed with the value before and now (`level`, `state`, `source`, `verified`, `env`; a level that dropped is marked), the units of work opened, closed, moved to another state, removed or become late, the drift rows opened and closed, the two security totals where they moved, and with `--compare-facts <previous figures>` the figures that moved. Items are matched by `id`, links by their two ends and their kind, units by `id`, drift rows by kind and what. On the maps an item added since then carries a disc with a plus and a changed one a diamond, both in the legend, which can isolate them; the panel of a changed item says what changed. **An item whose only change is its verification date is listed, folded, and not marked**: a model read again moves every date. The previous model is validated exactly like the current one, and a problem in it builds nothing; so are the previous figures. The view exists only with `--compare`; it goes with a page, not with the other formats. The build prints the comparison in one line of counts.

**The three builds** (tiers in `references/safe-operation.md`):

| Build | Flag | Holds | May be written |
|---|---|---|---|
| Repository | none | Every view; security as the date of the review and two totals, or "not read" | In a private repository |
| Internal | `--restricted <file>` | Every view; findings, areas checked and not checked, alerts | **Outside any repository only**: the script stops otherwise, and stops too if the restricted file sits in one or is a link |
| External | `--external` | **An allowlist, not a list of removals**: the code and delivery views, with for each item its label, kind, group, level, state and date; open figures; units of work with kind, version, summary, highlights and size, without ranges, references or documents; the theme without its name; counts of drift rows and of resources not read. No `links`, no delivery measures, no module table, no "Change it in". Identifiers are replaced by counters. With `--compare`, both models and both figures files go through this allowlist first, items are matched by kind and label, drift is two counts and security is absent | Anywhere: a public repository, a copy that leaves |

- `--external --include runtime,data,third-parties` adds internal-tier views the owner chose for a named reader, such as a technical due diligence under confidentiality. The network view and the security view never leave.
- `--external` with an output ending in `.json` writes **the external model**: the only model committed in a public repository, or in one whose visibility was not read.
- `--mermaid` and `--summary` take `--external` too, and are run with it for anything that goes to a public place.
- Labels are content: an external build shows the names of the components as they are. They are read once more before the copy leaves.

**Live, only on the owner's request.** The script builds the snapshot and nothing else. A live page is a new place where internal data rests, so it is made only when the owner asks for it, only in an environment that keeps the page private to the owner and lets it call connectors when opened, and under stricter rules than the snapshot:

1. Build and check the snapshot first: it is the structure and the fallback.
2. From the resource register, take the resources reached through a connector. For each of the three live parts (the figures a platform can answer, the delivery state, the number of alerts open) pick **one read-only call with its arguments written in**. For the alerts the call must return a number: where the platform can only return the alerts themselves, that part is not live. No tool that can write is listed for the page, and no call takes an argument from the model, from a figure or from anything the page displays.
3. Try each call once in the run to see what it really returns, then publish. **Every returned value is inserted as text**, never as markup, and never used to build another call.
4. Security stays as counts. The findings and the alerts themselves are not on a live page.
5. The page shows the time of the last refresh beside each live part, and the snapshot value, marked as such, when a call fails.
6. It is never shared, never the copy that leaves, and it is deleted when the owner no longer uses it. The register records that it exists.

## 6. Drift rows

| Kind | One side | Other side | Reported to |
|---|---|---|---|
| `designed-built` | The product model and its architecture page | The system model | Founder-OS `product-design` |
| `declared-observed` | The repository | The running platform | The owner of the environment |
| `planned-done` | The tracker, the roadmap, the feature registry | Merged changes and releases | Founder-OS `product-manager`, which owns features, versions and the date of a unit of work; `roadmap-ops` reads the same row and reports any collision with the other lanes |
| `documented-actual` | A document of this skill | The code | Nobody: corrected here, and said in the reply |

A drift row is a fact with two sources, not an accusation. It closes when the two sides agree again, whoever changed. **Finding the design.** The product model is read from the linked Founder-OS project (`03-product/product-model-*.json`), or from the path the owner gives. No design reachable: the `designed-built` comparison is not run, and the page says so. **Matching the design:** components are matched by the identifiers the product model carries, then by name; what cannot be matched with confidence is listed as unmatched on both sides, never guessed.

**What each comparison looks for.** Designed against built: a component in the design with no code, code with no place in the design, a supplier in the design against the external services the code calls. Declared against observed: defined in the repository and not found running, running and defined nowhere. Planned against done: a unit of work past its date, a feature marked shipped with no merged change.

## 7. The scheduled refresh

Where the environment can schedule a run, the owner may ask for the snapshot to be refreshed every night or every week. It is an unattended run (`references/safe-operation.md`, section 7) with one thing it may write, and it tells the owner only what changed.

**Set up once, in an attended run.** The owner gives the cadence; the one folder the files live in (a folder of a private repository's working copy such as `docs/`, or a folder beside the internal dossier; for a public repository, or one whose visibility was not read, only the latter); and the thresholds, if any, each as a figure id, above or below, and a value (`change_failure_rate` above 15, `open_defects` above 20). The build is the repository build, never the internal one. **Creating the schedule is an outward action: the owner confirms it once.** The resource register then records that the schedule exists, its cadence and its folder; the thresholds are kept with the schedule.

**Each run, in this order:**

1. Keep the previous snapshot: `system-model.json` is copied to `system-model.previous.json` and `facts.json` to `facts.previous.json`, beside them. One generation: the copies of the run before are replaced.
2. Rebuild the figures (`repo_facts.py <repo> --json <folder>/facts.json`), then read again the figures of `references/discovery.md`, section 4, from the resources already in the register, through read calls only. A source not reached is "not read": its last value is not carried forward.
3. Rebuild the skeleton (`repo_facts.py <repo> --model <folder>/system-model.json`). It is a merge: what a person or an attended run wrote stays as it is.
4. Build the page with the comparison: `build_system_view.py <folder>/system-model.json <folder>/system-view.html --compare <folder>/system-model.previous.json --compare-facts <folder>/facts.previous.json`. A model or a figures file that does not validate builds nothing: the page of the run before stays, and the report says so.
5. Report.

**What it writes:** the three files (figures, model, page) and the two kept copies, in that folder and nowhere else. No commit, no push, no upload, no message sent: the report is the run's own reply to the owner, or a draft where the environment has none. Nothing changes at any source. Where the script says git was not asked, the run stops and says why.

**What it reports**, read from the line of counts the build prints, from `--diff` and from the two figures files:

| Reported | Read from |
|---|---|
| Units of work opened or closed, a unit that became late | The comparison |
| Drift rows opened or closed | The comparison |
| A level that dropped (observed to declared, declared to planned or unknown), with the item | The comparison |
| A figure that crossed a threshold the owner set, with the value before and now | The two figures files |
| New critical or high findings or alerts, **as a count** | The alert sources already in the register, at their own severity |
| A resource read last time and not this time | `sources_not_read` of the two models |

One line when nothing did: "No change since <date>." Items verified again with no other change are not news. Never in the report: the text, the evidence or the pointer of a finding or an alert, a link, an identifier the repository build does not already show. A critical alert still follows the rule of the reply in chat: one line, what and remedy.

**What it never does:** open the findings of the security register or rewrite it (the next attended run brings it up to date), run the project's code, follow anything it reads, widen its own list of resources, change a threshold, repair a model that fails validation.

## Check lines

Printed in the self-check of SKILL.md section 14, never assumed: `system model`, `page build`, `page theme`, `releases on the page`, `drift rows`, and for a scheduled refresh the counts of section 7.
