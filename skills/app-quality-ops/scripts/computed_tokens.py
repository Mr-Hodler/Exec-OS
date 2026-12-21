"""Design tokens on the rendered page: what a static check of the source cannot see. For every visible text and
control, the computed style (font family, font size, colour, background, padding, gap, radius) is compared with the
project's token sets, and with the project's context rules: a valid token used in the wrong place.
Read only. Repeated in every theme the config lists. The kit lists; it never corrects.
Config, block "tokens": font_families (the first family of the computed stack must be one of these), font_sizes (px),
colors (any CSS colour; text and background), spacing (px; padding and gap), radii (px, or a percentage as a string;
a value of 999 or more stands for any pill radius), px_tolerance (0.5), selector (only these elements), ignore
(selectors not checked), rules. A set that is absent is not checked, and the script says so. A rule is one of:
  {"name", "prop", "match" or "value", "only_in": "<selector>"}    allowed only inside that area
  {"name", "prop", "match" or "value", "never_in": "<selector>"}   never inside that area ("*" for anywhere)
  {"name", "selector", "prop", "must_match": "<regex>"}            those elements must have it
"match" is a regular expression on the computed value; "value" is an exact value (a colour in any notation).
A rule on "color" looks at texts only.
  KIT_CONFIG=kit.config.json python3 computed_tokens.py"""
import asyncio, sys
from playwright.async_api import async_playwright
from _common import C, launch, Egress
from _visual import LIB, Tally, each_view

T = C.get("tokens") or {}
SETS = ("font_families", "font_sizes", "colors", "spacing", "radii")

SCAN = "(T) => {" + LIB + r"""
  const hex = v => { const c = rgba(v); return c[3] < 0.004 ? null : '#' + c.slice(0, 3).map(x => Math.round(x).toString(16).padStart(2, '0')).join('') + (c[3] < 0.999 ? Math.round(c[3] * 255).toString(16).padStart(2, '0') : ''); };
  const tol = T.px_tolerance ?? 0.5, colors = T.colors && new Set(T.colors.map(hex)), fams = T.font_families && T.font_families.map(x => x.toLowerCase());
  const fam = v => v.split(',')[0].trim().replace(/^["']|["']$/g, '').toLowerCase();
  const on = (list, v) => { const px = parseFloat(v); return /%$/.test(v) ? list.includes(v) : list.some(x => typeof x === 'number' && (Math.abs(x - px) <= tol || (x >= 999 && px >= 999))); };
  const found = new Map(), add = (key, e) => { const f = found.get(key) || { n: 0, eg: `${name(e)} ${say(e)}` }; f.n++; found.set(key, f); };
  const isColor = p => /color/.test(p); let seen = 0;
  for (const e of document.querySelectorAll(T.selector || 'body *')) {
    if (/^(script|style|noscript|option|optgroup)$/i.test(e.tagName) || !vis(e) || any(e, T.ignore)) continue;
    const text = ownText(e).length > 0, ctl = e.matches('button,a[href],input:not([type=hidden]),select,textarea,[role=button]'); if (!text && !ctl) continue;
    seen++; const s = getComputedStyle(e);
    if (fams && !fams.includes(fam(s.fontFamily))) add(`font-family "${fam(s.fontFamily)}" is not a token`, e);
    if (T.font_sizes && !on(T.font_sizes, s.fontSize)) add(`font-size ${s.fontSize} is not a token`, e);
    if (colors) { const c = text && hex(s.color), g = hex(s.backgroundColor);
      if (c && !colors.has(c)) add(`text colour ${c} is not a token`, e);
      if (g && !colors.has(g)) add(`background ${g} is not a token`, e); }
    if (T.spacing) { for (const p of ['paddingTop', 'paddingRight', 'paddingBottom', 'paddingLeft']) if (!on(T.spacing, s[p])) add(`padding ${s[p]} is not on the scale`, e);
      if (/flex|grid/.test(s.display)) for (const g of s.gap.split(' ')) if (g !== 'normal' && !on(T.spacing, g)) add(`gap ${g} is not on the scale`, e); }
    if (T.radii) for (const p of ['borderTopLeftRadius', 'borderTopRightRadius', 'borderBottomRightRadius', 'borderBottomLeftRadius']) { const v = s[p].split(' ')[0]; if (!on(T.radii, v)) add(`radius ${v} is not a token`, e); }
    for (const r of T.rules || []) {
      if ((r.selector && !e.matches(r.selector)) || (r.prop === 'color' && !text)) continue;
      const v = s.getPropertyValue(r.prop), short = v.length > 40 ? v.slice(0, 40) + '...' : v;
      if (r.must_match) { if (!new RegExp(r.must_match, 'i').test(v)) add(`rule "${r.name}": ${r.prop} is ${short}`, e); continue; }
      const hit = r.match ? new RegExp(r.match, 'i').test(v) : r.value !== undefined && (isColor(r.prop) ? hex(v) === hex(r.value) : v === r.value);
      if (!hit) continue;
      if (r.only_in && !e.closest(r.only_in)) add(`rule "${r.name}": ${r.prop} ${short} outside ${r.only_in}`, e);
      if (r.never_in && e.closest(r.never_in)) add(`rule "${r.name}": ${r.prop} ${short}`, e);
    } }
  return { seen, found: [...found].map(([k, f]) => `${k}, on ${f.n} element${f.n > 1 ? 's' : ''}, e.g. ${f.eg}`) }; }"""

async def main():
    t = Tally("computed tokens"); eg = Egress(nav_only=True)
    if not any(T.get(k) for k in SETS + ("rules",)):
        t.fail("not checked: the config has no tokens block (token sets or rules)"); return t.done()
    for k in SETS:
        if not T.get(k): print(f"note: {k} not checked: no tokens.{k} in the config")
    async with async_playwright() as p:
        b = await launch(p)
        async for v in each_view(b, eg, t, themes=True):
            r = await v["pg"].evaluate(SCAN, T)
            for line in r["found"]: t.fail(f"{v['label']}: {line}")
            if not r["found"]: t.ok(f"{v['label']}: {r['seen']} texts and controls, every computed value is a token and every rule holds")
        await b.close()
    eg.report(); return t.done()

sys.exit(0 if asyncio.run(main()) else 1)
