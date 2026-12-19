"""Accessibility sweep with axe-core (WCAG 2.2 AA) on every route, desktop and phone.
Read only: it does not call the target guard of _common.py and may run against a real address, by design.
It only loads pages, so it still blocks top-level navigation away from its target (Egress with nav_only).
Needs axe: npm i axe-core@<version> (or set AXE_JS to axe.min.js). The version is chosen once per project,
written down, checked against the tool's own advisories, and the same one is used on every run.
  KIT_CONFIG=kit.config.json python3 a11y_axe.py"""
import asyncio, os, sys, collections
from playwright.async_api import async_playwright
from _common import C, DESKTOP, PHONE, launch, open_app, settled, Egress

AXE = open(os.environ.get("AXE_JS", "node_modules/axe-core/axe.min.js")).read()
RUN = '''async () => (await axe.run(document, { runOnly: { type: "tag", values: ["wcag2a","wcag2aa","wcag21aa","wcag22aa"] }, resultTypes: ["violations"] }))
  .violations.map(v => ({ id: v.id, imp: v.impact, n: v.nodes.length, where: v.nodes.slice(0, 2).map(n => n.target.join(" ")) }))'''

async def main():
    tot = collections.Counter(); ex = {}; eg = Egress(nav_only=True); unsettled = 0
    async with async_playwright() as p:
        b = await launch(p)
        for name, ctx in (("desktop", DESKTOP), ("phone", PHONE)):
            cx, pg, _ = await open_app(b, ctx, eg, bypass_csp=True); await pg.add_script_tag(content=AXE)
            for r in C["routes"]:
                await pg.evaluate("(h) => { location.hash = h }", r)
                unsettled += not await settled(pg, C, where=f"{name} {r}")   # on state, not on a clock; a view that never rests is a finding
                for v in await pg.evaluate(RUN):
                    k = (v["id"], v["imp"]); tot[k] += v["n"]; ex.setdefault(k, f"{name} {r}: {v['where']}")
            await cx.close()
        await b.close()
    for k, n in tot.most_common(): print(n, k, ex[k])
    print("violations:", sum(tot.values()))
    if unsettled: print("views that did not settle:", unsettled)
    eg.report(); return not tot and not unsettled

sys.exit(0 if asyncio.run(main()) else 1)
