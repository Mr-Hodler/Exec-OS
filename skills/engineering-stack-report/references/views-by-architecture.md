# Views, diagrams and figures by architecture

Read when the mode is G, before setting `profile`, `lead` and `not_applicable` in the model, and whenever a view of the model is needed in another format (a diagram, a table, a summary, a diff).

The same nine views do not serve every product. A library has no runtime; an edge application is its routes and bindings; a data platform is its lineage. Detect the shape first (`references/discovery.md`), write it in the model as `profile`, then lead with the view that explains that shape and say which views do not apply, with the reason (`not_applicable` in the model). A view that does not apply is hidden; a view that applies and could not be read stays, and says what was not read.

## 1. Profiles

| Profile | How it shows in the repository | Lead view | Diagrams that explain it | Figures that matter | Usually not applicable |
|---|---|---|---|---|---|
| **Single application** (one deployable, layered or modular) | One main manifest, one entry point, one container or platform file | Code | Containers and components; one sequence for the main flow; the state machine if there is one | Code by module, churn hotspots, tests, migrations | Network beyond one entry point |
| **Services** (several deployables calling each other) | Several manifests or a workspace, several container or service definitions, an interface description per service | Runtime | Service map with calls and queues; one sequence per critical flow; ownership per service | Deploys per service, failed runs, calls between services, queues | none |
| **Event-driven or pipeline** | Queue, topic or stream definitions; workers; schedules | Runtime, grouped by flow | Event flow from producer to consumers; retry and dead-letter paths | Queue depth and failures where observable, job durations | Network |
| **Serverless or edge** | Function or worker definitions, route tables, bindings to stores | Network, then runtime | Request path: domain, route, function, bindings; what runs at the edge and what at the origin | Routes, functions, bindings, last deploy per environment | Containers |
| **Client and backend** (web, mobile or desktop client with a server) | A client package and a server package; store or bundle configuration | Code, then delivery | Client, programming interface, server; release channels and versions in the field | Interface versions, client releases, share of users per version where readable | none |
| **Data or machine-learning platform** | Job graphs, transformations, schemas, model or dataset registries | Data | Lineage from sources to outputs; what is recomputed when | Jobs, datasets, freshness, failed runs | Network |
| **Library, kit or command-line tool** | A package manifest with a public interface, no deploy definition | Code, then delivery | Public interface and its layers; supported versions | Releases and their cadence, public surface, open defects, dependents where readable | Runtime, network, data |
| **Infrastructure repository** | Infrastructure definitions only | Runtime, by environment | Resources per environment; network zones and what crosses them | Resources by kind, drift between declared and observed | Code beyond modules |
| **Static site or content** | A site generator, content folders, a hosting file | Delivery | Build and publish path; domains | Pages, build time, last publish | Runtime, data |
| **Plugin, extension or skills repository** | Packages meant to be installed into a host application | Code, then delivery | Packages and what they share; the path from source to installed package | Packages, shared files, release cadence | Runtime, network, data |

A product that fits two profiles (services with an edge front, a platform with a client) takes both lead views, in the order a new reader would need them. A shape not in the table is described in one line and gets the nine views in their default order.

## 2. Charts on the overview

Drawn by the page from `docs/facts.json`, with no library. Each appears only when its figure exists.

| Chart | From | Reads as |
|---|---|---|
| Delivery cards | Last release, commits since it, tests, direct dependencies, units late; deploys, failed runs and open defects where the host was read | The state of delivery before anything else |
| Delivery performance | `deploy_frequency`, `lead_time_changes`, `change_failure_rate`, `time_to_restore` (`references/discovery.md`, section 4.1) | Four numbers, not a chart: each with what it compares to, its period, and the tag `proxy` where it came from the repository. On the overview and at the top of the Delivery view; not in the external build |
| Release history | The dated units of work, with `stats` where they have them | The one large chart: what shipped when and how much it changed, the latest in the accent, open work under the axis |
| Latest changes | The last three closed units | The changelog wrap-up: summary, highlights, links to the tag and the comparison |
| Evidence | The level of every item | One stacked bar: how much of the system is observed, declared, planned, unknown |
| Activity | Commits per week, last 26 weeks | Is the work continuous, bursty, stopped |
| Where the code is | Lines by top-level folder | What the product is made of, by weight |
| Languages | Lines by language | The stack in one glance |
| Hotspots | Code files changed most often in the period | Where change concentrates, and with it risk |
| Tests, dependencies | Test cases by folder, direct dependencies by manifest | Where the safety net is thin, where the supply chain is wide |
| Single-author folders | Distinct authors per top-level folder | Where knowledge sits with one person |
| Versions | Version literals against the last tag | Whether the product agrees with itself on its version |
| Units of work (Roadmap view) | Start, end and due date of each unit | A timeline: what closed when, what is late; then in progress, planned and recently closed |
| Modules, from the code host (Roadmap view) | The rows of `module_status` (`references/discovery.md`, section 4.2) | A compact table: label, state, open, closed, merged, last merge. Not in the external build |
| Changes since a date (its own view) | The previous model, and the previous figures, given with `--compare` and `--compare-facts` | Five counts, then one table each for items, links, units of work, drift rows, security totals and figures; marks on the maps |
| Needs attention | Late units, drift rows, the two security totals, sources not read | One list, each row leading to its view |
| Findings and alerts | The security register | Internal build only: by area and severity. The repository build shows two totals as cards, the external build nothing |

Rules, the same as for every figure in the report: bars only where the data has magnitude; one hue per chart, and that hue names a family or a meaning (code, external, a safety net, where risk concentrates), never decoration; one chart is large and the rest are ranked lists; the value written beside the bar; an estimate marked as one.

## 3. The other formats

The model is the source; the page is one rendering of it.

| Need | Format | How |
|---|---|---|
| A diagram inside the README or a repo document | Diagram text, in the repository's diagram language | `build_system_view.py <model> --mermaid <view>` prints the flowchart of one view (`--direction` for its orientation, `--env` for one environment); other languages are written from the same model by hand |
| A figure in the dossier | The same diagram, rendered | Rendered locally at 2x (`references/documents.md`, section 6) |
| A summary in a pull request, a chat or the README | A short table | `build_system_view.py <model> --summary` prints it as Markdown, with the last three releases |
| The components table of the dossier, the state table | A table | `--table <view>` prints the items of a view with level and state |
| The release history and the roadmap, in a document | A table | `--table units` prints each unit with kind, state, dates, whether it is late and its summary |
| What changed since the last report | A list | `--diff <previous model>` |
| What changed, for a reader of the page | A view of the page and marks on its maps | `<model> <out.html> --compare <previous model> --compare-facts <previous figures>` |
| A page that is rebuilt every night or every week | The snapshot, on a schedule | Only where the environment can schedule a run and the owner confirmed it (`references/system-model.md`, section 7) |
| The path of one topic, for a vertical | Diagram text | `--mermaid all --focus <item> --depth N` |
| The security chapter | Tables | `--restricted <register> --findings` for the internal dossier, `--posture` for the outside copy |
| The whole system, to explore | The page | `build_system_view.py <model> <out.html>` |
| The whole system, on paper | The page, printed | One view per page, every view built |
| Another tool or skill | The model and the figures | `docs/system-model.json`, `docs/facts.json` |
| A page that refreshes itself | The live page | Only where the environment hosts one (`references/system-model.md`, section 5) |

Whatever the format, the tier rule holds (`references/safe-operation.md`): anything that goes to a public place is produced with `--external`, which keeps the open tier only (the code and delivery views, open figures, no hotspots, no delivery measures, no module table, no security).

## Check lines

Printed in the self-check of SKILL.md section 14, never assumed: `page build` (anything for a public place produced with `--external`) and `system model` (`profile`, `lead` and `not_applicable` set, each view not applicable with its reason).
