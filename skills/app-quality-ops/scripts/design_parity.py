"""Design parity: the design file and the route it describes, rendered at the same size and put side by side in
one image, for a model with vision to list the differences of structure, hierarchy, texts and states.
A pixel difference between design and app is not the method: the data and the fonts differ by nature, so the
comparison is of content. Read only: the design file opens from disk with the network closed.
  shots   one image per pair and viewport, and parity.json with the four questions of every pair still open
  check   every pair has its four answers ("same", or the list of differences): the pass is complete
The pairs come from a project file named in the config: JSON ([{"design": "<file>", "route": "<route>"}]), or
any text file read with a regular expression (by default the rows of a Markdown table with the design file in one
cell and the route in the next). A design is an HTML file or an image; its path is relative to the map file.
Config, block "design": map (the project file), map_regex (group 1 the design file, group 2 the route), out
("design-parity"), max_height (6000 px of each side), role (the role that opens the routes; the first by default).
  KIT_CONFIG=kit.config.json python3 design_parity.py shots | check"""
import asyncio, base64, json, os, re, sys
from playwright.async_api import async_playwright
from _common import C, launch, settled, go, Egress
from _visual import VIEWPORTS, ROLES, Tally, open_view, record

D = C.get("design") or {}
OUT = D.get("out", "design-parity"); ASK = ("structure", "hierarchy", "texts", "states")
ROW = r"\|\s*`?([^|`\s]+\.(?:html?|png|jpe?g|webp|svg))`?\s*\|\s*`?(/[^|`\s]*|#[^|`\s]+)`?\s*\|"

def pairs():
    text = open(D["map"], encoding="utf-8").read(); here = os.path.dirname(os.path.abspath(D["map"]))
    rows = [(r["design"], r["route"]) for r in json.loads(text)] if D["map"].endswith(".json") else re.findall(D.get("map_regex", ROW), text)
    return [(os.path.normpath(os.path.join(here, d)), d, r) for d, r in rows]

def slug(text): return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "root"

async def shots():
    t = Tally("design parity"); eg = Egress(nav_only=True); todo = []
    if not D.get("map") or not os.path.isfile(D["map"]): t.fail("not checked: the config names no design.map, or the file is not there"); return t.done()
    os.makedirs(OUT, exist_ok=True); role = D.get("role") or next(iter(ROLES)); cap = int(D.get("max_height", 6000))
    async with async_playwright() as p:
        b = await launch(p)
        for vname, vp in VIEWPORTS.items():
            opened = await open_view(b, eg, vp, role)
            if not opened: t.fail(f"role {role}: no session: no pair rendered"); break
            cx, pg = opened
            # the design is a static canvas: same width and height, never the phone emulation (a canvas has no viewport tag)
            off = await b.new_context(viewport={"width": vp["width"], "height": vp["height"]}); await off.route(re.compile(r"^(?!file:|data:|blob:|about:)"), lambda r: r.abort())   # the design opens from disk only
            dp = await off.new_page()
            for path, shown, route in pairs():
                label = f"{vname} {shown} and {route}"
                if not os.path.isfile(path): t.fail(f"{label}: the design file is not there"); continue
                if re.search(r"\.html?$", path): await dp.goto("file://" + path)
                else: await dp.set_content(f'<body style="margin:0"><img style="width:100%;display:block" src="data:image/{"svg+xml" if path.endswith(".svg") else "png"};base64,{base64.b64encode(open(path, "rb").read()).decode()}">')
                await dp.wait_for_load_state("load")
                await go(pg, route); ok = await settled(pg, C, where=label); record(t.name, role=role, route=route, fixture="", viewport=vname, theme="", lang="", settled=ok)
                if not ok: t.bad += 1; continue
                t.views += 1; sides = []
                for page in (dp, pg):
                    h = min(cap, await page.evaluate("() => document.documentElement.scrollHeight"))
                    sides.append(base64.b64encode(await page.screenshot(full_page=True, clip={"x": 0, "y": 0, "width": vp["width"], "height": h}, animations="disabled")).decode())
                sheet = await off.new_page(); await sheet.set_viewport_size({"width": vp["width"] * 2 + 48, "height": 600})
                await sheet.set_content('<body style="margin:16px;font:14px sans-serif;display:flex;gap:16px;align-items:flex-start">' + "".join(
                    f'<figure style="margin:0"><figcaption style="padding:0 0 8px">{cap_}</figcaption><img width="{vp["width"]}" style="display:block;outline:1px solid #999" src="data:image/png;base64,{img}"></figure>'
                    for cap_, img in ((f"design: {shown}", sides[0]), (f"app: {route} · {vname} {vp['width']} px", sides[1]))))
                await sheet.wait_for_function("() => [...document.images].every(i => i.complete)")
                name = f"{slug(route)}-{vname}.png"; await sheet.screenshot(path=os.path.join(OUT, name), full_page=True); await sheet.close()
                todo.append({"design": shown, "route": route, "viewport": vname, "image": name, **{k: None for k in ASK}}); t.ok(f"{label}: side by side in {os.path.join(OUT, name)}")
            await off.close(); await cx.close()
        await b.close()
    json.dump({"questions": ASK, "pairs": todo}, open(os.path.join(OUT, "parity.json"), "w"), indent=1)
    print(f"parity.json: {len(todo)} pairs, each with {len(ASK)} open questions (\"same\", or the list of differences)")
    eg.report(); return t.done()

def check():
    path = os.path.join(OUT, "parity.json")
    if not os.path.isfile(path): print(f"FAIL no {path}: run shots first"); return False
    rows = json.load(open(path))["pairs"]; open_ = [(r, k) for r in rows for k in ASK if r.get(k) in (None, "", [])]
    for r, k in open_: print(f"FAIL {r['viewport']} {r['design']} and {r['route']}: {k} not answered")
    diff = sum(r.get(k) != "same" for r in rows for k in ASK) - len(open_)
    print(f"design parity: pairs {len(rows)} · answers {len(rows) * len(ASK) - len(open_)} of {len(rows) * len(ASK)} · with differences {diff}")
    return bool(rows) and not open_

if sys.argv[1:] not in (["shots"], ["check"]): sys.exit(__doc__)
sys.exit(0 if (asyncio.run(shots()) if sys.argv[1] == "shots" else check()) else 1)
