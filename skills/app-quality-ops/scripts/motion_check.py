"""Motion, measured from the computed styles: durations, what is animated, what never stops, and reduced motion.
On every view the config asks for (viewport, role, route, state fixture), for every visible control and every
element of motion.selector, the transitions and animations the browser computed are read, and these are findings:
  ceiling   a transition or a finite animation longer than the project's ceiling (max_ms; max_ms_for by selector)
  all       transition-property: all with a duration: the properties are not named
  layout    a transition, or the keyframes of an animation, on a layout property (width, height, top, left, right,
            bottom, inset, margin, padding and their logical forms), outside layout_ok
  endless   an animation that runs without end, outside infinite_ok (something really in progress: a spinner)
Then prefers-reduced-motion: reduce is emulated, the view is loaded again, and the same elements are read again:
  reduced   a transition or an animation still longer than reduced_max_ms, unless every property it moves is in
            reduced_ok_properties (a fade is gentler, a slide is not) or the element is in reduced_ok or infinite_ok
With motion.appear, the elements that show on an interaction are checked too: the trigger gets one real click (or a
real hover), the element must show, its motion is read as above; then the same with reduced motion, where the
element must still show: gentler, never missing feedback. With appear the script CLICKS, so it calls the target
guard (this machine, never a host of production_hosts); without it, it only reads.
Config, block "motion", all optional: routes (only these; every route of every role when absent), selector, ignore,
max_ms (300, a default: the project's value wins), max_ms_for ({"<selector>": ms}: a surface as large as the page),
layout_ok, infinite_ok ([]), reduced_max_ms (50), reduced_ok, reduced_ok_properties (["opacity", "visibility",
"color", "background-color", "border-color", "outline-color", "fill", "stroke"]), appear (each: "name", "route",
optional "fixture", "role", "viewports"; "trigger" (a selector or {"name": "<accessible name>"}), "action" ("click"
or "hover"), "shows" (selector)), wait_ms (3000, for the element to show).
  KIT_CONFIG=kit.config.json python3 motion_check.py        python3 motion_check.py --selftest"""
import sys
from _proof import selftest, ready
if "--selftest" in sys.argv[1:]: sys.exit(selftest(__file__))
ready("motion_check.py")
import asyncio
from playwright.async_api import async_playwright
import _visual
from _common import C, launch, guard, settled, until, Egress
from _visual import LIB, Tally, each_view
from _craft import each_item, fresh, find, told, shown

M = C.get("motion") or {}
APPEAR = M.get("appear") or []
if APPEAR: guard("motion_check.py")   # with appear it clicks: this machine, or a host named by KIT_ALLOW_HOST (see _common.py)
if M.get("routes") and not _visual.ONLY: _visual.ONLY.extend(M["routes"])
WAIT = int(M.get("wait_ms", 3000))
CFG = {"selector": M.get("selector", ""), "ignore": M.get("ignore", []), "max": M.get("max_ms", 300), "max_for": M.get("max_ms_for") or {},
       "layout_ok": M.get("layout_ok", []), "infinite_ok": M.get("infinite_ok", []), "reduced_max": M.get("reduced_max_ms", 50), "reduced_ok": M.get("reduced_ok", []),
       "calm": M.get("reduced_ok_properties", ["opacity", "visibility", "color", "background-color", "border-color", "outline-color", "fill", "stroke"])}

# cfg.root: read that element and everything inside it (seen or not); else every visible control and cfg.selector.
SCAN = "(cfg) => {" + LIB + r"""
  const ms = v => v.split(',').map(x => /ms\s*$/.test(x) ? parseFloat(x) : parseFloat(x) * 1000), list = v => v.split(',').map(x => x.trim());
  const kebab = p => p.replace(/[A-Z]/g, c => '-' + c.toLowerCase()), layout = p => /^(min-|max-)?(width|height|inline-size|block-size)$|^(top|left|right|bottom)$|^inset|^margin|^padding/.test(p);
  const frames = new Map();   // keyframes name -> the properties it moves, from every style sheet that can be read
  const walk = rules => { for (const r of rules) { if (r.type === CSSRule.KEYFRAMES_RULE) { const set = frames.get(r.name) || new Set(); for (const k of r.cssRules) for (const p of k.style) set.add(p); frames.set(r.name, set); }
    else if (r.cssRules) walk(r.cssRules); } };
  for (const sh of document.styleSheets) { try { walk(sh.cssRules); } catch (e) { } }
  const els = cfg.root ? [...document.querySelectorAll(cfg.root)].flatMap(r => [r, ...r.querySelectorAll('*')])
    : [...new Set([...document.querySelectorAll(CONTROL), ...(cfg.selector ? document.querySelectorAll(cfg.selector) : [])])].filter(vis);
  const found = new Map(), add = (key, e) => { const f = found.get(key) || { n: 0, eg: `${name(e)} ${say(e)}` }; f.n++; found.set(key, f); };
  let seen = 0, moving = 0;
  for (const e of els) { if (any(e, cfg.ignore)) continue; seen++; const s = getComputedStyle(e);
    const limit = (Object.entries(cfg.max_for).find(([sel]) => e.closest(sel)) || [0, cfg.max])[1];
    const tp = list(s.transitionProperty), td = ms(s.transitionDuration);
    const tr = tp.map((p, i) => ({ p, d: td[i % td.length] })).filter(x => x.p !== 'none' && x.d > 0);
    const an = list(s.animationName), ad = ms(s.animationDuration), ai = list(s.animationIterationCount);
    const am = an.map((n, i) => ({ n, d: ad[i % ad.length], it: ai[i % ai.length], props: [...(frames.get(n) || [])] })).filter(x => x.n !== 'none' && x.d > 0);
    for (const a of e.getAnimations()) { if (a instanceof CSSTransition || a instanceof CSSAnimation) continue;   // made by a script, through the Web Animations interface
      const t = a.effect && a.effect.getComputedTiming(); if (!t || !(t.duration > 0)) continue;
      am.push({ n: 'made by a script', d: t.duration, it: t.iterations === Infinity ? 'infinite' : String(t.iterations),
        props: [...new Set(a.effect.getKeyframes().flatMap(k => Object.keys(k)))].filter(k => !/^(offset|computedOffset|easing|composite)$/.test(k)).map(kebab) }); }
    if (tr.length || am.length) moving++;
    const still = any(e, cfg.reduced_ok), busy = any(e, cfg.infinite_ok), calm = p => cfg.calm.includes(p);
    for (const x of tr) {
      if (cfg.reduced) { if (x.d > cfg.reduced_max && !calm(x.p) && !still) add(`with reduced motion, a transition of ${x.p} still lasts ${Math.round(x.d)} ms`, e); continue; }
      if (x.d > limit) add(`a transition of ${x.p} lasts ${Math.round(x.d)} ms, over the ceiling of ${limit} ms`, e);
      if (x.p === 'all') add(`transition-property is "all" (${Math.round(x.d)} ms): the properties are not named`, e);
      else if (layout(x.p) && !any(e, cfg.layout_ok)) add(`a transition on the layout property ${x.p} (${Math.round(x.d)} ms)`, e); }
    for (const x of am) { const endless = x.it === 'infinite', moved = x.props.filter(layout), total = endless ? x.d : x.d * (parseFloat(x.it) || 1);
      if (cfg.reduced) { if ((endless || total > cfg.reduced_max) && !(x.props.length && x.props.every(calm)) && !still && !busy)
          add(`with reduced motion, the animation ${x.n} still runs (${endless ? 'without end' : Math.round(total) + ' ms'}${x.props.length ? ', on ' + x.props.slice(0, 3).join(', ') : ''})`, e); continue; }
      if (endless && !busy) add(`the animation ${x.n} runs without end (${Math.round(x.d)} ms a turn)`, e);
      if (!endless && total > limit) add(`the animation ${x.n} lasts ${Math.round(total)} ms, over the ceiling of ${limit} ms`, e);
      if (moved.length && !any(e, cfg.layout_ok)) add(`the animation ${x.n} moves the layout propert${moved.length > 1 ? 'ies' : 'y'} ${moved.slice(0, 3).join(', ')}`, e); } }
  return { seen, moving, found: [...found].map(([k, f]) => `${k}, on ${f.n} element${f.n > 1 ? 's' : ''}, e.g. ${f.eg}`) }; }"""
SHOWS = "(sel) => {" + LIB + " return [...document.querySelectorAll(sel)].some(e => { const r = e.getBoundingClientRect(); return vis(e) && r.right > 0 && r.bottom > 0 && r.left < innerWidth && r.top < innerHeight; }); }"

async def reduce(pg, on):
    await pg.emulate_media(reduced_motion="reduce" if on else "no-preference")

async def act(v, t, x, who):
    """The view anew, then one real click (or hover) on the trigger. True when the element showed; None when not run (said)."""
    pg = v["pg"]
    if not await fresh(v, t): return None
    if await pg.evaluate(SHOWS, x["shows"]): t.fail(f"{who}: not checked: {x['shows']} is already shown before the trigger is touched"); return None
    loc = find(pg, x["trigger"]); err = "" if await shown(loc, WAIT) else "it is not on the page"
    if not err:
        try: await (loc.hover(timeout=WAIT) if x.get("action") == "hover" else loc.click(timeout=WAIT))
        except Exception as e: err = str(e).splitlines()[0][:120]
    if err: t.fail(f"{who}: not checked: {told(x['trigger'])} was not touched: {err}"); return None
    async def there(): return await pg.evaluate(SHOWS, x["shows"])
    return await until(there, WAIT)

async def appear(v, t, x):
    pg = v["pg"]; who = f"{v['label']}: {x.get('name') or x['shows']}"
    got = await act(v, t, x, who)
    if got is None: return
    if not got: t.fail(f"{who}: not checked: {told(x['trigger'])} does not show {x['shows']} within {WAIT} ms, with motion as usual"); return
    r = await pg.evaluate(SCAN, {**CFG, "root": x["shows"]})
    for line in r["found"]: t.fail(f"{who}: {line}")
    if not r["found"]: t.ok(f"{who}: shows on the interaction; {r['seen']} elements read, {r['moving']} with motion, each named, under the ceiling, off layout")
    await reduce(pg, True)
    try:
        got = await act(v, t, x, who)
        if got is None: return
        if not got: t.fail(f"{who}: with reduced motion the action no longer answers: {x['shows']} does not show within {WAIT} ms"); return
        r = await pg.evaluate(SCAN, {**CFG, "root": x["shows"], "reduced": True})
        for line in r["found"]: t.fail(f"{who}: {line}")
        if not r["found"]: t.ok(f"{who}: with reduced motion it still shows, and nothing in it moves longer than {CFG['reduced_max']} ms")
    finally: await reduce(pg, False)

async def main():
    t = Tally("motion"); eg = Egress(nav_only=not APPEAR)
    async with async_playwright() as p:
        b = await launch(p)
        try:
            async for v in each_view(b, eg, t):
                pg = v["pg"]; r = await pg.evaluate(SCAN, CFG)
                for line in r["found"]: t.fail(f"{v['label']}: {line}")
                if not r["found"]: t.ok(f"{v['label']}: {r['seen']} controls and listed elements, {r['moving']} with motion: each named, under the ceiling of {CFG['max']} ms, off layout, none without end")
                await reduce(pg, True)
                try:
                    await pg.reload()   # a script that asked for the setting once, at start, gets it
                    if not await settled(pg, C, where=v["label"] + " (reduced motion)"): t.bad += 1; continue
                    r = await pg.evaluate(SCAN, {**CFG, "reduced": True})
                    for line in r["found"]: t.fail(f"{v['label']}: {line}")
                    if not r["found"]: t.ok(f"{v['label']}: with reduced motion, {r['seen']} elements read and nothing moves longer than {CFG['reduced_max']} ms")
                finally: await reduce(pg, False)
        except Exception as e:   # the application did not open, or the page went away: the rest of the sweep was not run
            t.fail(f"not checked: the sweep of the views stopped at {C['app_url']}: {str(e).splitlines()[0][:120]}")
        async for v in each_item(b, eg, t, APPEAR, "motion.appear entries"): await appear(v, t, v["x"])
        await b.close()
    sent = eg.report(); return t.done() and sent

sys.exit(0 if asyncio.run(main()) else 1)
