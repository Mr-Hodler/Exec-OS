"""Shared helpers for the browser tests. Config in kit.config.json (path in KIT_CONFIG)."""
import asyncio, ipaddress, json, os, re, socket, sys, time, urllib.error, urllib.request
from collections import Counter
from urllib.parse import urlsplit
C = json.load(open(os.environ.get("KIT_CONFIG", "kit.config.json")))
CHROME = os.environ.get("CHROME")  # optional path to a system Chrome
DESKTOP = {"viewport": {"width": 1440, "height": 900}}
PHONE = {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True}

# Target guard. Every script that WRITES or stresses (stored_injection.py, monkey.py, offline.py, and
# api_attack.test.mjs with the same rule in JavaScript) calls guard() before it touches anything.
# Read-only scripts (a11y_axe.py, perimeter.sh) do not: they may run against a real address by design.
# A name is a label, not a property, so no name opens anything. Automatic only for a target that is provably
# this machine: localhost, an address in 127.0.0.0/8, ::1, or a name whose EVERY address from the system
# resolver is loopback. Any other host, staging included, runs only when the operator names it for that one run
# (KIT_ALLOW_HOST=<host> on the command), after the owner confirmed the four facts of a test environment
# (references/scope-and-consent.md). A host in production_hosts is refused always; KIT_ALLOW_HOST cannot open it.
TARGETS = set()  # hosts of app_url and api_url, filled by guard(): the only hosts a writing script talks to
PINS = {}        # name -> the loopback address the guard saw; launch() pins it in Chromium (see launch)

def norm(h):
    return h.strip().lower().strip("[]").rstrip(".")

def loopback(addr):
    """True for an address of this machine: 127.0.0.0/8, ::1, or 127.x written as IPv4-mapped IPv6."""
    try: a = ipaddress.ip_address(addr.split("%")[0])
    except ValueError: return False
    if a.version == 6 and a.ipv4_mapped: a = a.ipv4_mapped
    return a.is_loopback

def resolve(host):
    """Every address the system resolver gives for host, in its order; [] when it gives none."""
    try: return list(dict.fromkeys(ai[4][0] for ai in socket.getaddrinfo(host, None)))
    except (OSError, UnicodeError): return []

def host_verdict(url, allow="", production=(), resolver=None):
    """(verdict, host, why, pin) for one target URL. verdict is "ok", "override" or "refuse". Case does not count.
    ok: provably this machine; pin is the loopback address the resolver gave for a name, "" for a literal or localhost.
    override: not this machine, named exactly by `allow` (KIT_ALLOW_HOST). refuse: everything else."""
    if not isinstance(url, str) or not re.fullmatch(r"[\x21-\x7e]+", url) or "\\" in url:
        return "refuse", "", "is not a plain ASCII URL", ""
    try:
        u = urlsplit(url); u.port; host = (u.hostname or "").lower()
    except ValueError:
        return "refuse", "", "does not parse", ""
    if u.scheme not in ("http", "https"): return "refuse", host, "is not http or https", ""
    if "@" in u.netloc: return "refuse", host, "carries a user name or a password", ""
    if host.endswith("."): host = host[:-1]
    if host != "::1" and not re.fullmatch(r"[a-z0-9.-]+", host): return "refuse", host, "has no plain host name", ""
    if re.search(r"(^|\.)(0x[0-9a-f]*|\d+)$", host) and not re.fullmatch(r"((25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(\.(?!$)|$)){4}", host):
        return "refuse", host, "has no plain host name", ""   # a short or numeric spelling of an address, which a browser rewrites
    if host in {norm(h) for h in production if isinstance(h, str)}:
        return "refuse", host, "is listed in production_hosts in the kit config", ""
    allowed = host in {norm(h) for h in allow.split(",")}
    if host == "::1" or re.fullmatch(r"[\d.]+", host):   # a literal address: nothing to resolve
        if loopback(host): return "ok", host, "", ""
        return ("override", host, "", "") if allowed else ("refuse", host, "is an address that is not this machine", "")
    if host == "localhost": return "ok", host, "", ""
    addrs = (resolver or resolve)(host)
    if not addrs: return "refuse", host, "does not resolve: the system resolver gives no address for it", ""
    if all(loopback(a) for a in addrs): return "ok", host, "", addrs[0]
    if allowed: return "override", host, "", ""
    return "refuse", host, f"resolves to {next(a for a in addrs if not loopback(a))}, which is not this machine", ""

def target_hosts():
    return {norm(urlsplit(C[k]).hostname or "") for k in ("app_url", "api_url") if isinstance(C.get(k), str)}

def guard(script):
    """Stop unless every target in the config (app_url, api_url) is this machine or named by KIT_ALLOW_HOST."""
    prod = C.get("production_hosts", [])
    if not isinstance(prod, list) or not all(isinstance(h, str) for h in prod):
        sys.exit(f"refused: {script}: production_hosts in the kit config must be a list of host names.")
    allow = os.environ.get("KIT_ALLOW_HOST", "")
    if allow: print(f"note: KIT_ALLOW_HOST read by {script}: {json.dumps(allow)} (set on the command, never in a shell profile)")
    told = set()
    for key in ("app_url", "api_url"):
        if key not in C: continue
        verdict, host, why, pin = host_verdict(C[key], allow, prod)
        if verdict == "refuse":
            hint = (" A production host is never a target for a script that writes; KIT_ALLOW_HOST does not open it." if "production_hosts" in why
                    else " Start the local copy, or map the name to 127.0.0.1 in the hosts file." if why.startswith("does not resolve")
                    else f" Automatic only on this machine (a local copy). Another host runs only when the operator names it for this one run, KIT_ALLOW_HOST={host} on the command, after the owner confirmed the four facts of a test environment (scope-and-consent.md)." if "not this machine" in why
                    else "")
            sys.exit(f"refused: {script} writes or stresses its target, and {key} {why}" + (f" (host {host})" if host else "") + "." + hint)
        if pin: PINS[host] = pin
        if verdict == "override" and host not in told:
            told.add(host); print(f"note: {script} writes to {host}, a host that is not this machine, by the operator's choice (KIT_ALLOW_HOST); "
                                  "the owner confirmed for it the four facts of a test environment (own database, payments in test mode, "
                                  "messages to a sandbox or nowhere, no real person's data). This line goes in the run record.")
    TARGETS.update(target_hosts())

# Deny by default on the way out. HTTP from Python: only to a target host, a redirect followed only on GET or HEAD
# and only to the same host. The guard's lookup and this request's lookup are seconds apart: not pinned, by choice.
REDIRECTS_REFUSED = []

class _SameHostRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        src, dst, m = norm(urlsplit(req.full_url).hostname or ""), norm(urlsplit(newurl).hostname or ""), req.get_method()
        why = "the request is not GET or HEAD" if m not in ("GET", "HEAD") else "another host" if dst != src else ""
        if why:
            line = f"refused redirect: {code} on {m} {src} to {dst or newurl[:60]} ({why})"
            print(line); REDIRECTS_REFUSED.append(line)
            raise urllib.error.HTTPError(req.full_url, code, line, headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

_OPENER = urllib.request.build_opener(_SameHostRedirect)

def http(rq, timeout=30):
    """Open one urllib Request, only to a host in TARGETS (empty until guard() ran, so nothing passes before it)."""
    if norm(urlsplit(rq.full_url).hostname or "") not in TARGETS:
        raise urllib.error.URLError(f"refused: {rq.full_url[:80]} is not on a target host")
    return _OPENER.open(rq, timeout=timeout)

class Egress:
    """Deny by default on the way out of the browser. Requests to the target hosts pass; GET requests to a host in
    external_hosts (fonts, a CDN, an identity provider's static files) pass; every other request is aborted, counted
    and listed by host and method in report(). Top-level navigation to a host that is not a target is aborted
    whatever the method. nav_only (read-only scripts): only that navigation is aborted, everything else passes."""
    def __init__(self, nav_only=False):
        self.nav_only, self.targets, self.blocked = nav_only, target_hosts(), Counter()
        self.external = {norm(h) for h in C.get("external_hosts", []) if isinstance(h, str)}
        self.production = {norm(h) for h in C.get("production_hosts", []) if isinstance(h, str)}

    def decide(self, url, method, top_nav):
        u = urlsplit(url)
        if u.scheme in ("data", "blob", "about"): return "pass"   # never leaves the browser
        host = norm(u.hostname or "")
        if u.scheme in ("http", "https") and host in self.targets: return "pass"
        if top_nav: return "block"
        if self.nav_only: return "pass"
        return "pass" if method == "GET" and u.scheme in ("http", "https") and host in self.external else "block"

    def _note(self, url, method):
        self.blocked[(norm(urlsplit(url).hostname or "") or url[:40], method)] += 1

    async def _route(self, route):
        rq = route.request
        try: top = rq.is_navigation_request() and rq.frame.parent_frame is None
        except Exception: top = False   # a service worker request has no frame
        if self.decide(rq.url, rq.method, top) == "pass": await route.fallback()
        else: self._note(rq.url, rq.method); await route.abort("blockedbyclient")

    async def _ws(self, ws):
        if norm(urlsplit(ws.url).hostname or "") in self.targets: ws.connect_to_server()
        else: self._note(ws.url, "WEBSOCKET"); await ws.close()

    async def attach(self, cx):
        """Register after the script's own routes: it runs first, and what passes falls back to them."""
        await cx.route(re.compile(r".*"), self._route)
        if not self.nav_only and hasattr(cx, "route_web_socket"): await cx.route_web_socket(re.compile(r".*"), self._ws)

    def report(self):
        """Print what was blocked. False when the test copy called a host in production_hosts: a finding, not noise."""
        prod = [] if self.nav_only else sorted({h for h, _ in self.blocked if h in self.production})
        print(f"egress: {sum(self.blocked.values())} requests blocked" + (" (top-level navigation away from the target only)" if self.nav_only else ""))
        for (h, m), n in sorted(self.blocked.items()): print(f"  blocked {m} {h}: {n}")
        for h in prod: print(f"FAIL the test copy calls production: {h}")
        return not prod

async def launch(p):
    kw = {"args": ["--no-sandbox"]}
    # Pin what the guard checked: Chromium maps each verified loopback name to the address the guard saw,
    # so a second lookup cannot land elsewhere.
    if PINS: kw["args"].append("--host-resolver-rules=" + ", ".join(f"MAP {h} {f'[{a}]' if ':' in a else a}" for h, a in PINS.items()))
    if CHROME: kw["executable_path"] = CHROME
    return await p.chromium.launch(**kw)

async def open_app(b, ctx, egress, role=None, route="", bypass_csp=False):
    """New context and page, egress control attached, identity headers on API calls only, page errors collected."""
    cx = await b.new_context(**ctx, accept_downloads=True, bypass_csp=bypass_csp)  # only axe needs this, to inject its script
    if role:
        hdr = C["roles"][role]["headers"]
        async def add(r):
            await r.continue_(headers={**r.request.headers, **hdr})
        await cx.route(C["api_url"].rstrip("/") + "/**", add)
    await egress.attach(cx)
    pg = await cx.new_page(); errs = []; watch(pg, C)
    pg.on("pageerror", lambda e: errs.append((getattr(e, "stack", None) or str(e))[:300]))
    pg.on("dialog", lambda d: asyncio.ensure_future(d.dismiss()))
    if C.get("init_js"): await pg.add_init_script(C["init_js"])
    await pg.goto(C["app_url"] + route)
    await pg.wait_for_function(C["ready_js"], timeout=120000)
    return cx, pg, errs

async def go(pg, route):
    """Open one route of the config. "#name" changes the hash (a single-page app that routes on it); anything else
    is a path under app_url and loads the page. The caller waits with settled()."""
    if route.startswith("#"): await pg.evaluate("(h) => { location.hash = h }", route)
    else: await pg.goto(C["app_url"].rstrip("/") + "/" + route.lstrip("/"))

# Waiting. No script sleeps a fixed time to let the app catch up: it waits for a state, with a deadline, and a
# deadline that passes is a finding line ("did not settle within N ms at <where>"), never a silent pass.
POLL_MS = 50   # how often a condition is read again; the loop ends the moment the condition holds

def late(ms, where):
    return f"did not settle within {ms} ms at {where}"

async def until(check, deadline_ms):
    """Read an async check again and again until it is true or the deadline passes. True when it held."""
    end = time.monotonic() + deadline_ms / 1000
    while True:
        if await check(): return True
        if time.monotonic() >= end: return False
        await asyncio.sleep(POLL_MS / 1000)

def watch(pg, C):
    """Keep the set of the page's requests in flight. Called when the page is created, so nothing is missed.
    A stream never ends and does not count; settle_ignore is a regex of other URLs that never count (a long poll)."""
    t = getattr(pg, "_kit_traffic", None)
    if t is None:
        skip = re.compile(C["settle_ignore"]) if C.get("settle_ignore") else None
        t = pg._kit_traffic = {"open": set(), "started": 0}
        def start(rq):
            if rq.resource_type in ("eventsource", "websocket") or (skip and skip.search(rq.url)): return
            t["open"].add(rq); t["started"] += 1
        def end(rq): t["open"].discard(rq)
        pg.on("request", start); pg.on("requestfinished", end); pg.on("requestfailed", end)
    return t

# True once the DOM signature (element count, text length, address) held for `quiet` ms over at least two frames
# with no finite animation or transition running; False when `limit` ms pass first.
_STABLE = """async ([quiet, limit]) => {
  const sig = () => document.getElementsByTagName('*').length + '|' + (document.body ? document.body.textContent.length : 0) + '|' + location.href;
  const moving = () => document.getAnimations().some(a => a.playState === 'running' && Number.isFinite(a.effect?.getComputedTiming().endTime));
  const frame = () => new Promise(r => { const t = setTimeout(r, 100); requestAnimationFrame(() => { clearTimeout(t); r(); }); });
  const t0 = performance.now(); let last = sig(), since = t0, frames = 0;
  while (performance.now() - t0 < limit) {
    await frame(); const s = sig(), now = performance.now();
    if (s !== last || moving()) { last = s; since = now; frames = 0; continue; }
    if (++frames >= 2 && now - since >= quiet) return true;
  }
  return false; }"""

async def settled(pg, C, deadline_ms=None, where=""):
    """After a navigation or a route change, wait for the page to be at rest, on state and with a deadline:
    ready_js true, no request in flight, and the DOM unchanged for quiet_ms (500 if absent) with no request started
    meanwhile. True when it settled. When the deadline passes (settle_ms, 10000 if absent) it prints the finding
    line with what was still moving and returns False: the caller counts it as a failure, it never passes in silence.
    A request still in flight at the deadline is named there once, then no longer counts for the waits after it."""
    ms = int(C.get("settle_ms", 10000) if deadline_ms is None else deadline_ms); quiet = int(C.get("quiet_ms", 500))
    net = watch(pg, C); end = time.monotonic() + ms / 1000; why = ""
    left = lambda: int((end - time.monotonic()) * 1000)
    while left() > 0:
        try:
            why = "ready_js is not true"; await pg.wait_for_function(C["ready_js"], timeout=max(1, left()))   # 0 would mean no deadline
            why = "requests keep starting"; n = net["started"]
            if not net["open"] and left() > 0:
                if not await pg.evaluate(_STABLE, [quiet, left()]): why = "the page keeps changing"
                elif not net["open"] and net["started"] == n: return True
        except Exception:
            if pg.is_closed(): raise   # no page left to wait for: the caller decides
        await asyncio.sleep(POLL_MS / 1000)   # a request in flight, or the document changed under the check: read again
    stuck = sorted({f"{rq.method} {urlsplit(rq.url).path[:80]}" for rq in net["open"]}); net["open"].clear()
    print("FAIL " + late(ms, where or pg.url) + ": " + (", ".join(stuck[:3]) + " still in flight" if stuck else why)); return False
