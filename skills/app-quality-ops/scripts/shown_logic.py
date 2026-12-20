"""What the interface shows against what the state of the object allows, and counters against the data.
  actions   for each declared view, the visible actions are read (their data-action, else their label) and compared
            with the table "object state to allowed actions": an action shown on a state that does not allow it is a
            FAIL; a required action that is absent is a FAIL; an allowed action that is absent is a "look" line
  counters  the number a view shows against the count in the seed, or against the rows on the page
  pinned    with aria_dir, the accessibility tree of each view (Playwright's aria snapshot: roles and names, so
            which buttons exist) is compared with the pinned file; a first run writes it
Read only. Runs on every viewport, because a phone layout may hide or add an action.
Config, block "shown_logic": states ({"<state>": ["action", ...]} or {"<state>": {"allowed": [...], "required": [...]}}),
views (each {"route", "state", "scope"} for one object, or {"route", "each", "state_attr"} for a list whose items
carry their state in an attribute; optional "role"), action_selector ("button, [role=button], a[data-action]"),
action_attr ("data-action"), actions (action names outside the table that still count as actions), counters (each
{"route", "selector", and "expected", or "count_of" (a selector counted on the page), or "seed": {"file", "path",
"where"}}), aria_dir.
  KIT_CONFIG=kit.config.json python3 shown_logic.py"""
import asyncio, json, os, re, sys
from playwright.async_api import async_playwright
from _common import C, launch, settled, go, Egress
from _visual import LIB, VIEWPORTS, ROLES, Tally, open_view, record

S = C.get("shown_logic") or {}
TABLE = {k: (v if isinstance(v, dict) else {"allowed": v}) for k, v in (S.get("states") or {}).items()}
KNOWN = {a for v in TABLE.values() for a in v.get("allowed", []) + v.get("required", [])} | set(S.get("actions", []))

SHOWN = "([v, sel, attr]) => {" + LIB + r"""
  const acts = root => [...root.querySelectorAll(sel)].filter(vis).map(e => (e.getAttribute(attr) || e.getAttribute('aria-label') || e.innerText || '').trim());
  if (v.each) return [...document.querySelectorAll(v.each)].filter(vis).map(e => ({ state: e.getAttribute(v.state_attr || 'data-state'), what: name(e) + ' ' + say(e), acts: acts(e) }));
  const root = document.querySelector(v.scope || 'body'); return root ? [{ state: v.state, what: name(root), acts: acts(root) }] : []; }"""
NUMBER = """(sel) => { const e = document.querySelector(sel); return e ? (e.innerText || e.value || '') : null; }"""

def seed_count(spec):
    rows = json.load(open(spec["file"]))
    for key in [k for k in spec.get("path", "").split(".") if k]: rows = rows[key]
    return sum(all(r.get(k) == v for k, v in (spec.get("where") or {}).items()) for r in rows)

def slug(text): return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "root"

async def main():
    t = Tally("shown logic"); eg = Egress(nav_only=True); views, counters = S.get("views") or [], S.get("counters") or []
    if not views and not counters: t.fail("not checked: the config declares no shown_logic.views and no shown_logic.counters"); return t.done()
    sel, attr = S.get("action_selector", "button, [role=button], a[data-action]"), S.get("action_attr", "data-action")
    async with async_playwright() as p:
        b = await launch(p)
        for vname, vp in VIEWPORTS.items():
            for role in sorted({x.get("role") or next(iter(ROLES)) for x in views + counters}):
                opened = await open_view(b, eg, vp, role)
                if not opened: t.fail(f"role {role}: no session: its views are not checked"); continue
                cx, pg = opened
                for x in [x for x in views + counters if (x.get("role") or next(iter(ROLES))) == role]:
                    label = f"{vname} {role} {x['route']}"; await go(pg, x["route"]); ok = await settled(pg, C, where=label)
                    record(t.name, role=role, route=x["route"], fixture="", viewport=vname, theme="", lang="", settled=ok)
                    if not ok: t.bad += 1; continue
                    t.views += 1
                    if "selector" in x:   # a counter
                        text = await pg.evaluate(NUMBER, x["selector"]); m = re.search(r"\d[\d.,' ]*", text or "")
                        want = x["expected"] if "expected" in x else seed_count(x["seed"]) if "seed" in x else await pg.locator(x["count_of"]).count()
                        src = "expected" if "expected" in x else f"the seed ({x['seed']['file']})" if "seed" in x else f"the {x['count_of']} on the page"
                        got = int(re.sub(r"\D", "", m.group())) if m else None
                        if got is None: t.fail(f"{label}: counter {x['selector']} shows no number")
                        elif got != want: t.fail(f"{label}: counter {x['selector']} shows {got}, {src} says {want}")
                        else: t.ok(f"{label}: counter {x['selector']} shows {want}, as {src}")
                        continue
                    items = await pg.evaluate(SHOWN, [x, sel, attr])
                    if not items: t.fail(f"{label}: not checked: nothing matches {x.get('each') or x.get('scope')}")
                    for it in items:
                        rule = TABLE.get(it["state"])
                        if rule is None: t.fail(f"{label}: {it['what']} is in state {it['state']!r}, which the table does not list"); continue
                        shown = [a for a in it["acts"] if a in KNOWN]; extra = [a for a in shown if a not in rule.get("allowed", []) + rule.get("required", [])]
                        gone = [a for a in rule.get("required", []) if a not in shown]; quiet = [a for a in rule.get("allowed", []) if a not in shown]
                        for a in extra: t.fail(f"{label}: action {a!r} is shown on {it['what']} in state {it['state']!r}, which does not allow it")
                        for a in gone: t.fail(f"{label}: required action {a!r} is missing on {it['what']} in state {it['state']!r}")
                        for a in quiet: t.look(f"{label}: allowed action {a!r} is not shown on {it['what']} in state {it['state']!r}")
                        if not extra and not gone: t.ok(f"{label}: {it['what']} in state {it['state']!r} shows {shown or 'no action'}, all allowed")
                    if S.get("aria_dir") and hasattr(pg.locator("body"), "aria_snapshot"):
                        os.makedirs(S["aria_dir"], exist_ok=True); path = os.path.join(S["aria_dir"], slug(f"{vname}-{role}-{x['route']}-{x.get('scope') or x.get('each') or ''}") + ".aria.yml")
                        now = "\n---\n".join([await loc.aria_snapshot() for loc in await pg.locator(x.get("each") or x.get("scope") or "body").all()]) + "\n"
                        if not os.path.exists(path): open(path, "w").write(now); print(f"note: {label}: accessibility tree pinned in {path}")
                        elif open(path).read() != now:
                            old = open(path).read().splitlines(); new = now.splitlines(); at = next((i for i, (o, n) in enumerate(zip(old, new)) if o != n), min(len(old), len(new)))
                            t.fail(f"{label}: the accessibility tree differs from the pinned {path} at line {at + 1}: pinned {old[at].strip() if at < len(old) else '(end)'!r}, now {new[at].strip() if at < len(new) else '(end)'!r}")
                        else: t.ok(f"{label}: the accessibility tree matches the pinned {path}")
                await cx.close()
        await b.close()
    eg.report(); return t.done()

sys.exit(0 if asyncio.run(main()) else 1)
