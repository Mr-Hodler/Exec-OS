#!/usr/bin/env python3
"""Build the system page from the system model.

    python3 build_system_view.py docs/system-model.json docs/system-view.html
    python3 build_system_view.py docs/system-model.json --check        # validate only, list every problem
    python3 build_system_view.py model.json out.html --external        # the copy that may leave
    python3 build_system_view.py model.json out.html --facts docs/facts.json

One self-contained file: no network, no dependency, opens from disk in any
browser and prints. The model is embedded as data and drawn by the script
inside the page; nothing from the model is ever inserted as markup.

The figures are not part of the model: they are read from facts.json beside it
(or --facts) at build time, so a figure lives in one file.

This script builds the dated snapshot. A page that refreshes itself is made by
the environment that hosts it; see references/system-model.md.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

LEVELS = {"declared", "observed", "planned", "unknown"}
STATES = {"done", "partial", "missing", ""}
VIEW_NAMES = ["code", "runtime", "network", "data", "delivery", "third-parties"]
DRIFT_KINDS = {"designed-built", "declared-observed", "planned-done", "documented-actual"}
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
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|\bAKIA[0-9A-Z]{16}\b|\bAIza[0-9A-Za-z_-]{30,}"
    r"|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}|\bglpat-[A-Za-z0-9_-]{16,}"
    r"|\bxox[abprs]-[A-Za-z0-9-]{10,}|\b[sr]k_(live|test)_[A-Za-z0-9]{16,}|\bsk-[A-Za-z0-9_-]{20,}"
    r"|\beyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\."
    r"|://[^/\s:@]+:[^/\s:@]+@"
    r"|hooks\.slack\.com/services/\S+|discord(app)?\.com/api/webhooks/\S+")
SECRET_WORD = r"(?:pass(?:word|wd)?|secret|token|api[_-]?key|private[_-]?key|credential)"
SECRET_KEY = re.compile(SECRET_WORD, re.I)
ASSIGN = re.compile(r"[A-Za-z0-9_.-]*" + SECRET_WORD + r"[A-Za-z0-9_.-]*\s*([=:])\s*['\"]?([^\s'\",;]+)", re.I)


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


def resolved_views(n: dict) -> list[str]:
    return list(n.get("views") or DEFAULT_VIEWS.get(n.get("kind"), ["runtime"]))


def validate(m) -> list[str]:
    P: list[str] = []
    if not isinstance(m, dict):
        return ["the model is not an object"]
    if not m.get("product"):
        P.append("model: no product")
    if not ISO.match(str(m.get("generated", ""))):
        P.append("model: generated must be a date as YYYY-MM-DD")
    for key in ("nodes", "edges", "units", "signals", "drift"):
        if key in m and not isinstance(m[key], list):
            P.append(f"model: {key} must be a list")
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
        if nid in ids:
            P.append(f"node {nid}: duplicate id")
        ids.add(nid)
        for k in ("label", "kind", "source"):
            if not n.get(k):
                P.append(f"node {nid}: no {k}")
        if not ISO.match(str(n.get("verified", ""))):
            P.append(f"node {nid}: verified must be a date as YYYY-MM-DD")
        if n.get("level") not in LEVELS:
            P.append(f"node {nid}: level '{n.get('level')}' is not one of {sorted(LEVELS)}")
        if n.get("state", "") not in STATES:
            P.append(f"node {nid}: state '{n.get('state')}' is not done, partial or missing")
        bad = [v for v in (n.get("views") or []) if v not in VIEW_NAMES]
        if bad:
            P.append(f"node {nid}: unknown view {bad}, use {VIEW_NAMES}")
    for i, e in enumerate(m.get("edges") if isinstance(m.get("edges"), list) else []):
        if not isinstance(e, dict):
            P.append(f"edge {i}: not an object")
            continue
        tag = f"edge {i} ({e.get('from')} > {e.get('to')})"
        for end in ("from", "to"):
            if e.get(end) not in ids:
                P.append(f"{tag}: {end} is not a node")
        if not e.get("kind"):
            P.append(f"{tag}: no kind")
        if e.get("level") not in LEVELS:
            P.append(f"{tag}: no valid level")
        if not e.get("source"):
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
        tag = f"drift {i} '{d.get('what')}'"
        if d.get("kind") not in DRIFT_KINDS:
            P.append(f"{tag}: kind is not one of {sorted(DRIFT_KINDS)}")
        for k in ("what", "one_side", "other_side", "source_one", "source_other"):
            if not d.get(k):
                P.append(f"{tag}: no {k} (a drift row is a fact with two sides and two sources)")
    for i, s in enumerate(m.get("signals") if isinstance(m.get("signals"), list) else []):
        if not isinstance(s, dict):
            P.append(f"signal {i}: not an object")
            continue
        for k in ("source", "kind", "severity", "target", "state"):
            if not s.get(k):
                P.append(f"signal {i}: no {k}")
        for k in ("first_seen", "last_seen"):
            if s.get(k) and not ISO.match(str(s[k])):
                P.append(f"signal {i}: {k} must be a date as YYYY-MM-DD")
        if not isinstance(s.get("confirmed_at_source"), bool):
            P.append(f"signal {i}: confirmed_at_source must be true or false")
    for i, u in enumerate(m.get("units") if isinstance(m.get("units"), list) else []):
        if not isinstance(u, dict) or not (u.get("id") and u.get("label") and u.get("state")):
            P.append(f"unit {i}: needs id, label and state")

    def walk(v, path, key=""):
        if isinstance(v, dict):
            for k, x in v.items():
                walk(x, f"{path}.{k}", str(k))
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f"{path}[{i}]", key)
        elif isinstance(v, str):
            keyed = bool(SECRET_KEY.search(key)) and len(v) >= 8 and " " not in v and not is_name(v) and mixed(v)
            if keyed or secret_in(v):
                P.append(f"{path}: looks like a secret value, refer to it by name instead")
    walk(m, "model")
    return P


def external(m: dict, facts: list) -> tuple[dict, list]:
    """The copy for an outside reader: no alerts, no network view, no domains, no secret references, no paths."""
    m = copy.deepcopy(m)
    kept = []
    for n in m.get("nodes", []):
        views = [v for v in resolved_views(n) if v != "network"]
        if n.get("kind") in ("secret-ref", "domain") or not views:
            continue
        n["views"] = views
        n.pop("source", None)
        n.pop("origin", None)
        kept.append(n)
    ids = {n["id"] for n in kept}
    edges = []
    for e in m.get("edges", []):
        if e["from"] not in ids or e["to"] not in ids:
            continue
        if e.get("views"):
            e["views"] = [v for v in e["views"] if v != "network"]
            if not e["views"]:
                continue
        e.pop("source", None)
        e.pop("origin", None)
        edges.append(e)
    m["nodes"], m["edges"], m["signals"] = kept, edges, []
    for d in m.get("drift", []):
        d.pop("source_one", None)
        d.pop("source_other", None)
    for u in m.get("units", []):
        u.pop("range", None)
        u.pop("doc", None)
    m["external"] = True
    out = []
    for f in facts:
        if f.get("id") == "remote":
            continue
        out.append({k: v for k, v in f.items() if k not in ("command", "note", "origin")})
    return m, out


def embed(obj) -> str:
    """JSON that cannot close or open a tag inside the page, whatever the model holds."""
    s = json.dumps(obj, ensure_ascii=False)
    for a, b in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026"), (" ", "\\u2028"), (" ", "\\u2029")):
        s = s.replace(a, b)
    return s


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--ink:#1b1f24;--mute:#5b6570;--line:#d5dae0;--bg:#fff;--soft:#f5f6f8;--accent:#1f4e79;
--code:#e9edf2;--compute:#dfeaf7;--data:#e1f0e4;--ext:#f8ecd4;--deliv:#dcefee;--net:#ececec;--other:#f1f1f1}
*{box-sizing:border-box}
body{margin:0;font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg)}
header{padding:18px 24px 12px;border-bottom:1px solid var(--line)}
h1{font-size:19px;margin:0 0 4px}
h2{font-size:15px;margin:22px 0 8px}
h2.vt{display:none}
.sub{color:var(--mute);font-size:13px}
.strip{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.chip{border:1px solid var(--line);border-radius:4px;padding:3px 8px;font-size:12px;background:var(--soft)}
.chip b{font-weight:600}
nav{display:flex;flex-wrap:wrap;gap:2px;padding:0 24px;border-bottom:1px solid var(--line);background:var(--soft)}
nav button{font:inherit;border:0;background:none;padding:10px 12px;cursor:pointer;color:var(--mute);border-bottom:2px solid transparent}
nav button[aria-selected="true"]{color:var(--ink);border-bottom-color:var(--accent);font-weight:600}
nav button:focus-visible,input:focus-visible,.node:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
main{padding:8px 24px 40px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin:12px 0}
.card{border:1px solid var(--line);border-radius:6px;padding:10px 12px}
.card .n{font-size:22px;font-weight:600}
.card .l{color:var(--mute);font-size:12px}
.tools{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:10px 0}
input[type=search]{font:inherit;padding:5px 8px;border:1px solid var(--line);border-radius:4px;min-width:220px}
.tools button{font:inherit;padding:5px 10px;border:1px solid var(--line);border-radius:4px;background:var(--bg);cursor:pointer}
.wrap{display:grid;grid-template-columns:minmax(0,1fr) 280px;gap:14px;align-items:start}
.map{border:1px solid var(--line);border-radius:6px;overflow:auto;max-height:640px;background:var(--bg)}
.side{border:1px solid var(--line);border-radius:6px;padding:12px;font-size:13px;min-height:120px;word-break:break-word}
.side dt{color:var(--mute);font-size:12px;margin-top:8px}.side dd{margin:0}
.legend{display:flex;flex-wrap:wrap;gap:12px;font-size:12px;color:var(--mute);margin:8px 0}
.legend span{display:inline-flex;align-items:center;gap:5px}
.sw{width:22px;height:12px;border-radius:3px;border:1px solid #5b6570;display:inline-block}
table{border-collapse:collapse;width:100%;font-size:13px;margin-top:6px}
th,td{text-align:left;padding:5px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{background:var(--soft);font-weight:600}
td.src{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;color:var(--mute);overflow-wrap:anywhere}
td.nw{white-space:nowrap}
.bar{height:8px;background:var(--soft);border:1px solid var(--line);border-radius:4px;min-width:90px;overflow:hidden}
.bar i{display:block;height:100%;background:var(--accent)}
.empty{padding:22px;color:var(--mute);border:1px dashed var(--line);border-radius:6px;margin-top:12px}
.node{cursor:pointer}
.node text{font-size:12px;fill:var(--ink)}
.node .k{font-size:10px;fill:var(--mute)}
.node.dim{opacity:.18}.edge.dim{opacity:.08}
.node.sel rect{stroke:var(--accent);stroke-width:3}
.edge{fill:none;stroke:#8a939d;stroke-width:1.2}
.edge.planned,.edge.unknown{stroke-dasharray:5 4}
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
var NODES = M.nodes || [], EDGES = M.edges || [], FACTS = CFG.facts || [], NS = "http://www.w3.org/2000/svg";
var LABELS = M.labels || {};
function T(s){ return Object.prototype.hasOwnProperty.call(LABELS, s) ? String(LABELS[s]) : s; }
var byId = {}; NODES.forEach(function(n){ byId[n.id] = n; });

var VIEWS = [
 ["overview","Overview"],["code","Code"],["runtime","Runtime and infrastructure"],["network","Network"],
 ["data","Data"],["delivery","Delivery"],["third-parties","Third parties"],["alerts","Alerts"],["drift","Drift"]];
if (M.external) VIEWS = VIEWS.filter(function(v){ return v[0] !== "alerts" && v[0] !== "network"; });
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
function sv(tag, attrs){
  var e = document.createElementNS(NS, tag), k;
  for (k in (attrs||{})) e.setAttribute(k, attrs[k]);
  return e;
}
function views(n){ return (n.views && n.views.length) ? n.views : (DEFAULT_VIEWS[n.kind] || ["runtime"]); }
function count(list, key){ var c = {}; list.forEach(function(x){ var v = x[key] || "unknown"; c[v] = (c[v]||0)+1; }); return c; }
function cut(s, n){ s = String(s||""); return s.length > n ? s.slice(0, n-1) + "…" : s; }
function name(id){ return byId[id] ? byId[id].label : id; }

function table(cols, rows){
  var t = el("table"), tr = el("tr");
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
  t.appendChild(tb); return t;
}
function bar(done, total){
  var b = el("div", {"class":"bar", "title": done + " / " + total}), i = el("i");
  i.style.width = Math.max(0, Math.min(100, total ? Math.round(100*done/total) : 0)) + "%"; b.appendChild(i); return b;
}
function link(u){
  if (typeof u === "string" && /^https:\/\//.test(u)){ var a = el("a", {href:u, rel:"noopener noreferrer", target:"_blank"}, T("open at source")); return a; }
  return u || "";
}

/* ---- which nodes and edges a view holds ---- */
function viewGraph(v, folded){
  var ns = NODES.filter(function(n){ return views(n).indexOf(v) >= 0; });
  if (v === "third-parties"){
    var keep = {}; ns.forEach(function(n){ keep[n.id] = 1; });
    EDGES.forEach(function(e){
      if (keep[e.from] === 1 && byId[e.to] && !keep[e.to]) keep[e.to] = 2;
      if (keep[e.to] === 1 && byId[e.from] && !keep[e.from]) keep[e.from] = 2;
    });
    ns = NODES.filter(function(n){ return keep[n.id]; });
  }
  var inView = {}; ns.forEach(function(n){ inView[n.id] = n; });
  var es = EDGES.filter(function(e){
    return inView[e.from] && inView[e.to] && (!e.views || !e.views.length || e.views.indexOf(v) >= 0 || v === "third-parties");
  });
  if (folded){
    var map = {}, groups = {};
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
    var seen = {}, es2 = [];
    es.forEach(function(e){
      var a = map[e.from], b = map[e.to], k = a + ">" + b + ">" + e.kind;
      if (a === b || seen[k]) return; seen[k] = 1;
      es2.push({from:a, to:b, kind:e.kind, level:e.level, label:e.label, source:e.source, verified:e.verified});
    });
    ns = out; es = es2;
  }
  return {nodes:ns, edges:es};
}

/* ---- layered layout: longest path, then barycentre sweeps ---- */
function layout(ns, es){
  var i, idx = {}, n = ns.length;
  ns.forEach(function(x, i){ idx[x.id] = i; });
  var out = ns.map(function(){ return []; }), inn = ns.map(function(){ return []; }), deg = new Array(n).fill(0);
  es.forEach(function(e){ var a = idx[e.from], b = idx[e.to]; if (a === undefined || b === undefined || a === b) return; out[a].push(b); inn[b].push(a); deg[a]++; deg[b]++; });
  var st = new Array(n).fill(0), back = {};
  function dfs(u){ st[u] = 1; out[u].forEach(function(v){ if (st[v] === 0) dfs(v); else if (st[v] === 1) back[u + ">" + v] = 1; }); st[u] = 2; }
  for (i = 0; i < n; i++) if (st[i] === 0) dfs(i);
  var layer = new Array(n).fill(0), changed = true, guard = 0;
  while (changed && guard++ < n + 2){
    changed = false;
    for (i = 0; i < n; i++) out[i].forEach(function(v){ if (!back[i + ">" + v] && layer[v] < layer[i] + 1){ layer[v] = layer[i] + 1; changed = true; } });
  }
  var cols = [], loose = [];
  for (i = 0; i < n; i++){ if (deg[i] === 0){ loose.push(i); continue; } (cols[layer[i]] = cols[layer[i]] || []).push(i); }
  cols = cols.filter(Boolean);
  var dense = cols.length > 7, W = dense ? 150 : 184, H = 46, GX = dense ? 44 : 74, GY = 16, PAD = 18;
  var pos = new Array(n);
  function place(){ cols.forEach(function(c, ci){ c.forEach(function(u, ri){ pos[u] = {c:ci, r:ri}; }); }); }
  place();
  for (var sweep = 0; sweep < 4; sweep++){
    cols.forEach(function(c, ci){
      if ((sweep % 2 === 0 && ci === 0) || (sweep % 2 === 1 && ci === cols.length - 1)) return;
      var nb = sweep % 2 === 0 ? inn : out;
      c.sort(function(a, b){
        function bc(u){ var l = nb[u].filter(function(v){ return pos[v]; }); if (!l.length) return pos[u].r; return l.reduce(function(s, v){ return s + pos[v].r; }, 0) / l.length; }
        return bc(a) - bc(b);
      });
    });
    place();
  }
  var tall = cols.reduce(function(m, c){ return Math.max(m, c.length); }, 0);
  var XY = {}, graphH = tall * (H + GY);
  cols.forEach(function(c, ci){
    var off = (graphH - c.length * (H + GY)) / 2;
    c.forEach(function(u, ri){ XY[ns[u].id] = {x: PAD + ci * (W + GX), y: PAD + off + ri * (H + GY)}; });
  });
  var width = Math.max(PAD * 2 + cols.length * (W + GX) - (cols.length ? GX : 0), 760);
  var per = Math.max(1, Math.floor((width - PAD * 2 + 14) / (W + 14))), y0 = PAD + graphH + (cols.length ? 18 : 0);
  loose.forEach(function(u, k){ XY[ns[u].id] = {x: PAD + (k % per) * (W + 14), y: y0 + Math.floor(k / per) * (H + GY)}; });
  var height = y0 + Math.ceil(loose.length / per) * (H + GY) + PAD;
  return {XY:XY, W:W, H:H, width:width, height:Math.max(height, 120), chars: dense ? 21 : 26};
}

function drawMap(holder, side, g){
  var L = layout(g.nodes, g.edges);
  var svg = sv("svg", {width:L.width, height:L.height, viewBox:"0 0 " + L.width + " " + L.height, role:"img", "aria-label":g.nodes.length + " items"});
  var defs = sv("defs"), mk = sv("marker", {id:"arr", viewBox:"0 0 10 10", refX:"9", refY:"5", markerWidth:"7", markerHeight:"7", orient:"auto-start-reverse"});
  mk.appendChild(sv("path", {d:"M0,0 L10,5 L0,10 z", fill:"#8a939d"})); defs.appendChild(mk); svg.appendChild(defs);
  var edgeEls = [], nodeEls = {};
  g.edges.forEach(function(e){
    var a = L.XY[e.from], b = L.XY[e.to]; if (!a || !b) return;
    var fwd = b.x > a.x, x1 = fwd ? a.x + L.W : a.x, x2 = fwd ? b.x : (b.x === a.x ? b.x : b.x + L.W);
    var y1 = a.y + L.H / 2, y2 = b.y + L.H / 2, dx = Math.max(30, Math.abs(x2 - x1) / 2), s = fwd ? 1 : -1;
    var d = b.x === a.x ? "M" + a.x + "," + y1 + " C" + (a.x - 46) + "," + y1 + " " + (a.x - 46) + "," + y2 + " " + b.x + "," + y2
                        : "M" + x1 + "," + y1 + " C" + (x1 + s*dx) + "," + y1 + " " + (x2 - s*dx) + "," + y2 + " " + x2 + "," + y2;
    var p = sv("path", {d:d, "class":"edge " + (e.level || ""), "marker-end":"url(#arr)"});
    var t = sv("title"); t.textContent = name(e.from) + " " + e.kind + " " + name(e.to) + (e.label ? ": " + e.label : "");
    p.appendChild(t); svg.appendChild(p); edgeEls.push([p, e]);
  });
  g.nodes.forEach(function(n){
    var xy = L.XY[n.id], grp = sv("g", {"class":"node", tabindex:"0", transform:"translate(" + xy.x + "," + xy.y + ")", role:"button", "aria-label":n.label + ", " + n.kind + ", " + n.level});
    var fam = FAMILY[n.kind] || "other";
    var r = sv("rect", {width:L.W, height:L.H, rx:"6", fill:"var(--" + fam + ")", stroke:"#5b6570", "stroke-width": n.level === "observed" ? "2.2" : "1"});
    if (n.level === "planned") r.setAttribute("stroke-dasharray", "6 4");
    if (n.level === "unknown") r.setAttribute("stroke-dasharray", "2 3");
    var t1 = sv("text", {x:"10", y:"19"}); t1.textContent = cut(n.label, L.chars);
    var t2 = sv("text", {x:"10", y:"35", "class":"k"}); t2.textContent = cut(n.kind + " · " + n.level + (n.state && n.state !== "done" ? " · " + n.state : ""), L.chars + 6);
    grp.appendChild(r); grp.appendChild(t1); grp.appendChild(t2);
    function pick(){ Object.keys(nodeEls).forEach(function(k){ nodeEls[k].classList.remove("sel"); }); grp.classList.add("sel"); detail(side, n, g); }
    grp.addEventListener("click", pick);
    grp.addEventListener("keydown", function(ev){ if (ev.key === "Enter" || ev.key === " "){ ev.preventDefault(); pick(); } });
    svg.appendChild(grp); nodeEls[n.id] = grp;
  });
  holder.appendChild(svg);
  return function filter(q){
    q = q.trim().toLowerCase(); var hit = {};
    g.nodes.forEach(function(n){
      var ok = !q || [n.label, n.kind, n.level, n.group, n.note, n.state, n.boundary].join(" ").toLowerCase().indexOf(q) >= 0;
      hit[n.id] = ok; nodeEls[n.id].classList.toggle("dim", !ok);
    });
    edgeEls.forEach(function(pe){ pe[0].classList.toggle("dim", !(hit[pe[1].from] && hit[pe[1].to])); });
  };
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
  var d = el("div", {"class":"legend"}), fams = {};
  g.nodes.forEach(function(n){ fams[FAMILY[n.kind] || "other"] = 1; });
  Object.keys(fams).forEach(function(f){ var s = el("span"), w = el("i", {"class":"sw"}); w.style.background = "var(--" + f + ")"; s.appendChild(w); s.appendChild(document.createTextNode(T(FAMILY_NAME[f]))); d.appendChild(s); });
  [["observed","2.2px solid"],["declared","1px solid"],["planned","1px dashed"],["unknown","1px dotted"]].forEach(function(l){
    var s = el("span"), w = el("i", {"class":"sw"}); w.style.border = l[1] + " #5b6570"; w.style.background = "none"; s.appendChild(w); s.appendChild(document.createTextNode(T(l[0]))); d.appendChild(s);
  });
  return d;
}

function mapView(sec, v){
  var all = viewGraph(v, false);
  if (!all.nodes.length){ sec.appendChild(el("div", {"class":"empty"}, T(EMPTY[v] || "Nothing in the model for this view."))); return; }
  var hasGroups = all.nodes.some(function(n){ return n.group; });
  var folded = hasGroups && all.nodes.length > 40;
  var tools = el("div", {"class":"tools"}), q = el("input", {type:"search", placeholder:T("Filter by name, kind, level"), "aria-label":T("Filter")});
  tools.appendChild(q);
  var tg = null;
  if (hasGroups){ tg = el("button", {type:"button"}); tools.appendChild(tg); }
  tools.appendChild(el("span", {"class":"sub"}, all.nodes.length + " " + T("items") + ", " + all.edges.length + " " + T("links")));
  sec.appendChild(tools);
  var wrap = el("div", {"class":"wrap"}), holder = el("div", {"class":"map"}), side = el("div", {"class":"side", "aria-live":"polite"});
  wrap.appendChild(holder); wrap.appendChild(side); sec.appendChild(wrap);
  var lg = el("div"); sec.appendChild(lg);
  var filter;
  function render(){
    holder.textContent = ""; lg.textContent = ""; side.textContent = T("Select an item to see its source, level and date.");
    var g = viewGraph(v, folded);
    filter = drawMap(holder, side, g); lg.appendChild(legend(g)); filter(q.value);
    if (tg) tg.textContent = T(folded ? "Expand groups" : "Fold groups");
  }
  if (tg) tg.addEventListener("click", function(){ folded = !folded; render(); });
  q.addEventListener("input", function(){ filter(q.value); });
  render();
  sec.appendChild(el("h2", null, T("Items")));
  var cols = [["Item","label"],["Kind","kind"],["Group","group"],["Level","level"],["State","state"]];
  if (all.nodes.some(function(n){ return n.boundary; })) cols.push(["Boundary","boundary"]);
  if (all.nodes.some(function(n){ return n.personal_data === true; })) cols.push(["Personal data", function(n){ return n.personal_data === true ? "yes" : ""; }]);
  cols.push(["Verified","verified"]);
  if (!M.external) cols.push(["Source","source","src"]);
  cols.push(["Note","note"]);
  sec.appendChild(table(cols, all.nodes));
  if (all.edges.length){
    sec.appendChild(el("h2", null, T("Links")));
    var ec = [["From", function(e){ return name(e.from); }],["", "kind"],["To", function(e){ return name(e.to); }],["What","label"],["Level","level"],["Verified","verified"]];
    if (!M.external) ec.push(["Source","source","src"]);
    sec.appendChild(table(ec, all.edges));
  }
}

function unitsTable(){
  var cols = [["Unit","label"],["State","state"],["From","start"],["To", function(u){ return u.end || (u.due ? T("due") + " " + u.due : ""); }],
    ["Progress", function(u){ return u.total ? bar(u.done||0, u.total) : ""; }],["", function(u){ return u.total ? (u.done||0) + " / " + u.total : ""; }, "nw"]];
  if (!M.external){ cols.push(["Range","range","src nw"]); cols.push(["Document","doc","src"]); }
  return table(cols, M.units || []);
}

function overview(sec){
  var lv = count(NODES, "level"), sig = (M.signals||[]).filter(function(s){ return /open/i.test(s.state || ""); });
  var dates = NODES.map(function(n){ return n.verified; }).filter(Boolean).sort();
  var cards = el("div", {"class":"cards"});
  function card(n, l){ var c = el("div", {"class":"card"}); c.appendChild(el("div", {"class":"n"}, n)); c.appendChild(el("div", {"class":"l"}, T(l))); cards.appendChild(c); }
  card(NODES.length, "items in the model"); card(EDGES.length, "links");
  card(lv.observed||0, "observed running"); card(lv.declared||0, "declared in the repository");
  card(lv.planned||0, "planned"); card(lv.unknown||0, "unknown");
  if (!M.external) card(sig.length, "open alerts");
  card((M.drift||[]).length, "drift rows"); card(dates[0] || "-", "oldest verification");
  sec.appendChild(cards);
  if ((M.sources_not_read||[]).length){
    sec.appendChild(el("h2", null, T("Not read in this run")));
    sec.appendChild(table([["Resource","resource"],["Why","why"],["Would need","would_need"]], M.sources_not_read));
  }
  if ((M.units||[]).length){ sec.appendChild(el("h2", null, T("Units of work"))); sec.appendChild(unitsTable()); }
  if (FACTS.length){
    sec.appendChild(el("h2", null, T("Figures")));
    var cols = [["Figure","label"],["Value","value"],["Date","date"],["", function(f){ return f.heuristic ? T("estimate") : ""; }]];
    if (!M.external) cols.push(["Command","command","src"]);
    sec.appendChild(table(cols, FACTS));
  }
  if ((M.sources_read||[]).length){
    sec.appendChild(el("h2", null, T("Read in this run")));
    sec.appendChild(table([["Resource","resource"],["Reached by","reached_by"],["Date","date"]], M.sources_read));
  }
}

function alerts(sec){
  var s = M.signals || [];
  if (!s.length){ sec.appendChild(el("div", {"class":"empty"}, T("No alerts in the model. Either no source was read (see the overview) or nothing is open."))); return; }
  var c = count(s, "severity"), strip = el("div", {"class":"strip"});
  Object.keys(c).forEach(function(k){ var ch = el("span", {"class":"chip"}); ch.appendChild(el("b", null, c[k])); ch.appendChild(document.createTextNode(" " + k)); strip.appendChild(ch); });
  sec.appendChild(strip);
  sec.appendChild(table([["Severity","severity"],["Kind","kind"],["Target","target"],["Read from","source"],["First seen","first_seen"],["Last seen","last_seen"],["State","state"],
    ["Confirmed at source", function(x){ return x.confirmed_at_source === true ? T("yes") : T("no"); }],["Reference","id","src"],["Link", function(x){ return link(x.link); }]], s));
}

function drift(sec){
  var d = M.drift || [];
  if (!d.length){ sec.appendChild(el("div", {"class":"empty"}, T("No drift rows. Either nothing was compared (no design, no platform, no plan reached) or the sides agree."))); return; }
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
var lv = count(NODES, "level");
document.getElementById("subtitle").textContent = T("Model of") + " " + (M.generated || "?") + " · " + T("dated snapshot") + (M.external ? " · " + T("external copy: alerts, network, domains and sources left out") : "");
var strip = document.getElementById("strip");
["observed","declared","planned","unknown"].forEach(function(k){ var c = el("span", {"class":"chip"}); c.appendChild(el("b", null, lv[k]||0)); c.appendChild(document.createTextNode(" " + T(k))); strip.appendChild(c); });
if ((M.sources_not_read||[]).length){ strip.appendChild(el("span", {"class":"chip"}, T("not read") + ": " + M.sources_not_read.map(function(s){ return s.resource; }).join(", "))); }
document.getElementById("foot").textContent = T("Built from the system model. Observed: read from the running platform. Declared: in the repository. Planned: from the design or the plan. An item is only as current as its verification date.");

var tabs = document.getElementById("tabs"), main = document.getElementById("main"), built = {};
function build(v){
  if (built[v]) return; built[v] = 1;
  var sec = main.querySelector('[data-v="' + v + '"]');
  if (v === "overview") overview(sec); else if (v === "alerts") alerts(sec); else if (v === "drift") drift(sec);
  else { mapView(sec, v); if (v === "delivery" && (M.units||[]).length){ sec.appendChild(el("h2", null, T("Units of work"))); sec.appendChild(unitsTable()); } }
}
function show(v){
  Array.prototype.forEach.call(tabs.children, function(b){ b.setAttribute("aria-selected", b.dataset.v === v ? "true" : "false"); });
  Array.prototype.forEach.call(main.children, function(s){ s.style.display = s.dataset.v === v ? "" : "none"; });
  build(v);
}
VIEWS.forEach(function(v){
  var n = v[0] === "alerts" ? (M.signals||[]).length : v[0] === "drift" ? (M.drift||[]).length : v[0] === "overview" ? "" : viewGraph(v[0], false).nodes.length;
  var b = el("button", {type:"button", role:"tab", "data-v":v[0]}, T(v[1]) + (n === "" ? "" : " (" + n + ")"));
  b.addEventListener("click", function(){ show(v[0]); }); tabs.appendChild(b);
  var s = el("section", {"data-v":v[0], role:"tabpanel"}); s.style.display = "none";
  s.appendChild(el("h2", {"class":"vt"}, T(v[1]))); main.appendChild(s);
});
show("overview");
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
        sys.exit(f"{what} not found: {path}")
    except json.JSONDecodeError as e:
        sys.exit(f"{what} is not valid JSON: {path} ({e})")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", help="the system model, a JSON file")
    ap.add_argument("out", nargs="?", help="the page to write")
    ap.add_argument("--check", action="store_true", help="validate only")
    ap.add_argument("--external", action="store_true", help="build the copy that may leave the company")
    ap.add_argument("--facts", help="the figures file (default: facts.json beside the model)")
    a = ap.parse_args()

    src = Path(a.model)
    model = load(src, "model")
    problems = validate(model)
    if problems:
        print(f"{len(problems)} problem(s) in {src}, nothing built:")
        for p in problems:
            print("  " + p)
        sys.exit(1)

    facts_path = Path(a.facts) if a.facts else src.with_name("facts.json")
    facts = []
    if facts_path.exists():
        raw = load(facts_path, "figures file")
        facts = raw.get("facts", []) if isinstance(raw, dict) else raw
        if not isinstance(facts, list) or any(not isinstance(f, dict) for f in facts):
            sys.exit(f"figures file has no list of facts: {facts_path}")
        if any(secret_in(str(f.get("value", ""))) for f in facts):
            sys.exit(f"a figure in {facts_path} looks like a secret value, nothing built")
    elif a.facts:
        sys.exit(f"figures file not found: {facts_path}")

    if a.external:
        model, facts = external(model, facts)
    lv = {}
    for n in model["nodes"]:
        lv[n["level"]] = lv.get(n["level"], 0) + 1
    summary = (f"{len(model['nodes'])} nodes, {len(model.get('edges', []))} edges, "
               + ", ".join(f"{k} {lv.get(k, 0)}" for k in ("observed", "declared", "planned", "unknown"))
               + f", signals {len(model.get('signals', []))}, drift {len(model.get('drift', []))}, figures {len(facts)}")
    if a.check:
        print(f"ok   {src}: {summary}")
        return
    if not a.out:
        sys.exit("give the output path, or --check")
    title = f"{model.get('product') or 'System'}: system view"
    parts = {"TITLE": re.sub(r"[<>&]", "", title), "MODEL": embed(model),
             "CFG": embed({"defaultViews": DEFAULT_VIEWS, "facts": facts})}
    html = re.sub(r"__(TITLE|MODEL|CFG)__", lambda k: parts[k.group(1)], PAGE)   # one pass: model text is never re-scanned
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)
    print(f"ok   {out}: {summary}{', external copy' if a.external else ''}, {len(html) // 1024} KB")


if __name__ == "__main__":
    main()
