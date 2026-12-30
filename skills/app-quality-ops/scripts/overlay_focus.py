"""Overlays and the keyboard: a dialog, a panel, a menu opened over the page. For each overlay the config lists, on
every viewport, with a real click on the control that opens it and real keys after that:
  in        once open, the focus is inside the overlay
  held      Tab and Shift+Tab, pressed many times, never land on an element behind it (an overlay marked
            "modal": false, a menu or a popover, may let the focus leave: not checked for it)
  behind    a modal overlay says so to assistive technology: a dialog element opened as modal, or aria-modal="true",
            or everything else on the page inert
  Escape    closes it;  close: the explicit control, where the config names one, closes it too
  back      after each way of closing, the focus is again on the control that opened it
It CLICKS what the config names: it calls the target guard, so it runs by itself only on this machine and never on
a host of production_hosts. Name only controls that open something; a dangerous action belongs to danger_actions.py.
Config, block "overlays": list (each: "name", "route", optional "fixture", "role", "viewports"; "trigger" and optional
"open_first", each a selector or {"name": "<accessible name>"}; "overlay" (its selector); "modal" (true); "close"
(the explicit closing control inside it)), overlay (the default selector: "dialog[open], [role=dialog],
[role=alertdialog], [aria-modal=true]"), tabs (20 presses of Tab, then a quarter as many of Shift+Tab), wait_ms
(3000, for the overlay to show and to go).
  KIT_CONFIG=kit.config.json python3 overlay_focus.py        python3 overlay_focus.py --selftest"""
import sys
from _proof import selftest, ready
if "--selftest" in sys.argv[1:]: sys.exit(selftest(__file__))
ready("overlay_focus.py")
import asyncio
from playwright.async_api import async_playwright
from _common import C, launch, guard, settled, until, Egress
from _visual import Tally
from _craft import each_item, fresh, find, told, shown, click, FOCUS

guard("overlay_focus.py")   # clicks: this machine, or a host named by KIT_ALLOW_HOST, never production_hosts (see _common.py)
O = C.get("overlays") or {}
OVERLAY = O.get("overlay", "dialog[open], [role=dialog], [role=alertdialog], [aria-modal=true]")
TABS, WAIT = int(O.get("tabs", 20)), int(O.get("wait_ms", 3000))
ON = "e => e === document.activeElement || e.contains(document.activeElement)"
# Does the overlay put the rest of the page out of reach of assistive technology? "" when it does, else what is missing.
BEHIND = r"""(e) => { if (e.matches('dialog') && e.matches(':modal')) return '';
  if ((e.closest('[aria-modal]') || e).getAttribute('aria-modal') === 'true') return '';
  for (let n = e; n.parentElement; n = n.parentElement) for (const s of n.parentElement.children)
    if (s !== n && !/^(script|style|link|template)$/i.test(s.tagName) && s.checkVisibility() && !s.inert && s.getAttribute('aria-hidden') !== 'true') return 'no aria-modal="true", not a dialog element opened as modal, and the rest of the page is neither inert nor hidden from it';
  return ''; }"""

async def open_it(v, t, x, who, step):
    """The view anew, then real clicks up to the control that opens the overlay. (overlay, trigger), or None (said)."""
    pg = v["pg"]
    if not await fresh(v, t): return None
    for s in x.get("open_first", []) + [x["trigger"]]:
        loc = find(pg, s); err = "" if await shown(loc, WAIT) else "it is not on the page"
        err = err or await click(loc)
        if err: t.fail(f"{who}: {step} not checked: {told(s)} was not pressed: {err}"); return None
    box = pg.locator(x.get("overlay") or OVERLAY).locator("visible=true").first
    if not await shown(box, WAIT): t.fail(f"{who}: {step} not checked: pressing {told(x['trigger'])} opened nothing that matches {x.get('overlay') or OVERLAY} within {WAIT} ms"); return None
    if not await settled(pg, C, where=who): t.bad += 1; return None
    return box, find(pg, x["trigger"])

async def closed(v, t, box, trigger, who, how):
    """After a way of closing: the overlay is gone, and the focus is back on the control that opened it."""
    async def gone(): return await box.count() == 0
    if not await until(gone, WAIT): t.fail(f"{who}: {how} does not close it: still open after {WAIT} ms"); return False
    if not await settled(v["pg"], C, where=who): t.bad += 1; return True
    t.ok(f"{who}: {how} closes it")
    if not await trigger.count(): t.look(f"{who}: after {how} the control that opened it is no longer on the page: where the focus should go is a judgement")
    elif await trigger.evaluate(ON): t.ok(f"{who}: after {how} the focus is back on the control that opened it")
    else: t.fail(f"{who}: after {how} the focus is on {(await v['pg'].locator('body').evaluate(FOCUS))['what']}, not on the control that opened it")
    return True

async def one(v, t, x):
    pg = v["pg"]; who = f"{v['label']}: overlay {x.get('name') or x.get('overlay') or told(x['trigger'])}"; modal = x.get("modal", True)
    got = await open_it(v, t, x, who, "opening")
    if not got: return
    box, trigger = got; f = await box.evaluate(FOCUS)
    if f["inside"]: t.ok(f"{who}: opens with the focus inside it, on {f['what']}")
    else: t.fail(f"{who}: opens and the focus stays outside it, on {f['what']}")
    if modal:
        why = await box.evaluate(BEHIND)
        if why: t.fail(f"{who}: the page behind is not put out of reach of assistive technology: {why}")
        else: t.ok(f"{who}: the page behind is out of reach of assistive technology")
        left, body = "", 0
        for n, key in [(i + 1, "Tab") for i in range(TABS)] + [(i + 1, "Shift+Tab") for i in range(max(1, TABS // 4))]:
            await pg.keyboard.press(key)
            if not await box.count(): left = f"after {n} press{'es' if n > 1 else ''} of {key} the overlay is no longer open"; break
            f = await box.evaluate(FOCUS); body += f["none"]
            if not f["inside"] and not f["none"]: left = f"after {n} press{'es' if n > 1 else ''} of {key} the focus is on {f['what']}, behind the overlay"; break
        if left: t.fail(f"{who}: the focus is not held: {left}")
        else: t.ok(f"{who}: the focus is held: {TABS} presses of Tab and {max(1, TABS // 4)} of Shift+Tab never land behind it" + (f" ({body} of them leave the page for the browser's own bar)" if body else ""))
        if left and not await box.count(): return
    await pg.keyboard.press("Escape"); shut = await closed(v, t, box, trigger, who, "Escape")
    if x.get("close"):
        if shut:
            got = await open_it(v, t, x, who, "the closing control")
            if not got: return
            box, trigger = got
        c = find(box, x["close"]); err = "" if await c.count() else "it is not in the overlay"
        err = err or await click(c)
        if err: t.fail(f"{who}: the closing control not checked: {told(x['close'])} was not pressed: {err}")
        else: await closed(v, t, box, trigger, who, f"the closing control ({told(x['close'])})")
    elif not shut: t.look(f"{who}: no \"close\" control is named in the config: whether anything but Escape closes it was not checked")

async def main():
    t = Tally("overlay focus"); items = O.get("list") or []
    if not items: t.fail("not checked: the config declares no overlays.list"); return t.done()
    eg = Egress()   # the browser reaches only the targets: other hosts are blocked and listed at the end
    async with async_playwright() as p:
        b = await launch(p)
        async for v in each_item(b, eg, t, items, "overlays"): await one(v, t, v["x"])
        await b.close()
    sent = eg.report(); return t.done() and sent

sys.exit(0 if asyncio.run(main()) else 1)
