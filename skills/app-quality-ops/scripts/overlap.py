"""Covered text, controls that cannot be clicked, clipped text: on every view the config asks for.
For each visible text and control the page is asked what is on top at points of it (document.elementFromPoint):
  covered    a text under another element that paints there (a background, an image, a control, other text)
  blocked    a control whose centre answers to another element: the click goes elsewhere
  clipped    a text cut by a box with hidden overflow, or shortened by an ellipsis with no title and no way to expand
Read only. Runs in every language the config lists (after the first, on i18n.risk_routes).
Config, block "overlap", all optional: ignore (selectors not checked), allow_cover (selectors allowed on top: an open
menu, a wanted overlay; dialogs are allowed by default), ellipsis_ok (selectors where a shortened text is wanted),
clip_ok (boxes allowed to cut their text: a carousel), clip_tolerance_px (2).
  KIT_CONFIG=kit.config.json python3 overlap.py"""
import asyncio, sys
from playwright.async_api import async_playwright
from _common import C, launch, Egress
from _visual import LIB, Tally, each_view

O = C.get("overlap") or {}
CFG = {"ignore": O.get("ignore", []), "allow": ["dialog[open]", "[aria-modal=true]", "[role=dialog]"] + O.get("allow_cover", []),
       "ellipsis_ok": O.get("ellipsis_ok", []), "clip_ok": O.get("clip_ok", []), "tol": O.get("clip_tolerance_px", 2)}

SCAN = "(cfg) => {" + LIB + r"""
  const out = { texts: 0, controls: 0, covered: [], blocked: [], clipped: [] }, told = [];
  const seen = p => p[0] >= 0 && p[1] >= 0 && p[0] < innerWidth && p[1] < innerHeight;
  const show = e => e.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' });
  // The part of the page an element may paint in: the boxes of the ancestors that clip. Also the first box that
  // cuts a text rectangle on an axis where it does not scroll.
  const clip = (el, rects) => { const box = { l: -1e9, t: -1e9, r: 1e9, b: 1e9 }; let cut = null;
    for (let n = el; n && n !== document.documentElement;) { const s = getComputedStyle(n);
      if (n !== document.body && (s.overflowX !== 'visible' || s.overflowY !== 'visible')) { const q = n.getBoundingClientRect();
        const l = q.left + n.clientLeft, t = q.top + n.clientTop, r = l + n.clientWidth, b = t + n.clientHeight;
        if (s.overflowX !== 'visible') { box.l = Math.max(box.l, l); box.r = Math.min(box.r, r); }
        if (s.overflowY !== 'visible') { box.t = Math.max(box.t, t); box.b = Math.min(box.b, b); }
        const hx = /hidden|clip/.test(s.overflowX) && n.scrollWidth > n.clientWidth + cfg.tol && rects.some(k => k.right > r + cfg.tol || k.left < l - cfg.tol);
        const hy = /hidden|clip/.test(s.overflowY) && n.scrollHeight > n.clientHeight + cfg.tol && rects.some(k => k.bottom > b + cfg.tol || k.top < t - cfg.tol);
        if (!cut && (hx || hy) && q.width > 2 && q.height > 2) cut = { by: n, ellipsis: (hx && s.textOverflow === 'ellipsis') || (hy && s.webkitLineClamp !== 'none'),
          size: hx ? `text ${Math.round(Math.max(...rects.map(k => k.right)) - Math.min(...rects.map(k => k.left)))} px wide in a box of ${n.clientWidth} px` : `content ${n.scrollHeight} px tall in a box of ${n.clientHeight} px` }; }
      n = s.position === 'fixed' ? null : s.position === 'absolute' ? n.offsetParent : n.parentElement; }
    return { box, cut }; };
  // Does `top`, or a wrapper of it that does not also wrap `el`, paint at the point?
  const paints = (top, el, p) => { for (let n = top; n && !n.contains(el); n = n.parentElement) { const s = getComputedStyle(n);
      if (+s.opacity < 0.05) return false;
      if (rgba(s.backgroundColor)[3] > 0.05 || s.backgroundImage !== 'none' || /^(img|video|canvas|svg|iframe|input|select|textarea)$/i.test(n.tagName)) return true;
      if (n === top && textRects(n).some(k => p[0] >= k.left && p[0] <= k.right && p[1] >= k.top && p[1] <= k.bottom)) return true; }
    return false; };
  for (const el of document.querySelectorAll('body *')) {
    if (/^(script|style|noscript|option|optgroup)$/i.test(el.tagName) || !ownText(el).length || !vis(el) || any(el, cfg.ignore)) continue;
    out.texts++; show(el); const rects = textRects(el); if (!rects.length) continue;
    const { box, cut } = clip(el, rects);
    if (cut && !any(cut.by, cfg.clip_ok)) { const way = el.title || cut.by.title || el.closest('[aria-expanded],details') || any(el, cfg.ellipsis_ok);
      if (!cut.ellipsis) out.clipped.push(`text ${say(el)} (${name(el)}) is cut by ${name(cut.by)}: ${cut.size}`);
      else if (!way) out.clipped.push(`text ${say(el)} (${name(el)}) is shortened by ${name(cut.by)} with no title and no way to expand: ${cut.size}`); }
    const pts = [rects[0], rects[rects.length >> 1], rects[rects.length - 1]].flatMap(k => [0.15, 0.5, 0.85].map(f => [k.left + k.width * f, k.top + k.height / 2]))
      .filter(p => seen(p) && p[0] > box.l && p[0] < box.r && p[1] > box.t && p[1] < box.b);
    let hit = 0, by = null;
    for (const p of pts) { const top = document.elementFromPoint(p[0], p[1]);
      if (!top || top === el || el.contains(top) || top.contains(el) || any(top, cfg.allow) || !paints(top, el, p)) continue; hit++; by = by || top; }
    if (hit && !told.some(k => k.by === by && k.el.contains(el))) { told.push({ el, by }); out.covered.push(`text ${say(el)} (${name(el)}) is covered by ${name(by)} at ${hit} of ${pts.length} points`); }
  }
  for (const el of document.querySelectorAll(CONTROL)) {
    if (!vis(el) || el.disabled || el.closest('[inert],[aria-disabled=true]') || any(el, cfg.ignore) || getComputedStyle(el).pointerEvents === 'none') continue;
    out.controls++; show(el); const k = el.getClientRects()[0]; if (!k) continue; const { box } = clip(el, []);
    const p = [Math.min(Math.max(k.left + k.width / 2, box.l + 1), box.r - 1), Math.min(Math.max(k.top + k.height / 2, box.t + 1), box.b - 1)]; if (!seen(p)) continue;
    const top = document.elementFromPoint(p[0], p[1]); if (!top || top === el || el.contains(top) || top.contains(el) || any(top, cfg.allow)) continue;
    const lab = top.closest('label'); if (lab && (lab.control === el || lab.contains(el))) continue;
    out.blocked.push(`control ${say(el)} (${name(el)}) cannot be clicked: ${name(top)} is on top at its centre`);
  }
  scrollTo(0, 0); return out; }"""

async def main():
    t = Tally("overlap"); eg = Egress(nav_only=True)
    async with async_playwright() as p:
        b = await launch(p)
        async for v in each_view(b, eg, t, languages=True):
            r = await v["pg"].evaluate(SCAN, CFG); found = r["covered"] + r["blocked"] + r["clipped"]
            for line in found: t.fail(f"{v['label']}: {line}")
            if not found: t.ok(f"{v['label']}: {r['texts']} texts and {r['controls']} controls, none covered, none blocked, none clipped")
        await b.close()
    eg.report(); return t.done()

sys.exit(0 if asyncio.run(main()) else 1)
