"""States that must read apart. For each pair of states the config declares:
  the colour difference (CIEDE2000) between the two state colours, against a minimum
  the same difference after each colour vision deficiency is simulated in the browser
    (Emulation.setEmulatedVisionDeficiency through a DevTools protocol session; Chromium only)
  the rule that a state is not carried by colour alone: the two elements also differ in text or in shape
The colours are painted as two swatches and read back from a screenshot, so the simulated values are the rendered
ones. A pair whose two colours are tokens of the design system is printed as DECIDE: the owner decides, the kit
never corrects. Read only. Repeated in every theme the config lists.
Config, block "states": pairs (each {"name", "a", "b"} with two selectors, optional "route", "role", "prop"; or
{"name", "a_color", "b_color"}), route (the default route of the pairs), min_delta_e (20), min_delta_e_cvd (10),
deficiencies (["protanopia", "deuteranopia", "tritanopia"]), design_tokens (colours that are tokens; tokens.colors
when absent). The state colour of an element is its background when it has one, else its text colour, or "prop".
  KIT_CONFIG=kit.config.json python3 state_pairs.py"""
import asyncio, sys
from playwright.async_api import async_playwright
from _common import C, launch, settled, go, Egress
from _visual import LIB, VIEWPORTS, THEMES, ROLES, Tally, open_view, record, png, lab, delta_e

S = C.get("states") or {}
MIN, MIN_CVD = float(S.get("min_delta_e", 20)), float(S.get("min_delta_e_cvd", 10))
KINDS = S.get("deficiencies", ["protanopia", "deuteranopia", "tritanopia"])

READ = "(p) => {" + LIB + r"""
  const one = sel => { const e = document.querySelector(sel); if (!e || !vis(e)) return null; const s = getComputedStyle(e);
    const v = p.prop ? s.getPropertyValue(p.prop) : rgba(s.backgroundColor)[3] > 0.05 ? s.backgroundColor : s.color;
    return { rgb: rgba(v).slice(0, 3).map(Math.round), text: (e.innerText || '').trim(),
      shape: [...e.querySelectorAll('svg,img')].map(x => x.outerHTML).join('') + '|' + getComputedStyle(e, '::before').content + '|' + getComputedStyle(e, '::after').content + '|' + s.borderStyle + '|' + s.textDecorationLine }; };
  const col = v => ({ rgb: rgba(v).slice(0, 3).map(Math.round) });
  return p.a ? [one(p.a), one(p.b)] : [col(p.a_color), col(p.b_color)]; }"""
SWATCH = """([a, b]) => { document.getElementById('kit-swatch')?.remove(); const d = document.createElement('div'); d.id = 'kit-swatch';
  d.style.cssText = 'position:fixed;left:0;top:0;width:48px;height:24px;z-index:2147483647;display:flex';
  for (const c of [a, b]) { const s = document.createElement('div'); s.style.cssText = `width:24px;height:24px;background:rgb(${c.join(',')})`; d.append(s); } document.documentElement.append(d); }"""

def hexa(rgb): return "#" + "".join(f"{int(v):02x}" for v in rgb[:3])

async def main():
    t = Tally("state pairs"); eg = Egress(nav_only=True); pairs = S.get("pairs") or []
    if not pairs: t.fail("not checked: the config declares no states.pairs"); return t.done()
    async with async_playwright() as p:
        b = await launch(p); vname, vp = next(iter(VIEWPORTS.items()))
        for th in (THEMES or [None]):
            for where in sorted({(q.get("role") or next(iter(ROLES)), q.get("route") or S.get("route") or "") for q in pairs}):
                role, route = where; opened = await open_view(b, eg, vp, role, th)
                if not opened: t.fail(f"role {role}: no session: its state pairs are not checked"); continue
                cx, pg = opened; label = " ".join(x for x in (vname, role, route, th["name"] if th else "") if x)
                if route: await go(pg, route)
                ok = await settled(pg, C, where=label); record(t.name, role=role, route=route, fixture="", viewport=vname, theme=th["name"] if th else "", lang="", settled=ok)
                if not ok: t.bad += 1; await cx.close(); continue
                t.views += 1; cdp = await cx.new_cdp_session(pg)
                tokens = {hexa((await pg.evaluate(READ, {"a_color": c, "b_color": c}))[0]["rgb"]) for c in S.get("design_tokens", (C.get("tokens") or {}).get("colors", []))}
                for q in pairs:
                    if (q.get("role") or next(iter(ROLES)), q.get("route") or S.get("route") or "") != where: continue
                    who = f"{label}: {q.get('name') or (q.get('a', q.get('a_color')) + ' and ' + q.get('b', q.get('b_color')))}"
                    a, c = await pg.evaluate(READ, q)
                    if not a or not c: t.fail(f"{who}: not checked: {q['a'] if not a else q['b']} is not on the page"); continue
                    await pg.evaluate(SWATCH, [a["rgb"], c["rgb"]]); got = {}
                    for kind in ["none"] + KINDS:
                        await cdp.send("Emulation.setEmulatedVisionDeficiency", {"type": kind})
                        w, h, ch, px = png(await pg.screenshot(clip={"x": 0, "y": 0, "width": 48, "height": 24}))
                        got[kind] = delta_e(lab(px[(12 * w + 12) * ch:(12 * w + 12) * ch + 3]), lab(px[(12 * w + 36) * ch:(12 * w + 36) * ch + 3]))
                    await cdp.send("Emulation.setEmulatedVisionDeficiency", {"type": "none"}); await pg.evaluate("() => document.getElementById('kit-swatch').remove()")
                    low = [k for k in got if got[k] < (MIN if k == "none" else MIN_CVD)]
                    line = f"{who}: {hexa(a['rgb'])} and {hexa(c['rgb'])}, colour difference {got['none']:.1f} (minimum {MIN:g})" + "".join(f", {k} {got[k]:.1f}" for k in KINDS) + (f" (minimum {MIN_CVD:g})" if KINDS else "")
                    close = ": too close for " + ", ".join("normal vision" if k == "none" else k for k in low)
                    if not low: t.ok(line)
                    elif {hexa(a["rgb"]), hexa(c["rgb"])} <= tokens: t.bad += 1; print("DECIDE " + line + close + "; both colours are tokens of the design system, so the owner decides and nothing is corrected")
                    else: t.fail(line + close)
                    if "text" not in a: t.look(f"{who}: colour alone not checked: the pair gives colours, not elements")
                    elif a["text"] != c["text"]: t.ok(f"{who}: not by colour alone: the text differs ({a['text'][:20]!r} and {c['text'][:20]!r})")
                    elif a["shape"] != c["shape"]: t.ok(f"{who}: not by colour alone: the shape differs (icon, border or decoration)")
                    else: t.fail(f"{who}: the state is carried by colour alone: same text, same shape")
                await cx.close()
        await b.close()
    eg.report(); return t.done()

sys.exit(0 if asyncio.run(main()) else 1)
