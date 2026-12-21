"""Layout checks measured on the rendered page, on every view the config asks for.
  fold     at the phone widths, how many pixels of header and controls come before the first element of the main
           content, against the threshold of the route's page type
  reflow   at a narrow width (320 CSS px, what a 1280 px window shows at 400 percent zoom): no horizontal scroll,
           no content cut at the side; in every language the config lists
  focus    Tab through the page: each stop changes appearance and is not hidden under a fixed or sticky bar
  images   images that did not load (natural size zero, or a failed request, backgrounds included), and background
           images that carry meaning with no text alternative
Read only. Name the checks to run only some of them; all four when none is named.
Config, block "layout", all optional: main ("main, [role=main]"), content (the first content element inside main;
by default the first heading, else the first text or media outside navigation), fold_px ({"default": 120}, by
page type; page_types maps a route or a pattern to its type), fold_max_width (480), reflow_width (320), reflow_ok
(selectors allowed to be wider: a data table, a map), focus_max (60 stops), focus_ms (400, deadline for the focus
style to show), focus_ok (selectors not checked), meaningful_bg (selector of backgrounds that carry meaning),
decorative_bg (selector of backgrounds that do not), bg_min_px (48).
  KIT_CONFIG=kit.config.json python3 layout.py [fold] [reflow] [focus] [images]"""
import asyncio, sys
from urllib.parse import urlsplit
from playwright.async_api import async_playwright
from _common import C, launch, settled, until, Egress
from _visual import LIB, Tally, each_view, page_type

L = C.get("layout") or {}
RUN = [a for a in sys.argv[1:] if a in ("fold", "reflow", "focus", "images")] or ["fold", "reflow", "focus", "images"]
FOLD = {"default": 120, **(L.get("fold_px") or {})}

FOLD_JS = "([main, content]) => {" + LIB + r"""
  scrollTo(0, 0); const m = document.querySelector(main); if (!m) return null;
  const nav = 'nav,header,[role=navigation],[role=toolbar],[role=tablist],[role=search]';
  const first = content ? [...m.querySelectorAll(content)].find(vis)
    : [...m.querySelectorAll('h1,h2,h3,[role=heading]')].find(vis) || [...m.querySelectorAll('*')].find(e => vis(e) && !e.closest(nav) && (ownText(e).length || /^(img|picture|video|canvas|svg|table)$/i.test(e.tagName)));
  return first ? { top: Math.round(first.getBoundingClientRect().top + scrollY), what: name(first) + ' ' + say(first) } : null; }"""

REFLOW_JS = "(ok) => {" + LIB + r"""
  const w = innerWidth, over = document.documentElement.scrollWidth - w, wide = [];
  for (const e of document.querySelectorAll('body *')) { if (!vis(e)) continue; const r = e.getBoundingClientRect();
    if ((r.right <= w + 1 && r.left >= -1) || r.right <= 0 || (r.left >= w && over <= 1) || any(e, ok) || wide.some(k => k.contains(e))) continue;
    let own = false; for (let n = e.parentElement; n && n !== document.body; n = n.parentElement) if (/auto|scroll/.test(getComputedStyle(n).overflowX)) { own = true; break; }
    if (!own) wide.push(e); }
  return { width: w, over, wide: wide.slice(0, 3).map(e => `${name(e)} ${say(e)} is ${Math.round(e.getBoundingClientRect().width)} px wide`) }; }"""

# Before the first Tab: the look of every element that can take focus, and of what usually shows its focus for it.
SNAP_JS = r"""() => { if (document.activeElement) document.activeElement.blur();
  const one = n => { const s = getComputedStyle(n);   // only what shows: an outline or a border of no width or no style is no change
    const o = s.outlineStyle === 'none' || !parseFloat(s.outlineWidth) ? 'none' : [s.outlineStyle, s.outlineWidth, s.outlineColor, s.outlineOffset].join(' ');
    const bd = ['Top', 'Right', 'Bottom', 'Left'].map(k => parseFloat(s['border' + k + 'Width']) && s['border' + k + 'Style'] !== 'none' ? s['border' + k + 'Width'] + s['border' + k + 'Color'] : '').join(' ');
    return [o, bd, s.boxShadow, s.backgroundColor, s.backgroundImage, s.color, s.textDecorationLine, s.opacity, s.transform, s.clipPath, s.width, s.height].join('|'); };
  window.__kitLook = e => [e, e.parentElement, e.nextElementSibling, e.labels && e.labels[0]].filter(Boolean).map(one).join('||');
  window.__kitWas = new Map([...document.querySelectorAll('a[href],button,input,select,textarea,summary,[tabindex],[contenteditable]')].map(e => [e, __kitLook(e)])); window.__kitN = 0; }"""

STOP_JS = "(skip) => {" + LIB + r"""
  const e = document.activeElement; if (!e || e === document.body || e === document.documentElement) return null;
  if (!e.__kitId) e.__kitId = ++window.__kitN;
  const r = e.getBoundingClientRect(), pts = [[0.5, 0.5], [0.15, 0.25], [0.85, 0.25], [0.15, 0.75], [0.85, 0.75]].map(f => [r.left + r.width * f[0], r.top + r.height * f[1]]);
  let hidden = 0, by = '', off = 0;
  for (const p of pts) { if (p[0] < 0 || p[1] < 0 || p[0] >= innerWidth || p[1] >= innerHeight) { off++; continue; }
    const top = document.elementFromPoint(p[0], p[1]); if (!top || top === e || e.contains(top) || top.contains(e)) continue;
    const lab = top.closest('label'); if (lab && (lab.control === e || lab.contains(e))) continue;
    let fixed = false; for (let n = top; n; n = n.parentElement) if (/fixed|sticky/.test(getComputedStyle(n).position)) { fixed = true; break; }
    hidden++; by = by || name(top) + (fixed ? ' (a fixed or sticky bar)' : ''); }
  const was = window.__kitWas.get(e);
  return { id: e.__kitId, what: `${name(e)} ${say(e)}`, skip: any(e, skip), changed: was === undefined ? null : was !== window.__kitLook(e), hidden, off, n: pts.length, by }; }"""

IMAGES_JS = "([meaningful, decorative, min]) => {" + LIB + r"""
  const broken = [], bare = [], look = [];
  for (const i of document.images) { if (!i.getAttribute('src') && !i.getAttribute('srcset')) continue;
    if (!i.complete || i.naturalWidth === 0) broken.push(`${name(i)} ${JSON.stringify((i.currentSrc || i.src).split('/').pop().slice(0, 60))}: ${i.complete ? 'natural size zero' : 'did not load'}`); }
  for (const e of document.querySelectorAll('body *')) { if (!vis(e) || !/url\(/.test(getComputedStyle(e).backgroundImage)) continue;
    const named = e.getAttribute('aria-label') || e.getAttribute('aria-labelledby') || e.title, r = e.getBoundingClientRect();
    if (meaningful && e.matches(meaningful)) { if (!(e.getAttribute('role') === 'img' && named)) bare.push(`${name(e)} is a background image that carries meaning, with no role="img" and no name`); continue; }
    if ((decorative && e.matches(decorative)) || e.closest('[aria-hidden=true]') || named || (e.innerText || '').trim() || r.width < min || r.height < min) continue;
    look.push(`${name(e)} is a background image of ${Math.round(r.width)} x ${Math.round(r.height)} px with no text and no name: decorative, or meaning without an alternative?`); }
  return { broken, bare, look }; }"""

async def fold(v, t):
    m = await v["pg"].evaluate(FOLD_JS, [L.get("main", "main, [role=main]"), L.get("content", "")]); kind = page_type(v["route"]); limit = FOLD.get(kind, FOLD["default"])
    if not m: t.fail(f"{v['label']}: fold not measured: no main content found (layout.main, layout.content)")
    elif m["top"] > limit: t.fail(f"{v['label']}: {m['top']} px before the first content element {m['what']}, over the {limit} px of page type {kind}")
    else: t.ok(f"{v['label']}: {m['top']} px before the first content element {m['what']} (limit {limit} px, page type {kind})")

async def focus(v, t):
    pg = v["pg"]; await pg.evaluate(SNAP_JS); stops = bad = empty = 0; first = last = None; skip = L.get("focus_ok", [])
    for _ in range(int(L.get("focus_max", 60))):
        await pg.keyboard.press("Tab"); s = await pg.evaluate(STOP_JS, skip)
        if not s:
            empty += 1
            if empty > 1: break
            continue
        if s["id"] == first: break                      # back at the first stop: the round is complete
        if s["id"] == last: bad += 1; t.fail(f"{v['label']}: focus does not move past {s['what']} with Tab"); break
        first = first or s["id"]; last = s["id"]; stops += 1; empty = 0
        if s["skip"]: continue
        if s["changed"] is False:   # a focus style may arrive with a transition: read again until it shows, with a deadline
            async def shows(): return (await pg.evaluate(STOP_JS, skip) or {}).get("changed") is not False
            if not await until(shows, int(L.get("focus_ms", 400))): bad += 1; t.fail(f"{v['label']}: focus is not visible on {s['what']}: nothing changes in its appearance")
        if s["off"] == s["n"]: bad += 1; t.fail(f"{v['label']}: the focused {s['what']} is outside the viewport")
        elif s["hidden"] + s["off"] == s["n"]: bad += 1; t.fail(f"{v['label']}: the focused {s['what']} is hidden under {s['by']}")
        elif s["hidden"]: t.look(f"{v['label']}: the focused {s['what']} is partly under {s['by']} ({s['hidden']} of {s['n']} points)")
    if not bad: t.ok(f"{v['label']}: focus: {stops} stops, each one visible and none hidden")

async def images(v, t):
    pg = v["pg"]
    await pg.evaluate("() => { for (const i of document.querySelectorAll('img[loading=lazy]')) i.scrollIntoView({ behavior: 'instant' }); scrollTo(0, 0); }")
    await settled(pg, C, where=v["label"] + " (lazy images)")
    r = await pg.evaluate(IMAGES_JS, [L.get("meaningful_bg", ""), L.get("decorative_bg", ""), int(L.get("bg_min_px", 48))])
    net = sorted({f"{urlsplit(u).path[-60:]} ({why})" for u, why in pg._kit_images if not any(urlsplit(u).path.rsplit("/", 1)[-1][:60] in line for line in r["broken"])})
    for line in r["broken"]: t.fail(f"{v['label']}: broken image {line}")
    for line in net: t.fail(f"{v['label']}: image request failed: {line}")
    for line in r["bare"]: t.fail(f"{v['label']}: {line}")
    for line in r["look"]: t.look(f"{v['label']}: {line}")
    if not (r["broken"] or net or r["bare"]): t.ok(f"{v['label']}: images: none broken, no meaningful background without a name")

async def main():
    t = Tally("layout " + " ".join(RUN)); eg = Egress(nav_only=True)
    async with async_playwright() as p:
        b = await launch(p)
        if set(RUN) & {"fold", "focus", "images"}:
            async for v in each_view(b, eg, t):
                if "images" in RUN: await images(v, t)
                if "fold" in RUN and v["vp"]["width"] <= int(L.get("fold_max_width", 480)): await fold(v, t)
                if "focus" in RUN: await focus(v, t)
        if "reflow" in RUN:
            w = int(L.get("reflow_width", 320))
            async for v in each_view(b, eg, t, languages=True, viewports={"narrow": {"width": w, "height": 640}}):
                r = await v["pg"].evaluate(REFLOW_JS, L.get("reflow_ok", []))
                if r["over"] > 1: t.fail(f"{v['label']}: horizontal scroll at {w} px: the page is {r['over']} px wider" + (": " + "; ".join(r["wide"]) if r["wide"] else ""))
                elif r["wide"]: t.fail(f"{v['label']}: content cut at the side at {w} px: " + "; ".join(r["wide"]))
                else: t.ok(f"{v['label']}: reflow at {w} px: no horizontal scroll, nothing cut")
        await b.close()
    eg.report(); return t.done()

sys.exit(0 if asyncio.run(main()) else 1)
