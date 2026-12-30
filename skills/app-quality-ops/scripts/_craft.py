"""Shared helpers of the craft checks of app-quality-ops (danger_actions.py, forms_check.py, overlay_focus.py,
motion_check.py, table_numbers.py). Not shared with pentest-ops. Each check works on the items its config block
lists (an action, a form, an overlay, a table), each with the route where it shows and, optionally, the state
fixture (a name from fixtures.<route>), the role (the first role when absent) and the viewports it exists on.
Every view opened is written to the run ledger like the visual checks do. KIT_ROUTES limits the routes.
Clicks and keys are real ones, sent by the browser as a user's: nothing here calls the page's code to open, close
or submit anything."""
import os
from _common import C, settled, go, until, host_verdict
from _visual import LIB, VIEWPORTS, ROLES, FIXTURES, ONLY, open_view, record

def role_of(x): return x.get("role") or next(iter(ROLES))

def fixture_of(x):
    """The fixture an item names; None when it names none; {"missing": True} when fixtures.<route> has no such name."""
    if not x.get("fixture"): return None
    return next((f for f in FIXTURES.get(x["route"], []) if f.get("name") == x["fixture"]), {"name": x["fixture"], "missing": True})

def writes_allowed():
    """True when every target of the config is this machine or named by KIT_ALLOW_HOST and none is a production host:
    the same verdict guard() gives, without stopping the run. A fixture's setup_js and teardown_js may write, so the
    checks that only read ask this before running them."""
    allow = os.environ.get("KIT_ALLOW_HOST", ""); prod = C.get("production_hosts", [])
    if not isinstance(prod, list): return False
    return all(host_verdict(C[k], allow, prod)[0] != "refuse" for k in ("app_url", "api_url") if k in C)

async def each_item(b, eg, t, items, kind, viewports=None):
    """viewport x role x item. Yields {pg, x, label, viewport, role} with the role's page open; the caller loads the
    item with fresh(), as often as it needs a page in its first state. Items declared and none reached is a FAIL
    "not checked", never a pass on zero views."""
    seen = set()
    for vname, vp in (viewports or VIEWPORTS).items():
        for role in sorted({role_of(x) for x in items}):
            mine = [x for x in items if role_of(x) == role and (not ONLY or x["route"] in ONLY) and (not x.get("viewports") or vname in x["viewports"])]
            if not mine: continue
            if role not in ROLES: t.fail(f"role {role}: not checked: the config has no such role, and {len(mine)} {kind} name it"); continue
            try: opened = await open_view(b, eg, vp, role)
            except Exception as e: t.fail(f"{vname} {role}: not checked: the application did not open at {C['app_url']}: {str(e).splitlines()[0][:120]}"); continue
            if not opened: t.fail(f"role {role}: no session ({ROLES[role]['storage_state']} not found): its {kind} are not checked"); continue
            cx, pg = opened
            for x in mine:
                fx = fixture_of(x); label = " ".join(s for s in (vname, role, x["route"], f"[{fx['name']}]" if fx else "") if s)
                if fx and fx.get("missing"): t.fail(f"{label}: not checked: fixtures has no fixture named {fx['name']!r} for {x['route']}"); continue
                seen.add(id(x))
                yield {"pg": pg, "x": x, "label": label, "viewport": vname, "role": role, "fixture": fx}
                if fx and fx.get("teardown_js") and not pg.is_closed() and writes_allowed(): await pg.evaluate(fx["teardown_js"])
            await cx.close()
    missed = [x for x in items if id(x) not in seen]
    if missed:
        t.fail(f"not checked: {len(missed)} of {len(items)} {kind} were never opened (a viewport the config does not have, "
               f"a route left out by KIT_ROUTES, a role with no session): {', '.join(sorted({str(x.get('route')) for x in missed}))[:200]}")

async def fresh(v, t):
    """Load the item's view anew, in its fixture (setup_js runs before every load, so a fixture can put back what an
    earlier step destroyed). True when it settled; a view that does not is a FAIL, as everywhere in the kit."""
    pg, x, fx = v["pg"], v["x"], v["fixture"]; target = (fx or {}).get("route", x["route"])
    try:
        if fx and fx.get("setup_js"):
            if not writes_allowed():
                print(f"FAIL {v['label']}: not checked: the fixture's setup_js may write, and a target is a production host or "
                      "is not this machine: nothing was run"); t.bad += 1; return False
            await pg.evaluate(fx["setup_js"])
        await go(pg, target)
        if target.startswith("#"): await pg.reload()   # a hash route only changes the hash: the first state needs a load
        ok = await settled(pg, C, where=v["label"])
    except Exception as e:
        ok = False; print(f"FAIL {v['label']}: did not open: {str(e).splitlines()[0][:160]}")
    record(t.name, role=v["role"], route=x["route"], fixture=fx["name"] if fx else "", viewport=v["viewport"], theme="", lang="", settled=ok)
    if ok: t.views += 1
    else: t.bad += 1
    return ok

def find(scope, spec):
    """A locator for the first visible control. spec is a CSS selector, or {"name": "<accessible name>"} with an
    optional "role" (a button, a link or a menu item when absent)."""
    if isinstance(spec, str): return scope.locator(spec).locator("visible=true").first
    roles = [spec["role"]] if spec.get("role") else ["button", "link", "menuitem"]
    loc = scope.get_by_role(roles[0], name=spec["name"], exact=True)
    for r in roles[1:]: loc = loc.or_(scope.get_by_role(r, name=spec["name"], exact=True))
    return loc.locator("visible=true").first

def told(spec):
    return spec if isinstance(spec, str) else f"the control named {spec['name']!r}"

async def shown(loc, ms):
    """Wait, with a deadline, for a locator to be visible. True when it is."""
    async def there(): return await loc.count() > 0
    return await until(there, ms)

async def click(loc, ms=3000):
    """One real click. An error string when the control cannot be clicked (covered, disabled, gone), else ""."""
    try: await loc.click(timeout=ms); return ""
    except Exception as e: return str(e).splitlines()[0][:120]

# In the page: what holds the focus, in words; and whether it is inside the element the function is called on.
FOCUS = "(root) => {" + LIB + r"""
  const a = document.activeElement, none = !a || a === document.body || a === document.documentElement;
  return { none, inside: !none && !!root && (root === a || root.contains(a)), what: none ? 'nothing (the page body)' : `${name(a)} ${say(a)}` }; }"""
# The visible name of a control: its text; when it shows none, the name it gives to assistive technology.
LABEL = "(e) => (e.innerText || e.value || e.getAttribute('aria-label') || e.title || '').trim().replace(/\\s+/g, ' ')"
