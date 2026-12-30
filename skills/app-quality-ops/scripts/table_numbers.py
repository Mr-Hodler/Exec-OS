"""Numbers and tables: figures that stack, columns that have a header, one value shown the same in two views.
For each table or list of records the config names, on every viewport:
  header    every column has a header cell, the cell is a real header (th, or role=columnheader) and it has a name
  numeric   which columns hold figures: the ones the config names, else the ones where most cells read as a number
  aligned   in a numeric column each figure ends at the end edge of its cell: the right edge, or the left one where
            the text runs right to left. Measured on the rendered text, whatever the style that puts it there
  tabular   the figures are set in tabular numerals: font-variant-numeric holds tabular-nums, or font-feature-settings
            turns on a feature named in tabular_features, or the font is monospaced (named in mono_families, or
            measured). The line also says whether the ten digits measure the same width in the font in use
For each pair of views the config gives (a list and a detail), on the first viewport:
  pair      the two texts are the same value once the format is set aside: separators, currency sign, spaces
Read only: no target guard, like the visual checks.
Config, block "tables": list (each: "name", "route", optional "fixture", "role", "viewports"; "table" (selector of the
table or of the list's container); "rows" ("tr, [role=row]"), "cells" (the cells of a row: "th, td, [role=cell],
[role=gridcell], [role=rowheader]"), "headers" (the header cells; found by themselves when absent); "numeric" and
"not_numeric" (columns by header text or by number from 1: an identifier, a year, a phone number are digits and not
figures); "no_header_ok" (columns by number that may go without a header)), pairs (each: "name", "a" and "b", each
{"route", "selector", optional "fixture", "role"}; "decimals" to compare after rounding), numeric_share (0.8),
align_tolerance_px (2), tabular_features (["tnum"]), mono_families ([]), max_rows (200 rows read per table).
  KIT_CONFIG=kit.config.json python3 table_numbers.py        python3 table_numbers.py --selftest"""
import sys
from _proof import selftest, ready
if "--selftest" in sys.argv[1:]: sys.exit(selftest(__file__))
ready("table_numbers.py")
import asyncio, re
from playwright.async_api import async_playwright
from _common import C, launch, Egress
from _visual import LIB, VIEWPORTS, Tally
from _craft import each_item, fresh

T = C.get("tables") or {}
CFG = {"share": T.get("numeric_share", 0.8), "tol": T.get("align_tolerance_px", 2), "features": T.get("tabular_features", ["tnum"]),
       "mono": [m.lower() for m in T.get("mono_families", [])], "max_rows": T.get("max_rows", 200)}

READ = "([x, cfg]) => {" + LIB + r"""
  const root = document.querySelector(x.table); if (!root || !vis(root)) return null;
  const txt = e => (e.innerText || '').trim().replace(/\s+/g, ' '), named = e => txt(e) || (e.getAttribute('aria-label') || '').trim() || [...e.querySelectorAll('img[alt],[aria-label],[title]')].map(i => i.alt || i.getAttribute('aria-label') || i.title).join(' ').trim();
  const real = e => e.tagName === 'TH' || e.getAttribute('role') === 'columnheader';
  const cellsOf = r => [...r.querySelectorAll(x.cells || 'th, td, [role=cell], [role=gridcell], [role=rowheader], [role=columnheader]')].filter(c => c.closest(x.rows || 'tr, [role=row]') === r);
  const spread = cells => cells.flatMap(c => Array(Math.max(1, c.colSpan || +c.getAttribute('aria-colspan') || 1)).fill(c));   // one entry per column a cell spans
  const rows = [...root.querySelectorAll(x.rows || 'tr, [role=row]')].filter(vis);
  let heads, headRow = null;
  if (x.headers) heads = [...root.querySelectorAll(x.headers)];
  else { headRow = rows.find(r => r.closest('thead')) || rows.find(r => cellsOf(r).some(real)) || null; heads = headRow ? cellsOf(headRow) : []; }
  heads = spread(heads); const body = rows.filter(r => r !== headRow && !(x.headers && r.querySelector(x.headers))).slice(0, cfg.max_rows).map(r => spread(cellsOf(r)));
  const n = Math.max(0, ...body.map(r => r.length)), out = { rows: body.length, cols: n, anyHeader: heads.some(real), columns: [] };
  // A figure: a sign or a bracket, a currency sign or code, digits grouped by thousands or plain, a decimal part, a short unit.
  const NUM = /^[(+\-\u2212]?\s*(?:[A-Z]{3}\s?|[$\u20ac\u00a3\u00a5]\s?)?(?:\d{1,3}(?:[ ,.'\u2019\u00a0\u202f]\d{3})+|\d+)(?:[.,]\d+)?\s?(?:%|\u2030|[A-Za-z\u20ac$\u00a3\u00a5\u00b0]{1,4})?\)?$/;
  const probe = (host, s) => { const p = document.createElement('span'); p.textContent = s; p.style.cssText = 'position:absolute;visibility:hidden;white-space:nowrap;letter-spacing:0'; host.append(p); const w = p.getBoundingClientRect().width; p.remove(); return w; };
  const pick = (list, j, label) => (list || []).some(k => typeof k === 'number' ? k === j + 1 : String(k).toLowerCase() === label.toLowerCase());
  for (let j = 0; j < n; j++) { const h = heads[j] || null, label = h ? named(h) : '', cells = body.map(r => r[j]).filter(Boolean), full = cells.filter(c => txt(c));
    const col = { no: j + 1, label, first: full.length ? txt(full[0]).slice(0, 30) : '', header: !h ? 'missing' : !real(h) ? 'not real: ' + name(h) : !label ? 'no name' : 'ok', exempt: pick(x.no_header_ok, j, label) };
    const hits = full.filter(c => NUM.test(txt(c))).length;
    col.numeric = pick(x.numeric, j, label) ? 'named' : pick(x.not_numeric, j, label) ? '' : full.length && hits / full.length >= cfg.share ? 'content' : '';
    col.figures = hits; col.cells = full.length;
    if (col.numeric) { col.off = []; col.plain = []; col.unread = 0; col.how = new Set();
      for (const c of full) { const rs = [c, ...c.querySelectorAll('*')].flatMap(textRects);
        if (!rs.length) { col.unread++; continue; }
        const s = getComputedStyle(c), b = c.getBoundingClientRect(), rtl = s.direction === 'rtl';
        const left = Math.min(...rs.map(r => r.left)) - (b.left + parseFloat(s.borderLeftWidth) + parseFloat(s.paddingLeft)), right = (b.right - parseFloat(s.borderRightWidth) - parseFloat(s.paddingRight)) - Math.max(...rs.map(r => r.right));
        const end = rtl ? left : right, start = rtl ? right : left, byStyle = (rtl ? /left|end/ : /right|end/).test(s.textAlign);   // a text as wide as its cell: the style decides
        if (end > cfg.tol || (start <= cfg.tol && !byStyle)) col.off.push(`${JSON.stringify(txt(c).slice(0, 20))} leaves ${Math.round(end)} px free at the ${rtl ? 'left' : 'right'} edge (text-align: ${s.textAlign}${rtl ? ', right to left' : ''})`);
        const holder = [c, ...c.querySelectorAll('*')].find(e => ownText(e).some(t => /\d/.test(t.textContent))) || c, f = getComputedStyle(holder);
        const fam = f.fontFamily.split(',')[0].trim().replace(/^["']|["']$/g, '').toLowerCase(), feat = cfg.features.find(k => new RegExp(`["']${k}["'](?!\\s*(0|off))`).test(f.fontFeatureSettings));
        const mono = /^(monospace|ui-monospace)$/.test(fam) || cfg.mono.includes(fam) || Math.abs(probe(holder, 'iiiiiiiiii') - probe(holder, 'MMMMMMMMMM')) < 0.5;
        const why = /tabular-nums/.test(f.fontVariantNumeric) ? 'font-variant-numeric: tabular-nums' : feat ? `font-feature-settings "${feat}"` : mono ? `a monospaced font (${fam})` : '';
        if (why) col.how.add(why);
        else { const w = [...'0123456789'].map(d => probe(holder, d.repeat(10)) / 10), lo = Math.min(...w), hi = Math.max(...w);
          col.plain.push(hi - lo < 0.05 ? `in ${fam} the ten digits measure the same today (${hi.toFixed(1)} px): the column stacks by the font, not by the rule` : `in ${fam} the digits measure from ${lo.toFixed(1)} to ${hi.toFixed(1)} px: the column does not stack`); } }
      col.how = [...col.how]; col.plainN = col.plain.length; col.offN = col.off.length; col.off = col.off.slice(0, 1); col.plain = col.plain.slice(0, 1); }
    out.columns.push(col); }
  return out; }"""
TEXT = "(sel) => { const e = document.querySelector(sel); return e ? (e.innerText || e.value || '').trim().replace(/\\s+/g, ' ') : null; }"

def meanings(text):
    """What a shown value may mean: (the numbers it can be read as, its unit words). No digit: (set(), the text itself)."""
    s = " ".join(text.split()); m = re.search(r"\d[\d.,'\u2019\u00a0\u202f ]*\d|\d", s)
    if not m: return set(), s.casefold()
    num = re.sub(r"['\u2019\u00a0\u202f ]", "", m.group()); neg = bool(re.search(r"[-\u2212]\s*$", s[:m.start()])) or (s.startswith("(") and s.endswith(")"))
    unit = " ".join(sorted(w.casefold() for w in re.findall(r"[^\W\d_]+|[%$\u20ac\u00a3\u00a5\u2030]", s[:m.start()] + " " + s[m.end():])))
    seps = [c for c in num if c in ".,"]; forms = []
    if "." in seps and "," in seps: dec = seps[-1]; forms.append(num.replace("," if dec == "." else ".", "").replace(dec, "."))
    elif len(seps) > 1: forms.append(num.replace(seps[0], ""))
    elif len(seps) == 1:
        head, tail = num.split(seps[0]); forms.append(head + "." + tail)
        if len(tail) == 3 and 1 <= len(head) <= 3: forms.append(head + tail)   # 1,250 may be one thousand two hundred fifty
    else: forms.append(num)
    return {(-1 if neg else 1) * float(f) for f in forms}, unit

def same(a, b, decimals=None):
    """("same" | "units" | "differ", why). "units": one number, two unit words: a sign against a code, or two currencies."""
    (na, ua), (nb, ub) = meanings(a), meanings(b)
    if not na or not nb: return ("same" if not na and not nb and ua == ub else "differ"), "read as texts"
    r = (lambda v: round(v, decimals)) if decimals is not None else (lambda v: v)
    hit = {r(v) for v in na} & {r(v) for v in nb}; note = f", rounded to {decimals} decimals" if decimals is not None else ""
    if not hit: return "differ", f"{' or '.join(f'{v:g}' for v in sorted(na))} against {' or '.join(f'{v:g}' for v in sorted(nb))}" + note
    if ua and ub and ua != ub: return "units", f"both read {sorted(hit)[0]:g}{note}, with the unit written {ua!r} in one and {ub!r} in the other"
    return "same", f"both read {sorted(hit)[0]:g}" + note

async def table(v, t, x):
    who = f"{v['label']}: table {x.get('name') or x['table']}"
    if not await fresh(v, t): return
    r = await v["pg"].evaluate(READ, [x, CFG])
    if r is None: t.fail(f"{who}: not checked: nothing visible matches {x['table']} at this viewport (a table that changes shape on a phone is listed with its \"viewports\")"); return
    if not r["rows"] or not r["cols"]: t.fail(f"{who}: not checked: no row with cells was found (rows, cells)"); return
    col = lambda c: f"column {c['no']} " + (f"{c['label']!r}" if c["label"] else f"(first value {c['first']!r})")
    if not r["anyHeader"]: t.fail(f"{who}: the table has no header cell at all (no th, no role=columnheader): its {r['cols']} columns are unnamed")
    else:
        bad = [c for c in r["columns"] if c["header"] != "ok" and not c["exempt"]]
        for c in bad: t.fail(f"{who}: {col(c)} " + {"missing": "has no header cell", "no name": "has a header cell with no name"}.get(c["header"], f"has a header that is not a real header cell ({c['header'][10:]}): th, or role=columnheader"))
        if not bad: t.ok(f"{who}: {r['cols']} columns over {r['rows']} rows, each with a real, named header cell")
    nums = [c for c in r["columns"] if c["numeric"]]
    if not nums: t.look(f"{who}: no numeric column found, by name or by content ({r['cols']} columns): if one holds figures, name it in \"numeric\"")
    for c in nums:
        me = f"{who}: {col(c)}, numeric by " + ("the config" if c["numeric"] == "named" else f"content ({c['figures']} of {c['cells']} cells)")
        if c["offN"]: t.fail(f"{me}: {c['offN']} of {c['cells']} figures do not end at the end edge of their cell, e.g. {c['off'][0]}")
        else: t.ok(f"{me}: every figure ends at the end edge of its cell")
        if c["plainN"]: t.fail(f"{me}: {c['plainN']} of {c['cells']} figures are not in tabular numerals (no tabular-nums, no {', '.join(CFG['features'])} feature, not monospaced): {c['plain'][0]}")
        else: t.ok(f"{me}: tabular numerals, by {' and '.join(c['how']) or 'no text to read'}")
        if c["unread"]: t.look(f"{me}: {c['unread']} cells hold no text to measure (a field, an image): not checked")

async def pairs(b, eg, t):
    """Each pair on the first viewport: side a, then side b, each on its route as its role; the two texts compared."""
    todo = T.get("pairs") or []
    if not todo: return
    sides = [dict(q[k], _pair=i, _side=k) for i, q in enumerate(todo) for k in ("a", "b")]; got = {}
    first = next(iter(VIEWPORTS))
    async for v in each_item(b, eg, t, sides, "paired values", {first: VIEWPORTS[first]}):
        x = v["x"]
        if await fresh(v, t): got[(x["_pair"], x["_side"])] = (await v["pg"].evaluate(TEXT, x["selector"]), v["label"])
    for i, q in enumerate(todo):
        who = f"pair {q.get('name') or i + 1}"; a, c = got.get((i, "a")), got.get((i, "b"))
        if not a or not c or a[0] is None or c[0] is None:
            t.fail(f"{who}: not checked: " + ("; ".join(f"{q[k]['selector']} is not on {q[k]['route']}" for k, g in (("a", a), ("b", c)) if g and g[0] is None) or "one of its two views did not open")); continue
        how, why = same(a[0], c[0], q.get("decimals"))
        line = f"{who}: {a[0]!r} at {a[1]} and {c[0]!r} at {c[1]}"
        if how == "same": t.ok(f"{line} are the same value ({why})")
        elif how == "units": t.look(f"{line}: {why}: one unit in two spellings, or two units?")
        else: t.fail(f"{line} are not the same value: {why}")

async def main():
    t = Tally("table numbers"); eg = Egress(nav_only=True); items = T.get("list") or []
    if not items and not T.get("pairs"): t.fail("not checked: the config declares no tables.list and no tables.pairs"); return t.done()
    async with async_playwright() as p:
        b = await launch(p)
        async for v in each_item(b, eg, t, items, "tables"): await table(v, t, v["x"])
        await pairs(b, eg, t)
        await b.close()
    eg.report(); return t.done()

sys.exit(0 if asyncio.run(main()) else 1)
