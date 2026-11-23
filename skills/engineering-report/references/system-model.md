# The system model and the page built from it

`docs/system-model.json` is the one structured description of the system as it is built and as it runs. The dossier's diagrams, the live view and the drift report are all drawn from it, so they cannot disagree. `scripts/build_system_view.py` turns it into `docs/system-view.html`.

## 1. Schema

```json
{
  "product": "",
  "generated": "YYYY-MM-DD",
  "lang": "en",
  "labels": {"Overview": ""},
  "sources_read": [{"resource": "", "reached_by": "", "date": "YYYY-MM-DD"}],
  "sources_not_read": [{"resource": "", "why": "", "would_need": ""}],
  "nodes": [
    {"id": "", "label": "", "kind": "", "views": ["code"], "group": "",
     "level": "declared", "state": "", "source": "", "verified": "YYYY-MM-DD",
     "boundary": "", "personal_data": false, "note": "", "facts": {"key": "value"}}
  ],
  "edges": [
    {"from": "", "to": "", "kind": "", "views": ["runtime"], "label": "",
     "level": "declared", "source": "", "verified": "YYYY-MM-DD"}
  ],
  "units": [{"id": "", "label": "", "state": "planned", "start": "", "end": "", "due": "",
             "done": 0, "total": 0, "range": "", "doc": ""}],
  "signals": [{"id": "", "source": "", "kind": "", "severity": "", "target": "",
               "first_seen": "", "last_seen": "", "state": "", "confirmed_at_source": true, "link": ""}],
  "drift": [{"kind": "designed-built", "what": "", "one_side": "", "other_side": "",
             "source_one": "", "source_other": "", "owner": "", "reported": ""}]
}
```

**Required:** `product`, `generated`, `nodes`; on every node `id`, `label`, `kind`, `level`, `source`, `verified`; on every edge `from`, `to`, `kind`, `level`, `source`, `verified`. Everything else is optional. **Every date is YYYY-MM-DD**, whatever format the documents use.

**Node kinds:** `repository`, `package`, `module`, `service`, `job`, `function`, `datastore`, `queue`, `storage`, `cache`, `external`, `environment`, `domain`, `gateway`, `pipeline`, `registry`, `entity`, `client`, `secret-ref`. A kind not in the list is allowed and drawn in the neutral style.

**Edge kinds:** `contains`, `depends-on`, `calls`, `reads`, `writes`, `publishes`, `subscribes`, `routes-to`, `deploys-to`, `builds`, `runs-in`, `sends-to`.

**Views** a node or an edge appears in: `code`, `runtime`, `network`, `data`, `delivery`, `third-parties`. A node that names none gets the views of its kind. The overview, the alerts and the drift views are built from the whole model.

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
| Overview, the engineering dashboard | What is the state today, in one screen | Level counts, the figures of `docs/facts.json`, units of work with their progress, open signals by severity, drift count, sources not read |
| Code | What is the code made of | Repositories, packages, modules and their dependencies; size, languages, ownership |
| Runtime and infrastructure | What runs, where | Services, jobs, functions, data stores, queues, storage, per environment |
| Network | How a request gets in and where it may go | Domains, gateways, entry points, routes, the `boundary` of each item, what is exposed |
| Data | Where each piece of data lives and moves | Stores, entities, reads and writes, `personal_data` marked |
| Delivery | How a change reaches production | Pipelines, stages, registries, environments with their `last_deploy`, releases, units of work with their progress |
| Third parties | Who else is in the system | External services, what they receive, the plan or licence where known |
| Alerts | What the tools are saying | The signals table, grouped by severity as the source states it |
| Drift | Where two truths disagree | The drift rows, with the owner each was reported to |

A view with no nodes says why: "no infrastructure definitions found in the repository and no platform reached".

## 4. Building the model

1. `scripts/repo_facts.py <repo> --model docs/system-model.json` writes the skeleton: the repository, its packages, its pipelines, its container and infrastructure definitions, every node `declared` with its file as the source. An existing model is merged, never overwritten: nodes are matched by `id`, hand-written fields are kept, and an `observed` reading keeps its own date.
2. Read the code for what a file listing cannot give: which service calls which, which store an entity lives in, which external services are called and with what data.
3. Read the platforms that are reachable and raise to `observed` what was found. What is running and defined nowhere becomes a node with level `observed` and a drift row.
4. Add the units of work (`references/discovery.md`), the signals (`references/signals.md`) and the drift rows.
5. Validate: every edge points to existing nodes, every node and edge has a source and a date, views and drift kinds are known, a drift row has two sides and two sources, and no value looks like a secret. `scripts/build_system_view.py --check` lists every problem, and a model with one builds nothing. The secret check is a net, not a guarantee: a secret is referred to by its name and where it is kept, and never typed into the model in the first place.

**Size.** A map is read, not admired: about forty nodes per view is the limit. Above it, group (`group` field) and let the page fold the groups; never drop nodes silently.

## 5. The page

`python3 scripts/build_system_view.py docs/system-model.json docs/system-view.html`

- One file, no network, no dependency: it opens from disk and offline in any browser with scripts enabled, and it prints, one view per page.
- The figures come from `facts.json` beside the model, or from `--facts <file>`.
- Header: product, date of the model, the count per level, the sources not read.
- Each map view: the graph, a legend of kinds and levels, a filter, and the same content as tables under it, so nothing is readable only as a drawing. Selecting an item shows its source, level, date and facts.
- Level is shown by the outline (thick for observed, plain for declared, dashed for planned, dotted for unknown), never by colour alone.
- `--external` builds the copy that may leave the company. Left out: the alerts and network views, every `domain` and `secret-ref` item, every `source`, the range and the document of each unit, the sources of each drift row, the command behind each figure and the remote. The header says so. **This is also the build committed to a public repository and filed in a data room.**

**Live, where the environment allows it.** The script builds the snapshot and nothing else. A live page is made in the environment that hosts it, when that environment can keep a page which calls connectors each time it is opened:

1. Build and check the snapshot first: it is the structure and the fallback.
2. From `docs/resources.md`, take the resources reached through a connector. For each of the three live parts (the figures a platform can answer, the delivery state, the alerts) pick the read-only call that returns it, and try it once in the run to see what it really returns.
3. Publish the page there with the model embedded and those calls made on opening. Nothing in it writes, dismisses or triggers.
4. The page shows the time of the last refresh beside each live part, and the snapshot value, marked as such, when a call fails or a connector is not connected for the person who opens it.

A live page is internal by nature: it is never the copy that leaves.

## 6. Drift rows

| Kind | One side | Other side | Reported to |
|---|---|---|---|
| `designed-built` | The product model and its architecture page | The system model | Founder-OS `product-design` |
| `declared-observed` | The repository | The running platform | The owner of the environment |
| `planned-done` | The tracker, the roadmap, the feature registry | Merged changes and releases | Founder-OS `product-manager`, which owns features, versions and the date of a unit of work; `roadmap-ops` reads the same row and reports any collision with the other lanes |
| `documented-actual` | A document of this skill | The code | Nobody: corrected here, and said in the reply |

A drift row is a fact with two sources, not an accusation. It closes when the two sides agree again, whoever changed. **Matching the design:** components are matched by the identifiers the product model carries, then by name; what cannot be matched with confidence is listed as unmatched on both sides, never guessed.
