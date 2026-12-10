"""Network drops mid-edit (the field case: a phone in a basement). The edit must not be lost:
kept on the device, the user told so, and sent by itself when the network returns.
Real app against a real local API. Fill the "offline" block of the config.
  KIT_CONFIG=kit.config.json python3 offline.py"""
import asyncio, json, sys, urllib.request
from playwright.async_api import async_playwright
from _common import C, PHONE, launch, guard, http, Egress

guard("offline.py")   # writes: this machine, or a host named by KIT_ALLOW_HOST, see _common.py
O = C["offline"]
def server_has(id_):
    p = O["server_check_path"].replace("{id}", urllib.request.quote(str(id_), safe=""))
    try: return O["marker"] in http(urllib.request.Request(C["api_url"] + p, headers=C["roles"][O["role"]]["headers"])).read().decode()
    except Exception: return False

async def main():
    bad = 0; eg = Egress()   # the browser reaches only the targets, see _common.py
    def ok(name, cond, extra=""):
        nonlocal bad; bad += 0 if cond else 1; print(("ok   " if cond else "FAIL ") + name + (f" · {extra}" if extra else ""))
    async with async_playwright() as p:
        b = await launch(p); cx = await b.new_context(**PHONE); state = {"off": False}
        hdr = C["roles"][O["role"]]["headers"]
        async def route(r):
            if state["off"]: await r.abort("internetdisconnected")
            else: await r.continue_(headers={**r.request.headers, **hdr})
        await cx.route(C["api_url"].rstrip("/") + "/**", route); await eg.attach(cx)   # attached last: it runs first
        pg = await cx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        if C.get("init_js"): await pg.add_init_script(C["init_js"])
        await pg.goto(C["app_url"]); await pg.wait_for_function(C["ready_js"], timeout=120000); await pg.wait_for_timeout(1500)
        state["off"] = True
        id_ = await pg.evaluate(O["action_js"]); await pg.wait_for_timeout(3000)
        ok("offline: the edit is kept on the device", O["marker"] in (await pg.evaluate(O["local_queue_js"]) or ""))
        txt = await pg.evaluate("() => document.body.innerText")
        ok("offline: the user is told, not left guessing", any(w in txt.lower() for w in ("offline", "senza rete", "dispositivo", "device")))
        ok("offline: the server does not have it yet", not server_has(id_))
        state["off"] = False; await pg.wait_for_timeout(10000)
        ok("back online: the edit reaches the server by itself", server_has(id_))
        ok("back online: the local queue is empty", O["marker"] not in (await pg.evaluate(O["local_queue_js"]) or ""))
        ok("no page errors", not errs, str(errs[:2])); await b.close()
    ok("no call to production from the test copy", eg.report())
    return bad == 0

sys.exit(0 if asyncio.run(main()) else 1)
