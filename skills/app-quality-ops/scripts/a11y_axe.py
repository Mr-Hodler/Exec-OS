"""Accessibility sweep with axe-core (WCAG 2.2 AA) on every route, desktop and phone.
Read only: it does not call the target guard of _common.py and may run against a real address, by design.
It only loads pages, so it still blocks top-level navigation away from its target (Egress with nav_only).
What axe could not decide (its "incomplete" results: text over a background image, covered text, a doubtful
contrast) is printed as "look" lines and counted, never dropped: each needs an answer in the report.
Needs axe: npm i axe-core@<version> (or set AXE_JS to axe.min.js). The version is chosen once per project,
written down, checked against the tool's own advisories, and the same one is used on every run.
  KIT_CONFIG=kit.config.json python3 a11y_axe.py"""
import asyncio, os, sys, collections
from playwright.async_api import async_playwright
from _common import C, DESKTOP, PHONE, launch, open_app, settled, go, Egress

AXE = open(os.environ.get("AXE_JS", "node_modules/axe-core/axe.min.js")).read()
RUN = '''async () => { const r = await axe.run(document, { runOnly: { type: "tag", values: ["wcag2a","wcag2aa","wcag21aa","wcag22aa"] }, resultTypes: ["violations", "incomplete"] });
  const row = v => ({ id: v.id, imp: v.impact, n: v.nodes.length, where: v.nodes.slice(0, 2).map(n => n.target.join(" ")) });
  return { bad: r.violations.map(row), look: r.incomplete.map(row) }; }'''

async def main():
    tot = collections.Counter(); ex = {}; eg = Egress(nav_only=True); unsettled = 0; look = 0
    async with async_playwright() as p:
        b = await launch(p)
        for name, ctx in (("desktop", DESKTOP), ("phone", PHONE)):
            cx, pg, _ = await open_app(b, ctx, eg, bypass_csp=True)
            for r in C["routes"]:
                await go(pg, r)
                unsettled += not await settled(pg, C, where=f"{name} {r}")   # on state, not on a clock; a view that never rests is a finding
                if not await pg.evaluate("() => !!window.axe"): await pg.add_script_tag(content=AXE)   # a page load drops it
                res = await pg.evaluate(RUN)
                for v in res["bad"]:
                    k = (v["id"], v["imp"]); tot[k] += v["n"]; ex.setdefault(k, f"{name} {r}: {v['where']}")
                for v in res["look"]:
                    look += v["n"]; print(f"look {v['id']} (axe could not decide) {name} {r}: {v['n']} nodes, e.g. {v['where']}")
            await cx.close()
        await b.close()
    for k, n in tot.most_common(): print(n, k, ex[k])
    print("violations:", sum(tot.values()))
    print(f"to look at: {look} nodes axe could not decide (each gets an answer in the report, none is dropped)")
    if unsettled: print("views that did not settle:", unsettled)
    eg.report(); return not tot and not unsettled

sys.exit(0 if asyncio.run(main()) else 1)
