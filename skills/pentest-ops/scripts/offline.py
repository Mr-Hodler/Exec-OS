"""Network drops mid-edit (the field case: a phone in a basement). The edit must not be lost:
kept on the device, the user told so, and sent by itself when the network returns.
Real app against a real local API. Fill the "offline" block of the config.
  KIT_CONFIG=kit.config.json python3 offline.py"""
import asyncio, json, sys, urllib.request
from playwright.async_api import async_playwright
from _common import C, PHONE, launch, guard, http, settled, until, watch, late, Egress

guard("offline.py")   # writes: this machine, or a host named by KIT_ALLOW_HOST, see _common.py
O = C["offline"]
SETTLE = int(C.get("settle_ms", 10000))   # deadline for the app to take the edit and to say so
SYNC = int(O.get("sync_ms", 30000))       # deadline for the edit to reach the server once the network is back
QUEUE, PATH = bool(O.get("local_queue_js")), bool(O.get("server_check_path"))
NO_QUEUE = "" if QUEUE else "not checked: no local_queue_js in the offline block"
NO_PATH = "" if PATH else "not checked: no server_check_path in the offline block"
TOLD = ("offline", "senza rete", "dispositivo", "device")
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
        pg = await cx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200])); watch(pg, C)
        if C.get("init_js"): await pg.add_init_script(C["init_js"])
        await pg.goto(C["app_url"]); await pg.wait_for_function(C["ready_js"], timeout=120000)
        bad += not await settled(pg, C, where="first load")   # the first load is over before the network drops
        state["off"] = True
        id_ = await pg.evaluate(O["action_js"])

        async def kept(): return O["marker"] in (await pg.evaluate(O["local_queue_js"]) or "")
        async def emptied(): return not await kept()
        async def told():
            txt = (await pg.evaluate("() => document.body.innerText")).lower(); return any(w in txt for w in TOLD)
        async def reached(): return await asyncio.to_thread(server_has, id_)   # in a thread: the route above keeps serving the app
        async def by_state(key, check, ms, where):
            """Wait on state, with a deadline, never on a clock: first the config's own predicate `key`, run in the page
            with the id of the edit, then the kit's check, read again until it holds. With neither in the config, wait
            for the page to settle and say that the wait was by settle. True when the kit's check held."""
            nonlocal bad
            if O.get(key) and not await until(lambda: pg.evaluate(O[key], id_), ms):
                bad += 1; print("FAIL " + late(ms, f"{where} ({key})"))
            if check: return await until(check, ms)
            if not O.get(key):
                print(f"note: {where}: the config gives no state to wait for, so the wait was by settle, not by state")
                bad += not await settled(pg, C, ms, where)
            return False

        took = await by_state("pending_js", kept if QUEUE else None, SETTLE, "offline, after the edit")
        ok("offline: the edit is kept on the device", took, NO_QUEUE or ("" if took else late(SETTLE, "offline, after the edit")))
        said = await until(told, SETTLE)
        ok("offline: the user is told, not left guessing", said, "" if said else late(SETTLE, "offline, after the edit"))
        ok("offline: the server does not have it yet", PATH and not await reached(), NO_PATH)
        state["off"] = False
        there = await by_state("synced_js", reached if PATH else None, SYNC, "back online")
        ok("back online: the edit reaches the server by itself", there, NO_PATH or ("" if there else late(SYNC, "back online")))
        wait = SETTLE if there or not PATH else 0   # nothing reached the server: the queue is read once, not waited for
        empty = QUEUE and await until(emptied, wait)
        ok("back online: the local queue is empty", empty, NO_QUEUE or ("" if empty else late(wait, "back online") if wait else "read once: the edit did not reach the server"))
        ok("no page errors", not errs, str(errs[:2])); await b.close()
    ok("no call to production from the test copy", eg.report())
    return bad == 0

sys.exit(0 if asyncio.run(main()) else 1)
