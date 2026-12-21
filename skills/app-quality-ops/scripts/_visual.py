"""Shared helpers for the visual checks of app-quality-ops (overlap.py, contrast_on_image.py, layout.py,
computed_tokens.py, state_pairs.py, shown_logic.py, design_parity.py, visual_review.py). Not shared with pentest-ops.
These checks only load pages and read them: no target guard, like a11y_axe.py, and top-level navigation away from
the target is blocked (Egress with nav_only). Every view a check opens is written to the run ledger
(KIT_LEDGER, kit-ledger.jsonl if absent), which route_coverage.py reads. KIT_ROUTES=/a,/b runs only those routes.
Config keys read here, all optional: viewports, themes, languages, fixtures, page_types, roles.<name>.routes,
roles.<name>.storage_state, i18n.risk_routes (references/scripts-guide.md)."""
import fnmatch, json, math, os, struct, zlib
from _common import C, open_app, settled, go

VIEWPORTS = C.get("viewports") or {"desktop": {"width": 1440, "height": 900}, "phone": {"width": 390, "height": 844, "mobile": True}}
THEMES, LANGS = C.get("themes") or [], C.get("languages") or []
ROLES = C.get("roles") or {"visitor": {}}
FIXTURES = C.get("fixtures") or {}
ONLY = [r for r in os.environ.get("KIT_ROUTES", "").split(",") if r]
LEDGER = os.environ.get("KIT_LEDGER", "kit-ledger.jsonl")

class Tally:
    """What a check prints and counts: ok lines, FAIL lines (findings, exit 1), look lines (to look at: listed
    and counted, never dropped, answered in the visual review)."""
    def __init__(self, name): self.name, self.bad, self.looks, self.views = name, 0, 0, 0
    def ok(self, line): print("ok   " + line)
    def fail(self, line): self.bad += 1; print("FAIL " + line)
    def look(self, line): self.looks += 1; print("look " + line)
    def done(self):
        print(f"{self.name}: views {self.views} · findings {self.bad} · to look at {self.looks}")
        return self.bad == 0

def routes_of(role):
    return [r for r in ROLES[role].get("routes", C.get("routes", [])) if not ONLY or r in ONLY]

def page_type(route):
    """The page type of a route, from page_types (route or pattern to type); "default" when none matches."""
    return next((t for pat, t in (C.get("page_types") or {}).items() if fnmatch.fnmatch(route, pat)), "default")

def context(vp, theme=None, lang=None, spec=None):
    kw = {"viewport": {"width": vp["width"], "height": vp["height"]}}
    if vp.get("mobile"): kw.update(is_mobile=True, has_touch=True)
    if vp.get("scale"): kw["device_scale_factor"] = vp["scale"]
    if theme and theme.get("color_scheme"): kw["color_scheme"] = theme["color_scheme"]
    if lang and lang.get("locale"): kw["locale"] = lang["locale"]
    if spec and spec.get("storage_state"): kw["storage_state"] = spec["storage_state"]
    return kw

async def open_view(b, eg, vp, role, theme=None, lang=None, bypass_csp=False):
    """A context and a page for one viewport, role, theme and language. None when the role's session file is missing."""
    spec = ROLES.get(role, {})
    if spec.get("storage_state") and not os.path.isfile(spec["storage_state"]): return None
    cx, pg, errs = await open_app(b, context(vp, theme, lang, spec), eg, role=role if spec.get("headers") and C.get("api_url") else None, bypass_csp=bypass_csp)
    extra = [x["init_js"] for x in (theme, lang) if x and x.get("init_js")]
    for js in extra: await cx.add_init_script(js)
    if extra: await pg.reload()
    pg._kit_images = []   # images that did not load since the last navigation: (url, why)
    pg.on("response", lambda r: r.request.resource_type == "image" and r.status >= 400 and pg._kit_images.append((r.url, str(r.status))))
    pg.on("requestfailed", lambda r: r.resource_type == "image" and pg._kit_images.append((r.url, "failed")))
    return cx, pg

def record(script, **row):
    if LEDGER and LEDGER != os.devnull:
        with open(LEDGER, "a") as f: f.write(json.dumps({"script": script, **row}) + "\n")

async def each_view(b, eg, t, themes=False, languages=False, viewports=None, bypass_csp=False):
    """Every view the config asks for: viewport x theme x language x role x that role's routes x the route's state
    fixtures. Yields a dict (pg, label, route, viewport, role, fixture) once the page settled. A view that does not
    settle or does not open is a FAIL and is not yielded; a role without its session is a FAIL and its routes stay
    uncovered. After the first language, only i18n.risk_routes run (all routes when that key is absent)."""
    noted = set()
    for vname, vp in (viewports or VIEWPORTS).items():
        for th in (THEMES if themes and THEMES else [None]):
            for li, lg in enumerate(LANGS if languages and LANGS else [None]):
                for role in ROLES:
                    routes = routes_of(role); risk = (C.get("i18n") or {}).get("risk_routes")
                    if li and risk is not None: routes = [r for r in routes if r in risk]
                    if not routes: continue
                    opened = await open_view(b, eg, vp, role, th, lg, bypass_csp)
                    if not opened:
                        if role not in noted: noted.add(role); t.fail(f"role {role}: no session ({ROLES[role]['storage_state']} not found): its routes are not covered")
                        continue
                    cx, pg = opened
                    for route in routes:
                        for fx in [None] + FIXTURES.get(route, []):
                            target = (fx or {}).get("route", route)
                            if lg and lg.get("route"): target = lg["route"].replace("{route}", target)
                            label = " ".join(x for x in (vname, role, target, f"[{fx['name']}]" if fx else "", th["name"] if th else "", lg["code"] if lg else "") if x)
                            pg._kit_images.clear()
                            try:
                                if fx and fx.get("setup_js"): await pg.evaluate(fx["setup_js"])
                                await go(pg, target)
                                if fx and fx.get("setup_js") and target.startswith("#"): await pg.reload()
                                ok = await settled(pg, C, where=label)
                            except Exception as e:
                                ok = False; print(f"FAIL {label}: did not open: {str(e).splitlines()[0][:160]}")
                            record(t.name, role=role, route=route, fixture=fx["name"] if fx else "", viewport=vname,
                                   theme=th["name"] if th else "", lang=lg["code"] if lg else "", settled=ok)
                            if not ok: t.bad += 1; continue
                            m = await pg.evaluate("() => document.documentElement.getAttribute('data-kit-mutant')")
                            if m and m not in noted: noted.add(m); print(f"note: mutant {m} applied at {label}")
                            t.views += 1
                            yield {"pg": pg, "label": label, "route": route, "viewport": vname, "vp": vp, "role": role, "fixture": fx}
                            if fx and fx.get("teardown_js"): await pg.evaluate(fx["teardown_js"])
                    await cx.close()

# JavaScript shared by the checks, pasted at the top of a page function.
#   vis(e)        rendered, not transparent, larger than a pixel (a visually hidden helper is not a view element)
#   ownText(e)    the non-empty text nodes directly inside e;  textRects(e)  their line boxes
#   name(e), say(e)  a short selector and the first words, for the printed line;  any(e, list)  inside one of the selectors
#   rgba(v)       a CSS colour as [r, g, b, alpha 0..1]
LIB = r"""
  const vis = e => e.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) && (r => r.width > 1 && r.height > 1)(e.getBoundingClientRect());
  const ownText = e => [...e.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim());
  const textRects = e => ownText(e).flatMap(n => { const g = document.createRange(); g.selectNodeContents(n); return [...g.getClientRects()]; }).filter(r => r.width > 1 && r.height > 1);
  const name = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : '');
  const say = e => JSON.stringify((e.innerText || e.getAttribute('aria-label') || e.value || '').trim().replace(/\s+/g, ' ').slice(0, 40));
  const any = (e, list) => (list || []).some(s => e.closest(s));
  const rgba = v => { const m = /^rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)$/.exec(v); if (m) return [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]];
    const c = rgba.c || (rgba.c = new OffscreenCanvas(1, 1).getContext('2d', { willReadFrequently: true })); c.clearRect(0, 0, 1, 1); c.fillStyle = '#000'; c.fillStyle = v; c.fillRect(0, 0, 1, 1);
    const d = c.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const CONTROL = 'a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button],[role=link],[role=tab],[role=checkbox],[role=switch],[role=menuitem],[tabindex]:not([tabindex="-1"])';
"""

def png(data):
    """Decode an 8-bit RGB or RGBA PNG, which is what a browser screenshot is, with the standard library.
    Returns (width, height, channels, pixels as a bytearray, row by row)."""
    if data[:8] != b"\x89PNG\r\n\x1a\n": raise ValueError("not a PNG")
    pos, idat = 8, b""
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8]); body = data[pos + 8:pos + 8 + n]; pos += 12 + n
        if kind == b"IHDR": w, h, depth, ctype, _, _, lace = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT": idat += body
    if depth != 8 or ctype not in (2, 6) or lace: raise ValueError("PNG kind not handled: 8-bit RGB or RGBA, not interlaced, only")
    ch = 3 if ctype == 2 else 4; stride = w * ch; raw = zlib.decompress(idat); out = bytearray(h * stride); prev = bytearray(stride)
    for y in range(h):
        f = raw[y * (stride + 1)]; line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        if f == 1:
            for i in range(ch, stride): line[i] = (line[i] + line[i - ch]) & 255
        elif f == 2:
            for i in range(stride): line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride): line[i] = (line[i] + (((line[i - ch] if i >= ch else 0) + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0; up = prev[i]; c = prev[i - ch] if i >= ch else 0
                pa, pb, pc = abs(up - c), abs(a - c), abs(a + up - 2 * c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else up if pb <= pc else c)) & 255
        out[y * stride:(y + 1) * stride] = line; prev = line
    return w, h, ch, out

# Colour. Relative luminance and contrast ratio as WCAG defines them; CIELAB and the CIEDE2000 difference.
_LIN = [c / 255 / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in range(256)]

def lum(rgb):
    return 0.2126 * _LIN[int(rgb[0])] + 0.7152 * _LIN[int(rgb[1])] + 0.0722 * _LIN[int(rgb[2])]

def ratio(l1, l2):
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)

def lab(rgb):
    r, g, b = (_LIN[int(v)] for v in rgb[:3])
    x, y, z = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047, 0.2126729 * r + 0.7151522 * g + 0.0721750 * b, (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))

def delta_e(lab1, lab2):
    """CIEDE2000 colour difference between two CIELAB colours."""
    L1, a1, b1 = lab1; L2, a2, b2 = lab2
    cb = (math.hypot(a1, b1) + math.hypot(a2, b2)) / 2; g = 0.5 * (1 - math.sqrt(cb ** 7 / (cb ** 7 + 25 ** 7)))
    a1, a2 = a1 * (1 + g), a2 * (1 + g); c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2)
    h1 = math.degrees(math.atan2(b1, a1)) % 360 if c1 else 0; h2 = math.degrees(math.atan2(b2, a2)) % 360 if c2 else 0
    dl, dc = L2 - L1, c2 - c1; dh = h2 - h1
    if not c1 * c2: dh = 0
    elif dh > 180: dh -= 360
    elif dh < -180: dh += 360
    dH = 2 * math.sqrt(c1 * c2) * math.sin(math.radians(dh / 2)); lb, cm = (L1 + L2) / 2, (c1 + c2) / 2
    hm = h1 + h2 if not c1 * c2 else (h1 + h2) / 2 if abs(h1 - h2) <= 180 else (h1 + h2 + 360) / 2 if h1 + h2 < 360 else (h1 + h2 - 360) / 2
    t = 1 - 0.17 * math.cos(math.radians(hm - 30)) + 0.24 * math.cos(math.radians(2 * hm)) + 0.32 * math.cos(math.radians(3 * hm + 6)) - 0.20 * math.cos(math.radians(4 * hm - 63))
    sl = 1 + 0.015 * (lb - 50) ** 2 / math.sqrt(20 + (lb - 50) ** 2); sc = 1 + 0.045 * cm; sh = 1 + 0.015 * cm * t
    rt = -2 * math.sqrt(cm ** 7 / (cm ** 7 + 25 ** 7)) * math.sin(math.radians(60 * math.exp(-((hm - 275) / 25) ** 2)))
    return math.sqrt((dl / sl) ** 2 + (dc / sc) ** 2 + (dH / sh) ** 2 + rt * (dc / sc) * (dH / sh))
