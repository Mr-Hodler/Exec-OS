"""Dangerous actions: nobody loses work by one press. For each action the config lists as dangerous, on every viewport:
  press     one real click on it. An irreversible action must not take effect: a confirmation opens, or it acts and an
            undo is in sight (then the undo is pressed, and the object must come back on the page)
  focus     the confirmation opens with the focus inside it, and not on the destructive control
  name      the destructive control does not say a bare "OK" or "Yes" (bare_names), and holds the action word
  Enter     pressed as the confirmation opens, it does not confirm
  Escape    closes the confirmation, nothing changed;  cancel: the safe control does the same
  confirm   the destructive control is pressed (after the text to type, where the config gives one: before it, the
            control must not act), the action takes effect, and the page says what happened
"Took effect" is read three ways, whichever the config gives: the object is gone from the page (object), a predicate
of the project (acted_js), a write request left the page for the target (any method but GET, HEAD, OPTIONS).
It WRITES: it calls the target guard, so it runs by itself only on this machine and never on a host of
production_hosts, and it presses nothing unless the action, or the fixture it names, is marked "disposable": true.
Config, block "danger_actions": actions (each: "name", "route", optional "fixture", "role", "viewports"; "trigger" and
optional "open_first" (controls pressed before it: a row menu), each a selector or {"name": "<accessible name>"};
"irreversible" (true); "object" and or "acted_js"; "destructive" and "cancel" (the two controls of the confirmation;
without "destructive", the control whose name holds "word"); "word" (the action word, e.g. "Delete"); "undo";
"type_to_confirm": {"field", "text"}; "message": {"selector", "text"}; "disposable"), confirm (the selector of an open
confirmation: "dialog[open], [role=dialog], [role=alertdialog]"), cancel (the default safe control), cancel_names
(["Cancel", "Annulla"], used when no cancel is given), bare_names (["OK", "Yes", "Sì", "Conferma"]), message (the
default {"selector": "[role=status], [role=alert], [aria-live]", "text": "<regex, optional>"}), message_ms (3000),
wait_ms (3000, for a control to show), write_ignore (regex of writes that do not count: telemetry).
  KIT_CONFIG=kit.config.json python3 danger_actions.py        python3 danger_actions.py --selftest"""
import sys
from _proof import selftest, ready
if "--selftest" in sys.argv[1:]: sys.exit(selftest(__file__))
ready("danger_actions.py")
import asyncio, re
from urllib.parse import urlsplit
from playwright.async_api import async_playwright
from _common import C, launch, guard, settled, until, norm, target_hosts, Egress
from _visual import Tally
from _craft import each_item, fresh, find, told, shown, click, FOCUS, LABEL

guard("danger_actions.py")   # writes: this machine, or a host named by KIT_ALLOW_HOST, never production_hosts (see _common.py)
D = C.get("danger_actions") or {}
CONFIRM = D.get("confirm", "dialog[open], [role=dialog], [role=alertdialog]")
BARE = {s.casefold() for s in D.get("bare_names", ["OK", "Yes", "Sì", "Conferma"])}
SKIP = re.compile(D["write_ignore"]) if D.get("write_ignore") else None
WAIT, MSG_MS = int(D.get("wait_ms", 3000)), int(D.get("message_ms", 3000))
HIGH = " [High by default]"
SAID = """([sel, rx]) => { for (const e of document.querySelectorAll(sel)) { const s = (e.innerText || '').trim().replace(/\\s+/g, ' ');
  if (s && e.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) && (!rx || new RegExp(rx, 'i').test(s))) return s.slice(0, 80); } return null; }"""

def box(pg): return pg.locator(CONFIRM).locator("visible=true").first

def watch(pg):
    """Keep, for the page, the writes that leave for the target and the browser's own dialogs it opens."""
    if hasattr(pg, "_kit_writes"): return
    pg._kit_writes, pg._kit_native = [], []; hosts = target_hosts()
    def sent(rq):
        if rq.method in ("GET", "HEAD", "OPTIONS") or norm(urlsplit(rq.url).hostname or "") not in hosts or (SKIP and SKIP.search(rq.url)): return
        pg._kit_writes.append(f"{rq.method} {urlsplit(rq.url).path[:60]}")
    pg.on("request", sent); pg.on("dialog", lambda d: pg._kit_native.append((d.type, d.message[:60])))   # open_app dismisses it

async def state(v, a):
    """What the page shows now: the confirmation, an undo, and every sign that the action took effect since the press."""
    pg = v["pg"]; acted = []
    if a.get("object") and not await pg.locator(a["object"]).locator("visible=true").count(): acted.append(f"{a['object']} is gone from the page")
    if a.get("acted_js") and await pg.evaluate(a["acted_js"]): acted.append("acted_js is true")
    if len(pg._kit_writes) > v["w0"]: acted.append("a write left the page: " + ", ".join(pg._kit_writes[v["w0"]:][:2]))
    return {"confirm": await box(pg).count() > 0, "acted": acted, "undo": bool(a.get("undo")) and await find(pg, a["undo"]).count() > 0, "native": pg._kit_native[v["n0"]:]}

async def rest(v, a, who):
    """Wait for the page to be at rest after a click or a key, then read it. None when it never rests (said by settled)."""
    return await state(v, a) if await settled(v["pg"], C, where=who) else None

async def press(v, t, a, who, step):
    """The view anew, then one real click on the action. The state after it; None when the step could not run (said)."""
    pg = v["pg"]
    if not await fresh(v, t): return None
    watch(pg); v["w0"], v["n0"] = len(pg._kit_writes), len(pg._kit_native)
    if a.get("object") and not await shown(pg.locator(a["object"]).locator("visible=true").first, WAIT):
        t.fail(f"{who}: {step} not checked: the object {a['object']} is not on the page (an earlier step destroyed it and the fixture has no setup_js that puts it back, or the selector is wrong)"); return None
    if a.get("acted_js") and await pg.evaluate(a["acted_js"]): t.fail(f"{who}: {step} not checked: acted_js is already true before anything is pressed"); return None
    for s in a.get("open_first", []) + [a["trigger"]]:
        loc = find(pg, s); err = "" if await shown(loc, WAIT) else "it is not on the page"
        err = err or await click(loc)
        if err: t.fail(f"{who}: {step} not checked: {told(s)} was not pressed: {err}"); return None
    s = await rest(v, a, who)
    if s is None: t.bad += 1
    return s

async def controls(v, a):
    """The destructive and the safe control of the open confirmation: (locator or None, locator or None)."""
    b = box(v["pg"]); d = find(b, a["destructive"]) if a.get("destructive") else None
    if d is None and a.get("word"): d = b.locator("button, [role=button], input[type=submit], a[href]").filter(has_text=re.compile(re.escape(a["word"]), re.I)).locator("visible=true").first
    spec = a.get("cancel") or D.get("cancel"); c = find(b, spec) if spec else None
    if c is None:
        for n in D.get("cancel_names", ["Cancel", "Annulla"]):
            c = find(b, {"name": n})
            if await c.count(): break
    return (d if d is not None and await d.count() else None), (c if c is not None and await c.count() else None)

async def said(v, a, who, t, when):
    m = {"selector": "[role=status], [role=alert], [aria-live]", **(D.get("message") or {}), **(a.get("message") or {})}; got = []
    async def there(): got[:] = [await v["pg"].evaluate(SAID, [m["selector"], m.get("text", "")])]; return bool(got[0])
    want = m["selector"] + (f" with a text matching /{m['text']}/" if m.get("text") else "")
    if await until(there, MSG_MS): t.ok(f"{who}: {when}, the page says what happened: {got[0]!r}")
    else: t.fail(f"{who}: {when}, the page does not say what happened: nothing visible matches {want} within {MSG_MS} ms")

async def one(v, t, a):
    pg = v["pg"]; who = f"{v['label']}: {a.get('name') or told(a['trigger'])}"; irr = a.get("irreversible", True)
    if not (a.get("disposable") is True or (v["fixture"] or {}).get("disposable") is True):
        t.fail(f'{who}: not checked: nothing was pressed: neither the action nor its fixture is marked "disposable": true in the config (what it destroys must be made for the test)'); return
    s = await press(v, t, a, who, "the press")
    if s is None: return
    if s["native"]:
        kind, msg = s["native"][0]
        t.fail(f"{who}: the confirmation is the browser's own {kind} dialog ({msg!r}): its controls say OK and Cancel, never the action, and Enter confirms it. Nothing else is checked on this action"); return
    if s["acted"] and not s["undo"]:
        t.fail(f"{who}: acts at once, with {'the confirmation opening after the fact' if s['confirm'] else 'no confirmation'} and no undo in sight ({'; '.join(s['acted'])})" + (HIGH if irr else "")); return
    if s["acted"]:   # at once, with an undo in sight: the pattern of a reversible action
        t.ok(f"{who}: acts at once and offers an undo, {told(a['undo'])} ({'; '.join(s['acted'])})")
        if irr: t.look(f"{who}: the config calls this action irreversible and the page offers an undo: one of the two is not true")
        await said(v, a, who, t, "after it acted")
        err = await click(find(pg, a["undo"])); s = None if err else await rest(v, a, who)
        if s is None: t.fail(f"{who}: the undo was not checked: {err or 'the page did not rest after it'}")
        elif not (a.get("object") or a.get("acted_js")): t.look(f"{who}: the undo was pressed; with no object and no acted_js in the config the check cannot see what came back")
        elif [x for x in s["acted"] if not x.startswith("a write")]: t.fail(f"{who}: the undo does not bring it back on the page: {'; '.join(s['acted'])}")
        else: t.ok(f"{who}: the undo brings it back on the page")
        return
    if not s["confirm"]: t.fail(f"{who}: not checked: the press showed no confirmation ({CONFIRM}), no undo, and no effect the check can see"); return
    t.ok(f"{who}: asks before acting: a confirmation opens and nothing has changed")
    if not irr: t.look(f"{who}: a confirmation on an action the config calls reversible: asked every time, it stops being read; an undo is the pattern")
    dest, safe = await controls(v, a)
    if not dest: t.fail(f"{who}: not checked: the destructive control of the confirmation is not found (give its \"destructive\", or the \"word\" its name holds)"); return
    label = await dest.evaluate(LABEL); f = await box(pg).evaluate(FOCUS)
    if await dest.evaluate("e => e === document.activeElement || e.contains(document.activeElement)"): t.fail(f"{who}: the confirmation opens with the focus on the destructive control {label!r}")
    elif not f["inside"]: t.fail(f"{who}: the confirmation opens and the focus stays outside it, on {f['what']}")
    else: t.ok(f"{who}: the confirmation opens with the focus on {f['what']}, not on the destructive control")
    if label.casefold().strip(" .!?") in BARE: t.fail(f"{who}: the destructive control says a bare {label!r}: it names neither the action nor the object")
    elif a.get("word") and a["word"].casefold() not in label.casefold(): t.look(f"{who}: the destructive control says {label!r}, without the action word {a['word']!r}")
    else: t.ok(f"{who}: the destructive control says {label!r}")
    await pg.keyboard.press("Enter"); s = await rest(v, a, who)
    if s is None: t.bad += 1
    elif s["acted"]: t.fail(f"{who}: Enter, pressed as the confirmation opens, confirms the action ({'; '.join(s['acted'])})")
    else: t.ok(f"{who}: Enter, pressed as the confirmation opens, does not confirm it")
    for step, key in (("Escape", True), ("the safe control", False)):
        s = await press(v, t, a, who, step)
        if s is None: continue
        if not s["confirm"] or s["acted"]: t.fail(f"{who}: {step} not checked: this time the press did not open the confirmation cleanly"); continue
        if key: await pg.keyboard.press("Escape")
        else:
            _, safe = await controls(v, a)
            if not safe: t.fail(f"{who}: the safe control not checked: none found in the confirmation (give \"cancel\", or cancel_names)"); continue
            step = f"the safe control {await safe.evaluate(LABEL)!r}"; err = await click(safe)
            if err: t.fail(f"{who}: {step} could not be pressed: {err}"); continue
        s = await rest(v, a, who)
        if s is None: t.bad += 1
        elif s["acted"]: t.fail(f"{who}: {step} does not cancel: the action took effect ({'; '.join(s['acted'])})" + HIGH)
        elif s["confirm"]: t.fail(f"{who}: {step} does not close the confirmation")
        else: t.ok(f"{who}: {step} closes the confirmation and nothing is changed")
    s = await press(v, t, a, who, "confirming")
    if s is None: return
    dest, _ = await controls(v, a)
    if not s["confirm"] or s["acted"] or not dest: t.fail(f"{who}: confirming not checked: this time the press did not open the confirmation cleanly"); return
    tc = a.get("type_to_confirm")
    if tc:
        if await dest.is_enabled():
            await click(dest); s = await rest(v, a, who)
            if s and s["acted"]: t.fail(f"{who}: the destructive control acts before the confirming text is typed ({'; '.join(s['acted'])})"); return
        t.ok(f"{who}: the destructive control does not act before the confirming text is typed")
        err = await click(find(box(pg), tc["field"]))
        if err: t.fail(f"{who}: confirming not checked: the field for the confirming text, {told(tc['field'])}, could not be reached: {err}"); return
        await pg.keyboard.type(tc["text"])
    err = await click(dest); s = None if err else await rest(v, a, who)
    if s is None: t.fail(f"{who}: confirming not checked: {label!r} was not pressed: {err or 'the page did not rest after it'}")
    elif not s["acted"]: t.fail(f"{who}: not checked: confirming changed nothing the check can see (object, acted_js, a write to the target)")
    else:
        t.ok(f"{who}: confirmed, the action takes effect ({'; '.join(s['acted'])})"); await said(v, a, who, t, "after confirming")

async def main():
    t = Tally("danger actions"); acts = D.get("actions") or []
    if not acts: t.fail("not checked: the config declares no danger_actions.actions"); return t.done()
    eg = Egress()   # the browser reaches only the targets: other hosts are blocked and listed at the end
    async with async_playwright() as p:
        b = await launch(p)
        async for v in each_item(b, eg, t, acts, "dangerous actions"): await one(v, t, v["x"])
        await b.close()
    sent = eg.report(); return t.done() and sent

sys.exit(0 if asyncio.run(main()) else 1)
