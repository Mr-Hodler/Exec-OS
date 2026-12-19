"""Monkey test: hundreds of random clicks, taps, keys and absurd values, desktop and phone.
Passes only with zero page errors and zero executed payloads. Same seed, same run: a failure
can be replayed exactly.
  KIT_CONFIG=kit.config.json python3 monkey.py [actions=300] [seed=21]"""
import asyncio, sys, random
from playwright.async_api import async_playwright
from _common import C, DESKTOP, PHONE, launch, open_app, guard, settled, Egress

guard("monkey.py")   # writes and stresses: this machine, or a host named by KIT_ALLOW_HOST, see _common.py
EG = Egress()        # the browser reaches only the targets: other hosts are blocked and listed at the end

N = int(sys.argv[1]) if len(sys.argv) > 1 else 300
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 21
PACE = int(C.get("pace_ms", 120))   # the rhythm between two actions, as a fast user's hands: a pace, not a wait for a state
WEIRD = ["", " ", "-1", "0", "1e309", "NaN", "99999999999", "<b>x</b>", "\"'><svg onload=window.__x=1>",
         "é" * 300, "١٢٣", "0.0000001", "2026-02-30", "null", '{"a":1}', "../../etc/passwd", "😀" * 20]
PICK = '''([seed, skip]) => { const els = [...document.querySelectorAll('button,a[href],summary,input,select,textarea,[role=button],[tabindex]')]
  .filter(e => e.checkVisibility() && !e.disabled && !(skip && e.matches(skip)) && !(e.tagName === 'A' && /^https?:/.test(e.getAttribute('href') || '') && !e.href.startsWith(location.origin)));
  if (!els.length) return null; const e = els[Math.floor(seed * els.length)]; e.scrollIntoView({ block: 'center' });
  const r = e.getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2, tag: e.tagName, type: e.type || '', label: (e.textContent || e.name || '').trim().slice(0, 30) }; }'''

async def run(b, ctx, rnd, phone):
    cx, pg, errs = await open_app(b, ctx, EG)
    done = 0; unsettled = set(); dev = "phone" if phone else "desktop"
    for _ in range(N):
        try:
            # A link away (blocked by Egress): come back. Read before every action, so it holds whatever the pace
            # and whichever action left the app.
            if not pg.url.startswith(C["app_url"].split("#")[0]):
                await pg.goto(C["app_url"])
                if not await settled(pg, C, 60000, where=f"{dev} {C['app_url']}"): unsettled.add(C["app_url"])
            r = rnd.random()
            if r < 0.08 and C["routes"]:
                h = rnd.choice(C["routes"]); await pg.evaluate("(h) => { location.hash = h }", h)
                if not await settled(pg, C, where=f"{dev} {h}"): unsettled.add(h)   # on state, not on a clock
                continue
            if r < 0.12: await pg.keyboard.press(rnd.choice(["Escape", "Tab", "Enter", "ArrowDown", "ArrowRight", "/"]))
            t = await pg.evaluate(PICK, [rnd.random(), C.get("skip_click_selector", "")])
            if not t: continue
            done += 1
            if t["tag"] in ("INPUT", "TEXTAREA") and t["type"] not in ("checkbox", "radio", "range", "button", "submit", "file"):
                await pg.mouse.click(t["x"], t["y"]); await pg.keyboard.press("Control+A")
                await pg.keyboard.type(rnd.choice(WEIRD)[:60]); await pg.keyboard.press(rnd.choice(["Enter", "Tab"]))
            elif t["tag"] == "SELECT":
                await pg.evaluate('([x, y, s]) => { const el = document.elementFromPoint(x, y)?.closest("select"); if (el && el.options.length) { el.selectedIndex = Math.floor(s * el.options.length); el.dispatchEvent(new Event("change", { bubbles: true })); } }', [t["x"], t["y"], rnd.random()])
            elif phone: await pg.touchscreen.tap(t["x"], t["y"])
            else: await pg.mouse.click(t["x"], t["y"])
            await pg.wait_for_timeout(PACE)
        except Exception as e:
            if "closed" in str(e) or "Target" in str(e): break
    xss = await pg.evaluate("window.__x || 0"); await cx.close()
    return done, errs, xss, sorted(unsettled)

async def main():
    rnd = random.Random(SEED); ok = True
    async with async_playwright() as p:
        b = await launch(p)
        for name, ctx, phone in (("desktop", DESKTOP, False), ("phone", PHONE, True)):
            done, errs, xss, unsettled = await run(b, ctx, rnd, phone); good = not errs and not xss and not unsettled; ok &= good
            print(("ok   " if good else "FAIL ") + f"{name}: {done} random actions, page errors {len(errs)}, code executed {xss}"
                  + (f", views that did not settle {len(unsettled)}" if unsettled else "") + f" (seed {SEED})")
            for e in errs[:5]: print("     ", e.replace("\n", " | ")[:300])
        await b.close()
    return EG.report() and ok

sys.exit(0 if asyncio.run(main()) else 1)
