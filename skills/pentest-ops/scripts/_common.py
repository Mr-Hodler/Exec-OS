"""Shared helpers for the browser tests. Config in kit.config.json (path in KIT_CONFIG)."""
import asyncio, json, os
C = json.load(open(os.environ.get("KIT_CONFIG", "kit.config.json")))
CHROME = os.environ.get("CHROME")  # optional path to a system Chrome
DESKTOP = {"viewport": {"width": 1440, "height": 900}}
PHONE = {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True}

async def launch(p):
    kw = {"args": ["--no-sandbox"]}
    if CHROME: kw["executable_path"] = CHROME
    return await p.chromium.launch(**kw)

async def open_app(b, ctx, role=None, route="", bypass_csp=False):
    """New context and page, identity headers on API calls only, page errors collected."""
    cx = await b.new_context(**ctx, accept_downloads=True, bypass_csp=bypass_csp)  # only axe needs this, to inject its script
    if role:
        hdr = C["roles"][role]["headers"]
        async def add(r):
            await r.continue_(headers={**r.request.headers, **hdr})
        await cx.route(C["api_url"].rstrip("/") + "/**", add)
    pg = await cx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append((getattr(e, "stack", None) or str(e))[:300]))
    pg.on("dialog", lambda d: asyncio.ensure_future(d.dismiss()))
    if C.get("init_js"): await pg.add_init_script(C["init_js"])
    await pg.goto(C["app_url"] + route)
    await pg.wait_for_function(C["ready_js"], timeout=120000)
    return cx, pg, errs
