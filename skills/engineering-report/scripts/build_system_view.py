#!/usr/bin/env python3
"""Build the system page, a diagram or a summary from the system model.

    python3 build_system_view.py docs/system-model.json docs/system-view.html   # the repository build
    python3 build_system_view.py docs/system-model.json --check                 # validate only, list every problem
    python3 build_system_view.py model.json out.html --external                 # the copy that may leave: open tier only
    python3 build_system_view.py model.json out.json --external                 # the model that may be committed in a public repository
    python3 build_system_view.py model.json out.html --external --include runtime,data   # views the owner chose to show a named reader
    python3 build_system_view.py model.json ~/internal/view.html --restricted ~/internal/security-register.json
    python3 build_system_view.py model.json --mermaid runtime                   # diagram text of one view
    python3 build_system_view.py model.json --summary                           # a short Markdown table

Three builds of the page, by what they may hold (references/safe-operation.md):
  repository  the default: no alert or finding detail, counts only
  internal    with --restricted: alerts and findings in full; refuses to be written inside a repository
  external    with --external: built from an allowlist. Code and delivery views, open figures, units of work.
              No security, no network, no sources, no notes, no identifiers, no drift rows, no resource names.

One self-contained file: no network (a content security policy forbids it), no
dependency, opens from disk in any browser and prints. The model is embedded as
data and drawn by the script inside the page; nothing from the model is ever
inserted as markup. Figures come from facts.json beside the model (or --facts).

This script builds the dated snapshot. A page that refreshes itself is made by
the environment that hosts it; see references/system-model.md.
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
ALL_VIEWS = ["overview", *VIEW_NAMES, "security", "drift"]
DRIFT_KINDS = {"designed-built", "declared-observed", "planned-done", "documented-actual"}
VCS_MARKERS = (".git", ".hg", ".svn", ".jj", ".bzr", "_darcs", ".pijul", ".fslckout")
AREAS = ["Secrets", "Access and identity", "Dependencies", "Code", "Data", "Infrastructure", "Delivery",
         "Third parties", "Detection and response", "Product-specific surface"]
MAX_STR = 2000
# What the copy that leaves may hold: named keys only. Anything else is dropped, not hidden.
EXT_VIEWS = ["code", "delivery"]                      # the open tier
EXT_OPTIONAL = ["runtime", "data", "third-parties"]   # internal tier: only when the owner names them, for a named reader
EXT_NODE = ("label", "kind", "group", "level", "state", "verified", "personal_data")
EXT_EDGE = ("kind", "label", "level", "verified")
EXT_UNIT = ("id", "label", "state", "start", "end", "due", "done", "total")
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
              "items", "links", "estimate", "due"]       # not the security tab, not the four levels, not yes and no: a model cannot reword a judgement
# What a model may hold. A key that is not here is a problem, so finding detail cannot ride in under another name.
MODEL_KEYS = {"product", "generated", "profile", "lead", "not_applicable", "lang", "labels", "sources_read", "sources_not_read",
              "nodes", "edges", "units", "security_counts", "drift"}
EXT_MODEL_KEYS = MODEL_KEYS | {"external", "external_views", "drift_count", "read_count", "not_read_count", "facts"}
NODE_KEYS = {"id", "label", "kind", "views", "group", "level", "state", "source", "verified", "boundary", "personal_data", "note", "facts", "origin"}
EDGE_KEYS = {"from", "to", "kind", "views", "label", "level", "source", "verified", "origin"}
UNIT_KEYS = {"id", "label", "state", "start", "end", "due", "done", "total", "range", "doc"}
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
# Where a node appears when it names no view. One table, used here and by the page.
DEFAULT_VIEWS = {
    "repository": ["code", "delivery"], "package": ["code"], "module": ["code"],
    "service": ["runtime", "network", "data"], "job": ["runtime"], "function": ["runtime"], "client": ["network"],
    "datastore": ["runtime", "data"], "queue": ["runtime", "data"], "storage": ["runtime", "data"],
    "cache": ["runtime", "data"], "entity": ["data"], "external": ["runtime", "network", "third-parties"],
    "environment": ["runtime", "delivery"], "domain": ["network"], "gateway": ["network", "runtime"],
    "pipeline": ["delivery"], "registry": ["delivery"], "secret-ref": ["runtime"],
}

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


def resolved_views(n: dict) -> list[str]:
    return list(n.get("views") or DEFAULT_VIEWS.get(n.get("kind"), ["runtime"]))


def view_members(m: dict, view: str) -> tuple[list[dict], list[dict]]:
    """The nodes and edges a view holds. Third parties: the external services and what touches them."""
    nodes = [n for n in m.get("nodes", []) if view in resolved_views(n)]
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
        P.append("model: labels may translate only the page's fixed words (view names, column heads, legend), each in at most 40 characters")
    lead = m.get("lead", [])
    if not isinstance(lead, list) or any(v not in VIEW_NAMES for v in lead):
        P.append(f"model: lead must be a list of views from {VIEW_NAMES}")
    na = m.get("not_applicable", {})
    if not isinstance(na, dict) or any(k not in VIEW_NAMES for k in na):
        P.append(f"model: not_applicable must map a view of {VIEW_NAMES} to its reason")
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
            P.append(f"node {safe(nid, 60)}: level '{n.get('level')}' is not one of {sorted(LEVELS)}")
        if n.get("state", "") not in STATES:
            P.append(f"node {safe(nid, 60)}: state '{n.get('state')}' is not done, partial or missing")
        bad = [v for v in (n.get("views") or []) if v not in VIEW_NAMES]
        if bad:
            P.append(f"node {safe(nid, 60)}: unknown view {bad}, use {VIEW_NAMES}")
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
            P.append(f"{tag}: unknown view {bad}")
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
        for k in ("start", "end", "due"):
            if u.get(k) and not ISO.match(str(u[k])):
                P.append(f"unit {safe(u['id'], 60)}: {k} must be a date as YYYY-MM-DD")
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
    kept, new_id = [], {}
    for n in m.get("nodes", []):
        views = [v for v in resolved_views(n) if v in allowed]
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
             "units": [{k: u[k] for k in EXT_UNIT if k in u} for u in m.get("units", []) if isinstance(u, dict)],
             "drift_count": m["drift_count"] if isinstance(m.get("drift_count"), int) else len(m.get("drift", [])),
             "read_count": m["read_count"] if isinstance(m.get("read_count"), int) else len(m.get("sources_read", [])),
             "not_read_count": m["not_read_count"] if isinstance(m.get("not_read_count"), int) else len(m.get("sources_not_read", []))}
    out_f = [{k: f[k] for k in EXT_FACT if k in f} for f in facts if isinstance(f, dict) and f.get("id") in EXT_FACT_IDS]
    return out_m, out_f


def embed(obj) -> str:
    """JSON that cannot close or open a tag inside the page, whatever the model holds."""
    s = json.dumps(obj, ensure_ascii=False)
    for a, b in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026"), (" ", "\\u2028"), (" ", "\\u2029")):
        s = s.replace(a, b)
    return s


# ---------------------------------------------------------------- other formats

def mm_label(s: str, n: int = 60) -> str:
    s = re.sub(r"\s+", " ", re.sub(r"[\r\n`<>{}\[\]()|]", " ", str(s)).replace('"', "'")).strip()
    return (s[: n - 1] + "…") if len(s) > n else s


def mermaid(m: dict, view: str) -> str:
    nodes, edges = view_members(m, view)
    if not nodes:
        return f"%% nothing in the model for the view '{view}'\n"
    name = {n["id"]: f"n{i}" for i, n in enumerate(nodes)}
    shape = {"datastore": '[("{}")]', "storage": '[("{}")]', "cache": '[("{}")]', "queue": '[["{}"]]',
             "external": '(["{}"])', "domain": '>"{}"]', "entity": '[/"{}"/]'}
    out = ["flowchart LR"]
    groups: dict[str, list[dict]] = {}
    for n in nodes:
        groups.setdefault(n.get("group") or "", []).append(n)
    for g, members in groups.items():
        pad = "  "
        if g:
            out.append(f'  subgraph g{len(out)}["{mm_label(g)}"]')
            pad = "    "
        for n in members:
            out.append(pad + name[n["id"]] + shape.get(n["kind"], '["{}"]').format(mm_label(n["label"])))
        if g:
            out.append("  end")
    for e in edges:
        arrow = "-.->" if e.get("level") in ("planned", "unknown") else "-->"
        out.append(f"  {name[e['from']]} {arrow}|{mm_label(e.get('label') or e['kind'], 30)}| {name[e['to']]}")
    out += ["  classDef observed stroke-width:3px", "  classDef planned stroke-dasharray:6 4", "  classDef unknown stroke-dasharray:2 3"]
    for lv in ("observed", "planned", "unknown"):
        ids = [name[n["id"]] for n in nodes if n.get("level") == lv]
        if ids:
            out.append(f"  class {','.join(ids)} {lv}")
    return "\n".join(out) + "\n"


def md(s) -> str:
    """Text for a Markdown cell: nothing in it can become a link, an image, markup or a new row."""
    t = re.sub(r"\s+", " ", safe(s, 200))
    if re.search(r"://|\bwww\.", t, re.I):                 # a bare address would be linked by the host: show it as code
        return "`" + t.replace("`", "'").replace("|", "/") + "`"
    return re.sub(r"([\\`*_{}\[\]()<>#!|~])", r"\\\1", t)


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
    for u in m.get("units", [])[-3:]:
        when = f", {u.get('end')}" if u.get("end") else (f", due {u.get('due')}" if u.get("due") else "")
        L.append(f"| {md(u.get('label'))} | {md(u.get('state'))}{md(when)} |")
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
:root{--ink:#1b1f24;--mute:#5b6570;--line:#d5dae0;--bg:#fff;--soft:#f5f6f8;--accent:#1f4e79;--stroke:#5b6570;--edge:#8a939d;
--code:#e9edf2;--compute:#dfeaf7;--data:#e1f0e4;--ext:#f8ecd4;--deliv:#dcefee;--net:#ececec;--other:#f1f1f1;
--l-observed:#1f4e79;--l-declared:#7fa3c7;--l-planned:#c9d8e8;--l-unknown:#c9c9c9;
--s-critical:#8f1d1d;--s-high:#c2571a;--s-medium:#b08a1e;--s-low:#7a8794}
@media (prefers-color-scheme:dark){:root{--ink:#e6e9ee;--mute:#9aa4b0;--line:#39414d;--bg:#14181e;--soft:#1c222b;--accent:#7fb2e5;--stroke:#9aa4b0;--edge:#6f7a87;
--code:#2a313b;--compute:#1f3247;--data:#1f3a2a;--ext:#43361c;--deliv:#1c3a39;--net:#2d2d2d;--other:#2a2a2a;
--l-observed:#7fb2e5;--l-declared:#4d7399;--l-planned:#33475c;--l-unknown:#4a4a4a;
--s-critical:#e06c6c;--s-high:#e59a5c;--s-medium:#d9b84f;--s-low:#8d99a6}}
@media print{:root{--ink:#1b1f24;--mute:#5b6570;--line:#d5dae0;--bg:#fff;--soft:#f5f6f8;--accent:#1f4e79;--stroke:#5b6570;--edge:#8a939d;
--code:#e9edf2;--compute:#dfeaf7;--data:#e1f0e4;--ext:#f8ecd4;--deliv:#dcefee;--net:#ececec;--other:#f1f1f1;
--l-observed:#1f4e79;--l-declared:#7fa3c7;--l-planned:#c9d8e8;--l-unknown:#c9c9c9}}
*{box-sizing:border-box}
body{margin:0;font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg)}
header{padding:18px 24px 12px;border-bottom:1px solid var(--line)}
h1{font-size:19px;margin:0 0 4px}
h2{font-size:15px;margin:22px 0 8px}
h2.vt{display:none}
h3{font-size:13px;margin:0 0 6px;font-weight:600}
.sub{color:var(--mute);font-size:13px}
.strip{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.chip{border:1px solid var(--line);border-radius:4px;padding:3px 8px;font-size:12px;background:var(--soft)}
.chip b{font-weight:600}
nav{display:flex;flex-wrap:wrap;gap:2px;padding:0 24px;border-bottom:1px solid var(--line);background:var(--soft)}
nav button{font:inherit;border:0;background:none;padding:10px 12px;cursor:pointer;color:var(--mute);border-bottom:2px solid transparent}
nav button.zero{opacity:.55}
nav button[aria-selected="true"]{color:var(--ink);border-bottom-color:var(--accent);font-weight:600;opacity:1}
nav button:focus-visible,input:focus-visible,.node:focus-visible,.tools button:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
main{padding:8px 24px 40px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:10px;margin:12px 0}
.card{border:1px solid var(--line);border-radius:6px;padding:10px 12px}
.card .n{font-size:22px;font-weight:600}
.card .l{color:var(--mute);font-size:12px}
.charts{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;margin:12px 0}
.chart{border:1px solid var(--line);border-radius:6px;padding:12px;min-width:0}
.chart.wide{grid-column:1/-1}
.chart svg{display:block;width:100%;height:auto}
.chart .src{color:var(--mute);font-size:11px;margin-top:6px}
.chart text{font-size:11px;fill:var(--ink)}
.chart text.m{fill:var(--mute)}
.tools{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:10px 0}
input[type=search]{font:inherit;padding:5px 8px;border:1px solid var(--line);border-radius:4px;min-width:220px;background:var(--bg);color:var(--ink)}
.tools button{font:inherit;padding:5px 10px;border:1px solid var(--line);border-radius:4px;background:var(--bg);color:var(--ink);cursor:pointer}
.wrap{display:grid;grid-template-columns:minmax(0,1fr) 280px;gap:14px;align-items:start}
.map{border:1px solid var(--line);border-radius:6px;overflow:auto;max-height:640px;background:var(--bg)}
.side{border:1px solid var(--line);border-radius:6px;padding:12px;font-size:13px;min-height:120px;overflow-wrap:anywhere}
.side dt{color:var(--mute);font-size:12px;margin-top:8px}.side dd{margin:0}
.legend{display:flex;flex-wrap:wrap;gap:12px;font-size:12px;color:var(--mute);margin:8px 0}
.legend span{display:inline-flex;align-items:center;gap:5px}
.sw{width:22px;height:12px;border-radius:3px;border:1px solid var(--stroke);display:inline-block}
table{border-collapse:collapse;width:100%;font-size:13px;margin-top:6px}
th,td{text-align:left;padding:5px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{background:var(--soft);font-weight:600}
td.src{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;color:var(--mute);overflow-wrap:anywhere}
td.nw{white-space:nowrap}
.tw{overflow-x:auto}
.sev{display:inline-block;padding:1px 7px;border-radius:3px;font-size:12px;color:#fff}
.sev.critical{background:var(--s-critical)}.sev.high{background:var(--s-high)}.sev.medium{background:var(--s-medium)}.sev.low{background:var(--s-low)}
.bar{height:8px;background:var(--soft);border:1px solid var(--line);border-radius:4px;min-width:90px;overflow:hidden}
.bar i{display:block;height:100%;background:var(--accent)}
.empty{padding:22px;color:var(--mute);border:1px dashed var(--line);border-radius:6px;margin-top:12px}
.node{cursor:pointer}
.node rect{stroke:var(--stroke);stroke-width:1}
.node.observed rect{stroke-width:2.4}.node.planned rect{stroke-dasharray:6 4}.node.unknown rect{stroke-dasharray:2 3}
.node text{font-size:12px;fill:var(--ink)}
.node .k{font-size:10px;fill:var(--mute)}
.fam-code{fill:var(--code)}.fam-compute{fill:var(--compute)}.fam-data{fill:var(--data)}.fam-ext{fill:var(--ext)}.fam-deliv{fill:var(--deliv)}.fam-net{fill:var(--net)}.fam-other{fill:var(--other)}
.node.dim{opacity:.16}.edge.dim{opacity:.07}
.node.sel rect{stroke:var(--accent);stroke-width:3}
.edge{fill:none;stroke:var(--edge);stroke-width:1.2}
.edge.hl{stroke:var(--accent);stroke-width:2}
.edge.planned,.edge.unknown{stroke-dasharray:5 4}
.arrow{fill:var(--edge)}
footer{padding:12px 24px;color:var(--mute);font-size:12px;border-top:1px solid var(--line)}
noscript p{padding:24px}
@media (max-width:900px){.wrap{grid-template-columns:1fr}}
@media print{nav,.tools,.side{display:none}.wrap{display:block}.map{max-height:none;overflow:visible}
 section{display:block!important;page-break-before:always}section:first-child{page-break-before:auto}h2.vt{display:block;font-size:17px}}
</style>
</head>
<body>
<header>
  <h1 id="title"></h1>
  <div class="sub" id="subtitle"></div>
  <div class="strip" id="strip"></div>
</header>
<nav id="tabs" role="tablist" aria-label="Views"></nav>
<main id="main"></main>
<noscript><p>This page draws the system model with a script. Open it in a browser with scripts enabled, or read the model file beside it.</p></noscript>
<footer id="foot"></footer>
<script id="model" type="application/json">__MODEL__</script>
<script id="cfg" type="application/json">__CFG__</script>
<script>
(function(){
"use strict";
var M = JSON.parse(document.getElementById("model").textContent);
var CFG = JSON.parse(document.getElementById("cfg").textContent);
var NODES = M.nodes || [], EDGES = M.edges || [], FACTS = CFG.facts || [], RES = CFG.restricted, NS = "http://www.w3.org/2000/svg";
var SEV = ["critical","high","medium","low"], LEVELS = ["observed","declared","planned","unknown"];
function O(){ return Object.create(null); }                 /* a map keyed by model text: no inherited keys */
function own(o, k){ return Object.prototype.hasOwnProperty.call(o, k); }
var LABELS = M.labels || {}, NA = M.not_applicable || {}, LK = O();
(CFG.labelKeys || []).forEach(function(k){ LK[k] = 1; });
/* only the page's fixed words are translated; warnings and banners never are */
function T(s){ return LK[s] && own(LABELS, s) && typeof LABELS[s] === "string" ? LABELS[s] : s; }
var byId = O(); NODES.forEach(function(n){ byId[n.id] = n; });
var factBy = O(); FACTS.forEach(function(f){ if (f && f.id) factBy[f.id] = f; });
var CLOSED = /^(fixed|closed|resolved|dismissed|done)$/i;
function sevOf(x){ var v = String(x || "").toLowerCase(); return SEV.indexOf(v) >= 0 ? v : "other"; }

var VIEWS = [
 ["overview","Overview"],["code","Code"],["runtime","Runtime and infrastructure"],["network","Network"],
 ["data","Data"],["delivery","Delivery"],["third-parties","Third parties"],["security","Security and alerts"],["drift","Drift"]];
if (M.external){ var EV = Array.isArray(M.external_views) ? M.external_views : []; VIEWS = VIEWS.filter(function(v){ return v[0] === "overview" || EV.indexOf(v[0]) >= 0; }); }
VIEWS = VIEWS.filter(function(v){ return !own(NA, v[0]); });
var LEAD = Array.isArray(M.lead) ? M.lead : [];
VIEWS.sort(function(a, b){
  function rank(v){ if (v[0] === "overview") return -1; var i = LEAD.indexOf(v[0]); return i >= 0 ? i : 100; }
  return rank(a) - rank(b);
});
var EMPTY = {
 code:"No packages or modules in the model. Run the facts script with --model, then read the code.",
 runtime:"No services, jobs or stores in the model: no infrastructure definitions were found in the repository and no platform was reached.",
 network:"No domains, gateways or routes in the model: nothing declares them in the repository and no platform was reached.",
 data:"No data stores or entities in the model.",
 delivery:"No pipelines, registries or environments in the model.",
 "third-parties":"No external services in the model. The code was not read for the services it calls, or it calls none."};
var DEFAULT_VIEWS = CFG.defaultViews;
var FAMILY = {repository:"code","package":"code",module:"code",service:"compute",job:"compute","function":"compute",
 client:"compute",gateway:"compute",datastore:"data",queue:"data",storage:"data",cache:"data",entity:"data",
 external:"ext",pipeline:"deliv",registry:"deliv",environment:"deliv",domain:"net",group:"other"};
var FAMILY_NAME = {code:"code",compute:"compute",data:"data",ext:"external",deliv:"delivery",net:"network",other:"other"};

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
function views(n){ return (n.views && n.views.length) ? n.views : (own(DEFAULT_VIEWS, n.kind) ? DEFAULT_VIEWS[n.kind] : ["runtime"]); }
function fam(kind){ return own(FAMILY, kind) ? FAMILY[kind] : "other"; }
function count(list, key, norm){ var c = O(); list.forEach(function(x){ var v = norm ? norm(x[key]) : (x[key] || "unknown"); c[v] = (c[v]||0)+1; }); return c; }
function cut(s, n){ s = String(s||""); return s.length > n ? s.slice(0, n-1) + "…" : s; }
function name(id){ return byId[id] ? byId[id].label : id; }
function num(v){ return typeof v === "number" && isFinite(v) ? v : 0; }
function fmt(v){ return typeof v === "number" ? v.toLocaleString("en-US") : String(v); }

function table(cols, rows){
  var w = el("div", {"class":"tw"}), t = el("table"), tr = el("tr");
  cols.forEach(function(c){ tr.appendChild(el("th", null, T(c[0]))); });
  var th = el("thead"); th.appendChild(tr); t.appendChild(th);
  var tb = el("tbody");
  rows.forEach(function(r){
    var row = el("tr");
    cols.forEach(function(c){
      var v = typeof c[1] === "function" ? c[1](r) : r[c[1]];
      var td = el("td", c[2] ? {"class":c[2]} : null);
      if (v instanceof Node) td.appendChild(v); else td.textContent = (v === undefined || v === null || v === "") ? "" : String(v);
      row.appendChild(td);
    });
    tb.appendChild(row);
  });
  t.appendChild(tb); w.appendChild(t); return w;
}
function bar(done, total){
  var b = el("div", {"class":"bar", "title": done + " / " + total}), i = el("i");
  i.style.width = Math.max(0, Math.min(100, total ? Math.round(100*done/total) : 0)) + "%"; b.appendChild(i); return b;
}
/* a link is shown only for an alert confirmed at its source, on a host the owner listed, and it names that host */
function link(x){
  var u = x && x.link, m = typeof u === "string" ? /^https:\/\/([a-z0-9.-]+)(?:\/|$)/i.exec(u) : null;   /* no port, no user: the host shown is the host reached */
  var hosts = (RES && Array.isArray(RES.link_hosts)) ? RES.link_hosts.map(function(h){ return String(h).toLowerCase(); }) : [];
  if (m && x.confirmed_at_source === true && hosts.indexOf(m[1].toLowerCase()) >= 0) return el("a", {href:u, rel:"noopener noreferrer", target:"_blank"}, "open at " + m[1].toLowerCase());
  return "";
}
function sevTag(s){ var v = sevOf(s); return el("span", {"class":"sev " + (v === "other" ? "low" : v)}, String(s || "")); }

/* ---- charts: plain SVG, one hue, the value beside the bar ---- */
function chartBox(title, svg, source, wide){
  var b = el("div", {"class":"chart" + (wide ? " wide" : "")});
  b.appendChild(el("h3", null, T(title))); b.appendChild(svg);
  if (source) b.appendChild(el("div", {"class":"src"}, source));
  return b;
}
function hbars(rows, color){
  var longest = rows.reduce(function(m, r){ return Math.max(m, String(r[0]).length); }, 0);
  var W = 420, rh = 20, lw = Math.max(70, Math.min(230, longest * 6.3 + 12)), vw = 60, max = rows.reduce(function(m, r){ return Math.max(m, num(r[1])); }, 0) || 1;
  var keep = Math.floor((lw - 12) / 6.3);
  var s = sv("svg", {viewBox:"0 0 " + W + " " + (rows.length * rh + 4), role:"img"});
  rows.forEach(function(r, i){
    var y = i * rh + 3, w = (W - lw - vw) * num(r[1]) / max, lab = String(r[0]);
    var t = sv("text", {x:lw - 6, y:y + 12, "text-anchor":"end"}, lab.length > keep ? "…" + lab.slice(lab.length - keep + 1) : lab); t.appendChild(sv("title", null, lab)); s.appendChild(t);
    if (num(r[1]) > 0){ var rect = sv("rect", {x:lw, y:y, width:Math.max(2, w), height:rh - 7, rx:2}); rect.style.fill = (typeof color === "function" ? color(r) : color) || "var(--accent)"; s.appendChild(rect); }
    s.appendChild(sv("text", {x:lw + Math.max(0, w) + 5, y:y + 12, "class":"m"}, r[2] !== undefined ? r[2] : fmt(r[1])));
  });
  return s;
}
function vbars(series){
  var W = 420, H = 120, pad = 18, n = series.length, bw = (W - pad) / n, max = series.reduce(function(m, r){ return Math.max(m, num(r[1])); }, 0) || 1;
  var s = sv("svg", {viewBox:"0 0 " + W + " " + (H + 18), role:"img"});
  s.appendChild(sv("text", {x:0, y:10, "class":"m"}, fmt(max)));
  var base = sv("line", {x1:pad, y1:H, x2:W, y2:H}); base.style.stroke = "var(--line)"; s.appendChild(base);
  series.forEach(function(r, i){
    var h = (H - 16) * num(r[1]) / max, rect = sv("rect", {x:pad + i * bw + 1, y:H - h, width:Math.max(1, bw - 2), height:Math.max(num(r[1]) ? 1 : 0, h), rx:1});
    rect.style.fill = "var(--accent)"; rect.appendChild(sv("title", null, r[0] + ": " + r[1])); s.appendChild(rect);
    if (i === 0 || i === n - 1 || i === Math.floor(n / 2)) s.appendChild(sv("text", {x:pad + i * bw + bw / 2, y:H + 13, "text-anchor": i === 0 ? "start" : i === n - 1 ? "end" : "middle", "class":"m"}, r[0]));
  });
  return s;
}
function stacked(parts){
  var W = 860, total = parts.reduce(function(m, p){ return m + num(p[1]); }, 0) || 1, x = 0;
  var s = sv("svg", {viewBox:"0 0 " + W + " 46", role:"img"});
  parts.forEach(function(p){
    var w = W * num(p[1]) / total; if (!p[1]) return;
    var r = sv("rect", {x:x, y:0, width:w, height:20}); r.style.fill = p[2]; r.appendChild(sv("title", null, p[0] + ": " + p[1])); s.appendChild(r); x += w;
  });
  var lx = 0;
  parts.forEach(function(p){
    var sw = sv("rect", {x:lx, y:30, width:11, height:11, rx:2}); sw.style.fill = p[2]; s.appendChild(sw);
    var label = p[1] + " " + T(p[0]) + " (" + Math.round(100 * num(p[1]) / total) + "%)";
    s.appendChild(sv("text", {x:lx + 16, y:40}, label)); lx += 16 + label.length * 6.4 + 18;
  });
  return s;
}
function day(d){ var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(d || ""); return m ? Date.UTC(+m[1], +m[2] - 1, +m[3]) / 864e5 : null; }
function timeline(units){
  var rows = units.map(function(u){ return {u:u, a:day(u.start), b:day(u.end) || day(u.due), due:day(u.due)}; }).filter(function(r){ return r.a !== null || r.b !== null; });
  if (!rows.length) return null;
  var today = day(M.generated), lo = Infinity, hi = -Infinity;
  rows.forEach(function(r){ if (r.a === null) r.a = r.b; if (r.b === null) r.b = Math.max(r.a, today || r.a); lo = Math.min(lo, r.a); hi = Math.max(hi, r.b, r.due || -Infinity); });
  if (today !== null) hi = Math.max(hi, today);
  if (hi - lo < 7) hi = lo + 7;
  var W = 860, lw = 250, rh = 22, H = rows.length * rh + 22, sc = (W - lw - 12) / (hi - lo);
  var s = sv("svg", {viewBox:"0 0 " + W + " " + H, role:"img"});
  rows.forEach(function(r, i){
    var y = i * rh + 4, w = Math.max(9, (r.b - r.a) * sc), x = Math.min(lw + (r.a - lo) * sc, W - 12 - w), u = r.u;
    var t = sv("text", {x:lw - 8, y:y + 12, "text-anchor":"end"}, cut(u.label, 40)); t.appendChild(sv("title", null, u.label)); s.appendChild(t);
    var rect = sv("rect", {x:x, y:y, width:w, height:rh - 9, rx:2});
    var closed = /closed|done|released/i.test(u.state || ""), planned = /plan/i.test(u.state || "");
    rect.style.fill = closed ? "var(--l-observed)" : planned ? "var(--l-planned)" : "var(--l-declared)";
    if (planned){ rect.style.stroke = "var(--stroke)"; rect.setAttribute("stroke-dasharray", "4 3"); }
    rect.appendChild(sv("title", null, u.label + ": " + (u.start || "?") + " → " + (u.end || (u.due ? "due " + u.due : "open")) + ", " + (u.state || ""))); s.appendChild(rect);
    if (!closed && r.due !== null && today !== null && today > r.due){ var late = sv("rect", {x:lw + (r.due - lo) * sc, y:y, width:Math.max(2, (today - r.due) * sc), height:rh - 9, rx:2}); late.style.fill = "var(--s-high)"; late.appendChild(sv("title", null, T("past its date"))); s.appendChild(late); }
  });
  var ay = rows.length * rh + 16;
  s.appendChild(sv("text", {x:lw, y:ay, "class":"m"}, new Date(lo * 864e5).toISOString().slice(0, 10)));
  s.appendChild(sv("text", {x:W - 12, y:ay, "text-anchor":"end", "class":"m"}, new Date(hi * 864e5).toISOString().slice(0, 10)));
  if (today !== null){ var tx = lw + (today - lo) * sc, ln = sv("line", {x1:tx, y1:0, x2:tx, y2:rows.length * rh + 2}); ln.style.stroke = "var(--mute)"; ln.setAttribute("stroke-dasharray", "2 3"); s.appendChild(ln); }
  return s;
}
function sevBars(counts){
  var rows = SEV.map(function(k){ return [k, num((counts||{})[k])]; });
  if (num((counts||{}).other) > 0) rows.push(["other scale", num(counts.other)]);
  return hbars(rows, function(r){ return SEV.indexOf(r[0]) >= 0 ? "var(--s-" + r[0] + ")" : "var(--s-low)"; });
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
      out.push(groups[g]);
    }
    var seen = O(), es2 = [];
    es.forEach(function(e){
      var a = map[e.from], b = map[e.to], k = a + ">" + b + ">" + e.kind;
      if (a === b || seen[k]) return; seen[k] = 1;
      es2.push({from:a, to:b, kind:e.kind, level:e.level, label:e.label, source:e.source, verified:e.verified});
    });
    ns = out; es = es2;
  }
  return {nodes:ns, edges:es};
}

/* ---- layered layout: longest path, long links routed through their own slots, barycentre sweeps ---- */
function layout(ns, es){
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
  var dense = cols.length > 7, W = dense ? 150 : 184, H = 46, DH = 8, GX = dense ? 44 : 74, GY = 16, PAD = 18;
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
  var per = Math.max(1, Math.floor((width - PAD * 2 + 14) / (W + 14))), y0 = PAD + graphH + (cols.length ? 12 : 0);
  loose.forEach(function(u, k){ XY[ns[u].id] = {x: PAD + (k % per) * (W + 14), y: y0 + Math.floor(k / per) * (H + GY)}; });
  var height = y0 + Math.ceil(loose.length / per) * (H + GY) + PAD;
  return {XY:XY, route:route, W:W, H:H, GX:GX, width:width, height:Math.max(height, 120), chars: dense ? 21 : 26};
}

function drawMap(holder, side, g, uid){
  var L = layout(g.nodes, g.edges);
  var svg = sv("svg", {width:L.width, height:L.height, viewBox:"0 0 " + L.width + " " + L.height, role:"img", "aria-label":g.nodes.length + " items"});
  var defs = sv("defs"), mk = sv("marker", {id:"arr-" + uid, viewBox:"0 0 10 10", refX:"9", refY:"5", markerWidth:"7", markerHeight:"7", orient:"auto-start-reverse"});
  mk.appendChild(sv("path", {d:"M0,0 L10,5 L0,10 z", "class":"arrow"})); defs.appendChild(mk); svg.appendChild(defs);
  var edgeEls = [], nodeEls = O(), picked = null, query = "";
  g.edges.forEach(function(e, ei){
    var a = L.XY[e.from], b = L.XY[e.to]; if (!a || !b) return;
    var y1 = a.y + L.H / 2, y2 = b.y + L.H / 2, d, via = L.route[ei], c = L.GX / 2;
    if (via){
      var px = a.x + L.W, py = y1; d = "M" + px + "," + py;
      via.forEach(function(q){ d += " C" + (px + c) + "," + py + " " + (q.x - c) + "," + q.y + " " + q.x + "," + q.y + " L" + (q.x + L.W) + "," + q.y; px = q.x + L.W; py = q.y; });
      d += " C" + (px + c) + "," + py + " " + (b.x - c) + "," + y2 + " " + b.x + "," + y2;
    } else {
      var fwd = b.x > a.x, x1 = fwd ? a.x + L.W : a.x, x2 = fwd ? b.x : (b.x === a.x ? b.x : b.x + L.W), dx = Math.max(30, Math.abs(x2 - x1) / 2), s = fwd ? 1 : -1;
      d = b.x === a.x ? "M" + a.x + "," + y1 + " C" + (a.x - 46) + "," + y1 + " " + (a.x - 46) + "," + y2 + " " + b.x + "," + y2
                      : "M" + x1 + "," + y1 + " C" + (x1 + s*dx) + "," + y1 + " " + (x2 - s*dx) + "," + y2 + " " + x2 + "," + y2;
    }
    var p = sv("path", {d:d, "class":"edge " + (LEVELS.indexOf(e.level) >= 0 ? e.level : ""), "marker-end":"url(#arr-" + uid + ")"});
    p.appendChild(sv("title", null, name(e.from) + " " + e.kind + " " + name(e.to) + (e.label ? ": " + e.label : "")));
    svg.appendChild(p); edgeEls.push([p, e]);
  });
  function paint(){
    var q = query, hit = O(), near = null;
    if (picked){ near = O(); near[picked] = 1; g.edges.forEach(function(e){ if (e.from === picked) near[e.to] = 1; if (e.to === picked) near[e.from] = 1; }); }
    g.nodes.forEach(function(n){
      var ok = !q || [n.label, n.kind, n.level, n.group, n.note, n.state, n.boundary].join(" ").toLowerCase().indexOf(q) >= 0;
      if (near) ok = !!near[n.id];
      hit[n.id] = ok; nodeEls[n.id].classList.toggle("dim", !ok); nodeEls[n.id].classList.toggle("sel", n.id === picked);
    });
    edgeEls.forEach(function(pe){
      var on = near ? (pe[1].from === picked || pe[1].to === picked) : (hit[pe[1].from] && hit[pe[1].to]);
      pe[0].classList.toggle("dim", !on); pe[0].classList.toggle("hl", !!near && on);
    });
  }
  g.nodes.forEach(function(n){
    var xy = L.XY[n.id], grp = sv("g", {"class":"node " + (LEVELS.indexOf(n.level) >= 0 ? n.level : ""), tabindex:"0", transform:"translate(" + xy.x + "," + xy.y + ")", role:"button", "aria-label":n.label + ", " + n.kind + ", " + n.level});
    var r = sv("rect", {width:L.W, height:L.H, rx:"6", "class":"fam-" + fam(n.kind)});
    grp.appendChild(r);
    grp.appendChild(sv("text", {x:"10", y:"19"}, cut(n.label, L.chars)));
    grp.appendChild(sv("text", {x:"10", y:"35", "class":"k"}, cut(n.kind + " · " + n.level + (n.state && n.state !== "done" ? " · " + n.state : ""), L.chars + 6)));
    grp.appendChild(sv("title", null, n.label));
    function pick(ev){ if (ev) ev.stopPropagation(); picked = picked === n.id ? null : n.id; if (picked) detail(side, n, g); else side.textContent = T("Select an item to see its source, level and date."); paint(); }
    grp.addEventListener("click", pick);
    grp.addEventListener("keydown", function(ev){ if (ev.key === "Enter" || ev.key === " "){ ev.preventDefault(); pick(); } if (ev.key === "Escape"){ picked = null; paint(); } });
    svg.appendChild(grp); nodeEls[n.id] = grp;
  });
  svg.addEventListener("click", function(){ if (picked){ picked = null; side.textContent = T("Select an item to see its source, level and date."); paint(); } });
  holder.appendChild(svg);
  return {filter:function(q){ query = q.trim().toLowerCase(); paint(); },
          zoom:function(f){ var z = f === 0 ? 1 : Math.max(.4, Math.min(2.5, (svg._z || 1) * f)); svg._z = z; svg.setAttribute("width", L.width * z); svg.setAttribute("height", L.height * z); },
          fit:function(){ var z = Math.max(.4, Math.min(1, (holder.clientWidth - 4) / L.width)); svg._z = z; svg.setAttribute("width", L.width * z); svg.setAttribute("height", L.height * z); }};
}

function detail(side, n, g){
  side.textContent = "";
  side.appendChild(el("strong", null, n.label));
  var dl = el("dl");
  function row(k, v){ if (v === undefined || v === null || v === "") return; dl.appendChild(el("dt", null, T(k))); dl.appendChild(el("dd", null, v)); }
  row("Kind", n.kind); row("Level", n.level); row("State", n.state); row("Group", n.group);
  row("Boundary", n.boundary); row("Personal data", n.personal_data === true ? "yes" : "");
  row("Source", n.source); row("Verified", n.verified); row("Note", n.note);
  if (n.facts && typeof n.facts === "object") Object.keys(n.facts).forEach(function(k){ row(k, n.facts[k]); });
  var o = g.edges.filter(function(e){ return e.from === n.id; }).map(function(e){ return e.kind + " " + name(e.to); });
  var i = g.edges.filter(function(e){ return e.to === n.id; }).map(function(e){ return name(e.from) + " " + e.kind; });
  row("Out", o.join("; ")); row("In", i.join("; "));
  side.appendChild(dl);
}

function legend(g){
  var d = el("div", {"class":"legend"}), fams = O();
  g.nodes.forEach(function(n){ fams[fam(n.kind)] = 1; });
  Object.keys(fams).forEach(function(f){ var s = el("span"), w = el("i", {"class":"sw"}); w.style.background = "var(--" + f + ")"; s.appendChild(w); s.appendChild(document.createTextNode(T(FAMILY_NAME[f]))); d.appendChild(s); });
  [["observed","2.4px solid"],["declared","1px solid"],["planned","1px dashed"],["unknown","1px dotted"]].forEach(function(l){
    var s = el("span"), w = el("i", {"class":"sw"}); w.style.border = l[1] + " var(--stroke)"; w.style.background = "none"; s.appendChild(w); s.appendChild(document.createTextNode(T(l[0]))); d.appendChild(s);
  });
  return d;
}

function mapView(sec, v){
  var all = viewGraph(v, false);
  if (!all.nodes.length){ sec.appendChild(el("div", {"class":"empty"}, (own(EMPTY, v) ? EMPTY[v] : "Nothing in the model for this view."))); return; }
  var hasGroups = all.nodes.some(function(n){ return n.group; });
  var folded = hasGroups && all.nodes.length > 40;
  var tools = el("div", {"class":"tools"}), q = el("input", {type:"search", placeholder:T("Filter by name, kind, level"), "aria-label":T("Filter")});
  tools.appendChild(q);
  var tg = null, api;
  if (hasGroups){ tg = el("button", {type:"button"}); tools.appendChild(tg); }
  [["−", .8, "Zoom out"], ["+", 1.25, "Zoom in"], ["Fit", -1, "Fit to width"], ["1:1", 0, "Actual size"]].forEach(function(z){
    var b = el("button", {type:"button", "aria-label":T(z[2]), title:T(z[2])}, T(z[0]));
    b.addEventListener("click", function(){ if (z[1] === -1) api.fit(); else api.zoom(z[1]); }); tools.appendChild(b);
  });
  tools.appendChild(el("span", {"class":"sub"}, all.nodes.length + " " + T("items") + ", " + all.edges.length + " " + T("links")));
  sec.appendChild(tools);
  var wrap = el("div", {"class":"wrap"}), holder = el("div", {"class":"map"}), side = el("div", {"class":"side", "aria-live":"polite"});
  wrap.appendChild(holder); wrap.appendChild(side); sec.appendChild(wrap);
  var lg = el("div"); sec.appendChild(lg);
  function render(){
    holder.textContent = ""; lg.textContent = ""; side.textContent = T("Select an item to see its source, level and date.");
    var g = viewGraph(v, folded);
    api = drawMap(holder, side, g, v); lg.appendChild(legend(g)); api.filter(q.value);
    if (tg) tg.textContent = T(folded ? "Expand groups" : "Fold groups");
  }
  if (tg) tg.addEventListener("click", function(){ folded = !folded; render(); });
  q.addEventListener("input", function(){ api.filter(q.value); });
  render();
  sec.appendChild(el("h2", null, T("Items")));
  var cols = [["Item","label"],["Kind","kind"],["Group","group"],["Level","level"],["State","state"]];
  if (all.nodes.some(function(n){ return n.boundary; })) cols.push(["Boundary","boundary"]);
  if (all.nodes.some(function(n){ return n.personal_data === true; })) cols.push(["Personal data", function(n){ return n.personal_data === true ? "yes" : ""; }]);
  cols.push(["Verified","verified","nw"]);
  if (!M.external) cols.push(["Source","source","src"]);
  cols.push(["Note","note"]);
  sec.appendChild(table(cols, all.nodes));
  if (all.edges.length){
    sec.appendChild(el("h2", null, T("Links")));
    var ec = [["From", function(e){ return name(e.from); }],["", "kind"],["To", function(e){ return name(e.to); }],["What","label"],["Level","level"],["Verified","verified","nw"]];
    if (!M.external) ec.push(["Source","source","src"]);
    sec.appendChild(table(ec, all.edges));
  }
}

function unitsTable(){
  var cols = [["Unit","label"],["State","state"],["From","start","nw"],["To", function(u){ return u.end || (u.due ? T("due") + " " + u.due : ""); }, "nw"],
    ["Progress", function(u){ return u.total ? bar(u.done||0, u.total) : ""; }],["", function(u){ return u.total ? (u.done||0) + " / " + u.total : ""; }, "nw"]];
  if (!M.external){ cols.push(["Range","range","src nw"]); cols.push(["Document","doc","src"]); }
  return table(cols, M.units || []);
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

function overview(sec){
  var lv = count(NODES, "level"), sc = secCounts();
  var dates = NODES.map(function(n){ return n.verified; }).filter(Boolean).sort();
  var cards = el("div", {"class":"cards"});
  function card(n, l){ var c = el("div", {"class":"card"}); c.appendChild(el("div", {"class":"n"}, n)); c.appendChild(el("div", {"class":"l"}, T(l))); cards.appendChild(c); }
  card(NODES.length, "items in the model"); card(EDGES.length, "links");
  card(lv.observed||0, "observed running"); card(lv.declared||0, "declared in the repository");
  if (!M.external){ card(sc ? shown(sc.findings) : "not reviewed", "open findings"); card(sc ? shown(sc.alerts) : "not read", "open alerts"); }
  card(M.external ? num(M.drift_count) : (M.drift||[]).length, "drift rows"); card(dates[0] || "-", "oldest verification");
  if (M.external) card(num(M.not_read_count), "resources not read");
  sec.appendChild(cards);
  var ch = el("div", {"class":"charts"});
  if (NODES.length) ch.appendChild(chartBox("Evidence: how much of the system was seen running", stacked([["observed", lv.observed||0, "var(--l-observed)"],["declared", lv.declared||0, "var(--l-declared)"],["planned", lv.planned||0, "var(--l-planned)"],["unknown", lv.unknown||0, "var(--l-unknown)"]]), null, true));
  function series(id){ var f = factBy[id]; return f && Array.isArray(f.series) && f.series.length ? f : null; }
  var f;
  if ((f = series("activity_weekly"))) ch.appendChild(chartBox(f.label, vbars(f.series), fmt(f.value) + " " + T("in the period") + " · " + (f.date || "")));
  if ((f = series("code_by_folder"))) ch.appendChild(chartBox(f.label, hbars(f.series), T("estimate, by file extension") + " · " + (f.date || "")));
  if ((f = series("languages"))) ch.appendChild(chartBox("Languages, lines of code", hbars(f.series), T("estimate, by file extension") + " · " + (f.date || "")));
  if ((f = series("churn"))) ch.appendChild(chartBox(f.label, hbars(f.series), T("changes concentrate where risk does") + " · " + (f.date || "")));
  if (RES && sc){                                         /* by severity only where the register is: the internal build */
    if (total(sc.findings)) ch.appendChild(chartBox("Open findings by severity", sevBars(sc.findings), sc.date || ""));
    if (total(sc.alerts)) ch.appendChild(chartBox("Open alerts by severity", sevBars(sc.alerts), "severity as each source states it \u00b7 " + (sc.date || "")));
  }
  var tl = timeline(M.units || []);
  if (tl) ch.appendChild(chartBox("Units of work", tl, T("dashed line: the date of the model"), true));
  if (ch.children.length) sec.appendChild(ch);
  var nak = Object.keys(NA);
  if (nak.length){
    sec.appendChild(el("h2", null, T("Not applicable to this system")));
    sec.appendChild(table([["View", function(k){ return k; }],["Why", function(k){ return NA[k]; }]], nak));
  }
  if ((M.sources_not_read||[]).length){
    sec.appendChild(el("h2", null, T("Not read in this run")));
    sec.appendChild(table([["Resource","resource"],["Why","why"],["Would need","would_need"]], M.sources_not_read));
  }
  if ((M.units||[]).length){ sec.appendChild(el("h2", null, T("Units of work"))); sec.appendChild(unitsTable()); }
  var flat = FACTS.filter(function(x){ return !Array.isArray(x.series) || x.id === "languages"; });
  if (flat.length){
    sec.appendChild(el("h2", null, T("Figures")));
    var cols = [["Figure","label"],["Value","value"],["Date","date","nw"],["", function(x){ return x.heuristic ? T("estimate") : ""; }]];
    if (!M.external) cols.push(["How it was produced","command","src"]);
    sec.appendChild(table(cols, flat));
  }
  if ((M.sources_read||[]).length){
    sec.appendChild(el("h2", null, T("Read in this run")));
    sec.appendChild(table([["Resource","resource"],["Reached by","reached_by"],["Date","date","nw"]], M.sources_read));
  }
}

function security(sec){
  var sc = secCounts();
  if (!RES){
    if (!sc){ sec.appendChild(el("div", {"class":"empty"}, "Not reviewed: no security review is recorded in the model. This is not a clean bill.")); return; }
    var strip = el("div", {"class":"strip"});
    [["findings","open findings"],["alerts","open alerts"]].forEach(function(k){
      var c0 = sc[k[0]], c = el("span", {"class":"chip"});
      if (nr(c0)) c.textContent = k[1] + ": not read";
      else { c.appendChild(el("b", null, total(c0))); c.appendChild(document.createTextNode(" " + k[1] + (total(c0) ? "" : ", among what was read"))); }
      strip.appendChild(c);
    });
    sec.appendChild(strip);
    sec.appendChild(el("div", {"class":"empty"}, "Totals at " + (sc.date || "?") + ". Severity, area and every detail of a finding or an alert are kept at their source and in the internal dossier, never in a repository. A total says how many are open among what was read, not that the product is safe."));
    return;
  }
  var order = function(a, b){ return SEV.indexOf(a.severity) - SEV.indexOf(b.severity); };
  var fs = (RES.findings || []).slice().sort(order), sg = (RES.signals || []).slice();
  var srcs = Array.isArray(RES.signals_sources_read) ? RES.signals_sources_read : [];
  sec.appendChild(el("div", {"class":"sub"}, "Internal build. Read-only review: not a penetration test, not an audit. Keep this file out of every repository."));
  var ch = el("div", {"class":"charts"});
  if (fs.length) ch.appendChild(chartBox("Open findings by severity", sevBars(sc.findings), sc.date || ""));
  var areas = count(fs.filter(function(x){ return !CLOSED.test(x.state||"open") && (x.state||"open") !== "accepted"; }), "area"), ak = Object.keys(areas).sort(function(a, b){ return areas[b] - areas[a]; });
  if (ak.length) ch.appendChild(chartBox("Open findings by area", hbars(ak.map(function(k){ return [k, areas[k]]; })), sc.date || ""));
  if (ch.children.length) sec.appendChild(ch);
  sec.appendChild(el("h2", null, T("Findings")));
  if (fs.length) sec.appendChild(table([["Severity", function(x){ return sevTag(x.severity); }, "nw"],["Area","area"],["What","what"],["Evidence","evidence","src"],["Basis","basis"],["Remedy","remedy"],["Owner","owner"],["Due","due","nw"],["First seen","first_seen","nw"],["State","state"]], fs));
  else sec.appendChild(el("div", {"class":"empty"}, (RES.checked||[]).length ? "No findings recorded in the areas checked. This is not a clean bill: see what was not checked." : "Findings: not read. No area was checked in this run."));
  sec.appendChild(el("h2", null, "Areas checked, and not checked"));
  sec.appendChild(el("div", {"class":"sub"}, "Checked: " + ((RES.checked||[]).join(", ") || "none")));
  if ((RES.not_checked||[]).length) sec.appendChild(table([["Area","area"],["Why","why"],["Would need","would_need"]], RES.not_checked));
  sec.appendChild(el("h2", null, T("Alerts")));
  if (sg.length) sec.appendChild(table([["Severity","severity","nw"],["Kind","kind"],["Target","target"],["Read from","source"],["First seen","first_seen","nw"],["Last seen","last_seen","nw"],["State","state"],
    ["Confirmed at source", function(x){ return x.confirmed_at_source === true ? "yes" : "no"; }],["Reference","id","src"],["Link", function(x){ return link(x); }]], sg));
  else sec.appendChild(el("div", {"class":"empty"}, srcs.length ? "No alert open at the sources read: " + srcs.join(", ") + "." : "Alerts: not read. No alert source was reached in this run, so nothing can be said about them."));
}

function drift(sec){
  var d = M.drift || [];
  if (!d.length){ sec.appendChild(el("div", {"class":"empty"}, "No drift rows. Either nothing was compared (no design, no platform, no plan reached) or the sides agree.")); return; }
  var cols = [["Kind","kind"],["What","what"],["One side","one_side"]];
  if (!M.external) cols.push(["Its source","source_one","src"]);
  cols.push(["Other side","other_side"]);
  if (!M.external) cols.push(["Its source","source_other","src"]);
  cols.push(["Owner","owner"]); cols.push(["Reported","reported"]);
  sec.appendChild(table(cols, d));
}

/* ---- page ---- */
document.documentElement.lang = M.lang || "en";
document.getElementById("title").textContent = (M.product || "System") + ": " + T("system view");
var lv0 = count(NODES, "level");
document.getElementById("subtitle").textContent = T("Model of") + " " + (M.generated || "?") + " · " + T("dated snapshot") + (M.profile ? " · " + M.profile : "") +
  (M.external ? " · external copy" + ((M.external_views||[]).some(function(v){ return v !== "code" && v !== "delivery"; }) ? " for a named reader, with " + (M.external_views||[]).join(", ") + ": not for a public place" : ": open tier only") + ", no security, no network, no sources" : RES ? " · internal build: holds open findings, keep it out of every repository" : " · repository build: security as totals only" + (M.security_counts ? "" : ", not reviewed"));
var strip0 = document.getElementById("strip");
LEVELS.forEach(function(k){ var c = el("span", {"class":"chip"}); c.appendChild(el("b", null, lv0[k]||0)); c.appendChild(document.createTextNode(" " + T(k))); strip0.appendChild(c); });
if ((M.sources_not_read||[]).length){ strip0.appendChild(el("span", {"class":"chip"}, "not read: " + M.sources_not_read.map(function(x){ return x.resource; }).join(", "))); }
document.getElementById("foot").textContent = T("Built from the system model. Observed: read from the running platform. Declared: in the repository. Planned: from the design or the plan. An item is only as current as its verification date.");

var tabs = document.getElementById("tabs"), main = document.getElementById("main"), built = {};
function build(v){
  if (built[v]) return; built[v] = 1;
  var sec = main.querySelector('[data-v="' + v + '"]');
  if (v === "overview") overview(sec); else if (v === "security") security(sec); else if (v === "drift") drift(sec);
  else { mapView(sec, v); if (v === "delivery" && (M.units||[]).length){ sec.appendChild(el("h2", null, T("Units of work"))); sec.appendChild(unitsTable()); } }
}
function show(v, quiet){
  if (!main.querySelector('[data-v="' + v + '"]')) v = "overview";
  Array.prototype.forEach.call(tabs.children, function(b){ b.setAttribute("aria-selected", b.dataset.v === v ? "true" : "false"); });
  Array.prototype.forEach.call(main.children, function(s){ s.style.display = s.dataset.v === v ? "" : "none"; });
  build(v);
  if (!quiet){ try { history.replaceState(null, "", "#" + v); } catch (e) {} }
}
VIEWS.forEach(function(v){
  var sc = secCounts();
  var n = v[0] === "security" ? (sc && !(nr(sc.findings) && nr(sc.alerts)) ? total(sc.findings) + total(sc.alerts) + (nr(sc.findings) || nr(sc.alerts) ? "+?" : "") : "?") : v[0] === "drift" ? (M.drift||[]).length : v[0] === "overview" ? "" : viewGraph(v[0], false).nodes.length;
  var b = el("button", {type:"button", role:"tab", "data-v":v[0]}, T(v[1]) + (n === "" ? "" : " (" + n + ")"));
  if (n === 0) b.className = "zero";
  b.addEventListener("click", function(){ show(v[0]); }); tabs.appendChild(b);
  var s = el("section", {"data-v":v[0], role:"tabpanel"}); s.style.display = "none";
  s.appendChild(el("h2", {"class":"vt"}, T(v[1]))); main.appendChild(s);
});
show((location.hash || "").slice(1) || "overview", true);
window.addEventListener("beforeprint", function(){ VIEWS.forEach(function(v){ build(v[0]); }); });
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


def stop(src, problems: list[str]) -> None:
    print(f"{len(problems)} problem(s) in {safe(src)}, nothing built:")
    for p in problems:
        print("  " + p)
    sys.exit(1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", help="the system model, a JSON file")
    ap.add_argument("out", nargs="?", help="the page to write")
    ap.add_argument("--check", action="store_true", help="validate only")
    ap.add_argument("--external", action="store_true", help="build the copy that may leave: open tier only; with a .json output, the model that may be committed in a public repository")
    ap.add_argument("--include", default="", help="with --external: internal-tier views the owner chose to show a named reader (runtime,data,third-parties)")
    ap.add_argument("--restricted", help="alerts and findings for the internal build; the page must then be written outside any repository")
    ap.add_argument("--facts", help="the figures file (default: facts.json beside the model)")
    ap.add_argument("--mermaid", metavar="VIEW", choices=VIEW_NAMES, help="print the diagram text of one view")
    ap.add_argument("--summary", action="store_true", help="print a short Markdown summary")
    a = ap.parse_args()
    if a.external and a.restricted:
        sys.exit("--external and --restricted exclude each other: the copy that leaves holds no security detail")
    include = [v for v in a.include.split(",") if v]
    if include and not a.external:
        sys.exit("--include only goes with --external")
    if any(v not in EXT_OPTIONAL for v in include):
        sys.exit(f"--include takes {', '.join(EXT_OPTIONAL)}: the network view and the security view never leave")

    src = Path(a.model)
    for q in (src, Path(a.facts) if a.facts else src.with_name("facts.json"), Path(a.restricted).expanduser() if a.restricted else None):
        if q is not None and q.is_symlink():
            sys.exit("an input is a symbolic link: it could point at a file that is not the product's. Nothing built")
    model = load(src, "model")
    problems = validate(model)
    if problems:
        stop(src, problems)

    facts_path = Path(a.facts) if a.facts else src.with_name("facts.json")
    facts = []
    if facts_path.exists():
        raw = load(facts_path, "figures file")
        facts = raw.get("facts", []) if isinstance(raw, dict) else raw
        if not isinstance(facts, list) or any(not isinstance(f, dict) for f in facts):
            sys.exit(f"figures file has no list of facts: {facts_path}")
        fp: list[str] = []
        secrets_walk(facts, "figures", fp)
        if fp:
            stop(facts_path, fp)
    elif a.facts:
        sys.exit(f"figures file not found: {facts_path}")

    restricted = None
    if a.restricted:
        rp = Path(a.restricted).expanduser()
        restricted = load(rp, "restricted file")
        problems = validate_restricted(restricted)
        if problems:
            stop(rp, problems)
        if rp.is_symlink() or in_vcs_tree(rp):
            sys.exit("the restricted file sits inside a repository, or is a link: move it beside the internal dossier; "
                     "alert and finding detail never rests in a repository")

    if model.get("external") is True:                       # already an external copy: it can only stay one
        if restricted:
            sys.exit("an external model cannot carry the security register: build the internal page from the full model")
        facts = [f for f in model.pop("facts", []) if isinstance(f, dict)]
        a.external, include = True, [v for v in model.get("external_views", []) if v in EXT_OPTIONAL]
        model, facts = external(model, facts, include)
    elif a.external:
        model, facts = external(model, facts, include)
    wide = [v for v in model.get("external_views", []) if v in EXT_OPTIONAL] if a.external else []
    if a.mermaid:
        if a.external and a.mermaid not in model["external_views"]:
            sys.exit(f"the {a.mermaid} view is not part of this external copy")
        sys.stdout.write(mermaid(model, a.mermaid))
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
        print(f"ok   {safe(src)}: {summary_line}")
        return
    if not a.out:
        sys.exit("give the output path, or --check, --mermaid VIEW, --summary")
    out = Path(a.out).expanduser()
    if out.is_symlink():
        sys.exit("the output path is a symbolic link: nothing written")
    if restricted and in_vcs_tree(out):
        sys.exit("the internal build holds open findings and alerts: it is never written inside a repository.\n"
                 "Write it beside the internal dossier")
    if out.suffix.lower() == ".json":
        if not a.external:
            sys.exit("a .json output is the external model: add --external")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(dict(model, facts=facts), indent=2, ensure_ascii=False) + "\n")
        print(f"ok   {safe(out)}: external model, {summary_line}")
        return
    title = f"{model.get('product') or 'System'}: system view"
    parts = {"TITLE": re.sub(r"[<>&]", "", title), "MODEL": embed(model),
             "CFG": embed({"defaultViews": DEFAULT_VIEWS, "facts": facts, "restricted": restricted, "labelKeys": LABEL_KEYS})}
    html = re.sub(r"__(TITLE|MODEL|CFG)__", lambda k: parts[k.group(1)], PAGE)   # one pass: model text is never re-scanned
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)
    print(f"ok   {safe(out)}: {build_name} build, {summary_line}, {len(html) // 1024} KB")


if __name__ == "__main__":
    main()
