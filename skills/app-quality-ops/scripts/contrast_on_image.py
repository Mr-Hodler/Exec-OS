"""Contrast of text over an image or a gradient, measured on the pixels: the case an accessibility engine files as
"incomplete" instead of judging. For each text whose backdrop is an image, a video, a canvas or a gradient, the text
is hidden, its box is photographed, and the text colour is compared with what is really under it:
  worst    the contrast ratio against the pixel that reads worst (the lightest under light text, the darkest under dark)
  average  the contrast ratio against the average luminance under the text
FAIL when the average is under the threshold, or when the pixels under the threshold are at least worst_share of the
box. A few stray pixels under the threshold are a "look" line. Repeated in every theme and language the config lists.
Read only. The PNG is decoded with the standard library (_visual.png).
Config, block "contrast", all optional: normal (4.5), large (3.0), worst_share (0.02), selector (only these texts),
ignore (selectors not checked). Large text is 24 px, or 18.66 px in bold, and up.
  KIT_CONFIG=kit.config.json python3 contrast_on_image.py"""
import asyncio, sys
from playwright.async_api import async_playwright
from _common import C, launch, Egress
from _visual import LIB, Tally, each_view, png, lum, ratio

K = C.get("contrast") or {}
NORMAL, LARGE, SHARE = float(K.get("normal", 4.5)), float(K.get("large", 3.0)), float(K.get("worst_share", 0.02))
HIDE = """*, *::before, *::after { color: transparent !important; -webkit-text-fill-color: transparent !important; text-shadow: none !important;
  text-decoration-color: transparent !important; caret-color: transparent !important; transition: none !important; } ::placeholder { color: transparent !important; }"""

# Mark every text whose backdrop, going down the stack under its first line, is an image or a gradient before any
# opaque plain colour. Layers that ignore the pointer still count: pointer events are switched on for the lookup.
FIND = "(cfg) => {" + LIB + r"""
  const on = document.createElement('style'); on.textContent = '* { pointer-events: auto !important; }'; document.head.append(on);
  const found = []; let i = 0;
  for (const el of document.querySelectorAll(cfg.selector || 'body *')) {
    if (/^(script|style|noscript|option)$/i.test(el.tagName) || !ownText(el).length || !vis(el) || any(el, cfg.ignore)) continue;
    el.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' }); const k = textRects(el)[0]; if (!k) continue;
    const stack = document.elementsFromPoint(k.left + k.width / 2, k.top + k.height / 2), at = stack.indexOf(el); if (at < 0) continue;
    let image = false;
    for (const n of stack.slice(at)) { const s = getComputedStyle(n);
      if (s.backgroundImage !== 'none' || /^(img|video|canvas|picture|svg)$/i.test(n.tagName)) { image = true; break; }
      if (rgba(s.backgroundColor)[3] >= 0.999) break; }
    if (!image) continue;
    const s = getComputedStyle(el); let alpha = 1; for (let n = el; n; n = n.parentElement) alpha *= +getComputedStyle(n).opacity;
    el.setAttribute('data-kit-ci', i); const c = rgba(s.color);
    found.push({ i: i++, what: `text ${say(el)} (${name(el)})`, rgb: c.slice(0, 3), alpha: c[3] * alpha, px: parseFloat(s.fontSize), bold: +s.fontWeight >= 700 });
  }
  on.remove(); return found; }"""

# The box of the text lines of one marked element, inside the viewport, after bringing it to the centre.
BOX = r"""(i) => { const el = document.querySelector(`[data-kit-ci="${i}"]`); el.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' });
  const rs = [...el.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim()).flatMap(n => { const g = document.createRange(); g.selectNodeContents(n); return [...g.getClientRects()]; });
  const l = Math.max(0, Math.min(...rs.map(r => r.left))), t = Math.max(0, Math.min(...rs.map(r => r.top)));
  const r = Math.min(innerWidth, Math.max(...rs.map(r => r.right))), b = Math.min(innerHeight, Math.max(...rs.map(r => r.bottom)));
  return { x: Math.floor(l), y: Math.floor(t), width: Math.ceil(r - l), height: Math.ceil(b - t) }; }"""

def measure(shot, rgb, alpha, need):
    """(worst ratio, average ratio, share of pixels under `need`) of a text colour over the pixels of a PNG."""
    w, h, ch, px = png(shot); step = max(1, (w * h) // 20000); n = low = 0; worst = 99.0; total = 0.0
    for i in range(0, w * h, step):
        bg = px[i * ch:i * ch + 3]; lb = lum(bg); total += lb; n += 1
        fg = rgb if alpha >= 0.999 else [alpha * rgb[k] + (1 - alpha) * bg[k] for k in range(3)]
        r = ratio(lum(fg), lb); worst = min(worst, r); low += r < need
    avg_l = total / n
    mean_fg = lum(rgb) if alpha >= 0.999 else alpha * lum(rgb) + (1 - alpha) * avg_l   # close enough for a translucent text: linear in luminance
    return worst, ratio(mean_fg, avg_l), low / n

async def main():
    t = Tally("contrast on image"); eg = Egress(nav_only=True)
    async with async_playwright() as p:
        b = await launch(p)
        async for v in each_view(b, eg, t, themes=True, languages=True):
            pg = v["pg"]; texts = await pg.evaluate(FIND, {"selector": K.get("selector", ""), "ignore": K.get("ignore", [])})
            hide = await pg.add_style_tag(content=HIDE)
            for x in texts:
                box = await pg.evaluate(BOX, x["i"])
                if box["width"] < 2 or box["height"] < 2: continue
                need = LARGE if x["px"] >= 24 or (x["px"] >= 18.66 and x["bold"]) else NORMAL
                worst, avg, share = measure(await pg.screenshot(clip=box, animations="disabled"), x["rgb"], x["alpha"], need)
                line = f"{v['label']}: {x['what']} over an image: average {avg:.2f}:1, worst pixel {worst:.2f}:1, {share:.0%} of the box under {need}:1"
                if avg < need or share >= SHARE: t.fail(line)
                elif worst < need: t.look(line)
                else: t.ok(line)
            await hide.evaluate("e => e.remove()")
            await pg.evaluate("() => { document.querySelectorAll('[data-kit-ci]').forEach(e => e.removeAttribute('data-kit-ci')); scrollTo(0, 0); }")
            if not texts: t.ok(f"{v['label']}: no text over an image or a gradient")
        await b.close()
    eg.report(); return t.done()

sys.exit(0 if asyncio.run(main()) else 1)
