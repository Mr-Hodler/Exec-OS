#!/usr/bin/env python3
"""Build the system page, a diagram or a summary from the system model.

    python3 build_system_view.py docs/system-model.json docs/system-view.html   # the repository build
    python3 build_system_view.py docs/system-model.json --check                 # validate only, list every problem
    python3 build_system_view.py model.json out.html --external                 # the copy that may leave: open tier only
    python3 build_system_view.py model.json out.json --external                 # the model that may be committed in a public repository
    python3 build_system_view.py model.json out.html --external --include runtime,data   # views the owner chose to show a named reader
    python3 build_system_view.py model.json ~/internal/view.html --restricted ~/internal/security-register.json
    python3 build_system_view.py model.json --mermaid runtime                   # diagram text of one view
    python3 build_system_view.py model.json --mermaid data --direction TB --env production
    python3 build_system_view.py model.json --mermaid all --focus api --depth 2  # one item and what is within two links of it
    python3 build_system_view.py model.json --table runtime                     # the items of one view, as a Markdown table
    python3 build_system_view.py model.json --table units                       # the units of work: releases, milestones, what is planned
    python3 build_system_view.py model.json --summary                           # a short Markdown table
    python3 build_system_view.py model.json --diff previous-model.json          # what changed since an older model
    python3 build_system_view.py model.json out.html --compare previous-model.json --compare-facts previous-facts.json
                                                                                # the same page with the view "Changes since <date>"
    python3 build_system_view.py model.json --restricted ~/internal/security-register.json --posture    # counts, for an outside copy
    python3 build_system_view.py model.json --restricted ~/internal/security-register.json --findings   # the rows, for the internal dossier

Three builds of the page, by what they may hold (references/safe-operation.md):
  repository  the default: no alert or finding detail, counts only
  internal    with --restricted: alerts and findings in full; refuses to be written inside a repository
  external    with --external: built from an allowlist. Code and delivery views, open figures, units of work.
              No security, no network, no sources, no notes, no identifiers, no drift rows, no resource names.

One self-contained file: no network (a content security policy forbids it), no
dependency, opens from disk in any browser and prints. The model is embedded as
data and drawn by the script inside the page; nothing from the model is ever
inserted as markup. Figures come from facts.json beside the model (or --facts).

The page is an application in one file: a sidebar, an overview that reads as a dashboard, the release history, the
roadmap, six maps that pan and zoom, a drawer for whatever is selected and a search over everything. Two optional keys
of the model shape it: `theme` skins it with a product's own colours and type, `links` gives the address patterns of
the code host, so a release, a range, a change or a file can be opened where it lives. Both are validated here; the
page builds an address from those patterns only, and the copy that leaves carries none.

With --compare the page carries one more view, in the Change group: what was added, removed and changed since
the previous model (items and links with the field that changed, units opened and closed, drift rows opened and
closed, security as two totals, and with --compare-facts the figures that moved). The previous model is validated
like the current one and refused the same way; in the external build both go through the allowlist first. On a
map an item added since then carries one mark and a changed one another.

This script builds the dated snapshot. A page that refreshes itself is made by
the environment that hosts it; see references/system-model.md.

The design of the page follows the unslop method by Damir Sokolovsky (@heydamir), licensed CC BY 4.0:
quiet neutral chrome, colour where it carries meaning, two moments, one signature. Keep this credit in any copy.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
import unicodedata
from pathlib import Path

LEVELS = {"declared", "observed", "planned", "unknown"}
STATES = {"done", "partial", "missing", ""}
VIEW_NAMES = ["code", "runtime", "network", "data", "delivery", "third-parties"]
ALL_VIEWS = ["overview", "releases", "roadmap", *VIEW_NAMES, "security", "drift"]
UNIT_STATES = ["planned", "in progress", "closed"]
UNIT_KINDS = {"release", "milestone", "epic", "sprint", "phase"}
STAT_KEYS = ("commits", "files", "added", "removed", "authors")
DRIFT_KINDS = {"designed-built", "declared-observed", "planned-done", "documented-actual", "declared-declared"}
MAX_ENV = 40
# What the page and the two security printouts read from the restricted file. Any other key in it is left where it is.
RESTRICTED_KEYS = ("generated", "findings", "signals", "checked", "not_checked", "signals_sources_read", "link_hosts")
VCS_MARKERS = (".git", ".hg", ".svn", ".jj", ".bzr", "_darcs", ".pijul", ".fslckout")
AREAS = ["Secrets", "Access and identity", "Dependencies", "Code", "Data", "Infrastructure", "Delivery",
         "Third parties", "Detection and response", "Product-specific surface"]
MAX_STR = 2000
# What the copy that leaves may hold: named keys only. Anything else is dropped, not hidden.
EXT_VIEWS = ["code", "delivery"]                      # the open tier
EXT_OPTIONAL = ["runtime", "data", "third-parties"]   # internal tier: only when the owner names them, for a named reader
EXT_NODE = ("label", "kind", "group", "level", "state", "verified", "personal_data")
EXT_EDGE = ("kind", "label", "level", "verified")
EXT_UNIT = ("id", "label", "state", "start", "end", "due", "done", "total", "kind", "version", "summary", "highlights", "stats")
EXT_FACT = ("id", "label", "value", "date", "heuristic", "series")
EXT_FACT_IDS = {"commits", "first_commit", "last_commit", "contributors", "tags", "last_tag", "commits_since_tag", "files",
                "lines_code", "languages", "lines_docs", "test_files", "migrations", "activity_weekly", "code_by_folder",
                "delivery_pace", "deploys_period"}
# The fixed words of the page a model may translate. Warnings, banners and empty-state sentences are not among them.
LABEL_KEYS = ["Overview", "Code", "Runtime and infrastructure", "Network", "Data", "Delivery", "Third parties",
              "Drift", "Items", "Links", "Item", "Kind", "Group", "Level", "State", "Verified", "Source", "Note", "From", "To", "What",
              "Unit", "Progress", "Range", "Document", "Figure", "Value", "Date", "Resource", "Why", "Would need", "Reached by",
              "Severity", "Area", "Evidence", "Basis", "Remedy", "Owner", "Due", "First seen", "Last seen", "Target", "Read from",
              "Boundary", "Personal data", "Filter", "Fold groups", "Expand groups", "Units of work", "Figures", "Findings", "Alerts",
              "items", "links", "estimate", "due",
              # cards of the overview: delivery first, then the model. The two cards that word a level are not here
              "Last release", "Commits since it", "Tests", "Test files", "Direct dependencies", "Units late", "Deploys",
              "Failed pipeline runs", "Open defects", "items in the model", "drift rows", "oldest verification", "resources not read",
              # chart titles and their notes
              "Evidence: how much of the system was seen running", "Languages, lines of code", "in the period",
              "estimate, by file extension", "dashed line: the date of the model",
              # section heads and column heads
              "Not applicable to this system", "Not read in this run", "Read in this run", "All figures and how each was produced",
              "View", "Before", "How it was produced", "Facts", "Env", "One side", "Other side", "Its source", "Reported",
              # legend of a map: the families of kinds, the two link styles, the personal data badge
              "code", "compute", "data", "external", "delivery", "network", "other", "data link", "asynchronous link", "PD",
              # tool buttons
              "Filter by name, kind, level", "Zoom out", "Zoom in", "Fit", "Fit to width", "1:1", "Actual size", "All", "of", "shown",
              # legend of the timeline: the three states of a unit and late. "Planned" here is a state of a unit, not the level
              "Closed", "In progress", "Planned", "Late",
              # the shell: the two views of change, the groups of the navigation (the group that holds security is not here)
              "Releases", "Roadmap", "Now", "Change", "System", "Search", "Theme", "Light", "Dark", "Auto", "Close", "Reset",
              "Drift rows", "Jump to", "Select", "No match",
              # the release history, the changelog and the roadmap
              "Release history", "Latest changes", "Since the last release", "Recently closed", "Latest", "Summary", "Highlights",
              "Version", "Start", "End", "Changes", "Compare", "Tag", "References", "commits", "files",
              "authors", "lines changed", "model date", "Filter releases", "Files that change most",
              # the overview and the drawer
              "Activity", "Needs attention", "average", "was", "on", "Out", "In", "Also appears in",
              "Members", "Drag to pan", "Legend",
              # the four delivery measures, and the panel of a figure
              "Delivery performance", "Deploy frequency", "Lead time for changes", "Change failure rate", "Time to restore",
              "per week", "Period", "Definition",
              # module status, read at the code host
              "Modules, from the code host", "Module", "Open", "Merged", "Last merge",
              # the comparison with the previous model
              "Changes since", "added", "removed", "changed", "opened", "Field",
              # where a thing is changed, in plain words: one line of the panel
              "Change it in", "the file named in its source", "the platform it was read from", "the design or the plan",
              "its definition, once it is found", "the tracker or the tag", "the source the figure is read from",
              "the page updates at the next run"]
# Not among them: the security tab and its sentences, the four levels (observed, declared, planned, unknown), the word
# proxy on a figure, yes and no, every warning and empty-state sentence, the subtitle and the footer. A model cannot
# reword a judgement.

# What a model may hold. A key that is not here is a problem, so finding detail cannot ride in under another name.
MODEL_KEYS = {"product", "generated", "profile", "lead", "not_applicable", "lang", "labels", "sources_read", "sources_not_read",
              "nodes", "edges", "units", "security_counts", "drift", "ignored", "theme", "links"}
EXT_MODEL_KEYS = MODEL_KEYS | {"external", "external_views", "drift_count", "read_count", "not_read_count", "facts"}
NODE_KEYS = {"id", "label", "kind", "views", "group", "level", "state", "source", "verified", "boundary", "personal_data", "note", "facts",
             "origin", "env"}
EDGE_KEYS = {"from", "to", "kind", "views", "label", "level", "source", "verified", "origin", "env"}
UNIT_KEYS = {"id", "label", "state", "start", "end", "due", "done", "total", "range", "doc",
             "kind", "version", "summary", "highlights", "stats", "refs", "source"}
# A product's own design system may skin the page: colours, two font stacks, a radius. Nothing else, and no address.
THEME_KEYS = {"name", "mode", "accent", "accent_ink", "neutral", "font", "mono", "radius", "kinds"}
THEME_MODES = ("auto", "light", "dark")
THEME_NEUTRALS = ("graphite", "warm", "ink")
THEME_KINDS = ("code", "compute", "data", "ext", "deliv", "net")
HEX = re.compile(r"#[0-9a-fA-F]{6}")
FONT = re.compile(r"[A-Za-z0-9 ,'\"-]{1,120}")
# Where the sources live: address patterns of one code host. The page builds a link from these and from nothing else.
LINK_KEYS = {"host", "commit", "tag", "compare", "change", "file"}
LINK_TMPL = re.compile(r"https://([A-Za-z0-9.-]+)/[A-Za-z0-9._~%@:+,;=&/{}-]*")
LINK_HOLES = {"id", "from", "to", "path"}
REF = re.compile(r"[#A-Za-z0-9._/-]+")
DRIFT_KEYS = {"kind", "what", "one_side", "other_side", "source_one", "source_other", "owner", "reported"}
COUNT_KEYS = {"date", "findings_open", "alerts_open"}
MAX_NODES, MAX_EDGES = 2000, 6000


def safe(s, n: int = 160) -> str:
    """A string from a model, made harmless for a terminal or a message: nothing invisible, a bounded length."""
    s = "".join("?" if unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp") else ch for ch in str(s))
    return s if len(s) <= n else s[: n - 1] + "\u2026"


SEVERITIES = ["critical", "high", "medium", "low"]
BASES = {"observed", "declared", "pattern"}
FINDING_STATES = {"open", "accepted", "fixed"}
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# Where a node appears when it names no view: the views of its kind, plus the view a link of a given kind
# puts both its ends in. One table, used here and by the page.
DEFAULT_VIEWS = {
    "repository": ["code", "delivery"], "package": ["code"], "module": ["code"],
    "service": ["runtime"], "job": ["runtime"], "function": ["runtime"], "client": ["network"],
    "datastore": ["runtime", "data"], "queue": ["runtime", "data"], "storage": ["runtime", "data"],
    "cache": ["runtime", "data"], "entity": ["data"], "external": ["runtime", "network", "third-parties"],
    "environment": ["runtime", "delivery"], "domain": ["network"], "gateway": ["network", "runtime"],
    "pipeline": ["delivery"], "registry": ["delivery"], "secret-ref": ["runtime"],
}
LINK_VIEWS = {"routes-to": "network", "reads": "data", "writes": "data", "publishes": "data", "subscribes": "data"}
VIEW_RULES = {"kind": DEFAULT_VIEWS, "link": LINK_VIEWS, "order": ["network", "data"], "else": ["runtime"]}

# A net, not a guarantee: shapes of values that have no place in a model.
TOKEN_SHAPES = re.compile(
    r"-----BEGIN [A-Z ]{0,40}PRIVATE KEY-----"
    r"|\bAKIA[0-9A-Z]{16}\b|\bAIza[0-9A-Za-z_-]{30,200}"
    r"|\bgh[pousr]_[A-Za-z0-9]{30,300}|\bgithub_pat_[A-Za-z0-9_]{30,300}|\bglpat-[A-Za-z0-9_-]{16,300}"
    r"|\bnpm_[A-Za-z0-9]{30,200}|\bpypi-[A-Za-z0-9_-]{40,400}"
    r"|\bxox[abprs]-[A-Za-z0-9-]{10,300}|\b[sr]k_(live|test)_[A-Za-z0-9]{16,300}|\bsk-[A-Za-z0-9_-]{20,300}"
    r"|\bSG\.[A-Za-z0-9_-]{16,100}\.[A-Za-z0-9_-]{16,100}|\bGOCSPX-[A-Za-z0-9_-]{20,100}"
    r"|\beyJ[A-Za-z0-9_-]{15,2000}\.[A-Za-z0-9_-]{15,2000}\."
    r"|://[^/\s:@]{1,200}:[^/\s:@]{1,300}@"
    r"|hooks\.slack\.com/services/\S{1,200}|discord(app)?\.com/api/webhooks/\S{1,200}")
SECRET_WORD = r"(?:pass(?:word|wd)?|secret|token|api[_-]?key|private[_-]?key|credential)"
SECRET_KEY = re.compile(SECRET_WORD, re.I)
ASSIGN = re.compile(r"(?<![A-Za-z0-9_.-])[A-Za-z0-9_.-]{0,40}" + SECRET_WORD + r"[A-Za-z0-9_.-]{0,40}\s{0,5}([=:])\s{0,5}['\"]?([^\s'\",;]{1,300})", re.I)


def is_name(v: str) -> bool:
    """STRIPE_API_KEY is a name, and a placeholder is not a value."""
    return bool(re.fullmatch(r"[A-Z][A-Z0-9_]*", v)) or v[:1] in "$<{" or set(v) <= set("*xX.")


def mixed(v: str) -> bool:
    return bool(re.search(r"[A-Za-z]", v) and re.search(r"\d", v))


def secret_in(text: str) -> bool:
    if TOKEN_SHAPES.search(text):
        return True
    for sep, val in ASSIGN.findall(text):
        if is_name(val) or len(val) < 8:
            continue
        if sep == "=" or (mixed(val) and len(val) >= 12):
            return True
    return False


def secrets_walk(obj, root: str, P: list[str]) -> None:
    """Flag values that look like secrets, strings too long to be a label, and nesting too deep to be a model."""
    def walk(v, path, key="", depth=0):
        if depth > 12:
            P.append(f"{path}: nested too deep for a model")
            return
        if isinstance(v, dict):
            for k, x in v.items():
                if len(str(k)) > 120 or secret_in(str(k)):
                    P.append(f"{path}: a key looks like a secret value or is too long to be a name")
                walk(x, f"{path}.{safe(k, 40)}", str(k), depth + 1)
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f"{path}[{i}]", key, depth + 1)
        elif isinstance(v, str):
            if len(v) > MAX_STR:
                P.append(f"{path}: {len(v)} characters is too long for a model: keep a pointer, not the content")
                return
            keyed = bool(SECRET_KEY.search(key)) and len(v) >= 8 and " " not in v and not is_name(v) and mixed(v)
            if keyed or secret_in(v):
                P.append(f"{path}: looks like a secret value, refer to it by name instead")
    try:
        walk(obj, root)
    except RecursionError:
        P.append(f"{root}: nested too deep to read")


def link_views(m: dict) -> dict:
    """For each node id, the views its links put it in (LINK_VIEWS). Read only for a node that names no view."""
    extra: dict = {}
    for e in m.get("edges", []):
        kind = e.get("kind") if isinstance(e, dict) else None
        v = LINK_VIEWS.get(kind) if isinstance(kind, str) else None
        if v:
            for end in ("from", "to"):
                if isinstance(e.get(end), (str, int)):
                    extra.setdefault(e[end], set()).add(v)
    return extra


def resolved_views(n: dict, extra: dict | None = None) -> list[str]:
    """The views of a node: the ones it names, else the ones of its kind plus the ones its links add. The page does the same."""
    if n.get("views"):
        return list(n["views"])
    out = list(DEFAULT_VIEWS.get(n.get("kind"), VIEW_RULES["else"]))
    mine = (extra or {}).get(n.get("id"), ())
    return out + [v for v in VIEW_RULES["order"] if v in mine and v not in out]


def unit_late(u: dict, generated) -> bool:
    """Late: it has a due date and either closed after it, or is not closed and the model is dated after it."""
    due, to = u.get("due"), u.get("end") if u.get("state") == "closed" else generated
    shape = r"\d{4}-\d{2}-\d{2}"                             # the two dates are compared as written, here and in the page
    return isinstance(due, str) and isinstance(to, str) and bool(re.fullmatch(shape, due) and re.fullmatch(shape, to)) and to > due


def view_members(m: dict, view: str) -> tuple[list[dict], list[dict]]:
    """The nodes and edges a view holds. Third parties: the external services and what touches them."""
    extra = link_views(m)
    nodes = [n for n in m.get("nodes", []) if view in resolved_views(n, extra)]
    if view == "third-parties":
        core = {n["id"] for n in nodes}
        near = set()
        for e in m.get("edges", []):
            if e["from"] in core and e["to"] not in core:
                near.add(e["to"])
            if e["to"] in core and e["from"] not in core:
                near.add(e["from"])
        nodes = [n for n in m.get("nodes", []) if n["id"] in core or n["id"] in near]
    ids = {n["id"] for n in nodes}
    edges = [e for e in m.get("edges", []) if e["from"] in ids and e["to"] in ids
             and (not e.get("views") or view in e["views"] or view == "third-parties")]
    return nodes, edges


def check_signals(items, P: list[str], where: str) -> None:
    for i, s in enumerate(items):
        if not isinstance(s, dict):
            P.append(f"{where} signal {i}: not an object")
            continue
        for k in ("source", "kind", "severity", "target", "state"):
            if not s.get(k):
                P.append(f"{where} signal {i}: no {k}")
        for k in ("first_seen", "last_seen"):
            if s.get(k) and not ISO.match(str(s[k])):
                P.append(f"{where} signal {i}: {k} must be a date as YYYY-MM-DD")
        if not isinstance(s.get("confirmed_at_source"), bool):
            P.append(f"{where} signal {i}: confirmed_at_source must be true or false")


def check_findings(items, P: list[str], where: str) -> None:
    for i, f in enumerate(items):
        if not isinstance(f, dict):
            P.append(f"{where} finding {i}: not an object")
            continue
        tag = f"{where} finding {safe(f.get('id') or i, 60)}"
        for k in ("id", "area", "what", "evidence"):
            if not f.get(k):
                P.append(f"{tag}: no {k}")
        if f.get("area") and f.get("area") not in AREAS:
            P.append(f"{tag}: area is not one of the ten ({', '.join(AREAS)})")
        if f.get("severity") not in SEVERITIES:
            P.append(f"{tag}: severity is not one of {SEVERITIES}")
        if f.get("basis") not in BASES:
            P.append(f"{tag}: basis is not one of {sorted(BASES)}")
        if f.get("state", "open") not in FINDING_STATES:
            P.append(f"{tag}: state is not one of {sorted(FINDING_STATES)}")
        if f.get("basis") == "pattern" and f.get("severity") in ("critical", "high"):
            P.append(f"{tag}: a pattern not yet verified never ranks above medium")
        if f.get("first_seen") and not ISO.match(str(f["first_seen"])):
            P.append(f"{tag}: first_seen must be a date as YYYY-MM-DD")


def is_count(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


# Figures the page reads by their shape. A module's state is computed from two facts by one rule, never typed.
DELIVERY_IDS = ("deploy_frequency", "lead_time_changes", "change_failure_rate", "time_to_restore")
MODULE_KEYS = {"label", "open", "closed", "merged", "last_merge", "state"}
MODULE_STATES = ("empty", "planned", "in build", "done", "no label")
MODULE_RULE = ("no open issue and no merged change: empty; open issues and no merged change: planned; open issues and merged "
               "changes: in build; no open issue and merged changes: done; no label at the host: no label")


def module_state(row: dict) -> str:
    """The state of one module, from its open issues and from whether a change was ever merged for it (it has a
    last merge date). A module with no counts has no label at the host. references/discovery.md, section 4."""
    if all(row.get(k) is None for k in ("open", "closed", "merged")):
        return "no label"
    merged = bool(row.get("last_merge"))
    if row.get("open"):
        return "in build" if merged else "planned"
    return "done" if merged else "empty"


def check_figures(facts: list) -> list[str]:
    """The two kinds of figure with a fixed shape: the rows of module_status and the level of a delivery measure."""
    P: list[str] = []
    for f in facts:
        if f.get("id") in DELIVERY_IDS:
            if "level" in f and f["level"] not in ("observed", "proxy"):
                P.append(f"figures: {f['id']}: level is observed (read from the platform) or proxy (from the repository)")
            if f["id"] == "time_to_restore" and (f.get("level") == "proxy" or f.get("origin") == "repo_facts"):
                P.append("figures: time_to_restore is never a proxy: a repository cannot know it. Read it from the incident tool, or leave it not read")
        if f.get("id") != "module_status":
            continue
        rows = f.get("series", [])
        if not isinstance(rows, list) or len(rows) > 500:
            P.append("figures: module_status series is a list of at most 500 rows, one per module")
            continue
        for i, r in enumerate(rows):
            tag = f"figures: module_status row {i}"
            if not isinstance(r, dict) or not isinstance(r.get("label"), str) or not r["label"].strip() or len(r["label"]) > 120:
                P.append(f"{tag}: needs a label, a text of at most 120 characters")
                continue
            tag = f"figures: module_status '{safe(r['label'], 40)}'"
            if any(k not in MODULE_KEYS for k in r):
                P.append(f"{tag}: keys that are not part of a module row ({', '.join(sorted(MODULE_KEYS))})")
            counts = [r.get(k) for k in ("open", "closed", "merged")]
            if any(c is not None and not is_count(c) for c in counts):
                P.append(f"{tag}: open, closed and merged are whole numbers, zero or more")
                continue
            if any(c is None for c in counts) != all(c is None for c in counts):
                P.append(f"{tag}: open, closed and merged are given together, or none of them for a module with no label at the host")
            last = r.get("last_merge") or ""
            if last and not (isinstance(last, str) and ISO.match(last)):
                P.append(f"{tag}: last_merge must be a date as YYYY-MM-DD, or left empty")
            if (r.get("merged") and not last) or (last and all(c is None for c in counts)):
                P.append(f"{tag}: merged changes come with the date of the last merge, and a module with no label has neither")
            if r.get("state") != module_state(r):
                P.append(f"{tag}: state is computed, never typed, and should read '{module_state(r)}' ({MODULE_RULE})")
    return P


def check_theme(t, P: list[str]) -> None:
    """The skin of the page: colours as #rrggbb, two font stacks in plain characters, a radius. Every key is named."""
    if not isinstance(t, dict):
        P.append("model: theme must be an object")
        return
    stray = sorted(str(k) for k in t if k not in THEME_KEYS)
    if stray:
        P.append(f"model: theme keys that are not part of a theme: {safe(', '.join(stray))}")
    if "name" in t and not (isinstance(t["name"], str) and len(t["name"]) <= 60):
        P.append("model: theme name is a text of at most 60 characters")
    if "mode" in t and t["mode"] not in THEME_MODES:
        P.append(f"model: theme mode is one of {', '.join(THEME_MODES)}")
    if "neutral" in t and t["neutral"] not in THEME_NEUTRALS:
        P.append(f"model: theme neutral is one of {', '.join(THEME_NEUTRALS)}")
    for k in ("accent", "accent_ink"):
        if k in t and not (isinstance(t[k], str) and HEX.fullmatch(t[k])):
            P.append(f"model: theme {k} is a colour written as #rrggbb")
    for k in ("font", "mono"):
        if k in t and not (isinstance(t[k], str) and FONT.fullmatch(t[k])):
            P.append(f"model: theme {k} is a list of font names: letters, digits, spaces, commas, quotes and hyphens, at most 120 characters")
    if "radius" in t and not (is_count(t["radius"]) and t["radius"] <= 20):
        P.append("model: theme radius is a whole number from 0 to 20")
    if "kinds" in t:
        kinds = t["kinds"]
        if not isinstance(kinds, dict) or any(k not in THEME_KINDS or not (isinstance(v, str) and HEX.fullmatch(v)) for k, v in kinds.items()):
            P.append(f"model: theme kinds maps a family of {', '.join(THEME_KINDS)} to a colour written as #rrggbb")


def check_links(lk, P: list[str]) -> None:
    """The address patterns of the code host: https, one host for all, a plain path, and four placeholders at most."""
    if not isinstance(lk, dict):
        P.append("model: links must be an object")
        return
    stray = sorted(str(k) for k in lk if k not in LINK_KEYS)
    if stray:
        P.append(f"model: links keys that are not part of links: {safe(', '.join(stray))}")
    if "host" in lk and not (isinstance(lk["host"], str) and len(lk["host"]) <= 120):
        P.append("model: links host is a name to display, at most 120 characters")
    hosts = set()
    for k in sorted(LINK_KEYS - {"host"}):
        if k not in lk:
            continue
        t = lk[k]
        hit = LINK_TMPL.fullmatch(t) if isinstance(t, str) else None
        if not hit:
            P.append(f"model: links {k} is an address pattern: https, a host, then a path of plain characters")
            continue
        holes = re.findall(r"\{([^{}]*)\}", t)
        if any(h not in LINK_HOLES for h in holes) or re.search(r"[{}]", re.sub(r"\{[^{}]*\}", "", t)):
            P.append(f"model: links {k} may hold only the placeholders " + ", ".join("{" + h + "}" for h in sorted(LINK_HOLES)))
        hosts.add(hit.group(1).lower())
    if len(hosts) > 1:
        P.append("model: every links pattern points to the same host")


def check_unit(u: dict, P: list[str]) -> None:
    """What a unit says about itself beyond its dates: each key has one shape and a bounded length."""
    tag = f"unit {safe(u['id'], 60)}"

    def text(k: str, n: int) -> None:
        if k in u and not (isinstance(u[k], str) and len(u[k]) <= n):
            P.append(f"{tag}: {k} is a text of at most {n} characters")
    if "kind" in u and not (isinstance(u["kind"], str) and u["kind"] in UNIT_KINDS):
        P.append(f"{tag}: kind is one of {', '.join(sorted(UNIT_KINDS))}")
    text("version", 40)
    text("summary", 300)
    text("source", 120)
    if "highlights" in u:
        h = u["highlights"]
        if not isinstance(h, list) or len(h) > 8 or any(not isinstance(x, str) or len(x) > 200 for x in h):
            P.append(f"{tag}: highlights is a list of at most 8 texts of at most 200 characters")
    if "stats" in u:
        st = u["stats"]
        if not isinstance(st, dict) or any(k not in STAT_KEYS or not is_count(v) for k, v in st.items()):
            P.append(f"{tag}: stats holds whole numbers, zero or more, under {', '.join(STAT_KEYS)} and nothing else")
    if "refs" in u:
        r = u["refs"]
        if not isinstance(r, list) or len(r) > 30 or any(not isinstance(x, str) or len(x) > 40 or not REF.fullmatch(x) for x in r):
            P.append(f"{tag}: refs is a list of at most 30 references of at most 40 characters: letters, digits and # . _ / -")


def validate(m) -> list[str]:
    P: list[str] = []
    if not isinstance(m, dict):
        return ["the model is not an object"]
    ext_in = m.get("external") is True
    stray = sorted(str(k) for k in m if k not in (EXT_MODEL_KEYS if ext_in else MODEL_KEYS))
    if stray:
        P.append(f"model: keys that are not part of a model: {safe(', '.join(stray))}. Finding and alert detail, accounts and anything "
                 "else restricted belong in the security register beside the internal dossier")
    if not m.get("product"):
        P.append("model: no product")
    if not re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})?", str(m.get("lang", "en"))):
        P.append("model: lang is a language code such as en or it")
    if isinstance(m.get("nodes"), list) and len(m["nodes"]) > MAX_NODES or isinstance(m.get("edges"), list) and len(m["edges"]) > MAX_EDGES:
        P.append(f"model: more than {MAX_NODES} items or {MAX_EDGES} links is not a map anyone reads: group them")
    if not ISO.match(str(m.get("generated", ""))):
        P.append("model: generated must be a date as YYYY-MM-DD")
    for key in ("nodes", "edges", "units", "drift"):
        if key in m and not isinstance(m[key], list):
            P.append(f"model: {key} must be a list")
    for key in ("signals", "findings"):
        if m.get(key):
            P.append(f"model: {key} do not belong in the model, which may sit in a repository: "
                     f"keep them in the restricted file and put the counts in security_counts")
    labels = m.get("labels", {})
    if not isinstance(labels, dict) or any(k not in LABEL_KEYS or not isinstance(v, str) or len(v) > 40 for k, v in labels.items()):
        P.append("model: labels may translate only the page's fixed words (view names, heads, cards, chart titles, legends, buttons), "
                 "each in at most 40 characters. A level, a warning, anything about security, yes and no are not among them")
    lead = m.get("lead", [])
    if not isinstance(lead, list) or any(v not in VIEW_NAMES for v in lead):
        P.append(f"model: lead must be a list of views from {VIEW_NAMES}")
    na = m.get("not_applicable", {})
    if not isinstance(na, dict) or any(k not in VIEW_NAMES for k in na):
        P.append(f"model: not_applicable must map a view of {VIEW_NAMES} to its reason")
    ign = m.get("ignored", [])
    if not isinstance(ign, list) or any(not isinstance(v, str) or not v or len(v) > 200 for v in ign):
        P.append("model: ignored must be a list of item ids")

    def env_ok(x) -> bool:
        return "env" not in x or (isinstance(x["env"], str) and len(x["env"]) <= MAX_ENV)
    nodes = m.get("nodes") if isinstance(m.get("nodes"), list) else None
    if nodes is None:
        P.append("model: no nodes list")
        nodes = []
    ids = set()
    for i, n in enumerate(nodes):
        if not isinstance(n, dict):
            P.append(f"node {i}: not an object")
            continue
        nid = n.get("id")
        if not nid:
            P.append(f"node {i}: no id")
            continue
        extra = sorted(str(k) for k in n if k not in NODE_KEYS)
        if extra:
            P.append(f"node {safe(nid, 60)}: keys that are not part of an item: {safe(', '.join(extra))}")
        if nid in ids:
            P.append(f"node {safe(nid, 60)}: duplicate id")
        ids.add(nid)
        for k in ("label", "kind") if ext_in else ("label", "kind", "source"):      # an external copy carries no sources
            if not n.get(k):
                P.append(f"node {safe(nid, 60)}: no {k}")
        if not ISO.match(str(n.get("verified", ""))):
            P.append(f"node {safe(nid, 60)}: verified must be a date as YYYY-MM-DD")
        if n.get("level") not in LEVELS:
            P.append(f"node {safe(nid, 60)}: level '{safe(n.get('level'), 40)}' is not one of {sorted(LEVELS)}")
        if n.get("state", "") not in STATES:
            P.append(f"node {safe(nid, 60)}: state '{safe(n.get('state'), 40)}' is not done, partial or missing")
        bad = [v for v in (n.get("views") or []) if v not in VIEW_NAMES]
        if bad:
            P.append(f"node {safe(nid, 60)}: unknown view {safe(bad, 80)}, use {VIEW_NAMES}")
        if not env_ok(n):
            P.append(f"node {safe(nid, 60)}: env is a short name such as an environment, at most {MAX_ENV} characters")
    for i, e in enumerate(m.get("edges") if isinstance(m.get("edges"), list) else []):
        if not isinstance(e, dict):
            P.append(f"edge {i}: not an object")
            continue
        tag = f"edge {i} ({safe(e.get('from'), 40)} > {safe(e.get('to'), 40)})"
        if any(k not in EDGE_KEYS for k in e):
            P.append(f"{tag}: keys that are not part of a link")
        for end in ("from", "to"):
            if e.get(end) not in ids:
                P.append(f"{tag}: {end} is not a node")
        if not e.get("kind"):
            P.append(f"{tag}: no kind")
        if e.get("level") not in LEVELS:
            P.append(f"{tag}: no valid level")
        if not e.get("source") and not ext_in:
            P.append(f"{tag}: no source")
        if not ISO.match(str(e.get("verified", ""))):
            P.append(f"{tag}: verified must be a date as YYYY-MM-DD")
        bad = [v for v in (e.get("views") or []) if v not in VIEW_NAMES]
        if bad:
            P.append(f"{tag}: unknown view {safe(bad, 80)}")
        if not env_ok(e):
            P.append(f"{tag}: env is a short name such as an environment, at most {MAX_ENV} characters")
    for i, d in enumerate(m.get("drift") if isinstance(m.get("drift"), list) else []):
        if not isinstance(d, dict):
            P.append(f"drift {i}: not an object")
            continue
        tag = f"drift {i} '{safe(d.get('what'), 60)}'"
        if any(k not in DRIFT_KEYS for k in d):
            P.append(f"{tag}: keys that are not part of a drift row")
        if d.get("kind") not in DRIFT_KINDS:
            P.append(f"{tag}: kind is not one of {sorted(DRIFT_KINDS)}")
        for k in ("what", "one_side", "other_side", "source_one", "source_other"):
            if not d.get(k):
                P.append(f"{tag}: no {k} (a drift row is a fact with two sides and two sources)")
    for i, u in enumerate(m.get("units") if isinstance(m.get("units"), list) else []):
        if not isinstance(u, dict) or not (u.get("id") and u.get("label") and u.get("state")):
            P.append(f"unit {i}: needs id, label and state")
            continue
        if any(k not in UNIT_KEYS for k in u):
            P.append(f"unit {safe(u['id'], 60)}: keys that are not part of a unit")
        if not isinstance(u["state"], str) or u["state"] not in UNIT_STATES:
            P.append(f"unit {safe(u['id'], 60)}: state is exactly one of {', '.join(UNIT_STATES)}")
        for k in ("start", "end", "due"):
            if u.get(k) and not ISO.match(str(u[k])):
                P.append(f"unit {safe(u['id'], 60)}: {k} must be a date as YYYY-MM-DD")
        check_unit(u, P)
    if "theme" in m:
        check_theme(m["theme"], P)
    if "links" in m:
        check_links(m["links"], P)
    sc = m.get("security_counts")
    if sc is not None:
        def total_ok(c):
            return c == "not read" or (isinstance(c, int) and not isinstance(c, bool) and 0 <= c <= 100000)
        if not (isinstance(sc, dict) and all(k in COUNT_KEYS for k in sc) and ISO.match(str(sc.get("date", "")))
                and total_ok(sc.get("findings_open", "not read")) and total_ok(sc.get("alerts_open", "not read"))):
            P.append("model: security_counts holds a date, findings_open and alerts_open, each a whole number or the words "
                     "\"not read\", and nothing else: no split by severity, no detail. A zero is written only when something was read")
    secrets_walk(m, "model", P)
    return P


def validate_restricted(r) -> list[str]:
    P: list[str] = []
    if not isinstance(r, dict):
        return ["the restricted file is not an object"]
    for key in ("signals", "findings", "not_checked", "checked", "link_hosts"):
        if key in r and not isinstance(r[key], list):
            P.append(f"restricted: {key} must be a list")
    check_signals(r.get("signals") if isinstance(r.get("signals"), list) else [], P, "restricted")
    check_findings(r.get("findings") if isinstance(r.get("findings"), list) else [], P, "restricted")
    done = {a for a in (r.get("checked") if isinstance(r.get("checked"), list) else []) if isinstance(a, str)}
    rows = [x for x in (r.get("not_checked") if isinstance(r.get("not_checked"), list) else []) if isinstance(x, dict)]
    if any(not str(x.get("why", "")).strip() for x in rows):
        P.append("restricted: every area in not_checked says why")
    skipped = {x.get("area") for x in rows}
    stray = sorted(str(a) for a in (done | skipped) if a not in AREAS)
    if stray:
        P.append(f"restricted: not one of the ten areas: {safe(', '.join(stray))}")
    missing = [a for a in AREAS if a not in done and a not in skipped]
    if missing:
        P.append("restricted: every one of the ten areas is either in checked or in not_checked, with its reason. "
                 f"Missing: {', '.join(missing)}. An area left out reads as a clean bill")
    if not isinstance(r.get("signals_sources_read"), list):
        P.append("restricted: signals_sources_read lists the alert sources read in this run; an empty list means none was, "
                 "and the page then says so instead of showing zero")
    secrets_walk(r, "restricted", P)
    return P


def in_vcs_tree(path: Path) -> bool:
    """Inside a working copy of any version control system, or inside a bare git repository."""
    p = path.resolve()
    for d in [p.parent, *p.parent.parents]:
        if any((d / mk).exists() for mk in VCS_MARKERS) or ((d / "HEAD").is_file() and (d / "objects").is_dir() and (d / "refs").is_dir()):
            return True
    return False


def external(m: dict, facts: list, include: list[str] | None = None) -> tuple[dict, list]:
    """The copy for an outside reader, built from an allowlist: what is not named here does not leave.
    Open tier only (code, delivery); an internal-tier view is added only when the owner names it."""
    allowed = EXT_VIEWS + [v for v in (include or []) if v in EXT_OPTIONAL]
    kept, new_id, extra = [], {}, link_views(m)
    for n in m.get("nodes", []):
        views = [v for v in resolved_views(n, extra) if v in allowed]
        if n.get("kind") in ("secret-ref", "domain") or not views:
            continue
        new_id[n["id"]] = f"n{len(kept) + 1}"
        out = {k: n[k] for k in EXT_NODE if k in n}
        out.update(id=new_id[n["id"]], views=views)
        kept.append(out)
    edges = []
    for e in m.get("edges", []):
        if e.get("from") not in new_id or e.get("to") not in new_id:
            continue
        ev = [v for v in (e.get("views") or allowed) if v in allowed]
        if not ev:
            continue
        out = {k: e[k] for k in EXT_EDGE if k in e}
        out.update({"from": new_id[e["from"]], "to": new_id[e["to"]], "views": ev})
        edges.append(out)
    labels = {k: v for k, v in (m.get("labels") or {}).items() if k in LABEL_KEYS}
    lang = m.get("lang", "en")
    out_m = {"product": m.get("product"), "generated": m.get("generated"), "external": True, "external_views": allowed,
             "lang": lang if re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})?", str(lang)) else "en", "labels": labels,
             "lead": [v for v in m.get("lead", []) if v in allowed],
             "not_applicable": {v: "" for v in (m.get("not_applicable") or {}) if v in allowed},      # which views, never why
             "nodes": kept, "edges": edges,
             "units": [ext_unit(u) for u in m.get("units", []) if isinstance(u, dict)],
             "drift_count": m["drift_count"] if isinstance(m.get("drift_count"), int) else len(m.get("drift", [])),
             "read_count": m["read_count"] if isinstance(m.get("read_count"), int) else len(m.get("sources_read", [])),
             "not_read_count": m["not_read_count"] if isinstance(m.get("not_read_count"), int) else len(m.get("sources_not_read", []))}
    theme = m.get("theme")
    if isinstance(theme, dict):                             # a skin holds no fact about the system; its name may name a client
        out_m["theme"] = {k: theme[k] for k in sorted(THEME_KEYS - {"name"}) if k in theme}
    out_f = [{k: f[k] for k in EXT_FACT if k in f} for f in facts if isinstance(f, dict) and f.get("id") in EXT_FACT_IDS]
    return out_m, out_f


def ext_unit(u: dict) -> dict:
    """A unit of work as it may leave: what it is and how much changed. No range, no reference, no document, no source."""
    out = {k: u[k] for k in EXT_UNIT if k in u}
    if isinstance(out.get("stats"), dict):
        out["stats"] = {k: out["stats"][k] for k in STAT_KEYS if k in out["stats"]}
    return out


def embed(obj) -> str:
    """JSON that cannot close or open a tag inside the page, whatever the model holds."""
    s = json.dumps(obj, ensure_ascii=False)
    for a, b in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026"), (" ", "\\u2028"), (" ", "\\u2029")):
        s = s.replace(a, b)
    return s


# ---------------------------------------------------------------- other formats

def mm_label(s, n: int = 60) -> str:
    """Text for a quoted Mermaid label. Inside the quotes braces, brackets, parentheses and bars stay as they are.
    Taken out: backticks and line breaks, which would end the code block or the line. Written as entity codes, so
    that they still show: the double quote, angle brackets, and a literal that would read as a code or a directive."""
    t = re.sub(r"\s+", " ", str("" if s is None else s).replace("`", "")).strip()
    t = re.sub(r"#(?=\w+;)", "#35;", safe(t, n))
    t = t.replace('"', "#quot;").replace("<", "#lt;").replace(">", "#gt;")
    return re.sub(r"%(?=%\s*\{)", "#37;", t)


def select(m: dict, view: str, env: str | None = None, focus: str | None = None, depth: int = 1, by_label: bool = False):
    """The items and links of a view ("all": of the whole model), narrowed to one env (items with that env or with
    none) and to one item with what is within `depth` links of it. None when the item to focus on is not there."""
    if view == "all":
        nodes, edges = list(m.get("nodes", [])), list(m.get("edges", []))
    else:
        nodes, edges = view_members(m, view)
    if env is not None:
        nodes = [n for n in nodes if not n.get("env") or n["env"] == env]
        ids = {n["id"] for n in nodes}
        edges = [e for e in edges if e["from"] in ids and e["to"] in ids and (not e.get("env") or e["env"] == env)]
    if focus is not None:
        reach = {n["id"]: 0 for n in nodes if str(n.get("label") if by_label else n["id"]) == focus}
        if not reach:
            return None
        frontier = set(reach)
        for d in range(1, depth + 1):
            nxt = set()
            for e in edges:
                for a, b in ((e["from"], e["to"]), (e["to"], e["from"])):
                    if a in frontier and b not in reach:
                        nxt.add(b)
            if not nxt:
                break
            for b in nxt:
                reach[b] = d
            frontier = nxt
        nodes = [n for n in nodes if n["id"] in reach]
        edges = [e for e in edges if e["from"] in reach and e["to"] in reach]
    return nodes, edges


def mermaid(nodes: list, edges: list, view: str, direction: str = "LR") -> str:
    if not nodes:
        return f"%% nothing in the model for the view '{view}'\n"
    name = {n["id"]: f"n{i}" for i, n in enumerate(nodes)}
    shape = {"datastore": '[("{}")]', "storage": '[("{}")]', "cache": '[("{}")]', "queue": '[["{}"]]',
             "external": '(["{}"])', "domain": '>"{}"]', "entity": '[/"{}"/]'}
    out = [f"flowchart {direction}"]
    groups: dict[str, list[dict]] = {}
    for n in nodes:
        groups.setdefault(str(n.get("group") or ""), []).append(n)
    for g, members in groups.items():
        pad, title = "  ", mm_label(g)
        if title:
            out.append(f'  subgraph g{len(out)}["{title}"]')
            pad = "    "
        for n in members:
            kind = n.get("kind") if isinstance(n.get("kind"), str) else ""
            text = mm_label(n.get("label")) or mm_label(kind) or "item"          # never an empty label
            out.append(pad + name[n["id"]] + shape.get(kind, '["{}"]').format(text))
        if title:
            out.append("  end")
    for e in edges:
        arrow = "-.->" if e.get("level") in ("planned", "unknown") else "-->"
        text = mm_label(e.get("label")) or mm_label(e.get("kind"))
        out.append(f"  {name[e['from']]} {arrow}" + (f'|"{text}"|' if text else "") + f" {name[e['to']]}")
    out += ["  classDef observed stroke-width:3px", "  classDef planned stroke-dasharray:6 4", "  classDef unknown stroke-dasharray:2 3"]
    for lv in ("observed", "planned", "unknown"):
        ids = [name[n["id"]] for n in nodes if n.get("level") == lv]
        if ids:
            out.append(f"  class {','.join(ids)} {lv}")
    return "\n".join(out) + "\n"


def md(s, n: int = 200) -> str:
    """Text for a Markdown cell: nothing in it can become a link, an image, markup or a new row."""
    t = re.sub(r"\s+", " ", safe("" if s is None else s, n))
    if re.search(r"://|\bwww\.", t, re.I):                 # a bare address would be linked by the host: show it as code
        return "`" + t.replace("`", "'").replace("|", "/") + "`"
    return re.sub(r"([\\`*_{}\[\]()<>#!|~])", r"\\\1", t)


def md_table(heads: list[str], rows: list[list[str]]) -> list[str]:
    """Rows of a Markdown table. Every cell has already been through md()."""
    return ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)] + ["| " + " | ".join(r) + " |" for r in rows]


def table_md(m: dict, nodes: list, view: str) -> str:
    """The items of a view as a Markdown table. An external copy has no env and no note, so it prints neither."""
    if not nodes:
        return f"Nothing in the model for the view '{view}'.\n"
    cols = [("Item", "label"), ("Kind", "kind"), ("Level", "level"), ("State", "state")]
    if not m.get("external"):
        cols += [("Env", "env"), ("Note", "note")]
    return "\n".join(md_table([c[0] for c in cols], [[md(n.get(c[1])) for c in cols] for n in nodes])) + "\n"


def closed_units(m: dict) -> list[dict]:
    """The closed units, oldest first by the date each closed (then by the date it started, then as written). The page does the same."""
    rows = [(str(u.get("end") or u.get("start") or ""), i, u) for i, u in enumerate(m.get("units", []))
            if isinstance(u, dict) and u.get("state") == "closed"]
    return [u for _, _, u in sorted(rows, key=lambda r: (r[0] == "", r[0], r[1]))]


def units_md(m: dict) -> str:
    """The units of work as a Markdown table: what each is, where it stands and what it was about."""
    units = [u for u in m.get("units", []) if isinstance(u, dict)]
    if not units:
        return "No units of work in the model.\n"
    rows = [[md(u.get("label")), md(u.get("kind")), md(u.get("state")), md(u.get("start")),
             md(u.get("end") or (f"due {u.get('due')}" if u.get("due") else "")),
             "late" if unit_late(u, m.get("generated")) else "", md(u.get("summary"), 300)] for u in units]
    return "\n".join(md_table(["Unit", "Kind", "State", "Start", "End or due", "Late", "Summary"], rows)) + "\n"


def summary(m: dict, facts: list) -> str:
    lv = {k: sum(1 for n in m.get("nodes", []) if n.get("level") == k) for k in ("observed", "declared", "planned", "unknown")}
    by = {f.get("id"): f for f in facts}
    L = [f"**{md(m.get('product'))}: system at {md(m.get('generated'))}**", "",
         "| | |", "|---|---|",
         f"| Items and links | {len(m.get('nodes', []))} and {len(m.get('edges', []))} |",
         "| Evidence | " + ", ".join(f"{v} {k}" for k, v in lv.items()) + " |"]
    for fid in ("last_commit", "commits", "lines_code", "languages", "last_tag"):
        if fid in by:
            L.append(f"| {md(by[fid].get('label'))} | {md(by[fid].get('value'))}{' (estimate)' if by[fid].get('heuristic') else ''} |")
    # the last three closed units with what each was about, then what is open among the last three written
    units = [u for u in m.get("units", []) if isinstance(u, dict)]
    recent = closed_units(m)[-3:]
    for u in recent + [u for u in units[-3:] if u.get("state") != "closed"]:
        when = f", {u.get('end')}" if u.get("end") else (f", due {u.get('due')}" if u.get("due") else "")
        about = f": {md(u.get('summary'), 300)}" if u.get("summary") and u.get("state") == "closed" else ""
        L.append(f"| {md(u.get('label'))} | {md(u.get('state'))}{md(when)}{', late' if unit_late(u, m.get('generated')) else ''}{about} |")
    sc = m.get("security_counts")
    if sc and not m.get("external"):
        L.append(f"| Security, reviewed {md(sc.get('date'))} | findings open: {md(sc.get('findings_open', 'not read'))}; "
                 f"alerts open: {md(sc.get('alerts_open', 'not read'))} |")
    elif not m.get("external"):
        L.append("| Security | not reviewed |")
    L.append(f"| Drift rows | {m.get('drift_count', len(m.get('drift', [])))} |")
    if m.get("external"):
        L.append(f"| Resources not read | {m.get('not_read_count', 0)} |")
    else:
        nr = [s.get("resource", "") for s in m.get("sources_not_read", []) if isinstance(s, dict)]
        if nr:
            L.append("| Not read | " + md(", ".join(nr)) + " |")
    return "\n".join(L) + "\n"


def diff_md(old: dict, new: dict) -> str:
    """What changed between an older model and this one, as a Markdown list. Items are matched by id (between two
    external copies, whose ids are counters, by kind and label), links by the labels of their ends and their kind,
    units by id, drift rows by kind and what. Two external copies carry no drift row, so only their count is compared."""
    ext = new.get("external") is True

    def items(m: dict) -> dict:
        out, seen = {}, {}
        for n in m.get("nodes", []):
            if ext:
                base = (str(n.get("kind")), str(n.get("label")))
                seen[base] = seen.get(base, 0) + 1
                out[base + (seen[base],)] = n
            else:
                out[str(n["id"])] = n
        return out

    def links(m: dict) -> dict:
        label = {n["id"]: str(n.get("label")) for n in m.get("nodes", [])}
        c: dict = {}
        for e in m.get("edges", []):
            k = (label.get(e.get("from"), ""), str(e.get("kind")), label.get(e.get("to"), ""))
            c[k] = c.get(k, 0) + 1
        return c

    def lab(x: dict) -> str:
        return md(x.get("label"))

    L: list[str] = []
    a, b = items(old), items(new)
    for k in sorted(k for k in b if k not in a):
        L.append(f"- Item added: {lab(b[k])} ({md(b[k].get('kind'))}, {md(b[k].get('level'))})")
    for k in sorted(k for k in a if k not in b):
        L.append(f"- Item removed: {lab(a[k])} ({md(a[k].get('kind'))})")
    both = sorted(k for k in b if k in a)
    for k in both:
        if a[k].get("level") != b[k].get("level"):
            L.append(f"- Level changed: {lab(b[k])}, {md(a[k].get('level'))} to {md(b[k].get('level'))}")
    for k in both:
        if (a[k].get("state") or "") != (b[k].get("state") or ""):
            L.append(f"- State changed: {lab(b[k])}, {md(a[k].get('state') or 'not judged')} to {md(b[k].get('state') or 'not judged')}")
    la, lb = links(old), links(new)
    for word, sign in (("added", 1), ("removed", -1)):
        for k in sorted(set(la) | set(lb)):
            d = (lb.get(k, 0) - la.get(k, 0)) * sign
            if d > 0:
                L.append(f"- Link {word}: {md(k[0])} {md(k[1])} {md(k[2])}" + (f" ({d} links)" if d > 1 else ""))
    ua = {str(u.get("id")): u for u in old.get("units", []) if isinstance(u, dict)}
    ub = {str(u.get("id")): u for u in new.get("units", []) if isinstance(u, dict)}
    for k in sorted(k for k in ub if k not in ua):
        L.append(f"- Unit added: {lab(ub[k])} ({md(ub[k].get('state'))}{', late' if unit_late(ub[k], new.get('generated')) else ''})")
    for k in sorted(k for k in ua if k not in ub):
        L.append(f"- Unit removed: {lab(ua[k])}")
    for k in sorted(k for k in ub if k in ua):
        if ua[k].get("state") != ub[k].get("state"):
            L.append(f"- Unit state changed: {lab(ub[k])}, {md(ua[k].get('state'))} to {md(ub[k].get('state'))}")
        if unit_late(ub[k], new.get("generated")) and not unit_late(ua[k], old.get("generated")):
            L.append(f"- Unit became late: {lab(ub[k])}, due {md(ub[k].get('due'))}")
    if ext:
        da, db = old.get("drift_count", 0), new.get("drift_count", 0)
        if da != db:
            L.append(f"- Drift rows: {md(da)} to {md(db)}")
    else:
        da = {(str(d.get("kind")), str(d.get("what"))) for d in old.get("drift", []) if isinstance(d, dict)}
        db = {(str(d.get("kind")), str(d.get("what"))) for d in new.get("drift", []) if isinstance(d, dict)}
        L += [f"- Drift opened: {md(k[0])}, {md(k[1])}" for k in sorted(db - da)]
        L += [f"- Drift closed: {md(k[0])}, {md(k[1])}" for k in sorted(da - db)]
    head = f"**{md(new.get('product'))}: what changed from {md(old.get('generated'))} to {md(new.get('generated'))}**"
    return "\n".join([head, ""] + (L or ["- No change in items, links, units or drift rows."])) + "\n"


CMP_FIELDS = ("level", "state", "source", "verified", "env")
LEVEL_RANK = {"observed": 3, "declared": 2, "planned": 1, "unknown": 0}
CMP_MAX = 2000


def compare(old: dict, new: dict, old_facts: list | None, new_facts: list) -> dict:
    """What changed between the previous model and this one, as data for the page: rows, never sentences. Items are
    matched by id (between two external copies, whose ids are counters, by kind and label), links by their two ends
    and their kind, units by id, drift rows by kind and what. A change names its field with the value before and
    after. An item whose only change is its verification date is listed and not marked: a model read again moves
    every date. Security is two totals and nothing else; two external copies carry neither a total nor a drift
    row, so only the count of drift rows is compared. Figures are compared only when the previous figures are given."""
    ext = new.get("external") is True

    def txt(v, n: int = 200):
        return "" if v is None else v if isinstance(v, (int, float)) and not isinstance(v, bool) else safe(v if isinstance(v, str) else json.dumps(v), n)

    def keyed(m: dict) -> dict:                             # node id -> what it is matched by
        out, seen = {}, {}
        for n in m.get("nodes", []):
            if ext:
                base = (str(n.get("kind")), str(n.get("label")))
                seen[base] = seen.get(base, 0) + 1
                out[n["id"]] = base + (seen[base],)
            else:
                out[n["id"]] = n["id"]
        return out

    def delta(x: dict, y: dict) -> list:
        return [[f, txt(x.get(f) or ""), txt(y.get(f) or "")] for f in CMP_FIELDS if (x.get(f) or "") != (y.get(f) or "")]

    def what(n: dict) -> dict:
        return {"label": txt(n.get("label"), 160), "kind": txt(n.get("kind"), 60), "level": txt(n.get("level"), 20)}

    def changed(row: dict, x: dict, y: dict, ch: list) -> dict:
        row.update(c="changed", ch=ch, mark=any(c[0] != "verified" for c in ch))
        if LEVEL_RANK.get(y.get("level"), -1) < LEVEL_RANK.get(x.get("level"), -1):
            row["drop"] = True
        return row

    ka, kb = keyed(old), keyed(new)
    a = {ka[n["id"]]: n for n in old.get("nodes", [])}
    b = {kb[n["id"]]: n for n in new.get("nodes", [])}
    items = [dict(what(n), c="added", id=n["id"]) for k, n in b.items() if k not in a]
    items += [dict(what(n), c="removed") for k, n in a.items() if k not in b]
    both = [changed(dict(what(n), id=n["id"]), a[k], n, delta(a[k], n)) for k, n in b.items() if k in a and delta(a[k], n)]
    items += sorted(both, key=lambda r: not r["mark"])

    def ends(m: dict, keys: dict) -> dict:
        label = {n["id"]: txt(n.get("label"), 160) for n in m.get("nodes", [])}
        out, seen = {}, {}
        for e in m.get("edges", []):
            base = (keys.get(e.get("from")), str(e.get("kind")), keys.get(e.get("to")))
            seen[base] = seen.get(base, 0) + 1
            out[base + (seen[base],)] = (e, {"from": label.get(e.get("from"), ""), "kind": txt(e.get("kind"), 60), "to": label.get(e.get("to"), "")})
        return out

    la, lb = ends(old, ka), ends(new, kb)
    links = [dict(w, c="added", level=txt(e.get("level"), 20)) for k, (e, w) in lb.items() if k not in la]
    links += [dict(w, c="removed", level=txt(e.get("level"), 20)) for k, (e, w) in la.items() if k not in lb]
    both = [changed(dict(w), la[k][0], e, delta(la[k][0], e)) for k, (e, w) in lb.items() if k in la and delta(la[k][0], e)]
    links += sorted(both, key=lambda r: not r["mark"])

    ua = {str(u.get("id")): u for u in old.get("units", []) if isinstance(u, dict)}
    ub = {str(u.get("id")): u for u in new.get("units", []) if isinstance(u, dict)}
    units = []
    for k, u in ub.items():
        row = {"id": u.get("id"), "label": txt(u.get("label"), 160)}
        if k not in ua:
            units.append(dict(row, c="closed" if u.get("state") == "closed" else "opened", to=txt(u.get("state"), 20), **{"from": ""}))
            continue
        if ua[k].get("state") != u.get("state"):
            units.append(dict(row, c="closed" if u.get("state") == "closed" else "state", to=txt(u.get("state"), 20), **{"from": txt(ua[k].get("state"), 20)}))
        if unit_late(u, new.get("generated")) and not unit_late(ua[k], old.get("generated")):
            units.append(dict(row, c="late", to="due " + txt(u.get("due"), 10), **{"from": ""}))
    units += [{"label": txt(u.get("label"), 160), "c": "removed", "from": txt(u.get("state"), 20), "to": ""} for k, u in ua.items() if k not in ub]

    out = {"from": txt(old.get("generated"), 10), "to": txt(new.get("generated"), 10),
           "items": items[:CMP_MAX], "links": links[:CMP_MAX], "units": units[:CMP_MAX], "drift": [], "security": [], "figures": None}
    if ext:
        da, db = old.get("drift_count", 0), new.get("drift_count", 0)
        if da != db:
            out["drift_count"] = [txt(da), txt(db)]
    else:
        da = {(str(d.get("kind")), str(d.get("what"))) for d in old.get("drift", []) if isinstance(d, dict)}
        db = {(str(d.get("kind")), str(d.get("what"))) for d in new.get("drift", []) if isinstance(d, dict)}
        out["drift"] = ([{"c": "opened", "kind": txt(k[0], 40), "what": txt(k[1], 300)} for k in sorted(db - da)]
                        + [{"c": "closed", "kind": txt(k[0], 40), "what": txt(k[1], 300)} for k in sorted(da - db)])[:CMP_MAX]

        def total(m: dict, k: str):                         # a total, "not read", or that no review is recorded: nothing else exists to compare
            sc = m.get("security_counts")
            return txt(sc.get(k, "not read")) if isinstance(sc, dict) else "not reviewed"
        for k, name in (("findings_open", "findings open"), ("alerts_open", "alerts open")):
            if total(old, k) != total(new, k):
                out["security"].append({"what": name, "from": total(old, k), "to": total(new, k)})
    if old_facts is not None:
        was = {f["id"]: f for f in old_facts if isinstance(f, dict) and isinstance(f.get("id"), str)}
        out["figures"] = [{"id": txt(f["id"], 60), "label": txt(f.get("label") or f["id"], 160), "from": txt(was[f["id"]]["value"]),
                           "to": txt(f["value"]), "from_date": txt(was[f["id"]].get("date"), 10), "to_date": txt(f.get("date"), 10)}
                          for f in new_facts if isinstance(f, dict) and isinstance(f.get("id"), str) and f["id"] in was
                          and "value" in f and "value" in was[f["id"]] and was[f["id"]]["value"] != f["value"]][:CMP_MAX]
    return out


def compare_line(c: dict) -> str:
    """The comparison in one line, for the run that built the page: counts only."""
    def n(rows: list, kind: str) -> int:
        return len([r for r in rows if r.get("c") == kind])
    it, lk, un, dr = c["items"], c["links"], c["units"], c["drift"]
    again = len([r for r in it if r.get("c") == "changed" and not r.get("mark")])
    parts = [f"items +{n(it, 'added')} -{n(it, 'removed')} ~{n(it, 'changed') - again}" + (f" ({again} verified again and nothing else)" if again else ""),
             f"links +{n(lk, 'added')} -{n(lk, 'removed')} ~{len([r for r in lk if r.get('c') == 'changed' and r.get('mark')])}",
             f"levels dropped {len([r for r in it + lk if r.get('drop')])}",
             f"units opened {n(un, 'opened')} closed {n(un, 'closed')} late {n(un, 'late')}",
             f"drift rows {c['drift_count'][0]} to {c['drift_count'][1]}" if "drift_count" in c else f"drift opened {n(dr, 'opened')} closed {n(dr, 'closed')}"]
    parts += [f"{safe(r['what'], 20)} {safe(r['from'], 12)} to {safe(r['to'], 12)}" for r in c["security"]]
    parts.append("figures not compared" if c["figures"] is None else f"figures moved {len(c['figures'])}")
    return f"compared with the model of {safe(c['from'], 10)}: " + ", ".join(parts)


CLOSED = re.compile(r"(fixed|closed|resolved|dismissed|done)", re.I)       # the page reads a state the same way


def open_findings(r: dict) -> list:
    return [f for f in r.get("findings") or [] if isinstance(f, dict)
            and not CLOSED.fullmatch(str(f.get("state") or "open")) and (f.get("state") or "open") != "accepted"]


def open_alerts(r: dict) -> list:
    return [s for s in r.get("signals") or [] if isinstance(s, dict) and not CLOSED.fullmatch(str(s.get("state") or ""))]


def by_severity(rows: list) -> str:
    c = {k: 0 for k in SEVERITIES}
    other = 0
    for x in rows:
        s = str(x.get("severity") or "").lower()
        if s in c:
            c[s] += 1
        else:
            other += 1
    return ", ".join(f"{k} {v}" for k, v in c.items()) + (f", other scale {other}" if other else "")


def posture_md(m: dict, r: dict) -> str:
    """The security posture for an outside copy: what was looked at and how many are open. No text of any finding."""
    done = {a for a in r.get("checked") or [] if isinstance(a, str)}
    checked = [a for a in AREAS if a in done]
    skipped = [x for x in r.get("not_checked") or [] if isinstance(x, dict)]
    L = [f"**{md(m.get('product'))}: security posture at {md(r.get('generated') or m.get('generated'))}**", "",
         "Read-only review: not a penetration test, not an audit. Counts only: the findings and the alerts stay in the internal dossier.", ""]
    L += md_table(["", ""], [
        ["Areas checked", f"{len(checked)} of {len(AREAS)}: {md(', '.join(checked) or 'none')}"],
        ["Areas not checked", str(len(skipped))],
        ["Open findings, by severity", by_severity(open_findings(r)) if checked else "not read: no area was checked in this run"],
        ["Open alerts, by severity", by_severity(open_alerts(r)) if r.get("signals_sources_read") else "not read"]])
    if skipped:
        L += ["", *md_table(["Area not checked", "Why"], [[md(x.get("area")), md(x.get("why"), MAX_STR)] for x in skipped])]
    L += ["", "A count says how many are open among what was read, not that the product is safe."]
    return "\n".join(L) + "\n"


def findings_md(m: dict, r: dict) -> str:
    """The register in full, for the internal dossier: findings, areas not checked, alerts."""
    def cell(v) -> str:
        return md(v, MAX_STR)

    def link(x: dict) -> str:                               # the same rule as the page: confirmed, and on a host the owner listed
        u = x.get("link")
        hit = re.match(r"https://([a-z0-9.-]+)(?:/|\Z)", u, re.I) if isinstance(u, str) else None
        hosts = [str(h).lower() for h in r.get("link_hosts") or []]
        return cell(u) if hit and x.get("confirmed_at_source") is True and hit.group(1).lower() in hosts else ""

    def rank(x: dict) -> int:
        return SEVERITIES.index(x.get("severity")) if x.get("severity") in SEVERITIES else len(SEVERITIES)

    fs = sorted((f for f in r.get("findings") or [] if isinstance(f, dict)), key=rank)
    sg = [s for s in r.get("signals") or [] if isinstance(s, dict)]
    checked = [a for a in r.get("checked") or [] if isinstance(a, str)]
    skipped = [x for x in r.get("not_checked") or [] if isinstance(x, dict)]
    srcs = [s for s in r.get("signals_sources_read") or [] if isinstance(s, str)]
    L = [f"**{md(m.get('product'))}: security register at {md(r.get('generated') or m.get('generated'))}**", "",
         "Internal. Read-only review: not a penetration test, not an audit. Keep this out of every repository.", "",
         "**Findings**", ""]
    if fs:
        keys = ("id", "severity", "area", "what", "evidence", "basis", "remedy", "owner", "due", "first_seen")
        L += md_table(["Id", "Severity", "Area", "What", "Evidence", "Basis", "Remedy", "Owner", "Due", "First seen", "State"],
                      [[cell(f.get(k)) for k in keys] + [cell(f.get("state") or "open")] for f in fs])
    else:
        L.append("No findings recorded in the areas checked. This is not a clean bill: see what was not checked." if checked
                 else "Findings: not read. No area was checked in this run.")
    L += ["", "**Areas checked, and not checked**", "", "Checked: " + (md(", ".join(checked), MAX_STR) or "none")]
    if skipped:
        L += ["", *md_table(["Area", "Why", "Would need"], [[cell(x.get("area")), cell(x.get("why")), cell(x.get("would_need"))] for x in skipped])]
    L += ["", "**Alerts**", ""]
    if sg:
        keys = ("severity", "kind", "target", "source", "first_seen", "last_seen", "state")
        L += md_table(["Severity", "Kind", "Target", "Read from", "First seen", "Last seen", "State", "Confirmed at source", "Reference", "Link"],
                      [[cell(s.get(k)) for k in keys] + ["yes" if s.get("confirmed_at_source") is True else "no", cell(s.get("id")), link(s)] for s in sg])
    else:
        L.append("No alert open at the sources read: " + md(", ".join(srcs), MAX_STR) + "." if srcs
                 else "Alerts: not read. No alert source was reached in this run, so nothing can be said about them.")
    return "\n".join(L) + "\n"


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
/* Tokens. One neutral ramp (graphite; warm and ink for a product that asks), one accent, six family colours that
   mean a kind of thing, two semantic colours. Spacing on a 4px grid. Surfaces never carry a hue. */
:root{--font:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
--mono:ui-monospace,"SF Mono",SFMono-Regular,Menlo,Consolas,monospace;
--ease:cubic-bezier(0.22,1,0.36,1);--r-tag:6px;--r-ctl:8px;--r-card:12px;--r-panel:16px;
--sb:#0f0f10;--bg:#141415;--card:#19191b;--raised:#232325;--canvas:#0f0f10;--txc:237,237,237;--tx:#ededed;--tx2:#a1a1a6;--tx3:#85858b;
--accent:#c6f24e;--accent-on:#141415;--accent-ink:#c6f24e;
--k-code:#9d8cff;--k-compute:#5aa9ff;--k-data:#4cc38a;--k-ext:#f2b33d;--k-deliv:#35c7b5;--k-net:#f472a8;
--pos:#4cc38a;--neg:#e5484d;--s-high:#f08a3c;--s-medium:#e0b23c;
--sh-s:none;--sh-f:none;--scrim:rgba(0,0,0,.56);--dot-a:.1;
--line:rgba(var(--txc),.08);--line2:rgba(var(--txc),.16);--hover:rgba(var(--txc),.05);--dot:rgba(var(--txc),var(--dot-a));
--sb-on:var(--raised);--k-other:var(--tx3);--s-critical:var(--neg);--s-low:var(--tx3);color-scheme:dark}
html[data-neutral="warm"]{--sb:#12110f;--bg:#161513;--card:#1c1a18;--raised:#262421;--canvas:#12110f;--txc:239,233,222;--tx:#efe9de;--tx2:#aaa398;--tx3:#8a847a}
html[data-neutral="ink"]{--sb:#07080d;--bg:#0b0d14;--card:#11141c;--raised:#1a1e28;--canvas:#07080d;--txc:238,240,245;--tx:#eef0f5;--tx2:#a3a9b8;--tx3:#7a8296}
html[data-theme="light"]{--sb:#fafafa;--bg:#fafafa;--card:#ffffff;--raised:#f4f4f5;--canvas:#f4f4f5;--txc:23,23,23;--tx:#171717;--tx2:#525252;--tx3:#737373;
--accent-on:#171717;--accent-ink:#4d7c0f;
--k-code:#5b47d6;--k-compute:#1d6fd1;--k-data:#15803d;--k-ext:#a16207;--k-deliv:#0f766e;--k-net:#be185d;
--pos:#16a34a;--neg:#dc2626;--s-high:#c2571a;--s-medium:#a16207;
--sh-s:0 1px 2px rgba(0,0,0,.05);--sh-f:0 8px 24px rgba(0,0,0,.06);--scrim:rgba(23,23,23,.28);--dot-a:.16;--sb-on:var(--card);color-scheme:light}
html[data-theme="light"][data-neutral="warm"]{--sb:#f7f4ee;--bg:#f7f4ee;--card:#fdfbf7;--raised:#efe9df;--canvas:#efe9df;--txc:31,27,22;--tx:#1f1b16;--tx2:#5e554a;--tx3:#7b7266}
html[data-theme="light"][data-neutral="ink"]{--sb:#f5f7fa;--bg:#f5f7fa;--card:#ffffff;--raised:#eceff4;--canvas:#eceff4;--txc:17,24,39;--tx:#111827;--tx2:#4b5565;--tx3:#6b7487}

*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;font:400 14px/20px var(--font);color:var(--tx);background:var(--bg);font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}
h1,h2,h3,p,ul,ol,dl,dd,dt{margin:0}
ul,ol{padding:0;list-style:none}
button,input{font:inherit;color:inherit}
button{cursor:pointer}
a{color:inherit}
[hidden]{display:none!important}
:focus:not(:focus-visible){outline:none}
:focus-visible{outline:2px solid var(--accent-ink);outline-offset:2px}
.i{flex:none;fill:none;stroke:currentColor;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}
.m{font:400 12px/16px var(--mono);color:var(--tx3)}
kbd{display:inline-flex;align-items:center;justify-content:center;min-width:20px;height:20px;padding:0 4px;border:1px solid var(--line2);border-bottom-width:2px;border-radius:4px;background:var(--raised);font:400 12px/1 var(--mono);color:var(--tx2)}

/* the evidence stroke: four levels, four line styles. Beside every mention of a level, and on nothing else */
.ss{flex:none;width:20px;height:8px;overflow:visible}
.ss line{stroke:currentColor;stroke-width:1.25}
.ss.observed line{stroke-width:3}
.ss.planned line{stroke-dasharray:4 3}
.ss.unknown line{stroke-width:1.75;stroke-dasharray:.1 3.6;stroke-linecap:round}
.lv{display:inline-flex;align-items:center;gap:8px;white-space:nowrap}
.lv .ss{color:var(--tx2)}

/* shell */
.app{display:grid;grid-template-columns:248px minmax(0,1fr);min-height:100vh}
.sb{position:sticky;top:0;height:100vh;display:flex;flex-direction:column;padding:16px 8px 8px;background:var(--sb);border-right:1px solid var(--line);overflow-y:auto;z-index:30}
.brand{display:flex;align-items:center;min-height:24px;padding:0 8px}
.brand b{font-size:16px;line-height:24px;font-weight:500;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sb-meta{padding:4px 8px 0;font:400 12px/16px var(--mono);color:var(--tx3)}
.nav{flex:1;min-height:0}
.grp{margin-top:24px}
.grp-l{padding:0 8px;margin-bottom:8px;font-size:12px;line-height:16px;color:var(--tx3)}
.nv{position:relative;display:flex;align-items:center;gap:8px;width:100%;height:32px;margin-top:2px;padding:0 8px;border:1px solid transparent;border-radius:var(--r-ctl);background:none;color:var(--tx2);font-size:13px;line-height:20px;text-align:left;
 transition:background-color 140ms var(--ease),color 140ms var(--ease),border-color 140ms var(--ease),opacity 140ms var(--ease)}
.nv .i{color:var(--tx3);transition:color 140ms var(--ease)}
.nv .nm{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.nv .ct{font:400 12px/16px var(--mono);color:var(--tx3)}
.nv.zero{opacity:.5}
.nv:hover{background:var(--hover);color:var(--tx);opacity:1}
.nv[aria-current="page"]{background:var(--sb-on);border-color:var(--line);color:var(--tx);opacity:1;box-shadow:var(--sh-s)}
.nv[aria-current="page"] .i{color:var(--tx)}
.nv[aria-current="page"]::before{content:"";position:absolute;left:-1px;top:8px;bottom:8px;width:2px;border-radius:1px;background:var(--accent-ink)}
.sb-foot{display:flex;flex-direction:column;gap:8px;margin-top:16px}
.hint{display:flex;align-items:center;gap:8px;width:100%;height:32px;padding:0 8px;border:1px solid var(--line);border-radius:var(--r-ctl);background:none;color:var(--tx3);font-size:13px;
 transition:background-color 140ms var(--ease),color 140ms var(--ease),border-color 140ms var(--ease)}
.hint span{flex:1;text-align:left}
.hint:hover{background:var(--hover);color:var(--tx);border-color:var(--line2)}
.seg{display:flex;gap:2px;padding:2px;border:1px solid var(--line);border-radius:var(--r-ctl)}
.seg button{flex:1;display:flex;align-items:center;justify-content:center;gap:8px;height:26px;padding:0 4px;border:0;border-radius:6px;background:none;color:var(--tx3);font-size:12px;line-height:16px;
 transition:background-color 140ms var(--ease),color 140ms var(--ease)}
.seg button:hover{color:var(--tx)}
.seg button[aria-pressed="true"]{background:var(--raised);color:var(--tx)}
.mw{min-width:0;display:flex;flex-direction:column}
main{flex:1;width:100%;max-width:1480px;margin:0 auto;padding:32px 32px 48px}
.foot{width:100%;max-width:1480px;margin:0 auto;padding:0 32px 32px;color:var(--tx3);font-size:12px;line-height:16px}
.ns{padding:32px;color:var(--tx2)}
section[data-v]{display:none}
section[data-v].on{display:block}

/* type and blocks */
.vh{margin-bottom:24px}
h1{font-size:28px;line-height:32px;font-weight:500;overflow-wrap:anywhere}
.vh .sub{margin-top:8px;max-width:96ch;color:var(--tx2)}
h2{font-size:16px;line-height:24px;font-weight:500}
h3{font-size:14px;line-height:20px;font-weight:500}
.blk{margin-top:32px}
.blk > h2{margin-bottom:12px}
.sub{color:var(--tx2);font-size:13px;line-height:20px}
.strip{display:flex;flex-wrap:wrap;gap:8px 24px;margin-top:16px;font-size:13px;line-height:20px;color:var(--tx2)}
.strip .lv b{font:500 13px/20px var(--mono);color:var(--tx)}
.strip .nr{color:var(--tx3)}
.card{min-width:0;padding:20px;border:1px solid var(--line);border-radius:var(--r-card);background:var(--card);box-shadow:var(--sh-s)}
.ch{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:4px 16px;margin-bottom:16px}
.src{margin-top:12px;font:400 12px/16px var(--mono);color:var(--tx3);overflow-wrap:anywhere}
.row{display:grid;gap:16px;margin-top:16px}
.r21{grid-template-columns:minmax(0,2fr) minmax(0,1fr)}
.r3{grid-template-columns:repeat(3,minmax(0,1fr))}
.r2{grid-template-columns:repeat(2,minmax(0,1fr))}
.r1{grid-template-columns:minmax(0,1fr)}
.r3 > .sp2{grid-column:span 2}
.r3 > .sp3{grid-column:1 / -1}
.empty{max-width:88ch;padding:20px;border:1px solid var(--line);border-radius:var(--r-card);background:var(--card);color:var(--tx2)}
.calm{display:flex;align-items:center;color:var(--tx3);font-size:13px;line-height:20px}
.tag{display:inline-flex;align-items:center;height:20px;padding:0 8px;border:1px solid var(--line2);border-radius:var(--r-tag);font-size:12px;line-height:16px;color:var(--tx2);white-space:nowrap}
.tag.late{color:var(--neg)}
.tag.cur{border-color:transparent;background:var(--accent);color:var(--accent-on)}

/* stat cards: a label, a figure, what it compares to */
.stats{display:grid;grid-template-columns:repeat(var(--cols,4),minmax(0,1fr));gap:12px}
.stat{display:flex;flex-direction:column;min-height:112px;padding:16px 20px}
.stat.w2{grid-column:span 2}
.stat .l{display:flex;align-items:baseline;justify-content:space-between;gap:8px;font-size:13px;line-height:20px;color:var(--tx2)}
.stat .l span::first-letter,.kv dt::first-letter{text-transform:uppercase}
.stat .l span{display:inline-block}
.stat .n{margin-top:8px;font:500 28px/32px var(--mono);overflow-wrap:anywhere}
.stat .n.s{font-size:16px;line-height:24px;padding:4px 0}
.stat .n.key{color:var(--accent-ink)}
.stat .n.neg{color:var(--neg)}
.stat .d{margin-top:auto;padding-top:8px;font:400 12px/16px var(--mono);color:var(--tx3)}
.nw{white-space:nowrap}
/* delivery performance: four figures that open in the panel; the word proxy is a quiet tag */
.vh + .blk{margin-top:0}
.blk + .lead,.blk + .tools{margin-top:32px}
.stat.pk{cursor:pointer;transition:border-color 140ms var(--ease),background-color 140ms var(--ease)}
.stat.pk:hover{border-color:var(--line2)}
.stat.pk.sel{background:var(--raised);box-shadow:inset 2px 0 0 var(--accent-ink)}
.stat .n small{margin-left:6px;font-size:14px;line-height:20px;font-weight:400;color:var(--tx2)}
.stat.pk .d{flex:1;display:flex;flex-direction:column;margin-top:0}
.stat.pk .d > div + div{margin-top:2px}
.stat.pk .d .wh{margin-bottom:8px;font-family:var(--font);color:var(--tx2);display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}
.stat.pk .d .wh + div{margin-top:auto}
.tag.pxy{height:18px;padding:0 6px;font:400 11px/16px var(--mono);color:var(--tx3)}
.cin{display:block;color:var(--tx2)}
.cin::first-letter{text-transform:uppercase}
/* what changed since the previous model: a dot for what came, a ring for what went, a diamond for what changed */
.cg{display:inline-flex;align-items:center;gap:8px;white-space:nowrap}
.cg::before{content:"";flex:none;width:8px;height:8px;border-radius:50%;background:var(--tx3)}
.cg.added::before{background:var(--pos)}
.cg.removed::before{background:var(--neg)}
.cg.closed::before{background:none;border:1.5px solid var(--tx3)}
.cg.changed::before{width:7px;height:7px;border-radius:1px;background:none;border:1.5px solid var(--tx2);transform:rotate(45deg)}
.cg.late{color:var(--neg)}
.cg.late::before{background:var(--neg)}
.dn,.dn.lv .ss{color:var(--neg)}
.cgn .add{color:var(--pos)}
.cgn .rem{color:var(--neg)}
.cgn .z{color:var(--tx3)}
.cgn + .d{font-family:var(--font)}
.cgm rect{fill:var(--card);stroke:var(--tx);stroke-width:1.5}
.cgm .dt{fill:var(--tx)}
.cgm.added circle{fill:var(--pos);stroke:var(--canvas);stroke-width:1.5}
.cgm.added path{fill:none;stroke:var(--canvas);stroke-width:1.75;stroke-linecap:round}
.lg .cgm{flex:none;overflow:visible}
.ms{display:inline-flex;align-items:center;gap:8px;white-space:nowrap}
.ms svg{flex:none;overflow:visible}
.ms.off{color:var(--tx3)}

/* controls */
.tools{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-bottom:12px}
.tools .sub{margin-left:4px}
.field{position:relative;display:inline-flex}
.field .i{position:absolute;left:8px;top:8px;color:var(--tx3);pointer-events:none}
.in{width:280px;max-width:100%;height:32px;padding:0 12px 0 32px;border:1px solid var(--line);border-radius:var(--r-ctl);background:var(--card);font-size:13px;line-height:20px;
 transition:border-color 140ms var(--ease),background-color 140ms var(--ease)}
.in::placeholder{color:var(--tx3);opacity:1}
.in:hover{border-color:var(--line2)}
.in::-webkit-search-cancel-button{-webkit-appearance:none}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;height:32px;padding:0 12px;border:1px solid var(--line);border-radius:var(--r-ctl);background:var(--card);color:var(--tx2);font-size:13px;line-height:20px;white-space:nowrap;
 transition:background-color 140ms var(--ease),color 140ms var(--ease),border-color 140ms var(--ease),transform 120ms var(--ease)}
.btn:hover{background:var(--raised);color:var(--tx)}
.btn:active{transform:scale(.98)}
.btn[aria-pressed="true"]{background:var(--raised);border-color:var(--line2);color:var(--tx);box-shadow:inset 0 -2px 0 var(--accent-ink)}
.tb{padding:0;border:0;border-radius:4px;background:none;font-weight:500;text-align:left;text-decoration:underline;text-decoration-color:transparent;text-underline-offset:3px;transition:text-decoration-color 140ms var(--ease)}
.tb:hover{text-decoration-color:var(--tx3)}
a.xl{display:inline-flex;align-items:center;gap:4px;padding-bottom:1px;border-bottom:1px solid var(--line2);font-size:12px;line-height:16px;color:var(--tx2);text-decoration:none;overflow-wrap:anywhere;
 transition:color 140ms var(--ease),border-color 140ms var(--ease)}
a.xl:hover{color:var(--tx);border-color:var(--tx3)}
a.xl .i{color:var(--tx3)}
.xls{display:flex;flex-wrap:wrap;gap:8px 16px;margin-top:12px}

/* charts: a muted grid, mono labels, one accent */
.cv{display:block;width:100%;height:100%;overflow:visible}
.cv text{font-family:var(--mono);font-size:12px;fill:var(--tx3)}
.cv .gl{stroke:var(--line);stroke-width:1;shape-rendering:crispEdges}
.cv .ax{stroke:var(--line2);stroke-width:1;shape-rendering:crispEdges}
.cv .now{stroke:var(--tx3);stroke-width:1;shape-rendering:crispEdges}
.cv text.nowt{fill:var(--tx2)}
.cv .ov{fill:transparent;cursor:crosshair}
.cv .xh{stroke:var(--tx3);stroke-width:1;shape-rendering:crispEdges;opacity:0;transition:opacity 120ms var(--ease);pointer-events:none}
.cv .xh.on{opacity:1}
.cv .xd{opacity:0;transition:opacity 120ms var(--ease);pointer-events:none}
.cv .xd.on{opacity:1}
.cv .xd rect{fill:var(--raised);stroke:var(--line2)}
.cv .xd text{fill:var(--tx)}
.cv .zs{fill:rgba(var(--txc),.07);stroke:var(--line2);pointer-events:none}
.track{position:relative;height:var(--h,320px)}
.track .cv{position:absolute;left:0;top:0}
.track.calm{height:auto}
.lead{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);grid-template-rows:auto 1fr;gap:16px;margin-top:16px}
.lead > .hist{grid-column:1;grid-row:1}
.lead > .latest{grid-column:2;grid-row:1 / span 2}
.lead > .evid{grid-column:1;grid-row:2}
.lead.solo{grid-template-columns:minmax(0,1fr)}
.mk{cursor:pointer}
.mk .st{stroke:var(--tx3);stroke-width:1.5}
.mk .hd{fill:var(--tx2);stroke:var(--card);stroke-width:1.5;transition:stroke 120ms var(--ease)}
.mk text{fill:var(--tx2)}
.mk .rg{fill:none;stroke:var(--accent-ink);stroke-width:1.5;opacity:0;transition:opacity 160ms var(--ease)}
.mk .hz{fill:none;stroke-width:1.5}
.mk.latest .st{stroke:var(--accent-ink)}
.mk.latest .hd{fill:var(--accent);stroke:var(--accent-ink);stroke-width:1.25}
.mk.latest text{fill:var(--tx)}
.mk.progress .hd{fill:var(--card);stroke:var(--accent-ink);stroke-width:2}
.mk.progress .hz{stroke:var(--accent-ink)}
.mk.planned .hd{fill:var(--card);stroke:var(--tx3);stroke-width:1.5;stroke-dasharray:3 3}
.mk.planned .hz{stroke:var(--tx3);stroke-dasharray:4 4}
.mk.closed.late .hd{fill:var(--neg)}
.mk.progress.late .hd,.mk.planned.late .hd{stroke:var(--neg)}
.mk.latest.late .hd{stroke:var(--neg);stroke-width:2}
.mk .hz.over{stroke:var(--neg);stroke-dasharray:none}
.mk.hot .hd{stroke:var(--tx);stroke-width:2}
.mk.hot text{fill:var(--tx)}
.mk.sel .rg{opacity:1}
.keys{display:flex;flex-wrap:wrap;align-items:center;gap:4px 16px;font-size:12px;line-height:16px;color:var(--tx3)}
.keys span{display:inline-flex;align-items:center;gap:8px}
.keys svg{flex:none;overflow:visible}
.keys .closed,.ms .closed{fill:var(--tx2)}
.keys .latest{fill:var(--accent);stroke:var(--accent-ink);stroke-width:1.25}
.keys .progress,.ms .progress{fill:none;stroke:var(--accent-ink);stroke-width:2}
.keys .planned,.ms .planned{fill:none;stroke:var(--tx3);stroke-width:1.5;stroke-dasharray:3 3}
.keys .late{fill:var(--neg)}
.tl .u{stroke-width:1.5}
.tl .u.closed{fill:var(--tx3);stroke:var(--tx3)}
.tl .u.progress{fill:var(--accent);stroke:var(--accent-ink)}
.tl .u.planned{fill:transparent;stroke:var(--tx3);stroke-dasharray:4 3}
.tl .late{fill:var(--neg)}
.tl text.nm{font-family:var(--font);font-size:13px;fill:var(--tx2)}
.tl .rowhit{fill:transparent;cursor:pointer}
.tl g:hover text.nm,.tl g.sel text.nm{fill:var(--tx)}
.tl g.sel .u{stroke:var(--accent-ink)}
.act{position:relative;flex:1;min-height:176px}
.actc{display:flex;flex-direction:column}
.act .cv{position:absolute;left:0;top:0}
.act .b{fill:var(--k-code);opacity:.5;transition:opacity 120ms var(--ease)}
.act .b.last{opacity:.9}
.act .b.hot{opacity:1}
.act .avg{stroke:var(--tx2);stroke-width:1;shape-rendering:crispEdges}
.act text.avgt{fill:var(--tx);paint-order:stroke;stroke:var(--card);stroke-width:4px;stroke-linejoin:round}

/* lists */
.log > li{padding:16px 0;border-top:1px solid var(--line)}
.log > li:first-child{padding-top:0;border-top:0}
.log > li:last-child{padding-bottom:0}
.log .t{display:flex;flex-wrap:wrap;align-items:baseline;gap:0 8px}
.log .t .tb{flex:1 1 auto;overflow-wrap:break-word}
.log .t .m{white-space:nowrap}
.log p{margin-top:4px;font-size:13px;line-height:20px;color:var(--tx2);display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden}
.hl{margin-top:8px}
.hl li{position:relative;padding-left:16px;font-size:13px;line-height:20px;color:var(--tx2)}
.hl li::before{content:"";position:absolute;left:2px;top:9px;width:6px;height:2px;border-radius:1px;background:var(--tx3)}
.rk li{padding:4px 0 8px}
.rk li:last-child{padding-bottom:0}
.rk .r{display:flex;align-items:baseline;gap:12px;font-size:13px;line-height:20px}
.rk .l{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--tx2)}
.rk .v{font:400 12px/20px var(--mono);color:var(--tx);white-space:nowrap}
.rk .b{height:2px;margin-top:4px;border-radius:1px;background:var(--line)}
.rk .b i{display:block;height:100%;border-radius:1px;background:var(--tx3);transform-origin:left center}
.rk.t-code .b i{background:var(--k-code)}
.rk.t-ext .b i{background:var(--k-ext)}
.rk.t-data .b i{background:var(--k-data)}
.rk.t-deliv .b i{background:var(--k-deliv)}
.rk.t-hot .b i{background:var(--s-high)}
.rk .one i{background:var(--neg)}
.rk .one .v{color:var(--neg)}
.rk .critical i{background:var(--s-critical)}
.rk .high i{background:var(--s-high)}
.rk .medium i{background:var(--s-medium)}
.rk .low i{background:var(--s-low)}
.att{padding:4px 0}
.att li + li{border-top:1px solid var(--line)}
.att .a{display:flex;align-items:center;gap:12px;width:100%;min-height:44px;padding:8px 20px;border:0;background:none;text-align:left;font-size:13px;line-height:20px;color:var(--tx);transition:background-color 140ms var(--ease)}
.att button.a:hover{background:var(--hover)}
.att .a > .i{color:var(--tx3)}
.att .w{flex:1;min-width:0;overflow-wrap:anywhere}
.att .w small{display:block;font-size:12px;line-height:16px;color:var(--tx3)}
.att .w::first-letter{text-transform:uppercase}
.att .m{white-space:nowrap}
.att .go{color:var(--tx3)}

/* evidence block */
.ev{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:32px;align-items:start}
.evbar{display:flex;gap:2px;height:12px}
.evbar i{display:block;min-width:4px;border-radius:2px}
.evbar .observed{background:var(--tx)}
.evbar .declared{background:var(--tx3)}
.evbar .planned{border:1px dashed var(--tx3)}
.evbar .unknown{border:1px dotted var(--tx3)}
.evk{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin-top:16px}
.evk b{display:block;font:500 20px/24px var(--mono)}
.evk .lv{margin-top:4px;font-size:13px;color:var(--tx2)}
.evk .m{display:block;margin-top:4px}
.kv{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px 24px}
.kv dt{font-size:12px;line-height:16px;color:var(--tx3)}
.kv dd{margin-top:4px;font:400 14px/20px var(--mono);overflow-wrap:anywhere}
.ev-n{margin-top:16px;padding-top:16px;border-top:1px solid var(--line);font-size:13px;line-height:20px;color:var(--tx2)}

/* tables: header, hover, selection and focus each read apart */
.tw{overflow-x:auto;border:1px solid var(--line);border-radius:var(--r-card);background:var(--card);box-shadow:var(--sh-s)}
table{width:100%;min-width:min(1120px,calc(var(--tc,6) * 104px));border-collapse:collapse;font-size:13px;line-height:20px}
th,td{padding:8px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th:first-child,td:first-child{padding-left:20px}
th:last-child,td:last-child{padding-right:20px}
tbody tr:last-child td{border-bottom:0}
th{font-size:12px;font-weight:400;color:var(--tx3);white-space:nowrap}
th[aria-sort]{cursor:pointer;user-select:none;transition:color 140ms var(--ease)}
th[aria-sort]:hover,th[aria-sort="ascending"],th[aria-sort="descending"]{color:var(--tx)}
th[aria-sort]::after{content:"";display:inline-block;width:0;height:0;margin-left:4px;border:4px solid transparent;vertical-align:middle}
th[aria-sort="ascending"]::after{border-bottom-color:currentColor;transform:translateY(-2px)}
th[aria-sort="descending"]::after{border-top-color:currentColor;transform:translateY(2px)}
tbody tr{transition:background-color 120ms var(--ease)}
tbody tr:hover{background:var(--hover)}
tr.pk{cursor:pointer}
tr.sel,tr.sel:hover{background:var(--raised);box-shadow:inset 2px 0 0 var(--accent-ink)}
tr:focus-visible{outline-offset:-2px}
td.src{font:400 12px/20px var(--mono);color:var(--tx2);overflow-wrap:break-word}
td.nw,td a.xl{white-space:nowrap}
td.wd{min-width:208px}
td.wd2{min-width:176px}
td.el{max-width:240px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
td.num{font-family:var(--mono);white-space:nowrap}
.count{margin-bottom:8px}
.sev{display:inline-flex;align-items:center;gap:8px;white-space:nowrap}
.sev::before{content:"";width:8px;height:8px;border-radius:2px;background:var(--s-low)}
.sev.critical::before{background:var(--s-critical)}
.sev.high::before{background:var(--s-high)}
.sev.medium::before{background:var(--s-medium)}
.pb{min-width:88px;height:4px;margin-top:8px;border-radius:2px;background:rgba(var(--txc),.1);overflow:hidden}
.pb i{display:block;height:100%;border-radius:2px;background:var(--accent);transform-origin:left center}
html[data-theme="light"] .pb i{background:var(--accent-ink)}
details.figs{border:1px solid var(--line);border-radius:var(--r-card);background:var(--card);box-shadow:var(--sh-s)}
details.figs summary{display:flex;align-items:center;gap:8px;padding:12px 20px;font-weight:500;cursor:pointer;list-style:none;border-radius:var(--r-card)}
details.figs summary::-webkit-details-marker{display:none}
details.figs summary .i{color:var(--tx3);transition:transform 160ms var(--ease)}
details.figs[open] summary .i{transform:rotate(90deg)}
details.figs .fn{padding:0 20px 12px}
details.figs .tw{border:0;border-top:1px solid var(--line);border-radius:0 0 var(--r-card) var(--r-card);box-shadow:none}

/* the map: a drafting sheet with a dot grid; a node is a neutral card with a family stripe and its level as the outline */
.mapbox{position:relative;overflow:hidden;border:1px solid var(--line);border-radius:var(--r-card);background-color:var(--canvas);background-image:radial-gradient(circle,var(--dot) 1px,transparent 1.4px);background-size:16px 16px;cursor:grab;touch-action:pan-y pinch-zoom;
 transition:background-position 220ms var(--ease),background-size 220ms var(--ease)}
.mapbox > svg{display:block;width:100%;height:320px}
.mapbox.drag{cursor:grabbing}
.vp{transition:transform 220ms var(--ease)}
.mapbox.now,.mapbox.now .vp{transition:none}
.mapctl{position:absolute;right:12px;bottom:12px;display:flex;gap:2px;padding:4px;border:1px solid var(--line);border-radius:var(--r-card);background:var(--card);box-shadow:var(--sh-f);cursor:default}
.mapctl .btn{min-width:28px;height:28px;padding:0 8px;border:0;background:none;font-size:12px}
.mapctl .btn:hover{background:var(--raised)}
.node{cursor:pointer;transition:opacity 160ms var(--ease)}
.node .bx{fill:var(--card)}
.node .ol{fill:none;stroke:var(--tx3);stroke-width:1.25;transition:stroke 140ms var(--ease)}
.node.observed .ol{stroke-width:2.5}
.node.planned .ol{stroke-dasharray:6 4}
.node.unknown .ol{stroke-width:1.75;stroke-dasharray:.1 4;stroke-linecap:round}
.node .sp{fill:var(--k)}
.node .ic{fill:none;stroke:var(--k);stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}
.node .t{font-family:var(--font);font-size:13px;font-weight:500;fill:var(--tx)}
.node .k{font-family:var(--mono);font-size:11px;fill:var(--tx3)}
.node .pd rect{fill:var(--tx)}
.node .pd text{font:500 11px var(--mono);fill:var(--bg)}
.fam-code{--k:var(--k-code)}.fam-compute{--k:var(--k-compute)}.fam-data{--k:var(--k-data)}.fam-ext{--k:var(--k-ext)}.fam-deliv{--k:var(--k-deliv)}.fam-net{--k:var(--k-net)}.fam-other{--k:var(--k-other)}
.node.dim{opacity:.16}.edge.dim{opacity:.07}.el.dim{opacity:.1}
.node.fade{opacity:.5}.edge.fade{opacity:.3}.el.fade{opacity:.35}
.node.nb .ol,.node.hot .ol{stroke:var(--tx)}
.node.sel .ol{stroke:var(--accent-ink)}
.node:focus-visible{outline:none}
.node:focus-visible .ol{stroke:var(--accent-ink)}
.edge{fill:none;stroke:var(--tx3);stroke-width:1.25;stroke-opacity:.8;transition:opacity 160ms var(--ease),stroke 140ms var(--ease)}
.edge.k-data{stroke:var(--k-data)}
.edge.k-async{stroke-dasharray:8 3 1.5 3}
.edge.planned,.edge.unknown{stroke-dasharray:5 4;stroke-linecap:butt}
.edge.hl{stroke:var(--tx);stroke-opacity:1;stroke-width:1.75}
.edge.on{stroke:var(--accent-ink);stroke-opacity:1;stroke-width:1.75}
.arrow{fill:var(--tx3);fill:context-stroke}
.el{font-family:var(--mono);font-size:11px;fill:var(--tx2);text-anchor:middle;paint-order:stroke;stroke:var(--canvas);stroke-width:4px;stroke-linejoin:round;pointer-events:none;transition:opacity 160ms var(--ease)}
.legend{display:flex;flex-wrap:wrap;align-items:center;gap:4px;margin-top:12px;font-size:12px;line-height:16px;color:var(--tx2)}
.lg{display:inline-flex;align-items:center;gap:8px;height:28px;padding:0 8px;border:1px solid transparent;border-radius:var(--r-ctl);background:none;font-size:12px;line-height:16px;color:var(--tx2);white-space:nowrap}
button.lg{transition:background-color 140ms var(--ease),color 140ms var(--ease),border-color 140ms var(--ease)}
button.lg:hover{background:var(--hover);color:var(--tx)}
button.lg[aria-pressed="true"]{background:var(--raised);border-color:var(--line2);color:var(--tx);box-shadow:inset 0 -2px 0 var(--accent-ink)}
.lg .i{color:var(--k)}
.lg .ss{color:var(--tx2)}
.lg .ln{flex:none;overflow:visible}
.lg .ln line{stroke:var(--tx3);stroke-width:1.5}
.lg .ln.data line{stroke:var(--k-data)}
.lg .ln.async line{stroke-dasharray:8 3 1.5 3}
.lg .ln.dash line{stroke-dasharray:5 4}
.lsep{width:1px;height:16px;margin:0 8px;background:var(--line2)}
.pdl{padding:2px 4px;border-radius:4px;background:var(--tx);color:var(--bg);font:500 11px/1 var(--mono)}

/* releases and roadmap */
.card.flush{padding:0 20px}
.rel{display:grid;grid-template-columns:136px minmax(0,1fr);gap:0 24px;padding:20px 0;border-top:1px solid var(--line)}
.rel:first-child{border-top:0}
.rel .when b{display:block;font:500 14px/20px var(--mono);color:var(--tx);overflow-wrap:anywhere}
.rel.latest .when b{color:var(--accent-ink)}
.rel .when span{display:block;font:400 12px/16px var(--mono);color:var(--tx3);margin-top:4px}
.rel .t{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.rel .t .tb{font-size:14px;line-height:20px}
.rel p{margin-top:4px;max-width:80ch;color:var(--tx2)}
.rel .hl{max-width:80ch}
.sta{display:flex;flex-wrap:wrap;gap:4px 16px;margin-top:12px;font:400 12px/16px var(--mono);color:var(--tx3)}
.sta .add{color:var(--pos)}
.sta .rem{color:var(--neg)}
.since{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr) minmax(0,2fr);gap:32px;align-items:start}
.since .n{font:500 28px/32px var(--mono);margin-top:8px;overflow-wrap:anywhere}
.since .n.key{color:var(--accent-ink)}
.since .l{font-size:13px;line-height:20px;color:var(--tx2)}
.since .d{margin-top:8px}
.cols3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;align-items:start}
.col-h{display:flex;align-items:center;gap:8px;margin-bottom:12px;font-size:13px;line-height:20px;color:var(--tx2)}
.col-h svg{flex:none;overflow:visible}
.ucard{display:block;width:100%;padding:16px;cursor:pointer;transition:border-color 140ms var(--ease),background-color 140ms var(--ease)}
.ucard + .ucard{margin-top:8px}
.ucard:hover{border-color:var(--line2)}
.ucard.sel{background:var(--raised);box-shadow:inset 2px 0 0 var(--accent-ink)}
.ucard .t{display:flex;align-items:baseline;gap:8px}
.ucard .t b{flex:1;min-width:0;font-weight:500;overflow-wrap:anywhere}
.ucard p{margin-top:4px;font-size:13px;line-height:20px;color:var(--tx2)}
.ucard .when{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin-top:12px;font:400 12px/16px var(--mono);color:var(--tx3)}
.ucard .pg{display:flex;align-items:center;gap:12px;margin-top:12px}
.ucard .pg .pb{flex:1;margin-top:0}
.none{padding:16px;border:1px solid var(--line);border-radius:var(--r-card);color:var(--tx3);font-size:13px;line-height:20px}

/* the drawer: whatever is selected, in full */
.drawer{position:fixed;top:0;right:0;bottom:0;z-index:40;display:flex;flex-direction:column;width:360px;max-width:100vw;background:var(--card);border-left:1px solid var(--line2);box-shadow:var(--sh-f);
 transform:translateX(100%);visibility:hidden;transition:transform 240ms var(--ease),visibility 0s linear 240ms}
.drawer.open{transform:none;visibility:visible;transition:transform 240ms var(--ease)}
.dw-h{display:flex;align-items:flex-start;gap:12px;padding:20px 16px 16px 20px;border-bottom:1px solid var(--line)}
.dw-h .ti{flex:1;min-width:0}
.dw-h .ey{display:flex;align-items:center;gap:8px;font-size:12px;line-height:16px;color:var(--tx3)}
.dw-h .ey .i{color:var(--k,var(--tx3))}
.dw-h h2{margin-top:4px;overflow-wrap:anywhere}
.dw-x{width:28px;height:28px;padding:0;border:0;background:none}
.dw-b{flex:1;overflow-y:auto;padding:16px 20px 24px}
.dl{display:grid;grid-template-columns:104px minmax(0,1fr);gap:8px 12px;font-size:13px;line-height:20px}
.dl dt{color:var(--tx3);overflow-wrap:anywhere}
.dl dd{overflow-wrap:anywhere}
.dl dd.mo{font:400 12px/20px var(--mono)}
.dl dd a.xl{margin-top:4px}
.dw-s{margin-top:24px}
.dw-s > h3{margin-bottom:8px;font-size:12px;line-height:16px;font-weight:400;color:var(--tx3)}
.dw-s p{font-size:13px;line-height:20px;color:var(--tx2);overflow-wrap:anywhere}
.lk{display:flex;align-items:center;gap:8px;width:calc(100% + 16px);min-height:32px;margin:0 -8px;padding:4px 8px;border:0;border-radius:var(--r-ctl);background:none;text-align:left;font-size:13px;line-height:20px;transition:background-color 140ms var(--ease)}
.lk:hover{background:var(--hover)}
.lk .i{color:var(--tx3)}
.lk .w{flex:1;min-width:0;overflow-wrap:anywhere}
.lk .m{white-space:nowrap}
.also{display:flex;flex-wrap:wrap;gap:8px}

/* search over everything */
.scrim{position:fixed;top:0;right:0;bottom:0;left:0;z-index:50;background:var(--scrim)}
.pal{position:fixed;top:14vh;left:50%;z-index:60;width:560px;max-width:calc(100vw - 32px);margin-left:-280px;overflow:hidden;border:1px solid var(--line2);border-radius:var(--r-panel);background:var(--card);box-shadow:var(--sh-f);animation:pop 180ms var(--ease) both}
.pal .field{display:flex;border-bottom:1px solid var(--line)}
.pal .field .i{left:16px;top:16px}
.pal input{flex:1;min-width:0;height:48px;padding:0 16px 0 44px;border:0;background:none;font-size:16px;line-height:24px;outline:0}
.pal input::placeholder{color:var(--tx3);opacity:1}
.pal ul{max-height:352px;overflow-y:auto;padding:8px}
.pal li{display:flex;align-items:center;gap:8px;min-height:36px;padding:8px;border-radius:var(--r-ctl);cursor:pointer}
.pal li .i{color:var(--tx3)}
.pal li .w{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.pal li .m{white-space:nowrap}
.pal li[aria-selected="true"]{background:var(--raised);box-shadow:inset 2px 0 0 var(--accent-ink)}
.pal .nomatch{padding:16px;color:var(--tx3);cursor:default}
.pal .pf{display:flex;flex-wrap:wrap;gap:8px 16px;padding:8px 16px;border-top:1px solid var(--line);font-size:12px;line-height:20px;color:var(--tx3)}
.pal .pf span{display:inline-flex;align-items:center;gap:8px}
.tip{position:fixed;left:0;top:0;z-index:70;max-width:320px;padding:8px 12px;border:1px solid var(--line2);border-radius:var(--r-ctl);background:var(--raised);box-shadow:var(--sh-f);font-size:12px;line-height:16px;color:var(--tx2);pointer-events:none;
 opacity:0;transform:translateY(4px);transition:opacity 160ms var(--ease),transform 160ms var(--ease)}
.tip.on{opacity:1;transform:none}
.tip b{display:block;margin-bottom:2px;font-size:13px;line-height:20px;font-weight:500;color:var(--tx);overflow-wrap:anywhere}
.tip .m{display:block;color:var(--tx2)}
.tip .lv{margin-top:4px}
.tip .add{color:var(--pos)}
.tip .rem{color:var(--neg)}
.tip .neg{color:var(--neg)}

/* motion: one curve, one entrance per view, bars that grow. Nothing loops */
@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes pop{from{opacity:0;transform:translateY(-8px)}to{opacity:1;transform:none}}
@keyframes grow{from{transform:scaleX(0)}to{transform:none}}
section.enter > :nth-child(-n+6){animation:rise 360ms var(--ease) both}
section.enter > :nth-child(2){animation-delay:40ms}
section.enter > :nth-child(3){animation-delay:80ms}
section.enter > :nth-child(4){animation-delay:120ms}
section.enter > :nth-child(5){animation-delay:160ms}
section.enter > :nth-child(6){animation-delay:200ms}
section.enter .rk .b i,section.enter .pb i{animation:grow 480ms var(--ease) 120ms both}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}

@media (max-width:1240px){.stats.many{--cols:4!important}.stats.n5,.stats.n6{--cols:3!important}.stats.n5 > :first-child{grid-column:span 2}.r3{grid-template-columns:repeat(2,minmax(0,1fr))}.since{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.since > :last-child{grid-column:1/-1}}
@media (max-width:1180px){.lead{grid-template-columns:minmax(0,1fr)}.lead > .hist,.lead > .latest,.lead > .evid{grid-column:1;grid-row:auto}}
@media (max-width:1040px){.stats.many,.stats.n4{--cols:2!important}.stats.odd > :first-child{grid-column:span 2}.ev{grid-template-columns:minmax(0,1fr)}}
@media (max-width:900px){
 .app{display:block}
 .sb{position:sticky;height:auto;flex-direction:row;flex-wrap:wrap;align-items:center;gap:0 8px;padding:8px 16px 0;border-right:0;border-bottom:1px solid var(--line);overflow:visible}
 .sb-head{flex:1;min-width:0}
 .brand{padding:0}
 .sb-meta{display:none}
 .sb-foot{flex-direction:row;margin:0}
 .hint{width:32px;padding:0;justify-content:center}
 .hint span,.hint kbd{display:none}
 .seg button{flex:none;width:28px}
 .seg button span{display:none}
 .nav{order:3;flex:0 0 calc(100% + 32px);display:flex;gap:4px;margin:8px -16px 0;padding:0 16px 8px;overflow-x:auto;scrollbar-width:none}
 .nav::-webkit-scrollbar{display:none}
 .grp{display:contents}
 .grp-l{display:none}
 .nv{flex:none;width:auto;margin:0}
 .nv .nm{overflow:visible}
 .nv[aria-current="page"]::before{left:8px;right:8px;top:auto;bottom:-1px;width:auto;height:2px}
 main{padding:24px 16px 40px}
 .foot{padding:0 16px 24px}
 h1{font-size:24px;line-height:28px}
 .stats,.stats.many,.stats.n5,.stats.n6{--cols:2!important}
 .stat{min-height:104px;padding:16px}
 .stat .l{flex-wrap:wrap;gap:0 8px}
 .stat .n{font-size:24px;line-height:28px}
 .r21,.r2,.r3,.cols3,.since,.lead{grid-template-columns:minmax(0,1fr)}
 .r3 > .sp2,.r3 > .sp3{grid-column:auto}
 .drawer{width:100vw;border-left:0}
 .lead > .hist,.lead > .latest,.lead > .evid{grid-column:1;grid-row:auto}
 .since{gap:20px}
 .evk{grid-template-columns:repeat(2,minmax(0,1fr))}
 .rel{grid-template-columns:minmax(0,1fr)}
 .rel .when{display:flex;align-items:baseline;gap:12px;margin-bottom:8px}
 .rel .when span{margin-top:0}
 .in{width:100%}
 table{min-width:calc(var(--tc,6) * 128px)}
 .dk{display:none}
 .tools .field{flex:1 1 100%}
 .cols3 > div + div{margin-top:8px}
 .pal{top:8vh}
}
@media (max-width:592px){.pal{left:16px;margin-left:0}}

/* on paper: light, one column, one view per page, no control */
@media print{
 html,html[data-theme],html[data-neutral]{--sb:#fff!important;--bg:#fff!important;--card:#fff!important;--raised:#f4f4f5!important;--canvas:#fff!important;--txc:23,23,23!important;--tx:#171717!important;--tx2:#525252!important;--tx3:#737373!important;--sh-s:none!important;--sh-f:none!important;color-scheme:light}
 html[data-theme="dark"]{--accent-on:#171717;--accent-ink:#4d7c0f;--k-code:#5b47d6;--k-compute:#1d6fd1;--k-data:#15803d;--k-ext:#a16207;--k-deliv:#0f766e;--k-net:#be185d;--pos:#16a34a;--neg:#dc2626;--s-high:#c2571a;--s-medium:#a16207}
 .sb,.drawer,.pal,.scrim,.tip,.tools,.mapctl,.np{display:none!important}
 .app{display:block}
 main{max-width:none;padding:0}
 .foot{max-width:none;padding:16px 0 0}
 section[data-v]{display:block!important;break-before:page;page-break-before:always}
 section[data-v]:first-child{break-before:auto;page-break-before:auto}
 section.enter > *,section.enter .rk .b i,section.enter .pb i{animation:none!important}
 .row,.r21,.r2,.r3,.cols3,.ev,.since,.lead{display:block}
 .row > * + *,.cols3 > * + *,.ev > * + *,.since > * + *,.lead > * + *{margin-top:16px}
 .card,.rel,.ucard,.stat{break-inside:avoid}
 .stat.pk.sel{background:var(--card);box-shadow:none}
 .stats,.stats.many{--cols:4!important}
 .mapbox{overflow:visible;background-image:none}
 .mapbox > svg{height:auto!important;max-height:230mm}
 .vp{transition:none}
 .tw{overflow:visible}
 table{min-width:0!important;font-size:11px;line-height:16px}
 th,td{padding:4px 6px;overflow-wrap:anywhere}
 th:first-child,td:first-child{padding-left:8px}
 th:last-child,td:last-child{padding-right:8px}
 th,td.nw,td a.xl,.lv{white-space:normal}
 td.wd,td.wd2{min-width:0}
 td.src{font-size:11px;line-height:16px}
 td.el{max-width:none;white-space:normal}
 h2,h3,.ch{break-after:avoid}
 tr{break-inside:avoid}
}
</style>
</head>
<body>
<div class="app">
<aside class="sb" id="sb">
  <div class="sb-head"><div class="brand"><b id="pname"></b></div><div class="sb-meta" id="pmeta"></div></div>
  <nav class="nav" id="tabs" aria-label="Views"></nav>
  <div class="sb-foot" id="sbfoot"></div>
</aside>
<div class="mw">
  <main id="main"></main>
  <noscript><p class="ns">This page draws the system model with a script. Open it in a browser with scripts enabled, or read the model file beside it.</p></noscript>
  <footer class="foot" id="foot"></footer>
</div>
</div>
<aside class="drawer" id="drawer" aria-hidden="true"></aside>
<div class="scrim" id="scrim" hidden></div>
<div class="pal" id="pal" role="dialog" aria-modal="true" hidden></div>
<div class="tip" id="tip" role="tooltip" aria-hidden="true"></div>
<script id="model" type="application/json">__MODEL__</script>
<script id="cfg" type="application/json">__CFG__</script>
<script>
(function(){
"use strict";
var M = JSON.parse(document.getElementById("model").textContent);
var CFG = JSON.parse(document.getElementById("cfg").textContent);
var NS = "http://www.w3.org/2000/svg";
function arr(x){ return Array.isArray(x) ? x : []; }
function O(){ return Object.create(null); }                 /* a map keyed by model text: no inherited keys */
function own(o, k){ return o !== null && typeof o === "object" && Object.prototype.hasOwnProperty.call(o, k); }
var NODES = arr(M.nodes), EDGES = arr(M.edges), FACTS = arr(CFG.facts), RES = CFG.restricted;
var UNITS = arr(M.units).filter(function(u){ return u && typeof u === "object"; });
var SEV = ["critical","high","medium","low"], LEVELS = ["observed","declared","planned","unknown"];
var LABELS = M.labels || {}, NA = M.not_applicable || {}, LK = O();
(CFG.labelKeys || []).forEach(function(k){ LK[k] = 1; });
/* only the page's fixed words are translated; warnings and banners never are */
function T(s){ return LK[s] && own(LABELS, s) && typeof LABELS[s] === "string" ? LABELS[s] : s; }
var byId = O(); NODES.forEach(function(n){ byId[n.id] = n; });
var factBy = O(); FACTS.forEach(function(f){ if (f && f.id) factBy[f.id] = f; });
/* a second, older model: what changed since it was written was worked out when the page was built, and is rows of text */
var CMP = CFG.compare && typeof CFG.compare === "object" && !Array.isArray(CFG.compare) ? CFG.compare : null;
function rowsIn(x){ return arr(x).filter(function(r){ return r && typeof r === "object" && !Array.isArray(r); }); }
var CHG = O(), CHGROW = O(), SINCE = CMP ? String(CMP.from === undefined || CMP.from === null ? "" : CMP.from) : "";
if (CMP) rowsIn(CMP.items).forEach(function(r){                /* per item id: the mark it carries on a map, and the row that says what changed */
  if (r.id === undefined || r.id === null || (r.c !== "added" && r.c !== "changed")) return;
  CHGROW[r.id] = r; if (r.c === "added" || r.mark === true) CHG[r.id] = r.c;
});
var CLOSED = /^(fixed|closed|resolved|dismissed|done)$/i;
function sevOf(x){ var v = String(x || "").toLowerCase(); return SEV.indexOf(v) >= 0 ? v : "other"; }

/* the views, in the groups of the navigation: what is true now, what changed, the system, what is at risk */
var VIEWS = [
 ["overview","Overview","now"],["releases","Releases","change"],["roadmap","Roadmap","change"],
 ["code","Code","system"],["runtime","Runtime and infrastructure","system"],["network","Network","system"],
 ["data","Data","system"],["delivery","Delivery","system"],["third-parties","Third parties","system"],
 ["security","Security and alerts","risk"],["drift","Drift","risk"]];
var GROUPS = [["now","Now"],["change","Change"],["system","System"],["risk","Risk"]];
if (CMP) VIEWS.splice(3, 0, ["changes","Changes since","change"]);
function vTitle(v){ return T(v[1]) + (v[0] === "changes" ? " " + SINCE : ""); }
if (M.external){ var EV = arr(M.external_views); VIEWS = VIEWS.filter(function(v){ return v[2] === "now" || v[2] === "change" || EV.indexOf(v[0]) >= 0; }); }
VIEWS = VIEWS.filter(function(v){ return !own(NA, v[0]); });
var LEAD = arr(M.lead);
VIEWS.sort(function(a, b){                                 /* the lead views first, inside the system group only */
  function grp(v){ for (var i = 0; i < GROUPS.length; i++) if (GROUPS[i][0] === v[2]) return i; return 9; }
  function rank(v){ if (v[2] !== "system") return 0; var i = LEAD.indexOf(v[0]); return i >= 0 ? i : 100; }
  return grp(a) - grp(b) || rank(a) - rank(b);
});
var VIEW_NAME = O(); VIEWS.forEach(function(v){ VIEW_NAME[v[0]] = v[1]; });
var EMPTY = {
 code:"No packages or modules in the model. Run the facts script with --model, then read the code.",
 runtime:"No services, jobs or stores in the model: no infrastructure definitions were found in the repository and no platform was reached.",
 network:"No domains, gateways or routes in the model: nothing declares them in the repository and no platform was reached.",
 data:"No data stores or entities in the model",
 delivery:"No pipelines, registries or environments in the model",
 "third-parties":"No external services in the model. The code was not read for the services it calls, or it calls none."};
/* where an item appears when it names no view: one table, written once in the script that built this page */
var RULES = CFG.viewRules || {}, KIND_VIEWS = RULES.kind || {}, LINK_VIEWS = RULES.link || {};
var RULE_ORDER = arr(RULES.order), RULE_ELSE = Array.isArray(RULES["else"]) ? RULES["else"] : ["runtime"];
var linkViews = O();
EDGES.forEach(function(e){
  if (!e || typeof e.kind !== "string" || !own(LINK_VIEWS, e.kind)) return;
  [e.from, e.to].forEach(function(id){ (linkViews[id] = linkViews[id] || O())[LINK_VIEWS[e.kind]] = 1; });
});
var FAMILY = {repository:"code","package":"code",module:"code",service:"compute",job:"compute","function":"compute",
 client:"compute",gateway:"compute",datastore:"data",queue:"data",storage:"data",cache:"data",entity:"data",
 external:"ext",pipeline:"deliv",registry:"deliv",environment:"deliv",domain:"net",group:"other"};
var FAMILY_NAME = {code:"code",compute:"compute",data:"data",ext:"external",deliv:"delivery",net:"network",other:"other"};
var FAMILY_ICON = {code:"code",compute:"service",data:"datastore",ext:"external",deliv:"pipeline",net:"domain",other:"dot"};
/* how a link is drawn, by what it carries: data in the colour of the data family, asynchronous as a chain line.
   Planned and unknown stay dashed, whatever the kind */
var LINK_FAMILY = {reads:"data",writes:"data",publishes:"async",subscribes:"async","sends-to":"async"};
function linkFam(kind){ return own(LINK_FAMILY, kind) ? LINK_FAMILY[kind] : ""; }
function day(d){ var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(d || ""); return m ? Date.UTC(+m[1], +m[2] - 1, +m[3]) / 864e5 : null; }
function iso(d){ return new Date(d * 864e5).toISOString().slice(0, 10); }
function unitLate(u){                                      /* the late span of a unit of work as two day numbers, or null */
  var shape = /^\d{4}-\d{2}-\d{2}$/, due = u.due, to = u.state === "closed" ? u.end : M.generated;
  if (typeof due !== "string" || typeof to !== "string" || !shape.test(due) || !shape.test(to) || !(to > due)) return null;      /* compared as written, as the script does */
  return [day(due), day(to)];
}

function el(tag, attrs, text){
  var e = document.createElement(tag), k;
  for (k in (attrs||{})) e.setAttribute(k, attrs[k]);
  if (text !== undefined && text !== null) e.textContent = String(text);
  return e;
}
function sv(tag, attrs, text){
  var e = document.createElementNS(NS, tag), k;
  for (k in (attrs||{})) e.setAttribute(k, attrs[k]);
  if (text !== undefined && text !== null) e.textContent = String(text);
  return e;
}
/* children under a parent: a node as it is, anything else as text, nothing for an empty value */
function put(parent){
  for (var i = 1; i < arguments.length; i++){
    var c = arguments[i];
    if (c === null || c === undefined || c === "" || c === false) continue;
    parent.appendChild(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return parent;
}
function views(n){
  if (n.views && n.views.length) return n.views;
  var out = (own(KIND_VIEWS, n.kind) ? KIND_VIEWS[n.kind] : RULE_ELSE).slice(), mine = linkViews[n.id];
  if (mine) RULE_ORDER.forEach(function(v){ if (mine[v] && out.indexOf(v) < 0) out.push(v); });
  return out;
}
function fam(kind){ return own(FAMILY, kind) ? FAMILY[kind] : "other"; }
function count(list, key, norm){ var c = O(); list.forEach(function(x){ var v = norm ? norm(x[key]) : (x[key] || "unknown"); c[v] = (c[v]||0)+1; }); return c; }
function cut(s, n){ s = String(s||""); return s.length > n ? s.slice(0, n-1) + "…" : s; }
function name(id){ return byId[id] ? byId[id].label : id; }
function num(v){ return typeof v === "number" && isFinite(v) ? v : 0; }
function fmt(v){ return typeof v === "number" ? v.toLocaleString("en-US") : String(v); }
function short(v){ return v >= 1e6 ? +(v / 1e6).toFixed(1) + "M" : v >= 1e3 ? +(v / 1e3).toFixed(1) + "k" : String(v); }
/* the top of a scale: the next round value. quarter: one whose quarter is round too, for a square-root scale with a line at half height */
function niceTop(v, quarter){
  var p = Math.pow(10, Math.floor(Math.log(Math.max(1, v)) / Math.LN10)), k = Math.max(1, v) / p, steps = quarter ? [1, 1.2, 1.6, 2, 2.4, 4, 6, 8, 10] : [1, 1.2, 1.6, 2, 3, 4, 5, 6, 8, 10], i = 0;
  while (steps[i] < k - 1e-9) i++;
  return Math.round(steps[i] * p);
}
function valueText(v){ return v === undefined || v === null ? "" : Array.isArray(v) ? v.join(", ") : typeof v === "object" ? JSON.stringify(v) : String(v); }
function press(node, fn){                                  /* a click, and Enter or the space bar for the keyboard */
  node.addEventListener("click", fn);
  node.addEventListener("keydown", function(ev){ if (ev.target === node && (ev.key === "Enter" || ev.key === " ")){ ev.preventDefault(); fn(ev); } });
  return node;
}

/* ---- icons: one set, drawn here on a 16px grid, one stroke. Views, kinds of item, and the few the shell needs ---- */
var CYL = "M2.5 4.5c0-1.1 2.46-2 5.5-2s5.5.9 5.5 2-2.46 2-5.5 2-5.5-.9-5.5-2zM2.5 4.5v7c0 1.1 2.46 2 5.5 2s5.5-.9 5.5-2v-7M2.5 8c0 1.1 2.46 2 5.5 2s5.5-.9 5.5-2";
var GLOBE = "M8 2a6 6 0 1 0 0 12A6 6 0 0 0 8 2zM2 8h12M8 2c1.7 1.6 2.5 3.6 2.5 6s-.8 4.4-2.5 6c-1.7-1.6-2.5-3.6-2.5-6S6.3 3.6 8 2z";
var IC = {
 overview:"M2.5 2.5H7v6H2.5zM9 2.5h4.5V6H9zM9 8.5h4.5v5H9zM2.5 11H7v2.5H2.5z",
 releases:"M2.5 3.5v4.1a1 1 0 0 0 .3.7l5.4 5.4a1 1 0 0 0 1.4 0l4.1-4.1a1 1 0 0 0 0-1.4L8.3 2.8a1 1 0 0 0-.7-.3H3.5a1 1 0 0 0-1 1zM5.5 5.5h.01",
 roadmap:"M2.5 4h6M5.5 8h8M3.5 12h5",
 code:"M5.5 4.5L2 8l3.5 3.5M10.5 4.5L14 8l-3.5 3.5",
 runtime:"M2.5 3h11v4h-11zM2.5 9h11v4h-11zM5 5h.01M5 11h.01",
 network:"M8 5.5a1.75 1.75 0 1 0 0-3.5 1.75 1.75 0 0 0 0 3.5zM3.75 14a1.75 1.75 0 1 0 0-3.5 1.75 1.75 0 0 0 0 3.5zM12.25 14a1.75 1.75 0 1 0 0-3.5 1.75 1.75 0 0 0 0 3.5zM8 5.5V8M8 8l-3.2 2.7M8 8l3.2 2.7",
 data:CYL,
 delivery:"M1.5 8h8M6.5 4.5L10 8l-3.5 3.5M13.5 3v10",
 "third-parties":"M6 2v3.5M10 2v3.5M4 5.5h8V8a4 4 0 0 1-8 0zM8 12v2",
 security:"M8 1.8l5 2v3.9c0 3-2 5.4-5 6.5-3-1.1-5-3.5-5-6.5V3.8z",
 drift:"M3 6h10M3 10h10M10.5 3l-5 10",
 changes:"M8 2.5v6M5 5.5h6M5 12.5h6",
 repository:"M4.5 5.5v5M4.5 5.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3zM4.5 13.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3zM11.5 6.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3zM11.5 6.5c0 2-1.5 3-4 3h-3",
 "package":"M8 1.8l5.5 2.8v6.8L8 14.2l-5.5-2.8V4.6zM2.5 4.6L8 7.4l5.5-2.8M8 7.4v6.8",
 service:"M4.5 4.5h7v7h-7zM6.5 2v2.5M9.5 2v2.5M6.5 11.5V14M9.5 11.5V14M2 6.5h2.5M2 9.5h2.5M11.5 6.5H14M11.5 9.5H14",
 job:"M8 2a6 6 0 1 0 0 12A6 6 0 0 0 8 2zM8 4.8V8l2.2 1.6",
 "function":"M9 1.8L3.5 9H8l-1 5.2L12.5 7H8z",
 datastore:CYL,
 queue:"M2.5 4.5H5v7H2.5zM6.75 4.5h2.5v7h-2.5zM11 4.5h2.5v7H11z",
 storage:"M2 3h12v3.5H2zM3 6.5V13h10V6.5M6.5 9.5h3",
 external:"M4.6 12.5a3 3 0 0 1-.5-5.96 4.2 4.2 0 0 1 8.1.96 2.6 2.6 0 0 1-.4 5z",
 environment:"M8 2l6 3-6 3-6-3zM2 8l6 3 6-3M2 11l6 3 6-3",
 domain:GLOBE,
 pipeline:"M2 5.5h4.5v5H2zM6.5 8H10M12 10a2 2 0 1 0 0-4 2 2 0 0 0 0 4z",
 entity:"M2.5 3h11v10h-11zM2.5 6.5h11M6.5 6.5V13",
 gateway:"M3 13.5V6a5 5 0 0 1 10 0v7.5M1.5 13.5h13M8 6v7.5",
 client:"M2 3h12v8H2zM5.5 14h5M8 11v3",
 secret:"M10.5 8.5a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM8.4 7.6l-5.9 5.9M4.5 11.5L6 13M6.5 9.5L8 11",
 group:"M2 4.5a1 1 0 0 1 1-1h3l1.5 1.5H13a1 1 0 0 1 1 1V12a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1z",
 dot:"M8 5a3 3 0 1 0 0 6 3 3 0 0 0 0-6z",
 search:"M7 2.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM10.3 10.3l3.2 3.2",
 ext:"M9.5 2.5h4v4M13.5 2.5l-6 6M11.5 9.5v3a1 1 0 0 1-1 1h-7a1 1 0 0 1-1-1v-7a1 1 0 0 1 1-1h3",
 sun:"M8 5.2a2.8 2.8 0 1 0 0 5.6 2.8 2.8 0 0 0 0-5.6zM8 1.5V3M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M3.4 12.6l1.1-1.1M11.5 4.5l1.1-1.1",
 moon:"M13.2 9.6A5.6 5.6 0 0 1 6.4 2.8a5.6 5.6 0 1 0 6.8 6.8z",
 auto:"M8 2a6 6 0 1 0 0 12A6 6 0 0 0 8 2zM8 2v12M8 5.5h5.4M8 8h6M8 10.5h5.4",
 plus:"M8 3v10M3 8h10",
 minus:"M3 8h10",
 fit:"M2.5 6V2.5H6M10 2.5h3.5V6M13.5 10v3.5H10M6 13.5H2.5V10",
 close:"M3.5 3.5l9 9M12.5 3.5l-9 9",
 chevron:"M6 3.5L10.5 8 6 12.5",
 arrow:"M3 8h10M9 4l4 4-4 4",
 back:"M13 8H3M7 4L3 8l4 4"};
var KIND_ICON = {module:"package", cache:"datastore", registry:"storage", "secret-ref":"secret"};
function iconPath(k){ return own(IC, k) ? IC[k] : IC.dot; }
function kindIcon(kind){ return own(KIND_ICON, kind) ? KIND_ICON[kind] : own(IC, kind) && own(FAMILY, kind) ? kind : "dot"; }
function icon(k, cls){
  var s = sv("svg", {viewBox:"0 0 16 16", width:"16", height:"16", "class":"i" + (cls ? " " + cls : ""), "aria-hidden":"true", focusable:"false"});
  s.appendChild(sv("path", {d:iconPath(k)})); return s;
}

/* ---- the evidence stroke: a level is a line style, shown beside the word wherever a level is named ---- */
function stroke(level){
  var s = sv("svg", {viewBox:"0 0 20 8", width:"20", height:"8", "class":"ss " + (LEVELS.indexOf(level) >= 0 ? level : "declared"), "aria-hidden":"true", focusable:"false"});
  s.appendChild(sv("line", {x1:"1", y1:"4", x2:"19", y2:"4"})); return s;
}
function lvTag(level, n){
  var s = el("span", {"class":"lv"});
  if (LEVELS.indexOf(level) >= 0) s.appendChild(stroke(level));
  if (n !== undefined) s.appendChild(el("b", null, n));
  return put(s, level === undefined || level === null ? "" : String(level));
}

/* ---- theme: light, dark or the system's, kept for this session in a variable and nowhere else. A model may skin
   the page with its product's own colours: each value was checked when the page was built, is checked again here,
   and goes to one of a fixed list of variables ---- */
var THEME = M.theme && typeof M.theme === "object" && !Array.isArray(M.theme) ? M.theme : {};
var HEX = /^#[0-9a-fA-F]{6}$/, FONTS = /^[A-Za-z0-9 ,'"-]{1,120}$/, MODES = ["light","dark","auto"], RAMPS = ["graphite","warm","ink"];
var SURFACE = {graphite:{dark:"#19191b", light:"#ffffff"}, warm:{dark:"#1c1a18", light:"#fdfbf7"}, ink:{dark:"#11141c", light:"#ffffff"}};
var root = document.documentElement, mode = MODES.indexOf(THEME.mode) >= 0 ? THEME.mode : "auto", ramp = RAMPS.indexOf(THEME.neutral) >= 0 ? THEME.neutral : "graphite";
var darkQuery = typeof window.matchMedia === "function" ? window.matchMedia("(prefers-color-scheme: dark)") : null, themeButtons = [], printing = false;
function hexOf(v){ return typeof v === "string" && HEX.test(v) ? v : null; }
function rgb(h){ return [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)]; }
function toHex(c){ return "#" + c.map(function(v){ v = Math.max(0, Math.min(255, Math.round(v))); return (v < 16 ? "0" : "") + v.toString(16); }).join(""); }
function lum(c){ var a = c.map(function(v){ v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * a[0] + .7152 * a[1] + .0722 * a[2]; }
function contrast(a, b){ var x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); }
/* a colour moved toward white or black, a step at a time, until it reads on its surface */
function legible(h, surface, min){
  var c = rgb(h), s = rgb(surface), to = lum(s) < .4 ? 255 : 0, i;
  for (i = 0; i < 24 && contrast(c, s) < min; i++) c = c.map(function(v){ return v + (to - v) * .12; });
  return toHex(c);
}
function resolved(){ return printing ? "light" : mode === "auto" ? (darkQuery && !darkQuery.matches ? "light" : "dark") : mode; }
function applyTheme(){
  var t = resolved(), st = root.style, surface = SURFACE[ramp][t], accent = hexOf(THEME.accent), on = hexOf(THEME.accent_ink), kinds = THEME.kinds;
  root.setAttribute("data-theme", t); root.setAttribute("data-neutral", ramp);
  if (accent){
    st.setProperty("--accent", accent);
    st.setProperty("--accent-ink", legible(accent, surface, 4.5));
    st.setProperty("--accent-on", on || (contrast(rgb(accent), [20, 20, 21]) >= contrast(rgb(accent), [255, 255, 255]) ? "#141415" : "#ffffff"));
  } else if (on) st.setProperty("--accent-on", on);
  if (kinds && typeof kinds === "object") ["code","compute","data","ext","deliv","net"].forEach(function(k){
    var h = own(kinds, k) ? hexOf(kinds[k]) : null;
    if (h) st.setProperty("--k-" + k, legible(h, surface, 3));
  });
  themeButtons.forEach(function(b){ b[0].setAttribute("aria-pressed", b[1] === mode ? "true" : "false"); });
}
(function(){
  var st = root.style, r = THEME.radius;
  if (typeof THEME.font === "string" && FONTS.test(THEME.font)) st.setProperty("--font", THEME.font + ", ui-sans-serif, system-ui, sans-serif");
  if (typeof THEME.mono === "string" && FONTS.test(THEME.mono)) st.setProperty("--mono", THEME.mono + ", ui-monospace, monospace");
  if (typeof r === "number" && isFinite(r) && r >= 0 && r <= 20){
    r = Math.round(r);
    st.setProperty("--r-card", r + "px"); st.setProperty("--r-ctl", Math.round(r * 2 / 3) + "px");
    st.setProperty("--r-panel", Math.min(20, Math.round(r * 4 / 3)) + "px"); st.setProperty("--r-tag", Math.round(r / 2) + "px");
  }
  if (darkQuery){
    var again = function(){ if (mode === "auto") applyTheme(); };
    if (typeof darkQuery.addEventListener === "function") darkQuery.addEventListener("change", again);
    else if (typeof darkQuery.addListener === "function") darkQuery.addListener(again);
  }
  applyTheme();
})();

/* ---- links back to the sources. An address is built from the patterns the model gives for one code host, each
   checked when the page was built and again here; a value enters a pattern one path segment at a time, encoded.
   The copy that leaves carries no pattern, so it has no link ---- */
var LINKS = !M.external && M.links && typeof M.links === "object" && !Array.isArray(M.links) ? M.links : null;
var PATTERN = /^https:\/\/([A-Za-z0-9.-]+)\/[A-Za-z0-9._~%@:+,;=&\/{}-]*$/, PATHLIKE = /^[\w.\/-]+$/;
function segments(v){                                      /* null for an empty, a dot or a two-dot segment: it would change the path */
  var parts = String(v).split("/"), i;
  for (i = 0; i < parts.length; i++){ if (!parts[i] || parts[i] === "." || parts[i] === "..") return null; parts[i] = encodeURIComponent(parts[i]); }
  return parts.join("/");
}
function address(kind, vals){
  var t = LINKS && own(LINKS, kind) && typeof LINKS[kind] === "string" ? LINKS[kind] : null, hit = t ? PATTERN.exec(t) : null, bad = false;
  if (!hit) return null;
  var url = t.replace(/\{(id|from|to|path)\}/g, function(_, k){ var s = own(vals, k) ? segments(vals[k]) : null; if (s === null) bad = true; return s || ""; });
  if (bad || /[{}]/.test(url) || url.indexOf("https://" + hit[1] + "/") !== 0) return null;
  return {url:url, host:hit[1].toLowerCase()};
}
function sourceLink(kind, vals, text){                     /* an anchor that names the host it opens, or null */
  var a = address(kind, vals); if (!a) return null;
  var x = el("a", {href:a.url, rel:"noopener noreferrer", target:"_blank", "class":"xl"});
  x.addEventListener("click", function(ev){ ev.stopPropagation(); });
  return put(x, el("span", null, text + " · " + a.host), icon("ext"));
}
function isPath(s){ return typeof s === "string" && PATHLIKE.test(s) && s.indexOf("..") < 0 && segments(s) !== null; }
function fileLink(path){ return LINKS && isPath(path) ? sourceLink("file", {path:path}, cut(path, 48)) : null; }

/* ---- the tooltip card: one for the whole page, filled as text ---- */
var tip = document.getElementById("tip");
function tipAt(x, y, build){
  tip.textContent = ""; build(tip); tip.classList.add("on");
  var w = tip.offsetWidth || 220, h = tip.offsetHeight || 64, vw = window.innerWidth || 1200, vh = window.innerHeight || 800;
  var left = x + 16 + w > vw - 8 ? x - w - 16 : x + 16, top = y + 16 + h > vh - 8 ? y - h - 12 : y + 16;
  tip.style.left = Math.max(8, left) + "px"; tip.style.top = Math.max(8, top) + "px";
}
function tipHide(){ tip.classList.remove("on"); }
function tipFor(node, build){                               /* beside an element: for the keyboard, where there is no pointer */
  var r = node.getBoundingClientRect(); tipAt(r.left + r.width / 2, r.top + r.height / 2, build);
}

/* a table: a column that is empty on every row is not drawn; a click on a head sorts by it, as text, and a second click reverses.
   The rows are kept on the element (rowsOf) so a filter can hide them. With opt.pick a row can be chosen, by click or by Enter. */
function table(cols, rows, opt){
  var w = el("div", {"class":"tw"}), t = el("table"), tr = el("tr"), tb = el("tbody"), heads = [], by = -1, dir = 1;
  var cells = rows.map(function(r){ return cols.map(function(c){
    var v = (r === null || r === undefined) ? "" : (typeof c[1] === "function" ? c[1](r) : r[c[1]]);
    return (v instanceof Node) ? v : (v === undefined || v === null) ? "" : String(v);
  }); });
  var use = [];
  cols.forEach(function(c, ci){ if (!rows.length || cells.some(function(x){ return x[ci] !== ""; })) use.push(ci); });
  var items = cells.map(function(x, ri){
    var row = el("tr"), key = [];
    use.forEach(function(ci){
      var v = x[ci], td = el("td", cols[ci][2] ? {"class":cols[ci][2]} : null);
      if (v instanceof Node){ td.appendChild(v); key.push((v.textContent || v.getAttribute("title") || "").toLowerCase()); }
      else { td.textContent = v; key.push(v.toLowerCase()); }
      row.appendChild(td);
    });
    if (opt && opt.pick){
      row.className = "pk"; row.setAttribute("tabindex", "0");
      row.addEventListener("click", function(ev){ if (ev.target && ev.target.closest && ev.target.closest("a")) return; opt.pick(rows[ri]); });
      row.addEventListener("keydown", function(ev){ if (ev.target === row && ev.key === "Enter"){ ev.preventDefault(); opt.pick(rows[ri]); } });
    }
    tb.appendChild(row);
    return {tr:row, r:rows[ri], key:key, i:ri};
  });
  function sortBy(k){
    dir = by === k ? -dir : 1; by = k;
    items.sort(function(a, b){ return dir * a.key[k].localeCompare(b.key[k], undefined, {numeric:true}) || a.i - b.i; });
    items.forEach(function(it){ tb.appendChild(it.tr); });
    heads.forEach(function(h, hi){ h.setAttribute("aria-sort", hi === k ? (dir > 0 ? "ascending" : "descending") : "none"); });
  }
  use.forEach(function(ci, k){
    var h = el("th", {scope:"col"}, T(cols[ci][0]));
    if (rows.length > 1){
      h.setAttribute("aria-sort", "none"); h.setAttribute("tabindex", "0");
      h.addEventListener("click", function(){ sortBy(k); });
      h.addEventListener("keydown", function(ev){ if (ev.key === "Enter" || ev.key === " "){ ev.preventDefault(); sortBy(k); } });
    }
    heads.push(h); tr.appendChild(h);
  });
  t.style.setProperty("--tc", use.length);                 /* how many columns: a narrow screen scrolls the table sideways instead of crushing it */
  var th = el("thead"); th.appendChild(tr); t.appendChild(th);
  t.appendChild(tb); w.appendChild(t); w.rowsOf = items; return w;
}
function bar(done, total){
  var b = el("div", {"class":"pb", "title": done + " / " + total}), i = el("i");
  i.style.width = Math.max(0, Math.min(100, total ? Math.round(100*done/total) : 0)) + "%"; b.appendChild(i); return b;
}
/* a link is shown only for an alert confirmed at its source, on a host the owner listed, and it names that host */
function link(x){
  var u = x && x.link, m = typeof u === "string" ? /^https:\/\/([a-z0-9.-]+)(?:\/|$)/i.exec(u) : null;   /* no port, no user: the host shown is the host reached */
  var hosts = (RES && Array.isArray(RES.link_hosts)) ? RES.link_hosts.map(function(h){ return String(h).toLowerCase(); }) : [];
  if (m && x.confirmed_at_source === true && hosts.indexOf(m[1].toLowerCase()) >= 0) return el("a", {href:u, rel:"noopener noreferrer", target:"_blank", "class":"xl"}, "open at " + m[1].toLowerCase());
  return "";
}
function sevTag(s){ var v = sevOf(s); return el("span", {"class":"sev " + (v === "other" ? "low" : v)}, String(s || "")); }

/* ---- what is selected, and the drawer that shows it in full. One thing at a time; Esc or the button closes it ---- */
var drawer = document.getElementById("drawer"), SEL = null, selWatch = [], lastFocus = null;
var dwEy = el("div", {"class":"ey"}), dwTitle = el("h2"), dwBody = el("div", {"class":"dw-b", "aria-live":"polite"});
(function(){
  var head = el("div", {"class":"dw-h"}), ti = el("div", {"class":"ti"}), x = el("button", {type:"button", "class":"btn dw-x", "aria-label":T("Close"), title:T("Close")});
  x.appendChild(icon("close")); x.addEventListener("click", function(){ closeDrawer(); });
  put(ti, dwEy, dwTitle); put(head, ti, x); put(drawer, head, dwBody);
  drawer.setAttribute("aria-label", T("Select"));
})();
function selected(type, ref){ return !!SEL && SEL.type === type && SEL.ref === ref; }
function syncSel(){ selWatch.forEach(function(f){ f(); }); }
/* sel: {type, ref, close}. close is called when the selection ends, so a map can put its picture back */
function openDrawer(sel, eyebrow, title, fill){
  var was = SEL;
  if (was && was.close && !(was.type === sel.type && was.ref === sel.ref)){ SEL = null; was.close(); }
  SEL = sel;
  dwEy.textContent = ""; dwEy.className = "ey" + (sel.fam ? " fam-" + sel.fam : ""); put.apply(null, [dwEy].concat(eyebrow));
  dwTitle.textContent = String(title === undefined || title === null ? "" : title);
  dwBody.textContent = ""; dwBody.scrollTop = 0; fill(dwBody);
  if (!drawer.classList.contains("open")) lastFocus = document.activeElement;
  drawer.classList.add("open"); drawer.setAttribute("aria-hidden", "false");
  syncSel();
}
function closeDrawer(){
  if (!SEL) return;
  var was = SEL; SEL = null;
  drawer.classList.remove("open"); drawer.setAttribute("aria-hidden", "true");
  if (drawer.contains(document.activeElement) && lastFocus && typeof lastFocus.focus === "function" && document.contains(lastFocus)) lastFocus.focus();
  if (was.close) was.close();
  syncSel();
}
function dl(){
  var d = el("dl", {"class":"dl"});
  d.row = function(k, v, cls){
    if (v === undefined || v === null || v === "") return d;
    d.appendChild(el("dt", null, T(k)));
    var dd = el("dd", cls ? {"class":cls} : null); put(dd, v); d.appendChild(dd); return d;
  };
  return d;
}
/* where a thing is changed, in plain words. The page is rebuilt from its sources: nothing is edited here */
function changeIn(kind, level){
  var where = kind === "unit" ? "the tracker or the tag" : kind === "figure" ? "the source the figure is read from" :
    level === "observed" ? "the platform it was read from" : level === "planned" ? "the design or the plan" :
    level === "declared" ? "the file named in its source" : "its definition, once it is found";
  return el("span", {"class":"cin"}, T(where) + "; " + T("the page updates at the next run"));
}
function part(holder, title){                               /* a titled part of the drawer */
  var s = el("div", {"class":"dw-s"}); s.appendChild(el("h3", null, T(title))); holder.appendChild(s); return s;
}

/* ---- units of work: releases, milestones, what is in progress and what is planned ---- */
function unitState(u){ return u.state === "closed" ? "closed" : u.state === "planned" ? "planned" : "progress"; }      /* the three states, as written; anything else reads as in progress */
function unitWhen(u){ var e = day(u.end), s = day(u.start); return u.state === "closed" ? (e !== null ? e : s) : (s !== null ? s : e); }
function unitSize(u){                                       /* lines added and removed, or null where the model does not say */
  var s = u.stats; if (!s || typeof s !== "object" || Array.isArray(s) || (!own(s, "added") && !own(s, "removed"))) return null;
  return num(s.added) + num(s.removed);
}
/* the closed units, oldest first by the date each closed, then as written: the script that built this page does the same */
var CLOSED_U = UNITS.map(function(u, i){ return [u, i, String(u.end || u.start || "")]; }).filter(function(x){ return x[0].state === "closed"; })
  .sort(function(a, b){ return (a[2] === "") - (b[2] === "") || (a[2] < b[2] ? -1 : a[2] > b[2] ? 1 : 0) || a[1] - b[1]; }).map(function(x){ return x[0]; });
var LATEST = CLOSED_U.length ? CLOSED_U[CLOSED_U.length - 1] : null;
function unitTitle(u){ return String(u.label || u.id || ""); }
function unitDates(u){
  var to = u.end || (u.due ? T("due") + " " + u.due : "");
  return (u.start || "") + (u.start && to ? " → " : "") + to;
}
function statBits(u){
  var s = u.stats, out = [];
  if (!s || typeof s !== "object" || Array.isArray(s)) return out;
  if (own(s, "commits")) out.push(el("span", null, fmt(num(s.commits)) + " " + T("commits")));
  if (own(s, "files")) out.push(el("span", null, fmt(num(s.files)) + " " + T("files")));
  if (own(s, "added")) out.push(el("span", {"class":"add"}, "+" + fmt(num(s.added))));
  if (own(s, "removed")) out.push(el("span", {"class":"rem"}, "−" + fmt(num(s.removed))));
  if (own(s, "authors")) out.push(el("span", null, fmt(num(s.authors)) + " " + T("authors")));
  return out;
}
function stateTags(u){
  var out = [];
  if (u === LATEST) out.push(el("span", {"class":"tag cur"}, T("Latest")));
  if (unitLate(u)) out.push(el("span", {"class":"tag late"}, T("Late")));
  return out;
}
/* the links of a unit back to the code host: its tag when it is a release, its range as a comparison (or, with no
   range, this release against the one before it), each reference that is a change number or a commit.
   plain: a list that receives the references no link was built for (a tracker key, or no pattern in the model) */
function unitLinks(u, plain){
  var out = [], a, m, i, prev = null, tagged = u.source !== "changelog";   /* a version the changelog names and nobody tagged has no tag to link to */
  function tagOf(x){ return typeof x.version === "string" && x.version ? x.version : String(x.id); }
  if (u.kind === "release" && tagged){ a = sourceLink("tag", {id:tagOf(u)}, T("Tag") + " " + tagOf(u)); if (a) out.push(a); }
  m = typeof u.range === "string" ? /^([^\s.][^\s]*?)\.{2,3}([^\s.][^\s]*)$/.exec(u.range) : null;
  if (!m && u.kind === "release" && tagged){
    i = CLOSED_U.indexOf(u);
    while (i > 0 && !prev){ i--; if (CLOSED_U[i].kind === "release" && CLOSED_U[i].source !== "changelog") prev = CLOSED_U[i]; }
    if (prev) m = [null, tagOf(prev), tagOf(u)];
  }
  if (m){ a = sourceLink("compare", {from:m[1], to:m[2]}, T("Compare") + " " + m[1] + ".." + m[2]); if (a) out.push(a); }
  arr(u.refs).forEach(function(r){
    if (typeof r !== "string") return;
    var c = /^#(\d+)$/.exec(r);
    a = c ? sourceLink("change", {id:c[1]}, r) : /^[0-9a-f]{7,40}$/.test(r) ? sourceLink("commit", {id:r}, r.slice(0, 10)) : null;
    if (a){ a.setAttribute("data-k", "ref"); out.push(a); } else if (plain) plain.push(r);
  });
  return out;
}
function docOf(u){                                          /* the document that explains a unit: a link when it is a path in the repository, else its name */
  if (typeof u.doc !== "string" || !u.doc) return null;
  return fileLink(u.doc) || el("span", {"class":"m"}, u.doc);
}
function linkRow(u, withDoc, brief){                        /* brief: the tag and the comparison; every reference is in the drawer */
  var plain = [], ls = unitLinks(u, plain), d = withDoc ? docOf(u) : null;
  if (brief) ls = ls.filter(function(a, i){ return i < 2 && a.getAttribute("data-k") !== "ref"; });
  if (d) ls.push(d);
  if (!brief) plain.forEach(function(r){ ls.push(el("span", {"class":"m"}, r)); });
  if (!ls.length) return null;
  var box = el("div", {"class":"xls"}); ls.forEach(function(a){ box.appendChild(a); }); return box;
}
function highlights(u, max){
  var hs = arr(u.highlights).filter(function(h){ return typeof h === "string" && h; }).slice(0, max);
  if (!hs.length) return null;
  var ul = el("ul", {"class":"hl"}); hs.forEach(function(h){ ul.appendChild(el("li", null, h)); }); return ul;
}
function tipUnit(u){
  return function(box){
    var late = unitLate(u), bits = statBits(u), line;
    box.appendChild(el("b", null, unitTitle(u)));
    box.appendChild(el("span", {"class":"m"}, [u.kind, u.version, u.state].filter(function(x){ return typeof x === "string" && x; }).join(" · ")));
    if (unitDates(u)) box.appendChild(el("span", {"class":"m"}, unitDates(u)));
    var plain = bits.filter(function(b){ return !b.className; }), diff = bits.filter(function(b){ return !!b.className; });
    [plain, diff].forEach(function(set, k){ if (!set.length) return; line = el("span", {"class":"m"}); set.forEach(function(b, i){ put(line, i ? (k ? "  " : " · ") : "", b); }); box.appendChild(line); });
    if (late) box.appendChild(el("span", {"class":"m neg"}, T("Late") + ": " + T("due") + " " + u.due));
  };
}
function pickUnit(u, keep){
  if (selected("unit", u)){ if (!keep) closeDrawer(); return; }
  var st = unitState(u);
  openDrawer({type:"unit", ref:u}, [icon(st === "closed" ? "releases" : "roadmap"), [u.kind || T("Unit"), u.version].filter(Boolean).join(" · ")], unitTitle(u), function(b){
    var d = dl(), state = el("span"), bits = statBits(u), s, links, refs, doc = docOf(u);
    put(state, String(u.state || ""));
    stateTags(u).forEach(function(t){ put(state, " ", t); });
    d.row("State", state).row("Start", u.start, "mo").row("End", u.end, "mo").row("Due", u.due, "mo");
    if (u.total){ var pg = el("span"); put(pg, (u.done || 0) + " / " + u.total, bar(u.done || 0, u.total)); d.row("Progress", pg, "mo"); }
    d.row("Range", u.range, "mo").row("Source", u.source, "mo").row("Change it in", M.external ? "" : changeIn("unit")).row("Document", doc);
    b.appendChild(d);
    if (typeof u.summary === "string" && u.summary){ s = part(b, "Summary"); s.appendChild(el("p", null, u.summary)); }
    if (highlights(u, 8)){ s = part(b, "Highlights"); s.appendChild(highlights(u, 8)); s.lastChild.style.marginTop = "0"; }
    if (bits.length){ s = part(b, "Changes"); var line = el("div", {"class":"sta"}); line.style.marginTop = "0"; bits.forEach(function(x){ line.appendChild(x); }); s.appendChild(line); }
    refs = []; links = unitLinks(u, refs);
    if (links.length || refs.length){
      s = part(b, "References");
      if (links.length){ var box = el("div", {"class":"xls"}); box.style.marginTop = "0"; links.forEach(function(a){ box.appendChild(a); }); s.appendChild(box); }
      if (refs.length){ var pr = el("p", {"class":"m"}, refs.join("  ")); if (links.length) pr.style.marginTop = "8px"; s.appendChild(pr); }
    }
  });
}
function unitKeys(latest){                                  /* what the marks of a unit mean: three states, late, and the latest where it is marked */
  var d = el("div", {"class":"keys"});
  [["Closed","closed"],["Latest","latest"],["In progress","progress"],["Planned","planned"],["Late","late"]].forEach(function(x){
    if (x[1] === "latest" && !latest) return;
    var s = el("span"), g = sv("svg", {viewBox:"0 0 12 12", width:"12", height:"12", "aria-hidden":"true"});
    g.appendChild(sv("circle", {cx:"6", cy:"6", r:"4.5", "class":x[1]})); put(s, g, T(x[0])); d.appendChild(s);
  });
  return d;
}
/* ticks of a time axis between two day numbers: month starts, or days when the span is short. Never more than the width holds */
function timeTicks(a, b, room){
  var max = Math.max(2, Math.floor(room / 88)), out = [], d0 = new Date(a * 864e5), y = d0.getUTCFullYear(), m = d0.getUTCMonth(), k, t, list = [];
  if (b - a > 62){
    for (k = 0; k < 720; k++){ t = Date.UTC(y, m + k, 1) / 864e5; if (t > b) break; if (t >= a) list.push([t, y * 12 + m + k]); }
    var steps = [1, 2, 3, 6, 12, 24, 60, 120], s = 0;
    while (s < steps.length - 1 && list.filter(function(x){ return x[1] % steps[s] === 0; }).length > max) s++;
    list.forEach(function(x){ if (x[1] % steps[s] === 0) out.push({t:x[0], label:iso(x[0]).slice(0, steps[s] >= 12 ? 4 : 7)}); });
  } else {
    var ds = [1, 2, 7, 14, 28], si = 0;
    while (si < ds.length - 1 && (b - a) / ds[si] > max) si++;
    for (t = Math.ceil(a); t <= b; t += ds[si]) out.push({t:t, label:iso(t).slice(5)});
  }
  return out;
}
var redraws = O();                                          /* per view: what is drawn to a measured width, so it can be drawn again */
function redrawn(view, fn){ (redraws[view] = redraws[view] || []).push(fn); }

/* ---- the release history: one mark per dated unit on a time axis, as high and as large as the lines it changed
   (square-root scale). Closed in the secondary colour, the latest in the accent; what is not closed sits on the
   axis, with a line to its due date. A crosshair follows the pointer, the nearest mark shows its card, a click
   selects it. With opt.zoom, a drag over the plot zooms to that period. ---- */
function track(holder, opt){
  opt = opt || {};
  var marks = [];
  UNITS.forEach(function(u){ var t = unitWhen(u); if (t !== null) marks.push({u:u, t:t, v:unitSize(u), due:day(u.due), late:unitLate(u), st:unitState(u)}); });
  if (marks.length < 2){
    holder.className = "track calm";
    holder.textContent = "The release history is drawn once two units of work carry a start or an end date";
    return null;
  }
  marks.sort(function(a, b){ return a.t - b.t; });
  var today = day(M.generated), lo = marks[0].t, hi = marks[marks.length - 1].t, vmax = 0, sized = false;
  marks.forEach(function(m){ if (m.v !== null){ sized = true; vmax = Math.max(vmax, m.v); } if (m.st !== "closed" && m.due !== null) hi = Math.max(hi, m.due); });
  if (today !== null) hi = Math.max(hi, today);
  var span = Math.max(14, hi - lo), full = [lo - span * .05, hi + span * .05], dom = full.slice(), top = niceTop(vmax || 1, true);
  var els = [], hot = null, drag = null, swallow = false;
  /* what is not closed has no size yet: it sits under the axis, one lane each (three lanes at most), from its start to its due date */
  var open = marks.filter(function(m){ return m.st !== "closed"; }), lanes = Math.min(3, open.length), LH = 20;
  open.forEach(function(m, i){ m.lane = i % 3; });
  if (!sized) holder.style.setProperty("--h", (200 + lanes * LH) + "px");
  function sync(){ els.forEach(function(e){ e.g.classList.toggle("sel", selected("unit", e.m.u)); }); }
  function draw(){
    holder.textContent = ""; els = []; hot = null;
    var W = Math.max(280, holder.clientWidth || 880), H = Math.max(180, Math.min(460, holder.clientHeight || (sized ? 320 : 200)));
    var L = sized ? 40 : 12, R = 16, TOP = 36, BOT = 28 + (lanes ? lanes * LH + 4 : 0), y0 = H - BOT, yb = H - 28, ph = y0 - TOP, pw = W - L - R;
    function X(t){ return L + (t - dom[0]) / (dom[1] - dom[0]) * pw; }
    function Yv(v){ return y0 - ph * Math.sqrt(Math.max(0, v) / top); }
    function inv(x){ return dom[0] + (x - L) / pw * (dom[1] - dom[0]); }
    function laneY(m){ return y0 + 4 + m.lane * LH + LH / 2; }
    var svg = sv("svg", {viewBox:"0 0 " + W + " " + H, "class":"cv", role:"group", "aria-label":T("Release history")});
    if (sized){
      [top, top / 4].forEach(function(v){
        var y = Math.round(Yv(v)) + .5;
        svg.appendChild(sv("line", {x1:L, y1:y, x2:W - R, y2:y, "class":"gl"}));
        svg.appendChild(sv("text", {x:L - 8, y:y + 4, "text-anchor":"end"}, short(v)));
      });
      svg.appendChild(sv("text", {x:0, y:12}, T("lines changed")));
    }
    timeTicks(dom[0], dom[1], pw).forEach(function(k){
      var x = Math.round(X(k.t)) + .5;
      svg.appendChild(sv("line", {x1:x, y1:TOP, x2:x, y2:yb, "class":"gl"}));
      svg.appendChild(sv("text", {x:x, y:yb + 18, "text-anchor":"middle"}, k.label));
    });
    svg.appendChild(sv("line", {x1:L, y1:y0 + .5, x2:W - R, y2:y0 + .5, "class":"ax"}));
    if (today !== null && today >= dom[0] && today <= dom[1]){
      var nx = Math.round(X(today)) + .5;
      svg.appendChild(sv("line", {x1:nx, y1:16, x2:nx, y2:yb, "class":"now"}));
      svg.appendChild(sv("text", {x:nx - 6, y:12, "text-anchor":"end", "class":"nowt"}, (W >= 520 ? T("model date") + " " : "") + M.generated));
    }
    /* which closed marks get their name written: the latest first, then the largest. A name sits above its mark, or
       beside it; it never sits on another name, on another mark or across a stem, and where there is no room it is left out */
    var placed = [], named = [], heads = [];
    function size(m){ return m.v === null ? 5 : 4 + 8 * Math.sqrt(m.v / top); }
    function height(m){ return m.v === null ? y0 : Math.min(y0, Yv(m.v)); }
    marks.forEach(function(m, i){ if (m.st === "closed" && m.t >= dom[0] && m.t <= dom[1]) heads.push([i, X(m.t), height(m), size(m)]); });
    function free(x, y, w, self){
      var k, hd;
      if (x - w / 2 < L - 2 || x + w / 2 > W - R + 2 || y < 28 || y > y0 - 4) return false;
      for (k = 0; k < placed.length; k++) if (Math.abs(placed[k][0] - x) < (placed[k][2] + w) / 2 + 8 && Math.abs(placed[k][1] - y) < 16) return false;
      for (k = 0; k < heads.length; k++){
        hd = heads[k]; if (hd[0] === self) continue;
        if (Math.abs(hd[1] - x) < w / 2 + hd[3] + 4 && y - 12 < hd[2] + hd[3] && y + 4 > hd[2] - hd[3]) return false;
        if (Math.abs(hd[1] - x) < w / 2 + 4 && y + 4 > hd[2]) return false;
      }
      return true;
    }
    marks.map(function(m, i){ return i; }).sort(function(a, b){
      var x = marks[a], y = marks[b];
      return (y.u === LATEST) - (x.u === LATEST) || (y.v || 0) - (x.v || 0) || b - a;
    }).forEach(function(i){
      var m = marks[i]; if (m.st !== "closed" || m.t < dom[0] || m.t > dom[1]) return;
      var text = typeof m.u.version === "string" && m.u.version ? m.u.version : cut(unitTitle(m.u), 16), w = text.length * 7.3;
      var hx = X(m.t), r = size(m), cy = height(m), over = Math.max(L + w / 2, Math.min(W - R - w / 2, hx)), k;
      var tries = [[Math.abs(over - hx) <= 14 ? over : hx, cy - r - 8], [hx - r - 8 - w / 2, cy + 4], [hx + r + 8 + w / 2, cy + 4]];
      for (k = 0; k < tries.length; k++) if (free(tries[k][0], tries[k][1], w, i)){ placed.push([tries[k][0], tries[k][1], w]); named[i] = [tries[k][0], tries[k][1], text]; return; }
    });
    marks.forEach(function(m, i){
      var u = m.u, x = X(m.t), isOpen = m.st !== "closed", r = isOpen ? 5 : size(m), cy = isOpen ? laneY(m) : height(m);
      var dx = isOpen && m.due !== null && m.due > m.t ? Math.min(W - R, X(m.due)) : x, end = Math.max(x, dx);
      if ((isOpen ? X(Math.max(m.t, m.due || m.t)) : x) < L - 1 || x > W - R + 1) return;
      var g = sv("g", {"class":"mk " + m.st + (u === LATEST ? " latest" : "") + (m.late ? " late" : ""), tabindex:"0", role:"button",
        "aria-label":unitTitle(u) + ", " + (u.state || "") + (unitDates(u) ? ", " + unitDates(u) : "") + (m.late ? ", " + T("Late") : "")});
      if (!isOpen && cy < y0 - r) g.appendChild(sv("line", {x1:x, y1:y0, x2:x, y2:cy + r, "class":"st"}));
      if (isOpen && dx > x){
        g.appendChild(sv("path", {d:"M" + (x + r) + "," + cy + " H" + dx + " M" + dx + "," + (cy - 4) + " V" + (cy + 4), "class":"hz"}));
        if (m.late && today !== null){ end = Math.max(end, Math.min(W - R, X(today))); g.appendChild(sv("path", {d:"M" + dx + "," + cy + " H" + end, "class":"hz over"})); }
      }
      x = Math.max(L, x);
      g.appendChild(sv("circle", {cx:x, cy:cy, r:r + 4, "class":"rg"}));
      var head = sv("circle", {cx:x, cy:cy, r:r, "class":"hd"}); g.appendChild(head);
      if (isOpen){                                          /* its name after its line, or before it when the edge is near */
        var text = typeof u.version === "string" && u.version ? u.version : cut(unitTitle(u), 22), w = text.length * 7.3;
        if (end + 10 + w <= W - R) g.appendChild(sv("text", {x:end + 10, y:cy + 4}, text));
        else g.appendChild(sv("text", {x:x - r - 8, y:cy + 4, "text-anchor":"end"}, text));
      } else if (named[i]) g.appendChild(sv("text", {x:named[i][0], y:named[i][1], "text-anchor":"middle"}, named[i][2]));
      press(g, function(){ pickUnit(u); });
      g.addEventListener("focus", function(){ g.classList.add("hot"); tipFor(head, tipUnit(u)); });
      g.addEventListener("blur", function(){ g.classList.remove("hot"); tipHide(); });
      svg.appendChild(g); els.push({g:g, m:m, x:x, y:cy});
    });
    var xh = sv("line", {x1:0, y1:TOP - 8, x2:0, y2:yb, "class":"xh"}), xd = sv("g", {"class":"xd"}), xt = sv("text", {x:0, y:yb + 18, "text-anchor":"middle"});
    xd.appendChild(sv("rect", {x:-42, y:yb + 4, width:84, height:20, rx:4})); xd.appendChild(xt);
    var zs = sv("rect", {x:0, y:TOP - 8, width:0, height:yb - TOP + 8, "class":"zs"});
    var ov = sv("rect", {x:L, y:0, width:pw, height:H, "class":"ov"});
    put(svg, zs, xh, xd, ov);
    function at(ev){                                        /* the pointer in the units of the drawing, or null */
      var b = svg.getBoundingClientRect(), x = (ev.clientX - b.left) * (W / (b.width || W)), y = (ev.clientY - b.top) * (H / (b.height || H));
      return isFinite(x) && isFinite(y) ? {x:x, y:y, b:b} : null;
    }
    function nearest(p){
      var best = null, bd = 40;
      els.forEach(function(e){ var d = Math.abs(e.x - p.x) + Math.abs(e.y - p.y) * .12; if (d < bd){ bd = d; best = e; } });
      return best;
    }
    function heat(e, p){
      if (hot && hot !== e) hot.g.classList.remove("hot");
      hot = e;
      if (e){ e.g.classList.add("hot"); tipAt(p.b.left + e.x * (p.b.width / W), p.b.top + e.y * (p.b.height / H), tipUnit(e.m.u)); } else tipHide();
    }
    function quiet(){ xh.classList.remove("on"); xd.classList.remove("on"); heat(null); }
    ov.addEventListener("pointermove", function(ev){
      var p = at(ev); if (!p) return;
      var x = Math.max(L, Math.min(W - R, p.x));
      xh.setAttribute("x1", x); xh.setAttribute("x2", x); xh.classList.add("on");
      xt.textContent = iso(Math.round(inv(x))); xd.setAttribute("transform", "translate(" + Math.max(42, Math.min(W - 42, x)) + ",0)"); xd.classList.add("on");
      if (drag){
        if (Math.abs(x - drag.x) > 6) drag.moved = true;
        zs.setAttribute("x", Math.min(x, drag.x)); zs.setAttribute("width", drag.moved ? Math.abs(x - drag.x) : 0);
        heat(null); return;
      }
      heat(nearest(p), p);
    });
    ov.addEventListener("pointerleave", function(){ if (!drag) quiet(); });
    ov.addEventListener("pointerdown", function(ev){
      swallow = false;
      var p = at(ev); if (!opt.zoom || !p || ev.button) return;
      drag = {x:Math.max(L, Math.min(W - R, p.x)), moved:false};
      try { ov.setPointerCapture(ev.pointerId); } catch (e) {}
    });
    function drop(ev){
      var d = drag, p = at(ev); drag = null; zs.setAttribute("width", 0);
      if (!d || !d.moved || !p) return;
      var a = inv(Math.min(d.x, Math.max(L, Math.min(W - R, p.x)))), b = inv(Math.max(d.x, Math.max(L, Math.min(W - R, p.x))));
      if (b - a < 4){ var mid = (a + b) / 2; a = mid - 2; b = mid + 2; }
      dom = [a, b]; swallow = true; tipHide(); draw();
      if (opt.onZoom) opt.onZoom(true);
    }
    ov.addEventListener("pointerup", drop);
    ov.addEventListener("pointercancel", function(){ drag = null; zs.setAttribute("width", 0); quiet(); });
    ov.addEventListener("click", function(ev){
      if (swallow){ swallow = false; return; }
      var p = at(ev), e = p ? nearest(p) : null;
      if (e) pickUnit(e.m.u);
    });
    holder.appendChild(svg); sync();
  }
  selWatch.push(sync);
  draw();
  return {draw:draw, reset:function(){ dom = full.slice(); draw(); if (opt.onZoom) opt.onZoom(false); }};
}

/* ---- the units on a calendar: one row each, three states, the late part in the negative colour ---- */
function timeline(holder, units){
  var rows = units.map(function(u){ return {u:u, a:day(u.start), b:day(u.end) || day(u.due), due:day(u.due)}; }).filter(function(r){ return r.a !== null || r.b !== null; });
  if (!rows.length) return null;
  var today = day(M.generated), lo = Infinity, hi = -Infinity, els = [];
  rows.forEach(function(r){ if (r.a === null) r.a = r.b; if (r.b === null) r.b = Math.max(r.a, today || r.a); r.late = unitLate(r.u); lo = Math.min(lo, r.a, r.late ? r.late[0] : Infinity); hi = Math.max(hi, r.b, r.due || -Infinity, r.late ? r.late[1] : -Infinity); });
  if (today !== null) hi = Math.max(hi, today);
  if (hi - lo < 7) hi = lo + 7;
  function sync(){ els.forEach(function(e){ e[0].classList.toggle("sel", selected("unit", e[1])); }); }
  function draw(){
    holder.textContent = ""; els = [];
    var W = Math.max(280, holder.clientWidth || 880), lw = Math.round(Math.min(248, W * .36)), rh = 28, TOP = 24, R = 16, H = TOP + rows.length * rh + 28, sc = (W - lw - R) / (hi - lo);
    var s = sv("svg", {viewBox:"0 0 " + W + " " + H, "class":"cv tl", role:"group", "aria-label":T("Units of work")}), yb = TOP + rows.length * rh;
    s.style.height = "auto";
    timeTicks(lo, hi, W - lw - R).forEach(function(k){
      var x = Math.round(lw + (k.t - lo) * sc) + .5;
      s.appendChild(sv("line", {x1:x, y1:TOP - 4, x2:x, y2:yb, "class":"gl"}));
      s.appendChild(sv("text", {x:x, y:yb + 18, "text-anchor":"middle"}, k.label));
    });
    s.appendChild(sv("line", {x1:lw, y1:yb + .5, x2:W - R, y2:yb + .5, "class":"ax"}));
    if (today !== null){
      var tx = Math.round(lw + (today - lo) * sc) + .5;
      s.appendChild(sv("line", {x1:tx, y1:16, x2:tx, y2:yb, "class":"now"}));
      s.appendChild(sv("text", {x:tx - 6, y:12, "text-anchor":"end", "class":"nowt"}, (W >= 520 ? T("model date") + " " : "") + M.generated));
    }
    rows.forEach(function(r, i){
      var y = TOP + i * rh, w = Math.max(8, (r.b - r.a) * sc), x = Math.min(lw + (r.a - lo) * sc, W - R - w), u = r.u, st = unitState(u);
      var g = sv("g", {tabindex:"0", role:"button", "aria-label":unitTitle(u) + ", " + (u.state || "") + (r.late ? ", " + T("Late") : "")});
      g.appendChild(sv("rect", {x:0, y:y, width:W, height:rh, "class":"rowhit"}));
      g.appendChild(sv("text", {x:lw - 12, y:y + 18, "text-anchor":"end", "class":"nm"}, cut(unitTitle(u), Math.max(8, Math.floor((lw - 16) / 7)))));
      g.appendChild(sv("rect", {x:x, y:y + 8, width:w, height:12, rx:3, "class":"u " + st}));
      if (r.late){                                          /* from the due date to the end, or to the date of the model */
        var lx = Math.min(lw + (r.late[0] - lo) * sc, W - R - 2);
        g.appendChild(sv("rect", {x:lx, y:y + 8, width:Math.max(2, Math.min((r.late[1] - r.late[0]) * sc, W - R - lx)), height:12, rx:3, "class":"late"}));
      }
      press(g, function(){ pickUnit(u); });
      g.addEventListener("pointermove", function(ev){ if (isFinite(ev.clientX)) tipAt(ev.clientX, ev.clientY, tipUnit(u)); });
      g.addEventListener("pointerleave", tipHide);
      g.addEventListener("focus", function(){ tipFor(g, tipUnit(u)); });
      g.addEventListener("blur", tipHide);
      s.appendChild(g); els.push([g, u]);
    });
    holder.appendChild(s); sync();
  }
  selWatch.push(sync);
  draw();
  return {draw:draw};
}

/* ---- commits per week: bars on a muted grid, a thin line at the average, a readout under the pointer ---- */
function activity(holder, rows){
  function draw(){
    holder.textContent = "";
    var W = Math.max(280, holder.clientWidth || 720), H = Math.max(176, Math.min(280, holder.clientHeight || 176)), L = 36, R = 8, TOP = 16, BOT = 24, y0 = H - BOT, ph = y0 - TOP, n = rows.length, bw = (W - L - R) / n;
    var max = rows.reduce(function(m, r){ return Math.max(m, num(r[1])); }, 0) || 1, top = niceTop(max, false), sum = rows.reduce(function(m, r){ return m + num(r[1]); }, 0), avg = sum / n;
    var s = sv("svg", {viewBox:"0 0 " + W + " " + H, "class":"cv", role:"img", "aria-label":rows.length + " " + T("items")}), bars = [], hot = -1, gap = bw > 10 ? 4 : bw > 5 ? 2 : 1;
    function Y(v){ return y0 - ph * v / top; }
    [top, top / 2].forEach(function(v){
      var y = Math.round(Y(v)) + .5;
      s.appendChild(sv("line", {x1:L, y1:y, x2:W - R, y2:y, "class":"gl"}));
      s.appendChild(sv("text", {x:L - 8, y:y + 4, "text-anchor":"end"}, short(v)));
    });
    s.appendChild(sv("line", {x1:L, y1:y0 + .5, x2:W - R, y2:y0 + .5, "class":"ax"}));
    rows.forEach(function(r, i){
      var v = num(r[1]), h = Math.max(v ? 1 : 0, ph * v / top), b = sv("rect", {x:L + i * bw + gap / 2, y:y0 - h, width:Math.max(1, bw - gap), height:h, rx:Math.min(2, bw / 4), "class":i === n - 1 ? "b last" : "b"});
      s.appendChild(b); bars.push(b);
      if (i === 0 || i === n - 1 || (n > 6 && i === Math.floor(n / 2))) s.appendChild(sv("text", {x:L + i * bw + bw / 2, y:y0 + 18, "text-anchor":i === 0 ? "start" : i === n - 1 ? "end" : "middle"}, r[0]));
    });
    if (n > 1 && sum > 0){
      var ay = Math.round(Y(avg)) + .5, at = T("average") + " " + (Math.round(avg * 10) / 10);
      s.appendChild(sv("line", {x1:L, y1:ay, x2:W - R, y2:ay, "class":"avg"}));
      s.appendChild(sv("text", {x:W - R, y:ay - 6 < TOP ? ay + 14 : ay - 6, "text-anchor":"end", "class":"avgt"}, at));
    }
    var ov = sv("rect", {x:L, y:0, width:W - L - R, height:H, "class":"ov"});
    function heat(i, ev){
      if (hot >= 0 && hot !== i) bars[hot].classList.remove("hot");
      hot = i;
      if (i < 0){ tipHide(); return; }
      bars[i].classList.add("hot");
      tipAt(ev.clientX, ev.clientY, function(box){ box.appendChild(el("b", null, rows[i][0])); box.appendChild(el("span", {"class":"m"}, fmt(rows[i][1]) + " " + T("commits"))); });
    }
    ov.addEventListener("pointermove", function(ev){
      var b = s.getBoundingClientRect(), x = (ev.clientX - b.left) * (W / (b.width || W)), i = Math.floor((x - L) / bw);
      heat(isFinite(i) && i >= 0 && i < n ? i : -1, ev);
    });
    ov.addEventListener("pointerleave", function(){ heat(-1); });
    s.appendChild(ov); holder.appendChild(s);
  }
  draw();
  return {draw:draw};
}

/* ---- a ranked list with thin bars: label, value, and under them a line as long as the value. rows: [label, value, shown, class].
   With opt.plain the values are written and no bar is drawn (the version each file states). More than eight rows fold. ---- */
var folds = [], TONES = {code:1, ext:1, data:1, deliv:1, hot:1}, TONE_OF = {test_cases:"data", test_files:"data", dependencies_direct:"ext", releases:"deliv"};
function ranked(rows, opt){
  opt = opt || {};
  var max = rows.reduce(function(m, r){ return Math.max(m, num(r[1])); }, 0) || 1, ul = el("ul", {"class":"rk" + (TONES[opt.tone] ? " t-" + opt.tone : "")}), box = el("div"), rest = [];
  rows.forEach(function(r, ri){
    var li = el("li", r[3] ? {"class":r[3]} : null), line = el("div", {"class":"r"}), lab = String(r[0]);
    put(line, el("span", {"class":"l", title:lab}, opt.tail && lab.length > 44 ? "…" + lab.slice(lab.length - 43) : lab), el("span", {"class":"v"}, r[2] !== undefined ? r[2] : fmt(r[1])));
    li.appendChild(line);
    if (!opt.plain){ var b = el("div", {"class":"b"}), i = el("i"); i.style.width = Math.max(num(r[1]) > 0 ? 1 : 0, Math.round(100 * num(r[1]) / max)) + "%"; b.appendChild(i); li.appendChild(b); }
    if (ri >= 8 && rows.length > 9){ li.hidden = true; rest.push(li); }
    ul.appendChild(li);
  });
  box.appendChild(ul);
  if (rest.length){
    var more = el("button", {type:"button", "class":"btn np", "aria-expanded":"false"}, T("All") + " " + rows.length), open = false;
    more.style.marginTop = "12px";
    var set = function(v){ open = v; rest.forEach(function(li){ li.hidden = !open; }); more.setAttribute("aria-expanded", open ? "true" : "false"); more.textContent = open ? "8 " + T("of") + " " + rows.length : T("All") + " " + rows.length; };
    more.addEventListener("click", function(){ set(!open); });
    folds.push(function(){ set(true); });
    box.appendChild(more);
  }
  return box;
}
function listCard(title, rows, source, opt){
  var c = el("div", {"class":"card"}), h = el("div", {"class":"ch"});
  h.appendChild(el("h3", null, T(title))); c.appendChild(h); c.appendChild(ranked(rows, opt));
  if (source) c.appendChild(el("div", {"class":"src"}, source));
  return c;
}
function sevRows(counts){
  var rows = SEV.map(function(k){ return [k, num((counts||{})[k]), undefined, k]; });
  if (num((counts||{}).other) > 0) rows.push(["other scale", num(counts.other), undefined, "low"]);
  return rows;
}

/* ---- which nodes and edges a view holds ---- */
function viewGraph(v, folded){
  var ns = NODES.filter(function(n){ return views(n).indexOf(v) >= 0; });
  if (v === "third-parties"){
    var keep = O(); ns.forEach(function(n){ keep[n.id] = 1; });
    EDGES.forEach(function(e){
      if (keep[e.from] === 1 && byId[e.to] && !keep[e.to]) keep[e.to] = 2;
      if (keep[e.to] === 1 && byId[e.from] && !keep[e.from]) keep[e.from] = 2;
    });
    ns = NODES.filter(function(n){ return keep[n.id]; });
  }
  var inView = O(); ns.forEach(function(n){ inView[n.id] = n; });
  var es = EDGES.filter(function(e){
    return inView[e.from] && inView[e.to] && (!e.views || !e.views.length || e.views.indexOf(v) >= 0 || v === "third-parties");
  });
  if (folded){
    var map = O(), groups = O();
    ns.forEach(function(n){
      if (n.group){ var g = "group:" + n.group; map[n.id] = g;
        (groups[g] = groups[g] || {id:g, label:n.group, kind:"group", level:"declared", members:[]}).members.push(n);
      } else map[n.id] = n.id;
    });
    var out = ns.filter(function(n){ return !n.group; }), g;
    for (g in groups){
      var mem = groups[g].members, lv = count(mem, "level");
      groups[g].note = mem.length + ": " + mem.map(function(x){ return x.label; }).join(", ");
      groups[g].label = groups[g].label + " (" + mem.length + ")";
      groups[g].level = lv.observed === mem.length ? "observed" : (lv.planned === mem.length ? "planned" : "declared");
      /* a folded group holds personal data if a member does, and belongs to every env a member names */
      var envs = O(), names = [];
      mem.forEach(function(x){ if (x.personal_data === true) groups[g].personal_data = true; if (typeof x.env === "string" && x.env && !envs[x.env]){ envs[x.env] = 1; names.push(x.env); } });
      groups[g].envs = envs;
      if (names.length === 1 && mem.every(function(x){ return x.env === names[0]; })) groups[g].env = names[0];
      out.push(groups[g]);
    }
    var seen = O(), es2 = [];
    es.forEach(function(e){
      var a = map[e.from], b = map[e.to], k = a + ">" + b + ">" + e.kind;
      if (a === b || seen[k]) return; seen[k] = 1;
      var merged = a !== e.from || b !== e.to;             /* one drawn link may stand for several: it keeps the kind, not one of their labels */
      es2.push({from:a, to:b, kind:e.kind, level:e.level, label:merged ? "" : e.label, env:merged ? "" : e.env, merged:merged, source:e.source, verified:e.verified});
    });
    ns = out; es = es2;
  }
  return {nodes:ns, edges:es};
}
var viewIdsOf = O();
function inViewIds(v){                                      /* the ids a view holds, read once */
  if (!viewIdsOf[v]){ var m = O(); viewGraph(v, false).nodes.forEach(function(n){ m[n.id] = 1; }); viewIdsOf[v] = m; }
  return viewIdsOf[v];
}
function mapViewsOf(id){ return VIEWS.filter(function(v){ return v[2] === "system" && inViewIds(v[0])[id]; }).map(function(v){ return v[0]; }); }

/* ---- layered layout: longest path, long links routed through their own slots, barycentre sweeps ---- */
function layout(ns, es, roomy){                            /* roomy: the links carry a label, so the columns stand further apart */
  var i, idx = O(), n = ns.length;
  ns.forEach(function(x, i){ idx[x.id] = i; });
  var out = ns.map(function(){ return []; }), deg = new Array(n).fill(0);
  es.forEach(function(e){ var a = idx[e.from], b = idx[e.to]; if (a === undefined || b === undefined || a === b) return; out[a].push(b); deg[a]++; deg[b]++; });
  var st = new Array(n).fill(0), back = O();
  function dfs(u){ st[u] = 1; out[u].forEach(function(v){ if (st[v] === 0) dfs(v); else if (st[v] === 1) back[u + ">" + v] = 1; }); st[u] = 2; }
  for (i = 0; i < n; i++) if (st[i] === 0) dfs(i);
  var layer = new Array(n).fill(0), changed = true, guard = 0;
  while (changed && guard++ < n + 2){
    changed = false;
    for (i = 0; i < n; i++) out[i].forEach(function(v){ if (!back[i + ">" + v] && layer[v] < layer[i] + 1){ layer[v] = layer[i] + 1; changed = true; } });
  }
  /* items: the nodes, plus one thin slot per layer a long link crosses, so it never runs through a node */
  var items = [], cols = [], loose = [], up = [], down = [], chain = O();
  function add(it){ it.k = items.length; items.push(it); up.push([]); down.push([]); (cols[it.layer] = cols[it.layer] || []).push(it.k); return it.k; }
  var key = new Array(n).fill(-1);
  for (i = 0; i < n; i++){ if (deg[i] === 0) loose.push(i); else key[i] = add({real:true, i:i, layer:layer[i]}); }
  es.forEach(function(e, ei){
    var a = idx[e.from], b = idx[e.to]; if (a === undefined || b === undefined || a === b || back[a + ">" + b]) return;
    var prev = key[a], pts = [];
    for (var l = layer[a] + 1; l < layer[b]; l++){ var d = add({real:false, layer:l}); pts.push(d); down[prev].push(d); up[d].push(prev); prev = d; }
    down[prev].push(key[b]); up[key[b]].push(prev);
    if (pts.length) chain[ei] = pts;
  });
  for (i = 0; i < cols.length; i++) cols[i] = cols[i] || [];
  var dense = cols.length > 7, W = dense ? 168 : 200, H = 48, DH = 8, GX = roomy ? 96 : (dense ? 48 : 72), GY = 16, PAD = 20;
  var row = new Array(items.length).fill(0);
  function place(){ cols.forEach(function(c){ c.forEach(function(k, ri){ row[k] = ri; }); }); }
  place();
  for (var sweep = 0; sweep < 6; sweep++){
    var fwd = sweep % 2 === 0;
    (fwd ? cols : cols.slice().reverse()).forEach(function(c, ci){
      if (ci === 0) return;
      var nb = fwd ? up : down, bc = O();
      c.forEach(function(k){ var l = nb[k]; bc[k] = l.length ? l.reduce(function(s, v){ return s + row[v]; }, 0) / l.length : row[k]; });
      c.sort(function(a, b){ return bc[a] - bc[b] || row[a] - row[b]; });
      c.forEach(function(k, ri){ row[k] = ri; });
    });
  }
  function hOf(k){ return items[k].real ? H : DH; }
  var colH = cols.map(function(c){ return c.reduce(function(s, k){ return s + hOf(k) + GY; }, 0); });
  var graphH = colH.reduce(function(m, h){ return Math.max(m, h); }, 0);
  var XY = O(), DXY = O();
  cols.forEach(function(c, ci){
    var y = PAD + (graphH - colH[ci]) / 2, x = PAD + ci * (W + GX);
    c.forEach(function(k){
      if (items[k].real) XY[ns[items[k].i].id] = {x:x, y:y}; else DXY[k] = {x:x, y:y + DH / 2};
      y += hOf(k) + GY;
    });
  });
  var route = O(), ei;
  for (ei in chain) route[ei] = chain[ei].map(function(k){ return DXY[k]; });
  var width = Math.max(PAD * 2 + cols.length * (W + GX) - (cols.length ? GX : 0), 620);
  var per = Math.max(1, Math.floor((width - PAD * 2 + 16) / (W + 16))), y0 = PAD + graphH + (cols.length ? 12 : 0);
  loose.forEach(function(u, k){ XY[ns[u].id] = {x: PAD + (k % per) * (W + 16), y: y0 + Math.floor(k / per) * (H + GY)}; });
  var height = y0 + Math.ceil(loose.length / per) * (H + GY) + PAD - (loose.length ? GY : 0);
  return {XY:XY, route:route, W:W, H:H, GX:GX, width:width, height:Math.max(height, 120), chars:Math.floor((W - 50) / 7.1), sub:Math.floor((W - 50) / 6.7)};
}

/* one test for the map and for the table under it: the words typed in the filter, and the env chosen */
var LABEL_LINKS = 30, LABEL_CHARS = 18;
function hay(n){ return [n.label, n.kind, n.level, n.group, n.note, n.state, n.boundary, n.env].join(" ").toLowerCase(); }
function inEnv(n, env){ return !env || n.env === env || !!(n.envs && n.envs[env] === 1); }
function matches(n, q, env){ return (!q || hay(n).indexOf(q) >= 0) && inEnv(n, env); }
function nodeSub(n){ return String(n.kind || "") + (n.env ? " · " + n.env : "") + (n.state && n.state !== "done" ? " · " + n.state : ""); }
function chgOf(n){                                           /* "added", "changed" or "": a folded group speaks for its members */
  if (!CMP) return "";
  if (!Array.isArray(n.members)) return CHG[n.id] || "";
  var marks = n.members.map(function(m){ return CHG[m.id] || ""; });
  return marks.every(function(x){ return x === "added"; }) ? "added" : marks.some(Boolean) ? "changed" : "";
}
function chgMark(kind, attrs){                              /* a disc with a plus for what was added, a diamond with a dot for what changed */
  var g = sv("g", attrs);
  if (kind === "added"){ g.appendChild(sv("circle", {r:"7"})); g.appendChild(sv("path", {d:"M-3.5 0h7M0 -3.5v7"})); }
  else { g.appendChild(sv("rect", {x:"-5", y:"-5", width:"10", height:"10", rx:"2", transform:"rotate(45)"})); g.appendChild(sv("circle", {r:"1.75", "class":"dt"})); }
  return g;
}
function tipNode(n){
  return function(box){
    box.appendChild(el("b", null, n.label));
    if (chgOf(n)) box.appendChild(el("span", {"class":"m"}, T(chgOf(n)) + " · " + SINCE));
    box.appendChild(el("span", {"class":"m"}, String(n.kind || "") + (n.env ? " · " + n.env : "")));
    box.appendChild(lvTag(n.level));
    if (n.state) box.appendChild(el("span", {"class":"m"}, T("State") + ": " + n.state));
    if (n.personal_data === true) box.appendChild(el("span", {"class":"m"}, T("Personal data")));
  };
}

/* The drawing of one view. It pans by a drag on the sheet, zooms by its buttons and by ctrl or cmd with the wheel
   (a plain wheel scrolls the page), and both are a transform on one group. hooks.open(n) is called when an item is
   chosen, hooks.change() whenever what is shown changes. */
function drawMap(box, g, v, hooks){
  var labelled = g.edges.length <= LABEL_LINKS;            /* a label on every link is read only while the links are few */
  var L = layout(g.nodes, g.edges, labelled);
  var svg = sv("svg", {role:"group", "aria-label":g.nodes.length + " " + T("items")});
  var defs = sv("defs"), mk = sv("marker", {id:"arr-" + v, viewBox:"0 0 10 10", refX:"9", refY:"5", markerWidth:"7", markerHeight:"7", orient:"auto-start-reverse"});
  mk.appendChild(sv("path", {d:"M0,0 L10,5 L0,10 z", "class":"arrow"})); defs.appendChild(mk);
  var clip = sv("clipPath", {id:"nc-" + v}); clip.appendChild(sv("rect", {x:"-1.25", y:"-1.25", width:L.W + 2.5, height:L.H + 2.5, rx:"9.25"})); defs.appendChild(clip);
  svg.appendChild(defs);
  var vp = sv("g", {"class":"vp"}); svg.appendChild(vp);
  var edgeEls = [], nodeEls = O(), nodeOf = O(), taken = O(), labels = [];
  var picked = null, hover = null, query = "", env = "", isoFam = "", isoLevel = "", isoChg = "";
  var z = 1, tx = 0, ty = 0, boxH = 320, fitted = false, moved = false, paper = false, drag = null, swallow = false, api;
  g.nodes.forEach(function(n){ nodeOf[n.id] = n; });
  g.edges.forEach(function(e, ei){
    var a = L.XY[e.from], b = L.XY[e.to]; if (!a || !b) return;
    var y1 = a.y + L.H / 2, y2 = b.y + L.H / 2, d, via = L.route[ei], c = L.GX / 2, mx, my;
    if (via){
      var px = a.x + L.W, py = y1; d = "M" + px + "," + py;
      via.forEach(function(q){ d += " C" + (px + c) + "," + py + " " + (q.x - c) + "," + q.y + " " + q.x + "," + q.y + " L" + (q.x + L.W) + "," + q.y; px = q.x + L.W; py = q.y; });
      d += " C" + (px + c) + "," + py + " " + (b.x - c) + "," + y2 + " " + b.x + "," + y2;
      var mid = via[Math.floor(via.length / 2)]; mx = mid.x + L.W / 2; my = mid.y;
    } else {
      var fwd = b.x > a.x, x1 = fwd ? a.x + L.W : a.x, x2 = fwd ? b.x : (b.x === a.x ? b.x : b.x + L.W), dx = Math.max(30, Math.abs(x2 - x1) / 2), s = fwd ? 1 : -1;
      d = b.x === a.x ? "M" + a.x + "," + y1 + " C" + (a.x - 46) + "," + y1 + " " + (a.x - 46) + "," + y2 + " " + b.x + "," + y2
                      : "M" + x1 + "," + y1 + " C" + (x1 + s*dx) + "," + y1 + " " + (x2 - s*dx) + "," + y2 + " " + x2 + "," + y2;
      mx = b.x === a.x ? a.x - 34.5 : (x1 + x2) / 2; my = (y1 + y2) / 2;      /* the middle of the curve */
    }
    var lf = linkFam(e.kind);
    var p = sv("path", {d:d, "class":"edge" + (LEVELS.indexOf(e.level) >= 0 ? " " + e.level : "") + (lf ? " k-" + lf : ""), "marker-end":"url(#arr-" + v + ")"});
    p.appendChild(sv("title", null, label(e.from) + " " + e.kind + " " + label(e.to) + (e.label ? ": " + e.label : "")));
    vp.appendChild(p);
    var lab = null, text = (!e.merged && typeof e.label === "string" && e.label && e.label.length <= LABEL_CHARS) ? e.label : cut(e.kind, LABEL_CHARS);
    if (labelled && text){
      var half = text.length * 3.4 + 2;                     /* kept inside the drawing; a link that runs behind an item (the way back of a cycle) has its label just above that item */
      mx = Math.max(half + 2, Math.min(L.width - half - 2, mx));
      g.nodes.forEach(function(n){ var bx = L.XY[n.id]; if (bx && mx + half > bx.x && mx - half < bx.x + L.W && my + 4 > bx.y && my - 8 < bx.y + L.H) my = bx.y - 8; });
      var slot, tries = 0;                                  /* two links between the same items: the second label sits under the first */
      while (taken[(slot = Math.round(mx / 56) + ":" + Math.round(my / 12))] && tries++ < 12) my += 12;
      taken[slot] = 1;
      lab = sv("text", {x:Math.round(mx * 10) / 10, y:Math.round((my + 4) * 10) / 10, "class":"el"}, text); labels.push(lab);
    }
    edgeEls.push([p, e, lab]);
  });
  labels.forEach(function(t){ vp.appendChild(t); });       /* over the links, under the items */
  function label(id){ return nodeOf[id] ? nodeOf[id].label : name(id); }
  function shows(n){ return matches(n, query, env) && (!isoFam || fam(n.kind) === isoFam) && (!isoLevel || n.level === isoLevel) && (!isoChg || chgOf(n) === isoChg); }
  function paint(){
    var hit = O(), focus = picked !== null ? picked : hover, near = null;
    if (focus !== null){ near = O(); near[focus] = 1; g.edges.forEach(function(e){ if (e.from === focus) near[e.to] = 1; if (e.to === focus) near[e.from] = 1; }); }
    g.nodes.forEach(function(n){
      var on = shows(n), c = nodeEls[n.id].classList, nb = !!near && near[n.id] === 1;
      hit[n.id] = on;
      c.toggle("dim", picked !== null ? !nb : !on);
      c.toggle("fade", picked === null && hover !== null && on && !nb);
      c.toggle("sel", n.id === picked);
      c.toggle("nb", nb && n.id !== focus);
      c.toggle("hot", picked === null && n.id === hover);
    });
    edgeEls.forEach(function(pe){
      var e = pe[1], touch = focus !== null && (e.from === focus || e.to === focus), vis = !!(hit[e.from] && hit[e.to] && (!env || !e.env || e.env === env));
      var off = picked !== null ? !touch : !vis, pale = picked === null && hover !== null && vis && !touch;
      pe[0].classList.toggle("dim", off); pe[0].classList.toggle("fade", pale);
      pe[0].classList.toggle("on", picked !== null && touch); pe[0].classList.toggle("hl", picked === null && touch && vis);
      if (pe[2]){ pe[2].classList.toggle("dim", off); pe[2].classList.toggle("fade", pale); }
    });
  }
  function place(smooth){
    box.classList.toggle("now", !smooth);
    vp.style.transform = "translate(" + tx + "px," + ty + "px) scale(" + z + ")";
    var gs = 16 * z; while (gs < 12) gs *= 2;
    box.style.backgroundSize = gs + "px " + gs + "px"; box.style.backgroundPosition = tx + "px " + ty + "px";
  }
  /* The whole drawing in the sheet, never larger than life. On a narrow screen that would be too small to read, so
     the sheet opens at a readable size on its first items and is panned; "Fit" still shows it whole.
     A sheet that is not laid out has no width to fit. */
  function fit(smooth, whole){
    var cw = box.clientWidth; if (!(cw > 0) || paper) return false;
    var room = Math.max(360, Math.min(720, (window.innerHeight || 800) - 200)), zw = Math.min(1, (cw - 32) / L.width), least = cw < 640 && !whole ? .64 : 0;
    boxH = Math.round(Math.max(200, Math.min(room, L.height * Math.max(zw, least) + 32)));
    z = Math.max(.2, least, Math.min(zw, (boxH - 32) / L.height)); if (z > 1) z = 1;
    svg.style.height = boxH + "px";
    tx = L.width * z + 32 > cw ? 16 : Math.round((cw - L.width * z) / 2); ty = L.height * z + 32 > boxH ? 16 : Math.round((boxH - L.height * z) / 2);
    fitted = true; moved = false; place(smooth); return true;
  }
  function zoomAt(nz, cx, cy, smooth){
    nz = Math.max(.2, Math.min(2.5, nz)); var k = nz / z;
    tx = cx - (cx - tx) * k; ty = cy - (cy - ty) * k; z = nz; moved = true; place(smooth);
  }
  /* A chosen item stays inside the sheet and clear of the drawer, and so does what it touches when that fits:
     the sheet moves the least that shows them, and never so far that the chosen item leaves it. */
  function reveal(id){
    var e = nodeEls[id]; if (!e || paper) return;
    var r = e.getBoundingClientRect(), b = box.getBoundingClientRect(), vw = window.innerWidth || 0; if (!(b.width > 0)) return;
    var x0 = b.left + 16, x1 = Math.min(b.right, vw > 900 ? vw - 360 : b.right) - 16, y0 = b.top + 16, y1 = b.bottom - 16;
    var all = {l:r.left, r:r.right, t:r.top, b:r.bottom};
    g.edges.forEach(function(ed){
      var o = ed.from === id ? ed.to : ed.to === id ? ed.from : null, q = o !== null && nodeEls[o] ? nodeEls[o].getBoundingClientRect() : null;
      if (q){ all.l = Math.min(all.l, q.left); all.r = Math.max(all.r, q.right); all.t = Math.min(all.t, q.top); all.b = Math.max(all.b, q.bottom); }
    });
    function shift(lo, hi, a, z, na, nz){                    /* how far to move along one axis */
      var d = 0;
      if (z - a <= hi - lo){ if (a < lo) d = lo - a; else if (z > hi) d = hi - z; }
      else d = (lo + hi) / 2 - (a + z) / 2;
      if (nz + d > hi) d = hi - nz;
      if (na + d < lo) d = lo - na;
      return d;
    }
    var dx = shift(x0, x1, all.l, all.r, r.left, r.right), dy = shift(y0, y1, all.t, all.b, r.top, r.bottom);
    if (Math.abs(dx) > .5 || Math.abs(dy) > .5){ tx += dx; ty += dy; moved = true; place(true); }
  }
  function choose(id, toggle){
    if (!nodeOf[id]) return false;
    if (picked === id){ if (toggle) closeDrawer(); return true; }
    picked = id; hover = null; tipHide(); paint();
    hooks.open(nodeOf[id], api); hooks.change();
    reveal(id); return true;
  }
  g.nodes.forEach(function(n){
    var pd = n.personal_data === true, xy = L.XY[n.id], cg = chgOf(n);
    var grp = sv("g", {"class":"node fam-" + fam(n.kind) + (LEVELS.indexOf(n.level) >= 0 ? " " + n.level : ""), tabindex:"0", transform:"translate(" + xy.x + "," + xy.y + ")", role:"button",
      "aria-label":n.label + ", " + n.kind + ", " + n.level + (pd ? ", " + T("Personal data") : "") + (cg ? ", " + T(cg) : "")});
    grp.appendChild(sv("rect", {width:L.W, height:L.H, rx:"8", "class":"bx"}));
    grp.appendChild(sv("rect", {width:L.W, height:L.H, rx:"8", "class":"ol"}));
    grp.appendChild(sv("rect", {x:"-1.25", y:"-1.25", width:"4.25", height:L.H + 2.5, "class":"sp", "clip-path":"url(#nc-" + v + ")"}));
    grp.appendChild(sv("path", {d:iconPath(kindIcon(n.kind)), transform:"translate(16,9)", "class":"ic"}));
    grp.appendChild(sv("text", {x:"42", y:"21", "class":"t"}, cut(n.label, L.chars)));
    grp.appendChild(sv("text", {x:"42", y:"37", "class":"k"}, cut(nodeSub(n), L.sub)));
    if (pd){                                                /* a badge on the top right corner: this item holds personal data */
      var badge = sv("g", {"class":"pd", transform:"translate(" + (L.W - 30) + ",-7)"});
      badge.appendChild(sv("rect", {width:"24", height:"14", rx:"4"}));
      badge.appendChild(sv("text", {x:"12", y:"11", "text-anchor":"middle"}, T("PD").slice(0, 3)));
      grp.appendChild(badge);
    }
    if (cg) grp.appendChild(chgMark(cg, {"class":"cgm " + cg, transform:"translate(" + (L.W - (pd ? 44 : 12)) + ",0)"}));      /* on the top edge, beside the badge */
    grp.addEventListener("click", function(ev){ ev.stopPropagation(); choose(n.id, true); });
    grp.addEventListener("keydown", function(ev){ if (ev.key === "Enter" || ev.key === " "){ ev.preventDefault(); choose(n.id, true); } });
    grp.addEventListener("pointerenter", function(){ if (drag) return; hover = n.id; paint(); });
    grp.addEventListener("pointermove", function(ev){ if (!drag && picked !== n.id && isFinite(ev.clientX)) tipAt(ev.clientX, ev.clientY, tipNode(n)); });
    grp.addEventListener("pointerleave", function(){ if (hover === n.id){ hover = null; paint(); } tipHide(); });
    grp.addEventListener("focus", function(){ if (picked === null){ hover = n.id; paint(); tipFor(grp, tipNode(n)); } });
    grp.addEventListener("blur", function(){ if (hover === n.id){ hover = null; paint(); } tipHide(); });
    vp.appendChild(grp); nodeEls[n.id] = grp;
  });
  /* the sheet: a drag pans it, a click on it lets go of what was chosen */
  function onNode(t){ return !!(t && t.closest && t.closest(".node,.mapctl")); }
  var offs = [];
  function on(type, fn, opt){ box.addEventListener(type, fn, opt); offs.push(function(){ box.removeEventListener(type, fn, opt); }); }
  on("pointerdown", function(ev){
    swallow = false;
    if (ev.button || onNode(ev.target) || !isFinite(ev.clientX)) return;
    drag = {x:ev.clientX, y:ev.clientY, tx:tx, ty:ty, far:false, id:ev.pointerId};
  });
  on("pointermove", function(ev){
    if (!drag) return;
    var dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
    if (!drag.far && Math.abs(dx) + Math.abs(dy) < 4) return;
    if (!drag.far){ drag.far = true; box.classList.add("drag"); try { box.setPointerCapture(drag.id); } catch (e) {} }
    tx = drag.tx + dx; ty = drag.ty + dy; moved = true; place(false);
  });
  function letGo(){ if (drag && drag.far) swallow = true; drag = null; box.classList.remove("drag"); }
  on("pointerup", letGo);
  on("pointercancel", letGo);
  on("click", function(ev){
    if (swallow){ swallow = false; return; }
    if (!onNode(ev.target) && picked !== null) closeDrawer();
  });
  on("wheel", function(ev){
    if (!(ev.ctrlKey || ev.metaKey)) return;                 /* a plain wheel scrolls the page */
    ev.preventDefault();
    var b = box.getBoundingClientRect();
    zoomAt(z * Math.exp(-ev.deltaY * .0025), ev.clientX - b.left, ev.clientY - b.top, false);
  }, {passive:false});
  box.insertBefore(svg, box.firstChild);
  api = {
    filter:function(q){ query = q.trim().toLowerCase(); paint(); },
    env:function(x){ env = x || ""; paint(); },
    iso:function(kind, value){                              /* show one family, or one level; the same again shows all */
      if (kind === "fam") isoFam = isoFam === value ? "" : value; else if (kind === "chg") isoChg = isoChg === value ? "" : value; else isoLevel = isoLevel === value ? "" : value;
      paint(); hooks.change(); return kind === "fam" ? isoFam : kind === "chg" ? isoChg : isoLevel;
    },
    shows:shows,
    zoom:function(f){ zoomAt(z * f, (box.clientWidth || L.width) / 2, boxH / 2, true); },
    one:function(){ zoomAt(1, (box.clientWidth || L.width) / 2, boxH / 2, true); },
    fit:fit,
    ensure:function(){ if (!fitted || !moved) fit(false); },
    select:function(id){ return choose(id, false); },
    drop:function(id){ if (picked === id){ picked = null; paint(); hooks.change(); } },
    picked:function(){ return picked; },
    label:label, graph:g,
    end:function(){ offs.forEach(function(f){ f(); }); if (svg.parentNode) svg.parentNode.removeChild(svg); },
    /* on paper the drawing is one picture, scaled to the page; afterwards it is the sheet again */
    paper:function(on){
      paper = on;
      if (on){ svg.setAttribute("viewBox", "0 0 " + L.width + " " + L.height); svg.style.height = "auto"; vp.style.transform = "none"; }
      else { svg.removeAttribute("viewBox"); svg.style.height = boxH + "px"; if (fitted) place(false); else fit(false); }
    }};
  paint();
  return api;
}

function factsText(n){                                      /* the free pairs of an item on one line */
  var f = n.facts; if (!f || typeof f !== "object" || Array.isArray(f)) return "";
  return cut(Object.keys(f).map(function(k){ return k + ": " + f[k]; }).join("; "), 120);
}

/* everything about a chosen item: where it was read, when, its facts, what it touches, and where else it appears */
function nodeDrawer(n, v, api, ctl){
  var g = api.graph, isGroup = Array.isArray(n.members);
  openDrawer({type:"node", ref:n, fam:fam(n.kind), close:function(){ api.drop(n.id); }},
    [icon(kindIcon(n.kind)), String(n.kind || "") + " · " + T(VIEW_NAME[v] || v)], n.label, function(b){
    var d = dl(), s, src = null;
    if (n.source !== undefined && n.source !== null && n.source !== "") src = fileLink(n.source) || String(n.source);
    d.row("Level", lvTag(n.level)).row("State", n.state).row("Group", n.group).row("Env", n.env).row("Boundary", n.boundary)
     .row("Personal data", n.personal_data === true ? "yes" : "").row("Source", src, "mo").row("Change it in", M.external || isGroup ? "" : changeIn("item", n.level))
     .row("Verified", n.verified, "mo").row("Note", isGroup ? "" : n.note);
    b.appendChild(d);
    var cr = isGroup ? null : CHGROW[n.id];                 /* what changed on this item since the previous model */
    if (cr){
      s = part(b, "Changes since"); s.firstChild.textContent += " " + SINCE;
      if (cr.c === "added") s.appendChild(chgTag("added"));
      else { var cd = el("dl", {"class":"dl"}); arr(cr.ch).forEach(function(c){ if (!Array.isArray(c)) return; cd.appendChild(el("dt", null, fieldName(c[0]))); cd.appendChild(put(el("dd", {"class":"mo"}), fieldCell(c[0], c[1]), " → ", fieldCell(c[0], c[2], cr.drop === true && c[0] === "level"))); }); s.appendChild(cd); }
    }
    if (n.facts && typeof n.facts === "object" && !Array.isArray(n.facts) && Object.keys(n.facts).length){
      s = part(b, "Facts"); var fd = el("dl", {"class":"dl"});
      Object.keys(n.facts).forEach(function(k){ fd.appendChild(el("dt", null, k)); fd.appendChild(el("dd", {"class":"mo"}, valueText(n.facts[k]))); });
      s.appendChild(fd);
    }
    function linkList(title, edges, end, ic){
      if (!edges.length) return;
      var s = part(b, title);
      edges.forEach(function(e){
        var bt = el("button", {type:"button", "class":"lk"});
        put(bt, icon(ic), el("span", {"class":"w"}, api.label(e[end]) + (e.label ? ": " + e.label : "")), el("span", {"class":"m"}, e.kind));
        bt.addEventListener("click", function(){ api.select(e[end]); });
        s.appendChild(bt);
      });
    }
    if (isGroup){
      s = part(b, "Members");
      n.members.forEach(function(m){
        var bt = el("button", {type:"button", "class":"lk"});
        put(bt, icon(kindIcon(m.kind)), el("span", {"class":"w"}, m.label), el("span", {"class":"m"}, m.kind));
        bt.addEventListener("click", function(){ ctl.select(m.id); });
        s.appendChild(bt);
      });
    }
    linkList("Out", g.edges.filter(function(e){ return e.from === n.id; }), "to", "arrow");
    linkList("In", g.edges.filter(function(e){ return e.to === n.id; }), "from", "back");
    var also = isGroup ? [] : mapViewsOf(n.id).filter(function(x){ return x !== v; });
    if (also.length){
      s = part(b, "Also appears in"); var row = el("div", {"class":"also"});
      also.forEach(function(x){
        var bt = el("button", {type:"button", "class":"btn"}); put(bt, icon(x), T(VIEW_NAME[x] || x));
        bt.addEventListener("click", function(){ jump(x, n.id); }); row.appendChild(bt);
      });
      s.appendChild(row);
    }
  });
}

/* the legend is a control: a family or a level shows only that; the same again shows all */
function legend(g, api){
  var d = el("div", {"class":"legend", role:"group", "aria-label":T("Legend")}), fams = O(), lf = O(), famBtns = [], lvBtns = [];
  g.nodes.forEach(function(n){ fams[fam(n.kind)] = 1; });
  Object.keys(fams).forEach(function(f){
    var b = el("button", {type:"button", "class":"lg fam-" + f, "aria-pressed":"false"}); put(b, icon(FAMILY_ICON[f]), T(FAMILY_NAME[f]));
    b.addEventListener("click", function(){ var now = api.iso("fam", f); famBtns.forEach(function(x){ x[0].setAttribute("aria-pressed", x[1] === now ? "true" : "false"); }); });
    famBtns.push([b, f]); d.appendChild(b);
  });
  d.appendChild(el("span", {"class":"lsep"}));
  LEVELS.forEach(function(l){
    var b = el("button", {type:"button", "class":"lg", "aria-pressed":"false"}); put(b, stroke(l), T(l));
    b.addEventListener("click", function(){ var now = api.iso("level", l); lvBtns.forEach(function(x){ x[0].setAttribute("aria-pressed", x[1] === now ? "true" : "false"); }); });
    lvBtns.push([b, l]); d.appendChild(b);
  });
  var cgBtns = [], cgSeen = O();                           /* what changed since the previous model: each mark shows only its own */
  g.nodes.forEach(function(n){ var c = chgOf(n); if (c) cgSeen[c] = 1; });
  ["added", "changed"].forEach(function(c, i){
    if (!cgSeen[c]) return;
    if (!cgBtns.length) d.appendChild(el("span", {"class":"lsep"}));
    var b = el("button", {type:"button", "class":"lg", "aria-pressed":"false", title:T("Changes since") + " " + SINCE}), m = sv("svg", {viewBox:"-8 -8 16 16", width:"16", height:"16", "aria-hidden":"true"});
    m.appendChild(chgMark(c, {"class":"cgm " + c})); put(b, m, T(c));
    b.addEventListener("click", function(){ var now = api.iso("chg", c); cgBtns.forEach(function(x){ x[0].setAttribute("aria-pressed", x[1] === now ? "true" : "false"); }); });
    cgBtns.push([b, c]); d.appendChild(b);
  });
  g.edges.forEach(function(e){ var f = linkFam(e.kind); if (e.level === "planned" || e.level === "unknown") lf.dash = 1; else if (f) lf[f] = 1; });
  var first = true;
  [["data", "ln data", "data link"], ["async", "ln async", "asynchronous link"], ["dash", "ln dash", "planned or unknown link"]].forEach(function(x){
    if (!lf[x[0]]) return;
    if (first){ d.appendChild(el("span", {"class":"lsep"})); first = false; }
    var s = el("span", {"class":"lg"}), ln = sv("svg", {viewBox:"0 0 28 8", width:"28", height:"8", "class":x[1], "aria-hidden":"true"});
    ln.appendChild(sv("line", {x1:"1", y1:"4", x2:"27", y2:"4"})); put(s, ln, T(x[2])); d.appendChild(s);
  });
  if (g.nodes.some(function(n){ return n.personal_data === true; })){
    var s = el("span", {"class":"lg pdk"}); put(s, el("i", {"class":"pdl"}, T("PD").slice(0, 3)), T("Personal data")); d.appendChild(s);
  }
  return d;
}

var maps = O();                                             /* per view: how to choose an item from anywhere on the page */
function mapView(sec, v){
  var all = viewGraph(v, false);
  if (!all.nodes.length){ sec.appendChild(el("div", {"class":"empty"}, (own(EMPTY, v) ? EMPTY[v] : "Nothing in the model for this view."))); return; }
  var hasGroups = all.nodes.some(function(n){ return n.group; });
  var folded = hasGroups && all.nodes.length > 40;
  var tools = el("div", {"class":"tools"}), field = el("span", {"class":"field"}), q = el("input", {type:"search", "class":"in", placeholder:T("Filter by name, kind, level"), "aria-label":T("Filter")});
  put(field, icon("search"), q); tools.appendChild(field);
  var tg = null, api = null, env = "", items = null, shownOf = el("div", {"class":"sub count"});
  if (hasGroups){ tg = el("button", {type:"button", "class":"btn"}); tools.appendChild(tg); }
  tools.appendChild(put(el("span", {"class":"m np"}), T("Drag to pan"), el("span", {"class":"dk"}, " · ctrl / cmd + wheel")));
  sec.appendChild(tools);
  /* the filter, the env chosen and what the legend isolates hide the same rows in the table as they dim on the map */
  function sync(){
    if (!items) return;
    var n = 0, pick = api ? api.picked() : null;
    items.rowsOf.forEach(function(x){ var ok = api ? api.shows(x.r) : true; x.tr.hidden = !ok; if (ok) n++; x.tr.classList.toggle("sel", pick !== null && x.r.id === pick); });
    shownOf.textContent = n + " " + T("of") + " " + items.rowsOf.length + " " + T("shown");
  }
  /* one button per env named in the view, after "All" */
  var seen = O(), envs = [], envButtons = [];
  all.nodes.concat(all.edges).forEach(function(x){ if (typeof x.env === "string" && x.env && !seen[x.env]){ seen[x.env] = 1; envs.push(x.env); } });
  if (envs.length){
    var row = el("div", {"class":"tools envs", role:"group", "aria-label":T("Env")});
    row.appendChild(el("span", {"class":"sub"}, T("Env")));
    [""].concat(envs.sort()).forEach(function(name){
      var b = el("button", {type:"button", "class":"btn", "aria-pressed":name === "" ? "true" : "false"}, name === "" ? T("All") : name);
      b.addEventListener("click", function(){
        env = name; envButtons.forEach(function(x){ x[0].setAttribute("aria-pressed", x[1] === env ? "true" : "false"); });
        api.env(env); sync();
      });
      envButtons.push([b, name]); row.appendChild(b);
    });
    sec.appendChild(row);
  }
  var box = el("div", {"class":"mapbox"}), ctl = el("div", {"class":"mapctl", role:"group", "aria-label":"Zoom"}), lg = el("div");
  [["minus", .8, "Zoom out"], ["plus", 1.25, "Zoom in"], ["fit", -1, "Fit to width"], ["1:1", 0, "Actual size"]].forEach(function(zb){
    var b = el("button", {type:"button", "class":"btn", "aria-label":T(zb[2]), title:T(zb[2])});
    if (own(IC, zb[0])) b.appendChild(icon(zb[0])); else b.textContent = T(zb[0]);
    b.addEventListener("click", function(ev){ ev.stopPropagation(); if (zb[1] === -1) api.fit(true, true); else if (zb[1] === 0) api.one(); else api.zoom(zb[1]); });
    ctl.appendChild(b);
  });
  box.appendChild(ctl);
  sec.appendChild(box); sec.appendChild(lg);
  var me = {
    select:function(id){                                    /* an item folded into its group is shown again before it is chosen */
      if (api.select(id)) return;
      if (folded && all.nodes.some(function(n){ return n.id === id; })){ folded = false; render(); api.select(id); }
    },
    ensure:function(){ api.ensure(); },
    paper:function(on){ api.paper(on); }};
  function render(){
    if (api && api.picked() !== null) closeDrawer();
    if (api) api.end();
    lg.textContent = "";
    var g = viewGraph(v, folded);
    api = drawMap(box, g, v, {open:function(n, a){ nodeDrawer(n, v, a, me); }, change:sync});
    lg.appendChild(legend(g, api)); api.env(env); api.filter(q.value); api.fit(false);
    if (tg) tg.textContent = T(folded ? "Expand groups" : "Fold groups");
  }
  if (tg) tg.addEventListener("click", function(){ folded = !folded; render(); sync(); });
  q.addEventListener("input", function(){ api.filter(q.value); sync(); });
  render();
  maps[v] = me;
  var head = el("div", {"class":"blk"}); head.appendChild(el("h2", null, T("Items"))); head.appendChild(shownOf);
  var cols = [["Item","label"],["Kind","kind"],["Group","group"],["Level", function(n){ return lvTag(n.level); }],["State","state"],["Env","env"],["Boundary","boundary"],
    ["Personal data", function(n){ return n.personal_data === true ? "yes" : ""; }],["Verified","verified","nw"]];
  if (!M.external) cols.push(["Source","source","src"]);
  cols.push(["Note","note","wd2"]);
  if (!M.external) cols.push(["Facts", factsText, "el"]);
  items = table(cols, all.nodes, {pick:function(n){ me.select(n.id); }}); head.appendChild(items); sec.appendChild(head); sync();
  if (all.edges.length){
    var lh = el("div", {"class":"blk"}); lh.appendChild(el("h2", null, T("Links")));
    var ec = [["From", function(e){ return name(e.from); }],["", "kind"],["To", function(e){ return name(e.to); }],["What","label"],["Env","env"],["Level", function(e){ return lvTag(e.level); }],["Verified","verified","nw"]];
    if (!M.external) ec.push(["Source","source","src"]);
    lh.appendChild(table(ec, all.edges)); sec.appendChild(lh);
  }
}

function unitsTable(){
  var cols = [["Unit","label"],["Kind","kind"],["Version","version","src nw"],["State", function(u){ return (u.state || "") + (unitLate(u) ? " · " + T("Late") : ""); }],["From","start","nw"],["To", function(u){ return u.end || (u.due ? T("due") + " " + u.due : ""); }, "nw"],
    ["Progress", function(u){ return u.total ? bar(u.done||0, u.total) : ""; }],["", function(u){ return u.total ? (u.done||0) + " / " + u.total : ""; }, "num"]];
  if (!M.external){ cols.push(["Range","range","src nw"]); cols.push(["Document","doc","src nw"]); }
  return table(cols, M.units || [], {pick:function(u){ if (u && typeof u === "object") pickUnit(u, true); }});
}
/* The repository build knows two totals, or "not read". The internal build counts from the register, by severity.
   A zero means something was read and nothing is open; anything else is "not read". */
function nr(c){ return c === "not read" || c === undefined || c === null; }
function total(c){ if (nr(c)) return 0; if (typeof c === "number") return isFinite(c) && c > 0 ? Math.floor(c) : 0; return Object.keys(c).reduce(function(t, k){ return t + num(c[k]); }, 0); }
function shown(c){ return nr(c) ? "not read" : total(c); }
function secCounts(){
  if (RES){
    var srcs = Array.isArray(RES.signals_sources_read) ? RES.signals_sources_read : [], checked = Array.isArray(RES.checked) ? RES.checked : [];
    return {date:RES.generated || M.generated, full:true,
            findings: checked.length ? count((RES.findings||[]).filter(function(f){ return !CLOSED.test(f.state||"open") && (f.state||"open") !== "accepted"; }), "severity", sevOf) : "not read",
            alerts: srcs.length ? count((RES.signals||[]).filter(function(x){ return !CLOSED.test(x.state||""); }), "severity", sevOf) : "not read"};
  }
  var sc = M.security_counts; if (!sc || typeof sc !== "object") return null;
  function one(v){ return typeof v === "number" && isFinite(v) && v >= 0 ? Math.floor(v) : "not read"; }
  return {date:sc.date, findings:one(sc.findings_open), alerts:one(sc.alerts_open)};
}
var BUILD = M.external ? "external copy" : RES ? "internal build" : "repository build";
var SUBTITLE = T("Model of") + " " + (M.generated || "?") + " · " + T("dated snapshot") + (M.profile ? " · " + M.profile : "") +
  (M.external ? " · external copy" + ((M.external_views||[]).some(function(v){ return v !== "code" && v !== "delivery"; }) ? " for a named reader, with " + (M.external_views||[]).join(", ") + ": not for a public place" : ": open tier only") + ", no security, no network, no sources" : RES ? " · internal build: holds open findings, keep it out of every repository" : " · repository build: security as totals only" + (M.security_counts ? "" : ", not reviewed"));

/* a stat card is a number: its label, the figure, and what it compares to */
function stat(holder, value, label, id, note, cls, est){
  var c = el("div", {"class":"card stat"}), big = typeof value === "number" ? fmt(value) : String(value);
  if (id) c.setAttribute("data-card", id);
  var l = el("div", {"class":"l"}); put(l, el("span", null, T(label)), est ? el("span", {"class":"m"}, T("estimate")) : null); c.appendChild(l);
  c.appendChild(el("div", {"class":"n" + (big.length > 9 ? " s" : "") + (cls ? " " + cls : "")}, big));
  if (note) c.appendChild(put(el("div", {"class":"d"}), note));
  holder.appendChild(c); return c;
}
function head(sec, title, sub){
  var h = el("header", {"class":"vh"}); h.appendChild(el("h1", null, title));
  if (sub) h.appendChild(el("p", {"class":"sub"}, sub));
  sec.appendChild(h); return h;
}
function block(sec, title){
  var b = el("div", {"class":"blk"}); if (title) b.appendChild(el("h2", null, T(title))); sec.appendChild(b); return b;
}
/* a series is a list of [name, value] rows: anything else in it is passed over, so a malformed figure cannot stop the page */
function rowsOf(x){ return (x && Array.isArray(x.series) ? x.series : []).filter(function(r){ return Array.isArray(r) && r.length >= 2; }).map(function(r){ return [valueText(r[0]), r[1]]; }); }
function plainValue(f){                                     /* "v2.6.0 (2026-11-10)" as the value and what stands in brackets after it */
  var v = typeof f.value === "number" ? f.value : valueText(f.value), m = typeof v === "string" ? /^(.{1,24}?) \((.{1,40})\)$/.exec(v) : null;
  return m ? [m[1], m[2]] : [v, ""];
}

/* ---- delivery performance: the four measures a delivery team is judged by. Four numbers, each with what it
   compares to and its period; the word proxy on one that came from the repository and not from the platform.
   A measure the figures file does not hold is "not read". A card opens the panel: definition, source, level ---- */
var DP = [
 ["deploy_frequency", "Deploy frequency", "per week", "How often a change reaches production: the production deploys of the period, per week."],
 ["lead_time_changes", "Lead time for changes", "h", "From the first commit of a change to its arrival in production, or to its merge where deploys are not readable: the figure says which. The median over the period."],
 ["change_failure_rate", "Change failure rate", "%", "The deploys followed by a rollback, a hotfix or an incident, over all the deploys of the period."],
 ["time_to_restore", "Time to restore", "h", "From an incident opened to the same incident resolved: the median over the period. A repository cannot know it, so it is read from the incident tool and is never a proxy."]];
function hasFig(f){ return !!f && typeof f === "object" && !Array.isArray(f) && f.value !== undefined && f.value !== null && f.value !== ""; }
function hadFig(f){ var p = f && f.previous; return p && typeof p === "object" && !Array.isArray(p) && own(p, "value") && valueText(p.value) !== "" ? p : null; }
function dpText(v, unit){                                   /* the figure and its unit, as a card writes them: hours become days from the second day on */
  if (typeof v !== "number" || !isFinite(v)) return [cut(valueText(v), 40), ""];
  if (unit === "h") return v >= 48 ? [fmt(Math.round(v / 2.4) / 10), "d"] : [fmt(Math.round(v * 10) / 10), "h"];
  return unit === "%" ? [fmt(Math.round(v * 10) / 10) + "%", ""] : [fmt(Math.round(v * 10) / 10), T(unit)];
}
function dpLine(v, unit){ var t = dpText(v, unit); return t[0] + (t[1] ? " " + t[1] : ""); }
function isProxy(f){ return !!f && f.level === "proxy"; }
function pickFigure(d, f, ref){
  if (selected("figure", ref)){ closeDrawer(); return; }
  openDrawer({type:"figure", ref:ref}, [icon("delivery"), T("Figure")], T(d[1]), function(b){
    var x = dl(), p = hadFig(f), s, lvl = null;
    if (f && f.level === "observed") lvl = lvTag("observed"); else if (isProxy(f)) lvl = "proxy" + (f.heuristic ? " · " + T("estimate") : "");
    x.row("Value", f ? dpLine(f.value, d[2]) : "not read", "mo");
    if (p) x.row("Before", dpLine(p.value, d[2]) + (p.date ? " (" + valueText(p.date) + ")" : ""), "mo");
    if (f) x.row("Figure", valueText(f.label)).row("Period", valueText(f.period), "mo").row("Source", valueText(f.source)).row("Level", lvl)
            .row("Date", valueText(f.date), "mo").row("How it was produced", valueText(f.command), "mo");
    x.row("Change it in", changeIn("figure")); b.appendChild(x);
    s = part(b, "Definition"); s.appendChild(el("p", null, d[3]));
    if (f && f.note){ s = part(b, "Note"); s.appendChild(el("p", null, valueText(f.note))); }
  });
}
function deliveryPerf(sec){
  if (M.external || !DP.some(function(d){ return hasFig(factBy[d[0]]); })) return;
  var b = block(sec, "Delivery performance"), stats = el("div", {"class":"stats n4"}), cards = [];
  stats.style.setProperty("--cols", 4);
  DP.forEach(function(d){
    var f = hasFig(factBy[d[0]]) ? factBy[d[0]] : null, ref = f || d, p = hadFig(f), t = dpText(f ? f.value : "not read", d[2]);
    var c = el("div", {"class":"card stat pk", role:"button", tabindex:"0", "data-card":d[0]}), l = el("div", {"class":"l"}), n = el("div", {"class":"n" + (!t[1] && t[0].length > 9 ? " s" : "")}), foot = el("div", {"class":"d"});
    put(l, el("span", null, T(d[1])), isProxy(f) ? el("i", {"class":"tag pxy"}, "proxy") : null);
    put(n, t[0], t[1] ? el("small", null, t[1]) : null);
    foot.appendChild(el("div", {"class":"wh"}, f ? cut(valueText(f.label), 120) : d[0] === "time_to_restore" ? "read from the incident tool, never from the repository" : "not in the figures file"));
    if (p) foot.appendChild(put(el("div"), T("was") + " " + dpLine(p.value, d[2]) + (p.date ? " " + T("on") + " " : ""), p.date ? el("span", {"class":"nw"}, valueText(p.date)) : null));
    if (f && f.period){                                     /* two dates break between them, never inside one */
      var pm = /^(\S{1,12}) to (\S{1,12})$/.exec(valueText(f.period));
      foot.appendChild(pm ? put(el("div"), el("span", {"class":"nw"}, pm[1]), " → ", el("span", {"class":"nw"}, pm[2])) : el("div", null, cut(valueText(f.period), 40)));
    }
    put(c, l, n, foot); press(c, function(){ pickFigure(d, f, ref); });
    stats.appendChild(c); cards.push([c, ref]);
  });
  b.appendChild(stats);
  selWatch.push(function(){ cards.forEach(function(x){ x[0].classList.toggle("sel", selected("figure", x[1])); }); });
}

/* ---- module status, read at the code host: one row per module label, its state computed there by a fixed rule ---- */
var MOD_MARK = {planned:"planned", "in build":"progress", done:"closed"};
function modulesBlock(sec){
  var f = factBy.module_status; if (M.external || !f || typeof f !== "object" || !Array.isArray(f.series)) return;
  var rows = rowsIn(f.series).filter(function(r){ return typeof r.label === "string" && r.label; }).slice(0, 500);
  if (!rows.length) return;
  var b = block(sec, "Modules, from the code host");
  b.appendChild(el("div", {"class":"sub count"}, [valueText(f.date), valueText(f.period), valueText(f.source)].filter(Boolean).map(function(x){ return cut(x, 80); }).join(" · ")));
  function n(k){ return function(r){ return typeof r[k] === "number" && isFinite(r[k]) ? fmt(r[k]) : ""; }; }
  function state(r){
    var st = cut(valueText(r.state), 24), s = el("span", {"class":"ms" + (own(MOD_MARK, st) ? "" : " off")});
    if (own(MOD_MARK, st)){ var g = sv("svg", {viewBox:"0 0 12 12", width:"12", height:"12", "aria-hidden":"true"}); g.appendChild(sv("circle", {cx:"6", cy:"6", r:"4.5", "class":MOD_MARK[st]})); s.appendChild(g); }
    return put(s, st);
  }
  b.appendChild(table([["Module", function(r){ return cut(r.label, 120); }], ["State", state, "nw"], ["Open", n("open"), "num"], ["Closed", n("closed"), "num"], ["Merged", n("merged"), "num"],
    ["Last merge", function(r){ return cut(valueText(r.last_merge), 10); }, "num"]], rows));
}

/* ---- changes since the previous model. Every row was worked out when the page was built; here it is only written ---- */
var FIELD = {level:"Level", state:"State", source:"Source", verified:"Verified", env:"Env"};
function fieldName(f){ return own(FIELD, f) ? T(FIELD[f]) : String(f); }
function fieldCell(f, v, drop){
  if (v === "" || v === undefined || v === null) return "";
  var s = f === "level" ? lvTag(String(v)) : el("span", null, String(v));
  if (drop) s.classList.add("dn"); return s;
}
function chgTag(c){
  var cls = c === "added" || c === "opened" ? (c === "added" ? "added" : "") : c === "removed" ? "removed" : c === "closed" ? "closed" : c === "late" ? "late" : "changed";
  return el("span", {"class":"cg" + (cls ? " " + cls : "")}, c === "closed" ? T("Closed").toLowerCase() : c === "late" ? T("Late").toLowerCase() : c === "state" ? T("State").toLowerCase() : T(String(c)));
}
function cmpTotal(){
  if (!CMP) return 0;
  return rowsIn(CMP.items).filter(function(r){ return r.c !== "changed" || r.mark === true; }).length + rowsIn(CMP.links).filter(function(r){ return r.c !== "changed" || r.mark === true; }).length +
    rowsIn(CMP.units).length + rowsIn(CMP.drift).length + (Array.isArray(CMP.drift_count) ? 1 : 0) + rowsIn(CMP.security).length + rowsIn(CMP.figures).length;
}
function changes(sec){
  var it = rowsIn(CMP.items), lk = rowsIn(CMP.links), un = rowsIn(CMP.units), dr = rowsIn(CMP.drift), sc = rowsIn(CMP.security), fg = Array.isArray(CMP.figures) ? rowsIn(CMP.figures) : null;
  var dc = Array.isArray(CMP.drift_count) ? CMP.drift_count : null, unitBy = O();
  UNITS.forEach(function(u){ unitBy[String(u.id)] = u; });
  function n(list, c){ return list.filter(function(r){ return r.c === c && (c !== "changed" || r.mark === true); }).length; }
  head(sec, T("Changes since") + " " + SINCE, SINCE + " → " + valueText(CMP.to || M.generated) + " · " + (M.external ? "items matched by kind and name; drift as a count, no security" : "items matched by id; security as totals only"));
  if (!cmpTotal() && !it.length && !lk.length){ sec.appendChild(el("div", {"class":"empty"}, "Nothing changed between the two models: no item, link, unit of work or drift row was added, removed or changed" + (fg ? ", and no figure moved." : ". The figures were not compared."))); return; }
  /* 1. how much changed, in five numbers */
  var stats = el("div", {"class":"stats n5 many odd"}); stats.style.setProperty("--cols", 5);
  function card(label, bits, note){
    var c = el("div", {"class":"card stat"}), nn = el("div", {"class":"n cgn"});
    c.appendChild(put(el("div", {"class":"l"}), el("span", null, T(label))));
    bits.forEach(function(x, i){ put(nn, i ? " " : "", el("span", {"class":x[2] || ""}, x[0])); });
    put(c, nn, el("div", {"class":"d"}, note)); stats.appendChild(c);
  }
  function trio(list){ var a = n(list, "added"), r = n(list, "removed"), c = n(list, "changed"); return [["+" + a, 0, a ? "add" : "z"], ["−" + r, 0, r ? "rem" : "z"], ["~" + c, 0, c ? "" : "z"]]; }
  function duo(a, b){ return [[String(a), 0, a ? "" : "z"], ["·", 0, "z"], [String(b), 0, b ? "" : "z"]]; }
  var trioNote = T("added") + " · " + T("removed") + " · " + T("changed"), duoNote = T("opened") + " · " + T("Closed").toLowerCase();
  card("Items", trio(it), trioNote); card("Links", trio(lk), trioNote);
  card("Units of work", duo(n(un, "opened"), n(un, "closed")), duoNote);
  if (dc) card("Drift rows", [[valueText(dc[0]), 0, "z"], ["→", 0, "z"], [valueText(dc[1])]], T("Before") + " → " + T("Now"));
  else card("Drift rows", duo(n(dr, "opened"), n(dr, "closed")), duoNote);
  card("Figures", fg ? [[String(fg.length), 0, fg.length ? "" : "z"]] : [["not compared", 0, "z"]], fg ? T("changed") : "no previous figures file");
  if (!fg) stats.lastChild.querySelector(".n").classList.add("s");
  sec.appendChild(stats);
  /* 2. the rows: one per thing added or removed, one per field that changed */
  function flat(list){
    var out = [];
    list.forEach(function(r){
      if (r.c !== "changed"){ out.push({r:r, c:r.c, f:"", a:r.c === "removed" ? r.level : "", b:r.c === "added" ? r.level : "", lf:"level"}); return; }
      arr(r.ch).forEach(function(c){ if (Array.isArray(c)) out.push({r:r, c:"changed", f:fieldName(c[0]), a:c[1], b:c[2], lf:c[0], drop:r.drop === true && c[0] === "level", again:r.mark !== true}); });
    });
    return out;
  }
  function fold(blk, t, what){                              /* rows that only say an item was verified again are kept folded */
    var rest = t.rowsOf.filter(function(x){ return x.r.again === true; }); if (!rest.length) return;
    var line = el("div", {"class":"tools np"}), more = el("button", {type:"button", "class":"btn", "aria-expanded":"false"}), open = false;
    line.style.margin = "12px 0 0";
    function set(v){ open = v; rest.forEach(function(x){ x.tr.hidden = !open; }); more.setAttribute("aria-expanded", open ? "true" : "false"); more.textContent = open ? T("Close") : T("All") + " " + t.rowsOf.length; }
    more.addEventListener("click", function(){ set(!open); });
    put(line, more, el("span", {"class":"m"}, rest.length + " " + what + " verified again, with no other change")); set(false);
    folds.push(function(){ set(true); }); blk.appendChild(line);
  }
  var cells = [["Field","f"],["Before", function(x){ return fieldCell(x.lf, x.a); }],["Now", function(x){ return fieldCell(x.lf, x.b, x.drop); }]], b, t;
  if (it.length){
    b = block(sec, "Items");
    t = table([["Change", function(x){ return chgTag(x.c); }, "nw"],["Item", function(x){ return x.r.label; }],["Kind", function(x){ return x.r.kind; }]].concat(cells), flat(it),
      {pick:function(x){ var id = x.r.id, vs = x.c === "removed" || id === undefined || id === null ? [] : mapViewsOf(id); if (vs.length) jump(vs[0], id); }});
    b.appendChild(t); fold(b, t, "items");
  }
  if (lk.length){
    b = block(sec, "Links");
    t = table([["Change", function(x){ return chgTag(x.c); }, "nw"],["From", function(x){ return x.r.from; }],["", function(x){ return x.r.kind; }],["To", function(x){ return x.r.to; }]].concat(cells), flat(lk));
    b.appendChild(t); fold(b, t, "links");
  }
  if (un.length){
    b = block(sec, "Units of work");
    t = table([["Change", function(x){ return chgTag(x.c); }, "nw"],["Unit","label"],["Before","from"],["Now","to"]], un,
      {pick:function(x){ var u = x.id === undefined || x.id === null ? null : unitBy[String(x.id)]; if (u) pickUnit(u, true); }});
    selWatch.push((function(tt){ return function(){ tt.rowsOf.forEach(function(x){ var u = x.r.id === undefined || x.r.id === null ? null : unitBy[String(x.r.id)]; x.tr.classList.toggle("sel", !!u && selected("unit", u)); }); }; })(t));
    b.appendChild(t);
  }
  if (dr.length){
    b = block(sec, "Drift");
    b.appendChild(table([["Change", function(x){ return chgTag(x.c); }, "nw"],["Kind","kind","nw"],["What","what"]], dr,
      {pick:function(x){ var hit = null; arr(M.drift).forEach(function(d){ if (!hit && d && typeof d === "object" && String(d.kind) === x.kind && String(d.what) === x.what) hit = d; }); if (hit && x.c === "opened") pickDrift(hit, true); }}));
  }
  if (sc.length){
    b = el("div", {"class":"blk"}); b.appendChild(el("h2", null, "Security, as totals only")); sec.appendChild(b);
    b.appendChild(table([["What","what"],["Before", function(x){ return valueText(x.from); }, "num"],["Now", function(x){ return valueText(x.to); }, "num"]], sc));
  }
  if (fg && fg.length){
    b = block(sec, "Figures");
    b.appendChild(table([["Figure","label"],["Before", function(x){ return cut(valueText(x.from), 80); }],["Date","from_date","nw"],["Now", function(x){ return cut(valueText(x.to), 80); }],["Date","to_date","nw"]], fg));
  }
}

function overview(sec){
  var lv = count(NODES, "level"), sc = secCounts();
  var dates = NODES.map(function(n){ return n.verified; }).filter(Boolean).sort();
  /* 1. what this page is: the product, the date of the model, the build, and how much of it was seen */
  var h = el("header", {"class":"vh"}), strip = el("div", {"class":"strip", id:"strip"});
  h.appendChild(el("h1", {id:"title"}, M.product || "System"));
  h.appendChild(el("p", {"class":"sub", id:"subtitle"}, SUBTITLE));
  LEVELS.forEach(function(k){ strip.appendChild(lvTag(k, lv[k]||0)); });
  if ((M.sources_not_read||[]).length) strip.appendChild(el("span", {"class":"nr"}, "not read: " + M.sources_not_read.map(function(x){ return x.resource; }).join(", ")));
  h.appendChild(strip); sec.appendChild(h);

  /* 2. delivery in numbers: each card only where its figure is in the figures file */
  var stats = el("div", {"class":"stats"});
  function was(f){                                          /* what a figure compares to: the value it had and the day it had it */
    var p = f.previous, v;
    if (!p || typeof p !== "object" || Array.isArray(p) || !own(p, "value") || valueText(p.value) === "") return null;
    v = plainValue(p)[0];
    return put(el("span"), T("was") + " " + (typeof v === "number" ? fmt(v) : v) + (p.date ? " " + T("on") + " " : ""), p.date ? el("span", {"class":"nw"}, valueText(p.date)) : null);
  }
  function figure(id, label, cls){
    var f = factBy[id]; if (!f || typeof f !== "object" || f.value === undefined || f.value === null || f.value === "") return false;
    var pv = plainValue(f);
    stat(stats, pv[0], label, id, was(f) || pv[1] || valueText(f.date), cls, !!f.heuristic); return true;
  }
  figure("last_tag", "Last release", "key"); figure("commits_since_tag", "Commits since it");
  if (!figure("test_cases", "Tests")) figure("test_files", "Test files");
  figure("dependencies_direct", "Direct dependencies");
  if (UNITS.some(function(u){ return u.due; })){ var nl = UNITS.filter(function(u){ return unitLate(u); }).length; stat(stats, nl, "Units late", "units_late", M.generated || "", nl ? "neg" : ""); }
  figure("deploys_period", "Deploys"); figure("pipeline_failures", "Failed pipeline runs"); figure("open_defects", "Open defects");
  var ns = stats.children.length;
  if (ns){
    stats.style.setProperty("--cols", ns <= 6 ? ns : Math.ceil(ns / 2));
    stats.classList.add("n" + ns);
    if (ns > 4) stats.classList.add("many");
    if (ns % 2) stats.classList.add("odd");
    if (ns === 7) stats.firstChild.classList.add("w2");
    sec.appendChild(stats);
  }
  deliveryPerf(sec);

  /* 3. the release history, and beside it what the last three closed units were about */
  var rowA = el("div", {"class":"lead"}), hist = el("div", {"class":"card hist"}), hh = el("div", {"class":"ch"}), holder = el("div", {"class":"track"});
  var dated = UNITS.filter(function(u){ return unitWhen(u) !== null; }).length >= 2;
  put(hh, el("h3", null, T("Release history")), dated ? unitKeys(true) : null); put(hist, hh, holder); rowA.appendChild(hist);
  var last = CLOSED_U.slice(-3).reverse();
  if (last.length){
    var lc = el("div", {"class":"card latest"}), lh = el("div", {"class":"ch"}), ul = el("ul", {"class":"log"});
    lh.appendChild(el("h3", null, T("Latest changes")));
    if (sections.releases){ var allb = el("button", {type:"button", "class":"tb m"}, T("Releases") + " " + CLOSED_U.length); allb.addEventListener("click", function(){ show("releases"); }); lh.appendChild(allb); }
    last.forEach(function(u){
      var li = el("li"), t = el("div", {"class":"t"}), b = el("button", {type:"button", "class":"tb"}, unitTitle(u));
      var ver = typeof u.version === "string" && u.version && unitTitle(u).indexOf(u.version) < 0 ? u.version : "";
      b.addEventListener("click", function(){ pickUnit(u); });
      put(t, b, el("span", {"class":"m"}, [ver, u.end || u.start].filter(Boolean).join(" · "))); li.appendChild(t);
      if (typeof u.summary === "string" && u.summary) li.appendChild(el("p", null, u.summary));
      put(li, highlights(u, 3), linkRow(u, false, true)); ul.appendChild(li);
    });
    put(lc, lh, ul); rowA.appendChild(lc);
  } else rowA.className = "lead solo";
  sec.appendChild(rowA);
  var tr = track(holder); if (tr) redrawn("overview", tr.draw);

  /* 4. evidence: how much of the system was seen running, and what the model rests on */
  if (NODES.length){
    var card = el("div", {"class":"card evid"}), eh = el("div", {"class":"ch"}), ev = el("div", {"class":"ev"}), left = el("div"), barEl = el("div", {"class":"evbar", role:"img"}), keys = el("div", {"class":"evk"}), kv = el("dl", {"class":"kv"});
    eh.appendChild(el("h3", null, T("Evidence: how much of the system was seen running")));
    LEVELS.forEach(function(k){
      var n = lv[k] || 0, cell = el("div");
      if (n){ var seg = el("i", {"class":k, title:n + " " + k}); seg.style.flex = n + " 0 0"; barEl.appendChild(seg); }
      put(cell, el("b", null, n), lvTag(k), el("span", {"class":"m"}, Math.round(100 * n / NODES.length) + "%")); keys.appendChild(cell);
    });
    barEl.setAttribute("aria-label", LEVELS.map(function(k){ return (lv[k] || 0) + " " + k; }).join(", "));
    function pair(k, v, raw){ var box = el("div"); put(box, el("dt", null, raw ? k : T(k)), el("dd", null, v)); kv.appendChild(box); }
    pair("items in the model", fmt(NODES.length)); pair("links", fmt(EDGES.length)); pair("oldest verification", dates[0] || "-");
    pair("drift rows", M.external ? num(M.drift_count) : (M.drift||[]).length);
    if (!M.external){ pair("open findings", sc ? shown(sc.findings) : "not reviewed", true); pair("open alerts", sc ? shown(sc.alerts) : "not read", true); }
    else pair("resources not read", num(M.not_read_count));
    put(left, barEl, keys); put(ev, left, kv); put(card, eh, ev);
    if ((M.sources_not_read||[]).length) card.appendChild(el("div", {"class":"ev-n"}, T("Not read in this run") + ": " + M.sources_not_read.map(function(x){ return x.resource; }).join(", ")));
    rowA.appendChild(card);
  }

  /* 5. activity as the one wide chart of this block; everything else that carries a series is a ranked list */
  var drawn = O(), lists = [], f, actCard = null, side = null, actHolder = null;
  function series(id){ var f = factBy[id]; drawn[id] = 1; return f && typeof f === "object" && rowsOf(f).length ? f : null; }
  function note(f){ return (f.heuristic ? T("estimate") + " · " : "") + valueText(f.date); }
  if ((f = series("activity_weekly"))){
    actCard = el("div", {"class":"card actc"}); var ah = el("div", {"class":"ch"}); actHolder = el("div", {"class":"act"});
    put(ah, el("h3", null, valueText(f.label)), el("span", {"class":"m"}, (typeof f.value === "number" ? fmt(f.value) : valueText(f.value)) + " " + T("in the period") + " · " + valueText(f.date)));
    put(actCard, ah, actHolder);
  }
  if ((f = series("code_by_folder"))) side = listCard(valueText(f.label), rowsOf(f), T("estimate, by file extension") + " · " + valueText(f.date), {tone:"code"});
  if ((f = series("languages"))) lists.push(listCard("Languages, lines of code", rowsOf(f), T("estimate, by file extension") + " · " + valueText(f.date), {tone:"code"}));
  if ((f = series("churn"))) lists.push(listCard(valueText(f.label), rowsOf(f), T("changes concentrate where risk does") + " · " + valueText(f.date), {tail:true, tone:"hot"}));
  /* every other figure that carries a series, titled with the figure's own label. Where the values are not numbers
     (the version each file states), each value is written and no bar is drawn */
  FACTS.forEach(function(x){
    if (!x || typeof x !== "object" || !Array.isArray(x.series) || x.id === "module_status" || (x.id !== undefined && drawn[x.id])) return;
    if (x.id !== undefined) drawn[x.id] = 1;
    var rs = rowsOf(x).slice(0, 40);
    var plain = x.id === "versions" || rs.some(function(r){ return typeof r[1] !== "number" || !isFinite(r[1]); });
    if (rs.length) lists.push(listCard(valueText(x.label || x.id), rs.map(function(r){ return plain ? [r[0], 0, valueText(r[1])] : (x.id === "single_author_folders" && r[1] === 1 ? [r[0], r[1], r[2], "one"] : r); }), note(x), {plain:plain, tail:true, tone:Object.prototype.hasOwnProperty.call(TONE_OF, x.id) ? TONE_OF[x.id] : ""}));
  });
  if (RES && sc){                                         /* by severity only where the register is: the internal build */
    if (total(sc.findings)) lists.push(listCard("Open findings by severity", sevRows(sc.findings), sc.date || ""));
    if (total(sc.alerts)) lists.push(listCard("Open alerts by severity", sevRows(sc.alerts), "severity as each source states it · " + (sc.date || "")));
  }
  if (actCard && !side && lists.length) side = lists.shift();
  if (!actCard && side){ lists.unshift(side); side = null; }
  if (actCard || lists.length){
    var act = block(sec, actCard ? "Activity" : "Figures");
    if (actCard){ var rowB = el("div", {"class":"row " + (side ? "r21" : "r1")}); rowB.style.marginTop = "0"; put(rowB, actCard, side); act.appendChild(rowB); }
    if (lists.length){                                    /* three to a row; a last row is never left with a hole */
      var nl2 = lists.length, rowC = el("div", {"class":"row " + (nl2 === 1 ? "r1" : nl2 === 2 || nl2 === 4 ? "r2" : "r3")}); if (!actCard) rowC.style.marginTop = "0";
      lists.forEach(function(c){ rowC.appendChild(c); });
      if (nl2 > 4 && nl2 % 3 === 1) rowC.lastChild.classList.add("sp3"); else if (nl2 > 4 && nl2 % 3 === 2) rowC.lastChild.classList.add("sp2");
      act.appendChild(rowC);
    }
    if (actHolder){ var ac = activity(actHolder, rowsOf(factBy.activity_weekly)); redrawn("overview", ac.draw); }
  }

  /* 6. what needs attention, from the model alone: each row leads to its view */
  var att = [], notRead = null;
  UNITS.filter(function(u){ return u.state !== "closed" && unitLate(u); }).forEach(function(u){
    var l = unitLate(u);
    att.push({ic:"roadmap", text:unitTitle(u), small:T("Late") + ": " + T("due") + " " + u.due, meta:"+" + Math.round(l[1] - l[0]) + " d", neg:true, go:function(){ show(sections.roadmap ? "roadmap" : "overview"); pickUnit(u, true); }});
  });
  if (!M.external){
    arr(M.drift).slice(0, 3).forEach(function(d){
      if (!d || typeof d !== "object") return;
      att.push({ic:"drift", text:String(d.what || ""), small:String(d.kind || "") + (d.owner ? " · " + d.owner : ""), go:sections.drift ? function(){ show("drift"); pickDrift(d, true); } : null});
    });
    if (arr(M.drift).length > 3) att.push({ic:"drift", text:T("Drift rows") + ": " + arr(M.drift).length, meta:"+" + (arr(M.drift).length - 3), go:sections.drift ? function(){ show("drift"); } : null});
    var toSec = sections.security ? function(){ show("security"); } : null;
    if (!sc) att.push({ic:"security", text:"Security: not reviewed", small:"no security review is recorded in the model", go:toSec});
    else [["findings","Open findings"],["alerts","Open alerts"]].forEach(function(k){
      var c0 = sc[k[0]];
      if (nr(c0)) att.push({ic:"security", text:k[1] + ": not read", meta:sc.date || "", go:toSec});
      else if (total(c0)) att.push({ic:"security", text:k[1] + ": " + total(c0), small:"among what was read", meta:sc.date || "", go:toSec});
    });
    if ((M.sources_not_read||[]).length) att.push({ic:"overview", text:T("Not read in this run") + ": " + M.sources_not_read.length, small:M.sources_not_read.map(function(x){ return x.resource; }).join(", "),
      go:function(){ if (notRead && typeof notRead.scrollIntoView === "function") notRead.scrollIntoView({block:"start"}); }});
  } else {
    if (num(M.drift_count)) att.push({ic:"drift", text:T("Drift rows") + ": " + num(M.drift_count)});
    if (num(M.not_read_count)) att.push({ic:"overview", text:T("resources not read") + ": " + num(M.not_read_count)});
  }
  var ab = block(sec, "Needs attention"), ac2 = el("div", {"class":"card"});
  if (att.length){
    ac2.style.padding = "0"; var al = el("ul", {"class":"att"});
    att.forEach(function(a){
      var li = el("li"), row = el(a.go ? "button" : "div", a.go ? {type:"button", "class":"a"} : {"class":"a"}), w = el("span", {"class":"w"});
      put(w, a.text, a.small ? el("small", null, a.small) : null);
      put(row, icon(a.ic), w, a.meta ? el("span", {"class":"m"}, a.meta) : null, a.neg ? el("span", {"class":"tag late"}, T("Late")) : null, a.go ? icon("chevron", "go") : null);
      if (a.go) row.addEventListener("click", a.go);
      li.appendChild(row); al.appendChild(li);
    });
    ac2.appendChild(al);
  } else ac2.appendChild(el("p", {"class":"calm"}, "No unit is late and no drift row is recorded" + (!M.external && sc ? "; nothing is open among what was read" : "")));
  ab.appendChild(ac2);

  /* 7. the figures behind the page, what was read and what was not, and the views this system does not have */
  if (FACTS.length){                                      /* the raw figures, closed until asked for */
    var fb = block(sec), det = el("details", {"class":"figs"}), sm = el("summary");
    put(sm, icon("chevron"), T("All figures and how each was produced")); det.appendChild(sm);
    var cols = [["Figure","label"],["Value", function(x){ return valueText(x.value); }],
      ["Before", function(x){ var p = x.previous; return p && typeof p === "object" && !Array.isArray(p) && own(p, "value") ? valueText(p.value) + (p.date ? " (" + valueText(p.date) + ")" : "") : ""; }],
      ["Date","date","nw"],["", function(x){ return x.heuristic ? T("estimate") : ""; }]];
    if (!M.external){
      cols.push(["How it was produced","command","src"]);
      det.appendChild(el("p", {"class":"sub fn"}, T("Change it in") + ": " + T("the source the figure is read from") + "; " + T("the page updates at the next run")));
    }
    det.appendChild(table(cols, FACTS)); fb.appendChild(det);
  }
  if ((M.sources_not_read||[]).length){
    notRead = block(sec, "Not read in this run");
    notRead.appendChild(table([["Resource","resource"],["Why","why"],["Would need","would_need"]], M.sources_not_read));
  }
  if ((M.sources_read||[]).length) block(sec, "Read in this run").appendChild(table([["Resource","resource"],["Reached by","reached_by"],["Date","date","nw"]], M.sources_read));
  var nak = Object.keys(NA);
  if (nak.length) block(sec, "Not applicable to this system").appendChild(table([["View", function(k){ return k; }],["Why", function(k){ return NA[k]; }]], nak));
}

/* ---- releases: the history as a chart that zooms, what happened since the last one, and the log of what closed ---- */
function releases(sec){
  var open = UNITS.length - CLOSED_U.length;
  head(sec, T("Releases"), CLOSED_U.length + " " + T("Closed").toLowerCase() + (LATEST && (LATEST.end || LATEST.start) ? " · " + T("Latest").toLowerCase() + " " + (LATEST.version || unitTitle(LATEST)) + ", " + (LATEST.end || LATEST.start) : "") + (open ? " · " + open + " " + T("In progress").toLowerCase() + " / " + T("Planned").toLowerCase() : ""));
  if (!UNITS.length){ sec.appendChild(el("div", {"class":"empty"}, "No units of work in the model. The facts script fills them from the tags with --model; what each release was about is then written by hand.")); return; }
  var hist = el("div", {"class":"card"}), hh = el("div", {"class":"ch"}), holder = el("div", {"class":"track"}), reset = el("button", {type:"button", "class":"btn np"}, T("Reset")), tr;
  var dated = UNITS.filter(function(u){ return unitWhen(u) !== null; }).length >= 2;
  reset.hidden = true; reset.addEventListener("click", function(){ if (tr) tr.reset(); });
  put(hh, el("h3", null, T("Release history")), dated ? unitKeys(true) : null); put(hist, hh, holder);
  if (dated){ var ft = el("div", {"class":"tools np"}); ft.style.margin = "12px 0 0"; ft.style.minHeight = "32px"; put(ft, el("span", {"class":"m"}, "Drag over the chart to zoom to a period"), reset); hist.appendChild(ft); }
  sec.appendChild(hist);
  tr = track(holder, {zoom:true, onZoom:function(z){ reset.hidden = !z; }}); if (tr) redrawn("releases", tr.draw);

  var lt = factBy.last_tag, cs = factBy.commits_since_tag, hot = factBy.churn && rowsOf(factBy.churn).length ? factBy.churn : null;
  function has(f){ return f && typeof f === "object" && f.value !== undefined && f.value !== null && f.value !== ""; }
  if (has(lt) || has(cs) || hot){
    var sb = block(sec, "Since the last release"), sc = el("div", {"class":"card"}), grid = el("div", {"class":"since"});
    function fig(f, label, cls){
      if (!has(f)) return; var pv = plainValue(f), box = el("div");
      put(box, el("div", {"class":"l"}, T(label)), el("div", {"class":"n" + (cls ? " " + cls : "")}, typeof pv[0] === "number" ? fmt(pv[0]) : pv[0]), el("div", {"class":"m d"}, pv[1] || valueText(f.date)));
      grid.appendChild(box);
    }
    fig(lt, "Last release", "key"); fig(cs, "Commits since it");
    if (hot){ var hb = el("div"); put(hb, el("div", {"class":"l"}, valueText(hot.label) || T("Files that change most")), ranked(rowsOf(hot).slice(0, 5), {tail:true, tone:"hot"})); hb.lastChild.style.marginTop = "8px"; grid.appendChild(hb); }
    sc.appendChild(grid); sb.appendChild(sc);
  }

  var lb = block(sec, "Changes"), tools = el("div", {"class":"tools"}), field = el("span", {"class":"field"}), q = el("input", {type:"search", "class":"in", placeholder:T("Filter releases"), "aria-label":T("Filter releases")}), shownOf = el("span", {"class":"m"});
  put(field, icon("search"), q); put(tools, field, shownOf); lb.appendChild(tools);
  if (!CLOSED_U.length){ lb.appendChild(el("div", {"class":"empty"}, "No unit of work is closed yet")); tools.hidden = true; return; }
  var list = el("div", {"class":"card flush"}), rows = [];
  CLOSED_U.slice().reverse().forEach(function(u){
    var r = el("div", {"class":"rel" + (u === LATEST ? " latest" : "")}), when = el("div", {"class":"when"}), body = el("div"), t = el("div", {"class":"t"}), date = u.end || u.start || "";
    var ver = typeof u.version === "string" && u.version ? u.version : "", b = el("button", {type:"button", "class":"tb"}, unitTitle(u)), bits = statBits(u);
    put(when, el("b", null, ver || date || "-"), ver && date ? el("span", null, date) : null, u.kind ? el("span", null, u.kind) : null);
    b.addEventListener("click", function(){ pickUnit(u); });
    put(t, b); stateTags(u).forEach(function(x){ t.appendChild(x); });
    put(body, t, typeof u.summary === "string" && u.summary ? el("p", null, u.summary) : null, highlights(u, 8));
    if (bits.length || u.range){ var line = el("div", {"class":"sta"}); bits.forEach(function(x){ line.appendChild(x); }); if (typeof u.range === "string" && u.range) line.appendChild(el("span", null, u.range)); body.appendChild(line); }
    put(body, linkRow(u, true)); put(r, when, body); list.appendChild(r);
    rows.push([r, [u.label, u.version, u.summary, u.kind, u.id, u.end, u.range].concat(arr(u.highlights)).join(" ").toLowerCase()]);
  });
  function filter(){
    var words = q.value.trim().toLowerCase().split(/\s+/).filter(Boolean), n = 0;
    rows.forEach(function(x){ var ok = words.every(function(w){ return x[1].indexOf(w) >= 0; }); x[0].hidden = !ok; if (ok) n++; });
    shownOf.textContent = n + " " + T("of") + " " + rows.length + " " + T("shown");
  }
  q.addEventListener("input", filter); filter();
  lb.appendChild(list);
}

/* ---- roadmap: the units on a calendar, then what is in progress, what is planned and what closed last ---- */
function roadmap(sec){
  var prog = UNITS.filter(function(u){ return unitState(u) === "progress"; }), plan = UNITS.filter(function(u){ return unitState(u) === "planned"; });
  var late = UNITS.filter(function(u){ return u.state !== "closed" && unitLate(u); }).length, cards = [];
  head(sec, T("Roadmap"), prog.length + " " + T("In progress").toLowerCase() + " · " + plan.length + " " + T("Planned").toLowerCase() + (late ? " · " + late + " " + T("Late").toLowerCase() : "") + " · " + (M.generated || ""));
  if (!UNITS.length){ sec.appendChild(el("div", {"class":"empty"}, "No units of work in the model. A unit is a release, a milestone, an epic, a sprint or a phase, with its state and its dates.")); modulesBlock(sec); return; }
  var tc = el("div", {"class":"card"}), th = el("div", {"class":"ch"}), holder = el("div");
  put(th, el("h3", null, T("Units of work")), unitKeys()); put(tc, th, holder); sec.appendChild(tc);
  var tl = timeline(holder, UNITS);
  if (tl) redrawn("roadmap", tl.draw); else { holder.className = "calm"; holder.textContent = "No unit of work carries a date yet"; }
  function unitCard(u){
    var c = el("div", {"class":"card ucard", role:"button", tabindex:"0"}), t = el("div", {"class":"t"}), when = el("div", {"class":"when"});
    put(t, el("b", null, unitTitle(u)), el("span", {"class":"m"}, [u.kind, u.version].filter(function(x){ return typeof x === "string" && x; }).join(" · "))); c.appendChild(t);
    if (typeof u.summary === "string" && u.summary) c.appendChild(el("p", null, u.summary));
    if (u.total){ var pg = el("div", {"class":"pg"}); put(pg, bar(u.done || 0, u.total), el("span", {"class":"m"}, (u.done || 0) + " / " + u.total)); c.appendChild(pg); }
    put(when, unitDates(u) ? el("span", null, unitDates(u)) : null, unitLate(u) ? el("span", {"class":"tag late"}, T("Late")) : null);
    if (when.firstChild) c.appendChild(when);
    put(c, linkRow(u, false, true));
    press(c, function(ev){ if (ev && ev.target && ev.target.closest && ev.target.closest("a")) return; pickUnit(u); });
    cards.push([c, u]); return c;
  }
  var cols = el("div", {"class":"cols3 blk"});
  [["In progress", "progress", prog, "Nothing in progress"], ["Planned", "planned", plan, "Nothing planned"], ["Recently closed", "closed", CLOSED_U.slice(-5).reverse(), "Nothing closed yet"]].forEach(function(x){
    var col = el("div"), hd = el("div", {"class":"col-h keys"}), sw = sv("svg", {viewBox:"0 0 12 12", width:"12", height:"12", "aria-hidden":"true"});
    sw.appendChild(sv("circle", {cx:"6", cy:"6", r:"4.5", "class":x[1]}));
    put(hd, sw, el("span", null, T(x[0])), el("span", {"class":"m"}, x[2].length)); col.appendChild(hd);
    if (x[2].length) x[2].forEach(function(u){ col.appendChild(unitCard(u)); }); else col.appendChild(el("div", {"class":"none"}, x[3]));
    cols.appendChild(col);
  });
  sec.appendChild(cols);
  selWatch.push(function(){ cards.forEach(function(x){ x[0].classList.toggle("sel", selected("unit", x[1])); }); });
  modulesBlock(sec);
  block(sec, "Units of work").appendChild(unitsTable());
}

function pickFinding(f, keep){
  if (selected("finding", f)){ if (!keep) closeDrawer(); return; }
  openDrawer({type:"finding", ref:f}, [icon("security"), "finding" + (f.id ? " · " + f.id : "")], f.what, function(b){
    var d = dl(), s;
    d.row("Severity", sevTag(f.severity)).row("Area", f.area).row("Basis", f.basis).row("State", f.state || "open").row("Owner", f.owner).row("Due", f.due, "mo").row("First seen", f.first_seen, "mo");
    b.appendChild(d);
    if (f.evidence){ s = part(b, "Evidence"); s.appendChild(el("p", {"class":"m"}, f.evidence)); }
    if (f.remedy){ s = part(b, "Remedy"); s.appendChild(el("p", null, f.remedy)); }
  });
}
function pickDrift(x, keep){
  if (selected("drift", x)){ if (!keep) closeDrawer(); return; }
  openDrawer({type:"drift", ref:x}, [icon("drift"), String(x.kind || "")], x.what, function(b){
    var s = part(b, "One side"); s.style.marginTop = "0"; s.appendChild(el("p", null, x.one_side)); if (x.source_one) s.appendChild(el("p", {"class":"m"}, x.source_one));
    s = part(b, "Other side"); s.appendChild(el("p", null, x.other_side)); if (x.source_other) s.appendChild(el("p", {"class":"m"}, x.source_other));
    var d = dl().row("Owner", x.owner).row("Reported", x.reported); if (d.firstChild){ d.style.marginTop = "24px"; b.appendChild(d); }
  });
}

function security(sec){
  var sc = secCounts();
  head(sec, "Security and alerts", "");
  if (!RES){
    if (!sc){ sec.appendChild(el("div", {"class":"empty"}, "Not reviewed: no security review is recorded in the model. This is not a clean bill.")); return; }
    var stats = el("div", {"class":"stats"}); stats.style.setProperty("--cols", 4);
    [["findings","open findings"],["alerts","open alerts"]].forEach(function(k){
      var c0 = sc[k[0]];
      stat(stats, nr(c0) ? "not read" : total(c0), k[1], "", nr(c0) ? "" : total(c0) ? "" : "among what was read");
    });
    sec.appendChild(stats);
    var why = el("div", {"class":"empty"}, "Totals at " + (sc.date || "?") + ". Severity, area and every detail of a finding or an alert are kept at their source and in the internal dossier, never in a repository. A total says how many are open among what was read, not that the product is safe.");
    why.style.marginTop = "16px"; sec.appendChild(why);
    return;
  }
  var order = function(a, b){ return SEV.indexOf(a.severity) - SEV.indexOf(b.severity); };
  var fs = (RES.findings || []).slice().sort(order), sg = (RES.signals || []).slice();
  var srcs = Array.isArray(RES.signals_sources_read) ? RES.signals_sources_read : [];
  sec.appendChild(el("div", {"class":"empty"}, "Internal build. Read-only review: not a penetration test, not an audit. Keep this file out of every repository."));
  var lists = el("div", {"class":"row r3"});
  if (fs.length) lists.appendChild(listCard("Open findings by severity", sevRows(sc.findings), sc.date || ""));
  var areas = count(fs.filter(function(x){ return !CLOSED.test(x.state||"open") && (x.state||"open") !== "accepted"; }), "area"), ak = Object.keys(areas).sort(function(a, b){ return areas[b] - areas[a]; });
  if (ak.length) lists.appendChild(listCard("Open findings by area", ak.map(function(k){ return [k, areas[k]]; }), sc.date || ""));
  if (total(sc.alerts)) lists.appendChild(listCard("Open alerts by severity", sevRows(sc.alerts), "severity as each source states it · " + (sc.date || "")));
  if (lists.children.length) sec.appendChild(lists);
  var fb = block(sec, "Findings");
  if (fs.length){
    var ft = table([["Id","id","src nw"],["Severity", function(x){ return sevTag(x.severity); }, "nw"],["Area","area"],["What","what","wd"],["Evidence","evidence","src wd2"],["Basis","basis"],["Remedy","remedy","wd"],["Owner","owner"],["Due","due","nw"],["First seen","first_seen","nw"],["State","state"]], fs, {pick:function(f){ pickFinding(f, true); }});
    selWatch.push(function(){ ft.rowsOf.forEach(function(x){ x.tr.classList.toggle("sel", selected("finding", x.r)); }); });
    fb.appendChild(ft);
  } else fb.appendChild(el("div", {"class":"empty"}, (RES.checked||[]).length ? "No findings recorded in the areas checked. This is not a clean bill: see what was not checked." : "Findings: not read. No area was checked in this run."));
  var ab = el("div", {"class":"blk"}); ab.appendChild(el("h2", null, "Areas checked, and not checked")); sec.appendChild(ab);
  ab.appendChild(el("div", {"class":"sub count"}, "Checked: " + ((RES.checked||[]).join(", ") || "none")));
  if ((RES.not_checked||[]).length) ab.appendChild(table([["Area","area"],["Why","why"],["Would need","would_need"]], RES.not_checked));
  var sb = block(sec, "Alerts");
  if (sg.length) sb.appendChild(table([["Severity", function(x){ return sevTag(x.severity); }, "nw"],["Kind","kind"],["Target","target"],["Read from","source"],["First seen","first_seen","nw"],["Last seen","last_seen","nw"],["State","state"],
    ["Confirmed at source", function(x){ return x.confirmed_at_source === true ? "yes" : "no"; }],["Reference","id","src"],["Link", function(x){ return link(x); }]], sg));
  else sb.appendChild(el("div", {"class":"empty"}, srcs.length ? "No alert open at the sources read: " + srcs.join(", ") + "." : "Alerts: not read. No alert source was reached in this run, so nothing can be said about them."));
}

function drift(sec){
  var d = M.drift || [];
  head(sec, T("Drift"), d.length ? d.length + " " + T("drift rows") : "");
  if (!d.length){ sec.appendChild(el("div", {"class":"empty"}, "No drift rows. Either nothing was compared (no design, no platform, no plan reached) or the sides agree.")); return; }
  var cols = [["Kind","kind","nw"],["What","what"],["One side","one_side"]];
  if (!M.external) cols.push(["Its source","source_one","src"]);
  cols.push(["Other side","other_side"]);
  if (!M.external) cols.push(["Its source","source_other","src"]);
  cols.push(["Owner","owner"]); cols.push(["Reported","reported"]);
  var t = table(cols, d, {pick:function(x){ if (x && typeof x === "object") pickDrift(x, true); }});
  selWatch.push(function(){ t.rowsOf.forEach(function(x){ x.tr.classList.toggle("sel", selected("drift", x.r)); }); });
  sec.appendChild(t);
}

/* ---- page ---- */
document.documentElement.lang = M.lang || "en";
document.getElementById("pname").textContent = M.product || "System";
document.getElementById("pmeta").textContent = (M.generated || "?") + " · " + BUILD;
document.getElementById("foot").textContent = T("Built from the system model. Observed: read from the running platform. Declared: in the repository. Planned: from the design or the plan. An item is only as current as its verification date.");

var tabs = document.getElementById("tabs"), main = document.getElementById("main"), sections = O(), navOf = O(), built = O(), current = null;
function build(v){
  if (built[v]) return; built[v] = 1;
  var sec = sections[v];
  if (v === "overview") overview(sec); else if (v === "releases") releases(sec); else if (v === "roadmap") roadmap(sec);
  else if (v === "security") security(sec); else if (v === "drift") drift(sec); else if (v === "changes") changes(sec);
  else {
    var g = viewGraph(v, false);
    head(sec, T(VIEW_NAME[v]), g.nodes.length + " " + T("items") + ", " + g.edges.length + " " + T("links"));
    if (v === "delivery") deliveryPerf(sec);
    mapView(sec, v);
    if (v === "delivery" && (M.units||[]).length) block(sec, "Units of work").appendChild(unitsTable());
  }
}
function show(v, quiet){
  if (typeof v !== "string" || !sections[v]) v = "overview";
  var changed = current !== v, sec = sections[v], k;
  if (changed && SEL) closeDrawer();
  tipHide(); current = v;
  for (k in navOf){ if (k === v) navOf[k].setAttribute("aria-current", "page"); else navOf[k].removeAttribute("aria-current"); }
  for (k in sections) sections[k].classList.toggle("on", k === v);
  var fresh = !built[v];
  build(v);
  if (!fresh) (redraws[v] || []).forEach(function(f){ f(); });        /* drawn again at the width the view has now */
  if (maps[v]) maps[v].ensure();
  if (changed){
    sec.classList.remove("enter"); void sec.offsetWidth; sec.classList.add("enter");      /* one entrance per view */
    if (!quiet && typeof window.scrollTo === "function"){ try { window.scrollTo(0, 0); } catch (e) {} }
    if (typeof navOf[v].scrollIntoView === "function"){ try { navOf[v].scrollIntoView({block:"nearest", inline:"nearest"}); } catch (e) {} }
  }
  if (!quiet){ try { history.replaceState(null, "", "#" + v); } catch (e) {} }
}
function jump(v, id){ show(v); if (maps[v]) maps[v].select(id); }
function navCount(v){
  var sc = secCounts();
  if (v === "overview") return ["", false];
  if (v === "releases") return [CLOSED_U.length, !CLOSED_U.length];
  if (v === "roadmap") return [UNITS.length - CLOSED_U.length, !UNITS.length];
  if (v === "changes") return ["", !cmpTotal()];               /* its name carries a date: no room for a count beside it */
  if (v === "security") return [sc && !(nr(sc.findings) && nr(sc.alerts)) ? total(sc.findings) + total(sc.alerts) + (nr(sc.findings) || nr(sc.alerts) ? "+?" : "") : "?", false];
  if (v === "drift") return [(M.drift||[]).length, !(M.drift||[]).length];
  var n = viewGraph(v, false).nodes.length; return [n, !n];
}
GROUPS.forEach(function(gp){
  var vs = VIEWS.filter(function(v){ return v[2] === gp[0]; }); if (!vs.length) return;
  var box = el("div", {"class":"grp"}); box.appendChild(el("div", {"class":"grp-l"}, gp[0] === "risk" ? gp[1] : T(gp[1])));
  vs.forEach(function(v){
    var n = navCount(v[0]), b = el("button", {type:"button", "class":"nv" + (n[1] ? " zero" : ""), "data-v":v[0], title:vTitle(v)});
    put(b, icon(v[0]), el("span", {"class":"nm"}, vTitle(v)), n[0] === "" ? null : el("span", {"class":"ct"}, n[0]));
    b.addEventListener("click", function(){ show(v[0]); });
    box.appendChild(b); navOf[v[0]] = b;
    var s = el("section", {"data-v":v[0], "aria-label":vTitle(v)}); sections[v[0]] = s; main.appendChild(s);
  });
  tabs.appendChild(box);
});

/* ---- search over everything: the views, every item, every unit, the drift rows and, in the internal build, the findings ---- */
var pal = document.getElementById("pal"), scrim = document.getElementById("scrim"), palIn = el("input", {type:"text", placeholder:T("Search"), "aria-label":T("Search"), autocomplete:"off", spellcheck:"false", role:"combobox", "aria-expanded":"true", "aria-controls":"pal-list"});
var palList = el("ul", {id:"pal-list", role:"listbox"}), palItems = [], palHits = [], palAt = 0, palBack = null;
(function(){
  var f = el("div", {"class":"field"}), foot = el("div", {"class":"pf"});
  put(f, icon("search"), palIn);
  [[["↑", "↓"], T("Select")], [["Enter"], T("Jump to")], [["Esc"], T("Close")]].forEach(function(x){
    var s = el("span"); x[0].forEach(function(k){ s.appendChild(el("kbd", null, k)); }); put(s, x[1]); foot.appendChild(s);
  });
  put(pal, f, palList, foot); pal.setAttribute("aria-label", T("Search"));
  VIEWS.forEach(function(v){ palItems.push({ic:v[0], name:vTitle(v), ty:T("View"), view:true, hay:vTitle(v).toLowerCase(), go:function(){ show(v[0]); }}); });
  NODES.forEach(function(n){
    if (!n || typeof n !== "object") return;
    var vs = mapViewsOf(n.id); if (!vs.length) return;
    palItems.push({ic:kindIcon(n.kind), name:String(n.label || ""), ty:String(n.kind || ""), hay:[n.label, n.kind, n.group, n.env, n.level].join(" ").toLowerCase(), go:function(){ jump(vs[0], n.id); }});
  });
  UNITS.forEach(function(u){
    var v = u.state === "closed" ? "releases" : "roadmap"; if (!sections[v]) v = "overview";
    palItems.push({ic:v === "releases" ? "releases" : "roadmap", name:unitTitle(u), ty:String(u.kind || T("Unit")) + (u.version ? " · " + u.version : ""), hay:[u.label, u.version, u.kind, u.summary, u.state].join(" ").toLowerCase(), go:function(){ show(v); pickUnit(u, true); }});
  });
  if (!M.external && sections.drift) arr(M.drift).forEach(function(d){
    if (!d || typeof d !== "object") return;
    palItems.push({ic:"drift", name:String(d.what || ""), ty:String(d.kind || ""), hay:[d.what, d.kind, d.owner].join(" ").toLowerCase(), go:function(){ show("drift"); pickDrift(d, true); }});
  });
  if (RES && sections.security) arr(RES.findings).forEach(function(x){
    if (!x || typeof x !== "object") return;
    palItems.push({ic:"security", name:String(x.what || ""), ty:"finding" + (x.id ? " · " + x.id : ""), hay:[x.what, x.id, x.area, x.severity].join(" ").toLowerCase(), go:function(){ show("security"); pickFinding(x, true); }});
  });
})();
function palMark(){
  Array.prototype.forEach.call(palList.children, function(li, i){
    li.setAttribute("aria-selected", i === palAt ? "true" : "false");
    if (i === palAt && typeof li.scrollIntoView === "function"){ try { li.scrollIntoView({block:"nearest"}); } catch (e) {} }
  });
}
function palFill(){
  var words = palIn.value.trim().toLowerCase().split(/\s+/).filter(Boolean), first = words[0] || "";
  palHits = palItems.filter(function(x){ return words.length ? words.every(function(w){ return x.hay.indexOf(w) >= 0; }) : x.view === true; });
  if (first) palHits = palHits.map(function(x, i){ return [x.hay.indexOf(first) === 0 ? 0 : x.name.toLowerCase().indexOf(first) >= 0 ? 1 : 2, i, x]; }).sort(function(a, b){ return a[0] - b[0] || a[1] - b[1]; }).map(function(x){ return x[2]; });
  palHits = palHits.slice(0, 40); palAt = 0; palList.textContent = "";
  palHits.forEach(function(x, i){
    var li = el("li", {role:"option"}); put(li, icon(x.ic), el("span", {"class":"w"}, x.name), el("span", {"class":"m"}, x.ty));
    li.addEventListener("click", function(){ palAt = i; palGo(); });
    li.addEventListener("pointermove", function(){ if (palAt !== i){ palAt = i; palMark(); } });
    palList.appendChild(li);
  });
  if (!palHits.length) palList.appendChild(el("li", {"class":"nomatch"}, T("No match")));
  palMark();
}
function palOpen(){
  if (!pal.hidden) return;
  palBack = document.activeElement; tipHide();
  pal.hidden = false; scrim.hidden = false; palIn.value = ""; palFill(); palIn.focus();
}
function palClose(){
  if (pal.hidden) return;
  pal.hidden = true; scrim.hidden = true;
  if (palBack && typeof palBack.focus === "function" && document.contains(palBack)) palBack.focus();
}
function palGo(){ var x = palHits[palAt]; palClose(); if (x) x.go(); }
palIn.addEventListener("input", palFill);
palIn.addEventListener("keydown", function(ev){
  if (ev.key === "ArrowDown" || ev.key === "ArrowUp"){ ev.preventDefault(); if (palHits.length){ palAt = (palAt + (ev.key === "ArrowDown" ? 1 : palHits.length - 1)) % palHits.length; palMark(); } }
  else if (ev.key === "Enter"){ ev.preventDefault(); palGo(); }
  else if (ev.key === "Tab") ev.preventDefault();          /* the panel holds the keyboard until it closes */
});
scrim.addEventListener("click", palClose);
document.addEventListener("keydown", function(ev){
  if (ev.key === "Escape"){ if (!pal.hidden) palClose(); else if (SEL) closeDrawer(); return; }
  if (ev.key !== "/" || ev.ctrlKey || ev.metaKey || ev.altKey) return;
  var t = ev.target, tag = t && t.tagName ? String(t.tagName).toLowerCase() : "";
  if (tag === "input" || tag === "textarea" || tag === "select" || (t && t.isContentEditable)) return;
  ev.preventDefault(); palOpen();
});

/* the foot of the sidebar: the search, and light, dark or the system's choice */
(function(){
  var foot = document.getElementById("sbfoot"), hint = el("button", {type:"button", "class":"hint", "aria-label":T("Search"), "aria-keyshortcuts":"/"}), seg = el("div", {"class":"seg", role:"group", "aria-label":T("Theme")});
  put(hint, icon("search"), el("span", null, T("Search")), el("kbd", null, "/"));
  hint.addEventListener("click", palOpen);
  [["light", "sun", "Light"], ["dark", "moon", "Dark"], ["auto", "auto", "Auto"]].forEach(function(x){
    var b = el("button", {type:"button", "aria-pressed":"false", title:T(x[2])}); put(b, icon(x[1]), el("span", null, T(x[2])));
    b.addEventListener("click", function(){ mode = x[0]; applyTheme(); });
    themeButtons.push([b, x[0]]); seg.appendChild(b);
  });
  put(foot, hint, seg); applyTheme();
})();

show((location.hash || "").slice(1) || "overview", true);
window.addEventListener("hashchange", function(){ show((location.hash || "").slice(1) || "overview", true); });
window.addEventListener("resize", function(){
  (redraws[current] || []).forEach(function(f){ f(); });
  if (maps[current]) maps[current].ensure();
});
window.addEventListener("beforeprint", function(){      /* on paper: every view, the figures open, the lists whole, light */
  VIEWS.forEach(function(v){ build(v[0]); });
  Array.prototype.forEach.call(document.querySelectorAll("details"), function(d){ d.open = true; });
  folds.forEach(function(f){ f(); });
  printing = true; applyTheme();
  for (var k in maps) maps[k].paper(true);
});
window.addEventListener("afterprint", function(){
  printing = false; applyTheme();
  for (var k in maps) maps[k].paper(false);
});
})();
</script>
</body>
</html>
"""


def load(path: Path, what: str):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        sys.exit(f"{what} not found: {safe(path)}")
    except json.JSONDecodeError as e:
        sys.exit(f"{what} is not valid JSON: {safe(path)} ({safe(e)})")
    except (RecursionError, MemoryError):
        sys.exit(f"{what} is nested too deep to read: {safe(path)}")
    except OSError as e:
        sys.exit(f"{what} cannot be read: {safe(path)} ({safe(e)})")


def read_facts(path: Path, what: str) -> list:
    """The figures of a figures file, checked the same way whichever model they belong to."""
    raw = load(path, what)
    facts = raw.get("facts", []) if isinstance(raw, dict) else raw
    if not isinstance(facts, list) or any(not isinstance(f, dict) for f in facts):
        sys.exit(f"{what} has no list of facts: {safe(path)}")
    fp: list[str] = []
    secrets_walk(facts, "figures", fp)
    fp += check_figures(facts)
    if fp:
        stop(path, fp)
    return facts


def stop(src, problems: list[str]) -> None:
    print(f"{len(problems)} problem(s) in {safe(src)}, nothing built:")
    for p in problems:
        print("  " + p)
    sys.exit(1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", help="the system model, a JSON file")
    ap.add_argument("out", nargs="?", help="the page to write")
    ap.add_argument("--check", action="store_true", help="validate only; prints the counts and the oldest verification date")
    ap.add_argument("--external", action="store_true", help="build the copy that may leave: open tier only; with a .json output, the model that may be committed in a public repository")
    ap.add_argument("--include", default="", help="with --external: internal-tier views the owner chose to show a named reader (runtime,data,third-parties)")
    ap.add_argument("--restricted", metavar="FILE", help="the security register: alerts and findings for the internal build, which must then be written outside any repository; also read by --posture and --findings")
    ap.add_argument("--facts", help="the figures file (default: facts.json beside the model)")
    ap.add_argument("--mermaid", metavar="VIEW", choices=[*VIEW_NAMES, "all"], help="print the diagram text of one view; 'all' (the whole model) only with --focus")
    ap.add_argument("--direction", choices=["LR", "TB"], default="LR", help="with --mermaid: left to right (default) or top to bottom")
    ap.add_argument("--env", metavar="NAME", help="with --mermaid or --table: only the items with that env, or with none")
    ap.add_argument("--focus", metavar="ID", help="with --mermaid: only this item and what is within --depth links of it; with --external, its label")
    ap.add_argument("--depth", type=int, default=1, metavar="N", help="with --focus: how many links away (default 1)")
    ap.add_argument("--table", metavar="VIEW", choices=[*VIEW_NAMES, "units"],
                    help="print the items of one view as a Markdown table; 'units' prints the units of work")
    ap.add_argument("--summary", action="store_true", help="print a short Markdown summary")
    ap.add_argument("--diff", metavar="OLD_MODEL", help="print what changed since an older model, as a Markdown list; with --external, between the two external copies")
    ap.add_argument("--compare", metavar="OLD_MODEL", help="with a page to write: add the view 'Changes since <date of that model>' and mark on the maps "
                                                           "what was added and what changed; the older model is validated like this one")
    ap.add_argument("--compare-facts", metavar="OLD_FACTS", help="with --compare: the figures file of that older model, for the figures that moved")
    ap.add_argument("--posture", action="store_true", help="with --restricted: print the security posture for an outside copy, counts only")
    ap.add_argument("--findings", action="store_true", help="with --restricted: print the findings, the areas not checked and the alerts in full, for the internal dossier")
    a = ap.parse_args()
    if a.external and a.restricted:
        sys.exit("--external and --restricted exclude each other: the copy that leaves holds no security detail")
    include = [v for v in a.include.split(",") if v]
    if include and not a.external:
        sys.exit("--include only goes with --external")
    if any(v not in EXT_OPTIONAL for v in include):
        sys.exit(f"--include takes {', '.join(EXT_OPTIONAL)}: the network view and the security view never leave")
    if (a.posture or a.findings) and not a.restricted:
        sys.exit("--posture and --findings read the security register: add --restricted FILE")
    if a.compare_facts and not a.compare:
        sys.exit("--compare-facts goes with --compare OLD_MODEL")
    if a.compare and (a.check or a.mermaid or a.table or a.summary or a.diff or a.posture or a.findings):
        sys.exit("--compare adds a view to the page: give the page to write, without --check, --mermaid, --table, --summary, "
                 "--diff, --posture or --findings. --diff prints the same comparison as a list")
    if (a.focus is not None or a.direction != "LR") and not a.mermaid:
        sys.exit("--focus and --direction go with --mermaid VIEW")
    if a.depth != 1 and a.focus is None:
        sys.exit("--depth goes with --focus ID")
    if a.mermaid == "all" and a.focus is None:
        sys.exit("--mermaid all goes with --focus ID: a whole model is not a diagram anyone reads")
    if not 0 <= a.depth <= 50:
        sys.exit("--depth is a number of links, from 0 to 50")
    if a.env is not None and not (a.mermaid or a.table):
        sys.exit("--env goes with --mermaid VIEW or --table VIEW")
    if a.env is not None and len(a.env) > MAX_ENV:
        sys.exit(f"--env is a short name, at most {MAX_ENV} characters")
    if a.env is not None and a.table == "units" and not a.mermaid:
        sys.exit("--env does not go with --table units: a unit of work belongs to no env")

    src = Path(a.model)
    old_path = Path(a.diff).expanduser() if a.diff else None
    cmp_path = Path(a.compare).expanduser() if a.compare else None
    cmpf_path = Path(a.compare_facts).expanduser() if a.compare_facts else None
    for q in (src, Path(a.facts) if a.facts else src.with_name("facts.json"), Path(a.restricted).expanduser() if a.restricted else None, old_path,
              cmp_path, cmpf_path):
        if q is not None and q.is_symlink():
            sys.exit("an input is a symbolic link: it could point at a file that is not the product's. Nothing built")
    model = load(src, "model")
    problems = validate(model)
    if problems:
        stop(src, problems)

    facts_path = Path(a.facts) if a.facts else src.with_name("facts.json")
    facts = []
    if facts_path.exists():
        facts = read_facts(facts_path, "figures file")
    elif a.facts:
        sys.exit(f"figures file not found: {safe(facts_path)}")

    restricted = None
    if a.restricted:
        rp = Path(a.restricted).expanduser()
        restricted = load(rp, "restricted file")
        if isinstance(restricted, dict):                    # what the register holds beside its own keys is not read, and goes nowhere
            restricted = {k: restricted[k] for k in RESTRICTED_KEYS if k in restricted}
        problems = validate_restricted(restricted)
        if problems:
            stop(rp, problems)
        if rp.is_symlink() or in_vcs_tree(rp):
            sys.exit("the restricted file sits inside a repository, or is a link: move it beside the internal dossier; "
                     "alert and finding detail never rests in a repository")

    old = None
    if old_path is not None:
        old = load(old_path, "older model")
        problems = validate(old)
        if problems:
            stop(old_path, problems)
        if old.get("external") is True and not (a.external or model.get("external") is True):
            sys.exit("the older model is an external copy: add --external, and the two are compared as external copies")

    prev, prev_facts = None, None                          # the model to compare with: validated like this one, refused the same way
    if cmp_path is not None:
        prev = load(cmp_path, "previous model")
        problems = validate(prev)
        if problems:
            stop(cmp_path, problems)
        if prev.get("external") is True and not (a.external or model.get("external") is True):
            sys.exit("the previous model is an external copy: add --external, and the two are compared as external copies")
        if str(prev.get("generated")) > str(model.get("generated")):
            sys.exit("the previous model is dated after this one: give the two the other way round")
        if cmpf_path is not None:
            prev_facts = read_facts(cmpf_path, "previous figures file")
        elif prev.get("external") is True:                  # an external model carries its own open figures
            prev_facts = [f for f in prev.get("facts", []) if isinstance(f, dict)]

    if model.get("external") is True:                       # already an external copy: it can only stay one
        if restricted:
            sys.exit("an external model cannot carry the security register: build the internal page from the full model")
        facts = [f for f in model.pop("facts", []) if isinstance(f, dict)]
        a.external, include = True, [v for v in model.get("external_views", []) if v in EXT_OPTIONAL]
        model, facts = external(model, facts, include)
    elif a.external:
        model, facts = external(model, facts, include)
    if prev is not None:
        prev.pop("facts", None)
        if a.external:                                      # both sides through the same allowlist, with the same views, before anything is compared
            prev, kept = external(prev, prev_facts or [], include)
            prev_facts = None if prev_facts is None else kept
    wide = [v for v in model.get("external_views", []) if v in EXT_OPTIONAL] if a.external else []
    if a.external and a.env is not None:
        sys.exit("--env does not go with --external: the copy that leaves carries no env")

    if a.posture or a.findings:                             # to the terminal only: where it is kept is the caller's decision
        if a.posture:
            sys.stdout.write(posture_md(model, restricted))
        if a.findings:
            sys.stdout.write(("\n" if a.posture else "") + findings_md(model, restricted))
        return
    if old is not None:
        if a.external:                                      # both sides through the same allowlist, with the same views
            old.pop("facts", None)
            old, _ = external(old, [], include)
        sys.stdout.write(diff_md(old, model))
        return
    for view in (a.mermaid, a.table):
        if view and view not in ("all", "units") and a.external and view not in model["external_views"]:
            sys.exit(f"the {view} view is not part of this external copy")
    if a.mermaid:
        picked = select(model, a.mermaid, a.env, a.focus, a.depth, by_label=a.external)
        if picked is None:
            where = "the model" if a.mermaid == "all" else f"the {a.mermaid} view"
            sys.exit(f"--focus: no item with the {'label' if a.external else 'id'} '{safe(a.focus, 80)}' in {where}"
                     + (f" for the env '{safe(a.env, MAX_ENV)}'" if a.env is not None else ""))
        sys.stdout.write(mermaid(*picked, a.mermaid, a.direction))
        return
    if a.table == "units":
        sys.stdout.write(units_md(model))
        return
    if a.table:
        sys.stdout.write(table_md(model, select(model, a.table, a.env)[0], a.table))
        return
    if a.summary:
        sys.stdout.write(summary(model, facts))
        return

    lv = {}
    for n in model["nodes"]:
        lv[n["level"]] = lv.get(n["level"], 0) + 1
    build_name = ("external" + (f" for a named reader ({', '.join(wide)} included): not for a public place" if wide else ", open tier")) \
        if a.external else "internal" if restricted else "repository"
    summary_line = (f"{len(model['nodes'])} nodes, {len(model.get('edges', []))} edges, "
                    + ", ".join(f"{k} {lv.get(k, 0)}" for k in ("observed", "declared", "planned", "unknown"))
                    + f", drift {model.get('drift_count', len(model.get('drift', [])))}, figures {len(facts)}"
                    + (f", findings {len(restricted.get('findings', []))}, alerts {len(restricted.get('signals', []))}" if restricted else ""))
    if a.check:
        dates = sorted(str(n["verified"]) for n in model["nodes"] if n.get("verified"))
        print(f"ok   {safe(src)}: {summary_line}, oldest verification {safe(dates[0], 12) if dates else 'none'}")
        return
    if not a.out:
        sys.exit("give the output path, or --check, --mermaid VIEW, --table VIEW, --summary, --diff OLD_MODEL")
    out = Path(a.out).expanduser()
    if out.is_symlink():
        sys.exit("the output path is a symbolic link: nothing written")
    if restricted and in_vcs_tree(out):
        sys.exit("the internal build holds open findings and alerts: it is never written inside a repository.\n"
                 "Write it beside the internal dossier")
    if out.suffix.lower() == ".json":
        if not a.external:
            sys.exit("a .json output is the external model: add --external")
        if prev is not None:
            sys.exit("--compare adds a view to the page: it does not go with a .json output")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(dict(model, facts=facts), indent=2, ensure_ascii=False) + "\n")
        print(f"ok   {safe(out)}: external model, {summary_line}")
        return
    title = f"{model.get('product') or 'System'}: system view"
    changes = compare(prev, model, prev_facts, facts) if prev is not None else None
    parts = {"TITLE": re.sub(r"[<>&]", "", title), "MODEL": embed(model),
             "CFG": embed({"viewRules": VIEW_RULES, "facts": facts, "restricted": restricted, "labelKeys": LABEL_KEYS, "compare": changes})}
    html = re.sub(r"__(TITLE|MODEL|CFG)__", lambda k: parts[k.group(1)], PAGE)   # one pass: model text is never re-scanned
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)
    print(f"ok   {safe(out)}: {build_name} build, {summary_line}, {len(html) // 1024} KB")
    if changes is not None:
        print("     " + compare_line(changes))


if __name__ == "__main__":
    main()

