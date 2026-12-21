"""Routes: the real ones against the documented map and the kit's config, and what a run really covered, per role.
Standard library only: no browser. Three parts, each printed and each able to fail the run.
  map       the real routes, listed from the framework's files with a rule from the config, compared with the
            documented map and with the routes of the config: missing from the map, stale in the map, untested
  coverage  the fixed line "routes per role: covered N of M", from the run ledger the visual checks write
            (or that the project's own e2e writes: one JSON object per line, {"role": "...", "route": "..."}),
            with the uncovered routes listed; a declared role with nothing covered is a missing role
  history   with --record, one dated line is appended to route_map.history and the previous one is compared
Config: routes and roles.<name>.routes (what must be covered), fixtures, and the block "route_map", all optional:
glob (files of the real routes, e.g. "src/app/**/page.tsx"; one or a list), base (the folder that is the root of
the routes, "src/app"), strip (regular expression removed from the end of the path, "/?(page|index)\\.[A-Za-z]+$"),
drop_segment (segments that are not part of the address, "^\\(.*\\)$|^@"), param (a segment that is a parameter,
"^\\[.*\\]$|^:|^\\{.*\\}$"), regex (instead of the path rule: read each file and take group 1 of every match, for a
router declared in code), ignore (regular expressions of routes left out), documented (the file of the documented
map), documented_regex ("`(/[^`\\s]*)`": every address in backticks), roles_expected (roles the project has; one
that the config lacks is a missing role), history (a file).
  KIT_CONFIG=kit.config.json python3 route_coverage.py [ledger.jsonl ...] [--record] [--date YYYY-MM-DD]"""
import datetime, glob, json, os, re, sys

C = json.load(open(os.environ.get("KIT_CONFIG", "kit.config.json")))
M = C.get("route_map") or {}
PARAM = re.compile(M.get("param", r"^\[.*\]$|^:|^\{.*\}$"))

def shape(route):
    """A route with its parameters written the same way, so that /p/[id], /p/:id and /p/{id} are one route."""
    path = route.split("?")[0].split("#")[0]
    return "/" + "/".join("*" if PARAM.search(s) else s for s in path.strip("/").split("/") if s)

def fits(route, pattern):
    return re.fullmatch("/".join("[^/]+" if s == "*" else re.escape(s) for s in pattern.split("/")), shape(route) if "*" not in route else route) is not None

def real_routes():
    if not M.get("glob"): return None
    files = sorted({f for g in ([M["glob"]] if isinstance(M["glob"], str) else M["glob"]) for f in glob.glob(g, recursive=True)}); out = set()
    for f in files:
        if M.get("regex"): out |= {shape(m if isinstance(m, str) else m[0]) for m in re.findall(M["regex"], open(f, encoding="utf-8", errors="replace").read())}; continue
        rel = os.path.relpath(f, M.get("base", ".")).replace(os.sep, "/"); rel = re.sub(M.get("strip", r"/?(page|index)\.[A-Za-z]+$"), "", rel)
        out.add(shape("/".join(s for s in rel.split("/") if s and not re.search(M.get("drop_segment", r"^\(.*\)$|^@"), s))))
    return {r for r in out if not any(re.search(x, r) for x in M.get("ignore", []))}

def main():
    args = sys.argv[1:]; record = "--record" in args; bad = 0
    date = args[args.index("--date") + 1] if "--date" in args else datetime.date.today().isoformat()
    ledgers = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--date")] or [os.environ.get("KIT_LEDGER", "kit-ledger.jsonl")]
    roles = {r: spec.get("routes", C.get("routes", [])) for r, spec in (C.get("roles") or {"visitor": {}}).items()}
    tested = {r for rs in roles.values() for r in rs}

    real = real_routes()
    if real is None: print("note: map not checked: no route_map.glob in the config")
    else:
        doc = None
        if M.get("documented"):
            doc = {shape(r) for r in re.findall(M.get("documented_regex", r"`(/[^`\s]*)`"), open(M["documented"], encoding="utf-8").read())}
            for r in sorted(real - doc): bad += 1; print(f"FAIL missing from the documented map: {r}")
            for r in sorted(doc - real): bad += 1; print(f"FAIL stale in the documented map (no such route in the files): {r}")
        else: print("note: documented map not compared: no route_map.documented in the config")
        untested = sorted(r for r in real if not any(fits(x, r) for x in tested)); stray = sorted(x for x in tested if not x.startswith("#") and not any(fits(x, r) for r in real))
        for r in untested: bad += 1; print(f"FAIL untested: {r} is a real route and no route of the config opens it")
        for x in stray: bad += 1; print(f"FAIL the config tests {x}, which is not a real route")
        print(f"route map: real {len(real)}" + (f" · documented {len(doc)} · missing {len(real - doc)} · stale {len(doc - real)}" if doc is not None else "") + f" · untested {len(untested)}")

    seen = set(); fx_seen = set()
    for path in ledgers:
        if not os.path.isfile(path): print(f"note: no ledger at {path}"); continue
        for line in open(path):
            if line.strip():
                row = json.loads(line)
                if row.get("settled", True): seen.add((row.get("role", ""), row.get("route", ""))); fx_seen.add((row.get("role", ""), row.get("route", ""), row.get("fixture", "")))
    total = sum(len(rs) for rs in roles.values()); covered = sum((r, x) in seen for r, rs in roles.items() for x in rs)
    print(f"routes per role: covered {covered} of {total}")
    for r, rs in roles.items():
        n = sum((r, x) in seen for x in rs); print(f"  {r}: {n} of {len(rs)}" + (" (missing role: nothing covered)" if rs and not n else ""))
        for x in rs:
            if (r, x) not in seen: bad += 1; print(f"  uncovered: {r} {x}")
    for r in M.get("roles_expected", []):
        if r not in roles: bad += 1; print(f"  missing role: {r} is a role of the project and the config has no session for it")
    fixtures = [(r, x, f["name"]) for r, rs in roles.items() for x in rs for f in (C.get("fixtures") or {}).get(x, [])]
    if fixtures:
        print(f"state fixtures: covered {sum(f in fx_seen for f in fixtures)} of {len(fixtures)}")
        for f in fixtures:
            if f not in fx_seen: bad += 1; print(f"  uncovered: {f[0]} {f[1]} [{f[2]}]")

    if record and M.get("history"):
        old = [json.loads(l) for l in open(M["history"])] if os.path.isfile(M["history"]) else []
        if old: print(f"history: {old[-1]['date']} covered {old[-1]['covered']} of {old[-1]['total']} · {date} covered {covered} of {total} ({covered - old[-1]['covered']:+d} covered, {total - old[-1]['total']:+d} routes)")
        with open(M["history"], "a") as f: f.write(json.dumps({"date": date, "covered": covered, "total": total, "per_role": {r: [sum((r, x) in seen for x in rs), len(rs)] for r, rs in roles.items()}}) + "\n")
    elif record: print("note: history not written: no route_map.history in the config")
    return bad == 0

sys.exit(0 if main() else 1)
