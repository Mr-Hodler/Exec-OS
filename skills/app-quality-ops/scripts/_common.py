"""Shared helpers for the browser tests. Config in kit.config.json (path in KIT_CONFIG)."""
import asyncio, json, os, re, sys
from urllib.parse import urlsplit
C = json.load(open(os.environ.get("KIT_CONFIG", "kit.config.json")))
CHROME = os.environ.get("CHROME")  # optional path to a system Chrome
DESKTOP = {"viewport": {"width": 1440, "height": 900}}
PHONE = {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True}

# Target guard. Every script that WRITES or stresses (stored_injection.py, monkey.py, offline.py, and
# api_attack.test.mjs with the same rule in JavaScript) calls guard() before it touches anything.
# Read-only scripts (a11y_axe.py, perimeter.sh) do not: they may run against the real address by design.
TEST_LABELS = {"staging", "stage", "dev", "test", "qa", "sandbox", "preview"}
LOCAL_SUFFIXES = (".localhost", ".local", ".test")

def host_verdict(url, allow=""):
    """(verdict, host, why) for one target URL. verdict is "ok", "override" or "refuse".
    ok: localhost, 127.0.0.1, [::1], a name ending in .localhost, .local or .test, or a name with a whole
    label from TEST_LABELS left of the last one (the last label is a real top-level domain: .dev, .qa).
    override: any other host, when `allow` (KIT_ALLOW_HOST) names it exactly. Case does not count."""
    if not isinstance(url, str) or not re.fullmatch(r"[\x21-\x7e]+", url) or "\\" in url:
        return "refuse", "", "is not a plain ASCII URL"
    try:
        u = urlsplit(url); u.port; host = (u.hostname or "").lower()
    except ValueError:
        return "refuse", "", "does not parse"
    if u.scheme not in ("http", "https"): return "refuse", host, "is not http or https"
    if "@" in u.netloc: return "refuse", host, "carries a user name or a password"
    if host.endswith("."): host = host[:-1]
    if host != "::1" and not re.fullmatch(r"[a-z0-9.-]+", host): return "refuse", host, "has no plain host name"
    if re.search(r"(^|\.)(0x[0-9a-f]*|\d+)$", host) and not re.fullmatch(r"((25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(\.(?!$)|$)){4}", host):
        return "refuse", host, "has no plain host name"   # a short or numeric spelling of an address, which a browser rewrites
    if host in ("localhost", "127.0.0.1", "::1") or host.endswith(LOCAL_SUFFIXES) or TEST_LABELS & set(host.split(".")[:-1]):
        return "ok", host, ""
    if host in {h.strip().lower().strip("[]").rstrip(".") for h in allow.split(",")}:
        return "override", host, ""
    return "refuse", host, "is not local and not marked as a test environment"

def guard(script):
    """Stop unless every target in the config (app_url, api_url) is local or a test environment."""
    told = set()
    for key in ("app_url", "api_url"):
        if key not in C: continue
        verdict, host, why = host_verdict(C[key], os.environ.get("KIT_ALLOW_HOST", ""))
        if verdict == "refuse":
            hint = f" Use a local copy or a test environment, or set KIT_ALLOW_HOST={host} for this one run if that is your choice." if why.startswith("is not local") else ""
            sys.exit(f"refused: {script} writes or stresses its target, and {key} {why}" + (f" (host {host})" if host else "") + "." + hint)
        if verdict == "override" and host not in told:
            told.add(host); print(f"note: {script} runs against {host}, a host that is not marked as a test environment, by the operator's choice (KIT_ALLOW_HOST).")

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
